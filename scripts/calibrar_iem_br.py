"""Calibra o IEM-BR e gera os arquivos que ele usa.

Gera:
  dados/parametros/iem_br.yaml                 razões de preço por fluxo e coeficientes
  dados/espelhos/comercio_exterior_ano_base.parquet  volumes do ano base, repetidos
  config/variaveis_iem.yaml                    variáveis do IEM-BR e do saldo externo

Os parâmetros do IEM da EIA (AEO2025) usados aqui estão em dados/parametros/iem_eia_aeo2025.yaml.

    python scripts/calibrar_iem_br.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from nemsbr.iem.calibracao import VOLUME_MINIMO, calibrar, coeficiente_tipo  # noqa: E402

ANO_BASE = 2025
JANELA_HISTORICA = (2016, 2025)
HORIZONTE = (2025, 2050)
AVISO = "# Gerado por scripts/calibrar_iem_br.py. Não edite à mão.\n"


def main() -> int:
    anp = pd.read_parquet(RAIZ / "dados/base/anp/comercio_exterior_anual.parquet")
    brent = pd.read_parquet(RAIZ / "dados/base/eia/brent_historico.parquet")
    eia = yaml.safe_load((RAIZ / "dados/parametros/iem_eia_aeo2025.yaml").read_text("utf-8"))
    r_hs = float(eia["razao_pesado_acido"][ANO_BASE])

    cal = calibrar(anp, brent, ANO_BASE, JANELA_HISTORICA)
    f = cal.fluxos
    petroleo = f[f["produto"] == "PETRÓLEO"]
    derivados = f[f["produto"] != "PETRÓLEO"]

    params = {
        "ano_base": ANO_BASE,
        "unidade_preco": f"US$ de {ANO_BASE}/bbl",
        "brent_ano_base": float(brent.set_index("ano").loc[ANO_BASE, "valor"]),
        "janela_historica": list(JANELA_HISTORICA),
        "volume_minimo_mil_bbl_dia": VOLUME_MINIMO,
        "cobertura_do_valor_no_ano_base": round(cal.cobertura_valor, 6),
        "petroleo": {
            r.fluxo: {
                "k": round(float(r.k), 6),
                "coeficiente_tipo": round(coeficiente_tipo(float(r.k), r_hs), 6),
                "k_media_historica": round(float(r.k_media), 6),
                "k_faixa_historica": [round(float(r.k_min), 6), round(float(r.k_max), 6)],
                "volume_ano_base": round(float(r.volume), 6),
            }
            for r in petroleo.itertuples()
        },
        "derivados": {
            r.fluxo: {
                "produto": r.produto,
                "k": round(float(r.k), 6),
                "k_media_historica": round(float(r.k_media), 6),
                "k_faixa_historica": [round(float(r.k_min), 6), round(float(r.k_max), 6)],
                "volume_ano_base": round(float(r.volume), 6),
            }
            for r in derivados.itertuples()
        },
        "fluxos_excluidos": {
            r.fluxo: {
                "volume_ano_base": round(float(r.volume), 6),
                "valor_usd_ano_base": round(float(r.valor_usd), 2),
            }
            for r in cal.excluidos.itertuples()
        },
    }
    (RAIZ / "dados/parametros").mkdir(parents=True, exist_ok=True)
    (RAIZ / "dados/parametros/iem_br.yaml").write_text(
        AVISO + yaml.safe_dump(params, allow_unicode=True, sort_keys=False), encoding="utf-8"
    )

    # Espelho: volumes do ano base repetidos até o fim do horizonte. Fica até o E&P, o refino
    # e as demandas (fases 2 a 4) existirem.
    anos = range(HORIZONTE[0], HORIZONTE[1] + 1)
    esp = pd.DataFrame(
        [
            {
                "variavel": "comercio_volume",
                "regiao": "BR",
                "setor": r.fluxo,
                "ano": a,
                "valor": float(r.volume),
            }
            for r in f.itertuples()
            for a in anos
        ]
    )
    (RAIZ / "dados/espelhos").mkdir(parents=True, exist_ok=True)
    esp.to_parquet(RAIZ / "dados/espelhos/comercio_exterior_ano_base.parquet", index=False)

    fl_petroleo = list(petroleo["fluxo"])
    fl_derivados = list(derivados["fluxo"])
    unidade = params["unidade_preco"]
    variaveis = {
        "iem_preco_pesado_acido": {
            "descricao": "IEM-BR: preço do petróleo pesado ácido (r_hs · Brent)",
            "unidade": unidade,
            "regioes": ["MUNDO"],
            "setores": ["total"],
            "piso": 0.01,
        },
        "iem_preco_petroleo": {
            "descricao": "IEM-BR: preço do petróleo brasileiro exportado e do importado",
            "unidade": unidade,
            "regioes": ["BR"],
            "setores": fl_petroleo,
            "piso": 0.01,
        },
        "iem_preco_derivado": {
            "descricao": "IEM-BR: preço FOB de derivados importados e exportados",
            "unidade": unidade,
            "regioes": ["BR"],
            "setores": fl_derivados,
            "piso": 0.01,
        },
        "comercio_volume": {
            "descricao": "Volume de comércio exterior de petróleo e derivados",
            "unidade": "mil bbl/d",
            "regioes": ["BR"],
            "setores": fl_petroleo + fl_derivados,
            "piso": 0.001,
        },
        "comercio_valor": {
            "descricao": "Valor do comércio exterior e saldo externo de petróleo e derivados",
            "unidade": f"US$ milhões de {ANO_BASE}/ano",
            "regioes": ["BR"],
            "setores": fl_petroleo
            + fl_derivados
            + ["saldo_petroleo", "saldo_derivados", "saldo_total"],
            "piso": 0.01,
        },
    }
    (RAIZ / "config/variaveis_iem.yaml").write_text(
        AVISO + yaml.safe_dump({"variaveis": variaveis}, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )

    print(f"ano base {ANO_BASE}: {len(f)} fluxos, cobertura do valor {cal.cobertura_valor:.2%}")
    print(f[["fluxo", "volume", "k", "k_media", "k_min", "k_max"]].round(3).to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
