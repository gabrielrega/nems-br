# Preço dos derivados: margem proporcional ou somada ao Brent

Gerado por `scripts/avaliar_preco_derivados.py`. Preço FOB de importação da ANP, 2000 a 2025, em US$ de 2025. Erro absoluto médio, com o Brent observado no ano de chegada.

| Produto | Anos à frente | Casos | Proporcional (IEM-14) | Somada (WHAM) | Média |
|---|---:|---:|---:|---:|---:|
| Gasolina A | 1 | 16 | 6,0% | 5,1% | 5,3% |
| Gasolina A | 3 | 15 | 7,2% | 5,8% | 6,1% |
| Gasolina A | 5 | 13 | 8,1% | 9,2% | 8,2% |
| Gasolina A | 10 | 10 | 9,2% | 13,2% | 10,0% |
| Diesel | 1 | 25 | 7,8% | 8,6% | 8,1% |
| Diesel | 3 | 23 | 8,7% | 10,9% | 9,0% |
| Diesel | 5 | 21 | 10,1% | 11,2% | 9,8% |
| Diesel | 10 | 16 | 8,6% | 11,5% | 8,9% |
| Querosene de aviação | 1 | 25 | 12,2% | 11,2% | 11,5% |
| Querosene de aviação | 3 | 23 | 13,0% | 13,4% | 12,6% |
| Querosene de aviação | 5 | 21 | 14,0% | 13,2% | 12,9% |
| Querosene de aviação | 10 | 16 | 11,6% | 13,5% | 12,4% |
| GLP | 1 | 25 | 11,8% | 17,9% | 13,2% |
| GLP | 3 | 23 | 10,9% | 29,7% | 18,2% |
| GLP | 5 | 21 | 16,3% | 30,7% | 21,0% |
| GLP | 10 | 16 | 23,9% | 32,5% | 20,9% |
| Nafta | 1 | 25 | 6,5% | 6,5% | 6,5% |
| Nafta | 3 | 23 | 7,8% | 8,7% | 8,3% |
| Nafta | 5 | 21 | 7,2% | 7,8% | 7,5% |
| Nafta | 10 | 16 | 6,7% | 6,5% | 6,4% |
| **Todos** | | | 10,4% | 13,5% | 11,0% |

Regressão das variações anuais, ΔP = β · ΔBrent:

| Produto | β | Erro-padrão | P/B médio |
|---|---:|---:|---:|
| Gasolina A | 0,93 | 0,06 | 1,10 |
| Diesel | 1,32 | 0,10 | 1,24 |
| Querosene de aviação | 1,12 | 0,13 | 1,28 |
| GLP | 0,65 | 0,06 | 0,66 |
| Nafta | 0,88 | 0,05 | 0,99 |
