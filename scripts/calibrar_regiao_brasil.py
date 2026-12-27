"""Parâmetros que levam o Brasil do NEMS-BR às definições do WEPS (BAL-W3 a BAL-W8).

Saem do BEN de 2025 e ficam constantes: perdas e comércio de eletricidade, combustíveis da geração
própria fora do SIN, gás de refinaria, gás queimado
nas plataformas e parcela importada do carvão.

    python scripts/calibrar_regiao_brasil.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from nemsbr.demanda import segmentos as sg  # noqa: E402
from nemsbr.hsm import calibracao as ce  # noqa: E402
from nemsbr.lfmm.calibracao import TEP_M3  # noqa: E402

ANO = 2025
KTEP_POR_TWH = 85.985
TEP_POR_MIL_M3_GAS = 0.88  # poder calorífico inferior de 8.800 kcal/m³, o do BEN
ANTES_DO_TELHADO = 2012  # último ano sem geração solar distribuída no BEN


def main() -> int:
    ben = pd.read_parquet(RAIZ / "dados/base/ben/ben_consolidado.parquet")
    t = ben.pivot_table(index=["ano", "conta_id"], columns="fonte_id", values="valor").fillna(0.0)

    def v(conta: str, *fontes: str, ano: int = ANO) -> float:
        return float(abs(sum(t.loc[(ano, conta), f] for f in fontes)))

    auto = "centrais_eletricas_autoprodutoras"
    seg = pd.read_parquet(RAIZ / "dados/base/industria/producao_segmentos.parquet")
    papel = sg.indices_historicos(seg, ANO)["ind_papel"]
    # o BEN junta a lixívia e a solar em "outras fontes primárias": sem o telhado, ela segue o papel
    lixivia = v(auto, "outras_fontes_primarias", ano=ANTES_DO_TELHADO)
    lixivia *= float(papel[ANO] / papel[ANTES_DO_TELHADO])
    insumos = {
        "gas": v(auto, "gas_natural"),
        "outras": v(auto, "produtos_da_cana", "lenha") + lixivia,
        "oleo": v(auto, "oleo_diesel", "oleo_combustivel", "outras_secundarias_de_petroleo"),
        "carvao": v(auto, "carvao_vapor", "gas_de_cidade_e_de_coqueria", "alcatrao"),
    }
    total = sum(insumos.values())

    proc = pd.read_parquet(RAIZ / "dados/base/anp/refino_processamento_mensal.parquet")
    carga = proc[proc.ano == ANO].m3.sum() * 6.289811 / 365 / 1000  # mil b/d
    ref = yaml.safe_load((RAIZ / "dados/parametros/calibracao_refino.yaml").read_text("utf-8"))
    coque = float(ref["consumo_aparente"]["coque"]) * TEP_M3["coque"]
    secundarias = v("industrial_total", "outras_secundarias_de_petroleo")
    secundarias += v("setor_energetico", "outras_secundarias_de_petroleo")
    secundarias += v(auto, "outras_secundarias_de_petroleo")

    # o BEN soma o que as plataformas queimam; a demanda de mercado do NGMM-BR, não
    gas_ben = v("consumo_final", "gas_natural") + v(auto, "gas_natural")
    gas_ben += v("centrais_eletricas_de_servico_publico", "gas_natural")
    gas_ben /= TEP_POR_MIL_M3_GAS * 365  # milhões de m³/d
    dem = yaml.safe_load((RAIZ / "dados/parametros/calibracao_demandas_fase5.yaml").read_text())
    mercado = float(dem["ligacoes"]["gas_demanda_mercado_ano_base"])
    ep = pd.read_parquet(RAIZ / "dados/base/anp/ep_nacional_mensal.parquet")
    proprio = float(ce.destino_realizado(ep, [ANO]).loc[ANO, "consumo_proprio"])

    imp = v("importacao", "carvao_vapor", "carvao_metalurgico", "coque_de_carvao_mineral")
    prod = v("producao", "carvao_vapor")
    cal = {
        "ano_base": ANO,
        "eletricidade": {
            "perdas_por_consumo": round(
                v("perdas_na_distribuicao_e_armazenagem", "eletricidade")
                / v("consumo_final", "eletricidade"),
                5,
            ),
            "importacao_twh": round(v("importacao", "eletricidade") / KTEP_POR_TWH, 3),
            "exportacao_twh": round(v("exportacao", "eletricidade") / KTEP_POR_TWH, 3),
        },
        "geracao_propria": {k: round(x / total, 5) for k, x in insumos.items()},
        "gas_refinaria_ktep_por_kbd": round(float(max(secundarias - coque, 0.0) / carga), 5),
        "gas_do_campo_por_consumo_proprio": round((gas_ben - mercado) / proprio, 5),
        "carvao_parcela_importada": round(imp / (imp + prod), 5),
    }
    (RAIZ / "dados/parametros/calibracao_regiao_brasil.yaml").write_text(
        "# Gerado por scripts/calibrar_regiao_brasil.py. Não edite à mão.\n"
        + yaml.safe_dump(cal, sort_keys=False),
        "utf-8",
    )
    print(yaml.safe_dump(cal, sort_keys=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
