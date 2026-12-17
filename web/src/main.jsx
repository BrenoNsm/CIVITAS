import React,{useEffect,useState} from 'react'
import {createRoot} from 'react-dom/client'
import {GraduationCap, HeartPulse, Users, Banknote, MapPinned, BusFront, BriefcaseBusiness,
  HandHeart, Landmark, MapPin, CalendarDays, Database, Check} from 'lucide-react'
import {useApi,period} from './api'
import Results from './Results'
import {Pending} from './Series'
import Assistant from './Assistant'
import './style.css'

const topics=[
  ['Educação',GraduationCap], ['Saúde',HeartPulse], ['População',Users],
  ['Economia',Banknote], ['Território',MapPinned], ['Transporte',BusFront],
  ['Trabalho e rendimento',BriefcaseBusiness,'Trabalho e renda'],
  ['Desenvolvimento humano',HandHeart], ['Gestão pública',Landmark]
]
const themeKeys=new Set(topics.map(([key])=>key))
const themeFor=category=>category==='Administração'||category==='Finanças públicas'?'Gestão pública':category

function Header({date}) {
  return <header><div className="wrap row">
    <div className="identity">
      <img className="brand" src="/civitas-logo.png" alt="CIVITAS" width="2172" height="724"/>
    </div>
    {date && <span className="date"><Database size={16} aria-hidden="true"/> Coleta em {date}</span>}
  </div></header>
}

function initialFilters(catalog){
  const params=new URLSearchParams(window.location.search)
  const asked=params.get('localidade')
  const localidade=catalog.places[asked]?asked:'14'
  const askedPeriod=params.get('periodo')
  const periodo=askedPeriod&&(catalog.years[localidade]||[]).includes(askedPeriod)?askedPeriod:''
  const askedCategory=params.get('categoria')
  let categoria=themeKeys.has(askedCategory)?askedCategory:''
  const indicator=params.get('indicador')
  if (indicator && catalog.items[indicator]) {
    const derived=themeFor(catalog.items[indicator].category)
    if (themeKeys.has(derived)) categoria=derived
  }
  return {localidade,periodo,categoria}
}

function initialFocus(catalog){
  const id=new URLSearchParams(window.location.search).get('indicador')
  return id && catalog.items[id] ? {id,nonce:0} : null
}

function Explorer({catalog}) {
  const [filters,setFilters]=useState(()=>initialFilters(catalog))
  const [focus,setFocus]=useState(()=>initialFocus(catalog))
  const {localidade,periodo,categoria}=filters
  const towns=Object.entries(catalog.places).filter(([c])=>c!=='14').sort((a,b)=>a[1].localeCompare(b[1],'pt-BR'))

  useEffect(()=>{
    const params=new URLSearchParams()
    if (localidade!=='14') params.set('localidade',localidade)
    if (periodo) params.set('periodo',periodo)
    if (categoria) params.set('categoria',categoria)
    if (focus) params.set('indicador',focus.id)
    const query=params.toString()
    window.history.replaceState(null,'',query?'?'+query:window.location.pathname)
  },[localidade,periodo,categoria,focus])

  function update(patch){
    setFilters(previous=>({...previous,...patch}))
    setFocus(null)
  }
  function navigate(link){
    const item=catalog.items[link.id]
    const target=catalog.places[link.localidade]?link.localidade:filters.localidade
    const theme=themeFor(item?.category||link.categoria||link.tema)
    const period=link.periodo&&(catalog.years[target]||[]).includes(link.periodo)?link.periodo:''
    setFilters({localidade:target,periodo:period,categoria:themeKeys.has(theme)?theme:''})
    setFocus({id:link.id,nonce:Date.now()})
  }
  function showResults(){
    const panel=document.getElementById('results')
    panel.focus({preventScroll:true})
    panel.scrollIntoView({block:'start'})
  }
  return <main id="main" className="wrap" tabIndex={-1}>
    <h1>Consulta de indicadores</h1>
    <p>Explore os dados de Roraima e dos 15 municípios por tema.</p>
    <form onSubmit={ev=>{ev.preventDefault();showResults()}}>
      <label>Localidade
        <span><MapPin aria-hidden="true"/>
          <select value={localidade} onChange={e=>update({localidade:e.target.value,periodo:''})}>
            <option value="14">Roraima (estado)</option>
            {towns.map(([code,name])=><option value={code} key={code}>{name}</option>)}
          </select>
        </span>
      </label>
      <label>Período
        <span><CalendarDays aria-hidden="true"/>
          <select value={periodo} onChange={e=>update({periodo:e.target.value})}>
            <option value="">Mais recente</option>
            {catalog.years[localidade].map(y=><option key={y} value={y}>{period(y)}</option>)}
          </select>
        </span>
      </label>
      <button type="submit" className="jump">Ver resultados</button>
    </form>
    <section aria-labelledby="topics">
      <div className="row">
        <h2 id="topics">Áreas temáticas</h2>
        <button className="clear" disabled={!categoria&&!periodo} onClick={()=>update({periodo:'',categoria:''})}>Limpar filtros</button>
      </div>
      <div className="topics">
        {topics.map(([key,Icon,name])=><button key={key} aria-pressed={key===categoria}
          onClick={()=>update({categoria:categoria===key?'':key})}>
          <Icon size={26} strokeWidth={1.7} aria-hidden="true"/>{name||key}
          {key===categoria && <Check size={18} aria-hidden="true"/>}
        </button>)}
      </div>
    </section>
    <Results key={JSON.stringify(filters)} catalog={catalog} filters={filters} focus={focus}/>
    <footer>Fontes: IBGE Cidades e SIDRA; bases educacionais INEP quando disponíveis. Abra um indicador para consultar a série, o produtor e as notas metodológicas.</footer>
    <Assistant filters={filters} onNavigate={navigate}/>
  </main>
}

function App(){
  const catalog=useApi('/api/v1/catalogo')
  return <>
    <a className="skip" href="#main">Ir para a consulta</a>
    <Header date={catalog.data?.date}/>
    {catalog.data ? <Explorer catalog={catalog.data}/> : <main id="main" className="wrap"><Pending request={catalog}/></main>}
  </>
}

createRoot(document.getElementById('root')).render(<App/>)
