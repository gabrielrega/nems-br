"""Monta a base mensal da eletricidade (ONS, 2006–2025) do despacho e do teste retroativo dele.

Baixa os dados abertos do ONS para build/fontes/ (cerca de 730 MB, quase tudo geração horária por
usina) e gera:

  dados/base/ons/sin_mensal.parquet        por subsistema e mês (MWmédios; armazenamento em MWmês):
                                           balanço, geração térmica por grupo, ENA e MLT,
                                           armazenamento no primeiro e no último dia, e CMO nominal
  dados/base/ons/capacidade_anual.parquet  potência em 31/12 por subsistema e fonte, MW
  dados/base/ons/cvu_anual.parquet         custo variável por grupo térmico, R$/MWh nominais

As definições são as de scripts/calibrar_eletricidade.py. Duas quebras vêm da origem: desde 2021 o
balanço inclui as usinas pequenas (a carga e a biomassa sobem) e desde 2023 inclui a geração
distribuída (a carga e a solar sobem).

    python scripts/montar_base_eletricidade.py
"""

from __future__ import annotations

import sys
import urllib.error
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from calibrar_eletricidade import (  # noqa: E402
    GRUPO_GERACAO,
    GRUPO_TERMICO,
    S3,
    SUBSISTEMAS,
    _baixar,
    _norm,
)
from montar_base_precos import registrar  # noqa: E402

ANOS = range(2006, 2026)  # cinco anos até o primeiro ano base do teste retroativo (2010)
ANOS_CVU = range(2010, 2026)
CSV = {  # nome: (caminho no ONS, uso)
    "balanco": ("balanco_energia_subsistema_ho/BALANCO_ENERGIA_SUBSISTEMA", "balanço horário"),
    "ena": ("ena_subsistema_di/ENA_DIARIO_SUBSISTEMA", "energia afluente diária"),
    "ear": ("ear_subsistema_di/EAR_DIARIO_SUBSISTEMA", "energia armazenada diária"),
    "cvu": ("cvu_usitermica_se/CVU_USINA_TERMICA", "custo variável unitário semanal"),
    "cmo": ("cmo_se/CMO_SEMANAL", "custo marginal de operação semanal"),
}
USINAS = "geracao_usina_2_ho/GERACAO_USINA-2"
BALANCO = {
    "val_gerhidraulica": "hidro",
    "val_gertermica": "termica",
    "val_gereolica": "eolica",
    "val_gersolar": "solar",
    "val_carga": "carga",
    "val_intercambio": "intercambio",
}
# usinas a carvão do Sul no arquivo de CVU, sem espaços nem pontuação
CARVAO_SUL = ("CANDIOTA", "CHARQUEADA", "FIGUEIRA", "JLAC", "PMEDICI", "SJERONIMO")
TIPO = {"HIDROELÉTRICA": "hidro", "EOLIELÉTRICA": "eolica", "FOTOVOLTAICA": "solar"}


def _ler(arq: Path) -> pd.DataFrame:
    df = pd.read_csv(arq, sep=";")
    if "id_subsistema" in df:
        df["id_subsistema"] = df["id_subsistema"].astype(str).str.strip()
        df = df[df.id_subsistema.isin(SUBSISTEMAS)]
    return df.copy()


def _usinas(ano: int, arquivos: dict, fontes: dict) -> list[Path]:
    """Um arquivo por ano até 2021 e um por mês depois."""
    nomes = [(f"ons_geracao_usina_{ano}", f"{S3}/{USINAS}_{ano}.parquet")]
    if ano >= 2022:
        nomes = [
            (f"ons_geracao_usina_{ano}_{m:02d}", f"{S3}/{USINAS}_{ano}_{m:02d}.parquet")
            for m in range(1, 13)
        ]
    for nome, url in nomes:
        arquivos[nome], _ = _baixar(nome, url, "parquet")
        fontes[nome] = {"url": url, "uso": f"geração horária por usina, {ano} (ONS)"}
    return [arquivos[n] for n, _ in nomes]


def _longo(t: pd.DataFrame, ano: int) -> pd.DataFrame:
    x = t.rename_axis(index=["subsistema", "mes"], columns="variavel").stack().rename("valor")
    return x.reset_index().assign(ano=ano)


def mensal(ano: int, arq: dict[str, Path], usinas: list[Path]) -> pd.DataFrame:
    chave = ["id_subsistema", "mes"]
    b = _ler(arq["balanco"])
    b["mes"] = pd.to_datetime(b.din_instante).dt.month
    for c in BALANCO:
        b[c] = pd.to_numeric(b[c], errors="coerce").fillna(0.0)
    t = b.groupby(chave)[list(BALANCO)].mean().rename(columns=BALANCO)

    partes = []
    for u in usinas:
        g = pd.read_parquet(
            u, columns=["din_instante", "id_subsistema", "nom_tipocombustivel", "val_geracao"]
        )
        g["mes"] = pd.to_datetime(g.din_instante).dt.month
        horas = g.groupby("mes").din_instante.nunique()
        g["grupo"] = g.nom_tipocombustivel.map(GRUPO_GERACAO)
        g["val_geracao"] = pd.to_numeric(g.val_geracao, errors="coerce")
        g["id_subsistema"] = g.id_subsistema.astype(str).str.strip()
        s = g.dropna(subset=["grupo"]).groupby([*chave, "grupo"]).val_geracao.sum()
        partes.append(s / s.index.get_level_values("mes").map(horas))
    t = t.join(pd.concat(partes).unstack().fillna(0.0)).fillna(0.0)

    e = _ler(arq["ena"])
    e["mes"] = pd.to_datetime(e.ena_data).dt.month
    e["mlt"] = e.ena_bruta_regiao_mwmed / e.ena_bruta_regiao_percentualmlt * 100
    t = t.join(e.groupby(chave)[["ena_bruta_regiao_mwmed", "mlt"]].mean())
    r = _ler(arq["ear"]).sort_values("ear_data")
    r["mes"] = pd.to_datetime(r.ear_data).dt.month
    t = t.join(
        r.groupby(chave).agg(
            ear_max=("ear_max_subsistema", "max"),
            ear_inicial=("ear_verif_subsistema_mwmes", "first"),
            ear_final=("ear_verif_subsistema_mwmes", "last"),
        )
    )
    c = _ler(arq["cmo"])
    # cada semana tem o preço da data inicial; a que começa no ano anterior fica de fora
    c["data"] = pd.to_datetime(c.din_instante)
    c = c[c.data.dt.year == ano].assign(mes=lambda x: x.data.dt.month)
    c["val_cmomediasemanal"] = pd.to_numeric(c.val_cmomediasemanal, errors="coerce")
    t = t.join(c.groupby(chave).val_cmomediasemanal.mean().rename("cmo"))
    return _longo(t.rename(columns={"ena_bruta_regiao_mwmed": "ena"}), ano)


def capacidade(arq: Path) -> pd.DataFrame:
    c = _ler(arq)
    c["fonte"] = c.nom_tipousina.map(TIPO).fillna(c.nom_combustivel.map(GRUPO_TERMICO))
    entrada, saida = pd.to_datetime(c.dat_entradaoperacao), pd.to_datetime(c.dat_desativacao)
    partes = []
    for ano in ANOS:
        fim = pd.Timestamp(f"{ano}-12-31")
        x = c[(entrada <= fim) & (saida.isna() | (saida > fim))].dropna(subset=["fonte"])
        partes.append(
            x.groupby(["id_subsistema", "fonte"])
            .val_potenciaefetiva.sum()
            .rename("mw")
            .reset_index()
            .assign(ano=ano)
        )
    return pd.concat(partes, ignore_index=True).rename(columns={"id_subsistema": "subsistema"})


def cvu(ano: int, arq: Path, cadastro: pd.DataFrame) -> pd.DataFrame:
    """Média das usinas que casam pelo nome com o cadastro, ponderada pela potência; na nuclear, a
    média de Angra 1 e 2; no carvão, a média simples das usinas do Sul, porque só uma delas
    (Figueira, pequena e cara) casa pelo nome até 2018."""
    v = _ler(arq)
    v["val_cvu"] = pd.to_numeric(v.val_cvu, errors="coerce")
    usina = v.assign(k=v.nom_usina.map(_norm)).groupby("k").val_cvu.mean()
    t = cadastro.assign(cvu=cadastro.nom_usina.map(_norm).map(usina)).dropna(subset=["cvu"])
    t = t[t.fonte.isin(["gas", "oleo"])]
    p = t.assign(x=t.cvu * t.val_potenciaefetiva).groupby("fonte")
    out = (p.x.sum() / p.val_potenciaefetiva.sum()).to_dict()
    out["nuclear"] = float(v[v.nom_usina.str.contains("ANGRA", case=False)].val_cvu.mean())
    sul = usina[usina.index.str.startswith(CARVAO_SUL)]
    out["carvao"] = float(sul.mean())
    n = {**t.fonte.value_counts(), "nuclear": 2, "carvao": len(sul)}
    return pd.DataFrame(
        [(ano, g, x, int(n[g])) for g, x in out.items()],
        columns=["ano", "grupo", "cvu", "usinas"],
    )


def main() -> int:
    arquivos, fontes = {}, {}
    url = f"{S3}/capacidade-geracao/CAPACIDADE_GERACAO.csv"
    arquivos["ons_capacidade"], _ = _baixar("ons_capacidade", url)
    fontes["ons_capacidade"] = {"url": url, "uso": "cadastro de capacidade por usina (ONS)"}
    cad = _ler(arquivos["ons_capacidade"])
    cad["fonte"] = cad.nom_combustivel.map(GRUPO_TERMICO)
    cad = cad.groupby(["id_subsistema", "nom_usina", "fonte"]).val_potenciaefetiva.sum()
    cad = cad.reset_index()
    sin, custos = [], []
    for ano in ANOS:
        arq = {}
        for k, (caminho, uso) in CSV.items():
            if k == "cvu" and ano not in ANOS_CVU:
                continue
            nome, url = f"ons_{k}_{ano}", f"{S3}/{caminho}_{ano}.csv"
            try:
                arq[k], _ = _baixar(nome, url)
            except urllib.error.HTTPError as e:
                raise SystemExit(f"{url}: {e}") from None
            arquivos[nome], fontes[nome] = arq[k], {"url": url, "uso": f"{uso}, {ano} (ONS)"}
        sin.append(mensal(ano, arq, _usinas(ano, arquivos, fontes)))
        if ano in ANOS_CVU:
            custos.append(cvu(ano, arq["cvu"], cad))
    destino = RAIZ / "dados/base/ons"
    destino.mkdir(parents=True, exist_ok=True)
    m = pd.concat(sin, ignore_index=True)[["ano", "mes", "subsistema", "variavel", "valor"]]
    m.to_parquet(destino / "sin_mensal.parquet", index=False)
    capacidade(arquivos["ons_capacidade"]).to_parquet(
        destino / "capacidade_anual.parquet", index=False
    )
    v = pd.concat(custos, ignore_index=True)
    v.to_parquet(destino / "cvu_anual.parquet", index=False)
    registrar(
        arquivos,
        fontes,
        "# Entradas do ONS para o teste retroativo: scripts/montar_base_eletricidade.py.\n",
    )
    anual = m.groupby(["variavel", "ano", "subsistema"]).valor.mean().groupby(["variavel", "ano"])
    print((anual.sum().unstack(0) / 1e3).round(2).to_string())
    print(v.pivot(index="ano", columns="grupo", values="cvu").round(0).to_string())
    print(v.pivot(index="ano", columns="grupo", values="usinas").to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
