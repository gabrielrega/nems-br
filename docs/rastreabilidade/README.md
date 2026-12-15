# Matriz de rastreabilidade

Sem um resultado de referência da EIA para o Brasil, a fidelidade do NEMS-BR ao NEMS é
provada pela rastreabilidade: cada equação da documentação da EIA aponta para a função que
a implementa e para o teste que a cobre. Adaptações ao Brasil são desvios deliberados e
ficam registradas com o motivo.

Um arquivo por módulo (`iem.md`, `tdm.md`, ...), com esta tabela:

| Equação (doc. EIA) | Descrição | Implementação | Teste | Situação |
| --- | --- | --- | --- | --- |
| IEM, eq. X.Y | ... | `nemsbr/iem/...:funcao` | `tests/...::teste` | igual / adaptada / não se aplica |

Para cada linha "adaptada" ou "não se aplica", uma nota abaixo da tabela explica o motivo.

Fonte do IEM: [International Energy Module, documentação da EIA](https://www.eia.gov/analysis/pdfpages/m071index.php).
