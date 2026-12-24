"""Calibra a difusão dos carros eletrificados (FRT-6 a FRT-8, fase 5), sem o PDE.

O caminho das vendas de elétricos e híbridos plug-in sai de um painel de 37 países (IEA, 2012–2025);
o ponto de partida, das vendas no Brasil até novembro de 2026 (ABVE e Fenabrave). Gera:

  dados/parametros/calibracao_eletrificados.yaml
  config/variaveis_eletrificados.yaml e config/dimensoes_eletrificados.yaml
  docs/estimacao/eletrificados.md

Rode depois de montar_base_difusao.py e calibrar_fase2.py.

    python scripts/calibrar_eletrificados.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from nemsbr.tdm.frota import (  # noqa: E402
    TWH_KTEP,
    caminho_plugin,
    estoque,
    otto_efetiva,
    parcelas_uso,
    vendas_otto,
)

AVISO = "# Gerado por scripts/calibrar_eletrificados.py. Não edite à mão.\n"
MINIMO = 0.03  # participação a partir da qual o ritmo é parecido entre os países
FIM = 2050
# Consumo de combustível em relação ao flex da mesma safra
PESO_OTTO = {
    "bev": 0.0,
    # metade dos km no motor elétrico (45% a 49% nos particulares da Europa, ICCT, 2022), e o resto
    # com o consumo do híbrido
    "phev": 0.53 * 0.72,
    "hev": 0.72,  # hipótese
    "mhev": 0.93,  # hipótese
}
ELETRICO_PHEV = 0.47
KWH_KM = {"bev": 0.17, "phev": 0.22}  # na tomada, com a perda da recarga (hipótese)
# +1% na gasolina, +0,85% nas vendas de elétricos (quatro países nórdicos, DTU); perto de 1 no
# logito com participações como a do Brasil hoje
SENSIBILIDADE_GASOLINA = 0.85
TECNOLOGIAS = ["bev", "phev", "hev", "mhev"]


def logito(s):
    return np.log(s / (1 - s))


def painel() -> pd.DataFrame:
    """Participação e variação do logito no ano seguinte, por país, sem o Brasil."""
    d = pd.read_csv(RAIZ / "dados/base/difusao/plugin_paises.csv")
    s = d.pivot(index="ano", columns="pais", values="participacao")
    g = logito(s).diff().shift(-1)
    x = pd.concat([s.stack().rename("s"), g.stack().rename("g")], axis=1).dropna().reset_index()
    return x[(x.pais != "BRA") & (x.s > MINIMO)]


def estimar(x: pd.DataFrame) -> dict:
    a = np.c_[np.ones(len(x)), logito(x.s)]
    b, *_ = np.linalg.lstsq(a, x.g, rcond=None)
    e = x.g - a @ b
    cov = np.linalg.inv(a.T @ a) * float(e @ e) / (len(x) - 2)
    por_pais = e.groupby(x.pais).agg(["mean", "count"])
    por_pais = por_pais[por_pais["count"] >= 3]
    return {
        "a": float(b[0]),
        "b": float(b[1]),
        "ep": [float(k) for k in np.sqrt(np.diag(cov))],
        "n": len(x),
        "paises": int(x.pais.nunique()),
        "quartis": [float(por_pais["mean"].quantile(k)) for k in (0.25, 0.75)],
    }


def avaliar() -> pd.DataFrame:
    """Origem móvel no painel: erro, em pontos, da participação prevista de cada país."""
    d = pd.read_csv(RAIZ / "dados/base/difusao/plugin_paises.csv")
    s = d.pivot(index="ano", columns="pais", values="participacao").drop(columns="BRA")
    x, linhas = painel(), []
    for o in range(2018, 2025):
        c = estimar(x[x.ano < o])
        for p in s:
            if not s[p][o] > MINIMO:
                continue
            cam = caminho_plugin(s[p][o], o, 2025, c["a"], c["b"])
            passo = max(s[p][o] - s[p][o - 1], 0)
            for h in range(1, 2026 - o):
                obs = s[p][o + h]
                reta = min(s[p][o] + h * passo, 1)
                linhas.append((h, cam[o + h] - obs, reta - obs, s[p][o] - obs))
    return pd.DataFrame(linhas, columns=["h", "caminho", "reta", "parado"])


def main() -> int:
    f2 = yaml.safe_load(
        (RAIZ / "dados/parametros/calibracao_transporte_fase5.yaml").read_text("utf-8")
    )
    fr, ab = f2["frota"], f2["ano_base"]
    ate_fase4 = yaml.safe_load(
        (RAIZ / "dados/parametros/calibracao_fase2.yaml").read_text("utf-8")
    )["frota"]
    br = pd.read_csv(RAIZ / "dados/base/difusao/eletrificados_brasil.csv").set_index("ano")
    ultimo = int(br.index.max())
    parte = br[TECNOLOGIAS].div(br.mercado, axis=0)
    plugin = parte.bev + parte.phev
    est = estimar(painel())
    lento, rapido = est["quartis"]
    ritmos = {"lento": est["a"] + lento, "referencia": est["a"], "rapido": est["a"] + rapido}

    comp = br[TECNOLOGIAS].div(br[TECNOLOGIAS].sum(axis=1), axis=0)
    pesos = {int(a): float(sum(comp.loc[a, t] * PESO_OTTO[t] for t in PESO_OTTO)) for a in br.index}
    vendas = pd.read_parquet(RAIZ / "dados/base/anfavea/emplacamentos_leves.parquet")
    curvas = {c: tuple(v) for c, v in fr["sucateamento"].items()}
    vo = vendas_otto(vendas, pesos)
    f, e = parcelas_uso(vo, ab, curvas, 1.0)

    def rodar_ktep(ano: int) -> float:
        tot = 0.0
        for t, kwh in KWH_KM.items():
            v = vendas[vendas.combustivel == "eletrificado"].copy()
            v["unidades"] *= [comp[t].get(a, comp[t].iloc[0]) for a in v.ano]
            k = estoque(v, ano, curvas, uso=True)["eletrificado"]
            tot += k * (ELETRICO_PHEV if t == "phev" else 1.0) * kwh / 1e9 * TWH_KTEP
        return tot

    ben = pd.read_parquet(RAIZ / "dados/base/ben/ben_consolidado.parquet")
    ben = ben[(ben.fonte_id == "eletricidade") & (ben.conta_id == "rodoviario")]
    ben = ben.set_index("ano").valor
    cal = {
        "ano_base": ab,
        "caminho": {
            "a": {k: round(v, 6) for k, v in ritmos.items()},
            "b": round(est["b"], 6),
            "ultimo_observado": ultimo,
            "plugin": {int(a): round(float(v), 6) for a, v in plugin.items()},
        },
        "sensibilidade_gasolina": SENSIBILIDADE_GASOLINA,
        "preco_gasolina_ano_base": round(
            sum(r["preco_gasolina_c"] * r["volume_gasolina_c"] for r in f2["regioes"].values())
            / sum(r["volume_gasolina_c"] for r in f2["regioes"].values()),
            6,
        ),
        "tecnologias": {
            t: {int(a): round(float(v), 6) for a, v in comp[t].items()} for t in TECNOLOGIAS
        },
        # do ano com dado mais recente em diante
        "parte_bev": round(float(br.bev[ultimo] / (br.bev + br.phev)[ultimo]), 4),
        "hibridos_no_resto": round(
            float((parte.hev + parte.mhev)[ultimo] / (1 - plugin[ultimo])), 6
        ),
        "parte_hev": round(float(br.hev[ultimo] / (br.hev + br.mhev)[ultimo]), 4),
        "peso_otto": {k: round(v, 4) for k, v in PESO_OTTO.items()},
        "eletrico_phev": ELETRICO_PHEV,
        "kwh_km": KWH_KM,
        "eletricidade_ano_base": round(float(ben[ab]), 4),
        "base": {  # no lugar das bases da fase 2, com os eletrificados pesados por tecnologia
            "otto_efetiva_ano_base": round(otto_efetiva(estoque(vo, ab, curvas), 1.0), 1),
            "fracao_flex_ano_base": round(f, 10),
            "fracao_etanol_dedicado_ano_base": round(e, 10),
        },
    }
    (RAIZ / "dados/parametros/calibracao_eletrificados.yaml").write_text(
        AVISO + yaml.safe_dump(cal, allow_unicode=True, sort_keys=False), "utf-8"
    )
    var = {
        "vendas_eletrificados": (
            "Parcela de cada tecnologia nas vendas de automóveis e comerciais leves",
            "fração",
            [*TECNOLOGIAS, "plugin"],
            0.001,
        ),
        "frota_eletrificada": (
            "Frota de carros elétricos e híbridos plug-in no fim do ano",
            "veículos",
            ["bev", "phev"],
            1000,
        ),
        "eletricidade_veiculos": (
            "Eletricidade dos carros elétricos e híbridos plug-in, na tomada",
            "10³ tep/ano",
            ["bev", "phev", "total"],
            1.0,
        ),
    }
    corpo = {
        k: {"descricao": d, "unidade": u, "regioes": ["BR"], "setores": s, "piso": p}
        for k, (d, u, s, p) in var.items()
    }
    setores = {
        "bev": "Elétricos a bateria",
        "phev": "Híbridos plug-in",
        "hev": "Híbridos sem recarga externa",
        "mhev": "Micro-híbridos",
        "plugin": "Elétricos e híbridos plug-in",
    }
    for nome, chave, dic in (("variaveis", "variaveis", corpo), ("dimensoes", "setores", setores)):
        (RAIZ / f"config/{nome}_eletrificados.yaml").write_text(
            AVISO + yaml.safe_dump({chave: dic}, allow_unicode=True, sort_keys=False), "utf-8"
        )

    av = avaliar()
    anos = [2026, 2028, 2030, 2035, 2040, 2050]
    cams = {k: caminho_plugin(plugin[ultimo], ultimo, FIM, a, est["b"]) for k, a in ritmos.items()}
    pde = pd.read_parquet(RAIZ / "dados/base/pde2035/frota_leve.parquet").set_index("ano")
    x = [
        "# Carros eletrificados: ritmo de difusão (gerado)",
        "",
        "Gerado por `scripts/calibrar_eletrificados.py`. Participação dos elétricos e híbridos "
        "plug-in nas vendas de carros (IEA, 2012–2025). Uma equação para os países que já "
        f"passaram de {100 * MINIMO:.0f}%: variação anual do logito = a + b · logito.",
        "",
        f"- a = {est['a']:.3f} (erro-padrão {est['ep'][0]:.3f}), b = {est['b']:.3f} "
        f"({est['ep'][1]:.3f}), {est['n']} observações de {est['paises']} países.",
        f"- Ritmos lento e rápido: `a` somado ao primeiro e ao terceiro quartil dos "
        f"resíduos médios de cada país ({lento:+.3f} e {rapido:+.3f}).",
        "- O Brasil fica fora da estimação.",
        "",
        "## Origem móvel (2018 a 2024, até 2025)",
        "",
        "Erro médio absoluto e viés da participação, em pontos percentuais.",
        "",
        "| horizonte | caminho | viés | mesmo passo do último ano | viés | sem crescimento |",
        "|---:|---:|---:|---:|---:|---:|",
    ]
    for h, g in av.groupby("h"):
        v = [g.caminho.abs(), g.caminho, g.reta.abs(), g.reta, g.parado.abs()]
        x.append(f"| {h} | " + " | ".join(f"{100 * k.mean():.1f}" for k in v) + " |")
    x += [
        "",
        "Até quatro anos à frente, o caminho não ganha da reta, e superestima em 1 a 10 pontos: "
        "as vendas pararam em vários países em 2023 e 2024. A partir de cinco anos, erra menos.",
        "",
        "## Caminho do Brasil, % das vendas de leves (sem a resposta à gasolina)",
        "",
        "| ano | lento | referência | rápido |",
        "|---|---:|---:|---:|",
    ]
    for a in anos:
        x.append(
            f"| {a} | "
            + " | ".join(f"{100 * cams[k][a]:.0f}" for k in ("lento", "referencia", "rapido"))
            + " |"
        )
    x += [
        "",
        "Observado: "
        + ", ".join(f"{100 * v:.1f}% em {a}" for a, v in plugin.items())
        + f" ({ultimo} até novembro).",
        "",
        "## Eletricidade",
        "",
        "Consumo que a frota estimada daria com "
        f"{KWH_KM['bev']} kWh/km nos elétricos, contra o do transporte rodoviário no BEN, 10³ tep. "
        "A quilometragem por idade é a do inventário do MMA. O modelo parte do BEN e usa a frota "
        "para o crescimento.",
        "",
        "| ano | frota | BEN |",
        "|---|---:|---:|",
    ]
    x += [f"| {a} | {rodar_ktep(a):.0f} | {ben[a]:.0f} |" for a in range(2021, ab + 1)]
    leves = ["flex", "etanol", "gasolina", "diesel", "eletrificado"]
    p35 = pde.loc[2035, "eletrificado"] / pde.loc[2035, leves].sum()
    x += [
        "",
        "## Comparação com o PDE 2035",
        "",
        "O PDE não entra na calibração. Ele põe os eletrificados em "
        f"{100 * p35:.0f}% da frota em 2035, o que o modelo antigo traduzia em "
        f"{100 * ate_fase4['eletrificados_alvo']:.0f}% das vendas daquele ano. "
        "Em 2026, até novembro, os "
        f"eletrificados já são {100 * parte.loc[ultimo].sum():.0f}% das vendas.",
        "",
    ]
    (RAIZ / "docs/estimacao/eletrificados.md").write_text("\n".join(x), "utf-8")
    print("\n".join(x))
    print(pesos, cal["base"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
