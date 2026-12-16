import json
from fastapi import HTTPException
from .storage import normalize

HIGHLIGHTS = ('29171','48985','122232','48980','29167','122231','pib','5908','48986',
              '28141','29749','28120','30255','60045','60038','60047','329756')


def catalog(conn):
    places = dict(conn.execute('SELECT code,name FROM places'))
    items = {}
    for row in conn.execute('SELECT id,name,category,survey,unit,quantitative FROM indicators'):
        items[row['id']] = dict(row, comparable=[])
    for i,y in conn.execute("""SELECT id,year FROM observations JOIN indicators USING(id)
            WHERE code!='14' AND available AND quantitative
            GROUP BY id,year HAVING count(*)>=2 ORDER BY year DESC"""):
        items[i]['comparable'].append(y)
    years = {}
    for c,y in conn.execute('SELECT DISTINCT code,year FROM observations WHERE available ORDER BY year DESC'):
        years.setdefault(c,[]).append(y)
    return dict(date=conn.execute('SELECT day FROM collection').fetchone()[0],
                places=places,items=items,years=years)


def select(conn, view, code='14', indicator='29171', year='', category='', q='', cities='',
           offset=0, limit=100):
    params = dict(code=code,id=indicator,year=year,category=category,q=normalize(q.strip()),
                  limit=limit,offset=offset)
    places = dict(conn.execute('SELECT code,name FROM places'))
    if code not in places:
        raise HTTPException(422,'Localidade inválida')
    ordering = 'i.name,o.id,o.year DESC'
    selected = []
    if view=='panorama':
        params['ids'] = json.dumps(HIGHLIGHTS)
        condition = """o.available AND (
            (o.code=:code AND o.id IN (SELECT value FROM json_each(:ids))
             AND (o.id IN ('29171','48985') OR o.year=(SELECT max(year) FROM observations WHERE
             id=o.id AND code=o.code AND available)))
            OR (o.id='29171' AND o.year=(SELECT max(year) FROM observations
            WHERE id='29171' AND code!='14' AND available)))"""
    elif view=='indicadores':
        ordering = """CASE o.id WHEN '48985' THEN 0 WHEN '29171' THEN 1
            WHEN '122232' THEN 2 WHEN 'pib' THEN 3 WHEN '5908' THEN 4
            WHEN '28141' THEN 5 WHEN '29749' THEN 6 ELSE 7 END,
            o.year DESC, i.name,o.id"""
        condition = """o.code=:code AND o.available AND
            (instr(i.search,:q) OR (o.id='pib' AND instr('pib',:q)))
            AND (:category='' OR i.category=:category OR
                (:category='Gestão pública' AND i.category IN ('Finanças públicas','Administração')))
            AND o.year=coalesce(nullif(:year,''),(SELECT max(year) FROM observations
            WHERE code=o.code AND id=o.id AND available))"""
    elif view=='serie':
        condition='o.id=:id AND o.code=:code'
    elif view=='comparacao':
        selected = list(dict.fromkeys(cities.split(','))) if cities else list(places.keys()-{'14'})
        if not set(selected)<=places.keys()-{'14'}:
            raise HTTPException(422,'Municípios inválidos')
        params['cities']=json.dumps(selected)
        condition="""o.id=:id AND o.year=:year AND i.quantitative
                     AND o.code IN (SELECT value FROM json_each(:cities))"""
        ordering='o.available DESC, CAST(o.value AS REAL) DESC,o.code'
    else:
        raise HTTPException(404,'Consulta inexistente')
    sql=f"""SELECT o.id,o.code,o.year,o.value,o.available,o.note,s.url,
            i.meta,i.notes,i.quantitative,p.metadata,count(*) OVER() AS total
            FROM observations o JOIN indicators i USING(id)
            JOIN periods p USING(id,year) JOIN sources s ON s.id=o.source
            WHERE {condition} ORDER BY {ordering} LIMIT :limit OFFSET :offset"""
    rows=[]
    for row in conn.execute(sql,params):
        r=dict(row)
        metadata=json.loads(r.pop('metadata'))
        r['publication']=metadata.get('publicacao')
        r['producer']=metadata.get('fonte') or []
        r['notes']=[json.loads(r.pop('note')),metadata.get('nota')]+[
            n.get('notas',n) for n in json.loads(r['notes'])
            if not n.get('periodo') or n['periodo'] in ('-',r['year'])]
        rows.append(r)
    available=[r['code'] for r in rows if r['available']]
    total=rows[0]['total'] if rows else 0
    for r in rows:
        del r['total']
    if view=='indicadores' and rows:
        enrich_history(conn,rows,code)
    return dict(rows=rows,total=total,
                missing=sorted(set(selected)-set(available)),coverage=len(available))


def enrich_history(conn, rows, code):
    """Anexa ao resultado o período anterior e uma série curta para tendência."""
    ids = list(dict.fromkeys(r['id'] for r in rows if r['quantitative']))
    if not ids:
        return
    marks = ','.join('?' * len(ids))
    history = {}
    for h in conn.execute(f"""SELECT id,year,value FROM observations
            WHERE code=? AND available AND id IN ({marks})
            ORDER BY id,year DESC""", [code, *ids]):
        if h['year'].isdigit():
            history.setdefault(h['id'], []).append((h['year'], h['value']))
    for r in rows:
        if not r['quantitative']:
            r['previous'] = None
            r['history'] = []
            continue
        values = sorted(history.get(r['id'], []), key=lambda x: int(x[0]))
        years = [y for y, _ in values]
        index = years.index(r['year']) if r['year'] in years else -1
        r['previous'] = (dict(year=values[index - 1][0], value=values[index - 1][1])
                         if index > 0 else None)
        recent = values[max(0, index - 11):index + 1] if index >= 0 else values[-12:]
        r['history'] = [dict(year=y, value=v) for y, v in recent]
