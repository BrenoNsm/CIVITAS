from typing import Literal
from contextlib import closing

from fastapi import FastAPI, Query
from fastapi.staticfiles import StaticFiles

from .storage import connect, ROOT, normalize
from .queries import catalog, select
from .export import export
from .assistente import Consulta, responder, status as status_assistente
from .educacao import connect as education_connect, register as register_education, listing as education_listing

app = FastAPI(title='CIVITAS • Roraima',version='1.0.0')


@app.get('/api/v1/fontes-educacao')
def fontes_educacao():
    with education_connect() as conn:
        register_education(conn)
        return education_listing(conn)


@app.get('/api/v1/educacao/cobertura')
def cobertura_educacao():
    with education_connect() as conn:
        census = [r[0] for r in conn.execute('SELECT DISTINCT year FROM census_schools ORDER BY year DESC')]
        ideb = [r[0] for r in conn.execute('SELECT DISTINCT year FROM ideb_municipal ORDER BY year DESC')]
        return {'censo':census,'ideb':ideb}


@app.get('/api/v1/censo-escolar/escolas')
def escolas_censo(ano: int=Query(...,ge=1995,le=2100),
                  municipio: str=Query('',pattern=r'^(|14\d{5})$'),
                  inicio: int=Query(0,ge=0), limite: int=Query(50,ge=1,le=200),
                  q: str=Query('',max_length=200)):
    with education_connect() as conn:
        conn.create_function('normalized',1,lambda value: normalize(value or ''))
        clause = 'WHERE s.year=?' + (' AND s.municipality=?' if municipio else '')
        params = (ano,municipio) if municipio else (ano,)
        term = normalize(q.strip())
        if term and term not in {'censo','censo escolar','matricula','matriculas','educacao basica'}:
            clause += ' AND (instr(normalized(s.name),?)>0 OR instr(s.school_code,?)>0)'
            params += (term,term)
        total = conn.execute('SELECT count(*) FROM census_schools s '+clause,params).fetchone()[0]
        schools = [dict(r) for r in conn.execute('''SELECT s.year,s.school_code,s.municipality,
          s.name,s.dependency,s.functioning,s.source_url,s.source_sha256,
          v.field,v.raw_value FROM census_schools s JOIN census_values v
          ON v.year=s.year AND v.school_code=s.school_code '''+clause+
          ' ORDER BY s.school_code,v.field LIMIT ? OFFSET ?',(*params,limite*4,inicio*4))]
        grouped = {}
        for row in schools:
            key = row['school_code']
            entry = grouped.setdefault(key,{k:row[k] for k in ('year','school_code','municipality',
                'name','dependency','functioning','source_url','source_sha256')})
            entry.setdefault('values',{})[row['field']] = row['raw_value']
        return {'total':total,'rows':list(grouped.values())}


@app.get('/api/v1/ideb/municipios')
def ideb_municipios(ano: int=Query(2025,ge=2025,le=2025),
                    municipio: str=Query('',pattern=r'^(|14\d{5})$'),
                    inicio: int=Query(0,ge=0), limite: int=Query(50,ge=1,le=200),
                    q: str=Query('',max_length=200)):
    with education_connect() as conn:
        clause = 'WHERE year=?' + (' AND municipality=?' if municipio else '')
        params = (ano,municipio) if municipio else (ano,)
        term = normalize(q.strip())
        if term and term not in {'ideb','anos iniciais','ensino fundamental'}:
            clause += ' AND (instr(lower(network),?)>0 OR instr(municipality,?)>0 OR instr(raw_value,?)>0)'
            params += (term,term,term)
        total = conn.execute('SELECT count(*) FROM ideb_municipal '+clause,params).fetchone()[0]
        rows = [dict(r) for r in conn.execute('SELECT * FROM ideb_municipal '+clause+
                 ' ORDER BY municipality,network LIMIT ? OFFSET ?',(*params,limite,inicio))]
        return {'total':total,'rows':rows}


@app.get('/api/v1/catalogo')
def catalogo():
    with closing(connect()) as conn:
        return catalog(conn)


@app.get('/api/v1/assistente/status')
def assistente_status():
    return status_assistente()


@app.post('/api/v1/assistente')
def assistente_consultar(consulta: Consulta):
    with closing(connect()) as conn:
        return responder(conn, consulta)


@app.get('/api/v1/{consulta}')
def consultar(consulta: Literal['panorama','indicadores','serie','comparacao'],
              localidade: str='14', indicador: str='29171', periodo: str='',
              categoria: str='', q: str=Query('',max_length=200),
              municipios: str=Query('',max_length=120),
              inicio: int=Query(0,ge=0), limite: int=Query(200,ge=1,le=500),
              formato: Literal['json','csv','xlsx']='json'):
    with closing(connect()) as conn:
        result=select(conn,consulta,localidade,indicador,periodo,categoria,q,municipios,inicio,limite)
        if formato!='json':
            return export(conn,result,formato)
        return result


app.mount('/', StaticFiles(directory=ROOT/'web/dist',html=True,check_dir=False),name='frontend')
