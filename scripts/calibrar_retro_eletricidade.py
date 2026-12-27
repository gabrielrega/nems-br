"""Calibra o despacho e o balanço de gás do teste retroativo (fase 5, etapa 3).

EMM-BR: recalibra num ano base do passado o que scripts/calibrar_eletricidade.py calibra em 2025
(carga, geração, pisos térmicos, MLT, armazenamento, capacidade, intercâmbio e custo variável) e
guarda a afluência e o armazenamento realizados até 2025. O piso das térmicas inflexíveis da Lei
14.182/2021 fica de fora.

NGMM-BR: recalibra o balanço de gás e monta a oferta e os limites realizados.

As demandas ganham as ligações com a carga e com o gás térmico, que a calibração da etapa 1 não usa.

Usa os motores de scripts/calibrar_retro.py (rode antes). Gera:
  dados/parametros/retro/calibracao_{eletricidade,gas}_<ano>.yaml
  dados/parametros/retro/calibracao_demandas_<ano>_ligada.yaml
  dados/parametros/retro/calibracao_precos_<ano>_gas.yaml
  dados/espelhos/retro/eletricidade_<ano>_<renovaveis>.parquet
  dados/espelhos/retro/gas_<ano>.parquet

    python scripts/calibrar_retro_eletricidade.py [--ano-base 2015]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from nemsbr.emm import calibracao as ec  # noqa: E402
from nemsbr.precos.modulos import custo_da_carteira  # noqa: E402
from nemsbr.retro import eletricidade as el  # noqa: E402
from nemsbr.retro import gas as rg  # noqa: E402
from nemsbr.retro import historico as h  # noqa: E402

ANO_FIM = 2025
RENOVAVEIS = ("capacidade", "geracao")
AVISO = "# Gerado por scripts/calibrar_retro_eletricidade.py. Não edite à mão.\n"
# Contrato do gasoduto Bolívia–Brasil: 30,08 milhões m³/d de gás seco, levados à energia por m³ do
# gás produzido (0,880 sobre 0,993 tep por mil m³ no BEN). O que falta sai em GNL.
GASODUTO_BOLIVIA = 30.08 * 0.880 / 0.993


def _base(nome: str) -> pd.DataFrame:
    return pd.read_parquet(RAIZ / "dados/base" / nome)


def _yaml(nome: str, dados: dict) -> None:
    (RAIZ / f"dados/parametros/retro/{nome}.yaml").write_text(
        AVISO + yaml.safe_dump(dados, allow_unicode=True, sort_keys=False, width=100), "utf-8"
    )


def _parametros(nome: str) -> dict:
    return yaml.safe_load((RAIZ / f"dados/parametros/{nome}.yaml").read_text("utf-8"))


def _gravar(nome: str, linhas: list[tuple]) -> None:
    df = pd.DataFrame(linhas, columns=["variavel", "regiao", "setor", "ano", "valor"])
    if df.valor.isna().any():
        raise SystemExit(f"motores com lacunas em {nome}:\n{df[df.valor.isna()]}")
    df.to_parquet(RAIZ / f"dados/espelhos/retro/{nome}.parquet", index=False)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ano-base", type=int, default=2015)
    ab = ap.parse_args().ano_base
    anos = list(range(ab, ANO_FIM + 1))
    m, cap, cvu = el.ler(RAIZ)
    ger = el.anual(m)
    defl = h.deflator(_base("ibge/ipca_mensal.parquet"), ANO_FIM)
    proj = _parametros("calibracao_eletricidade")
    cal = el.calibrar(m, cap, cvu, defl, proj, ab, anos, termicas=ec.ler_termicas(RAIZ))

    _yaml(
        f"calibracao_eletricidade_{ab}",
        {
            **cal,
            "notas": [
                f"Teste retroativo (fase 5, etapa 3): ano base {ab}, dados do ONS.",
                "Sem o piso das térmicas inflexíveis da Lei 14.182/2021, posterior ao ano base.",
                f"Solar: perfil de {el.ANO_PERFIL_SOLAR} numa base de 1 MWmédio.",
            ],
        },
    )

    motores = pd.read_parquet(RAIZ / f"dados/espelhos/retro/motores_{ab}_nenhuma.parquet")
    x = motores.set_index(["variavel", "regiao", "setor", "ano"])["valor"].sort_index()
    combustivel = x["brent", "MUNDO", "total"] * x["cambio", "BR", "total"]
    combustivel = combustivel / combustivel[ab]
    for v in RENOVAVEIS:
        idx = el.indices_capacidade(m, cap, ab, anos, v)
        linhas = [
            ("eletricidade_indice_capacidade", "BR", f, a, float(idx.loc[a, f]))
            for f in idx
            for a in anos
        ]
        linhas += [
            ("eletricidade_indice_carga", "BR", "total", a, float(ger.carga[a] / ger.carga[ab]))
            for a in anos
        ]
        linhas += [
            ("eletricidade_indice_combustivel", "BR", g, a, float(combustivel[a]))
            for g in ("gas", "oleo")
            for a in anos
        ]
        _gravar(f"eletricidade_{ab}_{v}", linhas)

    # --- gás ------------------------------------------------------------------------------
    b = rg.balanco(
        _base("ben/ben_consolidado.parquet"),
        _base("anp/ep_nacional_mensal.parquet"),
        _base("anp/gas_importacao_anual.parquet"),
        anos,
    )
    g0 = b.loc[ab]
    _yaml(
        f"calibracao_gas_{ab}",
        {
            "ano_base": ab,
            "unidade": "milhões m³/d",
            "producao_liquida": round(float(g0.disponivel), 4),
            "fracao_upgn_e_indisponivel": round(float(g0.fracao_upgn), 6),
            "absorcao_upgn": round(float(g0.upgn), 4),
            "oferta_nacional_mercado": round(float(g0.nacional), 4),
            "importacao": round(float(g0.importacao), 4),
            "importacao_gasoduto": round(float(g0.gasoduto), 4),
            "importacao_gnl": round(float(g0.gnl), 4),
            "demanda_mercado": round(float(g0.demanda), 4),
            "demanda_termica": round(float(g0.termico), 4),
            "custo_relativo": _parametros("calibracao_gas")["custo_relativo"],
            "notas": [
                "Fração absorvida nas UPGNs: plantas de gás do BEN sobre o gás disponível da ANP.",
                "Importação: BEN, com a divisão entre gasoduto e GNL do Anuário da ANP.",
            ],
        },
    )
    # No ano base o gasoduto fica no realizado; depois, no contrato. O GNL não tem limite que
    # aperte: a regaseificação passou de 21 (2010) para mais de 100 milhões m³/d.
    gasoduto = pd.Series(GASODUTO_BOLIVIA, index=anos)
    gasoduto[ab] = g0.gasoduto
    linhas = []
    for a in anos:
        linhas += [
            ("producao_gas_liquida", "BR", "total", a, float(b.disponivel[a])),
            ("gas_fracao_upgn", "BR", "total", a, float(g0.fracao_upgn)),
            ("gas_indice_demanda", "BR", "total", a, float(b.demanda[a] / g0.demanda)),
            ("gas_limite_importacao", "BR", "gasoduto", a, float(gasoduto[a])),
            ("gas_limite_importacao", "BR", "gnl", a, 100.0),
        ]
    _gravar(f"gas_{ab}", linhas)

    # --- ligações das demandas e preços da rodada integrada ---------------------------------
    dem = yaml.safe_load(
        (RAIZ / f"dados/parametros/retro/calibracao_demandas_{ab}_nenhuma.yaml").read_text("utf-8")
    )
    dem["ligacoes"].update(
        gas_nao_termico_ano_base=round(float(g0.nao_termico), 4),
        gas_termico_ano_base=round(float(g0.termico), 4),
        gas_demanda_mercado_ano_base=round(float(g0.demanda), 4),
        geracao_gas_ano_base=round(float(ger.gas[ab]), 3),
    )
    dem["notas"] = [n for n in dem["notas"] if not n.startswith("Ligações com a oferta")] + [
        "Ligações com a oferta: gás térmico do BEN (centrais de serviço público) e geração a gás "
        "do ONS no ano base; a carga cresce como o consumo de eletricidade."
    ]
    _yaml(f"calibracao_demandas_{ab}_ligada", dem)
    precos = yaml.safe_load(
        (RAIZ / f"dados/parametros/retro/calibracao_precos_{ab}.yaml").read_text("utf-8")
    )
    g = precos["gas"]
    g["oferta_ano_base"] = {o: round(float(g0[o]), 4) for o in ("nacional", "gasoduto", "gnl")}
    g["suprimento_ano_base"] = round(
        custo_da_carteira(g, g["preco_origem_ano_base"], g["oferta_ano_base"]), 6
    )
    _yaml(f"calibracao_precos_{ab}_gas", precos)

    print(f"eletricidade {ab}: custos {cal['custo_variavel']}")
    print(idx.round(2).to_string())
    print(b.round(2).to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
