"""Calibra o refino e abastecimento (fase 3, LFMM-BR) no ano base e monta as premissas.

Gera:
  dados/parametros/calibracao_refino.yaml   rendimentos por refinaria, outros produtores,
                                             comércio cruzado, consumo aparente e resíduos
  dados/espelhos/premissas_refino.parquet    capacidade, utilização máxima, fração máxima de
                                             petróleo nacional, índices de demanda e produção
                                             de petróleo, 2025–2050
  config/dimensoes_refino.yaml e config/variaveis_refino.yaml

    python scripts/calibrar_refino.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from nemsbr.iem.calibracao import PRODUTOS_REFINO  # noqa: E402
from nemsbr.lfmm.calibracao import (  # noqa: E402
    PRODUTOS,
    UTILIZACAO_MAXIMA,
    DadosRefino,
    calibrar_ano,
    cargas,
    fracao_nacional,
    producao_petroleo,
)

ANO_BASE = 2025
ANOS = list(range(2025, 2051))
AVISO = "# Gerado por scripts/calibrar_refino.py. Não edite à mão.\n"
ANO_CONVERGENCIA_UTILIZACAO = 2028  # primeiro ano do fator de 0,88 no PDE 2035
# Índice de demanda do PDE (caderno de abastecimento) usado para cada produto que não vem do
# transporte. Os produtos sem balanço próprio seguem "outros secundários".
INDICE_PDE = {
    "glp": "balanco_glp",
    "nafta": "balanco_nafta",
    "querosene_de_aviacao": "balanco_qav",
    "oleo_combustivel": "balanco_oleo_combustivel",
    "coque": "balanco_outros_secundarios",
    "asfalto": "balanco_outros_secundarios",
    "lubrificante": "balanco_outros_secundarios",
    "solvente": "balanco_outros_secundarios",
    "parafina": "balanco_outros_secundarios",
}
NOMES = {
    "glp": "GLP",
    "nafta": "Nafta",
    "gasolina_a": "Gasolina A",
    "querosene_de_aviacao": "Querosene de aviação",
    "oleo_diesel": "Óleo diesel A",
    "oleo_combustivel": "Óleo combustível",
    "coque": "Coque de petróleo",
    "asfalto": "Asfalto",
    "lubrificante": "Lubrificantes",
    "solvente": "Solventes",
    "parafina": "Parafinas",
    "outros": "Outros (não comercializados no modelo)",
}


def _ler(nome: str) -> pd.DataFrame:
    return pd.read_parquet(RAIZ / "dados/base" / nome)


def _yaml(caminho: Path, dados: dict) -> None:
    caminho.write_text(
        AVISO + yaml.safe_dump(dados, allow_unicode=True, sort_keys=False), encoding="utf-8"
    )


def _estender(serie: pd.Series) -> pd.Series:
    s = serie.sort_index()
    ult = s.index.max()
    taxa = (s.loc[ult] / s.loc[ult - 5]) ** (1 / 5)
    return pd.Series({a: s.loc[a] if a <= ult else s.loc[ult] * taxa ** (a - ult) for a in ANOS})


def _interp(pontos: dict[int, float]) -> pd.Series:
    x = sorted(pontos)
    return pd.Series(np.interp(ANOS, x, [pontos[a] for a in x]), index=ANOS)


def main() -> int:
    dados = DadosRefino(
        processamento=_ler("anp/refino_processamento_mensal.parquet"),
        producao=_ler("anp/refino_producao_mensal.parquet"),
        outros=_ler("anp/producao_outros_mensal.parquet"),
        comercio=_ler("anp/comercio_exterior_anual.parquet"),
        producao_nacional=_ler("anp/ep_nacional_mensal.parquet"),
        ben=_ler("ben/ben_consolidado.parquet"),
    )
    cap = _ler("pde2035/refino_capacidade.parquet").set_index("refinaria")["capacidade_mil_bbl_dia"]
    cal2 = yaml.safe_load((RAIZ / "dados/parametros/calibracao_fase2.yaml").read_text("utf-8"))
    faltam = sorted(set(cap.index) - set(cargas(dados, ANO_BASE).index))
    if faltam:
        raise SystemExit(f"refinarias do PDE sem processamento na ANP em {ANO_BASE}: {faltam}")
    m25, b25 = cal2["mistura_anidro_ano_base"], cal2["mistura_biodiesel_ano_base"]
    gc25 = sum(r["volume_gasolina_c"] for r in cal2["regioes"].values())
    db25 = sum(r["volume_diesel_b"] for r in cal2["regioes"].values())
    cal, utilizacao, _ = calibrar_ano(dados, ANO_BASE, cap, gc25 * (1 - m25), db25 * (1 - b25))
    refinarias = list(cal["refinarias"])
    _yaml(RAIZ / "dados/parametros/calibracao_refino.yaml", cal)

    # --- premissas (espelho) -------------------------------------------------------------
    linhas = []

    def add(var, setor, serie, regiao="BR"):
        for a in ANOS:
            linhas.append(
                {
                    "variavel": var,
                    "regiao": regiao,
                    "setor": setor,
                    "ano": a,
                    "valor": float(serie[a]),
                }
            )

    exp = yaml.safe_load((RAIZ / "config/refino_expansoes.yaml").read_text("utf-8"))
    fu = _ler("pde2035/refino_utilizacao.parquet").set_index("ano")["fator"]
    fu = _interp({ANO_BASE: float(fu.loc[ANO_BASE]), **{int(a): float(v) for a, v in fu.items()}})
    for r in refinarias:
        capac = pd.Series(float(cap[r]), index=ANOS)
        for e in exp["ampliacoes"]:
            if e["refinaria"] == r:
                capac.loc[e["ano"] :] += e["mil_bbl_dia"]
        add("refino_capacidade", r, capac)
        u0 = float(utilizacao[r])
        peso = pd.Series(
            [min(1.0, (a - ANO_BASE) / (ANO_CONVERGENCIA_UTILIZACAO - ANO_BASE)) for a in ANOS],
            index=ANOS,
        )
        add("refino_utilizacao_max", r, (u0 + (fu - u0) * peso).clip(upper=UTILIZACAO_MAXIMA))
    fn = _ler("pde2035/petroleo_nacional_carga.parquet").set_index("ano")["fracao"]
    add(
        "petroleo_nacional_max",
        "total",
        _interp(
            {
                ANO_BASE: fracao_nacional(dados, ANO_BASE, refinarias),
                **{int(a): float(v) for a, v in fn.items() if a > ANO_BASE},
            }
        ),
    )
    for p, tabela in INDICE_PDE.items():
        d = _ler(f"pde2035/{tabela}.parquet").set_index("ano")["demanda"]
        add("derivados_indice_demanda", p, _estender(d / d.loc[ANO_BASE]))
    pp = _ler("pde2035/producao_petroleo.parquet").set_index("ano")["total"]
    add(
        "producao_petroleo",
        "total",
        _estender(pp / pp.loc[ANO_BASE]) * producao_petroleo(dados, ANO_BASE),
    )
    (RAIZ / "dados/espelhos").mkdir(parents=True, exist_ok=True)
    pd.DataFrame(linhas).to_parquet(RAIZ / "dados/espelhos/premissas_refino.parquet", index=False)

    # --- registro --------------------------------------------------------------------------
    nomes_ref = _ler("pde2035/refino_capacidade.parquet").set_index("refinaria")["localizacao"]
    _yaml(
        RAIZ / "config/dimensoes_refino.yaml",
        {
            "setores": {
                **{r: f"Refinaria {r.upper()} ({nomes_ref[r]})" for r in refinarias},
                **{p: NOMES[p] for p in PRODUTOS},
                "petroleo_nacional": "Petróleo nacional",
                "petroleo_importado": "Petróleo importado",
                "outras_cargas": "Outras cargas (intermediários, LGN e outros)",
            }
        },
    )
    regs = ["BR"]
    _yaml(
        RAIZ / "config/variaveis_refino.yaml",
        {
            "variaveis": {
                "refino_capacidade": {
                    "descricao": "Capacidade de destilação (PDE 2035 e ampliações)",
                    "unidade": "mil b/d",
                    "regioes": regs,
                    "setores": refinarias,
                    "piso": 0.01,
                },
                "refino_utilizacao_max": {
                    "descricao": "Fator de utilização máximo da refinaria",
                    "unidade": "fração",
                    "regioes": regs,
                    "setores": refinarias,
                    "piso": 0.001,
                },
                "petroleo_nacional_max": {
                    "descricao": "Fração máxima de petróleo nacional na carga",
                    "unidade": "fração",
                    "regioes": regs,
                    "setores": ["total"],
                    "piso": 0.001,
                },
                "derivados_indice_demanda": {
                    "descricao": "Índice de demanda dos derivados fora do transporte (PDE 2035)",
                    "unidade": "índice (ano base = 1)",
                    "regioes": regs,
                    "setores": list(INDICE_PDE),
                    "piso": 0.001,
                },
                "producao_petroleo": {
                    "descricao": "Produção nacional de petróleo",
                    "unidade": "mil b/d",
                    "regioes": regs,
                    "setores": ["total"],
                    "piso": 0.01,
                },
                "refino_carga": {
                    "descricao": "Carga processada (petróleo e outras cargas)",
                    "unidade": "mil b/d",
                    "regioes": regs,
                    "setores": refinarias
                    + ["petroleo_nacional", "petroleo_importado", "outras_cargas", "total"],
                    "piso": 0.01,
                },
                "refino_producao": {
                    "descricao": "Produção de derivados (refinarias e outros produtores)",
                    "unidade": "mil m³/ano",
                    "regioes": regs,
                    "setores": PRODUTOS + ["total"],
                    "piso": 0.01,
                },
                "refino_producao_ben": {
                    "descricao": "Produção das refinarias na base do BEN",
                    "unidade": "10³ tep/ano",
                    "regioes": regs,
                    "setores": PRODUTOS + ["total"],
                    "piso": 0.01,
                },
                "derivados_demanda": {
                    "descricao": "Demanda interna de derivados",
                    "unidade": "mil m³/ano",
                    "regioes": regs,
                    "setores": PRODUTOS_REFINO,
                    "piso": 0.01,
                },
                "refino_valor_marginal": {
                    "descricao": "Valor marginal de cada derivado no problema do refino (dual)",
                    "unidade": "US$ de 2025/bbl",
                    "regioes": regs,
                    "setores": PRODUTOS_REFINO,
                    "piso": 0.01,
                },
            }
        },
    )
    print(
        f"refino calibrado: {len(refinarias)} refinarias, carga "
        f"{sum(r['carga'] for r in cal['refinarias'].values()):.0f} mil b/d, "
        f"petróleo nacional {cal['fracao_petroleo_nacional']:.3f}"
    )
    print({p: round(v) for p, v in cal["consumo_aparente"].items()})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
