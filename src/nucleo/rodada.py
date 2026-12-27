"""Monta e executa uma rodada a partir de um arquivo YAML de configuração.

Cada rodada grava uma pasta em rodadas/<id>/ com:
  estado.parquet     valores finais do barramento
  historico.parquet  todas as iterações de todos os módulos
  convergencia.parquet  status por ano
  trilha/            o que cada módulo leu e gravou em cada passo (nucleo/trilha.py)
  manifesto.yaml     configuração, entradas, hashes de arquivos e versão do código
"""

from __future__ import annotations

import hashlib
import importlib
import platform
import subprocess
from collections.abc import Iterator
from dataclasses import asdict, replace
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
from .trilha import GravadorTrilha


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


def novo_id(nome: str) -> str:
    return datetime.now().strftime("%Y%m%d-%H%M%S-%f") + "_" + nome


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
        self.contratos = [self._contrato(m) for m in self.config["modulos"]]
        self.modulos = [_importar(c.classe)(c, self.raiz, self.entradas) for c in self.contratos]
        anos = self.config["anos"]
        self.anos = list(range(int(self._formatar(anos["inicio"])), int(anos["fim"]) + 1))
        conv = self.config.get("convergencia") or {}
        self.cfg_conv = ConfigConvergencia(
            tolerancia=float(conv.get("tolerancia", 1e-3)),
            max_iteracoes=int(conv.get("max_iteracoes", 50)),
            relaxacao={k: float(v) for k, v in (self.config.get("relaxacao") or {}).items()},
            aceleracao=str(conv.get("aceleracao", "fixa")),
        )

    def _contrato(self, item: dict) -> Contrato:
        """Carrega o contrato e aplica o que a rodada sobrepõe a ele.

        Um item da lista `modulos` pode trazer `parametros` (mesclados por chave aos do
        contrato) e `fonte` (para espelhos). É assim que uma rodada troca a calibração de um
        módulo, como no teste retroativo, sem duplicar o contrato. O que muda fica no
        manifesto. Textos sobrepostos podem usar campos das entradas, como {tendencia}.
        """
        c = Contrato.carregar(self.raiz / item["contrato"], self.registro)
        extra = set(item) - {"contrato", "parametros", "fonte"}
        if extra:
            raise ValueError(f"{item['contrato']}: campos desconhecidos na rodada: {sorted(extra)}")
        if item.get("parametros"):
            novos = {k: self._formatar(v) for k, v in item["parametros"].items()}
            c = replace(c, parametros={**c.parametros, **novos})
        if item.get("fonte"):
            if c.tipo != "espelho":
                raise ValueError(f"{item['contrato']}: só espelhos aceitam 'fonte'")
            c = replace(c, fonte=item["fonte"])
        return c

    def _formatar(self, valor: Any) -> Any:
        if not isinstance(valor, str):
            return valor
        try:
            return valor.format(**self.entradas)
        except KeyError as e:
            raise ValueError(f"parâmetro '{valor}' usa {e}, que não está nas entradas") from None

    @property
    def manifesto_config(self) -> str | None:
        return self._relativo(self.arquivo_config)

    def executar(self, pasta_saida: str | Path | None = None, trilha: bool = True) -> Path:
        for _ in self.passos(pasta_saida, trilha):
            pass
        return self.pasta

    def passos(
        self, pasta_saida: str | Path | None = None, trilha: bool = True
    ) -> Iterator[Evento]:
        """Executa a rodada devolvendo os eventos do integrador (para acompanhar).

        Com `trilha`, anota o que cada módulo leu e gravou e grava em `<rodada>/trilha/`,
        para a interface percorrer a rodada depois; os resultados não mudam. Ao terminar,
        grava a pasta da rodada e a deixa em `self.pasta`. O manifesto é o último arquivo:
        uma pasta sem manifesto é uma rodada incompleta.
        """
        rid = novo_id(self.config["nome"])
        pasta = Path(pasta_saida) if pasta_saida else self.raiz / "rodadas" / rid
        if pasta.parent == self.raiz / "rodadas":
            rid = pasta.name
        bar = Barramento(self.registro)
        gravador = GravadorTrilha() if trilha else None
        status: list[StatusAno] = []
        for ev in Integrador(bar, self.modulos, self.cfg_conv, trilha).passos(self.anos):
            if ev.status is not None:
                status.append(ev.status)
            if gravador is not None:
                gravador.anotar(ev)
            yield ev

        bar.salvar(pasta)
        if gravador is not None:
            gravador.salvar(pasta)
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
        for c, m in zip(self.contratos, self.config["modulos"], strict=True):
            for k in m.get("parametros") or {}:  # arquivos que a rodada trocou
                v = c.parametros[k]
                if isinstance(v, str) and (self.raiz / v).is_file():
                    arquivos.append(self.raiz / v)
        return {
            "id": rid,
            "nome": self.config["nome"],
            "descricao": self.config.get("descricao", ""),
            "config": self._relativo(self.arquivo_config),
            "criada_em": datetime.now().isoformat(timespec="seconds"),
            "anos": [self.anos[0], self.anos[-1]],
            "entradas": self.entradas,
            "modulos": [
                {
                    "modulo": c.modulo,
                    "tipo": c.tipo,
                    "contrato": self._relativo(c.caminho),
                    **(
                        {"parametros": {k: c.parametros[k] for k in m["parametros"]}}
                        if m.get("parametros")
                        else {}
                    ),
                    **({"fonte": c.fonte} if m.get("fonte") else {}),
                }
                for c, m in zip(self.contratos, self.config["modulos"], strict=True)
            ],
            "convergencia": {
                "tolerancia": self.cfg_conv.tolerancia,
                "max_iteracoes": self.cfg_conv.max_iteracoes,
                "relaxacao": self.cfg_conv.relaxacao,
                "aceleracao": self.cfg_conv.aceleracao,
                "todos_os_anos_convergiram": all(s.convergiu for s in status),
            },
            "codigo": {"commit": _commit(self.raiz), "python": platform.python_version()},
            "hashes": {self._relativo(p): _sha256(p) for p in arquivos if p is not None},
        }
