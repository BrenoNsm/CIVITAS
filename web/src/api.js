import {useEffect, useState} from 'react'

export function useApi(url, delay = 0) {
  const [response, setResponse] = useState({})
  const [attempt, retry] = useState(0)
  useEffect(() => {
    if (!url) return
    const controller = new AbortController()
    const timer = setTimeout(async () => {
      try {
        const result = await fetch(url, {signal: controller.signal})
        if (!result.ok) throw new Error(result.statusText)
        const data = await result.json()
        if (!controller.signal.aborted) setResponse({url, data})
      } catch {
        if (!controller.signal.aborted) setResponse({url, error: true})
      }
    }, delay)
    return () => {
      clearTimeout(timer)
      controller.abort()
    }
  }, [url, delay, attempt])
  return {
    ...(response.url === url ? response : {}),
    retry: () => { setResponse({}); retry(n => n + 1) }
  }
}

export const period = year => year === '-' ? 'Sem período' : year
export const format = (row, item) => {
  if (!row.available) return 'Sem dado'
  if (!item.quantitative) return row.value
  return Number(row.value).toLocaleString('pt-BR', {maximumFractionDigits: 10})
}
