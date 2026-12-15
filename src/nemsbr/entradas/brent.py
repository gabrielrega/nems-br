"""Cenários de Brent: a entrada do IEM-BR.

Decisão do plano: no começo, os cenários são sintéticos, gerados por código. O Brent é
uma entrada com interface própria e, mais tarde, ganha um modelo. Por isso o módulo que
põe o Brent no barramento é um espelho (contratos/brent.yaml): ele ocupa o lugar do
futuro modelo de Brent.

Gerador: o log do preço anual segue um AR(1) em torno de um nível de longo prazo,
    ln p_t = ln p_{t-1} + k * (ln L - ln p_{t-1}) + s * e_t,   e_t ~ N(0, 1),
com p no ano inicial igual ao nível inicial. Choques opcionais multiplicam o preço de
um ano e se dissipam pela mesma dinâmica. Os números são sintéticos: servem para testar
o sistema, não são projeção de preço.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

PASTA = Path("dados") / "entradas" / "brent"
_NOME_VALIDO = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")


@dataclass
class ParametrosBrent:
    inicio: int = 2025
    fim: int = 2050
    nivel_inicial: float = 70.0  # USD/bbl no ano inicial
    nivel_longo_prazo: float = 70.0  # USD/bbl para onde o preço tende
    velocidade: float = 0.3  # fração do desvio corrigida por ano (0 a 1)
    volatilidade: float = 0.15  # desvio-padrão anual do choque em log
    semente: int = 1
    choques: dict[int, float] = field(default_factory=dict)  # ano -> variação, ex. 0.25 = +25%

    def validar(self) -> None:
        if self.fim <= self.inicio:
            raise ValueError("o ano final precisa ser maior que o inicial")
        if self.nivel_inicial <= 0 or self.nivel_longo_prazo <= 0:
            raise ValueError("os níveis de preço precisam ser positivos")
        if not 0 <= self.velocidade <= 1:
            raise ValueError("a velocidade precisa estar entre 0 e 1")
        if self.volatilidade < 0:
            raise ValueError("a volatilidade não pode ser negativa")
        for ano, choque in self.choques.items():
            if not self.inicio <= int(ano) <= self.fim:
                raise ValueError(f"choque em {ano} fora do horizonte")
            if choque <= -1:
                raise ValueError(f"choque em {ano} levaria o preço a zero ou abaixo")


def gerar(p: ParametrosBrent) -> pd.DataFrame:
    p.validar()
    rng = np.random.default_rng(p.semente)
    anos = list(range(p.inicio, p.fim + 1))
    log_l = np.log(p.nivel_longo_prazo)
    logp = [np.log(p.nivel_inicial) + np.log1p(p.choques.get(p.inicio, 0.0))]
    for ano in anos[1:]:
        x = logp[-1] + p.velocidade * (log_l - logp[-1]) + p.volatilidade * rng.standard_normal()
        logp.append(x + np.log1p(p.choques.get(ano, 0.0)))
    return pd.DataFrame(
        {
            "variavel": "brent",
            "regiao": "MUNDO",
            "setor": "total",
            "ano": anos,
            "valor": np.round(np.exp(logp), 2),
        }
    )


def _checar_nome(nome: str) -> None:
    if not _NOME_VALIDO.match(nome):
        raise ValueError(
            f"nome de cenário inválido '{nome}': use letras minúsculas, números, _ e -"
        )


def salvar(
    nome: str,
    serie: pd.DataFrame,
    params: ParametrosBrent | None,
    raiz: Path,
    editado: bool = False,
) -> Path:
    _checar_nome(nome)
    pasta = Path(raiz) / PASTA
    pasta.mkdir(parents=True, exist_ok=True)
    serie = serie[["variavel", "regiao", "setor", "ano", "valor"]].copy()
    if (serie["valor"] <= 0).any() or serie["valor"].isna().any():
        raise ValueError("todos os preços precisam ser positivos")
    caminho = pasta / f"{nome}.parquet"
    serie.to_parquet(caminho, index=False)
    meta = {
        "nome": nome,
        "origem": "sintetico",
        "aviso": "Cenário sintético gerado por código; não é projeção de preço.",
        "editado_a_mao": editado,
        "salvo_em": datetime.now().isoformat(timespec="seconds"),
        "parametros": asdict(params) if params else None,
    }
    (pasta / f"{nome}.yaml").write_text(
        yaml.safe_dump(meta, allow_unicode=True, sort_keys=False), encoding="utf-8"
    )
    return caminho


def listar(raiz: Path) -> list[str]:
    pasta = Path(raiz) / PASTA
    return sorted(p.stem for p in pasta.glob("*.parquet")) if pasta.exists() else []


def carregar(nome: str, raiz: Path) -> tuple[pd.DataFrame, dict]:
    _checar_nome(nome)
    pasta = Path(raiz) / PASTA
    serie = pd.read_parquet(pasta / f"{nome}.parquet")
    meta_path = pasta / f"{nome}.yaml"
    meta = yaml.safe_load(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    return serie, meta
