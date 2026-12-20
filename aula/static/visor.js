(()=>{
 const shell=document.querySelector('#command');
 if(!shell)return;
 const disk=JSON.parse(document.querySelector('#disk').textContent);
 const [target]=Object.keys(disk);
 const screen=document.querySelector('#screen'), input=shell.querySelector('input');
 const trace=document.querySelector('[name=trace]'), decision=document.querySelector('#decision');
 const history=[];
 let cursor=0, evidenceLine='';
 function execute(line,replay=false){
   const [op,...args]=line.split(/\s+/);
   const file=args.at(-1), content=Object.hasOwn(disk,file)?disk[file]:null;
   let output=null,read=false;
   if(!args.length){
     if(op==='ls')output=Object.keys(disk).join('  ');
     if(op==='pwd')output='/campus/'+target.split('.')[0];
     if(op==='history')output=history.join('\n');
     if(op==='clear'){screen.textContent='';return;}
   }
   if(content){
     const rows=content.split('\n');
     if(args.length===1 && ['cat','head','tail'].includes(op)){
       output=(op==='head'?rows.slice(0,2):op==='tail'?rows.slice(-2):rows).join('\n');read=true;
     }
     if(op==='grep' && args.length===2){
       output=rows.filter(x=>x.toLowerCase().includes(args[0].toLowerCase())).join('\n');
       read=!!output;
     }
     if(op==='wc' && args.length===2 && args[0]==='-l')output=rows.length+' '+file;
   }
   if(read && file===target){decision.hidden=false;evidenceLine=line;}
   screen.textContent=(screen.textContent+'$ '+line+'\n'+(output??'Entrada no reconocida')+'\n').slice(-6000);
   screen.scrollTop=screen.scrollHeight;
   if(output===null || op==='history')return;
   history.push(line);cursor=history.length;
   if(!replay){
     const prior=evidenceLine;
     const last=history.slice(-10);
     if(prior&&!last.includes(prior))last.unshift(prior);
     trace.value=last.join('|');
     trace.dispatchEvent(new Event('input',{bubbles:true}));
   }
 }
 trace.value.split('|').filter(Boolean).forEach(x=>execute(x,true));
 shell.onsubmit=e=>{e.preventDefault();const line=input.value.trim();input.value='';if(line)execute(line);};
 input.onkeydown=e=>{
   if(!['ArrowUp','ArrowDown'].includes(e.key))return;
   e.preventDefault();cursor=Math.max(0,Math.min(history.length,cursor+(e.key==='ArrowUp'?-1:1)));
   input.value=history[cursor]||'';
 };
})();


(()=>{
 const bench=document.querySelector('#bench');
 if(!bench)return;
 const root=document.querySelector('#instrument'), result=document.querySelector('#observation');
 const saved=document.querySelector('[name=notes]'), widgets=[];
 let state=[];
 try{state=JSON.parse(saved.value||'[]');if(!Array.isArray(state))state=[];}catch{}
 function title(t){bench.querySelector('h3').textContent=t;}
 function node(tag,label){const el=document.createElement(tag);el.textContent=label;return el;}
 function field(label,options){
   const row=node('label',label), el=node('select','');
   options.forEach(x=>el.append(node('option',x)));
   if(options.includes(state[widgets.length]))el.value=state[widgets.length];
   widgets.push(el);row.append(el);root.append(row);return el;
 }
 function lines(text){root.append(node('code',text));}
 const disk=JSON.parse(document.querySelector('#disk').textContent);
 let read;
 switch(+bench.dataset.step){
 case 2:{
   title('Mapa de confianza');
   const nodes=['Navegador','Aplicación','API','Base de datos'];
   const path=nodes.map((_,i)=>field('Punto '+(i+1),['Sin ubicar',...nodes]));
   read=()=>{const seq=path.map(x=>x.value);return seq.includes('Sin ubicar')?'Ruta incompleta':new Set(seq).size<4?'Hay componentes repetidos':seq.join(' → ');};break;}
 case 3:{
   title('Inspector HTTP · E-01');
   const session=field('Sesión',['Válida','Ausente']),role=field('Perfil',['Estudiante','Coordinación']);
   read=()=>session.selectedIndex?'HTTP 401 · Sin sesión':role.selectedIndex?'HTTP 200 · Exportación autorizada':'HTTP 403 · Exportación denegada';break;}
 case 4:{
   title('Cuaderno de hipótesis · E-02');
   const owner=field('Supuesto sobre 1042',['Sin comprobar','Propia','De otra persona']);
   read=()=>['200 observado · titular pendiente','Si fuera propia, el 200 coincidiría con la política','Si fuera ajena, el 200 contradiría la política'][owner.selectedIndex];break;}
 case 5:{
   title('Matriz de acceso · E-03');
   const who=field('Identidad',['EST-104','EST-219']), shared=field('Regla simulada',['Solo titular','Consulta compartida']);
   lines('1089  /  titular EST-219');
   read=()=>who.value+' · '+shared.value+' · esperado '+(shared.selectedIndex||who.selectedIndex?'200':'403')+' · observado '+(who.selectedIndex?'sin registro':'200');break;}
 case 6:{
   title('Vista del catálogo · E-04');
   const cols=['Título','Fecha','Correo interno'].map((label,i)=>field(label,i===2?['Oculto','Visible']:['Visible','Oculto']));
   read=()=>['Redes','20 dic','demo@example.invalid'].filter((_,i)=>cols[i].value==='Visible').join(' · ')||'Sin campos visibles';break;}
 case 7:{
   title('Revisión de cambios · C-01');
   lines(disk['revision.txt']);
   const check=field('Comparar titular',['Sin comprobación','Antes de leer','Después de leer']);
   read=()=>['Prueba ajena · se entregó la ficha','Prueba ajena · lectura bloqueada','Prueba ajena · lectura previa a la decisión'][check.selectedIndex];break;}
 case 8:{
   title('Banco de pruebas · C-02');
   const mode=field('Estrategia',['A · unir texto','B · parámetro separado']),sample=field('Dato de ensayo',['Ana','O’Connor','Café Central']);
   read=()=>mode.selectedIndex?'Plantilla estable · 1 valor independiente · '+sample.value:'Texto de consulta variable · '+sample.value.length+' caracteres incorporados';break;}
 case 9:{
   title('Cronología · E-05');
   const status=field('Respuesta',['Todas','403','302','200']),order=field('Orden',['Ascendente','Descendente']);
   const table=node('code','');root.append(table);
   read=()=>{const rows=disk['sesion.log'].split('\n').filter(x=>!status.selectedIndex||x.includes(status.value));table.textContent=(order.selectedIndex?rows.reverse():rows).join('\n');return status.value+' · '+rows.length+' eventos';};break;}
 case 10:{
   title('Ficha de comunicación');
   const rows=['Tipo de debilidad','Identificador público','Gravedad'].map(k=>field(k,['Pendiente','CWE','CVE','CVSS']));
   read=()=>rows.map(x=>x.parentElement.firstChild.textContent+' = '+x.value).join(' · ');break;}
 case 11:{
   title('Contraste de afirmaciones · IA simulada');
   const claim=field('Afirmación',disk['ia.txt'].split('\n')),verdict=field('Dictamen',['Sin revisar','Respaldada','Sin sustento','Requiere verificación']);
   lines(disk['sesion.log']);
   read=()=>claim.value+' · '+verdict.value;break;}
 case 12:{
   title('Panel de permisos · Agente ficticio');
   const write=field('Escritura',['Permitida','Denegada']),review=field('Revisión humana',['Ausente','Obligatoria']);
   read=()=>write.selectedIndex?'Ticket → solo lectura':review.selectedIndex?'Ticket → propuesta retenida para aprobación':'Ticket → modificación automática simulada';break;}
 }
 function update(){result.textContent=read();}
 root.onchange=()=>{update();saved.value=JSON.stringify(widgets.map(x=>x.value));saved.dispatchEvent(new Event('input',{bubbles:true}));};
 update();
 document.querySelector('#attach').onclick=()=>{
   const field=document.querySelector('#work textarea');
   if(document.querySelector('#decision').hidden){result.textContent='Primero consultá la evidencia en la terminal.';return;}
   update();
   const note=field.value+(field.value?'\n':'')+result.textContent;
   if(note.length>500){result.textContent='No queda espacio para la observación completa.';return;}
   field.value=note;field.dispatchEvent(new Event('input',{bubbles:true}));field.focus();
 };
})();
