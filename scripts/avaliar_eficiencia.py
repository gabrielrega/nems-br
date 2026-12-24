"""A eficiência por safra explica o consumo por carro? E o desvio da gasolina contra o PDE?

1. Mede o consumo por km da frota Otto desde 2002 (FRT-5) e testa, por origem móvel, a equação da
   intensidade de uso (TDM-4) sem e com ele.
2. Decompõe a diferença da gasolina de 2035 entre o modelo e o PDE.
3. Roda a fase 5 com outros ganhos dos carros novos.

Grava docs/estimacao/eficiencia_frota.md.

    python scripts/avaliar_eficiencia.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from comparar_emissoes import rodar  # noqa: E402
from comparar_refino import _n  # noqa: E402

from nemsbr.tdm import estimacao as est  # noqa: E402
from nemsbr.tdm.constantes import TEP_M3, tep_por_m3_gasolina_c  # noqa: E402
from nemsbr.tdm.frota import MISTURA_ENSAIO, ConsumoSafra  # noqa: E402

FIM = 2025
ORIGENS = range(2010, FIM)
HORIZONTES = (1, 3, 5, 10)


def _ler(nome: str) -> pd.DataFrame:
    return pd.read_parquet(RAIZ / "dados/base" / nome)


def base() -> pd.DataFrame:
    cal = yaml.safe_load((RAIZ / "dados/parametros/calibracao_fase2.yaml").read_text("utf-8"))
    cal = cal["frota"]
    curvas = {k: tuple(v) for k, v in cal["sucateamento"].items()}
    peso = cal["peso_eletrificado"]
    emplac = _ler("anfavea/emplacamentos_leves.parquet")
    gas = tep_por_m3_gasolina_c(MISTURA_ENSAIO)
    hid = TEP_M3["etanol_hidratado"]
    energia = {"gasolina": gas, "flex": gas, "etanol": hid, "flex_etanol": hid}
    consumo = ConsumoSafra(_ler("frota/consumo_safra.parquet"), energia, FIM)
    anos = range(2001, FIM + 1)
    k = pd.DataFrame(
        [consumo.medias(emplac, a, curvas, peso, 0.0) for a in anos],
        index=anos,
        columns=["frota", "novos"],
    )
    k /= k.loc[FIM]
    pop = est.populacao_historica(
        _ler("ibge/populacao_estimada.parquet"), _ler("pde2035/populacao.parquet")
    )
    pop = np.exp(np.log(pop.reindex(range(pop.index.min(), pop.index.max() + 1))).interpolate())
    n = est.estoque_historico(emplac, curvas, anos)
    d = est.base_anual(
        _ler("anp/vendas_uf_mensal.parquet"),
        _ler("anp/precos_uf_mensal.parquet"),
        _ler("ibge/ipca_mensal.parquet"),
        _ler("ibge/pib_anual.parquet"),
        pop,
    )
    otto = n.gasolina + n.etanol + n.flex + peso * n.eletrificado
    d = d.join(otto.rename("frota_otto")).join(k)
    d["covid"] = (d.index == 2020).astype(int)
    d["ly"] = np.log(d.pib_volume / d.populacao)
    d["energia"] = np.log(d.e_otto / d.frota_otto)
    d["lk"] = np.log(d.frota)
    d["lcusto"] = np.log(d.custo_otto)
    return d


def preparar(d: pd.DataFrame, com_eficiencia: bool) -> pd.DataFrame:
    """Com a eficiência, a variável é o uso (energia − consumo por km), e o custo é por km."""
    x = d.copy()
    lk = x.lk if com_eficiencia else 0.0
    x["li"], x["lc"] = x.energia - lk, x.lcusto + lk
    x["li1"] = x.li.shift()
    return x.dropna(subset=["li", "li1", "ly", "lc"])


def origem_movel(d: pd.DataFrame, com_eficiencia: bool | None) -> dict[int, list[float]]:
    """Erro absoluto da energia por veículo, %, por horizonte, com coeficientes só do passado e
    renda, preço e consumo por km realizados. None = passeio aleatório. 2020 fica fora."""
    x = preparar(d, bool(com_eficiencia))
    erros: dict[int, list[float]] = {}
    for o in ORIGENS:
        treino = x.loc[:o]
        f = "li ~ li1 + ly + lc" + (" + covid" if o >= 2020 else "")
        p = smf.ols(f, treino).fit().params if com_eficiencia is not None else None
        li = x.li[o]
        for a in range(o + 1, FIM + 1):
            if p is not None:
                li = p.Intercept + p.li1 * li + p.ly * x.ly[a] + p.lc * x.lc[a]
            if a != 2020:
                erros.setdefault(a - o, []).append(100 * abs(math.exp(li - x.li[a]) - 1))
    return erros


def main() -> int:
    d = base()
    L = [
        "# Eficiência dos veículos leves por safra (gerado)",
        "",
        "Gerado por `scripts/avaliar_eficiencia.py`. Consumo por km de cada safra: Inventário de "
        "emissões veiculares (IEMA, MMA e CCAC, 2025), tabela 22.",
        "",
        "## O consumo por km caiu, e o consumo por carro não",
        "",
        "Índices, 2025 = 1. A frota é pesada pelo uso (FRT-4).",
        "",
        "| | 2002 | 2010 | 2015 | 2020 | 2025 |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    anos = (2002, 2010, 2015, 2020, 2025)
    energia = np.exp(d.energia - d.energia[FIM])
    for rot, s in (
        ("consumo por km, carros novos", d.novos),
        ("consumo por km, frota", d.frota),
        ("energia por veículo da frota Otto", energia),
        ("uso implícito (energia / consumo por km)", energia / d.frota),
    ):
        L.append(f"| {rot} | {' | '.join(_n(s[a], 2) for a in anos)} |")
    livre = smf.ols("li ~ li1 + ly + lc + lk + covid", preparar(d, False)).fit(cov_type="HC1")
    ritmo = 100 * ((d.frota[2010] / d.frota[FIM]) ** (1 / 15) - 1)
    L += [
        "",
        f"A frota melhorou {_n(ritmo, 1)}% ao ano de 2010 a 2025. Posto na equação da intensidade "
        f"de uso com coeficiente livre, o consumo por km sai com {_n(livre.params.lk, 2)} "
        f"(erro-padrão {_n(livre.bse.lk, 2)}). Se a eficiência reduzisse a "
        "energia na mesma proporção, seria 1.",
        "",
        "## Origem móvel",
        "",
        "Erro médio da energia por veículo, %, partidas de 2010 a 2024, com renda, preços e "
        "consumo por km realizados e coeficientes só do passado.",
        "",
        f"| | {' | '.join(f'{h} ano' + 's' * (h > 1) for h in HORIZONTES)} | todos |",
        "|---|" + "---:|" * (len(HORIZONTES) + 1),
    ]
    for rot, v in (
        ("sem a eficiência (adotada)", False),
        ("com a eficiência, coeficiente 1", True),
        ("passeio aleatório", None),
    ):
        er = origem_movel(d, v)
        todos = np.mean([z for x in er.values() for z in x])
        L.append(
            f"| {rot} | {' | '.join(_n(np.mean(er[h]), 1) for h in HORIZONTES)} | {_n(todos, 1)} |"
        )

    ref = rodar()
    pde = _ler("pde2035/transporte_fontes.parquet").set_index("ano") * 1e3
    c = ref["transporte_consumo"]
    gas = c["gasolina_a"] + c["etanol_anidro"]
    hid = c["etanol_hidratado"]
    otto, otto_pde = gas + hid, pde.gasolina_c + pde.etanol_hidratado
    frota = ref["frota_leve", "otto_efetiva"]
    ano = 2035
    f_en = (otto[ano] / otto[FIM]) / (otto_pde[ano] / otto_pde[FIM])
    f_mix = (gas[ano] / otto[ano]) / (pde.gasolina_c[ano] / otto_pde[ano])
    f_tot = gas[ano] / pde.gasolina_c[ano]
    L += [
        "",
        "## De onde vem o desvio da gasolina em 2035",
        "",
        f"Gasolina C: {_n(gas[ano] / 1e3, 1)} milhões de tep no modelo e "
        f"{_n(pde.gasolina_c[ano] / 1e3, 1)} no PDE, {_n(100 * (f_tot - 1))}% a mais.",
        "",
        "| fator | modelo | PDE | contribuição |",
        "|---|---:|---:|---:|",
        f"| energia Otto, 2025 = 1 | {_n(otto[ano] / otto[FIM], 2)} | "
        f"{_n(otto_pde[ano] / otto_pde[FIM], 2)} | {_n(100 * math.log(f_en) / math.log(f_tot))}% |",
        f"| hidratado na energia Otto | {_n(100 * hid[ano] / otto[ano], 1)}% | "
        f"{_n(100 * pde.etanol_hidratado[ano] / otto_pde[ano], 1)}% | "
        f"{_n(100 * math.log(f_mix) / math.log(f_tot))}% |",
        f"| nível de 2025 | {_n(otto[FIM] / 1e3, 1)} | {_n(otto_pde[FIM] / 1e3, 1)} | "
        f"{_n(100 * math.log(otto[FIM] / otto_pde[FIM]) / math.log(f_tot))}% |",
        "",
        f"No modelo, a energia Otto cresce {_n(100 * (otto[ano] / otto[FIM] - 1))}%: a frota, "
        f"{_n(100 * (frota[ano] / frota[FIM] - 1))}%, e a energia por veículo, "
        f"{_n(100 * (otto[ano] / otto[FIM] / (frota[ano] / frota[FIM]) - 1))}%, puxada pela renda.",
        "",
        f"O volume de hidratado é quase o mesmo: {_n(hid[ano] / 1e3, 1)} milhões de tep no modelo "
        f"e {_n(pde.etanol_hidratado[ano] / 1e3, 1)} no PDE. A parcela dele é menor porque o total é "
        "maior. O desvio nasce, então, quase todo na energia Otto.",
        "",
        "## Cenários de eficiência",
        "",
        "Entrada `ganho_eficiencia`, % ao ano nos carros novos. Referência: 1%, a hipótese da EPE.",
        "",
        "| ganho dos carros novos | consumo por km da frota, 2035 (2050) "
        "| gasolina A, milhões de tep | emissões da gasolina, Mt | emissões totais, Mt |",
        "|---|---:|---:|---:|---:|",
    ]
    for g in (0.0, 1.0, 2.0, 3.0):
        e = ref if g == 1.0 else rodar({"ganho_eficiencia": g})

        def par(chave, div=1.0, casas=1, e=e):
            return f"{_n(e[(*chave, 2035)] / div, casas)} ({_n(e[(*chave, 2050)] / div, casas)})"

        L.append(
            f"| {_n(g)}% | {par(('consumo_especifico', 'frota'), casas=2)} | "
            f"{par(('transporte_consumo', 'gasolina_a'), 1e3)} | "
            f"{par(('emissoes_fonte', 'gasolina'))} | {par(('emissoes', 'total'))} |"
        )
    (RAIZ / "docs/estimacao/eficiencia_frota.md").write_text("\n".join(L) + "\n", "utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
