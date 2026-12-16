import asyncio
import json
import unittest
import zipfile
from io import BytesIO
from unittest.mock import patch
from backend import importar
from backend.storage import connect, DATABASE
from .asgi import get

EDU = (importar.COMPLEMENTO/'pesquisa_13_14.json').exists()


class TestAPI(unittest.TestCase):
    def call(self, path, status=200):
        code,body=asyncio.run(get('/api/v1/'+path))
        self.assertEqual(code,status)
        return body

    def test_inventory(self):
        conn=connect()
        self.addCleanup(conn.close)
        with zipfile.ZipFile(importar.ZIP) as z:
            records=json.loads(z.read(importar.P+'observacoes_rr.json'))
            self.assertEqual(len(records),6521)
            for x in records:
                actual=conn.execute("""SELECT value,note,url FROM observations o
                    JOIN sources s ON o.source=s.id WHERE o.id=? AND code=? AND year=?""",
                    (x['indicador'],x['codigo_ibge'],x['periodo'])).fetchone()
                self.assertEqual((actual[0],json.loads(actual[1]),actual[2]),
                                 (x['valor_original'],x['nota'],x['url'].strip()))
        self.assertEqual(conn.execute('SELECT count(*) FROM observations WHERE available').fetchone()[0],
                         26788 if EDU else 6523)
        self.assertGreater(conn.execute("SELECT count(*) FROM observations WHERE available AND value='0'").fetchone()[0],0)
        self.assertGreaterEqual(conn.execute('SELECT count(*) FROM observations WHERE NOT available').fetchone()[0],14)

    def test_routes(self):
        d=json.loads(self.call('catalogo'))
        self.assertEqual(len(d['items']),283 if EDU else 149)
        self.assertEqual(len(d['places']),16)
        for c in d['places']:
            rows=json.loads(self.call('panorama?localidade='+c))['rows']
            self.assertTrue(any(r['code']==c and r['id']=='122232' for r in rows))
        r=json.loads(self.call('indicadores?q=populacao&periodo=2022&limite=1'))
        self.assertEqual(len(r['rows']),1)
        self.assertGreater(r['total'],1)
        self.assertEqual(json.loads(self.call('serie?indicador=29171'))['rows'][0]['value'],'761012')
        self.call('comparacao?municipios=14',422)
        self.call('indicadores?limite=501',422)

    def test_exports(self):
        path='comparacao?indicador=pib&periodo=2023'
        self.assertEqual(json.loads(self.call(path))['coverage'],15)
        self.assertIn(b'Boa Vista',self.call(path+'&formato=csv'))
        with zipfile.ZipFile(BytesIO(self.call(path+'&formato=xlsx'))) as z:
            self.assertIsNone(z.testzip())
            self.assertEqual(z.read('xl/worksheets/sheet1.xml').count(b'<row>'),16)

    def test_refresh_failure(self):
        before=DATABASE.read_bytes()
        with patch.object(importar,'urlopen',side_effect=OSError('offline')):
            with self.assertRaises(OSError):
                importar.build(True)
        self.assertEqual(before,DATABASE.read_bytes())

    def test_documents(self):
        code,body=asyncio.run(get('/openapi.json'))
        self.assertEqual(code,200)
        self.assertIn('/api/v1/catalogo',json.loads(body)['paths'])

    def test_topics(self):
        data=json.loads(self.call('indicadores?categoria=Gest%C3%A3o+p%C3%BAblica'))
        self.assertEqual({r['id'] for r in data['rows']},{'28141','29749','62876'})
        pib=json.loads(self.call('indicadores?q=PIB'))
        self.assertIn('pib',[r['id'] for r in pib['rows']])

    @unittest.skipUnless(EDU,'cache local do complemento de Educação ausente')
    def test_education(self):
        edu=json.loads(self.call('indicadores?categoria=Educa%C3%A7%C3%A3o&limite=500'))
        self.assertGreaterEqual(edu['total'],129)
        by_id={r['id']:r for r in edu['rows']}
        for indicator,value in [('78187','5.7'),('78192','4.2'),('5913','25921'),
                                ('5929','6273'),('5934','2450'),('5950','669'),
                                ('5955','183')]:
            self.assertEqual(by_id[indicator]['value'],value)
        self.assertEqual(by_id['78187']['year'],'2025')
        self.assertTrue(by_id['78187']['quantitative'])
        self.assertIsNotNone(by_id['78187']['previous'])
        self.assertGreater(len(by_id['78187']['history']),5)
