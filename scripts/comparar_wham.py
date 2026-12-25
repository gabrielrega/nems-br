"""WHAM (W2) contra o IEO2023: três casos da EIA e a explicação das diferenças.

Roda o WHAM com as demandas e o Brent dos casos de referência, preço alto e preço baixo do restart e
compara com a produção e os preços que a EIA gravou. Os tetos de produção fictícios do
pacote dão lugar aos públicos (src/weps/wham_tetos.py). Duas variantes medem o efeito dos tetos: a
dos fictícios e uma de **diagnóstico**, em que o teto de cada região é
a maior produção que a própria EIA projeta para ela. Ela usa a resposta da EIA e serve só para
mostrar quanto da diferença vem dos tetos: nenhuma rodada do modelo a usa.

Grava docs/comparacao/weps_wham.md.

    python scripts/comparar_wham.py
"""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from weps import wham, wham_dados, wham_entradas, wham_tetos  # noqa: E402
from weps.wham_modulo import MMBTU, precos_ieo  # noqa: E402

ANOS = list(range(2022, 2051))
MOSTRA = [2025, 2030, 2035, 2040, 2050]
CASOS = {"R": "Referência", "HP": "Preço alto", "LP": "Preço baixo"}
PRECOS = {
    "gasoline": ("pmgtr", "Gasolina"),
    "distillate": ("pdstr", "Diesel"),
    "kerojet": ("pjftr", "Querosene de aviação"),
    "lpg_rf": ("plgtr", "GLP"),
    "natgas": ("pngpg", "Gás no atacado"),
}


def ieo_da_oferta(d) -> dict[str, str]:
    x = d.regioes[["IEO Region Code", "WHAM Supply Region"]].dropna().drop_duplicates()
    return {"sup_" + s: i for i, s in x.itertuples(index=False)}


def petroleo(d, e, r) -> tuple[pd.DataFrame, pd.DataFrame]:
    ieo = ieo_da_oferta(d)
    m = wham.producao(r, wham.PETROLEO)[ANOS]
    x = e.petroleo.groupby(level=0).sum()[ANOS]
    x = x.groupby(ieo).sum()
    return m.groupby(ieo).sum().reindex(x.index, fill_value=0.0), x


def gas(d, e, r) -> tuple[pd.DataFrame, pd.DataFrame]:
    m = pd.DataFrame({a: wham.gas_total(d, e, r[a]) for a in ANOS})
    x = e.gas[ANOS]
    return m.groupby(ieo_da_oferta(d)).sum().reindex(x.index, fill_value=0.0), x


def tetos_da_eia(d, e):
    """Diagnóstico: tetos iguais à maior produção que a EIA projeta em cada região."""
    oleo = e.petroleo.groupby(level=0).sum()[ANOS].max(axis=1)
    ieo = ieo_da_oferta(d)
    alvo = e.gas[ANOS].max(axis=1)
    base = e.gas_hist.groupby(ieo).sum()
    return replace(
        d,
        max_petroleo={r: float(oleo.get(r, v)) for r, v in d.max_petroleo.items()},
        max_gas={
            r: float(e.gas_hist[r] * alvo[ieo[r]] / base[ieo[r]])
            / (1 + float(e.perda_arrendamento[r]))
            if base[ieo[r]] > 0
            else v
            for r, v in d.max_gas.items()
        },
    )


def erro_regional(m: pd.DataFrame, x: pd.DataFrame) -> float:
    """Soma das diferenças absolutas das regiões sobre a produção do mundo, média de 2025 a 2050."""
    a = [c for c in ANOS if c >= 2025]
    return float(((m - x).abs()[a].sum() / x[a].sum()).mean())


def n(x: float, casas: int = 1) -> str:
    return f"{x:.{casas}f}".replace(".", ",").replace("-", "−")


def main() -> int:
    d = wham_dados.carregar(RAIZ)
    ent = {c: wham_entradas.carregar(RAIZ, d, [2021, *ANOS], c) for c in CASOS}
    pacote, historia = d, ent["R"].gas_hist
    d = wham_tetos.aplicar(RAIZ, pacote, historia)
    res = {c: wham.rodar(d, ent[c], ANOS) for c in CASOS}
    diag = wham.rodar(tetos_da_eia(d, ent["R"]), ent["R"], ANOS)
    antigos = wham.rodar(pacote, ent["R"], ANOS)
    ficticia = wham_tetos.aplicar(RAIZ, wham_dados.carregar(RAIZ, "pacote"), historia)
    fic = wham.rodar(ficticia, ent["R"], ANOS)

    doc = [
        "# WHAM contra o IEO2023 (W2)",
        "",
        "Gerado por `scripts/comparar_wham.py`. Produção em milhões de b/d (petróleo) e bilhões "
        "de pés cúbicos por dia (gás, com as perdas). As demandas e o Brent são os de cada "
        "caso da EIA; a produção dos EUA vem do AEO2023 nos dois lados, então não testa nada.",
        "",
        "## Produção mundial de petróleo, nos três casos de preço",
        "",
        "| Caso | Série | " + " | ".join(map(str, MOSTRA)) + " |",
        "|---|---|" + "---:|" * len(MOSTRA),
    ]
    for c, nome in CASOS.items():
        m, x = petroleo(d, ent[c], res[c])
        doc += [
            f"| {nome} | Brent, US$ de 2015/b | "
            + " | ".join(n(float(ent[c].brent[a]), 0) for a in MOSTRA)
            + " |",
            "| | Modelo | " + " | ".join(n(m[a].sum()) for a in MOSTRA) + " |",
            "| | EIA | " + " | ".join(n(x[a].sum()) for a in MOSTRA) + " |",
            "| | Opep do Oriente Médio, modelo | "
            + " | ".join(
                n(wham.producao(res[c], wham.PETROLEO).loc["sup_MID_OPEC", a]) for a in MOSTRA
            )
            + " |",
            "| | Opep do Oriente Médio, EIA | "
            + " | ".join(
                n(ent[c].petroleo.groupby(level=0).sum().loc["sup_MID_OPEC", a]) for a in MOSTRA
            )
            + " |",
        ]

    pior = {}
    for c, nome in CASOS.items():
        m, x = petroleo(d, ent[c], res[c])
        dif = (m.sum() / x.sum() - 1).loc[[a for a in ANOS if a >= 2023]]
        pior[nome] = f"{nome.lower()}, {n(100 * dif[dif.abs().idxmax()])}% em {dif.abs().idxmax()}"
    doc += ["", "Maior diferença do mundo, de 2023 a 2050: " + "; ".join(pior.values()) + "."]

    for titulo, f in (("Petróleo", petroleo), ("Gás natural", gas)):
        m, x = f(d, ent["R"], res["R"])
        g, _ = f(d, ent["R"], diag)
        doc += [
            "",
            f"## {titulo} por região, caso de referência",
            "",
            "| Região | 2035, modelo | EIA | com os tetos da EIA | 2050, modelo | EIA | "
            "com os tetos da EIA |",
            "|---|" + "---:|" * 6,
        ]
        for r in x.index:
            if x.loc[r, [2035, 2050]].max() < 0.05 and m.loc[r, [2035, 2050]].max() < 0.05:
                continue
            doc.append(
                f"| {r} | "
                + " | ".join(n(t.loc[r, a]) for a in (2035, 2050) for t in (m, x, g))
                + " |"
            )
        doc.append(
            "| **Mundo** | "
            + " | ".join(n(t[a].sum()) for a in (2035, 2050) for t in (m, x, g))
            + " |"
        )
        k, _ = f(ficticia, ent["R"], fic)
        h, _ = f(pacote, ent["R"], antigos)
        doc += [
            "",
            f"Diferença regional média de 2025 a 2050 (soma das diferenças absolutas sobre "
            f"a produção do mundo): **{n(100 * erro_regional(m, x))}%**; com os "
            f"tetos fictícios do pacote, {n(100 * erro_regional(h, x))}%; com os tetos da EIA, "
            f"{n(100 * erro_regional(g, x))}%; com a capacidade de refino fictícia do pacote, "
            f"{n(100 * erro_regional(k, x))}%.",
        ]

    ajuste = wham.ajuste_precos(d, ent["R"], ent["R"].precos_gas_2021)
    finais = {
        a: precos_ieo(
            ent["R"], wham.precos_finais(d, wham.precos_atacado(d, ent["R"], res["R"][a]), ajuste)
        )
        for a in ANOS
    }
    doc += [
        "",
        "## Preços, caso de referência",
        "",
        "US$ de 2015 por milhão de Btu. A diferença é a média, fora os EUA e em módulo, de 2025 "
        "a 2050. A variação compara o quanto o preço muda de 2025 a 2050 no modelo e na EIA.",
        "",
        "| Produto | Diferença média | Maior região | Brasil 2035, modelo | EIA | Variação "
        "2025–2050, modelo | EIA |",
        "|---|---:|---|---:|---:|---:|---:|",
    ]
    regioes_glp = {ent["R"].parcela[r][0] for (r, c) in d.precos_calibracao if c == "lpg_rf"}
    for c, (var, nome) in PRECOS.items():
        m = pd.DataFrame({a: {r: v for (r, k), v in finais[a].items() if k == c} for a in ANOS})
        x = ent["R"].precos[var].reindex(m.index)[ANOS]
        a = [k for k in ANOS if k >= 2025]
        rel = (m / x - 1).abs()[a].mean(axis=1).drop("USA")
        fora = m.index != "USA"
        dm, dx = (float((t.loc[fora, 2050] / t.loc[fora, 2025] - 1).mean()) for t in (m, x))
        doc.append(
            f"| {nome} | {n(100 * rel.mean())}% | {rel.idxmax()} ({n(100 * rel.max(), 0)}%) | "
            f"{n(m.loc['BRZ', 2035])} | {n(x.loc['BRZ', 2035])} | {n(100 * dm)}% | {n(100 * dx)}% |"
        )
        if c == "lpg_rf":  # o ajuste de 2021 da EIA leva o diferencial do GLP em dobro
            somado = pd.Series(0.0, m.index)
            somado[[r for r in m.index if r in regioes_glp]] = -d.diferencial_gasolina[c]
            corr = m.add(somado / MMBTU[c], axis=0)
            glp = float((corr / x - 1).abs()[a].mean(axis=1).drop("USA").mean())
    doc += [
        "",
        f"**GLP:** no original, o ajuste de 2021 é calculado sobre um preço que já traz o "
        f"diferencial do GLP para a gasolina ({n(d.diferencial_gasolina['lpg_rf'], 0)} US$/b), e "
        f"depois somado a um preço sem ele. Nas regiões com GLP calibrado, o preço da EIA sai "
        f"{n(-d.diferencial_gasolina['lpg_rf'], 0)} US$/b acima do observado que ela usou. O porte "
        f"não repete isso. Repetindo, a diferença média do GLP cairia para {n(100 * glp)}%.",
    ]

    falta = []
    for c, nome in CASOS.items():
        t = {
            (k[6:], a): v
            for a, r in res[c].items()
            for k, v in r.folgas.items()
            if k.startswith("falta") and v > 0.01
        }
        if t:
            (onde, ano), v = max(t.items(), key=lambda i: i[1])
            falta.append(f"{nome}: {len(t)} casos, o maior {onde} em {ano}, {n(v, 2)}")
    doc += [
        "",
        "## O que explica as diferenças",
        "",
        "- **Petróleo do Brasil.** O teto é o pico da rodada de referência do NEMS-BR, 4,7 "
        "milhões de b/d. A EIA, de 2023, tem 3,2 em 2035, abaixo dos 3,8 que a ANP "
        "registrou em 2025. Aqui o modelo se afasta da EIA porque o dado é mais novo.",
        "- **Gás.** Os tetos vêm do GECF, que é de 2025. No Oriente Médio, eles somam 112 "
        "bilhões de pés cúbicos por dia, sem as perdas, abaixo do que a EIA projeta para "
        "2050; na Índia, a parcela da região dá menos do que a EIA espera. Na África, a "
        "produção vai além da EIA.",
        "- **Petróleo das outras regiões.** Segue com os tetos fictícios do pacote. O do "
        "Canadá fica abaixo do que ele já produz, e a produção para no valor do STEO.",
        "- **Repartição do gás.** A regra da EIA divide o aumento por igual entre as "
        "regiões que não estão no teto; errar quem está no teto muda todas as outras.",
        "- **Preço do gás.** Vem do Brent dividido por uma razão por região, que no pacote "
        "também é fictícia.",
        "- **O que resta com os tetos da EIA** não foi decomposto. Candidatos: as "
        "capacidades de refino e a repartição da demanda e dos preços entre as sub-regiões "
        "(África, por exemplo), que aqui usa o PIB dos países que estão no restart.",
        "",
        "## Demanda não atendida",
        "",
        "; ".join(falta) + "." if falta else "Nenhuma nos três casos.",
        "",
    ]
    (RAIZ / "docs/comparacao/weps_wham.md").write_text("\n".join(doc), "utf-8")
    print("\n".join(doc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
