"""Monta a base dos edifícios: estoques que movem a eletricidade e uso de lenha nas casas.

- Vendas de móveis e eletrodomésticos: PMC/IBGE, tabela 8882, índice de volume (2022 = 100), média
  anual desde 2000.
- Área construída comercial, 2006–2023: Atlas da Eficiência Energética Brasil 2024 (EPE), figura
  24. A EPE só publica o gráfico; como ele é vetorial, os marcadores dão os valores. A leitura é
  conferida pela outra série do mesmo gráfico, o consumo de eletricidade do comércio, que tem de
  reproduzir o BEN (erro máximo aceito: 0,3%). A área é uma estimativa do modelo da EPE
  (MD.Comercial), não uma medição.
- Domicílios que cozinham com lenha ou carvão: PNAD Contínua/IBGE, tabela 6739, % dos domicílios,
  2016–2025 (sem 2020 e 2021). Só confere a lenha do BEN; não move o modelo.

Precisa do PyMuPDF (`pip install -e .[dev]`). Grava dados/base/edificios/ e registra as fontes em
dados/base/fontes.yaml.

    python scripts/montar_base_edificios.py
"""

from __future__ import annotations

import hashlib
import json
import urllib.request
from datetime import date
from pathlib import Path

import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
PASTA = RAIZ / "dados/base/edificios"
FONTES = {
    "ibge_pmc_eletrodomesticos": {
        "url": "https://apisidra.ibge.gov.br/values/t/8882/n1/all/v/7169/p/all/c11046/56734/c85/2759",
        "arquivo": "ibge_pmc_eletrodomesticos.json",
        "uso": "SIDRA 8882, volume de vendas de móveis e eletrodomésticos, mensal (2022 = 100)",
    },
    "ibge_pnad_coccao": {
        "url": "https://apisidra.ibge.gov.br/values/t/6739/n1/all/v/10250/p/all/c828/46299",
        "arquivo": "ibge_pnad_coccao.json",
        "uso": "SIDRA 6739, domicílios que usam lenha ou carvão para cozinhar (%)",
    },
    "epe_atlas_2024": {
        "url": "https://www.epe.gov.br/sites-pt/publicacoes-dados-abertos/publicacoes/"
        "PublicacoesArquivos/publicacao-857/"
        "Atlas%20da%20Efici%C3%AAncia%20Energ%C3%A9tica%20Brasil%202024.pdf",
        "arquivo": "epe_atlas_2024.pdf",
        "uso": "área construída comercial, 2006–2023 (figura 24, lida do gráfico)",
    },
}
ANOS_ATLAS = list(range(2006, 2024))
PAGINA = 41  # índice da página da figura 24
AZUL, VERMELHO = (0.12, 0.31, 0.47), (0.58, 0.22, 0.21)  # área e consumo
EIXO_Y = (451.2, 251.3)  # posição do primeiro e do último rótulo dos dois eixos
EIXO_AREA, EIXO_CONSUMO = (1000, 4000), (30, 120)  # milhões de m²; TWh
TWH_POR_MIL_TEP = 0.01163
TOLERANCIA = 0.003
ANO_FIM = 2025


def baixar(nome: str) -> tuple[Path, str]:
    f = FONTES[nome]
    destino = RAIZ / "build/fontes" / f["arquivo"]
    if not destino.exists():
        destino.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(f["url"], timeout=120) as r:  # noqa: S310 (URL fixa)
            destino.write_bytes(r.read())
    return destino, hashlib.sha256(destino.read_bytes()).hexdigest()


def ler_pmc(caminho: Path) -> pd.DataFrame:
    """Média anual dos anos com os doze meses."""
    dados = json.loads(caminho.read_text("utf-8"))[1:]
    sem_dado = ("-", "..", "...", "X")
    v = pd.DataFrame(
        [(int(r["D3C"][:4]), float(r["V"])) for r in dados if r["V"] not in sem_dado],
        columns=["ano", "indice"],
    )
    g = v.groupby("ano")["indice"]
    m = g.mean()[(g.count() == 12)]
    return m[m.index <= ANO_FIM].round(4).reset_index()


def ler_pnad(caminho: Path) -> pd.DataFrame:
    dados = json.loads(caminho.read_text("utf-8"))[1:]
    v = [(int(r["D3C"]), float(r["V"])) for r in dados if r["V"] not in ("-", "..", "...", "X")]
    return pd.DataFrame(v, columns=["ano", "domicilios_pct"]).sort_values("ano")


def _marcadores(desenhos: list, cor: tuple, eixo: tuple) -> pd.Series:
    r = [
        d["rect"]
        for d in desenhos
        if d["type"] == "fs"
        and d.get("color")
        and all(abs(a - b) < 0.02 for a, b in zip(d["color"], cor, strict=True))
        and 100 < d["rect"].x0 < 530
        and d["rect"].width > 7.5
    ]
    if len(r) != len(ANOS_ATLAS):
        raise SystemExit(f"figura 24: {len(r)} marcadores, esperava {len(ANOS_ATLAS)}")
    y0, y1 = EIXO_Y
    r = sorted(r, key=lambda q: q.x0)
    v = [eixo[0] + (y0 - (q.y0 + q.y1) / 2) / (y0 - y1) * (eixo[1] - eixo[0]) for q in r]
    return pd.Series(v, index=ANOS_ATLAS)


def ler_atlas(pdf: Path) -> tuple[pd.Series, pd.Series]:
    """Área (milhões de m²) e consumo de eletricidade (TWh) do comércio."""
    import fitz

    with fitz.open(pdf) as doc:
        desenhos = doc[PAGINA].get_drawings()
    return _marcadores(desenhos, AZUL, EIXO_AREA), _marcadores(desenhos, VERMELHO, EIXO_CONSUMO)


def registrar(shas: dict[str, str]) -> None:
    caminho = RAIZ / "dados/base/fontes.yaml"
    reg = yaml.safe_load(caminho.read_text("utf-8"))
    novas = {
        k: {
            "url": FONTES[k]["url"],
            "sha256": s,
            "baixado_em": date.today().isoformat(),
            "uso": FONTES[k]["uso"],
        }
        for k, s in shas.items()
        if k not in reg
    }
    for k in set(shas) & set(reg):
        if reg[k]["sha256"] != shas[k]:
            print(f"aviso: {k} mudou na origem; atualize a entrada em fontes.yaml")
    if novas:
        with caminho.open("a", encoding="utf-8") as f:
            f.write("# Entradas dos edifícios: scripts/montar_base_edificios.py.\n")
            f.write(yaml.safe_dump(novas, allow_unicode=True, sort_keys=False))


def main() -> int:
    arq = {k: baixar(k) for k in FONTES}
    vendas = ler_pmc(arq["ibge_pmc_eletrodomesticos"][0])
    area, consumo = ler_atlas(arq["epe_atlas_2024"][0])
    ben = pd.read_parquet(RAIZ / "dados/base/ben/ben_consolidado.parquet")
    ben = ben[(ben.conta_id == "comercial") & (ben.fonte_id == "eletricidade")]
    real = ben.set_index("ano")["valor"].loc[ANOS_ATLAS] * TWH_POR_MIL_TEP
    erro = float((consumo / real - 1).abs().max())
    if erro > TOLERANCIA:
        raise SystemExit(f"a leitura do gráfico não confere com o BEN: erro de {erro:.2%}")
    PASTA.mkdir(parents=True, exist_ok=True)
    vendas.to_parquet(PASTA / "vendas_eletrodomesticos.parquet", index=False)
    lenha = ler_pnad(arq["ibge_pnad_coccao"][0])
    lenha.to_parquet(PASTA / "domicilios_lenha.parquet", index=False)
    a = area.round(0).rename_axis("ano").reset_index(name="milhoes_m2")
    a.to_parquet(PASTA / "area_comercial.parquet", index=False)
    registrar({k: s for k, (_, s) in arq.items()})
    print(f"vendas {vendas.ano.min()}–{vendas.ano.max()}; área {area[2006]:.0f} → {area[2023]:.0f}")
    print(f"milhões de m²; consumo lido confere com o BEN (erro até {erro:.2%})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
