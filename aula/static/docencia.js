const filters=document.querySelector('#filters'), stamp=document.querySelector('#stamp');
let sequence=0;
async function refresh(){
  const id=++sequence;
  try{
    const res=await fetch('?fragment=1&'+new URLSearchParams(new FormData(filters)));
    if(!res.ok||res.redirected)throw Error();
    const html=await res.text();
    if(id!==sequence)return;
    document.querySelector('#rows').innerHTML=html;
    stamp.textContent='Actualizado · '+new Date().toLocaleTimeString();
  }catch{stamp.textContent='Sin actualización. Revisá la conexión y la sesión.';}
}
filters.onsubmit=e=>{e.preventDefault();refresh();};
filters.onchange=refresh;
setInterval(()=>{if(!document.hidden)refresh();},15000);
