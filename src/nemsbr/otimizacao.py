"""Resolução dos problemas lineares do NEMS-BR e do WHAM (Pyomo + HiGHS).

`Problema` traduz um modelo Pyomo para o HiGHS uma vez e passa a matriz pela memória, sem arquivo.
Se o modelo usa parâmetros mutáveis (`pyo.Param(mutable=True)`), dá para mudar os números e resolver
de novo: só o que depende deles é recalculado. Com `quente`, a busca parte da base ótima anterior.
"""

from __future__ import annotations

import numpy as np

_HIGHS = None


def _instancia():
    """Uma instância do HiGHS reaproveitada entre resoluções: criar uma nova a cada problema
    custa caro (o construtor do highspy liga callbacks)."""
    global _HIGHS
    import highspy

    if _HIGHS is None:
        _HIGHS = highspy.Highs()
        _HIGHS.setOptionValue("output_flag", False)
    return _HIGHS


class _Vetor:
    """Números do problema: os fixos e os que são expressões dos parâmetros mutáveis."""

    def __init__(self, itens: list):
        self.valores = np.empty(len(itens))
        self.moveis = []
        for i, x in enumerate(itens):
            if type(x) in (float, int):
                self.valores[i] = x
            elif x.__class__.__module__.startswith("numpy"):
                self.valores[i] = float(x)
            else:
                self.moveis.append((i, x))
        self.atualizar()

    def atualizar(self) -> None:
        from pyomo.environ import value

        for i, x in self.moveis:
            self.valores[i] = value(x)


class Problema:
    """Um modelo Pyomo linear traduzido para o HiGHS.

    Linhas e colunas ficam na ordem de declaração (índices ordenados), a mesma que o arquivo MPS
    do Pyomo usava: com mais de uma solução de mesmo custo, a ordem decide qual delas sai.
    Variáveis que não aparecem no problema ficam de fora.

    `quente`: a partir da segunda resolução, começa da base ótima da anterior. É bem mais rápido,
    com o mesmo custo ótimo, mas, se houver empate, a solução depende das resoluções anteriores.
    """

    def __init__(self, m, quente: bool = False):
        import pyomo.environ as pyo
        from pyomo.core.base import SortComponents
        from pyomo.repn import generate_standard_repn

        ordem = SortComponents.indices
        coluna = {id(v): j for j, v in enumerate(m.component_data_objects(pyo.Var, sort=ordem))}
        (objetivo,) = m.component_data_objects(pyo.Objective, active=True)
        if not objetivo.is_minimizing():
            raise ValueError("o problema precisa ser de minimização")
        repr_obj = generate_standard_repn(objetivo.expr, compute_values=False)
        self._linear(repr_obj, objetivo)
        custo = [0.0] * len(coluna)
        usada = np.zeros(len(coluna), dtype=bool)
        for v, c in zip(repr_obj.linear_vars, repr_obj.linear_coefs, strict=True):
            custo[coluna[id(v)]] = c
            usada[coluna[id(v)]] = True

        linhas, colunas, coefs, baixo, alto, self._restricoes = [], [], [], [], [], []
        for c in m.component_data_objects(pyo.Constraint, active=True, sort=ordem):
            r = generate_standard_repn(c.body, compute_values=False)
            self._linear(r, c)
            i = len(self._restricoes)
            self._restricoes.append(c)
            for v, x in zip(r.linear_vars, r.linear_coefs, strict=True):
                linhas.append(i)
                colunas.append(coluna[id(v)])
                coefs.append(x)
            baixo.append(-np.inf if c.lower is None else c.lower - r.constant)
            alto.append(np.inf if c.upper is None else c.upper - r.constant)

        linhas, colunas = np.array(linhas, dtype=int), np.array(colunas, dtype=int)
        usada[colunas] = True
        nova = np.cumsum(usada) - 1  # posição da coluna sem as variáveis que não aparecem
        ficam = [
            v
            for v, u in zip(m.component_data_objects(pyo.Var, sort=ordem), usada, strict=True)
            if u
        ]
        self._variaveis = ficam
        self._posicao = {id(v): j for j, v in enumerate(ficam)}
        self.modelo = m
        self._custo = _Vetor([x for x, u in zip(custo, usada, strict=True) if u])
        self._constante = _Vetor([repr_obj.constant])
        self._coefs = _Vetor(coefs)
        self._baixo, self._alto = _Vetor(baixo), _Vetor(alto)
        self._var_baixo = _Vetor([-np.inf if v.lower is None else v.lower for v in ficam])
        self._var_alto = _Vetor([np.inf if v.upper is None else v.upper for v in ficam])
        # matriz por colunas
        colunas = nova[colunas]
        self._ordem = np.lexsort((linhas, colunas))
        self._indices = linhas[self._ordem]
        self._inicio = np.concatenate(
            [[0], np.cumsum(np.bincount(colunas, minlength=len(ficam)))]
        ).astype(int)
        self._quente, self._base = quente, None

    @staticmethod
    def _linear(r, onde) -> None:
        if r.quadratic_vars or r.nonlinear_expr is not None:
            raise ValueError(f"{onde.name} não é linear")

    def atualizar(self) -> None:
        """Relê os parâmetros mutáveis do modelo."""
        for v in (
            self._custo,
            self._constante,
            self._coefs,
            self._baixo,
            self._alto,
            self._var_baixo,
            self._var_alto,
        ):
            v.atualizar()

    def lp(self):
        import highspy

        lp = highspy.HighsLp()
        lp.num_col_, lp.num_row_ = len(self._variaveis), len(self._restricoes)
        lp.col_cost_ = self._custo.valores
        lp.offset_ = float(self._constante.valores[0])
        lp.col_lower_, lp.col_upper_ = self._var_baixo.valores, self._var_alto.valores
        lp.row_lower_, lp.row_upper_ = self._baixo.valores, self._alto.valores
        lp.a_matrix_.format_ = highspy.MatrixFormat.kColwise
        lp.a_matrix_.num_col_, lp.a_matrix_.num_row_ = lp.num_col_, lp.num_row_
        lp.a_matrix_.start_ = self._inicio
        lp.a_matrix_.index_ = self._indices
        lp.a_matrix_.value_ = self._coefs.valores[self._ordem]
        return lp

    def posicoes(self, variaveis) -> np.ndarray:
        """Onde cada variável está no vetor que `otimo` devolve; as que ficaram de fora do
        problema apontam para o zero do fim."""
        return np.array([self._posicao.get(id(v), -1) for v in variaveis], dtype=int)

    def otimo(self) -> tuple[np.ndarray, np.ndarray]:
        """Valores das variáveis (com um zero no fim, ver `posicoes`) e duais das restrições."""
        import highspy

        h = _instancia()
        if h.passModel(self.lp()) == highspy.HighsStatus.kError:
            raise RuntimeError("o HiGHS recusou o problema linear")
        if self._base is not None:
            h.setBasis(self._base)
        h.run()
        if h.getModelStatus() != highspy.HighsModelStatus.kOptimal:
            raise RuntimeError(
                f"problema linear sem solução ótima ({h.modelStatusToString(h.getModelStatus())})"
            )
        if self._quente:
            self._base = h.getBasis()
        sol = h.getSolution()
        return np.append(sol.col_value, 0.0), np.array(sol.row_dual)

    def resolver(self) -> tuple[dict[str, float], dict[str, float]]:
        """Como `otimo`, pelos nomes do Pyomo (sinal do dual: variação do objetivo por unidade a
        mais no lado direito, como no Pyomo)."""
        x, y = self.otimo()
        return (
            {v.name: float(a) for v, a in zip(self._variaveis, x[:-1], strict=True)},
            {c.name: float(a) for c, a in zip(self._restricoes, y, strict=True)},
        )


def resolver_highs(m) -> tuple[dict[str, float], dict[str, float]]:
    """Resolve um modelo Pyomo uma vez, sem partir de solução anterior (ver `Problema`)."""
    return Problema(m).resolver()
