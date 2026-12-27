# Rastreabilidade do EMM-BR (eletricidade)

**Fonte do método:** Electricity Market Module (EMM) do NEMS, versão AEO2025. O despacho é o
submódulo EFD (Electricity Fuel Dispatch, em AIMMS, `models/efd/`), e a expansão da
capacidade é o ECP (`models/ecp/`), no repositório [EIAgov/NEMS](https://github.com/EIAgov/NEMS),
commit `1bfbb2af`. A conferência com a documentação em PDF do EMM ainda não foi feita.

## Como o EMM funciona no NEMS e o que o EMM-BR faz nesta etapa

O EFD despacha, por região e por bloco de carga sazonal, as usinas existentes ao menor custo
variável, com intercâmbio entre regiões; os duais dão os preços marginais de geração. O ECP
decide, com antecedência de vários anos, quanta capacidade de cada tecnologia construir.

No Brasil, o que define o despacho é a água: o SIN é hidrotérmico, com grandes reservatórios
e vazões sazonais. O EMM-BR desta etapa é um despacho hidrotérmico mensal determinístico em
quatro subsistemas, com balanço de energia armazenada em cada um. A capacidade não é decidida
pelo modelo: segue o PDE 2035 (existente, contratada e indicativa). Na fase 5, a ECP-BR (`ecp.md`) decide
a expansão no lugar da parte indicativa.

## Matriz

| Nº | Equação no EMM-BR | Origem no EMM | Status | Implementação | Teste |
|---|---|---|---|---|---|
| ELE-1 | Balanço por subsistema e mês; o dual é o custo marginal de operação (CMO) | balanço de carga por região e bloco no EFD | adaptada (meses em vez de blocos) | `resolver_despacho` | `test_portao_eletricidade_ano_base_contra_o_ons` |
| ELE-2 | Armazenamento: E(m) = E(m−1) + ENA − geração hidráulica − vertimento, com limite máximo | sem equivalente (hidrelétricas no EFD têm energia sazonal fixa) | nativa | idem | `test_hidrologia_seca_aumenta_termica_e_cmo` |
| ELE-3 | Armazenamento no fim do ano ≥ início: só no ano base, no ano em curso e com os reservatórios observados (nos três, = o observado); a falta custa o dobro do déficit | sem equivalente | nativa (nota a) | idem | idem |
| ELE-4 | Limites de geração: hidráulica e térmica ≤ 90% da capacidade; piso por grupo térmico (nuclear, carvão, gás, óleo) = geração média do mês fora da ordem de mérito nos três últimos anos (no ano base, a observada), mais 70% da capacidade a gás nova até 8.000 MW; nuclear na base; biomassa fixa | disponibilidade das unidades e geração mínima | adaptada (nota b) | `Despacho._piso` | `test_fase4_sem_deficit_ate_2050` |
| ELE-5 | Intercâmbio de cada subsistema com o SE/CO ≤ limite (1,2 × o maior intercâmbio mensal de 2025, crescendo com a carga) | transmissão entre regiões no EFD | adaptada (nota c) | `Despacho.rodar` | idem |
| ELE-6 | Custo variável por grupo térmico (média de 2025, ponderada pela potência) | custos variáveis por usina no EFD | adaptada (nota d) | `calibrar_eletricidade.py` | — |
| ELE-7 | CVU do gás (cada degrau) e do óleo = CVU de 2025 · (0,1 + 0,9 · índice do custo do combustível), com o índice dos preços (PRE-5) | preço dos combustíveis das usinas vindo dos módulos de oferta | adaptada (nota d) | `Despacho.rodar` | `test_brent_alto_encarece_o_gas_e_reduz_a_demanda` |
| ELE-8 | Afluência usada = afluência bruta × (1 − mediana da água não usada nos cinco anos até 2025), por subsistema | sem equivalente | nativa (nota a) | `emm.calibracao.aproveitamento` | `test_correcoes_reduzem_o_erro_por_origem_movel` |
| ELE-9 | Afluência padrão = MLT × média da razão ENA/MLT desde 2013, por subsistema | sem equivalente | nativa (nota a) | `emm.calibracao.afluencia_relativa` | `test_projecao_usa_as_correcoes` |
| ELE-10 | A água que fica no fim do ano vale v(nível), decrescente, em 100 faixas do armazenamento máximo | sem equivalente | nativa (nota a) | `emm.calibracao.valor_agua` | `test_valor_da_agua_deixa_o_reservatorio_baixar`, `test_valor_da_agua_sem_saltos` |
| ELE-11 | Gás existente em até quatro degraus de custo por subsistema; o gás novo fica com o custo médio | custo variável por usina no EFD | adaptada (nota d) | `emm.calibracao.degraus_gas` | `test_valor_da_agua_e_degraus` |
| ELE-12 | CVU do carvão no Norte e no Nordeste = CVU de 2025 · (0,1 + 0,9 · índice do preço mundial em reais) | preço do carvão entregue às usinas (CMM) | adaptada; `docs/estimacao/preco_carvao.md` | `Despacho.montar`, `TarifaEletricidade.rodar` |

## Notas

**(a) Valor da água.** O ONS decide o despacho com modelos estocásticos (NEWAVE, DECOMP), que dão valor futuro à água
armazenada. O EMM-BR continua determinístico, mas a água que fica no fim do ano vale o que ela costumava valer naquele nível:
v sai da regressão do CMO mensal do ONS no armazenamento, desde 2006. Com 20% do máximo, a água vale perto de R$ 1.100 por MWh;
com 50%, R$ 200; com 80%, R$ 50. Antes, o ano terminava no nível em que começava, e o modelo não conseguia esvaziar nem encher o
reservatório de um ano para o outro.

**Por que 100 faixas.** Quando nenhuma térmica está na margem, o CMO é o valor da faixa em que o reservatório termina o ano. Até
26/12/2026 eram 20 faixas, e cada uma valia 21% menos que a anterior: o CMO só podia ser 229, 178, 138, 107... Mudanças mínimas
faziam o ano pular de uma para outra. Com 0,01 ponto a mais de PIB ao ano, o CMO de 2034 ia de R$ 178 para 229/MWh; em 2040, a
`nems_weps` dava 136 ou 176 conforme o ponto de partida do cálculo. Com 100, o degrau é de 5% (R$ 7 em 2040), e o mesmo choque leva
2034 de 197 para 207. A curva é a mesma, e o erro no passado também (térmicas: 19,9%). Com 400, o CMO de 2040 muda R$ 1, e a rodada
demora 70% mais. Depois de 2042 o CMO ainda varia alguns reais por MWh com o número de faixas, porque a expansão escolhe entre
opções de custo quase igual.

A curva supõe que a relação entre nível e custo não muda, embora a solar e a eólica a estejam mudando. A hidrologia é uma
entrada da rodada: `recente` (padrão, ELE-9), `mlt`, `2025` (a observada) ou um fator sobre a MLT (por exemplo, `0.8`).

**Ano em curso.** Com a afluência padrão, 2026 usa o que o ONS já mediu: carga, água, reservatórios, vento, sol, nuclear e
biomassa. Só gás, carvão e óleo são decididos: dão 5,3 GW médios, contra 5,4 medidos até 22 de dezembro. De 2027 em diante, a carga
volta a ser a das demandas, e por isso quase não cresce de 2026 para 2027 (82,3 para 82,5).

**(b) Térmica mínima.** O piso é o que o ONS registra fora da ordem de mérito: inflexibilidade, razões elétricas, unit
commitment e reserva, em média de 2024 a 2026. No gás dá 2,6 GW médios, contra 1,7 do menor valor do mês, usado até
24/12/2026. A série começa em 2013; antes, vale a regra antiga.

Histórico: a geração de cada grupo térmico (gás, carvão, óleo) em cada
subsistema e mês de 2025, da geração por usina do ONS (inflexibilidade, razões elétricas e
segurança energética), era o piso do despacho em todos os anos; desde o teste retroativo, o
piso é o menor valor do mês em 2021–2025, e a geração de 2025 vale só no ano base. Na etapa 1 o piso era só o
total térmico, e a biomassa, de custo zero, ocupava o lugar do gás e da nuclear: em 2025 o
modelo dava 1,4 GWmédio de gás contra 4,3 do ONS. O gás tem um piso a mais: 70% da capacidade
a gás acrescentada pelo PDE desde 2025, até 8.000 MW no SIN, a contratação de térmicas
inflexíveis da Lei 14.182/2021; a hipótese é a da contratação prevista em lei. A nuclear opera na base (90% da
capacidade, com Angra 3 quando o PDE a põe). Na fase 5, só os 0,75 GW da lei que têm contrato, e sem Angra 3 (`ecp.md`, nota c). A biomassa (cana, resíduos industriais e as
pequenas térmicas de cogeração) não é despachável: entra com a geração mensal de 2025 vezes o
índice de capacidade. O teste de hidrologia seca usa 50% da MLT, porque com esses pisos 70%
da MLT ainda é coberto com menos vertimento.

**(c) Rede.** Quatro subsistemas ligados em estrela ao Sudeste/Centro-Oeste, sem a ligação
direta Norte–Nordeste. Os limites crescem na proporção da carga, como hipótese de que a
transmissão acompanha a demanda.

**(d) Custos.** O gás tem até quatro custos por subsistema (ELE-11), do CVU de cada usina, casado pelo código do ONS e
pesado pela potência que ela já praticou: de R$ 112 a 407 no Norte e de R$ 251 a 1.248 no Sudeste. O carvão é a média das
dez usinas que casam pelo código, R$ 339; até 24/12/2026 era R$ 114, a única que casava pelo nome.

O óleo e o custo médio do gás vêm do custo variável unitário (CVU) semanal de 2025 do ONS. Só 23% da potência
térmica casou pelo nome da usina com o cadastro de capacidade; o custo de cada grupo (gás,
carvão, óleo) é a média das usinas que casaram. Nuclear: média de Angra 1 e 2. Na etapa 3, o CVU
do gás e do óleo passa a seguir o preço do combustível em reais (ELE-7): o custo médio de
suprimento do gás do NGMM-BR e a paridade de importação do óleo combustível. O combustível é
90% do CVU (hipótese); o carvão importado, do Norte e do Nordeste, segue o preço mundial (ELE-12); o nacional e a
nuclear ficam constantes em R$ de 2025.

**(e) Eólica e solar.** A geração mensal de 2025 em cada subsistema, multiplicada pelo índice
de capacidade da fonte. O cadastro de capacidade do ONS por subsistema não fecha com o balanço
de energia na solar (geração distribuída e usinas contadas em outro subsistema), por isso o
modelo não usa fatores de capacidade por subsistema. Cortar eólica ou solar custa mais que
verter água no objetivo.

**(f) Depois de 2035.** O PDE vai até 2035. A carga segue a taxa de 2030–2035; eólica e solar
crescem até a energia nova cobrir o aumento da carga; gás e biomassa crescem com a carga; as
demais fontes ficam constantes. Vale só na fase 4; na fase 5 quem expande é a ECP-BR (`ecp.md`).

## Portão (ano base)

Com a hidrologia de 2025, o despacho reproduz a geração hidráulica, térmica, eólica e solar do
SIN em 2025 dentro de 3% e atende a carga sem déficit (`tests/test_fase4_eletricidade.py`).
