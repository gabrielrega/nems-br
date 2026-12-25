"""Que atividade move o diesel dos caminhões? Escolhe os motores e calibra a TDM-8 (fase 5).

No TDM do NEMS, as toneladas-milha dos caminhões seguem a produção de cada setor, com
elasticidade 1.
Aqui, sem série pública longa de toneladas-quilômetro, testa combinações dos valores adicionados da
agropecuária, da transformação, da extrativa e dos serviços (com o comércio) contra o PIB e contra a
equação da fase 2 (TDM-6), por origem móvel, no diesel rodoviário do BEN e no diesel B da ANP. A
parcela das rodovias na carga é testada com a produção das ferrovias (ANTT, desde 2006). A
resposta ao preço (TDM-9) é estimada em variações anuais no Brasil e num painel de estados. Gera:

  dados/parametros/calibracao_frete.yaml
  docs/estimacao/diesel_caminhoes.md

    python scripts/avaliar_diesel.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from calibrar_eletricidade import _figura  # noqa: E402
from comparar_refino import _n  # noqa: E402

from nemsbr.dados import mercado  # noqa: E402

ANO_BASE = 2025
AVISO = "# Gerado por scripts/avaliar_diesel.py. Não edite à mão.\n"
SETORES = ["agropecuaria", "transformacao", "extrativa", "servicos"]
ORIGENS = range(2008, ANO_BASE)
HORIZONTES = (1, 3, 5, 10)
# Toneladas-quilômetro em 2021, por notas fiscais eletrônicas (ONTL, junho de 2026)
ANO_MATRIZ, RODOVIA_2021, FERROVIA_2021 = 2021, 0.685, 0.151
JANELA_TENDENCIA = 10
PESOS = {"agropecuaria": 0.3, "servicos": 0.7}  # escolhidos na grade abaixo
ELASTICIDADE_PRECO, INERCIA_PRECO, MINIMO_PRECO = -0.3, 0.65, -1.5  # TDM-9; ver preco_md
VIZINHOS = {
    "AC": "AM RO", "AL": "PE SE BA", "AM": "RR PA MT RO AC", "AP": "PA",
    "BA": "SE AL PE PI TO GO MG ES", "CE": "RN PB PE PI", "DF": "GO MG", "ES": "BA MG RJ",
    "GO": "TO BA MG MS MT DF", "MA": "PA TO PI", "MG": "BA ES RJ SP MS GO DF",
    "MS": "MT GO MG SP PR", "MT": "AM PA TO GO MS RO", "PA": "AP AM MT TO MA RR",
    "PB": "RN CE PE", "PE": "PB CE PI BA AL", "PI": "MA TO BA PE CE", "PR": "SP MS SC",
    "RJ": "SP MG ES", "RN": "CE PB", "RO": "AC AM MT", "RR": "AM PA", "RS": "SC", "SC": "PR RS",
    "SE": "AL BA", "SP": "MG RJ PR MS", "TO": "PA MA PI BA GO MT",
}  # fmt: skip
REA = "https://periodicos.ufv.br/rea/article/download/11671/6843/59968"
IJEEP = "https://www.econjournals.com/index.php/ijeep/article/download/8787/4918/22142"
GRADE = [
    (a / 10, t / 10, e / 10, round(1 - (a + t + e) / 10, 1))
    for a in range(11)
    for t in range(11 - a)
    for e in range(min(3, 11 - a - t))
]


def dados() -> tuple[pd.DataFrame, dict[str, pd.Series]]:
    va = pd.read_parquet(RAIZ / "dados/base/ibge/va_setorial.parquet")
    va = va.pivot(index="ano", columns="setor", values="valor")
    b = pd.read_parquet(RAIZ / "dados/base/ben/ben_consolidado.parquet")
    b = b[(b.conta_id == "rodoviario") & b.fonte_id.isin(["oleo_diesel", "biodiesel"])]
    v = pd.read_parquet(RAIZ / "dados/base/anp/vendas_uf_mensal.parquet")
    series = {
        "BEN, rodoviário": b.groupby("ano").valor.sum(),
        "ANP, diesel B": v[v.produto == "diesel_b"].groupby("ano").m3.sum(),
    }
    return va / va.loc[ANO_BASE], series


def indice(va: pd.DataFrame, pesos) -> pd.Series:
    return (va[SETORES] * np.array(pesos)).sum(axis=1)


def erros(y: pd.Series, z: pd.Series | None, origens, fim: int = ANO_BASE) -> dict[int, list]:
    """Erro absoluto, %, com o consumo proporcional a `z` a partir do observado na partida.
    None = passeio aleatório."""
    out: dict[int, list] = {}
    for o in origens:
        for a in range(o + 1, fim + 1):
            fator = 1.0 if z is None else z[a] / z[o]
            out.setdefault(a - o, []).append(100 * abs(y[o] * fator / y[a] - 1))
    return out


def erros_tdm6(y: pd.Series, pib: pd.Series, origens) -> dict[int, list]:
    """A equação da fase 2 (ajuste parcial no PIB), com coeficientes só do passado."""
    d = pd.DataFrame({"y": np.log(y), "z": np.log(pib)}).dropna()
    d["y1"], d["covid"] = d.y.shift(), (d.index == 2020).astype(float)
    d = d.dropna()
    out: dict[int, list] = {}
    for o in origens:
        p = smf.ols("y ~ y1 + z" + (" + covid" if o >= 2020 else ""), d.loc[:o]).fit().params
        x = d.y[o]
        for a in range(o + 1, ANO_BASE + 1):
            x = p.Intercept + p.y1 * x + p.z * d.z[a]
            out.setdefault(a - o, []).append(100 * abs(np.exp(x - d.y[a]) - 1))
    return out


def ferrovias(atividade: pd.Series) -> pd.DataFrame:
    """Produção das ferrovias por unidade de atividade (2025 = 1) e parcelas de ferrovias e rodovias
    na carga. A carga total segue a atividade e os demais modos ficam com a parcela de 2021."""
    t = pd.read_csv(RAIZ / "dados/base/transporte/ferrovia_tku.csv").set_index("ano").bilhoes_tku
    t = t.reindex(range(t.index.min(), t.index.max() + 1)).interpolate()
    r = t / atividade.reindex(t.index)
    ferro = FERROVIA_2021 * r / r[ANO_MATRIZ]
    rodo = RODOVIA_2021 + FERROVIA_2021 - ferro
    return pd.DataFrame({"tku": t, "relativa": r / r[ANO_BASE], "ferrovia": ferro, "rodovia": rodo})


def testar_parcela(f: pd.DataFrame) -> dict[str, dict[int, list]]:
    """Erro da parcela das ferrovias, em pontos: a última contra a tendência de 10 anos."""
    out: dict[str, dict[int, list]] = {"constante": {}, "tendencia": {}}
    x = f.ferrovia
    for o in range(x.index.min() + JANELA_TENDENCIA, ANO_BASE):
        passo = (x[o] - x[o - JANELA_TENDENCIA]) / JANELA_TENDENCIA
        for a in range(o + 1, ANO_BASE + 1):
            out["constante"].setdefault(a - o, []).append(100 * abs(x[o] - x[a]))
            out["tendencia"].setdefault(a - o, []).append(100 * abs(x[o] + (a - o) * passo - x[a]))
    return out


def precos_uf() -> pd.DataFrame:
    """Preço real (R$ de 2025/l) e vendas do diesel B por UF e ano, de 2002 a 2025."""
    chave = ["ano", "mes", "uf"]
    p, v = (
        pd.read_parquet(RAIZ / f"dados/base/anp/{n}_uf_mensal.parquet").query(
            "produto == 'diesel_b' and 2002 <= ano <= @ANO_BASE"
        )
        for n in ("precos", "vendas")
    )
    ipca = pd.read_parquet(RAIZ / "dados/base/ibge/ipca_mensal.parquet")
    ipca["n"] = ipca.ipca / ipca.ipca[ipca.ano == ANO_BASE].mean()
    d = p.dropna(subset=["preco_revenda"]).merge(v[[*chave, "m3"]], on=chave)
    d = d.merge(ipca[["ano", "mes", "n"]], on=["ano", "mes"])
    d["gasto"] = d.preco_revenda / d.n * d.m3
    g = d.groupby(["uf", "ano"])[["gasto", "m3"]].sum().reset_index()
    return g.assign(preco=g.gasto / g.m3)


def com_preco(z: pd.Series, preco: pd.Series, e: float, origem: int) -> pd.Series:
    """Atividade vezes o efeito do preço (TDM-9) contado desde a partida."""
    x, out = 0.0, {origem: z[origem]}
    for a in range(origem + 1, ANO_BASE + 1):
        x = INERCIA_PRECO * x + (1 - INERCIA_PRECO) * e * np.log(preco[a] / preco[origem])
        out[a] = z[a] * np.exp(x)
    return pd.Series(out)


def preco_md(z: pd.Series, series: dict[str, pd.Series]) -> list[str]:
    u = precos_uf()
    t = u.groupby("ano")[["gasto", "m3"]].sum()
    br = t.gasto / t.m3
    L = [
        "",
        "## A resposta ao preço (TDM-9)",
        "",
        "Variação anual do consumo contra a da atividade e a do preço real (ANP) no ano e nos "
        "dois anteriores. A tabela dá a soma dos três coeficientes do preço, com o erro-padrão.",
        "",
        "| Brasil | 2005–2025 | até 2019 | sem 2020–2022 |",
        "|---|---:|---:|---:|",
    ]
    for nome, y in series.items():
        lp = np.log(br).diff()
        d = pd.DataFrame(
            {"dy": np.log(y).diff(), "dz": np.log(z).diff(), "p0": lp}
            | {f"p{k}": lp.shift(k) for k in (1, 2)}
        ).dropna()
        cel = []
        for x in (d, d.loc[:2019], d.drop([2020, 2021, 2022])):
            k = smf.ols("dy ~ dz + p0 + p1 + p2", x).fit().t_test("p0 + p1 + p2 = 0")
            cel.append(f"{_n(float(np.squeeze(k.effect)), 2)} ({_n(float(np.squeeze(k.sd)), 2)})")
        L.append(f"| {nome} | {' | '.join(cel)} |")
    w = u.pivot(index="ano", columns="uf", values="m3").mean()
    lp = np.log(u.pivot(index="ano", columns="uf", values="preco"))
    viz = {}
    for k, nomes in VIZINHOS.items():
        n = [f"UF_{x}" for x in nomes.split()]
        viz[f"UF_{k}"] = (lp[n] * w[n]).sum(axis=1) / w[n].sum()
    x = pd.DataFrame(
        {
            "dy": np.log(u.pivot(index="ano", columns="uf", values="m3")).diff().stack(),
            "dp": lp.diff().stack(),
            "dv": pd.DataFrame(viz).diff().stack(),
        }
    ).dropna()
    x = x.rename_axis(["ano", "uf"]).reset_index()
    fit = smf.wls("dy ~ dp + dv + C(ano)", x, weights=x.uf.map(w)).fit(
        cov_type="cluster", cov_kwds={"groups": x.uf.astype("category").cat.codes}
    )
    k = fit.t_test("dp + dv = 0")
    L += [
        "",
        f"**Entre os estados**, com efeito de ano, a resposta ao próprio preço é "
        f"{_n(fit.params.dp, 2)} ({_n(fit.bse.dp, 2)}), e o preço dos vizinhos puxa "
        f"{_n(fit.params.dv, 2)} ({_n(fit.bse.dv, 2)}) para o outro lado. É caminhão abastecendo "
        "onde está mais barato, o que não reduz o consumo do país. Somados, "
        f"{_n(float(np.squeeze(k.effect)), 2)} ({_n(float(np.squeeze(k.sd)), 2)}).",
        "",
        "**Estimativas publicadas para o Brasil** (curto / longo prazo):",
        "",
        "| estudo | dados | preço |",
        "|---|---|---:|",
        "| Luz (2015) | séries, 2001–2014 | −0,30 / −0,40 |",
        "| Cardoso e Jesus | séries, 2003–2018 | −0,16 / −0,46 |",
        "| Reis (2016) | 2001–2012 | −0,27 |",
        "| Iooty et al. (2009) | 1970–2005 | −0,63 |",
        f"| [Revista de Economia e Agronegócio]({REA}) | estados, 2002–2016 | −0,53 |",
        f"| [Uchôa et al.]({IJEEP}) | municípios, 2007–2016 | −1,36 |",
        "",
        "As quatro primeiras são citadas pela quinta; não li os originais. As de estados e "
        "municípios incluem o abastecimento no vizinho.",
        "",
        "**Teste por origem móvel**, com a atividade e o preço realizados (partidas de 2008 a "
        "2024):",
        "",
        "| elasticidade de longo prazo | " + " | ".join(series) + " |",
        "|---:|---:|---:|",
    ]
    for e in (0.0, -0.1, -0.2, -0.3, -0.46, -0.8, -1.36):
        cel = []
        for y in series.values():
            v = []
            for o in ORIGENS:
                v += [k for q in erros(y, com_preco(z, br, e, o), [o]).values() for k in q]
            cel.append(f"{_n(np.mean(v), 1)}%")
        L.append(f"| {_n(e, 2)} | {' | '.join(cel)} |")
    L += [
        "",
        f"O preço real subiu {_n(100 * (br[ANO_BASE] / br[2010] - 1))}% de 2010 a 2025, e o "
        "diesel por unidade de atividade não caiu. No nível, portanto, a resposta ao preço piora a "
        "previsão: algo que não está na equação compensou.",
        "",
        "**Escolha.** A resposta existe nas variações anuais, e o nível não a confirma. Por isso "
        "ela age só no desvio do preço em relação à rodada de referência: a referência fica com a "
        f"regra que menos erra, e os cenários respondem. Elasticidade de "
        f"{_n(ELASTICIDADE_PRECO, 1)} no longo prazo, entre as estimativas acima e "
        "abaixo das de séries publicadas, "
        f"com {_n(100 * (1 - INERCIA_PRECO))}% do efeito no primeiro ano (Cardoso e Jesus). A "
        "entrada `elasticidade_diesel` muda o valor, de 0 a −1,5.",
    ]
    return L


def media(e: dict[int, list]) -> float:
    return float(np.mean([z for x in e.values() for z in x]))


def main() -> int:
    va, series = dados()
    final = mercado.ler_zip(RAIZ / "build/fontes/pde_relatorio_final.zip")
    dem = mercado._arquivo(final, "02_Demanda")
    rodovia = _figura(dem, "Figura 2-5").iloc[:, 0]
    veiculos = pd.read_csv(RAIZ / "dados/base/emissoes/diesel_por_veiculo.csv")
    veiculos["total"] = veiculos.diesel_mil_m3 + veiculos.biodiesel_mil_m3
    caminhoes = float(veiculos[veiculos.grupo == "caminhao"].total.sum() / veiculos.total.sum())
    adotado = indice(va, [PESOS.get(s, 0.0) for s in SETORES])

    L = [
        "# O diesel dos caminhões e a atividade (gerado)",
        "",
        "Gerado por `scripts/avaliar_diesel.py`. Erro médio, %, partidas de 2008 a 2024, com a "
        "atividade realizada.",
        "",
    ]
    for nome, y in series.items():
        L += [
            f"## {nome}",
            "",
            f"| | {' | '.join(f'{h} ano' + 's' * (h > 1) for h in HORIZONTES)} | todos |",
            "|---|" + "---:|" * (len(HORIZONTES) + 1),
        ]
        igual = [0.3, 0.7, 0.0, 0.0]
        linhas = {
            "passeio aleatório": erros(y, None, ORIGENS),
            "PIB, ajuste parcial (TDM-6, fase 2)": erros_tdm6(y, va.pib, ORIGENS),
            "PIB, proporcional": erros(y, va.pib, ORIGENS),
            "30% agropecuária, 70% transformação": erros(y, indice(va, igual), ORIGENS),
            "30% agropecuária, 70% serviços (adotada)": erros(y, adotado, ORIGENS),
        }
        for rot, e in linhas.items():
            cel = " | ".join(_n(np.mean(e[h]), 1) for h in HORIZONTES)
            L.append(f"| {rot} | {cel} | {_n(media(e), 1)} |")
        melhores = sorted((media(erros(y, indice(va, g), ORIGENS)), g) for g in GRADE)[:3]
        texto = "; ".join(
            f"{_n(100 * g[0])}/{_n(100 * g[1])}/{_n(100 * g[2])}/{_n(100 * g[3])} ({_n(m, 1)}%)"
            for m, g in melhores
        )
        # pesos escolhidos só com o passado de cada partida
        frete_ante, pib_ante = [], []
        for o in range(2014, ANO_BASE):
            g = min(GRADE, key=lambda g: media(erros(y, indice(va, g), range(2003, o), fim=o)))  # noqa: B023
            frete_ante += [x for v in erros(y, indice(va, g), [o]).values() for x in v]
            pib_ante += [x for v in erros(y, va.pib, [o]).values() for x in v]
        L += [
            "",
            f"Melhores pesos da grade, em agropecuária/transformação/extrativa/serviços: {texto}.",
            "",
            f"Com os pesos escolhidos só com o passado (partidas de 2014 a 2024), o erro é "
            f"{_n(np.mean(frete_ante), 1)}%, contra {_n(np.mean(pib_ante), 1)}% do PIB.",
            "",
        ]
    f = ferrovias(adotado)
    erro = testar_parcela(f)
    com = adotado.reindex(f.index) * (1 - caminhoes + caminhoes * f.rodovia / f.rodovia[ANO_BASE])
    L += [
        "## A parcela das rodovias",
        "",
        "A última medida do país é de 2021: rodovias com 68,5% das toneladas-quilômetro e "
        "ferrovias com 15,1% (ONTL, notas fiscais). As de outros anos usam outros métodos e não "
        "formam série. A produção das ferrovias existe por ano (ANTT); a carga total aqui segue a "
        "atividade.",
        "",
        "| ano | ferrovias, bilhões de tku | por unidade de atividade, 2025 = 1 | parcela das "
        "ferrovias |",
        "|---:|---:|---:|---:|",
    ]
    for a in (2006, 2010, 2015, 2018, 2020, 2022, 2025):
        v = f.loc[a]
        L.append(f"| {a} | {_n(v.tku)} | {_n(v.relativa, 2)} | {_n(100 * v.ferrovia, 1)}% |")
    L += [
        "",
        f"Partidas de {f.index.min() + JANELA_TENDENCIA} a 2024: manter a última parcela erra "
        f"{_n(media(erro['constante']), 1)} ponto, e seguir a tendência de {JANELA_TENDENCIA} "
        f"anos, {_n(media(erro['tendencia']), 1)}.",
        "",
        "| erro do diesel, partidas de 2008 a 2024 | parcela constante | parcela que se observou |",
        "|---|---:|---:|",
    ]
    for nome, y in series.items():
        a, b = (media(erros(y, z, ORIGENS)) for z in (adotado, com))
        L.append(f"| {nome} | {_n(a, 1)}% | {_n(b, 1)}% |")
    L += [""]
    y = series["BEN, rodoviário"]
    x = pd.DataFrame({"dy": np.log(y).diff(), "dz": np.log(adotado).diff()}).dropna()
    r = smf.ols("dy ~ dz - 1", x).fit(cov_type="HC1")
    razao = y / y[ANO_BASE] / va.pib
    L += [
        "## O que fica na TDM-8",
        "",
        f"- Elasticidade 1, como no NEMS. Estimada nas variações anuais de {x.index.min()} a "
        f"{x.index.max()}: {_n(r.params.dz, 2)} (erro-padrão {_n(r.bse.dz, 2)}).",
        f"- O diesel por unidade de PIB subiu {_n(100 * (1 / razao[2010] - 1))}% de 2010 a 2025. "
        "Não há ganho de eficiência no agregado.",
        "- Parcela das rodovias na carga: constante. A entrada `ferrovia: pde` põe a do PDE 2035 "
        f"(figura 2-5), que vai de {_n(100 * rodovia[ANO_BASE], 1)}% em 2025 a "
        f"{_n(100 * rodovia[2035], 1)}% em 2035, e serve só de comparação. Vale para os caminhões, "
        f"{_n(100 * caminhoes)}% do diesel rodoviário em 2024 (inventário do MMA).",
    ]
    L += preco_md(adotado, series)
    (RAIZ / "docs/estimacao/diesel_caminhoes.md").write_text("\n".join(L) + "\n", "utf-8")
    s = np.interp(range(ANO_BASE, 2036), rodovia.index, rodovia.to_numpy())
    cal = {
        "ano_base": ANO_BASE,
        "pesos": PESOS,
        "elasticidade": 1.0,
        "parcela_caminhoes": round(caminhoes, 6),
        "preco": {
            "elasticidade": ELASTICIDADE_PRECO,
            "lambda": INERCIA_PRECO,
            "minimo": MINIMO_PRECO,
        },
        "parcela_rodoviaria": {ANO_BASE + i: round(float(v), 6) for i, v in enumerate(s)},
    }
    (RAIZ / "dados/parametros/calibracao_frete.yaml").write_text(
        AVISO + yaml.safe_dump(cal, allow_unicode=True, sort_keys=False), "utf-8"
    )
    print("\n".join(L))
    print(cal)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
