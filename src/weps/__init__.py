"""Trilha internacional: reprodução do WEPS (IEO2023) sobre o núcleo comum.

Os dados e o código da EIA não ficam no repositório: scripts/weps_baixar.py baixa o pacote
público do IEO2023 para build/weps e scripts/weps_importar.py monta dali o barramento e os
parâmetros. Aqui ficam só os métodos, com referência às linhas do original.
"""

REGIOES = [
    "USA",
    "CAN",
    "MXC",
    "EUR",
    "JPN",
    "ANZ",
    "SKO",
    "RUS",
    "URA",
    "CHI",
    "IND",
    "OAS",
    "MID",
    "AFR",
    "BRZ",
    "CSA",
]
ULTIMO_ANO_HISTORICO = 2021  # LastHYr do IEO2023 (RunConfig/runconfig.IEO.xlsx)
ULTIMO_ANO = 2050  # LastMYr
