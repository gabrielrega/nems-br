"""Baixa as tabelas do AEO2026 da EIA e grava as séries dos EUA com os nomes do WEPS (W3).

O AEO é publicação do governo dos EUA, em domínio público. São dois casos: o Counterfactual
Baseline, central, com as regras de emissão de 2024 para veículos e usinas, e o que retira as duas.
O mapa entre os nomes do NEMS e do WEPS é o da própria EIA, no pacote do IEO2023
(scripts/weps_baixar.py).

Grava dados/base/eua/aeo2026.parquet: caso × variavel × ano.

    python scripts/atualizar_aeo2026.py
"""

from __future__ import annotations

import io
import sys
import urllib.request
from pathlib import Path

import openpyxl
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
PAGINA = "https://www.eia.gov/outlooks/aeo/"
MAPA = "build/weps/ieo2023/Source/models/aeoreader/data/NEMS_to_WEPS_mapping.xls"
CASOS = {"central": "excel/", "sem_regras": "excel/sidecases/electrnp/"}
TABELAS = range(1, 21)
# códigos que mudaram de 2023 para 2026
NOVOS = {"QUA:ea_Electricity": "QUA:ea_ElectIndUse"}
FATOR = {"quantity": 1000.0}  # quatrilhões de Btu → trilhões


def curto(codigo: str) -> str:
    """'QUA000:ea_Coal' → 'QUA:ea_Coal' (o número depois do nome da tabela varia)."""
    a, b = codigo.split(":", 1)
    c = f"{a[:3]}:{b}"
    return NOVOS.get(c, c)


def ler_tabelas(pasta: str) -> pd.DataFrame:
    linhas = {}
    for n in TABELAS:
        endereco = f"{PAGINA}{pasta}aeotab{n}.xlsx"
        with urllib.request.urlopen(endereco, timeout=120) as r:  # noqa: S310
            wb = openpyxl.load_workbook(io.BytesIO(r.read()), read_only=True, data_only=True)
        for ws in wb:
            anos: dict[int, int] = {}
            for lin in ws.iter_rows(values_only=True):
                if not anos:
                    x = {i: int(c) for i, c in enumerate(lin) if isinstance(c, (int, float))}
                    anos = x if len(x) > 10 and min(x.values()) > 2000 else {}
                elif isinstance(lin[0], str) and ":" in lin[0]:
                    linhas.setdefault(curto(lin[0]), {a: lin[i] for i, a in anos.items()})
    return pd.DataFrame(linhas).T.apply(pd.to_numeric, errors="coerce")


def no_weps(aeo: pd.DataFrame, mapa: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    partes: dict[str, pd.Series] = {}
    faltam = []
    for x in mapa.itertuples():
        cods = [c for c in (x.NEMS_id_xls, x.NEMS_id_xml) if isinstance(c, str)]
        if not cods:
            continue
        achou = next((curto(c) for c in cods if curto(c) in aeo.index), None)
        nome = x.WEPS_name if "/" in x.WEPS_name else x.WEPS_name.lower()
        if nome.lower().startswith(("sugn", "sucp")):
            nome = nome.lower()
        if achou is None:
            faltam.append(nome)
            continue
        s = aeo.loc[achou].fillna(0.0) * FATOR.get(x.type, 1.0)
        partes[nome] = partes[nome] + s if nome in partes else s
    out = pd.DataFrame(partes).T
    out.loc["qmgtr"] -= out.loc["qettr"]  # aeoreader.py: no NEMS, a gasolina inclui o etanol
    # gás total sem liquefação, para a demanda do WHAM (tabela 2 do AEO)
    out.loc["gas_total"] = aeo.loc["QUA:ia_NaturalGasSub"] * 1000
    return out, sorted(set(faltam))


def main() -> int:
    mapa = pd.read_excel(RAIZ / MAPA, "python_input")
    partes = []
    for caso, pasta in CASOS.items():
        out, faltam = no_weps(ler_tabelas(pasta), mapa)
        longo = out.rename_axis("variavel").reset_index().melt("variavel", None, "ano", "valor")
        partes.append(longo.assign(caso=caso))
        principais = [v for v in faltam if v[0] == "q" and "_" not in v]
        print(f"{caso}: {len(out)} séries; consumo sem código em 2026: {principais}")
    tudo = pd.concat(partes)[["caso", "variavel", "ano", "valor"]]
    tudo = tudo.astype({"ano": int, "valor": float}).sort_values(["caso", "variavel", "ano"])
    tudo.to_parquet(RAIZ / "dados/base/eua/aeo2026.parquet", index=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
