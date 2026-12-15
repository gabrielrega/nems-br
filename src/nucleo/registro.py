"""Registro de variáveis e dimensões do barramento.

O registro é a fonte única do que pode circular entre os módulos: quais variáveis
existem, em que unidade, e com quais regiões e setores.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

CHAVES = ["variavel", "regiao", "setor", "ano"]
COLUNAS = CHAVES + ["valor"]


class ErroRegistro(ValueError):
    """Variável, região ou setor fora do registro."""


@dataclass(frozen=True)
class Variavel:
    nome: str
    descricao: str
    unidade: str
    regioes: frozenset[str]
    setores: frozenset[str]
    piso: float = 1e-9


@dataclass
class Registro:
    regioes: dict[str, str]
    setores: dict[str, str]
    variaveis: dict[str, Variavel] = field(default_factory=dict)
    grupos_regionais: dict[str, list[str]] = field(default_factory=dict)

    @classmethod
    def carregar(cls, pasta_config: str | Path) -> Registro:
        pasta = Path(pasta_config)
        dims = yaml.safe_load((pasta / "dimensoes.yaml").read_text(encoding="utf-8"))
        vars_ = yaml.safe_load((pasta / "variaveis.yaml").read_text(encoding="utf-8"))
        registro = cls(
            regioes=dict(dims["regioes"]),
            setores=dict(dims["setores"]),
            grupos_regionais={k: list(v) for k, v in (dims.get("grupos_regionais") or {}).items()},
        )
        for nome, spec in (vars_.get("variaveis") or {}).items():
            registro.variaveis[nome] = Variavel(
                nome=nome,
                descricao=spec["descricao"],
                unidade=spec["unidade"],
                regioes=frozenset(registro._expandir_regioes(spec["regioes"], nome)),
                setores=frozenset(registro._checar_setores(spec["setores"], nome)),
                piso=float(spec.get("piso", 1e-9)),
            )
        return registro

    def _expandir_regioes(self, regioes: str | list[str], nome: str) -> list[str]:
        if isinstance(regioes, str):
            if regioes not in self.grupos_regionais:
                raise ErroRegistro(f"{nome}: grupo regional desconhecido '{regioes}'")
            regioes = self.grupos_regionais[regioes]
        desconhecidas = [r for r in regioes if r not in self.regioes]
        if desconhecidas:
            raise ErroRegistro(f"{nome}: regiões fora de dimensoes.yaml: {desconhecidas}")
        return list(regioes)

    def _checar_setores(self, setores: list[str], nome: str) -> list[str]:
        desconhecidos = [s for s in setores if s not in self.setores]
        if desconhecidos:
            raise ErroRegistro(f"{nome}: setores fora de dimensoes.yaml: {desconhecidos}")
        return list(setores)

    def variavel(self, nome: str) -> Variavel:
        try:
            return self.variaveis[nome]
        except KeyError:
            raise ErroRegistro(f"variável '{nome}' não está em variaveis.yaml") from None
