"""Baixa o pacote público do WEPS do IEO2023 e extrai o que a trilha WEPS usa.

Nada disso vai para o repositório (build/ é ignorado pelo git): o projeto guarda só métodos,
referências e o hash do pacote. O arquivo tem cerca de 470 MB.

    python scripts/weps_baixar.py
"""

from __future__ import annotations

import hashlib
import sys
import urllib.request
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
URL = "https://www.eia.gov/outlooks/ieo/WEPS_IEO23_code_for_public_release_final.zip"
SHA256 = "dc34fd80a02f291979ae16b3da7f9bf9c43e44d3d4c497481cc28084c7feb36c"
PREFIXO = "Code_for_public_release_final/"
ARQUIVOS = [
    "Inputs/Restart_final_R.hdf5",  # restart convergido do caso de referência
    "Inputs/Restart_final_HP.hdf5",  # casos de preço alto e baixo, para testar o WHAM
    "Inputs/Restart_final_LP.hdf5",
    "Inputs/MainInput-RefCase.xlsx",  # tolerâncias de convergência
    "RunConfig/runconfig.IEO.xlsx",
    "Inputs/TranBase.xml",  # parâmetros do módulo de transportes (W3)
    "Inputs/Restart_final_HM.hdf5",  # PIB alto e baixo: respostas e testes da W3
    "Inputs/Restart_final_LM.hdf5",
    "Source/models/aeoreader/data/NEMS_to_WEPS_mapping.xls",  # nomes do AEO no WEPS (W3)
    "Source/models/residential/inputs/ResInput.xlsx",
    "Source/models/commercial/inputs/ComInput.xlsx",
]
PASTAS = [  # tabelas de dados do WHAM (W2); o código AIMMS fica só no pacote
    "Source/models/WHAM/data/",
    "Source/models/WHAM/Inputs/",
]
DESTINO = RAIZ / "build/weps/ieo2023"


def main() -> int:
    zipado = RAIZ / "build/fontes/weps_ieo2023.zip"
    zipado.parent.mkdir(parents=True, exist_ok=True)
    if not zipado.exists():
        print(f"baixando {URL}")
        with urllib.request.urlopen(URL, timeout=1800) as r, zipado.open("wb") as f:  # noqa: S310
            while bloco := r.read(1 << 20):
                f.write(bloco)
    sha = hashlib.sha256(zipado.read_bytes()).hexdigest()
    if sha != SHA256:
        raise SystemExit(f"hash diferente do esperado: {sha}")
    DESTINO.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zipado) as z:
        pastas = tuple(PREFIXO + p for p in PASTAS)
        extras = [n[len(PREFIXO) :] for n in z.namelist() if n.startswith(pastas)]
        for rel in [*ARQUIVOS, *(n for n in extras if not n.endswith("/"))]:
            alvo = DESTINO / rel
            alvo.parent.mkdir(parents=True, exist_ok=True)
            with z.open(PREFIXO + rel) as fonte:
                alvo.write_bytes(fonte.read())
    print(f"extraído em {DESTINO}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
