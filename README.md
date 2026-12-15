# NEMS-BR e WEPS

Reprodução do NEMS da EIA aplicada ao Brasil (NEMS-BR, nome provisório) e do WEPS, sobre um
núcleo comum em Python. Plano completo: documento "Plano de reprodução do NEMS e do WEPS".

O projeto não usa nenhum dado nem software pago.

**Situação: fase 1 (MVP).** O primeiro módulo do NEMS-BR, o IEM-BR, roda no modo de caso de
preço do IEM da EIA: o Brent vem do cenário escolhido e o modelo calcula o preço do petróleo
brasileiro exportado, o do petróleo importado, os preços FOB de 18 fluxos de derivados e o
saldo externo de petróleo e derivados até 2050, em US$ de 2025. Os volumes de comércio ainda
são espelho do ano base (ANP 2025), até as fases 2 a 4. O preço de importação é o FOB implícito
da ANP, não a paridade de importação. Detalhes: `docs/rastreabilidade/iem.md`.

## Versão on-line

A interface roda no navegador, sem instalar nada: https://gabrielrega.github.io/nems-br/

Ela usa o Shinylive (Shiny for Python sobre Pyodide), então o modelo roda no próprio
navegador. A primeira carga demora alguns segundos. Cenários salvos e rodadas ficam só na
aba aberta e somem ao recarregar. O site é atualizado a cada push no `main`
(`.github/workflows/pages.yml`); para montar localmente:

```bash
pip install shinylive
python scripts/montar_pages.py
python -m http.server -d site 8008
```

## Como usar

```bash
pip install -e ".[dev]"

pytest -q                                              # testes
nems rodar config/rodadas/mvp_fase1.yaml              # rodada do MVP
nems rodar config/rodadas/mvp_fase1.yaml --entrada cenario_brent=alto
nems brent gerar meu_cenario --nivel-longo-prazo 85    # novo cenário sintético
nems interface                                         # interface em http://127.0.0.1:8000
```

## Estrutura

```
config/
  dimensoes.yaml        regiões (macrorregiões IBGE e subsistemas do SIN) e setores
  variaveis.yaml        registro de variáveis do barramento (unidade, regiões, setores)
  rodadas/*.yaml        configurações de rodada (anos, ordem dos módulos, convergência)
contratos/*.yaml        contrato de cada módulo: o que lê, o que grava, tipo e parâmetros
dados/entradas/brent/   cenários de Brent (Parquet + metadados em YAML)
src/nucleo/             barramento, contratos, integrador, espelho, rodada, CLI
src/nemsbr/             modelo nacional: entradas, dados da base Brasil e IEM-BR
src/interface/          interface em Shiny for Python
docs/rastreabilidade/   matriz equação da EIA -> código -> teste
rodadas/                saída de cada rodada (fora do git)
```

## Como o núcleo funciona

- **Barramento de estado** (`nucleo/barramento.py`): tabela longa
  `(variavel, regiao, setor, ano, valor)`, gravada em Parquet. Guarda também o histórico de
  todas as iterações.
- **Contratos** (`contratos/*.yaml`): cada módulo declara o que lê e o que grava. O núcleo
  recusa leitura não declarada, leitura de ano futuro e saída fora do contrato (variável
  não declarada, região ou setor não permitido, NaN, linha duplicada).
- **Tipos de módulo:** `espelho` (devolve uma trajetória de referência), `real` (método do
  NEMS ou do WEPS) e `nativo` (o que a EIA não tem, como a hidrologia).
- **Integrador** (`nucleo/integrador.py`): Gauss-Seidel ano a ano, com relaxação por
  variável. A convergência é medida no resíduo bruto do ponto fixo (antes da relaxação),
  com tolerância padrão de 0,1%.
- **Rodada** (`nucleo/rodada.py`): cada rodada grava `estado.parquet`, `historico.parquet`,
  `convergencia.parquet` e `manifesto.yaml` (configuração, entradas, hashes dos arquivos e
  commit do código).

## Brent

Os cenários de Brent são sintéticos, gerados por código (AR(1) no log do preço em torno de
um nível de longo prazo, com semente fixa e choques opcionais). **Não são projeção de
preço.** O Brent entra no barramento por um módulo espelho (`contratos/brent.yaml`), que
ocupa o lugar do futuro modelo de Brent. Os cenários `referencia`, `alto` e `baixo` já vêm
gerados.

## Base Brasil

`python scripts/montar_base_brasil.py` baixa as fontes oficiais e grava `dados/base/`:

- **BEN 2026 (EPE), ano base 2025:** balanços consolidados de 1970 a 2025, em 10³ tep, com
  28 fontes e 47 contas. No barramento, cada fonte é uma variável (`ben_<fonte>`) e cada conta
  é um setor.
- **Comércio exterior (ANP):** importação e exportação de petróleo e de 16 derivados, 2000 a
  2025, em mil bbl/d, com preço implícito em US$/bbl.
- **Brent histórico (EIA):** média anual do spot, 1987 a 2025.

`dados/base/fontes.yaml` registra URL, edição, data e SHA-256 de cada arquivo baixado. Os
arquivos `config/dimensoes_base.yaml` e `config/variaveis_base.yaml` são gerados pelo script.

**Portão da fase 0 (cumprido):** `config/rodadas/fase0_ben.yaml` carrega o BEN de 1970 a 2025 no
barramento, e o teste `test_portao_fase0_ben_refeito_a_partir_do_barramento` confere que o
balanço sai do barramento célula a célula igual ao arquivo da EPE e que as identidades
contábeis fecham. A única exceção é o alcatrão de 1970 a 1972, que já vem inconsistente no
arquivo da EPE e está registrado em `nemsbr/dados/ben.py`.

## Regiões

Cada UF pertence a uma macrorregião do IBGE (API de localidades do IBGE) e a um subsistema do
SIN: o subsistema onde está a maior parte da sua capacidade instalada ativa no cadastro do ONS.
Acre e Distrito Federal, sem usina no cadastro, ficam no Sudeste/Centro-Oeste. Somar de UF
para macrorregião ou subsistema é exato. Passar de subsistema para macrorregião, ou o
contrário, exige um peso por UF, dado explicitamente (por exemplo, consumo de eletricidade
por UF do BEN).

## IEM-BR (fase 1)

```bash
python scripts/calibrar_iem_br.py   # recalibra com a ANP e o Brent da EIA (ano base 2025)
```

Gera `dados/parametros/iem_br.yaml` (razão preço/Brent de cada fluxo em 2025, com média e
faixa de 2016–2025 ao lado), o espelho de volumes e `config/variaveis_iem.yaml`. Os parâmetros
do IEM da EIA (elasticidades, razão do pesado ácido, oferta mundial de referência) estão em
`dados/parametros/iem_eia_aeo2025.yaml`.

Portão da fase 1 (`tests/test_iem_br.py`): rodando 2025 com o Brent histórico, os saldos de
petróleo, de derivados e total ficam dentro de 1% da ANP, e cada fluxo dentro de 3%.

## Pendências da fase 0

- [x] Base Brasil: BEN, comércio exterior da ANP e Brent histórico.
- [x] Portão da fase 0: BEN refeito a partir do barramento.
- [x] Lista de setores: as 47 contas do BEN (`config/dimensoes_base.yaml`).
- [x] Equações do IEM na matriz de rastreabilidade, conferidas com o PDF da EIA
      (`docs/rastreabilidade/iem.md`).
- [x] Pacote do WEPS do IEO2023 e leitura do restart (`docs/weps.md`, `src/weps/restart.py`).
- [x] Mapeamento entre subsistemas do SIN e macrorregiões do IBGE, por UF
      (`config/dimensoes_uf.yaml`, gerado por `scripts/gerar_mapeamento_uf.py`; funções em
      `src/nucleo/regioes.py`).
