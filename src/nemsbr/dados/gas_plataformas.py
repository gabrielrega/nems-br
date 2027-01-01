"""Gás das plataformas dentro do setor energético do BEN (DEM-17).

O BEN soma, no gás do setor energético, o das plataformas e o das refinarias. O gás que as
plataformas usam (consumo próprio da ANP, gás úmido) aparece em duas contas: a das centrais
autoprodutoras, que geram a energia delas, e a do setor energético. O total das duas é igual ao da
ANP de 2015 a 2024, nas matrizes em volume de cada edição. Assim,

    plataformas no setor energético = consumo próprio (ANP) - gás úmido das autoprodutoras

e o gás úmido das autoprodutoras é o total delas menos o seco, que só a matriz em volume separa.

Em 2025, o BEN 2026 tem 1,0 bilhão de m³ a menos que a ANP. O ano base da projeção usa a ANP
(decisão de 31/12/2026): o que falta entra no setor energético e no consumo final, até a EPE rever
o dado. O teste retroativo continua comparado com o BEN como publicado.
"""

from __future__ import annotations

import pandas as pd

UMIDO, SECO = 0.993, 0.880  # tep por mil m³

# Milhões de m³, matriz em volume da edição do ano seguinte. 2010 não separa o gás seco: repete
# 2012 (hipótese; só entra na conferência com ano base 2010).
AUTOPRODUTORAS_SECO = {2010: 747, 2012: 747, 2015: 882, 2016: 830, 2017: 917, 2018: 967, 2019: 903}
AUTOPRODUTORAS_SECO |= {2020: 819, 2021: 771, 2022: 682, 2023: 580, 2024: 599, 2025: 733}
# Gás úmido no BEN, milhões de m³: autoprodutoras e setor energético
UMIDO_BEN = {2015: (1944, 2509), 2016: (1947, 2758), 2017: (1971, 2934), 2018: (2016, 2999)}
UMIDO_BEN |= {2019: (2170, 3001), 2020: (2295, 3041), 2021: (3625, 1598), 2022: (3684, 1619)}
UMIDO_BEN |= {2023: (3916, 1781), 2024: (3643, 2150), 2025: (3494, 1901)}
# No BEN 2026, as duas contas de 2025 somam 1,0 bilhão de m³ a menos que a ANP. Quando a EPE
# completar o dado, basta apagar esta linha e recalibrar.
PUBLICADO = {2025: UMIDO_BEN[2025][1] * UMIDO}


def consumo_proprio(ep: pd.DataFrame) -> pd.Series:
    """Consumo próprio do E&P (ANP), milhões de m³ por ano."""
    x = ep[ep.variavel == "gas_consumo_proprio_mil_m3"]
    return x.groupby("ano").valor.sum() / 1e3


def pela_anp(ben: pd.DataFrame, ep: pd.DataFrame, ano: int) -> float:
    """Mil tep das plataformas no setor energético, pela identidade com a ANP."""
    x = ben[(ben.ano == ano) & (ben.fonte_id == "gas_natural")].set_index("conta_id").valor
    auto = abs(float(x["centrais_eletricas_autoprodutoras"]))
    umido = auto - AUTOPRODUTORAS_SECO[ano] * SECO
    return float(consumo_proprio(ep)[ano]) * UMIDO - umido


def no_setor_energetico(ben: pd.DataFrame, ep: pd.DataFrame, ano: int) -> float:
    """Mil tep das plataformas no setor energético do BEN, como publicado."""
    return PUBLICADO[ano] if ano in PUBLICADO else pela_anp(ben, ep, ano)


def falta_no_ben(ben: pd.DataFrame, ep: pd.DataFrame, ano: int) -> float:
    """Mil tep de gás das plataformas que a ANP tem e o BEN não (zero fora de `PUBLICADO`)."""
    return pela_anp(ben, ep, ano) - no_setor_energetico(ben, ep, ano)


def completar_ben(ben: pd.DataFrame, ep: pd.DataFrame) -> pd.DataFrame:
    """Cópia do BEN com o gás que falta das plataformas somado ao setor energético."""
    ben = ben.copy()
    for ano in PUBLICADO:
        linha = (ben.ano == ano) & (ben.fonte_id == "gas_natural")
        linha &= ben.conta_id == "setor_energetico"
        if linha.sum() != 1:
            raise ValueError(f"gás do setor energético de {ano}: {linha.sum()} linhas no BEN")
        ben.loc[linha, "valor"] += falta_no_ben(ben, ep, ano)
    return ben


def aplicar(cal: dict, ben: pd.DataFrame, ep: pd.DataFrame, elasticidade: float) -> None:
    """Põe a parte das plataformas numa calibração das demandas já com os níveis do ano base."""
    ano = int(cal["ano_base"])
    parte, falta = round(pela_anp(ben, ep, ano), 3), falta_no_ben(ben, ep, ano)
    gas = cal["setores"]["setor_energetico"]["grupos"]["gas_natural"]
    gas["plataformas"] = parte
    gas["base"] = round(gas["base"] + falta, 3)
    final = "gas_consumo_final_ano_base"
    cal["ligacoes"][final] = round(cal["ligacoes"][final] + falta, 3)
    cal["energetico"]["consumo_proprio_ano_base"] = round(
        float(consumo_proprio(ep)[ano]) / 365, 4
    )  # milhões de m³/d
    cal["energetico"]["elasticidade_plataformas"] = elasticidade
    cal["ligacoes"]["gas_plataformas_ano_base"] = parte
