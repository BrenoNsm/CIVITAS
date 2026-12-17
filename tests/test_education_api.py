import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from backend import educacao, main


class EducationApiTests(unittest.TestCase):
    def test_coverage_and_page_use_only_local_rows(self):
        with tempfile.TemporaryDirectory() as root:
            with patch.object(educacao,'STATE',Path(root)/'state.sqlite'):
                with educacao.connect() as db:
                    db.execute("INSERT INTO census_schools VALUES(2024,'00123','1400233','Escola', '3','1','https://download.inep.gov.br/a.zip','hash')")
                    db.execute("INSERT INTO census_values VALUES(2024,'00123','QT_MAT_BAS','0')")
                    db.execute("INSERT INTO ideb_municipal VALUES(2025,'anos_iniciais','1400233','Municipal','5.2','https://download.inep.gov.br/b.zip','hash')")
                    db.commit()
                with patch.object(main,'education_connect',educacao.connect):
                    self.assertEqual(main.cobertura_educacao(),{'censo':[2024],'ideb':[2025]})
                    censo=main.escolas_censo(2024,'1400233',0,10,'')
                    self.assertEqual(censo['rows'][0]['values']['QT_MAT_BAS'],'0')
                    self.assertEqual(censo['total'],1)
                    ideb=main.ideb_municipios(2025,'1400233',0,10,'')
                    self.assertEqual(ideb['rows'][0]['raw_value'],'5.2')
                    self.assertEqual(main.escolas_censo(2024,'1400233',0,10,'inexistente')['total'],0)
                    self.assertEqual(main.escolas_censo(2024,'1400233',0,10,'escola')['total'],1)


if __name__ == '__main__':
    unittest.main()
