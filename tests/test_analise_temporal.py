import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from analise_temporal import (
    analisar_janelas_moveis,
    gerar_janelas_moveis,
    resumir_qualidade,
    salvar_resultados_temporais,
    validar_configuracao_janelas,
)


def retornos_sinteticos(n=600, seed=7):
    """Duas comunidades econômicas claras, com ruído idiossincrático."""
    rng = np.random.default_rng(seed)
    mercado = rng.normal(0, 0.005, n)
    fator_a = rng.normal(0, 0.012, n)
    fator_b = rng.normal(0, 0.012, n)
    dados = {
        "A1.SA": mercado + fator_a + rng.normal(0, 0.002, n),
        "A2.SA": mercado + fator_a + rng.normal(0, 0.002, n),
        "B1.SA": mercado + fator_b + rng.normal(0, 0.002, n),
        "B2.SA": mercado + fator_b + rng.normal(0, 0.002, n),
    }
    indice = pd.bdate_range("2020-01-02", periods=n)
    return pd.DataFrame(dados, index=indice)


class TestConfiguracao(unittest.TestCase):
    def test_normaliza_ordena_e_remove_repeticoes(self):
        self.assertEqual(
            validar_configuracao_janelas([504, 126, 252, 126], "21"),
            ((126, 252, 504), 21),
        )

    def test_rejeita_parametros_invalidos(self):
        with self.assertRaises(ValueError):
            validar_configuracao_janelas([], 21)
        with self.assertRaises(ValueError):
            validar_configuracao_janelas([1, 252], 21)
        with self.assertRaises(ValueError):
            validar_configuracao_janelas([252], 0)


class TestJanelasMoveis(unittest.TestCase):
    def test_gera_apenas_janelas_completas_e_deslocadas(self):
        dados = retornos_sinteticos(n=30)
        janelas = list(gerar_janelas_moveis(dados, tamanho=10, deslocamento=5))
        self.assertEqual(len(janelas), 5)
        self.assertTrue(all(len(janela) == 10 for janela in janelas))
        self.assertEqual(janelas[1].index[-1], dados.index[14])

    def test_quantidade_de_avaliacoes_por_horizonte(self):
        dados = retornos_sinteticos()
        setores = {
            "A1.SA": "A",
            "A2.SA": "A",
            "B1.SA": "B",
            "B2.SA": "B",
        }
        resultado = analisar_janelas_moveis(
            dados, setores, janelas=(126, 252, 504), deslocamento=21
        )
        contagens = resultado.groupby("janela_pregoes").size().to_dict()
        self.assertEqual(contagens, {126: 23, 252: 17, 504: 5})
        self.assertTrue((resultado["observacoes"] == resultado["janela_pregoes"]).all())

    def test_comunidades_sinteticas_sao_estaveis_e_coerentes(self):
        dados = retornos_sinteticos()
        setores = {
            "A1.SA": "A",
            "A2.SA": "A",
            "B1.SA": "B",
            "B2.SA": "B",
        }
        resultado = analisar_janelas_moveis(
            dados, setores, janelas=(126, 252), deslocamento=21
        )
        self.assertGreater(resultado["nmi_setores"].mean(), 0.90)
        self.assertGreater(resultado["estabilidade_nmi_anterior"].mean(), 0.90)
        self.assertTrue(resultado["modularidade_louvain"].between(0, 1).all())

    def test_resumo_e_artefatos_de_saida(self):
        dados = retornos_sinteticos()
        setores = {nome: nome[0] for nome in dados.columns}
        metricas = analisar_janelas_moveis(
            dados, setores, janelas=(126, 252, 504), deslocamento=21
        )
        resumo = resumir_qualidade(metricas)
        self.assertEqual(resumo["janela_pregoes"].tolist(), [126, 252, 504])
        self.assertTrue(resumo["indice_qualidade"].between(0, 100).all())

        with tempfile.TemporaryDirectory() as pasta:
            resumo_salvo, recomendacao = salvar_resultados_temporais(
                metricas, pasta, deslocamento=21
            )
            self.assertFalse(resumo_salvo.empty)
            self.assertIn("pregões", recomendacao)
            esperados = {
                "4_metricas_janelas_temporais.csv",
                "5_resumo_janelas_temporais.csv",
                "6_comparacao_janelas_temporais.png",
                "7_estabilidade_comunidades.png",
                "8_relatorio_qualidade_janelas.txt",
            }
            self.assertTrue(
                esperados.issubset({arquivo.name for arquivo in Path(pasta).iterdir()})
            )


if __name__ == "__main__":
    unittest.main()
