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
