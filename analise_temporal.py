"""Análise de comunidades em janelas móveis de pregões.

As funções deste módulo não baixam dados nem dependem da interface gráfica. Isso
permite testar a metodologia separadamente e reutilizar os log-retornos que já
foram limpos pela aplicação principal.
"""

from __future__ import annotations

import os
from typing import Callable, Iterable, Mapping, Sequence

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
import pandas as pd
import community as community_louvain
from sklearn.metrics import normalized_mutual_info_score


JANELAS_PADRAO = (126, 252, 504)
DESLOCAMENTO_PADRAO = 21


def validar_configuracao_janelas(
    janelas: Iterable[int], deslocamento: int
) -> tuple[tuple[int, ...], int]:
    """Normaliza e valida tamanhos de janela e deslocamento em pregões."""
    try:
        janelas_normalizadas = tuple(sorted({int(valor) for valor in janelas}))
        deslocamento = int(deslocamento)
    except (TypeError, ValueError) as exc:
        raise ValueError("Janelas e deslocamento devem ser números inteiros.") from exc

    if not janelas_normalizadas or any(valor < 2 for valor in janelas_normalizadas):
        raise ValueError("Informe ao menos uma janela com 2 ou mais pregões.")
    if deslocamento < 1:
        raise ValueError("O deslocamento deve ser de pelo menos 1 pregão.")
    return janelas_normalizadas, deslocamento


def gerar_janelas_moveis(
    retornos: pd.DataFrame, tamanho: int, deslocamento: int
):
    """Gera somente janelas completas, avançando pelo número de pregões pedido."""
    if tamanho < 2 or deslocamento < 1:
        raise ValueError("Tamanho >= 2 e deslocamento >= 1 são obrigatórios.")
    for fim in range(tamanho, len(retornos) + 1, deslocamento):
        yield retornos.iloc[fim - tamanho : fim]


def _particao_louvain(correlacao: pd.DataFrame) -> tuple[dict[str, int], float]:
    grafo = nx.Graph()
    nomes = list(correlacao.columns)
    grafo.add_nodes_from(nomes)
    valores = correlacao.to_numpy()

    for i in range(len(nomes)):
        for j in range(i + 1, len(nomes)):
            peso = float(valores[i, j])
            if np.isfinite(peso) and peso > 0:
                grafo.add_edge(nomes[i], nomes[j], weight=peso)

    if grafo.number_of_edges() == 0:
        return {nome: i for i, nome in enumerate(nomes)}, 0.0

    particao = community_louvain.best_partition(
        grafo, weight="weight", random_state=42
    )
    modularidade = community_louvain.modularity(
        particao, grafo, weight="weight"
    )
    return particao, float(modularidade)


def _nmi_particoes(
    anterior: Mapping[str, int] | None, atual: Mapping[str, int]
) -> float:
    if not anterior:
        return np.nan
    ativos = sorted(set(anterior).intersection(atual))
    if len(ativos) < 2:
        return np.nan
    return float(
        normalized_mutual_info_score(
            [anterior[ativo] for ativo in ativos],
            [atual[ativo] for ativo in ativos],
        )
    )


def _nmi_setores(
    particao: Mapping[str, int], setor_do_ticker: Mapping[str, str]
) -> float:
    ativos = [ativo for ativo in particao if ativo in setor_do_ticker]
    if len(ativos) < 2:
        return np.nan
    return float(
        normalized_mutual_info_score(
            [setor_do_ticker[ativo] for ativo in ativos],
            [particao[ativo] for ativo in ativos],
        )
    )


def analisar_janelas_moveis(
    log_retornos: pd.DataFrame,
    setor_do_ticker: Mapping[str, str],
    janelas: Sequence[int] = JANELAS_PADRAO,
    deslocamento: int = DESLOCAMENTO_PADRAO,
    log_fn: Callable[[str], None] | None = None,
) -> pd.DataFrame:
    """Calcula qualidade e estabilidade das comunidades em janelas móveis."""
    janelas, deslocamento = validar_configuracao_janelas(janelas, deslocamento)
    if log_retornos.empty:
        raise ValueError("Não há log-retornos para a análise temporal.")
    if not log_retornos.index.is_monotonic_increasing:
        log_retornos = log_retornos.sort_index()

    registros: list[dict[str, object]] = []
    for tamanho in janelas:
        anterior = None
        quantidade = max(0, ((len(log_retornos) - tamanho) // deslocamento) + 1)
        if log_fn:
            log_fn(f"  Janela de {tamanho} pregões: {quantidade} avaliações")

        for sequencia, janela in enumerate(
            gerar_janelas_moveis(log_retornos, tamanho, deslocamento), start=1
        ):
            # Remove ativos sem variabilidade ou com observações insuficientes
            # dentro da janela; isso evita correlações indefinidas.
            validos = janela.columns[
                (janela.notna().sum() >= tamanho) & (janela.std(ddof=0) > 0)
            ]
            amostra = janela.loc[:, validos]
            correlacao = amostra.corr().clip(-1, 1)
            particao, modularidade = _particao_louvain(correlacao)
            triangular = correlacao.to_numpy()[
                np.triu_indices_from(correlacao.to_numpy(), k=1)
            ]
            triangular = triangular[np.isfinite(triangular)]

            registros.append(
                {
                    "janela_pregoes": tamanho,
                    "sequencia": sequencia,
                    "inicio": janela.index[0],
                    "fim": janela.index[-1],
                    "observacoes": len(janela),
                    "ativos": len(validos),
                    "correlacao_media": (
                        float(np.mean(triangular)) if len(triangular) else np.nan
                    ),
                    "correlacao_dp": (
                        float(np.std(triangular)) if len(triangular) else np.nan
                    ),
                    "modularidade_louvain": modularidade,
                    "n_comunidades": len(set(particao.values())),
                    "nmi_setores": _nmi_setores(particao, setor_do_ticker),
                    "estabilidade_nmi_anterior": _nmi_particoes(anterior, particao),
                }
            )
            anterior = particao

    return pd.DataFrame.from_records(registros)


def resumir_qualidade(metricas: pd.DataFrame) -> pd.DataFrame:
    """Resume precisão econômica, estrutura e estabilidade por janela."""
    if metricas.empty:
        return pd.DataFrame()

    resumo = (
        metricas.groupby("janela_pregoes", as_index=False)
        .agg(
            n_janelas=("sequencia", "count"),
            ativos_medios=("ativos", "mean"),
            correlacao_media=("correlacao_media", "mean"),
            modularidade_media=("modularidade_louvain", "mean"),
            nmi_setores_medio=("nmi_setores", "mean"),
            estabilidade_media=("estabilidade_nmi_anterior", "mean"),
            estabilidade_dp=("estabilidade_nmi_anterior", "std"),
        )
        .sort_values("janela_pregoes")
    )
    resumo["sensibilidade_mudancas"] = 1 - resumo["estabilidade_media"]

    # Índice diagnóstico, não uma prova estatística: combina estrutura,
    # aderência setorial e estabilidade em escalas naturalmente limitadas.
    estabilidade = resumo["estabilidade_media"].fillna(0).clip(0, 1)
    modularidade = resumo["modularidade_media"].fillna(0).clip(0, 1)
    setores = resumo["nmi_setores_medio"].fillna(0).clip(0, 1)
    cobertura = (resumo["n_janelas"] / 6).clip(upper=1)
    resumo["indice_qualidade"] = 100 * cobertura * (
        0.40 * estabilidade + 0.30 * modularidade + 0.30 * setores
    )
    resumo["classificacao"] = pd.cut(
        resumo["indice_qualidade"],
        bins=[-np.inf, 35, 60, np.inf],
        labels=["exploratória", "moderada", "alta"],
    ).astype(str)
    return resumo


def _salvar_graficos(
    metricas: pd.DataFrame, resumo: pd.DataFrame, pasta: str, deslocamento: int
) -> None:
    cores = {126: "#e94560", 252: "#0f9b8e", 504: "#4361ee"}
    # Gráfico de linhas: as métricas limitadas a [0, 1] ficam na mesma escala,
    # e o índice (0–100) ganha um painel próprio.
    fig, (ax_m, ax_q) = plt.subplots(1, 2, figsize=(14, 5.5), gridspec_kw={"width_ratios": [1.6, 1]})
    x = resumo["janela_pregoes"].astype(int)
    campos = [
        ("estabilidade_media", "Estabilidade entre janelas (NMI)", "#4361ee", "o"),
        ("nmi_setores_medio", "Aderência aos setores (NMI)", "#0f9b8e", "s"),
        ("modularidade_media", "Modularidade média (Louvain)", "#e94560", "^"),
    ]
    for campo, rotulo, cor, marcador in campos:
        ax_m.plot(x, resumo[campo], marker=marcador, markersize=8, linewidth=2, color=cor, label=rotulo)
        for xi, yi in zip(x, resumo[campo]):
            ax_m.annotate(f"{yi:.2f}".replace(".", ","), (xi, yi), textcoords="offset points", xytext=(0, 8),
                          ha="center", fontsize=9, color=cor)
    ax_m.set_ylim(0, 1.0)
    ax_m.set_ylabel("Valor médio (0 a 1)")
    ax_m.set_title("Métricas médias por horizonte")
    ax_m.legend(loc="center right", fontsize=9)
    ax_q.plot(x, resumo["indice_qualidade"], marker="o", markersize=8, linewidth=2, color="#333333")
    for xi, yi in zip(x, resumo["indice_qualidade"]):
        ax_q.annotate(f"{yi:.1f}".replace(".", ","), (xi, yi), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=9)
    ax_q.set_ylim(0, 100)
    ax_q.axhline(35, color="#999999", linestyle="--", linewidth=1)
    ax_q.axhline(60, color="#999999", linestyle="--", linewidth=1)
    ax_q.set_ylabel("Índice (0 a 100)")
    ax_q.set_title("Índice diagnóstico de qualidade")
    for ax in (ax_m, ax_q):
        ax.set_xticks(list(x))
        ax.set_xlabel("Janela (pregões)")
        ax.grid(alpha=0.25)
    fig.suptitle(
        f"Comparação das janelas temporais — deslocamento de {deslocamento} pregões"
    )
    fig.tight_layout()
    fig.savefig(os.path.join(pasta, "6_comparacao_janelas_temporais.png"), dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(13, 6))
    for tamanho, grupo in metricas.groupby("janela_pregoes"):
        ax.plot(
            pd.to_datetime(grupo["fim"]),
            grupo["estabilidade_nmi_anterior"],
            marker="o",
            markersize=3,
            linewidth=1.4,
            label=f"{tamanho} pregões",
            color=cores.get(int(tamanho)),
        )
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("NMI com a janela anterior")
    ax.set_xlabel("Fim da janela")
    ax.set_title("Estabilidade mensal das comunidades")
    ax.legend()
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(os.path.join(pasta, "7_estabilidade_comunidades.png"), dpi=150)
    plt.close(fig)


def salvar_resultados_temporais(
    metricas: pd.DataFrame,
    pasta_saida: str,
    deslocamento: int = DESLOCAMENTO_PADRAO,
) -> tuple[pd.DataFrame, str]:
    """Salva dados, gráficos e relatório textual; retorna resumo e recomendação."""
    resumo = resumir_qualidade(metricas)
    if resumo.empty:
        recomendacao = "Dados insuficientes: nenhuma janela completa foi gerada."
    else:
        melhor = resumo.loc[resumo["indice_qualidade"].idxmax()]
        recomendacao = (
            f"Pelos diagnósticos calculados, {int(melhor['janela_pregoes'])} pregões "
            f"obteve o maior índice combinado ({melhor['indice_qualidade']:.1f}/100). "
            "O índice é comparativo e não substitui validação econômica fora da amostra."
        )

    metricas.to_csv(
        os.path.join(pasta_saida, "4_metricas_janelas_temporais.csv"),
        index=False,
        encoding="utf-8-sig",
    )
    resumo.to_csv(
        os.path.join(pasta_saida, "5_resumo_janelas_temporais.csv"),
        index=False,
        encoding="utf-8-sig",
    )
    if not resumo.empty:
        _salvar_graficos(metricas, resumo, pasta_saida, deslocamento)

    linhas = [
        "RELATÓRIO DE QUALIDADE DAS JANELAS TEMPORAIS",
        "=" * 52,
        f"Deslocamento: {deslocamento} pregões.",
        "NMI próximo de 1 indica maior semelhança; modularidade maior indica comunidades mais definidas.",
        "",
        resumo.round(4).to_string(index=False) if not resumo.empty else "Sem resultados.",
        "",
        recomendacao,
    ]
    with open(
        os.path.join(pasta_saida, "8_relatorio_qualidade_janelas.txt"),
        "w",
        encoding="utf-8",
    ) as arquivo:
        arquivo.write("\n".join(linhas))
    return resumo, recomendacao
