"""Catálogo dos cenários já rodados: nome legível, o que muda, duração e convergência.

O nome vem de `rotulo.json` na pasta da rodada (dado pelo usuário, na tela ou com
`nems rodar --titulo`) ou, sem ele, das entradas que fogem do padrão da configuração.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from collections import Counter
from dataclasses import dataclass, replace
from datetime import datetime
from functools import lru_cache
from pathlib import Path

import pandas as pd
import yaml

from interface.entradas import mudancas, nome_automatico, nome_config, normalizar, padroes
from nucleo import execucao


@dataclass(frozen=True)
class Cenario:
    id: str
    titulo: str
    config: str
    entradas: dict
    mudou: dict  # entradas fora do padrão da configuração
    criada: datetime | None
    segundos: float | None
    anos: tuple[int, int]
    convergiu: bool
    commit: str | None
    versao: str | None = None  # do modelo e dos dados: ver versao_modelo
    arquivado: bool = False

    @property
    def modelo(self) -> str:
        return nome_config(self.config)

    @property
    def quando(self) -> str:
        return self.criada.strftime("%d/%m/%Y %H:%M") if self.criada else ""


# O que decide os resultados de uma rodada. A interface, os scripts, os testes e os documentos
# ficam de fora, e destas pastas também o que só acompanha, mostra ou descreve.
CAMINHOS_MODELO = ("src/nemsbr", "src/weps", "src/nucleo", "config", "contratos", "dados")
NAO_MUDA_RESULTADO = (
    "src/nucleo/cli.py",
    "src/nucleo/execucao.py",
    "src/nucleo/fluxo.py",
    "src/nucleo/trilha.py",
    "dados/base/painel/",
)


@lru_cache(maxsize=256)
def versao_modelo(raiz: Path, commit: str | None) -> str | None:
    """Impressão digital do modelo e dos dados num commit: igual em dois commits que só diferem na
    interface ou nos documentos. Se o commit não está neste clone, vale ele mesmo."""
    if commit is None:
        return None
    try:
        r = subprocess.run(
            ["git", "ls-tree", "-r", commit, "--", *CAMINHOS_MODELO],
            cwd=raiz,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return commit
    linhas = [
        x
        for x in r.stdout.splitlines()
        if not x.endswith(".md") and not x.split("\t", 1)[-1].startswith(NAO_MUDA_RESULTADO)
    ]
    return hashlib.sha256("\n".join(linhas).encode()).hexdigest() if linhas else commit


def gravar_rotulo(pasta: Path, **campos) -> None:
    """Atualiza título ou arquivamento sem tocar nos resultados."""
    atual = execucao.ler_rotulo(pasta)
    atual.update(campos)
    execucao.gravar_rotulo(pasta, {k: v for k, v in atual.items() if v not in (None, "", False)})


@lru_cache(maxsize=512)
def _manifesto(caminho: str, _mtime: float) -> dict:
    carregar = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
    return yaml.load(Path(caminho).read_text(encoding="utf-8"), Loader=carregar)


def manifesto(raiz: Path, rid: str) -> dict:
    arq = raiz / "rodadas" / rid / "manifesto.yaml"
    return _manifesto(str(arq), arq.stat().st_mtime)


def _segundos(pasta: Path) -> float | None:
    try:
        dados = json.loads((pasta / execucao.ANDAMENTO).read_text(encoding="utf-8"))
        return dados.get("segundos")
    except (OSError, json.JSONDecodeError):
        return None


def _um(raiz: Path, pasta: Path) -> Cenario:
    man = manifesto(raiz, pasta.name)
    rot = execucao.ler_rotulo(pasta)
    commit = (man.get("codigo") or {}).get("commit")
    config = man.get("config") or f"config/rodadas/{man['nome']}.yaml"
    entradas = {k: normalizar(v) for k, v in (man.get("entradas") or {}).items()}
    try:
        mudou = mudancas(entradas, padroes(raiz, config))
    except (OSError, yaml.YAMLError):
        mudou = {}
    try:
        criada = datetime.fromisoformat(man["criada_em"])
    except (KeyError, ValueError):
        criada = None
    return Cenario(
        id=pasta.name,
        titulo=rot.get("titulo") or nome_automatico(raiz, config, entradas),
        config=config,
        entradas=entradas,
        mudou=mudou,
        criada=criada,
        segundos=_segundos(pasta),
        anos=tuple(man.get("anos", (0, 0))),
        convergiu=bool(man.get("convergencia", {}).get("todos_os_anos_convergiram", True)),
        commit=commit,
        versao=versao_modelo(raiz, commit),
        arquivado=bool(rot.get("arquivado")),
    )


def listar(raiz: Path) -> list[Cenario]:
    """Os cenários prontos, do mais novo ao mais velho. Títulos repetidos ganham a data."""
    pasta = raiz / "rodadas"
    if not pasta.exists():
        return []
    itens = []
    for p in pasta.iterdir():
        if not (p / "manifesto.yaml").exists():
            continue
        try:
            itens.append(_um(raiz, p))
        except (OSError, KeyError, TypeError, yaml.YAMLError):
            continue  # pasta estragada ou apagada no meio: fica fora da lista
    itens.sort(key=lambda c: (c.criada or datetime.min, c.id), reverse=True)
    vezes = Counter(c.titulo for c in itens)
    vistos: Counter = Counter()
    out = []
    for c in itens:
        if vezes[c.titulo] > 1:
            novo = f"{c.titulo} ({c.criada:%d/%m %H:%M})" if c.criada else f"{c.titulo} ({c.id})"
            vistos[novo] += 1
            if vistos[novo] > 1:
                novo = f"{novo[:-1]}, {vistos[novo]})"
            c = replace(c, titulo=novo)
        out.append(c)
    return out


def procurar(
    cenarios: list[Cenario], config: str, entradas: dict, versao: str | None
) -> Cenario | None:
    """Um cenário pronto com a mesma configuração, entradas e versão do modelo."""
    alvo = {k: normalizar(v) for k, v in entradas.items()}
    for c in cenarios:
        if c.config == config and c.entradas == alvo and c.versao == versao and not c.arquivado:
            return c
    return None


def duracao_tipica(cenarios: list[Cenario], config: str) -> float | None:
    tempos = [c.segundos for c in cenarios if c.config == config and c.segundos][:5]
    return float(pd.Series(tempos).median()) if tempos else None


@lru_cache(maxsize=24)
def estado(raiz: Path, rid: str) -> pd.DataFrame:
    """Resultados finais de uma rodada (uma pasta com manifesto não muda mais)."""
    return pd.read_parquet(raiz / "rodadas" / rid / "estado.parquet")
