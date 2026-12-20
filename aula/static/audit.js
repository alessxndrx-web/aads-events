/* Local mock HTTP router. No fetch, network, eval, shell or user-controlled HTML. */
(()=>{
 const root=document.querySelector('#auditLab');if(!root)return;
 const $=id=>document.getElementById(id), host='http://portal.aads.test';
 const screen=$('auditScreen'), input=$('auditCommand').querySelector('input'), draft=document.querySelector('[name=audit]');
 const credentials='usuario=alumno&clave=demo', cookie='sesion=demo-alumno';
 let fixed=false, signed=false, history=[], cursor=0;
 function response(method,path,auth,body=''){
  const headers={'Content-Type':'application/json'};
  if(fixed){headers['X-Content-Type-Options']='nosniff';headers['X-Frame-Options']='DENY';headers['Content-Security-Policy']="default-src 'self'";}
  const out=(status,data,extra={})=>({status,data,headers:{...headers,...extra}});
  if(method==='POST'&&path==='/login')return body===credentials?out(200,{usuario:'alumno',titular:'EST-305'},{'Set-Cookie':cookie+'; HttpOnly; SameSite=Lax'}):out(401,{error:'Credenciales inválidas'});
  if(method!=='GET'&&method!=='HEAD')return out(405,{error:'Método no admitido'});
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
 function formatted(r,head=false){const names={200:'OK',401:'Unauthorized',403:'Forbidden',404:'Not Found',405:'Method Not Allowed',500:'Internal Server Error'};return 'HTTP/1.1 '+r.status+' '+names[r.status]+'\n'+Object.entries(r.headers).map(([k,v])=>k+': '+v).join('\n')+(head?'':'\n\n'+JSON.stringify(r.data,null,2));}
 function log(command,result){screen.textContent=(screen.textContent+'PS> '+command+'\n'+result+'\n\n').slice(-10000);screen.scrollTop=screen.scrollHeight;}
 function save(line){history.push(line);history=history.slice(-24);cursor=history.length;draft.value=JSON.stringify(history);draft.dispatchEvent(new Event('input',{bubbles:true}));}
 function element(tag,text){const e=document.createElement(tag);e.textContent=text;return e;}
 function browser(path){
  if(!/^\/[a-z0-9/-]*$/.test(path)){return;}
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
    btn.onclick=()=>{signed=user.value==='alumno'&&pw.value==='demo';if(signed){browser('/mi-cuenta');save('@login');}else message.textContent='Credenciales inválidas';};
    return;
  }
  body.append(element('h2',path==='/mi-cuenta'?'Mi cuenta':'Respuesta del portal'),element('small','HTTP '+r.status));
  if(path==='/mi-cuenta'&&signed){
    const a=element('button','Consultar mi constancia 501');a.type='button';a.onclick=()=>browser('/api/constancias/501');body.append(a);
  }
  body.append(element('pre',JSON.stringify(r.data,null,2)));
 }
 function mode(value){fixed=value;$('auditVersion').textContent=fixed?'Versión corregida':'Versión de ensayo';$('auditFix').textContent=fixed?'Volver a versión de ensayo':'Activar versión corregida';browser($('auditAddress').value);}
 function execute(line,replay=false){
  if(line==='cls'||line==='clear'){screen.textContent='';return;}
  if(line==='help'){log(line,'curl.exe -i URL | curl.exe -I URL | curl.exe -i -X POST URL -d "datos" | curl.exe -i -b "cookie" URL | cls');return;}
  if(line==='@login'){signed=true;browser('/mi-cuenta');return;}
  if(line==='@logout'){signed=false;browser('/');return;}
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
    if(x==='-d'&&parts.length){body=parts.shift().replace(/^"|"$/g,'');if(body!==credentials){log(line,'Usá únicamente los datos de la cuenta ficticia.');return;}continue;}
    if(x.startsWith(host+'/')&&!target){target=x.slice(host.length);continue;}
    log(line,'Destino u opción fuera del alcance del simulador.');return;
  }
  if(!/^\/[a-z0-9/-]*$/.test(target)){log(line,'Solo se admite el dominio ficticio exacto portal.aads.test.');return;}
  const result=response(method,target,auth,body);log(line,formatted(result,method==='HEAD'));
  if(!replay)save(line);
 }
 $('auditGo').onclick=()=>browser($('auditAddress').value.trim());
 root.querySelectorAll('[data-route]').forEach(b=>b.onclick=()=>browser(b.dataset.route));
 $('auditLogout').onclick=()=>{signed=false;browser('/');save('@logout');};
 $('auditFix').onclick=()=>execute(fixed?'version ensayo':'version corregida');
 $('auditReset').onclick=()=>{signed=false;history=[];cursor=0;screen.textContent='';mode(false);browser('/');draft.value='[]';draft.dispatchEvent(new Event('input',{bubbles:true}));};
 $('auditCommand').onsubmit=e=>{e.preventDefault();const line=input.value.trim();input.value='';if(line&&!line.startsWith('@'))execute(line);};
 input.onkeydown=e=>{if(!['ArrowUp','ArrowDown'].includes(e.key))return;e.preventDefault();cursor=Math.max(0,Math.min(history.length,cursor+(e.key==='ArrowUp'?-1:1)));input.value=history[cursor]||'';};
 browser('/');
 try{const saved=JSON.parse(draft.value||'[]');if(Array.isArray(saved)){history=saved.filter(s=>typeof s==='string'&&s.length<=240).slice(-24);history.forEach(s=>execute(s,true));cursor=history.length;}}catch{}
})();
