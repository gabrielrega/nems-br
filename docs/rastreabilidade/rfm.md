# RFM-BR: renováveis e geração distribuída (fase 5)

Referência: *Renewable Fuels Module* (RFM) do NEMS,
[documentação](https://www.eia.gov/outlooks/aeo/nems/documentation/renewable/pdf/RFM_AEO2025.pdf) e
[premissas](https://www.eia.gov/Outlooks/Aeo/assumptions/pdf/RFM_Assumptions.pdf). O RFM entrega ao EMM o recurso de cada
renovável por região, com multiplicadores de custo em degraus (100% a 200%), e o custo que cai com o aprendizado. A geração distribuída
fica nos módulos de demanda. A difusão daqui segue o modelo 4MD da EPE
([NT DEA-SEE 014/2022](https://www.epe.gov.br/sites-pt/publicacoes-dados-abertos/publicacoes/PublicacoesArquivos/publicacao-689/topico-639/NT_Metodologia_4MD_PDE_2032_VF.pdf)).

Calibração: `scripts/calibrar_renovaveis.py`. Roda na `fase5.yaml`, antes da ECP (`ecp.md`).

## Matriz

| Nº | Equação no RFM-BR | Origem | Status | Implementação | Teste |
|---|---|---|---|---|---|
| RFM-1 | `N(t) = N(t−1) + (p + q·N/M)·(M − N)`, `M = MP · E(t)/E(2025) · exp(−0,3·T)`, `T = 3,2 · custo · tarifa(2025)/tarifa(t−1) · fio(2025)/fio(t)` | difusão e retorno nos módulos de demanda; 4MD | adaptada (nota a) | `Renovaveis.rodar` | `test_geracao_distribuida_parte_do_cadastro_da_aneel` |
| RFM-2 | Capacidade nova de eólica e solar enche degraus de custo crescente por subsistema | curvas de oferta de vento e sol | adaptada (nota b) | `resolver_despacho`, `custo_degraus` | `test_degraus_do_recurso_em_custo_crescente` |
| RFM-3 | Investimento × índice de custo do cenário; cada safra paga a anuidade do seu ano | aprendizado tecnológico | adaptada (nota c) | `Expansao._custos` | `test_anuidade_e_a_do_ano_de_cada_safra` |

## Notas

**(a) Geração distribuída.** Não usa o PDE. A capacidade é a do [cadastro da ANEEL](https://dadosabertos.aneel.gov.br/dataset/relacao-de-empreendimentos-de-geracao-distribuida)
pela data de conexão: 49,7 GW no fim de 2025 e 57,0 em 23 de dezembro de 2026. Conexões entram no cadastro com atraso: em janeiro de 2026 ele dava 43,5 GW
para o fim de 2025. O mercado potencial `MP` é a potência que geraria todo o consumo de residências, comércio, setor público e agropecuária (BEN), a 1.223 kWh por
kW (geração de 2025 da EPE sobre a capacidade média do ano), vezes a parcela com telhado próprio: 67% dos domicílios são próprios (PNAD Contínua 2025) e 84%
são casas, o que dá 56% se as duas coisas forem independentes. Ele cresce com o consumo do modelo. São 177 GW, e 69 com o retorno de hoje.

O retorno de 3,2 anos em 2025 é o de uma [residência de 4 kWp](http://www.pv-magazine-brasil.com/2025/09/30/com-queda-de-precos-sistemas-residenciais-ampliam-representatividade-em-gd-diz-greener/)
que paga pelo uso da rede (Greener); a sensibilidade de 0,3 por ano é a do 4MD. `fio` desconta a cobrança gradual da rede da Lei 14.300/2022, com duas hipóteses:
70% da energia é injetada e o fio B pesa 28% na tarifa. `p` e `q` vêm dos acréscimos de 2016 a 2026.

**O histórico não identifica o tamanho do mercado** (`docs/estimacao/geracao_distribuida.md`). Em origem móvel, o mercado do telhado erra 24% na média e o que
soma a geração remota (`mercado_gd: amplo`), 58%; por isso o primeiro é a referência. Nenhum ganha de repetir o acréscimo do último ano (20%), sobretudo a até quatro anos. **Depois de
2030 a capacidade já está perto do teto, e o que a move é o teto:** o consumo, o custo e a tarifa. O consumo das demandas setoriais ainda carrega a tendência do PDE. Um só
mercado para o país, sem bateria atrás do medidor, sem limite de rede e sem efeito da renda.

**(b) Recurso.** Eólica: 309 GW no Nordeste e 234 no Sul a 100 m, com a parcela viável do país (522 de 880 GW; Pereira, INCT-Clima, 2016, citado pelo
[BNB](https://www.bnb.gov.br/s482-dspace/bitstream/123456789/1045/1/2021_CDS_200.pdf)). Descontado o que existe, um terço vai para cada uma das faixas de custo 2, 3 e
4 do PDE. **A divisão em terços é hipótese.** O último degrau é aberto. Solar: 307 GWp só na melhor faixa de irradiação, em área já antropizada, e mais 6.513
GWp com fator 2% menor ([EPE, NT PR 04/18](https://www.epe.gov.br/sites-pt/publicacoes-dados-abertos/publicacoes/PublicacoesArquivos/publicacao-227/topico-416/NT04%20PR_RecursosEnergeticos%202050.pdf),
tabela 30). O recurso solar não limita a expansão. Não há eólica em alto-mar, nem eólica nova no Sudeste e no Norte, por falta de fator de capacidade representativo.

**(c) Custo.** Exógeno, porque o Brasil segue o preço mundial dos equipamentos. A entrada `custo_renovaveis` escolhe entre `constante`,
`conservador` (padrão) e `moderado`, do ATB 2025 do NREL ([solar](https://atb.nlr.gov/electricity/2025/utility-scale_pv),
[eólica](https://atb.nlr.gov/electricity/2025/land-based_wind)); a bateria, da figura 3-22 do PDE. Em 2050 a solar custa 15% menos no conservador e 51% no moderado.
O padrão é o conservador porque a usina solar brasileira do PDE (R$ 3.500/kW, uns US$ 640) já custa menos do que o ATB moderado prevê para os EUA em 2050. A queda da
eólica depois de 2035 supõe uma duplicação da capacidade mundial.

## Resultados

| | 2035 | 2050 | 2050, custo moderado |
|---|---:|---:|---:|
| geração distribuída, GW | 95 | 163 | 237 |
| eólica nova, GW | 24 | 137 | 125 |
| solar centralizada nova, GW | 8 | 67 | 37 |
| tarifa residencial, R$/MWh | 751 | 751 | 731 |

- Com `mercado_gd: amplo`, a geração distribuída vai a 137 GW em 2035 e 245 em 2050, e tira 10 GW de eólica nova em 2035.
- **Mais geração distribuída muda pouco a eólica de 2050.** Ela é alta porque a carga dobra até lá.
- Com a solar barata, a distribuída ocupa o espaço da centralizada.
- A bateria continua fora na referência: o modelo é mensal e só a remunera pela potência.
