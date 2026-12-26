"""Divisão do diesel entre as macrorregiões pela atividade de cada uma (TDM-11).

A parcela da região no diesel anda com a área plantada e o PIB dela, com os pesos nacionais da
TDM-8 (agropecuária e serviços) e nenhum coeficiente novo. Na previsão, a área e o PIB seguem a
tendência dos dez anos anteriores, com o amortecimento da TDM-10.

Grava dados/parametros/calibracao_diesel_regional.yaml e docs/estimacao/diesel_regional.md.

    python scripts/avaliar_diesel_regional.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from avaliar_demandas_fase5 import BASES, FIM, HORIZONTES, REGIOES, parcelas  # noqa: E402
from avaliar_edificios import _n  # noqa: E402
from avaliar_flex import dm  # noqa: E402

HORIZONTE = 2050
JANELA, AMORTECIMENTO = 10, 0.9  # os da TDM-10
NOMES = {"N": "Norte", "NE": "Nordeste", "CO": "Centro-Oeste", "SE": "Sudeste", "S": "Sul"}
AVISO = "# Gerado por scripts/avaliar_diesel_regional.py. Não edite à mão.\n"


def motores() -> dict[str, pd.DataFrame]:
    d = pd.read_parquet(RAIZ / "dados/base/ibge/atividade_regional.parquet")
    t = d.pivot_table(index=["variavel", "ano"], columns="regiao", values="valor")[REGIOES]
    t = t.div(t.sum(axis=1), axis=0)
    return {v: t.loc[v] for v in ("area_plantada", "pib")}


def _norm(x: pd.Series) -> pd.Series:
    return x / x.sum()


def estender(s: pd.DataFrame, base: int, ano: int) -> pd.Series:
    """Parcelas em `ano` com os dados até `base`: tendência amortecida desde o último dado."""
    z = s.loc[:base]
    w = np.log(z.iloc[-JANELA:])
    b = np.polyfit(range(len(w)), w.to_numpy(), 1)[0]
    soma = sum(AMORTECIMENTO**i for i in range(1, ano - z.index[-1] + 1))
    return _norm(z.iloc[-1] * np.exp(b * soma))


def indice(m: dict, base: int, ano: int, peso: float, realizada: bool) -> pd.Series:
    """Atividade da região em relação à do país, base = 1. `realizada`: o dado do ano, ou o
    último que existe."""
    if realizada:
        r = {k: s.reindex(range(s.index[0], ano + 1)).ffill() for k, s in m.items()}
        x = {k: s.loc[ano] / s.loc[base] for k, s in r.items()}
    else:
        x = {k: estender(s, base, ano) / estender(s, base, base) for k, s in m.items()}
    return peso * x["area_plantada"] + (1 - peso) * x["pib"]


def erros(d: pd.DataFrame, partidas, fim: int, f) -> pd.DataFrame:
    linhas = []
    for b in partidas:
        for h in HORIZONTES:
            if b + h <= fim:
                e = (f(b, b + h) / d.loc[b + h] - 1).abs()
                linhas.append((b, h, e.mean(), e["CO"]))
    return pd.DataFrame(linhas, columns=["b", "h", "e", "CO"])


def main() -> int:
    m, d = motores(), parcelas()["d"]
    frete = yaml.safe_load((RAIZ / "dados/parametros/calibracao_frete.yaml").read_text("utf-8"))
    peso = float(frete["pesos"]["agropecuaria"])

    def regra(realizada, w=peso):
        return lambda b, a: _norm(d.loc[b] * indice(m, b, a, w, realizada))

    fixa = lambda b, a: d.loc[b]  # noqa: E731
    antes, depois = (range(2002, 2008), 2010), (range(2010, FIM), FIM)
    casos = {"parcela fixa (antes)": fixa, "atividade realizada": regra(True)}
    r = {k: (erros(d, *antes, f), erros(d, *depois, f)) for k, f in casos.items()}
    r["atividade prevista (adotada)"] = (None, erros(d, *depois, regra(False)))

    cal = {
        "peso_area_plantada": peso,
        "janela": JANELA,
        "amortecimento": AMORTECIMENTO,
        "indice": {
            b: {
                modo: {
                    a: {k: round(float(v), 5) for k, v in indice(m, b, a, peso, real).items()}
                    for a in range(b, (FIM if real else HORIZONTE) + 1)
                }
                for modo, real in (("realizada", True), ("prevista", False))
                if not (real and b == FIM)
            }
            for b in BASES
        },
    }
    (RAIZ / "dados/parametros/calibracao_diesel_regional.yaml").write_text(
        AVISO + yaml.safe_dump(cal, sort_keys=False, default_flow_style=None, width=120), "utf-8"
    )

    f0 = r["parcela fixa (antes)"][1]
    L = [
        "# O diesel de cada região (gerado)",
        "",
        "Gerado por `scripts/avaliar_diesel_regional.py`.",
        "",
        "O modelo dava a todas as regiões o crescimento nacional do diesel. O Centro-Oeste foi de "
        f"{_n(100 * d.loc[2010, 'CO'], 1)}% das vendas em 2010 para "
        f"{_n(100 * d.loc[FIM, 'CO'], 1)}% em {FIM}, e o Sudeste, de "
        f"{_n(100 * d.loc[2010, 'SE'], 1)}% para "
        f"{_n(100 * d.loc[FIM, 'SE'], 1)}%.",
        "",
        "**Regra (TDM-11).** A parcela da região anda com a área plantada (peso "
        f"{_n(peso, 1)}, IBGE, PAM) e com o PIB dela (peso {_n(1 - peso, 1)}, IBGE). Os pesos são "
        "os da agropecuária e dos serviços na TDM-8. O total do país não muda.",
        "",
        "## Erro das parcelas",
        "",
        "Média das cinco regiões, um a quinze anos à frente.",
        "",
        "| | partidas de 2002 a 2007, até 2010 | partidas de 2010 a 2024 | Centro-Oeste, idem | "
        "p, 5 anos à frente |",
        "|---|---:|---:|---:|---:|",
    ]
    for k, (a, b) in r.items():
        p = "–"
        if b is not f0:
            p = _n(dm(b[b.h == 5].e.to_numpy(), f0[f0.h == 5].e.to_numpy(), 5), 2)
        ini = "–" if a is None else f"{_n(100 * a.e.mean(), 1)}%"
        L.append(
            f"| {k} | {ini} | {_n(100 * b.e.mean(), 1)}% | {_n(100 * b.CO.mean(), 1)}% | {p} |"
        )
    L += [
        "",
        "Na linha da previsão, a área e o PIB regionais também são previstos, com os dados até a "
        "partida: tendência de dez anos, amortecida em 0,9, a mesma da TDM-10. Com menos de dez "
        "anos de PIB regional antes de 2010, ela não é testada nas partidas antigas.",
        "",
        "Outros pesos da área, com a atividade realizada:",
        "",
        "| peso | partidas de 2002 a 2007 | partidas de 2010 a 2024 |",
        "|---:|---:|---:|",
    ]
    for w in (0.2, 0.3, 0.4):
        a, b = (erros(d, *q, regra(True, w)).e.mean() for q in (antes, depois))
        L.append(f"| {_n(w, 1)} | {_n(100 * a, 1)}% | {_n(100 * b, 1)}% |")
    L += [
        "",
        f"## Parcelas em {FIM} e na projeção, %",
        "",
        "| | " + " | ".join(NOMES[k] for k in REGIOES) + " |",
        "|---|" + "---:|" * 5,
    ]
    quadro = {
        "2010": d.loc[2010],
        f"{FIM}, observado": d.loc[FIM],
        f"{FIM}, de 2010, atividade realizada": regra(True)(2010, FIM),
        f"{FIM}, de 2010, atividade prevista": regra(False)(2010, FIM),
        "2035": regra(False)(FIM, 2035),
        "2050": regra(False)(FIM, 2050),
    }
    L += [f"| {k} | " + " | ".join(_n(100 * v, 1) for v in s) + " |" for k, s in quadro.items()]
    L += [
        "",
        "## Ressalvas",
        "",
        "- Grãos em toneladas e valor adicionado da agropecuária também foram testados no lugar da "
        "área. Os grãos erram mais nas partidas recentes; o valor adicionado erra parecido, mas "
        "acaba em 2021. A escolha da área foi feita depois de ver os dois períodos.",
        "- O PIB regional do IBGE vai até 2023. Em 2024 e 2025 fica a parcela de 2023 (realizada) "
        "ou a tendência (prevista).",
        "- As parcelas do PIB são a preços correntes: o preço do petróleo pesa no Norte e no "
        "Sudeste. O Norte fica superestimado com a atividade realizada.",
        "",
        "## O que foi testado e não entrou (26/12/2026)",
        "",
        "- **Etanol por região:** trocar a constante do ano base pela média da região baixa o erro "
        "médio de 23,0% para 21,5%, sem significância, e piora um ano à frente. Fica como está.",
        "- **Troca de combustíveis na indústria:** levar adiante a tendência das parcelas das "
        "fontes erra mais que as parcelas fixas nas partidas de 1984 a 2007. Seria escolhida só "
        "por acertar a queda do óleo combustível depois de 2010. Em 2025 ele é 0,7% da energia da "
        "indústria e pesa pouco daqui para a frente.",
    ]
    (RAIZ / "docs/estimacao/diesel_regional.md").write_text("\n".join(L) + "\n", "utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
