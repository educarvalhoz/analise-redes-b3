# Análise de Redes de Correlação entre Ativos da B3

**Identificação de clusters setoriais, centralidade e estabilidade temporal**

Código do Trabalho de Conclusão de Curso de **Eduardo dos Santos Carvalho**, orientado pelo prof. **Claudio Maximiano**, no Instituto Federal de São Paulo (IFSP), Câmpus Presidente Epitácio.

O trabalho usa redes complexas para estudar como as ações da B3 se relacionam entre 2020 e 2024. Ele responde a três perguntas:

1. As comunidades encontradas nas correlações seguem a classificação setorial oficial?
2. Quais ativos ligam as diferentes partes da rede?
3. Quanto essa estrutura muda ao longo do tempo?

## Metodologia

```
Preços (Yahoo Finance) ─► log-retornos ─► correlação de Pearson ─► distância de Mantegna
      ─► Árvore Geradora Mínima (MST) ─► comunidades (Girvan-Newman e Louvain)
      ─► validação (modularidade, NMI e teste de permutação) + centralidades + janelas móveis
```

- **Dados:** preços de fechamento ajustados de cerca de 225 ações da B3, agrupadas por setor, obtidos com o `yfinance`. Ficam na análise os ativos com histórico suficiente; o critério é o *threshold* de dados, 95% por padrão.
- **Rede:** a correlação ρ entre dois ativos vira a distância de Mantegna, d = √(2(1 − ρ)). A rede é filtrada pela MST.
- **Comunidades:**
  - Girvan-Newman na MST, cortado no nível de maior modularidade.
  - Louvain na MST.
  - Louvain no grafo de correlações positivas.
- **Validação:**
  - Modularidade (Q).
  - Informação Mútua Normalizada (NMI) em relação aos setores, com teste de permutação.
  - Robustez da MST: a árvore de Pearson é comparada com a árvore de Spearman.
- **Centralidade:** intermediação (*betweenness*) e autovetor.
- **Estabilidade temporal:** janelas móveis de 126, 252 e 504 pregões, com deslocamento de 21 pregões. Cada janela é avaliada por:
  - Modularidade.
  - Aderência aos setores.
  - Estabilidade em relação à janela anterior, medida pela NMI.

  Esses números se combinam num índice de qualidade comparativo.

## Principais resultados (2020–2024)

| Algoritmo | Comunidades | Modularidade (Q) | NMI com setores | p-valor |
|---|---|---|---|---|
| Girvan-Newman (MST) | 14 | 0,774 | 0,381 | ≤ 0,001 |
| Louvain (MST) | 13 | 0,774 | 0,370 | ≤ 0,001 |
| Louvain (correlações positivas) | 3 | 0,432 | 0,196 | ≤ 0,001 |

- Entraram 166 ativos e 1.243 dias de log-retornos. A correlação média foi de 0,26.
- Na MST, os dois algoritmos encontraram partições quase iguais. Elas seguem os setores de forma significativa, mas só em parte.
- A **CYRE3** foi a principal ponte da rede, com *betweenness* de 0,80. Depois dela vêm BBAS3, BPAC11 e ITSA4.
- Das arestas da MST de Pearson, 50,9% também estão na MST de Spearman.
- A janela de 504 pregões foi a mais estável. A rede mudou mais quando a queda de março de 2020 saiu das janelas.

### Gráficos

#### Correlações

| Distribuição das correlações | Matriz de correlação (ordenada por setor) |
|---|---|
| ![Histograma das correlações](docs/img/0_histograma_correlacoes.png) | ![Matriz de correlação](docs/img/1_matriz_correlacao.png) |

#### Grafo completo × MST

![Comparação entre o grafo completo e a MST](docs/img/extra_comparacao_grafo_mst.png)

#### Comunidades na MST

O tamanho de cada nó é proporcional à sua centralidade de intermediação.

**Girvan-Newman (14 comunidades)**

![MST colorida pelas comunidades do Girvan-Newman](docs/img/2_mst_girvan_newman.png)

**Louvain (13 comunidades)**

![MST colorida pelas comunidades do Louvain](docs/img/3_mst_louvain.png)

#### Estabilidade temporal

![Comparação das janelas temporais](docs/img/6_comparacao_janelas_temporais.png)

![Estabilidade das comunidades ao longo do tempo](docs/img/7_estabilidade_comunidades.png)

## Estrutura

| Arquivo | Conteúdo |
|---|---|
| `analise_b3.py` | Aplicação desktop (Tkinter). Contém a lista de ativos por setor, faz o download dos dados e executa a análise completa, gerando gráficos e relatórios. |
| `analise_temporal.py` | Análise de comunidades em janelas móveis. Não depende da interface. |
| `validacao.py` | Construção do grafo e da MST, Girvan-Newman por máxima modularidade, teste de permutação da NMI e sobreposição de arestas. |
| `tests/` | Testes unitários com dados sintéticos. |
| `docs/img/` | Gráficos da análise de 2020–2024, exibidos neste README. |

## Como executar

É preciso ter o Python 3.10 ou mais recente. O Tkinter já vem com o Python.

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux/macOS
source .venv/bin/activate

pip install -r requirements.txt
python analise_b3.py
```

Na janela que abrir, ajuste os parâmetros se quiser:

- Período: o padrão vai de 2020-01-01 a 2024-12-31.
- *Threshold* de dados.
- Janelas e deslocamento.
- Pasta de saída.

Depois clique em **Executar análise**. Ao terminar, use **Exibir resultados** para ver os gráficos. A execução precisa de internet para baixar as cotações.

### Arquivos gerados

| Arquivo | Conteúdo |
|---|---|
| `0_histograma_correlacoes.png` | Distribuição das correlações. |
| `1_matriz_correlacao.png` | Matriz de correlação ordenada por setor. |
| `2_mst_girvan_newman.png`, `3_mst_louvain.png` | MST colorida por comunidade. |
| `extra_comparacao_grafo_mst.png` | Grafo completo comparado com a MST. |
| `4_metricas_janelas_temporais.csv`, `5_resumo_janelas_temporais.csv` | Métricas por janela e resumo. |
| `6_comparacao_janelas_temporais.png`, `7_estabilidade_comunidades.png` | Gráficos temporais. |
| `8_relatorio_qualidade_janelas.txt` | Relatório de qualidade das janelas. |
| `centralidade_ativos.csv`, `comunidades_ativos.csv`, `comunidade_x_setor_*.csv` | Tabelas de centralidade e comunidades. |
| `validacao_algoritmos.csv`, `robustez_spearman.txt`, `estatisticas_correlacoes.txt` | Validação estatística. |

## Testes

```bash
python -m unittest discover -s tests
```

## Tecnologias

Python, pandas, NumPy, NetworkX, python-louvain, scikit-learn, Matplotlib, Seaborn, yfinance e Tkinter.

## Referências principais

- MANTEGNA, R. N. Hierarchical structure in financial markets. *The European Physical Journal B*, 1999.
- GIRVAN, M.; NEWMAN, M. E. J. Community structure in social and biological networks. *PNAS*, 2002.
- BLONDEL, V. D. et al. Fast unfolding of communities in large networks. *Journal of Statistical Mechanics*, 2008.

## Autor

**Eduardo dos Santos Carvalho**, orientado pelo Prof. Me. Cláudio Maximiliano Zaina, IFSP – Câmpus Presidente Epitácio, 2026.
