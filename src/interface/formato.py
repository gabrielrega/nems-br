"""Formatação de números e tabelas HTML da interface (vírgula decimal)."""

from __future__ import annotations

import math

from shiny import ui


def casas(x: float | None, n: int = 1) -> str:
    """'1.234,5', com número fixo de casas."""
    if x is None or not math.isfinite(x):
        return "–"
    txt = f"{x:,.{n}f}".translate(str.maketrans(",.", ".,")).replace("-", "−")
    return txt[1:] if txt.startswith("−") and not txt.strip("−0.,") else txt


def num(x: float | None) -> str:
    if x is None:
        return "—"
    if x == 0:
        return "0"
    if abs(x) >= 1e9:
        txt = f"{x:.3e}"
    elif abs(x) >= 1000:
        txt = f"{x:,.0f}"
    else:
        txt = f"{x:.4g}"
    return txt.translate(str.maketrans(",.", ".,"))


def pct(x: float) -> str:
    if x == 0:
        return "0%"
    p = x * 100
    if p >= 10:
        txt = f"{p:.0f}"
    elif p >= 0.001:
        txt = f"{p:.2g}"
    else:
        txt = f"{p:.1e}"
    return txt.replace(".", ",") + "%"


def tabela_html(
    colunas: list[str],
    linhas: list[list],
    numericas: set[int],
    classes: list[str | None] | None = None,
    alta: bool = False,
) -> ui.Tag:
    """Tabela compacta. `classes`: classe CSS de cada linha; `alta`: sem limite de altura."""
    cab = ui.tags.tr(
        *[ui.tags.th(c, class_="num" if k in numericas else None) for k, c in enumerate(colunas)]
    )
    classes = classes or [None] * len(linhas)
    corpo = [
        ui.tags.tr(
            *[ui.tags.td(v, class_="num" if k in numericas else None) for k, v in enumerate(lin)],
            class_=cl,
        )
        for lin, cl in zip(linhas, classes, strict=True)
    ]
    return ui.div(
        ui.tags.table(ui.tags.thead(cab), ui.tags.tbody(*corpo), class_="table table-sm"),
        class_="nems-tabela" + (" alta" if alta else ""),
    )
