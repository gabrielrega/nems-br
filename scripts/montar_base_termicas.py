"""Monta a geração térmica por motivo de despacho, o custo das usinas a gás e o SIN de 2026 (ONS).

Gera em dados/base/ons/:
  termica_motivo_mensal.parquet  geração de cada grupo por subsistema e mês desde 2013, MWmédios:
                                 total e a parte que roda fora da ordem de mérito
  usinas_termicas_anual.parquet       usinas a gás e a carvão por ano: potência praticada e custo
                                 variável nominal
  sin_ano_corrente.parquet       afluência, armazenamento e geração do ano em curso, por mês

A parte fora do mérito soma inflexibilidade, razões elétricas, unit commitment e reserva; não
inclui exportação nem garantia energética. A potência praticada é o percentil 99,5 da geração por
hora.

    python scripts/montar_base_termicas.py
"""

from __future__ import annotations

import sys
import urllib.error
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from calibrar_eletricidade import GRUPO_TERMICO, S3, _baixar, _norm  # noqa: E402
from montar_base_eletricidade import CSV  # noqa: E402
from montar_base_precos import registrar  # noqa: E402

CORRENTE = 2026
ANOS = range(2013, CORRENTE + 1)
ANOS_CVU = range(2010, CORRENTE + 1)
MOTIVO = f"{S3}/geracao_termica_despacho_2_ho/GERACAO_TERMICA_DESPACHO"
FORA = [
    "val_verifinflexibilidade",
    "val_verifrazaoeletrica",
    "val_verifunitcommitment",
    "val_verifgsub",
    "val_verifreservapotencia",
]
GRUPOS = ("gas", "carvao", "oleo", "nuclear")
# usinas que não casam pelo nome com o cadastro, pelo começo do nome
A_MAO = {
    "gas": (
        *("Norte Fluminense", "Termorio", "Cubatão", "Seropédica", "Três Lagoas", "Maranhão 4"),
        *("Maranhão 5", "Nova Venécia 2", "Cristiano Rocha", "Manauara", "Ponta Negra"),
    ),
    "carvao": ("Jorge Lacerda",),
    "oleo": ("Goiânia", "Araguaia"),
}


def _arquivos(ano: int, arquivos: dict, fontes: dict) -> list[Path]:
    """Um arquivo por ano até 2021 e um por mês depois."""
    nomes = [(f"ons_motivo_{ano}", f"{MOTIVO}_{ano}.parquet")]
    if ano >= 2022:
        nomes = [
            (f"ons_motivo_{ano}_{m:02d}", f"{MOTIVO}-2_{ano}_{m:02d}.parquet") for m in range(1, 13)
        ]
    out = []
    for nome, url in nomes:
        try:
            arquivos[nome], _ = _baixar(nome, url, "parquet")
        except urllib.error.HTTPError:
            if ano == CORRENTE:  # mês ainda não publicado
                continue
            raise
        fontes[nome] = {"url": url, "uso": f"geração térmica por motivo de despacho, {ano} (ONS)"}
        out.append(arquivos[nome])
    return out


def ler_motivos(arq: Path) -> pd.DataFrame:
    """Média mensal por usina (MWmédios) e a potência praticada no período do arquivo."""
    d = pd.read_parquet(arq)
    d.columns = [c.lower() for c in d.columns]
    v = ["val_verifgeracao", *FORA]
    d[v] = d[v].apply(pd.to_numeric, errors="coerce").fillna(0.0)
    d["din_instante"] = pd.to_datetime(d.din_instante)
    d["ano"], d["mes"] = d.din_instante.dt.year, d.din_instante.dt.month
    d["subsistema"] = d.id_subsistema.astype(str).str.strip()
    d["codigo"] = pd.to_numeric(d.cod_usinaplanejamento, errors="coerce")
    d["combustivel"] = d.nom_combustivel.astype(str) if "nom_combustivel" in d else ""
    horas = d.groupby("mes").din_instante.nunique()
    g = d.groupby(["ano", "mes", "subsistema", "nom_usina"])
    t = g[v].sum()
    t = t.div(t.index.get_level_values("mes").map(horas), axis=0)
    t["pratica"] = g.val_verifgeracao.quantile(0.995)
    t["codigo"], t["combustivel"] = g.codigo.first(), g.combustivel.first()
    t["fora"] = t[FORA].sum(axis=1).clip(upper=t.val_verifgeracao)
    return t.rename(columns={"val_verifgeracao": "geracao"}).drop(columns=FORA).reset_index()


def grupo(t: pd.DataFrame, cadastro: pd.DataFrame) -> pd.Series:
    def do_nome(x: str) -> str | None:
        for parte, g in (("Gás", "gas"), ("Carv", "carvao"), ("leo", "oleo"), ("Nucl", "nuclear")):
            if parte in x:
                return g
        return x or None

    chave = t.nom_usina.map(_norm)
    novo = t.combustivel.map(do_nome)
    dos_novos = novo.dropna().groupby(chave[novo.notna()]).first()
    c = cadastro.assign(k=cadastro.nom_usina.map(_norm), g=cadastro.nom_combustivel)
    do_cadastro = c.assign(g=c.g.map(GRUPO_TERMICO)).dropna(subset=["g"]).groupby("k").g.first()
    out = novo.fillna(chave.map(dos_novos)).fillna(chave.map(do_cadastro))
    for g, nomes in A_MAO.items():
        casa = t.nom_usina.str.startswith(nomes)
        out = out.mask(casa & (out.isna() | (g == "oleo")), g)
    return out


def corrente(arq: dict[str, Path]) -> pd.DataFrame:
    e = pd.read_csv(arq["ena"], sep=";").rename(columns={"ena_bruta_regiao_mwmed": "ena"})
    e["mes"] = pd.to_datetime(e.ena_data).dt.month
    r = pd.read_csv(arq["ear"], sep=";").sort_values("ear_data")
    r["mes"] = pd.to_datetime(r.ear_data).dt.month
    b = pd.read_csv(arq["balanco"], sep=";")
    b["mes"] = pd.to_datetime(b.din_instante).dt.month
    for d in (e, r, b):
        d["subsistema"] = d.id_subsistema.astype(str).str.strip()
    chave = ["subsistema", "mes"]
    nomes = {"val_gerhidraulica": "hidro", "val_gereolica": "eolica", "val_gersolar": "solar"}
    nomes |= {"val_gertermica": "termica", "val_carga": "carga"}
    t = b.groupby(chave)[list(nomes)].mean().rename(columns=nomes)
    t = t.join(e.groupby(chave).ena.mean())
    t["ear_final"] = r.groupby(chave).ear_verif_subsistema_mwmes.last()
    t = t.loc[["SE", "S", "NE", "N"]]
    x = t.rename_axis(columns="variavel").stack().rename("valor").reset_index()
    return x.assign(ano=CORRENTE)[["ano", "mes", "subsistema", "variavel", "valor"]]


def main() -> int:
    arquivos, fontes = {}, {}
    url = f"{S3}/capacidade-geracao/CAPACIDADE_GERACAO.csv"
    cad = pd.read_csv(_baixar("ons_capacidade", url)[0], sep=";")
    t = pd.concat([ler_motivos(a) for ano in ANOS for a in _arquivos(ano, arquivos, fontes)])
    t = t.reset_index(drop=True)
    t["grupo"] = grupo(t, cad)
    destino = RAIZ / "dados/base/ons"
    m = t[t.grupo.isin(GRUPOS)].groupby(["ano", "mes", "subsistema", "grupo"])
    m[["geracao", "fora"]].sum().round(3).reset_index().to_parquet(
        destino / "termica_motivo_mensal.parquet", index=False
    )

    chave = ["ano", "grupo", "subsistema", "codigo"]
    u = t[t.grupo.isin(["gas", "carvao"]) & t.codigo.notna()].groupby(chave).pratica.max()
    # potência de cada usina com o que ela já mostrou até o ano
    u = u.unstack("ano").reindex(columns=ANOS).cummax(axis=1).ffill(axis=1)
    u[list(range(ANOS_CVU[0], ANOS[0]))] = u[[ANOS[0]]].to_numpy().repeat(ANOS[0] - ANOS_CVU[0], 1)
    mw = u.stack().rename("mw").rename_axis([*chave[1:], "ano"]).reset_index()
    custos = []
    for ano in ANOS_CVU:
        caminho, uso = CSV["cvu"]
        nome, url = f"ons_cvu_{ano}", f"{S3}/{caminho}_{ano}.csv"
        arquivos[nome], _ = _baixar(nome, url)
        fontes[nome] = {"url": url, "uso": f"{uso}, {ano} (ONS)"}
        c = pd.read_csv(arquivos[nome], sep=";")
        c["cvu"] = pd.to_numeric(c.val_cvu, errors="coerce")
        c["codigo"] = pd.to_numeric(c.cod_usinaplanejamento, errors="coerce")
        c = c[c.cvu > 0].groupby("codigo").agg(cvu=("cvu", "mean"), usina=("nom_usina", "first"))
        custos.append(c.reset_index().assign(ano=ano))
    g = mw.merge(pd.concat(custos), on=["ano", "codigo"]).query("mw > 5")
    g["codigo"] = g.codigo.astype(int)
    g.round(3).sort_values(chave).to_parquet(destino / "usinas_termicas_anual.parquet", index=False)

    arq = {}
    for k in ("balanco", "ena", "ear"):
        caminho, uso = CSV[k]
        nome, url = f"ons_{k}_{CORRENTE}", f"{S3}/{caminho}_{CORRENTE}.csv"
        arq[k], _ = _baixar(nome, url)
        arquivos[nome], fontes[nome] = arq[k], {"url": url, "uso": f"{uso}, {CORRENTE} (ONS)"}
    corrente(arq).to_parquet(destino / "sin_ano_corrente.parquet", index=False)
    registrar(arquivos, fontes, "# Térmicas por motivo: scripts/montar_base_termicas.py.\n")

    sem = t[t.grupo.isna()].groupby("nom_usina").geracao.sum().sort_values() / 12
    print("sem grupo, MWmédios-ano:", sem.tail(8).round(0).to_dict())
    a = t[t.grupo.isin(GRUPOS)].groupby(["ano", "mes", "grupo"])[["geracao", "fora"]].sum()
    print(a.groupby(["ano", "grupo"]).mean().unstack().round(0).to_string())
    print(
        g[g.ano == 2025]
        .groupby(["grupo", "subsistema"])
        .agg(mw=("mw", "sum"), usinas=("cvu", "size"))
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
