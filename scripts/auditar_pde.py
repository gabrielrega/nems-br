"""Confere, por experimento, quais números da fase 5 ainda dependem do PDE.

Copia o projeto para uma pasta temporária, aumenta de 4% a 10%, ao acaso, cada número do PDE (as
tabelas de dados/base/pde2035 e as planilhas do relatório) e refaz as calibrações. O que muda,
entre os arquivos que a fase 5 lê, vem do PDE. Grava a lista em dados/parametros/origem_pde.yaml,
que tests/test_fase5_sem_pde.py usa. Precisa das fontes em build/fontes.

    python scripts/auditar_pde.py
"""

from __future__ import annotations

import io
import math
import random
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
FATOR = 1.07  # nas parcelas que precisam somar um
FAIXA = (1.04, 1.10)  # cada número recebe o seu: um fator só esconderia razões entre anos
AVISO = "# Gerado por scripts/auditar_pde.py. Não edite à mão.\n"
# na ordem em que uma usa a saída da outra
CALIBRACOES = [
    "calibrar_fase2",
    "calibrar_refino",
    "calibrar_gas",
    "calibrar_ep",
    "calibrar_reservas",
    "calibrar_eletricidade",
    "calibrar_demandas",
    "calibrar_precos",
    "calibrar_gas_fase5",
    "calibrar_macro",
    "calibrar_cambio",
    "calibrar_volta_pib",
    "calibrar_eletrificados",
    "calibrar_etanol",
    "calibrar_expansao",
    "calibrar_renovaveis",
    "avaliar_diesel",
    "calibrar_emissoes",
    "calibrar_carbono",
    "calibrar_refino_fase5",
    "avaliar_troca_gasolina",
    "avaliar_modos_refino",
    "avaliar_demandas_fase5",
    "avaliar_diesel_regional",
]
RODADA = "config/rodadas/fase5.yaml"


def arquivos(rodada: Path) -> list[str]:
    """Calibrações e espelhos que a rodada lê; `{entrada}` vira todos os cenários."""
    raiz = rodada.parents[2]
    d = yaml.safe_load(rodada.read_text("utf-8"))
    out: set[str] = set()

    def andar(x) -> None:
        if isinstance(x, dict):
            for v in x.values():
                andar(v)
        elif isinstance(x, list):
            for v in x:
                andar(v)
        elif isinstance(x, str) and re.fullmatch(r"dados/(parametros|espelhos)/\S+", x):
            nome = re.sub(r"\{\w+\}", "*", x)
            out.update(str(p.relative_to(raiz)) for p in raiz.glob(nome))

    for m in d["modulos"]:
        contrato = yaml.safe_load((raiz / m["contrato"]).read_text("utf-8"))
        # o parâmetro da rodada troca o do contrato
        andar({**(contrato.get("parametros") or {}), **(m.get("parametros") or {})})
        andar(contrato.get("fonte"))
    return sorted(out)


def _altera(df: pd.DataFrame) -> pd.DataFrame:
    """Aumenta os números que não são anos."""
    sorteio = random.Random(2035)

    def f(x):
        if isinstance(x, bool) or not isinstance(x, (int, float)) or math.isnan(x):
            return x
        return x if float(x).is_integer() and 1970 <= x <= 2060 else x * sorteio.uniform(*FAIXA)

    return df.map(f)


def _altera_parcelas(df: pd.DataFrame) -> pd.DataFrame:
    """Parcelas que somam um: a primeira sobe e as outras cedem na proporção."""
    d = df.copy()
    primeira, *outras = [c for c in d.columns if c != "ano"]
    antes = d[primeira].copy()
    d[primeira] = antes * FATOR
    resto = df[outras].sum(axis=1)
    for c in outras:
        d[c] *= (resto - (d[primeira] - antes)) / resto
    return d


def _numero(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _achatar(x, prefixo: str = "") -> dict[str, object]:
    if isinstance(x, dict):
        return {k: v for a, b in x.items() for k, v in _achatar(b, f"{prefixo}{a}/").items()}
    if isinstance(x, list):
        return {k: v for i, b in enumerate(x) for k, v in _achatar(b, f"{prefixo}{i}/").items()}
    return {prefixo.rstrip("/"): x}


def ler(caminho: Path) -> dict[str, float]:
    """Números do arquivo por chave: o caminho no YAML ou variável/região/setor/ano no espelho."""
    if caminho.suffix == ".parquet":
        d = pd.read_parquet(caminho)
        chaves = d.variavel + "/" + d.regiao + "/" + d.setor + "/" + d.ano.astype(str)
        return dict(zip(chaves, d.valor.astype(float), strict=True))
    plano = _achatar(yaml.safe_load(caminho.read_text("utf-8")))
    return {k: float(v) for k, v in plano.items() if _numero(v)}


def _calibrar(raiz: Path, script: str) -> None:
    """Roda um script de calibração da cópia com o PDE alterado (processo próprio)."""
    ler_excel, ler_parquet = pd.read_excel, pd.read_parquet

    def excel(fonte, *a, **k):  # as planilhas do PDE saem do zip em memória
        d = ler_excel(fonte, *a, **k)
        return _altera(d) if isinstance(fonte, io.BytesIO) else d

    def parquet(fonte, *a, **k):
        d = ler_parquet(fonte, *a, **k)
        if "pde2035/populacao_regional" in str(fonte):
            return _altera_parcelas(d)
        return _altera(d) if "pde2035" in str(fonte) else d

    pd.read_excel, pd.read_parquet = excel, parquet
    sys.argv = [script]
    sys.path[:0] = [str(raiz / "src"), str(raiz / "scripts")]
    try:
        runpy.run_path(str(raiz / f"scripts/{script}.py"), run_name="__main__")
    except SystemExit as e:
        if e.code:
            raise


def main() -> int:
    if len(sys.argv) == 3:
        _calibrar(Path(sys.argv[1]), sys.argv[2])
        return 0
    origem: dict[str, list[str]] = {}
    with tempfile.TemporaryDirectory() as tmp:
        raiz = Path(tmp) / "nems"
        for p in ("src", "scripts", "config", "contratos", "dados", "docs"):
            shutil.copytree(RAIZ / p, raiz / p)
        (raiz / "build").mkdir()
        (raiz / "build/fontes").symlink_to(RAIZ / "build/fontes")
        for s in CALIBRACOES:
            print(s, flush=True)
            r = subprocess.run(
                [sys.executable, __file__, str(raiz), s], cwd=raiz, capture_output=True, text=True
            )
            if r.returncode:
                raise SystemExit(f"{s} falhou:\n{r.stderr[-3000:]}")
        for nome in arquivos(RAIZ / RODADA):
            a, b = ler(RAIZ / nome), ler(raiz / nome)
            mudou = [k for k in a if k not in b or abs(b[k] - a[k]) > 1e-9 + 1e-7 * abs(a[k])]
            if mudou:
                origem[nome] = mudou
    (RAIZ / "dados/parametros/origem_pde.yaml").write_text(
        AVISO + yaml.safe_dump(origem, allow_unicode=True, sort_keys=False), "utf-8"
    )
    for k, v in origem.items():
        print(k, len(v), v[:8])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
