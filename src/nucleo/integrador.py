"""Integrador: laço Gauss-Seidel ano a ano, com relaxação e critério de convergência.

Para cada ano, roda os módulos na ordem configurada, gravando no barramento depois de
cada um (Gauss-Seidel). Repete até a maior variação relativa entre duas iterações ficar
abaixo da tolerância. A variação de cada chave é |x_k - x_{k-1}| / max(|x_{k-1}|, piso),
com o piso definido por variável no registro.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from .barramento import Barramento
from .modulo import Modulo, VisaoEstado


@dataclass
class ConfigConvergencia:
    tolerancia: float = 1e-3  # 0,1% (tolerância do plano)
    max_iteracoes: int = 50
    relaxacao: dict[str, float] = field(default_factory=dict)  # variável -> lambda


@dataclass
class StatusAno:
    ano: int
    iteracoes: int
    convergiu: bool
    variacao_max: float
    variavel_mais_lenta: str | None


class ErroConvergencia(RuntimeError):
    pass


class Integrador:
    def __init__(self, barramento: Barramento, modulos: list[Modulo], config: ConfigConvergencia):
        self.bar = barramento
        self.modulos = modulos
        self.cfg = config
        for var, lam in config.relaxacao.items():
            barramento.registro.variavel(var)
            if not 0 < lam <= 1:
                raise ValueError(f"relaxação de {var} precisa estar em (0, 1]: {lam}")

    def rodar(self, anos: list[int]) -> list[StatusAno]:
        for m in self.modulos:
            m.preparar(anos)
        return [self._rodar_ano(ano) for ano in anos]

    def _rodar_ano(self, ano: int) -> StatusAno:
        """Itera o ano até convergir.

        A convergência é medida no resíduo do ponto fixo: a saída BRUTA de cada módulo
        (antes da relaxação) contra o valor da iteração anterior. Medir depois da relaxação
        esconderia o resíduo, que ficaria multiplicado por lambda.
        """
        anterior: dict | None = None
        variacao, lenta = float("inf"), None
        for it in range(1, self.cfg.max_iteracoes + 1):
            bruto: dict = {}
            for modulo in self.modulos:
                visao = VisaoEstado(self.bar, modulo.contrato, ano)
                saida = modulo.rodar(visao, ano)
                saida = modulo.contrato.validar_saida(saida, ano, self.bar.registro)
                for v, r, s, a, x in saida.itertuples(index=False, name=None):
                    bruto[(v, r, s, int(a))] = float(x)
                if anterior is not None:
                    saida = self._relaxar(saida, anterior)
                self.bar.gravar(saida, iteracao=it, modulo=modulo.nome)
            if anterior is not None:
                variacao, lenta = self._variacao(anterior, bruto)
                if variacao <= self.cfg.tolerancia:
                    return StatusAno(ano, it, True, variacao, lenta)
            anterior = self.bar.valores_do_ano(ano)
        return StatusAno(ano, self.cfg.max_iteracoes, False, variacao, lenta)

    def _relaxar(self, saida: pd.DataFrame, anterior: dict) -> pd.DataFrame:
        if not self.cfg.relaxacao:
            return saida
        saida = saida.copy()
        for i, (v, r, s, a) in enumerate(
            saida[["variavel", "regiao", "setor", "ano"]].itertuples(index=False, name=None)
        ):
            lam = self.cfg.relaxacao.get(v)
            chave = (v, r, s, int(a))
            if lam is not None and chave in anterior:
                novo = saida.iloc[i, saida.columns.get_loc("valor")]
                saida.iloc[i, saida.columns.get_loc("valor")] = (
                    lam * novo + (1 - lam) * anterior[chave]
                )
        return saida

    def _variacao(self, anterior: dict, atual: dict) -> tuple[float, str | None]:
        pior, var_pior = 0.0, None
        for chave, x in atual.items():
            if chave not in anterior:
                return float("inf"), chave[0]
            piso = self.bar.registro.variavel(chave[0]).piso
            d = abs(x - anterior[chave]) / max(abs(anterior[chave]), piso)
            if d > pior:
                pior, var_pior = d, chave[0]
        return pior, var_pior
