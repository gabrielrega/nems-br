"""Calibra o RFM-BR: geração distribuída, degraus do recurso e custo das renováveis (fase 5).

Lê o PDE 2035 (figuras 3-6, 3-19, 3-21, 3-22 e 9-18) em build/fontes. Gera:

  dados/base/pde2035/geracao_distribuida.parquet
  dados/parametros/calibracao_renovaveis.yaml
  config/variaveis_renovaveis.yaml e config/dimensoes_renovaveis.yaml

Rode depois de calibrar_expansao.py e calibrar_precos.py.

    python scripts/calibrar_renovaveis.py
"""

from __future__ import annotations

import io
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy.optimize import least_squares

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from calibrar_eletricidade import _figura  # noqa: E402
from calibrar_precos import TAXA_DESCONTO  # noqa: E402

from nemsbr.dados import mercado as dados_mercado  # noqa: E402
from nemsbr.rfm.renovaveis import difundir, mercado  # noqa: E402

ANO_BASE, FIM_PDE, FIM = 2025, 2035, 2050
ANOS = range(ANO_BASE, FIM + 1)
AVISO = "# Gerado por scripts/calibrar_renovaveis.py. Não edite à mão.\n"
VIDA = 25

# --- geração distribuída ---
SENSIBILIDADE = 0.3  # por ano de retorno (EPE, NT DEA-SEE 014/2022, modelo 4MD)
RETORNO_2025 = 3.2  # anos, residência de 4 kWp que paga a rede (Greener, junho de 2025)
CRESCIMENTO = 0.012  # consumidores por ano (hipótese, perto do ritmo dos domicílios no PDE)

# --- custo do investimento, em relação ao primeiro ano de cada série ---
# Solar e eólica: ATB 2025 do NREL (R&D). A eólica de 2050 supõe uma duplicação da capacidade
# mundial depois de 2035, com a taxa de aprendizado do ATB (10% e 14%), aqui no investimento
CUSTO = {
    "conservador": {
        "solar": {2024: 1.0, 2030: 0.89, 2040: 0.89 * 0.96, 2050: 0.89 * 0.96 * 0.98},
        "eolica": {2023: 1.0, 2035: 0.879, 2050: 0.879 * 0.90},
    },
    "moderado": {
        "solar": {2024: 1.0, 2030: 0.76, 2040: 0.76 * 0.72, 2050: 0.76 * 0.72 * 0.86},
        "eolica": {2023: 1.0, 2035: 0.771, 2050: 0.771 * 0.86},
    },
}
# O custo de bateria da ECP (R$ 5.500/kW, faixa 2) é a faixa média do PDE de 2030 a 2033 (figura
# 3-22): o índice da bateria vale 1 em 2032, e mais antes dele
ANO_CUSTO_BATERIA = 2032
COLUNA_BATERIA = {  # figura 3-22, projeção do NREL de 2025
    "conservador": "Projeção NREL 2025 - Máximo (US$/kWh)",
    "moderado": "Projeção NREL 2025 - Média (US$/kWh)",
}

# --- recurso ---
# Eólica em terra a 100 m: 309 GW no Nordeste e 234,4 no Sul, de 880,5 no país, dos quais 522
# viáveis (Pereira, INCT-Clima, 2016). A parcela viável do país vale para as duas regiões
VIAVEL = 522.0 / 880.5
EOLICA_MW = {"NE": 309e3 * VIAVEL, "S": 234.4e3 * VIAVEL}
# Solar: 307 GWp só na melhor faixa de irradiação, em área já antropizada (EPE, NT PR 04/18,
# tabela 30); a faixa seguinte tem 6.513 GWp com fator 2% menor. Corrente contínua por alternada
SOLAR_MW = 307e3 / 1.3
FAIXAS = {  # da figura 3-19; a faixa 1 fica com o que já existe
    "eolica": [f"Eólica Onshore - Faixa {i}" for i in (2, 3, 4)],
    "solar": [f"Fotovoltaica - Faixa {i}" for i in (2, 3)],
}


def _por_tipo(arquivo: bytes, aba: str) -> pd.Series:
    """Tabela de duas colunas do PDE: tipo de usina e valor."""
    t = pd.read_excel(io.BytesIO(arquivo), sheet_name=aba, header=None).iloc[:, :2].dropna()
    t = t[pd.to_numeric(t.iloc[:, 1], errors="coerce").notna()]
    return t.set_index(t.columns[0]).iloc[:, 0].astype(float)


def ajustar_gd(serie: pd.Series, custo: dict[int, float]) -> tuple[dict, pd.Series]:
    """p, q e o mercado potencial que reproduzem o PDE de 2026 a 2035 a partir do observado em 2025,
    com a tarifa de 2025. O histórico sozinho não identifica o mercado (docs)."""

    def cal(x):
        p, q, mp = np.exp(x)
        return {
            "ano_base": ANO_BASE,
            "capacidade_ano_base": float(serie[ANO_BASE]),
            "p": float(p),
            "q": float(q),
            "mercado_potencial": float(mp),
            "crescimento_mercado": CRESCIMENTO,
            "sensibilidade_retorno": SENSIBILIDADE,
            "retorno_ano_base": RETORNO_2025,
        }

    def simular(c, fim):
        n = {ANO_BASE: c["capacidade_ano_base"]}
        for a in range(ANO_BASE + 1, fim + 1):
            m = mercado(c, a, RETORNO_2025 * custo[a])
            n[a] = difundir(n[a - 1], m, c["p"], c["q"])
        return pd.Series(n)

    def erro(x):
        s = simular(cal(x), FIM_PDE)
        return (s / serie.reindex(s.index) - 1).to_numpy()

    r = min(
        (least_squares(erro, np.log([0.02, q, mp])) for q in (0.1, 0.3) for mp in (2e5, 4e5)),
        key=lambda r: r.cost,
    )
    c = cal(r.x)
    return c, simular(c, FIM)


def main() -> int:
    final = dados_mercado.ler_zip(RAIZ / "build/fontes/pde_relatorio_final.zip")
    ger = dados_mercado._arquivo(final, "03_Geração Centralizada")
    red = dados_mercado._arquivo(final, "09_Efici")
    gd = _figura(red, "Figura 9-18") * 1e3  # MW
    gd.columns = ["inferior", "referencia", "superior"]
    gd.rename_axis("ano").reset_index().to_parquet(
        RAIZ / "dados/base/pde2035/geracao_distribuida.parquet", index=False
    )
    solar = _figura(ger, "Figura 3-6")["Solar"] * 1e3
    central = solar - gd.referencia.reindex(solar.index)

    # RFM-3
    bat = _figura(ger, "Figura 3-22")
    custo = {"constante": {f: {a: 1.0 for a in ANOS} for f in ("solar", "eolica", "bateria")}}
    for cen, fontes in CUSTO.items():
        custo[cen] = {}
        for f, pontos in fontes.items():
            s = np.interp(list(ANOS), list(pontos), list(pontos.values()))
            custo[cen][f] = {a: round(float(x / s[0]), 6) for a, x in zip(ANOS, s, strict=True)}
        b = bat[COLUNA_BATERIA[cen]].dropna()
        custo[cen]["bateria"] = {
            a: round(float(b[min(a, FIM_PDE)] / b[ANO_CUSTO_BATERIA]), 6) for a in ANOS
        }

    # RFM-1
    cal_gd, trajetoria = ajustar_gd(gd.referencia, custo["conservador"]["solar"])
    precos = yaml.safe_load((RAIZ / "dados/parametros/calibracao_precos.yaml").read_text("utf-8"))
    cal_gd["tarifa_ano_base"] = precos["eletricidade"]["tarifa_ano_base"]["residencial"]

    # RFM-2
    invest = _por_tipo(ger, "Figura 3-19")
    encargos = _por_tipo(ger, "Figura 3-21")
    crf = TAXA_DESCONTO / (1 - (1 + TAXA_DESCONTO) ** -VIDA)
    ele = yaml.safe_load(
        (RAIZ / "dados/parametros/calibracao_eletricidade.yaml").read_text("utf-8")
    )
    sub = ele["subsistemas"]
    existente = _figura(ger, "Figura 3-6") * 1e3
    cresce = float(existente["EOLICA"][FIM_PDE] / existente["EOLICA"][ANO_BASE])
    recurso: dict[str, dict] = {"eolica": {}, "solar": {}}

    def degrau(f: str, i: int, mw: float | None) -> dict:
        a, b = FAIXAS[f][0], FAIXAS[f][i]
        return {
            "mw": None if mw is None else round(mw, 1),
            "investimento_anual_extra": round(float(invest[b] - invest[a]) * crf, 3),
            "encargos_extra": round(float(encargos[b] - encargos[a]), 3),
        }

    for s, total in EOLICA_MW.items():
        livre = total - sub[s]["capacidade"].get("eolica", 0.0) * cresce
        # um terço do recurso livre em cada faixa; a última segue aberta, no recurso menos viável
        recurso["eolica"][s] = [degrau("eolica", i, livre / 3 if i < 2 else None) for i in range(3)]
    livre = SOLAR_MW - float(central[FIM_PDE])
    for s in ("SE", "NE"):  # metade em cada subsistema (hipótese); não chega a limitar
        recurso["solar"][s] = [degrau("solar", 0, livre / 2), degrau("solar", 1, None)]

    cal = {
        "ano_base": ANO_BASE,
        "geracao_distribuida": cal_gd,
        "solar": {
            "capacidade_ano_base": round(float(solar[ANO_BASE]), 3),
            "centralizada_contratada": {int(a): round(float(x), 3) for a, x in central.items()},
        },
        "custo": custo,
        "recurso": recurso,
    }
    (RAIZ / "dados/parametros/calibracao_renovaveis.yaml").write_text(
        AVISO + yaml.safe_dump(cal, allow_unicode=True, sort_keys=False), "utf-8"
    )
    var = {
        "renovaveis_custo": (
            "Custo do investimento por fonte em relação ao da calibração da ECP (RFM-3)",
            "índice",
            ["solar", "eolica", "bateria"],
            0.001,
        ),
        "geracao_distribuida": (
            "Micro e minigeração distribuída: capacidade, acréscimo desde 2025 e mercado potencial",
            "MW",
            ["capacidade", "acrescimo", "mercado"],
            1.0,
        ),
        "geracao_distribuida_retorno": (
            "Tempo de retorno de um sistema distribuído",
            "anos",
            ["total"],
            0.01,
        ),
    }
    corpo = {
        k: {"descricao": d, "unidade": u, "regioes": ["BR"], "setores": s, "piso": p}
        for k, (d, u, s, p) in var.items()
    }
    setores = {
        "capacidade": "Capacidade instalada",
        "acrescimo": "Acréscimo desde 2025",
        "mercado": "Mercado potencial ao retorno do ano",
    }
    for nome, d in (("variaveis", corpo), ("dimensoes", setores)):
        chave = "variaveis" if nome == "variaveis" else "setores"
        (RAIZ / f"config/{nome}_renovaveis.yaml").write_text(
            AVISO + yaml.safe_dump({chave: d}, allow_unicode=True, sort_keys=False), "utf-8"
        )
    print({k: round(v, 4) for k, v in cal_gd.items()})
    comp = pd.DataFrame({"modelo": trajetoria, "PDE": gd.referencia.reindex(trajetoria.index)})
    print((comp / 1e3).loc[[2025, 2026, 2030, 2035, 2040, 2050]].round(1))
    print(yaml.safe_dump(recurso))
    print({c: {f: s[2050] for f, s in v.items()} for c, v in custo.items()})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
