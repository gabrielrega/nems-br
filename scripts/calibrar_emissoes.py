"""Calibra as emissões de gases de efeito estufa do sistema energético (fase 5: EPM-BR).

Emissão = consumo × fator, como no Emissions Policy Module do NEMS. Fatores padrão do IPCC 2006
(volume 2, tabelas 2.2 a 2.5 e 3.2.1 a 3.6.5) e GWP de 100 anos do AR5. A composição de cada grupo
de fontes do modelo é a do BEN no ano base. Fugitivas do inventário nacional e diesel dos sistemas
isolados da EPE e do ONS (dados/base/emissoes). Não lê o PDE. Gera:

  dados/parametros/calibracao_emissoes.yaml
  config/variaveis_emissoes.yaml e config/dimensoes_emissoes.yaml
  docs/estimacao/fugitivas.md

    python scripts/calibrar_emissoes.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from calibrar_demandas import GRUPOS, NOME_SETOR  # noqa: E402

from nemsbr.dados import gas_plataformas  # noqa: E402

ANO_BASE = 2025
AVISO = "# Gerado por scripts/calibrar_emissoes.py. Não edite à mão.\n"
TJ = 41.868  # TJ por 10³ tep
GWP = {"co2": 1.0, "ch4": 28.0, "n2o": 265.0}  # AR5, 100 anos

# kg de CO2 por TJ (PCI). O carbono da biomassa não conta.
CO2 = {
    "gas_natural": 56100,
    "carvao_vapor": 96100,  # sub-betuminoso
    "carvao_metalurgico": 94600,
    "coque_de_carvao_mineral": 107000,
    "gas_de_cidade_e_de_coqueria": 44400,
    "alcatrao": 80700,
    "oleo_diesel": 74100,
    "oleo_combustivel": 77400,
    "gasolina": 69300,
    "glp": 63100,
    "nafta": 73300,
    "querosene": 71500,
    "coque_de_petroleo": 97500,
    "gas_de_refinaria": 57600,
}
BIOMASSA = ["lenha", "carvao_vegetal", "produtos_da_cana"]
# (CH4, N2O) em kg/TJ por categoria do IPCC: indústria e energia; comércio; casas e agropecuária
_LIQ = {"industria": (3, 0.6), "comercio": (10, 0.6), "residencia": (10, 0.6)}
_GAS = {"industria": (1, 0.1), "comercio": (5, 0.1), "residencia": (5, 0.1)}
_SOL = {"industria": (10, 1.5), "comercio": (10, 1.5), "residencia": (300, 1.5)}
_BIO = {"industria": (30, 4), "comercio": (300, 4), "residencia": (300, 4)}
OUTROS = {
    **{f: _GAS for f in ("gas_natural", "glp", "gas_de_refinaria", "gas_de_cidade_e_de_coqueria")},
    **{f: _SOL for f in ("carvao_vapor", "carvao_metalurgico", "coque_de_carvao_mineral")},
    "alcatrao": _SOL,
    **{
        f: _LIQ
        for f in ("oleo_diesel", "oleo_combustivel", "gasolina", "nafta", "querosene", "biodiesel")
    },
    "coque_de_petroleo": _LIQ,
    "lenha": _BIO,
    "produtos_da_cana": _BIO,
    "carvao_vegetal": {"industria": (200, 4), "comercio": (200, 1), "residencia": (200, 1)},
}
CATEGORIA = {
    "industrial": "industria",
    "setor_energetico": "industria",
    "comercial": "comercio",
    "publico": "comercio",
    "residencial": "residencia",
    "agropecuario": "residencia",
}
# Transporte: gasolina de leves de 1995 em diante com pouca quilometragem; etanol, carros do Brasil
MOVEL = {
    "gasolina_a": (69300, 3.8, 5.7),
    "diesel_a": (74100, 3.9, 3.9),
    "biodiesel": (0, 3.9, 3.9),
    "etanol": (0, 18, 0),
    "gas_natural": (56100, 92, 3),
    "querosene": (71500, 0.5, 2),
    "oleo_combustivel": (77400, 7, 2),
    "trem": (74100, 4.15, 28.6),
    "barco": (74100, 7, 2),
}
ALCOOL = "alcool_etilico_anidro_e_hidratado"
BEN_RODOVIARIO = {"gasolina_a": "gasolina", "diesel_a": "oleo_diesel", "biodiesel": "biodiesel"}
FONTE = {  # fonte do BEN -> fonte na saída
    "gas_natural": "gas_natural",
    "carvao_vapor": "carvao",
    "carvao_metalurgico": "carvao",
    "coque_de_carvao_mineral": "carvao",
    "gas_de_cidade_e_de_coqueria": "carvao",
    "alcatrao": "carvao",
    "oleo_diesel": "oleo_diesel",
    "gasolina": "gasolina",
    "glp": "glp",
    "biodiesel": "biomassa",
    **dict.fromkeys(BIOMASSA, "biomassa"),
}


def fonte_saida(f: str) -> str:
    return FONTE.get(f, "outros_derivados")


def fatores(f: str, categoria: str) -> dict[str, float]:
    ch4, n2o = OUTROS[f][categoria]
    return {"co2": CO2.get(f, 0), "ch4": ch4, "n2o": n2o}


def mt(ktep: float, kg_tj: dict[str, float]) -> dict[str, float]:
    """Milhões de t de CO2 equivalente por gás."""
    return {g: float(ktep) * TJ * v * GWP[g] / 1e9 for g, v in kg_tj.items()}


def isolados_indice() -> dict[int, float]:
    """EMI-3: diesel dos sistemas isolados, 2025 = 1. 2026 e 2027 pela carga do ONS, com a parte do
    diesel de 2027; constante depois."""
    s = yaml.safe_load((RAIZ / "dados/base/emissoes/sistemas_isolados.yaml").read_text("utf-8"))
    g = s["geracao_2027"]
    parte = 1 - (g["gas"] + g["biomassa"]) / g["total"]
    ind = {ANO_BASE: 1.0}
    for a, mw in s["carga_mwmed"].items():
        ind[int(a)] = round(mw * 8.76 * parte / s["diesel_2025"], 6)
    ultimo = max(ind)
    return ind | {a: ind[ultimo] for a in range(ultimo + 1, 2051)}


def fugitivas() -> dict:
    """EMI-6: ln(emissão) contra ln(produção de petróleo), nos anos do inventário desde 2005."""
    inv = pd.read_csv(RAIZ / "dados/base/emissoes/fugitivas_inventario.csv").set_index("ano")
    ep = pd.read_parquet(RAIZ / "dados/base/anp/ep_nacional_mensal.parquet")
    q = ep[ep.variavel == "petroleo_m3"].groupby("ano").valor.sum()
    e = inv.mil_t_co2e[inv.index >= 2005] / 1e3
    x, y = np.log(q[e.index]), np.log(e)
    eps = float(np.polyfit(x, y, 1)[0])
    erros = {"constante": [], "proporcional": [], "elasticidade": []}
    for a in e.index[1:]:
        antes = max(k for k in e.index if k < a)
        fora = [k for k in e.index if k != a]
        b = float(np.polyfit(x[fora], y[fora], 1)[0])  # sem o ano previsto
        for nome, k in (("constante", 0.0), ("proporcional", 1.0), ("elasticidade", b)):
            erros[nome].append(100 * abs(e[antes] * (q[a] / q[antes]) ** k / e[a] - 1))
    ult = int(e.index.max())
    return {
        "elasticidade": round(eps, 4),
        "ano": ult,
        "observado": float(e[ult]),
        "ano_base": float(e[ult] * (q[ANO_BASE] / q[ult]) ** eps),
        "erros": {k: float(np.mean(v)) for k, v in erros.items()},
        "intensidade": (e / q[e.index] * 1e9 / 6.2898).to_dict(),  # kg por barril
        "emissao": e.to_dict(),
    }


def documentar_fugitivas(f: dict) -> None:
    def n(x: float, casas: int = 1) -> str:
        return f"{x:.{casas}f}".replace(".", ",")

    L = [
        "# Emissões fugitivas (gerado)",
        "",
        "Gerado por `scripts/calibrar_emissoes.py`. Inventário nacional (petróleo, gás e carvão) e "
        "produção de petróleo da ANP.",
        "",
        "| ano | milhões de t de CO2 equivalente | kg por barril |",
        "|---:|---:|---:|",
        *(f"| {a} | {n(v)} | {n(f['intensidade'][a])} |" for a, v in f["emissao"].items()),
        "",
        f"A emissão sobe {n(f['elasticidade'], 2)}% para cada 1% de petróleo a mais. De "
        f"{f['ano']} a {ANO_BASE}, isso leva {n(f['observado'])} a "
        f"{n(f['ano_base'])} milhões de t.",
        "",
        "Erro ao prever cada ano do inventário a partir do anterior, com a elasticidade estimada "
        "sem ele:",
        "",
        "| regra | erro médio |",
        "|---|---:|",
        f"| emissão constante | {n(f['erros']['constante'])}% |",
        f"| proporcional ao petróleo | {n(f['erros']['proporcional'])}% |",
        f"| com a elasticidade (adotada) | {n(f['erros']['elasticidade'])}% |",
        "",
        "São só quatro anos de inventário: o número é frágil.",
    ]
    (RAIZ / "docs/estimacao/fugitivas.md").write_text("\n".join(L) + "\n", "utf-8")


def main() -> int:
    ben = pd.read_parquet(RAIZ / "dados/base/ben/ben_consolidado.parquet")
    ep = pd.read_parquet(RAIZ / "dados/base/anp/ep_nacional_mensal.parquet")
    ben = gas_plataformas.completar_ben(ben, ep)  # 2025: gás das plataformas pela ANP
    b = ben[ben.ano == ANO_BASE].set_index(["conta_id", "fonte_id"]).valor.abs()
    # a da fase 5 tem o consumo final de gás com as plataformas pela ANP
    dem = RAIZ / "dados/parametros/calibracao_demandas_fase5.yaml"
    dem = yaml.safe_load(dem.read_text("utf-8"))
    ele = yaml.safe_load(
        (RAIZ / "dados/parametros/calibracao_eletricidade.yaml").read_text("utf-8")
    )
    itens: list[dict] = []
    no_total: list[float] = []

    def item(setor, fonte, variavel, chave, base, emissao, **extra):
        """Emissão de 2025 (por gás) dividida pelo valor de 2025 da variável que a move."""
        coef = {g: float(f"{v / base:.8g}") for g, v in emissao.items() if v}
        if setor != "coque_siderurgia":
            no_total.append(sum(emissao.values()))
        if coef:
            itens.append(
                {"setor": setor, "fonte": fonte, "variavel": variavel, "chave": chave}
                | {"coef": coef}
                | extra
            )

    # EMI-1: consumo final por setor e grupo de fontes, com a composição do BEN dentro do grupo
    for conta, mapa in GRUPOS.items():
        s = NOME_SETOR[conta]
        if s not in CATEGORIA:
            continue
        for f in b[conta].index:
            valor = float(b[conta, f])
            if f not in OUTROS and f != "outras_secundarias_de_petroleo" or valor == 0:
                continue
            # refino e química queimam gás de refinaria; os demais, coque de petróleo
            partes = {f: valor}
            if f == "outras_secundarias_de_petroleo":
                gas = float(b["quimica", f]) if s == "industrial" else valor
                partes = {"gas_de_refinaria": gas, "coque_de_petroleo": valor - gas}
            grupo = mapa.get(f, "outros")
            total = sum(float(b[conta, x]) for x in mapa if mapa[x] == grupo)
            if grupo == "outros":
                total = dem["setores"][s]["grupos"]["outros"]["base"]
            for p, v in partes.items():
                emi = mt(v, fatores(p, CATEGORIA[s]))
                extra = {"mistura": True} if (s, p) == ("agropecuario", "oleo_diesel") else {}
                alvo = [(s, 1.0)]
                if (s, p) == ("industrial", "coque_de_carvao_mineral"):
                    aco = float(b["ferro_gusa_e_aco", p]) / v
                    alvo = [(s, 1 - aco), ("coque_siderurgia", aco)]
                for destino, w in alvo:
                    parte = {g: x * w for g, x in emi.items()}
                    item(destino, fonte_saida(p), f"demanda_{s}", grupo, total, parte, **extra)

    # EMI-2: transportes. O consumo rodoviário do TDM-BR já está em 10³ tep, e o coef é o fator
    def movel(k):
        return dict(zip(("co2", "ch4", "n2o"), MOVEL[k], strict=True))

    rodo = {
        "gasolina_a": ("gasolina", "gasolina_a"),
        "diesel_a": ("oleo_diesel", "diesel_a"),
        "biodiesel": ("biomassa", "biodiesel"),
        "etanol_anidro": ("biomassa", "etanol"),
        "etanol_hidratado": ("biomassa", "etanol"),
    }
    # o BEN soma os dois tipos de etanol; a divisão não muda o fator
    etanol = {f"etanol_{x}": float(b["rodoviario", ALCOOL]) / 2 for x in ("anidro", "hidratado")}
    for chave, (fonte, k) in rodo.items():
        v = etanol[chave] if k == "etanol" else float(b["rodoviario", BEN_RODOVIARIO[k]])
        item("transportes", fonte, "transporte_consumo", chave, v, mt(v, movel(k)))
    item(
        "transportes",
        "gas_natural",
        "demanda_transportes_complemento",
        "gas_natural",
        float(b["rodoviario", "gas_natural"]),
        mt(b["rodoviario", "gas_natural"], movel("gas_natural")),
    )
    diesel_rodo = float(b["rodoviario", "oleo_diesel"])
    for conta, k in (("ferroviario", "trem"), ("hidroviario", "barco")):
        emi = mt(b[conta, "oleo_diesel"], movel(k))
        item("transportes", "oleo_diesel", "transporte_consumo", "diesel_a", diesel_rodo, emi)
    aereo = b["aereo", "querosene"] + b["aereo", "gasolina"]
    emi = mt(aereo, movel("querosene"))
    indice = "derivados_indice_demanda"
    item("transportes", "outros_derivados", indice, "querosene_de_aviacao", 1.0, emi)
    emi = mt(b["hidroviario", "oleo_combustivel"], movel("oleo_combustivel"))
    item("transportes", "outros_derivados", indice, "oleo_combustivel", 1.0, emi)

    # EMI-3: geração elétrica. As centrais de serviço público do BEN seguem o despacho; o diesel é
    # dos sistemas isolados
    ger25 = {
        g: sum(sum(v["geracao_termica"][g]) / 12 for v in ele["subsistemas"].values())
        for g in ("gas", "carvao", "oleo")
    }
    cp = b["centrais_eletricas_de_servico_publico"]
    for g, f in (("gas", "gas_natural"), ("carvao", "carvao_vapor"), ("oleo", "oleo_combustivel")):
        emi = mt(cp[f], fatores(f, "industria"))
        if g == "oleo":
            x = mt(cp["outras_secundarias_de_petroleo"], fatores("gas_de_refinaria", "industria"))
            emi = {k: emi[k] + x[k] for k in emi}
        item("eletrico_sin", fonte_saida(f), "eletricidade_geracao", g, ger25[g], emi)
    isolados = mt(cp["oleo_diesel"], fatores("oleo_diesel", "industria"))
    serie = isolados_indice()

    # EMI-4: autoprodução. O gás úmido é o das plataformas e segue o consumo próprio do E&P; o seco,
    # o consumo final de gás; o resto, a indústria
    au = b["centrais_eletricas_autoprodutoras"]
    gas25 = dem["ligacoes"]["gas_consumo_final_ano_base"]
    seco = gas_plataformas.AUTOPRODUTORAS_SECO[ANO_BASE] * gas_plataformas.SECO
    emi = mt(seco, fatores("gas_natural", "industria"))
    item("autoproducao", "gas_natural", "demanda_final_fonte", "gas_natural", gas25, emi)
    reservas = yaml.safe_load(
        (RAIZ / "dados/parametros/calibracao_reservas.yaml").read_text("utf-8")
    )
    proprio25 = reservas["gas_destino_observado"][ANO_BASE]["consumo_proprio"]
    emi = mt(au["gas_natural"] - seco, fatores("gas_natural", "industria"))
    item("autoproducao", "gas_natural", "gas_destino", "consumo_proprio", proprio25, emi)
    ind25 = sum(g["base"] for g in dem["setores"]["industrial"]["grupos"].values())
    for f in (
        "carvao_vapor",
        "gas_de_cidade_e_de_coqueria",
        "alcatrao",
        "oleo_diesel",
        "oleo_combustivel",
        "outras_secundarias_de_petroleo",
        "lenha",
        "produtos_da_cana",
    ):
        p = "gas_de_refinaria" if f == "outras_secundarias_de_petroleo" else f
        emi = mt(au[f], fatores(p, "industria"))
        item("autoproducao", fonte_saida(p), "demanda_industrial", "total", ind25, emi)

    # EMI-5: gás natural que vira hidrogênio nas refinarias
    carga = dem["energetico"]["carga_refino_ano_base"]
    emi = mt(b["outras_transformacoes", "gas_natural"], {"co2": CO2["gas_natural"]})
    item("setor_energetico", "gas_natural", "refino_carga", "total", carga, emi)

    # EMI-6: fugitivas, do inventário nacional, com a produção de petróleo
    fug = fugitivas()
    prod, eps = dem["energetico"]["producao_petroleo_ano_base"], fug["elasticidade"]
    emi = {"co2": fug["ano_base"]}  # em CO2 equivalente
    item("fugitivas", "fugitivas", "producao_petroleo", "total", prod**eps, emi, expoente=eps)
    documentar_fugitivas(fug)

    fase2 = yaml.safe_load((RAIZ / "dados/parametros/calibracao_fase2.yaml").read_text("utf-8"))
    cal = {
        "ano_base": ANO_BASE,
        "unidade": "coef: milhões de t de CO2 equivalente por unidade da variável",
        "gwp": GWP,
        "total_ano_base": round(sum(no_total) + sum(isolados.values()), 4),
        "mistura_biodiesel_ano_base": fase2["mistura_biodiesel_ano_base"],
        "isolados": {"emissao": {g: round(v, 6) for g, v in isolados.items()}, "indice": serie},
        "itens": itens,
    }
    destino = RAIZ / "dados/parametros/calibracao_emissoes.yaml"
    destino.write_text(AVISO + yaml.safe_dump(cal, allow_unicode=True, sort_keys=False), "utf-8")

    setores = {
        "transportes": "Transportes",
        "industrial": "Indústria",
        "setor_energetico": "Setor energético",
        "eletrico_sin": "Geração elétrica do SIN",
        "eletrico_isolados": "Sistemas isolados",
        "autoproducao": "Autoprodução de eletricidade",
        "agropecuario": "Agropecuária",
        "residencial": "Residências",
        "comercial": "Comércio e serviços",
        "publico": "Setor público",
        "fugitivas": "Emissões fugitivas",
        "coque_siderurgia": "Coque da siderurgia (fora do total)",
        "total": "Total",
        "total_com_coque": "Total com o coque da siderurgia",
        "gasolina": "Gasolina",
        "outros_derivados": "Outros derivados de petróleo",
        "biomassa": "Biomassa (só CH4 e N2O)",
        "co2": "CO2",
        "ch4": "CH4",
        "n2o": "N2O",
        "por_habitante": "Emissões por habitante",
        "eletricidade_sin": "Emissões por MWh do SIN",
        "por_pib": "Emissões por PIB (2025 = 1)",
    }
    ss = list(setores)[:14]
    ff = ["gas_natural", "carvao", "oleo_diesel", "gasolina", "glp", "outros_derivados"]

    def var(descricao, unidade, chaves, piso):
        return dict(descricao=descricao, unidade=unidade, regioes=["BR"], setores=chaves, piso=piso)

    mt_u = "milhões de t de CO2 equivalente"
    variaveis = {
        "emissoes": var("Emissões da produção e do uso de energia, por setor", mt_u, ss, 0.01),
        "emissoes_fonte": var(
            "Emissões por fonte, sem o coque da siderurgia",
            mt_u,
            [*ff, "biomassa", "fugitivas", "total"],
            0.01,
        ),
        "emissoes_gas": var(
            "Emissões da combustão por gás, sem as fugitivas", mt_u, ["co2", "ch4", "n2o"], 0.01
        ),
        "emissoes_habitante": var(
            "Emissões por habitante", "t de CO2 equivalente", ["total"], 0.001
        ),
        "emissoes_eletricidade": var(
            "Emissões do SIN por energia gerada", "kg de CO2 equivalente/MWh", ["total"], 0.01
        ),
        "emissoes_pib": var("Emissões por unidade de PIB", "índice, 2025 = 1", ["total"], 0.001),
    }
    for k in ("por_habitante", "eletricidade_sin", "por_pib", "total"):
        setores.pop(k)
    existentes = {}
    for arq in (RAIZ / "config").glob("dimensoes*.yaml"):
        if arq.name != "dimensoes_emissoes.yaml":
            existentes |= yaml.safe_load(arq.read_text("utf-8")).get("setores") or {}
    novos = {k: v for k, v in setores.items() if k not in existentes}
    for nome, d in (("variaveis", variaveis), ("dimensoes", None)):
        corpo = {"variaveis": d} if d else {"setores": novos}
        (RAIZ / f"config/{nome}_emissoes.yaml").write_text(
            AVISO + yaml.safe_dump(corpo, allow_unicode=True, sort_keys=False), "utf-8"
        )
    print(len(itens), "itens; setores novos:", list(novos))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
