"""Monta a base da produção física dos segmentos industriais do BEN (IDM-BR, DEM-10).

Fontes:
- BEN, Capítulo 7, tabela 7.8 (consumo específico em setores selecionados): produção em mil
  toneladas de cimento, aço bruto, ferroligas, não ferrosos e papel e celulose, desde 1970;
- IBGE, PIM-PF (SIDRA 8888 e 8885), número-índice mensal (2022 = 100), média anual dos anos
  completos desde 2002: extrativa, química, alimentos, têxtil, cerâmica e transformação.

Confere o consumo total dos segmentos da tabela 7.8 com o Anexo IX do BEN.

Gera:
  dados/base/industria/producao_segmentos.parquet   ano, segmento, valor, unidade
  entradas ben_capitulo_7 e ibge_pim_pf_* em dados/base/fontes.yaml

    python scripts/montar_base_industria.py
"""

from __future__ import annotations

import hashlib
import json
import sys
import urllib.request
from datetime import date
from pathlib import Path

import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from nemsbr.demanda.segmentos import BLOCO_BEN, PIM, SEGMENTOS  # noqa: E402

ANO_FIM = 2025  # último ano do BEN
URL_BEN7 = (
    "https://www.epe.gov.br/sites-pt/publicacoes-dados-abertos/publicacoes/"
    "PublicacoesArquivos/publicacao-145/topico-515/"
    "Cap%C3%ADtulo%207%20(Energia%20e%20Socioeconomia)%20-%201970%20a%202025.xlsx"
)


def _baixar(nome: str, url: str) -> tuple[Path, str]:
    destino = RAIZ / "build/fontes" / nome
    if not destino.exists():
        destino.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(url, timeout=180) as r:  # noqa: S310 (URL fixa)
            destino.write_bytes(r.read())
    return destino, hashlib.sha256(destino.read_bytes()).hexdigest()


def ler_tabela_78(caminho: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Produção (mil t) e consumo total (10³ tep) por segmento da tabela 7.8 do BEN."""
    x = pd.read_excel(caminho, sheet_name="7.8", header=None)
    rot = x[0].astype(str).str.strip()
    cab = next(i for i in x.index if str(x.at[i, 1]).startswith("UNIDADE"))
    anos = pd.to_numeric(x.loc[cab], errors="coerce")
    cols = [c for c in x.columns if 1970 <= anos[c] <= ANO_FIM]
    prod, cons = {}, {}
    for seg, bloco in BLOCO_BEN.items():
        i = rot[rot == bloco].index
        if len(i) != 1:
            raise ValueError(f"tabela 7.8: bloco '{bloco}' achado {len(i)} vezes")
        lp, lc = i[0] + 1, i[0] + 2
        if not rot[lp].startswith("PRODUÇÃO") or rot[lc] != "CONSUMO TOTAL":
            raise ValueError(f"tabela 7.8: linhas inesperadas no bloco '{bloco}'")
        if "10³ t" not in str(x.at[lp, 1]):
            raise ValueError(f"tabela 7.8: unidade inesperada em '{bloco}': {x.at[lp, 1]}")
        prod[seg] = pd.to_numeric(x.loc[lp, cols]).to_numpy(dtype=float)
        cons[seg] = pd.to_numeric(x.loc[lc, cols]).to_numpy(dtype=float)
    idx = pd.Index(anos[cols].astype(int), name="ano")
    return pd.DataFrame(prod, index=idx), pd.DataFrame(cons, index=idx)


def ler_pim(caminho: Path) -> pd.DataFrame:
    """Média anual do número-índice por categoria, só dos anos com os 12 meses."""
    r = json.loads(caminho.read_text("utf-8"))[1:]
    d = pd.DataFrame(
        [(int(x["D3C"][:4]), int(x["D4C"]), x["V"]) for x in r], columns=["ano", "cat", "v"]
    )
    d["v"] = pd.to_numeric(d.v, errors="coerce")
    g = d.dropna().groupby(["ano", "cat"]).v.agg(["mean", "count"])
    return g[g["count"] == 12]["mean"].unstack()


def main() -> int:
    ben7, sha7 = _baixar("ben_capitulo_7.xlsx", URL_BEN7)
    prod, cons = ler_tabela_78(ben7)
    ben = pd.read_parquet(RAIZ / "dados/base/ben/ben_consolidado.parquet")
    ben = ben[ben.fonte_id == "total"]
    for seg in BLOCO_BEN:
        obs = ben[ben.conta_id == SEGMENTOS[seg][0]].set_index("ano").valor
        dif = (cons[seg] / obs - 1).abs().loc[2000:].max()
        if not dif < 0.005:
            raise SystemExit(f"{seg}: consumo da tabela 7.8 difere do Anexo IX em {dif:.2%}")

    registros = {
        "ben_capitulo_7": {
            "edicao": "BEN 2026, ano base 2025",
            "url": URL_BEN7,
            "sha256": sha7,
            "baixado_em": date.today().isoformat(),
            "uso": "tabela 7.8, produção física de segmentos industriais (mil t)",
        }
    }
    pim = {}
    for tab, cl in sorted({(t, c) for t, c, _, _ in PIM.values()}):
        cats = sorted(k for t, _, k, _ in PIM.values() if t == tab)
        url = f"https://apisidra.ibge.gov.br/values/t/{tab}/n1/all/v/12606/p/all/c{cl}/" + ",".join(
            map(str, cats)
        )
        arq, sha = _baixar(f"ibge_pim_{tab}.json", url)
        pim[tab] = ler_pim(arq)
        registros[f"ibge_pim_pf_{tab}"] = {
            "tabela": f"SIDRA {tab}, PIM-PF, número-índice (2022 = 100), média anual",
            "url": url,
            "sha256": sha,
            "baixado_em": date.today().isoformat(),
            "unidade": "índice",
        }

    linhas = [
        (int(a), s, float(v), "mil t") for s in BLOCO_BEN for a, v in prod[s].dropna().items()
    ]
    for s, (tab, _, cat, _) in PIM.items():
        serie = pim[tab][cat].dropna()
        linhas += [
            (int(a), s, float(v), "índice (2022 = 100)") for a, v in serie.items() if a <= ANO_FIM
        ]
    df = pd.DataFrame(linhas, columns=["ano", "segmento", "valor", "unidade"])
    faltam = {
        s: sorted(set(range(2002, ANO_FIM + 1)) - set(df[df.segmento == s].ano)) for s in SEGMENTOS
    }
    if any(faltam.values()):
        raise SystemExit(f"produção com lacunas: {faltam}")
    pasta = RAIZ / "dados/base/industria"
    pasta.mkdir(parents=True, exist_ok=True)
    df.sort_values(["segmento", "ano"]).to_parquet(
        pasta / "producao_segmentos.parquet", index=False
    )

    fontes = RAIZ / "dados/base/fontes.yaml"
    reg = yaml.safe_load(fontes.read_text("utf-8"))
    novos = {k: v for k, v in registros.items() if k not in reg}
    mudou = [k for k, v in registros.items() if k in reg and reg[k]["sha256"] != v["sha256"]]
    if mudou:  # a PIM-PF é revista todo mês: atualiza a entrada no lugar
        texto = fontes.read_text("utf-8")
        for k in mudou:
            texto = texto.replace(reg[k]["sha256"], registros[k]["sha256"])
        fontes.write_text(texto, "utf-8")
        print(f"fonte revista desde a última montagem: {mudou}")
    if novos:
        with fontes.open("a", encoding="utf-8") as f:
            f.write("# Entradas acrescentadas por scripts/montar_base_industria.py.\n")
            f.write(yaml.safe_dump(novos, allow_unicode=True, sort_keys=False))
    p = df.pivot_table(index="ano", columns="segmento", values="valor")
    print((p.loc[ANO_FIM] / p.loc[2010]).round(3).to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
