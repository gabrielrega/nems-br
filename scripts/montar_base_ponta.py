"""Monta a ponta mensal do SIN e a potência disponível nela (ONS, dados por hora).

A ponta que aperta o sistema é a da carga líquida: a carga menos a eólica e a solar. Com as placas
nos telhados, ela saiu do meio da tarde para o começo da noite. Gera em dados/base/ons/:

  ponta_mensal.parquet  ano, mes, variavel, valor (MW):
    carga_media         carga média do mês
    carga, liquida      na hora de maior carga líquida do mês; `hora` diz qual
    eolica, solar, hidro, termica   média das 10 horas de maior carga líquida (1,4% do mês)
    hidro_sincronizada  maior soma, em uma hora, da potência das hidrelétricas em operação
    disponivel_<grupo>, instalada_<grupo>   térmicas na hora de maior carga líquida, desde 2021

    python scripts/montar_base_ponta.py
"""

from __future__ import annotations

import sys
import urllib.error
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from calibrar_eletricidade import S3, _baixar  # noqa: E402
from montar_base_precos import registrar  # noqa: E402

CORRENTE = 2026
ANOS = range(2006, CORRENTE + 1)
ANOS_USINAS = range(2021, CORRENTE + 1)
HORAS_PONTA = 10  # 1,4% do mês, o tempo de ponta da EPE (NT DEE 035/17)
# Horas em que a soma da geração erra a carga por mais que isto são falha de registro (há um dia
# assim em janeiro de 2026, com 23 GW). A diferença comum, até 5 GW, é de medição.
FALHA = 6000.0
BALANCO = f"{S3}/balanco_energia_subsistema_ho/BALANCO_ENERGIA_SUBSISTEMA"
USINAS = f"{S3}/disponibilidade_usina_ho/DISPONIBILIDADE_USINA"
GRUPO = {
    "Hidráulica": "hidro",
    "Gás": "gas",
    "Carvão": "carvao",
    "Nuclear": "nuclear",
    "Óleo Combustível": "oleo",
    "Óleo Diesel": "oleo",
    "Multi-Combustível Diesel/Óleo": "oleo",
}
POTENCIA = {
    "val_potenciainstalada": "instalada",
    "val_dispoperacional": "disponivel",
    "val_dispsincronizada": "sincronizada",
}


def ler_balanco(arq: Path) -> pd.DataFrame:
    """Balanço do SIN por hora, sem as horas com falha de registro."""
    b = pd.read_csv(arq, sep=";")
    b = b[b.id_subsistema.str.strip() == "SIN"]
    b = b.set_index(pd.to_datetime(b.din_instante)).filter(like="val_")
    b = b.apply(pd.to_numeric, errors="coerce")
    b.columns = [c.removeprefix("val_").removeprefix("ger") for c in b.columns]
    b = b.rename(columns={"hidraulica": "hidro"})
    b[["eolica", "solar"]] = b[["eolica", "solar"]].fillna(0.0)  # vazias antes de existirem
    b["liquida"] = b.carga - b.eolica - b.solar
    return b[(b.liquida - b.hidro - b.termica - b.intercambio).abs() <= FALHA]


def ler_usinas(arq: Path) -> pd.DataFrame:
    """Potência por hora: colunas (medida, grupo)."""
    colunas = ["nom_tipocombustivel", "din_instante", *POTENCIA]
    if arq.suffix == ".csv":
        d = pd.read_csv(arq, sep=";", usecols=colunas)
    else:
        d = pd.read_parquet(arq, columns=colunas)
    v = d[list(POTENCIA)].apply(pd.to_numeric, errors="coerce")
    hora, grupo = pd.to_datetime(d.din_instante), d.nom_tipocombustivel.map(GRUPO)
    return v.rename(columns=POTENCIA).groupby([hora, grupo]).sum().unstack()


def ponta(b: pd.DataFrame, u: pd.DataFrame | None) -> dict[str, float]:
    """Resumo de um mês."""
    hora = b.liquida.idxmax()
    topo = b.nlargest(HORAS_PONTA, "liquida")
    out = {
        "carga_media": b.carga.mean(),
        "carga": b.carga[hora],
        "liquida": b.liquida[hora],
        "hora": hora.hour,
        **{f: topo[f].mean() for f in ("eolica", "solar", "hidro", "termica")},
    }
    if u is not None:
        out["hidro_sincronizada"] = u["sincronizada", "hidro"].max()
        if hora in u.index:
            for g in ("gas", "carvao", "nuclear", "oleo"):
                for medida in ("disponivel", "instalada"):
                    out[f"{medida}_{g}"] = u.loc[hora, (medida, g)]
    return out


def main() -> int:
    arquivos: dict[str, Path] = {}
    fontes: dict[str, dict] = {}
    linhas = []
    for ano in ANOS:
        nome, url = f"ons_balanco_{ano}", f"{BALANCO}_{ano}.csv"
        arquivos[nome], _ = _baixar(nome, url)
        fontes[nome] = {"url": url, "uso": f"balanço do SIN por hora, {ano} (ONS)"}
        for mes, b in (d := ler_balanco(arquivos[nome])).groupby(d.index.month):
            u = None
            if ano in ANOS_USINAS:
                nome = f"ons_disponibilidade_{ano}_{mes:02d}"
                ext = "csv" if ano < 2023 else "parquet"
                url = f"{USINAS}_{ano}_{mes:02d}.{ext}"
                try:
                    arquivos[nome], _ = _baixar(nome, url, ext)
                except urllib.error.HTTPError:
                    if ano != CORRENTE:  # mês ainda não publicado
                        raise
                else:
                    uso = f"potência disponível por usina e hora, {mes:02d}/{ano} (ONS)"
                    fontes[nome] = {"url": url, "uso": uso}
                    u = ler_usinas(arquivos[nome])
            linhas += [(ano, mes, k, float(v)) for k, v in ponta(b, u).items()]
    t = pd.DataFrame(linhas, columns=["ano", "mes", "variavel", "valor"])
    t.to_parquet(RAIZ / "dados/base/ons/ponta_mensal.parquet", index=False)
    registrar(arquivos, fontes, "# Ponta por mês: scripts/montar_base_ponta.py.\n")
    p = t[t.ano >= 2021].pivot_table(index=["ano", "mes"], columns="variavel", values="valor")
    print(p.round(0).to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
