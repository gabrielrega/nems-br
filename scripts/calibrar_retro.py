"""Calibra o teste retroativo (fase 5, etapas 1 e 2).

Recalibra as demandas setoriais (DEM) e o transporte rodoviário (TDM-BR) num ano base do
passado (padrão: 2010) e monta o espelho dos motores realizados até o último ano do BEN. A
forma das equações e as elasticidades são as da projeção; mudam o ano base (níveis do BEN, das
vendas e dos preços da ANP naquele ano) e as trajetórias de referência, que na projeção vêm do
PDE 2035. Duas variantes de tendência:

- `nenhuma`: τ = 0 e referências do transporte = 1. O modelo se move só pelos motores e pelas
  elasticidades.
- `pre_amostra`: τ e referências do transporte seguem a tendência dos dez anos anteriores ao ano
  base (o que sobra do consumo depois de tirar a atividade com a elasticidade do modelo),
  extrapolada em linha reta. É o análogo, sem olhar o futuro, da tendência calibrada no PDE.

Os motores realizados (espelho) são: PIB e valor adicionado em volume (IBGE), produção física
dos segmentos industriais (scripts/montar_base_industria.py), população,
habitantes por domicílio, preços ao consumidor da ANP (gasolina C, etanol hidratado e diesel B
por macrorregião; GLP e GNV no Brasil), teores de anidro (legislação) e de biodiesel (BEN),
carga das refinarias e produção de petróleo (ANP), etanol para outros usos e etanol de cana por
unidade de demanda (BEN). A frota de
leves sai do módulo de frota, com as vendas da Anfavea (realizadas) ou a equação de vendas.
Ficam sem preço realizado, e por isso sem efeito de preço nesta etapa: tarifas de
eletricidade, gás canalizado e óleo combustível.

Na etapa 2 (config/rodadas/retro_precos.yaml) os preços saem dos módulos da projeção; o mesmo
espelho traz o Brent, o câmbio, os preços de importação (IEM-14 com a razão do ano base) e a oferta
de etanol ao preço do ano base.

Gera, para cada variante:
  dados/parametros/retro/calibracao_demandas_<ano>_<variante>.yaml
  dados/parametros/retro/calibracao_fase2_<ano>.yaml
  dados/parametros/retro/calibracao_frete_<ano>.yaml (diesel da fase 5)
  dados/parametros/retro/calibracao_precos_<ano>.yaml (etapa 2: preços endógenos)
  dados/espelhos/retro/motores_<ano>_<variante>.parquet
  dados/base/anp/precos_glp_gnv_mensal.parquet (dos arquivos de preços da ANP em build/fontes)

    python scripts/calibrar_retro.py [--ano-base 2015]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
sys.path.insert(0, str(RAIZ / "scripts"))

from calibrar_casas import aplicar as aplicar_casas  # noqa: E402
from calibrar_demandas import GRUPOS, _ben_grupos  # noqa: E402
from calibrar_reservas import ELASTICIDADE_CONSUMO_PROPRIO  # noqa: E402

from nemsbr.dados import gas_plataformas, mercado  # noqa: E402
from nemsbr.demanda import edificios as ed  # noqa: E402
from nemsbr.demanda import segmentos as sg  # noqa: E402
from nemsbr.precos.modulos import GJ_POR_MMBTU, custo_da_carteira  # noqa: E402
from nemsbr.retro import historico as h  # noqa: E402
from nemsbr.tdm import estimacao as est  # noqa: E402
from nemsbr.tdm.constantes import LITROS_POR_BARRIL, TEP_M3, tep_por_m3_gasolina_c  # noqa: E402
from nemsbr.tdm.frota import estoque, otto_efetiva  # noqa: E402

ANO_FIM = 2025  # último ano do BEN e ano dos preços (R$ de 2025)
JANELA_TENDENCIA = 10  # anos antes do ano base usados na variante pre_amostra
VARIANTES = ("nenhuma", "pre_amostra")
REGIOES = h.REGIOES
COMBUSTIVEIS = ("gasolina_c", "etanol_hidratado", "diesel_b")
PRODUTOS_IEM = ("gasolina_a", "oleo_diesel", "glp", "oleo_combustivel")
AVISO = "# Gerado por scripts/calibrar_retro.py. Não edite à mão.\n"


def _ler(nome: str) -> pd.DataFrame:
    return pd.read_parquet(RAIZ / "dados/base" / nome)


def _yaml(caminho: Path, dados: dict) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(
        AVISO + yaml.safe_dump(dados, allow_unicode=True, sort_keys=False, width=100), "utf-8"
    )


def _inclinacao(serie: pd.Series) -> float:
    s = serie.replace([np.inf, -np.inf], np.nan).dropna()
    if len(s) < 4:
        return 0.0
    return float(np.polyfit(s.index.astype(float), s.values, 1)[0])


def _etanol_outros_usos(ben: pd.DataFrame, fator_etanol: float, anos: list[int]) -> pd.Series:
    """Etanol fora do rodoviário (indústria, não energético, outros), mil m³ de hidratado."""
    alc = ben[ben.fonte == "ÁLCOOL ETÍLICO ANIDRO E HIDRATADO"].pivot_table(
        index="ano", columns="conta", values="valor"
    )
    fora = alc["CONSUMO FINAL"] - alc["RODOVIÁRIO"]
    return (fora / (TEP_M3["etanol_hidratado"] * fator_etanol)).reindex(anos)


def _frota_ano_base(cal25, emplac, n_ab, otto_ab, ab, pop, pib, ano_fim) -> dict:
    """Bloco `frota` da calibração no ano base do teste: curvas e equação de vendas da
    projeção; posse, vendas e participações do ano base; eletrificados até a participação
    realizada no último ano (só usada com vendas pela equação)."""
    v = emplac[emplac.ano == ab]
    tot = float(v.unidades.sum())
    ult = emplac[emplac.ano == ano_fim]
    ypc = pib / pop
    return {
        **{k: cal25[k] for k in ("sucateamento", "peso_eletrificado", "vendas")},
        "ano_base": ab,
        "posse_ano_base": round(float(n_ab.sum() / (pop.loc[ab] * 1e6)), 6),
        "vendas_por_habitante_ano_base": round(float(tot / (pop.loc[ab] * 1e6)), 8),
        "populacao_ano_base": round(float(pop.loc[ab]), 6),
        "pib_per_capita_relativo_2025": round(float(ypc.loc[ab] / ypc.loc[ano_fim]), 6),
        "participacoes_base": {
            f"{r.categoria}:{r.combustivel}": round(float(r.unidades / tot), 8)
            for r in v.itertuples()
            if r.unidades > 0
        },
        "ano_alvo_eletrificados": ano_fim,
        "eletrificados_alvo": round(
            float(ult[ult.combustivel == "eletrificado"].unidades.sum() / ult.unidades.sum()), 6
        ),
        "otto_efetiva_ano_base": round(float(otto_ab), 1),
    }


def _precos_ano_base(ab: int, brent, cambio, paridade: dict, glp_gnv) -> dict:
    """Calibração de PrecosEnergia no ano base do teste. Só o GLP e o GNV entram nas demandas. Não
    há preço do gás por origem em 2010: usa o de 2025 levado pelo Brent, que é a própria PRE-1."""
    c = yaml.safe_load((RAIZ / "dados/parametros/calibracao_precos.yaml").read_text("utf-8"))
    g, fx = c["gas"], float(cambio[ab])
    fator = float(brent[ab]) / c["brent_ano_base"]
    seg = {s: round(float(v) * fator, 4) for s, v in g["segmento_ano_base"].items()}
    seg["gnv"] = round(float(glp_gnv["gnv"]) * GJ_POR_MMBTU / fx, 6)
    derivados = {}
    for p, d in c["derivados"].items():
        preco = float(glp_gnv["glp"]) if p == "glp" else paridade[p] / d["gj_por_bbl"]
        derivados[p] = {
            **d,
            "preco_ano_base": round(preco, 4),
            "paridade_ano_base": round(paridade[p], 4),
        }
    origem = {o: round(float(v) * fator, 4) for o, v in g["preco_origem_ano_base"].items()}
    return {
        "ano_base": ab,
        "brent_ano_base": round(float(brent[ab]), 4),
        "cambio_ano_base": round(fx, 6),
        "gas": {
            "preco_origem_ano_base": origem,
            "transporte": g["transporte"],
            "oferta_ano_base": g["oferta_ano_base"],
            "suprimento_ano_base": round(custo_da_carteira(g, origem, g["oferta_ano_base"]), 4),
            "segmento_ano_base": seg,
            "repasse": g["repasse"],
        },
        "derivados": derivados,
        "notas": [
            f"Teste retroativo (fase 5, etapa 2): ano base {ab}. GLP e GNV: preço da ANP.",
            "Gás por origem e demais segmentos: os de 2025 levados pelo Brent (não observados; só "
            "o suprimento entra no teste, pelo preço do GNV). Carteira de oferta de 2025.",
        ],
    }


def main() -> int:  # noqa: PLR0915
    ap = argparse.ArgumentParser()
    ap.add_argument("--ano-base", type=int, default=2015)
    ab = ap.parse_args().ano_base
    anos = list(range(ab, ANO_FIM + 1))
    anos_pre = list(range(ab - JANELA_TENDENCIA + 1, ab + 1))

    comp = h.carregar_compilado(RAIZ)
    cal25 = yaml.safe_load((RAIZ / "dados/parametros/calibracao_demandas.yaml").read_text("utf-8"))
    aplicar_casas(cal25["setores"])  # calor e solar, como na fase 5
    f2_25 = yaml.safe_load((RAIZ / "dados/parametros/calibracao_fase2.yaml").read_text("utf-8"))
    tdm = yaml.safe_load((RAIZ / "dados/parametros/tdm_br.yaml").read_text("utf-8"))["adotado"]
    uf = yaml.safe_load((RAIZ / "config/dimensoes_uf.yaml").read_text("utf-8"))
    uf_regiao = {k: v["ibge"] for k, v in uf["mapeamento_uf"].items()}

    ben = _ler("ben/ben_consolidado.parquet")
    va = _ler("ibge/va_setorial.parquet").pivot_table(index="ano", columns="setor", values="valor")
    pib = _ler("ibge/pib_anual.parquet").set_index("ano")["pib_volume"]
    pop = est.populacao_historica(
        _ler("ibge/populacao_estimada.parquet"), _ler("pde2035/populacao.parquet")
    )
    pop = np.exp(np.log(pop.reindex(range(pop.index.min(), pop.index.max() + 1))).interpolate())
    vendas, precos = _ler("anp/vendas_uf_mensal.parquet"), _ler("anp/precos_uf_mensal.parquet")
    ipca = _ler("ibge/ipca_mensal.parquet")
    proc, ep = (
        _ler("anp/refino_processamento_mensal.parquet"),
        _ler("anp/ep_nacional_mensal.parquet"),
    )

    # --- preços de GLP e GNV (ANP) ----------------------------------------------------------
    fontes = RAIZ / "build" / "fontes"
    caminhos = []
    for nome in ("anp_precos_2001_2012", "anp_precos_2013"):
        caminhos.append(fontes / f"{nome}.xlsx")
        mercado.baixar(nome, caminhos[-1])
    glp_gnv_m = h.ler_precos_glp_gnv(caminhos)
    glp_gnv_m.to_parquet(RAIZ / "dados/base/anp/precos_glp_gnv_mensal.parquet", index=False)
    glp_gnv = h.precos_glp_gnv_reais(glp_gnv_m, ipca, ANO_FIM)

    # --- motores realizados -------------------------------------------------------------------
    pib_i = pib / pib.loc[ab]
    pop_i = pop / pop.loc[ab]
    hab = h.habitantes_por_domicilio(comp, sorted(set(anos_pre) | set(anos)))
    va_i = va / va.loc[ab]
    ativ = pd.DataFrame(
        {
            "pib": pib_i,
            "pib_per_capita": pib_i / pop_i,
            "domicilios": pop_i * hab.loc[ab] / hab,
            "populacao": pop_i,
            "agropecuaria": va_i["agropecuaria"],
            "servicos": va_i["servicos"],
            "transformacao": va_i["transformacao"],
            "extrativa": va_i["extrativa"],
        }
    )
    # segmentos industriais: produção realizada, desde 2002 (na pre_amostra, a janela encurta)
    ativ = ativ.join(sg.indices_historicos(_ler("industria/producao_segmentos.parquet"), ab))
    ativ["ind_outros"] = pib_i  # DEM-14
    # estoques dos edifícios: eletrodomésticos por domicílio (2000) e área comercial (2006)
    dom_h = pop / h.habitantes_por_domicilio(comp, list(range(2000, ANO_FIM + 1)))
    ativ = ativ.join(ed.indices_historicos(RAIZ, dom_h, va["servicos"], ab, ANO_FIM))
    cons_seg = sg.consumo_por_indice(ben, ab, GRUPOS["industrial_total"])

    m_an = h.mistura_anidro_anual(anos)
    m_bio = h.mistura_biodiesel_ben(ben, f2_25["fatores_ben"], anos)
    # frota de leves no ano base (módulo de frota, calibração de 2025 para as curvas e a equação)
    cal_frota25 = f2_25["frota"]
    curvas = {c: tuple(v) for c, v in cal_frota25["sucateamento"].items()}
    emplac = _ler("anfavea/emplacamentos_leves.parquet")
    n_ab = estoque(emplac, ab, curvas)
    otto_ab = otto_efetiva(n_ab, cal_frota25["peso_eletrificado"])
    part = h.participacao_regional(comp, f2_25["populacao_ano_base"], anos)
    pc = h.precos_consumidor_reais(precos, vendas, ipca, uf_regiao, ANO_FIM)
    vol = h.volumes_regionais(vendas, uf_regiao)
    refinarias = list(cal25["energetico"]["refinarias"])
    carga = h.carga_refino(proc, refinarias, anos)
    prod_pet = h.producao_petroleo(ep, anos)

    # Fatores ANP -> BEN no ano base (como em scripts/calibrar_fase2.py)
    v_ab = vol[vol.ano == ab].pivot_table(index="regiao", columns="produto", values="volume")
    tot = v_ab.sum()
    rod = ben[(ben.ano == ab) & (ben.conta == "RODOVIÁRIO")].set_index("fonte").valor
    m0, b0 = float(m_an.loc[ab]), float(m_bio.loc[ab])
    e_ga = tot["gasolina_c"] * (1 - m0) * TEP_M3["gasolina_a"]
    e_an = tot["gasolina_c"] * m0 * TEP_M3["etanol_anidro"]
    e_hid = tot["etanol_hidratado"] * TEP_M3["etanol_hidratado"]
    e_da = tot["diesel_b"] * (1 - b0) * TEP_M3["diesel_a"]
    e_bio = tot["diesel_b"] * b0 * TEP_M3["biodiesel"]
    fatores_ben = {
        "gasolina_a": float(rod["GASOLINA"] / e_ga),
        "etanol": float(rod["ÁLCOOL ETÍLICO ANIDRO E HIDRATADO"] / (e_an + e_hid)),
        "diesel_a": float(rod["ÓLEO DIESEL"] / e_da),
        "biodiesel": float(rod["BIODIESEL"] / e_bio),
    }
    outros_usos = _etanol_outros_usos(ben, fatores_ben["etanol"], anos)

    # --- calibração do TDM-BR no ano base -------------------------------------------------
    gama, inercia = tdm["flex"]["gama"], tdm["flex"]["lambda"]
    parcelas = est.parcelas_historicas(
        emplac, curvas, cal_frota25["peso_eletrificado"], (*est.ANOS_PRE_FLEX, ab - 1, ab)
    )
    v_reg = vendas.assign(regiao=vendas.uf.map(uf_regiao))
    ded = est.intensidade_etanol_dedicado(v_reg, parcelas, "regiao").round(6)
    ant = est.base_flex(
        v_reg,
        precos,
        ipca,
        parcelas,
        (ab - 1, ab - 1),
        "regiao",
    ).set_index("regiao")
    tep_gc = tep_por_m3_gasolina_c(m0)
    f0, fd0 = float(parcelas.flex[ab]), float(parcelas.etanol[ab])
    pc_ab = pc[pc.ano == ab].pivot_table(index="regiao", columns="produto", values="preco")
    regioes = {}
    for r in REGIOES:
        e_gc_r = v_ab.loc[r, "gasolina_c"] * tep_gc
        e_hid_r = v_ab.loc[r, "etanol_hidratado"] * TEP_M3["etanol_hidratado"]
        s = est.participacao_flex(e_hid_r / (e_gc_r + e_hid_r), f0, fd0 * ded[r])
        s_ant = float(ant.loc[r, "s"])
        if not 0 < s < 1:
            raise SystemExit(f"participação do etanol entre os flex fora de (0, 1) em {r}: {s:.3f}")
        x = (
            pc_ab.loc[r, "gasolina_c"]
            - pc_ab.loc[r, "etanol_hidratado"] * tep_gc / TEP_M3["etanol_hidratado"]
        )
        regioes[r] = {
            "volume_gasolina_c": round(float(v_ab.loc[r, "gasolina_c"]), 3),
            "volume_etanol_hidratado": round(float(v_ab.loc[r, "etanol_hidratado"]), 3),
            "volume_diesel_b": round(float(v_ab.loc[r, "diesel_b"]), 3),
            "preco_gasolina_c": round(float(pc_ab.loc[r, "gasolina_c"]), 6),
            "preco_etanol_hidratado": round(float(pc_ab.loc[r, "etanol_hidratado"]), 6),
            "preco_diesel_b": round(float(pc_ab.loc[r, "diesel_b"]), 6),
            "participacao_flex": round(float(s), 6),
            "participacao_flex_ano_anterior": round(s_ant, 6),
            "intensidade_etanol_dedicado": float(ded[r]),
            "constante_logit": round(est.constante_flex(s, s_ant, x, gama, inercia), 6),
        }
    pop_ab = float(pop.loc[ab])
    demanda_etanol_ab = float(
        tot["etanol_hidratado"] + tot["gasolina_c"] * m0 + outros_usos.loc[ab]
    )
    # preços endógenos (etapa 2): Brent corrente e câmbio em R$ de 2025 por US$ corrente
    brent = _ler("eia/brent_historico.parquet").set_index("ano")["valor"]
    cambio = h.cambio_real(_ler("bcb/cambio_mensal.parquet"), ipca, ANO_FIM)
    comercio = _ler("anp/comercio_exterior_anual.parquet")
    k_iem = {p: h.razao_importacao(comercio, brent, p, ab) for p in PRODUTOS_IEM}
    paridade = {p: k * float(brent[ab]) * float(cambio[ab]) for p, k in k_iem.items()}  # R$/bbl
    p_eth = float(pc_ab.loc["BR", "etanol_hidratado"])
    for r in REGIOES:  # componentes fixos, como em scripts/calibrar_fase2.py
        gas, eth, die = (float(pc_ab.loc[r, k]) for k in COMBUSTIVEIS)
        par_gas = paridade["gasolina_a"] / LITROS_POR_BARRIL
        par_die = paridade["oleo_diesel"] / LITROS_POR_BARRIL
        regioes[r] |= {
            "fixo_gasolina_c": round(gas - (1 - m0) * par_gas - m0 * p_eth, 6),
            "diferencial_etanol": round(eth - p_eth, 6),
            "fixo_diesel_b": round(die - (1 - b0) * par_die, 6),
        }
    oferta_etanol = h.indice_oferta_etanol(
        _ler("precos/oferta_etanol.parquet").set_index("ano"), ab
    )
    _yaml(
        RAIZ / f"dados/parametros/retro/calibracao_precos_{ab}.yaml",
        _precos_ano_base(ab, brent, cambio, paridade, glp_gnv.loc[ab]),
    )
    _yaml(
        RAIZ / f"dados/parametros/retro/calibracao_fase2_{ab}.yaml",
        {
            "ano_base": ab,
            "unidades": {
                "precos": f"R$ de {ANO_FIM}/l",
                "volumes": "mil m³/ano",
                "energia": "10³ tep/ano",
            },
            "mistura_anidro_ano_base": round(m0, 6),
            "mistura_biodiesel_ano_base": round(b0, 6),
            "fracao_flex_ano_base": round(f0, 10),
            "fracao_etanol_dedicado_ano_base": round(fd0, 10),
            "cambio_ano_base": round(float(cambio[ab]), 6),
            "brent_ano_base": round(float(brent.loc[ab]), 4),
            "preco_etanol_ano_base": round(p_eth, 6),
            "etanol_outros_usos_ano_base": round(float(outros_usos.loc[ab]), 3),
            "demanda_etanol_ano_base": round(demanda_etanol_ab, 3),
            "populacao_ano_base": {
                **{r: round(pop_ab * float(part.loc[ab, r]), 6) for r in REGIOES},
                "BR": round(pop_ab, 6),
            },
            "fatores_ben": {k: round(v, 6) for k, v in fatores_ben.items()},
            "fatores_tep_m3": f2_25["fatores_tep_m3"],
            "regioes": regioes,
            "frota": _frota_ano_base(cal_frota25, emplac, n_ab, otto_ab, ab, pop, pib, ANO_FIM),
            "notas": [
                f"Teste retroativo (fase 5): ano base {ab}. Só as chaves que o transporte, os "
                "preços ao consumidor e o mercado de etanol usam. Na etapa 1 os preços entram "
                "realizados, pelo espelho.",
                "Câmbio em R$ de 2025 por US$ corrente, para usar com o Brent corrente.",
                "Frota Otto efetiva e parcelas dos flex e dos carros a etanol no uso: módulo de "
                "frota (vendas da Anfavea).",
            ],
        },
    )

    # TDM-8 e TDM-9: a regra da fase 5, sem o PDE; a atividade é o índice com o ano base = 1
    frete = yaml.safe_load((RAIZ / "dados/parametros/calibracao_frete.yaml").read_text("utf-8"))
    frete.pop("parcela_rodoviaria")
    _yaml(
        RAIZ / f"dados/parametros/retro/calibracao_frete_{ab}.yaml",
        {**frete, "ano_base": ab, "parcela_rodoviaria": {ab: 1.0}},
    )

    # --- calibração das demandas no ano base ----------------------------------------------
    ben_g = _ben_grupos(ben)
    notas_grupos = []

    def atividade(s: str, g: str, padrao: str | dict) -> str | dict:
        """A da projeção; na indústria, com os pesos dos segmentos no ano base do teste."""
        if s != "industrial":
            return padrao
        grupos = [g] if g in cons_seg else []
        if g == "outros":  # recebe os grupos que a projeção não tem
            grupos += [x for x in cons_seg if x not in cal25["setores"][s]["grupos"]]
        c = cons_seg[grupos].sum(axis=1)
        return sg.pesos(c) if c.sum() > 0 else padrao

    def tendencia_pre(s: str, g: str, cfg: dict) -> list[float]:
        d = ben_g[s][g] if g in ben_g[s] else pd.Series(dtype=float)
        if s == "setor_energetico" or d.reindex(anos_pre).le(0).any():
            return [0.0] * len(anos)
        nome = cfg["grupos"][g].get("escala", cfg.get("escala"))
        escala = ativ[nome] if nome else 1.0
        a = sg.atividade_do_grupo(atividade(s, g, cfg["grupos"][g]["atividade"]), ativ.__getitem__)
        with np.errstate(divide="ignore"):
            y = np.log(d) - np.log(escala) - cfg["grupos"][g]["elasticidade"] * np.log(a)
            if e := cfg["grupos"][g].get("estoque"):
                y = y - e["elasticidade"] * np.log(ativ[e["indice"]])
            if c := cfg["grupos"][g].get("calor"):
                y = y - pd.Series({t: ed.carga_do_calor(c, t) for t in y.index})
        incl = _inclinacao(y.reindex(anos_pre))
        return [round(incl * (t - ab), 6) for t in anos]

    def calibracao_demandas(variante: str) -> dict:
        setores = {}
        for s, cfg in cal25["setores"].items():
            grupos_ab = ben_g[s].loc[ab]
            grupos = {}
            for g, c in cfg["grupos"].items():
                novo = {k: v for k, v in c.items() if k not in ("base", "tendencia")}
                novo["atividade"] = atividade(s, g, c["atividade"])
                novo["base"] = round(float(grupos_ab.get(g, 0.0)), 3)
                novo["tendencia"] = (
                    tendencia_pre(s, g, cfg) if variante == "pre_amostra" else [0.0] * len(anos)
                )
                grupos[g] = novo
            # grupo com consumo no ano base que a projeção não tem (zerado em 2025)
            sobra = {
                g: round(float(v), 1) for g, v in grupos_ab.items() if g not in grupos and v > 0
            }
            if sobra and "outros" in grupos:
                grupos["outros"]["base"] = round(grupos["outros"]["base"] + sum(sobra.values()), 3)
            if sobra and variante == VARIANTES[0]:
                destino = "somado a 'outros'" if "outros" in grupos else "fora do modelo"
                notas_grupos.append(f"{s}: {sobra} (10³ tep) no ano base, {destino}")
            setores[s] = {"escala": cfg.get("escala"), "grupos": grupos}
        por_fonte: dict[str, float] = {}
        for cfg in setores.values():
            for g, c in cfg["grupos"].items():
                por_fonte[g] = por_fonte.get(g, 0.0) + c["base"]
        lig25 = cal25["ligacoes"]
        gas_final = por_fonte.get("gas_natural", 0.0)
        gas_mm3d = gas_final / lig25["gas_tep_por_milhao_m3_dia"]
        cal = {
            "ano_base": ab,
            "anos": [ab, ANO_FIM],
            "unidade": cal25["unidade"],
            "defasagem_preco": cal25["defasagem_preco"],
            "setores": setores,
            "atividade": {
                "habitantes_por_domicilio_ano_base": round(float(hab.loc[ab]), 6),
                "populacao_ano_base": round(pop_ab, 6),
            },
            "energetico": {
                "carga_refino_ano_base": round(float(carga.loc[ab].sum()), 4),
                "refinarias": refinarias,
                "carga_refino_por_refinaria": {
                    r: round(float(carga.loc[ab, r]), 4) for r in refinarias
                },
                "producao_petroleo_ano_base": round(float(prod_pet.loc[ab]), 3),
                "etanol_ano_base": round(demanda_etanol_ab, 3),
                "pesos_composto": cal25["energetico"]["pesos_composto"],
            },
            "ligacoes": {  # índices para a oferta; não usados na demanda condicionada
                "eletricidade_consumo_ano_base": round(por_fonte.get("eletricidade", 0.0), 3),
                "razao_carga_consumo": dict.fromkeys(anos, 1.0),
                "gas_tep_por_milhao_m3_dia": lig25["gas_tep_por_milhao_m3_dia"],
                "gas_consumo_final_ano_base": round(gas_final, 3),
                "gas_nao_termico_ano_base": round(gas_mm3d, 3),
                "gas_termico_ano_base": 0.0,
                "gas_demanda_mercado_ano_base": round(gas_mm3d, 3),
                "gas_indice_termico_pde": dict.fromkeys(anos, 1.0),
                "geracao_gas_ano_base": 1.0,
                "glp_consumo_ano_base": round(por_fonte.get("glp", 0.0), 3),
            },
            "notas": [
                f"Teste retroativo (fase 5): ano base {ab} (BEN), variante de tendência "
                f"'{variante}'. Elasticidades, atividades e elasticidades-preço da projeção; na "
                "indústria, os pesos dos segmentos são os do ano base.",
                "nenhuma: τ = 0. pre_amostra: τ = inclinação, em "
                f"{anos_pre[0]}–{anos_pre[-1]}, de ln(consumo) − ln(escala) − ε·ln(atividade), "
                "extrapolada a partir do ano base (indústria: desde 2002, início da PIM-PF; "
                "eletricidade comercial: desde 2006, início da área construída). "
                "Setor energético sem tendência nas duas.",
                "Ligações com a oferta (carga do SIN, gás, GLP) não usadas nesta etapa.",
                *notas_grupos,
            ],
        }
        gas_plataformas.aplicar(cal, ben, ep, ELASTICIDADE_CONSUMO_PROPRIO)  # DEM-17
        return cal

    # --- tendências do transporte (pre_amostra) -----------------------------------------
    lr_pib_d = tdm["diesel"]["pib"] / (1 - tdm["diesel"]["lambda"])
    vbr = vol.groupby(["ano", "produto"]).volume.sum().unstack()
    g_diesel = _inclinacao(
        np.log(vbr["diesel_b"].reindex(anos_pre)) - lr_pib_d * np.log(pib_i.reindex(anos_pre))
    )

    # --- espelho dos motores ------------------------------------------------------------
    def motores(variante: str) -> pd.DataFrame:
        linhas = []

        def add(var: str, regiao: str, setor: str, serie) -> None:
            for a in anos:
                v = serie.loc[a] if hasattr(serie, "loc") else serie
                linhas.append((var, regiao, setor, a, float(v)))

        add("pib_referencia", "BR", "total", 1.0)
        add("pib_indice", "BR", "total", pib_i)
        for k in ativ.columns:
            add("atividade_indice", "BR", k, ativ[k])
        add("populacao", "BR", "total", pop)
        for r in REGIOES:
            add("populacao", r, "total", pop.reindex(anos) * part[r])
        add("mistura_anidro", "BR", "total", m_an)
        add("mistura_biodiesel", "BR", "total", m_bio)
        t = pd.Series({a: a - ab for a in anos})
        pre = variante == "pre_amostra"
        add("referencia_transporte", "BR", "otto", 1.0)  # o Otto segue a frota
        add("referencia_transporte", "BR", "diesel", np.exp(g_diesel * t) if pre else 1.0)
        add("referencia_transporte", "BR", "etanol", oferta_etanol)  # S_ref da ETN-1
        add("brent", "MUNDO", "total", brent)
        add("cambio", "BR", "total", cambio)
        for p, k in k_iem.items():  # IEM-14 com a razão do ano base
            add("iem_preco_derivado", "BR", f"{p}_importacao", k * brent)
        add("etanol_outros_usos", "BR", "total", outros_usos)
        for (reg, prod), g in pc[pc.ano.isin(anos)].groupby(["regiao", "produto"]):
            add("preco_consumidor", reg, prod, g.set_index("ano")["preco"])
        for k in ("glp", "gnv"):
            add("preco_energia", "BR", k, glp_gnv[k])
            add("preco_energia_referencia", "BR", k, float(glp_gnv.loc[ab, k]))
        for r in refinarias:
            add("refino_carga", "BR", r, carga[r])
        add("refino_carga", "BR", "total", carga.sum(axis=1))
        add("producao_petroleo", "BR", "total", prod_pet)
        cana = h.cana_destilada_ben(ben) / h.etanol_consumo_ben(ben)
        add("etanol_cana_razao", "BR", "total", cana / cana.loc[ab])
        df = pd.DataFrame(linhas, columns=["variavel", "regiao", "setor", "ano", "valor"])
        if df.valor.isna().any():
            raise SystemExit(f"motores com lacunas:\n{df[df.valor.isna()]}")
        return df

    (RAIZ / "dados/espelhos/retro").mkdir(parents=True, exist_ok=True)
    for v in VARIANTES:
        _yaml(
            RAIZ / f"dados/parametros/retro/calibracao_demandas_{ab}_{v}.yaml",
            calibracao_demandas(v),
        )
        motores(v).to_parquet(RAIZ / f"dados/espelhos/retro/motores_{ab}_{v}.parquet", index=False)

    print(
        f"retro {ab}: fração flex {f0:.3f}, anidro {m0:.3f}, biodiesel {b0:.3f}; "
        f"tendência pré-amostra do diesel {g_diesel:+.4f}/ano; "
        f"{len(notas_grupos)} setores com grupos somados a 'outros'"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
