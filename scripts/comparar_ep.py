"""Teste retroativo do E&P (fase 5, etapa 3) contra a ANP e o passeio aleatório.

Roda o HSM-BR desde o ano base com a referência do PDE da época e o Brent realizado, e a rodada
integrada com o E&P do modelo, comparada à mesma rodada com a produção realizada. Grava
docs/comparacao/retro<ano>_ep.md.

    python scripts/calibrar_retro_ep.py --ano-base 2010
    python scripts/comparar_ep.py --ano-base 2010
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from comparar_refino import _n, _p, consumo_energetico  # noqa: E402

from nemsbr.hsm import calibracao as ce  # noqa: E402
from nemsbr.retro import oferta as of  # noqa: E402
from nucleo.rodada import Rodada  # noqa: E402

FIM = 2025
SERIES = {  # nome: (variável do modelo, referência, coluna do realizado, unidade, casas)
    "petróleo": ("producao_petroleo_classe", "ep_referencia_petroleo", "petroleo", "mil b/d", 0),
    "gás disponível": ("producao_gas_liquida", "ep_referencia_gas", "gas", "milhões de m³/d", 1),
}


def rodar(ano_base: int, config: str, destino: Path | None = None) -> tuple[Path, pd.DataFrame]:
    r = Rodada(f"config/rodadas/{config}.yaml", RAIZ, {"retro_ano_base": ano_base})
    r.anos = list(range(ano_base, FIM + 1))
    pasta = r.executar(destino) if destino else r.executar()
    if not pd.read_parquet(pasta / "convergencia.parquet").convergiu.all():
        raise SystemExit(f"rodada {pasta.name} não convergiu")
    return pasta, pd.read_parquet(pasta / "estado.parquet")


def versoes(estado: pd.DataFrame, obs: pd.DataFrame, nome: str, ab: int) -> pd.DataFrame:
    """Colunas: realizado, modelo, sem resposta ao preço, só a reserva e passeio aleatório."""
    var, ref, col, *_ = SERIES[nome]
    e = estado[estado.regiao == "BR"].set_index(["variavel", "setor", "ano"])["valor"].sort_index()
    return pd.DataFrame(
        {
            "realizado": obs[col],
            "modelo": e[var, "total"],
            "sem resposta ao preço": e[ref].groupby("ano").sum(),
            "só a reserva do PDE": e[ref, "reserva"],
            "passeio aleatório": pd.Series(obs[col][ab], index=obs.index),
        }
    )


def erro_medio(t: pd.DataFrame, inicio: int, fim: int) -> pd.Series:
    """Erro absoluto médio (%) sobre a média do realizado, de `inicio` a `fim`."""
    x = t.loc[inicio:fim]
    e = x.drop(columns="realizado").sub(x.realizado, axis=0).abs().mean()
    return 100 * e / x.realizado.mean()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ano-base", type=int, default=2010)
    ab = ap.parse_args().ano_base
    anos = list(range(ab, FIM + 1))
    cal = yaml.safe_load(
        (RAIZ / f"dados/parametros/retro/calibracao_ep_{ab}.yaml").read_text("utf-8")
    )
    edicao = cal["edicao_pde"]
    obs = ce.realizado(pd.read_parquet(RAIZ / "dados/base/anp/ep_nacional_mensal.parquet"), anos)
    pasta, estado = rodar(ab, "retro2010_ep")
    pasta_i, integrada = rodar(ab, "retro2010_oferta_ep")
    pasta_r, com_realizado = rodar(ab, "retro2010_oferta")

    L = [
        f"# Teste retroativo do E&P desde {ab} (fase 5, etapa 3)",
        "",
        "Gerado por `scripts/comparar_ep.py`. Leitura em `docs/retro.md`.",
        "",
        f"HSM-BR com a referência do PDE {edicao}, que começa em {ab}, na escala da ANP de {ab}, e "
        f"o Brent realizado. Depois de {edicao}, a referência é a extrapolação que a projeção usa "
        "depois de 2035. Erro médio: erro absoluto médio sobre a média do realizado.",
        "",
        f"Rodadas: E&P isolado `{pasta.name}`; integrada com o E&P do modelo `{pasta_i.name}`; "
        f"integrada com a produção realizada `{pasta_r.name}`.",
        "",
        "## Erro médio",
        "",
    ]
    tabelas = {n: versoes(estado, obs, n, ab) for n in SERIES}
    cab = [c for c in tabelas["petróleo"] if c != "realizado"]
    L += [f"| série | anos | {' | '.join(cab)} |", "|---|---|" + "---:|" * len(cab)]
    for n, t in tabelas.items():
        for a, b, rot in (
            (ab + 1, edicao, f"{ab + 1}–{edicao}, horizonte do PDE"),
            (edicao + 1, FIM, f"{edicao + 1}–{FIM}, extrapolação"),
            (ab + 1, FIM, "todos"),
        ):
            m = erro_medio(t, a, b)
            L.append(f"| {n} | {rot} | {' | '.join(_p(m[c]) for c in cab)} |")
    mostra = [a for a in range(ab, FIM + 1) if (FIM - a) % 3 == 0 or a in (ab, edicao)]
    L += ["", "## Trajetórias", ""]
    for n, t in tabelas.items():
        *_, unidade, casas = SERIES[n]
        L += [f"| {n}, {unidade} | {' | '.join(map(str, mostra))} |"]
        L += ["|---|" + "---:|" * len(mostra)]
        for c in t:
            L.append(f"| {c} | {' | '.join(_n(t[c][a], casas) for a in mostra)} |")
        L.append("")
    e = estado.set_index(["variavel", "setor", "ano"])["valor"]
    b = {k: e["ep_preco_esperado", s] for k, s in (("realizado", "total"), ("PDE", "referencia"))}
    L += [f"| Brent esperado, US$/b | {' | '.join(map(str, mostra))} |"]
    L += ["|---|" + "---:|" * len(mostra)]
    L += [f"| {k} | {' | '.join(_n(s[a]) for a in mostra)} |" for k, s in b.items()]

    d = of.ler_dados(RAIZ)
    real = of.realizado(d, of.refinarias_modelo(RAIZ), anos)
    chave = ("comercio_liquido", "petroleo")
    comercio = {
        k: of.comparar(x, real).set_index(["variavel", "setor", "ano"]).sort_index().loc[chave]
        for k, x in (("modelo", integrada), ("realizada", com_realizado))
    }
    obs_x = -comercio["modelo"].observado
    L += [
        "",
        "## Rodada integrada",
        "",
        "O que muda quando a produção de petróleo sai do modelo, e não da ANP.",
        "",
        f"| exportação líquida de petróleo, mil b/d | {' | '.join(map(str, mostra))} "
        "| erro médio |",
        "|---|" + "---:|" * (len(mostra) + 1),
        f"| realizado | {' | '.join(_n(obs_x[a]) for a in mostra)} | |",
    ]
    for k, rot in (("realizada", "com a produção realizada"), ("modelo", "com o E&P do modelo")):
        x = -comercio[k].modelo
        mae = (x - obs_x).loc[ab + 1 :].abs().mean()
        L.append(f"| {rot} | {' | '.join(_n(x[a]) for a in mostra)} | {_n(mae)} |")
    ce_m, ce_r = consumo_energetico(integrada, ab), consumo_energetico(com_realizado, ab)
    L += [
        "",
        "| consumo, erro médio | com a produção realizada | com o E&P do modelo |",
        "|---|---:|---:|",
    ]
    for nome in ce_m.index:
        if abs(ce_m.mape[nome] - ce_r.mape[nome]) > 0.005:
            L.append(f"| {nome} | {_p(ce_r.mape[nome])} | {_p(ce_m.mape[nome])} |")
    (RAIZ / f"docs/comparacao/retro{ab}_ep.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
