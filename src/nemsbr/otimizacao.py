"""Resolução dos problemas lineares do NEMS-BR (Pyomo + HiGHS)."""

from __future__ import annotations


def _simbolo_linha(nome: str) -> str:
    import re

    achado = re.fullmatch(r"[cr]_[lue]_(.*)_", nome)
    return achado.group(1) if achado else nome


_HIGHS = None


def _instancia():
    """Uma instância do HiGHS reaproveitada entre resoluções: criar uma nova a cada problema
    custa caro (o construtor do highspy liga callbacks), sobretudo no navegador."""
    global _HIGHS
    import highspy

    if _HIGHS is None:
        _HIGHS = highspy.Highs()
        _HIGHS.setOptionValue("output_flag", False)
    return _HIGHS


def resolver_highs(m) -> tuple[dict[str, float], dict[str, float]]:
    """Resolve um modelo Pyomo com o HiGHS (highspy) via arquivo MPS.

    A interface direta do Pyomo com o HiGHS captura a saída do solver com threads, que não
    existem no navegador (Pyodide). Escrever o MPS e chamar o highspy funciona nos dois
    ambientes e dá o mesmo resultado. Devolve valores das variáveis e duais das restrições,
    pelos nomes do Pyomo (sinal do dual: variação do objetivo por unidade a mais no lado
    direito, como no Pyomo).
    """
    import os
    import tempfile

    import highspy

    with tempfile.TemporaryDirectory() as pasta:
        arq = os.path.join(pasta, "modelo.mps")
        _, id_mapa = m.write(arq, io_options={"symbolic_solver_labels": True})
        mapa = m.solutions.symbol_map[id_mapa]
        h = _instancia()
        h.readModel(arq)
        h.run()
        if h.getModelStatus() != highspy.HighsModelStatus.kOptimal:
            raise RuntimeError(
                f"problema linear sem solução ótima ({h.modelStatusToString(h.getModelStatus())})"
            )
        sol, lp = h.getSolution(), h.getLp()
        valores = dict(zip(lp.col_names_, sol.col_value, strict=True))
        duais = dict(zip(lp.row_names_, sol.row_dual, strict=True))
    nomes = {simbolo: comp.name for simbolo, comp in mapa.bySymbol.items()}
    valores = {nomes.get(k, k): x for k, x in valores.items()}
    # no MPS, as linhas ganham prefixo e sufixo pelo tipo (ex.: c_e_balanco(glp)_)
    duais = {nomes.get(_simbolo_linha(k), k): x for k, x in duais.items()}
    return valores, duais
