# Preço de carbono: cenários e fatores (gerado)

Gerado por `scripts/calibrar_carbono.py`. US$ de 2025 por tonelada de CO2.

| entrada `cenario_carbono` | de onde vem | 2035 | 2040 | 2050 |
|---|---|---:|---:|---:|
| `zero` | referência: não há preço em vigor | 0 | 0 | 0 |
| `sbce` | estudo da Fazenda e do Banco Mundial para o mercado regulado | 16 | 30 | 60 |
| `aie_nze` | cenário de emissões líquidas zero da AIE, grupo do Brasil | 128 | 164 | 205 |
| um número, como `50` | escolha de quem roda | 50 | 50 | 50 |

O preço é zero até 2029 e segue em linha reta entre os pontos. Um número é alcançado em 2035 (hipótese).

- **AIE:** 125, 160 e 200 em dólar de 2024, para a eletricidade, na [tabela 2.4](https://iea.blob.core.windows.net/assets/9155992e-962c-45f4-97c1-78fd43a94178/GlobalEnergyandClimateModelDocumentation2025.pdf). O Brasil não tem preço nos cenários de políticas da AIE.
- **Fazenda e Banco Mundial:** 30 até 2040 e 60 até 2050, [pela imprensa](https://tribunaonline.com.br/economia/mercado-de-carbono-tem-potencial-e-pode-ampliar-a-renda-de-produtores-rurais-300972). Não li o estudo; o ano do dólar não é informado, e supus 2025.

## Quem paga

| entrada `cobertura_carbono` | grupos |
|---|---|
| `todos` | prédios, indústria, transportes e eletricidade |
| `industria_e_eletricidade` | só esses dois |

A [proposta da Fazenda](https://www.gov.br/fazenda/pt-br/assuntos/noticias/2026/maio/ministerio-da-fazenda-apresenta-proposta-preliminar-de-cobertura-setorial-do-mercado-regulado-de-carbono) de maio de 2026 começa pela indústria pesada, pelo petróleo e pela aviação (2027), segue com a eletricidade e outras indústrias (2029) e chega aos demais transportes em 2031, primeiro só com relato. Não diz se os combustíveis de carros e caminhões pagam.

## Quanto pesa: US$ 100 por tonelada (câmbio de 5,59)

| combustível | t de CO2 | acréscimo |
|---|---:|---:|
| gás natural | 0,0561 por GJ | R$ 31,35 por GJ |
| GLP | 0,0631 por GJ | R$ 35,26 por GJ |
| óleo combustível | 0,0774 por GJ | R$ 43,25 por GJ |
| gasolina A | 0,0022 por litro | R$ 1,25 por litro |
| diesel A | 0,0026 por litro | R$ 1,47 por litro |
| térmica a gás | 0,4630 por MWh | R$ 259 por MWh |
| térmica a carvão | 1,0524 por MWh | R$ 588 por MWh |
| térmica a óleo | 1,1632 por MWh | R$ 650 por MWh |
