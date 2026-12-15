"""Calibra o E&P (fase 3, etapa 2: HSM-BR) e monta as premissas.

Gera:
  dados/parametros/calibracao_ep.yaml   escala ANP/PDE no ano base, elasticidade, janela de
                                        expectativa e Brent histórico usado nas expectativas
  dados/espelhos/premissas_ep.parquet   trajetórias de referência do PDE 2035 por classe de
                                        recurso (petróleo e gás natural líquido) e Brent do PDE
  config/variaveis_ep.yaml e config/dimensoes_ep.yaml

    python scripts/calibrar_ep.py
"""

from __future__ import annotations

import io
import sys
from pathlib import Path

import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from nemsbr.dados import mercado  # noqa: E402
from nemsbr.tdm.constantes import BBL_POR_M3  # noqa: E402

ANO_BASE = 2025
ANOS = list(range(2025, 2051))
AVISO = "# Gerado por scripts/calibrar_ep.py. Não edite à mão.\n"
CLASSES = {
    "reserva": "Reserva - RT",
    "contingente": "Recursos Contingentes - RC",
    "nao_descoberto_empresas": "Recursos Não Descobertos de Empresas - RND-E",
    "nao_descoberto_uniao": "Recursos Não Descobertos da União - RND-U",
}
NOMES = {
    "reserva": "Reserva (campos em produção e projetos já contratados, RT)",
    "contingente": "Recursos contingentes (descobertos, ainda sem desenvolvimento, RC)",
    "nao_descoberto_empresas": "Recursos não descobertos em áreas contratadas (RND-E)",
    "nao_descoberto_uniao": "Recursos não descobertos da União (RND-U)",
    "referencia": "Trajetória de referência",
}
# Elasticidade-preço da oferta: a mesma da oferta mundial no IEM da EIA (AEO2025).
ELASTICIDADE = 0.25
# Janela da expectativa de preço: média do Brent de t−7 a t−3 (decisão de investimento
# alguns anos antes do primeiro óleo). Hipótese do modelo, editável aqui.
JANELA = (7, 3)


def _figura(arquivo: bytes, aba: str) -> pd.DataFrame:
    bruto = pd.read_excel(io.BytesIO(arquivo), sheet_name=aba, header=None)
    i = next(i for i in range(4, 12) if str(bruto.iat[i, 0]).strip() == "Ano")
    df = bruto.iloc[i + 1 :].dropna(how="all")
    df.columns = [str(c).split(" (")[0].strip() for c in bruto.iloc[i]]
    df = df[pd.to_numeric(df["Ano"], errors="coerce").notna()]
    return df.astype(float).astype({"Ano": int}).set_index("Ano")


def _estender(classes: pd.DataFrame) -> pd.DataFrame:
    """Depois de 2035: a reserva segue a taxa de declínio de 2030–2035; as classes novas
    crescem pelo incremento médio anual de 2031–2035, sem passar do dobro do nível de 2035."""
    out = {}
    for c in classes.columns:
        s = classes[c]
        if c == "reserva":
            taxa = (s.loc[2035] / s.loc[2030]) ** (1 / 5)
            ext = {a: s.loc[2035] * taxa ** (a - 2035) for a in ANOS if a > 2035}
        else:
            inc = (s.loc[2035] - s.loc[2030]) / 5
            ext = {
                a: min(s.loc[2035] + inc * (a - 2035), 2 * s.loc[2035]) for a in ANOS if a > 2035
            }
        out[c] = pd.concat([s.loc[ANO_BASE:2035], pd.Series(ext)])
    return pd.DataFrame(out)


def main() -> int:
    final = mercado.ler_zip(RAIZ / "build/fontes/pde_relatorio_final.zip")
    cadernos = mercado.ler_zip(RAIZ / "build/fontes/pde_cadernos.zip")
    prod = mercado._arquivo(final, "Produção de Petróleo e Gás")
    precos = mercado._arquivo(cadernos, "Preços Internacionais")
    oleo = _figura(prod, "Figura 5-2")
    gas = _figura(prod, "Figura 5-6")
    oleo = oleo.rename(columns={v: k for k, v in CLASSES.items()})[list(CLASSES)] * 1e3
    gas = gas.rename(columns={v: k for k, v in CLASSES.items()})[list(CLASSES)]  # milhões m³/d
    brent_pde = _figura(precos, "Figura 14").iloc[:, 0]

    ep = pd.read_parquet(RAIZ / "dados/base/anp/ep_nacional_mensal.parquet")
    e25 = ep[ep.ano == ANO_BASE].groupby("variavel")["valor"].sum()
    petroleo25 = float(e25["petroleo_m3"] / 1e3 * BBL_POR_M3 / 365)  # mil b/d
    gas25 = float(e25["gas_disponivel_mil_m3"] / 1e3 / 365)  # milhões m³/d
    escala_oleo = petroleo25 / float(oleo.loc[ANO_BASE].sum())
    escala_gas = gas25 / float(gas.loc[ANO_BASE].sum())

    brent_eia = pd.read_parquet(RAIZ / "dados/base/eia/brent_historico.parquet").set_index("ano")[
        "valor"
    ]
    historico = {int(a): float(v) for a, v in brent_pde.items() if a < ANO_BASE}
    historico[ANO_BASE] = float(brent_eia.loc[ANO_BASE])
    with open(RAIZ / "dados/parametros/calibracao_ep.yaml", "w", encoding="utf-8") as f:
        f.write(
            AVISO
            + yaml.safe_dump(
                {
                    "ano_base": ANO_BASE,
                    "unidades": {
                        "petroleo": "mil b/d",
                        "gas": "milhões m³/d (gás natural líquido)",
                    },
                    "producao_petroleo_ano_base": round(petroleo25, 3),
                    "gas_disponivel_ano_base": round(gas25, 4),
                    "escala_petroleo_anp_pde": round(escala_oleo, 6),
                    "escala_gas_anp_pde": round(escala_gas, 6),
                    "elasticidade_oferta": ELASTICIDADE,
                    "janela_expectativa": {"de": JANELA[0], "ate": JANELA[1]},
                    "classes_que_respondem_a_preco": [
                        "contingente",
                        "nao_descoberto_empresas",
                        "nao_descoberto_uniao",
                    ],
                    "brent_historico": historico,
                    "fontes": {
                        "classes": "PDE 2035, capítulo 5, figuras 5-2 (petróleo) "
                        "e 5-6 (gás líquido)",
                        "brent_referencia": "PDE 2035, caderno de preços internacionais, figura 14 "
                        "(US$ de dez/2024; histórico de 2016 a 2024 da mesma figura)",
                        "elasticidade": "IEM da EIA, AEO2025 (intallin.xml): oferta mundial, 0,25",
                    },
                },
                allow_unicode=True,
                sort_keys=False,
            )
        )

    oleo_ext, gas_ext = _estender(oleo * escala_oleo), _estender(gas * escala_gas)
    linhas = []
    for a in ANOS:
        for c in CLASSES:
            linhas.append(
                {
                    "variavel": "ep_referencia_petroleo",
                    "regiao": "BR",
                    "setor": c,
                    "ano": a,
                    "valor": float(oleo_ext.loc[a, c]),
                }
            )
            linhas.append(
                {
                    "variavel": "ep_referencia_gas",
                    "regiao": "BR",
                    "setor": c,
                    "ano": a,
                    "valor": float(gas_ext.loc[a, c]),
                }
            )
        linhas.append(
            {
                "variavel": "brent_referencia",
                "regiao": "MUNDO",
                "setor": "total",
                "ano": a,
                "valor": float(brent_pde.loc[min(a, 2035)]),
            }
        )
    pd.DataFrame(linhas).to_parquet(RAIZ / "dados/espelhos/premissas_ep.parquet", index=False)

    with open(RAIZ / "config/dimensoes_ep.yaml", "w", encoding="utf-8") as f:
        f.write(AVISO + yaml.safe_dump({"setores": NOMES}, allow_unicode=True, sort_keys=False))
    cls = list(CLASSES)
    var = {
        "ep_referencia_petroleo": (
            "Produção de petróleo de referência por classe (PDE 2035, na escala da ANP)",
            "mil b/d",
            ["BR"],
            cls,
            0.01,
        ),
        "ep_referencia_gas": (
            "Produção líquida de gás de referência por classe (PDE 2035, na escala da ANP)",
            "milhões m³/d",
            ["BR"],
            cls,
            0.001,
        ),
        "brent_referencia": (
            "Brent da trajetória de referência do PDE 2035",
            "US$/bbl",
            ["MUNDO"],
            ["total"],
            0.01,
        ),
        "producao_petroleo_classe": (
            "Produção de petróleo por classe de recurso",
            "mil b/d",
            ["BR"],
            cls + ["total"],
            0.01,
        ),
        "producao_gas_liquida": (
            "Produção líquida de gás natural por classe de recurso",
            "milhões m³/d",
            ["BR"],
            cls + ["total"],
            0.001,
        ),
        "ep_preco_esperado": (
            "Brent esperado na decisão de investimento (média de t−7 a t−3)",
            "US$/bbl",
            ["MUNDO"],
            ["total", "referencia"],
            0.01,
        ),
    }
    with open(RAIZ / "config/variaveis_ep.yaml", "w", encoding="utf-8") as f:
        f.write(
            AVISO
            + yaml.safe_dump(
                {
                    "variaveis": {
                        k: {"descricao": d, "unidade": u, "regioes": r, "setores": s, "piso": p}
                        for k, (d, u, r, s, p) in var.items()
                    }
                },
                allow_unicode=True,
                sort_keys=False,
            )
        )
    print(
        f"E&P calibrado: petróleo {petroleo25:.0f} mil b/d (escala {escala_oleo:.4f}), "
        f"gás {gas25:.1f} milhões m³/d (escala {escala_gas:.4f})"
    )
    print(oleo_ext.round(0).loc[[2025, 2030, 2035, 2040, 2050]])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
