# Rastreabilidade dos preços da energia ao consumidor (fase 4, etapa 3)

**Fonte do método:** no NEMS, os preços ao consumidor saem dos módulos de oferta: o NGMM
calcula o preço do gás no *city gate* pelo equilíbrio de oferta e demanda e soma as margens
de distribuição por setor; o LFMM dá os preços dos derivados por região e setor; o EMM dá o
da eletricidade pelo submódulo de finanças e preços (EFP). Repositório
[EIAgov/NEMS](https://github.com/EIAgov/NEMS), commit `1bfbb2af`.

No Brasil, as distribuidoras de gás compram uma carteira de contratos indexados ao petróleo
(gás nacional, gás boliviano e GNL), e o preço ao consumidor final é regulado pelos estados:
custo do gás, margem da distribuidora e tributos. O módulo de preços do NEMS-BR segue essa
estrutura. A tarifa de eletricidade fica para a etapa 3b.

## Matriz

| Nº | Equação no NEMS-BR | Origem no NEMS | Status | Implementação | Teste |
|---|---|---|---|---|---|
| PRE-1 | Preço do gás por origem (nacional, Bolívia, GNL) = preço de 2025 · Brent / Brent de 2025 | preços de importação e de suprimento do NGMM | adaptada (nota a) | `PrecosEnergia.rodar` | `test_ano_base_reproduz_os_precos_de_2025` |
| PRE-2 | Custo médio de suprimento = média dos preços por origem ponderada pela oferta do NGMM-BR | preço no *city gate* (equilíbrio) | adaptada (nota b) | idem | `test_brent_alto_encarece_o_gas_e_reduz_a_demanda` |
| PRE-3 | Preço por segmento (industrial, comercial, residencial, GNV) = o de 2025 + 1,27 · variação do custo de suprimento em reais | margens de distribuição por setor do NGMM | adaptada (nota c) | idem | idem |
| PRE-4 | GLP (P13) e óleo combustível = preço de 2025 + variação da paridade de importação do IEM-BR em reais | preços dos derivados ao consumidor do LFMM | adaptada (nota d) | idem | idem |
| PRE-5 | Índice do custo do combustível das térmicas: gás = custo de suprimento em reais / o de 2025; óleo = paridade do óleo combustível em reais / a de 2025 | preço dos combustíveis das usinas no EMM | adaptada | idem | idem |

## Notas

**(a) Ano base.** Boletim Mensal de Acompanhamento da Indústria de Gás Natural do MME,
setembro de 2025 (US$/MMBtu): contratos do Novo Mercado de Gás com as distribuidoras
(molécula e transporte), média de quatro contratos, 10,77; gás boliviano na fronteira, média
de 2025, 6,42; GNL importado (FOB), média de 2025, 13,49. Todos são indexados ao petróleo nos
contratos; o modelo não tem GNL spot nem a ligação com o Henry Hub ou o TTF.

**(b) Carteira, não preço marginal.** O NGMM-BR decide as quantidades por ordem de mérito
(nacional, gasoduto, GNL). O preço que chega ao consumidor é o custo médio da carteira, como
nos contratos das distribuidoras. Em 2025: 10,07 US$/MMBtu.

**(c) Segmentos.** Preço com tributos do Boletim do MME: industrial (20.000 m³/d), média de
2025, 18,60 US$/MMBtu; comercial (800 m³/mês) e residencial (12 m³/mês), setembro, levados à
média do ano pela razão com o industrial; GNV, levantamento de preços da ANP, média de 2025
ponderada pelos postos. A margem de distribuição fica fixa em reais de 2025; a variação do
custo do gás passa com os tributos sobre o valor (ICMS 12% e PIS/Cofins 9,25%, "por dentro":
fator 1,27). Gás natural com PCS de 9.400 kcal/m³ (0,0373 MMBtu/m³).

**(d) GLP e óleo combustível.** GLP: botijão de 13 kg do levantamento da ANP, média de 2025
ponderada pelos postos (R$ 109,49), em R$/GJ pelo PCI de 11.100 kcal/kg. A variação da
paridade de importação passa inteira (os tributos do P13 são por volume). Óleo combustível:
não há preço público ao consumidor industrial, então o preço é a própria paridade de
importação; serve para a troca entre óleo e gás na indústria.

**(e) Preços de referência.** As demandas respondem à razão entre o preço do ano e o da
rodada de referência (Brent de referência, PIB do PDE, MLT), gravado em
`dados/espelhos/precos_referencia.parquet` por scripts/calibrar_precos_referencia.py. O
teste `test_precos_de_referencia_estao_atualizados` avisa quando a calibração muda e o
arquivo precisa ser refeito. O Brent dos três cenários do repositório tem 2025 igual ao
observado (69,14 US$/bbl, média anual da EIA), o ano base do modelo.

## Resultados (referência e Brent 50% acima)

Na referência, o custo de suprimento do gás vai de 10,1 US$/MMBtu em 2025 a 12,7 em 2035, com
o Brent de 69 para 82 US$/bbl. Com o Brent 50% acima, em 2035: suprimento 18,9 US$/MMBtu,
industrial 29,8 (21,9 na referência), residencial 50,2 (42,3); o CVU das térmicas a gás sobe
49% em relação à referência.
