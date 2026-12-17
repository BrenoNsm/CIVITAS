import React, {useEffect, useRef, useState} from 'react'
import {ArrowUpRight, MessageCircle, Send, X} from 'lucide-react'

const WELCOME = 'Olá! Sou a Clara, assistente do CIVITAS. Consulto apenas os indicadores de Roraima e dos 15 municípios disponíveis neste site. Posso localizar um indicador, explicar o valor mais recente e apontar o cartão e a fonte. O que você quer consultar?'
const SUGGESTIONS = ['Qual o IDEB de Roraima?', 'Qual a população de Boa Vista?', 'Quais indicadores de saúde estão disponíveis?']

export default function Assistant({filters, onNavigate}) {
  const [open, setOpen] = useState(false)
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [messages, setMessages] = useState(() => [{
    id: 'welcome', role: 'assistant', content: WELCOME, suggestions: SUGGESTIONS
  }])
  const launcherRef = useRef(null)
  const inputRef = useRef(null)
  const endRef = useRef(null)
  const nextId = useRef(1)
  const wasOpen = useRef(false)
  const skipLauncherFocus = useRef(false)

  useEffect(() => {
    if (open) {
      wasOpen.current = true
      inputRef.current?.focus()
      return
    }
    if (wasOpen.current) {
      wasOpen.current = false
      if (skipLauncherFocus.current) skipLauncherFocus.current = false
      else launcherRef.current?.focus()
    }
  }, [open])

  useEffect(() => {
    if (!open) return
    function onKey(event) {
      if (event.key === 'Escape') {
        skipLauncherFocus.current = false
        setOpen(false)
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [open])

  useEffect(() => {
    if (open) endRef.current?.scrollIntoView({block: 'end'})
  }, [open, messages, loading])

  async function send(text) {
    const pergunta = (text ?? input).trim()
    if (!pergunta || loading) return
    const history = messages.slice(-8).map(({role, content}) => ({role, content: content.slice(0, 1200)}))
    setMessages(previous => [...previous, {id: nextId.current++, role: 'user', content: pergunta}])
    setInput('')
    setError('')
    setLoading(true)
    try {
      const response = await fetch('/api/v1/assistente', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          mensagem: pergunta,
          historico: history,
          localidade: filters.localidade,
          periodo: filters.periodo,
        }),
      })
      const data = await response.json().catch(() => ({}))
      if (!response.ok) {
        const detail = typeof data.detail === 'string' ? data.detail : ''
        throw new Error(detail || 'Não foi possível consultar o assistente agora. Tente novamente.')
      }
      setMessages(previous => [...previous, {
        id: nextId.current++,
        role: 'assistant',
        content: data.resposta,
        links: Array.isArray(data.links) ? data.links : [],
        suggestions: Array.isArray(data.sugestoes) ? data.sugestoes : [],
      }])
    } catch (err) {
      setError(err.message || 'Não foi possível consultar o assistente agora. Tente novamente.')
    } finally {
      setLoading(false)
    }
  }

  function submit(event) {
    event.preventDefault()
    send()
  }

  function inputKeys(event) {
    if (event.key !== 'Enter' || event.shiftKey || event.ctrlKey || event.metaKey || event.altKey) return
    event.preventDefault()
    if (event.nativeEvent?.isComposing || event.isComposing || event.keyCode === 229 || event.repeat) return
    const form = event.currentTarget.form
    if (!form) return
    if (typeof form.requestSubmit === 'function') form.requestSubmit()
    else form.dispatchEvent(new Event('submit', {bubbles: true, cancelable: true}))
  }

  function openLink(link, event) {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button !== 0) return
    event.preventDefault()
    skipLauncherFocus.current = true
    setOpen(false)
    onNavigate(link)
  }

  const lastAssistant = [...messages].reverse().find(message => message.role === 'assistant')?.id

  if (!open) return <button ref={launcherRef} type="button" className="chat-launcher"
    aria-expanded="false" aria-haspopup="dialog" onClick={() => setOpen(true)}>
    <MessageCircle size={20} aria-hidden="true" focusable="false"/>
    <span>Clara</span>
    <small>Assistente CIVITAS</small>
  </button>

  return <section id="chat-panel" className="chat-panel" role="dialog" aria-modal="false" aria-labelledby="chat-title">
    <div className="chat-head">
      <div className="chat-identity">
        <span className="chat-avatar" aria-hidden="true">C</span>
        <div>
          <h2 id="chat-title">Clara</h2>
          <p>Assistente CIVITAS · somente dados do site</p>
        </div>
      </div>
      <button type="button" className="chat-close" aria-label="Fechar assistente Clara" onClick={() => setOpen(false)}>
        <X size={20} aria-hidden="true" focusable="false"/>
      </button>
    </div>
    <div className="chat-log" role="log" aria-live="polite" aria-relevant="additions text" aria-busy={loading}>
      {messages.map(message => {
        const showSuggestions = message.role === 'assistant' && message.id === lastAssistant && !loading && message.suggestions?.length
        return <div key={message.id} className={'chat-msg ' + message.role}>
          <p>{message.content}</p>
          {message.role === 'assistant' && message.links?.length > 0 && <div className="chat-links" aria-label="Cartões relacionados">
            {message.links.map((link, index) => <a key={link.id + '-' + index} className="chat-link" href={link.href}
              onClick={event => openLink(link, event)}
              aria-label={'Abrir o cartão ' + link.titulo + ' em ' + link.localidade_nome}>
              <span className="chat-link-title">{link.titulo}</span>
              <small>{link.localidade_nome} · {link.tema} · {link.valor}{link.unidade ? ' ' + link.unidade : ''}{link.periodo ? ' · ' + link.periodo : ''}</small>
              <ArrowUpRight className="chat-link-icon" size={15} aria-hidden="true" focusable="false"/>
            </a>)}
          </div>}
          {showSuggestions && <div className="chat-suggestions" aria-label="Perguntas sugeridas">
            {message.suggestions.map(suggestion => <button key={suggestion} type="button" onClick={() => send(suggestion)}>{suggestion}</button>)}
          </div>}
        </div>
      })}
      {loading && <div className="chat-msg assistant chat-loading">
        <p role="status">Consultando os indicadores do CIVITAS…</p>
      </div>}
      <div ref={endRef}/>
    </div>
    <p className="chat-note">Respostas geradas por IA com base nos indicadores do CIVITAS. Confira a fonte no cartão e não envie dados pessoais.</p>
    {error && <p className="chat-error" role="alert">{error}</p>}
    <form className="chat-form" onSubmit={submit}>
      <label htmlFor="chat-input">Pergunte sobre os dados de Roraima</label>
      <div className="chat-compose">
        <textarea id="chat-input" ref={inputRef} rows="2" maxLength="1200" value={input}
          placeholder="Ex.: Qual a população de Boa Vista?" readOnly={loading}
          onChange={event => setInput(event.target.value)} onKeyDown={inputKeys}/>
        <button type="submit" className="chat-send" disabled={loading || !input.trim()} aria-label="Enviar pergunta">
          <Send size={18} aria-hidden="true" focusable="false"/>
        </button>
      </div>
    </form>
  </section>
}
