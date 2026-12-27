"""Portão da W3: os módulos contra os casos de PIB alto (HM) e baixo (LM) do IEO2023.

Os módulos recebem a macro do caso e partem da referência. A eletricidade usa os dois casos na
estimação, então é conferida também nos de petróleo caro e barato (HP e LP), que não entraram nela.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from . import REGIOES
from .transportes import Condutores, Transportes
from .transportes_dados import carregar as carregar_transportes
from .transportes_dados import ler_condutores
from .w3 import PRIMEIRO_AEO, TWH, Crescimento, Eletricidade, Precos, carvao, dividir
from .w3_dados import ANO0, FONTES, C, S, carregar

FORA = [REGIOES.index("USA"), REGIOES.index("BRZ")]
FINAIS = ("rs", "cm", "in", "tr", "un")


def _resto(x: np.ndarray, eixo: int) -> np.ndarray:
    return np.delete(x, FORA, eixo)


def comparar(raiz: Path) -> pd.DataFrame:
    """Razão para a referência, no total das regiões fora os EUA e o Brasil: módulo e publicado."""
    d = carregar(raiz)
    par = yaml.safe_load((raiz / "build/weps/parametros_edificios.yaml").read_text("utf-8"))
    ptr, casos = carregar_transportes(raiz)
    base_tr = Transportes(ptr, casos["R"])
    q0 = d["R_consumo"]
    linhas = []

    def junta(caso: str, nome: str, modelo: np.ndarray, publicado: np.ndarray, ref: np.ndarray):
        for ano in (2030, 2040, 2050):
            t = ano - ANO0
            r = _resto(ref[..., t], -1).sum()
            linhas.append(
                {
                    "caso": caso,
                    "modulo": nome,
                    "ano": ano,
                    "calculado": _resto(modelo[..., t], -1).sum() / r,
                    "publicado": _resto(publicado[..., t], -1).sum() / r,
                }
            )

    tr0 = np.stack([base_tr.resolver(a).sum((1, 2)) for a in range(ANO0 + 1, 2051)], 1)
    for caso in ("HM", "LM"):
        q1 = d[f"{caso}_consumo"]
        ativ = {
            k: dividir(d[f"{caso}_{k}"], d[f"R_{k}"], 1.0)
            for k in ("renda_pc", "servicos", "pib", "producao")
        }
        c = Crescimento(d, par["setores"], ativ)
        ed = [S["rs"], S["cm"]]
        junta(
            caso,
            "edifícios",
            (q0[:, ed] * c.edificios).sum((0, 1)),
            q1[:, ed].sum((0, 1)),
            q0[:, ed].sum((0, 1)),
        )
        # a volta dos preços, com a resposta tirada do outro caso, para o teste ser de fora
        precos = Precos(d, par["setores"], ("LM",) if caso == "HM" else ("HM",))
        com = q0[:, ed] * c.edificios
        for t in range(PRIMEIRO_AEO + 1 - ANO0, com.shape[-1]):
            q = q0[..., t].copy()
            q[:, ed] = com[..., t]
            fim = [S[s] for s in ("in", "tr", "un")]
            q[C["el"], fim] = q1[C["el"], fim, :, t]
            com[C["el"], ..., t] *= precos.fator_da_eletricidade(q[C["el"]], q0[C["el"], ..., t])
            mundo = np.log(precos.demanda(q1[..., t], "cl") / precos.demanda(q0[..., t], "cl"))
            com[C["cl"], ..., t] *= precos.fator("cl", mundo)
        junta(
            caso,
            "edifícios, com a volta dos preços",
            com.sum((0, 1)),
            q1[:, ed].sum((0, 1)),
            q0[:, ed].sum((0, 1)),
        )
        i = S["in"]
        junta(caso, "indústria", (q0[:, i] * c.industria).sum(0), q1[:, i].sum(0), q0[:, i].sum(0))
        cond: Condutores = ler_condutores(
            raiz / f"build/weps/ieo2023/Inputs/Restart_final_{caso}.hdf5", caso
        )
        m = Transportes(ptr, cond)
        tr1 = np.stack([m.resolver(a).sum((1, 2)) for a in range(ANO0 + 1, 2051)], 1)
        zero = np.zeros((len(REGIOES), 1))
        j = S["tr"]
        fora0, fora1 = d["R_fora"].sum((0, 1)), d[f"{caso}_fora"].sum((0, 1))
        terra0 = q0[:, j].sum(0) - fora0
        terra1 = q1[:, j].sum(0) - fora1
        junta(caso, "transportes", terra0 + np.hstack([zero, tr1 - tr0]), terra1, terra0)
    el = Eletricidade(d)
    demanda = {
        k: d[f"{k}_consumo"][C["el"], [S[s] for s in FINAIS]].sum(0) / TWH
        for k in ("R", "HP", "LP", "HM", "LM")
    }
    for caso in ("HM", "LM", "HP", "LP"):
        delta = demanda[caso] - demanda["R"]
        ger = np.stack(
            [
                el.resolver(
                    t, delta[:, t], d["R_geracao"][..., t], d["R_consumo"][:, S["pg"], :, t]
                )[0]
                for t in range(delta.shape[1])
            ],
            -1,
        )
        for nome, fontes in (("carvão", ["cl"]), ("gás", ["ng"]), ("eólica e solar", ["wn", "sl"])):
            k = [FONTES.index(f) for f in fontes]
            junta(
                caso,
                f"geração a {nome}" if "e" != nome[0] else f"geração {nome}",
                ger[k].sum(0),
                d[f"{caso}_geracao"][k].sum(0),
                d["R_geracao"][k].sum(0),
            )
        x = d[f"{caso}_carvao"]
        prod = np.stack(
            [carvao(x[0, :, t], d["R_carvao"][..., t])[1] for t in range(x.shape[-1])], -1
        )
        ex = [REGIOES.index(r) for r in ("ANZ", "OAS", "RUS", "AFR", "CSA")]
        mask = np.zeros(len(REGIOES))
        mask[ex] = 1
        junta(
            caso,
            "carvão dos exportadores",
            prod * mask[:, None],
            x[1] * mask[:, None],
            d["R_carvao"][1] * mask[:, None],
        )
    return pd.DataFrame(linhas)
