"""Monta a base Brasil da fase 0: BEN (EPE), comércio exterior (ANP) e Brent histórico (EIA).

Baixa os arquivos oficiais, converte para o formato do barramento e grava:
  dados/base/ben/        BEN consolidado (tabela com rótulos e versão do barramento)
  dados/base/anp/        comércio exterior anual de petróleo e derivados
  dados/base/eia/        Brent histórico
  dados/base/fontes.yaml URLs, edições, datas e SHA-256 de cada arquivo baixado
  config/dimensoes_base.yaml e config/variaveis_base.yaml (gerados; não editar à mão)

    python scripts/montar_base_brasil.py
"""

from __future__ import annotations

import hashlib
import sys
from datetime import date
from pathlib import Path

import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from nemsbr.dados import anp, ben, eia  # noqa: E402

AVISO = "# Gerado por scripts/montar_base_brasil.py. Não edite à mão.\n"


def _gravar_yaml(caminho: Path, dados: dict) -> None:
    caminho.write_text(
        AVISO + yaml.safe_dump(dados, allow_unicode=True, sort_keys=False), encoding="utf-8"
    )


def main() -> int:
    base = RAIZ / "dados" / "base"
    fontes: dict[str, dict] = {}
    hoje = date.today().isoformat()

    # --- BEN ---------------------------------------------------------------------
    bruto = RAIZ / "build" / "fontes" / "ben_anexo_ix.xlsx"
    sha = ben.baixar(bruto)
    longo = ben.completar(ben.ler_anexo_ix(bruto))
    falhas = ben.checar_identidades(longo)
    if not falhas["excecao_conhecida"].all():
        print(falhas[~falhas["excecao_conhecida"]].to_string())
        raise SystemExit("o BEN baixado tem identidades que não fecham além das já conhecidas")
    (base / "ben").mkdir(parents=True, exist_ok=True)
    longo.to_parquet(base / "ben" / "ben_consolidado.parquet", index=False)
    ben.para_barramento(longo).to_parquet(base / "ben" / "ben_barramento.parquet", index=False)
    fontes["ben"] = {
        "edicao": ben.EDICAO,
        "arquivo": "Anexo IX - Balanços Consolidados (tep)",
        "url": ben.URL_ANEXO_IX,
        "sha256": sha,
        "baixado_em": hoje,
        "unidade": ben.UNIDADE,
        "anos": [int(longo.ano.min()), int(longo.ano.max())],
    }

    # --- ANP ---------------------------------------------------------------------
    mensal = []
    for nome in anp.ARQUIVOS:
        conteudo, sha = anp.baixar(nome)
        mensal.append(anp.ler_csv(conteudo))
        fontes[f"anp_{nome}"] = {
            "url": anp.ARQUIVOS[nome],
            "sha256": sha,
            "baixado_em": hoje,
            "unidade": "m³ e US$ (mensal)",
        }
    a = anp.anual(pd.concat(mensal, ignore_index=True))
    (base / "anp").mkdir(parents=True, exist_ok=True)
    a.to_parquet(base / "anp" / "comercio_exterior_anual.parquet", index=False)
    anp.para_barramento(a).to_parquet(
        base / "anp" / "comercio_exterior_barramento.parquet", index=False
    )

    # --- Brent (EIA) -------------------------------------------------------------
    conteudo, sha = eia.baixar_brent()
    brent = eia.ler_brent(conteudo)
    (base / "eia").mkdir(parents=True, exist_ok=True)
    brent.to_parquet(base / "eia" / "brent_historico.parquet", index=False)
    fontes["eia_brent"] = {
        "serie": "RBRTE, Europe Brent Spot Price FOB, média anual",
        "url": eia.URL_BRENT_ANUAL,
        "sha256": sha,
        "baixado_em": hoje,
        "unidade": "US$/bbl nominais",
    }

    # --- registro gerado ---------------------------------------------------------
    contas = longo.drop_duplicates("conta_id").sort_values("ordem_conta")
    fluxos_anp = sorted((a["produto_id"] + "_" + a["operacao"]).unique())
    rotulo_anp = {
        f"{p}_{o}": f"ANP: {n.title()} ({o})"
        for p, n, o in a[["produto_id", "produto", "operacao"]]
        .drop_duplicates()
        .itertuples(index=False, name=None)
    }
    setores = {c: f"BEN: {n}" for c, n in zip(contas["conta_id"], contas["conta"], strict=True)}
    setores.update({s: rotulo_anp[s] for s in fluxos_anp})
    _gravar_yaml(RAIZ / "config" / "dimensoes_base.yaml", {"setores": setores})

    variaveis = {}
    for fid, nome in longo.drop_duplicates("fonte_id")[["fonte_id", "fonte"]].itertuples(
        index=False, name=None
    ):
        variaveis[f"ben_{fid}"] = {
            "descricao": f"BEN: {nome.capitalize()}, por conta do balanço",
            "unidade": ben.UNIDADE,
            "regioes": ["BR"],
            "setores": list(contas["conta_id"]),
            "piso": 0.01,
        }
    variaveis["anp_comercio_volume"] = {
        "descricao": "ANP: volume importado ou exportado",
        "unidade": "mil bbl/d",
        "regioes": ["BR"],
        "setores": fluxos_anp,
        "piso": 0.001,
    }
    variaveis["anp_comercio_preco"] = {
        "descricao": "ANP: preço implícito (valor / volume)",
        "unidade": "US$/bbl",
        "regioes": ["BR"],
        "setores": fluxos_anp,
        "piso": 0.01,
    }
    variaveis["brent_historico"] = {
        "descricao": "Brent spot FOB, média anual (EIA)",
        "unidade": "US$/bbl nominais",
        "regioes": ["MUNDO"],
        "setores": ["total"],
        "piso": 0.01,
    }
    _gravar_yaml(RAIZ / "config" / "variaveis_base.yaml", {"variaveis": variaveis})

    for nome, arq in [("ben_consolidado", base / "ben" / "ben_consolidado.parquet")]:
        fontes[nome + "_parquet_sha256"] = hashlib.sha256(arq.read_bytes()).hexdigest()
    _gravar_yaml(base / "fontes.yaml", fontes)
    print(f"base gravada em {base}")
    print(
        f"  BEN: {longo.ano.min()}-{longo.ano.max()}, {longo.fonte_id.nunique()} fontes, "
        f"{longo.conta_id.nunique()} contas"
    )
    print(f"  ANP: {a.ano.min()}-{a.ano.max()}, {a.produto.nunique()} produtos")
    print(f"  Brent: {brent.ano.min()}-{brent.ano.max()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
