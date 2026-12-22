# Produção física por segmento do BEN

Base que move a demanda industrial por segmento, como o IDM do NEMS (produção física × consumo
por unidade), no lugar do índice único de valor adicionado usado até a etapa anterior. No teste
retroativo entra a produção realizada; na projeção, a implícita no PDE 2035 (DEM-2 e nota b em
`docs/rastreabilidade/demandas.md`).

```bash
python scripts/montar_base_industria.py   # baixa, confere e grava dados/base/industria/
```

Números em `producao_segmentos_numeros.md` (gerado pelo script). Código em
`src/nemsbr/dados/producao.py`.

## Fonte de cada segmento

Toneladas quando existem; índice de volume da PIM-PF (IBGE) nos demais. Todos os índices têm
2022 = 100 e vão de 2002 a 2025.

| segmento do BEN | medida de produção | fonte |
|---|---|---|
| cimento, ferroligas | toneladas | BEN, tabela 7.8 |
| ferro-gusa e aço | toneladas de aço bruto | BEN, tabela 7.8 |
| não ferrosos e outros da metalurgia | toneladas; em 2025, variação da PIM-PF 24.4 | BEN, tabela 7.8, e IBGE |
| papel e celulose | toneladas de papel e de celulose | BEN, tabela 7.8 |
| alimentos e bebidas | açúcar em toneladas e o resto pela PIM-PF, com o peso da cana no consumo de energia de 2022 | Conab e IBGE |
| mineração e pelotização | PIM-PF da extrativa em Minas Gerais e no Pará | IBGE |
| química, têxtil, cerâmica | PIM-PF 20, 13 e 23.4 | IBGE |
| outros | PIM-PF das demais atividades, pesadas pelo gasto com energia na PIA | IBGE |

A tabela 7.8 é da mesma edição do balanço: o script exige que o consumo de cada segmento nela
seja igual ao de `ben_consolidado.parquet`.

## Escolhas

- **Açúcar pela Conab, não pela PIM-PF.** De 2010 a 2025 a produção de açúcar sobe 16% na Conab
  e cai 30% na PIM-PF (grupo 10.7). O bagaço queimado no segmento sobe 10%, e o consumo por
  tonelada da Conab fica entre 0,43 e 0,47 tep/t. A safra t/t+1 conta no ano t. Antes de 2005 a
  Conab não tem dado, e o nível recua pela variação da PIM-PF.
- **Mineração sem petróleo.** A extrativa nacional da PIM-PF inclui petróleo e gás, que o BEN
  põe no setor energético. A de Minas e do Pará é quase só minério de ferro (na PIA de 2022, os
  minerais metálicos são 91% e 99% da extrativa dos dois estados). Os pesos são o valor da
  transformação industrial de 2022.
- **Não ferrosos em 2025.** A tonelagem do BEN cai 27% num ano em que o consumo de energia sobe
  3% e a PIM-PF 24.4 sobe 2%. Parece dado incompleto; nesse ano o índice segue a PIM-PF. O valor
  original continua em `producao_fisica.parquet` e na coluna `mil_t`.
- **Zeros da tabela 7.8** (ferroligas antes de 1973, não ferrosos antes de 1981) são falta de
  dado e ficam vazios.

## Leitura

Com o consumo por unidade de 2010 fixo, só a produção por segmento já leva o erro médio do
consumo industrial de 9,8% (índice único) para 1,1%, e o erro de 2025 de −17,9% para +0,1%. O
teste retroativo do modelo completo dá o mesmo (1,1% e +0,2%). O ganho vem da composição: papel e celulose cresceu 71%, o açúcar
16%, e os setores que puxam o valor adicionado para baixo gastam pouca energia.

Três ressalvas:

1. **Há compensação entre segmentos.** Sem deixar os erros se anularem, o erro médio é 5,4%.
2. **"Outros" não é explicado pela produção.** O índice cai 24% de 2010 a 2025 e o consumo sobe
   30%, quase tudo em eletricidade (+66%). Ou o segmento do BEN recebe consumo que não é das
   atividades listadas, ou a intensidade mudou muito. Vai precisar de outro motor ou de
   tendência própria.
3. **A intensidade quase constante pode vir da fonte.** Em cimento, papel e açúcar, parte do
   consumo do BEN pode ser estimada a partir da produção (não conferido na metodologia da EPE);
   nesse caso o ajuste bom não é evidência independente.

## Limites

- A pelotização, que gasta mais energia por tonelada que a lavra, não tem índice próprio. O
  consumo do segmento cai 18% de 2010 a 2025 com a produção estável.
- A tonelagem de papel e celulose soma produtos com consumo por tonelada diferente.
- A PIM-PF na CNAE 2.0 começa em 2002; a tendência pré-amostra do teste retroativo usa
  2001–2010 nos outros setores e 2002–2010 na indústria.
- A Conab marca as safras da série como previsão, e a de 2025/26 ainda pode ser revista.
