# MAM-BR: PIB, demografia e setores (fase 5)

**Fonte do método:** Macroeconomic Activity Module (MAM) do NEMS, [documentação de julho de
2025](https://www.eia.gov/analysis/pdfpages/m065index.php). O MAM é um modelo da S&P Global, pago, com módulos
da EIA para a produção industrial, o emprego e as regiões. O MAM-BR não o reproduz: fica com o papel
dele (dar ao resto do sistema o PIB e a atividade dos setores) e usa só dados públicos.

## Matriz

| Nº | Equação no NEMS-BR | Origem no NEMS | Status | Implementação | Teste |
|---|---|---|---|---|---|
| MAC-1 | População por idade: P(i+5, t+5) = P(i, t) · s(i, t), com s da revisão 2018 do IBGE e a pirâmide de 2026 da revisão 2024; nascimentos por mulher × f, com f que dá o pico de 2041 | população vem de fora no MAM | nativa (nota a) | `mam.demografia.projetar` | `test_demografia_reproduz_a_revisao_de_2024` |
| MAC-2 | PIB(t) = W(t)/W(2025) · e^(g·(t − 2025)), com W a população de 15 a 64 anos e g a produtividade média | modelo macro da S&P Global | nativa (nota b) | `Macro._pib` | `test_pib_e_demografia_vezes_produtividade` |
| MAC-3 | Cenários: `tendencia` (g desde 2000), `baixo` (g desde 2010), `alto` (PIB do PDE 2035); mais `pib_delta`, em p.p. ao ano | casos de crescimento alto e baixo do AEO | adaptada | `Macro._pib` | `test_cenarios_de_pib` |
| MAC-4 | Setor livre: A(t) = PIB(t) · k(t) · exp(ρ · Σ_{i=1..n} φ^i), n = t − 2025, φ = 0,9; vale para o valor adicionado e para a produção dos 12 índices industriais | modelo de produção industrial da EIA, por insumo-produto | adaptada (nota c) | `Macro.rodar` | `test_funcoes_de_crescimento` |
| MAC-5 | Setores de energia, da própria rodada: petróleo e gás = produção de petróleo; derivados = carga das refinarias; eletricidade = carga do SIN | setores de energia seguem as taxas do NEMS | adaptada (nota d) | `Macro._energia` | `test_setores_somam_o_pib_e_os_de_energia_vem_da_rodada` |
| MAC-6 | k(t) faz Σ w_s · A_s(t) = PIB(t), com w a participação de 2025 | consistência com as contas nacionais | nativa (nota d) | `Macro.rodar` | `test_sem_a_volta_petroleo_muda_a_composicao_e_nao_o_pib` |
| MAC-7 | Preço: ln do efeito = 0,13 · S(t) + 0,08 · S(t−1), com S = câmbio · Σ ±Q_ref · (P − P_ref)/PIB, no comércio de petróleo e derivados | preços e quantidades de energia voltam ao MAM, por respostas em torno do caso de referência | adaptada (nota e) | `mam.volta` | `test_petroleo_desloca_o_pib` |
| MAC-8 | Volume: PIB + w · (A − A_ref), com A a produção de petróleo e w o peso do setor em 2025 | idem | adaptada (nota e) | `mam.volta` | `test_petroleo_desloca_o_pib` |
| CAM-1 | Câmbio real: ln e(t) = ln e(2025) + w(t) · [ln E − ln e(2025)], w de 0 em 2026 a 1 em 2030, com E do cenário | taxas de câmbio do MAM | adaptada: cenário, e não resultado (nota f) | `mam.cambio` | `test_cambio_move_precos_demanda_e_investimento` |
| – | Juros, inflação, emprego e regiões | MAM | fora | – | – |

## Notas

**(a) Demografia.** A tabela completa da revisão 2024 está num servidor do IBGE fora do alcance do ambiente em
que a base foi montada; o SIDRA ainda traz a de 2018. A reconstrução dá 137,6 milhões de pessoas de 15 a 59
anos em 2034, 124,9 em 2048 e 118,2 em 2054. A revisão 2024 dá 137,5, 125,2 e 118,6. Quando a tabela estiver
acessível, basta trocá-la. O total de 2025 é a estimativa do IBGE
(213,4 milhões). Nas regiões, a mudança das participações entre 2010 e 2025 continua até 2035 e para (hipótese; só reparte o consumo dos carros). Os
habitantes por domicílio caem 1,4% ao ano, o ritmo entre os Censos de 2010 e 2022, até um piso de 2,0, que é
hipótese.

**(b) PIB.** A regra foi escolhida em teste de origem móvel desde 2010 (`docs/estimacao/macro.md`): erra 9,2%,
contra 14,2% do PDE da época. A função de produção perdeu e ficou de fora. O PIB de 2026 da projeção (1,4%) não
usa os trimestres já publicados do ano.

**(c) Setores.** O NEMS usa matriz de insumo-produto e demanda final. Aqui cada setor segue a própria tendência em
relação ao PIB, que perde força com o tempo. A regra é a mesma para todos.

**(d) Energia no PIB.** O peso do petróleo na extrativa (0,62) e o dos derivados na transformação (0,14) vêm do valor
da transformação industrial da PIA de 2021 a 2023, anos de preço alto: são uma aproximação. O que o refino e a
eletricidade ganham ou perdem é repartido entre os outros por k. O petróleo também, com `volta_ao_pib: desligada`; com a volta ligada, ele muda o total (nota e). A atividade extrativa não move nenhuma demanda; a de transformação move o consumo não energético.

**(e) Volta da energia ao PIB.** O PIB do cenário macro vale para o petróleo da rodada de referência (`dados/espelhos/pivo_macro_fase5.parquet`). Fora dela:

- **Preço.** O coeficiente é de Adler e Sosa ([FMI, WP/11/283](https://www.imf.org/external/pubs/ft/wp/2011/wp11283.pdf)), para choques negativos de termos de troca em % do PIB; aqui vale também para os
  positivos (hipótese). Foi lido só no resumo de busca, porque o PDF não abriu. A história brasileira não mede o efeito: coeficiente de 3,3 com erro-padrão de 3,1 (`docs/estimacao/volta_ao_pib.md`).
- **Volume.** O valor adicionado do petróleo entra por inteiro, sem multiplicador e sem tirar recursos dos outros setores.

| desvio do PIB contra a referência, % | 2030 | 2035 | 2050 |
|---|---:|---:|---:|
| Brent alto | +0,01 | +0,12 | +0,18 |
| Brent baixo | −0,17 | −0,21 | −0,16 |
| recursos altos | +0,05 | +0,24 | +0,53 |
| recursos baixos | −0,06 | −0,27 | −0,56 |

O efeito nas demandas é menor que o do próprio preço do petróleo. Ficam de fora: o preço da eletricidade e do gás nacional, o investimento em energia, o canal fiscal, a parte do ganho que vai para
fora como lucro, a inflação e os juros. A queda da produção na própria referência depois de 2030 também não puxa o PIB: a tendência já traz a média histórica.

**(f) Câmbio real é cenário.** A entrada `cenario_cambio` aceita `referencia` (o nível de 2025, R$ 5,59 por US$, constante), `valorizado` (4,22, a média desde
1999), `desvalorizado` (6,26, a de 2002) ou um número. História, regras testadas e níveis em `docs/estimacao/cambio.md`. A referência é constante porque o último nível erra
menos até cinco anos à frente; em dez anos a média ganha, e 2025 é um ano de real fraco. O PIB é o mesmo nos três.

O câmbio move a paridade dos derivados, o gás e o GLP em reais, o combustível das térmicas e a parte importada do investimento em solar (57%), eólica (35%) e bateria
(60%) (`rfm.md`, nota c). Não move: o diesel, que não responde ao preço (TDM-8); a produção de petróleo e o custo dela; o gás e as baterias dos leilões, com receita em
reais; o preço de longo prazo do etanol, que na prática segue o açúcar, em dólar; nem o PIB. E o cenário de Brent não muda com ele, embora os dois costumem andar juntos.

| | 2035: referência | valorizado | desvalorizado | 2050: referência | valorizado | desvalorizado |
|---|---:|---:|---:|---:|---:|---:|
| gasolina C, bilhões de l | 38,0 | 44,0 | 35,1 | 28,7 | 31,6 | 27,4 |
| etanol, bilhões de l | 40,5 | 35,8 | 42,9 | 21,2 | 19,5 | 22,0 |
| geração distribuída, GW | 85 | 96 | 81 | 108 | 122 | 102 |
| tarifa residencial, R$/MWh | 771 | 754 | 778 | 748 | 741 | 752 |
| emissões, Mt | 457 | 463 | 452 | 449 | 455 | 446 |

## Resultados

| ano base = 1 | 2030 | 2035 | 2050 |
|---|---:|---:|---:|
| PIB, tendência (referência) | 1,07 | 1,14 | 1,24 |
| PIB, baixo | 1,04 | 1,08 | 1,09 |
| PIB, alto (PDE 2035, estendido) | 1,13 | 1,31 | 2,03 |

- O PIB da referência cresce 1,3% ao ano até 2035 e 0,6% depois, porque a população em idade ativa encolhe 0,6%
  ao ano de 2035 a 2050.
- Não há aumento da participação dos mais velhos no trabalho nem aceleração da produtividade. As duas coisas
  levariam o PIB para cima.

## Como refazer

```bash
python scripts/montar_base_macro.py       # IBGE, BCB e PIB das edições do PDE
python scripts/avaliar_macro.py           # teste retroativo (docs/estimacao/macro.md)
python scripts/calibrar_macro.py          # depois de calibrar_demandas.py
python scripts/calibrar_precos_referencia.py --rodada fase5
```
