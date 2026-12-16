# Ponto fixo do IEO2023: módulos residencial e comercial (W1)

Gerado por `scripts/weps_ponto_fixo.py`. Compara o consumo que os módulos portados devolvem, com as entradas convergidas do restart do caso de referência do IEO2023, com o consumo gravado no próprio restart, de 2022 a 2050, nas 15 regiões fora os EUA.

## Resultado

- Critério do WEPS (GPA > 3,5 em todas as regiões nos anos de checagem): **atendido**. Menor GPA regional: 3.886; média: 3.998.
- Tolerância do plano (0,5% com piso de 2 trilhões de Btu): 8509 de 8700 células (97.80%).
- EUA (trocados pelo AEO2023 no WEPS, fora da comparação): maior diferença 75.1%.

## Células acima de 0,5%

| combustível e setor | região | células | maior diferença |
|---|---|---:|---:|
| el_cm | AFR | 16 | 6.93% |
| el_rs | AFR | 14 | 5.02% |
| ng_cm | IND | 5 | 0.65% |
| rs_cm | AFR | 8 | 2.99% |
| rs_cm | CHI | 1 | 8.00% |
| rs_cm | CSA | 29 | 6.33% |
| rs_cm | EUR | 29 | 14.11% |
| rs_cm | JPN | 1 | 8.54% |
| rs_cm | MID | 29 | 7.40% |
| rs_cm | OAS | 1 | 4.06% |
| rs_cm | RUS | 29 | 6.87% |
| rs_cm | URA | 29 | 3.21% |

## Por que nem tudo fica em 0,5%

Dentro de uma iteração do WEPS, os módulos de demanda rodam antes dos de oferta (eletricidade, WHAM), que regravam os preços no restart. O restart final traz, então, os preços da última passada da oferta, não os que a demanda viu. Onde esses preços ainda mudavam na última iteração, a demanda recalculada com eles se afasta do restart. O WEPS para quando o GPA passa de 3,5 com tolerância de 2%, não quando cada célula fica em 0,5%. As diferenças acima de 0,5% estão no óleo combustível comercial (rs_cm, cujo preço muda de 2021 para 2022 e fica constante depois), na eletricidade da África (el_rs e el_cm, preço do IEMM resolvido de 3 em 3 anos) e no gás natural comercial da Índia.
