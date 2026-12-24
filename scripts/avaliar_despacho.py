"""Despacho do EMM-BR por origem móvel (fase 5, etapa 3), contra os benchmarks.

De cada ano de partida b (2010 a 2024), calibra o EMM-BR em b e roda até 2025 com a carga, a
afluência, a capacidade e a geração de eólica, solar e biomassa realizadas. Mede a geração
hidráulica e a das térmicas despacháveis (gás, carvão e óleo). Versões:

- a de origem: usa toda a afluência, tem como piso a geração térmica do ano de partida e devolve no
  fim do ano o armazenamento do começo;
- a de antes: desconta a água não usada (mediana de cinco anos) e põe o piso no menor valor do mês
  em cinco anos;
- a de antes mais uma peça de cada vez: o piso pela geração fora da ordem de mérito, o gás em
  degraus de custo e o valor da água no lugar da devolução;
- com as três (**a equação da projeção**);
- a de antes e a da projeção com os reservatórios no nível observado, que não é previsão.

Grava docs/estimacao/despacho.md.

    python scripts/avaliar_despacho.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from avaliar_edificios import FIM, PARTIDAS, _n, _tabela, medir  # noqa: E402
from avaliar_refino import _ar1_nivel  # noqa: E402

from nemsbr.emm import calibracao as ec  # noqa: E402
from nemsbr.emm.calibracao import DESPACHAVEIS  # noqa: E402
from nemsbr.retro import eletricidade as el  # noqa: E402
from nemsbr.retro import historico as h  # noqa: E402

PROJECAO = "projeção"
VERSOES = {  # nome: (peças, reservatórios observados); None é a versão de origem
    "de origem": (None, False),
    "de antes": ((), False),
    "de antes, piso fora do mérito": (("piso",), False),
    "de antes, gás em degraus": (("degraus",), False),
    "de antes, valor da água": (("agua",), False),
    PROJECAO: (("piso", "degraus", "agua"), False),
    "de antes, reservatórios observados": ((), True),
    "projeção, reservatórios observados": (("piso", "degraus", "agua"), True),
}


def _ler(nome: str) -> pd.DataFrame:
    return pd.read_parquet(RAIZ / "dados/base" / nome)


def combustivel_reais() -> pd.Series:
    """Brent em reais de 2025 por barril."""
    brent = _ler("eia/brent_historico.parquet").set_index("ano").valor
    fx = _ler("bcb/cambio_mensal.parquet").groupby("ano").cambio.mean()
    return brent * fx * h.deflator(_ler("ibge/ipca_mensal.parquet"), FIM)


def simulacoes(versoes: dict = VERSOES, partidas=PARTIDAS) -> dict[str, dict[int, pd.DataFrame]]:
    m, cap, cvu = el.ler(RAIZ)
    defl = h.deflator(_ler("ibge/ipca_mensal.parquet"), FIM)
    proj = yaml.safe_load(
        (RAIZ / "dados/parametros/calibracao_eletricidade.yaml").read_text("utf-8")
    )
    carga, comb = el.anual(m).carga, combustivel_reais()
    out: dict[str, dict[int, pd.DataFrame]] = {n: {} for n in versoes}
    termicas = ec.ler_termicas(RAIZ)
    for b in partidas:
        anos = list(range(b, FIM + 1))
        idx = el.indices_capacidade(m, cap, b, anos, "geracao")
        for nome, (pecas, observado) in versoes.items():
            cal = el.calibrar(m, cap, cvu, defl, proj, b, anos, pecas is not None, termicas)
            if pecas is not None:
                for s, c in cal["subsistemas"].items():
                    if "piso" not in pecas:
                        c["piso_termico"] = ec.piso_minimo(m, s, b)
                    if "degraus" not in pecas:
                        c["degraus_gas"] = []
                if "agua" not in pecas:
                    del cal["valor_agua"]
            entradas = {"armazenamento": "realizado" if observado else "modelo"}
            out[nome][b] = el.simular(cal, idx, carga / carga[b], comb / comb[b], entradas)
    return out


def realizado() -> pd.DataFrame:
    a = el.anual(el.ler(RAIZ)[0])
    return pd.DataFrame({"hidro": a.hidro, "termica": a[DESPACHAVEIS].sum(axis=1)})


def avaliar(sim: dict, y: pd.Series, colunas: list[str]) -> pd.DataFrame:
    """`y` no nível; as métricas são em log, como nas outras avaliações."""
    ly = np.log(y)
    ref = {
        "rw": {b: pd.Series(ly[b], index=range(b + 1, FIM + 1)) for b in PARTIDAS},
        "ar": {b: _ar1_nivel(ly, b) for b in PARTIDAS if b - y.index.min() >= 3},
    }
    ref["ar"] = {b: ref["ar"].get(b, ref["rw"][b]) for b in PARTIDAS}
    v = {"passeio aleatório": ref["rw"], "AR(1)": ref["ar"]}
    for nome, s in sim.items():
        v[nome] = {b: np.log(t[colunas].sum(axis=1)).loc[b + 1 :] for b, t in s.items()}
    return pd.DataFrame({k: medir(ly, p, ref) for k, p in v.items()}).T


def main() -> int:
    y, sim = realizado(), simulacoes()
    m = el.ler(RAIZ)[0]
    perda, a = ec.agua_nao_usada(m), el.anual(m)
    th, tt = avaliar(sim, y.hidro, ["hidro"]), avaliar(sim, y.termica, DESPACHAVEIS)
    anos = [2010, 2012, 2014, 2016, 2018, 2020, 2021, 2022, 2023, 2024, 2025]
    media = perda.loc[2013:].mean()
    agua = [
        f"| % da ENA bruta | {' | '.join(map(str, anos))} | média 2013–{FIM} |",
        "|---|" + "---:|" * (len(anos) + 1),
    ]
    for s in el.SUBSISTEMAS:
        cel = " | ".join(_n(100 * perda.loc[x, s], 0) for x in anos)
        agua.append(f"| água não usada, {s} | {cel} | {_n(100 * media[s], 0)} |")
    r = a.ena / a.mlt
    agua.append(
        f"| ENA sobre a MLT, SIN | {' | '.join(_n(100 * r[x], 0) for x in anos)} | "
        f"{_n(100 * r.loc[2013:].mean(), 0)} |"
    )
    traj = [
        f"| de 2012, GW médios | {' | '.join(map(str, anos[1:]))} |",
        "|---|" + "---:|" * (len(anos) - 1),
        f"| realizado | {' | '.join(_n(y.termica[x] / 1e3, 1) for x in anos[1:])} |",
    ]
    for nome, t in sim.items():
        g = t[2012][DESPACHAVEIS].sum(axis=1) / 1e3
        traj.append(f"| {nome} | {' | '.join(_n(g[x], 1) for x in anos[1:])} |")
    txt = f"""# Despacho do EMM-BR (gerado)

Gerado por `scripts/avaliar_despacho.py`. De cada ano de partida ({PARTIDAS[0]} a
{PARTIDAS[-1]}), o EMM-BR é calibrado naquele ano e roda até {FIM} com a carga, a afluência, a
capacidade e a geração de eólica, solar e biomassa realizadas. RMSE relativo ao passeio
aleatório (PA) e ao AR(1) (AR), em log; entre parênteses, o p-valor do Diebold-Mariano (perda
quadrática, Newey-West). A oito anos sobram 8 previsões, que se sobrepõem: esses p-valores dizem
pouco.
As versões do modelo conhecem a afluência e a carga do futuro; o passeio aleatório, não. Um RMSE
relativo perto de 1 é, portanto, um resultado ruim.

## Água

{chr(10).join(agua)}

Água não usada: 1 − (geração hidráulica + ganho de armazenamento) / ENA bruta.

## Geração hidráulica

{_tabela(th)}

## Térmicas despacháveis (gás, carvão e óleo)

{chr(10).join(traj)}

O PA e o AR(1) erram muito em log porque a série vai de 2,5 (2011) a 12,5 GW médios (2014). Na
versão de origem, a geração não pode cair abaixo da do ano de partida.

{_tabela(tt)}
"""
    (RAIZ / "docs/estimacao/despacho.md").write_text(txt, encoding="utf-8")
    print(txt)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
