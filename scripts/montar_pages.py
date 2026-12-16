"""Monta a versão on-line (GitHub Pages) da interface com o Shinylive.

O Shinylive roda o Shiny for Python no navegador (Pyodide), sem servidor. Este script
junta num diretório o app, os pacotes do núcleo e do NEMS-BR e os arquivos de
configuração, contratos e dados, e exporta o site estático para `site/`.

    python scripts/montar_pages.py            # gera site/
    python -m http.server -d site 8008        # testa localmente
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
PACOTE = RAIZ / "build" / "app_online"
SITE = RAIZ / "site"


def main() -> int:
    shutil.rmtree(PACOTE, ignore_errors=True)
    shutil.rmtree(SITE, ignore_errors=True)
    PACOTE.mkdir(parents=True)
    shutil.copy(RAIZ / "src" / "interface" / "app.py", PACOTE / "app.py")
    ignorar = shutil.ignore_patterns("__pycache__", "*.pyc")
    for pkg in ["nucleo", "nemsbr", "interface"]:  # interface: desenho das passagens
        shutil.copytree(RAIZ / "src" / pkg, PACOTE / pkg, ignore=ignorar)
    for pasta in ["config", "contratos", "dados"]:
        shutil.copytree(RAIZ / pasta, PACOTE / pasta, ignore=ignorar)
    # Pacotes que o Pyodide precisa carregar além dos que o Shinylive detecta sozinho.
    (PACOTE / "requirements.txt").write_text("pyyaml\npyarrow\nhighspy\npyomo\n", encoding="utf-8")
    subprocess.run(
        [shutil.which("shinylive") or "shinylive", "export", str(PACOTE), str(SITE)], check=True
    )
    (SITE / ".nojekyll").write_text("", encoding="utf-8")
    print(f"site gerado em {SITE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
