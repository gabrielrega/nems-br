"""Linha de comando.

nems rodar config/rodadas/mvp_fase1.yaml --entrada cenario_brent=referencia
nems brent gerar referencia --inicio 2025 --fim 2040 --nivel-inicial 70
nems interface
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd


def _entradas(pares: list[str]) -> dict[str, str]:
    out = {}
    for p in pares or []:
        k, sep, v = p.partition("=")
        if not sep:
            raise SystemExit(f"entrada inválida '{p}': use chave=valor")
        out[k] = v
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="nems")
    ap.add_argument("--raiz", default=".", help="raiz do repositório")
    sub = ap.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("rodar", help="executa uma rodada")
    r.add_argument("config")
    r.add_argument("--entrada", action="append", help="chave=valor, sobrepõe as entradas")
    r.add_argument("--id", help="nome da pasta em rodadas/ (padrão: data, hora e nome)")
    r.add_argument("--titulo", help="nome do cenário na interface (padrão: o que ele muda)")
    r.add_argument(
        "--sem-trilha",
        action="store_true",
        help="não grava a trilha (a rodada fica sem o passo a passo na interface)",
    )

    b = sub.add_parser("brent", help="cenários de Brent")
    bsub = b.add_subparsers(dest="acao", required=True)
    g = bsub.add_parser("gerar", help="gera um cenário sintético")
    g.add_argument("nome")
    g.add_argument("--inicio", type=int, default=2025)
    g.add_argument("--fim", type=int, default=2050)
    g.add_argument("--nivel-inicial", type=float, default=70.0)
    g.add_argument("--nivel-longo-prazo", type=float, default=70.0)
    g.add_argument("--velocidade", type=float, default=0.3)
    g.add_argument("--volatilidade", type=float, default=0.15)
    g.add_argument("--semente", type=int, default=1)
    bsub.add_parser("listar", help="lista os cenários salvos")

    sub.add_parser("interface", help="abre a interface em http://127.0.0.1:8000")

    a = ap.parse_args(argv)
    raiz = Path(a.raiz).resolve()

    if a.cmd == "rodar":
        from .execucao import executar_acompanhada, gravar_rotulo, registrar_falha
        from .rodada import Rodada, novo_id

        if a.id and Path(a.id).name != a.id:
            raise SystemExit(f"id inválido: {a.id}")
        try:
            rodada = Rodada(a.config, raiz, _entradas(a.entrada))
        except Exception as e:
            if a.id:
                registrar_falha(raiz / "rodadas" / a.id, e)
            raise
        pasta = raiz / "rodadas" / (a.id or novo_id(rodada.config["nome"]))
        if a.titulo:
            pasta.mkdir(parents=True, exist_ok=True)
            gravar_rotulo(pasta, {"titulo": a.titulo})
        executar_acompanhada(rodada, pasta, trilha=not a.sem_trilha)
        conv = pd.read_parquet(pasta / "convergencia.parquet")
        print(f"rodada gravada em {pasta}")
        print(conv.to_string(index=False))
        return 0 if conv["convergiu"].all() else 1

    if a.cmd == "brent":
        from nemsbr.entradas import brent

        if a.acao == "gerar":
            params = brent.ParametrosBrent(
                inicio=a.inicio,
                fim=a.fim,
                nivel_inicial=a.nivel_inicial,
                nivel_longo_prazo=a.nivel_longo_prazo,
                velocidade=a.velocidade,
                volatilidade=a.volatilidade,
                semente=a.semente,
            )
            caminho = brent.salvar(a.nome, brent.gerar(params), params, raiz)
            print(f"cenário salvo em {caminho}")
        else:
            for nome in brent.listar(raiz):
                print(nome)
        return 0

    if a.cmd == "interface":
        import os

        import uvicorn

        if (raiz / "config").exists():
            os.environ.setdefault("NEMS_RAIZ", str(raiz))
        sys.path.insert(0, str(raiz / "src"))
        uvicorn.run("interface.app:app", host="127.0.0.1", port=8000)
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
