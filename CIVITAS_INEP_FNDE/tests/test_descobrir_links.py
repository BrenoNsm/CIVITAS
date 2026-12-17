import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from descobrir_links import extrair, permitido


class DescobertaTests(unittest.TestCase):
    def test_links_e_deduplicacao(self):
        html = """<h2>2024</h2>
        <a href="https://download.inep.gov.br/dados_abertos/censo.zip">Censo</a>
        <a href="https://download.inep.gov.br/dados_abertos/censo.zip#x">Duplicado</a>
        <a href="/inep/pt-br/acesso-a-informacao/dados-abertos/indicadores-educacionais">Indicadores</a>
        <a href="https://outro.com/dados.zip">Não autorizado</a>"""
        links = extrair(html, "https://www.gov.br/inep/")
        self.assertEqual(len(links), 2)
        self.assertEqual(links[0]["anos_candidatos"], ["2024"])
        self.assertEqual(links[0]["tipo"], "arquivo_candidato")
        self.assertEqual(links[1]["tipo"], "pagina_intermediaria_candidata")

    def test_urls(self):
        self.assertFalse(permitido("https://www.gov.br.evil.com/dados.zip"))
        self.assertFalse(permitido("https://www.gov.br:8080/dados.zip"))
        self.assertFalse(permitido("https://user@www.gov.br/dados.zip"))
        self.assertFalse(permitido("http://www.gov.br/dados.zip"))
        self.assertTrue(permitido("https://download.inep.gov.br/dados.zip"))

    def test_gzip_e_query(self):
        links = extrair('<a href="/arquivo.txt.gz?download=1">Dados</a>',
                        "https://www.fnde.gov.br/portal/")
        self.assertEqual(links[0]["tipo"], "arquivo_candidato")
        self.assertTrue(links[0]["url"].endswith("?download=1"))

    def test_pagina_sem_links(self):
        self.assertEqual(extrair("<html><script>app()</script></html>",
                                 "https://www.fnde.gov.br/"), [])


if __name__ == "__main__":
    unittest.main()
