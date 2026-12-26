"""Execução de rodadas em processo próprio, com andamento em disco.

`nems rodar` executa a rodada e mantém `<rodada>/andamento.json` atualizado. A interface usa
o mesmo comando: `disparar` abre um processo do Python com `nems rodar`, e a tela só lê o
arquivo de andamento e o log. Por isso a rodada continua se o navegador ou a interface
fecharem, e uma rodada feita no terminal aparece na interface do mesmo jeito.

Situações: "iniciando", "rodando", "concluida", "falhou" e "cancelada".
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any

import psutil

from .rodada import Rodada, novo_id

ANDAMENTO = "andamento.json"
LOG = "log.txt"
ROTULO = "rotulo.json"  # título dado pelo usuário; não faz parte dos resultados
ATIVAS = ("iniciando", "rodando")
INTERVALO = 0.2  # segundos entre gravações do andamento durante a rodada


class RodadaEmCurso(RuntimeError):
    """Já existe uma rodada em andamento."""


def _gravar(pasta: Path, dados: dict) -> None:
    """Troca o arquivo de uma vez, para quem lê nunca pegar um pedaço."""
    tmp = pasta / f"{ANDAMENTO}.{os.getpid()}.tmp"
    tmp.write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
    for tentativa in range(20):
        try:
            os.replace(tmp, pasta / ANDAMENTO)
            return
        except PermissionError:  # Windows: alguém está com o arquivo aberto
            time.sleep(0.02 * (tentativa + 1))
    tmp.unlink(missing_ok=True)


def _ler(pasta: Path) -> dict | None:
    for _ in range(5):
        try:
            return json.loads((pasta / ANDAMENTO).read_text(encoding="utf-8"))
        except FileNotFoundError:
            return None
        except (PermissionError, json.JSONDecodeError):
            time.sleep(0.02)
    return None


def _processo(dados: dict) -> psutil.Process | None:
    """O processo da rodada, se ainda está vivo (o pid pode ter sido reaproveitado)."""
    try:
        p = psutil.Process(int(dados["pid"]))
        if abs(p.create_time() - float(dados["pid_criado"])) > 2:
            return None
        return None if p.status() == psutil.STATUS_ZOMBIE else p
    except (KeyError, TypeError, ValueError, psutil.Error):
        return None


def ler_rotulo(pasta: str | Path) -> dict:
    try:
        dados = json.loads((Path(pasta) / ROTULO).read_text(encoding="utf-8"))
        return dados if isinstance(dados, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def gravar_rotulo(pasta: str | Path, dados: dict) -> None:
    (Path(pasta) / ROTULO).write_text(
        json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8"
    )


def _agora() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _identidade(pid: int) -> dict:
    try:
        return {"pid": pid, "pid_criado": psutil.Process(pid).create_time()}
    except psutil.Error:
        return {"pid": pid, "pid_criado": 0.0}


# ------------------------------------------------------------ dentro do processo da rodada
def executar_acompanhada(rodada: Rodada, pasta: Path, trilha: bool = True) -> Path:
    """Executa a rodada gravando o andamento. Um erro fica registrado e é relançado."""
    pasta.mkdir(parents=True, exist_ok=True)
    dados = {
        "id": pasta.name,
        "situacao": "rodando",
        **_identidade(os.getpid()),
        "config": rodada.manifesto_config,
        "entradas": rodada.entradas,
        "inicio": _agora(),
        "anos": rodada.anos,
        "ano": None,
        "iteracao": None,
        "modulo": None,
        "feitos": [],
    }
    _gravar(pasta, dados)
    ultimo, t0 = time.monotonic(), time.monotonic()
    try:
        for ev in rodada.passos(pasta, trilha=trilha):
            dados.update(ano=ev.ano, iteracao=ev.iteracao, modulo=ev.modulo)
            if ev.status is not None:
                dados["feitos"].append([ev.ano, ev.iteracao, bool(ev.status.convergiu)])
            if time.monotonic() - ultimo >= INTERVALO:
                ultimo = time.monotonic()
                _gravar(pasta, dados)
    except BaseException as e:
        cancelada = isinstance(e, KeyboardInterrupt)
        dados.update(
            situacao="cancelada" if cancelada else "falhou",
            erro=None if cancelada else f"{type(e).__name__}: {e}",
            fim=_agora(),
            segundos=round(time.monotonic() - t0, 1),
        )
        _gravar(pasta, dados)
        raise
    dados.update(situacao="concluida", fim=_agora(), segundos=round(time.monotonic() - t0, 1))
    _gravar(pasta, dados)
    return pasta


def registrar_falha(pasta: Path, erro: BaseException) -> None:
    """Falha antes de a rodada começar (configuração ou entrada inválida)."""
    dados = _ler(pasta)
    if dados is not None and dados.get("situacao") in ATIVAS:
        dados.update(situacao="falhou", erro=f"{type(erro).__name__}: {erro}", fim=_agora())
        _gravar(pasta, dados)


# ---------------------------------------------------------------- do lado de quem acompanha
def andamento(pasta: str | Path) -> dict | None:
    """O andamento da rodada. Se o processo morreu sem avisar, registra a falha."""
    pasta = Path(pasta)
    dados = _ler(pasta)
    if dados is None or dados.get("situacao") not in ATIVAS or _processo(dados) is not None:
        return dados
    dados = _ler(pasta) or dados  # pode ter terminado entre as duas consultas
    if dados.get("situacao") in ATIVAS:
        dados.update(
            situacao="falhou",
            erro="o processo da rodada terminou sem avisar (veja o log)",
            fim=_agora(),
        )
        _gravar(pasta, dados)
    return dados


def em_curso(raiz: str | Path) -> Path | None:
    """A rodada em andamento mais recente, venha da interface ou do terminal."""
    for arq in sorted((Path(raiz) / "rodadas").glob(f"*/{ANDAMENTO}"), reverse=True):
        dados = andamento(arq.parent)
        if dados is not None and dados.get("situacao") in ATIVAS:
            return arq.parent
    return None


def disparar(
    config: str,
    raiz: str | Path,
    entradas: dict[str, Any] | None = None,
    titulo: str | None = None,
) -> Path:
    """Abre `nems rodar` num processo separado e devolve a pasta da rodada."""
    raiz = Path(raiz).resolve()
    atual = em_curso(raiz)
    if atual is not None:
        raise RodadaEmCurso(f"a rodada {atual.name} ainda está em andamento")
    rid = novo_id(Path(config).stem)
    pasta = raiz / "rodadas" / rid
    pasta.mkdir(parents=True)
    if titulo:
        gravar_rotulo(pasta, {"titulo": titulo})
    cmd = [sys.executable, "-m", "nucleo.cli", "--raiz", str(raiz), "rodar", str(config)]
    cmd += ["--id", rid]
    for k, v in (entradas or {}).items():
        cmd += ["--entrada", f"{k}={v}"]
    src = str(Path(__file__).resolve().parents[1])
    amb = {**os.environ, "PYTHONUNBUFFERED": "1", "PYTHONIOENCODING": "utf-8"}
    amb["PYTHONPATH"] = os.pathsep.join(x for x in (src, amb.get("PYTHONPATH")) if x)
    inicial = {
        "id": rid,
        "situacao": "iniciando",
        **_identidade(os.getpid()),
        "config": str(config),
        "entradas": entradas or {},
        "inicio": _agora(),
        "anos": [],
        "feitos": [],
    }
    # enquanto o processo novo não assume o arquivo, o andamento aponta para este processo
    _gravar(pasta, inicial)
    extra = (
        {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
        if os.name == "nt"
        else {"start_new_session": True}
    )
    try:
        with (pasta / LOG).open("w", encoding="utf-8") as log:
            proc = subprocess.Popen(
                cmd,
                cwd=raiz,
                env=amb,
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=subprocess.STDOUT,
                **extra,
            )
    except OSError as e:
        registrar_falha(pasta, e)
        raise
    _PROCESSOS[rid] = proc
    return pasta


_PROCESSOS: dict[str, subprocess.Popen] = {}  # os disparados por este processo


def acompanhar(pasta: str | Path) -> dict | None:
    """Como `andamento`, mas também percebe a morte de um processo disparado daqui antes de
    ele assumir o arquivo de andamento."""
    pasta = Path(pasta)
    proc = _PROCESSOS.get(pasta.name)
    if proc is not None and proc.poll() is not None:
        _PROCESSOS.pop(pasta.name, None)
        dados = _ler(pasta)
        if dados is not None and dados.get("situacao") in ATIVAS:
            registrar_falha(pasta, RuntimeError(f"o processo saiu com código {proc.returncode}"))
    dados = andamento(pasta)
    if proc is not None and dados is not None and dados.get("situacao") not in ATIVAS:
        # a situação final é gravada antes da última linha do log: espera o processo sair
        try:
            proc.wait(5)
        except subprocess.TimeoutExpired:
            pass
    return dados


def cancelar(pasta: str | Path, espera: float = 5.0) -> dict | None:
    """Encerra o processo da rodada. Se ela terminou antes, fica como terminou."""
    pasta = Path(pasta)
    dados = _ler(pasta)
    if dados is None or dados.get("situacao") not in ATIVAS:
        return dados
    popen = _PROCESSOS.pop(pasta.name, None)
    alvos = [popen] if popen is not None else []
    p = _processo(dados)  # no Windows, o Python de um venv roda num processo filho do Popen
    if p is not None and p.pid not in (os.getpid(), popen.pid if popen else None):
        alvos.append(p)
    for alvo in alvos:
        try:
            alvo.terminate()
            alvo.wait(espera)
        except (subprocess.TimeoutExpired, psutil.TimeoutExpired):
            alvo.kill()
            alvo.wait()
        except psutil.NoSuchProcess:
            pass
    dados = _ler(pasta) or dados
    if dados.get("situacao") in ATIVAS:
        dados.update(situacao="cancelada", fim=_agora())
        _gravar(pasta, dados)
    return dados


def ler_log(pasta: str | Path, linhas: int = 40) -> str:
    try:
        texto = (Path(pasta) / LOG).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    return "\n".join(texto.splitlines()[-linhas:])
