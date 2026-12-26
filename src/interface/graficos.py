"""Gráficos interativos da interface: o Python monta a descrição e estatico/nems.js desenha.

Sem biblioteca externa e sem internet. Cada gráfico tem leitura com o mouse ou o teclado, tabela
dos valores e saída em CSV e PNG.
"""

from __future__ import annotations

import json
import math
from collections.abc import Sequence

import pandas as pd
from shiny import ui

# ordem fixa, validada para daltonismo entre vizinhas
CORES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
COR_OUTROS = "#a7b2b7"


def _limpo(v) -> float | None:
    return None if v is None or not math.isfinite(v) else float(f"{v:.7g}")


COR_OBSERVADO = "#16232b"


def serie(nome: str, valores: pd.Series, anos: Sequence[int], cor: str) -> dict:
    return {"nome": nome, "cor": cor, "v": [_limpo(x) for x in valores.reindex(anos).tolist()]}


def grafico(
    titulo: str,
    unidade: str,
    anos: Sequence[int],
    series: list[dict],
    *,
    tipo: str = "linhas",
    casas: int = 1,
    altura: int = 210,
    ymax: float | None = None,
    nota: str = "",
    legenda: bool = True,
    marca_ano: bool = True,
    eixo_x: str = "ano",
    arquivo: str | None = None,
    ver_unidade: bool = True,
    corte: int | None = None,
) -> ui.Tag:
    """`tipo`: linhas, areas (empilhadas) ou barras. `ymax`: escala comum entre painéis.
    `corte`: último ano observado; o gráfico marca a passagem para a projeção.
    `ver_unidade`: falso quando a unidade já está no título do grupo."""
    spec = {
        "titulo": titulo,
        "unidade": unidade,
        "anos": [int(a) for a in anos],
        "series": series,
        "tipo": tipo,
        "casas": casas,
        "altura": altura,
        "ymax": ymax,
        "marca": marca_ano,
        "eixo": eixo_x,
        "corte": corte,
        "arquivo": arquivo or titulo,
    }
    leg = None
    if legenda and len(series) > 1:
        leg = ui.div(
            *[
                ui.span(ui.tags.i(style=f"background:{s['cor']}"), s["nome"], class_="g-item")
                for s in series
            ],
            class_="g-legenda",
        )
    return ui.tags.figure(
        ui.tags.figcaption(
            ui.span(
                titulo,
                class_="g-titulo",
            ),
            ui.span(unidade, class_="g-unidade") if ver_unidade else None,
        ),
        leg,
        ui.div(class_="g-area", style=f"height:{altura}px"),
        ui.p(nota, class_="g-nota") if nota else None,
        class_="g",
        **{"data-spec": json.dumps(spec, ensure_ascii=False)},
    )


def faisca(series: list[tuple[str, list[float | None]]]) -> ui.Tag:
    """Linha em miniatura, uma por cenário, na mesma escala."""
    larg, alt, m = 108, 28, 3
    todos = [v for _, vs in series for v in vs if v is not None and math.isfinite(v)]
    if not todos:
        return ui.span()
    lo, hi = min(todos), max(todos)
    amp = hi - lo
    if amp <= 1e-9 * max(abs(hi), 1):
        lo, amp = lo - 1, 2
    partes = []
    for cor, vs in reversed(series):  # a base por cima
        n = max(len(vs) - 1, 1)
        pts = [
            f"{m + (larg - 2 * m) * k / n:.1f},{alt - m - (alt - 2 * m) * (v - lo) / amp:.1f}"
            for k, v in enumerate(vs)
            if v is not None and math.isfinite(v)
        ]
        partes.append(
            f'<polyline points="{" ".join(pts)}" fill="none" stroke="{cor}" stroke-width="1.6" '
            'stroke-linejoin="round" stroke-linecap="round"/>'
        )
    return ui.HTML(
        f'<svg class="faisca" viewBox="0 0 {larg} {alt}" width="{larg}" height="{alt}" '
        f'aria-hidden="true">{"".join(partes)}</svg>'
    )
