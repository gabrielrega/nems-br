"""Monta, a partir do pacote do IEO2023 baixado, o barramento e os parâmetros da W1.

Lê build/weps/ieo2023 (scripts/weps_baixar.py) e grava, tudo em build/weps (fora do git):
  barramento_ieo2023_r.parquet   macro, preços e consumo dos edifícios, 2021–2050, no formato
                                 do barramento (os espelhos da W1 leem daqui)
  parametros_edificios.yaml      coeficientes, multiplicadores e ano base dos módulos
                                 residencial e comercial
  parametros_convergencia.yaml   tolerâncias de convergência por combustível, setor e região
  barramento_wham_r.parquet      demandas, Brent e Henry Hub do WHAM (W2)
  transportes.npz                parâmetros do módulo de transportes e os três casos (W3)
  w3.npz                         consumo, produção, geração e carvão de cinco casos (W3)
Grava também, no repositório, só nomes: config/dimensoes_weps.yaml, config/variaveis_weps.yaml e
os mesmos arquivos com o final _weps_wham.

    python scripts/weps_importar.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from weps import (  # noqa: E402
    REGIOES,
    ULTIMO_ANO,
    ULTIMO_ANO_HISTORICO,
    transportes_dados,
    w3_dados,
    wham_dados,
    wham_entradas,
)
from weps.restart import historico_edificios, ler_barramento  # noqa: E402

ORIGEM = RAIZ / "build/weps/ieo2023"
RESTART = ORIGEM / "Inputs/Restart_final_R.hdf5"
ENTRADAS = {
    "rs": ORIGEM / "Source/models/residential/inputs/ResInput.xlsx",
    "cm": ORIGEM / "Source/models/commercial/inputs/ComInput.xlsx",
}
AVISO = "# Gerado por scripts/weps_importar.py. Não edite à mão.\n"
COMBUSTIVEIS = {
    "mg": "gasolina",
    "ds": "diesel",
    "rs": "óleo combustível",
    "ks": "querosene",
    "lg": "GLP",
    "ng": "gás natural",
    "cl": "carvão",
    "el": "eletricidade",
    "ht": "calor",
    "bm": "biomassa",
    "sl": "solar",
}
SETORES = {"rs": "residencial", "cm": "comercial"}


def _coeficientes(sec: str) -> dict:
    co = pd.read_excel(ENTRADAS[sec], sheet_name="Coefficients")
    mu = pd.read_excel(ENTRADAS[sec], sheet_name="MultFactors")
    driver = "Income" if sec == "rs" else "SGO"
    out = {}
    anos = list(range(ULTIMO_ANO_HISTORICO + 1, ULTIMO_ANO + 1))
    mu["fuel"] = mu["fuel"].str.lower()
    mu = mu.set_index(["region", "fuel"])
    for _, c in co.iterrows():
        f, r = c["fuel"].lower(), c["region"].upper()
        mult_d = float(c.get(f"{driver}ElasMult", 1.0)) if sec == "cm" else 1.0
        mult_p = float(c.get("PrcElasMult", 1.0)) if sec == "cm" else 1.0
        out.setdefault(f, {})[r] = {
            "elasticidade_atividade": float(c[f"{driver}Elas"]) * mult_d,
            "defasagem_atividade": float(c[f"{driver}Lag"]),
            "elasticidade_preco": float(c["PrcElas"]) * mult_p,
            "defasagem_preco": float(c["PrcLag"]),
            "tendencia": float(c["TrendGR"]),
            "multiplicador": [float(mu.loc[(c["region"], f), a]) for a in anos],
        }
    return out


PRODUTOS_WHAM = {
    "gasoline": "gasolina",
    "distillate": "diesel e gasóleo",
    "kerojet": "querosene",
    "lpg_rf": "GLP",
    "resid": "óleo combustível",
    "pet_other_x": "outros derivados",
    "pet_seq": "asfalto e derivados não queimados",
    "petcoke_mktd": "coque de petróleo",
    "natgas": "gás natural",
}
TIPOS_WHAM = {
    "heavy_sour": "pesado ácido",
    "heavy_sweet": "pesado doce",
    "med_sour": "médio ácido",
    "med_sweet": "médio doce",
    "light_sweet": "leve doce",
    "condensate": "condensado",
}


def importar_wham() -> int:
    """W2: entradas do WHAM no formato do barramento e o registro das variáveis dele."""
    anos = list(range(ULTIMO_ANO_HISTORICO, ULTIMO_ANO + 1))
    d = wham_dados.carregar(RAIZ)
    e = wham_entradas.carregar(RAIZ, d, anos)
    x = e.demanda.rename(columns={"ieo": "regiao", "produto": "setor"})
    partes = [x.assign(variavel="weps_wham_demanda")]
    for var, s in (("weps_brent", e.brent), ("weps_henry_hub", e.henry_hub)):
        partes.append(
            pd.DataFrame(
                {"regiao": "MUNDO", "setor": "total", "ano": s.index, "valor": s.values}
            ).assign(variavel=var)
        )
    bar = pd.concat(partes)[["variavel", "regiao", "setor", "ano", "valor"]]
    bar = bar[bar.ano > ULTIMO_ANO_HISTORICO].astype({"valor": float, "ano": int})
    bar.to_parquet(RAIZ / "build/weps/barramento_wham_r.parquet", index=False)

    oferta = [r[4:] for r in d.oferta]
    dims = {
        "regioes": {r: f"WHAM, oferta: {r}" for r in oferta if r not in REGIOES},
        "grupos_regionais": {"weps_oferta": oferta},
        "setores": {k: f"WHAM: {v}" for k, v in {**PRODUTOS_WHAM, **TIPOS_WHAM}.items()},
    }
    mbd, bcfd = "milhões de b/d", "bilhões de pés cúbicos por dia"
    um = ["total"]

    def var(descricao, unidade, setores, regioes=REGIOES, piso=0.01):
        return {
            "descricao": descricao,
            "unidade": unidade,
            "setores": list(setores),
            "regioes": regioes,
            "piso": piso,
        }

    variaveis = {
        "weps_wham_demanda": var(
            "Demanda por produto, sem o consumo do refino", f"{mbd}; gás em {bcfd}", PRODUTOS_WHAM
        ),
        "weps_brent": var("Brent, dado ao WHAM", "US$ de 2015/b", um, ["MUNDO"]),
        "weps_henry_hub": var("Henry Hub", "milhões de US$ de 2015/Bcf", um, ["MUNDO"]),
        "weps_petroleo_producao": var("Produção de petróleo", mbd, [*um, *TIPOS_WHAM], oferta),
        "weps_gas_producao": var("Produção de gás, com as perdas", bcfd, um, piso=0.1),
        "weps_lgn_producao": var("Líquidos de gás natural", mbd, um),
        "weps_refino_carga": var("Carga de petróleo do refino", mbd, um),
        "weps_gas_importacao_liquida": var("Importação líquida de gás", bcfd, um, piso=0.1),
        "weps_petroleo_importacao_liquida": var("Importação líquida de petróleo", mbd, um),
        "weps_derivados_importacao_liquida": var(
            "Importação líquida de derivados e líquidos de gás natural", mbd, um
        ),
        "weps_wham_preco": var(
            "Preço ao transporte (líquidos) e no atacado (gás)",
            "US$ de 2015 por milhão de Btu",
            ["gasoline", "distillate", "kerojet", "lpg_rf", "natgas"],
        ),
    }
    for nome, conteudo in (("dimensoes", dims), ("variaveis", {"variaveis": variaveis})):
        (RAIZ / f"config/{nome}_weps_wham.yaml").write_text(
            AVISO + yaml.safe_dump(conteudo, allow_unicode=True, sort_keys=False, width=100),
            "utf-8",
        )
    return len(bar)


def main() -> int:
    if not RESTART.exists():
        raise SystemExit("rode antes: python scripts/weps_baixar.py")
    anos = list(range(ULTIMO_ANO_HISTORICO, ULTIMO_ANO + 1))
    bar = ler_barramento(RESTART, anos)
    (RAIZ / "build/weps").mkdir(parents=True, exist_ok=True)
    bar.to_parquet(RAIZ / "build/weps/barramento_ieo2023_r.parquet", index=False)

    base = bar[bar.ano == ULTIMO_ANO_HISTORICO]

    def ano_base(var: str, setor: str) -> dict[str, float]:
        x = base[(base.variavel == var) & (base.setor == setor)].set_index("regiao")["valor"]
        return {r: float(x[r]) for r in REGIOES}

    params = {
        "ultimo_ano_historico": ULTIMO_ANO_HISTORICO,
        "ultimo_ano": ULTIMO_ANO,
        "fonte": "WEPS IEO2023, Restart_final_R.hdf5, ResInput.xlsx e ComInput.xlsx",
        "setores": {},
    }
    for sec in ("rs", "cm"):
        coef = _coeficientes(sec)
        hist = historico_edificios(RESTART, sec, ULTIMO_ANO_HISTORICO)
        precos = {f: ano_base("weps_preco", f"{f}_{sec}") for f in coef}
        params["setores"][sec] = {
            "consumo_ano_base": hist,
            "preco_ano_base": precos,
            "coeficientes": coef,
        }
    renda = ano_base("weps_renda_disponivel_ppp", "total")
    pop = ano_base("weps_populacao", "total")
    params["setores"]["rs"]["atividade_ano_base"] = {r: renda[r] / pop[r] for r in REGIOES}
    params["setores"]["cm"]["atividade_ano_base"] = ano_base("weps_producao_bruta_ppp", "services")
    (RAIZ / "build/weps/parametros_edificios.yaml").write_text(
        AVISO + yaml.safe_dump(params, allow_unicode=True, sort_keys=False, width=100), "utf-8"
    )

    tol = pd.read_excel(
        ORIGEM / "Inputs/MainInput-RefCase.xlsx", sheet_name="QtyConvTol", skiprows=5
    )
    tol = tol.rename(columns={tol.columns[0]: "fuel", tol.columns[1]: "sector"})
    conv = {"quantidade": {}, "piso_quantidade": 2.0, "gpa_convergido": 3.5}
    for _, row in tol.iterrows():
        if pd.isna(row["fuel"]):
            continue
        conv["quantidade"][f"{row['fuel']}_{row['sector']}"] = {r: float(row[r]) for r in REGIOES}
    (RAIZ / "build/weps/parametros_convergencia.yaml").write_text(
        AVISO + yaml.safe_dump(conv, allow_unicode=True, sort_keys=False), "utf-8"
    )

    # --- registro (só nomes) -------------------------------------------------------------
    setores = {"total": "Total"}
    for s in sorted(set(bar.setor) - {"total"}):
        if "_" in s and s[-2:] in SETORES and s[:2] in COMBUSTIVEIS:
            setores[s] = f"WEPS: {COMBUSTIVEIS[s[:2]]}, {SETORES[s[-2:]]}"
        else:
            setores[s] = f"WEPS (produção bruta): {s}"
    regioes = {r: f"WEPS: {r}" for r in REGIOES}
    (RAIZ / "config/dimensoes_weps.yaml").write_text(
        AVISO
        + yaml.safe_dump(
            {"regioes": regioes, "grupos_regionais": {"weps": REGIOES}, "setores": setores},
            allow_unicode=True,
            sort_keys=False,
        ),
        "utf-8",
    )
    s_go = sorted(set(bar[bar.variavel == "weps_producao_bruta_ppp"].setor))
    s_preco = sorted(set(bar[bar.variavel == "weps_preco"].setor))
    s_q = sorted(set(bar[bar.variavel == "weps_consumo"].setor))
    variaveis = {
        "weps_pib_ppp": {
            "descricao": "PIB em paridade de poder de compra (GLAM)",
            "unidade": "bilhões de US$ de 2015 (PPC)",
            "setores": ["total"],
        },
        "weps_populacao": {
            "descricao": "População (GLAM)",
            "unidade": "milhões",
            "setores": ["total"],
        },
        "weps_renda_disponivel_ppp": {
            "descricao": "Renda disponível em PPC (GLAM)",
            "unidade": "bilhões de US$ de 2015 (PPC)",
            "setores": ["total"],
        },
        "weps_producao_bruta_ppp": {
            "descricao": "Produção bruta por setor em PPC (GLAM)",
            "unidade": "bilhões de US$ de 2015 (PPC)",
            "setores": s_go,
        },
        "weps_preco": {
            "descricao": "Preço ao consumidor (p + a do restart)",
            "unidade": "US$ de 2015 por milhão de Btu",
            "setores": s_preco,
        },
        "weps_consumo": {
            "descricao": "Consumo de energia por combustível e setor",
            "unidade": "trilhões de Btu",
            "setores": s_q,
        },
    }
    for v in variaveis.values():
        v["regioes"] = REGIOES
        v["piso"] = 0.01
    (RAIZ / "config/variaveis_weps.yaml").write_text(
        AVISO + yaml.safe_dump({"variaveis": variaveis}, allow_unicode=True, sort_keys=False),
        "utf-8",
    )
    print(f"WHAM: {importar_wham()} linhas")
    print(f"transportes: {transportes_dados.importar(RAIZ).relative_to(RAIZ)}")
    print(f"W3: {w3_dados.importar(RAIZ).relative_to(RAIZ)}")
    print(f"barramento: {len(bar)} linhas; setores de consumo: {s_q}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
