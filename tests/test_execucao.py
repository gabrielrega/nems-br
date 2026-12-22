"""Rodada em processo separado: o caminho da interface é o mesmo do terminal."""

import os
import time

import pandas as pd
import pytest
import yaml

from nucleo import execucao
from nucleo.cli import main

MVP = "config/rodadas/mvp_fase1.yaml"
LONGA = "config/rodadas/fase2.yaml"


def _esperar(pasta, ate=lambda d: d["situacao"] not in execucao.ATIVAS, limite=60):
    fim = time.monotonic() + limite
    while time.monotonic() < fim:
        dados = execucao.acompanhar(pasta)
        if ate(dados):
            return dados
        time.sleep(0.05)
    raise AssertionError(f"não terminou: {dados}\n{execucao.ler_log(pasta)}")


def test_disparada_e_igual_a_do_terminal(raiz_tmp):
    pasta = execucao.disparar(MVP, raiz_tmp, {"cenario_brent": "referencia"})
    dados = _esperar(pasta)
    assert dados["situacao"] == "concluida", execucao.ler_log(pasta)
    assert [a for a, _, _ in dados["feitos"]] == dados["anos"]
    assert "rodada gravada em" in execucao.ler_log(pasta, 1000)

    args = ["--raiz", str(raiz_tmp), "rodar", MVP, "--entrada", "cenario_brent=referencia"]
    assert main([*args, "--id", "terminal"]) == 0
    outra = raiz_tmp / "rodadas" / "terminal"
    assert execucao.andamento(outra)["situacao"] == "concluida"
    for nome in ("estado", "historico", "convergencia", "trilha/gravacoes", "trilha/leituras"):
        a, b = (pd.read_parquet(p / f"{nome}.parquet") for p in (pasta, outra))
        pd.testing.assert_frame_equal(a, b)
    ma, mb = (yaml.safe_load((p / "manifesto.yaml").read_text("utf-8")) for p in (pasta, outra))
    assert ma.pop("id") == pasta.name and mb.pop("id") == "terminal"
    ma.pop("criada_em"), mb.pop("criada_em")
    assert ma == mb


def test_erro_na_configuracao_ou_na_rodada_fica_registrado(raiz_tmp):
    pasta = execucao.disparar(MVP, raiz_tmp, {"cenario_brent": "nao_existe"})
    dados = _esperar(pasta)
    assert dados["situacao"] == "falhou" and "nao_existe" in dados["erro"]
    assert "Traceback" in execucao.ler_log(pasta, 1000)
    assert not (pasta / "manifesto.yaml").exists()

    pasta = execucao.disparar("config/rodadas/nao_ha.yaml", raiz_tmp)
    assert _esperar(pasta)["situacao"] == "falhou"
    assert execucao.em_curso(raiz_tmp) is None


def test_uma_por_vez_e_cancelar(raiz_tmp):
    pasta = execucao.disparar(LONGA, raiz_tmp)
    assert execucao.em_curso(raiz_tmp) == pasta
    with pytest.raises(execucao.RodadaEmCurso):
        execucao.disparar(MVP, raiz_tmp)
    _esperar(pasta, lambda d: d["situacao"] == "rodando")
    assert execucao.cancelar(pasta)["situacao"] == "cancelada"
    assert execucao.acompanhar(pasta)["situacao"] == "cancelada"
    assert not (pasta / "manifesto.yaml").exists()
    assert execucao.em_curso(raiz_tmp) is None


def test_processo_que_morreu_vira_falha(tmp_path):
    pasta = tmp_path / "rodadas" / "x"
    pasta.mkdir(parents=True)
    # o pid existe, mas é de outro processo (criado em outra hora)
    execucao._gravar(pasta, {"situacao": "rodando", "pid": os.getpid(), "pid_criado": 1.0})
    assert execucao.em_curso(tmp_path) is None
    assert execucao.andamento(pasta)["situacao"] == "falhou"


def test_cancelar_rodada_pronta_nao_muda_nada(tmp_path):
    execucao._gravar(tmp_path, {"situacao": "concluida"})
    assert execucao.cancelar(tmp_path)["situacao"] == "concluida"


def test_id_nao_sai_da_pasta_de_rodadas(raiz_tmp):
    with pytest.raises(SystemExit):
        main(["--raiz", str(raiz_tmp), "rodar", MVP, "--id", "../fora"])
