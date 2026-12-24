"""Quanto a afluência e as correções do despacho pesam na projeção (fase 5, etapa 3).

Roda a fase 4 até 2050 na referência, com a afluência na MLT e sem as correções adotadas depois do
teste retroativo (água não usada, piso fora do mérito, gás em degraus, valor da água e gás térmico
do BEN). Não muda nenhum
arquivo do modelo. Grava docs/estimacao/despacho_projecao.md.

    python scripts/sensibilidade_despacho.py
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from comparar_refino import _n  # noqa: E402

from nucleo.rodada import Rodada  # noqa: E402

BASE, FIM = 2025, 2050
ANOS = (2026, 2030, 2035, 2040, 2050)
SAIDAS = {
    ("eletricidade_geracao", "hidro"): ("hidráulica, GW médios", 1e3, 1),
    ("eletricidade_geracao", "gas"): ("térmica a gás, GW médios", 1e3, 1),
    ("eletricidade_geracao", "vertimento"): ("água vertida e corte, GW médios", 1e3, 1),
    ("eletricidade_cmo", "total"): ("CMO, R$ de 2025/MWh", 1, 0),
    ("gas_demanda", "total"): ("demanda de gás, milhões m³/d", 1, 1),
    ("gas_oferta", "gnl"): ("GNL importado, milhões m³/d", 1, 1),
    ("gas_oferta", "deficit"): ("gás que falta, milhões m³/d", 1, 1),
}


def _parametros(nome: str) -> dict:
    return yaml.safe_load((RAIZ / f"dados/parametros/{nome}.yaml").read_text("utf-8"))


def anterior() -> dict[str, dict]:
    """As calibrações sem as correções: toda a água, piso de 2025, um custo só para o gás,
    reservatório devolvido no fim do ano e gás térmico do PDE."""
    ele, dem = _parametros("calibracao_eletricidade"), _parametros("calibracao_demandas")
    for c in ele["subsistemas"].values():
        for k in ("aproveitamento_ena", "piso_termico", "degraus_gas", "observado"):
            del c[k]
    del ele["valor_agua"]
    lig = dem["ligacoes"]
    lig["gas_termico_ano_base"] = lig["gas_termico_pde_ano_base"]
    lig["gas_nao_termico_ano_base"] = (
        lig["gas_demanda_mercado_ano_base"] - lig["gas_termico_ano_base"]
    )
    return {"eletricidade": ele, "consolidacao": dem}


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
    versoes = {
        "projeção": rodar({}, "recente"),
        "projeção, afluência na MLT": rodar({}, "mlt"),
        "sem as correções": rodar(anterior(), "recente"),
        "sem as correções, afluência na MLT (até 23/12/2026)": rodar(anterior(), "mlt"),
    }
    L = [
        "# O despacho na projeção (gerado)",
        "",
        "Gerado por `scripts/sensibilidade_despacho.py`. Fase 4 até 2050, com o Brent de "
        "referência. As correções descontam da afluência a água não usada, põem como piso térmico "
        "o que roda fora da ordem de mérito, dão ao gás até quatro custos por subsistema e um "
        "valor à água guardada (`docs/estimacao/despacho.md`) e partem do gás térmico do BEN. A "
        "afluência da projeção é a média desde 2013; em 2026, a medida pelo ONS.",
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
