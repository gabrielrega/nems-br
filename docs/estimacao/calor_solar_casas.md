# Eletricidade das casas: calor e solar (gerado)

Gerado por `scripts/calibrar_casas.py`. Temperatura diária de 36 cidades (ERA5, pelo Open-Meteo), consumo por estado e mês
(EPE), capacidade distribuída (ANEEL) e BEN.

## Teste com o que se sabia na partida

De cada ano entre 2010 e 2024, projeta até 2025 com coeficientes estimados só com o passado e com os motores realizados, inclusive o
clima (salvo na última linha) e os telhados solares. Erros em %.

| versão | erro médio | viés | 2025, de 2010 | 2025, de 2015 | 2025, de 2019 | 2025, de 2022 |
|---|---:|---:|---:|---:|---:|---:|
| atividade e estoque (antes) | 3,9 | −3,2 | −9,6 | −8,6 | −9,6 | −9,7 |
| + calor observado | 2,7 | −1,8 | −7,6 | −5,0 | −7,9 | −6,4 |
| + solar, sem o calor | 2,9 | −1,7 | −5,1 | −4,1 | −5,5 | −7,1 |
| + calor observado e solar (adotada) | 1,7 | −0,2 | −3,0 | −0,4 | −3,8 | −3,8 |
| a adotada, com clima médio, como na projeção | 2,7 | −1,7 | −5,5 | −2,8 | −5,7 | −5,6 |

A parcela solar por MW é medida em 2022–2025: quem partisse de 2010 não teria como conhecê-la, nem como prever os telhados. O ganho dessa
linha é o de acertar a conta, e não o de prever.

## Calor (DEM-15)

Cada grau-dia acima de 22 °C aumenta o consumo por casa em (%, erro-padrão entre parênteses):

| período | % por grau |
|---|---:|
| 2005–2009 | 3,2 (0,8) |
| 2010–2014 | 3,6 (0,6) |
| 2015–2019 | 4,7 (0,4) |
| 2020–2022 | 5,8 (0,6) |
| 2023–2025 | 5,6 (0,6) |

O ganho com o tempo já era visível cedo e quase não muda com a amostra:

| dados até | sensibilidade em 2015 | ganho por década |
|---|---:|---:|
| 2010 | 4,9 (1,0) | 2,0 (0,7) |
| 2013 | 4,7 (0,7) | 2,0 (0,4) |
| 2016 | 4,7 (0,5) | 2,0 (0,4) |
| 2019 | 4,6 (0,4) | 1,9 (0,3) |
| 2022 | 4,4 (0,4) | 1,7 (0,2) |
| 2025 | 4,5 (0,4) | 1,5 (0,2) |

- **Peso do calor no consumo das casas:** 9% a mais em 2010, 16% em 2025, 19% em 2035 e 25% em 2050.
- **Projeção:** clima médio dos últimos 10 anos (2,31 graus-dia; em 2025 foram 2,45) e o mesmo ganho por década. De 2025
  a 2050, isso soma 8,0% ao consumo por casa.
- O ganho é atribuído ao ar-condicionado, mas não é medido com a posse de aparelhos. É uma reta: não satura.
- O aquecimento do clima fica fora: os graus-dia da projeção são constantes.

## Solar usada em casa (DEM-16)

O BEN soma a energia do telhado consumida na hora; a EPE mede só a da rede. A diferença, em TWh:
0,7 em 2019, 1,2 em 2020, 0,3 em 2021, 3,3 em 2022, 4,4 em 2023, 6,6 em 2024, 8,5 em 2025.

- Por MW distribuído (todas as classes, média do ano), entre 15 e 18 tep em 2022–2025; o modelo usa 16.
- **Hipótese:** ela se soma ao consumo medido, em vez de substituí-lo. Entre estados, o consumo medido não cai na proporção da solar, mas o teste é
  fraco: as estimativas variam com a forma, e uma delas não descarta a substituição. Não separa quem já gastava mais de quem passou a gastar.

## Estoque de eletrodomésticos (DEM-11)

O coeficiente, reestimado no consumo medido e sem o calor, é 0,167 (erro-padrão 0,011). Antes era 0,294, com parte do
ar-condicionado e da solar dentro dele.

## Não adotados

- **Bandeiras tarifárias:** encarecer a conta em 10% reduz o consumo em cerca de 1% (2012–2026, variação em doze meses). Explicam cerca de 0,4 ponto do
  erro de 2025. Na projeção não há bandeira, e o modelo já responde à tarifa (−0,085).
- **Casas rurais reclassificadas:** o cadastro rural perdeu 850 mil consumidores de 2021 a 2025, e o residencial cresceu mais nos estados onde ele mais
  caiu. O volume não foi medido.
