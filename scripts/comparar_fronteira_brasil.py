"""O Brasil nos três lados da fronteira: NEMS-BR, WEPS da rodada ligada e IEO2023 da EIA.

Grava docs/comparacao/fronteira_brasil.md. Leva cerca de 4 minutos.

    python scripts/comparar_fronteira_brasil.py
"""

from __future__ import annotations

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
sys.path.insert(0, str(RAIZ / "src"))

from comparar_ligacao_brasil import n, rodar  # noqa: E402

from weps import fronteira  # noqa: E402

MOSTRA = [2026, 2030, 2035, 2050]
SITUACAO = {
    "igual": "Ligado, igual nos dois modelos",
    "diferenca": "Ligado, com diferença de definição",
    "separado": "O WEPS tem, ainda sem ligação",
    "sem_modulo": "O WEPS desta trilha ainda não calcula",
}
GRUPOS = {
    "restart": "Dados publicados do IEO2023",
    "wham": "Porte do WHAM",
    "edificios": "Edifícios",
}


def main() -> int:
    f = fronteira.ler(RAIZ)
    tabela = rodar("nems_weps")
    lados = {
        "NEMS-BR": fronteira.do_barramento(f, tabela, "nems"),
        "WEPS, ligado": fronteira.do_barramento(f, tabela, "weps"),
        "EIA, IEO2023": fronteira.da_eia(
            f, RAIZ / "build/weps/ieo2023/Inputs/Restart_final_R.hdf5"
        ),
    }
    doc = [
        "# A fronteira do Brasil entre o NEMS-BR e o WEPS",
        "",
        "Gerado por `scripts/comparar_fronteira_brasil.py`, da tabela "
        "`config/fronteira_brasil.yaml` e da rodada `nems_weps` no cenário de "
        "referência. A EIA é comparação, e não alvo: o "
        "IEO2023 usa um Brent mais alto e dados até 2021 ou 2022.",
        "",
        "## Valores",
        "",
        "| Grandeza | Lado | " + " | ".join(map(str, MOSTRA)) + " |",
        "|---|---|" + "---:|" * len(MOSTRA),
    ]
    for k, i in f["itens"].items():
        nome = f"{i['nome']}, {i['unidade']}"
        for lado, valores in lados.items():
            if k in valores:
                x = valores[k]
                casas = 2 if abs(x[MOSTRA]).max() < 20 else 0
                doc.append(
                    f"| {nome} | {lado} | " + " | ".join(n(x[a], casas) for a in MOSTRA) + " |"
                )
                nome = ""
    doc += [
        "",
        "## Definições",
        "",
        "| Grandeza | Situação | Definição | Tratamento |",
        "|---|---|---|---|",
    ]
    doc += [
        f"| {i['nome']} | {SITUACAO[i['ligacao']]} | {i['definicao']} | {i['tratamento']} |"
        for i in f["itens"].values()
    ]
    doc += [
        "",
        "## O que ainda sai de uma parcela da América do Sul e Central",
        "",
        "`tests/test_fronteira_brasil.py` falha se aparecer outro dado assim.",
        "",
        "| Onde | Dado |",
        "|---|---|",
    ]
    doc += [
        f"| {GRUPOS[g]} | {t} (`{k}`) |" for g, d in f["parcelas"].items() for k, t in d.items()
    ]
    texto = "\n".join(doc) + "\n"
    (RAIZ / "docs/comparacao/fronteira_brasil.md").write_text(texto, "utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
