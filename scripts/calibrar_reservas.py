"""Calibra o E&P da fase 5 (reservas da ANP), sem alvo do PDE.

Gera:
  dados/parametros/calibracao_reservas.yaml
  config/variaveis_reservas.yaml e config/dimensoes_reservas.yaml

As escolhas estão em docs/estimacao/petroleo_reservas.md (scripts/avaliar_reservas.py). Rode depois
de calibrar_ep.py e antes de `calibrar_precos_referencia.py --rodada fase5`.

    python scripts/calibrar_reservas.py
"""

from __future__ import annotations

import calendar
import sys
from pathlib import Path

import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from avaliar_reservas import previsao_empresas, resumo_adicoes, series  # noqa: E402

from nemsbr.tdm.constantes import BBL_POR_M3  # noqa: E402

ANO_BASE = 2025
AVISO = "# Gerado por scripts/calibrar_reservas.py. Não edite à mão.\n"
ELASTICIDADE_PRECO = 0.25  # oferta mundial no IEM da EIA (AEO2025); hipótese para o Brasil
ELASTICIDADE_CONSUMO_PROPRIO = 0.5  # do gás usado nas plataformas à produção bruta
ANOS_PRECO = 3
INICIO_PRECO = 2001  # o mesmo período da entrada média nas reservas


def do_ano_corrente(ano: int) -> tuple[float, dict[str, float], int]:
    """Média diária dos meses já publicados: petróleo (mil b/d), destino do gás (milhões de m³/d) e
    quantos meses são."""
    ep = pd.read_parquet(RAIZ / "dados/base/anp/ep_nacional_mensal.parquet")
    m = ep[ep.ano == ano].pivot_table(
        index="mes", columns="variavel", values="valor", aggfunc="sum"
    )
    m = m[(m.petroleo_m3 > 0) & (m.gas_disponivel_mil_m3 > 0)]  # sem dado, a ANP publica zero
    dias = sum(calendar.monthrange(ano, k)[1] for k in m.index)
    return (
        float(m.petroleo_m3.sum() * BBL_POR_M3 / 1e3 / dias),
        destino_anp(m.sum() / 1e3 / dias),
        len(m),
    )


def destino_anp(t: pd.Series) -> dict[str, float]:
    """O destino do gás com as séries da ANP. A reinjeção é o que fecha a produção: a série própria
    da ANP difere dela em até 1%."""
    d = {
        "bruta": t.gas_producao_mil_m3,
        "consumo_proprio": t.gas_consumo_proprio_mil_m3,
        "queima": t.gas_queima_perda_mil_m3,
        "disponivel": t.gas_disponivel_mil_m3,
    }
    d["reinjetado"] = d["bruta"] - d["consumo_proprio"] - d["queima"] - d["disponivel"]
    return {k: round(float(v), 4) for k, v in d.items()}


def do_ano_base() -> dict[str, float]:
    ep = pd.read_parquet(RAIZ / "dados/base/anp/ep_nacional_mensal.parquet")
    t = ep[ep.ano == ANO_BASE].groupby("variavel").valor.sum()
    return destino_anp(t / 1e3 / (366 if calendar.isleap(ANO_BASE) else 365))


def main() -> int:
    prod, res = series()
    empresas = previsao_empresas()
    prev = empresas.petroleo
    seguinte = ANO_BASE + 1
    pet, gas, meses = do_ano_corrente(seguinte)
    base = RAIZ / "dados/base"
    ipc = pd.read_parquet(base / "eua/cpi_anual.parquet").set_index("ano").valor
    brent = pd.read_parquet(base / "eia/brent_historico.parquet").set_index("ano").valor
    real = (brent * ipc[ANO_BASE] / ipc).loc[INICIO_PRECO:ANO_BASE]
    d = resumo_adicoes(prod, res)
    cal = {
        "ano_base": ANO_BASE,
        "unidades": {
            "producao": "mil b/d",
            "gas": "milhões m³/d (gás disponível)",
            "reservas": "milhões de barris",
            "brent": "US$ de 2025/bbl",
        },
        "producao_observada": {
            ANO_BASE: round(float(prod.petroleo[ANO_BASE]), 3),
            seguinte: round(pet, 3),
        },
        "gas_observado": {
            ANO_BASE: round(float(prod.gas[ANO_BASE]), 4),
            seguinte: gas["disponivel"],
        },
        "gas_destino_observado": {ANO_BASE: do_ano_base(), seguinte: gas},
        "previsao_empresas": {
            int(a): round(float(prev[a] / prev[a - 1]), 6) for a in prev.index if a > seguinte
        },
        "previsao_gas": {
            nome: {int(a): round(float(s[a] / s[a - 1]), 6) for a in empresas.index if a > seguinte}
            for nome, s in (
                ("bruta", empresas.gas_bruto),
                ("sem_injecao", empresas.gas_sem_reinjecao),
            )
        },
        "reservas_3p_ano_base": round(float(res["3P"][ANO_BASE]), 3),
        "adicoes_ano": {k: round(v, 3) for k, v in d.items()},
        "elasticidade_preco": ELASTICIDADE_PRECO,
        "anos_preco": ANOS_PRECO,
        "preco_medio_historico": round(float(real.mean()), 3),
        "brent_historico": {
            int(a): round(float(v), 3) for a, v in real.loc[ANO_BASE - ANOS_PRECO :].items()
        },
        "elasticidade_consumo_proprio": ELASTICIDADE_CONSUMO_PROPRIO,
        "notas": [
            f"{seguinte}: média diária dos {meses} meses já publicados pela ANP.",
            "Previsão das empresas: razão entre um ano e o anterior, não o nível.",
            f"Entrada nas reservas: média de 2001 a {ANO_BASE} (tendencia) e quartis das médias de "
            "dez anos (alto e baixo).",
            "Elasticidade-preço da entrada nas reservas: a da oferta mundial no IEM da EIA; não é "
            "estimativa para o Brasil.",
        ],
    }
    (RAIZ / "dados/parametros/calibracao_reservas.yaml").write_text(
        AVISO + yaml.safe_dump(cal, allow_unicode=True, sort_keys=False, width=100), "utf-8"
    )
    rot = {
        "atual": "Reservas totais (3P) de 2025, ainda não produzidas",
        "adicoes": "Reservas acrescentadas depois de 2025",
    }
    gas_rot = {
        "bruta": "Gás natural produzido",
        "reinjetado": "Reinjetado nos reservatórios",
        "consumo_proprio": "Usado nas plataformas e campos",
        "queima": "Queimado ou perdido",
        "disponivel": "Disponível para o mercado, antes das UPGNs",
    }
    (RAIZ / "config/dimensoes_reservas.yaml").write_text(
        AVISO
        + yaml.safe_dump({"setores": {**rot, **gas_rot}}, allow_unicode=True, sort_keys=False),
        "utf-8",
    )
    var = {
        "reservas_petroleo": {
            "descricao": "Reservas totais (3P) de petróleo em 31/12",
            "unidade": "milhões de barris",
            "regioes": ["BR"],
            "setores": [*rot, "total"],
            "piso": 1.0,
        },
        "gas_destino": {
            "descricao": "Destino do gás natural produzido",
            "unidade": "milhões m³/d",
            "regioes": ["BR"],
            "setores": list(gas_rot),
            "piso": 0.01,
        },
    }
    (RAIZ / "config/variaveis_reservas.yaml").write_text(
        AVISO + yaml.safe_dump({"variaveis": var}, allow_unicode=True, sort_keys=False), "utf-8"
    )
    print(yaml.safe_dump(cal, allow_unicode=True, sort_keys=False, width=100))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
