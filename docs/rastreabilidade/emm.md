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
pelo modelo: segue o PDE 2035 (existente, contratada e indicativa).

## Matriz

| Nº | Equação no EMM-BR | Origem no EMM | Status | Implementação | Teste |
|---|---|---|---|---|---|
| ELE-1 | Balanço por subsistema e mês; o dual é o custo marginal de operação (CMO) | balanço de carga por região e bloco no EFD | adaptada (meses em vez de blocos) | `resolver_despacho` | `test_portao_eletricidade_ano_base_contra_o_ons` |
| ELE-2 | Armazenamento: E(m) = E(m−1) + ENA − geração hidráulica − vertimento, com limite máximo | sem equivalente (hidrelétricas no EFD têm energia sazonal fixa) | nativa | idem | `test_hidrologia_seca_aumenta_termica_e_cmo` |
| ELE-3 | Armazenamento no fim do ano ≥ início (no ano base, = o observado) | sem equivalente | nativa (nota a) | idem | idem |
| ELE-4 | Limites de geração: hidráulica e térmica ≤ 90% da capacidade; térmica total ≥ a de 2025 no mesmo mês | disponibilidade das unidades e geração mínima | adaptada (nota b) | idem | `test_fase4_sem_deficit_ate_2050` |
| ELE-5 | Intercâmbio de cada subsistema com o SE/CO ≤ limite (1,2 × o maior intercâmbio mensal de 2025, crescendo com a carga) | transmissão entre regiões no EFD | adaptada (nota c) | `Despacho.rodar` | idem |
| ELE-6 | Custo variável por grupo térmico (média de 2025, ponderada pela potência) | custos variáveis por usina no EFD | adaptada (nota d) | `calibrar_eletricidade.py` | — |

## Notas

**(a) Sem valor da água.** O ONS decide o despacho com modelos estocásticos (NEWAVE, DECOMP)
que atribuem valor futuro à água armazenada. O EMM-BR é determinístico e olha só o próprio ano;
a restrição ELE-3 impede esvaziar os reservatórios no fim do ano. Por isso o CMO sai zero nos
anos de MLT com sobra de água, quando o ONS ainda veria um valor positivo pelo risco. A
hidrologia é uma entrada da rodada: `mlt` (padrão), `2025` (a observada) ou um fator sobre a
MLT (por exemplo, `0.8`).

**(b) Térmica mínima.** A geração térmica de cada subsistema e mês em 2025 (inflexibilidade,
razões elétricas e segurança energética) vira o piso do despacho em todos os anos. A
biomassa e os resíduos industriais têm custo zero e entram por esse piso.

**(c) Rede.** Quatro subsistemas ligados em estrela ao Sudeste/Centro-Oeste, sem a ligação
direta Norte–Nordeste. Os limites crescem na proporção da carga, como hipótese de que a
transmissão acompanha a demanda.

**(d) Custos.** Do custo variável unitário (CVU) semanal de 2025 do ONS. Só 23% da potência
térmica casou pelo nome da usina com o cadastro de capacidade; o custo de cada grupo (gás,
carvão, óleo) é a média das usinas que casaram. Nuclear: média de Angra 1 e 2. Os custos ficam
constantes em R$ de 2025; a ligação com os preços dos combustíveis entra na etapa 3.

**(e) Eólica e solar.** A geração mensal de 2025 em cada subsistema, multiplicada pelo índice
de capacidade da fonte. O cadastro de capacidade do ONS por subsistema não fecha com o balanço
de energia na solar (geração distribuída e usinas contadas em outro subsistema), por isso o
modelo não usa fatores de capacidade por subsistema. Cortar eólica ou solar custa mais que
verter água no objetivo.

**(f) Depois de 2035.** O PDE vai até 2035. A carga segue a taxa de 2030–2035; eólica e solar
crescem até a energia nova cobrir o aumento da carga; gás e biomassa crescem com a carga; as
demais fontes ficam constantes. É uma extrapolação até existir a expansão da capacidade (ECP).

## Portão (ano base)

Com a hidrologia de 2025, o despacho reproduz a geração hidráulica, térmica, eólica e solar do
SIN em 2025 dentro de 3% e atende a carga sem déficit (`tests/test_fase4_eletricidade.py`).
