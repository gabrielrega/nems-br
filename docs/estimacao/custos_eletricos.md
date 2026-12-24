# Custo da capacidade elétrica nova (gerado)

Gerado por `scripts/custos_fontes.py`. R$ de 2025 por kW instalado e ano.

| | com o PDE 2035 | agora | maior entrada em um ano, MW |
|---|---:|---:|---:|
| eólica | 775 | 906 | 4.926 |
| solar | 518 | 642 | 5.665 |
| PCH | 1.009 | 1.446 | 687 |
| bagaço | 662 | 646 | 1.603 |
| gás novo | 852 | 2.027 | 5.641 |
| gás recontratado | 430 | 1.746 | — |
| bateria | 1.033 | 711 | 3.460 |

## Potência: o preço dos leilões de 2026

| | R$ de 2025 por kW firme e ano |
|---|---:|
| gás novo | 2.490 |
| gás recontratado | 2.145 |
| bateria | 821 |

A anuidade é essa receita vezes a potência firme de cada kW instalado (0,814 no gás e 0,866 na bateria).

## Investimento medido e declarado

R$ de 2025 por kW. O declarado é o dos leilões da ANEEL, corrigido pelo IPCA, e só confere o da IRENA.

| | IRENA, Brasil, 2025 | declarado, 2021 e 2022 | declarado, 2025 | PDE 2035 |
|---|---:|---:|---:|---:|
| eólica | 7.164 | 5.919 | — | 5.500 |
| solar | 4.882 | 4.548 | — | 3.500 |
| PCH | 14.193 | 7.742 | 8.538 | 9.000 |
| bagaço | — | 4.488 | — | 4.500 |

A IRENA dá a solar por kW de painel; aqui, vezes 1,3, por kW de inversor.

## A bateria perde valor quando há muitas

Potência que cada faixa de baterias de quatro horas tira do pico da carga líquida, por kW injetado: média dos 12 meses, pior e melhor mês. Dados por hora do ONS, 2023 a 2026; a disponibilidade contratada já está descontada.

| baterias sobre a carga da hora crítica | média | pior mês | melhor mês |
|---|---:|---:|---:|
| 0% a 5% | 0,86 | 0,81 | 0,87 |
| 5% a 10% | 0,74 | 0,59 | 0,87 |
| 10% a 15% | 0,54 | 0,43 | 0,72 |
| 15% a 20% | 0,44 | 0,38 | 0,53 |
| 20% a 30% | 0,37 | 0,29 | 0,40 |
| 30% a 40% | 0,29 | 0,24 | 0,34 |

## Lugares piores para eólica e solar

Custo da energia sobre o do lugar médio, pela garantia física dos projetos que já foram a leilão.

| | meio do terço pior | décimo pior |
|---|---:|---:|
| eólica, Nordeste e Norte | 16% | 26% |
| eólica, Sul | 8% | 19% |
| solar, Nordeste e Norte | 16% | 21% |
| solar, Sudeste e Centro-Oeste | 23% | 24% |
