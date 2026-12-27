# Preço mundial do gás

Dados: `scripts/montar_base_gas_mundial.py`, que grava `dados/base/mundo/gas_precos_anual.parquet` (2009–2025) e refaz a
tabela abaixo. O preço do GNL e do gás boliviano importados é o valor médio do Anuário Estatístico da ANP; os mundiais
são as séries do FMI no FRED (gás na Europa, GNL na Ásia, Brent) e o Henry Hub.

## O que o preço segue

Cada ano é levado a todos os seguintes por uma regra, em US$ de 2025. O número é o erro médio em log (0,37 quer dizer cerca de 37%).

| Preço | Partidas desde | Parado | Segue o Brent | Segue o GNL da Ásia |
|---|---|---:|---:|---:|
| GNL importado pelo Brasil | 2009 | 0,55 | 0,37 | **0,11** |
| | 2015 | 0,55 | 0,43 | **0,11** |
| Gás da Bolívia | 2009 | 0,37 | **0,14** | 0,40 |
| | 2015 | 0,20 | **0,16** | 0,52 |
| GNL na Ásia | 2009 | 0,58 | **0,37** | – |
| | 2015 | 0,59 | **0,46** | – |
| Gás na Europa | 2009 | 0,59 | 0,45 | 0,25 |
| | 2015 | 0,73 | 0,57 | 0,22 |

- **O GNL do Brasil é o GNL da Ásia:** a elasticidade é 0,94 (erro-padrão 0,05), com R² de 0,97. O Henry Hub não acrescenta.
- **O GNL da Ásia segue o Brent, com muito erro de um ano para o outro:** a elasticidade é 1,14 (0,18). Parado, erra mais em todos
  os recortes, com ou sem 2021 e 2022.
- **O gás da Bolívia segue o Brent** e não o mercado de GNL. A regra dele não muda.

## O que ficou no modelo

1. O GNL importado segue o Brent (PRE-1), vezes a entrada `gas_mundial`: o preço do gás no mundo em relação ao do
   petróleo, com 2025 = 1 (padrão). Nos dados, essa relação foi de 0,48 (2019) a 1,90 (2022).
2. Nas rodadas ligadas, o gás do WHAM fora dos EUA e do México segue a mesma regra (WHM-25). A EIA também o indexa ao Brent, mas ao da
   referência dela, em todos os casos. Com o Brent da rodada em US$ 57 em 2050 e o da EIA em US$ 120 (dólares de 2025), a mesma rodada
   tinha dois preços de gás: US$ 14,8 por MMBtu no Brasil do WHAM e 11,0 no GNL do NEMS-BR. Agora são 11,3 e 11,0.

O preço que sai do WHAM não volta ao NEMS-BR. Ele é o mesmo Brent mais um frete que salta quando o LP troca de rota, e as razões
regionais do pacote da EIA são fictícias. Usá-lo não acrescentaria informação.

## Efeito

- Na referência, nada muda: com Raia e Sergipe, o modelo não importa GNL depois de 2027.
- Sem projetos novos de gás (`cenario_projetos_gas: nenhum`), com `gas_mundial: 1.5`, em 2035: preço industrial de 22,9 para 25,7
  US$/MMBtu (+12%), demanda de gás de 70,9 para 68,6 milhões de m³/d (−3%), tarifa residencial +0,5%.
- No mundo, com a W3 ligada, `gas_mundial: 1.5` reduz o consumo de gás em 0,5%, porque só os edifícios respondem a preço.

## Limites

- **O nível de 2025 diverge entre as fontes.** O modelo usa 13,49 US$/MMBtu (Boletim do MME, dados de comércio exterior); o Anuário da ANP dá
  10,0. Em 2023 as duas concordavam (12,3 e 12,2). O nível só pesa quando há GNL na carteira. Não foi trocado.
- Os contratos de gás nacional ficam só no Brent: não há série longa e comparável para testar se seguem o GNL.
- `gas_mundial` vale inteiro desde 2026 e é constante. Não muda o Henry Hub nem o gás do México.
