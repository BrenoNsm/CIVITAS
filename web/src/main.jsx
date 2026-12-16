import React,{useState} from 'react'
import {createRoot} from 'react-dom/client'
import {GraduationCap, HeartPulse, Users, Banknote, MapPinned, BusFront, BriefcaseBusiness,
  HandHeart, Landmark, Search, MapPin, CalendarDays, Database, Check} from 'lucide-react'
import {useApi,period} from './api'
import Results from './Results'
import {Pending} from './Series'
import './style.css'

const topics=[
  ['Educação',GraduationCap], ['Saúde',HeartPulse], ['População',Users],
  ['Economia',Banknote], ['Território',MapPinned], ['Transporte',BusFront],
  ['Trabalho e rendimento',BriefcaseBusiness,'Trabalho e renda'],
  ['Desenvolvimento humano',HandHeart], ['Gestão pública',Landmark]
]

function Header({date}) {
  return <header><div className="wrap row">
    <div className="identity">
      <svg aria-hidden="true" width="36" height="36" viewBox="0 0 36 36">
        <path fill="#69dfc8" d="M1 17l8-5v21H1zm12-8 8-5v29h-8z"/>
        <path fill="white" d="M25 2l8 5v26h-8z"/>
      </svg>
      CIVITAS
      <span>Inteligência Estatística para o Controle Externo</span>
    </div>
    {date && <span className="date"><Database size={16} aria-hidden="true"/> Coleta em {date}</span>}
  </div></header>
}

const initial={localidade:'14',periodo:'',q:'',categoria:''}

function Explorer({catalog}) {
  const [filters,setFilters]=useState(initial)
  const [page,setPage]=useState(0)
  const {localidade,periodo,q,categoria}=filters
  const towns=Object.entries(catalog.places).filter(([c])=>c!=='14').sort((a,b)=>a[1].localeCompare(b[1],'pt-BR'))
  function update(patch){
    setFilters(previous=>({...previous,...patch}))
    setPage(0)
  }
  function showResults(){
    const panel=document.getElementById('results')
    panel.focus({preventScroll:true})
    panel.scrollIntoView({block:'start'})
  }
  return <main id="main" className="wrap" tabIndex={-1}>
    <h1>Consulta de indicadores</h1>
    <p>Explore os dados de Roraima e dos 15 municípios por tema ou palavra-chave.</p>
    <form onSubmit={ev=>{ev.preventDefault();showResults()}}>
      <label>Localidade
        <span><MapPin aria-hidden="true"/>
          <select value={localidade} onChange={e=>update({localidade:e.target.value,periodo:''})}>
            <option value="14">Roraima (estado)</option>
            {towns.map(([code,name])=><option value={code} key={code}>{name}</option>)}
          </select>
        </span>
      </label>
      <label>Buscar indicador
        <span><Search aria-hidden="true"/>
          <input type="search" placeholder="Ex. população, PIB ou matrículas" maxLength={200}
            value={q} onChange={e=>update({q:e.target.value})}/>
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
        <button className="clear" disabled={!q&&!categoria&&!periodo} onClick={()=>update({...initial,localidade})}>Limpar filtros</button>
      </div>
      <div className="topics">
        {topics.map(([key,Icon,name])=><button key={key} aria-pressed={key===categoria}
          onClick={()=>update({categoria:categoria===key?'':key})}>
          <Icon size={27} strokeWidth={1.7} aria-hidden="true"/>{name||key}
          {key===categoria && <Check size={18} aria-hidden="true"/>}
        </button>)}
      </div>
    </section>
    <Results key={JSON.stringify(filters)+page} catalog={catalog} filters={filters} page={page}
      changePage={next=>{setPage(next);requestAnimationFrame(showResults)}}/>
    <footer>Fonte: IBGE Cidades e SIDRA · Abra um indicador para consultar a série, o produtor e as notas metodológicas.</footer>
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
