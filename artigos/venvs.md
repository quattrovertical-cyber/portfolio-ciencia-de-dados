markdown
# Por que usar ambientes virtuais? Um exemplo real na arquitetura de dados

Sobre ambientes virtuais...

Essa é uma pergunta corriqueira e muito comum de se ouvir. Realmente, pensando bem — e sob a ótica de quem não é um desenvolvedor assíduo —, é uma dúvida que faz todo sentido! 

Por que criar uma "salada" com vários ambientes virtuais, se eu poderia rodar tudo o que preciso em uma única instalação?

Bem, na prática não é tão simples assim. Vou usar um exemplo real para você entender: imagine um projeto de *trading*, um **ETL completo** que precisa extrair dados de ações, ETFs, câmbio (FX), opções e mercados preditivos. O objetivo é limpar, tratar e modelar tudo isso para compor um único *pipeline* e consolidar uma carteira de ativos.

Como o projeto é desenvolvido em Python, utilizaremos duas bibliotecas clássicas para a extração dessas fontes financeiras: a `yfinance` e a `alpaca-trade-api` (versão `3.2.0`). Cada uma cobre um rol de ativos que a outra não atende. 

É exatamente aqui que nasce o problema. Ambas dependem de versões incompatíveis de `websockets` ([veja mais sobre WebSockets aqui](https://rocketseat.com.br/blog/artigos/post/web-socket-o-que-e-e-como-usar)). Tentar rodar as duas juntas dentro do mesmo ambiente colapsaria o projeto e a sua paciência.

Por outro lado, esse conflito nos traz uma excelente oportunidade de arquitetura: **separar a extração em dois projetos distintos e genéricos**, cada um em seu próprio ambiente virtual isolado (`.venv`), que extrairiam, limpariam e persistiriam os *datasets* de forma independente — ou forneceriam um *endpoint* direto para alimentar qualquer outro motor de projeto.

Que bela solução, não?

A estrutura de diretórios dessa arquitetura ficaria assim:

```bash
trading_system/
│
├── .venv/                   # Ambiente principal (pandas, numpy, statsmodels, etc.)
├── orchestrator.py          # Maestro que dispara os extratores e o pipeline
├── data_processing.py       # Normalização, validação e sincronização
├── data_storage.py          # Persistência e leitura do banco/histórico
├── quantitative_engine.py   # Modelos estatísticos, correlação e regressão
│
├── yahoo_project/
│   ├── .venv/               # Ambiente isolado 1
│   ├── extrator_yahoo.py
│   └── yfinance
│       └── websockets >= 13
│
└── alpaca_project/
    ├── .venv/               # Ambiente isolado 2
    ├── extrator_alpaca.py
    └── alpaca-trade-api
        └── websockets < 11
```

E o fluxograma do projeto seguiria este desenho:

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 400}}}%%
flowchart TB
    subgraph FONTES["FONTES DE DADOS"]
        direction LR
        subgraph YF_BOX["YAHOO FINANCE"]
            YF_VENV["Ações • ETFs • FX<br/>───────────────<br/><b>.venv (yahoo_project)</b><br/>yfinance<br/>websockets >= 13"]
        end
        subgraph AP_BOX["ALPACA API"]
            AP_VENV["Ações • Opções • Prediction<br/>───────────────<br/><b>.venv (alpaca_project)</b><br/>alpaca-trade-api<br/>websockets < 11"]
        end
    end

    YF_BOX --> DP
    AP_BOX --> DP

    DP["<b>DATA PROCESSING</b><br/><br/>• Normalização<br/>• Validação<br/>• Sincronização<br/>• Padronização"]

    DP --> DS

    DS["<b>DATA STORAGE</b><br/><br/>• Banco de dados<br/>• Histórico<br/>• Metadados"]

    DS --> QE

    QE["<b>QUANTITATIVE ENGINE</b><br/><br/>• Correlação<br/>• Cointegração<br/>• Regressão<br/>• Volatilidade<br/>• Modelos estatísticos"]

    QE --> CV

    CV["<b>CAMADA VISUAL & ENTREGA</b><br/><br/>• Dashboards & Analytics<br/>• Sinais de Trading<br/>• API de Dados<br/>• Insights por LLM"]

    style YF_BOX fill:#24476b,color:#fff,stroke:#477eac
    style YF_VENV fill:#1b3652,color:#e2e8f0,stroke:#639ad1,stroke-dasharray: 4 4
    style AP_BOX fill:#245b48,color:#fff,stroke:#39886a
    style AP_VENV fill:#194234,color:#e2e8f0,stroke:#52b792,stroke-dasharray: 4 4
    style DP fill:#454b57,color:#fff,stroke:#77808e
    style DS fill:#454b57,color:#fff,stroke:#77808e
    style QE fill:#454b57,color:#fff,stroke:#77808e
    style CV fill:#4a3563,color:#fff,stroke:#8b68b8
```

---

*Voilà!*

### Mão na massa: isolando os projetos com `uv`

Vamos sair da teoria, já falei bastante...

Utilizaremos o **`uv`** — o gerenciador de pacotes e projetos Python — para criar e gerir os ambientes virtuais (`.venv`). Abra o terminal, navegue até a raiz onde hospedará os projetos (`cd <meu-diretorio>`), então execute os passos abaixo:

#### 1. Preparando o ambiente principal (`trading_system`)

Na raiz do projeto, criaremos o ambiente principal do `orchestrator.py` e dos demais módulos do *pipeline* (`data_processing.py`, `data_storage.py` e `quantitative_engine.py`):

```bash
mkdir -p <meu-diretorio>/trading_system
cd <meu-diretorio>/trading_system

# Cria o .venv principal e instala as bibliotecas de análise/modelagem
uv init
uv venv
uv add <bibliotecas>
```

#### 2. Preparando o ambiente do Yahoo Finance (`websockets >= 13`)

```bash
# Cria a estrutura raiz e entra no diretório do projeto Yahoo
mkdir -p <meu-diretorio>/trading_system/yahoo_project
cd <meu-diretorio>/trading_system/yahoo_project

# Inicializa o projeto e cria o ambiente virtual (.venv) isolado
uv init
uv venv

# Instala o yfinance (que puxará automaticamente o websockets >= 13)
uv add yfinance
```

#### 3. Preparando o ambiente da Alpaca API (`websockets < 11`)

Agora, em um diretório paralelo — totalmente blindado contra conflitos de versão —, subimos o segundo extrator:

```bash
# Volta para a raiz do sistema e cria o projeto Alpaca
cd <meu-diretorio>/trading_system
mkdir alpaca_project && cd alpaca_project

# Inicializa o projeto e gera seu próprio .venv independente
uv init
uv venv

# Instala a versão específica da Alpaca (com o websockets < 11 exigido por ela)
uv add "alpaca-trade-api==3.2.0"
```

> 💡 **Detalhe importante:** Não expandiremos aqui por não ser o foco, mas apenas para não deixar passar: os extratores têm como requisito persistir o *dataset* ou entregar um *endpoint* consumível para o motor. Sem isso, não existe *pipeline*... essa é a sua parte agora, e eu confio em você!!!

#### 4. Orquestrando tudo com um único motor Python

Na prática, rodar terminais separados manualmente para cada extrator de dados (`uv run`) não escalaria. Partimos do pressuposto de que haveria um motor — ou um **orquestrador central** — para subir o *pipeline* inteiro de uma vez.

Definiremos então o diretório de trabalho (`cwd`) de cada processo. Assim, o `uv` passa a detectar automaticamente o `.venv` da pasta, extrai os dados dentro do ambiente virtual isolado e persiste os *datasets* no *Data Storage* acionando todo o pipeline — se você fez a sua parte, claro ;-) :

```python
# <meu-diretorio>/trading_system/orchestrator.py
import subprocess
from data_processing import processar_dados
from data_storage import salvar_datasets
from quantitative_engine import rodar_modelos

print("1. Extraindo dados do Yahoo Finance (ambiente isolado)...")
subprocess.run(
    ["uv", "run", "extrator_yahoo.py"],
    cwd="yahoo_project",
    check=True
)

print("2. Extraindo dados da Alpaca API (ambiente isolado)...")
subprocess.run(
    ["uv", "run", "extrator_alpaca.py"],
    cwd="alpaca_project",
    check=True
)
```

Por fim, o orquestrador consolidaria os datasets e rodaria o *Quantitative Engine*, entregando ao final uma *ETL* completa para alimentar uma camada visual ou disparar uma flag — um dashboard, sinais de trading ou para embasar via API uma LLM que emitiria relatórios ou sugestões de decisão.

```python
print("3. Rodando o pipeline principal no .venv da raiz...")
dados_tratados = processar_dados()
salvar_datasets(dados_tratados)
resultados = rodar_modelos(dados_tratados)
```

Poderíamos executar o *pipeline* de ponta a ponta, rodando um único comando na raiz:

```bash
cd <meu-diretorio>/trading_system
uv run orchestrator.py
```

Desculpem o excesso de simplicidade, mas acredito que você já entendeu o principal: o conceito de ambientes virtuais. Em breve implementaremos este e outros pipelines juntos, passo a passo.

Até mais!

---

### Referências

* **ASTRAL.** *uv: An extremely fast Python package and project manager, written in Rust.* Documentação oficial. Disponível em: [https://docs.astral.sh/uv/](https://docs.astral.sh/uv/).
* **CLEMENTE, Paulo.** *WebSocket: O que é e como usar?* Blog Rocketseat, 2024. Disponível em: [https://rocketseat.com.br/blog/artigos/post/web-socket-o-que-e-e-como-usar](https://rocketseat.com.br/blog/artigos/post/web-socket-o-que-e-e-como-usar).
* **PYTHON SOFTWARE FOUNDATION.** *venv — Creation of virtual environments.* Documentação oficial do Python. Disponível em: [https://docs.python.org/3/library/venv.html](https://docs.python.org/3/library/venv.html).
* **AROUSSI, Ran.** *yfinance: Download market data from Yahoo! Finance's API.* PyPI. Disponível em: [https://pypi.org/project/yfinance/](https://pypi.org/project/yfinance/).
* **ALPACA SECURITIES.** *alpaca-trade-api: Python library for Alpaca Commission Free Trading API.* PyPI. Disponível em: [https://pypi.org/project/alpaca-trade-api/](https://pypi.org/project/alpaca-trade-api/).

### Recomendações de Leitura

* **Para dominar ambientes virtuais na prática:** *Python Virtual Environments: A Primer* (Real Python) — um guia completo sobre como o `venv` funciona por baixo dos panos, boas práticas de isolamento e gerenciamento de pacotes com `pip`. Acesse em: [https://realpython.com/python-virtual-environments-a-primer/](https://realpython.com/python-virtual-environments-a-primer/).
* **Para dar o próximo passo com WebSockets:** *WebSockets com Node.js e React: seu guia para aplicações em tempo real!* (Blog Rocketseat) — leitura recomendada para entender como aplicações modernas consomem fluxos contínuos de dados na camada visual. Acesse em: [https://rocketseat.com.br/blog/artigos/post/websockets-node-react-tempo-real](https://rocketseat.com.br/blog/artigos/post/websockets-node-react-tempo-real).
* **Para evoluir a arquitetura de desacoplamento:** *The Twelve-Factor App (Fator II: Dependências)* — manifesto clássico de engenharia de software que explica por que declarar e isolar explicitamente cada dependência evita falhas em produção. Disponível em: [https://12factor.net/pt_br/dependencies](https://12factor.net/pt_br/dependencies).