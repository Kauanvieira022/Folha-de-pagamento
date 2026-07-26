import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import main
from colaborador import Colaborador
from financas import Financas


class ColaboradorTests(unittest.TestCase):

    def test_rejeita_salarios_nao_finitos(self):
        for salario in (float("nan"), float("inf"), -float("inf")):
            with self.subTest(salario=salario):
                with self.assertRaises(ValueError):
                    Colaborador("Ana", "Dev", salario, 1)

    def test_rejeita_dependentes_que_nao_sejam_inteiros(self):
        for dependentes in (1.5, True, "1"):
            with self.subTest(dependentes=dependentes):
                with self.assertRaises(ValueError):
                    Colaborador(
                        "Ana",
                        "Dev",
                        2000,
                        1,
                        dependentes=dependentes
                    )

    def test_normaliza_campos_e_remove_beneficios_duplicados(self):
        colaborador = Colaborador(
            "  Ana  ",
            "  Dev  ",
            2000,
            1,
            beneficios=["Vale Transporte", "Vale Transporte"]
        )

        self.assertEqual("Ana", colaborador.nome)
        self.assertEqual("Dev", colaborador.cargo)
        self.assertEqual(["Vale Transporte"], colaborador.beneficios)


class InterfaceTests(unittest.TestCase):

    @patch("builtins.input", return_value="1, 1, 2")
    def test_escolher_beneficios_nao_repete_opcoes(self, _input):
        with patch("sys.stdout", new=io.StringIO()):
            beneficios = main.escolher_beneficios()

        self.assertEqual(
            ["Vale Transporte", "Vale Refeição"],
            beneficios
        )

    @patch("builtins.input", return_value="0")
    def test_gerar_holerite_rejeita_indice_zero(self, _input):
        colaborador = Colaborador("Ana", "Dev", 2000, 1)

        with (
            patch(
                "main.carregar_colaboradores",
                return_value=[colaborador]
            ),
            patch("main.listar"),
            patch("sys.stdout", new=io.StringIO()) as saida
        ):
            main.gerar_holerite()

        self.assertIn("Índice inválido.", saida.getvalue())
        self.assertNotIn("HOLERITE", saida.getvalue())


class FinancasTests(unittest.TestCase):

    def criar_financas(self, salario, dependentes=0):
        return Financas(
            Colaborador(
                "Ana",
                "Dev",
                salario,
                1,
                dependentes=dependentes
            )
        )

    def test_inss_usa_faixas_progressivas_e_teto_de_2026(self):
        self.assertEqual(
            988.09,
            self.criar_financas(10000).calcular_inss()
        )

    def test_irrf_e_isento_ate_cinco_mil_em_2026(self):
        self.assertEqual(
            0,
            self.criar_financas(5000).calcular_irrf()
        )

    def test_irrf_aplica_reducao_gradual_ate_7350(self):
        self.assertEqual(
            754.75,
            self.criar_financas(7000).calcular_irrf()
        )


class PersistenciaTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "folha.db"
        self.db_patch = patch("main.DB_PATH", self.db_path)
        self.db_patch.start()
        main.criar_tabelas()

    def tearDown(self):
        self.db_patch.stop()
        self.temp_dir.cleanup()

    def test_salva_e_carrega_sem_duplicar_beneficios(self):
        colaborador = Colaborador(
            "Ana",
            "Dev",
            2000,
            0,
            beneficios=["Vale Transporte", "Vale Transporte"]
        )

        main.salvar_colaborador(colaborador)
        carregados = main.carregar_colaboradores()

        self.assertEqual(1, len(carregados))
        self.assertEqual(["Vale Transporte"], carregados[0].beneficios)

        with main.conectar() as conn:
            total_vinculos = conn.execute(
                "SELECT COUNT(*) FROM colaborador_beneficios"
            ).fetchone()[0]

        self.assertEqual(1, total_vinculos)

    def test_conexao_habilita_chaves_estrangeiras(self):
        with main.conectar() as conn:
            foreign_keys = conn.execute(
                "PRAGMA foreign_keys"
            ).fetchone()[0]

        self.assertEqual(1, foreign_keys)


if __name__ == "__main__":
    unittest.main()
