import React, {useEffect, useMemo, useRef, useState} from 'react'
import {ChevronDown, ChevronUp, Search, TrendingUp, TrendingDown, Minus} from 'lucide-react'
import Series,{Downloads, Pending} from './Series'
import Education from './Education'
import {useApi, format, period} from './api'

const GENERIC=new Set(['Municipal','Estadual','Federal','Privado','Pública','Urbana','Rural','Total'])
const normalize=value=>value.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase()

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
function labelOf(name){
  const path=trail(name)
  return titleOf(name)+(path?' — '+path:'')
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

function inCategory(item, category){
  if (!category) return false
  if (item.category === category) return true
  return category === 'Gestão pública' &&
    (item.category === 'Administração' || item.category === 'Finanças públicas')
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

export default function Results({catalog, filters, focus}) {
  const [expanded, expand] = useState(null)
  const [collapsed, setCollapsed] = useState(()=>new Set())
  const [search, setSearch] = useState('')
  const [debounced, setDebounced] = useState('')
  const [selected, setSelected] = useState(null)
  const [focused, setFocused] = useState(false)
  const [active, setActive] = useState(-1)
  const handledFocus = useRef(null)

  useEffect(()=>{
    const timer=setTimeout(()=>setDebounced(search.trim()),220)
    return ()=>clearTimeout(timer)
  },[search])

  const term=filters.categoria ? (selected ? catalog.items[selected].name : debounced) : ''
  const query = '/api/v1/indicadores?'+new URLSearchParams({...filters, q:term})
  const request = useApi(query+'&inicio=0&limite=500')
  const {rows=[],total=0} = request.data || {}

  useEffect(()=>{
    if (!focus || !request.data) return
    const token=focus.nonce+':'+focus.id
    if (handledFocus.current===token || !rows.some(row=>row.id===focus.id)) return
    handledFocus.current=token
    expand(focus.id)
    const item=catalog.items[focus.id]
    if (item) {
      const key=groupOf(item,filters.categoria)
      setCollapsed(previous=>{
        if (!previous.has(key)) return previous
        const next=new Set(previous)
        next.delete(key)
        return next
      })
    }
    const timer=setTimeout(()=>{
      const article=[...document.querySelectorAll('[data-indicator]')]
        .find(el=>el.getAttribute('data-indicator')===focus.id)
      const button=article?.querySelector('.indicator')
      if (button) {
        button.scrollIntoView({block:'center'})
        button.focus({preventScroll:true})
      }
    },0)
    return ()=>clearTimeout(timer)
  },[focus, request.data, rows, catalog, filters.categoria])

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

  const suggestions=useMemo(()=>{
    if (!filters.categoria || selected || !search.trim()) return []
    const needle=normalize(search.trim().replaceAll('›','>'))
    return Object.entries(catalog.items)
      .filter(([,item])=>inCategory(item,filters.categoria) &&
        normalize(item.name+' '+item.category+' '+item.survey).includes(needle))
      .sort((a,b)=>a[1].name.localeCompare(b[1].name,'pt-BR'))
      .slice(0,8)
  },[catalog,filters.categoria,search,selected])
  const showSuggestions=focused && !selected && search.trim().length>0
  const descriptor=selected ? titleOf(catalog.items[selected].name) : debounced

  function chooseSuggestion(id,item){
    setSelected(id)
    setSearch(labelOf(item.name))
    setFocused(false)
    setActive(-1)
    setCollapsed(new Set())
  }
  function changeSearch(value){
    setSearch(value)
    if (selected) setSelected(null)
    setFocused(true)
    setActive(-1)
    setCollapsed(new Set())
  }
  function clearSearch(){
    setSearch('')
    setDebounced('')
    setSelected(null)
    setFocused(false)
    setActive(-1)
    setCollapsed(new Set())
  }
  function searchKeys(ev){
    if (ev.key === 'ArrowDown' && suggestions.length) {
      ev.preventDefault()
      setFocused(true)
      setActive(i=>Math.min(i+1,suggestions.length-1))
    } else if (ev.key === 'ArrowUp' && suggestions.length) {
      ev.preventDefault()
      setFocused(true)
      setActive(i=>Math.max(0,i-1))
    } else if (ev.key === 'Enter' && showSuggestions && active >= 0 && suggestions[active]) {
      ev.preventDefault()
      const [id,item]=suggestions[active]
      chooseSuggestion(id,item)
    } else if (ev.key === 'Escape') {
      setFocused(false)
      setActive(-1)
    }
  }
  function toggleGroup(key){
    setCollapsed(previous=>{
      const next=new Set(previous)
      if (next.has(key)) next.delete(key)
      else next.add(key)
      return next
    })
  }
  const allCollapsed=groups.length > 0 && groups.every(group=>collapsed.has(group.key))
  function toggleAll(){
    setCollapsed(allCollapsed ? new Set() : new Set(groups.map(group=>group.key)))
  }
  const activeOption=showSuggestions && active >= 0 ? suggestions[active] : null

  return <section id="results" tabIndex={-1} aria-label="Resultados da consulta">
    <div className="row">
      <h2>{heading}</h2>
      <div className="results-tools">
        {groups.length > 1 && <button type="button" className="collapse" onClick={toggleAll}>
          {allCollapsed ? 'Mostrar subáreas' : 'Minimizar subáreas'}
        </button>}
        {total>0 && <Downloads url={query+'&limite=500'} label="Baixar resultados"/>}
      </div>
    </div>
    {filters.categoria && <div className="theme-search">
      <label htmlFor="theme-search">Buscar em {filters.categoria}</label>
      <div className="search-box">
        <Search aria-hidden="true"/>
        <input id="theme-search" type="search" role="combobox" aria-expanded={showSuggestions}
          aria-controls={showSuggestions?'search-suggestions':undefined}
          aria-autocomplete="list" autoComplete="off"
          aria-activedescendant={activeOption ? 'search-option-'+activeOption[0] : undefined}
          placeholder={filters.categoria==='Educação'?'Busque indicadores, escolas, redes ou códigos':'Digite para ver sugestões'} maxLength={200} value={search}
          onChange={event=>changeSearch(event.target.value)}
          onFocus={()=>{setFocused(true);setActive(-1)}}
          onBlur={()=>setFocused(false)}
          onKeyDown={searchKeys}/>
        {search && <button type="button" className="clear-search" onClick={clearSearch}>Limpar</button>}
      </div>
      {showSuggestions && <ul id="search-suggestions" role="listbox" aria-label={'Sugestões em '+filters.categoria}>
        {suggestions.length ? suggestions.map(([id,item],position)=>
          <li key={id} id={'search-option-'+id} role="option" aria-selected={position===active}
            onMouseDown={event=>event.preventDefault()} onClick={()=>chooseSuggestion(id,item)}>
            <span>{titleOf(item.name)}</span>
            {trail(item.name) && <small>{trail(item.name)}</small>}
          </li>)
          : <li role="presentation" className="empty-suggestion">{filters.categoria==='Educação'?'Continue digitando para buscar nas bases oficiais.':`Nenhum indicador de ${filters.categoria} encontrado.`}</li>}
      </ul>}
    </div>}
    {filters.categoria==='Educação'&&<Education filters={filters} places={catalog.places}
      search={debounced} selected={selected}/>}
    {!request.data ? <Pending request={request}/> : <>
      <p role="status" className="summary">
        {total
          ? `${total} ${total===1?'indicador IBGE':'indicadores IBGE'} · ${groups.length} ${groups.length===1?'subárea':'subáreas'} · ${catalog.places[filters.localidade]} · ${filters.periodo ? period(filters.periodo) : 'período mais recente de cada indicador'}${descriptor ? ` · busca: “${descriptor}”` : ''}`
          : `Nenhum indicador IBGE${descriptor ? ` para “${descriptor}”` : ''}. ${filters.categoria==='Educação'?'Veja também as bases oficiais acima.':'Tente outro período ou tema.'}`}
      </p>
      {groups.map((group,groupIndex)=>{
        const isCollapsed=collapsed.has(group.key)
        const panelId='group-panel-'+groupIndex
        return <section className="group" key={group.key} aria-label={group.key}>
          <div className="row group-head">
            <h3>{group.key} <span className="count">{group.rows.length} {group.rows.length===1?'indicador':'indicadores'}</span></h3>
            <button type="button" className="collapse" aria-expanded={!isCollapsed}
              aria-controls={panelId} onClick={()=>toggleGroup(group.key)}>
              {isCollapsed ? <ChevronDown aria-hidden="true" size={17}/> : <ChevronUp aria-hidden="true" size={17}/>}
              {isCollapsed ? 'Mostrar' : 'Minimizar'}
            </button>
          </div>
          <div id={panelId} className="cards" hidden={isCollapsed}>
            {group.rows.map(({row,item})=>{
              const open=expanded===row.id
              const path=trail(item.name)
              return <article key={row.id} data-indicator={row.id} className={'card'+(open?' open':'')}>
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
        </section>
      })}
    </>}
  </section>
}
