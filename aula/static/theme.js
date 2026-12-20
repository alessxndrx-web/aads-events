const root=document.documentElement
try{root.dataset.theme=localStorage.getItem('aads-theme')||'light'}catch{}
document.addEventListener('DOMContentLoaded',()=>{
 const toggle=document.querySelector('#theme')
 const sync=()=>toggle.setAttribute('aria-pressed',String(root.dataset.theme==='dark'))
 sync()
 toggle.onclick=()=>{
  root.dataset.theme=root.dataset.theme==='dark'?'light':'dark'
  sync()
  try{localStorage.setItem('aads-theme',root.dataset.theme)}catch{}
 }
})

document.addEventListener('DOMContentLoaded',()=>{
 const tracks=document.querySelectorAll('[data-track]')
 for(const tab of tracks)tab.onclick=()=>{
  for(const item of tracks){
   item.setAttribute('aria-pressed',String(item===tab))
   document.getElementById(item.dataset.track).hidden=item!==tab
  }
 }
})

document.addEventListener('DOMContentLoaded',()=>{
 const menus=[...document.querySelectorAll('.menu,.mobileMenu')]
 document.addEventListener('click',e=>{
  for(const m of menus)if(!m.contains(e.target)||e.target.closest('a'))m.open=false
 })
 document.addEventListener('keydown',e=>{
  if(e.key!=='Escape')return
  const m=document.querySelector('.menu[open],.mobileMenu[open] .menu[open]')||document.querySelector('.mobileMenu[open]')
  if(m){m.open=false;m.querySelector('summary').focus()}
 })
 const demo=document.querySelector('#demo')
 if(demo)demo.onsubmit=e=>{
  e.preventDefault()
  demo.querySelector('output').textContent=demo.elements.valor.valueAsNumber===60?'Correcto. 12 ÷ 20 × 100 = 60 %.':'Dividí la cantidad de errores entre el total y multiplicá por 100.'
 }
})

document.addEventListener('DOMContentLoaded',()=>{
 for(const form of document.querySelectorAll('form[method="post"]')){
  const status=document.createElement('span')
  status.setAttribute('role','status')
  form.append(status)
  for(const input of form.querySelectorAll('input')){
   const hint={nombre:'name',correo:'email',email:'email',username:'username',password:'current-password',pais:'country-name'}[input.name]
   if(hint)input.autocomplete=hint
  }
  form.addEventListener('submit',event=>{
   if(form.ariaBusy==='true'){event.preventDefault();return}
   if(event.defaultPrevented)return
   form.setAttribute('aria-busy','true')
   status.textContent=' Enviando…'
  })
  window.addEventListener('pageshow',()=>{form.removeAttribute('aria-busy');status.textContent=''})
 }
 document.querySelectorAll('.errorlist').forEach(el=>el.setAttribute('role','alert'))
})


try{
 if(!sessionStorage.getItem('academy-intro')){
   document.documentElement.classList.add('enterAcademy');
   sessionStorage.setItem('academy-intro','1');
 }
}catch{}
