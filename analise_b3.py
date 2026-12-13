"""
Análise de Redes Complexas Financeiras — B3
Interface Gráfica (Tkinter)
============================================================
Dependências:
    pip install yfinance pandas numpy networkx matplotlib seaborn scikit-learn python-louvain Pillow
Tkinter já vem instalado com o Python — não precisa instalar.
"""

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading
import sys
import io
import os
import matplotlib
matplotlib.use("Agg")

# ── Análise ──────────────────────────────────────────────────────────────────
import yfinance as yf
import pandas as pd
import numpy as np
import networkx as nx
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import seaborn as sns
import community as community_louvain
from itertools import combinations
from PIL import Image, ImageTk
from analise_temporal import (
    analisar_janelas_moveis,
    salvar_resultados_temporais,
    validar_configuracao_janelas,
)
from validacao import (
    construir_grafo_completo,
    girvan_newman_max_modularidade,
    mst_de_correlacao,
    nmi_teste_permutacao,
    ordem_por_setor,
    sobreposicao_arestas,
    tabela_comunidade_setor,
)

ACOES_POR_SETOR = {
    "Petróleo, Gás e Biocombustíveis": [
        "PETR4.SA", "PRIO3.SA", "VBBR3.SA", "UGPA3.SA", "CSAN3.SA", "BRAV3.SA", "RECV3.SA"
    ],
    "Financeiro": [
        "BPAC11.SA", "ITUB4.SA", "SANB11.SA", "BBDC3.SA", "ITSA4.SA", "BBAS3.SA", "B3SA3.SA",
        "BBSE3.SA", "CXSE3.SA", "PSSA3.SA", "IGTI3.SA", "MULT3.SA", "ALOS3.SA", "BNBR3.SA",
        "BRAP4.SA", "BMEB4.SA", "BRSR6.SA", "ABCB4.SA", "BAZA3.SA", "IRBR3.SA",
        "SIMH3.SA", "PINE4.SA", "BMGB4.SA", "BEES3.SA", "LOGG3.SA", "PLPL3.SA", "BRBI11.SA",
        "BSLI3.SA", "WIZC3.SA", "BGIP4.SA", "SCAR3.SA", "PEAB3.SA", "RPAD3.SA", "SYNE3.SA",
        "HBRE3.SA"
    ],
    "Materiais Básicos": [
        "VALE3.SA", "SUZB3.SA", "GGBR3.SA", "CMIN3.SA", "KLBN11.SA", "GOAU4.SA", "USIM5.SA",
        "CSNA3.SA", "BRKM5.SA", "UNIP6.SA", "DXCO3.SA", "FESA4.SA", "EUCA3.SA", "RANI3.SA",
        "DEXP3.SA", "PATI3.SA", "TKNO4.SA", "CRPG5.SA"
    ],
    "Consumo não Cíclico": [
        "ABEV3.SA", "MBRF3.SA", "NTCO3.SA", "ASAI3.SA", "GMAT3.SA", "SLCE3.SA", "TTEN3.SA",
        "MDIA3.SA", "SMTO3.SA", "BEEF3.SA", "CAML3.SA", "AGRO3.SA", "PCAR3.SA",
        "JALL3.SA", "SOJA3.SA", "LAND3.SA", "VITT3.SA", "LJQQ3.SA"
    ],
    "Bens Industriais": [
        "WEGE3.SA", "EMBR3.SA", "RAIL3.SA", "MRSA3B.SA", "GGPS3.SA", "POMO4.SA",
        "FRAS3.SA", "ECOR3.SA", "SHUL4.SA", "CBAV3.SA", "VAMO3.SA", "LOGN3.SA", "MILS3.SA",
        "TGMA3.SA", "JSLG3.SA", "TUPY3.SA", "RAPT4.SA", "VLID3.SA", "KEPL3.SA", "ARML3.SA",
        "FRIO3.SA", "PRNR3.SA", "ALPK3.SA", "WLMM3.SA", "CSUD3.SA", "TASA3.SA", "ROMI3.SA",
        "MTSA4.SA", "TPIS3.SA"
    ],
    "Utilidade Pública": [
        "AXIA3.SA", "SBSP3.SA", "CPFE3.SA", "ENGI11.SA", "ENEV3.SA", "EQTL3.SA", "CPLE3.SA",
        "NEOE3.SA", "EGIE3.SA", "CMIG4.SA", "TAEE11.SA", "SAPR11.SA", "ALUP11.SA", "ISAE4.SA",
        "CSMG3.SA", "CGAS3.SA", "REDE3.SA", "EQPA3.SA", "AURE3.SA", "CEEB3.SA",
        "ENMT4.SA", "EKTR3.SA", "CEGR3.SA", "CASN3.SA", "ORVR3.SA", "CLSC4.SA", "EQMA3B.SA",
        "CBEE3.SA", "GEPA4.SA", "COCE5.SA", "EMAE4.SA", "CEBR3.SA", "OPCT3.SA", "GPAR3.SA",
        "CEED3.SA", "AFLT3.SA", "RNEW4.SA", "AMBP3.SA"
    ],
    "Telecomunicações": [
        "VIVT3.SA", "TIMS3.SA", "INTB3.SA", "FIQE3.SA", "DESK3.SA", "TELB3.SA", "BRST3.SA",
        "ALLD3.SA"
    ],
    "Saúde": [
        "RDOR3.SA", "RADL3.SA", "HYPE3.SA", "FLRY3.SA", "HAPV3.SA", "DASA3.SA",
        "PGMN3.SA", "BLAU3.SA", "PNVL3.SA", "OFSA3.SA", "MATD3.SA", "ONCO3.SA", "BIOM3.SA",
        "PFRM3.SA", "QUAL3.SA", "AALR3.SA", "VVEO3.SA", "DMVF3.SA"
    ],
    "Consumo Cíclico": [
        "RENT3.SA", "LREN3.SA", "SMFT3.SA", "CYRE3.SA", "CURY3.SA", "JHSF3.SA", "ALPA4.SA",
        "DIRR3.SA", "WHRL4.SA", "VIVA3.SA", "COGN3.SA", "MGLU3.SA", "VULC3.SA", "LEVE3.SA",
        "GUAR3.SA", "AZZA3.SA", "EZTC3.SA", "TEND3.SA", "MRVE3.SA", "GRND3.SA", "CEAB3.SA",
        "MOVI3.SA", "MDNE3.SA", "YDUQ3.SA", "SBFG3.SA", "TFCO4.SA", "LAVV3.SA", "VTRU3.SA",
        "BHIA3.SA", "SEER3.SA", "CSED3.SA", "MYPK3.SA", "ANIM3.SA",
        "EVEN3.SA", "TRIS3.SA", "CVCB3.SA", "MELK3.SA", "CGRA4.SA", "AMOB3.SA", "TECN3.SA",
        "VSTE3.SA", "CAMB3.SA", "DOHL4.SA", "PTNT4.SA", "AMAR3.SA", "MTRE3.SA"
    ],
    "Tecnologia da Informação": [
        "TOTS3.SA", "BMOB3.SA", "LWSA3.SA", "MLAS3.SA", "SEQL3.SA", "POSI3.SA",
        "CASH3.SA", "NGRD3.SA"
    ]
}

TICKERS = list(dict.fromkeys(t for setor in ACOES_POR_SETOR.values() for t in setor))
SETOR_DO_TICKER = {t: s for s, tickers in ACOES_POR_SETOR.items() for t in tickers}
# 20 cores distintas (tons fortes primeiro): com o critério de máxima
# modularidade o Girvan-Newman pode gerar mais de 10 comunidades.
PALETA = [mcolors.to_hex(c) for c in plt.cm.tab20.colors[0::2] + plt.cm.tab20.colors[1::2]]


def plotar_mst_comunidades(G, mapa_com, betweenness, titulo, caminho):
    """Desenha a MST colorida por comunidade, com nós proporcionais à intermediação."""
    fig, ax = plt.subplots(figsize=(16, 12))
    pos_l = nx.kamada_kawai_layout(G, weight="weight")
    cores  = [PALETA[mapa_com[v] % len(PALETA)] for v in G.nodes()]
    sizes  = [300 + betweenness.get(v, 0) * 5000 for v in G.nodes()]
    pesos  = [G[u][v].get("weight", 1) for u, v in G.edges()]
    largs  = [max(0.5, 3.0 - p * 2) for p in pesos]
    nx.draw_networkx_edges(G, pos_l, width=largs, alpha=0.6, edge_color="gray", ax=ax)
    nx.draw_networkx_nodes(G, pos_l, node_color=cores, node_size=sizes, alpha=0.9, ax=ax)
    nx.draw_networkx_labels(G, pos_l, font_size=8, font_weight="bold", ax=ax)
    ids = sorted(set(mapa_com.values()))
    # Legenda grande o bastante para continuar legível quando a figura é
    # reduzida à largura da página.
    handles = [plt.Line2D([0], [0], marker="o", color="w",
                          markerfacecolor=PALETA[i % len(PALETA)],
                          markersize=18, label=f"Comunidade {i}") for i in ids]
    ax.legend(handles=handles, loc="upper left", fontsize=17, framealpha=0.9,
              ncol=2 if len(ids) > 7 else 1)
    ax.set_title(titulo, fontsize=18, pad=15)
    ax.axis("off")
    plt.tight_layout()
    plt.savefig(caminho, dpi=150)
    plt.close()


# ── Função principal de análise ───────────────────────────────────────────────
def executar_analise(
    data_inicio,
    data_fim,
    threshold,
    pasta_saida,
    log_fn,
    janelas=(126, 252, 504),
    deslocamento=21,
):

    def log(msg):
        log_fn(msg)

    log(f"{'='*60}")
    log(f"Baixando dados: {data_inicio} → {data_fim} | {len(TICKERS)} ativos")
    log(f"{'='*60}")

    df_raw = yf.download(TICKERS, start=data_inicio, end=data_fim,
                         auto_adjust=True, progress=False)

    dados = df_raw["Close"].copy() if "Close" in df_raw.columns else df_raw.copy()

    dados.dropna(axis=1, how="all", inplace=True)
    dados.ffill(inplace=True)

    min_obs = int(len(dados) * threshold)
    dados.dropna(axis=1, thresh=min_obs, inplace=True)
    dados.ffill(inplace=True)
    dados.bfill(inplace=True)

    TICKERS_VALIDOS = list(dados.columns)
    log(f"\nAtivos disponíveis após limpeza: {len(TICKERS_VALIDOS)}")

    # Salva os preços usados, para que a análise possa ser reproduzida
    # mesmo que o Yahoo Finance altere ou remova séries no futuro.
    caminho = os.path.join(pasta_saida, "dados_precos_ajustados.csv")
    dados.to_csv(caminho, encoding="utf-8-sig")
    log(f"Salvo: {caminho}")

    # Log-retornos
    log_retornos = np.log(dados).diff().dropna()
    log(f"Log-retornos: {log_retornos.shape[0]} dias de negociação\n")

    # Matriz de correlação
    matriz_correlacao = log_retornos.corr()
    nomes_curtos = {t: t.replace(".SA", "") for t in TICKERS_VALIDOS}
    matriz_correlacao.rename(index=nomes_curtos, columns=nomes_curtos, inplace=True)

    log("Gerando matriz de correlação...")
    # Ativos agrupados por setor, com linhas separando os setores: com mais de
    # 100 ativos, os valores numéricos de cada célula seriam ilegíveis.
    setor_curto = {nomes_curtos[t]: SETOR_DO_TICKER.get(t, "?") for t in TICKERS_VALIDOS}
    ordem = ordem_por_setor(list(matriz_correlacao.columns), setor_curto)
    matriz_ordenada = matriz_correlacao.loc[ordem, ordem]
    fig, ax = plt.subplots(figsize=(22, 19))
    sns.heatmap(matriz_ordenada, cmap="RdYlGn", center=0, vmin=-1, vmax=1,
                xticklabels=True, yticklabels=True, ax=ax,
                cbar_kws={"label": "Correlação de Pearson"})
    ax.tick_params(labelsize=5)
    limites = [i for i in range(1, len(ordem)) if setor_curto[ordem[i]] != setor_curto[ordem[i - 1]]]
    for pos_lim in limites:
        ax.axhline(pos_lim, color="black", linewidth=0.8)
        ax.axvline(pos_lim, color="black", linewidth=0.8)
    ax.set_title(f"Matriz de Correlação dos Log-Retornos por Setor ({data_inicio} – {data_fim})",
                 fontsize=14, pad=15)
    plt.tight_layout()
    caminho = os.path.join(pasta_saida, "1_matriz_correlacao.png")
    plt.savefig(caminho, dpi=150)
    plt.close()
    log(f"Salvo: {caminho}")

    # ── Histograma das correlações ────────────────────────────────────────────
    log("Gerando histograma das correlações...")
    matriz_np = matriz_correlacao.values
    indices_tri = np.triu_indices_from(matriz_np, k=1)
    correlacoes = matriz_np[indices_tri]

    total   = len(correlacoes)
    media   = correlacoes.mean()
    mediana = np.median(correlacoes)
    std     = correlacoes.std()
    neg     = (correlacoes < 0).sum()
    fraca   = ((correlacoes >= 0)   & (correlacoes < 0.3)).sum()
    mod_c   = ((correlacoes >= 0.3) & (correlacoes < 0.6)).sum()
    forte   = (correlacoes >= 0.6).sum()

    log(f"  Total de pares        : {total}")
    log(f"  Média                 : {media:.4f}")
    log(f"  Mediana               : {mediana:.4f}")
    log(f"  Desvio padrão         : {std:.4f}")
    log(f"  Negativa  (<0)        : {neg} ({neg/total*100:.1f}%)")
    log(f"  Fraca     (0–0.3)     : {fraca} ({fraca/total*100:.1f}%)")
    log(f"  Moderada  (0.3–0.6)   : {mod_c} ({mod_c/total*100:.1f}%)")
    log(f"  Forte     (>0.6)      : {forte} ({forte/total*100:.1f}%)")
    with open(os.path.join(pasta_saida, "estatisticas_correlacoes.txt"), "w", encoding="utf-8") as arq:
        arq.write(
            f"Ativos: {len(TICKERS_VALIDOS)}\nDias de log-retornos: {log_retornos.shape[0]}\n"
            f"Pares: {total}\nMédia: {media:.4f}\nMediana: {mediana:.4f}\nDesvio padrão: {std:.4f}\n"
            f"Negativa (<0): {neg} ({neg/total*100:.1f}%)\nFraca (0-0.3): {fraca} ({fraca/total*100:.1f}%)\n"
            f"Moderada (0.3-0.6): {mod_c} ({mod_c/total*100:.1f}%)\nForte (>=0.6): {forte} ({forte/total*100:.1f}%)\n"
        )

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.hist(correlacoes, bins=60, color="#0f3460", edgecolor="white", linewidth=0.4)
    ax.axvline(media,   color="#e94560", linewidth=2, linestyle="--",
               label=f"Média = {media:.3f}")
    ax.axvline(mediana, color="#a8ff78", linewidth=2, linestyle=":",
               label=f"Mediana = {mediana:.3f}")
    ax.set_xlabel("Coeficiente de Correlação de Pearson", fontsize=12)
    ax.set_ylabel("Frequência (número de pares)", fontsize=12)
    ax.set_title("Distribuição das Correlações — Triângulo Superior da Matriz", fontsize=13)
    ax.legend(fontsize=11)
    plt.tight_layout()
    caminho = os.path.join(pasta_saida, "0_histograma_correlacoes.png")
    plt.savefig(caminho, dpi=150)
    plt.close()
    log(f"Salvo: {caminho}")

    # MST — "weight" guarda a distância de Mantegna; "similaridade" guarda a
    # correlação (truncada em zero), usada onde peso maior = ligação mais forte.
    corr_np = log_retornos.corr().values
    n = len(TICKERS_VALIDOS)
    nomes = [nomes_curtos[t] for t in TICKERS_VALIDOS]

    grafo_completo = construir_grafo_completo(matriz_correlacao)
    mst = nx.minimum_spanning_tree(grafo_completo, weight="weight")
    log(f"MST: {mst.number_of_nodes()} nós, {mst.number_of_edges()} arestas\n")

    # Centralidade (intermediação sem pesos: na árvore o caminho é único)
    betweenness = nx.betweenness_centrality(mst, normalized=True)
    try:
        autovetor = nx.eigenvector_centrality(mst, max_iter=1000, weight="similaridade")
    except nx.PowerIterationFailedConvergence:
        autovetor = nx.eigenvector_centrality_numpy(mst, weight="similaridade")

    df_centralidade = pd.DataFrame({
        "Betweenness": betweenness,
        "Autovetor":   autovetor,
        "Setor":       {nomes_curtos[t]: SETOR_DO_TICKER.get(t, "?") for t in TICKERS_VALIDOS}
    }).sort_values("Betweenness", ascending=False)

    log("─── Top 10 por Betweenness Centrality ───")
    log(df_centralidade.head(10).round(4).to_string())
    log("")
    df_centralidade.to_csv(os.path.join(pasta_saida, "centralidade_ativos.csv"), encoding="utf-8-sig")

    # Grafo completo vs MST
    log("Gerando comparação Grafo vs MST...")
    pos = nx.spring_layout(mst, weight="weight", seed=42)
    fig, axes = plt.subplots(1, 2, figsize=(20, 10))
    nx.draw_networkx_nodes(grafo_completo, pos, ax=axes[0], node_color="skyblue", node_size=400, edgecolors="white")
    nx.draw_networkx_edges(grafo_completo, pos, ax=axes[0], alpha=0.05, edge_color="black")
    nx.draw_networkx_labels(grafo_completo, pos, ax=axes[0], font_size=8, font_weight="bold")
    axes[0].set_title(f"Grafo Completo\n({grafo_completo.number_of_nodes()} nós, {grafo_completo.number_of_edges()} arestas)", fontsize=14)
    axes[0].axis("off")
    nx.draw_networkx_nodes(mst, pos, ax=axes[1], node_color="skyblue", node_size=400, edgecolors="white")
    nx.draw_networkx_edges(mst, pos, ax=axes[1], alpha=0.8, edge_color="black", width=2)
    nx.draw_networkx_labels(mst, pos, ax=axes[1], font_size=8, font_weight="bold")
    axes[1].set_title(f"MST\n({mst.number_of_nodes()} nós, {mst.number_of_edges()} arestas)", fontsize=14)
    axes[1].axis("off")
    plt.suptitle("Filtragem de Informação em Redes Complexas Financeiras", fontsize=18, y=1.02)
    plt.tight_layout()
    caminho = os.path.join(pasta_saida, "extra_comparacao_grafo_mst.png")
    plt.savefig(caminho, dpi=150, bbox_inches="tight")
    plt.close()
    log(f"Salvo: {caminho}")

    # Comunidades
    # Girvan-Newman: a partição é escolhida pela máxima modularidade ao longo
    # do dendrograma, em vez de um número de comunidades fixado previamente.
    log("\nExecutando Girvan-Newman...")
    comunidades_gn, _, historico_gn = girvan_newman_max_modularidade(
        mst, weight="similaridade", max_comunidades=20
    )
    mapa_gn = {no: idx for idx, com in enumerate(comunidades_gn) for no in com}
    log("  Modularidade por nível: " + ", ".join(f"{k}→{q:.4f}" for k, q in historico_gn))
    log(f"[✓] Girvan-Newman: {len(comunidades_gn)} comunidades (máxima modularidade)")

    log("Executando Louvain...")
    grafo_louvain = nx.Graph()
    for i, j in combinations(range(n), 2):
        peso = corr_np[i, j]
        if peso > 0:
            grafo_louvain.add_edge(nomes[i], nomes[j], weight=peso)
    mapa_louvain = community_louvain.best_partition(grafo_louvain, weight="weight", random_state=42)
    n_com_louvain = len(set(mapa_louvain.values()))
    mapa_louvain_mst = {no: mapa_louvain[no] for no in mst.nodes() if no in mapa_louvain}
    log(f"[✓] Louvain: {n_com_louvain} comunidades")

    # Louvain também sobre a própria MST: permite comparar os dois algoritmos
    # executados sobre o mesmo grafo.
    mapa_louvain_arvore = community_louvain.best_partition(mst, weight="similaridade", random_state=42)
    log(f"[✓] Louvain (MST): {len(set(mapa_louvain_arvore.values()))} comunidades")

    for mapa_com, titulo, nome_arquivo in (
        (mapa_gn, "MST — Girvan-Newman", "2_mst_girvan_newman.png"),
        (mapa_louvain_mst, "MST — Louvain", "3_mst_louvain.png"),
    ):
        caminho = os.path.join(pasta_saida, nome_arquivo)
        plotar_mst_comunidades(mst, mapa_com, betweenness, titulo, caminho)
        log(f"Salvo: {caminho}")

    # Validação
    ativos_rede = list(mst.nodes())
    setores_reais = [
        SETOR_DO_TICKER[a if a.endswith(".SA") else f"{a}.SA"]
        for a in ativos_rede
    ]
    setor_do_ativo = dict(zip(ativos_rede, setores_reais))

    def conjuntos(mapa):
        return [{a for a, c in mapa.items() if c == cid} for cid in set(mapa.values())]

    # Modularidade com a similaridade (correlação) como peso: arestas entre
    # ativos mais correlacionados pesam mais. NMI acompanhado de um teste de
    # permutação (modelo nulo com partições aleatórias de mesmo tamanho).
    particoes = {
        "Girvan-Newman (MST)": mapa_gn,
        "Louvain (correlações positivas)": mapa_louvain_mst,
        "Louvain (MST)": mapa_louvain_arvore,
    }
    linhas_validacao = []
    for nome_alg, mapa in particoes.items():
        alinhado = [mapa[a] for a in ativos_rede]
        teste = nmi_teste_permutacao(setores_reais, alinhado, n_permutacoes=1000, semente=42)
        linhas_validacao.append({
            "algoritmo": nome_alg,
            "comunidades": len(set(alinhado)),
            "modularidade_mst": nx.community.modularity(mst, conjuntos(mapa), weight="similaridade"),
            **teste,
        })
        sufixo = nome_alg.split(" ")[0].lower().replace("-", "_") + ("_mst" if nome_alg.endswith("(MST)") else "_corr")
        tabela_comunidade_setor(mapa, setor_do_ativo).to_csv(
            os.path.join(pasta_saida, f"comunidade_x_setor_{sufixo}.csv"), encoding="utf-8-sig"
        )
    pd.DataFrame({
        "Ativo": ativos_rede,
        "Setor": setores_reais,
        "Girvan-Newman (MST)": [mapa_gn[a] for a in ativos_rede],
        "Louvain (correlações positivas)": [mapa_louvain_mst[a] for a in ativos_rede],
        "Louvain (MST)": [mapa_louvain_arvore[a] for a in ativos_rede],
        "Betweenness": [betweenness[a] for a in ativos_rede],
    }).sort_values(["Girvan-Newman (MST)", "Betweenness"], ascending=[True, False]).to_csv(
        os.path.join(pasta_saida, "comunidades_ativos.csv"), index=False, encoding="utf-8-sig"
    )
    df_validacao = pd.DataFrame(linhas_validacao)
    df_validacao.to_csv(os.path.join(pasta_saida, "validacao_algoritmos.csv"), index=False, encoding="utf-8-sig")

    mod_gn, nmi_gn = df_validacao.loc[0, ["modularidade_mst", "nmi"]]
    mod_louvain, nmi_louvain = df_validacao.loc[1, ["modularidade_mst", "nmi"]]

    # Robustez: MST obtida com a correlação de Spearman (menos sensível a
    # valores extremos) comparada à MST de Pearson.
    corr_spearman = log_retornos.corr(method="spearman").rename(index=nomes_curtos, columns=nomes_curtos)
    sobreposicao = sobreposicao_arestas(mst, mst_de_correlacao(corr_spearman))
    with open(os.path.join(pasta_saida, "robustez_spearman.txt"), "w", encoding="utf-8") as arq:
        arq.write(f"Fração das arestas da MST (Pearson) presentes na MST (Spearman): {sobreposicao:.4f}\n")

    ativo_central = max(betweenness, key=betweenness.get)

    log(f"\n{'='*60}\nRESUMO DA ANÁLISE\n{'='*60}")
    log(f" Ativos analisados        : {n}")
    log(f" Comunidades Girvan-Newman: {len(comunidades_gn)}")
    log(f" Comunidades Louvain      : {n_com_louvain}")
    log(f"\n Ativo mais central: {ativo_central} ({betweenness[ativo_central]:.4f})")
    log(f"\n{'='*70}\n MÉTRICAS DE VALIDAÇÃO\n{'='*70}")
    for linha in linhas_validacao:
        log(f" [{linha['algoritmo']}]  k={linha['comunidades']}  Q={linha['modularidade_mst']:.4f}  "
            f"NMI={linha['nmi']:.4f}  (nulo={linha['nmi_nulo_medio']:.4f}±{linha['nmi_nulo_dp']:.4f}, "
            f"z={linha['z']:.2f}, p={linha['p_valor']:.4f})")
    log(f"\n Robustez — arestas da MST preservadas com Spearman: {sobreposicao*100:.1f}%")

    if mod_louvain > mod_gn and nmi_louvain > nmi_gn:
        resultado = "Louvain foi superior em estrutura e precisão econômica."
    elif mod_gn > mod_louvain and nmi_gn > nmi_louvain:
        resultado = "Girvan-Newman foi superior em estrutura e precisão econômica."
    else:
        resultado = "Trade-off: um algoritmo se saiu melhor em Q, o outro em NMI."

    log(f"\n RESULTADO: {resultado}")
    log(f"{'='*70}")

    # Janelas móveis: 126 (~6 meses), 252 (~1 ano) e 504 (~2 anos),
    # atualizadas a cada 21 pregões (~1 mês).
    log(f"\n{'='*70}\n ANÁLISE DE JANELAS TEMPORAIS\n{'='*70}")
    metricas_temporais = analisar_janelas_moveis(
        log_retornos,
        SETOR_DO_TICKER,
        janelas=janelas,
        deslocamento=deslocamento,
        log_fn=log,
    )
    if metricas_temporais.empty:
        log(
            "Nenhuma janela completa foi gerada. Amplie o intervalo de datas "
            f"para pelo menos {min(janelas) + 1} preços de fechamento."
        )
    resumo_temporal, recomendacao = salvar_resultados_temporais(
        metricas_temporais, pasta_saida, deslocamento=deslocamento
    )
    if not resumo_temporal.empty:
        log("\nResumo comparativo:")
        log(resumo_temporal.round(4).to_string(index=False))
    log(f"\nQUALIDADE: {recomendacao}")
    log("\n✅ Análise concluída! Imagens salvas na pasta de saída.")


# ── Interface Gráfica ─────────────────────────────────────────────────────────
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Análise de Redes B3")
        self.resizable(True, True)
        self.configure(bg="#1a1a2e")
        self._build_ui()
        self.minsize(760, 660)

    def _build_ui(self):
        BG       = "#1a1a2e"
        CARD     = "#16213e"
        ACCENT   = "#0f3460"
        HIGHLIGHT= "#e94560"
        TEXT     = "#eaeaea"
        MUTED    = "#8892a4"
        FONT_H   = ("Consolas", 11, "bold")
        FONT_L   = ("Consolas", 10)
        FONT_S   = ("Consolas", 9)

        self.configure(bg=BG)

        # ── Cabeçalho ──
        header = tk.Frame(self, bg=HIGHLIGHT, pady=10)
        header.pack(fill="x")
        tk.Label(header, text="ANALISADOR DE ATIVOS DA B3",
                 font=("Consolas", 14, "bold"), bg=HIGHLIGHT, fg="white").pack()
        tk.Label(header, text="B3 · MST · Comunidades · Centralidade",
                 font=("Consolas", 9), bg=HIGHLIGHT, fg="#ffcccc").pack()

        # ── Painel de configuração ──
        painel = tk.Frame(self, bg=CARD, padx=20, pady=18)
        painel.pack(fill="x", padx=16, pady=(14, 0))

        def campo(parent, label, row, default):
            tk.Label(parent, text=label, font=FONT_L, bg=CARD, fg=MUTED,
                     anchor="w").grid(row=row, column=0, sticky="w", pady=4, padx=(0, 12))
            var = tk.StringVar(value=default)
            e = tk.Entry(parent, textvariable=var, font=FONT_H,
                         bg=ACCENT, fg=TEXT, insertbackground=TEXT,
                         relief="flat", bd=0, width=16)
            e.grid(row=row, column=1, sticky="w", ipady=5, padx=4)
            return var

        self.var_inicio    = campo(painel, "Data início  (AAAA-MM-DD)", 0, "2020-01-01")
        self.var_fim       = campo(painel, "Data fim     (AAAA-MM-DD)", 1, "2024-12-31")
        self.var_threshold = campo(painel, "Threshold de dados  (0–1)", 2, "0.95")
        self.var_janelas    = campo(painel, "Janelas (pregões, separadas por vírgula)", 3, "126,252,504")
        self.var_deslocamento = campo(painel, "Deslocamento (pregões)", 4, "21")

        # Pasta de saída
        tk.Label(painel, text="Pasta de saída", font=FONT_L, bg=CARD, fg=MUTED,
                 anchor="w").grid(row=5, column=0, sticky="w", pady=4, padx=(0, 12))
        self.var_pasta = tk.StringVar(value=os.path.dirname(os.path.abspath(__file__)))
        tk.Entry(painel, textvariable=self.var_pasta, font=FONT_S,
                 bg=ACCENT, fg=TEXT, insertbackground=TEXT,
                 relief="flat", bd=0, width=44).grid(row=5, column=1, columnspan=2,
                                                     sticky="ew", ipady=5, padx=4)
        painel.columnconfigure(1, weight=1)

        # ── Painel de Botões ──
        btn_frame = tk.Frame(self, bg=BG)
        btn_frame.pack(fill="x", padx=16, pady=10)

        self.btn = tk.Button(btn_frame, text="▶  EXECUTAR ANÁLISE",
                               font=("Consolas", 11, "bold"),
                               bg="#e94560", fg="white", activebackground="#c73652",
                               relief="flat", bd=0, cursor="hand2", pady=10,
                               command=self._iniciar)
        self.btn.pack(side="left", fill="x", expand=True, padx=(0, 5))

        self.btn_ver = tk.Button(btn_frame, text="🖼  EXIBIR RESULTADOS",
                               font=("Consolas", 11, "bold"),
                               bg="#0f3460", fg="white", activebackground="#16213e",
                               relief="flat", bd=0, cursor="hand2", pady=10,
                               state="disabled",
                               command=self._abrir_galeria)
        self.btn_ver.pack(side="right", fill="x", expand=True, padx=(5, 0))

        # ── Barra de progresso ──
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("custom.Horizontal.TProgressbar",
                        troughcolor=CARD, background=HIGHLIGHT,
                        darkcolor=HIGHLIGHT, lightcolor=HIGHLIGHT, bordercolor=BG)
        self.progresso = ttk.Progressbar(self, mode="indeterminate", length=200,
                                         style="custom.Horizontal.TProgressbar")
        self.progresso.pack(fill="x", padx=16)

        # ── Log / console ──
        tk.Label(self, text="  LOG DE EXECUÇÃO", font=FONT_S,
                 bg=BG, fg=MUTED, anchor="w").pack(fill="x", padx=16, pady=(10, 2))
        self.console = scrolledtext.ScrolledText(
            self, font=("Consolas", 9), bg="#0d0d1a", fg="#a8ff78",
            insertbackground="white", relief="flat", bd=0,
            state="disabled", height=18
        )
        self.console.pack(fill="both", expand=True, padx=16, pady=(0, 16))

    # ── Helpers de UI ─────────────────────────────────────────────────────────
    def _log(self, msg):
        def _write():
            self.console.configure(state="normal")
            self.console.insert("end", msg + "\n")
            self.console.see("end")
            self.console.configure(state="disabled")
        self.after(0, _write)

    def _set_rodando(self, rodando: bool):
        def _update():
            if rodando:
                self.btn.configure(state="disabled", text="⏳  Processando...")
                self.progresso.start(12)
            else:
                self.btn.configure(state="normal", text="▶  EXECUTAR ANÁLISE")
                self.progresso.stop()
        self.after(0, _update)

    # ── Validação e disparo ───────────────────────────────────────────────────
    def _iniciar(self):
        inicio    = self.var_inicio.get().strip()
        fim       = self.var_fim.get().strip()
        pasta     = self.var_pasta.get().strip()

        try:
            threshold = float(self.var_threshold.get().strip())
            assert 0 < threshold <= 1
        except (ValueError, AssertionError):
            messagebox.showerror("Erro", "Threshold deve ser um número entre 0 e 1 (ex: 0.95)")
            return

        try:
            janelas, deslocamento = validar_configuracao_janelas(
                self.var_janelas.get().split(","),
                self.var_deslocamento.get().strip(),
            )
        except ValueError as erro:
            messagebox.showerror("Erro", str(erro))
            return

        import re
        fmt = r"^\d{4}-\d{2}-\d{2}$"
        if not re.match(fmt, inicio) or not re.match(fmt, fim):
            messagebox.showerror("Erro", "Use o formato AAAA-MM-DD para as datas.")
            return
        if inicio >= fim:
            messagebox.showerror("Erro", "A data de início deve ser anterior à data de fim.")
            return
        if not os.path.isdir(pasta):
            messagebox.showerror("Erro", f"Pasta não encontrada:\n{pasta}")
            return

        self._set_rodando(True)
        t = threading.Thread(
            target=self._worker,
            args=(inicio, fim, threshold, pasta, janelas, deslocamento),
            daemon=True
        )
        t.start()

    def _worker(self, inicio, fim, threshold, pasta, janelas, deslocamento):
        try:
            executar_analise(
                inicio,
                fim,
                threshold,
                pasta,
                self._log,
                janelas=janelas,
                deslocamento=deslocamento,
            )
            self.after(0, lambda: self.btn_ver.configure(state="normal"))
        except Exception as e:
            self._log(f"\n❌ ERRO: {e}")
            import traceback
            self._log(traceback.format_exc())
        finally:
            self._set_rodando(False)

    # ── Galeria ───────────────────────────────────────────────────────────────
    def _abrir_galeria(self):
        pasta = self.var_pasta.get().strip()
        arquivos = [
            "0_histograma_correlacoes.png",   # ← novo: primeiro na galeria
            "1_matriz_correlacao.png",
            "extra_comparacao_grafo_mst.png",
            "2_mst_girvan_newman.png",
            "3_mst_louvain.png",
            "6_comparacao_janelas_temporais.png",
            "7_estabilidade_comunidades.png",
        ]

        janela_fotos = tk.Toplevel(self)
        janela_fotos.title("Galeria de Resultados")
        janela_fotos.geometry("1000x700")
        janela_fotos.configure(bg="#1a1a2e")

        canvas = tk.Canvas(janela_fotos, bg="#1a1a2e", highlightthickness=0)
        scroll_y = tk.Scrollbar(janela_fotos, orient="vertical", command=canvas.yview)
        frame_fotos = tk.Frame(canvas, bg="#1a1a2e")

        frame_fotos.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=frame_fotos, anchor="nw")
        canvas.configure(yscrollcommand=scroll_y.set)

        for nome in arquivos:
            caminho = os.path.join(pasta, nome)
            if os.path.exists(caminho):
                try:
                    img = Image.open(caminho)
                    img.thumbnail((900, 900))
                    img_tk = ImageTk.PhotoImage(img)

                    lbl_titulo = tk.Label(frame_fotos, text=f"📊 {nome}",
                                          font=("Consolas", 12, "bold"),
                                          bg="#1a1a2e", fg="#e94560", pady=10)
                    lbl_titulo.pack()

                    lbl_img = tk.Label(frame_fotos, image=img_tk, bg="#1a1a2e")
                    lbl_img.image = img_tk
                    lbl_img.pack(pady=(0, 30))
                except Exception as e:
                    print(f"Erro ao carregar {nome}: {e}")

        canvas.pack(side="left", fill="both", expand=True)
        scroll_y.pack(side="right", fill="y")


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = App()
    app.mainloop()
