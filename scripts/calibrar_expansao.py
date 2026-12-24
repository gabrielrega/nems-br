"""Calibra a expansão da capacidade elétrica (fase 5: ECP-BR) e monta as premissas.

Do PDE 2035: capacidade existente e contratada (figura 3-6), térmicas inflexíveis da Lei
14.182/2021, retrofits e resposta da demanda (3-23 e 3-24), demanda máxima (3-7), requisito de
potência do sistema contratado (3-15) e custos por fonte (3-19 a 3-21). Do ONS: fatores de
capacidade mensais das usinas centralizadas em 2024 e 2025, crédito na ponta (100 horas de maior
carga líquida de 2023 a 2025) e ritmo máximo de entrada por ano. Gera:

  dados/parametros/calibracao_expansao.yaml
  dados/espelhos/premissas_expansao.parquet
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

from calibrar_eletricidade import PDE_FONTES, SUBSISTEMAS, _figura  # noqa: E402
from calibrar_precos import CUSTO_CAPACIDADE, TAXA_DESCONTO  # noqa: E402

from nemsbr.dados import mercado  # noqa: E402

ANO_BASE, FIM_PDE = 2025, 2035
ANOS = list(range(2025, 2051))
AVISO = "# Gerado por scripts/calibrar_expansao.py. Não edite à mão.\n"
# Até este ano o requisito de potência do PDE cresce como a demanda máxima. Depois ele salta, porque
# falta energia e os reservatórios baixam (figura 3-11b); essa parte a ECP já vê no despacho.
ULTIMO_REQUISITO = 2032
# Crédito das térmicas na ponta: o menor com que a expansão indicativa do PDE atende em 2026 o
# requisito do próprio PDE (2.668 MW de gás e 520 de biocombustível para 3.322 − 300 MW)
TERMICA_FIRME = 0.95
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
    "gas_retrofit": 2026,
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


def credito_na_ponta(cap: pd.DataFrame) -> dict[str, float]:
    """Geração sobre a potência nas 100 horas de maior carga líquida, média de 2023 a 2025."""
    sin = cap.groupby(["fonte", "ano"]).mw.sum()
    out = {"eolica": [], "solar": []}
    for ano in (2023, 2024, 2025):
        b = pd.read_csv(RAIZ / f"build/fontes/ons_balanco_{ano}.csv", sep=";")
        b = b[b.id_subsistema.str.strip() == "SIN"].copy()
        for x in ("val_carga", "val_gereolica", "val_gersolar"):
            b[x] = pd.to_numeric(b[x], errors="coerce")
        b["liquida"] = b.val_carga - b.val_gereolica - b.val_gersolar
        topo = b.nlargest(100, "liquida")
        out["eolica"].append(topo.val_gereolica.mean() / sin["eolica", ano])
        # inclui a geração distribuída no numerador: é um teto para a solar
        out["solar"].append(topo.val_gersolar.mean() / sin["solar", ano])
    return {f: round(float(sum(v) / len(v)), 3) for f, v in out.items()}


def main() -> int:
    final = mercado.ler_zip(RAIZ / "build/fontes/pde_relatorio_final.zip")
    ger = mercado._arquivo(final, "03_Geração Centralizada")
    existente = _figura(ger, "Figura 3-6") * 1e3
    indicativa = _figura(ger, "Figura 3-23").drop(columns="Total (MW)")
    termicas = _figura(ger, "Figura 3-24")
    ponta = _figura(ger, "Figura 3-7")["Demanda Máxima - SIN (MW)"]
    requisito = _figura(ger, "Figura 3-15").iloc[:, 0]
    cap = pd.read_parquet(RAIZ / "dados/base/ons/capacidade_anual.parquet")
    m = pd.read_parquet(RAIZ / "dados/base/ons/sin_mensal.parquet")
    m = m.set_index(["variavel", "subsistema", "ano", "mes"]).valor.sort_index()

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
    credito = {
        **credito_na_ponta(cap),
        "gas": TERMICA_FIRME,
        "gas_retrofit": TERMICA_FIRME,
        # a ponta líquida cai de janeiro a março: o fator desses meses, na pior das três
        "biomassa": round(min(perfil["SE"]["biomassa"][:3]), 3),
        "hidro": round(min(perfil["S"]["hidro"][:3]), 3),
        "bateria": 1.0,
    }
    fontes = {}
    for f, (capex, om, enc, vida) in CUSTOS.items():
        crf = TAXA_DESCONTO / (1 - (1 + TAXA_DESCONTO) ** -vida)
        fontes[f] = {
            "anuidade": round(capex * crf + om + enc, 3),
            "investimento_anual": round(capex * crf, 3),  # a parte que cai com o custo (RFM-3)
            "credito_ponta": float(credito[f]),
            "primeiro_ano": PRIMEIRO_ANO[f],
            "ritmo_anual": round(float(ritmo[f]), 1),
        }
    retro = termicas["Retrofit Térmica (MW)"]
    # potencial que falta usar: PCH além das contratadas; bagaço, o potencial técnico de exportação
    # de 2035 menos a curva histórica de 2025 (figura 8-13), pelo fator de capacidade
    bagaco = _figura(mercado._arquivo(final, "08_Oferta"), "Figura 8-13")
    sobra = float(bagaco.iloc[:, 1][FIM_PDE] - bagaco.iloc[:, 0][ANO_BASE]) * 1e3  # MWmédios
    fator_bio = sum(perfil["SE"]["biomassa"]) / 12
    fontes["biomassa"]["potencial"] = round(sobra / fator_bio, 1)
    fontes["hidro"]["potencial"] = round(POTENCIAL_PCH - float(existente["PCH"][FIM_PDE]), 1)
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

    def ate_2050(s: pd.Series) -> pd.Series:
        """Constante depois de 2035; 2025 repete 2026 quando o PDE começa em 2026."""
        return s.reindex(ANOS).ffill().bfill()

    inflexivel = termicas["Gás Natural Inflexível (MW)"].reindex(existente.index, fill_value=0.0)
    for f, (cols, _) in PDE_FONTES.items():
        t = existente[cols].sum(axis=1)
        if f == "gas":
            t = t + inflexivel
        add("eletricidade_indice_capacidade", f, ate_2050(t / t[ANO_BASE]))
    add("eletricidade_gas_inflexivel", "total", ate_2050(inflexivel))
    carga = pd.read_parquet(RAIZ / "dados/espelhos/premissas_eletricidade.parquet")
    carga = carga[carga.variavel == "eletricidade_indice_carga"].set_index("ano").valor
    por_carga = ate_2050(ponta / carga.reindex(ponta.index))
    add("eletricidade_ponta_por_carga", "total", por_carga)
    # ponta que o sistema contratado atende = demanda máxima − requisito; depois de 2032 muda só com
    # a potência contratada que entra ou sai
    firme_ex = TERMICA_FIRME * existente[
        ["BIOMASSA", "CARVAO", "DIESEL / ÓLEO", "GAS", "NUCLEAR"]
    ].sum(axis=1)
    firme = ponta - requisito
    for a in range(ULTIMO_REQUISITO + 1, FIM_PDE + 1):
        firme[a] = firme[a - 1] + firme_ex[a] - firme_ex[a - 1]
    # o que entra por política: térmicas da lei, óleo convertido a biocombustível, lixo e resposta
    # da demanda
    politica = (
        TERMICA_FIRME
        * termicas[["Gás Natural Inflexível (MW)", "Retrofit Biocombustível (MW)", "RSU (MW)"]].sum(
            axis=1
        )
        + indicativa["RD (MW)"]
    )
    add("eletricidade_firme_contratada", "total", ate_2050(firme + politica))
    pd.DataFrame(linhas, columns=["variavel", "regiao", "setor", "ano", "valor"]).to_parquet(
        RAIZ / "dados/espelhos/premissas_expansao.parquet", index=False
    )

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
            "Térmicas a gás inflexíveis da Lei 14.182/2021 (PDE 2035)",
            "MW",
            ["BR"],
            ["total"],
            1.0,
        ),
        "eletricidade_ponta_por_carga": (
            "Demanda máxima do SIN por unidade do índice de carga (PDE 2035)",
            "MW",
            ["BR"],
            ["total"],
            1.0,
        ),
        "eletricidade_firme_contratada": (
            "Ponta que o sistema contratado e as entradas por política atendem (PDE 2035)",
            "MW",
            ["BR"],
            ["total"],
            1.0,
        ),
        "eletricidade_potencia": (
            "Demanda máxima, requisito de potência nova e potência que falta",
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
                    "ponta": "Demanda máxima",
                    "requisito": "Requisito de potência nova",
                    "falta": "Potência que falta",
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
    print(pd.DataFrame({"ponta": ponta, "requisito": requisito, "firme": firme + politica}).round())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
