"""Custo anual da capacidade elétrica nova por fonte (fase 5), sem as figuras do PDE.

- gás e bateria: a receita fixa dos leilões de reserva de capacidade de 2026, o preço que se paga
  hoje pela potência;
- eólica, solar e PCH: investimento medido no Brasil em 2025 (IRENA);
- bagaço: investimento declarado nos leilões de 2021 e 2022 (ANEEL), corrigido pelo IPCA;
- transmissão: a TUST média de geração (ANEEL).

Só o O&M fixo de eólica, solar, PCH e bagaço segue parâmetro técnico da EPE. Usado por
calibrar_expansao.py e calibrar_renovaveis.py. Gera docs/estimacao/custos_eletricos.md:

    python scripts/custos_fontes.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

ANO_BASE = 2025
TAXA_DESCONTO = 0.08  # real, ao ano (hipótese)
CC_POR_CA = 1.3  # potência dos painéis sobre a dos inversores; o ONS mede a segunda
# IRENA, Renewable Power Generation Costs in 2025 (julho de 2026), Brasil, US$/kW; a solar, por kW
# de painel. PCH: "hidrelétrica de pequeno porte"
IRENA = {"eolica": 1282.0, "solar": 672.0 * CC_POR_CA, "hidro": 2540.0}
OEM = {"eolica": 110.0, "solar": 60.0, "hidro": 60.0, "biomassa": 100.0}  # R$/kW.ano (EPE)
VIDA = {"eolica": 25, "solar": 25, "hidro": 30, "biomassa": 25, "bateria": 15}
TUST = (10.93 * 12, (2026, 6))  # R$/kW.ano, média de geração do ciclo 2026/2027 (ANEEL)
OEM_BATERIA = 0.025  # do investimento, por ano (NREL, 2025)
ANOS_BAGACO = (2021, 2022)
EXPORTADO_CANA = 20.4  # TWh de cana para a rede em 2025 (UNICA)
LEILAO_GAS, LEILAO_BATERIA = "02/2026", ("05/2026", "06/2026")
MES_LEILAO = {"02/2026": (2026, 3), "05/2026": (2026, 11), "06/2026": (2026, 11)}  # IPCA mais novo
PRAZO_NOVO, FIM_EXISTENTE = 15, pd.Timestamp("2028-01-01")  # produtos de 2026 e 2027: existentes

# leilões da ANEEL: garantia física sobre potência, por região
SUL = {"RS", "SC", "PR"}
NORDESTE_NORTE = {"BA", "SE", "AL", "PE", "PB", "RN", "CE", "PI", "MA", "PA", "TO", "AM", "AP"}


def frc(vida: int) -> float:
    return TAXA_DESCONTO / (1 - (1 + TAXA_DESCONTO) ** -vida)


def deflator(raiz: Path = RAIZ) -> pd.Series:
    """Fator que leva reais do mês (ano, mes) a reais de 2025."""
    i = pd.read_parquet(raiz / "dados/base/ibge/ipca_mensal.parquet")
    i = i.set_index(["ano", "mes"]).ipca.sort_index()
    return i.loc[ANO_BASE].mean() / i


def leiloes(raiz: Path = RAIZ) -> pd.DataFrame:
    """Resultados de leilões da ANEEL: ano, tipo, região, R$/kW declarado e fator de capacidade."""
    x = pd.read_csv(raiz / "build/fontes/aneel_leiloes.csv", sep=";", dtype=str, encoding="latin1")

    def num(c: str) -> pd.Series:
        return pd.to_numeric(x[c].str.replace(",", "."), errors="coerce")

    mw = num("MdaPotenciaInstaladaMW")
    return pd.DataFrame(
        {
            "ano": x.AnoLeilao.astype(int),
            "mes": pd.to_datetime(x.DatLeilao, errors="coerce", format="mixed").dt.month,
            "tipo": x.SigTipoGeracao,
            "combustivel": x.DscDetalhamentoFonteEnergia,
            "regiao": x.SigUFPrincipal.map(
                lambda u: "S" if u in SUL else "NE" if u in NORDESTE_NORTE else "SE"
            ),
            "mw": mw,
            "reais_kw": num("VlrInvestimentoPrevisto") / 1e3 / mw,
            "fator": num("MdaGarantiaFisicaSEL") / mw,
        }
    )


def declarado(
    lei: pd.DataFrame, d: pd.Series, tipo: str, anos: tuple[int, int], comb: str | None = None
) -> float:
    """Investimento declarado médio, R$ de 2025 por kW, pesado pela potência."""
    x = lei[(lei.tipo == tipo) & lei.ano.between(*anos) & (lei.reais_kw > 500)]
    if comb:
        x = x[x.combustivel.str.contains(comb, na=False)]
    real = x.reais_kw * [d[a, int(m)] for a, m in zip(x.ano, x.mes.fillna(9), strict=True)]
    return float((real * x.mw).sum() / x.mw.sum())


def qualidade(lei: pd.DataFrame, tipo: str, regiao: str) -> list[float]:
    """Custo da energia de um lugar pior sobre o do lugar médio: o do meio do terço pior e o do
    décimo pior dos projetos que já foram a leilão."""
    f = lei[(lei.tipo == tipo) & (lei.regiao == regiao) & lei.fator.between(0.05, 0.75)].fator
    return [float(f.mean() / f.quantile(q)) for q in (1 / 6, 0.1)]


def receita(r: pd.DataFrame, d: pd.Series) -> dict[str, float]:
    """Receita fixa média, R$ de 2025 por kW firme e ano, de cada tipo de potência."""
    r = r.assign(
        real=[
            v * d[MES_LEILAO.get(k, (2025, 7))]
            for k, v in zip(r.leilao, r.receita_fixa, strict=True)
        ]
    )
    gas = r[(r.leilao == LEILAO_GAS) & (r.fonte == "gas")]
    grupos = {
        "gas": gas[gas.prazo_anos == PRAZO_NOVO],
        "gas_retrofit": gas[(gas.prazo_anos < PRAZO_NOVO) & (gas.inicio < FIM_EXISTENTE)],
        "bateria": r[r.leilao.isin(LEILAO_BATERIA)],
    }
    return {
        k: float((g.real * g.mw_contratado).sum() / g.mw_contratado.sum() / 1e3)
        for k, g in grupos.items()
    }


def custos(raiz: Path, reserva: pd.DataFrame, firme: dict[str, float]) -> dict[str, tuple]:
    """{fonte: (anuidade, parte do investimento)}, R$ de 2025 por kW instalado e ano. `firme`:
    potência contratável por kW instalado de gás e bateria."""
    d = deflator(raiz)
    cambio = yaml.safe_load((raiz / "dados/parametros/calibracao_fase2.yaml").read_text("utf-8"))
    cambio = float(cambio["cambio_ano_base"])
    tust = TUST[0] * d[TUST[1]]
    investimento = {f: x * cambio for f, x in IRENA.items()}
    investimento["biomassa"] = declarado(leiloes(raiz), d, "UTE", ANOS_BAGACO, "Baga")
    out = {}
    for f, x in investimento.items():
        inv = x * frc(VIDA[f])
        out[f] = (inv + OEM[f] + tust, inv)
    for f, x in receita(reserva, d).items():
        anual = x * firme[f]
        parte = 0.0
        if f == "bateria":  # a parte que cai com o preço do equipamento
            k = frc(VIDA[f])
            parte = (anual - tust) * k / (k + OEM_BATERIA)
        out[f] = (anual, parte)
    return {f: (round(float(a), 3), round(float(b), 3)) for f, (a, b) in out.items()}


def main() -> int:
    from calibrar_precos import CUSTO_CAPACIDADE
    from contratadas import ler as ler_usinas

    cal = yaml.safe_load((RAIZ / "dados/parametros/calibracao_expansao.yaml").read_text("utf-8"))
    d, lei = deflator(), leiloes()
    _, r = ler_usinas(RAIZ)
    fontes = cal["fontes"]
    pde = {}
    for f in ("eolica", "solar", "hidro", "biomassa", "gas"):
        capex, om, enc, vida = CUSTO_CAPACIDADE[f]
        pde[f] = capex * frc(vida) + om + enc
    pde["gas_retrofit"] = sum(CUSTO_CAPACIDADE["gas"][1:3])
    pde["bateria"] = 5500 * frc(15) + 140 + 250
    nomes = {
        "eolica": "eólica",
        "solar": "solar",
        "hidro": "PCH",
        "biomassa": "bagaço",
        "gas": "gás novo",
        "gas_retrofit": "gás recontratado",
        "bateria": "bateria",
    }

    def n(x: float, casas: int = 0) -> str:
        return f"{x:,.{casas}f}".replace(",", "_").replace(".", ",").replace("_", ".")

    cambio = yaml.safe_load((RAIZ / "dados/parametros/calibracao_fase2.yaml").read_text("utf-8"))
    cambio = float(cambio["cambio_ano_base"])
    L = [
        "# Custo da capacidade elétrica nova (gerado)",
        "",
        "Gerado por `scripts/custos_fontes.py`. R$ de 2025 por kW instalado e ano.",
        "",
        "| | com o PDE 2035 | agora | maior entrada em um ano, MW |",
        "|---|---:|---:|---:|",
    ]
    for f, nome in nomes.items():
        rit = "—" if f == "gas_retrofit" else n(fontes[f]["ritmo_anual"])
        L.append(f"| {nome} | {n(pde[f])} | {n(fontes[f]['anuidade'])} | {rit} |")
    rec = receita(r, d)
    firme = {f: fontes[f]["credito_ponta"] for f in ("gas", "gas_retrofit", "bateria")}
    L += [
        "",
        "## Potência: o preço dos leilões de 2026",
        "",
        "| | R$ de 2025 por kW firme e ano |",
        "|---|---:|",
        *(f"| {nomes[f]} | {n(rec[f])} |" for f in ("gas", "gas_retrofit", "bateria")),
        "",
        "A anuidade é essa receita vezes a potência firme de cada kW instalado "
        f"({n(firme['gas'], 3)} no gás e {n(firme['bateria'], 3)} na bateria).",
        "",
        "## Investimento medido e declarado",
        "",
        "R$ de 2025 por kW. O declarado é o dos leilões da ANEEL, corrigido pelo IPCA, e só "
        "confere o da IRENA.",
        "",
        "| | IRENA, Brasil, 2025 | declarado, 2021 e 2022 | declarado, 2025 | PDE 2035 |",
        "|---|---:|---:|---:|---:|",
    ]
    for f, tipo in (("eolica", "EOL"), ("solar", "UFV"), ("hidro", "PCH")):
        novo = n(declarado(lei, d, tipo, (2025, 2025))) if tipo == "PCH" else "—"
        antigo = n(declarado(lei, d, tipo, ANOS_BAGACO))
        L.append(
            f"| {nomes[f]} | {n(IRENA[f] * cambio)} | {antigo} | {novo} | "
            f"{n(CUSTO_CAPACIDADE[f][0])} |"
        )
    bag = n(declarado(lei, d, "UTE", ANOS_BAGACO, "Baga"))
    L += [
        f"| bagaço | — | {bag} | — | {n(CUSTO_CAPACIDADE['biomassa'][0])} |",
        "",
        f"A IRENA dá a solar por kW de painel; aqui, vezes {n(CC_POR_CA, 1)}, por kW de inversor.",
        "",
        "## A bateria perde valor quando há muitas",
        "",
        "Potência que cada faixa de baterias de quatro horas tira do pico da carga líquida, por kW "
        "injetado: média dos 12 meses, pior e melhor mês. Dados por hora do ONS, 2023 a 2026; a "
        "disponibilidade contratada já está descontada.",
        "",
        "| baterias sobre a carga da hora crítica | média | pior mês | melhor mês |",
        "|---|---:|---:|---:|",
    ]
    ini = 0.0
    for x in fontes["bateria"]["degraus_credito"]:
        c = x["credito"]
        L.append(
            f"| {n(100 * ini)}% a {n(100 * x['ate'])}% | {n(sum(c) / 12, 2)} | {n(min(c), 2)} | "
            f"{n(max(c), 2)} |"
        )
        ini = x["ate"]
    L += [
        "",
        "## Lugares piores para eólica e solar",
        "",
        "Custo da energia sobre o do lugar médio, pela garantia física dos projetos que já foram a "
        "leilão.",
        "",
        "| | meio do terço pior | décimo pior |",
        "|---|---:|---:|",
    ]
    for f, tipo, s, regiao in (
        ("eólica", "EOL", "NE", "Nordeste e Norte"),
        ("eólica", "EOL", "S", "Sul"),
        ("solar", "UFV", "NE", "Nordeste e Norte"),
        ("solar", "UFV", "SE", "Sudeste e Centro-Oeste"),
    ):
        a, b = qualidade(lei, tipo, s)
        L.append(f"| {f}, {regiao} | {n(100 * (a - 1))}% | {n(100 * (b - 1))}% |")
    (RAIZ / "docs/estimacao/custos_eletricos.md").write_text("\n".join(L) + "\n", "utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
