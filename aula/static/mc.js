const form=document.querySelector('#work');
let timer, dirty=false, queue=Promise.resolve(), conflict=false, sending=false;
if(form){
  const out=form.querySelector('output');
  let serial=0;
  function save(op){
    clearTimeout(timer);
    const data=new FormData(form), version=serial;
    if(document.querySelector('#decision') && data.get('choice'))data.set('choice',String(Number(data.get('choice'))-1));
    data.set('op',op);
    queue=queue.then(async()=>{
      if(conflict)return;
      data.set('rev',form.elements.rev.value);
      out.textContent='Guardando…';
      try{
        const res=await fetch(form.action,{method:'POST',body:data});
        if(res.status===429)throw Error();
        const result=await res.json();
        if(!res.ok){
          conflict=res.status===409;
          out.textContent=result.error;
          if(res.status===423 && dirty)timer=setTimeout(()=>save('draft'),15000);
          return;
        }
        form.elements.rev.value=result.rev;
        if(version===serial)dirty=false;
        out.textContent='Borrador guardado';
        if(op==='send'){
          conflict=true;dirty=false;
          if(result.following){
            form.querySelectorAll('input,textarea').forEach(el=>el.disabled=true);
            out.textContent='Respuesta correcta · avance guardado';
            document.querySelector('#nextTask').hidden=false;
            document.querySelector('#nextTask').focus();
          }else location.reload();
        }
      }catch{
        out.textContent='Sin confirmación. Conservá esta pestaña. Reintentaremos guardar el borrador.';
        if(!conflict && dirty)timer=setTimeout(()=>save('draft'),7000);
      }finally{
        if(op==='send'&&!conflict){sending=false;form.querySelectorAll('button').forEach(el=>el.disabled=false);}
      }
    });
  }
  form.oninput=()=>{dirty=true;serial++;clearTimeout(timer);timer=setTimeout(()=>save('draft'),1250);};
  form.onsubmit=e=>{
    e.preventDefault();
    if(sending||conflict)return;
    sending=true;save('send');form.querySelectorAll('button').forEach(el=>el.disabled=true);
  };
  window.addEventListener('online',()=>{if(dirty&&!sending)save('draft');});
  window.addEventListener('beforeunload',e=>{if(dirty){e.preventDefault();e.returnValue=true;}});
}
const pulse=JSON.parse(document.querySelector('#pulse').textContent);
setInterval(async()=>{
  if(document.hidden || sending)return;
  try{
    const res=await fetch('/pulso/');
    if(res.ok && JSON.stringify(await res.json())!==JSON.stringify(pulse)){
      if(form)document.querySelector('#update').hidden=false;
      else location.reload();
    }
  }catch{}
},20000);

const menuLab=document.querySelector('#menuLab');
menuLab.onclick=()=>menuLab.setAttribute('aria-expanded',String(menuLab.getAttribute('aria-expanded')!=='true'));


const fold=document.querySelector('#fold');
function compact(on){
 document.querySelector('.labShell').classList.toggle('folded',on);
 fold.textContent=on?'⇥':'⇤';
 fold.setAttribute('aria-expanded',String(!on));
 fold.setAttribute('aria-label',on?'Expandir barra lateral':'Compactar barra lateral');
}
try{compact(localStorage.getItem('compactAADS')==='yes');}catch{}
fold.onclick=()=>{
 const on=fold.getAttribute('aria-expanded')==='true';
 compact(on);
 try{localStorage.setItem('compactAADS',on?'yes':'no');}catch{}
};
