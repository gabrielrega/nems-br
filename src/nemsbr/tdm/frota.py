"""Frota de veículos leves do TDM-BR: vendas, sucateamento e estoque por safra e combustível.

Análogo ao estoque de veículos leves do TDM da EIA (vendas por tecnologia, sobrevivência por
idade, estoque). Três peças:

- FRT-1, sobrevivência (inventário de emissões veiculares do MMA, forma de Gompertz):
      S(t) = 1 − exp(−exp(a + b·t)),  t = idade em anos.
  `a` é o do inventário; `b` é recalibrado para que o estoque reproduza a frota estimada pela
  Anfavea (Anuário 2026, tabela 1.11).
- FRT-2, estoque: N_t = Σ_v V_v · S(t − v), por categoria (automóveis, comerciais leves) e
  combustível (gasolina, etanol, flex, eletrificado, diesel).
- FRT-3, vendas de leves por habitante, com ajuste parcial em direção à posse desejada:
      ln v_t = a + λ·ln v_{t−1} + c·(k·exp(β·(Y_t − 1)) − ln p_{t−1}),
  v = vendas por habitante, Y = PIB per capita (2025 = 1), p = frota por habitante; o termo
  k·exp(β·(Y − 1)) é o log da posse desejada (Gompertz, Dargay e Gately), que satura. As vendas
  se repartem por categoria e combustível em participações dadas (a dos eletrificados é uma
  trajetória da rodada).

- FRT-4, parcelas do consumo Otto por tipo de veículo: o estoque pesado pela quilometragem anual
  por idade do inventário do MMA (carro novo roda mais). Dá a fração flex e a do etanol dedicado.

- FRT-5, consumo específico da frota (energia por km, 2025 = 1): média do consumo de cada safra,
  pesada pelo uso (FRT-4). O dos carros novos melhora `ganho_eficiencia` % ao ano depois do último
  ano da tabela. Sai também com o ganho de referência; só a razão entre os dois muda a demanda
  (TDM-4), porque o ganho histórico já está nos coeficientes da intensidade de uso.

Na fase 5, com o parâmetro `calibracao_eletrificados`:

- FRT-6, parcela p dos elétricos e híbridos plug-in nas vendas: o ritmo médio dos países que já
  passaram de 3%, a partir da parcela observada no Brasil, com desvio pelo preço da gasolina:
      l_t = l_{t−1} + a + b·l_{t−1},  p_t = 1 / (1 + exp(−l_t − σ·ln(gasolina_t/gasolina_2025))).
  Os híbridos sem recarga externa mantêm a parcela do último ano no resto das vendas.
- FRT-7, cada safra de eletrificados conta no Otto pelo combustível que gasta em relação ao flex,
  conforme a tecnologia (elétrico 0, híbrido plug-in 0,38, híbrido 0,72, micro-híbrido 0,93).
- FRT-8, eletricidade dos carros: frota · km da idade · kWh/km, na escala do BEN de 2025.

O que entra no Otto: gasolina, etanol, flex e uma fração `peso_eletrificado` dos eletrificados
(híbridos consomem combustível, elétricos não).
Equações em docs/rastreabilidade/tdm.md.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from nucleo import Modulo, VisaoEstado

from .constantes import TEP_M3, tep_por_m3_gasolina_c

CATEGORIAS = ["automoveis", "comerciais_leves"]
MISTURA_ENSAIO = 0.22  # anidro da gasolina de ensaio; só pesa na relação com o etanol
ANO_BASE_CONSUMO = 2025  # depois dele os carros novos seguem `ganho_eficiencia`
TWH_KTEP = 85.985  # 10³ tep por TWh
COMBUSTIVEIS = ["gasolina", "etanol", "flex", "eletrificado", "diesel"]


def sobrevivencia(t, a: float, b: float):
    """FRT-1: fração que continua em circulação na idade t (anos)."""
    return 1 - np.exp(-np.exp(a + b * np.asarray(t, dtype=float)))


def quilometragem(t):
    """Intensidade de uso de referência de automóveis e comerciais leves do ciclo Otto na idade
    t, em km/ano (Inventário Nacional de Emissões por Veículos, MMA, 2013, tabela 34; mantida na
    edição de 2025, tabela B.1). No ano da venda, metade do ano."""
    t = np.asarray(t, dtype=float)
    return np.where(t == 0, 10_000.0, np.maximum(20_000.0 - 600.0 * t, 2_000.0))


def estoque(
    vendas: pd.DataFrame, ano: int, curvas: dict[str, tuple[float, float]], uso: bool = False
) -> pd.Series:
    """FRT-2: estoque no fim de `ano` por combustível; com `uso`, pesado pela quilometragem da
    idade (veículos·km). `vendas`: ano, categoria, combustivel, unidades."""
    v = vendas[vendas.ano <= ano]
    s = np.zeros(len(v))
    for c, (a, b) in curvas.items():
        m = (v.categoria == c).to_numpy()
        s[m] = sobrevivencia(ano - v.ano.to_numpy()[m], a, b)
    if uso:
        s *= quilometragem(ano - v.ano.to_numpy())
    return (v.unidades * s).groupby(v.combustivel).sum().reindex(COMBUSTIVEIS, fill_value=0.0)


def otto_efetiva(n: pd.Series, peso_eletrificado: float) -> float:
    return float(n["gasolina"] + n["etanol"] + n["flex"] + peso_eletrificado * n["eletrificado"])


def parcelas_uso(
    vendas: pd.DataFrame, ano: int, curvas: dict[str, tuple[float, float]], peso_eletrificado: float
) -> tuple[float, float]:
    """FRT-4: parcelas dos flex e dos carros só a etanol no uso da frota Otto efetiva."""
    k = estoque(vendas, ano, curvas, uso=True)
    otto = otto_efetiva(k, peso_eletrificado)
    return float(k["flex"]) / otto, float(k["etanol"]) / otto


def caminho_plugin(s0: float, ano0: int, fim: int, a: float, b: float) -> dict[int, float]:
    """FRT-6 sem a resposta ao preço: parcela das vendas de `ano0` (observada) a `fim`."""
    sai, x = {ano0: s0}, math.log(s0 / (1 - s0))
    for ano in range(ano0 + 1, fim + 1):
        x += max(a + b * x, 0.0)
        sai[ano] = 1 / (1 + math.exp(-x))
    return sai


def vendas_otto(vendas: pd.DataFrame, pesos: dict[int, float]) -> pd.DataFrame:
    """FRT-7: as vendas com cada safra de eletrificados no equivalente Otto. Antes do primeiro ano
    de `pesos` vale o dele; depois do último, também."""
    v = vendas.copy()
    e = (v.combustivel == "eletrificado").to_numpy()
    anos = np.clip(v.ano.to_numpy()[e], min(pesos), max(pesos))
    v["unidades"] = v.unidades.astype(float)
    v.loc[e, "unidades"] *= [pesos[a] for a in anos]
    return v


class ConsumoSafra:
    """FRT-5: energia por km de cada safra (tep por mil km, a menos de uma constante).

    `tabela`: ano, categoria, combustivel, km_l (Inventário do MMA, 2025). Fora da tabela vale o ano
    mais próximo dela; os eletrificados usam o consumo dos flex da mesma safra, e a parte deles que
    é Otto entra pelo `peso_eletrificado`."""

    def __init__(self, tabela: pd.DataFrame, energia: dict[str, float], ano_base: int):
        self.ano_base = ano_base
        self.eps: dict[tuple[str, str], pd.Series] = {}
        for (cat, comb), g in tabela.groupby(["categoria", "combustivel"]):
            self.eps[cat, comb] = energia[comb] / g.set_index("ano").km_l.sort_index()

    def por_km(self, cat: str, comb: str, ano: int, ganho: float) -> float:
        s = self.eps[cat, "flex" if comb == "eletrificado" else comb]
        if comb == "eletrificado" and ano < s.index[0]:
            s = self.eps[cat, "gasolina"]
        x = float(s.iloc[max(s.index.searchsorted(ano, side="right") - 1, 0)])
        return x / (1 + ganho) ** max(ano - self.ano_base, 0)

    def medias(
        self, vendas: pd.DataFrame, ano: int, curvas: dict, peso_eletrificado: float, ganho: float
    ) -> tuple[float, float]:
        """Consumo por km da frota (pesado pelo uso) e dos carros vendidos no ano."""
        v = vendas[(vendas.ano <= ano) & (vendas.combustivel != "diesel") & (vendas.unidades > 0)]
        eps = np.array(
            [
                self.por_km(c, k, a, ganho)
                for c, k, a in zip(v.categoria, v.combustivel, v.ano, strict=True)
            ]
        )
        idade = ano - v.ano.to_numpy()
        w = v.unidades.to_numpy() * np.where(v.combustivel == "eletrificado", peso_eletrificado, 1)
        s = np.zeros(len(v))
        for c, (a, b) in curvas.items():
            m = (v.categoria == c).to_numpy()
            s[m] = sobrevivencia(idade[m], a, b)
        uso, novos = w * s * quilometragem(idade), w * (idade == 0)
        return float((uso * eps).sum() / uso.sum()), float((novos * eps).sum() / novos.sum())


class ModeloFrota:
    """Lógica da frota (FRT-1 a FRT-3), fora do barramento: usada pelo módulo `Frota` e pela
    calibração (para achar a trajetória dos eletrificados)."""

    def __init__(self, cal: dict, vendas_historicas: pd.DataFrame, ultimo: int, e_alvo: float):
        self.cal = cal
        self.ultimo = ultimo
        self.hist = vendas_historicas[vendas_historicas.ano <= ultimo].copy()
        self.curvas = {c: tuple(v) for c, v in cal["sucateamento"].items()}
        self.e_alvo = e_alvo
        self.projetadas: dict[int, pd.DataFrame] = {}
        self.eletrificados: dict[int, float] = {}  # FRT-6: parcela por ano, no lugar do alvo

    def participacoes(self, ano: int) -> dict[tuple[str, str], float]:
        """Participação de cada (categoria, combustível) nas vendas de leves: a do ano base da
        calibração, com a dos eletrificados indo em linha reta até o alvo."""
        c = self.cal
        ini, fim = int(c["ano_base"]), int(c["ano_alvo_eletrificados"])
        base = {tuple(k.split(":")): v for k, v in c["participacoes_base"].items()}
        e0 = sum(v for (_, comb), v in base.items() if comb == "eletrificado")
        w = min(max((ano - ini) / (fim - ini), 0.0), 1.0)
        e = self.eletrificados.get(ano, e0 + w * (self.e_alvo - e0))
        return {
            k: v * e / e0 if k[1] == "eletrificado" else v * (1 - e) / (1 - e0)
            for k, v in base.items()
        }

    def vendas_ate(self, ano: int) -> pd.DataFrame:
        partes = [self.hist] + [v for a, v in self.projetadas.items() if a <= ano]
        return pd.concat(partes, ignore_index=True)

    def projetar_ano(
        self, ano: int, pib_indice: float, populacao: float, vendas_pc_ant: float, posse_ant: float
    ) -> None:
        """FRT-3: vendas do ano (população em milhões; v e p por habitante)."""
        c, g = self.cal, self.cal["vendas"]
        y = pib_indice * c["populacao_ano_base"] / populacao * c["pib_per_capita_relativo_2025"]
        alvo = g["k"] * math.exp(g["beta"] * (y - 1))
        lv = g["a"] + g["lambda"] * math.log(vendas_pc_ant) + g["c"] * (alvo - math.log(posse_ant))
        total = math.exp(lv) * populacao * 1e6
        self.projetadas[ano] = pd.DataFrame(
            [(ano, cat, comb, total * w) for (cat, comb), w in self.participacoes(ano).items()],
            columns=["ano", "categoria", "combustivel", "unidades"],
        )

    def estado(self, ano: int) -> tuple[pd.Series, pd.Series]:
        """Estoque e vendas do ano por combustível."""
        vend = self.vendas_ate(ano)
        v_ano = vend[vend.ano == ano].groupby("combustivel").unidades.sum()
        return estoque(vend, ano, self.curvas), v_ano.reindex(COMBUSTIVEIS, fill_value=0.0)


class Frota(Modulo):
    """Frota de veículos leves (FRT-1 a FRT-4), sobre `ModeloFrota`.

    Parâmetros: `calibracao` (YAML, bloco `frota`) e `vendas_historicas` (Parquet da Anfavea).
    Entradas: `vendas_leves` = `equacao` (padrão: vendas da Anfavea até o ano base da
    calibração, equação de posse depois) ou `realizadas` (vendas da Anfavea até o último ano
    com dado; para o teste retroativo condicional); `eletrificados_alvo`: participação dos
    eletrificados nas vendas de leves no ano alvo (padrão: a calibrada no PDE 2035);
    `ganho_eficiencia`: melhora dos carros novos, % ao ano (padrão: `ganho_referencia`).
    Com o parâmetro `calibracao_eletrificados` (fase 5), os eletrificados seguem FRT-6 a FRT-8, e a
    entrada `eletrificados` escolhe o ritmo: `referencia` (padrão), `lento`, `rapido` ou `parado`.
    """

    def preparar(self, anos: list[int]) -> None:
        cal = yaml.safe_load((self.raiz / self.p["calibracao"]).read_text("utf-8"))["frota"]
        hist = pd.read_parquet(Path(self.raiz) / self.p["vendas_historicas"])
        modo = self.entradas.get("vendas_leves") or "equacao"
        if modo not in ("equacao", "realizadas"):
            raise ValueError(f"vendas_leves deve ser 'equacao' ou 'realizadas': {modo}")
        ultimo = int(cal["ano_base"]) if modo == "equacao" else int(hist.ano.max())
        alvo = self.entradas.get("eletrificados_alvo")
        if "calibracao_eletrificados" in self.p:
            e_alvo = math.nan  # a FRT-6 dá todos os anos; se faltar um, o erro aparece
        else:
            e_alvo = float(alvo) if alvo not in (None, "") else float(cal["eletrificados_alvo"])
        self.modelo = ModeloFrota(cal, hist, ultimo, e_alvo)
        self.cal = cal
        self.eletr = None
        if "calibracao_eletrificados" in self.p:
            if alvo not in (None, ""):
                raise ValueError("eletrificados_alvo não vale na fase 5; use eletrificados")
            self._preparar_eletrificados(anos)
        tabela = pd.read_parquet(Path(self.raiz) / self.p["consumo_safra"])
        gasolina = tep_por_m3_gasolina_c(MISTURA_ENSAIO)
        energia = {"gasolina": gasolina, "flex": gasolina}
        energia |= dict.fromkeys(("etanol", "flex_etanol"), TEP_M3["etanol_hidratado"])
        self.consumo = ConsumoSafra(tabela, energia, ANO_BASE_CONSUMO)
        self.ganho_ref = float(self.p["ganho_referencia"]) / 100
        ganho = self.entradas.get("ganho_eficiencia")
        self.ganho = self.ganho_ref if ganho in (None, "") else float(ganho) / 100
        self.consumo_base = self.consumo.medias(
            self._otto(hist), ANO_BASE_CONSUMO, self.modelo.curvas, self._peso(), 0.0
        )

    def _preparar_eletrificados(self, anos: list[int]) -> None:
        arquivo = self.raiz / self.p["calibracao_eletrificados"]
        c = self.eletr = yaml.safe_load(arquivo.read_text("utf-8"))
        ritmo = str(self.entradas.get("eletrificados") or "referencia")
        opcoes = [*c["caminho"]["a"], "parado"]
        if ritmo not in opcoes:
            raise ValueError(f"eletrificados deve ser um de {opcoes}: {ritmo}")
        cam = c["caminho"]
        obs, u = cam["plugin"], cam["ultimo_observado"]
        a, b = (0.0, 0.0) if ritmo == "parado" else (cam["a"][ritmo], cam["b"])
        self.plugin = {**obs, **caminho_plugin(obs[u], u, max(*anos, u + 1), a, b)}
        self.partes = {}
        for t, serie in c["tecnologias"].items():
            for ano, v in serie.items():
                self.partes.setdefault(ano, {})[t] = v

    def _eletrificar(self, estado: VisaoEstado, ano: int) -> dict[str, float]:
        """FRT-6: parcela de cada tecnologia nas vendas do ano."""
        c = self.eletr
        p = self.plugin[ano]
        if ano > c["caminho"]["ultimo_observado"]:
            x = c["sensibilidade_gasolina"] * math.log(
                estado.valor("preco_consumidor", "BR", "gasolina_c") / c["preco_gasolina_ano_base"]
            )
            p = 1 / (1 + (1 - p) / p * math.exp(-x))
        if ano <= max(c["tecnologias"]["bev"]):
            total = p / (self.partes[ano]["bev"] + self.partes[ano]["phev"])
            parc = {t: v * total for t, v in self.partes[ano].items()}
        else:
            h = c["hibridos_no_resto"] * (1 - p)
            parc = {
                "bev": p * c["parte_bev"],
                "phev": p * (1 - c["parte_bev"]),
                "hev": h * c["parte_hev"],
                "mhev": h * (1 - c["parte_hev"]),
            }
        total = sum(parc.values())
        self.modelo.eletrificados[ano] = total
        self.partes[ano] = {t: v / total for t, v in parc.items()}
        return parc

    def _peso(self) -> float:
        return 1.0 if self.eletr else self.cal["peso_eletrificado"]

    def _otto(self, vendas: pd.DataFrame) -> pd.DataFrame:
        """FRT-7: vendas com os eletrificados no equivalente Otto (na fase 5)."""
        if not self.eletr:
            return vendas
        w = self.eletr["peso_otto"]
        pesos = {a: sum(w[t] * v for t, v in p.items()) for a, p in self.partes.items()}
        return vendas_otto(vendas, pesos)

    def _plugin(self, vendas: pd.DataFrame, ano: int) -> dict[str, tuple[float, float]]:
        """Frota e eletricidade (10³ tep, antes da escala do BEN) por tecnologia plug-in."""
        c = self.eletr
        v0 = vendas[vendas.combustivel == "eletrificado"]
        anos = np.clip(v0.ano.to_numpy(), min(self.partes), max(self.partes))
        sai = {}
        for t in ("bev", "phev"):
            v = v0.assign(unidades=v0.unidades * [self.partes[a][t] for a in anos])
            n, km = (
                float(estoque(v, ano, self.modelo.curvas, uso=u)["eletrificado"])
                for u in (False, True)
            )
            eletrico = c["eletrico_phev"] if t == "phev" else 1.0
            sai[t] = (n, km * eletrico * c["kwh_km"][t] / 1e9 * TWH_KTEP)
        return sai

    def _consumo(self, vendas: pd.DataFrame, ano: int) -> dict[str, float]:
        """FRT-5, em relação a 2025: frota e carros novos com o ganho da rodada, e a frota com o
        ganho de referência."""

        def indice(ganho):
            x = self.consumo.medias(
                self._otto(vendas), ano, self.modelo.curvas, self._peso(), ganho
            )
            return [a / b for a, b in zip(x, self.consumo_base, strict=True)]

        frota, novos = indice(self.ganho)
        ref = frota if self.ganho == self.ganho_ref else indice(self.ganho_ref)[0]
        return {"frota": frota, "novos": novos, "frota_referencia": ref}

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        m, c = self.modelo, self.cal
        parc = self._eletrificar(estado, ano) if self.eletr and ano >= m.ultimo else None
        if ano > m.ultimo:
            if estado.tem("frota_leve", "BR", "total", ano=ano - 1):
                pop_ant = estado.valor("populacao", "BR", ano=ano - 1) * 1e6
                v_ant = estado.valor("vendas_leves", "BR", "total", ano=ano - 1) / pop_ant
                p_ant = estado.valor("frota_leve", "BR", "total", ano=ano - 1) / pop_ant
            else:  # primeiro ano da rodada: o ano base da calibração
                v_ant, p_ant = c["vendas_por_habitante_ano_base"], c["posse_ano_base"]
            m.projetar_ano(
                ano,
                estado.valor("pib_indice", "BR"),
                estado.valor("populacao", "BR"),
                v_ant,
                p_ant,
            )
        n, v_ano = m.estado(ano)
        vendas = m.vendas_ate(ano)
        vo = self._otto(vendas)
        otto = otto_efetiva(estoque(vo, ano, m.curvas), self._peso())
        f, e = parcelas_uso(vo, ano, m.curvas, self._peso())
        linhas = [self.linha("frota_leve", "BR", float(n[k]), k) for k in COMBUSTIVEIS]
        linhas += [
            self.linha("frota_leve", "BR", float(n.sum()), "total"),
            self.linha("frota_leve", "BR", otto, "otto_efetiva"),
            self.linha("fracao_flex", "BR", f),
            self.linha("fracao_etanol_dedicado", "BR", e),
        ]
        linhas += [self.linha("vendas_leves", "BR", float(v_ano[k]), k) for k in COMBUSTIVEIS]
        linhas.append(self.linha("vendas_leves", "BR", float(v_ano.sum()), "total"))
        linhas += [
            self.linha("consumo_especifico", "BR", v, k)
            for k, v in self._consumo(vendas, ano).items()
        ]
        if parc:
            x = self._plugin(vendas, ano)
            base = sum(e for _, e in self._plugin(m.hist, int(c["ano_base"])).values())
            escala = self.eletr["eletricidade_ano_base"] / base
            linhas += [self.linha("vendas_eletrificados", "BR", v, k) for k, v in parc.items()]
            linhas.append(
                self.linha("vendas_eletrificados", "BR", parc["bev"] + parc["phev"], "plugin")
            )
            linhas += [self.linha("frota_eletrificada", "BR", k[0], t) for t, k in x.items()]
            linhas += [
                self.linha("eletricidade_veiculos", "BR", k[1] * escala, t) for t, k in x.items()
            ]
            total = sum(k[1] for k in x.values()) * escala
            linhas.append(self.linha("eletricidade_veiculos", "BR", total, "total"))
        return pd.DataFrame(linhas)
