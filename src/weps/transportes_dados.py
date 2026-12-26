"""Parâmetros e condutores do módulo de transportes, lidos do pacote do WEPS (IEO2023).

A planilha de parâmetros da EIA (TranBase.xml) tem 35 MB e demora a abrir. O
`scripts/weps_importar.py` guarda em `build/weps/transportes.npz` só os intervalos usados e as
séries de macro e preço dos três casos, e a rodada lê esse arquivo.
"""

from __future__ import annotations

import re
from pathlib import Path
from xml.etree.ElementTree import iterparse

import numpy as np
import pandas as pd

from . import REGIOES
from .transportes import GRUPOS_CARGA, PRECOS, Condutores

ARQUIVO = "build/weps/transportes.npz"
CASOS = ("R", "HP", "LP")
FOLHA = "{urn:schemas-microsoft-com:office:spreadsheet}"
PARAMETROS = """
stock sales mileage fuelecon fuelecon_new rt st lt tt cdf bcoef tcoef bf bm bl tf tm tl coef_combo
surv_ann25 lf_pass pkt_hist_rail pkt_coefs qusedimports used_imports intercept_imp beta_imp vktratio
numstats sta_rat switch_rat max_rat_l max_rat_m max_rat_h slp_rat_l slp_rat_m slp_rat_h lvl_rat_l
lvl_rat_m lvl_rat_h prisub6 comsub6 trig1 trig2 ldv_constant atv_coef atv_coef_bev eff_standard
qallocate share_rl_p eff_passrailds eff_passrailel phevsplit darg_2 darg_3 darg_4 theta_1 theta_2
vehcost mpgbase mpgbase_2 mpgmax ccoef ccoef_2 adder_ev adder_phev coef_veh coef_ful coef_mma
coef_fa1 coef_fa2 limit limit2 limit3 tol pctchg vehadj ldv_date discrte pbackyrs vktexp vktcon
covid_ldv covid_transit eff_23whl eff_bus polp pyearp initmaxp lamdap fiftyptp minpp pmultp
qt_tonmiles qr_tonmiles qdm_tonmiles mshare_t mshare_r mshare_dm qshare_t_l qshare_t_m qshare_t_h
qshare_tl_f qshare_tm_f qshare_th_f qshare_r_f qshare_dm_f loadfactor_lt loadfactor_mt loadfactor_ht
mpg_l_d mpg_l_mg mpg_l_lpg mpg_l_cng mpg_m_d mpg_m_mg mpg_m_lpg mpg_m_cng mpg_h_d mpg_h_mg mpg_h_lpg
mpg_h_cng coef_a coef_b coef_r_a coef_r_b coef_dm_a coef_dm_b coef_th_a coef_th_b coef_tm_a
coef_tm_b coef_tl_a coef_tl_b fpelasa_l fpelasa_m fpelasa_h fpelasb_l fpelasb_m fpelasb_h eff_r
eff_dm
""".replace("coef_combo", "coef_comb coef_comt").split()


def ler_planilha(caminho: Path) -> dict[str, np.ndarray]:
    """Intervalos nomeados de uma planilha do Excel salva em XML."""
    nomes: dict[str, str] = {}
    folhas: dict[str, dict] = {}
    linha, atual = 0, {}
    for evento, el in iterparse(caminho, events=("start", "end")):
        if evento == "start":
            if el.tag == FOLHA + "Worksheet":
                linha, atual = 0, folhas.setdefault(el.get(FOLHA + "Name"), {})
            elif el.tag == FOLHA + "NamedRange":
                nomes[el.get(FOLHA + "Name").lower()] = el.get(FOLHA + "RefersTo")
        elif el.tag == FOLHA + "Row":
            linha = int(el.get(FOLHA + "Index") or linha + 1)
            coluna = 0
            for c in el.findall(FOLHA + "Cell"):
                coluna = int(c.get(FOLHA + "Index") or coluna + 1)
                d = c.find(FOLHA + "Data")
                if d is not None and d.text is not None:
                    atual[linha, coluna] = d.text
                coluna += int(c.get(FOLHA + "MergeAcross") or 0)
            linha += int(el.get(FOLHA + "Span") or 0)
            el.clear()

    def numero(x) -> float:
        try:
            return float(x)
        except (TypeError, ValueError):
            return 0.0

    out = {}
    for n in PARAMETROS:
        m = re.match(r"='?([^'!]+)'?!R(\d+)C(\d+)(?::R(\d+)C(\d+))?", nomes[n])
        f, (l0, c0) = folhas[m[1]], (int(m[2]), int(m[3]))
        l1, c1 = int(m[4] or l0), int(m[5] or c0)
        out[n] = np.array(
            [[numero(f.get((i, j))) for j in range(c0, c1 + 1)] for i in range(l0, l1 + 1)]
        )
    return out


def ler_condutores(restart: Path, caso: str) -> Condutores:
    anos = list(range(Condutores.ANO0, 2051))
    with pd.HDFStore(restart, "r") as h:

        def ler(k: str) -> np.ndarray:
            return h[k].reindex(index=REGIOES)[anos].to_numpy(float)

        deflator = ler("macgdpd")
        para_2012 = deflator[:, [2012 - Condutores.ANO0]] / deflator[:, [2015 - Condutores.ANO0]]
        precos = []
        for f in PRECOS:
            n = "cng" if f == "ng" else f
            p, a = ler(f"p{n}tr"), ler(f"a{n}tr")
            # no original, em gás e GLP o deflator só pega o adicional
            precos.append(p + a * para_2012 if f in ("ng", "lg") else (p + a) * para_2012)
        go = np.stack([h[f"macgo_ppp/{r}"].loc[anos].to_numpy(float) for r in REGIOES], 1)
        colunas = list(h[f"macgo_ppp/{REGIOES[0]}"].columns)
        producao = [go[..., [colunas.index(s) for s in g]].sum(-1).T for g in GRUPOS_CARGA]
        return Condutores(
            pib=ler("gdp_ppp"),
            pop=ler("pop"),
            renda=ler("disinc_ppp"),
            emprego=ler("employment"),
            producao=np.stack(producao),
            precos=np.stack(precos),
            brent=h["wptpprc"]["val"].loc[anos].to_numpy(float),
            preco_alto=np.full(len(anos), float(caso == "HP")),
        )


def importar(raiz: Path) -> Path:
    pasta = raiz / "build/weps/ieo2023/Inputs"
    dados = {f"p_{k}": v for k, v in ler_planilha(pasta / "TranBase.xml").items()}
    for caso in CASOS:
        c = ler_condutores(pasta / f"Restart_final_{caso}.hdf5", caso)
        dados |= {f"{caso}_{k}": v for k, v in c.__dict__.items()}
    alvo = raiz / ARQUIVO
    np.savez_compressed(alvo, **dados)
    return alvo


def carregar(raiz: Path) -> tuple[dict[str, np.ndarray], dict[str, Condutores]]:
    with np.load(raiz / ARQUIVO) as z:
        tudo = {k: z[k] for k in z.files}
    par = {k[2:]: v for k, v in tudo.items() if k.startswith("p_")}
    campos = list(Condutores.__annotations__)
    return par, {c: Condutores(**{k: tudo[f"{c}_{k}"] for k in campos}) for c in CASOS}
