"""Monta o histórico do Painel da interface: 2010 a 2025, com os nomes de variável do modelo.

Junta as séries observadas que a calibração e o teste retroativo já usam, nas mesmas definições e
unidades, para que a projeção apareça como continuação delas. Não baixa nada. Em 2025, o ano base,
cada série tem de bater com o que o modelo dá para aquele ano; `--conferir` roda o modelo desde
2025 e mostra a diferença. Gera:

  dados/base/painel/historico.parquet   variavel, regiao, setor, ano, valor

Nem tudo é medido: a frota sai dos emplacamentos e da curva de sucateamento, as emissões, do BEN
com os fatores do modelo, e as fugitivas são interpoladas pela produção entre os inventários.

    python scripts/montar_historico.py [--conferir]
"""

from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from avaliar_reservas import destino  # noqa: E402
from calibrar_cambio import cambio_real  # noqa: E402
from calibrar_demandas import GRUPOS, NOME_SETOR, _ben_grupos  # noqa: E402
from calibrar_emissoes import (  # noqa: E402
    ALCOOL,
    CATEGORIA,
    MOVEL,
    OUTROS,
    fatores,
    fugitivas,
    mt,
)

from nemsbr.dados import gas_plataformas  # noqa: E402
from nemsbr.retro import eletricidade, gas, oferta  # noqa: E402
from nemsbr.retro import historico as h  # noqa: E402
from nemsbr.tdm.constantes import TEP_M3  # noqa: E402
from nemsbr.tdm.frota import estoque  # noqa: E402

INICIO, ANO_BASE = 2010, 2025
ANOS = list(range(INICIO, ANO_BASE + 1))
SAIDA = "dados/base/painel/historico.parquet"
DESTINOS_GAS = ("bruta", "reinjetado", "consumo_proprio", "queima", "disponivel")
Series = dict[tuple[str, str], pd.Series]


def _ler(nome: str) -> pd.DataFrame:
    return pd.read_parquet(RAIZ / "dados/base" / f"{nome}.parquet")


def _yaml(nome: str) -> dict:
    return yaml.safe_load((RAIZ / nome).read_text("utf-8"))


def economia(cpi: pd.Series) -> Series:
    brent = _ler("eia/brent_historico").set_index("ano").valor
    pib = _ler("ibge/pib_anual").set_index("ano").pib_volume
    return {
        ("brent", "total"): brent * cpi,
        # leva o Brent do teste retroativo, em dólares correntes, a dólares de 2025
        ("deflator_dolar", "total"): cpi,
        ("pib_indice", "total"): pib / pib[ANO_BASE],
        ("cambio", "total"): cambio_real().groupby("ano").real.mean(),
        ("populacao", "total"): populacao(),
    }


def populacao() -> pd.Series:
    """Milhões, na revisão de 2024 do IBGE (depois do Censo de 2022), a mesma da projeção. A tabela
    por idade traz só anos pares: 2025 vem da estimativa anual e os outros ímpares, da reta."""
    p = _ler("macro/populacao_idade")
    p = p[p.revisao == p.revisao.max()].groupby("ano").pessoas.sum() / 1e6
    e = _ler("ibge/populacao_estimada").set_index("ano").populacao
    p = p.combine_first(e.loc[2024:])
    return p.reindex(range(int(p.index.min()), ANO_BASE + 1)).interpolate()


def petroleo_e_refino(cpi: pd.Series) -> Series:
    d = oferta.ler_dados(RAIZ)
    out: Series = {}
    prod = h.producao_petroleo(d.producao_nacional, ANOS)
    out["producao_petroleo", "total"] = prod
    out["producao_petroleo_classe", "reserva"] = prod
    out["producao_petroleo_classe", "adicoes"] = prod * 0
    r = _ler("anp/reservas_petroleo")
    out["reservas_petroleo", "total"] = r[r.medida == "3P"].set_index("ano").milhoes_barris

    obs = oferta.realizado(d, oferta.refinarias_modelo(RAIZ), ANOS)
    for (v, s), x in obs.items():
        if v in ("refino_producao", "comercio_volume") or (v, s) in (
            ("refino_carga", "total"),
            ("refino_carga", "petroleo_nacional"),
            ("refino_carga", "petroleo_importado"),
        ):
            out[v, s] = x
    # os "outros" são produzidos, mas não têm comércio nem demanda no modelo
    p = d.producao[d.producao.produto == "outros"].groupby("ano").m3.sum() / 1e3
    out["refino_producao", "outros"] = p.reindex(ANOS).fillna(0.0)
    out["refino_carga", "outras_cargas"] = (
        out["refino_carga", "total"]
        - out["refino_carga", "petroleo_nacional"]
        - out["refino_carga", "petroleo_importado"]
    )
    # saldo em milhões de dólares de 2025, com os produtos do modelo
    c = d.comercio[d.comercio.produto_id.isin(["petroleo", *oferta.PRODUTOS_REFINO])]
    v = c.pivot_table(index="ano", columns="operacao", values="valor_usd", aggfunc="sum")
    out["comercio_valor", "saldo_total"] = (v.exportacao - v.importacao) / 1e6 * cpi
    return out


def gas_natural() -> Series:
    t = gas.balanco(
        _ler("ben/ben_consolidado"),
        _ler("anp/ep_nacional_mensal"),
        _ler("anp/gas_importacao_anual"),
        ANOS,
    )
    return {
        ("gas_oferta", "nacional"): t.nacional,
        ("gas_oferta", "gasoduto"): t.gasoduto,
        ("gas_oferta", "gnl"): t.gnl,
        ("producao_gas_liquida", "reserva"): t.disponivel,
        ("producao_gas_liquida", "adicoes"): t.disponivel * 0,
        **{("gas_destino", c): destino().loc[ANOS, c] for c in DESTINOS_GAS},
    }


def energia_eletrica(ipca: pd.DataFrame) -> Series:
    m, _, _ = eletricidade.ler(RAIZ)
    a = eletricidade.anual(m)
    fontes = [f for f in eletricidade.FONTES if f != "termica"]
    out: Series = {("eletricidade_geracao", f): a[f].fillna(0.0) for f in [*fontes, "carga"]}
    out["eletricidade_cmo", "total"] = eletricidade.cmo(m, h.deflator(ipca, ANO_BASE))
    gd = _ler("difusao/geracao_distribuida").groupby("ano").mw.sum()
    out["geracao_distribuida", "capacidade"] = gd.cumsum()
    # a série da ANEEL é um índice (2025 = 1); o nível é o da calibração
    tar = _ler("difusao/tarifa_residencial").set_index("ano").tarifa_real
    cal = _yaml("dados/parametros/calibracao_precos.yaml")["eletricidade"]
    out["eletricidade_tarifa", "residencial"] = tar * cal["tarifa_ano_base"]["residencial"]
    return out


def transporte(ben: pd.DataFrame, ipca: pd.DataFrame) -> Series:
    uf = _yaml("config/dimensoes_uf.yaml")["mapeamento_uf"]
    uf = {k: v["ibge"] for k, v in uf.items()}
    vendas = _ler("anp/vendas_uf_mensal")
    rod = ben[ben.conta_id == "rodoviario"].pivot_table(
        index="ano", columns="fonte_id", values="valor"
    )
    # o BEN soma anidro e hidratado; as vendas da ANP e o teor da gasolina C os separam
    vol = h.volumes_regionais(vendas, uf).groupby(["ano", "produto"]).volume.sum().unstack()
    anidro = vol.gasolina_c * h.mistura_anidro_anual(ANOS) * TEP_M3["etanol_anidro"]
    hidratado = vol.etanol_hidratado * TEP_M3["etanol_hidratado"]
    parte = anidro / (anidro + hidratado)
    out: Series = {
        ("transporte_consumo", "gasolina_a"): rod.gasolina,
        ("transporte_consumo", "diesel_a"): rod.oleo_diesel,
        ("transporte_consumo", "biodiesel"): rod.biodiesel,
        ("transporte_consumo", "etanol_anidro"): rod[ALCOOL] * parte,
        ("transporte_consumo", "etanol_hidratado"): rod[ALCOOL] * (1 - parte),
    }
    p = h.precos_consumidor_reais(_ler("anp/precos_uf_mensal"), vendas, ipca, uf, ANO_BASE)
    for prod, g in p[p.regiao == "BR"].groupby("produto"):
        if prod in ("gasolina_c", "etanol_hidratado", "diesel_b"):
            out["preco_consumidor", str(prod)] = g.set_index("ano").preco

    cal = _yaml("dados/parametros/calibracao_fase2.yaml")["frota"]
    curvas = {c: tuple(v) for c, v in cal["sucateamento"].items()}
    emplac = _ler("anfavea/emplacamentos_leves")
    frota = pd.DataFrame({a: estoque(emplac, a, curvas) for a in ANOS}).T
    out |= {("frota_leve", str(k)): frota[k] for k in frota}
    e = pd.read_csv(RAIZ / "dados/base/difusao/eletrificados_brasil.csv").set_index("ano")
    e = e[e.meses == 12]
    out["vendas_eletrificados", "plugin"] = (e.bev + e.phev) / e.mercado
    return out


def demandas(ben: pd.DataFrame) -> Series:
    out: Series = {}
    fonte: dict[str, pd.Series] = {}
    for s, t in _ben_grupos(ben).items():
        out[f"demanda_{s}", "total"] = t.sum(axis=1)
        for g in t:
            fonte[g] = fonte[g].add(t[g], fill_value=0.0) if g in fonte else t[g]
    out |= {("demanda_final_fonte", g): x for g, x in fonte.items()}
    out["demanda_final_fonte", "total"] = pd.concat(fonte.values(), axis=1).sum(axis=1)
    return out


def _movel(ktep: float, k: str) -> float:
    return sum(mt(ktep, dict(zip(("co2", "ch4", "n2o"), MOVEL[k], strict=True))).values())


def _fixa(ktep: float, fonte: str, categoria: str) -> float:
    return sum(mt(ktep, fatores(fonte, categoria)).values())


def emissoes_do_ano(b: pd.Series) -> dict[str, float]:
    """As regras EMI-1 a EMI-5 sobre o BEN de um ano (índice: conta_id, fonte_id)."""
    out: dict[str, float] = {}
    for conta in GRUPOS:
        s = NOME_SETOR[conta]
        if s not in CATEGORIA:
            continue
        tot = 0.0
        for f, v in b[conta].items():
            if f == "outras_secundarias_de_petroleo":
                g = float(b["quimica", f]) if s == "industrial" else v
                tot += _fixa(g, "gas_de_refinaria", CATEGORIA[s])
                tot += _fixa(v - g, "coque_de_petroleo", CATEGORIA[s])
            elif f in OUTROS:
                if (s, f) == ("industrial", "coque_de_carvao_mineral"):
                    v = v - b["ferro_gusa_e_aco", f]
                tot += _fixa(v, str(f), CATEGORIA[s])
        out[s] = tot
    hidrogenio = mt(b["outras_transformacoes", "gas_natural"], {"co2": 56100})["co2"]
    out["setor_energetico"] += hidrogenio

    rod = b["rodoviario"]
    out["transportes"] = (
        _movel(rod["gasolina"], "gasolina_a")
        + _movel(rod["oleo_diesel"], "diesel_a")
        + _movel(rod["biodiesel"], "biodiesel")
        + _movel(rod[ALCOOL], "etanol")
        + _movel(rod["gas_natural"], "gas_natural")
        + _movel(b["ferroviario", "oleo_diesel"], "trem")
        + _movel(b["hidroviario", "oleo_diesel"], "barco")
        + _movel(b["aereo", "querosene"] + b["aereo", "gasolina"], "querosene")
        + _movel(b["hidroviario", "oleo_combustivel"], "oleo_combustivel")
    )
    cp = b["centrais_eletricas_de_servico_publico"]
    out["eletrico_isolados"] = _fixa(cp["oleo_diesel"], "oleo_diesel", "industria")
    out["eletrico_sin"] = sum(
        _fixa(cp[f], f, "industria") for f in ("gas_natural", "carvao_vapor", "oleo_combustivel")
    ) + _fixa(cp["outras_secundarias_de_petroleo"], "gas_de_refinaria", "industria")
    au = b["centrais_eletricas_autoprodutoras"]
    out["autoproducao"] = sum(
        _fixa(v, "gas_de_refinaria" if f == "outras_secundarias_de_petroleo" else f, "industria")
        for f, v in au.items()
        if f in OUTROS or f == "outras_secundarias_de_petroleo"
    )
    return out


def fugitivas_anuais(producao: pd.Series) -> pd.Series:
    """Inventário nacional; entre um e outro e depois do último, a produção de petróleo elevada à
    elasticidade da EMI-6, acertada para passar por todos os inventários."""
    f = fugitivas()
    q = producao ** f["elasticidade"]
    razao = pd.Series({a: e / q[a] for a, e in f["emissao"].items() if a in q.index})
    razao = razao.reindex(q.index).interpolate().bfill()  # depois do último, constante
    return q * razao


def emissoes(ben: pd.DataFrame, producao: pd.Series) -> Series:
    t = pd.DataFrame(
        {
            a: emissoes_do_ano(
                ben[ben.ano == a].set_index(["conta_id", "fonte_id"]).valor.abs().sort_index()
            )
            for a in ANOS
        }
    ).T
    t["fugitivas"] = fugitivas_anuais(producao)
    out: Series = {("emissoes", str(s)): t[s] for s in t}
    out["emissoes", "total"] = out["emissoes_liquidas", "total"] = t.sum(axis=1)
    return out


def montar() -> pd.DataFrame:
    ben = _ler("ben/ben_consolidado")
    ipca = _ler("ibge/ipca_mensal")
    cpi = _ler("eua/cpi_anual").set_index("ano").valor
    cpi = cpi[ANO_BASE] / cpi
    oleo = petroleo_e_refino(cpi)
    ep = _ler("anp/ep_nacional_mensal")
    ben = gas_plataformas.completar_ben(ben, ep)  # 2025: gás das plataformas pela ANP
    longa = ep[ep.variavel == "petroleo_m3"].groupby("ano").valor.sum().loc[2005:ANO_BASE]
    series = (
        economia(cpi)
        | oleo
        | gas_natural()
        | energia_eletrica(ipca)
        | transporte(ben, ipca)
        | demandas(ben)
        | emissoes(ben, longa)
    )
    linhas = [
        (v, "MUNDO" if v == "brent" else "BR", s, a, float(x[a]))
        for (v, s), x in series.items()
        for a in ANOS
        if a in x.index and pd.notna(x[a])
    ]
    df = pd.DataFrame(linhas, columns=["variavel", "regiao", "setor", "ano", "valor"])
    return df.sort_values(["variavel", "setor", "ano"]).reset_index(drop=True)


def conferir(hist: pd.DataFrame) -> pd.DataFrame:
    """Histórico contra o modelo em 2025, só no que o Painel usa."""
    from interface.indicadores import GRAFICOS, INDICADORES, Dados
    from nucleo.rodada import Rodada

    r = Rodada("config/rodadas/fase5.yaml", RAIZ, {})
    r.anos = [ANO_BASE]
    with tempfile.TemporaryDirectory() as tmp:
        modelo = Dados(pd.read_parquet(r.executar(Path(tmp) / "s") / "estado.parquet"))
    obs = Dados(hist)
    linhas = []
    medidas = [(i.nome, i.medida) for i in INDICADORES]
    medidas += [(f"{g.titulo}: {n}", m) for g in GRAFICOS for n, m in g.partes]
    for nome, m in medidas:
        o, x = obs.medir(m), modelo.medir(m)
        if x is None:
            continue
        o25 = float("nan") if o is None else float(o.get(ANO_BASE, float("nan")))
        linhas.append((nome, o25, float(x[ANO_BASE])))
    t = pd.DataFrame(linhas, columns=["medida", "historico", "modelo"]).drop_duplicates("medida")
    t["dif_pct"] = 100 * (t.historico / t.modelo - 1)
    return t


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--conferir", action="store_true", help="roda o modelo em 2025 e compara")
    a = ap.parse_args()
    df = montar()
    destino = RAIZ / SAIDA
    destino.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(destino, index=False)
    print(f"{SAIDA}: {df.groupby(['variavel', 'setor']).ngroups} séries, {len(df)} valores")
    if a.conferir:
        print(conferir(df).round(3).to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
