document.querySelectorAll('[data-note]').forEach(button=>{
  button.onclick=()=>{
    document.querySelectorAll('[data-note]').forEach(el=>el.setAttribute('aria-pressed',String(el===button)));
    document.querySelector('.note').textContent=button.dataset.note;
  };
});
const logs=document.querySelector('#logs'), pick=document.querySelector('#filter');
if(logs){
  pick.onchange=()=>Array.from(logs.children).forEach(row=>row.hidden=!!pick.value && row.dataset.status!==pick.value);
  document.querySelector('#reverse').onclick=()=>logs.replaceChildren(...Array.from(logs.children).reverse());
}
