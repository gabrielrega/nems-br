# ruff: noqa: E501
"""Eletricidade das casas: calor (DEM-15), solar usada em casa (DEM-16) e estoque (DEM-11).

- Calor: painel de 27 estados, por mês, desde 2005. O log do consumo por consumidor contra os
  graus-dia (média do mês e do anterior, porque a leitura do medidor cruza os meses), com efeito fixo
  de estado × mês do ano, de mês e de estado × ano. O que sobra é a diferença entre estados no mesmo
  mês: quem teve mais calor que o normal gastou quanto a mais.
- Solar usada em casa: o consumo residencial do BEN menos o medido pela EPE.
- Estoque de eletrodomésticos: reestimado no consumo medido, sem a parte do calor.

Os testes partem de cada ano entre 2010 e 2024 com coeficientes estimados só com o passado. Grava
dados/parametros/calibracao_casas.yaml e docs/estimacao/calor_solar_casas.md. Rode depois de
montar_base_clima.py e montar_base_difusao.py e antes de calibrar_macro.py e calibrar_retro.py.

    python scripts/calibrar_casas.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from nemsbr.demanda import edificios as ed  # noqa: E402

FIM = 2025
INICIO = 2005  # o consumo por estado da EPE começa em 2004
INICIO_ANUAL = 2002
PARTIDAS = range(2010, FIM)
PESO = 2019  # ano dos pesos dos estados
JANELA_CLIMA = 10  # anos da média que vale na projeção
JANELA_SOLAR = (2022, 2025)  # antes, a diferença entre o BEN e a EPE é pequena e irregular
MWH_POR_TEP = 11.63
AVISO = "# Gerado por scripts/calibrar_casas.py. Não edite à mão.\n"
ARQUIVO = RAIZ / "dados/parametros/calibracao_casas.yaml"
BASE = RAIZ / "dados/base"


def aplicar(setores: dict) -> None:
    """Põe o calor, a solar e o coeficiente do estoque na eletricidade residencial."""
    c = yaml.safe_load(ARQUIVO.read_text("utf-8"))
    g = setores["residencial"]["grupos"]["eletricidade"]
    g["estoque"]["elasticidade"] = c["elasticidade_estoque"]
    g["calor"], g["solar"] = c["calor"], c["solar"]


def painel() -> pd.DataFrame:
    c = pd.read_parquet(BASE / "edificios/consumo_casas_uf.parquet")
    t = pd.read_parquet(BASE / "edificios/clima_uf.parquet").sort_values(["uf", "mes"])
    t["graus"] = (t.graus + t.groupby("uf").graus.shift()) / 2
    peso = c[c.mes.dt.year == PESO].groupby("uf").mwh.sum()
    d = t.merge(c, on=["uf", "mes"], how="left").dropna(subset=["graus"])
    d["y"] = np.log(d.mwh / d.consumidores)
    d["w"] = d.uf.map(peso / peso.sum())
    d["ano"], d["m"] = d.mes.dt.year, d.mes.dt.month
    d["graus_t"] = d.graus * (d.ano + (d.m - 0.5) / 12 - 2015) / 10
    return d


def _sem_efeitos(d: pd.DataFrame, cols: list[str], chaves: list[list[str]]) -> pd.DataFrame:
    """Tira as médias ponderadas de cada conjunto de efeitos fixos, em rodízio."""
    x, w = d[cols].copy(), d.w
    for _ in range(60):
        for k in chaves:
            g = [d[c] for c in k]
            media = x.mul(w, axis=0).groupby(g).transform("sum")
            x = x - media.div(w.groupby(g).transform("sum"), axis=0)
    return x


def estimar_calor(
    d: pd.DataFrame, fim: int, ini: int = INICIO, cresce: bool = True
) -> pd.DataFrame:
    """Sensibilidade em 2015 e ganho por década; erro-padrão agrupado por estado."""
    import statsmodels.api as sm

    d = d[(d.ano >= ini) & (d.ano <= fim)].dropna(subset=["y"])
    cols = ["graus", "graus_t"] if cresce else ["graus"]
    x = _sem_efeitos(d, ["y", *cols], [["uf", "m"], ["mes"], ["uf", "ano"]])
    grupos = d.uf.astype("category").cat.codes
    r = sm.WLS(x.y, x[cols], weights=d.w).fit(cov_type="cluster", cov_kwds={"groups": grupos})
    return pd.DataFrame({"coef": r.params, "ep": r.bse})


def graus_do_pais(d: pd.DataFrame) -> pd.Series:
    """Média anual, ponderada pelo consumo de cada estado em 2019."""
    d = d[d.ano.between(INICIO_ANUAL, FIM)]
    return (d.graus * d.w).groupby(d.ano).sum() / 12


def solar_historica(ben: pd.Series, d: pd.DataFrame) -> pd.Series:
    """10³ tep: o residencial do BEN menos o medido pela EPE; zero antes de 2019."""
    epe = d.groupby("ano").mwh.sum() / MWH_POR_TEP / 1000
    s = (ben - epe).reindex(ben.index).fillna(0.0).clip(lower=0.0)
    s.loc[:2018] = 0.0
    return s


def capacidade_gd() -> pd.Series:
    d = pd.read_parquet(BASE / "difusao/geracao_distribuida.parquet")
    s = d.groupby("ano").mw.sum().cumsum()
    return s.reindex(range(2000, int(s.index.max()) + 1)).ffill().fillna(0.0)


def cal_calor(e: pd.DataFrame, graus: pd.Series, clima: float) -> dict:
    ganho = float(e.coef.get("graus_t", 0.0))
    return {
        "sensibilidade_2015": round(float(e.coef["graus"]), 5),
        "ganho_por_decada": round(ganho, 5),
        "graus": {int(a): round(float(v), 4) for a, v in graus.items()},
        "graus_clima": round(float(clima), 4),
    }


def serie_calor(c: dict, anos) -> pd.Series:
    return pd.Series({a: ed.carga_do_calor(c, a) for a in anos})


def projetar(d, graus, total, solar, eps, b, versao) -> pd.Series:
    """Log do consumo por domicílio de b+1 a FIM, com o que se sabia em b. `versao`: conjunto de
    calor, medio (clima médio em vez do observado) e solar."""
    anos = list(range(INICIO_ANUAL, FIM + 1))
    com_solar = "solar" in versao
    medido = total + (np.log(1 - solar.reindex(total.index)) if com_solar else 0.0)
    calor = pd.Series(0.0, index=anos)
    futuro = calor
    if "calor" in versao:
        e = CALOR[b]
        calor = serie_calor(cal_calor(e, graus, graus.loc[:b].mean()), anos)
        futuro = calor
        if "medio" in versao:
            futuro = serie_calor(cal_calor(e, graus.loc[:b], graus.loc[:b].mean()), anos)
    a, k = d.pib_per_capita, d.eletrodomesticos
    z = medido.loc[anos] - calor - eps * a.loc[anos]
    teta = ed.estimar(z, k, INICIO_ANUAL, b)["coef"]
    p = medido[b] + eps * (a - a[b]) + teta * (k - k[b]) + futuro - calor[b]
    if com_solar:  # DEM-16: soma-se ao medido, com a capacidade realizada
        p = np.log(np.exp(p) + solar.reindex(p.index) * np.exp(total.reindex(p.index)))
    return p.loc[b + 1 : FIM]


CALOR: dict[int, pd.DataFrame] = {}


def _n(x: float, c: int = 1) -> str:
    return f"{x:.{c}f}".replace(".", ",").replace("-", "−")


def main() -> int:
    from avaliar_edificios import dados, elasticidades
    from calibrar_demandas import _ben_grupos

    d, eps = dados(), elasticidades()["residencial"]
    total = d.residencial
    ben = _ben_grupos(pd.read_parquet(BASE / "ben/ben_consolidado.parquet"))
    ben = ben["residencial"]["eletricidade"].loc[2000:FIM]
    x = painel()
    graus = graus_do_pais(x)
    solar = solar_historica(ben, x)
    for b in [*PARTIDAS, FIM]:
        CALOR[b] = estimar_calor(x, b)
    clima = float(graus.loc[FIM - JANELA_CLIMA + 1 :].mean())
    calor = cal_calor(CALOR[FIM], graus, clima)

    # --- solar: energia usada em casa por MW distribuído ------------------------------------
    gd = capacidade_gd()
    media = (gd + gd.shift()) / 2
    i, f = JANELA_SOLAR
    razao = (solar / media).loc[i:f]
    tep_mw = 1000 * float(solar.loc[i:f].sum() / media.loc[i:f].sum())

    # --- estoque ----------------------------------------------------------------------------
    parte = solar / ben
    z = total + np.log(1 - parte) - serie_calor(calor, range(INICIO_ANUAL, FIM + 1))
    est = ed.estimar(z - eps * d.pib_per_capita, d.eletrodomesticos, INICIO_ANUAL, FIM)
    cal = {
        "elasticidade_estoque": round(est["coef"], 3),
        "calor": calor,
        "solar": {
            "tep_por_mw": round(tep_mw, 3),
            "mw": {int(a): round(float(v), 1) for a, v in gd.loc[2009:FIM].items()},
        },
    }
    ARQUIVO.write_text(
        AVISO + yaml.safe_dump(cal, allow_unicode=True, sort_keys=False, width=100), "utf-8"
    )

    # --- origem móvel -----------------------------------------------------------------------
    versoes = {
        "atividade e estoque (antes)": set(),
        "+ calor observado": {"calor"},
        "+ solar, sem o calor": {"solar"},
        "+ calor observado e solar (adotada)": {"calor", "solar"},
        "a adotada, com clima médio, como na projeção": {"calor", "medio", "solar"},
    }
    tab, erros = [], {}
    for nome, v in versoes.items():
        p = {b: projetar(d, graus, total, parte, eps, b, v) for b in PARTIDAS}
        e = {b: np.exp(q - total.loc[q.index]) - 1 for b, q in p.items()}
        erros[nome] = {
            "medio": np.mean([y.abs().mean() for y in e.values()]),
            "vies": np.mean([y.mean() for y in e.values()]),
            **{b: e[b][FIM] for b in (2010, 2015, 2019, 2022)},
        }
        tab.append(f"| {nome} | " + " | ".join(_n(100 * y) for y in erros[nome].values()) + " |")

    periodos = [(2005, 2009), (2010, 2014), (2015, 2019), (2020, 2022), (2023, 2025)]
    por_periodo = []
    for a, b in periodos:
        e = estimar_calor(x, b, a, cresce=False).loc["graus"]
        por_periodo.append(f"| {a}–{b} | {_n(100 * e.coef)} ({_n(100 * e.ep)}) |")
    passado = [
        f"| {b} | {_n(100 * CALOR[b].coef['graus'])} ({_n(100 * CALOR[b].ep['graus'])}) | "
        f"{_n(100 * CALOR[b].coef['graus_t'])} ({_n(100 * CALOR[b].ep['graus_t'])}) |"
        for b in (2010, 2013, 2016, 2019, 2022, 2025)
    ]
    peso = {a: 100 * (np.exp(ed.carga_do_calor(calor, a)) - 1) for a in (2010, 2025, 2035, 2050)}
    ate2050 = 100 * (np.exp(ed.carga_do_calor(calor, 2050) - ed.carga_do_calor(calor, 2025)) - 1)
    L = f"""# Eletricidade das casas: calor e solar (gerado)

Gerado por `scripts/calibrar_casas.py`. Temperatura diária de 36 cidades (ERA5, pelo Open-Meteo), consumo por estado e mês
(EPE), capacidade distribuída (ANEEL) e BEN.

## Teste com o que se sabia na partida

De cada ano entre 2010 e 2024, projeta até 2025 com coeficientes estimados só com o passado e com os motores realizados, inclusive o
clima (salvo na última linha) e os telhados solares. Erros em %.

| versão | erro médio | viés | 2025, de 2010 | 2025, de 2015 | 2025, de 2019 | 2025, de 2022 |
|---|---:|---:|---:|---:|---:|---:|
{chr(10).join(tab)}

A parcela solar por MW é medida em {i}–{f}: quem partisse de 2010 não teria como conhecê-la, nem como prever os telhados. O ganho dessa
linha é o de acertar a conta, e não o de prever.

## Calor (DEM-15)

Cada grau-dia acima de 22 °C aumenta o consumo por casa em (%, erro-padrão entre parênteses):

| período | % por grau |
|---|---:|
{chr(10).join(por_periodo)}

O ganho com o tempo já era visível cedo e quase não muda com a amostra:

| dados até | sensibilidade em 2015 | ganho por década |
|---|---:|---:|
{chr(10).join(passado)}

- **Peso do calor no consumo das casas:** {_n(peso[2010], 0)}% a mais em 2010, {_n(peso[2025], 0)}% em 2025, {_n(peso[2035], 0)}% em 2035 e {_n(peso[2050], 0)}% em 2050.
- **Projeção:** clima médio dos últimos {JANELA_CLIMA} anos ({_n(clima, 2)} graus-dia; em 2025 foram {_n(graus[FIM], 2)}) e o mesmo ganho por década. De 2025
  a 2050, isso soma {_n(ate2050)}% ao consumo por casa.
- O ganho é atribuído ao ar-condicionado, mas não é medido com a posse de aparelhos. É uma reta: não satura.
- O aquecimento do clima fica fora: os graus-dia da projeção são constantes.

## Solar usada em casa (DEM-16)

O BEN soma a energia do telhado consumida na hora; a EPE mede só a da rede. A diferença, em TWh:
{", ".join(f"{_n(solar[a] * MWH_POR_TEP / 1000)} em {a}" for a in range(2019, FIM + 1))}.

- Por MW distribuído (todas as classes, média do ano), entre {_n(1000 * razao.min(), 0)} e {_n(1000 * razao.max(), 0)} tep em {i}–{f}; o modelo usa {_n(tep_mw, 0)}.
- **Hipótese:** ela se soma ao consumo medido, em vez de substituí-lo. Entre estados, o consumo medido não cai na proporção da solar, mas o teste é
  fraco: as estimativas variam com a forma, e uma delas não descarta a substituição. Não separa quem já gastava mais de quem passou a gastar.

## Estoque de eletrodomésticos (DEM-11)

O coeficiente, reestimado no consumo medido e sem o calor, é {_n(est["coef"], 3)} (erro-padrão {_n(est["ep"], 3)}). Antes era 0,294, com parte do
ar-condicionado e da solar dentro dele.

## Não adotados

- **Bandeiras tarifárias:** encarecer a conta em 10% reduz o consumo em cerca de 1% (2012–2026, variação em doze meses). Explicam cerca de 0,4 ponto do
  erro de 2025. Na projeção não há bandeira, e o modelo já responde à tarifa (−0,085).
- **Casas rurais reclassificadas:** o cadastro rural perdeu 850 mil consumidores de 2021 a 2025, e o residencial cresceu mais nos estados onde ele mais
  caiu. O volume não foi medido.
"""
    (RAIZ / "docs/estimacao/calor_solar_casas.md").write_text(L, "utf-8")
    print(L)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
