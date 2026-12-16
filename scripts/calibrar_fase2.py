"""Estima e calibra a fase 2 (primeiro laço: IEM-BR, preços, transporte, etanol, macro).

Gera:
  dados/parametros/tdm_br.yaml            coeficientes estimados e os adotados no modelo
  dados/parametros/calibracao_fase2.yaml  valores do ano base por macrorregião
  dados/espelhos/premissas_fase2.parquet  premissas exógenas (PDE 2035 e regulação), 2025–2050
  docs/estimacao/tdm_br.md                relatório da estimação (gerado)

    python scripts/calibrar_fase2.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from nemsbr.retro import historico  # noqa: E402
from nemsbr.tdm import estimacao as est  # noqa: E402
from nemsbr.tdm.constantes import (  # noqa: E402
    FONTE_FATORES,
    LITROS_POR_BARRIL,
    TEP_M3,
    media_anual,
    mistura_anidro_mensal,
    mistura_biodiesel_mensal,
    tep_por_m3_gasolina_c,
)

ANO_BASE = 2025
HORIZONTE = range(2025, 2051)
REGIOES = ["N", "NE", "CO", "SE", "S"]
NOME_REGIAO_PDE = {
    "N": "Norte",
    "NE": "Nordeste",
    "CO": "Centro-Oeste",
    "SE": "Sudeste",
    "S": "Sul",
}
MISTURA_ANIDRO_FUTURA = 0.30  # E30, Resolução CNPE nº 9/2025
MISTURA_BIODIESEL_FUTURA = 0.15  # B15; o B16 previsto em lei ainda depende do CNPE
ELASTICIDADE_OFERTA_ETANOL = 0.75  # Costa et al. (2015), Economia Aplicada 19(4); edite aqui
AVISO = "# Gerado por scripts/calibrar_fase2.py. Não edite à mão.\n"
CABECALHO_REGIOES = (
    "| região | gasolina C (mil m³) | etanol hidratado (mil m³) | diesel B (mil m³) "
    "| s flex | preço gasolina C | preço etanol |\n|---|---:|---:|---:|---:|---:|---:|"
)


def _ler(nome: str) -> pd.DataFrame:
    return pd.read_parquet(RAIZ / "dados/base" / nome)


def _yaml(caminho: Path, dados: dict) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(
        AVISO + yaml.safe_dump(dados, allow_unicode=True, sort_keys=False), encoding="utf-8"
    )


def _estender(serie: pd.Series, anos) -> pd.Series:
    """Leva uma trajetória anual até 2050 com a taxa média dos últimos cinco anos dela."""
    s = serie.sort_index()
    ult = s.index.max()
    taxa = (s.loc[ult] / s.loc[ult - 5]) ** (1 / 5)
    out = {a: (s.loc[a] if a <= ult else s.loc[ult] * taxa ** (a - ult)) for a in anos}
    return pd.Series(out)


def _interp(pontos: pd.Series, anos) -> pd.Series:
    """Interpola linearmente entre os anos dados e mantém o último valor depois deles."""
    a = np.array(list(anos))
    return pd.Series(np.interp(a, pontos.index, pontos.to_numpy()), index=a)


def main() -> int:
    uf = yaml.safe_load((RAIZ / "config/dimensoes_uf.yaml").read_text("utf-8"))
    uf_ibge = {k: v["ibge"] for k, v in uf["mapeamento_uf"].items()}
    vendas, precos = _ler("anp/vendas_uf_mensal.parquet"), _ler("anp/precos_uf_mensal.parquet")
    ipca, pib = _ler("ibge/ipca_mensal.parquet"), _ler("ibge/pib_anual.parquet")
    pop = est.populacao_historica(
        _ler("ibge/populacao_estimada.parquet"), _ler("pde2035/populacao.parquet")
    )
    frota = _ler("pde2035/frota_leve.parquet")
    anos_flex = list(range(2008, 2051))
    sind = historico.fracao_flex(historico.carregar_compilado(RAIZ), anos_flex)
    fracao_flex = est.fracao_flex_unica(sind, est.fracao_flex_pde(frota), anos_flex)

    # --- Estimação ------------------------------------------------------------------------
    anual = est.base_anual(vendas, precos, ipca, pib, pop)
    r_otto, r_diesel = est.estimar_otto(anual), est.estimar_diesel(anual)
    painel = est.base_flex(vendas, precos, ipca, fracao_flex)
    r_flex = est.estimar_flex(painel)
    adotado = {
        "otto": {
            "lambda": r_otto.coef["le1"],
            "renda": r_otto.coef["ly"],
            "custo": r_otto.coef["lc"],
        },
        # O coeficiente do preço do diesel saiu positivo e não significativo; o modelo usa zero.
        "diesel": {"lambda": r_diesel.coef["ld1"], "pib": r_diesel.coef["lpib"], "preco": 0.0},
        "flex": {"gama": r_flex.coef["x"]},
        "etanol": {"elasticidade_oferta": ELASTICIDADE_OFERTA_ETANOL},
    }
    _yaml(
        RAIZ / "dados/parametros/tdm_br.yaml",
        {
            "ano_base_precos": f"R$ de {ANO_BASE} (IPCA)",
            "estimado": {
                r.nome: {
                    "formula": r.formula,
                    "amostra": r.amostra,
                    "n": r.n,
                    "coef": {k: round(v, 6) for k, v in r.coef.items()},
                    "erro_padrao": {k: round(v, 6) for k, v in r.erro_padrao.items()},
                    "r2": round(r.r2, 4),
                    "notas": r.notas,
                }
                for r in (r_otto, r_diesel, r_flex)
            },
            "adotado": {
                k: {kk: round(float(vv), 6) for kk, vv in v.items()} for k, v in adotado.items()
            },
            "fontes": {
                "elasticidade_oferta_etanol": "Costa, Burnquist, Valdes e Souza (2015), Supply "
                "Behavior of Hydrous Ethanol in Brazil, Economia Aplicada 19(4), 731-748: 0,75 "
                "(preço ao produtor). Aqui aplicada ao preço ao consumidor.",
                "fatores_de_conversao": FONTE_FATORES,
            },
        },
    )

    # --- Ano base por macrorregião ----------------------------------------------------------
    base = ipca.loc[ipca.ano == ANO_BASE, "ipca"].mean()
    v25 = vendas[vendas.ano == ANO_BASE].assign(regiao=lambda d: d.uf.map(uf_ibge))
    p25 = precos[precos.ano == ANO_BASE].merge(ipca, on=["ano", "mes"])
    p25["real"] = p25.preco_revenda * base / p25.ipca
    pv = p25.merge(v25, on=["ano", "mes", "uf", "produto"])
    vol = v25.groupby(["regiao", "produto"]).m3.sum().unstack() / 1e3  # mil m³
    pr = (
        pv.groupby(["regiao", "produto"])
        .apply(lambda g: np.average(g.real, weights=g.m3), include_groups=False)
        .unstack()
    )
    pr_br = pv.groupby("produto").apply(
        lambda g: np.average(g.real, weights=g.m3), include_groups=False
    )
    m25 = media_anual(mistura_anidro_mensal, ANO_BASE)
    b25 = media_anual(mistura_biodiesel_mensal, ANO_BASE)
    cambio = _ler("bcb/cambio_mensal.parquet")
    cambio25 = float(cambio.loc[cambio.ano == ANO_BASE, "cambio"].mean())
    iem = yaml.safe_load((RAIZ / "dados/parametros/iem_br.yaml").read_text("utf-8"))
    brent25 = iem["brent_ano_base"]
    paridade = {
        k: iem["derivados"][f"{k}_importacao"]["k"] * brent25 * cambio25 / LITROS_POR_BARRIL
        for k in ["gasolina_a", "oleo_diesel"]
    }
    p_eth_br = float(pr_br["etanol_hidratado"])
    tep_gc = tep_por_m3_gasolina_c(m25)
    f25 = float(_interp(fracao_flex, [ANO_BASE]).iloc[0])
    gama = adotado["flex"]["gama"]

    regioes = {}
    for r in REGIOES:
        e_gc = vol.loc[r, "gasolina_c"] * tep_gc
        e_hid = vol.loc[r, "etanol_hidratado"] * TEP_M3["etanol_hidratado"]
        s = e_hid / (e_gc + e_hid) / f25
        x = (
            pr.loc[r, "gasolina_c"]
            - pr.loc[r, "etanol_hidratado"] * tep_gc / TEP_M3["etanol_hidratado"]
        )
        regioes[r] = {
            "volume_gasolina_c": float(vol.loc[r, "gasolina_c"]),
            "volume_etanol_hidratado": float(vol.loc[r, "etanol_hidratado"]),
            "volume_diesel_b": float(vol.loc[r, "diesel_b"]),
            "preco_gasolina_c": float(pr.loc[r, "gasolina_c"]),
            "preco_etanol_hidratado": float(pr.loc[r, "etanol_hidratado"]),
            "preco_diesel_b": float(pr.loc[r, "diesel_b"]),
            # componentes fixos (tributos, margens, logística), em R$ de 2025/l
            "fixo_gasolina_c": float(
                pr.loc[r, "gasolina_c"] - (1 - m25) * paridade["gasolina_a"] - m25 * p_eth_br
            ),
            "diferencial_etanol": float(pr.loc[r, "etanol_hidratado"] - p_eth_br),
            "fixo_diesel_b": float(pr.loc[r, "diesel_b"] - (1 - b25) * paridade["oleo_diesel"]),
            "participacao_flex": float(s),
            "constante_logit": float(np.log(s / (1 - s)) - gama * x),
        }

    # Fatores que levam a energia das vendas da ANP ao consumo rodoviário do BEN.
    ben = _ler("ben/ben_consolidado.parquet")
    rod = ben[(ben.ano == ANO_BASE) & (ben.conta == "RODOVIÁRIO")].set_index("fonte").valor
    tot = vol.sum()
    e_ga = tot["gasolina_c"] * (1 - m25) * TEP_M3["gasolina_a"]
    e_an = tot["gasolina_c"] * m25 * TEP_M3["etanol_anidro"]
    e_hid = tot["etanol_hidratado"] * TEP_M3["etanol_hidratado"]
    e_da = tot["diesel_b"] * (1 - b25) * TEP_M3["diesel_a"]
    e_bio = tot["diesel_b"] * b25 * TEP_M3["biodiesel"]
    fatores_ben = {
        "gasolina_a": float(rod["GASOLINA"] / e_ga),
        "etanol": float(rod["ÁLCOOL ETÍLICO ANIDRO E HIDRATADO"] / (e_an + e_hid)),
        "diesel_a": float(rod["ÓLEO DIESEL"] / e_da),
        "biodiesel": float(rod["BIODIESEL"] / e_bio),
    }
    de = _ler("pde2035/demanda_etanol.parquet").set_index("ano")
    outros25 = float(
        (de.loc[ANO_BASE, "outros_energeticos"] + de.loc[ANO_BASE, "nao_energetico"]) * 1e3
    )  # mil m³
    demanda_etanol25 = float(tot["etanol_hidratado"] + tot["gasolina_c"] * m25 + outros25)
    pop_pde = _ler("pde2035/populacao.parquet").set_index("ano")["populacao"]
    pr_pde25 = _ler("pde2035/populacao_regional.parquet").set_index("ano").loc[ANO_BASE]
    pop25 = {r: float(pop_pde[ANO_BASE] * pr_pde25[NOME_REGIAO_PDE[r]]) for r in REGIOES}
    pop25["BR"] = float(pop_pde[ANO_BASE])
    _yaml(
        RAIZ / "dados/parametros/calibracao_fase2.yaml",
        {
            "ano_base": ANO_BASE,
            "unidades": {
                "precos": f"R$ de {ANO_BASE}/l",
                "volumes": "mil m³/ano",
                "energia": "10³ tep/ano",
            },
            "mistura_anidro_ano_base": round(m25, 6),
            "mistura_biodiesel_ano_base": round(b25, 6),
            "fracao_flex_ano_base": round(f25, 6),
            "cambio_ano_base": round(cambio25, 6),
            "brent_ano_base": brent25,
            "paridade_gasolina_a_ano_base": round(paridade["gasolina_a"], 6),
            "paridade_diesel_a_ano_base": round(paridade["oleo_diesel"], 6),
            "preco_etanol_ano_base": round(p_eth_br, 6),
            "etanol_outros_usos_ano_base": round(outros25, 3),
            "demanda_etanol_ano_base": round(demanda_etanol25, 3),
            "populacao_ano_base": {k: round(v, 6) for k, v in pop25.items()},
            "fatores_ben": {k: round(v, 6) for k, v in fatores_ben.items()},
            "fatores_tep_m3": {k: round(v, 6) for k, v in TEP_M3.items()},
            "regioes": {r: {k: round(v, 6) for k, v in d.items()} for r, d in regioes.items()},
        },
    )

    # --- Premissas (espelho do PDE 2035 e da regulação) -----------------------------------
    anos = list(HORIZONTE)
    taxas = _ler("pde2035/pib_taxas.parquet").set_index("periodo")["taxa"]
    pib_idx, x = {}, 1.0
    for a in anos:
        if a > ANO_BASE:
            x *= 1 + (taxas["2025-2030"] if a <= 2030 else taxas["2030-2035"])
        pib_idx[a] = x
    pop_br = _ler("pde2035/populacao.parquet").set_index("ano")["populacao"]
    pop_br = pd.Series({a: pop_br.loc[min(a, 2035)] for a in anos})
    pr_pde = _ler("pde2035/populacao_regional.parquet").set_index("ano")
    pop_reg = {r: pop_br * _interp(pr_pde[NOME_REGIAO_PDE[r]], anos) for r in REGIOES}
    tf = _ler("pde2035/transporte_fontes.parquet").set_index("ano")
    ref_otto = _estender(tf["gasolina_c"] + tf["etanol_hidratado"], anos)
    ref_diesel = _estender(tf["diesel_biodiesel"], anos)
    ref_etanol = _estender(de["total"], anos)
    outros = pd.Series(
        {
            a: (de.loc[min(a, 2035), "outros_energeticos"] + de.loc[min(a, 2035), "nao_energetico"])
            * 1e3
            for a in anos
        }
    )
    ff = _interp(fracao_flex.loc[ANO_BASE:], anos)

    linhas = []

    def add(var, reg, setor, serie):
        for a in anos:
            linhas.append(
                {"variavel": var, "regiao": reg, "setor": setor, "ano": a, "valor": float(serie[a])}
            )

    add("pib_indice", "BR", "total", pib_idx)
    add("pib_referencia", "BR", "total", pib_idx)
    add("populacao", "BR", "total", pop_br)
    for r in REGIOES:
        add("populacao", r, "total", pop_reg[r])
    add("cambio", "BR", "total", {a: cambio25 for a in anos})
    add(
        "mistura_anidro",
        "BR",
        "total",
        {a: (m25 if a == ANO_BASE else MISTURA_ANIDRO_FUTURA) for a in anos},
    )
    add(
        "mistura_biodiesel",
        "BR",
        "total",
        {a: (b25 if a == ANO_BASE else MISTURA_BIODIESEL_FUTURA) for a in anos},
    )
    add("fracao_flex", "BR", "total", ff)
    add("referencia_transporte", "BR", "otto", ref_otto / ref_otto[ANO_BASE])
    add("referencia_transporte", "BR", "diesel", ref_diesel / ref_diesel[ANO_BASE])
    add("referencia_transporte", "BR", "etanol", ref_etanol / ref_etanol[ANO_BASE])
    add("etanol_outros_usos", "BR", "total", outros)
    esp = pd.DataFrame(linhas)
    # a soma das macrorregiões fecha com o Brasil
    soma = esp[(esp.variavel == "populacao") & (esp.regiao != "BR")].groupby("ano").valor.sum()
    assert np.allclose(soma.to_numpy(), pop_br.to_numpy(), rtol=1e-3), "população não fecha"
    (RAIZ / "dados/espelhos").mkdir(parents=True, exist_ok=True)
    esp.to_parquet(RAIZ / "dados/espelhos/premissas_fase2.parquet", index=False)

    _relatorio(
        r_otto,
        r_diesel,
        r_flex,
        adotado,
        regioes,
        fatores_ben,
        f25,
        m25,
        cambio25,
        paridade,
        painel,
    )
    print("fase 2 calibrada; parâmetros adotados:", adotado)
    return 0


def _relatorio(
    r_otto, r_diesel, r_flex, adotado, regioes, fatores_ben, f25, m25, cambio25, paridade, painel
) -> None:
    def tabela(r):
        linhas = ["| termo | coeficiente | erro-padrão |", "|---|---:|---:|"]
        for k, v in r.coef.items():
            ep = r.erro_padrao.get(k)
            linhas.append(f"| {k} | {v:.4f} | {'' if ep is None else f'{ep:.4f}'} |")
        return "\n".join(linhas)

    lo = adotado["otto"]
    ld = adotado["diesel"]
    s = (
        f"""# Estimação do TDM-BR (gerado)

Gerado por `scripts/calibrar_fase2.py`. Preços em R$ de 2025 (IPCA). Dados: vendas e preços
mensais por UF da ANP, PIB (IBGE, tabela 1620), população (IBGE até 2009 e PDE 2035 desde
2010), composição da frota do PDE 2035. Fatores de conversão: {FONTE_FATORES}.

## 1. Demanda do ciclo Otto (análoga ao VMT do TDM)

`{r_otto.formula}` · {r_otto.amostra} · n = {r_otto.n} · R² = {r_otto.r2:.4f}

{tabela(r_otto)}

Elasticidades de longo prazo: renda {lo["renda"] / (1 - lo["lambda"]):.2f}; custo
{lo["custo"] / (1 - lo["lambda"]):.2f}.

## 2. Demanda de diesel B

`{r_diesel.formula}` · {r_diesel.amostra} · n = {r_diesel.n} · R² = {r_diesel.r2:.4f}

{tabela(r_diesel)}

O coeficiente do preço saiu positivo e não significativo. O modelo usa zero: o diesel não
responde a preço nesta fase. Elasticidade-PIB de longo prazo: {ld["pib"] / (1 - ld["lambda"]):.2f}.

## 3. Escolha da frota flex (análoga ao FLEXSHR)

`{r_flex.formula}` · {r_flex.amostra} · n = {r_flex.n}

Coeficiente da diferença de preço (R$ por litro de gasolina C equivalente em energia):
**{r_flex.coef["x"]:.4f}** (erro-padrão {r_flex.erro_padrao["x"]:.4f}).
No ponto médio de 2025, R$ 0,10 a mais de vantagem do etanol por litro equivalente aumenta a
participação do etanol entre os flex em cerca de {100 * 0.1 * r_flex.coef["x"] * 0.287 * 0.713:.1f}
ponto percentual.

A participação `s` é a energia do etanol hidratado dividida pela energia Otto vezes a fração
flex da frota do ciclo Otto ({f25:.3f} em 2025). A fração flex é uma série única: a frota
circulante do Sindipeças até 2025 (aproximada, `dados/base/retro/historico_motores.yaml`) e,
depois, esse nível na proporção da frota do PDE 2035. Teor de anidro mês a mês pelas portarias
(`VIGENCIA_ANIDRO` em `src/nemsbr/tdm/constantes.py`).

Com a amostra de 2020–2025 e a frota do PDE, o coeficiente era 0,505 (erro-padrão 0,070); o
teste retroativo mostrou que ele respondia pouco ao preço relativo de 2011–2017
(`docs/retro.md`). Na amostra 2010–2025 ele dobra e é robusto a efeitos de ano e a
tendências por UF. Os efeitos de ano mostram uma quebra de nível entre 2010 e 2011–2012 (crise
de oferta do etanol de 2011) que os preços não explicam; depois deles, ficam estáveis.

## Ano base por macrorregião (2025)

Câmbio médio de 2025: R$ {cambio25:.4f}/US$. Paridade de importação implícita, R$/l:
gasolina A {paridade["gasolina_a"]:.3f}; diesel A {paridade["oleo_diesel"]:.3f}.
Teor médio de anidro em 2025: {m25:.4f}.

"""
        + CABECALHO_REGIOES
        + """
"""
        + "\n".join(
            f"| {r} | {d['volume_gasolina_c']:,.0f} | {d['volume_etanol_hidratado']:,.0f} | "
            f"{d['volume_diesel_b']:,.0f} | {d['participacao_flex']:.3f} | "
            f"{d['preco_gasolina_c']:.3f} | {d['preco_etanol_hidratado']:.3f} |"
            for r, d in regioes.items()
        )
        + f"""

## Da ANP ao BEN

Razão entre o consumo rodoviário do BEN 2026 (ano base 2025) e a energia das vendas da ANP:
gasolina A {fatores_ben["gasolina_a"]:.4f}; etanol (anidro + hidratado)
{fatores_ben["etanol"]:.4f}; diesel A {fatores_ben["diesel_a"]:.4f}; biodiesel
{fatores_ben["biodiesel"]:.4f}. No diesel, a razão é a parcela rodoviária das vendas totais.
No etanol, o BEN registra mais que as vendas das distribuidoras.
"""
    )
    out = RAIZ / "docs/estimacao/tdm_br.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(s, encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
