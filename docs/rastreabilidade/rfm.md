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
| RFM-1 | `N(t) = N(t−1) + (p + q·N/M)·(M − N)`, `M = MP·(1+g)^t·exp(−0,3·T)`, `T = 3,2 · custo · tarifa(2025)/tarifa(t−1)` | difusão e retorno nos módulos de demanda; 4MD | adaptada (nota a) | `Renovaveis.rodar` | `test_geracao_distribuida_segue_o_pde_e_cresce_depois` |
| RFM-2 | Capacidade nova de eólica e solar enche degraus de custo crescente por subsistema | curvas de oferta de vento e sol | adaptada (nota b) | `resolver_despacho`, `custo_degraus` | `test_degraus_do_recurso_em_custo_crescente` |
| RFM-3 | Investimento × índice de custo do cenário; cada safra paga a anuidade do seu ano | aprendizado tecnológico | adaptada (nota c) | `Expansao._custos` | `test_anuidade_e_a_do_ano_de_cada_safra` |

## Notas

**(a) Geração distribuída.** Um só mercado para o país, sem separar classes. A sensibilidade ao retorno (0,3 por ano) é a da EPE. O retorno de 3,2 anos em
2025 é o de uma [residência de 4 kWp](http://www.pv-magazine-brasil.com/2025/09/30/com-queda-de-precos-sistemas-residenciais-ampliam-representatividade-em-gd-diz-greener/)
que paga pelo uso da rede (Greener). `p`, `q` e o mercado potencial são ajustados ao PDE de 2026 a 2035: **até 2035 o modelo reproduz a EPE por construção.**
O histórico sozinho não serve: ajustado até 2025, ele satura em 40 GW, o que o próprio ano de 2026 desmente. O que o modelo acrescenta é a
resposta ao custo e à tarifa e o caminho depois de 2035: 121 GW em 2050. O PNE 2055 chega a até 287 GW no cenário de emissões líquidas zero. Não há
bateria atrás do medidor nem limite de rede. A renda não entra no mercado.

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
| geração distribuída, GW | 78 | 121 | 157 |
| eólica nova, GW | 22 | 140 | 132 |
| solar centralizada nova, GW | 7 | 78 | 66 |
| tarifa residencial, R$/MWh | 753 | 756 | 740 |

- **Deixar a geração distribuída crescer depois de 2035 muda pouco a ECP:** a eólica nova de 2050 cai de 146 para 140 GW. Ela é alta porque a carga dobra até lá, e
  não porque faltava geração distribuída.
- Com a solar barata, a distribuída ocupa o espaço da centralizada.
- A bateria continua fora na referência: o modelo é mensal e só a remunera pela potência.
