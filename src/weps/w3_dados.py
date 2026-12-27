"""Dados da W3, lidos dos restarts do IEO2023: consumo por setor, produção, geração e carvão.

O `scripts/weps_importar.py` guarda tudo em `build/weps/w3.npz`, para a rodada não abrir os arquivos
grandes. Cinco casos: a referência (R), o petróleo caro e barato (HP e LP) e o PIB alto e baixo (HM
e LM). Os dois últimos dão as respostas do setor elétrico e servem de teste para os outros módulos.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from . import REGIOES

ARQUIVO = "build/weps/w3.npz"
CASOS = ("R", "HP", "LP", "HM", "LM")
ANO0, FIM = 2021, 2050
ANOS = list(range(ANO0, FIM + 1))
SETORES = ["rs", "cm", "in", "tr", "dh", "pg", "un"]
COMBUSTIVEIS = (
    """bm cd cl ds el et gt he ht hy jf ks lg mg ng nu ob op or pc rs sl sp wn ws""".split()
)
FONTES = "cl ng ds rs cd nu he wn sl gt bm ws or".split()
C = {f: i for i, f in enumerate(COMBUSTIVEIS)}
S = {s: i for i, s in enumerate(SETORES)}
REFINO = "IND_REFINERY"
# setores da indústria sem produção com o mesmo nome no módulo macro
PRODUCAO = {
    "IND_CHEMICALS": ["CHEM_BASIC", "CHEM_OTHER"],
    "IND_CHEM_FEEDSTOCK": ["CHEM_BASIC"],
    "IND_INDUSTRIAL_OTHER_FEEDSTOCK": ["INDUSTRIAL_OTHER"],
}
PRECOS = ("ng", "cl", "el")  # preços ao consumidor dos edifícios (rs e cm)
MODOS_FORA = {"ar": "PASSENGER_AIR", "ar_carga": "FREIGHT_AIR", "mar": "FREIGHT_INTL_MARINE"}


def _ler_caso(caminho: Path) -> dict[str, np.ndarray]:
    nr, ny = len(REGIOES), len(ANOS)
    with pd.HDFStore(caminho, "r") as h:
        chaves = set(h.keys())

        def ler(k: str) -> np.ndarray:
            if f"/{k}" not in chaves:
                return np.zeros((nr, ny))
            return h[k].reindex(index=REGIOES)[ANOS].fillna(0.0).to_numpy(float)

        def por_ano(k: str) -> pd.DataFrame:
            x = h[k]
            return (x if ANOS[0] in x.index else x.T).loc[ANOS].astype(float).fillna(0.0)

        ind = [c for c in por_ano("sec_qclin/CHI").columns if not c.startswith("IND_Extra")]
        go = {r: por_ano(f"macgo_ppp/{r}") for r in REGIOES}
        producao, consumo_ind = [], []
        for s in ind:
            nomes = [c for c in PRODUCAO.get(s, [s[4:]]) if c in go["CHI"]]
            producao.append([go[r][nomes].sum(axis=1).to_numpy() for r in REGIOES])
        for f in COMBUSTIVEIS:
            if f"/sec_q{f}in/CHI" in chaves:
                tab = [por_ano(f"sec_q{f}in/{r}")[ind].to_numpy().T for r in REGIOES]
                consumo_ind.append(np.stack(tab, 1))
            else:
                consumo_ind.append(np.zeros((len(ind), nr, ny)))
        fora = np.zeros((len(COMBUSTIVEIS), len(MODOS_FORA), nr, ny))
        for f in COMBUSTIVEIS:
            if f"/q{f}tr_mode/CHI" in chaves:
                for k, r in enumerate(REGIOES):
                    tab = por_ano(f"q{f}tr_mode/{r}")
                    for m, nome in enumerate(MODOS_FORA.values()):
                        fora[C[f], m, k] = tab[nome].to_numpy()
        return {
            "consumo": np.stack([[ler(f"q{f}{s}") for s in SETORES] for f in COMBUSTIVEIS]),
            "consumo_ind": np.stack(consumo_ind),
            "producao": np.array(producao),
            "servicos": np.array([go[r]["SERVICES"].to_numpy() for r in REGIOES]),
            "pib": ler("gdp_ppp"),
            "renda_pc": ler("disinc_ppp") / ler("pop"),
            "fora": fora,
            "preco": np.stack([[ler(f"p{f}{s}") for s in ("rs", "cm")] for f in PRECOS]),
            "geracao": np.stack([ler(f"sugn{f}/1") + ler(f"sugn{f}/2") for f in FONTES]),
            "carvao": np.stack(
                [ler(k) for k in ("concoal_mass", "supcl_mass", "coal_imports", "coal_exports")]
            ),
            "emissoes": np.stack([[ler(f"ec{f}{s}") for s in SETORES] for f in COMBUSTIVEIS]),
            "fator": np.stack(
                [[ler(f"ef{f}{s}") * ler(f"cb{f}{s}") for s in SETORES] for f in COMBUSTIVEIS]
            ),
            "ccs": np.stack([ler(f"ccs{f}pg") for f in COMBUSTIVEIS]),
            "setores_ind": np.array(ind),
        }


def importar(raiz: Path) -> Path:
    dados = {}
    for caso in CASOS:
        x = _ler_caso(raiz / f"build/weps/ieo2023/Inputs/Restart_final_{caso}.hdf5")
        if caso not in ("R", "HP", "LP"):  # só o que as respostas e os testes usam
            x = {k: v for k, v in x.items() if k not in ("fator", "ccs", "emissoes")}
        dados |= {
            f"{caso}_{k}": v if v.dtype.kind == "U" else v.astype("float32") for k, v in x.items()
        }
    with pd.HDFStore(raiz / "build/weps/ieo2023/Inputs/Restart_final_R.hdf5", "r") as h:
        for v in ("svngas", "svngpl", "qngrf", "qoprf", "qpcrf", "qnglgin", "qnglpin", "qngpptr"):
            dados[f"eua_{v}"] = h[v].loc["USA", ANOS].to_numpy(float)
        dados["eua_totnatgastcf"] = h["totnatgastcf"].loc["USA", ANOS].to_numpy(float)
        dados["eua_hhngprc"] = h["hhngprc"]["val"].loc[ANOS].to_numpy(float)
        dados["eua_svrefinerygain"] = h["svrefinerygain"].loc["USA", ANOS].to_numpy(float)
        for f in ("ds", "op", "lg", "rs", "ng"):
            dados[f"eua_q{f}in_excl_rf"] = h[f"q{f}in_excl_rf"].loc["USA", ANOS].to_numpy(float)
    alvo = raiz / ARQUIVO
    np.savez_compressed(alvo, **dados)
    return alvo


def carregar(raiz: Path) -> dict[str, np.ndarray]:
    with np.load(raiz / ARQUIVO) as z:
        return {k: z[k].astype(float) if z[k].dtype.kind == "f" else z[k] for k in z.files}
