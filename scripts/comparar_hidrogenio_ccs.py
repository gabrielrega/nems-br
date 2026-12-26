"""Hidrogênio e captura de CO2 em quatro cenários de preço de carbono.

Grava docs/estimacao/hidrogenio_ccs.md. Leva cerca de 2 minutos.

    python scripts/comparar_hidrogenio_ccs.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from comparar_ligacao_brasil import n, rodar  # noqa: E402

from nemsbr.ccats.captura import custo_total  # noqa: E402

CENARIOS = {
    "zero": "Sem preço (referência)",
    "sbce": "SBCE (30 em 2040, 60 em 2050)",
    "100": "US$ 100 desde 2035",
    "aie_nze": "AIE, emissão líquida zero",
}
MOSTRA = [2030, 2035, 2040, 2050]
ROTAS = {"smr": "reforma", "smr_ccs": "reforma com captura", "eletrolise": "eletrólise"}
FONTES = {
    "etanol": "fermentação do etanol",
    "hidrogenio": "hidrogênio existente nas refinarias",
    "siderurgia": "coque da siderurgia",
}


def main() -> int:
    cal = yaml.safe_load((RAIZ / "dados/parametros/hidrogenio_ccs.yaml").read_text("utf-8"))
    t = {c: rodar("fase5", cenario_carbono=c).xs("BR", level="regiao") for c in CENARIOS}
    zero = t["zero"]
    cab = " | ".join(map(str, MOSTRA)) + " |"
    L = [
        "# Hidrogênio e captura de CO2 (gerado)",
        "",
        "Gerado por `scripts/comparar_hidrogenio_ccs.py`. Equações em "
        "`docs/rastreabilidade/hmm_ccats.md`; parâmetros e fontes em "
        "`dados/parametros/hidrogenio_ccs.yaml`. Dólares de 2025.",
        "",
        "## Hidrogênio, sem preço de carbono",
        "",
        f"| mil t | 2026 | {cab}",
        "|---|" + "---:|" * (len(MOSTRA) + 1),
    ]
    anos = [2026, *MOSTRA]
    for s, nome in (("refino", "refinarias"), ("amonia", "amônia"), ("total", "total")):
        x = zero.loc[("hidrogenio_demanda", s)]
        L.append(f"| {nome} | " + " | ".join(n(x[a], 0) for a in anos) + " |")
    L += [
        "",
        f"| custo em unidade nova, US$/kg | 2026 | {cab}",
        "|---|" + "---:|" * (len(MOSTRA) + 1),
    ]
    for r, nome in ROTAS.items():
        x = zero.loc[("hidrogenio_custo", r)]
        L.append(f"| {nome} | " + " | ".join(n(x[a], 1) for a in anos) + " |")
    L += [
        "",
        "- **A eletrólise não entra em nenhum cenário.** Com a tarifa média da indústria, só a "
        "eletricidade custa mais que o hidrogênio da reforma. O modelo não representa eletrólise "
        "ligada direto a uma usina eólica ou solar, nem exportação de hidrogênio.",
        "- **A amônia muda o balanço de gás.** As fábricas da Bahia e de Sergipe voltaram a "
        "operar em 2026, e o consumo delas não estava no ano base: são "
        f"{n(zero.loc[('hidrogenio_gas', 'total'), 2026], 1)} milhão de m³/d. A entrada "
        "`cenario_amonia=planos` soma a de Três Lagoas.",
        "",
        "## Captura",
        "",
        "| fonte | captura, transporte e armazenamento, US$/t |",
        "|---|---:|",
        *(f"| {FONTES[f]} | {n(v, 0)} |" for f, v in custo_total(cal).items()),
        "",
        f"| CO2 capturado, milhões de t | {cab}",
        "|---|" + "---:|" * len(MOSTRA),
    ]
    for c, nome in CENARIOS.items():
        x = t[c].loc[("co2_capturado", "total")]
        L.append(f"| {nome} | " + " | ".join(n(x[a], 1) for a in MOSTRA) + " |")
    L += ["", f"| emissões da energia, milhões de t | {cab}", "|---|" + "---:|" * len(MOSTRA)]
    for c, nome in CENARIOS.items():
        for var, r in (("emissoes", "brutas"), ("emissoes_liquidas", "líquidas")):
            x = t[c].loc[(var, "total")]
            L.append(f"| {nome}, {r} | " + " | ".join(n(x[a], 0) for a in MOSTRA) + " |")
    nze = t["aie_nze"]
    L += [
        "",
        "- **Sem preço de carbono, só há o projeto de Lucas do Rio Verde** (0,42 milhão de t por "
        "ano, a partir de 2027). A obra terminava em setembro de 2026 e faltava a licença da ANP.",
        "- **O preço do mercado regulado não paga nenhuma captura:** a mais barata custa US$ "
        f"{n(custo_total(cal)['etanol'], 0)}, contra 60 em 2050. Um estudo da "
        "[OGCI](https://www.ogci.com/wp-content/uploads/2024/03/CCUS-Brazil-WP-PT-vf.pdf) dá US$ "
        "75 para o etanol no Brasil, com transporte.",
        "- **No cenário da AIE,** o etanol responde por "
        f"{n(nze.loc[('co2_capturado', 'etanol'), 2050], 0)} dos "
        f"{n(nze.loc[('co2_capturado', 'total'), 2050], 0)} milhões de t de 2050. O carbono dele é "
        "biogênico e conta como remoção; supõe-se que receba o mesmo preço. O da siderurgia "
        "está fora do total da energia e só desconta de `total_com_coque`.",
        "",
        "## Limites",
        "",
        "- Os custos de captura são de plantas dos Estados Unidos. O de transporte e armazenamento "
        "é um valor único, sem mapa de reservatórios.",
        "- O ritmo é hipótese: nada além do projeto em obra antes de 2031, e 15 anos para "
        "chegar a 90% da fonte.",
        "- Ficam de fora: cimento (o CO2 do calcário não está nas emissões da energia), usinas a "
        "gás, captura do ar e o CO2 que os campos do pré-sal já reinjetam.",
        "- A eletricidade da compressão está no custo, mas não na carga do sistema.",
        "- A receita da captura não baixa o preço do etanol.",
        "- A eletricidade e o gás do hidrogênio pagam o preço do ano, sem ver o futuro.",
    ]
    (RAIZ / "docs/estimacao/hidrogenio_ccs.md").write_text("\n".join(L) + "\n", "utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
