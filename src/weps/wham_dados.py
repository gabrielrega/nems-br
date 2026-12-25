"""Dados do WHAM (WEPS, IEO2023): tabelas do pacote público e entradas lidas do restart.

As tabelas ficam em build/weps/ieo2023/Source/models/WHAM (scripts/weps_baixar.py). As do pacote
público são aproximadas: a EIA trocou por valores fictícios os dados pagos (Rystad, pesquisa de
refinarias da OGJ, Bloomberg). A capacidade de refino por região sai da tabela por país do mesmo
pacote (`capacidade: paises`), e não da fictícia.

Unidades: líquidos em milhões de b/d, gás em bilhões de pés cúbicos por dia (Bcf/d), preços em US$
de 2015 por barril (= milhões de US$ por milhão de barris) e em milhões de US$ por Bcf.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

PETROLEO = ("heavy_sour", "heavy_sweet", "med_sour", "med_sweet", "light_sweet", "condensate")
PRODUTOS = (
    "gasoline",
    "distillate",
    "kerojet",
    "resid_loS",
    "resid_hiS",
    "pet_other_x",
    "pet_seq",
    "lpg_rf",
)
TBTU_POR_BCFD = 378.505  # trilhões de Btu por ano para 1 Bcf/d
MMBTU_POR_BCF = 1.037e6
DIAS = 365
ULTIMO_ANO_HISTORICO = 2021
ANOS_STEO = (2022, 2023, 2024)
# parcela do óleo combustível com baixo teor de enxofre (WHAM.ams, Full_Cycle)
BAIXO_ENXOFRE = 0.6


def ler_tabela(arquivo: Path) -> pd.DataFrame:
    """Uma `Composite Table` do AIMMS, com comentários em `!` e `;` no fim."""
    linhas = [
        x.strip().rstrip(";").strip()
        for x in arquivo.read_text("utf-8", errors="replace").splitlines()
        if not x.strip().startswith("!")
    ]
    linhas = [x for x in linhas if x]
    if linhas[0].lower().startswith("composite table"):
        linhas = linhas[1:]
    corpo = [x.split() for x in linhas]
    d = pd.DataFrame(corpo[1:], columns=corpo[0])
    chaves = {"r1", "r2", "r_s", "r_f", "r_d", "c", "c_oil", "c_products", "m", "m_ship"}
    chaves |= {"n1", "n2", "rfi_s", "rf_mode", "rf_type", "rf_unit", "rfo", "rfo_c", "line", "bp"}
    chaves |= {"i"}
    for col in d:
        if col not in chaves:
            d[col] = pd.to_numeric(d[col])
    return d


def ler_conjuntos(arquivo: Path) -> dict[str, list[str]]:
    achados = re.findall(r"(\w+)\s*:=\s*DATA\s*\{([^}]*)\}", arquivo.read_text("utf-8"))
    return {k: [x.strip() for x in v.split(",") if x.strip()] for k, v in achados}


def _dic(d: pd.DataFrame, chaves: list[str], valor: str, escala: float = 1.0) -> dict:
    idx = d[chaves[0]] if len(chaves) == 1 else d[chaves].itertuples(index=False, name=None)
    return dict(zip(idx, d[valor] * escala, strict=True))


@dataclass
class Dados:
    oferta: list[str]
    refino: list[str]
    demanda: list[str]
    arcos: dict[tuple, float]  # (origem, destino, produto, modo) -> custo logístico
    arcos_duto: dict[tuple, list[str]]  # (origem, destino, produto, modo) -> dutos
    capacidade_duto: dict[tuple, float]
    curva: dict[tuple, list[tuple[float, float]]]  # (região, produto) -> [(quantidade, preço)]
    diferencial_petroleo: dict[str, float]
    diferencial_gas: dict[str, float]
    permitido: set[tuple[str, str]]
    lgn: dict[str, float]  # LGN por gás, milhões de b/d por Bcf/d
    max_petroleo: dict[str, float]
    max_gas: dict[str, float]
    capacidade_refino: dict[str, float]
    capacidade_unidade: dict[tuple[str, str, int], float]
    processos: dict[tuple, dict]  # (carga, modo, tipo) -> rendimentos, insumos, unidades
    expansao: dict[str, float]
    diferencial_gasolina: dict[str, float]
    precos_calibracao: dict[tuple[str, str], float]
    perdas: dict[str, dict[str, float]]
    regioes: pd.DataFrame
    refino_para_ieo: dict[tuple[str, str], float]
    notas: list[str] = field(default_factory=list)


def _custos_logisticos(d: Path, oferta, refino) -> tuple[dict, dict, dict]:
    """LOGISTIC_RATE (WHAM.ams): frete médio entre os países das duas regiões, tarifa média dos
    dutos, liquefação e regaseificação, e o adicional fixo de cada arco."""
    log = d / "logistics"
    mapa = ler_tabela(d / "other/region_map.txt").rename(columns={"n1": "pais", "r1": "regiao"})[
        ["pais", "regiao"]
    ]
    paises = mapa.groupby("regiao").pais.apply(set).to_dict()
    frete: dict[str, dict[tuple[str, str], float]] = {}
    for m, g in ler_tabela(log / "shiprate.txt").groupby("m_ship"):
        frete[m] = _dic(g[g.shiprate > 0], ["n1", "n2"], "shiprate")
    navio = ler_tabela(log / "bihaul.txt").groupby("c").m_ship.apply(list).to_dict()
    duto_do = ler_tabela(log / "bipipe.txt").groupby("c").m.apply(list).to_dict()
    tarifa = _dic(ler_tabela(log / "prate.txt"), ["line", "m"], "prate")
    tarifa["116", "p_gas"] = 1.5
    cap = _dic(ler_tabela(log / "linecap.txt"), ["line", "m"], "linecap")
    cap = {k: v if k[1] == "p_gas" else v / 1e6 for k, v in cap.items()}
    cap["116", "p_gas"] = cap.get(("116", "p_gas"), 0.0) + 3.7  # Força da Sibéria 1 e 2
    for linha in ("72", "77"):  # Nord Stream
        for k in [k for k in cap if k[0] == linha]:
            cap[k] = 0.0
    dutos: dict[tuple[str, str], list[str]] = {}
    for x in ler_tabela(log / "pipelinemap.txt").itertuples():
        dutos.setdefault((x.r1, x.r2), []).append(x.line)
    dom = ler_tabela(log / "bidom.txt")
    dom = set(zip(dom.r1, dom.r2, strict=True))
    liq = _dic(ler_tabela(log / "lique_cost.txt"), ["r1"], "liquecost", 1e-6)
    regas = _dic(ler_tabela(log / "regas_cost.txt"), ["r2"], "regascost", 1e-6)
    viavel = ler_tabela(log / "viable_arcs.txt")
    viavel = set(zip(viavel.r1, viavel.r2, strict=True))

    media: dict[tuple[str, str, str], float] = {}

    def frete_medio(a: str, b: str, m: str) -> float:
        if (a, b, m) not in media:
            t = frete.get(m, {})
            v = [
                t[x, y]
                for x in paises.get(a, ())
                for y in paises.get(b, ())
                if x != y and (x, y) in t
            ]
            media[a, b, m] = sum(v) / len(v) if v else 0.0
        return media[a, b, m]

    russia_asia = {
        ("ref_RUS", "dem_URA_ASIA"),
        ("ref_URA_ASIA", "dem_RUS"),
        ("sup_RUS", "dem_URA_ASIA"),
        ("sup_URA_ASIA", "dem_RUS"),
    }
    arcos, arcos_duto = {}, {}
    for x in ler_tabela(log / "product_flows.txt").itertuples():
        a, b, c = x.r1, x.r2, x.c
        if (a, b) not in viavel or c == "petcoke_mktd":
            continue
        gas = c == "natgas"
        # insumo sai da oferta; produto, do refino
        if (a in refino) == (gas or c == "ngpl" or c in PETROLEO):
            continue
        if gas:
            if (a, b) in russia_asia:
                fixo = 1.4
            elif b in refino:
                fixo = 1.2 if {a[4:], b[4:]} == {"RUS", "URA_ASIA"} else 0.8
            else:
                fixo = 1.0
        else:
            fixo = 0.4 if (a, b) in russia_asia and a in refino else 0.1
        if (a, b) in dom:
            arcos[a, b, c, "domestic"] = fixo
        for m in navio.get(c, []):
            f = frete_medio(a, b, m) if a != b else 0.0
            if f > 0:
                extra = liq.get(a, 0.0) + regas.get(b, 0.0) if m == "ship_lng" else 0.0
                arcos[a, b, c, m] = (f * 1e-6 if gas else f) + extra + fixo
        for m in duto_do.get(c, []):
            linhas = [k for k in dutos.get((a, b), []) if tarifa.get((k, m), 0.0) > 0]
            if linhas:
                t = sum(tarifa[k, m] for k in linhas) / len(linhas)
                arcos[a, b, c, m] = (t * 1e-6 if gas else t) + fixo
                arcos_duto[a, b, c, m] = linhas
    return arcos, arcos_duto, cap


def carregar(raiz: Path, capacidade: str = "paises") -> Dados:
    """Tabelas do pacote. `capacidade`: do refino, `paises` (tabela por país do pacote) ou `pacote`
    (a fictícia, que a EIA pôs no lugar da paga)."""
    base = raiz / "build/weps/ieo2023/Source/models/WHAM"
    d = base / "data"
    conj = ler_conjuntos(d / "other/regions.txt")
    oferta, refino, demanda = conj["RSupply_"], conj["RRefinery_"], conj["RDemand_"]
    arcos, arcos_duto, cap_duto = _custos_logisticos(d, set(oferta), set(refino))

    up = d / "upstream"
    pontos = _dic(ler_tabela(up / "break_points.txt"), ["r_s", "c", "bp"], "break_point")
    fun = ler_tabela(up / "piecewise_functions.txt").set_index(["r_s", "c", "i"])
    curva = {}
    for (r, c, bp), q in sorted(pontos.items()):
        i = "0" if bp in ("0", "1") else "1"
        f = fun.loc[(r, c, i)]
        escala = 1.0 if c == "natgas" else 1e-6
        curva.setdefault((r, c), []).append((q * escala, float(f["intercept"] + f["slope"] * q)))
    selec = ler_tabela(up / "map_major_crudes_region.txt")

    ref = d / "refinery_operation"
    processos: dict[tuple, dict] = {}
    k = ["rfi_s", "rf_mode", "rf_type"]
    for nome, col in (("catchem", "catchem"), ("ref_elec", "ref_elec"), ("ref_gas", "ref_gas")):
        for chave, v in _dic(ler_tabela(ref / f"{nome}.txt"), k, col).items():
            processos.setdefault(chave, {})[nome] = v
    y = ler_tabela(ref / "yield.txt")
    for x in y.itertuples():
        chave = (x.rfi_s, x.rf_mode, x.rf_type)
        processos.setdefault(chave, {}).setdefault("rend", {})[x.rfo] = x[5]
    for x in ler_tabela(ref / "unit_utilization.txt").itertuples():
        chave = (x.rfi_s, x.rf_mode, x.rf_type)
        processos.setdefault(chave, {}).setdefault("unid", {})[x.rf_unit] = x.unit_utilization
    mistura: dict[tuple, dict] = {}
    for x in ler_tabela(ref / "slate_mix.txt").itertuples():
        mistura.setdefault((x.rfi_s, x.rf_type), {})[x.c_oil] = x.slate_mix
    validos = {}
    for (carga, modo, tipo), p in processos.items():
        # cons_valid_yield e cons_invalid_utilization
        if (modo == "simple") != (tipo == "simple") or sum(p.get("rend", {}).values()) == 0:
            continue
        validos[carga, modo, tipo] = {**p, "carga": mistura.get((carga, tipo), {})}

    cap_pais = pd.read_csv(d / "other/ref_proportion_cap.txt")
    cap_pais = "ref_" + cap_pais["WHAM Refining Region"], cap_pais.Crude / 1e6
    paises = pd.DataFrame({"r": cap_pais[0], "v": cap_pais[1]}).groupby("r").v.sum().to_dict()
    ficticia = _dic(ler_tabela(ref / "crude_cap.txt"), ["r_f"], "crude_cap", 1e-6)
    conf = pd.read_excel(base / "Inputs/refinery_config.xlsx")
    gl = ler_tabela(d / "logistics/gas_losses_exp.txt")
    razao = pd.read_csv(d / "other/ref_to_ieo_ratio.txt")
    calib = ler_tabela(d / "other/calibration_prices.txt")
    return Dados(
        oferta=oferta,
        refino=refino,
        demanda=demanda,
        arcos=arcos,
        arcos_duto=arcos_duto,
        capacidade_duto=cap_duto,
        curva=curva,
        diferencial_petroleo=_dic(
            ler_tabela(up / "oil_price_differentials.txt"), ["c_oil"], "oil_diffs"
        ),
        diferencial_gas=_dic(
            ler_tabela(up / "natgas_price_differentials.txt"), ["r_s"], "gas_differential", 1e6
        ),
        permitido=set(
            zip(
                selec.r_s[selec.crude_selected == 1],
                selec.c_oil[selec.crude_selected == 1],
                strict=True,
            )
        ),
        lgn=_dic(ler_tabela(d / "other/ngpl_percent.txt"), ["r_s"], "ngpl_pct", 1e-6),
        max_petroleo=_dic(ler_tabela(up / "max_prod.txt"), ["r_s"], "max_prod", 1e-6),
        max_gas=_dic(ler_tabela(up / "max_ng_prod.txt"), ["r_s"], "max_natgas_prod"),
        capacidade_refino=paises if capacidade == "paises" else ficticia,
        capacidade_unidade=_dic(
            ler_tabela(ref / "unit_capacity.txt").astype({"yr": int}),
            ["r_f", "rf_unit", "yr"],
            "unit_capacity",
            1e-6,
        ),
        processos=validos,
        expansao={
            "ref_" + r: v * on / 1e6
            for r, v, on in zip(conf.r_f, conf.expansion_volume, conf.expansion_on, strict=True)
        },
        diferencial_gasolina=_dic(
            ler_tabela(ref / "mogas_diff.txt"), ["c_products"], "mogas_differential"
        ),
        precos_calibracao=_dic(calib, ["r_d", "c"], "weighted_price"),
        perdas={
            "liquefacao": _dic(gl, ["r1"], "liq_loss_pct"),
            "duto": _dic(gl, ["r1"], "pipe_loss_pct"),
            "regas": _dic(ler_tabela(d / "logistics/gas_losses_imp.txt"), ["r2"], "regas_loss_pct"),
        },
        regioes=pd.read_excel(d / "other/regionality.xlsx"),
        refino_para_ieo={(x[1], "ref_" + x[2]): x[3] for x in razao.itertuples()},
    )
