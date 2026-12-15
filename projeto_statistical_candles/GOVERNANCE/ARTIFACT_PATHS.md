# Caminhos e reprodução após MIG-01

O [mapa físico](MIG_01_MAP.md) registra as origens históricas. Caminhos relativos à raiz do projeto. Em um clone novo, código e relatórios ficam disponíveis, mas o acervo de dados e o mapa Parquet integral dependem do computador do pesquisador. Não criar arquivos vazios para simular entradas.

- Implementação ativa em statistical_candles/src/. O pipeline usa statistical_candles/artifacts/ para dados, inclusive a análise integrada em analysis/. Não executar treinamentos para verificar caminhos.
- [Resultados compactos](../statistical_candles/reports/) preservam 62 relatórios históricos. Consultar a coluna de publicação do mapa para tentativas e nomes abreviados. Os demais links de dados em revisão fixa identificam evidência histórica. Um ponteiro LFS exige acesso ao objeto correspondente.
- [Exploração encerrada](../experiments/exploratory/README.md) com fontes em src/ e documentação em documentation/. Os 37 códigos mantêm sua versão histórica. Para reprodução usar a [orientação da etapa](../experiments/exploratory/REPRODUCTION.md) e reconstruir a estrutura antiga em ambiente isolado. Não importar o legado no pipeline.
- Caminhos data/ em relatórios históricos, manifestos, registros de validação e exemplos antigos identificam a estrutura de origem. Preservar esses bytes e as identidades de código anteriores. Não reautorizar uma execução com base em hashes de outra versão. Os hashes de código mudam com as adaptações de caminho. Qualquer retomada futura exige revisão dos controles de identidade.

## Localizar uma evidência

No ambiente do projeto, a partir de projeto_statistical_candles, com PyArrow disponível, consultar o [localizador](../statistical_candles/src/statistical_candles/artifact_paths.py).

```powershell
python -B statistical_candles/src/statistical_candles/artifact_paths.py data/processed/m1.parquet
```

A consulta lê statistical_candles/artifacts/governance/MIG_01/map_v1/map.parquet após conferir seu SHA-256. Aceita origem, caminho lógico, destino abreviado ou publicação. Para exploração usar a origem completa iniciada por testes_e_validacoes/statistical_candles/data/. Para referências relativas a uma rodada, reconstruir primeiro o caminho de origem a partir do diretório histórico do manifesto. A saída descreve a identidade da captura, sem comprovar o conteúdo atual. Para validar bytes, comparar o SHA-256 do arquivo físico com o registro.

Para novos leitores de artefatos históricos usar resolve(nome) antes de abrir cada arquivo. Não descobrir uma rodada por varredura do diretório lógico. Há 1.915 destinos físicos abreviados e oito publicações abreviadas. O catálogo cobre apenas o conjunto migrado. Não redirecionar saídas novas ao catálogo. Tentativas antigas, checkpoints e consolidados são imutáveis. Um executor antigo não deve retomar uma rodada abreviada diretamente.

## Proteção

Os originais físicos em statistical_candles/data/ e testes_e_validacoes/ continuam fora do índice por decisão de preservação. Não usar git clean, adição global ou restauração indiscriminada. Reservar o ignore do projeto para statistical_candles/artifacts/. Usar somente caminhos explícitos para publicar código e sínteses. A [política](PORTFOLIO.md) e o [cursor](PROJECT_STATE.md) regem novas atividades.
