"""Monta a base de produção física da indústria por segmento do BEN (motor do IDM-BR).

Baixa para build/fontes/industria/ a tabela 7.8 do BEN (toneladas), a série de cana da Conab, a
PIM-PF e a PIA do IBGE, confere a tabela 7.8 com o consumo do BEN já na base e grava:
  dados/base/industria/producao_fisica.parquet    toneladas: BEN 7.8 (1970–2025) e açúcar (Conab)
  dados/base/industria/pim_anual.parquet          PIM-PF, média anual por atividade e grupo
  dados/base/industria/producao_segmentos.parquet índice (2022 = 100) dos 11 segmentos, 2002–2025
  dados/base/industria/pesos.yaml                 pesos dos segmentos compostos
  docs/estimacao/producao_segmentos_numeros.md    índices, intensidades e teste de intensidade fixa
e registra os arquivos em dados/base/fontes.yaml.

    python scripts/montar_base_industria.py
"""

from __future__ import annotations

import hashlib
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from nemsbr.dados import producao as pr  # noqa: E402

AVISO = "Gerado por scripts/montar_base_industria.py. Não edite à mão."
FONTES = RAIZ / "build/fontes/industria"
PASTA = RAIZ / "dados/base/industria"
EXTENSAO = {"ben_capitulo_7": "xlsx", "conab_cana": "txt"}
USO = {
    "ben_capitulo_7": "tabela 7.8, produção física e consumo específico, 1970–2025 (10³ t)",
    "conab_cana": "produção de açúcar por safra e UF, desde 2005/06 (mil t)",
    "ibge_pim_atividades": "SIDRA 8888, PIM-PF por atividade, índice mensal (2022 = 100)",
    "ibge_pim_grupos": "SIDRA 8885, PIM-PF por grupo e classe, índice mensal (2022 = 100)",
    "ibge_pim_extrativa_uf": "SIDRA 8888, PIM-PF da indústria extrativa em MG e PA",
    "ibge_pia_energia": "SIDRA 1842, compras de energia e combustíveis por atividade (pesos)",
    "ibge_pia_extrativa_uf": "SIDRA 1849, valor da transformação da extrativa em MG e PA (pesos)",
}
NOMES = {
    "cimento": "Cimento",
    "ferro_gusa_e_aco": "Ferro-gusa e aço",
    "ferro_ligas": "Ferroligas",
    "mineracao_e_pelotizacao": "Mineração e pelotização",
    "nao_ferrosos_e_outros_da_metalurgia": "Não ferrosos",
    "quimica": "Química",
    "alimentos_e_bebidas": "Alimentos e bebidas",
    "textil": "Têxtil",
    "papel_e_celulose": "Papel e celulose",
    "ceramica": "Cerâmica",
    "outros": "Outros",
    "alimentos_exceto_acucar": "Alimentos e bebidas, exceto açúcar",
}
SERIES = {"acucar": "açúcar", "exceto_acucar": "exceto açúcar"}


def _baixar(nome: str) -> tuple[str, Path, str]:
    destino = FONTES / f"{nome}.{EXTENSAO.get(nome, 'json')}"
    if not destino.exists():
        destino.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(pr.URLS[nome], timeout=120) as r:  # noqa: S310 (URL fixa)
            destino.write_bytes(r.read())
    return nome, destino, hashlib.sha256(destino.read_bytes()).hexdigest()


def _registrar(shas: dict[str, str]) -> None:
    """Acrescenta as entradas novas; se um arquivo mudou na origem, atualiza a entrada e avisa."""
    caminho = RAIZ / "dados/base/fontes.yaml"
    texto = caminho.read_text("utf-8")
    reg = yaml.safe_load(texto)
    hoje = date.today().isoformat()
    mudou = {k for k, s in shas.items() if reg.get(k, {}).get("sha256") != s}
    if not mudou:
        return
    entradas = {
        k: {"url": pr.URLS[k], "sha256": shas[k], "baixado_em": hoje, "uso": USO[k]} for k in mudou
    }
    revistas = sorted(mudou & set(reg))
    if revistas:
        print(f"aviso: arquivo revisado na origem: {', '.join(revistas)}")
        reg.update(entradas)
        cab = "".join(x for x in texto.splitlines(keepends=True) if x.startswith("#"))
        corpo = yaml.safe_dump(reg, allow_unicode=True, sort_keys=False)
        caminho.write_text(cab + corpo, "utf-8")
        return
    entradas = {k: entradas[k] for k in pr.URLS if k in entradas}
    with caminho.open("a", encoding="utf-8") as f:
        f.write("# Entradas da indústria acrescentadas por scripts/montar_base_industria.py.\n")
        f.write(yaml.safe_dump(entradas, allow_unicode=True, sort_keys=False))


def _pct(x: float) -> str:
    return f"{100 * x:+.1f}%".replace(".", ",")


def _num(x: float, casas: int = 1) -> str:
    return f"{x:.{casas}f}".replace(".", ",")


def _erros_segmento(cons: pd.DataFrame, idx: pd.DataFrame, base: int) -> pd.DataFrame:
    """Consumo de cada segmento com a intensidade de `base` menos o realizado, 10³ tep."""
    anos = list(range(base + 1, pr.ANO_FIM + 1))
    return cons.loc[base] * idx.loc[anos] / idx.loc[base] - cons.loc[anos]


def _intensidade_fixa(cons: pd.DataFrame, idx: pd.DataFrame, va: pd.DataFrame, base: int):
    """Erro relativo do consumo industrial com o consumo por unidade de `base` mantido, pela
    produção de cada segmento e pelo índice único de valor adicionado que o modelo usava antes."""
    anos = list(range(base + 1, pr.ANO_FIM + 1))
    w = cons.loc[base, "mineracao_e_pelotizacao"] / cons.loc[base].sum()
    v = va.loc[anos] / va.loc[base]
    unico = cons.loc[base].sum() * (w * v["extrativa"] + (1 - w) * v["transformacao"])
    real = cons.loc[anos].sum(axis=1)
    segs = _erros_segmento(cons, idx, base).sum(axis=1) / real
    return {"segmentos": segs, "índice único": unico / real - 1}


def _documento(seg: pd.DataFrame, cons: pd.DataFrame, va: pd.DataFrame, pesos: dict) -> str:
    tot = seg[seg.componente == "total"]
    idx = tot.pivot(index="ano", columns="segmento", values="indice")[pr.SEGMENTOS]
    origem = tot[tot.ano == 2010].set_index("segmento")["origem"]
    inten = cons / idx
    L = [
        "# Produção física por segmento: números",
        "",
        f"{AVISO} Desenho e leitura em `producao_segmentos.md`.",
        "",
        "## Índice de produção (2022 = 100) e consumo de energia",
        "",
        "Intensidade: consumo de energia por unidade de produção. O consumo é o do BEN.",
        "",
        "| segmento | origem | 2002 | 2010 | 2025 | produção 2010–2025 | consumo 2010–2025 "
        "| intensidade 2010–2025 |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for s in pr.SEGMENTOS:
        i = idx[s]
        var = [_pct(x[s].loc[2025] / x[s].loc[2010] - 1) for x in (idx, cons, inten)]
        niveis = [_num(i.loc[a]) for a in (2002, 2010, 2025)]
        L.append(f"| {NOMES[s]} | {origem[s]} | {' | '.join(niveis + var)} |")
    L += [
        "",
        "## Teste de intensidade fixa",
        "",
        "Erro do consumo industrial total se cada segmento mantivesse o consumo por unidade do ano",
        "base e só a produção mudasse, sem elasticidade, preço nem tendência. O índice único é a",
        "média de transformação e extrativa (valor adicionado) que o modelo usava antes.",
        "",
        "| ano base | motor | erro médio absoluto | viés | erro em 2025 |",
        "|---|---|---:|---:|---:|",
    ]
    for base in (2010, 2012):
        for nome, e in _intensidade_fixa(cons, idx, va, base).items():
            mape = _num(100 * e.abs().mean())
            L.append(f"| {base} | {nome} | {mape}% | {_pct(e.mean())} | {_pct(e.loc[2025])} |")
    erros = {b: _erros_segmento(cons, idx, b) for b in (2010, 2012)}
    real = {b: cons.loc[e.index] for b, e in erros.items()}
    bruto = {b: (e.abs().sum(axis=1) / real[b].sum(axis=1)).mean() for b, e in erros.items()}
    L += [
        "",
        "Parte do acerto do total é compensação entre segmentos. Somando os erros em valor",
        f"absoluto, o erro médio é {_num(100 * bruto[2010])}% com base 2010 e "
        f"{_num(100 * bruto[2012])}% com base 2012. Erro médio absoluto por segmento:",
        "",
        "| segmento | base 2010 | base 2012 |",
        "|---|---:|---:|",
    ]
    for s in pr.SEGMENTOS:
        m = [_num(100 * (erros[b][s] / real[b][s]).abs().mean()) for b in (2010, 2012)]
        L.append(f"| {NOMES[s]} | {m[0]}% | {m[1]}% |")
    L += [
        "",
        "## Pesos dos segmentos compostos",
        "",
        "| segmento | série | peso |",
        "|---|---|---:|",
    ]
    for s, w in pesos.items():
        L += [f"| {NOMES[s]} | {SERIES.get(k, k)} | {_num(100 * v)}% |" for k, v in w.items()]
    return "\n".join(L) + "\n"


def main() -> int:
    with ThreadPoolExecutor(4) as ex:
        baixados = list(ex.map(_baixar, pr.URLS))
    arq = {n: p for n, p, _ in baixados}

    ben = pd.read_parquet(RAIZ / "dados/base/ben/ben_consolidado.parquet")
    cons = ben[(ben.fonte_id == "total") & ben.conta_id.isin(pr.SEGMENTOS)]
    cons = cons.pivot(index="ano", columns="conta_id", values="valor")[pr.SEGMENTOS]

    # A tabela 7.8 tem de ser da mesma edição do balanço: o consumo de cada segmento é igual.
    tab = pr.ler_tabela_78(arq["ben_capitulo_7"])
    dif = tab.pivot(index="ano", columns="segmento", values="consumo_mil_tep")
    dif = (dif / cons[dif.columns] - 1).abs().max()
    if dif.max() > 1e-4:
        raise SystemExit(f"tabela 7.8 não confere com o balanço do BEN:\n{dif}")

    acucar = pr.ler_acucar(arq["conab_cana"])
    pim = pd.concat(
        [
            pr.ler_pim(arq["ibge_pim_atividades"], secoes=True),
            pr.ler_pim(arq["ibge_pim_grupos"]),
            pr.ler_pim(arq["ibge_pim_extrativa_uf"], secoes=True),
        ],
        ignore_index=True,
    )
    w_en = pr.ler_pesos_energia(arq["ibge_pia_energia"])
    w_min = pr.ler_pesos_mineracao(arq["ibge_pia_extrativa_uf"])
    ali = ben[(ben.conta_id == "alimentos_e_bebidas") & (ben.ano == pr.ANO_INDICE)]
    ali = ali.set_index("fonte_id")["valor"]
    cana = float(ali["produtos_da_cana"] / ali["total"])
    seg = pr.montar_segmentos(tab, acucar, pim, w_en, w_min, cana)

    def norm(s: pd.Series) -> dict[str, float]:
        return {str(k): round(float(v), 4) for k, v in (s / s.sum()).items()}

    pesos = {
        "alimentos_e_bebidas": norm(pd.Series({"acucar": cana, "exceto_acucar": 1 - cana})),
        "alimentos_exceto_acucar": norm(w_en[pr.ALIMENTOS_SEM_ACUCAR]),
        "mineracao_e_pelotizacao": norm(w_min),
        "outros": norm(w_en[pr.OUTROS]),
    }

    PASTA.mkdir(parents=True, exist_ok=True)
    acu = acucar.rename(columns={"acucar_mil_t": "mil_t"}).assign(produto="acucar", fonte="Conab")
    fis = tab.rename(columns={"segmento": "produto"}).assign(fonte="BEN 7.8")
    fis = pd.concat([fis, acu])[["ano", "produto", "mil_t", "fonte"]].dropna()
    fis.sort_values(["produto", "ano"]).to_parquet(PASTA / "producao_fisica.parquet", index=False)
    pim.to_parquet(PASTA / "pim_anual.parquet", index=False)
    seg.to_parquet(PASTA / "producao_segmentos.parquet", index=False)
    (PASTA / "pesos.yaml").write_text(
        f"# {AVISO}\n" + yaml.safe_dump(pesos, allow_unicode=True, sort_keys=False), "utf-8"
    )
    va = pd.read_parquet(RAIZ / "dados/base/ibge/va_setorial.parquet")
    va = va.pivot(index="ano", columns="setor", values="valor")
    doc = RAIZ / "docs/estimacao/producao_segmentos_numeros.md"
    doc.write_text(_documento(seg, cons, va, pesos), "utf-8")
    _registrar({n: s for n, _, s in baixados})
    print(f"{seg.segmento.nunique()} segmentos, {seg.ano.min()}–{seg.ano.max()}; {doc}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
