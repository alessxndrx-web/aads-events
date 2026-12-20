document.querySelectorAll('[data-note]').forEach(button=>{
  button.onclick=()=>{
    document.querySelectorAll('[data-note]').forEach(el=>el.setAttribute('aria-pressed',String(el===button)));
    document.querySelector('.note').textContent=button.dataset.note;
  };
});
const logs=document.querySelector('#logs'), pick=document.querySelector('#filter');
if(logs){
  const search=document.querySelector('#buscar');
  search.oninput=pick.onchange=()=>Array.from(logs.children).forEach(row=>row.hidden=(!!pick.value && row.dataset.status!==pick.value)||!row.textContent.toLowerCase().includes(search.value.toLowerCase()));
  document.querySelector('#reverse').onclick=()=>logs.replaceChildren(...Array.from(logs.children).reverse());
}


(()=>{
 const box=document.querySelector('.console');
 if(!box)return;
 const trace=document.querySelector('[name=trace]'), shell=box.querySelector('form'), input=shell.querySelector('input'), screen=box.querySelector('pre');
 const catalog={
   I:{solicitud:'E-01 · GET /api/v1/cohortes/exportar\nSesión válida · estudiante',respuesta:'HTTP/1.1 403 Forbidden\nSin expedientes en el cuerpo',ruta:'Navegador → Aplicación → API · sin lectura de datos'},
   II:{'caso 2':'E-02 · 14:31 · EST-104 · entrega 1042 · HTTP 200 · titular sin dato','caso 3':'E-03 · 14:36 · EST-104 · entrega 1089 · HTTP 200 · titular EST-219','caso 4':'E-04 · 14:41 · catálogo · HTTP 200 · títulos y fechas públicas',politica:'Entregas privadas del titular · catálogo abierto'},
   III:{'probar propio':'C-01 · Titular coincide · lectura permitida','probar ajeno':'C-01 · Titular distinto · antes: lectura · después: denegada','probar texto':'C-02 · Parámetro vinculado · texto conservado como dato'},
   V:{eventos:'E-05 · 5 eventos de sesión',rechazos:'E-05 · 15:42, 15:43, 15:44 · 403',lecturas:'E-05 · 15:45 · 200 · Entrega 1089',relacionar:'E-03 · 1089 pertenece a EST-219 · E-05 no identifica al titular'},
   IV:{resumir:'IA simulada › «Los rechazos prueban un compromiso. Hay un CVE crítico.»',contrastar:'E-05 · 3 rechazos, 1 redirección y 1 lectura. Sin versión de producto.',permisos:'Ticket externo → asistente con escritura → expediente',revisar:'Cambio retenido · esperando aprobación humana'}
 };
 const unit=box.dataset.unit, commands=catalog[unit], keys=Object.keys(commands);
 const history=trace.value.split('|').filter(k=>keys.includes(k)).slice(-20);
 let cursor=history.length;
 function log(k,v){
   screen.textContent=(screen.textContent+'\n› '+k+'\n'+v).slice(-2400);
   screen.scrollTop=screen.scrollHeight;
 }
 function show(k){
   if(unit==='II')document.querySelectorAll('.visor details').forEach((d,i)=>d.open=k==='caso '+(i+2));
   if(unit==='V'){
     pick.value=({rechazos:'403',lecturas:'200'})[k]||'';
     document.querySelector('#buscar').value='';pick.onchange();
   }
   log(k,commands[k]);
 }
 function run(k){
   if(k==='limpiar'){screen.textContent='';return;}
   if(k==='ayuda'){log(k,[...keys,'limpiar','ayuda','↑ ↓ historial'].join(' · '));return;}
   if(!keys.includes(k)){log('?', 'Comando no reconocido. Escribí ayuda.');return;}
   show(k);history.push(k);cursor=history.length;
   trace.value=history.slice(-20).join('|');
   trace.dispatchEvent(new Event('input',{bubbles:true}));
 }
 for(const key of [...keys,'ayuda','limpiar']){
   const b=document.createElement('button');b.type='button';b.textContent=key;
   b.onclick=()=>run(key);box.querySelector('#quick').append(b);
 }
 shell.onsubmit=e=>{e.preventDefault();run(input.value.trim().toLowerCase());input.value='';};
 input.onkeydown=e=>{
   if(!['ArrowUp','ArrowDown'].includes(e.key))return;
   e.preventDefault();cursor=Math.max(0,Math.min(history.length,cursor+(e.key==='ArrowUp'?-1:1)));
   input.value=history[cursor]||'';
 };
 if(history.length)history.forEach(show);else run('ayuda');
 document.querySelectorAll('#classify,.visor label select:not(#classify)').forEach(el=>{
   el.onchange=()=>{
     const field=document.querySelector('#work textarea');
     if(el.selectedIndex && field){
       const label=el.getAttribute('aria-label')||history.at(-1)||'Evidencia';
       field.value=(field.value+'\n'+label+' · '+el.value+' — ').trimStart().slice(0,500);
       field.dispatchEvent(new Event('input',{bubbles:true}));
     }
   };
 });
})();
