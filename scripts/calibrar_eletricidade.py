"""Calibra a eletricidade (fase 4, etapa 1: EMM-BR) no ano base e monta as premissas.

Baixa os dados abertos do ONS de 2025 para build/fontes/ e lê a série desde 2006 de
dados/base/ons (scripts/montar_base_eletricidade.py; rode antes). Gera:
  dados/parametros/calibracao_eletricidade.yaml  por subsistema e mês: carga, geração por
                                                 fonte, ENA e MLT, armazenamento; capacidade e
                                                 custo variável por grupo térmico; limites de
                                                 intercâmbio; parcela da afluência que as
                                                 usinas usam, piso térmico e afluência recente
  dados/espelhos/premissas_eletricidade.parquet  índice de carga e de capacidade por fonte (PDE
                                                 2035), 2025–2050
  config/variaveis_eletricidade.yaml e config/dimensoes_eletricidade.yaml

    python scripts/calibrar_eletricidade.py
"""

from __future__ import annotations

import hashlib
import io
import sys
import unicodedata
import urllib.request
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from nemsbr.dados import mercado  # noqa: E402
from nemsbr.emm import calibracao as ec  # noqa: E402

ANO_BASE = 2025
ANOS = list(range(2025, 2051))
AVISO = "# Gerado por scripts/calibrar_eletricidade.py. Não edite à mão.\n"
S3 = "https://ons-aws-prod-opendata.s3.amazonaws.com/dataset"
URLS = {
    "ons_carga_2025": f"{S3}/carga_energia_di/CARGA_ENERGIA_2025.csv",
    "ons_balanco_2025": f"{S3}/balanco_energia_subsistema_ho/BALANCO_ENERGIA_SUBSISTEMA_2025.csv",
    "ons_ena_2025": f"{S3}/ena_subsistema_di/ENA_DIARIO_SUBSISTEMA_2025.csv",
    "ons_ear_2025": f"{S3}/ear_subsistema_di/EAR_DIARIO_SUBSISTEMA_2025.csv",
    "ons_cvu_2025": f"{S3}/cvu_usitermica_se/CVU_USINA_TERMICA_2025.csv",
    "ons_capacidade": f"{S3}/capacidade-geracao/CAPACIDADE_GERACAO.csv",
}
# Geração por usina, horária (para a geração térmica por combustível e a da biomassa)
URLS_USINAS = {
    f"ons_geracao_usina_2025_{m:02d}": (
        f"{S3}/geracao_usina_2_ho/GERACAO_USINA-2_2025_{m:02d}.parquet"
    )
    for m in range(1, 13)
}
# Combustível no arquivo de geração por usina -> grupo do modelo. "Outras multi-combustível"
# são as pequenas térmicas (cogeração de cana, sobretudo em SP, MG e GO).
GRUPO_GERACAO = {
    "Gás": "gas",
    "Carvão": "carvao",
    "Óleo Combustível": "oleo",
    "Óleo Diesel": "oleo",
    "Multi-Combustível Diesel/Óleo": "oleo",
    "Nuclear": "nuclear",
    "Biomassa": "biomassa",
    "Resíduos Industriais": "biomassa",
    "Outras Multi-Combustível": "biomassa",
}
SUBSISTEMAS = {"SE": "SIN_SECO", "S": "SIN_S", "NE": "SIN_NE", "N": "SIN_N"}
GRUPO_TERMICO = {
    "GÁS": "gas",
    "MULTI-COMBUSTÍVEL GÁS/DIESEL": "gas",
    "RESÍDUO CICLO COMBINADO": "gas",
    "CARVÃO": "carvao",
    "ÓLEO COMBUSTÍVEL": "oleo",
    "ÓLEO DIESEL": "oleo",
    "MULTI-COMBUSTÍVEL DIESEL/ÓLEO": "oleo",
    "NUCLEAR": "nuclear",
    "BIOMASSA": "biomassa",
    "RESÍDUOS INDUSTRIAIS": "biomassa",
}
# Fontes no PDE 2035 (figura 3-6, existente e contratada, GW; figura 3-23, expansão
# indicativa acumulada, MW) que formam cada fonte do modelo.
PDE_FONTES = {
    "hidro": (["UHE", "PCH"], ["Hidro (MW)"]),
    "eolica": (["EOLICA"], ["Eólica (MW)"]),
    "solar": (["Solar"], ["Solar (MW)"]),
    "gas": (["GAS"], ["UTE Flex (MW)", "UTE Inflex (MW)"]),
    "carvao": (["CARVAO"], []),
    "oleo": (["DIESEL / ÓLEO"], []),
    # Angra 3 já está na capacidade contratada (3-6) desde 2033; a 3-23 a repete
    "nuclear": (["NUCLEAR"], []),
    "biomassa": (["BIOMASSA", "PCT"], ["UTE Bio (MW)"]),
}
CUSTO_DEFICIT = 10_000.0  # R$/MWh: penalidade do modelo, não o custo de déficit regulatório


def _baixar(nome: str, url: str | None = None, ext: str = "csv") -> tuple[Path, str]:
    destino = RAIZ / "build/fontes" / f"{nome}.{ext}"
    destino.parent.mkdir(parents=True, exist_ok=True)
    if not destino.exists():
        with urllib.request.urlopen(url or URLS[nome], timeout=300) as r:  # noqa: S310
            destino.write_bytes(r.read())
    return destino, hashlib.sha256(destino.read_bytes()).hexdigest()


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", str(s).upper())
    return "".join(ch for ch in s if ch.isalnum())


def _figura(arquivo: bytes, aba: str) -> pd.DataFrame:
    bruto = pd.read_excel(io.BytesIO(arquivo), sheet_name=aba, header=None)
    i = next(i for i in range(3, 12) if str(bruto.iat[i, 0]).strip() == "Ano")
    df = bruto.iloc[i + 1 :].dropna(how="all")
    df.columns = [str(c).strip() for c in bruto.iloc[i]]
    df = df[pd.to_numeric(df["Ano"], errors="coerce").notna()]
    return df.astype(float).astype({"Ano": int}).set_index("Ano")


def _estender(s: pd.Series) -> pd.Series:
    ult = int(s.index.max())
    taxa = (s.loc[ult] / s.loc[ult - 5]) ** (1 / 5)
    return pd.Series(
        {a: float(s.loc[a]) if a <= ult else float(s.loc[ult]) * taxa ** (a - ult) for a in ANOS}
    )


def main() -> int:
    arq, shas = {}, {}
    for nome in URLS:
        arq[nome], shas[nome] = _baixar(nome)

    def ler(nome: str) -> pd.DataFrame:
        df = pd.read_csv(arq[nome], sep=";")
        if "id_subsistema" in df:
            df["id_subsistema"] = df["id_subsistema"].astype(str).str.strip()
        return df

    # --- geração térmica por grupo e por subsistema e mês (geração por usina) -------------
    partes = []
    for nome, url in URLS_USINAS.items():
        caminho, shas[nome] = _baixar(nome, url, "parquet")
        g = pd.read_parquet(
            caminho, columns=["din_instante", "id_subsistema", "nom_tipocombustivel", "val_geracao"]
        )
        g["grupo"] = g.nom_tipocombustivel.map(GRUPO_GERACAO)
        g = g.dropna(subset=["grupo"])
        g["mes"] = pd.to_datetime(g.din_instante).dt.month
        g["val_geracao"] = pd.to_numeric(g.val_geracao)
        horas = g.din_instante.nunique()
        partes.append(g.groupby(["id_subsistema", "grupo", "mes"]).val_geracao.sum() / horas)
    ger_termica = pd.concat(partes)

    # --- balanço mensal por subsistema (MWmédios) -----------------------------------------
    bal = ler("ons_balanco_2025")
    bal = bal[bal.id_subsistema.isin(SUBSISTEMAS)]
    bal["mes"] = pd.to_datetime(bal.din_instante).dt.month
    cols = {
        "val_gerhidraulica": "hidro",
        "val_gertermica": "termica",
        "val_gereolica": "eolica",
        "val_gersolar": "solar",
        "val_carga": "carga",
        "val_intercambio": "intercambio",
    }
    mensal = bal.groupby(["id_subsistema", "mes"])[list(cols)].mean().rename(columns=cols)
    ena = ler("ons_ena_2025")
    ena["mes"] = pd.to_datetime(ena.ena_data).dt.month
    ena["mlt"] = ena.ena_bruta_regiao_mwmed / ena.ena_bruta_regiao_percentualmlt * 100
    ena_m = ena.groupby(["id_subsistema", "mes"])[["ena_bruta_regiao_mwmed", "mlt"]].mean()
    ear = ler("ons_ear_2025").sort_values("ear_data")
    ear_g = ear.groupby("id_subsistema").agg(
        maximo=("ear_max_subsistema", "max"),
        inicial=("ear_verif_subsistema_mwmes", "first"),
        final=("ear_verif_subsistema_mwmes", "last"),
    )

    # --- capacidade em 31/12/2025, por subsistema e fonte (MW) -----------------------------
    cap = ler("ons_capacidade")
    cap = cap[
        cap.dat_desativacao.isna()
        & (pd.to_datetime(cap.dat_entradaoperacao) <= f"{ANO_BASE}-12-31")
    ]
    tipo = {"HIDROELÉTRICA": "hidro", "EOLIELÉTRICA": "eolica", "FOTOVOLTAICA": "solar"}
    cap["fonte"] = cap.nom_tipousina.map(tipo).fillna(cap.nom_combustivel.map(GRUPO_TERMICO))
    capac = (
        cap.dropna(subset=["fonte"])
        .groupby(["id_subsistema", "fonte"])["val_potenciaefetiva"]
        .sum()
        .unstack(fill_value=0.0)
    )

    # --- custo variável por grupo térmico (R$/MWh, média de 2025, ponderada pela potência) --
    cvu = ler("ons_cvu_2025")
    cvu_usina = cvu.assign(k=cvu.nom_usina.map(_norm)).groupby("k").val_cvu.mean()
    term = (
        cap[cap.fonte.isin(set(GRUPO_TERMICO.values()))]
        .groupby(["id_subsistema", "nom_usina", "fonte"])
        .val_potenciaefetiva.sum()
        .reset_index()
    )
    term["cvu"] = term.nom_usina.map(_norm).map(cvu_usina)
    casadas = term.dropna(subset=["cvu"])
    custo = (
        casadas.assign(p=casadas.cvu * casadas.val_potenciaefetiva).groupby("fonte").p.sum()
        / casadas.groupby("fonte").val_potenciaefetiva.sum()
    ).to_dict()
    custo["nuclear"] = float(cvu[cvu.nom_usina.str.contains("ANGRA", case=False)].val_cvu.mean())
    # biomassa e resíduos: geração das usinas de cana e da indústria, que não entra em ordem de
    # mérito; ficam com custo zero e entram pela térmica mínima
    custo["biomassa"] = 0.0
    cobertura = float(casadas.val_potenciaefetiva.sum() / term.val_potenciaefetiva.sum())

    # --- intercâmbio: limite = 1,2 × o maior intercâmbio líquido mensal de 2025 com o SE --
    limites = {s: float(1.2 * mensal.loc[s, "intercambio"].abs().max()) for s in ["S", "NE", "N"]}

    # --- fatores de capacidade de eólica e solar por subsistema e mês ----------------------
    fc = {}
    for s in SUBSISTEMAS:
        fc[s] = {}
        for f in ["eolica", "solar"]:
            c = float(capac.loc[s, f]) if f in capac.columns else 0.0
            fc[s][f] = [
                round(float(mensal.loc[(s, m), f]) / c, 6) if c > 0 else 0.0 for m in range(1, 13)
            ]

    sub = {}
    for s in SUBSISTEMAS:
        sub[s] = {
            "carga": [round(float(mensal.loc[(s, m), "carga"]), 3) for m in range(1, 13)],
            "geracao": {
                f: [round(float(mensal.loc[(s, m), f]), 3) for m in range(1, 13)]
                for f in ["hidro", "termica", "eolica", "solar"]
            },
            "ena": [
                round(float(ena_m.loc[(s, m), "ena_bruta_regiao_mwmed"]), 3) for m in range(1, 13)
            ],
            "mlt": [round(float(ena_m.loc[(s, m), "mlt"]), 3) for m in range(1, 13)],
            "armazenamento_max": round(float(ear_g.loc[s, "maximo"]), 3),
            "armazenamento_inicial": round(float(ear_g.loc[s, "inicial"]), 3),
            "armazenamento_final": round(float(ear_g.loc[s, "final"]), 3),
            "capacidade": {f: round(float(capac.loc[s].get(f, 0.0)), 3) for f in capac.columns},
            "fator_capacidade": fc[s],
            # geração de 2025 por grupo térmico (geração por usina); na biomassa, a própria geração
            # do modelo (não despachável)
            "geracao_termica": {
                g: [round(float(ger_termica.get((s, g, m), 0.0)), 3) for m in range(1, 13)]
                for g in ["nuclear", "carvao", "gas", "oleo", "biomassa"]
            },
            "limite_intercambio_com_se": limites.get(s),
        }
    # água não usada, piso térmico, custo do gás, valor da água e afluência média desde 2013
    # (ELE-4 e ELE-8 a ELE-11), e o que o ONS já mediu no ano em curso
    serie = ec.ler_mensal(RAIZ)
    termicas = ec.ler_termicas(RAIZ)
    u = termicas[
        "usinas"
    ]  # pelo nome só casa uma usina a carvão, a mais barata; pelo código, todas
    u = u[(u.grupo == "carvao") & (u.ano == ANO_BASE)]
    custo["carvao"] = float((u.cvu * u.mw).sum() / u.mw.sum())
    agua = ec.corrigir(sub, serie, ANO_BASE, termicas, ano_piso=ANO_BASE + 1)
    corrente = pd.read_parquet(RAIZ / "dados/base/ons/sin_ano_corrente.parquet")
    for s, x in ec.ano_corrente(serie, corrente, termicas["geracao"], ANO_BASE + 1).items():
        sub[s]["observado"] = x
    for s, x in ec.afluencia_relativa(serie, ANO_BASE).items():
        sub[s]["afluencia_relativa"] = x
    with open(RAIZ / "dados/parametros/calibracao_eletricidade.yaml", "w", encoding="utf-8") as f:
        f.write(
            AVISO
            + yaml.safe_dump(
                {
                    "ano_base": ANO_BASE,
                    "unidades": {
                        "potencia": "MW",
                        "energia": "MWmédio",
                        "armazenamento": "MWmês",
                        "custo": "R$/MWh de 2025",
                    },
                    "subsistemas": sub,
                    "custo_variavel": {k: round(float(v), 3) for k, v in custo.items()},
                    "cobertura_custo_variavel": round(cobertura, 4),
                    "custo_deficit": CUSTO_DEFICIT,
                    "valor_agua": agua,
                    "disponibilidade": {"hidro": 0.90, "termica": 0.90},
                    "fontes": {
                        k: {
                            "url": URLS.get(k) or URLS_USINAS[k],
                            "sha256": shas[k],
                            "baixado_em": date.today().isoformat(),
                        }
                        for k in list(URLS) + list(URLS_USINAS)
                    },
                },
                allow_unicode=True,
                sort_keys=False,
            )
        )

    # --- premissas: índice de carga e de capacidade por fonte (PDE 2035) -------------------
    final = mercado.ler_zip(RAIZ / "build/fontes/pde_relatorio_final.zip")
    dem = mercado._arquivo(final, "02_Demanda de Energia")
    ger = mercado._arquivo(final, "03_Geração Centralizada")
    carga = _figura(dem, "Figura 2-25").iloc[:, 1]  # cenário de referência, GWmédios
    existente = _figura(ger, "Figura 3-6")  # GW
    indicativa = _figura(ger, "Figura 3-23")  # MW acumulados desde 2026
    linhas = []

    def add(var, setor, serie):
        for a in ANOS:
            linhas.append(
                {
                    "variavel": var,
                    "regiao": "BR",
                    "setor": setor,
                    "ano": a,
                    "valor": float(serie[a]),
                }
            )

    ic = _estender(carga / carga.loc[ANO_BASE])
    add("eletricidade_indice_carga", "total", ic)
    # Energia média que eólica e solar entregam com a capacidade de 2035 (fatores de 2025).
    indices35 = {}
    for fonte, (cols_e, cols_i) in PDE_FONTES.items():
        t = existente[cols_e].sum(axis=1) * 1e3
        if cols_i:
            t = t.add(indicativa[cols_i].sum(axis=1).reindex(t.index, fill_value=0), fill_value=0)
        indices35[fonte] = float(t.loc[2035] / t.loc[ANO_BASE])
    e_ren35 = sum(
        sub[s]["capacidade"].get(f, 0.0)
        * indices35[f]
        * float(np.mean(sub[s]["fator_capacidade"][f]))
        for s in SUBSISTEMAS
        for f in ["eolica", "solar"]
    )
    carga25 = sum(float(np.mean(sub[s]["carga"])) for s in SUBSISTEMAS)
    for fonte, (cols_e, cols_i) in PDE_FONTES.items():
        total = existente[cols_e].sum(axis=1) * 1e3
        if cols_i:
            total = total.add(
                indicativa[cols_i].sum(axis=1).reindex(total.index, fill_value=0), fill_value=0
            )
        ind = (total / total.loc[ANO_BASE]).clip(lower=0)

        # Depois de 2035 (fim do PDE): eólica e solar crescem até a energia nova cobrir o
        # aumento da carga; gás e biomassa crescem com a carga (reserva firme); as demais ficam
        # constantes. É uma extrapolação até existir a expansão da capacidade (ECP).
        def fator(a: int, fonte: str = fonte) -> float:
            if a <= 2035:
                return 1.0
            if fonte in ("eolica", "solar"):
                return 1.0 + carga25 * (ic[a] - ic[2035]) / e_ren35
            if fonte in ("gas", "biomassa"):
                return ic[a] / ic[2035]
            return 1.0

        add(
            "eletricidade_indice_capacidade",
            fonte,
            pd.Series({a: float(ind.loc[min(a, 2035)]) * fator(a) for a in ANOS}),
        )
    pd.DataFrame(linhas).to_parquet(
        RAIZ / "dados/espelhos/premissas_eletricidade.parquet", index=False
    )

    fontes = list(PDE_FONTES)
    with open(RAIZ / "config/dimensoes_eletricidade.yaml", "w", encoding="utf-8") as f:
        f.write(
            AVISO
            + yaml.safe_dump(
                {
                    "setores": {
                        "hidro": "Hidrelétrica",
                        "eolica": "Eólica",
                        "solar": "Solar fotovoltaica",
                        "gas": "Termelétrica a gás",
                        "carvao": "Termelétrica a carvão",
                        "oleo": "Termelétrica a óleo",
                        "nuclear": "Nuclear",
                        "biomassa": "Termelétrica a biomassa e resíduos",
                        "termica": "Termelétrica (total)",
                        "deficit": "Déficit",
                        "vertimento": "Vertimento",
                        "carga": "Carga",
                        "intercambio": "Intercâmbio líquido (exportação positiva)",
                    }
                },
                allow_unicode=True,
                sort_keys=False,
            )
        )
    regioes = list(SUBSISTEMAS.values()) + ["BR"]
    var = {
        "eletricidade_indice_carga": (
            "Índice da carga de energia do SIN (PDE 2035, referência)",
            "índice (ano base = 1)",
            ["BR"],
            ["total"],
        ),
        "eletricidade_indice_capacidade": (
            "Índice da capacidade instalada por fonte (PDE 2035)",
            "índice (ano base = 1)",
            ["BR"],
            fontes,
        ),
        "eletricidade_geracao": (
            "Geração média anual por fonte",
            "MWmédio",
            regioes,
            fontes + ["termica", "deficit", "vertimento", "carga", "intercambio"],
        ),
        "eletricidade_cmo": (
            "Custo marginal de operação, média anual (dual do balanço)",
            "R$ de 2025/MWh",
            regioes,
            ["total"],
        ),
        "eletricidade_armazenamento": ("Armazenamento no fim do ano", "MWmês", regioes, ["total"]),
    }
    with open(RAIZ / "config/variaveis_eletricidade.yaml", "w", encoding="utf-8") as f:
        f.write(
            AVISO
            + yaml.safe_dump(
                {
                    "variaveis": {
                        k: {"descricao": d, "unidade": u, "regioes": r, "setores": s, "piso": 0.01}
                        for k, (d, u, r, s) in var.items()
                    }
                },
                allow_unicode=True,
                sort_keys=False,
            )
        )
    tot = mensal.groupby(level=0).mean().sum()
    print("2025 (GWmédios):", (tot / 1e3).round(1).to_dict())
    print(
        "custos variáveis:", {k: round(v) for k, v in custo.items()}, f"cobertura {cobertura:.0%}"
    )
    print("limites de intercâmbio:", {k: round(v) for k, v in limites.items()})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
