"""Calibra a expansão da capacidade elétrica (fase 5: ECP-BR) e monta as premissas.

Da ANEEL, do ONS e dos leilões: capacidade existente e contratada, térmicas inflexíveis da Lei
14.182/2021 com contrato e receita da reserva de capacidade (contratadas.py). Do PDE 2035: custos
por fonte (figuras 3-19 a 3-21), maior passo de gás e PCH e potencial do bagaço. Do
ONS: fatores de capacidade mensais das usinas centralizadas em 2024 e 2025, ritmo máximo de entrada
por ano e, na hora crítica de cada mês (potencia.py), a carga, a potência das hidrelétricas, a
disponibilidade das térmicas e o crédito da eólica e da solar. Gera:

  dados/parametros/calibracao_expansao.yaml
  dados/espelhos/premissas_expansao.parquet
  dados/espelhos/potencia_hidro_{seca,media,crise}.parquet
  config/variaveis_expansao.yaml e config/dimensoes_expansao.yaml

Lê os arquivos do ONS em build/fontes (scripts/montar_base_eletricidade.py; rode antes).

    python scripts/calibrar_expansao.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from calibrar_eletricidade import SUBSISTEMAS, _figura  # noqa: E402
from calibrar_precos import CUSTO_CAPACIDADE, TAXA_DESCONTO  # noqa: E402
from contratadas import ler as ler_usinas  # noqa: E402
from contratadas import (  # noqa: E402
    potencia_extra,
    receita_reserva,
    renovaveis,
)
from contratadas import termicas as contratar_termicas  # noqa: E402
from potencia import (  # noqa: E402
    CENARIOS,
    JANELA,
    RESERVA,
    credito,
    disponibilidade,
    hidro_firme,
    ler,
    razao_ponta,
)

from nemsbr.dados import mercado  # noqa: E402

ANO_BASE, FIM_PDE = 2025, 2035
ANOS = list(range(2025, 2051))
MESES = range(1, 13)
AVISO = "# Gerado por scripts/calibrar_expansao.py. Não edite à mão.\n"
# Bateria: disponibilidade contratada sobre a potência injetada, 2.172,574 / 2.508,296 MW, nos 69
# projetos do leilão de reserva de capacidade de 2/12/2026 (resumo da CCEE)
BATERIA_FIRME = 0.866
# Potencial total de PCH, MW (PNE 2050, em apresentação do MME à Câmara dos Deputados, 13/9/2023)
POTENCIAL_PCH = 16000.0
# (investimento R$/kW, O&M fixo e encargos R$/kW.ano, vida em anos), figuras 3-19 a 3-21
CUSTOS = {
    **{f: CUSTO_CAPACIDADE[f] for f in ("eolica", "solar", "gas", "biomassa", "hidro")},
    # usina existente sem contrato: sem investimento, só O&M e encargos (hipótese)
    "gas_retrofit": (0, *CUSTO_CAPACIDADE["gas"][1:]),
    "bateria": (5500, 140, 250, 15),  # faixa 2; a vida é hipótese
}
# Primeiro ano em que o PDE admite a fonte na expansão indicativa (a solar só entra em 2032 lá, por
# custo; aqui pode entrar com as demais) e ritmo máximo, MW por ano: recorde do ONS desde 2006 para
# eólica, solar e biomassa; maior passo do PDE para gás e PCH; o dobro do PDE para baterias.
PRIMEIRO_ANO = {
    "eolica": 2028,
    "solar": 2028,
    "gas": 2028,
    "biomassa": 2029,
    "hidro": 2029,
    "gas_retrofit": 2027,  # em 2026 tudo o que o ONS despacha já conta
    "bateria": 2028,
}
FATOR_PCH = 0.55  # fator de capacidade médio das PCH (hipótese)
PENALIDADE = 5000.0  # R$/kW.ano por potência que falta
FONTE_ONS = {"EOLIELÉTRICA": "eolica", "FOTOVOLTAICA": "solar"}
MINIMO_MW = 1000.0  # subsistema com menos que isso não dá um fator representativo


def perfis_centralizados(cap: pd.DataFrame) -> dict[tuple[str, str], list[float]]:
    """Fator de capacidade mensal (depois do corte) das usinas centralizadas, média de 2024 e 2025.
    A capacidade do mês é interpolada entre os fins de ano."""
    c = cap.set_index(["subsistema", "fonte", "ano"]).mw
    soma: dict[tuple, list] = {}
    for ano in (2024, 2025):
        for mes in range(1, 13):
            g = pd.read_parquet(
                RAIZ / f"build/fontes/ons_geracao_usina_{ano}_{mes:02d}.parquet",
                columns=[
                    "din_instante",
                    "id_subsistema",
                    "nom_tipousina",
                    "cod_modalidadeoperacao",
                    "val_geracao",
                ],
            )
            horas = g.din_instante.nunique()
            g = g[
                g.nom_tipousina.isin(FONTE_ONS)
                & ~g.cod_modalidadeoperacao.astype(str).str.contains("Pequenas")
            ]
            v = pd.to_numeric(g.val_geracao, errors="coerce").groupby(
                [g.id_subsistema.str.strip(), g.nom_tipousina.map(FONTE_ONS)]
            )
            for (s, f), x in (v.sum() / horas).items():
                fim = c.get((s, f, ano), 0.0)
                ini = c.get((s, f, ano - 1), 0.0)
                mw = ini + (fim - ini) * (mes - 0.5) / 12
                if mw >= MINIMO_MW:
                    soma.setdefault((s, f, mes), []).append(float(x) / float(mw))
    chaves = sorted({k[:2] for k in soma})
    return {
        k: [round(sum(soma[(*k, m)]) / len(soma[(*k, m)]), 4) for m in range(1, 13)] for k in chaves
    }


def firme_contratada(
    ute: pd.DataFrame,
    extra: pd.DataFrame,
    ren: pd.DataFrame,
    nuclear: float,
    pch: list[float],
    bagaco: list[float],
    vento: list[float],
    hidro: pd.Series,
) -> pd.DataFrame:
    """Potência na hora crítica de cada mês (MW; linhas ano, colunas mês) do sistema existente e
    contratado. `pch` é o fator mensal; `bagaco`, a geração mensal em 2025; `vento`, a eólica de
    2025 na hora crítica."""
    fixa = ute[["gas", "carvao", "oleo"]].sum(axis=1) + extra.sum(axis=1) + nuclear
    ind = ren / ren.loc[ANO_BASE]
    return pd.DataFrame(
        {
            m: fixa
            + hidro[m] * ind.hidro
            + pch[m - 1] * ren.pch
            + bagaco[m - 1] * ind.biomassa
            + vento[m - 1] * ind.eolica
            for m in range(1, 13)
        }
    )


def main() -> int:
    final = mercado.ler_zip(RAIZ / "build/fontes/pde_relatorio_final.zip")
    ger = mercado._arquivo(final, "03_Geração Centralizada")
    indicativa = _figura(ger, "Figura 3-23").drop(columns="Total (MW)")
    cap = pd.read_parquet(RAIZ / "dados/base/ons/capacidade_anual.parquet")
    m = pd.read_parquet(RAIZ / "dados/base/ons/sin_mensal.parquet")
    m = m.set_index(["variavel", "subsistema", "ano", "mes"]).valor.sort_index()
    p = ler(RAIZ)
    disp = disponibilidade(p)
    usinas, reserva = ler_usinas(RAIZ)
    ute = contratar_termicas(usinas, reserva, disp)
    extra = potencia_extra(reserva)
    ren = renovaveis(usinas, reserva)

    # --- candidatas -----------------------------------------------------------------------
    perfil: dict[str, dict] = {s: {} for s in SUBSISTEMAS}
    for (s, f), x in perfis_centralizados(cap).items():
        perfil[s][f] = x
    bio25 = cap[(cap.fonte == "biomassa") & (cap.ano == ANO_BASE)].set_index("subsistema").mw
    perfil["SE"]["biomassa"] = [
        round(float(x) / float(bio25["SE"]), 4) for x in m["biomassa", "SE", ANO_BASE]
    ]
    for s in ("SE", "S"):  # PCH a fio d'água: sazonalidade da MLT, com teto de 95%
        mlt = m["mlt", s, ANO_BASE]
        perfil[s]["hidro"] = [
            round(min(0.95, FATOR_PCH * float(x) / float(mlt.mean())), 4) for x in mlt
        ]
    for s in SUBSISTEMAS:
        for f in ("gas", "gas_retrofit"):
            perfil[s][f] = None
    perfil["SE"]["bateria"] = None

    adicao = cap.groupby(["fonte", "ano"]).mw.sum().unstack().diff(axis=1).max(axis=1)
    passo = indicativa.diff().max()
    ritmo = {
        "eolica": adicao["eolica"],
        "solar": adicao["solar"],
        "biomassa": adicao["biomassa"],
        "gas": passo["UTE Flex (MW)"],
        "hidro": passo["Hidro (MW)"],
        "gas_retrofit": 1e4,  # limitado pelas usinas disponíveis
        "bateria": 2 * passo["Armazenamento (MW)"],
    }
    # fração da potência na hora crítica de cada mês; PCH e biomassa valem o próprio perfil mensal
    na_ponta = {
        "eolica": credito(p, cap, "eolica"),
        "solar": credito(p, cap, "solar"),  # inclui os telhados no numerador: é um teto
        "gas": disp["gas"],
        "gas_retrofit": disp["gas"],
        "bateria": BATERIA_FIRME,
    }
    fontes = {}
    for f, (capex, om, enc, vida) in CUSTOS.items():
        crf = TAXA_DESCONTO / (1 - (1 + TAXA_DESCONTO) ** -vida)
        fontes[f] = {
            "anuidade": round(capex * crf + om + enc, 3),
            "investimento_anual": round(capex * crf, 3),  # a parte que cai com o custo (RFM-3)
            **({"credito_ponta": na_ponta[f]} if f in na_ponta else {}),
            "primeiro_ano": PRIMEIRO_ANO[f],
            "ritmo_anual": round(float(ritmo[f]), 1),
        }
    retro = ute.gas_livre / disp["gas"]  # MW instalados
    # potencial que falta usar: PCH além das contratadas; bagaço, o potencial técnico de exportação
    # de 2035 menos a curva histórica de 2025 (figura 8-13), pelo fator de capacidade
    bagaco = _figura(mercado._arquivo(final, "08_Oferta"), "Figura 8-13")
    sobra = float(bagaco.iloc[:, 1][FIM_PDE] - bagaco.iloc[:, 0][ANO_BASE]) * 1e3  # MWmédios
    fator_bio = sum(perfil["SE"]["biomassa"]) / 12
    contratada = float(ren.biomassa[FIM_PDE] - ren.biomassa[ANO_BASE])
    fontes["biomassa"]["potencial"] = round(sobra / fator_bio - contratada, 1)
    fontes["hidro"]["potencial"] = round(POTENCIAL_PCH - float(ren.pch[FIM_PDE]), 1)
    cal = {
        "ano_base": ANO_BASE,
        "unidades": {"anuidade": "R$ de 2025/kW.ano", "ritmo_anual": "MW no SIN"},
        "fontes": fontes,
        "disponivel": {"gas_retrofit": {int(a): round(float(x), 1) for a, x in retro.items()}},
        "penalidade_potencia": PENALIDADE,
        "perfil": perfil,
        "notas": [
            "Custos: PDE 2035, faixa 2 (gás 100% flexível), taxa de 8% a.a. real.",
            "Perfis de eólica e solar: usinas centralizadas do ONS, 2024 e 2025, depois do corte.",
            "Potencial novo: PCH até 16 GW no total (PNE 2050); bagaço até o potencial técnico de "
            "2035 (PDE, figura 8-13).",
            f"Crédito na ponta: 10 horas de maior carga líquida de cada mês, {JANELA[0]} a "
            f"{JANELA[-1]} (ONS); sem crédito escrito, vale o perfil mensal.",
            f"PCH: fator médio de {FATOR_PCH} (hipótese), com a sazonalidade da MLT.",
        ],
    }
    (RAIZ / "dados/parametros/calibracao_expansao.yaml").write_text(
        AVISO + yaml.safe_dump(cal, allow_unicode=True, sort_keys=False, width=100), "utf-8"
    )

    # --- premissas ------------------------------------------------------------------------
    linhas: list[tuple] = []

    def add(var: str, setor: str, serie: pd.Series) -> None:
        linhas.extend((var, "BR", setor, a, float(serie[a])) for a in ANOS)

    # a capacidade do despacho é a do cadastro do ONS em 2025 mais o que entra ou sai das listas
    mw = cap[cap.ano == ANO_BASE].groupby("fonte").mw.sum()
    for f in ("gas", "carvao", "oleo"):
        instalada = ute[f] / disp[f]
        saldo = instalada - instalada[ANO_BASE]
        add("eletricidade_indice_capacidade", f, (1 + saldo / mw[f]).clip(lower=0.0))
    # duas usinas nucleares até 2050: Angra 3 está parada e sem data (ANEEL)
    add("eletricidade_indice_capacidade", "nuclear", pd.Series(1.0, index=ANOS))
    agua = ren.hidro + ren.pch
    for f, t in (("hidro", agua), ("eolica", ren.eolica), ("biomassa", ren.biomassa)):
        add("eletricidade_indice_capacidade", f, t / t[ANO_BASE])
    add("eletricidade_gas_inflexivel", "total", ute.gas_inflexivel)
    ipca = pd.read_parquet(RAIZ / "dados/base/ibge/ipca_mensal.parquet")
    ipca = ipca.set_index(
        pd.to_datetime(
            ipca[["ano", "mes"]].assign(day=1).rename(columns={"ano": "year", "mes": "month"})
        )
    ).ipca.sort_index()
    receita = receita_reserva(usinas, reserva, ipca)
    add("eletricidade_receita_reserva", "total", receita)
    pd.DataFrame(linhas, columns=["variavel", "regiao", "setor", "ano", "valor"]).to_parquet(
        RAIZ / "dados/espelhos/premissas_expansao.parquet", index=False
    )

    # --- potência na hora crítica ---------------------------------------------------------
    # carga da hora crítica com a reserva, por unidade do índice de carga (2025 = 1)
    carga25 = p.carga_media.groupby("ano").mean()[ANO_BASE]
    pico = (1 + RESERVA) * razao_ponta(p).loc[list(JANELA)].mean() * carga25
    pch = [
        (perfil["SE"]["hidro"][i] + perfil["S"]["hidro"][i]) / 2  # metade em cada (hipótese)
        for i in range(12)
    ]
    bagaco_mes = m["biomassa"].groupby(["ano", "mes"]).sum()[ANO_BASE].tolist()
    vento = [x * mw["eolica"] for x in na_ponta["eolica"]]
    nuclear = disp["nuclear"] * mw["nuclear"]
    for cenario in CENARIOS:
        firme = firme_contratada(
            ute, extra, ren, nuclear, pch, bagaco_mes, vento, hidro_firme(p, cenario)
        )
        linhas = []
        for x in MESES:
            serie = firme[x]
            for a in ANOS:
                linhas += [
                    ("eletricidade_ponta_por_carga", "BR", f"mes_{x:02d}", a, float(pico[x])),
                    ("eletricidade_firme_contratada", "BR", f"mes_{x:02d}", a, float(serie[a])),
                ]
        pd.DataFrame(linhas, columns=["variavel", "regiao", "setor", "ano", "valor"]).to_parquet(
            RAIZ / f"dados/espelhos/potencia_hidro_{cenario}.parquet", index=False
        )
        print(cenario, (firme / 1e3).round(1).loc[[2025, 2028, 2030, 2035]].to_string())
    print("ponta com reserva, GW por unidade de carga", (pico / 1e3).round(1).tolist())

    meses = [f"mes_{x:02d}" for x in MESES]
    regioes = [*SUBSISTEMAS.values(), "BR"]
    var = {
        "eletricidade_capacidade_nova": (
            "Capacidade nova acumulada desde 2026 decidida pela ECP",
            "MW",
            regioes,
            list(fontes),
            1.0,
        ),
        "eletricidade_anuidade_nova": (
            "Anuidade da capacidade nova da ECP, ao custo do ano em que entrou",
            "R$ milhões de 2025/ano",
            ["BR"],
            list(fontes),
            1.0,
        ),
        "eletricidade_gas_inflexivel": (
            "Térmicas a gás inflexíveis da Lei 14.182/2021 com contrato",
            "MW",
            ["BR"],
            ["total"],
            1.0,
        ),
        "eletricidade_receita_reserva": (
            "Receita fixa dos contratos de reserva de capacidade que começam depois de 2025",
            "R$ milhões de 2025/ano",
            ["BR"],
            ["total"],
            1.0,
        ),
        "eletricidade_ponta_por_carga": (
            "Carga da hora crítica do mês, com reserva, por unidade do índice de carga (ONS)",
            "MW",
            ["BR"],
            meses,
            1.0,
        ),
        "eletricidade_firme_contratada": (
            "Potência do sistema existente e contratado na hora crítica do mês",
            "MW",
            ["BR"],
            meses,
            1.0,
        ),
        "eletricidade_potencia": (
            "Carga da hora crítica com reserva, requisito de potência nova e potência que falta",
            "MW",
            ["BR"],
            ["ponta", "requisito", "falta"],
            1.0,
        ),
        "eletricidade_custo_expansao": (
            "Custo marginal de expansão: dual do balanço na ECP, média ponderada pela carga",
            "R$ de 2025/MWh",
            ["BR"],
            ["total"],
            1.0,
        ),
        "eletricidade_preco_potencia": (
            "Preço da potência firme (dual do requisito)",
            "R$ de 2025/kW.ano",
            ["BR"],
            ["total"],
            0.1,
        ),
    }
    (RAIZ / "config/variaveis_expansao.yaml").write_text(
        AVISO
        + yaml.safe_dump(
            {
                "variaveis": {
                    k: {"descricao": d, "unidade": u, "regioes": list(r), "setores": s, "piso": p}
                    for k, (d, u, r, s, p) in var.items()
                }
            },
            allow_unicode=True,
            sort_keys=False,
        ),
        "utf-8",
    )
    (RAIZ / "config/dimensoes_expansao.yaml").write_text(
        AVISO
        + yaml.safe_dump(
            {
                "setores": {
                    "gas_retrofit": "Térmica a gás existente recontratada",
                    "bateria": "Bateria",
                    "ponta": "Carga da hora crítica, com reserva",
                    "requisito": "Requisito de potência nova",
                    "falta": "Potência que falta",
                    **{x: f"Mês {i}" for i, x in enumerate(meses, 1)},
                }
            },
            allow_unicode=True,
            sort_keys=False,
        ),
        "utf-8",
    )
    for f, x in fontes.items():
        fc = {s: round(sum(p[f]) / 12, 3) for s, p in perfil.items() if p.get(f)}
        custo = {s: round(x["anuidade"] * 1000 / 8760 / v) for s, v in fc.items()}
        print(f, x, "fator", fc, "R$/MWh", custo)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
