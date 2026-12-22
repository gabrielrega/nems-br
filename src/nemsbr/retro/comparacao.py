"""Comparação de uma rodada do teste retroativo com o realizado (BEN e vendas da ANP).

Cobertura: os setores das demandas (DEM), com os mesmos grupos de fontes da calibração, e o
transporte rodoviário (TDM-BR) por combustível. Ficam de fora o transporte aéreo, ferroviário e
hidroviário de derivados, que o modelo ainda não tem; o "consumo coberto" soma só o que o
modelo calcula, dos dois lados.

Métricas por série, nos anos depois do ano base: erro percentual absoluto médio (MAPE), viés
médio (erro percentual médio, com sinal) e erro no último ano.
"""

from __future__ import annotations

import pandas as pd

from nemsbr.demanda.segmentos import ROTULOS, SEGMENTO_INDICE

SETORES = [
    "residencial",
    "comercial",
    "publico",
    "agropecuario",
    "industrial",
    "nao_energetico",
    "setor_energetico",
    "transportes_complemento",
]
NOME_SETOR = {
    "residencial": "Residencial",
    "comercial": "Comercial",
    "publico": "Público",
    "agropecuario": "Agropecuário",
    "industrial": "Industrial",
    "nao_energetico": "Não energético",
    "setor_energetico": "Setor energético",
    "transportes_complemento": "Transportes: gás natural e eletricidade",
}
RODOVIARIO = {  # combustível do modelo -> (setores de transporte_consumo, fonte do BEN)
    "gasolina": (["gasolina_a"], "GASOLINA"),
    "etanol": (["etanol_anidro", "etanol_hidratado"], "ÁLCOOL ETÍLICO ANIDRO E HIDRATADO"),
    "diesel": (["diesel_a"], "ÓLEO DIESEL"),
    "biodiesel": (["biodiesel"], "BIODIESEL"),
}
FAMILIA = {  # grupo de fontes -> família de energéticos (agregados nacionais)
    "eletricidade": "Eletricidade",
    "gas_natural": "Gás natural",
    "oleo_diesel": "Derivados de petróleo",
    "derivados_petroleo": "Derivados de petróleo",
    "glp": "Derivados de petróleo",
    "nafta": "Derivados de petróleo",
    "nao_energeticos_petroleo": "Derivados de petróleo",
    "rod_gasolina": "Derivados de petróleo",
    "rod_diesel": "Derivados de petróleo",
    "cana": "Biomassa",
    "lenha": "Biomassa",
    "rod_etanol": "Biomassa",
    "rod_biodiesel": "Biomassa",
    "carvao": "Carvão e outros",
    "outros": "Carvão e outros",
}
NOME_RODOVIARIO = {
    "gasolina": "Gasolina A",
    "etanol": "Etanol (anidro e hidratado)",
    "diesel": "Diesel A",
    "biodiesel": "Biodiesel",
}
NOME_REGIAO = {"N": "Norte", "NE": "Nordeste", "CO": "Centro-Oeste", "SE": "Sudeste", "S": "Sul"}
NOME_PRODUTO = {
    "gasolina_c": "gasolina C",
    "etanol_hidratado": "etanol hidratado",
    "diesel_b": "diesel B",
}


def _serie(e: pd.DataFrame, variavel: str, setor: str, regiao: str = "BR") -> pd.Series:
    x = e[(e.variavel == variavel) & (e.setor == setor) & (e.regiao == regiao)]
    return x.set_index("ano")["valor"].astype(float)


def series(
    estado: pd.DataFrame,
    ben_grupos: dict[str, pd.DataFrame],
    ben: pd.DataFrame,
    calibracao: dict,
    vendas_regionais: pd.DataFrame,
    frota_estimada: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Modelo e realizado lado a lado. Colunas: nivel, serie, rotulo, ano, modelo, observado.

    nivel: "agregado" (consumo coberto e famílias de energéticos), "setor", "grupo",
    "segmento" (indústria por segmento do BEN), "rodoviario" (BEN), "regiao" (vendas da ANP por
    macrorregião, mil m³) ou "frota" (frota de leves contra a estimativa da Anfavea, quando
    dada)."""
    anos = sorted(estado.ano.unique())
    linhas = []

    def add(nivel: str, serie: str, rotulo: str, mod: pd.Series, obs: pd.Series) -> None:
        for a in anos:
            linhas.append((nivel, serie, rotulo, a, float(mod.get(a, 0.0)), float(obs.get(a, 0.0))))

    fam_m: dict[str, pd.Series] = {}
    fam_o: dict[str, pd.Series] = {}

    def somar(fam: str, mod: pd.Series, obs: pd.Series) -> None:
        fam_m[fam] = fam_m.get(fam, 0) + mod.reindex(anos).fillna(0)
        fam_o[fam] = fam_o.get(fam, 0) + obs.reindex(anos).fillna(0)

    for s in SETORES:
        grupos = list(calibracao["setores"][s]["grupos"])
        obs_s = ben_grupos[s]
        tot_m, tot_o = 0, 0
        for g in grupos:
            mod = _serie(estado, f"demanda_{s}", g)
            obs = obs_s[g] if g in obs_s else pd.Series(0.0, index=anos)
            add("grupo", f"{s}:{g}", f"{NOME_SETOR[s]}: {g}", mod, obs)
            somar(FAMILIA[g], mod, obs)
            tot_m = tot_m + mod.reindex(anos).fillna(0)
            tot_o = tot_o + obs.reindex(anos).fillna(0)
        add("setor", s, NOME_SETOR[s], tot_m, tot_o)

    seg = ben[ben.conta_id.isin(SEGMENTO_INDICE) & (ben.fonte_id == "total")]
    seg = seg.pivot_table(index="ano", columns="conta_id", values="valor")
    for conta, k in SEGMENTO_INDICE.items():
        mod = _serie(estado, "demanda_industrial_segmento", k)
        rotulo = ROTULOS[k]
        if k == "ind_alimentos":  # o BEN não separa o açúcar
            mod = mod + _serie(estado, "demanda_industrial_segmento", "ind_acucar")
            rotulo = "Indústria: alimentos e bebidas"
        add("segmento", f"industrial:{conta}", rotulo, mod, seg[conta])

    rod = ben[ben.conta == "RODOVIÁRIO"].pivot_table(index="ano", columns="fonte", values="valor")
    rod_m, rod_o = 0, 0
    for k, (setores, fonte) in RODOVIARIO.items():
        mod = sum(_serie(estado, "transporte_consumo", x) for x in setores)
        obs = rod[fonte]
        add("rodoviario", f"rodoviario:{k}", f"Rodoviário: {NOME_RODOVIARIO[k]}", mod, obs)
        somar(FAMILIA[f"rod_{k}"], mod, obs)
        rod_m = rod_m + mod.reindex(anos).fillna(0)
        rod_o = rod_o + obs.reindex(anos).fillna(0)
    add("setor", "rodoviario", "Rodoviário (TDM-BR)", rod_m, rod_o)

    for fam in sorted(fam_m):
        add("agregado", f"familia:{fam}", fam, fam_m[fam], fam_o[fam])
    add("agregado", "total", "Consumo coberto (total)", sum(fam_m.values()), sum(fam_o.values()))

    vr = vendas_regionais.pivot_table(index="ano", columns=["regiao", "produto"], values="volume")
    for r in NOME_REGIAO:
        for p in NOME_PRODUTO:
            mod = _serie(estado, "transporte_volume", p, r)
            add("regiao", f"{r}:{p}", f"{NOME_REGIAO[r]}: {NOME_PRODUTO[p]}", mod, vr[(r, p)])
    if frota_estimada is not None and (estado.variavel == "frota_leve").any():
        obs = frota_estimada.groupby("ano").frota.sum()
        add(
            "frota",
            "frota:total",
            "Frota de leves (Anfavea)",
            _serie(estado, "frota_leve", "total"),
            obs,
        )
    return pd.DataFrame(linhas, columns=["nivel", "serie", "rotulo", "ano", "modelo", "observado"])


def metricas(df: pd.DataFrame, ano_base: int) -> pd.DataFrame:
    """MAPE, viés e erro no último ano, em %, por série (só anos depois do ano base)."""
    d = df[(df.ano > ano_base) & (df.observado > 0)].copy()
    d["erro"] = (d.modelo / d.observado - 1) * 100
    ult = d.ano.max()
    g = d.groupby(["nivel", "serie", "rotulo"], sort=False)
    out = pd.DataFrame(
        {
            "mape": g.erro.apply(lambda x: x.abs().mean()),
            "vies": g.erro.mean(),
            "erro_ultimo": g.apply(
                lambda x: float(x.loc[x.ano == ult, "erro"].iloc[0]), include_groups=False
            ),
            "observado_base": df[df.ano == ano_base].set_index(["nivel", "serie", "rotulo"])[
                "observado"
            ],
        }
    )
    return out.dropna(subset=["mape"]).reset_index()


def erro_ano_base(df: pd.DataFrame, ano_base: int) -> float:
    """Maior erro relativo no ano base (deve ser zero: é onde o modelo foi calibrado)."""
    d = df[(df.ano == ano_base) & (df.observado > 0) & (df.nivel != "regiao")]
    return float(((d.modelo / d.observado) - 1).abs().max())


def portao(m: pd.DataFrame, tol_agregado: float = 3.0, tol_detalhe: float = 10.0) -> dict:
    """Critério do plano: agregados nacionais até 3% de erro médio; setores e regiões até 10%."""
    agreg = m[m.nivel == "agregado"]
    det = m[m.nivel.isin(["setor", "regiao"])]
    return {
        "agregados_dentro": int((agreg.mape <= tol_agregado).sum()),
        "agregados_total": len(agreg),
        "detalhe_dentro": int((det.mape <= tol_detalhe).sum()),
        "detalhe_total": len(det),
        "cumprido": bool((agreg.mape <= tol_agregado).all() and (det.mape <= tol_detalhe).all()),
    }


PRECOS = {
    "gasolina_c": "Gasolina C",
    "etanol_hidratado": "Etanol hidratado",
    "diesel_b": "Diesel B",
    "glp": "GLP (botijão)",
    "gnv": "GNV",
}


def precos(estado: pd.DataFrame, realizado: pd.DataFrame, volumes: dict) -> pd.DataFrame:
    """Preços ao consumidor do modelo e realizados (o espelho dos motores), R$ de 2025. Os
    combustíveis são a média das macrorregiões com os volumes do ano base (`volumes`: região ->
    calibração), dos dois lados, para que a composição não entre no erro. Colunas: serie, rotulo,
    ano, modelo, observado."""

    def media(d: pd.DataFrame, p: str) -> pd.Series:
        if p in ("glp", "gnv"):
            return _serie(d, "preco_energia", p)
        w = {r: v[f"volume_{p}"] for r, v in volumes.items()}
        return sum(_serie(d, "preco_consumidor", p, r) * x for r, x in w.items()) / sum(w.values())

    partes = []
    for p, nome in PRECOS.items():
        x = pd.DataFrame({"modelo": media(estado, p), "observado": media(realizado, p)})
        partes.append(x.rename_axis("ano").reset_index().assign(serie=p, rotulo=nome))
    return pd.concat(partes, ignore_index=True)


def erros_precos(p: pd.DataFrame, ano_base: int) -> pd.DataFrame:
    """Por produto: MAPE, viés e erro no último ano do modelo, e MAPE do passeio aleatório (o preço
    do ano base mantido). Índice: serie."""
    linhas = {}
    for s, g in p.groupby("serie", sort=False):
        g = g.set_index("ano").sort_index()
        d = g.loc[ano_base + 1 :]
        e = d.modelo / d.observado - 1
        rw = g.observado[ano_base] / d.observado - 1
        linhas[s] = {
            "rotulo": g.rotulo.iloc[0],
            "mape": 100 * e.abs().mean(),
            "vies": 100 * e.mean(),
            "erro_ultimo": 100 * e.iloc[-1],
            "mape_rw": 100 * rw.abs().mean(),
            "rw_ultimo": 100 * rw.iloc[-1],
        }
    return pd.DataFrame(linhas).T
