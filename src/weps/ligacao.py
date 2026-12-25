"""NEMS-BR e WHAM na mesma rodada, nos dois sentidos (WHM-17 a WHM-20).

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
from nemsbr.tdm.constantes import BBL_POR_M3
from nucleo.modulo import VisaoEstado

from . import wham, wham_entradas
from .wham_modulo import BCFD_POR_MM3D, PRODUTOS_DEMANDA, Wham

BASE = 2025
REFINO_BRASIL = "ref_CSA"  # o WHAM não separa o Brasil no refino: é a América do Sul e Central
MBD_POR_MIL_M3 = BBL_POR_M3 / 365 / 1000
# mesma definição nos dois modelos (derivado de petróleo, sem o biocombustível): entra o nível
NIVEL = {"gasoline": ["gasolina_a"], "distillate": ["oleo_diesel"], "lpg_rf": ["glp"]}
# definições diferentes (a da EIA inclui navios e aviões em rota internacional): entra a variação
INDICE = {
    "kerojet": ["querosene_de_aviacao"],
    "resid": ["oleo_combustivel"],
    "pet_other_x": ["nafta", "solvente"],
    "pet_seq": ["asfalto", "lubrificante", "parafina"],
}
TOLERANCIA = 2e-4  # entradas do Brasil que mudam menos que isso não refazem o ano


class WhamLigado(Wham):
    def preparar(self, anos: list[int]) -> None:
        ultimo = max(anos)
        todos = list(range(2021, ultimo + 1))
        self.fator = 1.0
        super().preparar(anos)
        self.casos = {
            c: wham_entradas.carregar(self.raiz, self.dados, todos, c) for c in ("R", "HP", "LP")
        }
        ipc = pd.read_parquet(self.raiz / "dados/base/eua/cpi_anual.parquet")
        ipc = ipc.set_index("ano").valor
        self.conversao = float(ipc[2025] / ipc[2015])
        cal = yaml.safe_load((self.raiz / self.p["calibracao_reservas"]).read_text("utf-8"))
        self.primeiro = min(anos)
        if self.primeiro != BASE + 1:
            raise ValueError(f"{self.nome}: a rodada precisa começar em {BASE + 1}")
        # de 2022 a 2025: o mundo do IEO2023, com o Brent e a produção do Brasil observados em 2025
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
        self.margem_base = wham.margem_refino_mundial(self.dados, e, antes.resultado, REFINO_BRASIL)
        self.indices: dict[str, float] = {}

    def _mundo(self, ano: int, brent_2025: float) -> wham_entradas.Entradas:
        b = pd.Series({ano: brent_2025 / self.conversao})
        return wham_entradas.interpolar(self.casos, b)

    def _demanda_brasil(self, estado: VisaoEstado, ano: int) -> dict[str, float]:
        def mil_m3(produtos: list[str], a: int) -> float:
            return sum(estado.valor("derivados_demanda", "BR", p, ano=a) for p in produtos)

        x = {c: mil_m3(ps, ano) * MBD_POR_MIL_M3 for c, ps in NIVEL.items()}
        eia = self.casos["R"].demanda
        eia = eia[(eia.ieo == "BRZ") & (eia.ano == self.primeiro)].set_index("produto").valor
        for c, ps in INDICE.items():
            x[c] = float(eia[c]) * mil_m3(ps, ano) / mil_m3(ps, self.primeiro)
        x["natgas"] = estado.valor("gas_demanda", "BR") * BCFD_POR_MM3D
        return x

    def _oferta_brasil(self, estado: VisaoEstado) -> tuple[float, float]:
        return (
            estado.valor("producao_petroleo", "BR") / 1000,
            estado.valor("gas_oferta", "BR", "nacional") * BCFD_POR_MM3D,
        )

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        brent = estado.valor("brent", "MUNDO")
        brasil, oferta = self._demanda_brasil(estado, ano), self._oferta_brasil(estado)
        chave = np.array([brent, *brasil.values(), *oferta])
        antes = self.passadas[ano - 1]
        velho = self.usadas.get(ano)
        igual = (
            velho is not None
            and velho[1] is antes
            and np.all(np.abs(chave - velho[0]) <= TOLERANCIA * np.abs(velho[0]))
        )
        if not igual:
            passadas, e, ieo = self._resolver(ano, brent, brasil, oferta, antes)
            self.passadas[ano] = passadas
            self.usadas[ano] = (chave, antes, self._linhas_ligadas(ano, passadas, e, ieo))
        return pd.DataFrame(self.usadas[ano][2])

    def _resolver(self, ano, brent, brasil, oferta, antes):
        """O WHAM de um ano com o Brent (US$ de 2025) e o Brasil dados."""
        e = replace(self._mundo(ano, brent), brasil={ano: oferta})
        x = e.demanda[(e.demanda.ano == ano) & e.demanda.produto.isin(PRODUTOS_DEMANDA)]
        ieo = dict(zip(zip(x.ieo, x.produto, strict=True), x.valor, strict=True))
        ieo |= {("BRZ", c): v for c, v in brasil.items()}
        dem = wham.repartir_demanda(e, ieo)
        return wham.resolver_passadas(self.dados, e, ano, dem, antes), e, ieo

    def _linhas_ligadas(self, ano, passadas, e, ieo) -> list[dict]:
        res = passadas.resultado
        margem = wham.margem_refino_mundial(self.dados, e, res, REFINO_BRASIL)
        linhas = self.linhas(e, res)
        linhas.append(self.linha("weps_brent", "MUNDO", float(e.brent[ano])))
        linhas.append(
            self.linha("wham_margem_refino", "MUNDO", (margem - self.margem_base) * self.conversao)
        )
        linhas += [self.linha("weps_wham_demanda", i, v, c) for (i, c), v in ieo.items()]
        falta = sum(v for k, v in res.folgas.items() if k.startswith("falta"))
        linhas.append(self.linha("wham_demanda_nao_atendida", "MUNDO", falta))
        return linhas


class IEMLigado(IEMBR):
    """IEM-14 com a margem do WHAM (WHM-20): P = k · Brent + ΔM, com ΔM em relação a 2025."""

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        d = super().rodar(estado, ano)
        anterior = estado.valor("wham_margem_refino", "MUNDO", ano=ano - 1, padrao=0.0)
        margem = estado.valor("wham_margem_refino", "MUNDO", padrao=anterior)
        d.loc[d.variavel == "iem_preco_derivado", "valor"] += margem
        return d
