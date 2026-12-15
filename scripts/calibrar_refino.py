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
from nemsbr.tdm.constantes import BBL_POR_M3  # noqa: E402

ANO_BASE = 2025
ANOS = list(range(2025, 2051))
AVISO = "# Gerado por scripts/calibrar_refino.py. Não edite à mão.\n"
ANO_CONVERGENCIA_UTILIZACAO = 2028  # primeiro ano do fator de 0,88 no PDE 2035
UTILIZACAO_MAXIMA = 0.97
# Unidades cuja produção passa muito do volume processado (soma dos rendimentos acima deste
# limite) estão formulando a partir de componentes comprados, não refinando: a produção delas
# fica fixa no nível do ano base, como a dos outros produtores.
LIMITE_RENDIMENTO_FORMULADORA = 1.25
# Fatores tep/m³ (densidade × PCI / 10⁴), tabela da ANP com fonte no BEN.
TEP_M3 = {
    "glp": 0.552 * 11_100,
    "nafta": 0.702 * 10_630,
    "gasolina_a": 0.742 * 10_400,
    "querosene_de_aviacao": 0.799 * 10_400,
    "oleo_diesel": 0.840 * 10_100,
    "oleo_combustivel": 1.000 * 9_590,
    "coque": 1.040 * 8_390,
    "asfalto": 1.025 * 9_790,
    "lubrificante": 0.875 * 10_120,
    "solvente": 0.741 * 10_550,
    "parafina": 0.835 * 10_410,
    "outros": 0.864 * 10_200,
}
TEP_M3 = {k: v / 1e4 for k, v in TEP_M3.items()}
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
    proc = _ler("anp/refino_processamento_mensal.parquet")
    prod = _ler("anp/refino_producao_mensal.parquet")
    outros = _ler("anp/producao_outros_mensal.parquet")
    comex = _ler("anp/comercio_exterior_anual.parquet")
    ep = _ler("anp/ep_nacional_mensal.parquet")
    ben = _ler("ben/ben_consolidado.parquet")
    cap = _ler("pde2035/refino_capacidade.parquet").set_index("refinaria")["capacidade_mil_bbl_dia"]
    cal2 = yaml.safe_load((RAIZ / "dados/parametros/calibracao_fase2.yaml").read_text("utf-8"))

    # --- refinarias no ano base -----------------------------------------------------------
    p25 = (
        proc[proc.ano == ANO_BASE]
        .pivot_table(index="refinaria", columns="materia_prima", values="m3", aggfunc="sum")
        .fillna(0)
        / 1e3
    )
    p25["petroleo"] = p25["petroleo_nacional"] + p25["petroleo_importado"]
    p25["carga"] = p25["petroleo"] + p25.get("outras_cargas", 0.0)
    y25 = (
        prod[prod.ano == ANO_BASE]
        .pivot_table(index="refinaria", columns="produto", values="m3", aggfunc="sum")
        .fillna(0)
        / 1e3
    )
    refinarias = sorted(set(p25.index) & set(cap.index))
    faltam = sorted(set(cap.index) - set(p25.index))
    if faltam:
        raise SystemExit(f"refinarias do PDE sem processamento na ANP em {ANO_BASE}: {faltam}")
    carga = p25.loc[refinarias, "carga"] * BBL_POR_M3 / 365  # mil b/d, carga total
    utilizacao = (carga / cap.loc[refinarias]).clip(upper=UTILIZACAO_MAXIMA)
    rend = y25.loc[refinarias].div(p25.loc[refinarias, "carga"], axis=0)
    fracao_petroleo = p25.loc[refinarias, "petroleo"] / p25.loc[refinarias, "carga"]
    produtos = PRODUTOS_REFINO + ["outros"]
    rend = rend.reindex(columns=produtos, fill_value=0.0)
    formuladoras = sorted(
        r for r in refinarias if rend.loc[r].sum() > LIMITE_RENDIMENTO_FORMULADORA
    )
    refinarias = [r for r in refinarias if r not in formuladoras]
    fracao_nacional25 = float(
        p25.loc[refinarias, "petroleo_nacional"].sum() / p25.loc[refinarias, "petroleo"].sum()
    )

    # --- outros produtores, comércio e consumo aparente -----------------------------------
    o25 = outros[outros.ano == ANO_BASE].groupby("produto")["m3"].sum() / 1e3
    plantas = ben[(ben.ano == ANO_BASE) & (ben.conta == "PLANTAS DE GÁS NATURAL")].set_index(
        "fonte"
    )["valor"]
    glp_upgn = float(plantas.get("GLP", 0.0)) / TEP_M3["glp"]  # mil m³
    outros_prod = {p: float(o25.get(p, 0.0)) for p in produtos}
    outros_prod["glp"] += glp_upgn
    formulacao = {p: float(sum(y25.loc[r].get(p, 0.0) for r in formuladoras)) for p in produtos}
    for p in produtos:
        outros_prod[p] += formulacao[p]
    c25 = comex[comex.ano == ANO_BASE].set_index(["produto_id", "operacao"])["mil_bbl_dia"]
    m3 = 365 / BBL_POR_M3  # mil bbl/d -> mil m³/ano

    def fluxo(prod_id, op):
        return float(c25.get((prod_id, op), 0.0))

    cruzado = {p: fluxo(p, "exportacao") for p in PRODUTOS_REFINO}
    aparente = {}
    for p in PRODUTOS_REFINO:
        aparente[p] = float(
            y25.loc[refinarias, p].sum()
            + outros_prod[p]
            + (fluxo(p, "importacao") - fluxo(p, "exportacao")) * m3
        )
    m25, b25 = cal2["mistura_anidro_ano_base"], cal2["mistura_biodiesel_ano_base"]
    gc25 = sum(r["volume_gasolina_c"] for r in cal2["regioes"].values())
    db25 = sum(r["volume_diesel_b"] for r in cal2["regioes"].values())
    residuo = {
        "gasolina_a": aparente["gasolina_a"] - gc25 * (1 - m25),
        "oleo_diesel": aparente["oleo_diesel"] - db25 * (1 - b25),
    }

    # --- petróleo ------------------------------------------------------------------------
    prod_pet25 = float(
        ep[(ep.ano == ANO_BASE) & (ep.variavel == "petroleo_m3")].valor.sum()
        / 1e3
        * BBL_POR_M3
        / 365
    )  # mil b/d
    nac25 = float(p25.loc[refinarias, "petroleo_nacional"].sum() * BBL_POR_M3 / 365)
    imp25 = float(p25.loc[refinarias, "petroleo_importado"].sum() * BBL_POR_M3 / 365)
    residuo_exportacao = prod_pet25 - nac25 - fluxo("petroleo", "exportacao")
    residuo_importacao = fluxo("petroleo", "importacao") - imp25

    _yaml(
        RAIZ / "dados/parametros/calibracao_refino.yaml",
        {
            "ano_base": ANO_BASE,
            "unidades": {"carga": "mil b/d", "produtos": "mil m³/ano", "comercio": "mil b/d"},
            "refinarias": {
                r: {
                    "capacidade": float(cap[r]),
                    "carga": round(float(carga[r]), 4),
                    "utilizacao": round(float(utilizacao[r]), 4),
                    "fracao_petroleo_na_carga": round(float(fracao_petroleo[r]), 6),
                    "rendimentos": {p: round(float(rend.loc[r, p]), 6) for p in produtos},
                }
                for r in refinarias
            },
            "formuladoras": {
                r: {
                    "carga": round(float(carga[r]), 4),
                    "soma_rendimentos": round(float(rend.loc[r].sum()), 3),
                }
                for r in formuladoras
            },
            "fracao_petroleo_nacional": round(fracao_nacional25, 6),
            "producao_outros": {p: round(v, 3) for p, v in outros_prod.items()},
            "producao_formuladoras": {p: round(v, 3) for p, v in formulacao.items()},
            "glp_plantas_gas_natural_ben": round(glp_upgn, 3),
            "exportacao_cruzada_minima": {p: round(v, 4) for p, v in cruzado.items()},
            "consumo_aparente": {p: round(v, 3) for p, v in aparente.items()},
            "residuo_demanda": {p: round(v, 3) for p, v in residuo.items()},
            "producao_petroleo": round(prod_pet25, 3),
            "residuo_exportacao_petroleo": round(residuo_exportacao, 3),
            "residuo_importacao_petroleo": round(residuo_importacao, 3),
            "tep_m3": {p: round(v, 6) for p, v in TEP_M3.items()},
        },
    )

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
                ANO_BASE: fracao_nacional25,
                **{int(a): float(v) for a, v in fn.items() if a > ANO_BASE},
            }
        ),
    )
    for p, tabela in INDICE_PDE.items():
        d = _ler(f"pde2035/{tabela}.parquet").set_index("ano")["demanda"]
        add("derivados_indice_demanda", p, _estender(d / d.loc[ANO_BASE]))
    pp = _ler("pde2035/producao_petroleo.parquet").set_index("ano")["total"]
    add("producao_petroleo", "total", _estender(pp / pp.loc[ANO_BASE]) * prod_pet25)
    (RAIZ / "dados/espelhos").mkdir(parents=True, exist_ok=True)
    pd.DataFrame(linhas).to_parquet(RAIZ / "dados/espelhos/premissas_refino.parquet", index=False)

    # --- registro --------------------------------------------------------------------------
    nomes_ref = _ler("pde2035/refino_capacidade.parquet").set_index("refinaria")["localizacao"]
    _yaml(
        RAIZ / "config/dimensoes_refino.yaml",
        {
            "setores": {
                **{r: f"Refinaria {r.upper()} ({nomes_ref[r]})" for r in refinarias},
                **{p: NOMES[p] for p in produtos},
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
                    "setores": produtos + ["total"],
                    "piso": 0.01,
                },
                "refino_producao_ben": {
                    "descricao": "Produção das refinarias na base do BEN",
                    "unidade": "10³ tep/ano",
                    "regioes": regs,
                    "setores": produtos + ["total"],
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
        f"refino calibrado: {len(refinarias)} refinarias, carga {carga.sum():.0f} mil b/d, "
        f"petróleo nacional {fracao_nacional25:.3f}"
    )
    print({p: round(v) for p, v in aparente.items()})
    print("resíduos:", residuo, "petróleo:", residuo_exportacao, residuo_importacao)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
