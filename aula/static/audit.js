/* Local mock HTTP router. No fetch, network, eval, shell or user-controlled HTML. */
(()=>{
 const root=document.querySelector('#auditLab');if(!root)return;
 const $=id=>document.getElementById(id), host='http://portal.aads.test';
 const screen=$('auditScreen'), input=$('auditCommand').querySelector('input'), draft=document.querySelector('[name=audit]');
 const credentials='usuario=alumno&clave=demo', cookie='sesion=demo-alumno';
 const wrong='usuario=alumno&clave=incorrecta', bypass=wrong+'&modo=demo';
 const demoSecret='AADS{CONFIG_FICTICIA_20}';
 const evidence=new Set(), mission=['Mapear rutas','Comprobar autenticación','Inspeccionar configuración','Confirmar acceso no autorizado','Examinar errores y cabeceras','Repetir pruebas de corrección'];
 const checks=new Set();
 let fixed=false, signed=false, issued=false, history=[], cursor=0;
 function tracker(){
  const panel=$('auditChecklist');if(!panel)return;
  panel.replaceChildren();
  mission.forEach((label,i)=>{const li=element('li',(evidence.has(i)?'✓  ':'○  ')+label);li.className=evidence.has(i)?'verified':'';panel.append(li);});
  $('auditCount').textContent=evidence.size+'/'+mission.length+' comprobaciones';
 }
 function note(method,path,auth,body,r){
  if(!fixed){
   if(path==='/robots.txt'&&r.status===200)evidence.add(0);
   if(path==='/login'&&method==='POST'){
    if(body===wrong&&r.status===401)checks.add('wrong');
    if(body===bypass&&r.status===200)checks.add('bypassed');
    if(checks.has('wrong')&&checks.has('bypassed'))evidence.add(1);
   }
   if(path==='/legacy/diagnostico'&&r.status===200)evidence.add(2);
   if(auth&&path==='/api/constancias/501'&&r.status===200)checks.add('own');
   if(auth&&path==='/api/constancias/502'&&r.status===200)checks.add('other');
   if(checks.has('own')&&checks.has('other'))evidence.add(3);
   if(path==='/api/constancias/999'&&r.status===500)checks.add('error');
   if(path==='/'&&method==='HEAD')checks.add('headers');
   if(checks.has('error')&&checks.has('headers'))evidence.add(4);
  }else{
   if(path==='/login'&&method==='POST'&&body===bypass&&r.status===401)checks.add('fixlogin');
   if(path==='/legacy/diagnostico'&&r.status===404)checks.add('fixsecret');
   if(path==='/api/constancias/501'&&r.status===200)checks.add('fixown');
   if(path==='/api/constancias/502'&&r.status===403)checks.add('fixother');
   if(path==='/api/constancias/999'&&r.status===404)checks.add('fixerror');
   if(path==='/'&&method==='HEAD'&&r.headers['X-Content-Type-Options'])checks.add('fixheaders');
   if(['fixlogin','fixsecret','fixown','fixother','fixerror','fixheaders'].every(k=>checks.has(k)))evidence.add(5);
  }
  tracker();
 }
 function response(method,path,auth,body=''){
  const headers={'Content-Type':'application/json'};
  if(fixed){headers['X-Content-Type-Options']='nosniff';headers['X-Frame-Options']='DENY';headers['Content-Security-Policy']="default-src 'self'";}
  const out=(status,data,extra={})=>({status,data,headers:{...headers,...extra}});
  if(method==='POST'&&path==='/login')return (body===credentials||(!fixed&&body===bypass))?out(200,{usuario:'alumno',titular:'EST-305'},{'Set-Cookie':cookie+'; HttpOnly; SameSite=Lax'}):out(401,{error:'Credenciales inválidas'});
  if(method!=='GET'&&method!=='HEAD')return out(405,{error:'Método no admitido'});
  if(path==='/robots.txt')return out(200,{texto:fixed?'User-agent: *':'User-agent: *\nDisallow: /legacy/diagnostico'},{'Content-Type':'text/plain; charset=utf-8'});
  if(path==='/legacy/diagnostico')return fixed?out(404,{error:'Ruta no encontrada'}):out(200,{entorno:'FICTICIO / SANDBOX',configuracion:{modo_prueba:'demo',ruta:'/login',parametro:'modo',secreto_de_prueba:demoSecret},nota:'Configuración de demostración publicada por error'});
  if(path==='/')return out(200,{portal:'AADS Constancias Demo',rutas:['/login','/mi-cuenta','/api/constancias/501','/admin']},{'Content-Type':'text/html; charset=utf-8'});
  if(path==='/login')return out(200,{formulario:'usuario, clave'},{'Content-Type':'text/html; charset=utf-8'});
  if(path==='/mi-cuenta')return auth?out(200,{usuario:'alumno',titular:'EST-305',constancia:501}):out(401,{error:'Sesión requerida'});
  if(path==='/admin')return auth?out(403,{error:'Rol no autorizado'}):out(401,{error:'Sesión requerida'});
  if(path.startsWith('/api/constancias/')){
    if(!auth)return out(401,{error:'Sesión requerida'});
    if(path==='/api/constancias/501')return out(200,{id:501,titular:'EST-305',nombre:'Alumno Demo',curso:'Masterclass'});
    if(path==='/api/constancias/502')return fixed?out(403,{error:'Acceso denegado'}):out(200,{id:502,titular:'EST-418',nombre:'Otra Persona Ficticia',curso:'Masterclass'});
    return fixed?out(404,{error:'Constancia no encontrada'}):out(500,{error:'Constancia no encontrada',detalle:'DemoCertificateRepository.lookup: registro ausente'});
  }
  return out(404,{error:'Ruta no encontrada'});
 }
 function formatted(r,head=false){const names={200:'OK',401:'Unauthorized',403:'Forbidden',404:'Not Found',405:'Method Not Allowed',500:'Internal Server Error'};return 'HTTP/1.1 '+r.status+' '+names[r.status]+'\n'+Object.entries(r.headers).map(([k,v])=>k+': '+v).join('\n')+(head?'':'\n\n'+(r.headers['Content-Type'].startsWith('text/plain')?r.data.texto:JSON.stringify(r.data,null,2)));}
 function log(command,result){screen.textContent=(screen.textContent+'PS> '+command+'\n'+result+'\n\n').slice(-10000);screen.scrollTop=screen.scrollHeight;}
 function save(line){history.push(line);history=history.slice(-40);cursor=history.length;draft.value=JSON.stringify(history);draft.dispatchEvent(new Event('input',{bubbles:true}));}
 function element(tag,text){const e=document.createElement(tag);e.textContent=text;return e;}
 function browser(path){
  if(!/^\/[a-z0-9/.-]*$/.test(path)){return;}
  $('auditAddress').value=path;
  const body=$('auditBody');body.replaceChildren();
  const r=response('GET',path,signed);
  if(path==='/'){
    body.append(element('small','PORTAL ACADÉMICO FICTICIO'),element('h2','Tus constancias, en un solo lugar'),element('p','Consultá los documentos de tu cuenta de ensayo.'));
    return;
  }
  if(path==='/login'){
    body.append(element('h2','Iniciar sesión'),element('p','Cuenta de práctica: alumno / demo'));
    const user=element('input',''),pw=element('input',''),btn=element('button','Entrar');
    user.placeholder='Usuario';user.setAttribute('aria-label','Usuario de ensayo');pw.type='password';pw.placeholder='Clave de ensayo';pw.setAttribute('aria-label','Clave de ensayo');btn.type='button';
    const message=element('p','');body.append(user,pw,btn,message);
    btn.onclick=()=>{signed=user.value==='alumno'&&pw.value==='demo';if(signed){issued=true;browser('/mi-cuenta');save('@login');}else message.textContent='Credenciales inválidas';};
    return;
  }
  body.append(element('h2',path==='/mi-cuenta'?'Mi cuenta':'Respuesta del portal'),element('small','HTTP '+r.status));
  if(path==='/mi-cuenta'&&signed){
    const a=element('button','Consultar mi constancia 501');a.type='button';a.onclick=()=>browser('/api/constancias/501');body.append(a);
  }
  body.append(element('pre',JSON.stringify(r.data,null,2)));
 }
 function mode(value){fixed=value;signed=false;issued=false;$('auditVersion').textContent=fixed?'Versión corregida':'Versión de ensayo';$('auditFix').textContent=fixed?'Volver a versión de ensayo':'Activar versión corregida';browser('/');}
 function execute(line,replay=false){
  if(line==='cls'||line==='clear'){screen.textContent='';return;}
  if(line==='help'){log(line,'curl.exe -i URL | curl.exe -I URL | curl.exe -i -X POST URL -d "datos" | curl.exe -i -b "cookie" URL | cls');return;}
  if(line==='@login'){signed=true;issued=true;browser('/mi-cuenta');return;}
  if(line==='@logout'){signed=false;issued=false;browser('/');return;}
  if(line==='version ensayo'||line==='version corregida'){mode(line.endsWith('corregida'));log(line,'Versión cambiada');if(!replay)save(line);return;}
  // A fixed grammar, never forwarded to an operating system or the network.
  const parts=line.match(/"[^"]*"|[^\s]+/g)||[];
  if(!['curl.exe','curl'].includes(parts.shift())){log(line,'Comando no reconocido en esta simulación.');return;}
  let method='GET',target='',auth=false,body='';
  while(parts.length){
    const x=parts.shift();
    if(x==='-i')continue;
    if(x==='-I'){method='HEAD';continue;}
    if(x==='-X'&&parts[0]==='POST'){parts.shift();method='POST';continue;}
    if(x==='-b'&&parts.length){const value=parts.shift().replace(/^"|"$/g,'');if(value!==cookie){log(line,'Cookie de ensayo no reconocida.');return;}auth=true;continue;}
    if(x==='-d'&&parts.length){body=parts.shift().replace(/^"|"$/g,'');if(![credentials,wrong,bypass].includes(body)){log(line,'Usá únicamente los datos de la cuenta ficticia y las variantes del escenario.');return;}continue;}
    if(x.startsWith(host+'/')&&!target){target=x.slice(host.length);continue;}
    log(line,'Destino u opción fuera del alcance del simulador.');return;
  }
  if(!/^\/[a-z0-9/.-]*$/.test(target)){log(line,'Solo se admite el dominio ficticio exacto portal.aads.test.');return;}
  auth=auth&&issued;const result=response(method,target,auth,body);if(method==='POST'&&target==='/login'&&result.status===200)issued=true;log(line,formatted(result,method==='HEAD'));note(method,target,auth,body,result);
  if(!replay)save(line);
 }
 $('auditGo').onclick=()=>browser($('auditAddress').value.trim());
 root.querySelectorAll('[data-route]').forEach(b=>b.onclick=()=>browser(b.dataset.route));
 $('auditLogout').onclick=()=>{signed=false;issued=false;browser('/');save('@logout');};
 $('auditFix').onclick=()=>execute(fixed?'version ensayo':'version corregida');
 $('auditReset').onclick=()=>{signed=false;history=[];cursor=0;evidence.clear();checks.clear();tracker();screen.textContent='';mode(false);browser('/');draft.value='[]';draft.dispatchEvent(new Event('input',{bubbles:true}));};
 $('auditCommand').onsubmit=e=>{e.preventDefault();const line=input.value.trim();input.value='';if(line&&!line.startsWith('@'))execute(line);};
 input.onkeydown=e=>{if(!['ArrowUp','ArrowDown'].includes(e.key))return;e.preventDefault();cursor=Math.max(0,Math.min(history.length,cursor+(e.key==='ArrowUp'?-1:1)));input.value=history[cursor]||'';};
 browser('/');tracker();
 try{const saved=JSON.parse(draft.value||'[]');if(Array.isArray(saved)){history=saved.filter(s=>typeof s==='string'&&s.length<=240).slice(-40);history.forEach(s=>execute(s,true));cursor=history.length;}}catch{}
})();
