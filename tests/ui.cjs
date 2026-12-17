const {JSDOM}=require('jsdom')
const fs=require('node:fs'), assert=require('node:assert/strict')
const replies=[]
require('node:readline').createInterface({input:process.stdin}).on('line',line=>replies.shift()(JSON.parse(line)))
const {window:w}=new JSDOM(fs.readFileSync('web/dist/index.html','utf8'),{
  url:'https://localhost/',runScripts:'outside-only',pretendToBeVisual:true
})
w.HTMLElement.prototype.scrollIntoView=()=>{}
const chatReply={
  resposta:'A população estimada de Roraima é 761.012 pessoas.',
  links:[{
    id:'29171',titulo:'População estimada',nome:'População estimada',categoria:'População',
    tema:'População',localidade:'14',localidade_nome:'Roraima',periodo:'2025',
    valor:'761.012',unidade:'pessoas',href:'/?localidade=14&categoria=Popula%C3%A7%C3%A3o&indicador=29171'
  }],
  sugestoes:['Qual a população de Boa Vista?']
}
let posted=null
w.fetch=async (path,options={})=>{
  if (path==='/api/v1/assistente' && options.method==='POST') {
    posted=JSON.parse(options.body)
    return {ok:true,json:async()=>chatReply}
  }
  return {ok:true,json:()=>new Promise(resolve=>{replies.push(resolve);process.stdout.write(path+'\n')})}
}
const $=s=>w.document.querySelector(s),all=s=>[...w.document.querySelectorAll(s)]
w.eval(fs.readFileSync('web/dist'+$('script').getAttribute('src'),'utf8'))
async function until(check){
  for(let i=0;i<250;i++){
    if(check())return
    await new Promise(resolve=>setTimeout(resolve,20))
  }
  throw Error(w.document.body.textContent.slice(0,600))
}
function change(el,v){
  Object.getOwnPropertyDescriptor(Object.getPrototypeOf(el),'value').set.call(el,v)
  el.dispatchEvent(new w.Event(el.tagName==='INPUT'||el.tagName==='TEXTAREA'?'input':'change',{bubbles:true}))
}
async function test(){
  await until(()=>$('.indicator'))
  assert.equal($('img.brand').getAttribute('alt'),'CIVITAS')
  assert.match($('img.brand').getAttribute('src'),/civitas-logo\.png$/)
  assert.equal($('link[rel="icon"]').getAttribute('href'),'/favicon.png')
  assert.doesNotMatch($('header').textContent,/Inteligência Estatística/)
  assert.equal(all('.topics button').length,9)
  assert.equal(all('select').length,2)
  assert.equal(all('select')[0].options.length,16)
  assert.equal(all('input').length,0)
  assert.equal(all('input,select').every(el=>el.labels.length>0),true)
  assert.equal(all('svg').every(el=>el.getAttribute('aria-hidden')==='true'),true)
  assert.equal(all('[tabindex]').every(el=>el.tabIndex<=0),true)
  assert.doesNotMatch(w.document.body.textContent,/comparar|mapa temático/i)
  assert.ok(all('.cards').length>1)
  assert.ok(all('.group').length>1)
  assert.match(w.document.body.textContent,/761\.012/)
  const populacao=all('.indicator').find(el=>el.textContent.includes('População estimada'))
  populacao.click()
  await until(()=>$('tbody'))
  assert.ok(all('tbody tr').length>10)
  assert.ok($('details a').href.startsWith('https://'))
  $('.indicator').click()
  for(const button of all('.topics button')){
    button.click()
    await until(()=>button.getAttribute('aria-pressed')==='true' && $('.indicator'))
    assert.equal(all('.topics [aria-pressed=true]').length,1)
    assert.ok(all('.card').length>=1)
    if (button.textContent.includes('Educação') && all('.card').length>100) {
      await until(()=>$('.education-card'))
      assert.match($('.education-results').textContent,/Censo Escolar/)
      assert.match($('.education-results').textContent,/IDEB observado/)
      assert.ok(all('.group').length>3)
      assert.match(w.document.body.textContent,/5,7/)
      assert.match(w.document.body.textContent,/Anos iniciais · Pública/)
      assert.match(w.document.body.textContent,/Matrículas › Ensino médio/)
      change($('#theme-search'),'14004275')
      await until(()=>$('.education-results')?.textContent.includes('INEP 14004275'))
      assert.equal(all('.education-results .education-card').length,1)
      $('.clear-search').click()
    }
  }
  const saude=all('.topics button').find(b=>b.textContent.includes('Saúde'))
  saude.click()
  await until(()=>$('#results h2')?.textContent==='Saúde' && all('.card').length>50)
  assert.ok(all('.group').length>3)
  assert.ok(all('.spark').length>0)
  assert.ok(all('.trend').length>0)
  const saudeSearch=$('#theme-search')
  assert.ok(saudeSearch && saudeSearch.labels.length>0)
  assert.equal(saudeSearch.getAttribute('role'),'combobox')
  const collapse=$('.group-head .collapse')
  const panelId=collapse.getAttribute('aria-controls')
  assert.equal(collapse.getAttribute('aria-expanded'),'true')
  assert.equal(w.document.getElementById(panelId).hidden,false)
  collapse.click()
  await until(()=>collapse.getAttribute('aria-expanded')==='false')
  assert.equal(w.document.getElementById(panelId).hidden,true)
  collapse.click()
  await until(()=>collapse.getAttribute('aria-expanded')==='true')
  assert.equal(w.document.getElementById(panelId).hidden,false)
  change(saudeSearch,'mortalidade')
  await until(()=>all('[role=option]').length>0)
  assert.ok(all('[role=option]').every(el=>el.textContent.toLowerCase().includes('mortalidade')))
  const nascidos=all('[role=option]').find(el=>el.textContent.includes('Nascidos vivos'))
  assert.ok(nascidos)
  nascidos.click()
  await until(()=>all('.card').length===1 && $('#results p')?.textContent.includes('busca'))
  assert.equal(all('.group').length,1)
  assert.match($('.indicator').textContent,/Nascidos vivos/)
  $('.clear-search').click()
  await until(()=>all('.card').length>50 && all('[role=option]').length===0)
  const gestao=all('.topics button').find(b=>b.textContent.includes('Gestão'))
  gestao.click()
  await until(()=>$('#results h2')?.textContent==='Gestão pública' && all('.card').length===3)
  assert.equal(all('.indicator').length,3)
  $('.clear').click()
  await until(()=>$('#results h2')?.textContent==='Todos os temas' && all('.group').length>=8)
  assert.ok(all('.group').length>=8)
  change($('select'),'1400100')
  await until(()=>$('#results p')?.textContent.includes('Boa Vista') && all('.card').length>100)
  assert.match(w.document.body.textContent,/500\.965/)
  change(all('select')[1],'2022')
  await until(()=>$('.period')?.textContent==='2022')
  assert.ok(all('.period').every(el=>el.textContent==='2022'))
  assert.match($('.downloads a').href,/periodo=2022/)

  const launcher=$('.chat-launcher')
  assert.ok(launcher)
  assert.equal(launcher.getAttribute('aria-expanded'),'false')
  launcher.click()
  await until(()=>$('#chat-panel'))
  assert.equal($('#chat-title').textContent,'Clara')
  const chatInput=$('#chat-input')
  assert.ok(chatInput.labels.length>0)
  assert.equal(w.document.activeElement,chatInput)
  change(chatInput,'Qual a população de Roraima?')
  await until(()=>!$('.chat-send').disabled)
  $('.chat-send').click()
  await until(()=>all('.chat-msg').some(el=>el.textContent.includes('761.012')))
  assert.equal(posted.mensagem,'Qual a população de Roraima?')
  assert.equal(posted.localidade,'1400100')
  assert.equal(posted.periodo,'2022')
  const chatLink=$('.chat-link')
  assert.ok(chatLink)
  assert.match(chatLink.getAttribute('href'),/indicador=29171/)
  chatLink.click()
  await until(()=>$('#results h2')?.textContent==='População' && $('.card.open[data-indicator="29171"]'))
  assert.equal($('#chat-panel'),null)
  await until(()=>$('.card.open tbody'))
  assert.match($('.card.open').textContent,/População estimada/)
  await until(()=>w.location.search.includes('indicador=29171'))
  $('.chat-launcher').click()
  await until(()=>$('#chat-panel'))
  assert.ok($('.chat-log').textContent.includes('761.012'))
  w.dispatchEvent(new w.KeyboardEvent('keydown',{key:'Escape'}))
  await until(()=>!$('#chat-panel') && $('.chat-launcher'))
  assert.equal($('.chat-launcher').getAttribute('aria-expanded'),'false')
  console.error('OK · 9 temas, filtros, cartões, série, fonte, chat e exportação')
}
test().then(()=>process.exit(0)).catch(e=>{console.error(e);process.exit(1)})
