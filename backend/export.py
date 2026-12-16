import csv
from io import BytesIO, StringIO
from xml.sax.saxutils import escape
from zipfile import ZipFile, ZIP_DEFLATED
from fastapi import Response
from .queries import catalog


def flatten(v):
    if isinstance(v,list):
        return ' · '.join(filter(None,map(flatten,v)))
    return '' if v is None else str(v)


def export(conn, result, fmt):
    data=catalog(conn)
    rows=[['Localidade','Código IBGE','Indicador','ID','Período','Valor','Valor original',
           'Unidade','Pesquisa','Produtor','Publicação','Coleta','Notas','API','Metadados']]
    for r in result['rows']:
        i,c=r['id'],r['code']
        x=data['items'][i]
        v=r['value']
        if x['quantitative'] and r['available']:
            v=float(v)
        rows.append([data['places'][c],c,x['name'],i,r['year'],v,r['value'],x['unit'],x['survey'],
                     flatten(r['producer']),r['publication'] or '',data['date'],flatten(r['notes']),r['url'],r['meta']])
    headers={'Content-Disposition':f'attachment; filename="CIVITAS.{fmt}"'}
    if fmt=='csv':
        stream=StringIO()
        writer=csv.writer(stream,delimiter=';')
        for row in rows:
            writer.writerow([str(v).removesuffix('.0').replace('.',',') if isinstance(v,float)
                             else "'"+v if v.startswith(('=','+','@')) else v for v in row])
        return Response(stream.getvalue().encode('utf-8-sig'),headers=headers,media_type='text/csv')
    return Response(xlsx(rows),headers=headers,
                    media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')


def xlsx(rows):
    stream=BytesIO()
    ns='http://schemas.openxmlformats.org/'
    rel=ns+'officeDocument/2006/relationships'
    sheet=ns+'spreadsheetml/2006/main'

    def cell(v):
        if isinstance(v,float):
            return f'<c><v>{v}</v></c>'
        return f'<c t="inlineStr"><is><t>{escape(v)}</t></is></c>'

    with ZipFile(stream,'w',ZIP_DEFLATED) as z:
        for file,kind,target in [('_rels/.rels','officeDocument','xl/workbook.xml'),
                                 ('xl/_rels/workbook.xml.rels','worksheet','worksheets/sheet1.xml')]:
            z.writestr(file,f'<Relationships xmlns="{ns}package/2006/relationships"><Relationship Id="rId1" Type="{rel}/{kind}" Target="{target}"/></Relationships>')
        z.writestr('[Content_Types].xml',f'<Types xmlns="{ns}package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>')
        z.writestr('xl/workbook.xml',f'<workbook xmlns="{sheet}" xmlns:r="{rel}"><sheets><sheet name="CIVITAS" sheetId="1" r:id="rId1"/></sheets></workbook>')
        body=''.join('<row>'+''.join(map(cell,row))+'</row>' for row in rows)
        z.writestr('xl/worksheets/sheet1.xml',f'<worksheet xmlns="{sheet}"><cols><col min="1" max="15" width="24" customWidth="1"/></cols><sheetData>{body}</sheetData></worksheet>')
    return stream.getvalue()
