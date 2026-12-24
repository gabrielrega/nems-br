"""Monta a base do módulo macro (MAM-BR): contas nacionais, demografia e PIB das edições do PDE.

Grava em dados/base/macro/:
  contas.parquet            IBGE, contas trimestrais: volume (média 1995 = 100) e valores correntes
                            por setor e componente da demanda, anual
  pib_longo.parquet         BCB, série 7326: crescimento do PIB desde 1963, %
  populacao_idade.parquet   IBGE: revisão 2018 (SIDRA, 2000–2060) e revisão 2024 (Anuário
                            Estatístico, 2010–2026) por grupo de cinco anos, pessoas
  vti_industria.parquet     IBGE, PIA: valor da transformação industrial do petróleo e do refino
  pde_pib.parquet           crescimento do PIB previsto em cada edição do PDE, % ao ano

    python scripts/montar_base_macro.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from montar_base_precos import baixar, registrar  # noqa: E402

from nemsbr.mam.demografia import GRUPOS  # noqa: E402

PASTA = RAIZ / "dados/base/macro"
SIDRA = "https://apisidra.ibge.gov.br/values/t"
IDADES = (
    "93070,93084,93085,93086,93087,93088,93089,93090,93091,93092,93093,93094,93095,93096,93097,"
    "93098,49108,49109,49110"
)
FONTES = {
    "ibge_contas_volume": {
        "url": f"{SIDRA}/1620/n1/all/v/583/p/all/c11255/all",
        "arquivo": "contas_volume.json",
        "uso": "índice de volume trimestral por setor e componente da demanda (SIDRA 1620)",
    },
    "ibge_contas_correntes": {
        "url": f"{SIDRA}/1846/n1/all/v/585/p/all/c11255/all",
        "arquivo": "contas_correntes.json",
        "uso": "valores correntes por setor e componente da demanda (SIDRA 1846)",
    },
    "ibge_populacao_idade_2018": {
        "url": f"{SIDRA}/7358/n1/all/v/606/p/all/c2/6794/c287/{IDADES}/c1933/all",
        "arquivo": "populacao_idade_2018.json",
        "uso": "projeção da população por idade, revisão 2018 (SIDRA 7358): sobrevivência",
    },
    "ibge_pia_vti": {
        "url": f"{SIDRA}/7238/n1/all/v/811/p/all/c12762/116880,116884,116906,116910,117042",
        "arquivo": "pia_vti.json",
        "uso": "valor da transformação industrial, unidades locais (SIDRA 7238, PIA)",
    },
    "bcb_pib_longo": {
        "url": "https://api.bcb.gov.br/dados/serie/bcdata.sgs.7326/dados?formato=json",
        "arquivo": "pib_longo.json",
        "uso": "crescimento do PIB em volume, % ao ano (SGS 7326)",
    },
}
SETORES = {
    "Agropecuária - total": "agropecuaria",
    "Indústrias extrativas": "extrativa",
    "Indústrias de transformação": "transformacao",
    "Eletricidade e gás, água, esgoto, atividades de gestão de resíduos": "eletricidade",
    "Construção": "construcao",
    "Serviços - total": "servicos",
    "Impostos líquidos sobre produtos": "impostos",
    "PIB a preços de mercado": "pib",
    "Formação bruta de capital fixo": "investimento",
}
ATIVIDADES_PIA = {
    "116880": "extrativa",
    "116884": "petroleo_gas",
    "116906": "apoio_petroleo_gas",
    "116910": "transformacao",
    "117042": "refino",
}
# Anuário Estatístico do Brasil 2024, tabela 2.1.1.3 (projeção, revisão 2024), em 1º de julho:
# https://anuario.ibge.gov.br/images/aeb/2024/s2/2_pdf/s2t1103.pdf. A soma dos grupos é conferida
# com o total publicado.
ANOS_2024 = range(2010, 2027, 2)
TOTAL_2024 = [
    194749329, 197670620, 200811131, 203871925, 206529038,
    209164889, 210862983, 212583750, 214211951,
]  # fmt: skip
IDADE_2024 = [
    [14926565, 14645770, 14577213, 14705019, 14636517, 14349330, 13820837, 13017992, 12380087],
    [16004125, 15491395, 15057076, 14662314, 14518069, 14609239, 14588148, 14531027, 14048266],
    [17190853, 16826125, 16271685, 15735526, 15246274, 14830142, 14575329, 14505688, 14632529],
    [17259413, 17229588, 17167306, 16928752, 16442716, 15893053, 15402409, 14971635, 14593065],
    [17342029, 16972759, 16881653, 16881225, 16789776, 16702146, 16396616, 15865912, 15386894],
    [17495165, 17368088, 17083824, 16709087, 16458030, 16444118, 16468095, 16412695, 16244651],
    [16070561, 16743841, 17093629, 17130841, 16923303, 16568380, 16272969, 16173530, 16207685],
    [14030008, 14570747, 15368951, 16193758, 16704948, 16894066, 16815501, 16535067, 16189365],
    [13050194, 13277609, 13595209, 14044561, 14716637, 15573832, 16252122, 16599453, 16654269],
    [12011024, 12411080, 12683653, 12900047, 13180984, 13551797, 14076325, 14865387, 15686255],
    [10282765, 10879624, 11438105, 11913912, 12250934, 12479823, 12689175, 13013766, 13465180],
    [8368585, 8980511, 9594131, 10195495, 10771332, 11289520, 11640958, 11921981, 12153576],
    [6506111, 7058626, 7628290, 8216199, 8811121, 9393944, 9914466, 10456033, 10923586],
    [4834001, 5243714, 5744488, 6263777, 6792471, 7327104, 7821332, 8389270, 8958732],
    [3751073, 3937151, 4149327, 4473831, 4906761, 5371619, 5784463, 6269517, 6785580],
    [2638919, 2829303, 3039228, 3222678, 3390210, 3617077, 3903952, 4303589, 4718085],
    [2987938, 3204689, 3437363, 3694903, 3988955, 4269699, 4440286, 4751208, 5184146],
]
# Crescimento do PIB no cenário de referência de cada edição: (primeiro ano, último ano, % ao ano).
# 2019 a 2024: tabela dos indicadores econômicos do relatório final (períodos de cinco anos). De
# 2026 em diante: média da década no relatório ou no caderno de economia.
PDE_PIB = {
    2019: [(2010, 2014, 5.2), (2015, 2019, 5.0)],
    2020: [(2011, 2015, 5.0), (2016, 2020, 5.0)],
    2021: [(2012, 2016, 4.4), (2017, 2021, 5.0)],
    2022: [(2013, 2017, 4.5), (2018, 2022, 5.0)],
    2023: [(2014, 2018, 4.1), (2019, 2023, 4.5)],
    2024: [(2015, 2019, 1.8), (2020, 2024, 4.5)],
    2026: [(2017, 2026, 2.5)],
    2027: [(2018, 2027, 2.8)],
    2029: [(2020, 2029, 2.9)],
    2030: [(2021, 2030, 2.9)],
    2031: [(2022, 2031, 2.9)],
    2032: [(2023, 2032, 2.7)],
    2034: [(2025, 2034, 2.8)],
}


def _ler(caminho: Path) -> list[dict]:
    return [r for r in json.loads(caminho.read_text("utf-8"))[1:] if r["V"][-1:].isdigit()]


def _anual(caminho: Path, medida: str, funcao: str) -> pd.DataFrame:
    d = pd.DataFrame(
        [(int(r["D3C"][:4]), SETORES.get(r["D4N"]), float(r["V"])) for r in _ler(caminho)],
        columns=["ano", "setor", "valor"],
    ).dropna()
    g = d.groupby(["ano", "setor"])["valor"]
    out = g.agg(funcao)[g.count() == 4].reset_index()  # só anos completos
    if set(out.setor) != set(SETORES.values()):
        raise SystemExit(
            f"contas nacionais sem os setores {set(SETORES.values()) - set(out.setor)}"
        )
    return out.assign(medida=medida)


def populacao_idade(caminho: Path) -> pd.DataFrame:
    a = pd.DataFrame(
        [(int(r["D6N"]), r["D5N"], float(r["V"])) for r in _ler(caminho)],
        columns=["ano", "idade", "pessoas"],
    )
    a.loc[~a.idade.isin(GRUPOS), "idade"] = GRUPOS[-1]  # 80 a 84, 85 a 89 e 90 ou mais
    a = a.groupby(["ano", "idade"], as_index=False)["pessoas"].sum().assign(revisao=2018)
    t = pd.DataFrame(IDADE_2024, index=GRUPOS, columns=ANOS_2024)
    dif = t.sum() - TOTAL_2024
    if dif.abs().max() > 10:
        raise SystemExit(f"revisão 2024: os grupos não somam o total:\n{dif}")
    b = t.stack().rename_axis(["idade", "ano"]).rename("pessoas").reset_index()
    return pd.concat([a, b.assign(revisao=2024)], ignore_index=True)[
        ["revisao", "ano", "idade", "pessoas"]
    ]


def main() -> int:
    arq = baixar(FONTES, RAIZ / "build/fontes/macro")
    PASTA.mkdir(parents=True, exist_ok=True)
    pd.concat(
        [
            _anual(arq["ibge_contas_volume"], "volume", "mean"),
            _anual(arq["ibge_contas_correntes"], "corrente", "sum"),
        ]
    ).to_parquet(PASTA / "contas.parquet", index=False)
    longo = json.loads(arq["bcb_pib_longo"].read_text("utf-8"))
    pd.DataFrame(
        [(int(r["data"][-4:]), float(r["valor"])) for r in longo], columns=["ano", "taxa"]
    ).to_parquet(PASTA / "pib_longo.parquet", index=False)
    populacao_idade(arq["ibge_populacao_idade_2018"]).to_parquet(
        PASTA / "populacao_idade.parquet", index=False
    )
    pd.DataFrame(
        [
            (int(r["D3N"]), ATIVIDADES_PIA[r["D4C"]], float(r["V"]))
            for r in _ler(arq["ibge_pia_vti"])
        ],
        columns=["ano", "atividade", "mil_reais"],
    ).to_parquet(PASTA / "vti_industria.parquet", index=False)
    pd.DataFrame(
        [(e, *p) for e, ps in PDE_PIB.items() for p in ps],
        columns=["edicao", "inicio", "fim", "taxa"],
    ).to_parquet(PASTA / "pde_pib.parquet", index=False)
    registrar(arq, FONTES, "# Entradas do módulo macro: scripts/montar_base_macro.py.\n")
    for p in sorted(PASTA.glob("*.parquet")):
        print(p.name, pd.read_parquet(p).shape)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
