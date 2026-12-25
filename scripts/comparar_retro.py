"""Roda o teste retroativo nas duas variantes de tendência e compara com o realizado.

Grava docs/comparacao/retro<ano>.md e, em cada pasta de rodada, comparacao.parquet (modelo e
realizado por série e ano).

    python scripts/calibrar_retro.py      # uma vez, ou depois de mudar a calibração
    python scripts/comparar_retro.py [--ano-base 2010]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
sys.path.insert(0, str(RAIZ / "scripts"))

from calibrar_demandas import _ben_grupos  # noqa: E402

from nemsbr.retro import comparacao as cmp  # noqa: E402
from nemsbr.retro import historico as h  # noqa: E402
from nucleo.rodada import Rodada  # noqa: E402

# variante: (rótulo, entradas da rodada)
VARIANTES = {
    "nenhuma": ("sem tendência", {"tendencia": "nenhuma", "vendas_leves": "realizadas"}),
    "pre_amostra": (
        "tendência pré-amostra",
        {"tendencia": "pre_amostra", "vendas_leves": "realizadas"},
    ),
    "frota_endogena": (
        "sem tendência, vendas pela equação",
        {"tendencia": "nenhuma", "vendas_leves": "equacao"},
    ),
    "diesel_sem_preco": (
        "sem tendência, diesel sem preço",
        {"tendencia": "nenhuma", "vendas_leves": "realizadas", "elasticidade_diesel": 0},
    ),
}


CONFIG = "config/rodadas/retro2010.yaml"


def rodar(ano_base: int, variante: str, config: str = CONFIG) -> tuple[Path, pd.DataFrame, dict]:
    entradas = {"retro_ano_base": ano_base, **VARIANTES[variante][1]}
    rodada = Rodada(config, RAIZ, entradas)
    rodada.anos = list(range(ano_base, 2026))
    pasta = rodada.executar()
    conv = pd.read_parquet(pasta / "convergencia.parquet")
    if not conv.convergiu.all():
        raise SystemExit(f"rodada {pasta.name} não convergiu")
    cal = yaml.safe_load(
        (
            RAIZ
            / f"dados/parametros/retro/calibracao_demandas_{ano_base}_{entradas['tendencia']}.yaml"
        ).read_text("utf-8")
    )
    return pasta, pd.read_parquet(pasta / "estado.parquet"), cal


def _pct(x: float) -> str:
    return f"{x:+.1f}%".replace(".", ",")


def _abs(x: float) -> str:
    return f"{x:.1f}%".replace(".", ",")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ano-base", type=int, default=2010)
    ab = ap.parse_args().ano_base

    ben = pd.read_parquet(RAIZ / "dados/base/ben/ben_consolidado.parquet")
    ben_g = _ben_grupos(ben)
    uf = yaml.safe_load((RAIZ / "config/dimensoes_uf.yaml").read_text("utf-8"))
    uf_regiao = {k: v["ibge"] for k, v in uf["mapeamento_uf"].items()}
    vendas = h.volumes_regionais(
        pd.read_parquet(RAIZ / "dados/base/anp/vendas_uf_mensal.parquet"), uf_regiao
    )

    frota_anfavea = pd.read_parquet(RAIZ / "dados/base/anfavea/frota_estimada.parquet")
    res = {}
    for v in VARIANTES:
        pasta, estado, cal = rodar(ab, v)
        df = cmp.series(estado, ben_g, ben, cal, vendas, frota_anfavea)
        df.to_parquet(pasta / "comparacao.parquet", index=False)
        m = cmp.metricas(df, ab)
        res[v] = {
            "pasta": pasta.name,
            "m": m,
            "portao": cmp.portao(m),
            "erro_base": cmp.erro_ano_base(df, ab),
        }
        r = res[v]
        print(f"{v}: {pasta.name}; portão {r['portao']}; erro no ano base {r['erro_base']:.2e}")

    ult = 2025
    linhas = [
        f"# Teste retroativo desde {ab} (fase 5, etapa 1: demanda condicionada)",
        "",
        "Gerado por `scripts/comparar_retro.py`. Leitura dos resultados em `docs/retro.md`.",
        "",
        f"Demandas setoriais e transporte rodoviário recalibrados no BEN de {ab} e rodados até "
        f"{ult} com os motores realizados (`config/rodadas/retro2010.yaml`). Erros do modelo "
        f"contra o BEN (consumo, 10³ tep) e contra as vendas da ANP (regiões, mil m³), "
        f"{ab + 1}–{ult}. MAPE: erro absoluto médio; viés: erro médio com sinal.",
        "",
        "Rodadas: " + "; ".join(f"{VARIANTES[v][0]} `{r['pasta']}`" for v, r in res.items()) + ".",
        "",
        "## Portão",
        "",
        "Critério do plano: agregados nacionais até 3% de erro médio; setores e regiões até 10%.",
        "",
        "| variante | agregados dentro | setores e regiões dentro | erro no ano base | portão |",
        "|---|---:|---:|---:|---|",
    ]
    for v, r in res.items():
        p = r["portao"]
        linhas.append(
            f"| {VARIANTES[v][0]} | {p['agregados_dentro']} de {p['agregados_total']} | "
            f"{p['detalhe_dentro']} de {p['detalhe_total']} | {r['erro_base']:.0e} | "
            f"{'cumprido' if p['cumprido'] else 'não cumprido'} |"
        )

    def tabela(nivel: str, titulo: str, nota: str = "") -> None:
        linhas.extend(["", f"## {titulo}", ""])
        if nota:
            linhas.extend([nota, ""])
        cab = "| série | " + " | ".join(
            f"MAPE ({VARIANTES[v][0]}) | viés | {ult}" for v in VARIANTES
        )
        linhas.append(cab + " |")
        linhas.append("|---|" + "---:|---:|---:|" * len(VARIANTES))
        base = res["frota_endogena"]["m"] if nivel == "frota" else res["nenhuma"]["m"]
        base = base[base.nivel == nivel]
        for _, row in base.iterrows():
            cel = []
            for v in VARIANTES:
                m = res[v]["m"]
                x = m[(m.nivel == nivel) & (m.serie == row.serie)]
                if x.empty:
                    cel.append("– | – | –")
                    continue
                x = x.iloc[0]
                cel.append(f"{_abs(x.mape)} | {_pct(x.vies)} | {_pct(x.erro_ultimo)}")
            linhas.append(f"| {row.rotulo} | " + " | ".join(cel) + " |")

    tabela("agregado", "Agregados nacionais (consumo coberto pelo modelo)")
    tabela("setor", "Setores")
    tabela(
        "segmento",
        "Indústria por segmento do BEN",
        "O modelo calcula o consumo por grupo de fontes e o reparte pelos segmentos (DEM-10): a "
        "tendência e o efeito de preço são os do grupo de fontes, iguais em todos os segmentos.",
    )
    tabela("rodoviario", "Transporte rodoviário por combustível (BEN)")
    tabela(
        "frota",
        "Frota de leves",
        "Contra a frota estimada pela Anfavea (2016–2025). Com as vendas realizadas, a frota "
        "reproduz a da Anfavea por construção (as curvas de sucateamento foram calibradas nela).",
    )
    tabela("regiao", "Vendas por macrorregião (ANP)")
    tabela("grupo", "Setores por grupo de fontes")
    destino = RAIZ / f"docs/comparacao/retro{ab}.md"
    destino.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print(f"gravado {destino.relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
