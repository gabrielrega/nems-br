"""Calibra a oferta de etanol da fase 5, sem o PDE, e testa as regras por origem móvel.

Gera:
  dados/base/anp/producao_etanol_mensal.parquet  produção de anidro e hidratado, mil m³ (ANP)
  dados/parametros/calibracao_etanol.yaml       preço de longo prazo, velocidade de ajuste, oferta
                                                de 2026, etanol de cana e exportação
  dados/espelhos/etanol_outros_usos.parquet     etanol fora dos carros, 2025–2050
  config/variaveis_etanol.yaml
  docs/estimacao/etanol.md

    python scripts/calibrar_etanol.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from avaliar_edificios import _n  # noqa: E402
from calibrar_eletricidade import _baixar  # noqa: E402
from montar_base_precos import registrar  # noqa: E402

ANO_BASE, CORRENTE, FIM = 2025, 2026, 2050
PARTIDAS = range(2008, 2025)
HORIZONTE = 10
JANELA_CANA = 5
ANP = "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos"
URL = (
    f"{ANP}/arquivos-producao-de-biocombustiveis/producao-etanol-anidro-hidratado-m3-2012-2026.csv"
)
MESES = ["JAN", "FEV", "MAR", "ABR", "MAI", "JUN", "JUL", "AGO", "SET", "OUT", "NOV", "DEZ"]
AVISO = "# Gerado por scripts/calibrar_etanol.py. Não edite à mão.\n"


def ler_producao(arq: Path) -> pd.DataFrame:
    p = pd.read_csv(arq, sep=";", dtype=str, encoding="utf-8-sig")
    p.columns = ["ano", "mes", "regiao", "uf", "produto", "mil_m3"]
    p["mil_m3"] = pd.to_numeric(p.mil_m3.str.replace(",", ".")) / 1e3
    p["ano"], p["mes"] = p.ano.astype(int), p.mes.map(MESES.index) + 1
    p["produto"] = "etanol_" + p.produto.str.lower()
    return p.groupby(["ano", "mes", "produto"], as_index=False).mil_m3.sum()


def preco_real() -> pd.Series:
    """Hidratado ao consumidor, média do Brasil pelas vendas, R$ de 2025 por litro."""
    base = RAIZ / "dados/base"
    p = pd.read_parquet(base / "anp/precos_uf_mensal.parquet")
    v = pd.read_parquet(base / "anp/vendas_uf_mensal.parquet")
    x = p[p.produto == "etanol_hidratado"].merge(v, on=["ano", "mes", "uf", "produto"])
    x = x.dropna(subset=["preco_revenda", "m3"])
    s = x.assign(r=x.preco_revenda * x.m3).groupby("ano")[["r", "m3"]].sum()
    ipca = pd.read_parquet(base / "ibge/ipca_mensal.parquet").groupby("ano").ipca.mean()
    return (s.r / s.m3 * ipca[ANO_BASE] / ipca).dropna()


def ar1(y: pd.Series) -> float:
    """Persistência do desvio do preço de um ano para o outro."""
    d = y - y.mean()
    return float(np.clip((d.iloc[1:].to_numpy() @ d.iloc[:-1]) / (d.iloc[:-1] @ d.iloc[:-1]), 0, 1))


def erros_preco(y: pd.Series, d: pd.Series, eps: float) -> pd.DataFrame:
    """Erro (%) do preço real por regra e horizonte. `y`: ln do preço; `d`: ln da oferta interna,
    que é a demanda realizada."""
    linhas = []
    for b in PARTIDAS:
        m = y.loc[:b].mean()
        rho = ar1(y.loc[:b])
        phi = eps * (1 - rho)
        s, p = d[b] - eps * (y[b] - m), y[b]
        s0 = s
        cresce = (d[b] - d[max(b - 5, d.index.min())]) / (b - max(b - 5, d.index.min()))
        for a in range(b + 1, min(b + HORIZONTE, ANO_BASE) + 1):
            h = a - b
            s += phi * (p - m)
            p = m + (d[a] - s) / eps
            regras = {
                "preço do último ano": y[b],
                "preço médio até a partida": m,
                "média, com o desvio que se desfaz": m + rho**h * (y[b] - m),
                "oferta que responde ao preço (adotada)": p,
                "oferta com a tendência de 5 anos, sem olhar a demanda": m
                + (d[a] - s0 - cresce * h) / eps,
            }
            linhas += [(r, h, 100 * abs(v - y[a])) for r, v in regras.items()]
    return pd.DataFrame(linhas, columns=["regra", "h", "e"])


def erros_cana(c: pd.Series, d: pd.Series) -> dict[str, float]:
    y, e = np.log(c), {}
    for b in range(2012, ANO_BASE):
        for a in range(b + 1, min(b + HORIZONTE, ANO_BASE) + 1):
            regras = {
                "último ano": y[b],
                "média de 3 anos": np.log(c.loc[b - 2 : b].mean()),
                "média de 5 anos": np.log(c.loc[b - 4 : b].mean()),
                "tendência de 5 anos": y[b] + (y[b] - y[b - 5]) / 5 * (a - b),
                "segue a demanda": y[b] + d[a] - d[b],
            }
            for r, v in regras.items():
                e.setdefault(r, []).append(100 * abs(v - y[a]))
    return {r: float(np.mean(v)) for r, v in e.items()}


def main() -> int:
    arq, _ = _baixar("anp_etanol_producao", URL)
    fonte = {"url": URL, "uso": "produção mensal de etanol por UF (ANP)"}
    registrar(
        {"anp_etanol_producao": arq},
        {"anp_etanol_producao": fonte},
        "# Oferta de etanol: scripts/calibrar_etanol.py.\n",
    )
    prod = ler_producao(arq)
    prod.to_parquet(RAIZ / "dados/base/anp/producao_etanol_mensal.parquet", index=False)

    f2 = yaml.safe_load(
        (RAIZ / "dados/parametros/calibracao_transporte_fase5.yaml").read_text("utf-8")
    )
    par = yaml.safe_load((RAIZ / "dados/parametros/tdm_br.yaml").read_text("utf-8"))
    eps = float(par["adotado"]["etanol"]["elasticidade_oferta"])
    preco = preco_real()
    y = np.log(preco)
    o = pd.read_parquet(RAIZ / "dados/base/precos/oferta_etanol.parquet").set_index("ano")
    o = o.dropna().loc[2005:ANO_BASE]
    interna = o.etanol_cana + o.etanol_milho - o.exportacao_liquida
    rho = ar1(y.loc[:ANO_BASE])
    longo = float(np.exp(y.loc[:ANO_BASE].mean()))
    phi = eps * (1 - rho)

    # 2026: a produção da ANP nos meses publicados, contra os mesmos meses de 2025, levada ao preço
    # de longo prazo
    meses = prod[prod.ano == CORRENTE].mes.unique()
    m = prod[prod.mes.isin(meses)].groupby("ano").mil_m3.sum()
    cresce = float(m[CORRENTE] / m[ANO_BASE])
    p25, d25 = f2["preco_etanol_ano_base"], f2["demanda_etanol_ano_base"]
    s25 = d25 * (p25 / longo) ** -eps
    s26 = s25 * cresce * (preco[CORRENTE] / preco[ANO_BASE]) ** -eps
    cana = float(o.etanol_cana.loc[ANO_BASE - JANELA_CANA + 1 :].mean())
    cal = {
        "ano_base": ANO_BASE,
        "preco_longo_prazo": round(longo, 4),
        "persistencia_preco": round(rho, 4),
        "ajuste_oferta": round(phi, 4),
        "oferta_referencia": {ANO_BASE: round(float(s25), 1), CORRENTE: round(float(s26), 1)},
        "cana_ano_base": round(float(o.etanol_cana[ANO_BASE]), 1),
        "cana_limite": round(cana, 1),
        "exportacao_liquida": round(float(o.exportacao_liquida[ANO_BASE]), 1),
        "producao_ano_base": round(float(o.etanol_cana[ANO_BASE] + o.etanol_milho[ANO_BASE]), 1),
        "notas": [
            "Preço em R$ de 2025 por litro de hidratado ao consumidor; volumes em mil m³ por ano.",
            "oferta_referencia: o que se produz para o mercado interno ao preço de longo prazo.",
        ],
    }
    (RAIZ / "dados/parametros/calibracao_etanol.yaml").write_text(
        AVISO + yaml.safe_dump(cal, allow_unicode=True, sort_keys=False, width=100), "utf-8"
    )
    pd.DataFrame(
        {
            "variavel": "etanol_outros_usos",
            "regiao": "BR",
            "setor": "total",
            "ano": range(ANO_BASE, FIM + 1),
            "valor": float(f2["etanol_outros_usos_ano_base"]),
        }
    ).to_parquet(RAIZ / "dados/espelhos/etanol_outros_usos.parquet", index=False)
    var = {
        "etanol_producao": {
            "descricao": "Produção de etanol por matéria-prima",
            "unidade": "mil m³/ano",
            "regioes": ["BR"],
            "setores": ["cana", "milho", "total"],
            "piso": 0.01,
        }
    }
    (RAIZ / "config/variaveis_etanol.yaml").write_text(
        AVISO + yaml.safe_dump({"variaveis": var}, allow_unicode=True, sort_keys=False), "utf-8"
    )
    (RAIZ / "config/dimensoes_etanol.yaml").write_text(
        AVISO + yaml.safe_dump({"setores": {"milho": "Milho"}}, allow_unicode=True), "utf-8"
    )

    # --- documento ------------------------------------------------------------------------
    e = erros_preco(y, np.log(interna), eps)
    t = e.pivot_table(index="regra", columns="h", values="e", sort=False)
    media = e.groupby("regra", sort=False).e.mean()
    anos = (2005, 2010, 2015, 2018, 2020, 2021, 2022, 2023, 2024, 2025)
    ec = erros_cana(o.etanol_cana, np.log(interna))
    L = [
        "# Oferta de etanol (gerado)",
        "",
        "Gerado por `scripts/calibrar_etanol.py`.",
        "",
        "| | " + " | ".join(map(str, anos)) + " |",
        "|---|" + "---:|" * len(anos),
        "| preço do hidratado, R$ de 2025/l | " + " | ".join(_n(preco[a], 2) for a in anos) + " |",
        "| etanol de cana, bilhões de l | "
        + " | ".join(_n(o.etanol_cana[a] / 1e3, 1) for a in anos)
        + " |",
        "| etanol de milho, bilhões de l | "
        + " | ".join(_n(o.etanol_milho[a] / 1e3, 1) for a in anos)
        + " |",
        "",
        f"Desde 2005 o consumo cresceu {_n(interna[ANO_BASE] / interna[2005], 1)} vezes, e o preço "
        f"real, em 25 anos, voltou sempre para perto de R$ {_n(longo, 2)}. É o sinal de uma "
        "oferta que cresce ao mesmo custo.",
        "",
        "## Preço",
        "",
        f"Partidas de {PARTIDAS[0]} a {PARTIDAS[-1]}, até {HORIZONTE} anos à frente. As duas "
        "regras de oferta conhecem a demanda realizada. Erro em %.",
        "",
        "| regra | média | 1 ano | 5 anos | 10 anos |",
        "|---|---:|---:|---:|---:|",
        *(
            f"| {r} | {_n(media[r], 1)} | {_n(t.loc[r, 1], 1)} | {_n(t.loc[r, 5], 1)} | "
            f"{_n(t.loc[r, 10], 1)} |"
            for r in media.index
        ),
        "",
        "- **A tendência que não olha a demanda** é o que a fase 5 fazia com o PDE. É a pior "
        "regra.",
        "- **A regra adotada perde para o preço médio** quando a demanda é a realizada, porque ela "
        "já carrega os choques de safra. Fica porque o preço médio não responde ao petróleo nem à "
        "demanda; sem choques, as duas chegam ao mesmo lugar.",
        f"- Desvio do preço que sobra depois de um ano: {_n(100 * rho, 0)}%. Com a elasticidade de "
        f"{_n(eps, 2)}, a oferta cresce {_n(phi, 2)}% para cada 1% de preço acima do "
        "de longo prazo.",
        f"- 2026: a produção da ANP até o mês {max(meses)} está {_n(100 * (cresce - 1), 1)}% acima "
        f"da de 2025, e o preço real, em R$ {_n(preco[CORRENTE], 2)}.",
        "",
        "## Cana e milho",
        "",
        "| etanol de cana | erro, % |",
        "|---|---:|",
        *(
            f"| {r}{' (adotada)' if r == 'média de 5 anos' else ''} | {_n(v, 1)} |"
            for r, v in ec.items()
        ),
        "",
        f"A cana fica no máximo em {_n(cana / 1e3, 1)} bilhões de litros, e o milho cobre o resto. "
        "Quando a demanda cai, as duas caem na mesma proporção (hipótese).",
    ]
    (RAIZ / "docs/estimacao/etanol.md").write_text("\n".join(L) + "\n", "utf-8")
    print("\n".join(L))
    print(yaml.safe_dump(cal, allow_unicode=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
