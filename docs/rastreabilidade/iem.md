# Rastreabilidade do IEM (International Energy Module)

**Fonte do método:** código do IEM no NEMS da EIA, versão AEO2025
(`source/world.f` no repositório [EIAgov/NEMS](https://github.com/EIAgov/NEMS), commit `1bfbb2af`),
e o arquivo de parâmetros `input/iem/intallin.xml` (SHA-256 `ff2df044…d93d8`).
A lista foi conferida com a documentação em PDF da EIA
([IEM, AEO2025, agosto de 2025](https://www.eia.gov/outlooks/aeo/nems/documentation/international/pdf/IEM_AEO2025.pdf));
as diferenças estão na seção "Conferência com a documentação". Onde código e documentação
divergem, a referência é o código, que é o que de fato roda no AEO.

Nenhum trecho do código nem dos dados da EIA é copiado para este repositório: só as
fórmulas, a referência de linha e os valores de parâmetros necessários.

## Como o IEM funciona no NEMS

O IEM liga os EUA ao mercado mundial de petróleo. Ele não é um modelo do mundo: parte de
uma trajetória de referência (preço do Brent e oferta mundial de líquidos tipo petróleo) e
de elasticidades constantes, e calcula quanto o preço mundial se move quando a produção
e as importações líquidas dos EUA se afastam da referência. Depois transforma esse preço em
curvas de oferta e demanda em degraus, que o módulo de refino (LFMM) usa no seu problema
linear para decidir importações e exportações.

Pontos que o código mostra e que a documentação não deixa claros:

1. **Dois modos.** Com `INTLFDBK = 0` (casos de preço), o preço é exógeno: o IEM só monta as
   curvas em torno da trajetória de entrada. Com `INTLFDBK = 1`, o preço responde aos desvios
   dos EUA (equações IEM-1 a IEM-4).
2. **Na rodada normal, o Brent de saída não é atualizado pelo preço de equilíbrio.** As linhas
   que fariam isso (1071–1072) estão dentro de um bloco de depuração desligado (`iFlag = 2`).
   O preço de partida vem da entrada.
3. **Elasticidades constantes:** oferta 0,25 e demanda −0,25 em todos os anos de 2008 a 2071.
4. **Degraus das curvas:** 14 degraus com pontos de quebra −1; −0,8; −0,4; −0,2; −0,1; −0,05;
   −0,03; −0,015; 0,015; 0,03; 0,05; 0,1; 0,2; 0,4; 0,8 (fração do preço de equilíbrio).
5. **Ajustes fixos no código:** +1,25 na elasticidade de condensado e de petróleos pesados;
   −1,25 no denominador do ajuste de preço de petróleos leves exportados; repasse de 0,96 do
   Brent para os preços de derivados; ±0,15 nas elasticidades de derivados; fatores 0,25 e
   0,15 para descontar exportações de petróleo das exportações de derivados.
6. **Possível erro no original:** a quantidade do grupo pesado é calculada como `Q(5) + Q(5)`
   (linha 1271), quando o esperado seria `Q(5) + Q(6)`. Reproduzimos a intenção (`Q(5) + Q(6)`)
   e registramos o desvio.

## Notação

- `P_ref(t)`, `Q_ref(t)`: preço do Brent e oferta mundial de líquidos tipo petróleo na trajetória
  de referência (mil bbl/d).
- `e_s`, `e_d`: elasticidades de oferta e de demanda mundiais (0,25 e −0,25 no AEO2025).
- `ΔS(t)`: desvio da produção do país em relação à referência.
- `ΔD(t)`: desvio das importações líquidas do país (petróleo e derivados) em relação à referência.
- `b_k`: pontos de quebra dos degraus, k = 1…15.

## Matriz

Situação: **igual** (mesma fórmula, mudam só os dados), **adaptada** (fórmula muda para o
Brasil, com o motivo nas notas), **não se aplica**. Fase: quando entra no NEMS-BR.

| Eq. | Descrição | Fórmula | No código da EIA (`world.f`) | Situação | Fase | Implementação | Teste |
| --- | --- | --- | --- | --- | --- | --- | --- |
| IEM-1 | Desvio da produção do país | `ΔS = Q_prod − Q_prod_ref` | 1016–1026 | adaptada (a) | 3 | | |
| IEM-2 | Desvio das importações líquidas | `ΔD = (M_petróleo − M_petróleo_ref) + (M_derivados − M_derivados_ref)` | 1035 | adaptada (a) | 3 | | |
| IEM-3 | Preço mundial de equilíbrio | `P* = P_ref · exp( ln[(Q_ref + ΔS)/(Q_ref + ΔD)] / (e_d − e_s) )` | 1042 | igual | 3 | | |
| IEM-4 | Quantidade mundial de equilíbrio | `Q* = (Q_ref + ΔS) · (P*/P_ref)^e_s` | 1043 | igual | 3 | | |
| IEM-5 | Caso de preço (preço exógeno) | `P* = P_ref`, `Q* = Q_ref` | 1049–1052 | igual | **1** | `contratos/iem_br.yaml` (Brent do cenário) | `test_portao_fase1_*` |
| IEM-6 | Preço do petróleo pesado ácido | `P_hs = P* · r_hs` | 1054 | adaptada (b) | **1** | `nemsbr.iem.modulo.preco_pesado_acido` | `test_coeficiente_tipo_reproduz_a_razao` |
| IEM-7 | Degraus da curva mundial de oferta | `P_k = P*·(2 + b_k + b_{k+1})/2`, `Q_k = Q*·[(1+b_{k+1})^e_s − (1+b_k)^e_s]` | 1129–1140 | igual | 3 | | |
| IEM-8 | Preço por tipo de petróleo | `P_c = (P_hs − a_c·P*)/(1 − a_c)` | 1159–1166 | adaptada (b) | **1** | `preco_tipo_petroleo`; `a` em `calibracao.coeficiente_tipo` | `test_coeficiente_tipo_reproduz_a_razao` |
| IEM-9 | Oferta externa por tipo de petróleo | `Q_c = Q*·s_c − Q_prod,c` | 1226–1243 | adaptada (c) | 3 | | |
| IEM-10 | Ajuste de preço por exportação de petróleo | `P_c ← P_c · exp( ln[(Q_g + X_c)/Q_g] / (e_d − e_s − δ_c) )`, δ = 1,25 para leves | 1269–1330 | adaptada (d) | **1** | `ajuste_exportacao` (sobre o desvio ΔX, nota d) | `test_ajuste_de_exportacao_*` |
| IEM-11 | Degraus da oferta externa por tipo | como IEM-7, com `e_s + 1,25` para condensado e pesados; preço como diferencial ao Brent | 1341–1451 | igual | 3 | | |
| IEM-12 | Demanda externa por tipo de petróleo | `D_c = Q_c − compras_c + exportações_c`, preço `P_c` | 1502–1720 | adaptada (c) | 3 | | |
| IEM-13 | Curva de demanda de exportação de derivados | preço-base `p_exp + 0,96·(Brent − Brent_ref)`, degraus `(1 − b_k)`, elasticidade `e_d − 0,15` | 1781–1893 | adaptada (e) | **1** | `IEMBR.rodar`: só o preço-base, `k·Brent` (nota e) | `test_portao_fase1_valor_por_fluxo` |
| IEM-14 | Curva de oferta de importação de derivados | preço-base `p_imp + 0,96·(Brent − Brent_ref)`, degraus `(1 + b_k)`, elasticidade `e_s + 0,15` | 1945–1993 | adaptada (e) | **1** | `IEMBR.rodar`: só o preço-base, `k·Brent` (nota e) | `test_portao_fase1_valor_por_fluxo` |
| IEM-15 | Demanda de derivados do Caribe e do Canadá Atlântico | como IEM-13, com `e_d` | 2129–2185 | não se aplica (f) | — | | |
| IEM-16 | Conversão para dólares constantes | divisão pelo deflator do PIB dos EUA (base 1987) | 1143–1145 e outras | adaptada (g) | **1** | US$ de 2025 (ano base); cenários de Brent na mesma unidade | — |
| IEM-17 | Anos além do horizonte | repete o último ano | 1110–1115 e outras | igual | **1** | parâmetros da EIA até 2050; rodada recusa anos sem parâmetro | — |
| IEM-18 | Saldo externo (importações e exportações) | no NEMS sai do LP do refino (LFMM), não do IEM | — | adaptada (h) | **1** | `nemsbr.iem.saldo.SaldoExterno` (volumes do espelho) | `test_portao_fase1_saldos_do_ano_base_contra_a_anp` |

## Notas

- **(a)** No NEMS, o país do modelo são os EUA. No NEMS-BR, `ΔS` e `ΔD` medem os desvios do
  Brasil: produção do módulo de E&P e importações líquidas do refino, contra a referência do
  PDE 2035. Enquanto esses módulos forem espelhos, os desvios são zero e o preço fica igual à
  referência; por isso a retroalimentação entra só na fase 3.
- **(b)** `r_hs` e `a_c` passam a descrever os tipos de petróleo relevantes para o Brasil
  (correntes do pré-sal e do pós-sal, importados), com diferenciais ao Brent calibrados com
  dados de preços e exportações da ANP.
- **(c)** No NEMS, "oferta externa" é o petróleo disponível para as refinarias dos EUA. No
  NEMS-BR, a mesma lógica descreve o petróleo importado pelas refinarias brasileiras e a
  demanda externa pelo petróleo brasileiro.
- **(d)** O Brasil exporta boa parte da produção; o ajuste de preço por exportação vale para
  as correntes exportadas. Corrige o possível erro `Q(5) + Q(5)` do original.
- **(e)** O preço-base dos derivados passa a ser a paridade de importação no Brasil (preço
  internacional mais frete e custos de internação). O repasse de 0,96 do Brent e os ajustes de
  ±0,15 nas elasticidades ficam como estão até haver dado para recalibrar.
- **(f)** Mercados vizinhos específicos dos EUA. Um análogo para o Brasil (países vizinhos)
  pode entrar depois, se fizer diferença.
- **(g)** Deflator e unidade do NEMS-BR: a definir (dólares constantes de um ano base; a
  conversão para reais depende de uma trajetória de câmbio, que é outra entrada).
- **(h)** Enquanto o refino (fase 3) não existe, o saldo externo do MVP sai de uma identidade
  contábil com as trajetórias-espelho: produção menos carga processada, para petróleo, e
  consumo menos produção das refinarias, para derivados. Na fase 3, passa a sair do LP do
  refino, como no NEMS.

## Conferência com a documentação

| Ponto | Documentação (PDF) | Código (`world.f` e `intallin.xml`) | Adotado no NEMS-BR |
| --- | --- | --- | --- |
| Preço de equilíbrio (IEM-3) | Seção "Key computations": `P* = P0·exp(ln[(Q0+ΔQs)/(Q0+ΔQd)] / (εs − εd))`, que tem o sinal trocado em relação à relação (iii) do próprio texto. O Apêndice B traz a forma certa. | `ln[(Q_ref+ΔS)/(Q_ref+ΔD)] / (e_d − e_s)`, igual ao Apêndice B e à dedução | Código |
| Desvio da demanda (IEM-2) | Apêndice B: `ΔD = demanda mundial vista pelo refino − Q_ref` | Calcula isso e logo depois sobrescreve com o desvio das importações líquidas dos EUA (petróleo e derivados), linha 1035 | Código (importações líquidas do Brasil) |
| Elasticidades | Oferta entre 0,25 e 1,50; demanda estimada a partir dos casos de preço do AEO anterior (−0,11 em 2008) | 0,25 e −0,25 constantes, 2008–2071 | Parâmetros do arquivo como ponto de partida; o método de estimação da documentação fica registrado para recalibrar |
| Preço por tipo de petróleo (IEM-8) | Razão histórica `r` com a mesma fórmula `P = (P_hs − r·P_Brent)/(1 − r)`; valores de `r` (leve ácido −6,00; médio-médio ácido −2,00; médio ácido −1,10; pesado doce −0,40) | Mesmos valores em `Cr_Type_Coeff` | Igual; `r` recalibrado para correntes brasileiras |
| Degraus das curvas | Pontos de quebra 20% a 180% do preço central | Preço do degrau = ponto médio entre dois pontos de quebra | Código |
| Demanda externa por tipo (IEM-12) | Oferta externa menos compras dos EUA | Também soma as exportações dos EUA | Código |
| Unidades | Preços em dólares reais de 2024, quantidades em mil bbl/d | Converte para dólares de 1987 antes de passar ao refino | Unidade própria a definir (nota g) |
| Ajustes fixos (0,96; ±0,15; +1,25; 0,25 e 0,15 nas exportações) e preço de saída fixo na rodada normal | Não mencionados | Presentes | Reproduzidos e documentados aqui |

## O que entra no MVP (fase 1)

O IEM-BR do MVP roda no modo de caso de preço (IEM-5), que é exatamente o que a EIA faz nos
casos de preço alto e baixo do AEO: o Brent vem do cenário escolhido na interface. Com ele, o
módulo calcula:

1. os preços dos tipos de petróleo relevantes para o Brasil (IEM-6, IEM-8 e IEM-10);
2. as curvas de importação e de exportação de derivados, com a paridade de importação como
   preço-base (IEM-13 e IEM-14);
3. o saldo externo de petróleo e derivados por identidade contábil (IEM-18).

A retroalimentação do preço mundial (IEM-1 a IEM-4) e as curvas em degraus para o refino
(IEM-7, IEM-9, IEM-11 e IEM-12) entram na fase 3, junto com o E&P e o refino.

## Pendências

- Calibrar `r_hs`, `a_c` e os preços-base com dados da ANP. A base da fase 0 já tem o preço
  implícito das exportações brasileiras de petróleo (2000–2025): de US$ 2,76 a US$ 15,33/bbl
  abaixo do Brent, US$ 5,68 abaixo em 2025 (`dados/base/anp/`).
- Definir o deflator e a unidade monetária do NEMS-BR.


## Fase 1: o que foi implementado

- **Calibração** (`scripts/calibrar_iem_br.py` → `dados/parametros/iem_br.yaml`): razão
  `k = preço implícito ANP / Brent EIA` de cada fluxo em 2025 (ano base). Entram os 20 fluxos com
  pelo menos 1 mil bbl/d, que cobrem 99,91% do valor do comércio de 2025. A média e a faixa de
  2016–2025 ficam registradas ao lado. Petróleo exportado: `k` = 0,918 (faixa 0,79–0,93);
  importado: 1,064.
- **Unidade (IEM-16)**: US$ de 2025 por barril. Os cenários de Brent são lidos nessa unidade.
- **Preço dos derivados (nota e, complemento)**: o IEM da EIA usa preço-base + 0,96·(Brent −
  Brent de referência). O MVP usa a razão constante `k·Brent`, porque o repasse fixo daria preço
  negativo para produtos baratos, como o coque (`k` = 0,25), nos cenários de Brent baixo. As
  curvas em degraus (IEM-13 e IEM-14) só fazem sentido quando o refino escolhe quantidades
  (fase 3).
- **Ajuste por exportação (nota d, complemento)**: a calibração com preços realizados já contém o
  efeito das exportações de 2025, então só o desvio em relação a 2025 entra no IEM-10. Com os
  volumes no espelho do ano base, o desvio é zero.
- **Volumes**: espelho do ano base (`contratos/espelhos/comercio_exterior.yaml`), repetido até
  2050, até o E&P, o refino e as demandas existirem (fases 2 a 4).
- **Preço de importação**: é o preço FOB implícito da ANP, não a paridade de importação, que
  depende de frete e custos de internação ainda sem fonte gratuita escolhida.
- **Portão** (`tests/test_iem_br.py`): rodando 2025 com o Brent histórico (US$ 69,14), o saldo de
  petróleo, o de derivados e o total ficam dentro de 1% dos valores da ANP com todos os fluxos
  (diferenças medidas: total −0,02%; derivados +0,12%, pelos fluxos pequenos excluídos), e cada
  fluxo fica dentro de 3%.
