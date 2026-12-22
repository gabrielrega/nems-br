# Setor energético: escolha do motor de cada fonte

Gerado por `scripts/avaliar_energetico.py`. Não edite à mão. Leitura em `docs/retro.md`.

Consumo do setor energético no BEN projetado com a atividade realizada da oferta, a partir de cada ano. Erro médio: média do erro absoluto em log, de 1 a 15 anos à frente. RMSE relativo e p-valor: erro a 5 anos contra o passeio aleatório (consumo constante), Diebold-Mariano com perda absoluta. Partida e chegada do mesmo lado de 2010, quando a série do BEN muda de nível em óleo diesel e eletricidade. Como a escolha usa os mesmos anos do teste retroativo, ela não é independente dele.

## Produtos da cana (bagaço)

| motor | erro médio, partidas 2001–2008 (%) | erro médio, partidas 2010–2024 (%) | RMSE relativo, 5 anos | p-valor (DM) |
|---|---:|---:|---:|---:|
| passeio aleatório | 34,2 | 11,3 | 1,00 | – |
| AR(1) | 34,1 | 14,7 | 1,03 | 0,880 |
| demanda de etanol, ε = 1 (antes) | 11,9 | 14,4 | 0,58 | 0,275 |
| demanda de etanol, ε = 0,5 | 19,7 | 8,3 | 0,63 | 0,066 |
| **etanol de cana, ε = 1 (adotado)** | 3,3 | 2,3 | 0,14 | 0,012 |

Partidas no erro a 5 anos: 15.

## Gás natural

| motor | erro médio, partidas 2001–2008 (%) | erro médio, partidas 2010–2024 (%) | RMSE relativo, 5 anos | p-valor (DM) |
|---|---:|---:|---:|---:|
| passeio aleatório | 33,9 | 17,1 | 1,00 | – |
| AR(1) | 6,0 | 50,0 | 1,25 | 0,772 |
| **refino, ε = 1 (adotado)** | 29,7 | 21,1 | 1,08 | 0,369 |
| refino, ε = 0,5 | 31,8 | 18,8 | 1,03 | 0,599 |
| produção de petróleo, ε = 1 | 18,8 | 32,2 | 1,02 | 0,878 |
| refino, ε = 1, com tendência | 19,2 | 34,5 | 1,11 | 0,979 |

Partidas no erro a 5 anos: 15.

## Derivados de petróleo

| motor | erro médio, partidas 2001–2008 (%) | erro médio, partidas 2010–2024 (%) | RMSE relativo, 5 anos | p-valor (DM) |
|---|---:|---:|---:|---:|
| passeio aleatório | 7,6 | 12,7 | 1,00 | – |
| AR(1) | 3,8 | 16,6 | 1,19 | 0,811 |
| **refino, ε = 1 (adotado)** | 4,2 | 13,3 | 0,94 | 0,770 |
| refino, ε = 0,5 | 5,7 | 12,5 | 0,89 | 0,532 |
| refino, ε = 1, com tendência | 10,7 | 13,3 | 1,18 | 0,618 |

Partidas no erro a 5 anos: 15.

## Óleo diesel

| motor | erro médio, partidas 2001–2008 (%) | erro médio, partidas 2010–2024 (%) | RMSE relativo, 5 anos | p-valor (DM) |
|---|---:|---:|---:|---:|
| passeio aleatório | 35,2 | 31,4 | 1,00 | – |
| AR(1) | 56,6 | 40,5 | 1,47 | 0,043 |
| produção de petróleo, ε = 1 (antes) | 41,7 | 48,9 | 1,35 | 0,012 |
| produção de petróleo, ε = 0,5 | 37,5 | 39,6 | 1,16 | 0,045 |
| **constante, ε = 0 (adotado)** | 35,2 | 31,4 | 1,00 | – |
| produção de petróleo, ε = 1, com tendência | 69,3 | 128,9 | 2,95 | 0,000 |

Partidas no erro a 5 anos: 15.

## Eletricidade

| motor | erro médio, partidas 2001–2008 (%) | erro médio, partidas 2010–2024 (%) | RMSE relativo, 5 anos | p-valor (DM) |
|---|---:|---:|---:|---:|
| passeio aleatório | 23,1 | 13,1 | 1,00 | – |
| AR(1) | 9,2 | 27,1 | 1,07 | 0,663 |
| média pesada pelo consumo de combustível, ε = 1 (antes) | 7,8 | 11,1 | 0,53 | 0,354 |
| **média simples de refino, petróleo e etanol de cana, ε = 1 (adotado)** | 4,4 | 9,8 | 0,47 | 0,199 |
| média simples, ε = 0,5 | 13,2 | 10,0 | 0,68 | 0,103 |
| média simples, ε = 1, com tendência | 6,7 | 34,0 | 1,27 | 0,634 |

Partidas no erro a 5 anos: 15.
