const {JSDOM}=require('jsdom')
const fs=require('node:fs'), assert=require('node:assert/strict')
const replies=[]
require('node:readline').createInterface({input:process.stdin}).on('line',line=>replies.shift()(JSON.parse(line)))
const {window:w}=new JSDOM(fs.readFileSync('web/dist/index.html','utf8'),{
  url:'https://localhost/',runScripts:'outside-only',pretendToBeVisual:true
})
w.HTMLElement.prototype.scrollIntoView=()=>{}
w.fetch=async path=>({ok:true,json:()=>new Promise(resolve=>{replies.push(resolve);process.stdout.write(path+'\n')})})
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
  el.dispatchEvent(new w.Event(el.tagName==='INPUT'?'input':'change',{bubbles:true}))
}
async function test(){
  await until(()=>$('.indicator'))
  assert.equal(all('.topics button').length,9)
  assert.equal(all('select')[0].options.length,16)
  assert.equal(all('input,select').every(el=>el.labels.length>0),true)
  assert.equal(all('svg').every(el=>el.getAttribute('aria-hidden')==='true'),true)
  assert.equal(all('[tabindex]').every(el=>el.tabIndex<=0),true)
  assert.doesNotMatch(w.document.body.textContent,/comparar|mapa temático/i)
  assert.match($('.indicator').textContent,/761.012/)
  $('.indicator').click()
  await until(()=>$('tbody'))
  assert.equal(all('tbody tr').length,13)
  assert.ok($('details a').href.startsWith('https://'))
  for(const button of all('.topics button')){
    button.click()
    await until(()=>button.getAttribute('aria-pressed')==='true' && $('.indicator'))
    assert.equal(all('[aria-pressed=true]').length,1)
  }
  assert.equal(all('.indicator').length,3)
  $('.clear').click()
  await until(()=>$('.pager'))
  all('.pager button')[1].click()
  await until(()=>$('#results p')?.textContent.startsWith('13–'))
  change($('input'),'PIB')
  await until(()=>$('.indicator')?.textContent.includes('Produto Interno'))
  change($('input'),'')
  change($('select'),'1400100')
  await until(()=>$('#results p')?.textContent.includes('Boa Vista'))
  assert.match($('.indicator').textContent,/500.965/)
  change(all('select')[1],'2022')
  await until(()=>$('.period')?.textContent==='2022')
  assert.ok(all('.period').every(el=>el.textContent==='2022'))
  assert.match($('.downloads a').href,/periodo=2022/)
  console.error('OK · 9 temas, filtros, série, fonte, paginação e exportação')
}
test().then(()=>process.exit(0)).catch(e=>{console.error(e);process.exit(1)})
