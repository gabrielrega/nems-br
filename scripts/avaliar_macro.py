"""Teste retroativo do módulo macro (MAM-BR): PIB, setores e tendência das demandas.

Origem móvel de 2010 a 2024, até dez anos à frente, com os dados até 2025. Cada regra só usa o que
existia na partida, com duas exceções declaradas no relatório: a população em idade ativa
(previsível) e as séries, que são as de hoje, já revisadas.

Grava docs/estimacao/macro.md.

    python scripts/avaliar_macro.py
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from avaliar_edificios import _n  # noqa: E402
from avaliar_flex import dm  # noqa: E402
from calibrar_demandas import GRUPOS as GRUPOS_BEN  # noqa: E402
from calibrar_demandas import _ben_grupos  # noqa: E402

from nemsbr.demanda import edificios as ed  # noqa: E402
from nemsbr.demanda import segmentos as sg  # noqa: E402
from nemsbr.mam import crescimento as cr  # noqa: E402
from nemsbr.mam.demografia import ATIVA  # noqa: E402

FIM = 2025
PARTIDAS = range(2010, 2025)
MAX_H = 10
HORIZONTES = (1, 3, 5, 8, 10)
SETORES = ["agropecuaria", "servicos", "transformacao", "construcao", "extrativa", "impostos"]
REGRA = "produtividade desde 2000 × população de 15 a 64 anos"
Regra = Callable[[int, int], float]


def _ler(nome: str) -> pd.DataFrame:
    return pd.read_parquet(RAIZ / "dados/base" / nome)


def contas(medida: str) -> pd.DataFrame:
    c = _ler("macro/contas.parquet")
    return c[c.medida == medida].pivot(index="ano", columns="setor", values="valor").loc[:FIM]


def ln_pib() -> pd.Series:
    """ln do PIB desde 1962 (BCB), com as contas trimestrais do IBGE de 1996 em diante."""
    g = np.log(1 + _ler("macro/pib_longo.parquet").set_index("ano")["taxa"] / 100)
    v = np.log(contas("volume")["pib"]).diff().dropna()
    g.loc[v.index] = v
    return g.loc[:FIM].cumsum()


def ln_idade_ativa() -> pd.Series:
    """ln da população de 15 a 64 anos: revisão 2024 desde 2010; antes, a de 2018, encadeada."""
    p = _ler("macro/populacao_idade.parquet")
    p = p[p.idade.isin(ATIVA)].groupby(["revisao", "ano"])["pessoas"].sum()
    nova = np.log(p.loc[2024]).reindex(range(2010, 2027)).interpolate()
    velha = np.log(p.loc[2018])
    return pd.concat([velha.loc[cr.INICIO : 2009] + nova[2010] - velha[2010], nova])


def previsto_pde() -> dict[int, dict[int, float]]:
    """Crescimento acumulado (log) previsto por edição: {ano de partida: {horizonte: valor}}."""
    out: dict[int, dict[int, float]] = {}
    for _, e in _ler("macro/pde_pib.parquet").groupby("edicao"):
        b, x = int(e.inicio.min()) - 1, 0.0
        out[b] = {}
        for ini, fim, taxa in e[["inicio", "fim", "taxa"]].itertuples(index=False):
            for a in range(int(ini), int(fim) + 1):
                x += float(np.log(1 + taxa / 100))
                out[b][a - b] = x
    return out


def regras_pib(y: pd.Series, w: pd.Series) -> dict[str, Regra]:
    v = contas("volume")
    nom = contas("corrente")
    pib = v["pib"] / v["pib"][FIM]
    inv = v["investimento"] / v["investimento"][FIM] * nom["investimento"][FIM] / nom["pib"][FIM]
    caminhos: dict[tuple[int, int], np.ndarray] = {}

    def fp(b: int, h: int, janela: int) -> float:
        if (b, janela) not in caminhos:
            n = min(MAX_H, FIM - b)
            caminhos[b, janela] = cr.funcao_producao(pib, inv, w, b, n, janela)
        return float(caminhos[b, janela][h - 1])

    def media(n: int) -> Regra:
        return lambda b, h: h * float(y[b] - y[b - n]) / n

    return {
        "passeio aleatório (PIB parado)": lambda b, h: 0.0,
        "média do PIB, 10 anos": media(10),
        "média do PIB, 20 anos": media(20),
        "média do PIB, 30 anos": media(30),
        REGRA: lambda b, h: float(w[b + h] - w[b]) + h * cr.taxa_produtividade(y, w, cr.INICIO, b),
        "produtividade dos 10 anos anteriores × população": lambda b, h: (
            float(w[b + h] - w[b]) + h * cr.taxa_produtividade(y, w, max(cr.INICIO, b - 10), b)
        ),
        "função de produção, janela de 10 anos": lambda b, h: fp(b, h, 10),
        "função de produção, janela de 15 anos": lambda b, h: fp(b, h, 15),
    }


def erros(regra: Regra, y: pd.Series, partidas) -> pd.DataFrame:
    return pd.DataFrame(
        [
            (b, h, regra(b, h) - float(y[b + h] - y[b]))
            for b in partidas
            for h in range(1, min(MAX_H, FIM - b) + 1)
        ],
        columns=["b", "h", "e"],
    )


def medir(tab: dict[str, pd.DataFrame], ref: str) -> pd.DataFrame:
    linhas = {}
    for nome, e in tab.items():
        r = {"mae": 100 * e.e.abs().mean(), "vies": 100 * e.e.mean()}
        for h in HORIZONTES:
            x = e[e.h == h].e.to_numpy()
            r[f"r{h}"] = 100 * float(np.sqrt((x**2).mean()))
            r[f"p{h}"] = dm(x, tab[ref][tab[ref].h == h].e.to_numpy(), h) if nome != ref else np.nan
        linhas[nome] = r
    return pd.DataFrame(linhas).T


def _tabela_pib(t: pd.DataFrame) -> list[str]:
    cab = " | ".join(f"RMSE, {h} ano{'s' * (h > 1)}" for h in HORIZONTES)
    L = [f"| regra | erro médio | viés | {cab} |", "|---|---:|---:|" + "---:|" * len(HORIZONTES)]
    for nome, r in t.iterrows():
        c = [
            _n(r[f"r{h}"]) + ("" if np.isnan(r[f"p{h}"]) else f" ({_n(r[f'p{h}'], 2)})")
            for h in HORIZONTES
        ]
        L.append(f"| {nome} | {_n(r.mae)} | {_n(r.vies)} | {' | '.join(c)} |")
    return L


# --- setores e segmentos -------------------------------------------------------------------
REGRAS_RAZAO: dict[str, Callable[[float, int], float]] = {
    "proporcional ao PIB": lambda g, h: 0.0,
    "tendência inteira": lambda g, h: g * h,
    "metade da tendência": lambda g, h: 0.5 * g * h,
    "tendência amortecida (adotada)": lambda g, h: g * cr.soma_amortecida(h),
}


def erro_razoes(ln_r: pd.DataFrame) -> pd.DataFrame:
    out = {}
    for s in ln_r:
        r = ln_r[s].dropna()
        out[s] = {
            nome: 100
            * np.mean(
                [
                    abs(f(cr.taxa_relativa(r, b), h) - float(r[b + h] - r[b]))
                    for b in PARTIDAS
                    for h in range(1, min(MAX_H, FIM - b) + 1)
                ]
            )
            for nome, f in REGRAS_RAZAO.items()
        }
    t = pd.DataFrame(out).T
    t.loc["média"] = t.mean()
    return t


def ln_razoes() -> tuple[pd.DataFrame, pd.DataFrame]:
    v = np.log(contas("volume"))
    seg = np.log(sg.indices_historicos(_ler("industria/producao_segmentos.parquet"), FIM))
    return v[SETORES].sub(v["pib"], axis=0), seg.sub(v["pib"], axis=0).dropna(how="all")


# --- tendência das demandas ------------------------------------------------------------------
def _inclinacao(y: pd.Series, b: int, janela: int) -> float:
    z = y.loc[max(b - janela, 2000) : b].dropna()
    return float(np.polyfit(z.index, z.values, 1)[0]) if len(z) >= 5 else 0.0


REGRAS_TAU: dict[str, Callable[[pd.Series, int, int], float]] = {
    "sem tendência (adotada)": lambda y, b, h: 0.0,
    "tendência de 10 anos": lambda y, b, h: h * _inclinacao(y, b, 10),
    "tendência de 15 anos": lambda y, b, h: h * _inclinacao(y, b, 15),
    "metade da de 15 anos": lambda y, b, h: 0.5 * h * _inclinacao(y, b, 15),
    "de 15 anos, amortecida": lambda y, b, h: cr.soma_amortecida(h) * _inclinacao(y, b, 15),
}


def erro_demandas() -> pd.DataFrame:
    """Erro do consumo por setor com a atividade realizada, pesado pelo consumo (tep)."""
    from nemsbr.retro import historico as hi
    from nemsbr.tdm.estimacao import populacao_historica

    cal = yaml.safe_load((RAIZ / "dados/parametros/calibracao_demandas.yaml").read_text("utf-8"))
    ben = _ler("ben/ben_consolidado.parquet")
    d = _ben_grupos(ben)
    va = _ler("ibge/va_setorial.parquet").pivot(index="ano", columns="setor", values="valor")
    pop = populacao_historica(
        _ler("ibge/populacao_estimada.parquet"), _ler("pde2035/populacao.parquet")
    )
    pop = np.exp(np.log(pop.reindex(range(pop.index.min(), FIM + 1))).interpolate())
    dom = pop / hi.habitantes_por_domicilio(hi.carregar_compilado(RAIZ), list(range(2000, FIM + 1)))
    a = va.assign(pib_per_capita=va.pib / pop, populacao=pop, domicilios=dom)
    a = a.join(sg.indices_historicos(_ler("industria/producao_segmentos.parquet"), FIM))
    a["ind_outros"] = va.pib / va.pib[FIM]  # DEM-14
    a = a.join(ed.indices_historicos(RAIZ, dom, va["servicos"], FIM, FIM))

    def residuo(s: str, g: str, b: int) -> pd.Series:
        k = cal["setores"][s]["grupos"][g]
        ativ, base = k["atividade"], a
        if s == "industrial":  # pesos dos segmentos na partida
            cons = sg.consumo_por_indice(ben, b, GRUPOS_BEN["industrial_total"])[g]
            ativ, base = sg.pesos(cons), a[sg.INDICES] / a.loc[b, sg.INDICES]
        y = np.log(d[s][g].where(d[s][g] > 0))
        y = y - k["elasticidade"] * np.log(sg.atividade_do_grupo(ativ, base.__getitem__))
        if escala := k.get("escala", cal["setores"][s].get("escala")):
            y = y - np.log(a[escala])
        if e := k.get("estoque"):
            y = y - e["elasticidade"] * np.log(a[e["indice"]])
        return y.loc[2000:FIM]

    linhas = []
    for s, c in cal["setores"].items():
        if s == "setor_energetico":  # já sem tendência
            continue
        for g in c["grupos"]:
            for b in PARTIDAS:
                y = residuo(s, g, b)
                for h in range(1, min(MAX_H, FIM - b) + 1):
                    x = float(y[b + h] - y[b])
                    if np.isnan(x):
                        continue
                    q = float(d[s].at[b + h, g])
                    linhas += [
                        (s, nome, h, q, q * abs(np.exp(f(y, b, h) - x) - 1))
                        for nome, f in REGRAS_TAU.items()
                    ]
    r = pd.DataFrame(linhas, columns=["setor", "regra", "h", "q", "e"])

    def razao(x: pd.DataFrame, por: str) -> pd.DataFrame:
        s = x.groupby([por, "regra"])[["q", "e"]].sum()
        return (100 * s.e / s.q).unstack()

    t = razao(r, "setor")
    t.loc["total"] = razao(r.assign(t=0), "t").loc[0]
    t.loc["total, 10 anos à frente"] = razao(r[r.h == 10].assign(t=0), "t").loc[0]
    return t[list(REGRAS_TAU)]


def _tabela(t: pd.DataFrame, titulo: str) -> list[str]:
    L = [f"| {titulo} | {' | '.join(t.columns)} |", "|---|" + "---:|" * len(t.columns)]
    L += [f"| {i.replace('_', ' ')} | {' | '.join(_n(v) for v in r)} |" for i, r in t.iterrows()]
    return L


def main() -> int:
    y, w = ln_pib(), ln_idade_ativa()
    regras = regras_pib(y, w)
    pa = "passeio aleatório (PIB parado)"
    todas = medir({k: erros(f, y, PARTIDAS) for k, f in regras.items()}, pa)
    pde = previsto_pde()
    com_pde = regras | {"PDE da época": lambda b, h: pde[b][h]}
    # medida justa: partidas em que há edição, com todas as regras nos mesmos anos
    ed_pde = medir({k: erros(f, y, sorted(pde)) for k, f in com_pde.items()}, pa)
    set_, seg_ = ln_razoes()
    e_set, e_seg = erro_razoes(set_), erro_razoes(seg_)
    e_seg.index = [sg.ROTULOS.get(i, i).removeprefix("Indústria: ") for i in e_seg.index]
    e_dem = erro_demandas()
    taxas = {ini: 100 * cr.taxa_produtividade(y, w, ini, FIM) for ini in (2000, 2005, 2010, 2015)}
    r, p = ed_pde.loc[REGRA], ed_pde.loc["PDE da época"]
    L = [
        "# Crescimento, setores e tendência das demandas (gerado)",
        "",
        "Gerado por `scripts/avaliar_macro.py`. Teste de origem móvel: partidas de 2010 a 2024, "
        "até dez anos à frente, com os dados até 2025. Erros em %, aproximados pelo logaritmo. As "
        "séries são as de hoje, já revisadas, e a população em idade ativa é a realizada; numa "
        "previsão da época, os dois seriam um pouco piores.",
        "",
        "## 1. PIB",
        "",
        "RMSE por horizonte; entre parênteses, o p-valor do Diebold-Mariano contra o passeio "
        "aleatório (perda quadrática, Newey-West). As previsões se sobrepõem e são poucas: os "
        "p-valores dizem pouco.",
        "",
        *_tabela_pib(todas),
        "",
        "### Contra o PDE da época",
        "",
        f"As mesmas regras, só nas {len(pde)} partidas que têm edição do PDE.",
        "",
        *_tabela_pib(ed_pde),
        "",
        "Leitura:",
        "",
        f"- **Adotada: {REGRA}.** Erra {_n(r.mae)}%, contra {_n(p.mae)}% do PDE da época, e é a "
        "melhor entre as que crescem. O viés do PDE é de "
        f"{_n(p.vies)}%, quase todo o erro dele.",
        "- **A função de produção não ganha da tendência**, com as duas janelas, e foi descartada. "
        "Parâmetros: α = 0,4, depreciação de 5% ao ano e K/Y de 2,8 em 1996.",
        "- **O PIB parado erra menos do que todas.** É o retrato de 2010–2025, que tem duas "
        "recessões, e não uma projeção defensável para 2050. Mostra que até a tendência adotada "
        "pode ser otimista: o viés dela também é positivo.",
        "- A regra foi escolhida conhecendo os anos do teste.",
        "",
        "PIB por pessoa de 15 a 64 anos, % ao ano até 2025: "
        + "; ".join(f"desde {k}, {_n(v, 2)}" for k, v in taxas.items())
        + ". O cenário baixo usa a taxa desde 2010.",
        "",
        "## 2. Setores",
        "",
        "Erro médio da razão entre o volume do setor e o PIB. A tendência é a média desde o começo "
        "da série (1996 nas contas nacionais, 2002 na produção física), igual para todos.",
        "",
        *_tabela(e_set, "valor adicionado"),
        "",
        *_tabela(e_seg, "produção física"),
        "",
        "Nenhuma regra ganha nos dois quadros: a tendência inteira é um pouco melhor no valor "
        "adicionado e a pior na produção física. A metade e a amortecida (φ = 0,9) ficam perto da "
        "melhor em ambos. Fica a amortecida, porque a participação dos setores se estabiliza em "
        "vez de seguir caindo ou subindo até 2050.",
        "",
        "## 3. Tendência autônoma das demandas",
        "",
        "Erro do consumo com a atividade realizada, sem efeito de preço, pesado pelo consumo. As "
        "elasticidades são as da projeção, estimadas com a amostra inteira.",
        "",
        *_tabela(e_dem, "setor"),
        "",
        "Somar uma tendência estimada no passado piora o total. Por isso a fase 5 roda **sem "
        "tendência autônoma**: o consumo segue a atividade, os domicílios, os estoques e os "
        "preços. Em alguns grupos pequenos uma tendência ajudaria (derivados de petróleo na "
        "indústria, outras fontes nas casas); a regra é uma só para não escolher caso a caso "
        "depois de ver o resultado.",
        "",
    ]
    (RAIZ / "docs/estimacao/macro.md").write_text("\n".join(L), "utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
