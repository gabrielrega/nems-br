"""O que as correções do despacho mudariam na projeção (fase 5, etapa 3).

Roda a fase 4 até 2035 com a calibração da projeção e com as correções testadas em
scripts/avaliar_despacho.py (água não usada e piso térmico mínimo, dos cinco anos até 2025), com
a afluência na MLT e na razão média entre a realizada e a MLT desde 2013, e com o gás térmico do
ano base do BEN no lugar do PDE. Não muda nenhum arquivo do modelo. Grava
docs/estimacao/despacho_projecao.md.

    python scripts/sensibilidade_despacho.py
"""

from __future__ import annotations

import copy
import sys
import tempfile
from pathlib import Path

import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from avaliar_despacho import DESPACHAVEIS, JANELA, _ler, aproveitamento  # noqa: E402
from comparar_refino import _n  # noqa: E402

from nemsbr.retro import eletricidade as el  # noqa: E402
from nemsbr.retro import gas as rg  # noqa: E402
from nucleo.rodada import Rodada  # noqa: E402

BASE, FIM = 2025, 2035
ANOS = (2026, 2030, 2035)
SAIDAS = {
    ("eletricidade_geracao", "hidro"): ("hidráulica, GW médios", 1e3, 1),
    ("eletricidade_geracao", "gas"): ("térmica a gás, GW médios", 1e3, 1),
    ("eletricidade_geracao", "vertimento"): ("água vertida e corte, GW médios", 1e3, 1),
    ("eletricidade_cmo", "total"): ("CMO, R$ de 2025/MWh", 1, 0),
    ("gas_demanda", "total"): ("demanda de gás, milhões m³/d", 1, 1),
    ("gas_oferta", "gnl"): ("GNL importado, milhões m³/d", 1, 1),
}


def _parametros(nome: str) -> dict:
    return yaml.safe_load((RAIZ / f"dados/parametros/{nome}.yaml").read_text("utf-8"))


def corrigida(m: pd.Series) -> dict:
    """Calibração da projeção com a água não usada e o piso térmico mínimo."""
    cal = copy.deepcopy(_parametros("calibracao_eletricidade"))
    usa = aproveitamento(el.agua_nao_usada(m), BASE)
    for s, c in cal["subsistemas"].items():
        c["aproveitamento_ena"] = usa[s]
        c["piso_termico"] = {
            g: m[g, s].loc[BASE - JANELA + 1 : BASE].groupby("mes").min().tolist()
            for g in DESPACHAVEIS
        }
    return cal


def rodar(calibracoes: dict[str, dict], hidrologia: float | str) -> pd.Series:
    """`calibracoes`: nome do módulo -> calibração no lugar da do contrato."""
    r = Rodada("config/rodadas/fase4.yaml", RAIZ, {"hidrologia": hidrologia})
    r.anos = list(range(BASE + 1, FIM + 1))
    with tempfile.TemporaryDirectory() as tmp:
        for x in r.modulos:
            if x.nome in calibracoes:
                arq = Path(tmp) / f"{x.nome}.yaml"
                arq.write_text(yaml.safe_dump(calibracoes[x.nome], allow_unicode=True), "utf-8")
                x.p["calibracao"] = str(arq)
        pasta = r.executar(Path(tmp) / "saida")
        if not pd.read_parquet(pasta / "convergencia.parquet").convergiu.all():
            raise SystemExit("a rodada não convergiu")
        e = pd.read_parquet(pasta / "estado.parquet")
    return e[e.regiao == "BR"].set_index(["variavel", "setor", "ano"]).valor.sort_index()


def main() -> int:
    m = el.ler(RAIZ)[0]
    a = el.anual(m)
    seca = round(float((a.ena / a.mlt).loc[2013:].mean()), 2)
    termico = float(
        rg.balanco(
            _ler("ben/ben_consolidado.parquet"),
            _ler("anp/ep_nacional_mensal.parquet"),
            _ler("anp/gas_importacao_anual.parquet"),
            [BASE],
        ).termico[BASE]
    )
    dem = _parametros("calibracao_demandas")
    lig = dem["ligacoes"]
    termico_pde = lig["gas_termico_ano_base"]
    lig["gas_termico_ano_base"] = termico
    lig["gas_nao_termico_ano_base"] = lig["gas_demanda_mercado_ano_base"] - termico
    correcao, gas = {"eletricidade": corrigida(m)}, {"consolidacao": dem}
    pct = f"{100 * seca:.0f}% da MLT"
    versoes = {
        "projeção (MLT)": rodar({}, "mlt"),
        f"projeção, {pct}": rodar({}, seca),
        "correções, MLT": rodar(correcao, "mlt"),
        f"correções, {pct}": rodar(correcao, seca),
        "projeção (MLT), gás térmico do BEN": rodar(gas, "mlt"),
        f"correções, {pct}, gás térmico do BEN": rodar({**correcao, **gas}, seca),
    }
    L = [
        "# Correções do despacho na projeção (gerado)",
        "",
        "Gerado por `scripts/sensibilidade_despacho.py`. Fase 4 até 2035. As correções descontam "
        "da afluência a água não usada e põem o piso térmico no menor valor de cada mês, as "
        f"duas dos cinco anos até {BASE} (ver `docs/estimacao/despacho.md`). {pct} é a "
        f"afluência média de 2013 a {BASE}. O gás térmico do ano base passa de "
        f"{_n(termico_pde, 1)} (PDE) para {_n(termico, 1)} milhões de m³/d (BEN), com a mesma "
        "demanda total. **Nada disto está na projeção.**",
        "",
    ]
    for (v, s), (rot, div, casas) in SAIDAS.items():
        L += [f"| {rot} | {' | '.join(map(str, ANOS))} |", "|---|" + "---:|" * len(ANOS)]
        for nome, e in versoes.items():
            cel = " | ".join(_n(max(e[v, s, x], 0.0) / div, casas) for x in ANOS)
            L.append(f"| {nome} | {cel} |")
        L.append("")
    (RAIZ / "docs/estimacao/despacho_projecao.md").write_text("\n".join(L), "utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
