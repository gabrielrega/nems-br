# EPM-BR: emissões do sistema energético (fase 5)

Referência: *Emissions Policy Module* (EPM) do NEMS,
[documentação](https://www.eia.gov/outlooks/aeo/nems/documentation/emissions/pdf/EPM_AEO2025.pdf) e
[premissas](https://www.eia.gov/Outlooks/Aeo/assumptions/pdf/EPM_Assumptions.pdf) da EIA. O EPM multiplica o consumo de cada
combustível por um fator de emissão, trata o CO2 da biomassa como neutro e pode impor preço ou teto de carbono.

O EPM-BR faz a contabilidade no fim de cada iteração da `fase5.yaml`, e nenhum módulo lê o resultado. O preço de carbono é um cenário, em módulo
próprio (`precos/carbono.py`); não há teto. Calibração: `scripts/calibrar_emissoes.py`. Comparação: `docs/comparacao/pde2035_emissoes.md`.

## Matriz

| Nº | Equação no EPM-BR | Origem no EPM | Status | Implementação | Teste |
|---|---|---|---|---|---|
| EMI-1 | Consumo final por setor e combustível × fator (CO2, CH4 e N2O) | emissão = consumo × fator, por setor e combustível | adaptada (notas a, b) | `Emissoes.rodar`, `calibrar_emissoes.py` | `test_fatores_reproduzem_o_passado` |
| EMI-2 | Transportes: rodoviário pelo TDM-BR; trem e barco a diesel acompanham o diesel rodoviário; avião e óleo combustível, os índices do PDE | idem | adaptada (nota c) | idem | `test_ano_base_fecha_com_a_epe` |
| EMI-3 | Geração do SIN: emissão de 2025 por grupo térmico × geração do despacho / geração de 2025; sistemas isolados pela carga do ONS até 2027 e constantes depois | combustível das usinas no EMM | adaptada (nota d) | idem | `test_seca_e_pib_aumentam_as_emissoes` |
| EMI-4 | Autoprodução: o gás úmido, das plataformas, acompanha o consumo próprio do E&P, e o seco, o consumo final de gás; o resto, o consumo da indústria | cogeração nos módulos de demanda | adaptada (nota e) | idem | `test_setores_fontes_e_gases_somam_o_total` |
| EMI-5 | Gás que vira hidrogênio nas refinarias, com a carga de refino; na fase 5, menos a parcela da eletrólise (HID-5) | consumo das refinarias no LFMM | adaptada (nota e) | idem | idem |
| EMI-6 | Fugitivas: `E(2022) · (Q(t)/Q(2022))^0,26`, com E do inventário nacional e Q a produção de petróleo | CO2 liberado na produção de energia | adaptada (nota f) | idem | idem |
| CO2-1 | Preço P(t) do cenário (`cenario_carbono`), em linha reta entre os pontos; zero até 2029 | taxa de carbono do EPM | adaptada (nota g) | `precos.carbono.trajetoria` | `test_trajetoria_em_linha_reta` |
| CO2-2 | Custo por grupo: K_g = câmbio · P, se coberto (`cobertura_carbono`) | cobertura por setor do EPM | adaptada (nota g) | `Carbono.rodar` | `test_carbono_reduz_emissoes_e_encarece_a_tarifa` |
| CO2-3 | Preço do combustível + K_g · fator de CO2: gás, GLP, óleo combustível, gasolina, diesel e custo variável das térmicas (e a tarifa) | taxa somada ao preço de cada combustível | adaptada (nota g) | `PrecosEnergia`, `PrecosConsumidor`, `Despacho`, `TarifaEletricidade` | `test_preco_chega_aos_combustiveis_pelo_que_emitem` |
| – | Teto de emissões | opção de política do EPM | não implementada | – | – |

## Notas

**(a) Fatores.** Padrão do IPCC de 2006, volume 2: tabelas 2.2 a 2.5 (fontes fixas) e
[3.2.1 a 3.6.5](https://www.ipcc-nggip.iges.or.jp/public/2006gl/pdf/2_Volume2/V2_3_Ch3_Mobile_Combustion.pdf) (transportes). GWP de 100 anos do
AR5 (metano 28, óxido nitroso 265), o do Plano Clima. O CO2 da biomassa não conta; o metano e o óxido nitroso dela contam. O carvão
vapor é tratado como sub-betuminoso (96,1 t/TJ). Os fatores não foram ajustados aos totais da EPE.

**(b) Composição dos grupos.** Dentro de cada grupo de fontes do modelo, a participação de cada combustível é a do BEN de 2025. As
"outras secundárias de petróleo" do BEN juntam coque de petróleo e gás de refinaria. A hipótese é gás de refinaria na química, no setor
energético e nas térmicas, e coque nos demais. Com ela o setor energético dá 23,9 Mt, contra 24,2 no PDE. O diesel da
agropecuária desconta a mistura de biodiesel do ano.

**(c) Transportes.** Gasolina com o fator de leves de 1995 em diante; etanol com o de carros do Brasil. Na agropecuária o diesel usa o fator de
fonte fixa; com o de máquinas móveis, o óxido nitroso somaria cerca de 2 Mt.

**(d) SIN.** A emissão de 2025 vem do combustível das centrais de serviço público do BEN: 20,6 milhões de m³/d de gás. O PDE usa 12, e
por isso tem 13,3 Mt em 2025 contra 28,6 aqui. Gás novo e gás existente têm a mesma emissão por MWh, como no consumo de gás do
modelo. Usinas novas e eficientes emitiriam menos.

**(e) Coque da siderurgia e autoprodução.** O coque do alto-forno é redutor, e o inventário o põe em processos industriais. Aqui ele
sai em linha própria, fora do total (31,2 Mt em 2025). A EIA o deixa na energia: para comparar com os EUA, use `total_com_coque`. O BEN de
2026 parece fazer o mesmo corte: 71,7 Mt na indústria, contra 69,4 aqui. O PDE dá 85,6. O gás de alto-forno queimado
na autoprodução também fica de fora, porque o carbono é o do coque e o balanço consolidado não o separa. É a explicação mais
provável para os 9 Mt a menos que o PDE na autoprodução. Também faltam os resíduos não renováveis dos fornos de cimento.

**Sistemas isolados.** O nível de 2025 é o diesel das centrais no BEN. A EPE dá 2.633 GWh a diesel em 2025; a carga prevista pelo ONS para 2026 e 2027, com
91% de diesel, dá 84% e 90% disso, depois que Boa Vista entrou no SIN. De 2028 em diante fica constante (hipótese): há 16 interligações previstas até 2030, mas a
carga dos demais cresce. São 1,4 Mt. Fontes em `dados/base/emissoes/README.md`.

**(f) Fugitivas.** Do [inventário nacional](https://unfccc.int/sites/default/files/resource/BRA_NIR_2024_ENG.pdf): 22,8 Mt em 2022, com petróleo, gás e carvão. Entre 2005 e
2022 a emissão subiu 0,26% para cada 1% de petróleo a mais, e essa elasticidade leva a 24,2 em 2025 (`docs/estimacao/fugitivas.md`). O PDE põe 18,7 em 2025 e 20,5 em
2035; aqui, 25,2. A elasticidade sai de quatro anos do inventário.

**(g) Preço de carbono.** Cenários, fontes e fatores em `docs/estimacao/carbono.md`; na referência é zero. O acréscimo entra sem tributos por cima
e só pelo CO2 (hipóteses). O GLP tem um preço só no modelo, e paga quando os prédios pagam. Todas as térmicas pagam por toda a emissão, como
se as cotas fossem leiloadas: com cota grátis o despacho seria o mesmo, e a tarifa subiria menos. O valor da água (ELE-10) não muda com o carbono.

Variação das emissões contra a referência, em Mt de CO2 equivalente:

| cenário | 2035 | 2040 | 2050 |
|---|---:|---:|---:|
| `sbce`, todos | −3,3 (−0,7%) | −8,9 (−1,9%) | −10,9 (−2,4%) |
| `sbce`, indústria e eletricidade | −0,2 (−0,0%) | −2,7 (−0,6%) | −0,6 (−0,1%) |
| `aie_nze`, todos | −29,6 (−6,5%) | −37,4 (−8,0%) | −32,9 (−7,3%) |
| `aie_nze`, indústria e eletricidade | −6,3 (−1,4%) | −4,0 (−0,9%) | −1,8 (−0,4%) |

Com `aie_nze` em todos os combustíveis, a maior parte da queda em 2035 é troca de gasolina por etanol: 38,8 bilhões de litros de hidratado em 2035, contra 28,1. Na indústria, o óleo cede lugar ao gás e à
eletricidade, e o consumo de gás sobe.

O diesel responde com elasticidade de −0,3 no longo prazo (TDM-9): 7,5 Mt a menos em 2035 e 17 em 2050. Com −0,46, o valor de Cardoso e Jesus, a queda total de 2035 passa de
29,6 para 33,3 Mt.

**A resposta é um piso.** Parte das emissões não reage ao preço no modelo:

- o diesel das fazendas, das usinas e das máquinas fora da estrada;
- o carvão da indústria, que não tem preço, e o do SIN, que já está no mínimo contratado;
- as fugitivas, a aviação e o setor energético;
- o ritmo dos carros elétricos, a eficiência das fábricas e a captura de CO2 também não mudam.

A receita do carbono não volta a ninguém, e o PIB não responde a ela.

## Resultados

Os fatores aplicados ao BEN ficam entre −2,4% e +1,3% do total da EPE em 2000, 2005, 2010, 2024 e 2025. Transportes em 2025, só
CO2: 220,9 contra 220,8 Mt.

- Na referência, o total vai de 437 Mt em 2025 a 457 em 2035 e 449 em 2050. O PDE dá 438 em 2025 e 516 em 2035. Com o PIB do PDE
  (cenário alto), dá 513 e 675.
- **O total de 2025 fecha em parte por compensação:** o SIN tem 15 Mt a mais que no PDE, e a indústria e a autoprodução, 25 a menos.
- Transportes: 233 Mt em 2035, contra 243 no PDE. O diesel (189 contra 195, em todos os setores) segue a atividade, e não o PDE
  (`tdm.md`, nota k). A gasolina também fica abaixo (61 contra 67). Com os elétricos parados nos 15% de 2026, os transportes vão
  a 243 Mt em 2035 e 269 em 2050.
- O SIN cai a 30 kg/MWh em 2035 e 6 em 2050, contra 41 em 2025: saem as térmicas inflexíveis sem contrato e, depois de 2040, o carvão. Herda as fragilidades de `ecp.md`.
- Uma chuva de 80% da MLT soma 9,5 Mt em 2035, toda na geração do SIN.
- Por PIB, a emissão cai 8% até 2035 e 17% até 2050. Por habitante, fica perto de 2,0 t.

## Limites

1. A referência não tem preço de carbono, captura ou meta: é o resultado das tendências, não um cenário de política.
2. Só energia. Desmatamento, agropecuária não energética, resíduos e processos industriais ficam de fora, então o total não
   se compara com a NDC.
3. Em 2026 o carvão do SIN sobe porque o despacho o prefere ao gás pelo custo. É efeito do modelo, não previsão.
