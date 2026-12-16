import json, logging, sys, zipfile
from pathlib import Path
from datetime import datetime
from urllib.request import urlopen
from urllib.parse import quote

from zoneinfo import ZoneInfo
from .storage import connect, publish, DATABASE, MISSING, ROOT

RAW = ROOT/'coletas'
ZIP = ROOT/'IBGE_Roraima_inventario_e_APIs.zip'
COMPLEMENTO = ROOT/'backend'/'complemento'
API = 'https://servicodados.ibge.gov.br/api/'
P = 'entrega_ibge_rr/'
W = 'ibge_work/'



def category(i, survey):
    if survey in (13, 40):
        return 'Educação'
    for name, codes in {
        'População':'29171 29166 29168 48982 48984 48985 122231 122232',
        'Educação':'5908 60045', 'Trabalho e rendimento':'48986 60036 60038',
        'Economia':'60047 pib', 'Finanças públicas':'28141 29749',
        'Desenvolvimento humano':'30255 329756', 'Transporte':'28120',
        'Saúde':'30279 78159 78160 30280 60033',
        'Administração':'29170 62876'
    }.items():
        if i in codes.split():
            return name
    return 'Saúde' if survey == 32 else 'Território'


def notes(nodes, target, parents=None):
    for n in nodes:
        current = (parents or []) + (n.get('nota') or [])
        target[str(n['id'])] = current
        notes(n.get('children') or [], target, current)


def validate(db, previous=None):
    places = set(db['places'])
    shapes = json.loads((ROOT/'backend/territorios.json').read_text())['features']
    if len(places)!=16 or {s['properties']['id'] for s in shapes} != places-{'14'}:
        raise ValueError('Cobertura territorial inválida')
    keys = set()
    for i, item in db['items'].items():
        for year, rows in item['rows'].items():
            if not (year.isdigit() or year in ('-', '2012-2014')) or not rows.keys() <= places:
                raise ValueError((i,year))
            for code, (value, note, url) in rows.items():
                if value not in MISSING:
                    keys.add((i, year, code))
    if any(('122232','2022',c) not in keys for c in places):
        raise ValueError('Cobertura incompleta do Censo 2022')
    if len(keys)<6523 or any(not any(k[0]==i for k in keys) for i in db['items']):
        raise ValueError('Base incompleta')
    if previous:
        lost = previous-keys
        if lost:
            raise ValueError(f'Perda de {len(lost)} valores. Revisar antes de publicar.')
    return keys


def build(online=False):
    now = datetime.now(ZoneInfo('America/Boa_Vista'))
    folder = RAW/now.strftime('%Y%m%d-%H%M%S-%f')
    with zipfile.ZipFile(ZIP) as archive:
        return load(archive,online,folder,now)


def load(archive,online,folder,now):

    def read(path, url=None):
        if online and url:
            logging.info('GET %s', url)
            with urlopen(url, timeout=45) as response:
                raw = response.read()
            folder.mkdir(parents=True, exist_ok=True)
            (folder/Path(path).name).write_bytes(raw)
            data = json.loads(raw)
            if not isinstance(data,list) or not data:
                raise ValueError(path)
            return data
        return json.loads(archive.read(path))

    places = read(P+'municipios_rr.json')
    short = {c[:-1]:c for c in places if len(c)==7}
    surveys = {x['id']:x for x in read(W+'pesquisas.json',API+'v1/pesquisas')}
    catalog = read(P+'catalogo_indicadores.json')
    original = {str(x['indicador_id']) for x in catalog if x['periodos_com_resultado_rr']}
    extra_data = []
    extra_ids = set()
    for pesquisa in (13, 40):
        for code in places:
            name = f'pesquisa_{pesquisa}_{code}.json'
            cache = COMPLEMENTO/name
            url = API+f'v1/pesquisas/{pesquisa}/resultados/'+quote(code, safe='')
            if online:
                data = read('coletas/'+name, url)
                cache.parent.mkdir(parents=True, exist_ok=True)
                cache.write_bytes((folder/name).read_bytes())
            elif cache.exists():
                data = json.loads(cache.read_text())
            else:
                continue
            entry = dict(arquivo=name, url=url)
            extra_data.append((entry, data))
            for r in data:
                i = str(r['id'])
                if i in original:
                    continue
                if any(v is not None and v not in MISSING
                       for s in r['res'] for v in s['res'].values()):
                    extra_ids.add(i)
    items, urls, annotations = {}, [], {}
    loaded = set()
    for x in catalog:
        i, sid = str(x['indicador_id']), x['pesquisa_id']
        if i not in original and i not in extra_ids:
            continue
        if sid not in loaded:
            notes(read(W+f'meta_{sid}.json', x['url_metadado']), annotations)
            loaded.add(sid)
        items[i] = dict(name=x['hierarquia'], survey=x['pesquisa'], category=category(i,sid),
                        unit=x['unidade'] or '', meta=x['url_metadado'], notes=annotations[i],
                        periods={p['periodo']:p for p in surveys[sid]['periodos']}, rows={})
    for src in read(P+'fontes_resultados.json'):
        if src['arquivo']=='data_48.json':
            continue  # sem observações aproveitadas no inventário
        urls.append(src['url'].strip())
        for r in read(W+src['arquivo'], urls[-1]):
            i = str(r['id'])
            if i not in items:
                continue
            for s in r['res']:
                code = str(s['localidade'])
                code = short.get(code,code)
                for year,v in s['res'].items():
                    if v is not None:
                        items[i]['rows'].setdefault(year,{})[code]=[v,(s.get('notas') or {}).get(year),len(urls)-1]
    for entry, data in extra_data:
        urls.append(entry['url'])
        source = len(urls)-1
        for r in data:
            i = str(r['id'])
            if i not in items or i in original:
                continue
            for s in r['res']:
                code = str(s['localidade'])
                code = short.get(code, code)
                if code not in places:
                    continue
                for year,v in s['res'].items():
                    if v is not None:
                        items[i]['rows'].setdefault(year,{})[code]=[v,(s.get('notas') or {}).get(year),source]
    loc = quote('N3[14]|N6['+','.join(short.values())+']',safe='')
    urls.append(API+'v3/agregados/5938/periodos/-1/variaveis/all?localidades='+loc)
    pib = next(x for x in read(W+'aggdata_5938.json',urls[-1]) if str(x['id'])=='37')
    previous = set()
    rows = {}
    if online and DATABASE.exists():
        conn = connect()
        previous = set(map(tuple,conn.execute('SELECT id,year,code FROM observations WHERE available')))
        for year,c,v in conn.execute("SELECT year,code,value FROM observations WHERE id='pib'"):
            rows.setdefault(year,{})[c]=[v,None,len(urls)-1]
        conn.close()
    if pib['unidade'] != 'Mil Reais':
        raise ValueError('Unidade do PIB mudou')
    for s in pib['resultados'][0]['series']:
        for y,v in s['serie'].items():
            rows.setdefault(y,{})[s['localidade']['id']]=[v,None,len(urls)-1]
    items['pib']=dict(name=pib['variavel'],survey='IBGE • SIDRA 5938',unit=pib['unidade'],
                      category='Economia',meta='https://sidra.ibge.gov.br/tabela/5938',notes=[],periods={},rows=rows)
    for x in items.values():
        x['periods']={y:x['periods'][y] for y in x['rows'] if y in x['periods']}
    db=dict(places=places,items=items,urls=urls,date=now.strftime('%d/%m/%Y') if online else '16/12/2026')
    count=len(validate(db,previous))
    publish(db)
    logging.info('Publicado %s',count)
    print(count,'valores válidos')


if __name__=='__main__':
    logging.basicConfig(filename='importacao.log',level=logging.INFO,format='%(asctime)s %(message)s')
    try:
        build('--online' in sys.argv)
    except Exception:
        logging.exception('Falha na importação')
        raise
