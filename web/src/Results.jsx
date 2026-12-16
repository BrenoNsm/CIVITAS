import React, {useState} from 'react'
import {ChevronDown} from 'lucide-react'
import Series,{Downloads, Pending} from './Series'
import {useApi, format, period} from './api'

const pageSize = 12

export default function Results({catalog, filters, page, changePage}) {
  const [expanded, expand] = useState(null)
  const query = '/api/v1/indicadores?'+new URLSearchParams(filters)
  const url = query+'&inicio='+page*pageSize+'&limite='+pageSize
  const request = useApi(url,filters.q ? 220 : 0)
  const {rows=[],total=0} = request.data || {}
  const heading = filters.categoria || 'Todos os indicadores'
  const first = page * pageSize + 1
  return <section id="results" tabIndex={-1} aria-label="Resultados da consulta">
    <div className="row">
      <h2>{heading}</h2>
      {total>0 && <Downloads url={query+'&limite=500'} label="Baixar resultados"/>}
    </div>
    {!request.data ? <Pending request={request}/> : <>
      <p role="status">{total ? first+'–'+(first+rows.length-1)+' de '+total+' · '+catalog.places[filters.localidade] : 'Nenhum resultado. Tente outro período ou tema.'}</p>
      {rows.map(row=>{
        const item=catalog.items[row.id]
        const open=expanded===row.id
        return <article key={row.id}>
          <button className="indicator" aria-expanded={open} onClick={()=>expand(open?null:row.id)}>
            <span>{item.name.replaceAll(' > ',' › ')}<small>{item.survey}</small></span>
            <strong>{format(row,item)} <small>{item.unit}</small></strong>
            <span className="period">{period(row.year)}</span>
            <ChevronDown aria-hidden="true" size={19}/>
          </button>
          {open && <Series item={item} code={filters.localidade}/>}
        </article>
      })}
      {total>pageSize && <div className="row pager">
        <button disabled={!page} onClick={()=>changePage(page-1)}>Anterior</button>
        <span>{page+1} / {Math.ceil(total/pageSize)}</span>
        <button disabled={first+rows.length>total} onClick={()=>changePage(page+1)}>Próxima</button>
      </div>}
    </>}
  </section>
}
