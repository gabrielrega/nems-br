"""Escolha da equação dos flex por origem móvel (fase 5), contra passeio aleatório e AR(1).

De cada ano de partida b, projeta a parcela do etanol hidratado na energia Otto do Brasil até
2025, com os preços e as parcelas da frota realizados e as constantes regionais calibradas em b,
e compara com as vendas da ANP. Versões, cada uma com uma mudança a mais:

1. estoque: fração flex pelo estoque de veículos, carros só a etanol dentro da conta dos flex;
2. uso: fração flex pesada pela quilometragem por idade (FRT-4);
3. uso e carros a etanol à parte;
4. a anterior com inércia (logit do ano anterior): a adotada.

Grava docs/estimacao/escolha_flex.md.

    python scripts/avaliar_flex.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from nemsbr.tdm import estimacao as est  # noqa: E402
from nemsbr.tdm.frota import estoque, otto_efetiva  # noqa: E402

FIM = 2025
PARTIDAS = range(2009, FIM)
RECURSIVAS = range(2013, FIM)
HORIZONTES = (1, 3, 5)


def _ler(nome: str) -> pd.DataFrame:
    return pd.read_parquet(RAIZ / "dados/base" / nome)


def _logit(s):
    return np.log(s / (1 - s))


def dados() -> dict:
    """Painéis por UF e por macrorregião e as parcelas da frota, pelo uso e pelo estoque."""
    uf = yaml.safe_load((RAIZ / "config/dimensoes_uf.yaml").read_text("utf-8"))["mapeamento_uf"]
    fr = yaml.safe_load((RAIZ / "dados/parametros/calibracao_fase2.yaml").read_text("utf-8"))[
        "frota"
    ]
    curvas = {c: tuple(v) for c, v in fr["sucateamento"].items()}
    emplac, w = _ler("anfavea/emplacamentos_leves.parquet"), fr["peso_eletrificado"]
    vendas = _ler("anp/vendas_uf_mensal.parquet")
    vendas = vendas.assign(regiao=vendas.uf.map({k: v["ibge"] for k, v in uf.items()}))
    precos, ipca = _ler("anp/precos_uf_mensal.parquet"), _ler("ibge/ipca_mensal.parquet")
    uso = est.parcelas_historicas(emplac, curvas, w, range(2001, FIM + 1))
    n = {a: estoque(emplac, a, curvas) for a in range(2001, FIM + 1)}
    est_ = pd.DataFrame({"flex": {a: x["flex"] / otto_efetiva(x, w) for a, x in n.items()}})
    paineis, ded = {}, {}
    for g in ("uf", "regiao"):
        p = est.base_flex(vendas, precos, ipca, uso, (2008, FIM), g)
        paineis[g] = p.rename(columns={g: "g"})[["g", "ano", "h", "x", "peso"]]
        ded[g] = est.intensidade_etanol_dedicado(vendas, uso, g)
    return {"paineis": paineis, "ded": ded, "uso": uso, "estoque": est_}


class Versao:
    """Uma especificação da participação do etanol nos flex: como tira `s` da parcela `h`."""

    def __init__(self, d: dict, fracao: str, dedicado: bool, inercia: bool):
        self.f = d[fracao]["flex"]
        self.e = d["uso"]["etanol"] * float(dedicado)
        self.inercia = inercia
        self.paineis = {}
        for g, p in d["paineis"].items():
            p = p.sort_values(["g", "ano"]).copy()
            p["f"], p["e"] = p.ano.map(self.f), p.ano.map(self.e) * p.g.map(d["ded"][g])
            p["l"] = _logit(est.participacao_flex(p.h, p.f, p.e).clip(3e-3, 0.997))
            p["l_ant"] = p.groupby("g")["l"].shift()
            self.paineis[g] = p

    def nacional(self) -> pd.Series:
        """Participação implícita do etanol nos flex, Brasil (sem corte em 1)."""
        p = self.paineis["regiao"]
        t = p.assign(n=(p.h - p.e) * p.peso, d=p.f * p.peso).groupby("ano")[["n", "d"]].sum()
        return t.n / t.d

    def estimar(self, ini: int = 2010, fim: int = FIM) -> tuple[float, float]:
        import statsmodels.formula.api as smf

        q = self.paineis["uf"]
        q = q[q.ano.between(ini, fim)].dropna()
        f = "l ~ x + l_ant + C(g)" if self.inercia else "l ~ x + C(g)"
        c = smf.wls(f, data=q, weights=q.peso).fit().params
        return float(c["x"]), float(c["l_ant"]) if self.inercia else 0.0

    def prever(self, b: int, gama: float, inercia: float) -> pd.Series:
        """Log da parcela nacional do hidratado, de b + 1 a 2025."""
        t = {k: self.paineis["regiao"].pivot(index="ano", columns="g", values=k) for k in "xlfe"}
        w = self.paineis["regiao"].pivot(index="ano", columns="g", values="peso")
        y = t["l"].loc[b]
        const = y - inercia * t["l"].loc[b - 1] - gama * t["x"].loc[b]
        out = {}
        for a in range(b + 1, FIM + 1):
            y = const + gama * t["x"].loc[a] + inercia * y
            h = t["e"].loc[a] + t["f"].loc[a] / (1 + np.exp(-y))
            out[a] = math.log(float((h * w.loc[a]).sum() / w.loc[a].sum()))
        return pd.Series(out)


VERSOES = {
    "estoque (antes)": ("estoque", False, False),
    "uso": ("uso", False, False),
    "uso, carros a etanol à parte": ("uso", True, False),
    "uso, carros a etanol à parte, inércia (adotada)": ("uso", True, True),
}


def _ar1(y: pd.Series, b: int) -> pd.Series:
    z = y.loc[:b]
    if len(z) < 4:  # série começa em 2008: antes disso, passeio aleatório
        return pd.Series(y[b], index=range(b + 1, FIM + 1))
    k, c = np.polyfit(z.to_numpy()[:-1], z.to_numpy()[1:], 1)
    out, v = {}, y[b]
    for a in range(b + 1, FIM + 1):
        v = c + k * v
        out[a] = v
    return pd.Series(out)


def dm(e: np.ndarray, ref: np.ndarray, h: int) -> float:
    """p-valor bilateral (t) do Diebold-Mariano, perda quadrática, Newey-West com h − 1
    defasagens."""
    from scipy.stats import t

    d = e**2 - ref**2
    if np.allclose(d, 0):
        return float("nan")
    n, c = len(d), d - d.mean()
    v = c @ c + 2 * sum((1 - j / h) * (c[j:] @ c[:-j]) for j in range(1, h))
    return float(2 * t.sf(abs(d.mean()) / math.sqrt(v / n / n), n - 1))


def avaliar() -> tuple[pd.DataFrame, pd.DataFrame]:
    d = dados()
    p = d["paineis"]["regiao"]
    y = p.assign(n=p.h * p.peso).groupby("ano")[["n", "peso"]].sum()
    y = np.log(y.n / y.peso)
    versoes = {k: Versao(d, *v) for k, v in VERSOES.items()}
    prev = {
        "passeio aleatório": {b: pd.Series(y[b], index=range(b + 1, FIM + 1)) for b in PARTIDAS},
        "AR(1)": {b: _ar1(y, b) for b in PARTIDAS},
    }
    rec = {k: {b: prev[k][b] for b in RECURSIVAS} for k in prev}
    for k, v in versoes.items():
        c = v.estimar()
        prev[k] = {b: v.prever(b, *c) for b in PARTIDAS}
        rec[k] = {b: v.prever(b, *v.estimar(2009, b)) for b in RECURSIVAS}

    def linhas(P: dict, conjunto: str) -> list[dict]:
        out = []
        for k, q in P.items():
            r = {"conjunto": conjunto, "versao": k}
            r["mape"] = float(
                np.mean([np.abs(np.exp(s - y.loc[s.index]) - 1).mean() for s in q.values()])
            )
            if 2010 in q:
                r["base_2010"] = float(np.abs(np.exp(q[2010] - y.loc[2011:]) - 1).mean())
            for h in HORIZONTES:
                bs = [b for b in q if b + h <= FIM]
                e = np.array([q[b][b + h] - y[b + h] for b in bs])
                ref = np.array([y[b] - y[b + h] for b in bs])
                r[f"rmse_{h}"] = float(np.sqrt((e**2).mean() / (ref**2).mean()))
                r[f"p_{h}"] = dm(e, ref, h)
            out.append(r)
        return out

    tab = pd.DataFrame(linhas(prev, "amostra toda") + linhas(rec, "recursivo"))
    return tab, pd.DataFrame({k: v.nacional() for k, v in versoes.items()})


def _n(x: float, casas: int = 2) -> str:
    return "–" if x != x else f"{x:.{casas}f}".replace(".", ",")


def main() -> int:
    tab, s = avaliar()
    cab = " | ".join(f"RMSE relativo, {h} ano{'s' * (h > 1)} (p)" for h in HORIZONTES)

    def tabela(conjunto: str) -> str:
        q = tab[tab.conjunto == conjunto]
        com10 = conjunto == "amostra toda"
        out = [f"| versão | erro médio (%) |{' partida em 2010 (%) |' * com10} {cab} |"]
        out.append("|---|---:|" + "---:|" * (com10 + len(HORIZONTES)))
        for _, r in q.iterrows():
            v = " | ".join(f"{_n(r[f'rmse_{h}'])} ({_n(r[f'p_{h}'])})" for h in HORIZONTES)
            b10 = f" {_n(100 * r.base_2010, 1)} |" if com10 else ""
            out.append(f"| {r.versao} | {_n(100 * r.mape, 1)} |{b10} {v} |")
        return "\n".join(out)

    anos = [2008, 2009, 2010, 2011, 2012, 2015, 2019, 2022, 2024, 2025]
    impl = ["| versão | " + " | ".join(map(str, anos)) + " |", "|---|" + "---:|" * len(anos)]
    for k in list(VERSOES)[:3]:
        impl.append(f"| {k} | " + " | ".join(_n(s.loc[a, k]) for a in anos) + " |")
    txt = f"""# Escolha da equação dos flex (gerado)

Gerado por `scripts/avaliar_flex.py`. Cada versão projeta a parcela do etanol hidratado na energia
Otto do Brasil a partir de cada ano de partida, com preços e frota realizados e constantes
regionais calibradas no ano de partida. RMSE relativo ao passeio aleatório; p-valor do
Diebold-Mariano (perda quadrática, Newey-West) contra ele.

## Participação implícita do etanol no consumo dos flex

{chr(10).join(impl)}

Um valor acima de 1 é impossível: os flex não consomem mais etanol do que combustível.

## Coeficientes da amostra toda (2010–2025), partidas de {PARTIDAS[0]} a {PARTIDAS[-1]}

{tabela("amostra toda")}

## Coeficientes só com os anos até a partida, partidas de {RECURSIVAS[0]} a {RECURSIVAS[-1]}

{tabela("recursivo")}

Na segunda tabela nada do futuro entra na estimação; na primeira, os coeficientes conhecem os anos
que preveem.
"""
    (RAIZ / "docs/estimacao/escolha_flex.md").write_text(txt, encoding="utf-8")
    print(txt)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
