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
| ELE-3 | Armazenamento no fim do ano ≥ início (no ano base, = o observado); a falta custa o dobro do déficit | sem equivalente | nativa (nota a) | idem | idem |
| ELE-4 | Limites de geração: hidráulica e térmica ≤ 90% da capacidade; piso por grupo térmico (nuclear, carvão, gás, óleo) = menor geração do mês nos cinco anos até 2025 (no ano base, a observada), mais 70% da capacidade a gás nova até 8.000 MW; nuclear na base; biomassa fixa | disponibilidade das unidades e geração mínima | adaptada (nota b) | `Despacho._piso` | `test_fase4_sem_deficit_ate_2050` |
| ELE-5 | Intercâmbio de cada subsistema com o SE/CO ≤ limite (1,2 × o maior intercâmbio mensal de 2025, crescendo com a carga) | transmissão entre regiões no EFD | adaptada (nota c) | `Despacho.rodar` | idem |
| ELE-6 | Custo variável por grupo térmico (média de 2025, ponderada pela potência) | custos variáveis por usina no EFD | adaptada (nota d) | `calibrar_eletricidade.py` | — |
| ELE-7 | CVU do gás e do óleo = CVU de 2025 · (0,1 + 0,9 · índice do custo do combustível), com o índice dos preços (PRE-5) | preço dos combustíveis das usinas vindo dos módulos de oferta | adaptada (nota d) | `Despacho.rodar` | `test_brent_alto_encarece_o_gas_e_reduz_a_demanda` |
| ELE-8 | Afluência usada = afluência bruta × (1 − mediana da água não usada nos cinco anos até 2025), por subsistema | sem equivalente | nativa (nota a) | `emm.calibracao.aproveitamento` | `test_correcoes_reduzem_o_erro_por_origem_movel` |
| ELE-9 | Afluência padrão = MLT × média da razão ENA/MLT desde 2013, por subsistema | sem equivalente | nativa (nota a) | `emm.calibracao.afluencia_relativa` | `test_projecao_usa_as_correcoes` |

## Notas

**(a) Sem valor da água.** O ONS decide o despacho com modelos estocásticos (NEWAVE, DECOMP)
que atribuem valor futuro à água armazenada. O EMM-BR é determinístico e olha só o próprio ano;
a restrição ELE-3 impede esvaziar os reservatórios no fim do ano. Por isso o CMO sai zero nos
anos de MLT com sobra de água, quando o ONS ainda veria um valor positivo pelo risco. A
hidrologia é uma entrada da rodada: `recente` (padrão, ELE-9), `mlt`, `2025` (a observada) ou um
fator sobre a MLT (por exemplo, `0.8`). O teste retroativo (`docs/retro.md`, seção "Despacho")
mostrou que de 12% a 31% da afluência bruta não é usada (ELE-8), que a afluência de 2013 a 2025 foi
86% da MLT (ELE-9) e que a ELE-3 impede o esvaziamento plurianual, o que ainda não foi
tratado: é um erro conhecido, aceito em 24/12/2026 para seguir com a ECP (`ecp.md`).

**(b) Térmica mínima.** A geração de cada grupo térmico (gás, carvão, óleo) em cada
subsistema e mês de 2025, da geração por usina do ONS (inflexibilidade, razões elétricas e
segurança energética), era o piso do despacho em todos os anos; desde o teste retroativo, o
piso é o menor valor do mês em 2021–2025, e a geração de 2025 vale só no ano base. Na etapa 1 o piso era só o
total térmico, e a biomassa, de custo zero, ocupava o lugar do gás e da nuclear: em 2025 o
modelo dava 1,4 GWmédio de gás contra 4,3 do ONS. O gás tem um piso a mais: 70% da capacidade
a gás acrescentada pelo PDE desde 2025, até 8.000 MW no SIN, a contratação de térmicas
inflexíveis da Lei 14.182/2021; a hipótese é a da contratação prevista em lei. A nuclear opera na base (90% da
capacidade, com Angra 3 quando o PDE a põe). A biomassa (cana, resíduos industriais e as
pequenas térmicas de cogeração) não é despachável: entra com a geração mensal de 2025 vezes o
índice de capacidade. O teste de hidrologia seca usa 50% da MLT, porque com esses pisos 70%
da MLT ainda é coberto com menos vertimento.

**(c) Rede.** Quatro subsistemas ligados em estrela ao Sudeste/Centro-Oeste, sem a ligação
direta Norte–Nordeste. Os limites crescem na proporção da carga, como hipótese de que a
transmissão acompanha a demanda.

**(d) Custos.** Do custo variável unitário (CVU) semanal de 2025 do ONS. Só 23% da potência
térmica casou pelo nome da usina com o cadastro de capacidade; o custo de cada grupo (gás,
carvão, óleo) é a média das usinas que casaram. Nuclear: média de Angra 1 e 2. Na etapa 3, o CVU
do gás e do óleo passa a seguir o preço do combustível em reais (ELE-7): o custo médio de
suprimento do gás do NGMM-BR e a paridade de importação do óleo combustível. O combustível é
90% do CVU (hipótese); carvão e nuclear ficam constantes em R$ de 2025.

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
