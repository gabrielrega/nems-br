"""Monta a base de emplacamentos e da frota de veículos leves (Anfavea).

Baixa os Anuários da Indústria Automobilística Brasileira (Anfavea) para build/fontes/anfavea/
e extrai:
  - Anuário 2025, tabela 2.5: emplacamento de automóveis e comerciais leves novos por
    combustível (gasolina, etanol, flex, eletrificado, diesel), 1957–2024;
  - Anuário 2026, tabela 2.2.8: o mesmo de 2016 a 2025 (substitui 2016–2024, revisados);
  - Anuário 2026, tabela 1.11: estimativa da frota circulante de automóveis e comerciais
    leves, 2016–2025 (para validar o estoque do modelo).
Grava dados/base/anfavea/{emplacamentos_leves,frota_estimada}.parquet e registra os arquivos
em dados/base/fontes.yaml.

    python scripts/montar_base_frota.py
"""

from __future__ import annotations

import hashlib
import re
import subprocess
import urllib.request
from datetime import date
from pathlib import Path

import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
FONTES = RAIZ / "build" / "fontes" / "anfavea"
URLS = {
    "anfavea_anuario_2025": "https://anfavea.com.br/site/wp-content/uploads/2025/06/"
    "DIGITAL-ANUARIO-2025ALT.CAP_.4_compressed.pdf",
    "anfavea_anuario_2026": "https://anfavea.com.br/site/wp-content/uploads/2026/07/"
    "BOOK-ANUARIO-ANFAVEA-2026BAIXA.pdf",
}
COMBUSTIVEIS = ["gasolina", "etanol", "flex", "eletrificado", "diesel"]
CATEGORIAS = ["automoveis", "comerciais_leves"]


def _baixar(nome: str) -> tuple[Path, str]:
    destino = FONTES / f"{nome}.pdf"
    destino.parent.mkdir(parents=True, exist_ok=True)
    if not destino.exists():
        with urllib.request.urlopen(URLS[nome], timeout=600) as r:  # noqa: S310 (URL fixa)
            destino.write_bytes(r.read())
    return destino, hashlib.sha256(destino.read_bytes()).hexdigest()


def _texto(pdf: Path, pagina: int | None = None) -> list[str]:
    args = ["pdftotext", "-layout"]
    if pagina:
        args += ["-f", str(pagina), "-l", str(pagina)]
    out = subprocess.run([*args, str(pdf), "-"], capture_output=True, text=True, check=True)
    return out.stdout.splitlines()


def _numeros(linha: str) -> tuple[int, list[int]] | None:
    m = re.match(r"^\s*(19[5-9]\d|20[0-4]\d)\s+(.*)$", linha)
    if not m:
        return None
    toks = m.group(2).split()
    if not all(t == "-" or re.fullmatch(r"\d{1,3}(\.\d{3})*", t) for t in toks):
        return None
    vals = [0 if t == "-" else int(t.replace(".", "")) for t in toks]
    return int(m.group(1)), vals


def _tabela_25(pdf: Path) -> pd.DataFrame:
    """Tabela 2.5 do Anuário 2025: o primeiro bloco (automóveis e comerciais leves)."""
    linhas = _texto(pdf)
    ini = next(
        i for i, s in enumerate(linhas) if s.startswith("2.5 Emplacamento de autoveículos novos")
    )
    fim = next(i for i in range(ini, len(linhas)) if linhas[i].startswith("FONTES"))
    reg = []
    for s in linhas[ini:fim]:
        r = _numeros(s)
        if r and len(r[1]) == 10:
            ano, v = r
            for k, cat in enumerate(CATEGORIAS):
                for j, comb in enumerate(COMBUSTIVEIS):
                    reg.append((ano, cat, comb, v[5 * k + j]))
    d = pd.DataFrame(reg, columns=["ano", "categoria", "combustivel", "unidades"])
    anos = sorted(d.ano.unique())
    if anos[0] != 1957 or anos[-1] != 2024 or len(anos) != 68:
        raise SystemExit(f"tabela 2.5 incompleta: {anos[0]}–{anos[-1]}, {len(anos)} anos")
    return d


def _tabela_228(pdf: Path) -> pd.DataFrame:
    """Tabela 2.2.8 do Anuário 2026 (página 87): automóveis e comerciais leves, 2016–2025."""
    reg = []
    linhas = _texto(pdf, 87)
    fim = next(i for i, s in enumerate(linhas) if s.startswith("CAMINHÕES E ÔNIBUS"))
    for s in linhas[:fim]:
        r = _numeros(s)
        if r and len(r[1]) == 12:
            ano, v = r
            for k, cat in enumerate(CATEGORIAS):
                for j, comb in enumerate(COMBUSTIVEIS):
                    reg.append((ano, cat, comb, v[6 * k + j]))
                if sum(v[6 * k : 6 * k + 5]) != v[6 * k + 5]:
                    raise SystemExit(f"2.2.8: total não fecha em {ano}, {cat}")
    d = pd.DataFrame(reg, columns=["ano", "categoria", "combustivel", "unidades"])
    if sorted(d.ano.unique()) != list(range(2016, 2026)):
        raise SystemExit("tabela 2.2.8 incompleta")
    return d


def _tabela_111(pdf: Path) -> pd.DataFrame:
    """Tabela 1.11 do Anuário 2026 (página 72): frota estimada, 2016–2025."""
    reg = []
    for s in _texto(pdf, 72):
        m = re.match(r"^\s*(20[12]\d)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)", s)
        if m:
            v = [int(x.replace(".", "")) for x in m.groups()[1:]]
            reg += [
                (int(m.group(1)), "automoveis", v[0]),
                (int(m.group(1)), "comerciais_leves", v[1]),
            ]
    d = pd.DataFrame(reg, columns=["ano", "categoria", "frota"])
    if sorted(d.ano.unique()) != list(range(2016, 2026)):
        raise SystemExit("tabela 1.11 incompleta")
    return d


def main() -> int:
    pdf25, sha25 = _baixar("anfavea_anuario_2025")
    pdf26, sha26 = _baixar("anfavea_anuario_2026")
    antigo = _tabela_25(pdf25)
    novo = _tabela_228(pdf26)
    emp = pd.concat([antigo[antigo.ano < 2016], novo], ignore_index=True)
    # revisão de 2016–2024 entre os anuários (só para registro)
    comp = antigo.merge(novo, on=["ano", "categoria", "combustivel"], suffixes=("_25", "_26"))
    rev = (comp.unidades_26 - comp.unidades_25).abs().sum() / comp.unidades_25.sum()

    pasta = RAIZ / "dados/base/anfavea"
    pasta.mkdir(parents=True, exist_ok=True)
    emp.sort_values(["ano", "categoria", "combustivel"]).to_parquet(
        pasta / "emplacamentos_leves.parquet", index=False
    )
    _tabela_111(pdf26).to_parquet(pasta / "frota_estimada.parquet", index=False)

    fontes = RAIZ / "dados/base/fontes.yaml"
    reg = yaml.safe_load(fontes.read_text("utf-8"))
    hoje = date.today().isoformat()
    novos = {
        "anfavea_anuario_2025": {
            "url": URLS["anfavea_anuario_2025"],
            "sha256": sha25,
            "baixado_em": hoje,
            "uso": "tabela 2.5, emplacamento de leves novos por combustível, 1957–2015",
        },
        "anfavea_anuario_2026": {
            "url": URLS["anfavea_anuario_2026"],
            "sha256": sha26,
            "baixado_em": hoje,
            "uso": "tabelas 2.2.8 (emplacamentos 2016–2025) e 1.11 (frota estimada 2016–2025)",
        },
    }
    faltam = {k: v for k, v in novos.items() if reg.get(k, {}).get("sha256") != v["sha256"]}
    if any(k in reg for k in faltam):
        raise SystemExit(f"arquivo da Anfavea mudou: {sorted(faltam)}; revise fontes.yaml")
    if faltam:
        with fontes.open("a", encoding="utf-8") as f:
            f.write("# Entradas da Anfavea acrescentadas por scripts/montar_base_frota.py.\n")
            f.write(yaml.safe_dump(faltam, allow_unicode=True, sort_keys=False))
    print(
        f"emplacamentos {emp.ano.min()}–{emp.ano.max()}; revisão 2016–2024 entre anuários "
        f"{100 * rev:.2f}%"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
