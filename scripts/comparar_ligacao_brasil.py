"""O WHAM com e sem o Brasil do NEMS-BR, em três preços do petróleo.

Grava docs/comparacao/weps_wham_brasil.md.

    python scripts/comparar_ligacao_brasil.py
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from nucleo.rodada import Rodada  # noqa: E402

MOSTRA = [2025, 2030, 2035, 2040, 2050]
FATORES = {1.0: "Referência", 0.5: "Metade do Brent", 2.0: "Dobro do Brent"}


def rodar(config: str, **entradas) -> pd.DataFrame:
    with tempfile.TemporaryDirectory() as t:
        r = Rodada(f"config/rodadas/{config}.yaml", RAIZ, entradas)
        pasta = r.executar(Path(t) / "saida", trilha=False)
        e = pd.read_parquet(pasta / "estado.parquet")
    return e.pivot_table(index=["variavel", "regiao", "setor"], columns="ano", values="valor")


def n(x: float, casas: int = 1) -> str:
    return f"{x:.{casas}f}".replace(".", ",").replace("-", "−")


def main() -> int:
    com = {f: rodar("weps_w2_brasil", fator_brent=f) for f in FATORES}
    sem = {f: rodar("weps_w2", fator_brent=f) for f in FATORES}
    linhas = [
        ("Petróleo do Brasil", ("weps_petroleo_producao", "BRZ", "total")),
        ("Importação líquida de petróleo", ("weps_petroleo_importacao_liquida", "BRZ", "total")),
        ("Petróleo, Opep do Oriente Médio", ("weps_petroleo_producao", "MID_OPEC", "total")),
        ("Gás do Brasil, com as perdas", ("weps_gas_producao", "BRZ", "total")),
        ("Importação líquida de gás", ("weps_gas_importacao_liquida", "BRZ", "total")),
        ("Gasolina, US$/MMBtu", ("weps_wham_preco", "BRZ", "gasoline")),
        ("Gás no atacado, US$/MMBtu", ("weps_wham_preco", "BRZ", "natgas")),
    ]
    doc = [
        "# O Brasil do NEMS-BR dentro do WHAM",
        "",
        "Gerado por `scripts/comparar_ligacao_brasil.py`. Petróleo em milhões de b/d, gás em "
        "bilhões de pés cúbicos por dia, preços em US$ de 2015. *Ligado*: a produção do Brasil sai "
        "do HSM-BR (`weps_w2_brasil`). *Solto*: o WHAM decide até o teto (`weps_w2`).",
    ]
    for f, nome in FATORES.items():
        b = com[f].loc[("brent", "MUNDO", "total")]
        doc += [
            "",
            f"## {nome}",
            "",
            "Brent, US$ de 2025: " + "; ".join(f"{n(b[a], 0)} em {a}" for a in MOSTRA) + ".",
            "",
            "| | Rodada | " + " | ".join(map(str, MOSTRA)) + " |",
            "|---|---|" + "---:|" * len(MOSTRA),
        ]
        for titulo, chave in linhas:
            for rotulo, t in (("ligado", com[f]), ("solto", sem[f])):
                x = t.loc[chave]
                doc.append(
                    f"| {titulo if rotulo == 'ligado' else ''} | {rotulo} | "
                    + " | ".join(n(x[a]) for a in MOSTRA)
                    + " |"
                )
        desvio = (
            com[f].loc[("weps_petroleo_producao", "BRZ", "total")]
            - com[f].loc[("producao_petroleo", "BR", "total")] / 1000
        ).loc[2025:]
        doc += ["", f"Maior desvio entre o HSM-BR e o WHAM ligado: {n(desvio.abs().max(), 3)}."]
    doc.append("")
    (RAIZ / "docs/comparacao/weps_wham_brasil.md").write_text("\n".join(doc), "utf-8")
    print("\n".join(doc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
