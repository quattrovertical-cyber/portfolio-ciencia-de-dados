# Pesquisa Quantitativa: uma investigação de features para previsão de direção, retorno à média e fadiga (US500)

![Status](https://img.shields.io/badge/Status-Em%20Implementa%C3%A7%C3%A3o-yellow?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![SDD](https://img.shields.io/badge/Metodologia-Spec--Driven%20Development-8A2BE2?style=for-the-badge)
![Tickmill](https://img.shields.io/badge/Dados-US500%20M1%20MT5-2088FF?style=for-the-badge)

> [!IMPORTANT]
> **Status do Projeto:** Em implementação (Consolidação conceitual `pipeline_v1.1.md` concluída; contratos técnicos **Spec.C.00** e **Spec.B.00** aprovados; especificações matemáticas de *features*, alvos e Walk-Forward Analysis em elaboração sob fluxo SDD com *skills* de Matt Pocock).

| Etapa | Escopo | Status |
| :--- | :--- | :--- |
| **1. Contrato de Dados & Tempo** | Ingestão M1 US500 (Tickmill UTC), imputação auditável (**Spec.C.00**) e chaves temporais (**Spec.B.00**) | ✅ Concluído |
| **2. Specs de Features & Alvos** | Formalização matemática das 8 classes de atributos e das 9 combinações de alvos probabilísticos | 🔄 Em andamento |
| **3. WFA & Redundância (PCA)** | Definição de *purging/embargo*, janelas móveis de treino e protocolo experimental **Spec.A** (PCA) | ⏳ Planejado |
| **4. Modelagem & Calibração** | Treinamento por família de alvo, calibração probabilística (*Isotonic/Platt*) e validação *out-of-sample* | ⏳ Planejado |

Pipeline de pesquisa quantitativa e aprendizado de máquina estruturado sob *Spec-Driven Development* (SDD) para estimar probabilidades calibradas de **Direção**, **Retorno à Média** e **Fadiga** no CFD **US500 (M1)** — separando rigorosamente as chaves temporais de *features* (`W7` a `W365`), treinamento móvel (*Walk-Forward Analysis*) e horizontes futuros (`H1`, `H5`, `H30`) sem vazamento de dados (*data leakage*).

---

## 1. Enquadramento Científico e Premissas

O projeto parte da premissa de que preços em nível não são estacionários, mas comportamentos estatísticos relativos a referências dinâmicas em múltiplas escalas podem ser modelados probabilisticamente. Para evitar viés conceitual, o pipeline impõe três separações estruturais:

* **Desaceleração não é reversão:** A perda de capacidade de progressão (**Fadiga**) é tratada como um fenômeno independente da inversão de tendência ou do **Retorno à Média**.
* **Alvos desacoplados:** As três famílias de fenômenos (**Direção**, **Retorno à Média** e **Fadiga**) cruzadas com os três horizontes em dias corridos (**H1**, **H5** e **H30**) geram **9 alvos probabilísticos distintos**, nunca fundidos em um único rótulo.
* **Independência das Chaves Temporais:** A janela usada para calcular uma *feature* (ex.: `W365`), o período de treino do modelo (ex.: `90` a `1095` dias no WFA) e o horizonte de previsão (`H1`, `H5`, `H30`) são variáveis independentes.

---

## 2. Arquitetura Conceitual do Pipeline

1. **Ingestão e Contrato de Dados (`Spec.C.00` — Aprovada):** Exportação nativa MQL5 do **US500 (M1 — Tickmill)** normalizada para **UTC** via calendário versionado da corretora. Lacunas intrassessão são reconstruídas por mediana móvel auditável (até 5 candles anteriores), sem criação de candles artificiais em feriados ou fins de semana.
2. **Engenharia de Variáveis em 8 Classes:** Organização das *features* em **Posição**, **Deslocamento**, **Velocidade**, **Aceleração**, **Volatilidade**, **Eficiência**, **Fadiga** e **Regime** ao longo de 6 escalas de dias corridos (`W7`, `W15`, `W30`, `W90`, `W180`, `W365`).
3. **Validação Temporal (*Walk-Forward Analysis*):** Ciclos móveis (*rolling*) com configuração base de **90 dias de treino**, **30 dias de validação** e **30 dias de teste OOS** (deslocamento de 30 dias), sujeitos a regras formais de *purging*, *embargo* e maturação.
4. **Tratamento de Redundância (`Spec.A` — Reservada):** Avaliação experimental comparando modelos sem PCA, com PCA global e com PCA aplicado por classe de *feature*, ajustado estritamente dentro do conjunto de treino.
5. **Modelagem e Calibração Probabilística:** Avaliação de arquiteturas candidatas (*LightGBM*, *CatBoost*, Regressão Logística, *GAM*, *HMM* e *Survival Analysis*) seguidas de calibração (*Isotonic Regression* / *Platt Scaling*).

---

## 3. Mapa de Especificações (SDD)

| Identificador | Domínio Técnico | Estado Atual |
| :--- | :--- | :--- |
| **`Spec.C.00`** | Contrato de Dados M1 US500 Tickmill (UTC, calendário e imputação) | ✅ Aprovada (v1.0) |
| **`Spec.B.00`** | Chaves Temporais do Pipeline (features, WFA e horizontes) | ✅ Aprovada (v1.1) |
| **`Specs Features`** | Definição matemática e casos-limite das 8 classes de variáveis | 🔄 Em elaboração |
| **`Specs Alvos`** | Fórmulas, limiares e semântica (*endpoint* vs. *evento*) dos 9 alvos | 🔄 Em elaboração |
| **`Spec.A.00+`** | Protocolo experimental de redução de dimensionalidade (PCA) | ⏳ Reservada |
| **`Specs WFA/Modelos`** | *Purging/embargo*, seleção de algoritmos, calibração e métricas OOS | ⏳ A definir |
