"""Modos de operação das refinarias (REF-12 e REF-13): o que muda o perfil de produção.

Origem móvel, com a carga de cada refinaria, a demanda, o comércio e os preços realizados: compara
os rendimentos fixos com modos escolhidos pelo problema linear, dentro da faixa que cada refinaria
já praticou, e com o QAV que segue a própria demanda. Grava
dados/parametros/calibracao_qav_refino.yaml e docs/estimacao/modos_refino.md. Leva 2 minutos.

    python scripts/avaliar_modos_refino.py
"""

from __future__ import annotations

import sys
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from avaliar_edificios import _n  # noqa: E402
from avaliar_flex import dm  # noqa: E402

from nemsbr.lfmm import calibracao as cr  # noqa: E402
from nemsbr.lfmm.refino import QAV, resolver_refino, trocar_qav  # noqa: E402
from nemsbr.retro import oferta as of  # noqa: E402
from nemsbr.tdm.constantes import BBL_POR_M3  # noqa: E402

INICIO, FIM = 2000, 2025
ANOS = list(range(INICIO, FIM + 1))
BASES = (2010, 2012, 2015, 2025)
PARTIDAS = range(2010, FIM)
HORIZONTE = 10
HORIZONTES = (1, 3, 5, 8)
JANELA = 10  # anos da faixa praticada por refinaria
PRECO_MAXIMO = 300.0  # US$/b: acima disso o volume é pequeno demais para dar preço
SOMA_MINIMA = 0.8  # rendimentos que somam menos: ano de partida ou produção sem registro
DIESEL, OLEO, GASOLINA, NAFTA = "oleo_diesel", "oleo_combustivel", "gasolina_a", "nafta"
PRODUTOS = {QAV: "QAV", DIESEL: "diesel A", OLEO: "óleo combustível", NAFTA: "nafta"}
FIXO, REGRA = "rendimentos fixos", "QAV segue a demanda (adotada)"
PRECO = {
    "preço: QAV e diesel": [(QAV, DIESEL)],
    "preço: óleo combustível e diesel": [(OLEO, DIESEL)],
    "preço: gasolina e diesel": [(GASOLINA, DIESEL)],
}
AVISO = "# Gerado por scripts/avaliar_modos_refino.py. Não edite à mão.\n"
D = of.ler_dados(RAIZ)
REFS = of.refinarias_modelo(RAIZ)
DEMANDA = of.consumo_aparente(D, ANOS)
PRECOS = D.comercio.pivot_table(
    index="ano", columns=["produto_id", "operacao"], values="usd_por_bbl"
)


@cache
def _ano(a: int) -> tuple[pd.Series, pd.DataFrame]:
    return cr.cargas(D, a)["carga"], cr.producoes(D, a)


def carga(a: int) -> dict[str, float]:
    z = _ano(a)[0]
    return {k: float(z[k]) for k in REFS if z.get(k, 0.0) > 0}


def rendimentos(a: int, k: str) -> pd.Series | None:
    if k not in carga(a) or k not in _ano(a)[1].index:
        return None
    y = (_ano(a)[1].loc[k] / carga(a)[k]).reindex(cr.PRODUTOS).fillna(0.0)
    return y if y.sum() > SOMA_MINIMA else None


def base_da_refinaria(b: int, a: int, k: str) -> tuple[int, pd.Series]:
    """Rendimentos na partida ou, em refinaria nova, no primeiro ano completo dela."""
    for i in range(b, a + 1):
        if (y := rendimentos(i, k)) is not None:
            return i, y
    return a, (_ano(a)[1].loc[k] / carga(a)[k]).reindex(cr.PRODUTOS).fillna(0.0)


def preco(a: int, p: str, operacao: str) -> float:
    outra = "exportacao" if operacao == "importacao" else "importacao"
    for op in (operacao, outra):
        v = PRECOS.loc[a].get((p, op), np.nan)
        if v < PRECO_MAXIMO:
            return float(v) * BBL_POR_M3
    return 0.9 * float(PRECOS.loc[a]["petroleo", "importacao"]) * BBL_POR_M3


def modos(b: int, k: str, y: pd.Series, pares: list) -> list[tuple]:
    """Quanto a refinaria pode passar de um derivado para outro sem sair do que já fez."""
    v = [rendimentos(a, k) for a in range(max(INICIO, b - JANELA + 1), b + 1)]
    out = []
    for p, q in pares:
        x = [i[p] for i in v if i is not None and i.sum() < cr.LIMITE_RENDIMENTO_FORMULADORA]
        if x:
            out += [(p, q, y[p] - min(x), None), (q, p, max(x) - y[p], None)]
    return [t for t in out if t[2] > 0]


def parcela(a: int, p: str) -> float:
    z = carga(a)
    return sum(float(_ano(a)[1].loc[k].get(p, 0.0)) for k in z) / sum(z.values())


def qav_2026() -> float:
    p, z = (t[(t.ano == FIM + 1) & t.refinaria.isin(REFS)] for t in (D.producao, D.processamento))
    return float(p[p.produto == QAV].m3.sum() / z.m3.sum())


def serie_qav() -> pd.DataFrame:
    x = {a: DEMANDA.loc[a, QAV] / sum(carga(a).values()) for a in ANOS}
    return pd.DataFrame({"s": {a: parcela(a, QAV) for a in ANOS}, "x": x})


def erro_com_vendas() -> float:
    """Erro médio do QAV (pontos da carga) com o consumo final do BEN, que vem das vendas, no lugar
    do consumo aparente, que contém a produção."""
    b = D.ben[(D.ben.fonte == "QUEROSENE") & (D.ben.conta == "CONSUMO FINAL")]
    x = b.set_index("ano").valor / cr.TEP_M3[QAV]
    x = {a: x[a] / sum(carga(a).values()) for a in ANOS}
    e = []
    for b in PARTIDAS:
        for a in range(b + 1, min(b + HORIZONTE, FIM) + 1):
            z = carga(a)
            fixo = sum(v * base_da_refinaria(b, a, k)[1][QAV] for k, v in z.items())
            e.append(abs(fixo / sum(z.values()) + x[a] - x[b] - parcela(a, QAV)))
    return 100 * float(np.mean(e))


def parcela_diesel(ate: int) -> float:
    """De onde sai o QAV: variações trimestrais do diesel contra as do QAV, por refinaria."""
    dfs = []
    for t, chave in ((D.producao, "produto"), (D.processamento, None)):
        t = t[t.refinaria.isin(REFS) & t.ano.between(INICIO, ate)]
        t = t.assign(q=t.ano * 4 + (t.mes - 1) // 3)
        g = t.groupby(["refinaria", "q", *([chave] if chave else [])]).m3.sum()
        dfs.append(g.unstack() if chave else g)
    y, z = dfs
    y = y.div(z[z > 0.4 * z.groupby("refinaria").transform("median")], axis=0).dropna(how="all")
    d = y.fillna(0.0).groupby("refinaria").diff().dropna()
    d = d[(d.abs() < 0.15).all(axis=1) & (d[QAV] != 0)]
    return float(-(d[QAV] * d[DIESEL]).sum() / (d[QAV] ** 2).sum())


def calibrar(b: int) -> dict[str, float]:
    return {"parcela_diesel": round(min(max(parcela_diesel(b), 0.0), 1.0), 4)}


def simular(b: int, a: int, versao: str, cal: dict, x0: float) -> dict[str, float]:
    """Erro da produção de cada derivado no ano `a`, em pontos percentuais da carga."""
    refs = {}
    for k, z in carga(a).items():
        i, y = base_da_refinaria(b, a, k)
        refs[k] = {
            "limite": z,
            "phi": 1.0,
            "rend": y.to_dict(),
            "modos": modos(i, k, y, PRECO.get(versao, [])),
            "sempre_opera": True,
        }
    if versao == REGRA:
        refs = trocar_qav(refs, DEMANDA.loc[a, QAV], {**cal, "x0": x0})
    r = resolver_refino(
        refs,
        cr.PRODUTOS_REFINO,
        DEMANDA.loc[a].to_dict(),
        cr.outros_produtores(D, a)[0],
        {},
        {p: preco(a, p, "importacao") for p in cr.PRODUTOS_REFINO},
        {p: preco(a, p, "exportacao") for p in cr.PRODUTOS_REFINO},
        1.0,
        1.0,
        1.0,
        1e9,
    )
    total = sum(carga(a).values())
    return {p: 100 * (r["producao"][p] / total - parcela(a, p)) for p in PRODUTOS}


def main() -> int:
    t = serie_qav()
    bases = {b: calibrar(b) for b in BASES}
    (RAIZ / "dados/parametros/calibracao_qav_refino.yaml").write_text(
        AVISO + yaml.safe_dump(bases, sort_keys=False), "utf-8"
    )
    linhas = []
    for b in PARTIDAS:
        cal = calibrar(b)
        for a in range(b + 1, min(b + HORIZONTE, FIM) + 1):
            for v in (FIXO, REGRA, *PRECO):
                linhas.append({"v": v, "b": b, "a": a, "h": a - b, **simular(b, a, v, cal, t.x[b])})
    e = pd.DataFrame(linhas).set_index("v")
    p = list(PRODUTOS)
    m = e[p].abs().groupby("v").mean()
    calmo = e[~e.a.isin([2020, 2021])][p].abs().groupby("v").mean()
    dif = np.diff(t.x), np.diff(t.s)

    def linha(v: str, x: pd.DataFrame) -> str:
        return f"| {v} | " + " | ".join(_n(x.loc[v, i], 2) for i in p) + " |"

    cab = ["| | " + " | ".join(PRODUTOS.values()) + " |", "|---|" + "---:|" * len(p)]
    L = [
        "# Modos de operação das refinarias (gerado)",
        "",
        "Gerado por `scripts/avaliar_modos_refino.py`. Equações REF-12 e REF-13 em "
        "`docs/rastreabilidade/lfmm.md`.",
        "",
        "## O perfil quase não muda",
        "",
        "Produção sobre a carga das refinarias do modelo, %:",
        "",
        "| | " + " | ".join(str(a) for a in (2005, 2010, 2015, 2019, 2020, 2022, 2025)) + " |",
        "|---|" + "---:|" * 7,
        *(
            f"| {nome} | "
            + " | ".join(
                _n(100 * parcela(a, i), 1) for a in (2005, 2010, 2015, 2019, 2020, 2022, 2025)
            )
            + " |"
            for i, nome in PRODUTOS.items()
        ),
        "",
        "O diesel fica entre "
        f"{_n(100 * min(parcela(a, DIESEL) for a in range(2009, FIM + 1)), 0)}% e "
        f"{_n(100 * max(parcela(a, DIESEL) for a in range(2009, FIM + 1)), 0)}% da carga desde "
        "2009, com o preço dele sobre o do óleo combustível variando muito.",
        "",
        "## Origem móvel, partidas de 2010 a 2024",
        "",
        "Erro médio da produção, em pontos percentuais da carga, até dez anos à frente. Carga, "
        "demanda, comércio e preços são os realizados. Nas versões de preço, cada refinaria pode "
        f"ir de um extremo a outro do que fez nos {JANELA} anos até a partida, e o problema linear "
        "escolhe.",
        "",
        *cab,
        *(linha(v, m) for v in (FIXO, REGRA, *PRECO)),
        "",
        "Sem 2020 e 2021:",
        "",
        *cab,
        *(linha(v, calmo) for v in (FIXO, REGRA)),
        "",
        "Erro do QAV pela regra, relativo ao dos rendimentos fixos:",
        "",
        "| anos à frente | RMSE relativo | p (Diebold-Mariano) |",
        "|---:|---:|---:|",
    ]
    for h in HORIZONTES:
        f, g = (e.loc[v][e.loc[v].h == h].sort_values("b")[QAV].to_numpy() for v in (REGRA, FIXO))
        s = dm(f, g, h)
        s = s[1] if isinstance(s, tuple) else s
        L.append(f"| {h} | {_n(np.sqrt((f**2).mean() / (g**2).mean()), 2)} | {_n(s, 2)} |")
    L += [
        "",
        "Leitura:",
        "",
        "- **Escolher o modo pelo preço piora.** O diesel vale quase sempre mais que o derivado de "
        "que ele sairia, então o problema linear vai ao extremo e fica lá. As refinarias não fazem "
        "isso: o limite está nas unidades e na qualidade, que o modelo não vê. A alternativa **não "
        "foi adotada**.",
        "- **O QAV segue a demanda dele.** De um ano para o outro, cada ponto a mais de demanda "
        f"por carga traz {_n(float((dif[0] * dif[1]).sum() / (dif[0] ** 2).sum()), 2)} ponto de "
        "produção; a regra usa 1. A demanda aqui é o consumo aparente, que contém a produção. Com "
        "o consumo final do BEN, que vem das vendas, o erro médio é quase o mesmo: "
        f"{_n(erro_com_vendas(), 2)}.",
        "- **O que ela não vê:** o QAV de voos internacionais, contado como exportação, que "
        "cresceu e hoje passa de um terço do total. Na projeção a exportação fica parada.",
        f"- **De onde ele sai:** {_n(100 * bases[FIM]['parcela_diesel'], 0)}% do diesel, pelas "
        "variações trimestrais de cada refinaria; o resto, por hipótese, da nafta.",
        "- **Sem limites:** a parcela do QAV já foi de "
        f"{_n(100 * t.s.min(), 1)}% a {_n(100 * t.s.max(), 1)}% da carga, e a projeção fica dentro "
        "disso. Um teto na maior parcela já vista impediria a regra de subir quando a partida é o "
        "próprio máximo, como em 2010.",
        "- **Em 2026 a regra perde:** até outubro, o QAV foi "
        f"{_n(100 * qav_2026(), 1)}% da carga, acima dos {_n(100 * parcela(FIM, QAV), 1)}% de "
        f"{FIM}, e ela o faz cair.",
        "- A forma da regra foi escolhida conhecendo os anos do teste, e a pandemia pesa nele.",
        "",
        "## Unidades novas (REF-13)",
        "",
        "O Boaventura e o Trem 2 da Rnest entram como um segundo modo, com e sem a unidade, que o "
        "problema linear usa quando compensa (`config/refino_expansoes_fase5.yaml`). Não há "
        "história para testar: os volumes são os do plano de negócios da Petrobras.",
    ]
    (RAIZ / "docs/estimacao/modos_refino.md").write_text("\n".join(L) + "\n", "utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
