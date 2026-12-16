# Rastreabilidade do WEPS, etapa W1: edifícios e convergência

**Fonte:** pacote público do WEPS do IEO2023 (`WEPS_IEO23_code_for_public_release_final.zip`,
SHA-256 `dc34fd80…7feb36c`), baixado por `scripts/weps_baixar.py` para `build/weps`, fora do
repositório; documentação da EIA: *WEPS Overview* (2023), *Residential Module* (2023),
*Commercial Module* (2023), *Global Activity Module* (2023) e *Convergence Module* (2020). As
referências de linha abaixo são dos arquivos do pacote.

## O que a W1 cobre

O WEPS roda os módulos em sequência sobre uma base comum (o *restart*) e repete as iterações
até o Convergence Module dar o sistema por convergido. A W1 monta essa estrutura sobre o
núcleo comum:

- **Restart → barramento:** as variáveis do restart convergido do caso de referência do
  IEO2023 viram linhas do barramento, nas 16 regiões do WEPS (`src/weps/restart.py`,
  `scripts/weps_importar.py`).
- **GLAM com PIB exógeno:** o Global Activity Module é o modelo da Oxford Economics, que é
  pago. Na W1 ele é um espelho: PIB, população, renda disponível e produção bruta por setor
  vêm do restart. O próprio IEO2023 rodou com o módulo macro desligado
  (`RunConfig/runconfig.IEO.xlsx`, aba RunModels: `macro = 0`).
- **Módulos reais:** residencial e comercial, portados de `models/residential/residential.py`
  e `models/commercial/commercial.py`, que são Python no original.
- **Preços:** espelho do restart até a oferta (W2, W3) existir.
- **Convergência:** o critério do WEPS (GPA) portado, usado no portão do ponto fixo.

## Matriz

| Nº | Equação no NEMS-BR (WEPS) | Origem | Status | Implementação | Teste |
|---|---|---|---|---|---|
| EDF-1 | Q[r,f,t] = Q[r,f,2021] · A · P · E · M; Q de 2021 é o histórico (`qh`) | residential.py:239, 34; commercial.py:236, 34 | porte | `EdificiosWEPS.rodar` | `test_edificios_segue_a_equacao_dinamica` |
| EDF-2 | ln A_t = α · ln(X_t / X_2021) + λ · ln A_{t−1}; X = renda disponível per capita (residencial) ou produção bruta dos serviços (comercial); α e λ por região e combustível, com o multiplicador da elasticidade no comercial | residential.py:84, 188; commercial.py:85, 185 | porte | `EdificiosWEPS._indice` | idem |
| EDF-3 | ln P_t = β · ln(p_t / p_2021) + λ · ln P_{t−1}, com p = p + a do restart; preço de calor zero nos EUA vira 1 | residential.py:118, 123, 155; commercial.py:115, 120, 152 | porte | idem | idem |
| EDF-4 | E_t = 1 + (t − 2021)/(2050 − 2021) · ((1 + g)^29 − 1) | residential.py:137; commercial.py:134 | porte | `EdificiosWEPS.rodar` | idem |
| EDF-5 | Multiplicadores M; biomassa e solar a −0,5% e +0,8% ao ano; valores < 0,0001 viram zero; no comercial, a gasolina histórica zero do BRZ, JPN, SKO, CHI, IND, EUR e RUS é preenchida pela participação comercial de outra região | residential.py:271, 227, 472; commercial.py:268, 224, 470, 49 | porte | `EdificiosWEPS.rodar`, `restart.historico_edificios` | idem |
| CONV-1 | Nota por valor = min(4, max(0, 5 − \|x/x' − 1\| / tolerância)), com piso de 2 trilhões de Btu | wepsmain.py:166 | porte | `convergencia.notas` | `test_nota_segue_a_documentacao`, `test_piso_de_quantidade_ignora_valores_pequenos` |
| CONV-2 | GPA por região e ano: média das notas das séries com tolerância < 1 e sem variação ≥ 100% | wepsmain.py:208 | porte | `convergencia.gpa_regional` | `test_media_regional_ignora_tolerancia_1_e_series_com_salto` |
| CONV-3 | Convergido quando o GPA passa de 3,5 em todas as regiões, nos anos de 3 em 3 desde 2021 | wepsmain.py:26, 261 | porte | `convergencia.convergiu` | `test_anos_de_checagem_de_3_em_3` |
| CONV-4 | Sem convergência, preço novo = média do preço antes e depois da iteração | wepsmain.py:307 (ConvergenceMethod 1) | a fazer (W2) | relaxação de 0,5 nos preços do integrador | — |

## Notas

**Integrador.** O WEPS itera o horizonte inteiro a cada passada; o núcleo comum itera ano a
ano. No ponto fixo as duas formas dão o mesmo resultado. Como os coeficientes de defasagem
são zero em todas as regiões e combustíveis do IEO2023, cada ano só depende das entradas do
próprio ano. A recursão (EDF-2, EDF-3) está implementada para defasagens não nulas.

**Fora da W1.** O caso de preço alto do petróleo (`calculate_differences`, residential.py:288)
e a troca dos valores dos EUA pelos do AEO (`AEOoverwrite.py`) não entram: a W1 é o caso de
referência, e os EUA ganham o tratamento próprio na W3.

**Ponto fixo.** Ver `docs/comparacao/weps_ponto_fixo.md`: o critério do WEPS é atendido em
todas as regiões, e 97,8% das células ficam dentro de 0,5%. As exceções (óleo combustível
comercial, eletricidade da África, gás comercial da Índia) vêm de preços que mudaram depois
dos módulos de demanda na última iteração do IEO2023, dentro da tolerância de 2% do WEPS.
