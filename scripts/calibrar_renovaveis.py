"""Calibra o RFM-BR: geração distribuída, degraus do recurso e custo das renováveis (fase 5).

A geração distribuída sai do cadastro da ANEEL, do preço dos sistemas, da tarifa e do consumo do
BEN, sem o PDE. Do PDE 2035 vêm dados de custo e a capacidade contratada (figuras 3-6, 3-19, 3-21 e
3-22); a projeção de geração distribuída dele (figura 9-18) é gravada só para a comparação. Gera:

  dados/base/pde2035/geracao_distribuida.parquet
  dados/parametros/calibracao_renovaveis.yaml
  config/variaveis_renovaveis.yaml e config/dimensoes_renovaveis.yaml

  docs/estimacao/geracao_distribuida.md

Rode depois de montar_base_difusao.py, calibrar_demandas.py, calibrar_expansao.py e
calibrar_precos.py.

    python scripts/calibrar_renovaveis.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy.optimize import least_squares

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

import contratadas  # noqa: E402
import custos_fontes  # noqa: E402
from calibrar_eletricidade import _figura  # noqa: E402
from custos_fontes import EXPORTADO_CANA  # noqa: E402

from nemsbr.dados import mercado as dados_mercado  # noqa: E402
from nemsbr.rfm.renovaveis import difundir, fator_fio_b  # noqa: E402

ANO_BASE, FIM_CONTRATOS, FIM = 2025, 2035, 2050
ANOS = range(ANO_BASE, FIM + 1)
AVISO = "# Gerado por scripts/calibrar_renovaveis.py. Não edite à mão.\n"

# --- geração distribuída ---
SENSIBILIDADE = 0.3  # por ano de retorno (EPE, NT DEA-SEE 014/2022, modelo 4MD)
RETORNO_2025 = 3.2  # anos, residência de 4 kWp que paga a rede (Greener, junho de 2025)
SETORES_BT = ["residencial", "comercial", "publico", "agropecuario"]  # quem instala (BEN)
GERACAO_2025 = 54_483.0  # GWh da micro e minigeração (EPE, painel de MMGD)
# Telhado próprio: 67% dos domicílios são próprios (PNAD Contínua 2025, IBGE) e 84% são casas; o
# produto supõe que as duas coisas são independentes
TELHADO = 0.67 * 0.84
# Lei 14.300/2022: parcela do fio B que a energia injetada paga. De 2029 em diante, paga tudo (a
# regra definitiva ainda depende da ANEEL)
FIO_B = {2023: 0.15, 2024: 0.30, 2025: 0.45, 2026: 0.60, 2027: 0.75, 2028: 0.90, 2029: 1.0}
INJETADA, PESO_FIO_B = 0.70, 0.28  # hipóteses: parcela injetada e peso do fio B na tarifa
INICIO_AJUSTE = 2015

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
# Bateria de quatro horas: NREL, Cost Projections for Utility-Scale Battery Storage, 2025, casos
# alto e médio (US$/kWh). O custo da ECP é o do leilão para entrega em 2028, em que o índice
# vale 1
ANO_CUSTO_BATERIA = 2028
BATERIA = {
    "conservador": {2025: 350, 2028: 360, 2030: 354, 2035: 339, 2050: 307},
    "moderado": {2025: 321, 2028: 293, 2030: 279, 2035: 243, 2050: 178},
}

# Parte importada do investimento. Solar: módulos (51%) e inversores (6%) de uma usina brasileira
# (Greener, 2021); 99% dos módulos vieram de fora em 2024 (BNDES). Eólica: metade dos equipamentos,
# que são 70% do custo (EPE, 2021). Bateria: as células e a eletrônica. As duas últimas são hipótese
IMPORTADA = {"solar": 0.57, "eolica": 0.35, "bateria": 0.60}

# --- recurso ---
# Eólica em terra a 100 m: 309 GW no Nordeste e 234,4 no Sul, de 880,5 no país, dos quais 522
# viáveis (Pereira, INCT-Clima, 2016). A parcela viável do país vale para as duas regiões
VIAVEL = 522.0 / 880.5
EOLICA_MW = {"NE": 309e3 * VIAVEL, "S": 234.4e3 * VIAVEL}
# Solar: 307 GWp só na melhor faixa de irradiação, em área já antropizada (EPE, NT PR 04/18,
# tabela 30); a faixa seguinte tem 6.513 GWp com fator 2% menor. Corrente contínua por alternada
SOLAR_MW = 307e3 / 1.3
# --- bagaço (RFM-4) ---
CANA_2025 = 673.2  # milhões de t, safra 2025/26 (Conab, 4º levantamento)
ACUCAR_2025, ETANOL_2025 = 44.2, {"anidro": 10.12, "hidratado": 17.21}  # milhões de t e m³, idem
# kg de ATR por kg de açúcar e por litro de etanol (Consecana)
ATR_ACUCAR, ATR_ETANOL = 1.0495, {"anidro": 1.7651, "hidratado": 1.6913}
# kWh por t de cana só com o bagaço, caldeira de alta pressão e turbina de condensação: 85,6
# (Revista Processos Químicos, SENAI) e 87 (Revista Opiniões)
EXPORTAVEL = 86.0


def historico_gd() -> pd.DataFrame:
    """Capacidade no fim do ano (MW), consumo de baixa tensão e tempo de retorno, 2012–2026."""
    pasta = RAIZ / "dados/base/difusao"
    cad = pd.read_parquet(pasta / "geracao_distribuida.parquet")
    d = pd.DataFrame({"mw": cad.groupby("ano").mw.sum().cumsum()})
    d = d.loc[2012:]
    ben = pd.read_parquet(RAIZ / "dados/base/ben/ben_consolidado.parquet")
    ben = ben[(ben.fonte_id == "eletricidade") & ben.conta_id.isin(SETORES_BT)]
    consumo = ben.groupby("ano").valor.sum()
    d["consumo"] = (consumo / consumo[ANO_BASE]).reindex(d.index).ffill()
    tar = pd.read_parquet(pasta / "tarifa_residencial.parquet").set_index("ano")
    p = pd.read_csv(pasta / "preco_solar.csv")
    nominal = np.exp(np.interp(d.index, p.ano, np.log(p.preco_nominal)))
    real = pd.Series(nominal, d.index) / tar.ipca.reindex(d.index)
    fio = {a: fator_fio_b(FIO_B, a, INJETADA * PESO_FIO_B) for a in d.index}
    d["retorno"] = (
        RETORNO_2025
        * real
        / real[ANO_BASE]
        / tar.tarifa_real.reindex(d.index)
        * fio[ANO_BASE]
        / pd.Series(fio)
    )
    return d


def ajustar_gd(d: pd.DataFrame, potencial: float, ini: int, fim: int) -> tuple[dict, pd.Series]:
    """p e q da difusão nos acréscimos anuais de `ini` a `fim`, com o mercado dado por fora."""

    def simular(p, q):
        n = {ini: d.mw[ini]}
        for a in range(ini + 1, fim + 1):
            m = potencial * d.consumo[a] * np.exp(-SENSIBILIDADE * d.retorno[a])
            n[a] = difundir(n[a - 1], m, p, q)
        return pd.Series(n)

    obs = d.mw.loc[ini:fim].diff().dropna()

    def erro(x):
        return (simular(*np.exp(x)).diff().dropna() - obs) / np.sqrt(obs * obs.max())

    r = min(
        (least_squares(erro, np.log([0.02, q]), bounds=(-12, 2)) for q in (0.1, 0.3, 0.8)),
        key=lambda r: r.cost,
    )
    p, q = np.exp(r.x)
    return {"p": float(p), "q": float(q), "custo": float(r.cost)}, simular(p, q)


def avaliar_gd(d: pd.DataFrame, potencial: float, ultimo: int) -> pd.DataFrame:
    """Origem móvel: erro relativo da capacidade, com o retorno e o consumo observados."""
    linhas = []
    for o in range(2020, ultimo):
        c, _ = ajustar_gd(d, potencial, INICIO_AJUSTE, o)
        n = d.mw[o]
        for h in range(1, ultimo - o + 1):
            a = o + h
            m = potencial * d.consumo[a] * np.exp(-SENSIBILIDADE * d.retorno[a])
            n = difundir(n, m, c["p"], c["q"])
            passo = d.mw[o] - d.mw[o - 1]
            linhas.append(
                (o, h, n / d.mw[a] - 1, (d.mw[o] + h * passo) / d.mw[a] - 1, d.mw[o] / d.mw[a] - 1)
            )
    return pd.DataFrame(linhas, columns=["origem", "horizonte", "difusao", "acrescimo", "parado"])


def documentar_gd(d, cal, avals, pde, por_potencial) -> None:
    x = ["# Geração distribuída: histórico, mercado e difusão (gerado)", ""]
    x += [
        "Gerado por `scripts/calibrar_renovaveis.py`. Capacidade do cadastro da ANEEL pela data de "
        "conexão; as conexões chegam ao cadastro com atraso, então o último ano está incompleto. "
        "Preço da Greener, tarifa real do IPCA, consumo do BEN (2026 repete 2025).",
        "",
        "| ano | GW | retorno, anos | mercado de referência, GW |",
        "|---|---:|---:|---:|",
    ]
    for a in d.index[d.index >= INICIO_AJUSTE]:
        m = cal["potencial"]["referencia"]["mw"] * d.consumo[a]
        m *= np.exp(-SENSIBILIDADE * d.retorno[a])
        x.append(f"| {a} | {d.mw[a] / 1e3:.1f} | {d.retorno[a]:.1f} | {m / 1e3:.0f} |")
    x += [
        "",
        "## O histórico não identifica o mercado",
        "",
        "Ajuste de `p` e `q` com o mercado potencial fixo em cada valor (GW, antes do retorno). O "
        "erro é a soma dos quadrados dos acréscimos. O melhor ajuste é um mercado pequeno, quase "
        "esgotado, porque os acréscimos pararam de crescer em 2025; um mercado três vezes maior "
        "ajusta um pouco pior e leva a 2050 muito diferente. Por isso o mercado vem do consumo: a "
        "potência que geraria tudo o que residências, comércio, setor público e agropecuária "
        "consomem, vezes a parcela com telhado próprio (referência) ou a mesma "
        "acrescida da geração remota de hoje (amplo). A referência é a que erra "
        "menos na origem móvel, abaixo.",
        "",
        "| potencial | p | q | erro |",
        "|---:|---:|---:|---:|",
    ]
    x += [f"| {k:.0f} | {c['p']:.3f} | {c['q']:.3f} | {c['custo']:.3f} |" for k, c in por_potencial]
    x += [
        "",
        "## Origem móvel (2020 a 2025, até 2026)",
        "",
        "Erro médio absoluto da capacidade, em %. Retorno e consumo observados.",
        "",
        "| horizonte | difusão, referência | difusão, amplo | mesmo acréscimo do último ano | "
        "sem crescimento |",
        "|---:|---:|---:|---:|---:|",
    ]
    ref, amp = avals["referencia"], avals["amplo"]
    for h in sorted(ref.horizonte.unique()):
        r, t = ref[ref.horizonte == h], amp[amp.horizonte == h]
        v = [r.difusao, t.difusao, r.acrescimo, r.parado]
        x.append(f"| {h} | " + " | ".join(f"{100 * k.abs().mean():.0f}" for k in v) + " |")
    v = [k.abs().mean() * 100 for k in (ref.difusao, amp.difusao, ref.acrescimo, ref.parado)]
    x.append("| média | " + " | ".join(f"{k:.0f}" for k in v) + " |")
    x += [
        "",
        "## Comparação com o PDE 2035",
        "",
        "O PDE não entra na calibração. Ele parte de "
        f"{pde[ANO_BASE] / 1e3:.1f} GW no fim de 2025 e põe {pde[2026] / 1e3:.1f} no fim de 2026. "
        f"O cadastro da ANEEL tem {d.mw[ANO_BASE] / 1e3:.1f} e {d.mw[2026] / 1e3:.1f} (até 23 de "
        "dezembro).",
        "",
    ]
    (RAIZ / "docs/estimacao/geracao_distribuida.md").write_text("\n".join(x), "utf-8")


def main() -> int:
    final = dados_mercado.ler_zip(RAIZ / "build/fontes/pde_relatorio_final.zip")
    red = dados_mercado._arquivo(final, "09_Efici")
    gd = _figura(red, "Figura 9-18") * 1e3  # MW
    gd.columns = ["inferior", "referencia", "superior"]
    gd.rename_axis("ano").reset_index().to_parquet(
        RAIZ / "dados/base/pde2035/geracao_distribuida.parquet", index=False
    )
    # usinas existentes e em obra ou com contrato, em média no ano (ANEEL)
    central = contratadas.renovaveis(*contratadas.ler(RAIZ)).solar

    # RFM-3
    custo = {"constante": {f: {a: 1.0 for a in ANOS} for f in ("solar", "eolica", "bateria")}}
    for cen, fontes in CUSTO.items():
        custo[cen] = {}
        for f, pontos in fontes.items():
            s = np.interp(list(ANOS), list(pontos), list(pontos.values()))
            custo[cen][f] = {a: round(float(x / s[0]), 6) for a, x in zip(ANOS, s, strict=True)}
        b = np.interp(list(ANOS), list(BATERIA[cen]), list(BATERIA[cen].values()))
        base = BATERIA[cen][ANO_CUSTO_BATERIA]
        custo[cen]["bateria"] = {a: round(float(x / base), 6) for a, x in zip(ANOS, b, strict=True)}

    cambio25 = yaml.safe_load(
        (RAIZ / "dados/parametros/calibracao_cambio.yaml").read_text("utf-8")
    )["cambio_ano_base"]

    # RFM-1
    d = historico_gd()
    ultimo = int(d.index.max())
    dem = yaml.safe_load((RAIZ / "dados/parametros/calibracao_demandas.yaml").read_text("utf-8"))
    base_bt = sum(dem["setores"][k]["grupos"]["eletricidade"]["base"] for k in SETORES_BT)
    media25 = (d.mw[ANO_BASE - 1] + d.mw[ANO_BASE]) / 2
    produtividade = GERACAO_2025 / media25 * 1e3  # kWh por kW
    # MW que gerariam todo o consumo de quem instala (1 ktep = 11,63 GWh)
    tudo = base_bt * 11.63 / produtividade * 1e6 / 1e3
    cad = pd.read_parquet(RAIZ / "dados/base/difusao/geracao_distribuida.parquet")
    local = float(cad[cad.modalidade == "local"].mw.sum() / cad.mw.sum())
    # amplo: a geração remota e a compartilhada somam-se ao telhado na proporção de hoje
    parcelas = {"referencia": TELHADO, "amplo": min(TELHADO / local, 1.0)}
    cal_gd = {
        "ano_base": ANO_BASE,
        "observado": {int(a): round(float(d.mw[a]), 1) for a in range(ANO_BASE - 1, ultimo + 1)},
        "setores_consumo": SETORES_BT,
        "consumo_ano_base": round(float(base_bt), 3),
        "produtividade": round(float(produtividade), 1),
        "parcela_local": round(local, 4),
        "sensibilidade_retorno": SENSIBILIDADE,
        "retorno_ano_base": RETORNO_2025,
        "fio_b": FIO_B,
        "peso_fio_b": round(INJETADA * PESO_FIO_B, 4),
        "potencial": {},
    }
    avals = {}
    for nome, parcela in parcelas.items():
        c, _ = ajustar_gd(d, tudo * parcela, INICIO_AJUSTE, ultimo)
        avals[nome] = avaliar_gd(d, tudo * parcela, ultimo)
        cal_gd["potencial"][nome] = {
            "parcela": round(parcela, 4),
            "mw": round(float(tudo * parcela), 1),
            "p": round(c["p"], 6),
            "q": round(c["q"], 6),
        }
    precos = yaml.safe_load((RAIZ / "dados/parametros/calibracao_precos.yaml").read_text("utf-8"))
    cal_gd["tarifa_ano_base"] = precos["eletricidade"]["tarifa_ano_base"]["residencial"]
    perfil = [
        (gw, ajustar_gd(d, gw * 1e3, INICIO_AJUSTE, ultimo)[0]) for gw in (150, 200, 300, 400, 600)
    ]
    documentar_gd(d, cal_gd, avals, gd.referencia, perfil)

    # RFM-2
    ecp = yaml.safe_load((RAIZ / "dados/parametros/calibracao_expansao.yaml").read_text("utf-8"))
    projetos = custos_fontes.leiloes(RAIZ)
    ele = yaml.safe_load(
        (RAIZ / "dados/parametros/calibracao_eletricidade.yaml").read_text("utf-8")
    )
    sub = ele["subsistemas"]
    eolica = contratadas.renovaveis(*contratadas.ler(RAIZ)).eolica
    cresce = float(eolica[FIM_CONTRATOS] / eolica[ANO_BASE])
    recurso: dict[str, dict] = {"eolica": {}, "solar": {}}

    def degrau(f: str, tipo: str, s: str, i: int, mw: float | None) -> dict:
        """Degrau 0: o lugar médio dos projetos que já foram a leilão; 1, o meio do terço pior; 2, o
        décimo pior. A energia custa mais na razão dos fatores de capacidade."""
        extra = 0.0 if i == 0 else custos_fontes.qualidade(projetos, tipo, s)[i - 1] - 1
        c = ecp["fontes"][f]
        return {
            "mw": None if mw is None else round(mw, 1),
            "investimento_anual_extra": round(extra * c["investimento_anual"], 3),
            "encargos_extra": round(extra * (c["anuidade"] - c["investimento_anual"]), 3),
        }

    for s, total in EOLICA_MW.items():
        livre = total - sub[s]["capacidade"].get("eolica", 0.0) * cresce
        # um terço do recurso livre em cada degrau; o último segue aberto, no recurso menos viável
        recurso["eolica"][s] = [
            degrau("eolica", "EOL", s, i, livre / 3 if i < 2 else None) for i in range(3)
        ]
    livre = SOLAR_MW - float(central[FIM_CONTRATOS])
    for s in ("SE", "NE"):  # metade em cada subsistema (hipótese); não chega a limitar
        recurso["solar"][s] = [
            degrau("solar", "UFV", s, 0, livre / 2),
            degrau("solar", "UFV", s, 1, None),
        ]

    # RFM-4
    etanol = yaml.safe_load((RAIZ / "dados/parametros/calibracao_etanol.yaml").read_text("utf-8"))
    atr_etanol = sum(ETANOL_2025[k] * ATR_ETANOL[k] for k in ETANOL_2025)
    capacidade = contratadas.renovaveis(*contratadas.ler(RAIZ)).biomassa
    bagaco = {
        "cana_ano_base": CANA_2025,
        "parcela_etanol": round(atr_etanol / (atr_etanol + ACUCAR_2025 * ATR_ACUCAR), 4),
        "etanol_cana_ano_base": etanol["cana_ano_base"],
        "exportado_por_t": round(1e3 * EXPORTADO_CANA / CANA_2025, 2),  # kWh por t
        "exportavel_por_t": EXPORTAVEL,
        "fator_capacidade": round(sum(ecp["perfil"]["SE"]["biomassa"]) / 12, 4),
        "contratada": {
            int(a): round(float(x - capacidade[ANO_BASE]), 1) for a, x in capacidade.items()
        },
    }

    cal = {
        "ano_base": ANO_BASE,
        "geracao_distribuida": cal_gd,
        "solar": {
            "centralizada_contratada": {int(a): round(float(x), 3) for a, x in central.items()},
        },
        "custo": custo,
        "parcela_importada": IMPORTADA,
        "cambio_ano_base": cambio25,
        "recurso": recurso,
        "bagaco": bagaco,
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
        "bagaco": (
            "Cana moída (milhões de t), índice da exportação das usinas atuais (2025 = 1) e "
            "potência nova que o bagaço ainda sustenta (MW)",
            "milhões de t, índice e MW",
            ["bagaco_cana", "bagaco_indice", "bagaco_potencial"],
            0.01,
        ),
        "solar_centralizada_contratada": (
            "Usinas solares contratadas que entram depois de 2025, fora da ECP",
            "MW",
            ["total"],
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
        "bagaco_cana": "Cana moída",
        "bagaco_indice": "Exportação das usinas de cana atuais, 2025 = 1",
        "bagaco_potencial": "Potência nova sustentada pelo bagaço",
    }
    for nome, d in (("variaveis", corpo), ("dimensoes", setores)):
        chave = "variaveis" if nome == "variaveis" else "setores"
        (RAIZ / f"config/{nome}_renovaveis.yaml").write_text(
            AVISO + yaml.safe_dump({chave: d}, allow_unicode=True, sort_keys=False), "utf-8"
        )
    print(cal_gd["potencial"], round(produtividade), round(tudo))
    for k, v in avals.items():
        print(k, (100 * v[["difusao", "acrescimo", "parado"]].abs().mean()).round(1).to_dict())
    print(yaml.safe_dump(recurso))
    print({c: {f: s[2050] for f, s in v.items()} for c, v in custo.items()})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
