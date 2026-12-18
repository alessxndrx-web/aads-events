const panel=document.querySelector('#reloj')
function actualizar(){
 const m=Math.ceil((Date.parse('2026-12-20T14:00:00-06:00')-Date.now())/60000)
 panel.textContent=m>0?'Faltan '+Math.floor(m/60)+' h '+m%60+' min':m>-180?'Horario de clase':'Horario finalizado'
}
if(panel){actualizar();setInterval(actualizar,30000)}

const el=id=>document.getElementById(id)
if(el('datos')){
 el('filtro').disabled=el('orden').disabled=false
 el('filtro').oninput=e=>document.querySelectorAll('blockquote').forEach(q=>q.hidden=!q.textContent.toLowerCase().includes(e.target.value.toLowerCase()))
 el('orden').onclick=()=>el('datos').append(...Array.from(el('datos').children).reverse())
}
if(el('estado')){
 const old=JSON.parse(el('estado').textContent)
 let dirty=false
 document.addEventListener('input',()=>dirty=true)
 let delay=15000
 async function consultar(){
 if(document.hidden){setTimeout(consultar,30000);return}
 try{
 const r=await fetch('/estado/',{cache:'no-store',signal:AbortSignal.timeout(10000)})
 if(r.redirected||r.status===403){
  el('cambio').textContent='La sesión terminó. Copiá tu respuesta antes de iniciar sesión otra vez.'
  return
 }
 if(!r.ok)throw Error()
 const next=await r.json()
 delay=15000
 el('aviso').textContent=next.aviso
 el('instrucciones').textContent=next.instrucciones
 if(['fase','labs','evaluacion','sala','meet'].some(k=>JSON.stringify(next[k])!==JSON.stringify(old[k]))){
 if(!dirty)location.reload()
 else el('cambio').innerHTML='Hay cambios en la sala. Guardá tu respuesta y <a href="/">actualizá el recorrido</a>.'
 }else el('cambio').textContent=''
 }catch{delay=Math.min(delay*2,120000);el('cambio').textContent='Sin conexión o sesión vencida. Conservá tu respuesta y comprobá el acceso.'}
 setTimeout(consultar,delay+Math.random()*4000)
 }
 setTimeout(consultar,12000+Math.random()*5000)
}
if(el('room')){
 const modes=document.querySelectorAll('[data-mode]')
 function layout(mode){
  el('room').dataset.layout=mode
  modes.forEach(btn=>btn.setAttribute('aria-pressed',String(btn.dataset.mode===mode)))
 }
 modes.forEach(btn=>btn.onclick=()=>layout(btn.dataset.mode))
 const source=document.querySelector('[name=fuente]')
 const rows=[...document.querySelectorAll('blockquote')]
 for(const row of rows){
  row.dataset.search=row.textContent.toLowerCase()
  if(!source)continue
  const cite=document.createElement('button')
  cite.type='button'
  cite.textContent='Citar ficha '+(Number(row.dataset.index)+1)
  cite.onclick=()=>{
   source.value=row.dataset.index
   source.dispatchEvent(new Event('change',{bubbles:true}))
   source.dispatchEvent(new Event('input',{bubbles:true}))
   layout('both')
   source.focus()
  }
  row.append(document.createElement('br'),cite)
 }
 if(source)source.onchange=()=>rows.forEach(row=>row.querySelector('button').setAttribute('aria-pressed',String(source.value===row.dataset.index)))
 el('filtro').oninput=e=>{
  rows.forEach(row=>row.hidden=!row.dataset.search.includes(e.target.value.trim().toLowerCase()))
  el('matches').textContent=rows.filter(row=>!row.hidden).length+' fichas visibles'
 }
}
if(el('instant'))el('instant').onchange=e=>{
 el('fail').value=Number(e.target.value)
 el('reading').textContent=e.target.value+' de 20 respuestas con error 503'
}
if(el('claim'))el('claim').onchange=e=>{
 el('contrast').textContent=e.target.value==='0'?'¿La fuente cuenta reportes, personas o cuentas?':'¿El horario corresponde a la recuperación o al cierre de la investigación?'
}
if(el('print'))el('print').onclick=()=>window.print()

function connectivity(){
 const message=navigator.onLine?'Conexión restablecida. Revisá y enviá tu respuesta.':'Sin conexión. Conservá esta pestaña abierta hasta recuperar la red.'
 if(el('connection'))el('connection').textContent=message
}
window.addEventListener('online',connectivity)
window.addEventListener('offline',connectivity)
if(!navigator.onLine)connectivity()
if(el('room'))el('room').addEventListener('submit',event=>{
 if(!navigator.onLine){event.preventDefault();connectivity();el('connection').scrollIntoView()}
})

if(el('compare')){
 const choices=[]
 const comparison=el('compare')
 comparison.hidden=false
 for(const row of document.querySelectorAll('blockquote')){
  const label=document.createElement('label')
  const input=document.createElement('input')
  input.type='checkbox'
  label.append(input, ' Comparar ficha '+(Number(row.dataset.index)+1))
  choices.push([input,row.firstChild.textContent])
  row.append(label)
 }
 comparison.onclick=()=>{
  const picked=choices.filter(([box])=>box.checked)
  el('pair').textContent=picked.length===2?picked.map(x=>x[1]).join(' ↔ '):'Marcá exactamente dos fichas para compararlas.'
 }
}

// Un borrador por inscripción, versión y actividad dentro de esta pestaña.
try {
 const prefix='aads:respuesta:'
 const logout=document.querySelector('form[action="/salir/"]')
 function clearDrafts(){
  for(const k of Object.keys(sessionStorage))if(k.startsWith(prefix))sessionStorage.removeItem(k)
 }
 if(!logout)clearDrafts()
 else logout.addEventListener('submit',clearDrafts)
 const room=el('room')
 if(room){
  const key=prefix+room.dataset.draft
  const step=room.dataset.step
  const form=room.querySelector('form')
  const draft=JSON.parse(sessionStorage.getItem(key)||'null')
  if(draft && (draft.step!==step || Date.now()-draft.at>14400000))sessionStorage.removeItem(key)
  else if(form && draft){
   for(const field of ['razon','opcion','fuente'])form.elements[field].value=draft[field]
   form.elements.fuente.dispatchEvent(new Event('change'))
   form.elements.razon.dispatchEvent(new Event('input',{bubbles:true}))
   el('connection').textContent='Borrador recuperado en esta pestaña. Pendiente de envío.'
  }
  if(form)form.addEventListener('input',()=>{
   try{
    const {razon,opcion,fuente}=form.elements
    sessionStorage.setItem(key,JSON.stringify({step,at:Date.now(),razon:razon.value,opcion:opcion.value,fuente:fuente.value}))
   }catch{el('connection').textContent='Copiá tu respuesta antes de salir. No se pudo guardar el borrador.'}
  })
 }
}catch{/* El navegador puede deshabilitar el almacenamiento. */}

for(const a of document.querySelectorAll('.campusnav a')){
 if(a.search===location.search||(location.search.startsWith('?lab=')&&a.search==='?ruta'))a.setAttribute('aria-current','page')
}
