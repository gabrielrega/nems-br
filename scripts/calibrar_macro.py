"""Calibra o módulo macro (MAM-BR) e as demandas da fase 5, sem alvo do PDE.

Gera:
  dados/parametros/calibracao_macro.yaml            população, produtividade, pesos e tendências
  dados/parametros/calibracao_demandas_fase5.yaml   a de scripts/calibrar_demandas.py, sem a
                                                    tendência autônoma ajustada ao PDE
  config/variaveis_macro.yaml e config/dimensoes_macro.yaml

As escolhas estão em docs/estimacao/macro.md (scripts/avaliar_macro.py). Rode depois de
calibrar_demandas.py e calibrar_gas_fase5.py e antes de
`calibrar_precos_referencia.py --rodada fase5`.

    python scripts/calibrar_macro.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from avaliar_macro import contas, ln_idade_ativa, ln_pib, ln_razoes  # noqa: E402
from calibrar_casas import aplicar as aplicar_casas  # noqa: E402
from calibrar_reservas import ELASTICIDADE_CONSUMO_PROPRIO  # noqa: E402

from nemsbr.dados import gas_plataformas  # noqa: E402
from nemsbr.demanda.segmentos import INDICES  # noqa: E402
from nemsbr.mam import crescimento as cr  # noqa: E402
from nemsbr.mam.demografia import ATIVA, projetar  # noqa: E402

ANO_BASE = 2025
ANOS = range(ANO_BASE, 2051)
AVISO = "# Gerado por scripts/calibrar_macro.py. Não edite à mão.\n"
PICO = (2041, 220_425_299)  # IBGE, revisão 2024: máximo da população
INICIO_BAIXO = 2010
# Habitantes por domicílio: Censos de 2010 e 2022; o piso é hipótese, perto do nível dos países de
# população mais velha da Europa.
CENSOS = (2010, 2022)
PISO_HABITANTES = 2.0
JANELA_VTI = (2021, 2023)  # anos da PIA para repartir a extrativa e a transformação
ROTULOS = {
    "va_agropecuaria": "PIB: agropecuária",
    "va_petroleo_gas": "PIB: extração de petróleo e gás (da rodada)",
    "va_mineracao": "PIB: extrativa, exceto petróleo e gás",
    "va_refino": "PIB: derivados de petróleo (da rodada)",
    "va_transformacao_demais": "PIB: transformação, exceto derivados de petróleo",
    "va_eletricidade": "PIB: eletricidade, gás, água e resíduos (da rodada)",
    "va_construcao": "PIB: construção",
    "va_servicos": "PIB: serviços",
    "va_impostos": "PIB: impostos líquidos sobre produtos",
}


def _r(x: float, n: int = 6) -> float:
    return round(float(x), n)


def main() -> int:
    y, w = ln_pib(), ln_idade_ativa()

    # --- demografia -------------------------------------------------------------------------
    p = pd.read_parquet(RAIZ / "dados/base/macro/populacao_idade.parquet")
    t = p.pivot_table(index=["revisao", "ano"], columns="idade", values="pessoas")
    pop, fator = projetar(t.loc[(2024, 2026)].rename(2026), t.loc[2018], PICO)
    est = pd.read_parquet(RAIZ / "dados/base/ibge/populacao_estimada.parquet")
    pop25 = float(est.set_index("ano")["populacao"][ANO_BASE]) * 1e6
    total = pop.sum(axis=1)
    ativa = pop[ATIVA].sum(axis=1)
    ind_pop = {a: _r(total[a] / pop25) if a > ANO_BASE else 1.0 for a in ANOS}
    ativa25 = float(np.exp(w[ANO_BASE]))
    ind_ativa = {a: _r(ativa[a] / ativa25) if a > ANO_BASE else 1.0 for a in ANOS}

    # população regional: a mudança das participações entre 2010 e 2025 continua até 2035 e para
    reg = pd.read_csv(RAIZ / "dados/base/ibge/populacao_regional.csv").set_index("ano")
    reg = reg.drop(columns="fonte").astype(float)
    reg = reg.div(reg.sum(axis=1), axis=0)
    passo = (reg.loc[ANO_BASE] - reg.loc[2010]) / (ANO_BASE - 2010)
    regional = {
        r: {a: _r(reg.at[ANO_BASE, r] + passo[r] * min(a - ANO_BASE, 10), 8) for a in ANOS}
        for r in reg.columns
    }

    # habitantes por domicílio: ritmo entre os censos, com piso
    dem = yaml.safe_load((RAIZ / "dados/parametros/calibracao_demandas.yaml").read_text("utf-8"))
    pontos = yaml.safe_load((RAIZ / "dados/base/retro/historico_motores.yaml").read_text("utf-8"))[
        "habitantes_por_domicilio"
    ]["pontos"]
    h0, h1 = (float(pontos[a]["valor"]) for a in CENSOS)
    g_hab = float(np.log(h1 / h0) / (CENSOS[1] - CENSOS[0]))
    hab25 = _r(h1 * np.exp(g_hab * (ANO_BASE - CENSOS[1])))
    hab = {a: _r(max(hab25 * np.exp(g_hab * (a - ANO_BASE)), PISO_HABITANTES)) for a in ANOS}

    # --- pesos dos setores no PIB ---------------------------------------------------------
    nom = contas("corrente").loc[ANO_BASE]
    vti = pd.read_parquet(RAIZ / "dados/base/macro/vti_industria.parquet")
    vti = vti[vti.ano.between(*JANELA_VTI)].groupby("atividade")["mil_reais"].sum()
    f_pet = float((vti.petroleo_gas + vti.apoio_petroleo_gas) / vti.extrativa)
    f_ref = float(vti.refino / vti.transformacao)
    pesos = {
        "va_agropecuaria": nom.agropecuaria,
        "va_petroleo_gas": f_pet * nom.extrativa,
        "va_mineracao": (1 - f_pet) * nom.extrativa,
        "va_refino": f_ref * nom.transformacao,
        "va_transformacao_demais": (1 - f_ref) * nom.transformacao,
        "va_eletricidade": nom.eletricidade,
        "va_construcao": nom.construcao,
        "va_servicos": nom.servicos,
        "va_impostos": nom.impostos,
    }
    soma = sum(pesos.values())
    if abs(soma / nom.pib - 1) > 1e-4:
        raise SystemExit(f"os setores não somam o PIB: {soma / nom.pib:.5f}")
    pesos = {k: _r(v / soma, 8) for k, v in pesos.items()}

    # --- tendências -----------------------------------------------------------------------
    set_, seg_ = ln_razoes()
    tx = {s: _r(cr.taxa_relativa(set_[s], ANO_BASE)) for s in set_}
    ts = {s: _r(cr.taxa_relativa(seg_[s], ANO_BASE)) for s in INDICES}
    cal = {
        "ano_base": ANO_BASE,
        "anos": [ANOS[0], ANOS[-1]],
        "unidades": {"taxas": "log ao ano", "indices": "ano base = 1", "pesos": "fração do PIB"},
        "produtividade": {
            "tendencia": _r(cr.taxa_produtividade(y, w, cr.INICIO, ANO_BASE)),
            "baixo": _r(cr.taxa_produtividade(y, w, INICIO_BAIXO, ANO_BASE)),
        },
        "idade_ativa_indice": ind_ativa,
        "populacao_indice": ind_pop,
        "populacao_ano_base": _r(pop25 / 1e6),
        "populacao_regional": regional,
        "habitantes_por_domicilio": {**hab, ANO_BASE: hab25},
        "pesos": pesos,
        "amortecimento": cr.AMORTECIMENTO,
        "tendencia_setores": {
            "va_agropecuaria": tx["agropecuaria"],
            "va_mineracao": ts["ind_mineracao"],
            "va_transformacao_demais": tx["transformacao"],
            "va_construcao": tx["construcao"],
            "va_servicos": tx["servicos"],
            "va_impostos": tx["impostos"],
        },
        "tendencia_segmentos": ts,
        "notas": [
            "PIB: população de 15 a 64 anos vezes a produtividade, na média desde 2000 (cenário "
            f"tendencia) ou desde {INICIO_BAIXO} (baixo). O cenário alto é o PIB do PDE 2035.",
            "População: pirâmide de 2026 da revisão 2024 do IBGE, sobrevivência da revisão 2018 e "
            f"nascimentos por mulher vezes {fator:.4f}, para dar o pico publicado de 2041.",
            "Regiões: a mudança das participações de 2010 (censo) a 2025 (estimativas do IBGE) "
            "continua até 2035 (hipótese).",
            f"Habitantes por domicílio: {100 * g_hab:.2f}% ao ano, como entre os censos de "
            f"{CENSOS[0]} e {CENSOS[1]}, com piso de {PISO_HABITANTES:.1f} (hipótese).",
            f"Petróleo e gás: {f_pet:.3f} da extrativa; derivados: {f_ref:.3f} da transformação "
            f"(valor da transformação industrial da PIA, {JANELA_VTI[0]}–{JANELA_VTI[1]}).",
        ],
    }
    (RAIZ / "dados/parametros/calibracao_macro.yaml").write_text(
        AVISO + yaml.safe_dump(cal, allow_unicode=True, sort_keys=False, width=100), "utf-8"
    )

    # --- demandas da fase 5: sem tendência autônoma -----------------------------------------
    for s in dem["setores"].values():
        for g in s["grupos"].values():
            g["tendencia"] = [0.0]
    aplicar_casas(dem["setores"])
    gas_plataformas.aplicar(  # DEM-17
        dem,
        pd.read_parquet(RAIZ / "dados/base/ben/ben_consolidado.parquet"),
        pd.read_parquet(RAIZ / "dados/base/anp/ep_nacional_mensal.parquet"),
        ELASTICIDADE_CONSUMO_PROPRIO,
    )
    gas = yaml.safe_load((RAIZ / "dados/parametros/calibracao_gas_fase5.yaml").read_text("utf-8"))
    dem["atividade"]["populacao_ano_base"] = _r(pop25 / 1e6)
    dem["atividade"]["habitantes_por_domicilio_ano_base"] = hab25
    transporte = RAIZ / "dados/parametros/calibracao_transporte_fase5.yaml"
    transporte = yaml.safe_load(transporte.read_text("utf-8"))
    dem["energetico"]["etanol_ano_base"] = transporte["demanda_etanol_ano_base"]
    for k in ("gas_termico_pde_ano_base", "gas_indice_termico_pde"):
        dem["ligacoes"].pop(k)
    dem["ligacoes"].update(  # DEM-8 no balanço de gás do BEN
        gas_demanda_mercado_ano_base=gas["demanda_mercado"],
        gas_termico_ano_base=gas["demanda_termica"],
        gas_nao_termico_ano_base=_r(gas["demanda_mercado"] - gas["demanda_termica"], 4),
    )
    # DEM-7: razão entre a carga e o consumo parada em 2025 (scripts/avaliar_carga.py)
    dem["ligacoes"]["razao_carga_consumo"] = dict.fromkeys(ANOS, 1.0)
    dem["notas"] = [
        "Cópia de calibracao_demandas.yaml sem a tendência ajustada ao PDE 2035: τ = 0, a regra "
        "que menos erra no teste de origem móvel (docs/estimacao/macro.md).",
        "A razão entre a carga do SIN e o consumo fica parada em 2025 "
        "(docs/estimacao/carga_consumo.md).",
        "Gás do setor energético: o das plataformas segue o consumo próprio do E&P, e o resto, a "
        "carga das refinarias (docs/estimacao/gas_setor_energetico.md).",
        *[n for n in dem["notas"] if n.startswith(("Edifícios", "Cocção", "Setor energ", "Gás"))],
        "Eletricidade das casas: calor, solar e o coeficiente do estoque são os de "
        "scripts/calibrar_casas.py (docs/estimacao/calor_solar_casas.md).",
    ]
    (RAIZ / "dados/parametros/calibracao_demandas_fase5.yaml").write_text(
        AVISO + yaml.safe_dump(dem, allow_unicode=True, sort_keys=False, width=100), "utf-8"
    )

    # --- registro ---------------------------------------------------------------------------
    (RAIZ / "config/dimensoes_macro.yaml").write_text(
        AVISO + yaml.safe_dump({"setores": ROTULOS}, allow_unicode=True, sort_keys=False), "utf-8"
    )
    var = {
        "participacao_pib": {
            "descricao": "Participação de cada setor no PIB, a preços de 2025",
            "unidade": "fração",
            "regioes": ["BR"],
            "setores": list(ROTULOS),
            "piso": 0.001,
        }
    }
    (RAIZ / "config/variaveis_macro.yaml").write_text(
        AVISO + yaml.safe_dump({"variaveis": var}, allow_unicode=True, sort_keys=False), "utf-8"
    )

    # conferência da demografia com o que o IBGE e a Fipe publicaram da revisão 2024
    def soma_idade(a: int, i: int, j: int) -> float:
        return float(pop.loc[a].iloc[i:j].sum() / 1e6)

    print(f"nascimentos × {fator:.4f}; pico em {total.idxmax()}")
    for a, ref in {2034: (137.5, 45.9), 2048: (125.2, 63.7), 2054: (118.6, 68.9)}.items():
        x = soma_idade(a, 3, 12), soma_idade(a, 12, 17)
        print(f"  {a}: 15 a 59 {x[0]:.1f} (IBGE {ref[0]}); 60+ {x[1]:.1f} (IBGE {ref[1]})")
    pib = {
        c: {a: ind_ativa[a] * np.exp(g * (a - ANO_BASE)) for a in (2030, 2035, 2050)}
        for c, g in cal["produtividade"].items()
    }
    print("PIB:", {c: {a: round(float(v), 3) for a, v in d.items()} for c, d in pib.items()})
    print("habitantes por domicílio:", {a: hab[a] for a in (2030, 2035, 2050)})
    print("pesos:", pesos)
    print("tendência dos setores:", cal["tendencia_setores"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
