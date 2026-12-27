"""NEMS-BR e WHAM na mesma rodada, nos dois sentidos (WHM-17 a WHM-25).

Do NEMS-BR ao WHAM: o Brent, a produção de petróleo, a oferta nacional e a demanda de gás e a
demanda de derivados do Brasil. Do WHAM ao NEMS-BR: a margem do refino mundial, que se soma ao preço
FOB dos derivados. O resto do mundo são os casos do IEO2023, interpolados para o Brent da rodada.
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd
import yaml

from nemsbr.iem.modulo import IEMBR
from nemsbr.precos.modulos import PrecosEnergia, preco_mundial
from nemsbr.tdm.constantes import BBL_POR_M3
from nucleo.modulo import VisaoEstado

from . import mundo, wham, wham_entradas
from .w3 import criar as criar_w3
from .wham_modulo import BCFD_POR_MM3D, PRODUTOS_DEMANDA, Wham, precos_ieo

BASE = 2025
REFINO_BRASIL = "ref_BRZ"
MBD_POR_MIL_M3 = BBL_POR_M3 / 365 / 1000
# produto do WHAM: produtos do NEMS-BR. O coque fica fora: o WHAM não o transporta.
PRODUTOS_BR = {
    "gasoline": ["gasolina_a"],
    "distillate": ["oleo_diesel"],
    "lpg_rf": ["glp"],
    "kerojet": ["querosene_de_aviacao"],
    "resid": ["oleo_combustivel"],
    "pet_other_x": ["nafta", "solvente"],
    "pet_seq": ["asfalto", "lubrificante", "parafina"],
}
# A EIA conta como demanda do Brasil o que abastece navios e aviões em rota internacional; no
# NEMS-BR, isso está na exportação. O que a EIA tem a mais no primeiro ano volta para a demanda.
ROTA_INTERNACIONAL = ("kerojet", "resid")
# parte da demanda da EIA que o NEMS-BR não tem (outros derivados do refino): fica constante
SO_NA_EIA = ("pet_other_x",)
FOLGA_PRESO = 0.05  # a mesma, depois que o ano alterna entre duas soluções
TOLERANCIA = 2e-4  # entradas do Brasil que mudam menos que isso não refazem o ano


def valores(brasil: dict[str, float], refino: wham_entradas.RefinoBrasil) -> list[float]:
    return [
        *brasil.values(),
        refino.petroleo_nacional,
        refino.petroleo_importado,
        *refino.exportacao.values(),
        *refino.importacao.values(),
    ]


def mudou(chave: np.ndarray, antes, velho: tuple | None, tolerancia: float = TOLERANCIA) -> bool:
    """Se as entradas do ano mudaram o bastante para resolver de novo."""
    if velho is None or velho[1] is not antes:
        return True
    folga = tolerancia * np.abs(velho[0]) + 1e-6
    return bool(np.any(np.abs(chave - velho[0]) > folga))


class Margens:
    """WHM-24: o LP troca de rota com mudanças mínimas nas entradas do Brasil, e a margem do refino
    pode alternar entre dois valores sem fim. Quando alterna, o ano fica com a média dos dois e só é
    refeito se as entradas mudarem mais de 5%."""

    def __init__(self):
        self.vistas: dict[int, tuple[object, list[float]]] = {}

    def tolerancia(self, ano: int, antes) -> float:
        velho, m = self.vistas.get(ano, (None, []))
        return FOLGA_PRESO if velho is antes and self.alterna(m) else TOLERANCIA

    @staticmethod
    def alterna(m: list[float]) -> bool:
        if len(m) < 4:
            return False
        a, b, c, d = m[-4:]
        return abs(a - c) < 1e-3 and abs(b - d) < 1e-3 and abs(c - d) > 1e-3

    def registrar(self, ano: int, antes, linhas: list[dict]) -> None:
        """Guarda a margem e, se ela alterna, troca a das `linhas` pela média."""
        velho, m = self.vistas.get(ano, (None, []))
        if velho is not antes:
            m = []
        linha = next(x for x in linhas if x["variavel"] == "wham_margem_refino")
        m = [*m, float(linha["valor"])]
        self.vistas[ano] = (antes, m)
        if self.alterna(m):
            linha["valor"] = (m[-1] + m[-2]) / 2


class WhamLigado(Wham):
    def preparar(self, anos: list[int]) -> None:
        ultimo = max(anos)
        todos = list(range(2021, ultimo + 1))
        self.fator = 1.0
        self.margens = Margens()
        super().preparar(anos)
        self.casos = {
            c: wham_entradas.carregar(self.raiz, self.dados, todos, c) for c in ("R", "HP", "LP")
        }
        self.w3 = criar_w3(self.raiz, self.entradas)  # None com a W3 desligada
        self.pronto = mundo.Pronto(self.raiz) if self.w3 is None else None
        self.populacao = mundo.populacao(self.raiz)
        self.carvao: dict[int, np.ndarray] = {}
        ipc = pd.read_parquet(self.raiz / "dados/base/eua/cpi_anual.parquet")
        ipc = ipc.set_index("ano").valor
        self.conversao = float(ipc[2025] / ipc[2015])
        if self.w3 is not None:
            self.w3.dolar = self.conversao
        cal = yaml.safe_load((self.raiz / self.p["calibracao_reservas"]).read_text("utf-8"))
        self.brent_base = float(cal["brent_historico"][BASE])
        self.gas_mundial = preco_mundial(self.entradas, "gas_mundial")
        self.primeiro = min(anos)
        if self.primeiro != BASE + 1:
            raise ValueError(f"{self.nome}: a rodada precisa começar em {BASE + 1}")
        # de 2022 a 2025: o mundo do IEO2023, com o Brent e a produção do Brasil observados em 2025
        if self.w3 is not None:
            for a in range(2022, BASE):
                self.w3.resolver(a, "HP", 0.0)
        e = self._mundo(BASE, cal["brent_historico"][BASE])
        e = replace(
            e,
            brasil={
                BASE: (
                    cal["producao_observada"][BASE] / 1000,
                    cal["gas_observado"][BASE] * BCFD_POR_MM3D,
                )
            },
        )
        antes = None
        for a in range(2022, BASE + 1):
            antes = wham.resolver_passadas(self.dados, e, a, wham.demanda_do_ano(e, a), antes)
            self.passadas[a] = antes
        if self.w3 is not None:
            self._informar_gas(e, antes.resultado)
        self.margem_base = wham.margem_refino_mundial(self.dados, e, antes.resultado, REFINO_BRASIL)

    def _brent_do_gas(self, ano: int, brent_2025: float) -> float:
        """WHM-25: o gás de fora dos EUA e do México parte do preço da EIA em 2025 e segue o Brent
        da rodada, como o GNL importado no NEMS-BR (PRE-1), vezes a entrada `gas_mundial`."""
        nivel = float(self.casos["R"].brent_gas[BASE])
        if ano <= BASE:
            return float(self.casos["R"].brent_gas[ano])
        return nivel * brent_2025 / self.brent_base * self.gas_mundial

    def _mundo(self, ano: int, brent_2025: float) -> wham_entradas.Entradas:
        b = brent_2025 / self.conversao
        e = wham_entradas.interpolar(self.casos, pd.Series({ano: b}))
        gas = e.brent_gas.astype(float).copy()
        gas.loc[ano] = self._brent_do_gas(ano, brent_2025)
        e = replace(e, brent_gas=gas)
        if self.w3 is None:
            return e
        return self.w3.ajustar(e, ano, *wham_entradas.peso_do_preco(self.casos, ano, b))

    def _a_mais_na_eia(self, estado: VisaoEstado, c: str) -> float:
        """Demanda do Brasil que a EIA tem a mais que o NEMS-BR no primeiro ano da rodada."""
        eia = self.casos["R"].demanda
        eia = eia[(eia.ieo == "BRZ") & (eia.ano == self.primeiro) & (eia.produto == c)].valor
        nems = sum(
            estado.valor("derivados_demanda", "BR", p, ano=self.primeiro) for p in PRODUTOS_BR[c]
        )
        return max(float(eia.iloc[0]) - nems * MBD_POR_MIL_M3, 0.0)

    def _brasil(self, estado: VisaoEstado) -> tuple[dict[str, float], wham_entradas.RefinoBrasil]:
        """Demanda, refino e comércio de derivados do Brasil, nas definições do WHAM (WHM-23)."""

        def comercio(produtos: list[str], op: str) -> float:
            return sum(estado.valor("comercio_volume", "BR", f"{p}_{op}") for p in produtos) / 1000

        dem, exp, imp = {}, {}, {}
        for c, ps in PRODUTOS_BR.items():
            dem[c] = sum(estado.valor("derivados_demanda", "BR", p) for p in ps) * MBD_POR_MIL_M3
            exp[c], imp[c] = comercio(ps, "exportacao"), comercio(ps, "importacao")
            if c in ROTA_INTERNACIONAL:
                rota = min(self._a_mais_na_eia(estado, c), exp[c])
                dem[c] += rota
                exp[c] -= rota
            elif c in SO_NA_EIA:
                dem[c] += self._a_mais_na_eia(estado, c)
        dem["natgas"] = estado.valor("gas_demanda", "BR") * BCFD_POR_MM3D
        nacional = estado.valor("producao_petroleo", "BR") / 1000 - comercio(
            ["petroleo"], "exportacao"
        )
        return dem, wham_entradas.RefinoBrasil(
            petroleo_nacional=nacional,
            petroleo_importado=comercio(["petroleo"], "importacao"),
            exportacao=exp,
            importacao=imp,
        )

    def _oferta_brasil(self, estado: VisaoEstado) -> tuple[float, float]:
        return (
            estado.valor("producao_petroleo", "BR") / 1000,
            estado.valor("gas_oferta", "BR", "nacional") * BCFD_POR_MM3D,
        )

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        brent = estado.valor("brent", "MUNDO")
        (brasil, refino), oferta = self._brasil(estado), self._oferta_brasil(estado)
        chave = np.array([brent, *valores(brasil, refino), *oferta])
        antes = self.passadas[ano - 1]
        velho = self.usadas.get(ano)
        if mudou(chave, antes, velho, self.margens.tolerancia(ano, antes)):
            passadas, e, ieo = self._resolver(ano, brent, brasil, refino, oferta, antes)
            self.passadas[ano] = passadas
            linhas = self._linhas_ligadas(ano, passadas, e, ieo)
            self.margens.registrar(ano, antes, linhas)
            self.usadas[ano] = (chave, antes, linhas)
        return pd.DataFrame(self.usadas[ano][2] + self._carvao(estado, ano))

    def _carvao(self, estado: VisaoEstado, ano: int) -> list[dict]:
        """O comércio de carvão muda com o do Brasil, sem refazer o ano do WHAM."""
        base = self.carvao[ano]
        imp = base[2, mundo.BRASIL]  # na primeira passada do ano, a da EIA
        if estado.tem("weps_mundo_carvao", "BRZ", "mundo_imp"):
            imp = estado.valor("weps_mundo_carvao", "BRZ", "mundo_imp")
        novo = mundo.trocar_brasil_no_carvao(base, imp)
        return [self.linha(*x) for x in mundo.linhas_carvao(novo)]

    def _informar_gas(self, e: wham_entradas.Entradas, res: wham.Resultado) -> None:
        """W3-13: o preço do gás do ano vai para a demanda dos anos seguintes."""
        finais = wham.precos_finais(
            self.dados, wham.precos_atacado(self.dados, e, res), self.ajuste
        )
        gas = {r: p for (r, c), p in precos_ieo(e, finais).items() if c == "natgas"}
        peso = wham_entradas.peso_do_preco(self.casos, res.ano, float(e.brent[res.ano]))
        self.w3.informar_gas(res.ano, gas, *peso)

    def _balanco(self, ano: int, brent: float) -> list[dict]:
        """As 15 regiões de fora no Brent da rodada (US$ de 2015), com ou sem a W3."""
        peso = wham_entradas.peso_do_preco(self.casos, ano, brent)
        if self.w3 is None:
            x = self.pronto.ano(ano, *peso)
        else:
            self.w3.resolver(ano, *peso)  # na busca do Brent, o último resolvido pode ser outro
            x = self.w3.balanco(ano)
        self.carvao[ano] = x["carvao"]
        fonte = self.pronto if self.w3 is None else self.w3
        linhas = mundo.linhas(x, self.populacao[ano])
        linhas.append(("weps_carvao_preco", "MUNDO", fonte.preco_carvao(ano, *peso), "total"))
        if self.w3 is not None:
            linhas += self.w3.eletricos(ano)
        return [self.linha(*y) for y in linhas]

    def _resolver(self, ano, brent, brasil, refino, oferta, antes):
        """O WHAM de um ano com o Brent (US$ de 2025) e o Brasil dados."""
        e = replace(
            self._mundo(ano, brent),
            brasil={ano: oferta},
            gas_refino_brasil_na_demanda=True,
            refino_brasil={ano: refino} if self.p.get("refino") == "nems_br" else None,
        )
        x = e.demanda[(e.demanda.ano == ano) & e.demanda.produto.isin(PRODUTOS_DEMANDA)]
        ieo = dict(zip(zip(x.ieo, x.produto, strict=True), x.valor, strict=True))
        ieo |= {("BRZ", c): v for c, v in brasil.items()}
        dem = wham.repartir_demanda(e, ieo)
        return wham.resolver_passadas(self.dados, e, ano, dem, antes, self.problemas), e, ieo

    def _linhas_ligadas(self, ano, passadas, e, ieo) -> list[dict]:
        res = passadas.resultado
        margem = wham.margem_refino_mundial(self.dados, e, res, REFINO_BRASIL)
        linhas = self.linhas(e, res)
        linhas.append(self.linha("weps_brent", "MUNDO", float(e.brent[ano])))
        linhas.append(
            self.linha("wham_margem_refino", "MUNDO", (margem - self.margem_base) * self.conversao)
        )
        linhas += [self.linha("weps_wham_demanda", i, v, c) for (i, c), v in ieo.items()]
        if self.w3 is not None:
            self._informar_gas(e, res)
        falta = sum(v for k, v in res.folgas.items() if k.startswith("falta"))
        linhas.append(self.linha("wham_demanda_nao_atendida", "MUNDO", falta))
        return linhas + self._balanco(ano, float(e.brent[ano]))


class IEMLigado(IEMBR):
    """IEM-14 com a margem do WHAM (WHM-20): P = k · Brent + ΔM, com ΔM em relação a 2025."""

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        d = super().rodar(estado, ano)
        anterior = estado.valor("wham_margem_refino", "MUNDO", ano=ano - 1, padrao=0.0)
        margem = estado.valor("wham_margem_refino", "MUNDO", padrao=anterior)
        d.loc[d.variavel == "iem_preco_derivado", "valor"] += margem
        return d


class PrecosLigados(PrecosEnergia):
    """PRE-5 com a trajetória do preço mundial do carvão da EIA (WHM-26)."""

    def _carvao(self, estado: VisaoEstado) -> float:
        anterior = estado.valor("weps_carvao_preco", "MUNDO", ano=estado.ano - 1, padrao=1.0)
        return estado.valor("weps_carvao_preco", "MUNDO", padrao=anterior)
