"""Potência existente e contratada do SIN por ano (fase 5): listas da ANEEL, do ONS e dos leilões.

Usado por calibrar_expansao.py, calibrar_renovaveis.py e avaliar_contratadas.py. Requer
dados/base/aneel/usinas.parquet (scripts/montar_base_usinas.py) e reserva_capacidade.csv.

Regras para as térmicas a gás, carvão e óleo:
- até 2026 conta tudo o que o ONS despacha;
- de 2027 em diante, a usina com contrato de energia conta inteira, e a que só tem reserva de
  capacidade, pela potência contratada, já antes do início (não vai fechar para reabrir);
- o gás sem contrato fica à disposição da ECP, que paga só O&M e encargos; o óleo sem contrato sai;
- todo contrato acaba no prazo, e aí a usina a gás fica à disposição da ECP. As unidades novas das
  hidrelétricas continuam.
A potência é a firme, já descontada das paradas; `equivalente` a divide pela disponibilidade.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

ANO_BASE, CORRENTE = 2025, 2026
ANOS = list(range(ANO_BASE, 2051))
TERMICAS = ("gas", "carvao", "oleo")
FONTE_RESERVA = {"gas_inflexivel": "gas", "biodiesel": "oleo"}
FICA = pd.Timestamp("2100-01-01")


def ler(raiz: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(usinas, contratos de reserva com `inicio` já na data prevista pela ANEEL e `fim`)."""
    u = pd.read_parquet(raiz / "dados/base/aneel/usinas.parquet")
    r = pd.read_csv(raiz / "dados/base/aneel/reserva_capacidade.csv", parse_dates=["inicio"])
    r["nucleo"] = r.nucleo_ceg
    r["fim"] = [
        i + pd.DateOffset(years=int(p)) for i, p in zip(r.inicio, r.prazo_anos, strict=True)
    ]
    previsto = u[u.origem == "obra"].groupby("nucleo").inicio.max()
    r["inicio"] = r.inicio.combine(
        r.nucleo.map(previsto), lambda a, b: a if pd.isna(b) else max(a, b)
    )
    r["fonte_firme"] = r.fonte.replace(FONTE_RESERVA)
    return u, r


def fracao(inicio: pd.Timestamp, fim: pd.Timestamp, ano: int) -> float:
    """Parte do ano entre as duas datas."""
    a, b = pd.Timestamp(ano, 1, 1), pd.Timestamp(ano + 1, 1, 1)
    ini = a if pd.isna(inicio) else max(a, inicio)
    return max(0.0, (min(b, FICA if pd.isna(fim) else fim) - ini) / (b - a))


def termicas(u: pd.DataFrame, r: pd.DataFrame, disp: dict[str, float]) -> pd.DataFrame:
    """MW firmes por ano: colunas gas, carvao e oleo (contratadas), gas_livre (sem contrato) e
    gas_inflexivel (potência das térmicas da lei com contrato)."""
    ons = u[(u.origem == "termica") & u.fonte.isin(TERMICAS)]
    out = pd.DataFrame(0.0, index=ANOS, columns=[*TERMICAS, "gas_livre", "gas_inflexivel"])
    for x in ons.itertuples():
        firme = x.mw * disp[x.fonte]
        meus = r[r.nucleo == x.nucleo]
        for a in ANOS:
            existe = fracao(x.inicio, FICA, a)
            energia = fracao(x.inicio, x.fim, a) if pd.notna(x.fim) else 0.0
            if a <= CORRENTE:
                contratada = firme * existe
            else:
                reserva = sum(c.mw_contratado * fracao(pd.NaT, c.fim, a) for c in meus.itertuples())
                contratada = firme * energia + min(firme, reserva) * (1 - energia)
            out.loc[a, x.fonte] += contratada
            if x.fonte == "gas":
                out.loc[a, "gas_livre"] += firme * existe - contratada
    instalada = ons.groupby("nucleo").mw.sum()
    for c in r[r.fonte_firme.isin(TERMICAS)].itertuples():
        # usina nova, ou a parte que falta de uma que já entrou
        falta = max(0.0, c.mw_contratado - instalada.get(c.nucleo, 0.0))
        for a in ANOS:
            out.loc[a, c.fonte_firme] += falta * fracao(c.inicio, c.fim, a)
            if c.fonte_firme == "gas":
                out.loc[a, "gas_livre"] += falta * fracao(c.fim, FICA, a)
            if c.fonte == "gas_inflexivel":
                out.loc[a, "gas_inflexivel"] += c.mw_contratado * fracao(c.inicio, c.fim, a)
    # projetos com obra e sem reserva de capacidade
    leiloes = set(r.leilao)
    for x in u[(u.origem == "obra") & (u.fonte == "gas") & ~u.leilao.isin(leiloes)].itertuples():
        for a in ANOS:
            out.loc[a, "gas"] += x.mw * disp["gas"] * fracao(x.inicio, FICA, a)
    return out


def potencia_extra(r: pd.DataFrame) -> pd.DataFrame:
    """MW firmes por ano das baterias e das ampliações de hidrelétricas contratadas."""
    out = pd.DataFrame(0.0, index=ANOS, columns=["bateria", "hidro"])
    for c in r[r.fonte.isin(out.columns)].itertuples():
        fim = c.fim if c.fonte == "bateria" else FICA
        for a in ANOS:
            out.loc[a, c.fonte] += c.mw_contratado * fracao(c.inicio, fim, a)
    return out


def renovaveis(u: pd.DataFrame, r: pd.DataFrame) -> pd.DataFrame:
    """MW instalados em média no ano: eolica, solar (usinas), hidro, pch e biomassa."""
    t = u[u.fonte.isin(["eolica", "solar", "hidro", "pch", "biomassa"])]
    t = t[~t.leilao.isin(set(r.leilao))]  # as ampliações dão potência, e não energia
    a_partir = t.inicio.fillna(pd.Timestamp(2000, 1, 1))
    out = {}
    for a in ANOS:
        ini, fim = pd.Timestamp(a, 1, 1), pd.Timestamp(a + 1, 1, 1)
        parte = ((fim - a_partir.clip(lower=ini)) / (fim - ini)).clip(lower=0.0)
        out[a] = (t.mw * parte).groupby(t.fonte).sum()
    return pd.DataFrame(out).T


def receita_reserva(u: pd.DataFrame, r: pd.DataFrame, ipca: pd.Series) -> pd.Series:
    """Receita fixa anual dos contratos de reserva que não existiam em 2025, em R$ milhões de 2025.
    Fora: usinas que já recebiam por contrato de leilão em 2025 (o contrato novo substitui o antigo,
    que está no custo da energia daquele ano) e a energia de reserva da Lei 14.182, cuja geração já
    paga o custo variável do gás. `ipca`: índice mensal por data."""
    pagas = set(u[(u.origem == "termica") & u.regulado].nucleo)
    base = ipca[ipca.index.year == ANO_BASE].mean()
    leilao = {"11/2021": "2021-12", "02/2026": "2026-03", "03/2026": "2026-03"}
    out = pd.Series(0.0, index=ANOS)
    for c in r.itertuples():
        if c.nucleo in pagas or c.fonte == "gas_inflexivel" or c.inicio.year <= ANO_BASE:
            continue
        mes = pd.Timestamp(leilao.get(c.leilao, "2026-12"))
        fator = base / ipca[ipca.index <= mes].iloc[-1]
        for a in ANOS:
            out[a] += c.mw_contratado * c.receita_fixa * fator * fracao(c.inicio, c.fim, a) / 1e6
    return out
