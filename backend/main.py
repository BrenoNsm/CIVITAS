from typing import Literal
from contextlib import closing

from fastapi import FastAPI, Query
from fastapi.staticfiles import StaticFiles

from .storage import connect, ROOT
from .queries import catalog, select
from .export import export

app = FastAPI(title='CIVITAS • Roraima',version='1.0.0')


@app.get('/api/v1/catalogo')
def catalogo():
    with closing(connect()) as conn:
        return catalog(conn)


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
