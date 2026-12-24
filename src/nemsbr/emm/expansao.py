"""ECP-BR: expansão da capacidade elétrica (fase 5).

No NEMS, o ECP minimiza o valor presente do investimento e da operação em 30 anos, em três
períodos, com previsão perfeita, margem de reserva fixa por região e crédito de capacidade por
fonte. O ECP-BR faz a versão de um ano: a cada ano t escolhe a capacidade nova acumulada N que
minimiza o custo anual do investimento mais o da operação daquele ano, no mesmo problema linear do
despacho (ELE-1 a ELE-9):

    min  custo do despacho + Σ a_f · N_sf + penalidade · P                       (ECP-1)
    s.a. Σ c_fm · N_sf + P ≥ ponta_m(t) − firme contratada_m(t), em cada mês m   (ECP-2)
         N_sf(t) ≥ N_sf(t−1)                                                     (ECP-3)
         Σ_s N_sf(t) ≤ Σ_s N_sf(t−1) + ritmo_f · carga(t)/carga(2025)            (ECP-4)
         Σ_s N_sf ≤ potencial_f (PCH, bagaço e retrofit)                         (ECP-5)
         geração nova = N_sf · perfil mensal (eólica, solar, PCH, biomassa);
         gás novo despacha como o existente                                      (ECP-6)
         bateria: Σ_i B_i = N, B_i ≤ faixa_i · carga crítica, com c_im decrescente  (ECP-7)

A eólica e a solar sobem uma escada de custo conforme gastam o recurso de cada subsistema, e o
investimento delas e da bateria cai com o tempo (RFM-2 e RFM-3, módulo de renováveis).

a_f é a anuidade da fonte (leilões de 2026, IRENA e ANEEL; scripts/custos_fontes.py), c_fm a fração
da potência que ela entrega na hora crítica do mês (a de maior carga líquida; ONS, 2023 a 2026). O
crédito da bateria cai por faixas, conforme elas se acumulam (ECP-7). O potencial do bagaço
acompanha a cana (RFM-4). O sistema contratado vem de fora. O planejamento usa a afluência padrão,
qualquer que seja a da rodada (entrada `hidrologia_plano`). Equações e notas em
docs/rastreabilidade/ecp.md.
"""

from __future__ import annotations

import pandas as pd
import yaml

from nucleo import VisaoEstado

from .despacho import SUBSISTEMAS, Despacho, resolver_despacho

NOVA = "eletricidade_capacidade_nova"
ANUIDADE = "eletricidade_anuidade_nova"
MESES_PONTA = [f"mes_{m:02d}" for m in range(1, 13)]


def faixas_bateria(
    degraus: list[dict], critica: float, contratada: float
) -> list[tuple[float | None, list[float]]]:
    """Faixas livres de bateria: (MW, crédito por mês). `critica` é a carga da hora crítica do ano,
    em MW; as contratadas ocupam as primeiras. Além da última faixa, a bateria não vale potência."""
    out, ini = [], 0.0
    for d in degraus:
        fim = d["ate"] * critica
        livre = fim - max(ini, contratada)
        if livre > 0:
            out.append((livre, d["credito"]))
        ini = fim
    return [*out, (None, [0.0] * 12)]


def custo_degraus(mw: float, degraus: list[tuple[float | None, float]]) -> float:
    """Custo extra (R$/ano) de `mw` distribuídos pelos degraus do recurso, do mais barato em
    diante."""
    total = 0.0
    for tamanho, extra in degraus:
        q = mw if tamanho is None else min(mw, tamanho)
        total += q * extra
        mw -= q
    return total


class Expansao(Despacho):
    def preparar(self, anos: list[int]) -> None:
        super().preparar(anos)
        self.recurso = {}
        if "calibracao_renovaveis" in self.p:
            cal = yaml.safe_load((self.raiz / self.p["calibracao_renovaveis"]).read_text("utf-8"))
            self.recurso = cal["recurso"]

    def _custos(self, estado: VisaoEstado) -> tuple[dict, dict]:
        """Anuidade de cada fonte (R$/kW.ano) e degraus {(s, fonte): [(MW, R$/MW.ano a mais)]}, com
        o investimento no custo do ano (RFM-3)."""
        anuidade, degraus = {}, {}
        for f, c in self.cal_novas["fontes"].items():
            ind = 1.0
            if self.recurso and f in ("solar", "eolica", "bateria"):
                ind = estado.valor("renovaveis_custo", "BR", f)
            anuidade[f] = c["anuidade"] - c["investimento_anual"] * (1 - ind)
            for s, lista in self.recurso.get(f, {}).items():
                degraus[s, f] = [
                    (d["mw"], 1000 * (d["investimento_anual_extra"] * ind + d["encargos_extra"]))
                    for d in lista
                ]
        return anuidade, degraus

    def configurar(self, calibracao: dict) -> None:
        super().configurar(calibracao)
        self.hidrologia = str(self.entradas.get("hidrologia_plano", "recente"))

    def _anterior(self, estado: VisaoEstado, reg: str, f: str, ano: int) -> float:
        if estado.tem(NOVA, reg, f, ano=ano - 1):
            return estado.valor(NOVA, reg, f, ano=ano - 1)
        return 0.0

    def _perda_bagaco(self, estado: VisaoEstado) -> list[float]:
        """MW que as usinas de cana atuais deixam de entregar em cada mês, com menos cana."""
        if "bagaco" not in self.contrato.le:
            return [0.0] * 12
        queda = 1 - estado.valor("bagaco", "BR", "bagaco_indice")
        k = self.cal_novas["parcela_bagaco"] * queda
        k *= estado.valor("eletricidade_indice_capacidade", "BR", "biomassa")
        series = [c["geracao_termica"]["biomassa"] for c in self.cal["subsistemas"].values()]
        return [k * sum(x) for x in zip(*series, strict=True)]

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        cal = self.cal_novas
        ic = estado.valor("eletricidade_indice_carga", "BR")
        dados = self.montar(estado, ano, com_novas=False)
        anuidade, degraus = self._custos(estado)
        candidatas, limite = {}, {}
        for f, c in cal["fontes"].items():
            total = 0.0
            for s, reg in SUBSISTEMAS.items():
                antes = self._anterior(estado, reg, f, ano)
                total += antes
                if f in cal["perfil"][s]:
                    credito = c.get("credito_ponta", cal["perfil"][s][f])  # PCH e biomassa: perfil
                    candidatas[s, f] = {
                        "custo": anuidade[f] * 1000,  # R$/kW.ano -> R$/MW.ano
                        "minimo": antes,
                        "perfil": cal["perfil"][s][f],
                        "credito": credito if isinstance(credito, list) else [credito] * 12,
                    }
            ritmo = c["ritmo_anual"] * max(ic, 1.0) if ano >= c["primeiro_ano"] else 0.0
            limite[f] = total + ritmo
            limite[f] = max(total, min(limite[f], c.get("potencial", float("inf"))))
            if f == "biomassa" and "bagaco" in self.contrato.le:  # RFM-4
                bagaco = estado.valor("bagaco", "BR", "bagaco_potencial")
                limite[f] = max(total, min(limite[f], bagaco))
                ainda = self._combustivel_bagaco(estado, total)
                for k in candidatas:
                    if k[1] == f:
                        candidatas[k]["perfil"] = [ainda * x for x in candidatas[k]["perfil"]]
                        candidatas[k]["credito"] = [ainda * x for x in candidatas[k]["credito"]]
            if f in cal["disponivel"]:  # retrofit: só as usinas que perdem contrato
                serie = cal["disponivel"][f]
                limite[f] = max(total, min(limite[f], serie.get(min(ano, max(serie)), 0.0)))
        ponta = [estado.valor("eletricidade_ponta_por_carga", "BR", m) * ic for m in MESES_PONTA]
        perda = self._perda_bagaco(estado)
        requisito = [
            max(0.0, x + y - estado.valor("eletricidade_firme_contratada", "BR", m))
            for x, y, m in zip(ponta, perda, MESES_PONTA, strict=True)
        ]
        faixas = {}
        if "degraus_credito" in cal["fontes"].get("bateria", {}):
            serie = cal["bateria_contratada"]
            faixas["bateria"] = faixas_bateria(
                cal["fontes"]["bateria"]["degraus_credito"],
                cal["carga_critica_ano_base"] * ic,
                serie[min(ano, max(serie))],
            )
        r = resolver_despacho(
            dados,
            {
                "candidatas": candidatas,
                "limite": limite,
                "requisito": requisito,
                "penalidade": cal["penalidade_potencia"] * 1000,
                "degraus": degraus,
                "faixas_credito": faixas,
            },
        )
        linhas = []
        for f in cal["fontes"]:
            soma, reais = 0.0, 0.0
            for s, reg in SUBSISTEMAS.items():
                if (s, f) in candidatas:
                    mw = max(r["_novas"][s, f], candidatas[s, f]["minimo"])
                    linhas.append(self.linha(NOVA, reg, mw, f))
                    soma += mw
                    antes = candidatas[s, f]["minimo"]
                    d = degraus.get((s, f), [])
                    reais += 1000 * anuidade[f] * (mw - antes)
                    reais += custo_degraus(mw, d) - custo_degraus(antes, d)
            linhas.append(self.linha(NOVA, "BR", soma, f))
            if estado.tem(ANUIDADE, "BR", f, ano=ano - 1):  # cada safra paga o custo do seu ano
                reais += 1e6 * estado.valor(ANUIDADE, "BR", f, ano=ano - 1)
            linhas.append(self.linha(ANUIDADE, "BR", reais / 1e6, f))
        cmo = num = 0.0
        for s in SUBSISTEMAS:
            for c, q in zip(r[s]["cmo"], dados[s]["carga"], strict=True):
                cmo, num = cmo + c * q, num + q
        linhas += [
            self.linha("eletricidade_custo_expansao", "BR", cmo / num),
            self.linha("eletricidade_potencia", "BR", max(ponta), "ponta"),
            self.linha("eletricidade_potencia", "BR", max(requisito), "requisito"),
            self.linha("eletricidade_potencia", "BR", r["_falta_potencia"], "falta"),
            self.linha("eletricidade_preco_potencia", "BR", r["_preco_potencia"] / 1000),
        ]
        return pd.DataFrame(linhas)
