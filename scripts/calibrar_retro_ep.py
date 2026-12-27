"""Calibra o E&P do teste retroativo (fase 5, etapa 3) com o PDE da época.

O HSM-BR parte da trajetória do PDE. Com o PDE 2035 o teste seria circular; aqui a referência é a
edição que começa no ano base: PDE 2019 (publicado em 2010), PDE 2021 (de 2012) e PDE 2024 (de
2015). O resto é o da projeção: escala da ANP no ano base, elasticidade, janela da expectativa de
preço, classes que respondem e extrapolação depois do último ano da edição.

O Brent do modelo é o nominal da EIA. O do PDE está em dólares constantes; aqui ele é levado a
dólares de cada ano pelo índice de preços realizado dos EUA, para a razão entre os dois não
misturar inflação.

Gera:
  dados/parametros/retro/calibracao_ep_<ano>.yaml
  dados/espelhos/retro/ep_<ano>.parquet   referência por classe, Brent do PDE e Brent realizado

    python scripts/calibrar_retro_ep.py [--ano-base 2015]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from nemsbr.hsm import calibracao as ce  # noqa: E402

ANO_FIM = 2025
EDICOES = {2010: 2019, 2012: 2021, 2015: 2024}  # ano base: edição do PDE que começa nele
AVISO = "# Gerado por scripts/calibrar_retro_ep.py. Não edite à mão.\n"


def _ler(nome: str) -> pd.DataFrame:
    return pd.read_parquet(RAIZ / "dados/base" / nome)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ano-base", type=int, default=2015, choices=EDICOES)
    ab = ap.parse_args().ano_base
    edicao = EDICOES[ab]
    anos = list(range(ab, ANO_FIM + 1))

    pde = ce.edicao(_ler("pde_edicoes/producao.parquet"), edicao)
    obs = ce.realizado(_ler("anp/ep_nacional_mensal.parquet"), anos)
    escala = {k: float(obs[k][ab] / t.loc[ab].sum()) for k, t in pde.items()}
    ref = {k: ce.estender(t * escala[k], ab, edicao, ANO_FIM) for k, t in pde.items()}

    b = _ler("pde_edicoes/brent.parquet")
    b = b[b.edicao == edicao].set_index("ano")
    cpi = _ler("eua/cpi_anual.parquet").set_index("ano").valor
    brent_pde = b.valor.reindex(anos).ffill() * cpi[anos] / cpi[b.moeda.iloc[0]]
    brent = _ler("eia/brent_historico.parquet").set_index("ano").valor

    projecao = yaml.safe_load((RAIZ / "dados/parametros/calibracao_ep.yaml").read_text("utf-8"))
    janela = projecao["janela_expectativa"]
    cal = {
        "ano_base": ab,
        "edicao_pde": edicao,
        "unidades": projecao["unidades"],
        "producao_petroleo_ano_base": round(float(obs.petroleo[ab]), 3),
        "gas_disponivel_ano_base": round(float(obs.gas[ab]), 4),
        "escala_petroleo_anp_pde": round(escala["petroleo"], 6),
        "escala_gas_anp_pde": round(escala["gas"], 6),
        **{
            k: projecao[k]
            for k in ("elasticidade_oferta", "janela_expectativa", "classes_que_respondem_a_preco")
        },
        "brent_historico": {a: float(brent[a]) for a in range(ab - janela["de"], ab + 1)},
        "notas": [
            f"Teste retroativo (fase 5, etapa 3): referência do PDE {edicao}, na escala da ANP de "
            f"{ab}; depois de {edicao}, a extrapolação da projeção.",
            "Brent nominal (EIA); o do PDE levado a dólares correntes pelo CPI dos EUA.",
        ],
    }
    (RAIZ / f"dados/parametros/retro/calibracao_ep_{ab}.yaml").write_text(
        AVISO + yaml.safe_dump(cal, allow_unicode=True, sort_keys=False, width=100), "utf-8"
    )

    linhas = [
        (var, "BR", c, a, float(ref[k].loc[a, c]))
        for var, k in (("ep_referencia_petroleo", "petroleo"), ("ep_referencia_gas", "gas"))
        for c in ref[k]
        for a in anos
    ]
    for var, s in (("brent_referencia", brent_pde), ("brent", brent)):
        linhas += [(var, "MUNDO", "total", a, float(s[a])) for a in anos]
    df = pd.DataFrame(linhas, columns=["variavel", "regiao", "setor", "ano", "valor"])
    if df.valor.isna().any():
        raise SystemExit(f"motores do E&P com lacunas:\n{df[df.valor.isna()]}")
    df.to_parquet(RAIZ / f"dados/espelhos/retro/ep_{ab}.parquet", index=False)
    print(f"E&P {ab} (PDE {edicao}): escala {escala}")
    print(ref["petroleo"].round(0).to_string(), "\n", ref["gas"].round(1).to_string())
    print(pd.DataFrame({"pde": brent_pde, "realizado": brent[anos]}).round(1).T.to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
