import json
import tempfile
import unittest
import zipfile
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from backend import importar


class Update(unittest.TestCase):
    def test_replay(self):
        with zipfile.ZipFile(importar.ZIP) as z, tempfile.TemporaryDirectory() as tmp:
            urls={x['url'].strip():x['arquivo'] for x in json.loads(z.read(importar.P+'fontes_resultados.json'))}

            def request(url,timeout):
                if url.endswith('/pesquisas'):
                    file='pesquisas.json'
                elif url.endswith('/indicadores'):
                    file='meta_'+url.split('/')[-4]+'.json'
                elif 'agregados/5938' in url:
                    file='aggdata_5938.json'
                else:
                    file=urls[url]
                return BytesIO(z.read(importar.W+file))

            with patch.object(importar,'urlopen',request), patch.object(importar,'publish') as save, patch.object(importar,'RAW',Path(tmp)):
                importar.build(True)
                db=save.call_args.args[0]
                self.assertEqual(len(importar.validate(db)),6523)
                self.assertGreater(len(list(Path(tmp).rglob('*.json'))),15)

    def test_schedule(self):
        from datetime import datetime
        from backend.atualizar import ZONE, next_run
        now=datetime(2026,12,16,4,tzinfo=ZONE)
        self.assertEqual(next_run(now),datetime(2026,12,17,3,tzinfo=ZONE))
