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
 setInterval(async()=>{
 try{
 const r=await fetch('/estado/',{cache:'no-store'})
 if(!r.ok||r.redirected)throw Error()
 const next=await r.json()
 el('aviso').textContent=next.aviso
 el('instrucciones').textContent=next.instrucciones
 if(['labs','evaluacion','sala','meet'].some(k=>JSON.stringify(next[k])!==JSON.stringify(old[k]))){
 if(!dirty)location.reload()
 else el('cambio').innerHTML='Hay cambios en la sala. Guardá tu respuesta y <a href="/">actualizá el recorrido</a>.'
 }else el('cambio').textContent=''
 }catch{el('cambio').textContent='Sin conexión o sesión vencida. Conservá tu respuesta y comprobá el acceso.'}
 },15000)
}