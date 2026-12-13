import unittest

import networkx as nx
import numpy as np
import pandas as pd

from validacao import (
    construir_grafo_completo,
    girvan_newman_max_modularidade,
    mst_de_correlacao,
    nmi_teste_permutacao,
    ordem_por_setor,
    sobreposicao_arestas,
    tabela_comunidade_setor,
)


def correlacao_sintetica(n=800, seed=3):
    """Três blocos de ativos com fatores próprios e um fator de mercado comum."""
    rng = np.random.default_rng(seed)
    mercado = rng.normal(0, 0.004, n)
    dados = {}
    for bloco in "ABC":
        fator = rng.normal(0, 0.012, n)
        for k in range(1, 5):
            dados[f"{bloco}{k}"] = mercado + fator + rng.normal(0, 0.004, n)
    retornos = pd.DataFrame(dados)
    return retornos, retornos.corr()


SETOR = {f"{b}{k}": f"Setor {b}" for b in "ABC" for k in range(1, 5)}


class TestGrafo(unittest.TestCase):
    def test_pesos_distancia_e_similaridade(self):
        _, corr = correlacao_sintetica()
        grafo = construir_grafo_completo(corr)
        self.assertEqual(grafo.number_of_edges(), 12 * 11 // 2)
        rho = corr.loc["A1", "A2"]
        dados = grafo["A1"]["A2"]
        self.assertAlmostEqual(dados["weight"], np.sqrt(2 * (1 - rho)))
        self.assertAlmostEqual(dados["similaridade"], max(rho, 0))
        self.assertTrue(all(d["similaridade"] >= 0 for _, _, d in grafo.edges(data=True)))

    def test_mst_tem_n_menos_1_arestas(self):
        _, corr = correlacao_sintetica()
        mst = mst_de_correlacao(corr)
        self.assertEqual(mst.number_of_edges(), 11)
        self.assertTrue(nx.is_tree(mst))


class TestComunidades(unittest.TestCase):
    def test_girvan_newman_escolhe_maior_modularidade(self):
        _, corr = correlacao_sintetica()
        mst = mst_de_correlacao(corr)
        particao, q, historico = girvan_newman_max_modularidade(mst, max_comunidades=8)
        self.assertAlmostEqual(q, max(qq for _, qq in historico))
        # Em árvores a modularidade pode favorecer grupos menores, então um
        # bloco pode ser dividido; o essencial é nenhuma comunidade misturar blocos.
        self.assertGreaterEqual(len(particao), 3)
        for comunidade in particao:
            self.assertEqual(len({no[0] for no in comunidade}), 1)

    def test_nmi_permutacao_distingue_estrutura_de_acaso(self):
        ativos = sorted(SETOR)
        reais = [SETOR[a] for a in ativos]
        perfeito = nmi_teste_permutacao(reais, [a[0] for a in ativos], n_permutacoes=500)
        self.assertAlmostEqual(perfeito["nmi"], 1.0)
        self.assertLess(perfeito["p_valor"], 0.01)
        self.assertGreater(perfeito["z"], 3)

        aleatorio = list(np.random.default_rng(0).permutation([a[0] for a in ativos]))
        resultado = nmi_teste_permutacao(reais, aleatorio, n_permutacoes=500)
        self.assertGreaterEqual(resultado["p_valor"], 0.0)
        self.assertLessEqual(resultado["p_valor"], 1.0)
        with self.assertRaises(ValueError):
            nmi_teste_permutacao(reais, reais[:-1])

    def test_tabela_comunidade_setor_soma_os_ativos(self):
        mapa = {a: (0 if a[0] in "AB" else 1) for a in SETOR}
        tabela = tabela_comunidade_setor(mapa, SETOR)
        self.assertEqual(tabela.loc["Total", "Total"], 12)
        self.assertEqual(tabela.loc["Setor C", 1], 4)


class TestRobustez(unittest.TestCase):
    def test_sobreposicao_de_arestas(self):
        retornos, corr = correlacao_sintetica()
        mst = mst_de_correlacao(corr)
        self.assertEqual(sobreposicao_arestas(mst, mst), 1.0)
        mst_spearman = mst_de_correlacao(retornos.corr(method="spearman"))
        self.assertGreaterEqual(sobreposicao_arestas(mst, mst_spearman), 0.5)

    def test_ordem_por_setor_agrupa_setores(self):
        ativos = ["C1", "A2", "B1", "A1", "C2"]
        setores = {a: a[0] for a in ativos}
        self.assertEqual(ordem_por_setor(ativos, setores), ["C1", "C2", "A1", "A2", "B1"])


if __name__ == "__main__":
    unittest.main()
