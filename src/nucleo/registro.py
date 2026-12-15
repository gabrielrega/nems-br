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
    mapeamento_uf: dict[str, dict[str, str]] = field(default_factory=dict)  # UF -> {ibge, sin}

    @classmethod
    def carregar(cls, pasta_config: str | Path) -> Registro:
        """Lê dimensoes*.yaml e variaveis*.yaml da pasta de configuração.

        Os arquivos com sufixo (ex.: variaveis_base.yaml) são gerados por scripts e
        somados aos principais. Uma variável definida em dois arquivos é erro.
        """
        pasta = Path(pasta_config)
        registro = cls(regioes={}, setores={})
        for arq in sorted(pasta.glob("dimensoes*.yaml")):
            dims = yaml.safe_load(arq.read_text(encoding="utf-8")) or {}
            registro.regioes.update(dims.get("regioes") or {})
            registro.setores.update(dims.get("setores") or {})
            for k, v in (dims.get("grupos_regionais") or {}).items():
                registro.grupos_regionais[k] = list(v)
            registro.mapeamento_uf.update(dims.get("mapeamento_uf") or {})
        specs: dict[str, dict] = {}
        for arq in sorted(pasta.glob("variaveis*.yaml")):
            vars_ = yaml.safe_load(arq.read_text(encoding="utf-8")) or {}
            for nome, spec in (vars_.get("variaveis") or {}).items():
                if nome in specs:
                    raise ErroRegistro(
                        f"variável '{nome}' definida em mais de um arquivo ({arq.name})"
                    )
                specs[nome] = spec
        for nome, spec in specs.items():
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
