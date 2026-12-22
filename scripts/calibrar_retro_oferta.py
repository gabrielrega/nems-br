"""Calibra a oferta do teste retroativo (fase 5, etapa 3): refino.

Recalibra o LFMM-BR num ano base do passado (rendimentos, petróleo na carga, produção fora das
refinarias, exportação mínima e resíduos da ANP e do BEN naquele ano) e monta o espelho dos motores
realizados do refino até 2025: capacidade por refinaria (ANP), fração de petróleo nacional,
produção de petróleo, índices de demanda dos derivados, vendas de gasolina C e diesel B e preços do
IEM-BR (razão do ano base vezes o Brent). A utilização tem duas variantes:

- `fixa`: a do ano base, limitada a 0,97 nos anos seguintes (o que o modelo faria sem o PDE);
- `realizada`: a observada em cada ano. Separa o erro da utilização do erro dos rendimentos.

As refinarias que entram depois do ano base usam a utilização média do ano base (na `fixa`) e os
rendimentos de um ano posterior (Rnest, 2016; Ssoil, 2025): é dado de projeto, não previsão.

Usa os motores de scripts/calibrar_retro.py (rode antes). Gera:
  dados/parametros/retro/calibracao_refino_<ano>.yaml
  dados/espelhos/retro/refino_<ano>_<utilizacao>.parquet

    python scripts/calibrar_retro_oferta.py [--ano-base 2010]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from nemsbr.lfmm import calibracao as cr  # noqa: E402
from nemsbr.retro import historico as h  # noqa: E402
from nemsbr.retro import oferta as of  # noqa: E402

ANO_FIM = 2025
UTILIZACOES = ("fixa", "realizada")
AVISO = "# Gerado por scripts/calibrar_retro_oferta.py. Não edite à mão.\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ano-base", type=int, default=2010)
    ab = ap.parse_args().ano_base
    anos = list(range(ab, ANO_FIM + 1))

    d = of.ler_dados(RAIZ)
    refinarias, formulam = of.refinarias_modelo(RAIZ), of.formuladoras(RAIZ)
    cap = of.capacidade_efetiva(
        pd.read_parquet(RAIZ / "dados/base/anp/refino_capacidade_anual.parquet"), d, anos
    )
    motores = pd.read_parquet(RAIZ / f"dados/espelhos/retro/motores_{ab}_nenhuma.parquet")
    m = motores.set_index(["variavel", "regiao", "setor", "ano"])["valor"].sort_index()
    anidro, biodiesel = m["mistura_anidro", "BR", "total"], m["mistura_biodiesel", "BR", "total"]
    uf = yaml.safe_load((RAIZ / "config/dimensoes_uf.yaml").read_text("utf-8"))
    vendas = h.volumes_regionais(
        pd.read_parquet(RAIZ / "dados/base/anp/vendas_uf_mensal.parquet"),
        {k: v["ibge"] for k, v in uf["mapeamento_uf"].items()},
    )
    vendas = vendas[vendas.regiao != "BR"].groupby(["ano", "produto"]).volume.sum().unstack()

    cal = of.calibrar(
        d,
        ab,
        cap,
        refinarias,
        formulam,
        float(vendas.gasolina_c[ab] * (1 - anidro[ab])),
        float(vendas.diesel_b[ab] * (1 - biodiesel[ab])),
    )
    cal["notas"] = [
        f"Teste retroativo (fase 5, etapa 3): ano base {ab}; refinarias e formuladoras da "
        "projeção.",
        "Exportação de combustível de bordo somada ao QAV (aeronaves) e ao óleo combustível "
        "(navios), como a ANP publica desde 2019.",
        "O GLP das plantas de gás segue o BEN (gas_upgn do espelho, ano base = 1).",
    ]
    destino = RAIZ / f"dados/parametros/retro/calibracao_refino_{ab}.yaml"
    destino.write_text(
        AVISO + yaml.safe_dump(cal, allow_unicode=True, sort_keys=False, width=100), "utf-8"
    )

    carga = of.carga_realizada(d, refinarias, anos)
    demanda = of.consumo_aparente(d, anos)
    brent = m["brent", "MUNDO", "total"]
    k = of.razoes_iem(d.comercio, brent_historico(), ab)
    upgn = pd.Series({a: cr.outros_produtores(d, a)[1] for a in anos})
    nacional = pd.Series({a: cr.fracao_nacional(d, a, refinarias) for a in anos})

    for variante in UTILIZACOES:
        linhas: list[tuple] = []

        def add(var: str, setor: str, serie: pd.Series, linhas: list = linhas) -> None:
            linhas += [(var, "BR", setor, a, float(serie[a])) for a in anos]

        for r in refinarias:
            add("refino_capacidade", r, cap[r])
            u0 = cal["refinarias"][r]["utilizacao"]
            u = pd.Series(min(u0, cr.UTILIZACAO_MAXIMA), index=anos)
            if variante == "realizada":
                u = (carga[r] / cap[r].where(cap[r] > 0)).fillna(0.0)
            u[ab] = u0
            add("refino_utilizacao_max", r, u)
        add("petroleo_nacional_max", "total", nacional)
        for p in demanda.columns:
            if p not in ("gasolina_a", "oleo_diesel"):
                add("derivados_indice_demanda", p, demanda[p] / demanda.loc[ab, p])
        add("producao_petroleo", "total", m["producao_petroleo", "BR", "total"])
        add("mistura_anidro", "total", anidro)
        add("mistura_biodiesel", "total", biodiesel)
        for p in ("gasolina_c", "diesel_b"):
            add("transporte_volume", p, vendas[p])
        add("gas_upgn", "total", upgn / upgn[ab])
        for fluxo, razao in k.items():
            var = "iem_preco_petroleo" if fluxo.startswith("petroleo_") else "iem_preco_derivado"
            add(var, fluxo, razao * brent)
        df = pd.DataFrame(linhas, columns=["variavel", "regiao", "setor", "ano", "valor"])
        if df.valor.isna().any():
            raise SystemExit(f"motores do refino com lacunas:\n{df[df.valor.isna()]}")
        df.to_parquet(RAIZ / f"dados/espelhos/retro/refino_{ab}_{variante}.parquet", index=False)

    print(
        f"refino {ab}: carga {carga.loc[ab].sum():.0f} mil b/d em "
        f"{(carga.loc[ab] > 0).sum()} refinarias; petróleo nacional {nacional[ab]:.3f}; "
        f"formuladoras {list(cal['formuladoras'])}"
    )
    print("resíduos:", cal["residuo_demanda"], {p: round(v, 3) for p, v in k.items()})
    return 0


def brent_historico() -> pd.Series:
    b = pd.read_parquet(RAIZ / "dados/base/eia/brent_historico.parquet")
    return b.set_index("ano")["valor"]


if __name__ == "__main__":
    raise SystemExit(main())
