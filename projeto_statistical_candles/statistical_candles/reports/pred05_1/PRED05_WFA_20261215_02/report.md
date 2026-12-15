# PRED05_WFA_20261215_02 - relat�rio compacto descritivo

## Escopo

Este relat�rio descreve a cobertura estrutural dos consolidados da rodada PRED-05.1. Ele n�o seleciona modelos, n�o calcula signific�ncia e n�o produz interpreta��o cient�fica.

Rodada PRED05_WFA_20261215_02, com 820 folds, modalidades rolling e anchored_cyclic, horizontes 5, 15, 30, 60 e 240 M1. A reconcilia��o de proveni�ncia foi feita contra o mapa MIG-01, SHA-256 a52197ce7453cf43ee5dafe4ca3461586af5ec70547ebc7c65563344c12aaf62.

## Consolidados

| Artefato | Linhas | Colunas | Bytes |
|---|---:|---:|---:|
| predictions | 5.457.232 | 333 | 10.924.348.471 |
| metrics | 6.002.400 | 10 | 28.661.867 |
| parameters | 7.201.240 | 4 | 76.952.311 |
| coherence | 615.000 | 12 | 6.223.922 |
| exposure | 1.771.200 | 12 | 8.808.797 |
| primary | 442.800 | 11 | 8.449.363 |
| paired | 36.900 | 11 | 1.328.649 |
| aggregate | 5.400 | 12 | 77.433 |
| paired_aggregate | 90 | 10 | 6.731 |
| loss_history | 82.000 | 3 | 1.483.910 |
| resources | 820 | 5 | 941.057 |
| support | 4.100 | 5 | 988.005 |

Total f�sico dos 12 consolidados, conforme cat�logo validado, 11.058.270.516 bytes.

## Dimens�es observadas

Os consolidados cobrem parti��es IS e OOS, tr�s modelos (conditional, neural, unconditional), seis tarefas principais e cinco horizontes. Os estratos observados s�o all, moving e zero_path. A tabela de m�tricas cont�m 29 identificadores de m�trica e n�veis de avalia��o distintos conforme a tarefa.

## Proveni�ncia e valida��o

Todos os 9.059 arquivos hist�ricos possuem destino can�nico com SHA-256 coincidente. Existem dois arquivos can�nicos adicionais da extens�o de or�amento, totalizando 3.129 bytes, sem correspondente na camada hist�rica da rodada. N�o foram encontrados mismatches ou arquivos hist�ricos sem destino.

O cat�logo e o resumo descritivo foram escritos e relidos em Parquet. Os artefatos integrais permanecem locais e ignorados pelo Git. Este relat�rio e a tabela compacta s�o os artefatos publicados para continuidade e revis�o web.

## Limites

- Os valores das m�tricas n�o foram ranqueados nem interpretados.
- As contagens de n s�o coberturas registradas pelos executores e podem envolver janelas sobrepostas.
- O cat�logo n�o constitui reprodu��o independente.
- A exist�ncia de previs�es, m�tricas ou recursos n�o comprova generaliza��o, causalidade ou utilidade operacional.
- A rodada foi produzida anteriormente. Esta unidade n�o executou treinamento nem reprocessamento.

