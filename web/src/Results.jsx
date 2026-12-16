import React, {useState} from 'react'
import {ChevronDown, TrendingUp, TrendingDown, Minus} from 'lucide-react'
import Series,{Downloads, Pending} from './Series'
import {useApi, format, period} from './api'

const GENERIC=new Set(['Municipal','Estadual','Federal','Privado','Pública','Urbana','Rural','Total'])

function titleOf(name){
  const parts=name.split(' > ')
  if (parts.length > 1 && GENERIC.has(parts[parts.length-1])) {
    return parts[parts.length-2]+' · '+parts[parts.length-1]
  }
  return parts[parts.length-1]
}
function trail(name){
  const parts=name.split(' > ')
  let end=parts.length-1
  if (end > 0 && GENERIC.has(parts[end])) end--
  return parts.slice(0,end).join(' › ')
}

function groupOf(item, category){
  if (!category) return item.category
  const parts=item.name.split(' > ')
  if (parts.length > 1) {
    if (parts[0] === 'Ensino básico') {
      return parts.slice(1,3).join(' › ')
    }
    if (parts[0].startsWith('Índice de Desenvolvimento da Educação Básica')) {
      return ['IDEB',...parts.slice(1,3)].join(' › ')
    }
    if (parts[0] === item.category && parts.length > 2) return parts[1]
    return parts[0]
  }
  return item.survey || 'Outros indicadores'
}

function trendOf(row){
  if (!row.available || !row.previous) return null
  const current=Number(row.value), previous=Number(row.previous.value)
  if (!Number.isFinite(current) || !Number.isFinite(previous) || previous === 0) return null
  return {pct:100*(current-previous)/Math.abs(previous), year:row.previous.year}
}

function Sparkline({points}){
  if (!points || points.length < 2) return null
  const values=points.map(point=>Number(point.value))
  if (values.some(value=>!Number.isFinite(value))) return null
  const min=Math.min(...values), max=Math.max(...values)
  const range=max-min || 1
  const width=120, height=32, pad=3
  const coords=values.map((value,index)=>[
    pad+index*(width-pad*2)/(values.length-1),
    pad+(1-(value-min)/range)*(height-pad*2)
  ]).map(pair=>pair.map(n=>n.toFixed(1)).join(','))
  return <svg className="spark" viewBox={`0 0 ${width} ${height}`} aria-hidden="true" focusable="false">
    <polyline points={coords.join(' ')} fill="none" stroke="currentColor"
      strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
  </svg>
}

function Trend({row}){
  const trend=trendOf(row)
  if (!trend) return null
  const direction=Math.abs(trend.pct) < 0.05 ? 'flat' : trend.pct > 0 ? 'up' : 'down'
  const Icon=direction === 'up' ? TrendingUp : direction === 'down' ? TrendingDown : Minus
  const percent=Math.abs(trend.pct).toLocaleString('pt-BR',{maximumFractionDigits:1})
  return <span className={'trend '+direction}>
    <Icon size={15} aria-hidden="true"/>
    <span>{direction === 'up' ? '+' : direction === 'down' ? '−' : ''}{percent}%</span>
    <small>vs {period(trend.year)}</small>
  </span>
}

export default function Results({catalog, filters, page, changePage}) {
  const [expanded, expand] = useState(null)
  const query = '/api/v1/indicadores?'+new URLSearchParams(filters)
  const request = useApi(query+'&inicio=0&limite=500')
  const {rows=[],total=0} = request.data || {}
  const heading = filters.categoria || 'Todos os temas'
  const groups=[]
  const index=new Map()
  for (const row of rows) {
    const item=catalog.items[row.id]
    const key=groupOf(item,filters.categoria)
    if (!index.has(key)) {
      index.set(key,{key,rows:[]})
      groups.push(index.get(key))
    }
    index.get(key).rows.push({row,item})
  }
  groups.sort((a,b)=>b.rows.length-a.rows.length || a.key.localeCompare(b.key,'pt-BR'))
  return <section id="results" tabIndex={-1} aria-label="Resultados da consulta">
    <div className="row">
      <h2>{heading}</h2>
      {total>0 && <Downloads url={query+'&limite=500'} label="Baixar resultados"/>}
    </div>
    {!request.data ? <Pending request={request}/> : <>
      <p role="status" className="summary">
        {total
          ? `${total} ${total===1?'indicador':'indicadores'} · ${groups.length} ${groups.length===1?'subárea':'subáreas'} · ${catalog.places[filters.localidade]} · ${filters.periodo ? period(filters.periodo) : 'período mais recente de cada indicador'}`
          : 'Nenhum resultado. Tente outro período ou tema.'}
      </p>
      {groups.map(group=><section className="group" key={group.key} aria-label={group.key}>
        <div className="row group-head">
          <h3>{group.key}</h3>
          <span className="count">{group.rows.length} {group.rows.length===1?'indicador':'indicadores'}</span>
        </div>
        <div className="cards">
          {group.rows.map(({row,item})=>{
            const open=expanded===row.id
            const path=trail(item.name)
            return <article key={row.id} className={'card'+(open?' open':'')}>
              <button className="indicator" aria-expanded={open} onClick={()=>expand(open?null:row.id)}>
                {path && <span className="eyebrow">{path.replaceAll(' > ',' › ')}</span>}
                <span className="name">{titleOf(item.name)}</span>
                <span className="value">{format(row,item)} {item.unit && <small>{item.unit}</small>}</span>
                <span className="meta">
                  <span className="period">{period(row.year)}</span>
                  <Trend row={row}/>
                </span>
                <Sparkline points={row.history}/>
                <small className="survey">{item.survey}</small>
                <ChevronDown className="toggle" aria-hidden="true" size={19}/>
              </button>
              {open && <Series item={item} code={filters.localidade}/>}
            </article>
          })}
        </div>
      </section>)}
    </>}
  </section>
}
