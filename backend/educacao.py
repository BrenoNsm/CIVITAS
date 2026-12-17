"""Catálogo e arquivo incremental das fontes educacionais oficiais.

O banco de controle é separado do retrato IBGE, que é recriado por publish().
"""
import argparse
import csv
import hashlib
import io
import http.client
import json
import re
import sqlite3
import sys
import ssl
import time
import zipfile
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPSHandler
from urllib.error import URLError

from .storage import ROOT

INVENTORY = ROOT / 'CIVITAS_INEP_FNDE/fontes.json'
STATE = ROOT / 'data/educacao.sqlite'
RAW = ROOT / 'coletas/educacao'
INEP_INTERMEDIATE = ROOT / 'backend/certs/rnp-icpedu-gr46-ov-tls-ca-2025.pem'
sys.path.insert(0, str(ROOT / 'CIVITAS_INEP_FNDE/scripts'))
from descobrir_links import consultar, extrair, permitido, RedirecionamentoSeguro  # noqa: E402


def now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def connect():
    STATE.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(STATE)
    db.row_factory = sqlite3.Row
    db.executescript('''
        CREATE TABLE IF NOT EXISTS sources (
          id TEXT PRIMARY KEY, producer TEXT NOT NULL, kind TEXT NOT NULL,
          catalog TEXT, status TEXT NOT NULL, checked_at TEXT, error TEXT);
        CREATE TABLE IF NOT EXISTS distributions (
          source_id TEXT NOT NULL REFERENCES sources(id), year INTEGER NOT NULL,
          url TEXT NOT NULL, label TEXT, status TEXT NOT NULL DEFAULT 'candidate',
          sha256 TEXT, bytes INTEGER, path TEXT, processed_at TEXT,
          PRIMARY KEY(source_id,year,url));
        CREATE INDEX IF NOT EXISTS distributions_year ON distributions(source_id,year,status);
        CREATE TABLE IF NOT EXISTS census_schools (
          year INTEGER NOT NULL, school_code TEXT NOT NULL, municipality TEXT NOT NULL,
          name TEXT NOT NULL, dependency TEXT, functioning TEXT,
          source_url TEXT NOT NULL, source_sha256 TEXT NOT NULL,
          PRIMARY KEY(year,school_code));
        CREATE INDEX IF NOT EXISTS schools_municipality ON census_schools(municipality,year);
        CREATE TABLE IF NOT EXISTS census_values (
          year INTEGER NOT NULL, school_code TEXT NOT NULL, field TEXT NOT NULL,
          raw_value TEXT, PRIMARY KEY(year,school_code,field),
          FOREIGN KEY(year,school_code) REFERENCES census_schools(year,school_code));
        CREATE TABLE IF NOT EXISTS processed_files (
          source_id TEXT NOT NULL, year INTEGER NOT NULL, sha256 TEXT NOT NULL,
          rows INTEGER NOT NULL, completed_at TEXT NOT NULL,
          PRIMARY KEY(source_id,year,sha256));
        CREATE TABLE IF NOT EXISTS ideb_municipal (
          year INTEGER NOT NULL, stage TEXT NOT NULL, municipality TEXT NOT NULL,
          network TEXT NOT NULL, raw_value TEXT, source_url TEXT NOT NULL,
          source_sha256 TEXT NOT NULL,
          PRIMARY KEY(year,stage,municipality,network));
    ''')
    return db


def inventory():
    return json.loads(INVENTORY.read_text(encoding='utf-8'))['fontes']


def register(db):
    for source in inventory():
        db.execute('''INSERT INTO sources(id,producer,kind,catalog,status)
          VALUES(?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET producer=excluded.producer,
          kind=excluded.kind,catalog=excluded.catalog''',
          (source['id'], source['produtor'], source['tipo'], source.get('catalogo'), source['status']))
    db.commit()


def discover(db, source_id, force=False):
    source = next(s for s in inventory() if s['id'] == source_id)
    if source['tipo'] not in ('catalogo_arquivo', 'catalogo_arquivo_dinamico'):
        raise ValueError('Esta fonte exige validação de contrato antes da coleta automática')
    row = db.execute('SELECT checked_at FROM sources WHERE id=?', (source_id,)).fetchone()
    if row and row['checked_at'] and not force:
        from datetime import timedelta
        if datetime.fromisoformat(row['checked_at']) > datetime.now(timezone.utc)-timedelta(days=7):
            return 0
    try:
        final, _, html = consultar(source['catalogo'])
        links = extrair(html, final)
        count = 0
        for link in links:
            if link['tipo'] != 'arquivo_candidato':
                continue
            # Year must be unambiguous. A filename alone is insufficient for editions
            # that publish multiple stages, so URL remains part of the key.
            # The surrounding heading can mention several editions. The file
            # name is the authoritative year for Censo distributions.
            path_years = re.findall(r'(?<!\d)(?:19|20)\d{2}(?!\d)', urlsplit(link['url']).path)
            years = sorted(set(path_years)) if path_years else link['anos_candidatos']
            if len(years) != 1:
                continue
            db.execute('''INSERT OR IGNORE INTO distributions(source_id,year,url,label)
                          VALUES(?,?,?,?)''',
                       (source_id, int(years[0]), link['url'], link['texto']))
            count += 1
        db.execute('UPDATE sources SET status=?,checked_at=?,error=NULL WHERE id=?',
                   ('links_identificados' if count else 'pendente_link_direto', now(), source_id))
        db.commit()
        return count
    except Exception as exc:
        db.execute('UPDATE sources SET status=?,error=? WHERE id=?',
                   ('falha_descoberta', str(exc), source_id))
        db.commit()
        raise


def archive(db, source_id, year, force=False, max_bytes=2_000_000_000, local_file=None, match=None):
    """Download each discovered distribution once, preserving original bytes."""
    rows = db.execute('SELECT * FROM distributions WHERE source_id=? AND year=?',
                      (source_id, year)).fetchall()
    if match:
        rows = [row for row in rows if match in row['url']]
    if not rows:
        raise ValueError('Nenhum arquivo oficial descoberto para fonte/ano')
    results = []
    opener = None
    if local_file and len(rows) != 1:
        raise ValueError('--file requer exatamente uma distribuição para fonte/ano')
    for row in rows:
        if row['status'] == 'archived' and row['path'] and Path(row['path']).is_file() and not force:
            results.append('reutilizado')
            continue
        url = row['url']
        if opener is None and not local_file:
            context = ssl.create_default_context()
            if urlsplit(url).hostname == 'download.inep.gov.br':
                # This host omits its RNP intermediate. Keep the system trust
                # roots and hostname validation; supply only the missing link.
                context.load_verify_locations(cafile=str(INEP_INTERMEDIATE))
            opener = build_opener(RedirecionamentoSeguro(), HTTPSHandler(context=context))
        if not permitido(url):
            raise ValueError('URL fora dos domínios oficiais')
        filename = Path(urlsplit(url).path).name
        if not filename or not re.search(r'\.(zip|gz|csv|xlsx|xls|ods|txt)$', filename, re.I):
            raise ValueError('Formato não permitido')
        target_dir = RAW/source_id/str(year)
        target_dir.mkdir(parents=True, exist_ok=True)
        digest_name = hashlib.sha256(url.encode()).hexdigest()[:12]
        target = target_dir/f'{digest_name}_{filename}'
        part = target.with_name(target.name+'.part')
        if local_file:
            with Path(local_file).open('rb') as response, part.open('wb') as out:
                while chunk := response.read(1024*1024):
                    out.write(chunk)
                    if out.tell() > max_bytes:
                        raise ValueError('Arquivo excede limite de tamanho')
        else:
            for attempt in range(5):
                offset = part.stat().st_size if part.exists() else 0
                headers = {'User-Agent':'CIVITAS-education/1.0'}
                if offset:
                    headers['Range'] = f'bytes={offset}-'
                try:
                    with opener.open(Request(url, headers=headers), timeout=90) as response:
                        if response.headers.get_content_type() in ('text/html','application/xhtml+xml'):
                            raise ValueError('Servidor retornou HTML em vez do arquivo')
                        if offset and response.status == 206:
                            content_range = response.headers.get('Content-Range','')
                            if not content_range.startswith(f'bytes {offset}-'):
                                raise ValueError('Resposta Range não corresponde ao arquivo parcial')
                            mode = 'ab'
                        elif response.status == 200:
                            mode = 'wb'  # servidor ignorou Range: reiniciar o arquivo
                        else:
                            raise ValueError(f'Resposta HTTP inesperada: {response.status}')
                        with part.open(mode) as out:
                            start_size = out.tell()
                            while chunk := response.read(1024*1024):
                                out.write(chunk)
                                if out.tell() > max_bytes:
                                    raise ValueError('Arquivo excede limite de tamanho')
                            expected = response.headers.get('Content-Length')
                            if expected and out.tell()-start_size != int(expected):
                                raise http.client.IncompleteRead(b'', int(expected)-(out.tell()-start_size))
                    break
                except URLError as exc:
                    if isinstance(exc.reason, ssl.SSLCertVerificationError):
                        raise ValueError('Certificado TLS não verificável; verifique a cadeia do servidor e os certificados locais.') from exc
                    if attempt == 4:
                        raise
                except (TimeoutError, ConnectionResetError, http.client.IncompleteRead):
                    if attempt == 4:
                        raise
                time.sleep(2 ** attempt)
        try:
            size = part.stat().st_size
            if size == 0:
                raise ValueError('Arquivo vazio')
            h = hashlib.sha256()
            with part.open('rb') as source:
                while chunk := source.read(1024*1024):
                    h.update(chunk)
            with part.open('rb') as f:
                signature = f.read(8)
            if filename.lower().endswith(('.zip','.xlsx')):
                if not signature.startswith(b'PK') or not zipfile.is_zipfile(part):
                    raise ValueError('ZIP inválido')
            elif filename.lower().endswith('.gz') and not signature.startswith(b'\x1f\x8b'):
                raise ValueError('Gzip inválido')
            part.replace(target)
            db.execute('''UPDATE distributions SET status='archived',sha256=?,bytes=?,path=?,processed_at=?
                          WHERE source_id=? AND year=? AND url=?''',
                       (h.hexdigest(),size,str(target),now(),source_id,year,url))
            db.commit()
            results.append('processado')
        except (ValueError, zipfile.BadZipFile):
            part.unlink(missing_ok=True)
            raise
    return results


def listing(db):
    return [dict(row) for row in db.execute('''SELECT s.id,s.producer,s.kind,s.catalog,s.status,
      s.checked_at,s.error,COUNT(d.url) files,
      SUM(CASE WHEN d.status='archived' THEN 1 ELSE 0 END) archived
      FROM sources s LEFT JOIN distributions d ON d.source_id=s.id
      GROUP BY s.id ORDER BY s.id''')]


CENSUS_FIELDS = ('QT_MAT_BAS', 'QT_MAT_INF', 'QT_MAT_FUND', 'QT_MAT_MED')


def process_census(db, year):
    """Read official school CSV in a ZIP and retain RR source values as text."""
    rows = db.execute('''SELECT * FROM distributions WHERE source_id='inep_censo_escolar'
                         AND year=? AND status='archived' ''', (year,)).fetchall()
    if len(rows) != 1 or not rows[0]['path'] or not Path(rows[0]['path']).is_file():
        raise ValueError('É necessário um ZIP oficial arquivado para este ano')
    item = rows[0]
    if db.execute('''SELECT 1 FROM processed_files WHERE source_id=? AND year=? AND sha256=?''',
                  ('inep_censo_escolar',year,item['sha256'])).fetchone():
        return {'status':'reutilizado','schools':0}
    # A revised edition replaces only the corresponding year, atomically.
    count = 0
    with zipfile.ZipFile(item['path']) as z:
        candidates = [n for n in z.namelist() if re.search(r'(^|/)microdados_ed_basica_\d{4}\.csv$', n, re.I)]
        split = False
        if len(candidates) == 1:
            school_file = candidates[0]
        elif year == 2025:
            schools = [n for n in z.namelist() if re.search(r'(^|/)Tabela_Escola_2025_V2\.csv$', n, re.I)]
            enrollments = [n for n in z.namelist() if re.search(r'(^|/)Tabela_Matricula_2025_V2\.csv$', n, re.I)]
            if len(schools) != 1 or len(enrollments) != 1:
                raise ValueError('Tabelas Escola/Matrícula de 2025 não identificadas')
            school_file = schools[0]
            split = True
        else:
            raise ValueError('CSV principal do Censo não identificado de forma única')
        values_by_school = {}
        if split:
            with z.open(enrollments[0]) as enrollment_raw:
                enrollment_reader = csv.DictReader(io.TextIOWrapper(enrollment_raw,encoding='latin-1',newline=''),delimiter=';')
                if not {'CO_UF','CO_ENTIDADE',*CENSUS_FIELDS}.issubset(enrollment_reader.fieldnames or []):
                    raise ValueError('Esquema da tabela Matrícula de 2025 diferente do esperado')
                for enrollment in enrollment_reader:
                    if enrollment['CO_UF'] == '14':
                        code = enrollment['CO_ENTIDADE']
                        if code in values_by_school:
                            raise ValueError('Escola duplicada na tabela Matrícula')
                        values_by_school[code] = {field:enrollment[field] for field in CENSUS_FIELDS}
        with z.open(school_file) as raw:
            reader = csv.DictReader(io.TextIOWrapper(raw, encoding='latin-1', newline=''), delimiter=';')
            required = {'NU_ANO_CENSO','CO_UF','CO_MUNICIPIO','CO_ENTIDADE','NO_ENTIDADE',
                        'TP_DEPENDENCIA','TP_SITUACAO_FUNCIONAMENTO'}
            if not split:
                required.update(CENSUS_FIELDS)
            if not required.issubset(reader.fieldnames or []):
                raise ValueError('Esquema do Censo diferente do esperado; revisar edição')
            db.execute('SAVEPOINT census')
            try:
                db.execute('DELETE FROM census_values WHERE year=?', (year,))
                db.execute('DELETE FROM census_schools WHERE year=?', (year,))
                for record in reader:
                    if record['CO_UF'] != '14':
                        continue
                    if record['NU_ANO_CENSO'] != str(year) or not re.fullmatch(r'14\d{5}', record['CO_MUNICIPIO']):
                        raise ValueError('Ano ou município inesperado no CSV')
                    code = record['CO_ENTIDADE']
                    if not code:
                        raise ValueError('Código INEP da escola ausente')
                    db.execute('''INSERT INTO census_schools VALUES(?,?,?,?,?,?,?,?)''',
                               (year,code,record['CO_MUNICIPIO'],record['NO_ENTIDADE'],
                                record['TP_DEPENDENCIA'],record['TP_SITUACAO_FUNCIONAMENTO'],
                                item['url'],item['sha256']))
                    values = values_by_school.get(code,{}) if split else record
                    db.executemany('INSERT INTO census_values VALUES(?,?,?,?)',
                                   ((year,code,field,values.get(field) or None) for field in CENSUS_FIELDS))
                    count += 1
                if count == 0:
                    raise ValueError('Nenhuma escola de RR encontrada')
                if split and not values_by_school.keys() <= {
                    r[0] for r in db.execute('SELECT school_code FROM census_schools WHERE year=?',(year,))}:
                    raise ValueError('Matrículas sem escola correspondente')
                db.execute('''INSERT INTO processed_files VALUES(?,?,?,?,?)''',
                           ('inep_censo_escolar',year,item['sha256'],count,now()))
                db.execute('RELEASE census')
                db.commit()
            except Exception:
                db.execute('ROLLBACK TO census')
                db.execute('RELEASE census')
                raise
    return {'status':'processado','schools':count}


def process_ideb_initial(db, year=2025):
    """Import the verified municipal 2025 initial-years IDEB spreadsheet for RR."""
    if year != 2025:
        raise ValueError('Contrato IDEB validado apenas para a edição 2025')
    rows = db.execute('''SELECT * FROM distributions WHERE source_id='inep_ideb' AND year=?
      AND status='archived' AND url LIKE '%divulgacao_anos_iniciais_municipios_2025.zip' ''',(year,)).fetchall()
    if len(rows) != 1:
        raise ValueError('ZIP oficial IDEB anos iniciais municipais 2025 não arquivado')
    item = rows[0]
    if db.execute('SELECT 1 FROM processed_files WHERE source_id=? AND year=? AND sha256=?',
                  ('inep_ideb',year,item['sha256'])).fetchone():
        return {'status':'reutilizado','rows':0}
    ns = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
    with zipfile.ZipFile(item['path']) as outer:
        members = [n for n in outer.namelist() if n.endswith('.xlsx') and not Path(n).name.startswith('~$')]
        if len(members) != 1:
            raise ValueError('Planilha XLSX do IDEB não identificada')
        with zipfile.ZipFile(io.BytesIO(outer.read(members[0]))) as book:
            strings = []
            with book.open('xl/sharedStrings.xml') as source:
                for _, element in ET.iterparse(source,events=('end',)):
                    if element.tag == ns+'si':
                        strings.append(''.join(t.text or '' for t in element.iter(ns+'t')))
                        element.clear()
            headers = None
            count = 0
            db.execute('SAVEPOINT ideb')
            try:
                db.execute("DELETE FROM ideb_municipal WHERE year=? AND stage='anos_iniciais'",(year,))
                with book.open('xl/worksheets/sheet1.xml') as source:
                    for _, element in ET.iterparse(source,events=('end',)):
                        if element.tag != ns+'row':
                            continue
                        number = int(element.get('r'))
                        if number < 10:
                            element.clear()
                            continue
                        cells = {}
                        for cell in element.findall(ns+'c'):
                            column = re.match(r'[A-Z]+',cell.get('r')).group()
                            value = cell.find(ns+'v')
                            raw = value.text if value is not None else ''
                            cells[column] = strings[int(raw)] if cell.get('t')=='s' and raw else raw
                        if number == 10:
                            headers = {value:column for column,value in cells.items() if value}
                            if not {'SG_UF','CO_MUNICIPIO','REDE','VL_OBSERVADO_2025'} <= headers.keys():
                                raise ValueError('Esquema IDEB inesperado')
                        elif cells.get(headers['SG_UF']) == 'RR':
                            code = cells.get(headers['CO_MUNICIPIO'],'')
                            if not re.fullmatch(r'14\d{5}',code):
                                raise ValueError('Código municipal IDEB inesperado')
                            db.execute('''INSERT INTO ideb_municipal VALUES(?,?,?,?,?,?,?)''',
                                       (year,'anos_iniciais',code,cells.get(headers['REDE'],''),
                                        cells.get(headers['VL_OBSERVADO_2025']) or None,
                                        item['url'],item['sha256']))
                            count += 1
                        element.clear()
                if count == 0:
                    raise ValueError('Nenhum município RR encontrado no IDEB')
                db.execute('INSERT INTO processed_files VALUES(?,?,?,?,?)',
                           ('inep_ideb',year,item['sha256'],count,now()))
                db.execute('RELEASE ideb')
                db.commit()
            except Exception:
                db.execute('ROLLBACK TO ideb')
                db.execute('RELEASE ideb')
                raise
    return {'status':'processado','rows':count}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=('catalog', 'discover', 'archive', 'process'))
    p.add_argument('--source')
    p.add_argument('--year', type=int)
    p.add_argument('--force', action='store_true')
    p.add_argument('--file', type=Path, help='arquivo oficial já baixado, para arquivar localmente')
    p.add_argument('--match', help='trecho da URL para selecionar distribuições de uma edição')
    args = p.parse_args()
    with connect() as db:
        register(db)
        if args.action == 'catalog':
            result = listing(db)
        elif args.action == 'discover':
            if not args.source:
                p.error('--source obrigatório')
            result = {'links': discover(db,args.source,args.force)}
        elif args.action == 'archive':
            if not args.source or not args.year:
                p.error('--source e --year obrigatórios')
            result = archive(db,args.source,args.year,args.force,local_file=args.file,match=args.match)
            if args.source == 'inep_censo_escolar':
                result = {'archive':result,'census':process_census(db,args.year)}
            elif args.source == 'inep_ideb' and args.year == 2025 and args.match == 'divulgacao_anos_iniciais_municipios':
                result = {'archive':result,'ideb':process_ideb_initial(db,args.year)}
        else:
            if args.source == 'inep_censo_escolar' and args.year:
                result = process_census(db,args.year)
            elif args.source == 'inep_ideb' and args.year == 2025:
                result = process_ideb_initial(db,args.year)
            else:
                p.error('fonte/ano ainda sem processador validado')
        print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()
