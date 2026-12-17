import tempfile
import unittest
import zipfile
import io
from pathlib import Path
from unittest.mock import patch

from backend import educacao


class EducationTests(unittest.TestCase):
    def test_discovery_reuses_recent_catalog_and_archive_reuses_file(self):
        with tempfile.TemporaryDirectory() as root:
            state = Path(root)/'state.sqlite'
            with patch.object(educacao, 'STATE', state), patch.object(educacao, 'RAW', Path(root)/'raw'):
                with educacao.connect() as db:
                    educacao.register(db)
                    html = '<a href="https://download.inep.gov.br/dados_abertos/censo_2024.zip">Censo 2024</a>'
                    with patch.object(educacao, 'consultar', return_value=('https://www.gov.br/inep/',200,html)) as get:
                        self.assertEqual(educacao.discover(db,'inep_censo_escolar'), 1)
                        self.assertEqual(educacao.discover(db,'inep_censo_escolar'), 0)
                        self.assertEqual(get.call_count, 1)
                    # A complete local artifact is reused without an external request.
                    file = Path(root)/'raw.zip'
                    file.write_bytes(b'PK existing')
                    db.execute('''UPDATE distributions SET status='archived',path=?
                                  WHERE source_id='inep_censo_escolar' AND year=2024''', (str(file),))
                    db.commit()
                    with patch.object(educacao, 'build_opener', side_effect=AssertionError('network')):
                        self.assertEqual(educacao.archive(db,'inep_censo_escolar',2024), ['reutilizado'])

    def test_year_from_filename_and_local_archive(self):
        with tempfile.TemporaryDirectory() as root:
            with patch.object(educacao, 'STATE', Path(root)/'state.sqlite'), patch.object(educacao, 'RAW', Path(root)/'raw'):
                with educacao.connect() as db:
                    educacao.register(db)
                    html = '<h2>2007 a 2025</h2><a href="https://download.inep.gov.br/dados_abertos/censo_2017.zip">Censo 2017</a>'
                    with patch.object(educacao, 'consultar', return_value=('https://www.gov.br/inep/',200,html)):
                        educacao.discover(db,'inep_censo_escolar')
                    source = Path(root)/'official.zip'
                    with zipfile.ZipFile(source,'w') as z:
                        z.writestr('readme.txt','official')
                    self.assertEqual(educacao.archive(db,'inep_censo_escolar',2017,local_file=source), ['processado'])
                    self.assertEqual(educacao.archive(db,'inep_censo_escolar',2017), ['reutilizado'])

    def test_process_preserves_source_value_and_reuses_hash(self):
        with tempfile.TemporaryDirectory() as root:
            with patch.object(educacao,'STATE',Path(root)/'state.sqlite'):
                with educacao.connect() as db:
                    educacao.register(db)
                    path = Path(root)/'census.zip'
                    header = 'NU_ANO_CENSO;CO_UF;CO_MUNICIPIO;CO_ENTIDADE;NO_ENTIDADE;TP_DEPENDENCIA;TP_SITUACAO_FUNCIONAMENTO;QT_MAT_BAS;QT_MAT_INF;QT_MAT_FUND;QT_MAT_MED\n'
                    with zipfile.ZipFile(path,'w') as z:
                        z.writestr('dados/microdados_ed_basica_2024.csv',header+'2024;14;1400233;00123;Escola;3;1;0;;12;5\n')
                    db.execute("INSERT INTO distributions(source_id,year,url,status,sha256,path) VALUES(?,?,?,?,?,?)",
                               ('inep_censo_escolar',2024,'https://download.inep.gov.br/censo_2024.zip','archived','hash',str(path)))
                    db.commit()
                    self.assertEqual(educacao.process_census(db,2024)['schools'],1)
                    self.assertEqual(educacao.process_census(db,2024)['status'],'reutilizado')
                    self.assertEqual(db.execute("SELECT raw_value FROM census_values WHERE field='QT_MAT_BAS'").fetchone()[0],'0')
                    self.assertIsNone(db.execute("SELECT raw_value FROM census_values WHERE field='QT_MAT_INF'").fetchone()[0])

    def test_download_resumes_after_read_timeout(self):
        class Headers(dict):
            def get_content_type(self):
                return 'application/zip'

        class Response:
            def __init__(self, data, status, headers, fail=False):
                self.stream = io.BytesIO(data)
                self.status = status
                self.headers = Headers(headers)
                self.fail = fail
            def __enter__(self): return self
            def __exit__(self,*args): pass
            def read(self,n):
                if self.fail and self.stream.tell() > 0:
                    raise TimeoutError('read timeout')
                return self.stream.read(n)

        with tempfile.TemporaryDirectory() as root:
            path = Path(root)/'source.zip'
            with zipfile.ZipFile(path,'w') as z:
                z.writestr('data.csv','x'*2_000_000)
            data = path.read_bytes()
            cut = 1024*1024
            requests = []
            class Opener:
                def open(self,request,timeout):
                    requests.append(request.get_header('Range'))
                    if len(requests) == 1:
                        return Response(data,200,{'Content-Length':str(len(data))},True)
                    return Response(data[cut:],206,{'Content-Range':f'bytes {cut}-{len(data)-1}/{len(data)}','Content-Length':str(len(data)-cut)})
            with patch.object(educacao,'STATE',Path(root)/'state.sqlite'), patch.object(educacao,'RAW',Path(root)/'raw'):
                with educacao.connect() as db:
                    educacao.register(db)
                    db.execute("INSERT INTO distributions(source_id,year,url) VALUES(?,?,?)",
                               ('inep_censo_escolar',2025,'https://download.inep.gov.br/censo_2025.zip'))
                    db.commit()
                    with patch.object(educacao,'build_opener',return_value=Opener()), patch.object(educacao.time,'sleep'):
                        self.assertEqual(educacao.archive(db,'inep_censo_escolar',2025),['processado'])
                    self.assertEqual(requests,[None,f'bytes={cut}-'])

    def test_2025_split_tables_keep_missing_enrollments_missing(self):
        with tempfile.TemporaryDirectory() as root:
            with patch.object(educacao,'STATE',Path(root)/'state.sqlite'):
                with educacao.connect() as db:
                    educacao.register(db)
                    path = Path(root)/'census.zip'
                    header = 'NU_ANO_CENSO;CO_UF;CO_MUNICIPIO;CO_ENTIDADE;NO_ENTIDADE;TP_DEPENDENCIA;TP_SITUACAO_FUNCIONAMENTO\n'
                    matricula = 'CO_UF;CO_ENTIDADE;QT_MAT_BAS;QT_MAT_INF;QT_MAT_FUND;QT_MAT_MED\n'
                    with zipfile.ZipFile(path,'w') as z:
                        z.writestr('dados/Tabela_Escola_2025_V2.csv',header+'2025;14;1400233;00123;Escola;3;1\n2025;14;1400233;00124;Fechada;3;2\n')
                        z.writestr('dados/Tabela_Matricula_2025_V2.csv',matricula+'14;00123;0;;12;5\n')
                    db.execute("INSERT INTO distributions(source_id,year,url,status,sha256,path) VALUES(?,?,?,?,?,?)",
                               ('inep_censo_escolar',2025,'https://download.inep.gov.br/censo_2025.zip','archived','hash',str(path)))
                    db.commit()
                    self.assertEqual(educacao.process_census(db,2025)['schools'],2)
                    self.assertEqual(db.execute("SELECT raw_value FROM census_values WHERE school_code='00123' AND field='QT_MAT_BAS'").fetchone()[0],'0')
                    self.assertIsNone(db.execute("SELECT raw_value FROM census_values WHERE school_code='00124' AND field='QT_MAT_BAS'").fetchone()[0])

    def test_ideb_preserves_unavailable_marker(self):
        ns = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
        strings = ['SG_UF','CO_MUNICIPIO','REDE','VL_OBSERVADO_2025','RR','Municipal','-']
        shared = '<sst xmlns="'+ns+'">'+''.join('<si><t>'+s+'</t></si>' for s in strings)+'</sst>'
        def cell(col,row,index):
            return f'<c r="{col}{row}" t="s"><v>{index}</v></c>'
        sheet = ('<worksheet xmlns="'+ns+'"><sheetData><row r="10">'+''.join(
            cell(col,10,i) for i,col in enumerate('ABCD'))+'</row><row r="11">'+
            cell('A',11,4)+'<c r="B11"><v>1400233</v></c>'+cell('C',11,5)+cell('D',11,6)+
            '</row></sheetData></worksheet>')
        with tempfile.TemporaryDirectory() as root:
            xlsx = io.BytesIO()
            with zipfile.ZipFile(xlsx,'w') as book:
                book.writestr('xl/sharedStrings.xml',shared)
                book.writestr('xl/worksheets/sheet1.xml',sheet)
            path = Path(root)/'ideb.zip'
            with zipfile.ZipFile(path,'w') as outer:
                outer.writestr('divulgacao_anos_iniciais_municipios_2025.xlsx',xlsx.getvalue())
            with patch.object(educacao,'STATE',Path(root)/'state.sqlite'):
                with educacao.connect() as db:
                    educacao.register(db)
                    db.execute("INSERT INTO distributions(source_id,year,url,status,sha256,path) VALUES(?,?,?,?,?,?)",
                               ('inep_ideb',2025,'https://download.inep.gov.br/ideb/resultados/divulgacao_anos_iniciais_municipios_2025.zip','archived','hash',str(path)))
                    db.commit()
                    self.assertEqual(educacao.process_ideb_initial(db)['rows'],1)
                    self.assertEqual(educacao.process_ideb_initial(db)['status'],'reutilizado')
                    self.assertEqual(db.execute('SELECT raw_value FROM ideb_municipal').fetchone()[0],'-')


if __name__ == '__main__':
    unittest.main()
