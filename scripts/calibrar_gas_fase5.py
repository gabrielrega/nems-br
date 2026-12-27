"""Calibra o balanço de gás da fase 5 e monta as premissas da oferta, sem o PDE.

Gera:
  dados/parametros/calibracao_gas_fase5.yaml      balanço de 2025 (BEN, ANP e Anuário)
  dados/parametros/calibracao_precos_fase5.yaml   a de calibrar_precos.py com a oferta desse balanço
  dados/espelhos/gas_bolivia_<cenario>.parquet    limites do gasoduto e da regaseificação e UPGNs
  dados/espelhos/gas_projetos_<cenario>.parquet   Raia e Sergipe Águas Profundas
  config/variaveis_gas_fase5.yaml
  docs/estimacao/oferta_gas.md

Rode depois de calibrar_precos.py e antes de calibrar_macro.py.

    python scripts/calibrar_gas_fase5.py
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from avaliar_edificios import _n  # noqa: E402

from nemsbr.precos.modulos import custo_da_carteira  # noqa: E402
from nemsbr.retro.gas import balanco  # noqa: E402

ANO_BASE = 2025
ANOS = range(ANO_BASE, 2051)
AVISO = "# Gerado por scripts/calibrar_gas_fase5.py. Não edite à mão.\n"
JANELA_UPGN = 3
JANELA_CONSUMO = 3  # anos da média do consumo interno da Bolívia
# Projetos: parcela da capacidade no primeiro ano, no segundo e depois; uso médio; anos no patamar;
# queda anual depois. São hipóteses do modelo.
PARTIDA = (0.25, 0.75, 1.0)
USO = 0.9
PATAMAR = 12
QUEDA = 0.08
BOLIVIA = ("declinio", "mantida")
PROJETOS = {"todos": ("raia", "seap"), "raia": ("raia",), "nenhum": ()}


def _ler(nome: str) -> pd.DataFrame:
    return pd.read_parquet(RAIZ / "dados/base" / nome)


def realizado(inicio: int = 2009) -> pd.DataFrame:
    return balanco(
        _ler("ben/ben_consolidado.parquet"),
        _ler("anp/ep_nacional_mensal.parquet"),
        _ler("anp/gas_importacao_anual.parquet"),
        list(range(inicio, ANO_BASE + 1)),
    )


def excedente_bolivia(b: dict) -> tuple[pd.Series, float]:
    """O que sobra para exportar: produção projetada menos o consumo interno médio recente, sem
    passar da exportação prevista para 2026. Devolve também o consumo."""
    prod, exp = pd.Series(b["producao"]), pd.Series(b["exportacao"])
    consumo = float((prod - exp).loc[ANO_BASE - JANELA_CONSUMO + 1 : ANO_BASE].mean())
    s = {a: float(exp[a]) for a in (ANO_BASE, ANO_BASE + 1)}
    for a in ANOS:
        if a not in s:
            s[a] = min(max(float(prod.get(a, 0.0)) - consumo, 0.0), s[ANO_BASE + 1])
    return pd.Series(s), consumo


def curva_projeto(capacidade: float, inicio: int) -> pd.Series:
    out = {}
    for a in ANOS:
        k = a - inicio
        if k < 0:
            out[a] = 0.0
        else:
            queda = (1 - QUEDA) ** max(k - len(PARTIDA) + 1 - PATAMAR, 0)
            out[a] = capacidade * USO * PARTIDA[min(k, len(PARTIDA) - 1)] * queda
    return pd.Series(out)


def erros(s: pd.Series, regras: dict[str, Callable[[int, int], float]], inicio: int) -> list[str]:
    L = ["| regra | erro médio | viés |", "|---|---:|---:|"]
    for nome, f in regras.items():
        e = [
            float(np.log(f(b, h) / s[b + h]))
            for b in range(inicio, ANO_BASE)
            for h in range(1, min(10, ANO_BASE - b) + 1)
        ]
        L.append(f"| {nome} | {_n(100 * np.mean(np.abs(e)))} | {_n(100 * np.mean(e))} |")
    return L


def _espelho(nome: str, linhas: list[tuple]) -> None:
    pd.DataFrame(linhas, columns=["variavel", "setor", "ano", "valor"]).assign(regiao="BR")[
        ["variavel", "regiao", "setor", "ano", "valor"]
    ].to_parquet(RAIZ / f"dados/espelhos/{nome}.parquet", index=False)


def _yaml(caminho: str, d: dict) -> None:
    (RAIZ / caminho).write_text(
        AVISO + yaml.safe_dump(d, allow_unicode=True, sort_keys=False, width=100), "utf-8"
    )


def main() -> int:
    t = realizado()
    g = t.loc[ANO_BASE]
    ext = yaml.safe_load((RAIZ / "dados/base/oferta_gas_externa.yaml").read_text("utf-8"))
    antiga = yaml.safe_load((RAIZ / "dados/parametros/calibracao_gas.yaml").read_text("utf-8"))
    imp = _ler("anp/gas_importacao_anual.parquet")
    imp = imp.pivot(index="ano", columns="origem", values="valor") / 365
    # o balanço está na energia por m³ do gás produzido; gás seco tem menos
    seco = float(g.importacao / imp.total[ANO_BASE])

    # --- calibração -------------------------------------------------------------------------
    cal = {
        "ano_base": ANO_BASE,
        "unidade": "milhões m³/d, na energia por m³ do gás produzido",
        "producao_liquida": round(float(g.disponivel), 4),
        "fracao_upgn_e_indisponivel": round(float(g.fracao_upgn), 6),
        "absorcao_upgn": round(float(g.upgn), 4),
        "oferta_nacional_mercado": round(float(g.nacional), 4),
        "importacao": round(float(g.importacao), 4),
        "importacao_gasoduto": round(float(g.gasoduto), 4),
        "importacao_gnl": round(float(g.gnl), 4),
        "demanda_mercado": round(float(g.demanda), 4),
        "demanda_termica": round(float(g.termico), 4),
        "conversao_gas_seco": round(seco, 6),
        "custo_relativo": antiga["custo_relativo"],
        "notas": [
            "UPGNs: plantas de gás do BEN sobre o gás disponível da ANP.",
            "Importação: BEN, com a divisão entre gasoduto e GNL do Anuário da ANP.",
            "Custos relativos só ordenam as fontes; não são preços.",
        ],
    }
    _yaml("dados/parametros/calibracao_gas_fase5.yaml", cal)
    precos = yaml.safe_load((RAIZ / "dados/parametros/calibracao_precos.yaml").read_text("utf-8"))
    oferta = {
        "nacional": cal["oferta_nacional_mercado"],
        "gasoduto": cal["importacao_gasoduto"],
        "gnl": cal["importacao_gnl"],
    }
    origem = precos["gas"]["preco_origem_ano_base"]
    precos["gas"]["oferta_ano_base"] = oferta
    precos["gas"]["suprimento_ano_base"] = round(
        custo_da_carteira(precos["gas"], origem, oferta), 6
    )
    _yaml("dados/parametros/calibracao_precos_fase5.yaml", precos)

    # --- premissas --------------------------------------------------------------------------
    upgn = float(t.fracao_upgn.loc[ANO_BASE - JANELA_UPGN + 1 :].mean())
    exc, consumo = excedente_bolivia(ext["bolivia"])
    term = ext["terminais_gnl"]
    regas = sum(v for k, v in term["capacidade"].items() if k not in term["sem_navio"])
    base_seco = float(g.gasoduto / exc[ANO_BASE])
    limites = {
        "declinio": exc * base_seco,
        "mantida": exc.where(exc.index <= ANO_BASE + 1, exc[ANO_BASE + 1]) * base_seco,
    }
    for c in BOLIVIA:
        linhas = []
        for a in ANOS:
            linhas += [
                ("gas_limite_importacao", "gasoduto", a, float(limites[c][a])),
                ("gas_limite_importacao", "gnl", a, regas * seco),
                ("gas_fracao_upgn", "total", a, float(g.fracao_upgn) if a == ANO_BASE else upgn),
            ]
        _espelho(f"gas_bolivia_{c}", linhas)
    curvas = {
        p: curva_projeto(ext["projetos"][p]["capacidade"], ext["projetos"][p]["inicio"]) * seco
        for p in PROJETOS["todos"]
    }
    for c, quais in PROJETOS.items():
        linhas = [
            ("gas_projetos", p, a, float(s[a]) if p in quais else 0.0)
            for p, s in curvas.items()
            for a in ANOS
        ]
        _espelho(f"gas_projetos_{c}", linhas)
    var = {
        "gas_projetos": {
            "descricao": "Gás de projetos novos entregue à malha, já tratado",
            "unidade": "milhões m³/d",
            "regioes": ["BR"],
            "setores": list(curvas),
            "piso": 0.001,
        }
    }
    _yaml("config/variaveis_gas_fase5.yaml", {"variaveis": var})
    rot = {"raia": "Projeto Raia (Campos)", "seap": "Sergipe Águas Profundas"}
    _yaml("config/dimensoes_gas_fase5.yaml", {"setores": rot})

    # --- documento --------------------------------------------------------------------------
    f, gd = t.fracao_upgn, t.gasoduto
    marcos = (2025, 2026, 2028, 2030, 2032, 2035, 2040, 2050)
    cab = f"| | {' | '.join(map(str, marcos))} |", "|---|" + "---:|" * len(marcos)

    def linha(nome: str, s: pd.Series) -> str:
        return f"| {nome} | {' | '.join(_n(float(s[a])) for a in marcos)} |"

    L = [
        "# Oferta de gás da fase 5 (gerado)",
        "",
        "Gerado por `scripts/calibrar_gas_fase5.py`. Milhões de m³ por dia, na energia por m³ do "
        f"gás produzido: 1 m³ de gás seco, importado ou dos projetos, vale {_n(seco, 3)}.",
        "",
        "## 1. Balanço de 2025",
        "",
        "| | com o PDE (até a fase 4) | BEN, ANP e Anuário (fase 5) |",
        "|---|---:|---:|",
        *[
            f"| {n} | {_n(antiga[k])} | {_n(cal[k])} |"
            for n, k in (
                ("gás disponível", "producao_liquida"),
                ("absorvido nas UPGNs", "absorcao_upgn"),
                ("oferta nacional", "oferta_nacional_mercado"),
                ("gasoduto", "importacao_gasoduto"),
                ("GNL", "importacao_gnl"),
                ("demanda do mercado", "demanda_mercado"),
            )
        ],
        "",
        "## 2. UPGNs",
        "",
        "Parte do gás disponível absorvida nas plantas de gás. Origem móvel, partidas de 2013 a "
        "2024, até dez anos; erros em %.",
        "",
        *erros(
            f,
            {
                "último ano": lambda b, h: f[b],
                "média de 3 anos (adotada)": lambda b, h: f.loc[b - 2 : b].mean(),
                "média de 5 anos": lambda b, h: f.loc[b - 4 : b].mean(),
                "média desde 2009": lambda b, h: f.loc[:b].mean(),
            },
            2013,
        ),
        "",
        f"As diferenças são pequenas. A fração fica em {_n(100 * upgn)}% depois de 2025.",
        "",
        "## 3. Gasoduto da Bolívia",
        "",
        "Importação por gasoduto, partidas de 2014 a 2024:",
        "",
        *erros(
            gd,
            {
                "parada": lambda b, h: gd[b],
                "tendência de 5 anos": lambda b, h: gd[b] * (gd[b] / gd[b - 5]) ** (h / 5),
                "tendência de 3 anos": lambda b, h: gd[b] * (gd[b] / gd[b - 3]) ** (h / 3),
            },
            2014,
        ),
        "",
        "Nenhuma regra com a própria série presta: todas erram perto de 40%, para cima. A fase 5 "
        "usa o que sobra na Bolívia: a produção que a YPFB projeta com as reservas provadas "
        "menos o "
        f"consumo interno ({_n(consumo)}, média de {ANO_BASE - JANELA_CONSUMO + 1} a {ANO_BASE}), "
        "sem passar da exportação prevista para 2026. Não há edições antigas da "
        "projeção para testar.",
        "",
        *cab,
        linha("declinio (referência)", limites["declinio"]),
        linha("mantida: novas reservas ou gás argentino", limites["mantida"]),
        "",
        "## 4. GNL",
        "",
        f"Limite: a capacidade dos terminais autorizados que têm navio, {_n(regas, 0)} milhões de "
        "m³ por dia de gás seco. Parte deles não está ligada à malha. O limite não aperta na "
        "média do ano.",
        "",
        "## 5. Projetos novos",
        "",
        "Raia e Sergipe Águas Profundas (SEAP) têm investimento decidido e entram à parte do gás "
        "que acompanha o petróleo. A previsão que as empresas entregaram à ANP acaba em 2029, "
        "antes de Sergipe, e não parece incluir Raia: o gás não reinjetado de Campos cai de "
        "2026 a 2029.",
        "",
        *cab,
        *[linha(rot[p], s) for p, s in curvas.items()],
        "",
        f"Hipóteses: {_n(100 * PARTIDA[0], 0)}% da capacidade no primeiro ano, "
        f"{_n(100 * PARTIDA[1], 0)}% no segundo; uso médio de {_n(100 * USO, 0)}%; {PATAMAR} anos "
        f"no patamar e queda de {_n(100 * QUEDA, 0)}% ao ano depois. O início é o que as empresas "
        "anunciam. Cenários (`cenario_projetos_gas`): `todos`, `raia` (o gás de Sergipe não chega "
        "à malha, por exemplo se for liquefeito) e `nenhum`.",
        "",
        "Pode haver alguma contagem dupla: parte do gás que acompanha o petróleo novo depois de "
        "2029 seria a destes projetos.",
    ]
    txt = "\n".join(L) + "\n"
    (RAIZ / "docs/estimacao/oferta_gas.md").write_text(txt, encoding="utf-8")
    print(txt)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
