"""Monta a lista de usinas existentes e contratadas do SIN (ANEEL e ONS), no lugar da do PDE.

Gera dados/base/aneel/usinas.parquet, uma linha por usina ou projeto:
  origem      termica (usina que o ONS despacha), operacao (SIGA) ou obra (RALIE)
  fonte       gas, carvao, oleo, nuclear, eolica, solar, hidro, pch, biomassa
  mw          potência instalada
  inicio      data em que entrou ou deve entrar (previsão da fiscalização da ANEEL)
  fim         fim do último contrato conhecido (vazio: nenhum)
  regulado    tinha contrato de leilão em vigor em 2025

Projeto novo só entra com obra em andamento, ou com contrato de leilão e obra não paralisada. A
reserva de capacidade fica em reserva_capacidade.csv, à parte.

    python scripts/montar_base_usinas.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from calibrar_eletricidade import _baixar  # noqa: E402
from montar_base_ponta import GRUPO, USINAS  # noqa: E402
from montar_base_precos import registrar  # noqa: E402

DATASET = "https://dadosabertos.aneel.gov.br/dataset"
RALIE = f"{DATASET}/57e4b8b5-a5db-40e6-9901-27ca629d0477/resource"
FONTES = {  # nome: (url, uso)
    "aneel_siga": (
        f"{DATASET}/6d90b77c-c5f5-4d81-bdec-7bc619494bb9/resource/"
        "2f65a1b0-19b8-4360-8238-b34ab4693d55/download/siga-empreendimentos-geracao-diario.csv",
        "usinas em operação e outorgadas (SIGA)",
    ),
    "aneel_ralie_usina": (
        f"{RALIE}/4a615df8-4c25-48fa-bbea-873a36a79518/download/ralie-usina-atual.csv",
        "situação das obras de geração (RALIE)",
    ),
    "aneel_ralie_unidade": (
        f"{RALIE}/8a794ee4-3d41-4ce7-a80a-ae7702a16b7b/download/ralie-unidade-geradora-atual.csv",
        "previsão de entrada por unidade geradora (RALIE)",
    ),
    "aneel_ralie_leilao": (
        f"{RALIE}/2e47d5a5-ec9c-4f9e-b58d-08fcf37461f4/download/ralie-leilao-atual.csv",
        "leilão de cada projeto (RALIE)",
    ),
    "aneel_leiloes": (
        f"{DATASET}/593537c6-9e0e-4ed9-817a-2c5d5de05147/resource/"
        "a1328fc1-f06b-437d-8893-57ac2c8103df/download/resultado-leiloes-geracao.csv",
        "resultado dos leilões de energia desde 2005",
    ),
}
ULTIMO_MES = "2026_12"
TIPO = {"EOL": "eolica", "UFV": "solar", "UHE": "hidro", "PCH": "pch", "CGH": "pch"}
# carvão nacional: contratos até 31/12/2040 pelas leis 14.299/2022 e 15.269/2025
CARVAO_NACIONAL = {1260, 27093, 27094, 29767}
FIM_CARVAO = pd.Timestamp("2040-12-31")


def ler(arq: Path) -> pd.DataFrame:
    try:
        d = pd.read_csv(arq, sep=";", dtype=str, encoding="utf-8")
    except UnicodeDecodeError:
        d = pd.read_csv(arq, sep=";", dtype=str, encoding="latin-1")
    d["nucleo"] = pd.to_numeric(d.IdeNucleoCEG)
    return d


def num(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s.str.replace(",", "."), errors="coerce")


def contratos(leiloes: pd.DataFrame) -> pd.DataFrame:
    """Início e fim do último contrato de energia de cada usina. O leilão A-n entrega n anos
    depois; os de reserva (LER) e de fontes alternativas (FA), três."""
    n = pd.to_numeric(leiloes.DscTipoLeilao.str.extract(r"A-(\d)")[0]).fillna(3)
    ini = pd.to_numeric(leiloes.AnoLeilao) + n
    fim = ini + pd.to_numeric(leiloes.MdaDuracaoContrato)
    t = pd.DataFrame({"nucleo": leiloes.nucleo, "ini": ini, "fim": fim}).dropna()
    t = t.sort_values("fim").groupby("nucleo").agg(ini=("ini", "min"), fim=("fim", "max"))
    return t.astype(int)


def termicas(ons: pd.DataFrame, siga: pd.DataFrame, con: pd.DataFrame) -> pd.DataFrame:
    """Usinas que o ONS despacha, com a data de entrada do cadastro e o fim do contrato."""
    ons = ons.assign(fonte=ons.nom_tipocombustivel.map(GRUPO))
    ons = ons[ons.fonte.isin(["gas", "carvao", "oleo", "nuclear"])]
    ons = ons.sort_values("din_instante").groupby("nom_usina").last().reset_index()
    nucleo = pd.to_numeric(ons.ceg.str.extract(r"\.(\d{6})-")[0])
    entrada = siga.drop_duplicates("nucleo").set_index("nucleo").DatEntradaOperacao
    t = pd.DataFrame(
        {
            "origem": "termica",
            "nome": ons.nom_usina,
            "nucleo": nucleo,
            "uf": ons.id_estado,
            "fonte": ons.fonte,
            "mw": pd.to_numeric(ons.val_potenciainstalada),
            "inicio": pd.to_datetime(nucleo.map(entrada), errors="coerce"),
        }
    )
    fim = nucleo.map(con.fim)
    t["fim"] = pd.to_datetime(fim.map(lambda a: f"{a - 1:.0f}-12-31", na_action="ignore"))
    t.loc[nucleo.isin(CARVAO_NACIONAL), "fim"] = FIM_CARVAO
    t["regulado"] = (nucleo.map(con.ini) <= 2025) & (fim > 2025)
    return t


def operacao(siga: pd.DataFrame) -> pd.DataFrame:
    s = siga[siga.DscFaseUsina == "Operação"]
    fonte = s.SigTipoGeracao.map(TIPO)
    fonte = fonte.mask(
        (s.SigTipoGeracao == "UTE") & (s.DscOrigemCombustivel == "Biomassa"), "biomassa"
    )
    t = pd.DataFrame(
        {
            "origem": "operacao",
            "nome": s.NomEmpreendimento,
            "nucleo": s.nucleo,
            "uf": s.SigUFPrincipal,
            "fonte": fonte,
            "mw": num(s.MdaPotenciaFiscalizadaKw) / 1e3,
            "inicio": pd.to_datetime(s.DatEntradaOperacao, errors="coerce"),
        }
    )
    return t[t.fonte.notna() & (t.mw > 0)]


def obras(usina: pd.DataFrame, unidade: pd.DataFrame, leilao: pd.DataFrame) -> pd.DataFrame:
    """Unidades em obra ou com contrato, com a data prevista pela fiscalização da ANEEL."""
    le = leilao.sort_values("DatInicioSuprimento").groupby("nucleo").CodLeilao.last()
    u = usina.drop_duplicates("nucleo").set_index("nucleo")
    g = unidade[unidade.nucleo.isin(u.index)].copy()
    g["obra"] = g.nucleo.map(u.DscSituacaoObra)
    g["leilao"] = g.nucleo.map(le)
    g["mw"] = num(g.MdaPotenciaUnitaria) / 1e3
    g["inicio"] = pd.to_datetime(g.DatPrevisaoOpComercialSFG, errors="coerce")
    g = g[g.nucleo.map(u.DscSistema).str.contains("Interligado")]
    entra = (g.obra == "Em andamento") | ((g.leilao != "Nenhum") & (g.obra != "Paralisada"))
    g = g[entra & g.inicio.notna()]
    fonte = g.SigTipoGeracao.map(TIPO)
    ute = g.SigTipoGeracao == "UTE"
    fonte = fonte.mask(ute, g.DscOrigemCombustivel.map({"Biomassa": "biomassa", "Fóssil": "gas"}))
    t = g.assign(fonte=fonte).groupby(["nucleo", "inicio", "leilao"], as_index=False)
    t = t.agg(
        nome=("NomEmpreendimento", "first"),
        uf=("SigUFPrincipal", "first"),
        fonte=("fonte", "first"),
        mw=("mw", "sum"),
    )
    return t.assign(origem="obra")


def main() -> int:
    arquivos, fontes = {}, {}
    for nome, (url, uso) in FONTES.items():
        arquivos[nome], _ = _baixar(nome, url)
        fontes[nome] = {"url": url, "uso": f"{uso}, ANEEL"}
    d = {k.removeprefix("aneel_"): ler(a) for k, a in arquivos.items()}
    nome = f"ons_disponibilidade_{ULTIMO_MES}"
    ons, _ = _baixar(nome, f"{USINAS}_{ULTIMO_MES}.parquet", "parquet")
    t = pd.concat(
        [
            termicas(pd.read_parquet(ons), d["siga"], contratos(d["leiloes"])),
            operacao(d["siga"]),
            obras(d["ralie_usina"], d["ralie_unidade"], d["ralie_leilao"]),
        ],
        ignore_index=True,
    )
    t["regulado"] = t.regulado.astype("boolean").fillna(False).astype(bool)
    t.to_parquet(RAIZ / "dados/base/aneel/usinas.parquet", index=False)
    registrar(arquivos, fontes, "# Usinas contratadas: scripts/montar_base_usinas.py.\n")
    print(t.groupby(["origem", "fonte"]).mw.agg(["sum", "size"]).round(0).to_string())
    print(t[t.origem == "termica"].sort_values(["fonte", "fim"]).drop(columns="origem").to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
