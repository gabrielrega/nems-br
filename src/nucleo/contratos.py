"""Contratos de módulo em YAML.

Cada módulo declara o que lê e o que grava. O núcleo confere o contrato contra o
registro ao carregar, e confere cada saída do módulo em toda rodada.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

from .registro import COLUNAS, Registro

TIPOS = {"espelho", "real", "nativo"}


class ErroContrato(ValueError):
    """Contrato inválido ou saída de módulo que desrespeita o contrato."""


@dataclass(frozen=True)
class Contrato:
    modulo: str
    tipo: str
    descricao: str
    classe: str
    le: tuple[str, ...]
    grava: tuple[str, ...]
    parametros: dict[str, Any] = field(default_factory=dict)
    fonte: str | None = None
    caminho: Path | None = None
    grava_opcional: tuple[str, ...] = ()  # só com uma opção da rodada ligada

    @classmethod
    def carregar(cls, caminho: str | Path, registro: Registro) -> Contrato:
        caminho = Path(caminho)
        spec = yaml.safe_load(caminho.read_text(encoding="utf-8"))
        obrigatorios = ["modulo", "tipo", "descricao", "classe", "grava"]
        faltando = [k for k in obrigatorios if k not in spec]
        if faltando:
            raise ErroContrato(f"{caminho}: faltam os campos {faltando}")
        if spec["tipo"] not in TIPOS:
            raise ErroContrato(f"{caminho}: tipo '{spec['tipo']}' não é um de {sorted(TIPOS)}")
        contrato = cls(
            modulo=spec["modulo"],
            tipo=spec["tipo"],
            descricao=spec["descricao"],
            classe=spec["classe"],
            le=tuple(spec.get("le") or ()),
            grava=tuple(spec["grava"]),
            parametros=dict(spec.get("parametros") or {}),
            fonte=spec.get("fonte"),
            caminho=caminho,
            grava_opcional=tuple(spec.get("grava_opcional") or ()),
        )
        for nome in contrato.le + contrato.grava + contrato.grava_opcional:
            registro.variavel(nome)  # levanta erro se não existir
        if contrato.tipo == "espelho" and not contrato.fonte:
            raise ErroContrato(f"{caminho}: módulo espelho precisa de 'fonte'")
        return contrato

    def validar_saida(self, saida: pd.DataFrame, ano: int, registro: Registro) -> pd.DataFrame:
        """Confere a saída de um ano contra o contrato e devolve no formato canônico."""
        return pd.DataFrame(self.validar_linhas(saida, ano, registro), columns=COLUNAS)

    def validar_linhas(
        self, saida: pd.DataFrame, ano: int, registro: Registro
    ) -> list[tuple[str, str, str, int, float]]:
        """Como `validar_saida`, mas devolve as linhas (variável, região, setor, ano, valor).

        Feito em Python puro, sem operações do pandas por linha: roda a cada módulo, ano e
        iteração, e no navegador o pandas pesa muito.
        """
        quem = f"módulo '{self.modulo}', ano {ano}"
        faltam = [c for c in COLUNAS if c not in saida.columns and c != "ano"]
        if faltam:
            raise ErroContrato(f"{quem}: faltam as colunas {faltam}")
        n = len(saida)
        variaveis = saida["variavel"].tolist()
        regioes = saida["regiao"].tolist()
        setores = saida["setor"].tolist()
        anos = saida["ano"].tolist() if "ano" in saida.columns else [ano] * n
        valores = saida["valor"].tolist()
        linhas = []
        for v, r, s, a, x in zip(variaveis, regioes, setores, anos, valores, strict=True):
            a, x = int(a), float(x)
            if a != ano:
                raise ErroContrato(f"{quem}: gravou linhas de outro ano")
            linhas.append((v, r, s, a, x))

        nomes = set(variaveis)
        fora = sorted(nomes - set(self.grava) - set(self.grava_opcional))
        if fora:
            raise ErroContrato(f"{quem}: gravou variáveis não declaradas {fora}")
        ausentes = sorted(set(self.grava) - nomes)
        if ausentes:
            raise ErroContrato(f"{quem}: não gravou as variáveis declaradas {ausentes}")
        regs: dict[str, set] = {}
        sets: dict[str, set] = {}
        for v, r, s, _, _ in linhas:
            regs.setdefault(v, set()).add(r)
            sets.setdefault(v, set()).add(s)
        for nome in sorted(nomes):
            var = registro.variavel(nome)
            regioes_ruins = sorted(regs[nome] - var.regioes)
            setores_ruins = sorted(sets[nome] - var.setores)
            if regioes_ruins:
                raise ErroContrato(f"{quem}: {nome} com regiões não permitidas {regioes_ruins}")
            if setores_ruins:
                raise ErroContrato(f"{quem}: {nome} com setores não permitidos {setores_ruins}")
        if not all(math.isfinite(x) for *_, x in linhas):
            raise ErroContrato(f"{quem}: valores não finitos (NaN ou infinito)")
        if len({ln[:4] for ln in linhas}) != len(linhas):
            raise ErroContrato(f"{quem}: linhas duplicadas para a mesma chave")
        return linhas
