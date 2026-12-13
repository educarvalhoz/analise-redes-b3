"""Validação estatística e robustez das redes e comunidades.

Assim como ``analise_temporal``, este módulo não baixa dados nem depende da
interface gráfica, o que permite testar cada procedimento isoladamente.
"""

from __future__ import annotations

from itertools import combinations
from typing import Mapping, Sequence

import networkx as nx
import numpy as np
import pandas as pd
from sklearn.metrics import normalized_mutual_info_score


def construir_grafo_completo(correlacao: pd.DataFrame) -> nx.Graph:
    """Grafo completo com distância de Mantegna e similaridade em cada aresta.

    ``weight`` guarda a distância d_ij = sqrt(2(1 - rho_ij)), usada pela MST.
    ``similaridade`` guarda max(rho_ij, 0), usada nas métricas em que um peso
    maior deve significar uma ligação mais forte (autovetor e modularidade).
    """
    nomes = list(correlacao.columns)
    valores = correlacao.to_numpy()
    grafo = nx.Graph()
    grafo.add_nodes_from(nomes)
    for i, j in combinations(range(len(nomes)), 2):
        rho = float(np.clip(valores[i, j], -1.0, 1.0))
        grafo.add_edge(
            nomes[i],
            nomes[j],
            weight=float(np.sqrt(2.0 * (1.0 - rho))),
            similaridade=max(rho, 0.0),
        )
    return grafo


def girvan_newman_max_modularidade(
    grafo: nx.Graph, weight: str = "similaridade", max_comunidades: int = 20
) -> tuple[tuple[frozenset, ...], float, list[tuple[int, float]]]:
    """Percorre o dendrograma do Girvan-Newman e escolhe a partição de maior Q.

    Retorna a partição escolhida, sua modularidade e o histórico
    ``[(n_comunidades, Q), ...]`` de todos os níveis avaliados.
    """
    if grafo.number_of_nodes() < 2:
        raise ValueError("O grafo precisa de ao menos 2 vértices.")
    historico: list[tuple[int, float]] = []
    melhor, melhor_q = None, -np.inf
    for particao in nx.community.girvan_newman(grafo):
        particao = tuple(frozenset(c) for c in particao)
        q = nx.community.modularity(grafo, particao, weight=weight)
        historico.append((len(particao), float(q)))
        if q > melhor_q:
            melhor, melhor_q = particao, q
        if len(particao) >= max_comunidades:
            break
    return melhor, float(melhor_q), historico


def nmi_teste_permutacao(
    rotulos_reais: Sequence, rotulos_particao: Sequence, n_permutacoes: int = 1000, semente: int = 42
) -> dict[str, float]:
    """Compara o NMI observado com o de partições aleatórias (modelo nulo).

    Os rótulos da partição são embaralhados ``n_permutacoes`` vezes, mantendo
    o número e o tamanho das comunidades. O p-valor é a fração de permutações
    com NMI maior ou igual ao observado (com correção +1).
    """
    reais = np.asarray(rotulos_reais)
    particao = np.asarray(rotulos_particao)
    if len(reais) != len(particao) or len(reais) < 2:
        raise ValueError("Os rótulos devem ter o mesmo tamanho (>= 2).")
    if n_permutacoes < 1:
        raise ValueError("Use ao menos uma permutação.")
    observado = normalized_mutual_info_score(reais, particao)
    gerador = np.random.default_rng(semente)
    nulos = np.array([
        normalized_mutual_info_score(reais, gerador.permutation(particao))
        for _ in range(n_permutacoes)
    ])
    desvio = nulos.std(ddof=1) if n_permutacoes > 1 else 0.0
    return {
        "nmi": float(observado),
        "nmi_nulo_medio": float(nulos.mean()),
        "nmi_nulo_dp": float(desvio),
        "z": float((observado - nulos.mean()) / desvio) if desvio > 0 else np.nan,
        "p_valor": float((np.sum(nulos >= observado) + 1) / (n_permutacoes + 1)),
    }


def tabela_comunidade_setor(
    mapa_comunidades: Mapping[str, int], setor_do_ativo: Mapping[str, str]
) -> pd.DataFrame:
    """Tabela cruzada setor x comunidade (número de ativos), com totais."""
    ativos = [a for a in mapa_comunidades if a in setor_do_ativo]
    tabela = pd.crosstab(
        pd.Series([setor_do_ativo[a] for a in ativos], name="Setor"),
        pd.Series([mapa_comunidades[a] for a in ativos], name="Comunidade"),
        margins=True,
        margins_name="Total",
    )
    return tabela


def sobreposicao_arestas(arvore_a: nx.Graph, arvore_b: nx.Graph) -> float:
    """Fração das arestas de ``arvore_a`` que também estão em ``arvore_b``."""
    arestas_a = {frozenset(e) for e in arvore_a.edges()}
    if not arestas_a:
        return np.nan
    arestas_b = {frozenset(e) for e in arvore_b.edges()}
    return len(arestas_a & arestas_b) / len(arestas_a)


def mst_de_correlacao(correlacao: pd.DataFrame) -> nx.Graph:
    """MST (Kruskal) da distância de Mantegna para uma matriz de correlação."""
    return nx.minimum_spanning_tree(construir_grafo_completo(correlacao), weight="weight")


def ordem_por_setor(ativos: Sequence[str], setor_do_ativo: Mapping[str, str]) -> list[str]:
    """Ordena ativos por setor (ordem de primeira aparição) para o heatmap."""
    setores = list(dict.fromkeys(setor_do_ativo.get(a, "?") for a in ativos))
    return sorted(ativos, key=lambda a: (setores.index(setor_do_ativo.get(a, "?")), a))
