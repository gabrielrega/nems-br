"""Lê o consumo de energia por segmento industrial do PDE 2035, 2025–2035.

O PDE só publica esses números num gráfico (caderno Demanda de Energia e Eficiência Energética,
página 11); as planilhas de dados não os trazem. O gráfico é vetorial, então cada área empilhada
tem os vértices exatos no PDF. A escala vem do total de 2025 da figura 2-3 e a leitura é
conferida com os totais publicados de 2030 e 2035 (erro máximo aceito: 0,2%).

As coordenadas têm passo de 0,12 ponto, ou cerca de 0,1 milhão de tep: pouco para os segmentos
grandes, muito para o têxtil (0,7 milhão de tep).

Precisa do PyMuPDF (`pip install -e .[dev]`) e de build/fontes/pde_relatorio_final.zip.
Grava dados/base/pde2035/industria_segmentos.parquet e registra a fonte em
dados/base/fontes.yaml.

    python scripts/extrair_pde_industria.py
"""

from __future__ import annotations

import hashlib
import io
import sys
import urllib.request
from datetime import date
from pathlib import Path

import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from nemsbr.dados import mercado  # noqa: E402

URL = (
    "https://www.epe.gov.br/sites-pt/publicacoes-dados-abertos/publicacoes/PublicacoesArquivos/"
    "publicacao-894/PDE%202035_Caderno_Demanda%20de%20Energia%20e%20Efici%C3%AAncia%20"
    "Energ%C3%A9tica%20(1).pdf"
)
TITULO = "Evolução do consumo por segmento industrial"
ANOS = list(range(2025, 2036))
ORDEM = [  # de baixo para cima, na ordem da legenda
    "alimentos_e_bebidas",
    "ferro_gusa_e_aco",
    "papel_e_celulose",
    "quimica",
    "nao_ferrosos_e_outros_da_metalurgia",
    "cimento",
    "ceramica",
    "mineracao_e_pelotizacao",
    "ferro_ligas",
    "textil",
    "outros",
]
TOLERANCIA = 0.002


def ler_areas(pdf: Path) -> pd.DataFrame:
    """Altura de cada área do gráfico, em pontos do PDF: linhas = anos, colunas = segmentos."""
    import fitz

    with fitz.open(pdf) as doc:
        pagina = next(p for p in doc if TITULO in p.get_text())
        areas = [
            d
            for d in pagina.get_drawings()
            if d.get("fill") and len(d["items"]) == 2 * len(ANOS) and d["rect"].width > 300
        ]
    if len(areas) != len(ORDEM):
        raise SystemExit(f"esperava {len(ORDEM)} áreas no gráfico, achei {len(areas)}")
    alturas, topo_anterior = {}, None
    for nome, area in zip(ORDEM, areas, strict=True):
        por_x: dict[float, list[float]] = {}
        for item in area["items"]:
            por_x.setdefault(round(item[1].x, 1), []).append(item[1].y)
        if len(por_x) != len(ANOS):
            raise SystemExit(f"{nome}: {len(por_x)} anos no gráfico, esperava {len(ANOS)}")
        base = [max(por_x[x]) for x in sorted(por_x)]
        topo = [min(por_x[x]) for x in sorted(por_x)]
        # a base de cada área é o topo da anterior: confirma a ordem do empilhamento
        if (
            topo_anterior
            and max(abs(a - b) for a, b in zip(base, topo_anterior, strict=True)) > 0.2
        ):
            raise SystemExit(f"{nome}: a área não se apoia na anterior")
        alturas[nome] = [b - t for b, t in zip(base, topo, strict=True)]
        topo_anterior = topo
    return pd.DataFrame(alturas, index=pd.Index(ANOS, name="ano"))


def totais_publicados() -> pd.Series:
    """Consumo industrial da figura 2-3 (10³ tep), 2025, 2030 e 2035."""
    final = mercado.ler_zip(RAIZ / "build/fontes/pde_relatorio_final.zip")
    dem = mercado._arquivo(final, "02_Demanda de Energia")
    bruto = pd.read_excel(io.BytesIO(dem), sheet_name="Figura 2-3", header=None)
    c = bruto.iloc[:, 0].astype(str).str.strip()
    anos = bruto[c == "(mil tep)"].iloc[0, 1:4].astype(int)
    return pd.Series(bruto[c == "Consumo"].iloc[0, 1:4].astype(float).values, index=anos.values)


def registrar(sha: str) -> None:
    caminho = RAIZ / "dados/base/fontes.yaml"
    if (yaml.safe_load(caminho.read_text("utf-8")).get("pde_demanda_eficiencia") or {}).get(
        "sha256"
    ) == sha:
        return
    entrada = {
        "pde_demanda_eficiencia": {
            "url": URL,
            "sha256": sha,
            "baixado_em": date.today().isoformat(),
            "uso": "consumo por segmento industrial, 2025–2035 (gráfico da página 11)",
        }
    }
    with caminho.open("a", encoding="utf-8") as f:
        f.write("# Entrada pde_demanda_eficiencia: scripts/extrair_pde_industria.py.\n")
        f.write(yaml.safe_dump(entrada, allow_unicode=True, sort_keys=False))


def main() -> int:
    pdf = RAIZ / "build/fontes/pde_demanda_eficiencia.pdf"
    if not pdf.exists():
        pdf.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(URL, timeout=120) as r:  # noqa: S310 (URL fixa)
            pdf.write_bytes(r.read())
    alturas = ler_areas(pdf)
    pub = totais_publicados()
    e = alturas * float(pub.loc[2025]) / float(alturas.loc[2025].sum())
    erro = (e.sum(axis=1).loc[pub.index] / pub - 1).abs()
    if erro.max() > TOLERANCIA:
        raise SystemExit(f"a leitura não confere com os totais do PDE:\n{erro}")
    longo = e.round(1).reset_index().melt("ano", var_name="segmento", value_name="mil_tep")
    destino = RAIZ / "dados/base/pde2035/industria_segmentos.parquet"
    longo.to_parquet(destino, index=False)
    registrar(hashlib.sha256(pdf.read_bytes()).hexdigest())
    print(f"{destino.relative_to(RAIZ)}: erro nos totais de 2030 e 2035 até {erro.max():.3%}")
    print(e.loc[[2025, 2030, 2035]].round(0).T.to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
