"""Calibra a expansão da capacidade elétrica (fase 5: ECP-BR) e monta as premissas.

Da ANEEL, do ONS e dos leilões: capacidade existente e contratada, térmicas inflexíveis da Lei
14.182/2021 com contrato e receita da reserva de capacidade (contratadas.py), e o ritmo máximo de
entrada. Custos por fonte: leilões de 2026, IRENA e ANEEL (custos_fontes.py). Do ONS: fatores de
capacidade mensais das usinas centralizadas em 2024 e 2025 e, na hora crítica de cada mês
(potencia.py), a carga, a potência das hidrelétricas, a disponibilidade das térmicas e o crédito da
eólica, da solar e da bateria. Não lê o PDE. Gera:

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

from calibrar_eletricidade import SUBSISTEMAS  # noqa: E402
from contratadas import ler as ler_usinas  # noqa: E402
from contratadas import (  # noqa: E402
    potencia_extra,
    receita_reserva,
    renovaveis,
)
from contratadas import termicas as contratar_termicas  # noqa: E402
from custos_fontes import EXPORTADO_CANA, custos  # noqa: E402
from potencia import (  # noqa: E402
    CENARIOS,
    JANELA,
    RESERVA,
    credito,
    disponibilidade,
    hidro_firme,
    ler,
    razao_ponta,
    saturacao_bateria,
)

ANO_BASE, FIM_CONTRATOS = 2025, 2035
ANOS = list(range(2025, 2051))
MESES = range(1, 13)
AVISO = "# Gerado por scripts/calibrar_expansao.py. Não edite à mão.\n"
# Bateria: disponibilidade contratada sobre a potência injetada, 2.172,574 / 2.508,296 MW, nos 69
# projetos do leilão de reserva de capacidade de 2/12/2026 (resumo da CCEE)
BATERIA_FIRME = 0.866
# Potencial total de PCH, MW (PNE 2050, em apresentação do MME à Câmara dos Deputados, 13/9/2023)
POTENCIAL_PCH = 16000.0
# Primeiro ano em que uma decisão tomada em 2027 entrega potência: um ano para solar e bateria,
# dois para eólica, gás e bagaço, quatro para PCH, como nos leilões A-5 (hipótese)
PRIMEIRO_ANO = {
    "eolica": 2029,
    "solar": 2028,
    "gas": 2029,
    "biomassa": 2029,
    "hidro": 2031,
    "gas_retrofit": 2027,  # em 2026 tudo o que o ONS despacha já conta
    "bateria": 2028,
}
INICIO_RITMO = "2001-01-01"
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

    # ritmo: a maior entrada em um ano, das que já operaram (ANEEL, desde 2001) ou com contrato
    op = usinas[(usinas.origem == "operacao") & (usinas.inicio >= INICIO_RITMO)]
    entrou = op.groupby(["fonte", op.inicio.dt.year]).mw.sum().groupby("fonte").max()
    previsto = ren.diff().max()
    contratos = reserva.groupby(["fonte", reserva.inicio.dt.year]).mw_contratado.sum()
    novas = reserva[(reserva.fonte == "gas") & (reserva.prazo_anos == 15)]
    ritmo = {
        "eolica": max(entrou["eolica"], previsto.eolica),
        "solar": max(entrou["solar"], previsto.solar),
        "biomassa": max(entrou["biomassa"], previsto.biomassa),
        "gas": novas.groupby(novas.inicio.dt.year).mw_contratado.sum().max() / disp["gas"],
        "hidro": max(entrou["pch"], previsto.pch),
        "gas_retrofit": 1e4,  # limitado pelas usinas disponíveis
        "bateria": contratos["bateria"].max() / BATERIA_FIRME,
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
    firme = {"gas": disp["gas"], "gas_retrofit": disp["gas"], "bateria": BATERIA_FIRME}
    anuidades = custos(RAIZ, reserva, firme)
    for f in PRIMEIRO_ANO:
        fontes[f] = {
            "anuidade": anuidades[f][0],
            "investimento_anual": anuidades[f][1],  # a parte que cai com o custo (RFM-3)
            **({"credito_ponta": na_ponta[f]} if f in na_ponta else {}),
            "primeiro_ano": PRIMEIRO_ANO[f],
            "ritmo_anual": round(float(ritmo[f]), 1),
        }
    retro = ute.gas_livre / disp["gas"]  # MW instalados
    # potencial de PCH além das contratadas; o do bagaço acompanha a cana (RFM-4)
    fontes["hidro"]["potencial"] = round(POTENCIAL_PCH - float(ren.pch[FIM_CONTRATOS]), 1)
    # a bateria vale menos quanto mais baterias há: potência por MW em cada faixa da carga crítica
    carga25 = p.carga_media.groupby("ano").mean()[ANO_BASE]
    pico = (1 + RESERVA) * razao_ponta(p).loc[list(JANELA)].mean() * carga25
    fontes["bateria"]["degraus_credito"] = [
        {"ate": x["ate"], "credito": [round(BATERIA_FIRME * c, 3) for c in x["credito"]]}
        for x in saturacao_bateria(RAIZ)
    ]
    bat = reserva[reserva.fonte == "bateria"]
    contratada = {
        a: round(float(bat[bat.inicio.dt.year <= a].mw_contratado.sum()) / BATERIA_FIRME, 1)
        for a in ANOS
    }
    mw = cap[cap.ano == ANO_BASE].groupby("fonte").mw.sum()
    bio_sin = m["biomassa"].groupby(["ano", "mes"]).sum()[ANO_BASE]
    cal = {
        "ano_base": ANO_BASE,
        "carga_critica_ano_base": round(float(pico.max()), 1),
        "bateria_contratada": contratada,
        # RFM-4: parte da geração a biomassa do ONS que é de cana
        "parcela_bagaco": round(1e3 * EXPORTADO_CANA / (float(bio_sin.mean()) * 8.76), 4),
        # TAR-2: o que já entra por contrato paga a mesma anuidade
        "capacidade_ano_base": {
            "hidro": round(float(ren.hidro[ANO_BASE] + ren.pch[ANO_BASE]), 1),
            "eolica": round(float(ren.eolica[ANO_BASE]), 1),
            "solar": round(float(ren.solar[ANO_BASE]), 1),
            "biomassa": round(float(ren.biomassa[ANO_BASE]), 1),
        },
        "unidades": {"anuidade": "R$ de 2025/kW.ano", "ritmo_anual": "MW no SIN"},
        "fontes": fontes,
        "disponivel": {"gas_retrofit": {int(a): round(float(x), 1) for a, x in retro.items()}},
        "penalidade_potencia": PENALIDADE,
        "perfil": perfil,
        "notas": [
            "Custos: leilões de 2026 (gás e bateria), IRENA (eólica, solar, PCH) e ANEEL (bagaço); "
            "8% a.a. real. Ver docs/estimacao/custos_eletricos.md.",
            "Perfis de eólica e solar: usinas centralizadas do ONS, 2024 e 2025, depois do corte.",
            "Potencial novo: PCH até 16 GW no total (PNE 2050); o do bagaço vem do RFM-BR.",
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
    # `pico`: carga da hora crítica com a reserva, por unidade do índice de carga (2025 = 1)
    pch = [
        (perfil["SE"]["hidro"][i] + perfil["S"]["hidro"][i]) / 2  # metade em cada (hipótese)
        for i in range(12)
    ]
    bagaco_mes = bio_sin.tolist()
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
