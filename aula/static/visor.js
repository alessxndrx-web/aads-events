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
