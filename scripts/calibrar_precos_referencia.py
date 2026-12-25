"""Gera os preços e as tarifas de referência das demandas (fase 4, etapa 3, e fase 5).

Roda a fase 4 (ou a 5) de 2025 a 2050 com o Brent de referência, o PIB do PDE e a hidrologia padrão,
sem o espelho de preços de referência (as demandas não respondem a preço nessa rodada), e
grava os preços ao consumidor em dados/espelhos/precos_referencia.parquet. Nas rodadas
seguintes, as demandas respondem à razão entre o preço do ano e esse preço, então a rodada
de referência reproduz o PDE 2035. Rode de novo sempre que mudar a calibração da fase 4
(o teste test_precos_de_referencia_estao_atualizados avisa).

Na fase 5, o PIB é o da tendência e o arquivo é o precos_referencia_fase5.parquet. A mesma
rodada dá o pivô da volta da energia ao PIB, dados/espelhos/pivo_macro_fase5.parquet.

    python scripts/calibrar_precos_referencia.py [--rodada fase5]
"""

from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
from pathlib import Path

import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from nucleo.rodada import Rodada  # noqa: E402

PIVO_MACRO = "contratos/espelhos/pivo_macro_fase5.yaml"
SUFIXO = {"fase4": "", "fase5": "_fase5"}
ENTRADAS = {"cenario_brent": "referencia", "pib_delta": 0, "hidrologia": "recente"}


def pivo_macro(e: pd.DataFrame) -> None:
    fluxos = e.setor.str.endswith(("_exportacao", "_importacao"))
    precos = e.variavel.isin(["iem_preco_petroleo", "iem_preco_derivado"]) & fluxos
    partes = {
        "pivo_producao_petroleo": (e.variavel == "producao_petroleo") & (e.setor == "total"),
        "pivo_preco": precos,
        "pivo_volume": (e.variavel == "comercio_volume") & fluxos,
    }
    d = pd.concat([e[m & (e.regiao == "BR")].assign(variavel=v) for v, m in partes.items()])
    d = d[["variavel", "regiao", "setor", "ano", "valor"]].sort_values(["variavel", "setor", "ano"])
    d.to_parquet(RAIZ / "dados/espelhos/pivo_macro_fase5.parquet", index=False)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rodada", choices=list(SUFIXO), default="fase4")
    rodada = ap.parse_args().rodada
    nome = f"precos_referencia{SUFIXO[rodada]}"
    espelho = f"contratos/espelhos/{nome}.yaml"
    with tempfile.TemporaryDirectory() as tmp:
        raiz = Path(tmp)
        for pasta in ["config", "contratos", "dados"]:
            shutil.copytree(RAIZ / pasta, raiz / pasta)
        cfg = yaml.safe_load((raiz / f"config/rodadas/{rodada}.yaml").read_text("utf-8"))
        cfg["anos"] = {"inicio": 2025, "fim": 2050}
        cfg["entradas"].update(ENTRADAS)
        if "cenario_cambio" in cfg["entradas"]:
            cfg["entradas"]["cenario_cambio"] = "referencia"
            cfg["entradas"]["volta_ao_pib"] = "desligada"
            cfg["entradas"]["cenario_carbono"] = "zero"
        fora = (espelho, PIVO_MACRO)
        cfg["modulos"] = [m for m in cfg["modulos"] if m["contrato"] not in fora]
        (raiz / "config/rodadas/ref.yaml").write_text(yaml.safe_dump(cfg, allow_unicode=True))
        pasta = Rodada("config/rodadas/ref.yaml", raiz).executar(raiz / "saida")
        conv = pd.read_parquet(pasta / "convergencia.parquet")
        if not conv["convergiu"].all():
            raise SystemExit("a rodada de referência não convergiu")
        e = pd.read_parquet(pasta / "estado.parquet")
    p = e[e.variavel.isin(["preco_energia", "eletricidade_tarifa"])].copy()
    p["variavel"] = p["variavel"] + "_referencia"
    p = p[["variavel", "regiao", "setor", "ano", "valor"]].sort_values(["setor", "ano"])
    if rodada == "fase5":  # pivô da TDM-9
        d = e[(e.variavel == "preco_consumidor") & (e.setor == "diesel_b") & (e.regiao != "BR")]
        d = d.assign(variavel="preco_diesel_referencia", setor="total")[list(p.columns)]
        p = pd.concat([p, d.sort_values(["regiao", "ano"])], ignore_index=True)
    p.to_parquet(RAIZ / f"dados/espelhos/{nome}.parquet", index=False)
    if rodada == "fase5":
        pivo_macro(e)
    piv = p[p.regiao == "BR"].pivot_table(
        index="ano", columns=["variavel", "setor"], values="valor"
    )
    print(piv.loc[[2025, 2030, 2035, 2050]].round(2).to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
