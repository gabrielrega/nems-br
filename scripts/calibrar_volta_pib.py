"""Volta da energia ao PIB (fase 5): coeficientes, teste com a história e variáveis novas.

O coeficiente do ganho de renda vem de Adler e Sosa (FMI, WP/11/283). A história brasileira serve de
teste: comércio de petróleo e derivados (ANP, desde 2000), PIB e setores (IBGE) e câmbio (BCB).
Gera:

  dados/parametros/calibracao_volta_pib.yaml
  config/variaveis_volta_pib.yaml e config/dimensoes_volta_pib.yaml
  docs/estimacao/volta_ao_pib.md

O pivô (produção, preços e volumes da rodada de referência) sai de calibrar_precos_referencia.py.

    python scripts/calibrar_volta_pib.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from avaliar_macro import contas  # noqa: E402

ANO_BASE = 2025
# FMI, WP/11/283: p.p. de crescimento por 1 p.p. do PIB de choque, no ano e no seguinte
RESPOSTA = (0.13, 0.08)
AVISO = "# Gerado por scripts/calibrar_volta_pib.py. Não edite à mão.\n"


def historia() -> pd.DataFrame:
    """Por ano, % do PIB ou %: ganho de renda, crescimento do PIB, parte da extrativa e saldo."""
    b = RAIZ / "dados/base"
    corrente, volume = contas("corrente"), contas("volume")
    cambio = pd.read_parquet(b / "bcb/cambio_mensal.parquet").groupby("ano").cambio.mean()
    pib = corrente.pib / cambio  # milhões de US$
    t = pd.read_parquet(b / "anp/comercio_exterior_anual.parquet")
    t["q"] = t.mil_bbl_dia * np.where(t.operacao == "exportacao", 1, -1) * 365 / 1e3
    t = t.set_index(["ano", "produto_id", "operacao"])
    p, q = t.usd_por_bbl.unstack(0), t.q.unstack(0)
    ganho = {
        a: 100 * ((p[a] - p[a - 1]) * (q[a] + q[a - 1]) / 2).sum() / pib[a - 1]
        for a in range(int(p.columns.min()) + 1, ANO_BASE + 1)
    }
    cresce = 100 * np.log(volume.pib).diff()
    peso = (corrente.extrativa / corrente.pib).shift()
    ext = 100 * peso * np.log(volume.extrativa).diff()
    d = pd.DataFrame({"ganho": pd.Series(ganho), "pib": cresce, "extrativa": ext})
    d["resto"] = d.pib - d.extrativa
    d["saldo"] = 100 * (p * q).sum() / pib
    return d.loc[min(ganho) : ANO_BASE]


def regressao(y: pd.Series, x: pd.Series) -> tuple[float, float, float]:
    """Inclinação, erro-padrão e R² de y contra x, com constante."""
    xc, yc = x - x.mean(), y - y.mean()
    b = float((xc * yc).sum() / (xc**2).sum())
    u = yc - b * xc
    ep = float(np.sqrt((u**2).sum() / (len(x) - 2) / (xc**2).sum()))
    return b, ep, float(1 - (u**2).sum() / (yc**2).sum())


def main() -> int:
    iem = yaml.safe_load((RAIZ / "dados/parametros/iem_br.yaml").read_text("utf-8"))
    fluxos = [*iem["petroleo"], *iem["derivados"]]
    pib = float(contas("corrente").pib[ANO_BASE])
    cal = {
        "ano_base": ANO_BASE,
        "resposta": list(RESPOSTA),
        "pib_ano_base": round(pib, 1),
        "fluxos": fluxos,
        "notas": [
            "resposta: variação do PIB (log) por unidade de ganho de renda (fração do PIB), no ano "
            "e no seguinte; FMI, WP/11/283. O volume entra pelo valor adicionado, sem "
            "multiplicador.",
        ],
    }
    (RAIZ / "dados/parametros/calibracao_volta_pib.yaml").write_text(
        AVISO + yaml.safe_dump(cal, allow_unicode=True, sort_keys=False, width=100), "utf-8"
    )

    def var(descricao: str, unidade: str, setores: list[str], piso: float) -> dict:
        d = {"descricao": descricao, "unidade": unidade, "regioes": ["BR"]}
        return d | {"setores": setores, "piso": piso}

    variaveis = {
        "pivo_producao_petroleo": var(
            "Produção de petróleo na rodada de referência", "mil bbl/d", ["total"], 1.0
        ),
        "pivo_preco": var(
            "Preço do comércio exterior na rodada de referência", "US$ de 2025/bbl", fluxos, 0.01
        ),
        "pivo_volume": var(
            "Volume do comércio exterior na rodada de referência", "mil bbl/d", fluxos, 0.001
        ),
        "pib_energia": var(
            "Volta da energia ao PIB, em relação à rodada de referência: ganho de renda, efeito do "
            "preço e efeito do volume",
            "fração do PIB",
            ["volta_ganho", "volta_preco", "volta_volume"],
            0.001,
        ),
    }
    dimensoes = {
        "volta_ganho": "Ganho de renda com o preço do petróleo e derivados",
        "volta_preco": "Efeito do preço no PIB",
        "volta_volume": "Efeito da produção de petróleo no PIB",
    }
    for nome, d in (("variaveis", {"variaveis": variaveis}), ("dimensoes", {"setores": dimensoes})):
        (RAIZ / f"config/{nome}_volta_pib.yaml").write_text(
            AVISO + yaml.safe_dump(d, allow_unicode=True, sort_keys=False, width=100), "utf-8"
        )
    documentar(historia())
    return 0


def documentar(d: pd.DataFrame) -> None:
    def n(x: float, casas: int = 1) -> str:
        return f"{x:.{casas}f}".replace(".", ",").replace("-", "−")

    sem = d.drop([2020, 2021])
    casos = [
        ("PIB contra ganho de renda", d.pib, d.ganho),
        ("idem, sem 2020 e 2021", sem.pib, sem.ganho),
        ("resto do PIB contra extrativa", d.resto, d.extrativa),
        ("idem, sem 2020 e 2021", sem.resto, sem.extrativa),
    ]
    L = [
        "# Volta da energia ao PIB (gerado)",
        "",
        "Gerado por `scripts/calibrar_volta_pib.py`. Ganho de renda: variação do preço de cada "
        "produto (petróleo e derivados, ANP) vezes o comércio líquido, em % do PIB.",
        "",
        "| ano | saldo externo, % do PIB | ganho de renda, % do PIB | PIB, % |",
        "|---:|---:|---:|---:|",
    ]
    for a in (2005, 2010, 2015, 2018, 2020, 2021, 2022, 2023, 2024, 2025):
        v = d.loc[a]
        L.append(f"| {a} | {n(v.saldo)} | {n(v.ganho, 2)} | {n(v.pib)} |")
    L += [
        "",
        f"## A história brasileira não mede o efeito ({d.index.min()} a {d.index.max()})",
        "",
        "| regressão | coeficiente | erro-padrão | R² |",
        "|---|---:|---:|---:|",
    ]
    for nome, y, x in casos:
        b, ep, r2 = regressao(y, x)
        L.append(f"| {nome} | {n(b)} | {n(ep)} | {n(100 * r2, 0)}% |")
    L += [
        "",
        f"- **Preço.** O maior ganho, em 2021, foi de {n(d.ganho.max(), 2)}% do PIB, e o país só "
        "passou a exportador líquido relevante em 2017. O coeficiente é impreciso e absorve a "
        "queda e a volta da pandemia. O adotado vem do FMI (WP/11/283, painel de "
        "países): 1 ponto do PIB de choque muda o PIB em "
        f"{n(RESPOSTA[0], 2)}% no ano e mais {n(RESPOSTA[1], 2)}% no seguinte.",
        "- **Volume.** Se o petróleo tirasse recursos dos outros setores, o resto do PIB cresceria "
        "menos quando a extrativa cresce, com coeficiente perto de −1. Não há sinal disso, mas o "
        "erro também é grande. O modelo soma o valor adicionado do petróleo por inteiro, sem "
        "multiplicador.",
    ]
    (RAIZ / "docs/estimacao/volta_ao_pib.md").write_text("\n".join(L) + "\n", "utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    raise SystemExit(main())
