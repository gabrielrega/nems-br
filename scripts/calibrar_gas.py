"""Calibra o gás natural (fase 3, etapa 3: NGMM-BR) e monta as premissas.

Gera:
  dados/parametros/calibracao_gas.yaml   balanço de 2025 (BEN e ANP) em milhões m³/d
  dados/espelhos/premissas_gas.parquet   demanda (índice do PDE), limites de importação por
                                         gasoduto e de regaseificação, fração da produção
                                         líquida absorvida nas UPGNs ou indisponível
  config/variaveis_gas.yaml e config/dimensoes_gas.yaml

    python scripts/calibrar_gas.py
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

ANO_BASE = 2025
ANOS = list(range(2025, 2051))
AVISO = "# Gerado por scripts/calibrar_gas.py. Não edite à mão.\n"


def _figura(arquivo: bytes, aba: str) -> pd.DataFrame:
    bruto = pd.read_excel(io.BytesIO(arquivo), sheet_name=aba, header=None)
    i = next(i for i in range(4, 12) if str(bruto.iat[i, 0]).strip() == "Ano")
    df = bruto.iloc[i + 1 :].dropna(how="all")
    df = df[pd.to_numeric(df.iloc[:, 0], errors="coerce").notna()]
    df.columns = range(df.shape[1])
    return df.astype(float).set_index(0)


def _estender(s: pd.Series, constante: bool = False) -> pd.Series:
    ult = int(s.index.max())
    taxa = 1.0 if constante else (s.loc[ult] / s.loc[ult - 5]) ** (1 / 5)
    return pd.Series(
        {a: float(s.loc[a]) if a <= ult else float(s.loc[ult]) * taxa ** (a - ult) for a in ANOS}
    )


def main() -> int:
    final = mercado.ler_zip(RAIZ / "build/fontes/pde_relatorio_final.zip")
    gas = mercado._arquivo(final, "07_Gás Natural")
    f76 = _figura(gas, "Figura 7-6")  # demandas, milhões m³/d
    f77 = _figura(gas, "Figura 7-7")  # produção líquida e oferta nacional
    f78 = _figura(gas, "Figura 7-8")  # oferta potencial, inclusive importação

    ep = pd.read_parquet(RAIZ / "dados/base/anp/ep_nacional_mensal.parquet")
    e25 = ep[ep.ano == ANO_BASE].groupby("variavel")["valor"].sum() / 1e3 / 365  # milhões m³/d
    ben = pd.read_parquet(RAIZ / "dados/base/ben/ben_consolidado.parquet")
    g = ben[(ben.ano == ANO_BASE) & (ben.fonte == "GÁS NATURAL")].set_index("conta")["valor"]
    tep_por_mil_m3 = float(g["PRODUÇÃO"] / (e25["gas_producao_mil_m3"] * 365))  # BEN / ANP
    importacao25 = float(g["IMPORTAÇÃO"] / tep_por_mil_m3 / 365)
    liquida25 = float(e25["gas_disponivel_mil_m3"])
    frac_upgn = (f77[3] + f77[4]) / f77[5]  # (absorção em UPGN + não disponível) / líquida
    oferta_nacional25 = liquida25 * (1 - float(frac_upgn.loc[ANO_BASE]))
    bolivia25 = min(importacao25, float(f78[5].loc[ANO_BASE]))
    demanda25 = oferta_nacional25 + importacao25
    glp_upgn = yaml.safe_load(
        (RAIZ / "dados/parametros/calibracao_refino.yaml").read_text("utf-8")
    )["glp_plantas_gas_natural_ben"]

    with open(RAIZ / "dados/parametros/calibracao_gas.yaml", "w", encoding="utf-8") as f:
        f.write(
            AVISO
            + yaml.safe_dump(
                {
                    "ano_base": ANO_BASE,
                    "unidade": "milhões m³/d",
                    "producao_bruta": round(float(e25["gas_producao_mil_m3"]), 4),
                    "producao_liquida": round(liquida25, 4),
                    "fracao_upgn_e_indisponivel": round(float(frac_upgn.loc[ANO_BASE]), 6),
                    "absorcao_upgn": round(liquida25 * float(frac_upgn.loc[ANO_BASE]), 4),
                    "oferta_nacional_mercado": round(oferta_nacional25, 4),
                    "importacao": round(importacao25, 4),
                    "importacao_gasoduto": round(bolivia25, 4),
                    "importacao_gnl": round(importacao25 - bolivia25, 4),
                    "demanda_mercado": round(demanda25, 4),
                    "glp_upgn_mil_m3_ano": glp_upgn,
                    "tep_por_mil_m3_ben": round(tep_por_mil_m3, 6),
                    "custo_relativo": {
                        "nacional": 1.0,
                        "gasoduto": 2.0,
                        "gnl": 3.0,
                        "deficit": 1000.0,
                    },
                    "notas": [
                        "Importação total pelo BEN 2025; a divisão entre gasoduto e GNL supõe o "
                        "gasoduto no limite potencial do PDE (figura 7-8) e o resto em GNL.",
                        "Custos relativos só ordenam as fontes (nacional, gasoduto, GNL); não são "
                        "preços. Os preços do gás entram com as demandas na fase 4.",
                    ],
                },
                allow_unicode=True,
                sort_keys=False,
            )
        )

    linhas = []

    def add(var, setor, serie):
        for a in ANOS:
            linhas.append(
                {
                    "variavel": var,
                    "regiao": "BR",
                    "setor": setor,
                    "ano": a,
                    "valor": float(serie[a]),
                }
            )

    add("gas_indice_demanda", "total", _estender(f76[5] / f76[5].loc[ANO_BASE]))
    add("gas_limite_importacao", "gasoduto", _estender(f78[5], constante=True))
    add("gas_limite_importacao", "gnl", _estender(f78[6], constante=True))
    add("gas_fracao_upgn", "total", _estender(frac_upgn, constante=True))
    pd.DataFrame(linhas).to_parquet(RAIZ / "dados/espelhos/premissas_gas.parquet", index=False)

    with open(RAIZ / "config/dimensoes_gas.yaml", "w", encoding="utf-8") as f:
        f.write(
            AVISO
            + yaml.safe_dump(
                {
                    "setores": {
                        "nacional": "Gás nacional",
                        "gasoduto": "Importação por gasoduto (Bolívia)",
                        "gnl": "Gás natural liquefeito importado",
                        "deficit": "Demanda não atendida",
                        "nao_aproveitado": "Gás nacional sem mercado (reinjeção adicional)",
                    }
                },
                allow_unicode=True,
                sort_keys=False,
            )
        )
    var = {
        "gas_indice_demanda": (
            "Índice da demanda média de gás natural (PDE 2035, figura 7-6)",
            "índice (ano base = 1)",
            ["total"],
        ),
        "gas_limite_importacao": (
            "Importação potencial por gasoduto e capacidade de "
            "regaseificação (PDE 2035, figura 7-8)",
            "milhões m³/d",
            ["gasoduto", "gnl"],
        ),
        "gas_fracao_upgn": (
            "Fração da produção líquida absorvida nas UPGNs ou indisponível (PDE 2035, figura 7-7)",
            "fração",
            ["total"],
        ),
        "gas_oferta": (
            "Oferta de gás natural ao mercado por origem",
            "milhões m³/d",
            ["nacional", "gasoduto", "gnl", "deficit", "nao_aproveitado", "total"],
        ),
        "gas_demanda": ("Demanda de gás natural do mercado (média)", "milhões m³/d", ["total"]),
        "gas_upgn": ("Gás absorvido nas UPGNs ou indisponível", "milhões m³/d", ["total"]),
    }
    with open(RAIZ / "config/variaveis_gas.yaml", "w", encoding="utf-8") as f:
        f.write(
            AVISO
            + yaml.safe_dump(
                {
                    "variaveis": {
                        k: {
                            "descricao": d,
                            "unidade": u,
                            "regioes": ["BR"],
                            "setores": s,
                            "piso": 0.001,
                        }
                        for k, (d, u, s) in var.items()
                    }
                },
                allow_unicode=True,
                sort_keys=False,
            )
        )
    print(
        f"gás 2025: líquida {liquida25:.1f}, oferta nacional {oferta_nacional25:.1f}, "
        f"importação {importacao25:.1f} (gasoduto {bolivia25:.1f}), demanda {demanda25:.1f}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
