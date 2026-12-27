"""Monta as previsões de petróleo e gás das edições passadas do PDE (teste retroativo, etapa 5.3).

O E&P do modelo segue o PDE. Para testá-lo com o que se sabia na época, junta a produção de petróleo
e de gás natural das edições de 2019 a 2034 (por classe de recurso, onde a edição publica) e o Brent
suposto nas edições de 2019, 2021 e 2024. Grava:

  dados/base/pde_edicoes/producao.parquet   edicao, produto, classe, ano, valor. Petróleo em milhões
                                            de b/d; gás bruto e líquido em milhões de m³/d
  dados/base/pde_edicoes/brent.parquet      edicao, ano, valor em US$/b de maio do ano `moeda`
  dados/base/eua/cpi_anual.parquet          índice de preços ao consumidor dos EUA (média do ano)

e registra as fontes em dados/base/fontes.yaml. Baixa cerca de 240 MB na primeira vez (guardados em
build/fontes/pde_edicoes) e precisa do PyMuPDF (`pip install -e .[dev]`).

    python scripts/montar_base_pde_ep.py
"""

from __future__ import annotations

import sys
from pathlib import Path
from urllib.parse import quote

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from montar_base_precos import baixar, registrar  # noqa: E402

from nemsbr.hsm import edicoes as ed  # noqa: E402

URL = (
    "https://www.epe.gov.br/sites-pt/publicacoes-dados-abertos/publicacoes/PublicacoesArquivos/"
    "publicacao-"
)
CADERNO = "Caderno de Previsão {} Produção de Petróleo e Gás Natural"
ARQUIVOS = {
    2019: "52/topico-89/Relatório Final do PDE 2019.pdf",
    2020: "51/topico-88/Relatório Final do PDE 2020.pdf",
    2021: "50/topico-87/Relatório Final do PDE 2021.pdf",
    2022: "49/topico-86/Relatório Final do PDE 2022.pdf",
    2023: "47/topico-85/Relatório Final do PDE 2023.pdf",
    2024: "45/topico-79/Relatório Final do PDE 2024.pdf",
    2026: "40/topico-71/Cap5_Dados.xlsx",
    2027: "332/topico-427/05 Produção Petróleo e Gás Natural.xlsx",
    2029: "423/topico-484/05 Produção Petróleo e Gás Natural.xlsm",
    2030: f"490/topico-522/{CADERNO.format('de')}_final.pdf",
    2031: f"607/topico-591/{CADERNO.format('da')} - PDE 2031.pdf",
    2032: f"689/topico-640/{CADERNO.format('da')} - PDE 2032_20set22.pdf",
    2034: "804/topico-709/Caderno de Previsão da Produção - PDE 2034_padrão_V6.pdf",
}
# (página do PDF a partir de zero, título da tabela)
TABELAS = {
    "petroleo": {
        2019: (162, "Tabela 109"),
        2020: (167, "Tabela 111"),
        2021: (202, "Tabela 106"),
        2022: (207, "Tabela 104"),
        2023: (193, "Tabela 103"),
        2024: (243, "Tabela 102"),
    },
    "gas_bruto": {
        2019: (163, "Tabela 110"),
        2020: (168, "Tabela 112"),
        2021: (203, "Tabela 107"),
        2022: (208, "Tabela 105"),
    },
    "gas_liquido": {
        2019: (164, "Tabela 112"),
        2020: (169, "Tabela 114"),
        2021: (205, "Tabela 109"),
        2022: (209, "Tabela 107"),
        2023: (196, "Tabela 107"),
        2024: (246, "Tabela 106"),
    },
}
ABAS = {
    "petroleo": {2026: "Gráfico 50", 2027: "Gráfico 5-1", 2029: "Gráfico 5-1"},
    "gas_liquido": {2026: "Gráfico 52", 2027: "Gráfico 5-3", 2029: "Gráfico 5-4"},
}
# Edições só com gráfico: (página, primeiro e último valor da curva)
GRAFICOS = {
    "petroleo": {
        2030: (6, (3.26, 5.26)),
        2031: (7, (3.13, 5.17)),
        2032: (8, (3.0, 4.9)),
        2034: (15, (3.6, 4.4)),
    },
    "gas_liquido": {
        2030: (27, (72.7, 140.3)),
        2031: (25, (63.9, 136.2)),
        2032: (26, (68.0, 134.0)),
        2034: (34, (68.0, 134.0)),
    },
}
BRENT = {
    2019: (173, "Tabela 125", 2008),
    2021: (215, "Tabela 119", 2011),
    2024: (270, "Tabela 122", 2014),
}
PRIMEIRO_ANO = {2030: 2021, 2031: 2021, 2032: 2022, 2034: 2024}  # nas outras, edição − 9
# No PDE 2023, as classes do gás líquido de 2018 somam 0,34 a menos que o total publicado.
TOLERANCIA = {"petroleo": 0.003, "gas_bruto": 0.01, "gas_liquido": 0.35}
FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv"
FONTES = {
    f"pde{e}_ep": {
        "url": URL + quote(c),
        "arquivo": f"pde{e}{Path(c).suffix}",
        "uso": f"PDE {e}: previsão da produção de petróleo e gás natural"
        + (" e do Brent" if e in BRENT else ""),
    }
    for e, c in ARQUIVOS.items()
} | {
    "fred_cpi_eua": {
        "url": f"{FRED}?id=CPIAUCSL&frequency=a&fq=Annual&fam=avg&cosd=2000-01-01&coed=2026-12-31",
        "arquivo": "cpi_eua.csv",
        "agente": "Python-urllib",
        "uso": "índice de preços ao consumidor dos EUA (BLS, pelo FRED), média anual",
    }
}


def ler_producao(arquivos: dict[str, Path]) -> pd.DataFrame:
    import fitz

    partes = []
    for e in ARQUIVOS:
        arq = arquivos[f"pde{e}_ep"]
        inicio = PRIMEIRO_ANO.get(e, e - 9)
        doc = fitz.open(arq) if arq.suffix == ".pdf" else None
        for produto, tolerancia in TOLERANCIA.items():
            if e in TABELAS[produto]:
                pagina, titulo = TABELAS[produto][e]
                t = ed.ler_tabela(doc[pagina].get_text(), titulo, inicio, e)
            elif e in GRAFICOS.get(produto, {}):
                pagina, extremos = GRAFICOS[produto][e]
                t = ed.ler_rotulos(doc[pagina].get_text(), f"PDE {e}", inicio, e, extremos)
            elif e in ABAS.get(produto, {}):
                t = ed.ler_planilha(pd.read_excel(arq, sheet_name=ABAS[produto][e], header=None))
            else:
                continue
            ed.conferir(t, tolerancia)
            longo = t.rename_axis("ano").reset_index().melt("ano", var_name="classe")
            partes.append(longo.assign(edicao=e, produto=produto))
    out = pd.concat(partes, ignore_index=True).rename(columns={"value": "valor"})
    return out[["edicao", "produto", "classe", "ano", "valor"]]


def ler_brent(arquivos: dict[str, Path]) -> pd.DataFrame:
    import fitz

    partes = []
    for e, (pagina, titulo, moeda) in BRENT.items():
        with fitz.open(arquivos[f"pde{e}_ep"]) as doc:
            s = ed.ler_brent(doc[pagina].get_text(), titulo, e - 9, e)
        partes.append(s.rename("valor").reset_index().assign(edicao=e, moeda=moeda))
    return pd.concat(partes, ignore_index=True)[["edicao", "ano", "valor", "moeda"]]


def main() -> int:
    arquivos = baixar(FONTES, RAIZ / "build/fontes/pde_edicoes")
    prod, brent = ler_producao(arquivos), ler_brent(arquivos)
    cpi = pd.read_csv(arquivos["fred_cpi_eua"])
    cpi = pd.DataFrame({"ano": cpi.iloc[:, 0].str[:4].astype(int), "valor": cpi.iloc[:, 1]})
    cpi = cpi[cpi.ano <= 2025]  # com data final em 2025, o FRED deixa o último ano vazio
    if cpi.valor.isna().any():
        raise SystemExit("o índice de preços dos EUA veio com lacunas")
    for pasta, nome, df in (
        ("pde_edicoes", "producao", prod),
        ("pde_edicoes", "brent", brent),
        ("eua", "cpi_anual", cpi),
    ):
        (RAIZ / "dados/base" / pasta).mkdir(parents=True, exist_ok=True)
        df.to_parquet(RAIZ / f"dados/base/{pasta}/{nome}.parquet", index=False)
    registrar(
        arquivos,
        FONTES,
        "# Edições passadas do PDE (petróleo e gás): scripts/montar_base_pde_ep.py.\n",
    )
    for p in TOLERANCIA:
        x = prod[(prod.produto == p) & (prod.classe == "total")]
        print(p, x.pivot(index="edicao", columns="ano", values="valor").round(2).to_string(), "\n")
    print(brent.pivot(index="edicao", columns="ano", values="valor").to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
