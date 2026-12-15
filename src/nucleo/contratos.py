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

from .registro import CHAVES, COLUNAS, Registro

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
        )
        for nome in contrato.le + contrato.grava:
            registro.variavel(nome)  # levanta erro se não existir
        if contrato.tipo == "espelho" and not contrato.fonte:
            raise ErroContrato(f"{caminho}: módulo espelho precisa de 'fonte'")
        return contrato

    def validar_saida(self, saida: pd.DataFrame, ano: int, registro: Registro) -> pd.DataFrame:
        """Confere a saída de um ano contra o contrato e devolve no formato canônico."""
        quem = f"módulo '{self.modulo}', ano {ano}"
        if "ano" not in saida.columns:
            saida = saida.assign(ano=ano)
        faltam = [c for c in COLUNAS if c not in saida.columns]
        if faltam:
            raise ErroContrato(f"{quem}: faltam as colunas {faltam}")
        saida = saida[COLUNAS].copy()
        saida["ano"] = saida["ano"].astype(int)
        saida["valor"] = saida["valor"].astype(float)

        if (saida["ano"] != ano).any():
            raise ErroContrato(f"{quem}: gravou linhas de outro ano")
        fora = sorted(set(saida["variavel"]) - set(self.grava))
        if fora:
            raise ErroContrato(f"{quem}: gravou variáveis não declaradas {fora}")
        ausentes = sorted(set(self.grava) - set(saida["variavel"]))
        if ausentes:
            raise ErroContrato(f"{quem}: não gravou as variáveis declaradas {ausentes}")
        for nome, grupo in saida.groupby("variavel"):
            var = registro.variavel(nome)
            regioes_ruins = sorted(set(grupo["regiao"]) - var.regioes)
            setores_ruins = sorted(set(grupo["setor"]) - var.setores)
            if regioes_ruins:
                raise ErroContrato(f"{quem}: {nome} com regiões não permitidas {regioes_ruins}")
            if setores_ruins:
                raise ErroContrato(f"{quem}: {nome} com setores não permitidos {setores_ruins}")
        if not all(math.isfinite(v) for v in saida["valor"]):
            raise ErroContrato(f"{quem}: valores não finitos (NaN ou infinito)")
        if saida.duplicated(CHAVES).any():
            raise ErroContrato(f"{quem}: linhas duplicadas para a mesma chave")
        return saida
