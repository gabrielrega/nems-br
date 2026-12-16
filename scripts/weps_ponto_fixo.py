"""Portão da W1: ponto fixo do IEO2023 nos módulos residencial e comercial.

Roda config/rodadas/weps_w1.yaml (entradas convergidas do restart) e compara o consumo que os
módulos devolvem com o consumo do restart, região por região e ano a ano, 2022–2050:
  1. pelo critério do próprio WEPS (GPA por região e ano > 3,5, tolerância de 2%);
  2. pela tolerância do plano: 0,5% por variável, região e ano, com piso de 2 trilhões de Btu.
Os EUA ficam à parte: no WEPS, os valores dos EUA são trocados pelos do AEO2023 depois dos
módulos (AEOoverwrite.py), então não são saída do módulo.

Grava docs/comparacao/weps_ponto_fixo.md só com estatísticas (sem os valores da EIA).

    python scripts/weps_ponto_fixo.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from nucleo.rodada import Rodada  # noqa: E402
from weps import ULTIMO_ANO, ULTIMO_ANO_HISTORICO  # noqa: E402
from weps.convergencia import anos_de_checagem, convergiu, gpa_regional, notas  # noqa: E402

TOL_PLANO = 0.005
PISO = 2.0
FORA = ["USA"]


def comparar(estado: pd.DataFrame) -> pd.DataFrame:
    ref = pd.read_parquet(RAIZ / "build/weps/barramento_ieo2023_r.parquet")
    chaves = ["regiao", "setor", "ano"]
    m = estado[estado.variavel == "weps_consumo"][[*chaves, "valor"]].merge(
        ref[ref.variavel == "weps_consumo"][[*chaves, "valor"]],
        on=chaves,
        suffixes=("_modelo", "_restart"),
    )
    m = m[m.ano > ULTIMO_ANO_HISTORICO].set_index(chaves)
    conv = yaml.safe_load((RAIZ / "build/weps/parametros_convergencia.yaml").read_text("utf-8"))
    tol = pd.Series({(r, s): v for s, por in conv["quantidade"].items() for r, v in por.items()})
    tol.index.names = ["regiao", "setor"]
    tol_cel = tol.reindex(m.index.droplevel("ano")).set_axis(m.index)
    t = notas(m["valor_modelo"], m["valor_restart"], tol_cel, piso=PISO)
    return m.join(t)


def resumo(tab: pd.DataFrame) -> dict:
    sem = tab[~tab.index.get_level_values("regiao").isin(FORA)]
    dentro = sem["variacao"].abs() <= TOL_PLANO
    gpa = gpa_regional(sem)
    anos = anos_de_checagem(ULTIMO_ANO_HISTORICO, ULTIMO_ANO)
    fora = (
        sem[~dentro]
        .reset_index()
        .groupby(["setor", "regiao"])["variacao"]
        .agg(celulas="count", maior=lambda x: float(x.abs().max()))
    )
    return {
        "celulas": int(len(sem)),
        "dentro": int(dentro.sum()),
        "gpa": gpa,
        "anos": anos,
        "convergiu": convergiu(gpa, anos),
        "fora": fora,
        "eua": float(tab.xs("USA", level="regiao")["variacao"].abs().max()),
    }


def main() -> int:
    pasta = Rodada("config/rodadas/weps_w1.yaml", RAIZ).executar()
    estado = pd.read_parquet(pasta / "estado.parquet")
    tab = comparar(estado)
    r = resumo(tab)
    g = r["gpa"][[a for a in r["anos"] if a in r["gpa"].columns]]
    linhas = [
        "# Ponto fixo do IEO2023: módulos residencial e comercial (W1)",
        "",
        "Gerado por `scripts/weps_ponto_fixo.py`. Compara o consumo que os módulos portados "
        "devolvem, com as entradas convergidas do restart do caso de referência do IEO2023, com "
        "o consumo gravado no próprio restart, de 2022 a 2050, nas 15 regiões fora os EUA.",
        "",
        "## Resultado",
        "",
        f"- Critério do WEPS (GPA > 3,5 em todas as regiões nos anos de checagem): "
        f"**{'atendido' if r['convergiu'] else 'não atendido'}**. Menor GPA regional: "
        f"{g.min().min():.3f}; média: {g.mean().mean():.3f}.",
        f"- Tolerância do plano (0,5% com piso de {PISO:g} trilhões de Btu): "
        f"{r['dentro']} de {r['celulas']} células ({r['dentro'] / r['celulas']:.2%}).",
        f"- EUA (trocados pelo AEO2023 no WEPS, fora da comparação): maior diferença "
        f"{r['eua']:.1%}.",
        "",
        "## Células acima de 0,5%",
        "",
        "| combustível e setor | região | células | maior diferença |",
        "|---|---|---:|---:|",
    ]
    for (s, reg), x in r["fora"].iterrows():
        linhas.append(f"| {s} | {reg} | {int(x['celulas'])} | {x['maior']:.2%} |")
    linhas += [
        "",
        "## Por que nem tudo fica em 0,5%",
        "",
        "Dentro de uma iteração do WEPS, os módulos de demanda rodam antes dos de oferta "
        "(eletricidade, WHAM), que regravam os preços no restart. O restart final traz, "
        "então, os preços da última passada da oferta, não os que a demanda viu. Onde esses "
        "preços ainda mudavam na última iteração, a demanda recalculada com eles se afasta do "
        "restart. O WEPS para quando o GPA passa de 3,5 com tolerância de 2%, não quando cada "
        "célula fica em 0,5%. As diferenças acima de 0,5% estão no óleo combustível comercial "
        "(rs_cm, cujo preço muda de 2021 para 2022 e fica constante depois), na eletricidade "
        "da África (el_rs e el_cm, preço do IEMM resolvido de 3 em 3 anos) e no gás natural "
        "comercial da Índia.",
        "",
    ]
    (RAIZ / "docs/comparacao/weps_ponto_fixo.md").write_text("\n".join(linhas), "utf-8")
    print("\n".join(linhas[6:12]))
    print(r["fora"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
