import React from 'react'
import {Download} from 'lucide-react'
import {useApi, period, format} from './api'

export function Downloads({url, label}) {
  return <div className="downloads" role="group" aria-label={label}>
    <Download aria-hidden="true" size={17}/>
    <a href={url+'&formato=csv'} aria-label={label+' em CSV'}>CSV</a>
    <a href={url+'&formato=xlsx'} aria-label={label+' em Excel'}>Excel</a>
  </div>
}

export function Pending({request}) {
  return request.error
    ? <p role="alert">Consulta indisponível. <button onClick={request.retry}>Tentar novamente</button></p>
    : <p role="status">Consultando dados…</p>
}

function describe(value) {
  if (Array.isArray(value)) return value.map(describe).filter(Boolean).join(' · ')
  return typeof value==='object' && value ? JSON.stringify(value) : value
}

function Source({row,item}) {
  const notes = describe(row.notes)
  return <details>
    <summary>Fonte e notas</summary>
    <p>{describe(row.producer) || 'IBGE'} · {item.survey} · {item.id}</p>
    <p>Publicação da pesquisa: {row.publication || 'não informada'}</p>
    {notes && <p>{notes}</p>}
    <a href={row.meta}>Metadados</a> · <a href={row.url}>API de origem</a>
  </details>
}

export default function Series({item, code}) {
  const url = '/api/v1/serie?'+new URLSearchParams({indicador:item.id, localidade:code})
  const request = useApi(url)
  if (!request.data) return <Pending request={request}/>
  const {rows} = request.data
  const maximum = Math.max(0,...rows.filter(r=>r.available).map(r=>Number(r.value)))
  const plot = item.quantitative && maximum > 0 && rows.length > 1
  return <div className="series">
    <div className="row"><h3>Série histórica</h3><Downloads url={url} label="Baixar série"/></div>
    <table>
      <thead><tr><th>Período</th><th>{item.unit || 'Valor'}</th><th>Documentação</th></tr></thead>
      <tbody>{rows.map(r=><tr key={r.year}>
        <th scope="row">{period(r.year)}</th>
        <td>{format(r,item)}
          {plot && r.available ? <div aria-hidden="true" className="bar" style={{width:100*Number(r.value)/maximum+'%'}}/> : null}
        </td>
        <td><Source row={r} item={item}/></td>
      </tr>)}</tbody>
    </table>
  </div>
}
