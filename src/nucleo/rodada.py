"""Monta e executa uma rodada a partir de um arquivo YAML de configuração.

Cada rodada grava uma pasta em rodadas/<id>/ com:
  estado.parquet     valores finais do barramento
  historico.parquet  todas as iterações de todos os módulos
  convergencia.parquet  status por ano
  manifesto.yaml     configuração, entradas, hashes de arquivos e versão do código
"""

from __future__ import annotations

import hashlib
import importlib
import platform
import subprocess
from collections.abc import Iterator
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

from .barramento import Barramento
from .contratos import Contrato
from .integrador import ConfigConvergencia, Evento, Integrador, StatusAno
from .modulo import Modulo
from .registro import Registro


def _importar(caminho: str) -> type[Modulo]:
    mod, _, nome = caminho.partition(":")
    return getattr(importlib.import_module(mod), nome)


def _sha256(caminho: Path) -> str:
    return hashlib.sha256(caminho.read_bytes()).hexdigest()


def _commit(raiz: Path) -> str | None:
    try:
        return subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=raiz, capture_output=True, text=True, check=True
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


class Rodada:
    def __init__(
        self,
        arquivo_config: str | Path,
        raiz: str | Path = ".",
        entradas: dict[str, Any] | None = None,
    ):
        self.raiz = Path(raiz).resolve()
        self.arquivo_config = (self.raiz / arquivo_config).resolve()
        self.config = yaml.safe_load(self.arquivo_config.read_text(encoding="utf-8"))
        self.entradas = {**(self.config.get("entradas") or {}), **(entradas or {})}
        self.registro = Registro.carregar(self.raiz / "config")
        self.contratos = [
            Contrato.carregar(self.raiz / m["contrato"], self.registro)
            for m in self.config["modulos"]
        ]
        self.modulos = [_importar(c.classe)(c, self.raiz, self.entradas) for c in self.contratos]
        anos = self.config["anos"]
        self.anos = list(range(int(anos["inicio"]), int(anos["fim"]) + 1))
        conv = self.config.get("convergencia") or {}
        self.cfg_conv = ConfigConvergencia(
            tolerancia=float(conv.get("tolerancia", 1e-3)),
            max_iteracoes=int(conv.get("max_iteracoes", 50)),
            relaxacao={k: float(v) for k, v in (self.config.get("relaxacao") or {}).items()},
        )

    def executar(self, pasta_saida: str | Path | None = None) -> Path:
        for _ in self.passos(pasta_saida):
            pass
        return self.pasta

    def passos(self, pasta_saida: str | Path | None = None) -> Iterator[Evento]:
        """Executa a rodada devolvendo os eventos do integrador (para acompanhar ao vivo).

        Ao terminar, grava a pasta da rodada e a deixa em `self.pasta`.
        """
        bar = Barramento(self.registro)
        status: list[StatusAno] = []
        for ev in Integrador(bar, self.modulos, self.cfg_conv).passos(self.anos):
            if ev.status is not None:
                status.append(ev.status)
            yield ev

        rid = datetime.now().strftime("%Y%m%d-%H%M%S-%f") + "_" + self.config["nome"]
        pasta = Path(pasta_saida) if pasta_saida else self.raiz / "rodadas" / rid
        bar.salvar(pasta)
        pd.DataFrame([asdict(s) for s in status]).to_parquet(
            pasta / "convergencia.parquet", index=False
        )
        (pasta / "manifesto.yaml").write_text(
            yaml.safe_dump(self._manifesto(rid, status), allow_unicode=True, sort_keys=False),
            encoding="utf-8",
        )
        self.pasta = pasta

    def _relativo(self, caminho: Path | None) -> str | None:
        if caminho is None:
            return None
        try:
            return Path(caminho).resolve().relative_to(self.raiz).as_posix()
        except ValueError:
            return str(caminho)

    def _manifesto(self, rid: str, status: list[StatusAno]) -> dict:
        arquivos = [
            self.arquivo_config,
            self.raiz / "config" / "variaveis.yaml",
            self.raiz / "config" / "dimensoes.yaml",
        ]
        arquivos += [c.caminho for c in self.contratos]
        arquivos += [m.fonte_resolvida for m in self.modulos if hasattr(m, "fonte_resolvida")]
        return {
            "id": rid,
            "nome": self.config["nome"],
            "descricao": self.config.get("descricao", ""),
            "config": self._relativo(self.arquivo_config),
            "criada_em": datetime.now().isoformat(timespec="seconds"),
            "anos": [self.anos[0], self.anos[-1]],
            "entradas": self.entradas,
            "modulos": [
                {"modulo": c.modulo, "tipo": c.tipo, "contrato": self._relativo(c.caminho)}
                for c in self.contratos
            ],
            "convergencia": {
                "tolerancia": self.cfg_conv.tolerancia,
                "max_iteracoes": self.cfg_conv.max_iteracoes,
                "relaxacao": self.cfg_conv.relaxacao,
                "todos_os_anos_convergiram": all(s.convergiu for s in status),
            },
            "codigo": {"commit": _commit(self.raiz), "python": platform.python_version()},
            "hashes": {
                str(p.relative_to(self.raiz)): _sha256(p) for p in arquivos if p is not None
            },
        }
