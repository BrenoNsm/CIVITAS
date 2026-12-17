import React,{useEffect,useState} from 'react'
import {useApi} from './api'
import {Pending} from './Series'

const FIELDS=[
  ['QT_MAT_BAS','Educação básica'],
  ['QT_MAT_INF','Educação infantil'],
  ['QT_MAT_FUND','Ensino fundamental'],
  ['QT_MAT_MED','Ensino médio']
]
const DEPENDENCY={'1':'Federal','2':'Estadual','3':'Municipal','4':'Privada'}
const shown=value=>value===null||value===undefined||value===''||value==='-'?'Sem dado':Number(value).toLocaleString('pt-BR')
const SIZE=6

function Pages({page,total,onPage,label}){
  if(total<=SIZE)return null
  return <nav className="education-pagination" aria-label={`Páginas de ${label}`}>
    <button type="button" disabled={page===0} onClick={()=>onPage(page-1)}>Anterior</button>
    <span>Página {page+1} de {Math.ceil(total/SIZE)}</span>
    <button type="button" disabled={(page+1)*SIZE>=total} onClick={()=>onPage(page+1)}>Próxima</button>
  </nav>
}

export default function Education({filters,places,search,selected}){
  const coverage=useApi('/api/v1/educacao/cobertura')
  const [pages,setPages]=useState({censo:0,ideb:0})
  const {localidade,periodo}=filters
  useEffect(()=>setPages({censo:0,ideb:0}),[localidade,periodo,search,selected])
  const censusYears=coverage.data?.censo||[]
  const idebYears=coverage.data?.ideb||[]
  const censusYear=periodo?(censusYears.includes(Number(periodo))?Number(periodo):null):censusYears[0]
  const idebYear=periodo?(idebYears.includes(Number(periodo))?Number(periodo):null):idebYears[0]
  const params=(year,page)=>{
    const query=new URLSearchParams({ano:String(year),inicio:String(page*SIZE),limite:String(SIZE),q:search})
    if(localidade!=='14')query.set('municipio',localidade)
    return query
  }
  const census=useApi(censusYear&&!selected?`/api/v1/censo-escolar/escolas?${params(censusYear,pages.censo)}`:null)
  const ideb=useApi(idebYear&&!selected?`/api/v1/ideb/municipios?${params(idebYear,pages.ideb)}`:null)
  const setPage=(kind,value)=>setPages(previous=>({...previous,[kind]:value}))
  if(selected)return null
  if(!coverage.data)return <Pending request={coverage}/>
  return <div className="education-results">
    {idebYear&&<section className="group" aria-labelledby="ideb-heading">
      <div className="row group-head"><h3 id="ideb-heading">IDEB · anos iniciais <span className="count">INEP · {idebYear}</span></h3></div>
      {!ideb.data?<Pending request={ideb}/>:<>
        <p className="education-count" role="status">{ideb.data.total} resultados por rede</p>
        <div className="cards">{ideb.data.rows.map(row=><article className="card education-card" key={`${row.municipality}-${row.network}`}>
          <span className="eyebrow">{places[row.municipality]||row.municipality} · {row.network}</span>
          <h4>IDEB observado</h4><strong className="value">{shown(row.raw_value)}</strong>
          <small>O traço na fonte indica resultado indisponível.</small>
          <a href={row.source_url} target="_blank" rel="noopener noreferrer">Arquivo oficial do INEP</a>
        </article>)}</div>
        <Pages page={pages.ideb} total={ideb.data.total} onPage={value=>setPage('ideb',value)} label="IDEB"/>
      </>}
    </section>}
    {censusYear&&<section className="group" aria-labelledby="census-heading">
      <div className="row group-head"><h3 id="census-heading">Censo Escolar · escolas <span className="count">INEP · {censusYear}</span></h3></div>
      {!census.data?<Pending request={census}/>:<>
        <p className="education-count" role="status">{census.data.total} escolas · Matrículas não representam pessoas únicas</p>
        <div className="cards">{census.data.rows.map(row=><article className="card education-card" key={row.school_code}>
          <span className="eyebrow">{DEPENDENCY[row.dependency]||'Rede não informada'} · INEP {row.school_code}</span>
          <h4>{row.name}</h4>
          <dl>{FIELDS.map(([field,label])=><div key={field}><dt>{label}</dt><dd>{shown(row.values[field])}</dd></div>)}</dl>
          <a href={row.source_url} target="_blank" rel="noopener noreferrer">Arquivo oficial do INEP</a>
        </article>)}</div>
        <Pages page={pages.censo} total={census.data.total} onPage={value=>setPage('censo',value)} label="Censo Escolar"/>
      </>}
    </section>}
    {!idebYear&&!censusYear&&<p>Nenhuma base educacional processada para este período. Escolha outro período ou Mais recente.</p>}
  </div>
}
