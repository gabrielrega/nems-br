"""Integrador: laço Gauss-Seidel ano a ano, com relaxação e critério de convergência.

Para cada ano, roda os módulos na ordem configurada, gravando no barramento depois de
cada um (Gauss-Seidel). Repete até a maior variação relativa entre duas iterações ficar
abaixo da tolerância. A variação de cada chave é |x_k - x_{k-1}| / max(|x_{k-1}|, piso),
com o piso definido por variável no registro.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import dataclass, field

from .barramento import Barramento
from .modulo import Modulo, VisaoEstado


@dataclass
class ConfigConvergencia:
    tolerancia: float = 1e-3  # 0,1% (tolerância do plano)
    max_iteracoes: int = 50
    relaxacao: dict[str, float] = field(default_factory=dict)  # variável -> lambda
    # "fixa": x ← λ·g(x) + (1 − λ)·x. "secante": λ de cada chave relaxada vem da inclinação
    # estimada nas duas últimas iterações (método da secante no resíduo g(x) − x), entre
    # LAMBDA_MIN e 1; λ fixo na primeira vez e quando a inclinação não é confiável.
    aceleracao: str = "fixa"


LAMBDA_MIN = 0.05


@dataclass
class StatusAno:
    ano: int
    iteracoes: int
    convergiu: bool
    variacao_max: float
    variavel_mais_lenta: str | None


@dataclass
class Detalhe:
    """O que um módulo fez num passo, para a execução passo a passo.

    leituras: (variável, região, setor, ano, valor, iteração, módulo) de cada consulta,
      com a iteração e o módulo da última gravação daquela chave (None se não havia valor);
    bruto: linhas (variável, região, setor, ano, valor) que o módulo devolveu;
    gravado: as mesmas linhas depois da relaxação, como foram para o barramento;
    anterior: valor de cada chave gravada no fim da iteração anterior (vazio na primeira);
    lambdas: λ da relaxação de cada chave relaxada.
    """

    leituras: list[tuple]
    bruto: list[tuple]
    gravado: list[tuple]
    anterior: dict
    lambdas: dict


@dataclass
class Evento:
    """O que o integrador acabou de fazer, para quem acompanha a rodada.

    tipo "modulo": o módulo `modulo` (posição `indice` de `total`) rodou e gravou;
      `detalhe` traz o que ele leu e gravou, quando o integrador foi pedido a detalhar;
    tipo "iteracao": a iteração terminou, com a maior `variacao` (None na primeira);
    tipo "ano": o ano terminou; `status` traz o resultado.
    """

    tipo: str
    ano: int
    iteracao: int
    modulo: str | None = None
    indice: int | None = None
    total: int | None = None
    variacao: float | None = None
    variavel_mais_lenta: str | None = None
    status: StatusAno | None = None
    detalhe: Detalhe | None = None


class ErroConvergencia(RuntimeError):
    pass


Detalhar = bool | Callable[[int, int, str], bool]


class Integrador:
    """`detalhar`: False (padrão), True, ou uma função (ano, iteração, módulo) -> bool que
    diz em quais passos o evento do módulo deve trazer o `Detalhe`. Os resultados não
    mudam; só o custo de anotar as leituras."""

    def __init__(
        self,
        barramento: Barramento,
        modulos: list[Modulo],
        config: ConfigConvergencia,
        detalhar: Detalhar = False,
    ):
        self.bar = barramento
        self.modulos = modulos
        self.cfg = config
        self.detalhar = detalhar
        for var, lam in config.relaxacao.items():
            barramento.registro.variavel(var)
            if not 0 < lam <= 1:
                raise ValueError(f"relaxação de {var} precisa estar em (0, 1]: {lam}")
        if config.aceleracao not in ("fixa", "secante"):
            raise ValueError(f"aceleração desconhecida: {config.aceleracao}")
        self._secante: dict = {}  # chave -> (x usado, resíduo) da iteração anterior

    def rodar(self, anos: list[int]) -> list[StatusAno]:
        return [ev.status for ev in self.passos(anos) if ev.tipo == "ano"]

    def passos(self, anos: list[int]) -> Iterator[Evento]:
        """Roda como `rodar`, mas devolve um evento a cada módulo, iteração e ano."""
        for m in self.modulos:
            m.preparar(anos)
        for ano in anos:
            yield from self._rodar_ano(ano)

    def _rodar_ano(self, ano: int) -> Iterator[Evento]:
        """Itera o ano até convergir.

        A convergência é medida no resíduo do ponto fixo: a saída BRUTA de cada módulo
        (antes da relaxação) contra o valor da iteração anterior. Medir depois da relaxação
        esconderia o resíduo, que ficaria multiplicado por lambda.
        """
        anterior: dict | None = None
        variacao, lenta = float("inf"), None
        self._secante = {}
        total = len(self.modulos)
        for it in range(1, self.cfg.max_iteracoes + 1):
            bruto: dict = {}
            for k, modulo in enumerate(self.modulos):
                det = self._quer_detalhe(ano, it, modulo.nome)
                leituras = [] if det else None
                visao = VisaoEstado(self.bar, modulo.contrato, ano, leituras)
                saida = modulo.rodar(visao, ano)
                linhas = modulo.contrato.validar_linhas(saida, ano, self.bar.registro)
                saida_bruta = linhas
                for v, r, s, a, x in linhas:
                    bruto[(v, r, s, a)] = x
                lambdas: dict | None = {} if det else None
                if anterior is not None:
                    linhas = self._relaxar(linhas, anterior, lambdas)
                self.bar.gravar_linhas(linhas, iteracao=it, modulo=modulo.nome)
                detalhe = None
                if det:
                    chaves = [(v, r, s, a) for v, r, s, a, _ in saida_bruta]
                    detalhe = Detalhe(
                        leituras,
                        list(saida_bruta),
                        list(linhas),
                        {c: anterior[c] for c in chaves if c in anterior} if anterior else {},
                        lambdas,
                    )
                yield Evento("modulo", ano, it, modulo.nome, k, total, detalhe=detalhe)
            if anterior is not None:
                variacao, lenta = self._variacao(anterior, bruto)
                yield Evento("iteracao", ano, it, variacao=variacao, variavel_mais_lenta=lenta)
                if variacao <= self.cfg.tolerancia:
                    st = StatusAno(ano, it, True, variacao, lenta)
                    yield Evento("ano", ano, it, variacao=variacao, status=st)
                    return
            else:
                yield Evento("iteracao", ano, it)
            anterior = self.bar.valores_do_ano(ano)
        st = StatusAno(ano, self.cfg.max_iteracoes, False, variacao, lenta)
        yield Evento("ano", ano, self.cfg.max_iteracoes, variacao=variacao, status=st)

    def _quer_detalhe(self, ano: int, iteracao: int, modulo: str) -> bool:
        d = self.detalhar
        return bool(d(ano, iteracao, modulo)) if callable(d) else bool(d)

    def _relaxar(
        self, linhas: list[tuple], anterior: dict, lambdas: dict | None = None
    ) -> list[tuple]:
        if not self.cfg.relaxacao:
            return linhas
        out = []
        for v, r, s, a, g in linhas:
            lam = self.cfg.relaxacao.get(v)
            chave = (v, r, s, a)
            if lam is not None and chave in anterior:
                x = anterior[chave]  # valor usado nesta iteração
                if self.cfg.aceleracao == "secante":
                    lam = self._lambda_secante(chave, x, g - x, lam)
                if lambdas is not None:
                    lambdas[chave] = lam
                g = lam * g + (1 - lam) * x
            out.append((v, r, s, a, g))
        return out

    def _lambda_secante(self, chave, x: float, residuo: float, lam_fixo: float) -> float:
        """Passo da secante no resíduo r(x) = g(x) − x: x ← x + λ·r, com
        λ = −Δx / Δr. Cai no λ fixo sem par anterior ou com inclinação não confiável."""
        ant = self._secante.get(chave)
        self._secante[chave] = (x, residuo)
        if ant is None:
            return lam_fixo
        dx, dr = x - ant[0], residuo - ant[1]
        if dx == 0 or dr == 0 or abs(dr) < 1e-12 * max(abs(x), 1.0):
            return lam_fixo
        lam = -dx / dr
        if not lam > 0:  # resíduo crescendo com x: a secante não ajuda
            return lam_fixo
        return min(max(lam, LAMBDA_MIN), 1.0)

    def _variacao(self, anterior: dict, atual: dict) -> tuple[float, str | None]:
        pior, var_pior = 0.0, None
        pisos: dict[str, float] = {}
        for chave, x in atual.items():
            if chave not in anterior:
                return float("inf"), chave[0]
            piso = pisos.get(chave[0])
            if piso is None:
                piso = pisos[chave[0]] = self.bar.registro.variavel(chave[0]).piso
            d = abs(x - anterior[chave]) / max(abs(anterior[chave]), piso)
            if d > pior:
                pior, var_pior = d, chave[0]
        return pior, var_pior
