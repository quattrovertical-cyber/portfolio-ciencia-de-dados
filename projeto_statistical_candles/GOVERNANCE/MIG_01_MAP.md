# MIG-01.7 — mapa físico v1 para aceite

Proposta sem efeito físico. Base GitHub 1a7bb33, clone c9d33e5, inventário 20261215T153647Z e [proteção 01.4](CHECKPOINTS/INDEX.md). O clone ainda precisa incorporar o delta documental. A autenticação HTTPS do terminal retornou SEC_E_NO_CREDENTIALS. Publicação pelo conector. Nenhuma mudança de segurança.

## Identidade e reprodução

Em %TEMP%/SC_MAP_01_7_seq1crxn/ no computador do pesquisador, separados da cópia 01.4, dois Parquet gerados e relidos. Antes da transferência, após reconciliação e proteção, preservar estes controles em statistical_candles/artifacts/governance/MIG_01/map_v1/ e conferir hashes. Se ausentes, reconstruir e reconciliar antes de agir.

- map.parquet SHA-256 a52197ce7453cf43ee5dafe4ca3461586af5ec70547ebc7c65563344c12aaf62. 12.618 origens únicas. path e destination relativos à raiz do projeto, action, git_class, bytes e sha256 da captura local, issue e publication adicional. Para os três documentos exclusivos do remoto, identidade pela versão Git. Documentos divergentes usam o conteúdo reconciliado, nunca restaurar a versão antiga por cima.
- references.parquet SHA-256 2e9c61a77b23244709454e463c9a951cd0d83aee5a47fcd432d0ab33fa2b9f8a. Triagem lexical local de 454 linhas em 82 arquivos, incluindo referências históricas e falsos positivos. Atualizar após sincronizar.

Aplicar às linhas do manifesto 01.4 na ordem de origem e acrescentar GOVERNANCE/MIG_01_LEGACY.md, testes_e_validacoes/REPRODUCTION.md e testes_e_validacoes/SCIENTIFIC_CONCLUSIONS.md, nessa ordem. Documentos de controle posteriores, inclusive este, ficam no lugar. S = statistical_candles/, L = testes_e_validacoes/, E = experiments/exploratory/. Preservar sufixos relativos, salvo abreviação abaixo.

| Origem | Destino | Arquivos |
|---|---|---:|
| S/data/raw/ | S/artifacts/raw/ | 2 |
| S/data/processed/ | S/artifacts/processed/ | 12 |
| S/data/features/ | S/artifacts/features/ | 20 |
| S/data/analysis/ | S/artifacts/analysis/ | 1 |
| S/data/predictive/ | S/artifacts/predictive/ | 9730 |
| L/statistical_candles/data/ | S/artifacts/exploratory/ | 2688 |
| L/statistical_candles/src/ | E/src/ | 37 |
| L/EXPERIMENTS/ | E/documentation/ | 4 |
| L/README.md, REPRODUCTION.md e SCIENTIFIC_CONCLUSIONS.md | E/ com mesmos nomes | 3 |
| Demais | Sem mudança | 121 |

Os 121 abrangem 60 versionados inclusive matriz remota, 60 ignorados (ambiente e caches) e inventário local. Manter código integrado, governança, configurações e autorização histórica. Não criar extratores ou testes nesta etapa. Manter os 37 códigos isolados, inclusive validadores. Logs, falhas, estados de recuperação e manifestos seguem o ramo original. Preservar os três part-b.parquet de corrupção simulada como bytes, sem exigir leitura tabular bem-sucedida.

## Restrições e índice

12.453 arquivos de dados, 24.283.952.568 bytes. 9.063 permanecem fora do índice (local), 3.390 saem apenas do índice antigo (local_untrack). 44 renomeações versionadas (rename). Preservar também como publicação 62 report.json ou report.parquet rastreados, 528.995 bytes, 47 preditivos e 15 históricos. Conferir conteúdo e identidade antes de republicar. Demais evidências integrais locais, sínteses retrospectivas em unidade posterior. Sem novos relatórios de campanha.

No caminho absoluto atual (raiz de 102 caracteres), 941 origens com pelo menos 260 caracteres, máximo 332. Na projeção direta 637 destinos principais atingiriam 260. Limite de projeto proposto de 240 para reservar margem. Se o destino alterado exceder 240, usar seus três primeiros componentes, /_p/ e os primeiros 24 hexadecimais do SHA-256 do destino relativo completo antes de abreviar (UTF-8, barras /, caixa original), seguidos da extensão final. 1.353 históricos, 562 preditivos e oito publicações abreviados. Mapa obrigatório para resolução inversa. Nenhuma colisão casefold, conflito arquivo/diretório ou destino novo já ocupado na inspeção. Máximo final 240. Verificar também nomes temporários curtos no lote.

Livre observado 140.928.720.896 bytes. Sem links simbólicos ou junções detectados. os.access indicou escrita nas raízes do projeto, S, S/artifacts e L. Não comprova ACL efetiva, locks, criação nos destinos ou escrita em .git. Testar antes da transferência. Git check-ignore --no-index não excluiu os 106 caminhos de publicação e renomeação. Em 01.9 propor apenas /statistical_candles/artifacts/ no .gitignore do projeto e retirar somente as três regras LFS específicas de raw, features e targets em .gitattributes da raiz após conferir hidratação. Testar proteção positiva e negativa em 01.9. Nenhuma exclusão global por extensão.

## Dependências e retorno

Em 01.12 adaptar leitores, gravadores, caminhos relativos a __file__, imports, instruções, links e localizadores de GOVERNANCE e do legado. Resolver caminhos históricos pelo mapa, sem reescrever valores probatórios. Inspeção de nomes de colunas em 177 Parquet com manifest, report ou inventory no caminho encontrou file em 12. Não cobre todos os valores serializados, JSON ou caminhos dinâmicos. Validar o resolvedor nos dois sentidos e conferir especialmente as publicações abreviadas. Preservar localizadores Git históricos. Não executar o legado diretamente na nova raiz sem adaptar dependências.

01.4 no mesmo disco, manifesto ff4753821141a91a0dd915eba0430dc1060ac645b0efb5baad54178f0353375b reconferido, caminhos e tamanhos do snapshot conferidos, origens confrontadas com inventário e hashes quando horário divergiu ou faltou. A verificação integral de hashes e restauração 5/5 pertencem a 01.4. Sem garantia contra perda física ou limpeza de temporários.

Após aceite explícito, reconciliar diferenças antes de modificar o clone. Bloquear delta material. Seguir [01.9–12](MIG_01.md). Copiar por lote, conferir bytes, SHA-256 e leitura aplicável antes de confirmar. Em falha suspender, manter cópias, recuperar origens ausentes pelo mapa inverso com hash ou snapshot, sem sobrescrever divergências. Reverter apenas entradas afetadas do índice conforme árvore pré-lote, por commit compensatório se publicado. Preservar histórico, LFS e originais. Descartar somente a proteção temporária autorizada ao final validado.

## Publicações já existentes

| Origem | Publicação proposta |
|---|---|
| statistical_candles/data/predictive/pred02/20261213T195014Z_5b355a4f/report.json | statistical_candles/reports/pred02/20261213T195014Z_5b355a4f/report.json |
| statistical_candles/data/predictive/pred02r/20261213T205614Z_9b1512f9/report.json | statistical_candles/reports/pred02r/20261213T205614Z_9b1512f9/report.json |
| statistical_candles/data/predictive/pred03/20261213T195635Z_7c0c3014/report.json | statistical_candles/reports/pred03/20261213T195635Z_7c0c3014/report.json |
| statistical_candles/data/predictive/pred03r/20261213T210552Z_11a0be08/report.json | statistical_candles/reports/pred03r/20261213T210552Z_11a0be08/report.json |
| statistical_candles/data/predictive/pred04/20261213T200421Z_11b73cd0/report.json | statistical_candles/reports/pred04/20261213T200421Z_11b73cd0/report.json |
| statistical_candles/data/predictive/pred04_market/20261213T203247Z_a29d9af2/report.json | statistical_candles/reports/pred04_market/20261213T203247Z_a29d9af2/report.json |
| statistical_candles/data/predictive/pred04r/20261213T211923Z_667920f1/report.json | statistical_candles/reports/pred04r/20261213T211923Z_667920f1/report.json |
| statistical_candles/data/predictive/pred04r_market/20261213T213159Z_26c782e2/report.json | statistical_candles/reports/pred04r_market/20261213T213159Z_26c782e2/report.json |
| statistical_candles/data/predictive/pred05_1_benchmark/20261213T231337Z_2295537f/report.parquet | statistical_candles/reports/pred05_1_benchmark/20261213T231337Z_2295537f/report.parquet |
| statistical_candles/data/predictive/pred05_1_benchmark/20261213T231542Z_90cf60ee/report.parquet | statistical_candles/reports/pred05_1_benchmark/20261213T231542Z_90cf60ee/report.parquet |
| statistical_candles/data/predictive/pred05_1_benchmark/20261213T231915Z_047542ab/report.parquet | statistical_candles/reports/pred05_1_benchmark/20261213T231915Z_047542ab/report.parquet |
| statistical_candles/data/predictive/pred05_1_benchmark/20261213T231915Z_047542ab/snappy-b65536/report.parquet | statistical_candles/reports/pred05_1_benchmark/20261213T231915Z_047542ab/snappy-b65536/report.parquet |
| statistical_candles/data/predictive/pred05_1_benchmark/20261213T231915Z_047542ab/zstd1-b65536/report.parquet | statistical_candles/reports/pred05_1_benchmark/20261213T231915Z_047542ab/zstd1-b65536/report.parquet |
| statistical_candles/data/predictive/pred05_1_benchmark/20261213T231915Z_047542ab/zstd3-b131072/report.parquet | statistical_candles/reports/pred05_1_benchmark/20261213T231915Z_047542ab/zstd3-b131072/report.parquet |
| statistical_candles/data/predictive/pred05_1_benchmark/20261213T231915Z_047542ab/zstd3-b16384/report.parquet | statistical_candles/reports/pred05_1_benchmark/20261213T231915Z_047542ab/zstd3-b16384/report.parquet |
| statistical_candles/data/predictive/pred05_1_benchmark/20261213T231915Z_047542ab/zstd3-b65536/report.parquet | statistical_candles/reports/pred05_1_benchmark/20261213T231915Z_047542ab/zstd3-b65536/report.parquet |
| statistical_candles/data/predictive/pred05_1_calendar/20261214T114059Z_9a35cbf4/report.parquet | statistical_candles/reports/pred05_1_calendar/20261214T114059Z_9a35cbf4/report.parquet |
| statistical_candles/data/predictive/pred05_1_campaign_executor/20261215T000042Z_9d727a3e/attempt_3511d8f769b5497b836e6d5e520429d6/report.parquet | statistical_candles/reports/pred05_1_campaign_executor/20261215T000042Z_9d727a3e/attempt_3511d8f769b5497b836e6d5e520429d6/report.parquet |
| statistical_candles/data/predictive/pred05_1_campaign_executor/20261215T000042Z_9d727a3e/attempt_bedd761f7a624741abb97dd796a40d36/report.parquet | statistical_candles/reports/pred05_1_campaign_executor/20261215T000042Z_9d727a3e/attempt_bedd761f7a624741abb97dd796a40d36/report.parquet |
| statistical_candles/data/predictive/pred05_1_campaign_executor/20261215T000042Z_9d727a3e/attempt_f9bc6f4bb89249399d5bf6fa4a933db7/report.parquet | statistical_candles/reports/pred05_1_campaign_executor/20261215T000042Z_9d727a3e/attempt_f9bc6f4bb89249399d5bf6fa4a933db7/report.parquet |
| statistical_candles/data/predictive/pred05_1_campaign_executor/20261215T000042Z_9d727a3e/report.parquet | statistical_candles/reports/pred05_1_campaign_executor/20261215T000042Z_9d727a3e/report.parquet |
| statistical_candles/data/predictive/pred05_1_campaign_preflight/20261214T235612Z_a9588956/report.parquet | statistical_candles/reports/pred05_1_campaign_preflight/20261214T235612Z_a9588956/report.parquet |
| statistical_candles/data/predictive/pred05_1_diagnostics/20261215T001700Z_080dde8f/report.parquet | statistical_candles/reports/pred05_1_diagnostics/20261215T001700Z_080dde8f/report.parquet |
| statistical_candles/data/predictive/pred05_1_features/20261213T234553Z_9ab7e711/attempt-28cb7d21648d46a2a9fda9ef36314b60/report.parquet | statistical_candles/reports/pred05_1_features/20261213T234553Z_9ab7e711/attempt-28cb7d21648d46a2a9fda9ef36314b60/report.parquet |
| statistical_candles/data/predictive/pred05_1_features/20261213T234806Z_d237edf8/attempt-50d2e644ab5946278ea2df7418a0a733/report.parquet | statistical_candles/reports/pred05_1_features/20261213T234806Z_d237edf8/attempt-50d2e644ab5946278ea2df7418a0a733/report.parquet |
| statistical_candles/data/predictive/pred05_1_features_validation/20261213T233821Z_71ca9c9c/report.parquet | statistical_candles/reports/pred05_1_features_validation/20261213T233821Z_71ca9c9c/report.parquet |
| statistical_candles/data/predictive/pred05_1_fold_integration/20261214T233714Z_31b78c12/report.parquet | statistical_candles/reports/pred05_1_fold_integration/20261214T233714Z_31b78c12/report.parquet |
| statistical_candles/data/predictive/pred05_1_ingestion/20261213T232726Z_f3614e4a/attempt-5b53fa1723b94cd488693bb2dff3fdfa/report.parquet | statistical_candles/reports/pred05_1_ingestion/20261213T232726Z_f3614e4a/attempt-5b53fa1723b94cd488693bb2dff3fdfa/report.parquet |
| statistical_candles/data/predictive/pred05_1_integrated_campaign/20261215T002142Z_f1a862e1/attempt_915308e0013041d28f6e2180ce5b8661/report.parquet | statistical_candles/reports/pred05_1_integrated_campaign/_p/d50181c6c391fd9b10183621.parquet |
| statistical_candles/data/predictive/pred05_1_integrated_campaign/20261215T002142Z_f1a862e1/attempt_9fba3d3fc52c4f14bf2c517f5e8074cf/report.parquet | statistical_candles/reports/pred05_1_integrated_campaign/_p/3b33ae5a537e671aa06e9686.parquet |
| statistical_candles/data/predictive/pred05_1_integrated_campaign/20261215T002142Z_f1a862e1/attempt_d9a084c2593141dd987cf8f030a026b0/report.parquet | statistical_candles/reports/pred05_1_integrated_campaign/_p/b5bdc37db2ff1e6cb77a6402.parquet |
| statistical_candles/data/predictive/pred05_1_integrated_campaign/20261215T002142Z_f1a862e1/report.parquet | statistical_candles/reports/pred05_1_integrated_campaign/20261215T002142Z_f1a862e1/report.parquet |
| statistical_candles/data/predictive/pred05_1_learning_benchmark/20261214T202653Z_98d307ef/report.parquet | statistical_candles/reports/pred05_1_learning_benchmark/20261214T202653Z_98d307ef/report.parquet |
| statistical_candles/data/predictive/pred05_1_neural_validation/20261214T201622Z_a4b2cfde/report.parquet | statistical_candles/reports/pred05_1_neural_validation/20261214T201622Z_a4b2cfde/report.parquet |
| statistical_candles/data/predictive/pred05_1_orchestration/20261214T234915Z_88e020df/report.parquet | statistical_candles/reports/pred05_1_orchestration/20261214T234915Z_88e020df/report.parquet |
| statistical_candles/data/predictive/pred05_1_parallel_benchmark/20261214T212259Z_a5f6ee5a/report.parquet | statistical_candles/reports/pred05_1_parallel_benchmark/20261214T212259Z_a5f6ee5a/report.parquet |
| statistical_candles/data/predictive/pred05_1_planned_fold/20261215T000834Z_f85cc19b/report.parquet | statistical_candles/reports/pred05_1_planned_fold/20261215T000834Z_f85cc19b/report.parquet |
| statistical_candles/data/predictive/pred05_1_production_binding/20261215T002951Z_c48f4693/report.parquet | statistical_candles/reports/pred05_1_production_binding/20261215T002951Z_c48f4693/report.parquet |
| statistical_candles/data/predictive/pred05_1_production_gate/20261215T005453Z_da6ee602/report.parquet | statistical_candles/reports/pred05_1_production_gate/20261215T005453Z_da6ee602/report.parquet |
| statistical_candles/data/predictive/pred05_1_reader_validation/20261214T183142Z_c297b2b7/report.parquet | statistical_candles/reports/pred05_1_reader_validation/20261214T183142Z_c297b2b7/report.parquet |
| statistical_candles/data/predictive/pred05_1_readiness/20261215T004031Z_00a58029/report.parquet | statistical_candles/reports/pred05_1_readiness/20261215T004031Z_00a58029/report.parquet |
| statistical_candles/data/predictive/pred05_1_reference_validation/20261214T193824Z_fefcc363/report.parquet | statistical_candles/reports/pred05_1_reference_validation/20261214T193824Z_fefcc363/report.parquet |
| statistical_candles/data/predictive/pred05_1_reference_validation/20261214T193903Z_8df615bc/report.parquet | statistical_candles/reports/pred05_1_reference_validation/20261214T193903Z_8df615bc/report.parquet |
| statistical_candles/data/predictive/pred05_1_support/20261214T115735Z_97e2c577/attempt-d240ed2ed0c64988bfc3a6ac7498e17d/report.parquet | statistical_candles/reports/pred05_1_support/20261214T115735Z_97e2c577/attempt-d240ed2ed0c64988bfc3a6ac7498e17d/report.parquet |
| statistical_candles/data/predictive/pred05_1_targets/20261214T175006Z_44159240/attempt-42831600df4d4ceeb6bfab97d1ee6d92/report.parquet | statistical_candles/reports/pred05_1_targets/20261214T175006Z_44159240/attempt-42831600df4d4ceeb6bfab97d1ee6d92/report.parquet |
| statistical_candles/data/predictive/pred05_1_targets_validation/20261214T153113Z_703fded9/report.parquet | statistical_candles/reports/pred05_1_targets_validation/20261214T153113Z_703fded9/report.parquet |
| statistical_candles/data/predictive/pred05_publication_regression/20261215T020518Z_86af44df/report.parquet | statistical_candles/reports/pred05_publication_regression/20261215T020518Z_86af44df/report.parquet |
| testes_e_validacoes/statistical_candles/data/analysis/independent_reproduction/ba/20261213T170456Z_452cec8f/report.json | statistical_candles/reports/exploratory/analysis/independent_reproduction/ba/20261213T170456Z_452cec8f/report.json |
| testes_e_validacoes/statistical_candles/data/analysis/independent_reproduction/bm/20261213T164404Z_152eab0b/report.json | statistical_candles/reports/exploratory/analysis/independent_reproduction/bm/20261213T164404Z_152eab0b/report.json |
| testes_e_validacoes/statistical_candles/data/analysis/independent_reproduction/bm/20261213T164926Z_905546af/report.json | statistical_candles/reports/exploratory/analysis/independent_reproduction/bm/20261213T164926Z_905546af/report.json |
| testes_e_validacoes/statistical_candles/data/analysis/independent_reproduction/dt/20261213T173515Z_d3615a19/report.json | statistical_candles/reports/exploratory/analysis/independent_reproduction/dt/20261213T173515Z_d3615a19/report.json |
| testes_e_validacoes/statistical_candles/data/analysis/independent_reproduction/lt/20261213T175943Z_18cd1f27/report.json | statistical_candles/reports/exploratory/analysis/independent_reproduction/lt/20261213T175943Z_18cd1f27/report.json |
| testes_e_validacoes/statistical_candles/data/analysis/independent_reproduction/lt/20261213T180003Z_a415e2ea/report.json | statistical_candles/reports/exploratory/analysis/independent_reproduction/lt/20261213T180003Z_a415e2ea/report.json |
| testes_e_validacoes/statistical_candles/data/analysis/independent_reproduction/lt/20261213T180258Z_65a842d6/report.json | statistical_candles/reports/exploratory/analysis/independent_reproduction/lt/20261213T180258Z_65a842d6/report.json |
| testes_e_validacoes/statistical_candles/data/analysis/independent_reproduction/pr/20261213T171317Z_36b9b3f6/report.json | statistical_candles/reports/exploratory/analysis/independent_reproduction/pr/20261213T171317Z_36b9b3f6/report.json |
| testes_e_validacoes/statistical_candles/data/analysis/independent_reproduction/rv/41ceb93ebca1/report.json | statistical_candles/reports/exploratory/analysis/independent_reproduction/rv/41ceb93ebca1/report.json |
| testes_e_validacoes/statistical_candles/data/analysis/independent_reproduction/st/20261213T163238Z_e05042d3/report.json | statistical_candles/reports/exploratory/analysis/independent_reproduction/st/20261213T163238Z_e05042d3/report.json |
| testes_e_validacoes/statistical_candles/data/analysis/independent_reproduction/synthetic_tests/20261213T162134578708Z_609eb46c7ed24ae58f8a570c8fd1e8eb/report.json | statistical_candles/reports/exploratory/_p/284b8b4472e4c05d47575150.json |
| testes_e_validacoes/statistical_candles/data/analysis/independent_reproduction/synthetic_tests/20261213T162339508163Z_64a3337631594603b367a168f100a722/report.json | statistical_candles/reports/exploratory/_p/591f3d3431edcf7688898534.json |
| testes_e_validacoes/statistical_candles/data/analysis/independent_reproduction/synthetic_tests/20261213T162357002339Z_c19cf3d1a933425091d24fd752772186/report.json | statistical_candles/reports/exploratory/_p/5d2e0230ba1f9b7ff804fe40.json |
| testes_e_validacoes/statistical_candles/data/analysis/independent_reproduction/synthetic_tests/20261213T162414073075Z_f217c2b52b8e456485af7cc2888645a8/report.json | statistical_candles/reports/exploratory/_p/9a45c0dd44e7d4c92a5e4cb6.json |
| testes_e_validacoes/statistical_candles/data/analysis/independent_reproduction/synthetic_tests/20261213T162711815334Z_071245d663a3415aaffc1db2471ef90a/report.json | statistical_candles/reports/exploratory/_p/585425433f3ca3073108b0b3.json |
