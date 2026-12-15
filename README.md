# NEMS-BR e WEPS

Reprodução do NEMS da EIA aplicada ao Brasil (NEMS-BR, nome provisório) e do WEPS, sobre um
núcleo comum em Python. Plano completo: documento "Plano de reprodução do NEMS e do WEPS".

O projeto não usa nenhum dado nem software pago.

**Situação: fase 0 (fundação).** O núcleo, a entrada de Brent e o esqueleto da interface
estão prontos e testados. Ainda não há módulo do NEMS-BR: o exemplo da fase 0 usa dois
módulos fictícios só para exercitar o núcleo.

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
nems rodar config/rodadas/exemplo_fase0.yaml           # rodada de exemplo
nems rodar config/rodadas/exemplo_fase0.yaml --entrada cenario_brent=alto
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
src/nemsbr/             módulos do modelo nacional (por enquanto: entradas e exemplo)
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

## Pendências da fase 0

- [ ] Base Brasil: BEN mais recente em Parquet, séries da ANP de comércio exterior e preços.
      O ambiente de desenvolvimento usado até aqui não acessa os sites da EPE, ANP e ONS;
      os arquivos precisam ser baixados à parte.
- [ ] Portão da fase 0: refazer o BEN a partir do barramento.
- [ ] Mapeamento entre subsistemas do SIN e macrorregiões do IBGE (`config/dimensoes.yaml`).
- [ ] Lista de setores do BEN em `config/dimensoes.yaml`.
- [x] Equações do IEM na matriz de rastreabilidade (`docs/rastreabilidade/iem.md`), a partir do código da EIA; falta conferir com o PDF da documentação.
- [ ] Pacote do WEPS do IEO2023 e leitura do restart dele.
