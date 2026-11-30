export const $=id=>document.getElementById(id);
export function node(tag,text){const e=document.createElement(tag);if(text!=null)e.textContent=text;return e}
export const status=text=>{$("status").textContent=text};
export async function api(path,options){
 const response=await fetch(path,options);
 const data=await response.json().catch(()=>({error:"A operação não pôde ser concluída."}));
 if(!response.ok){const err=new Error(data.error||"Falha no servidor.");err.code=response.status;throw err}
 return data
}
export async function init(){
 const c=await api("/api/config");const area=$("login");
 if(c.user){const b=node("button","Sair");b.title=c.user;b.onclick=async()=>{await api("/api/logout",{method:"POST"});location.reload()};area.append(b)}
 else if(c.client && window.google?.accounts){
 google.accounts.id.initialize({client_id:c.client,callback:async token=>{try{
 await api("/api/login",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({credential:token.credential})});location.reload()
 }catch(e){status(e.message)}}});google.accounts.id.renderButton(area,{theme:"outline",size:"medium",locale:"pt_BR"})
 }else{const b=node("button","Entrar com Google");b.onclick=()=>status("O login requer o cliente Google configurado e acesso ao serviço Google.");area.append(b)}
 return c.user
}
export async function credits(){
 const a=await api("/api/account");
 return a.plan==="gratis"?(a.remaining?"Você ganhou uma análise grátis.":"Sua análise grátis já foi utilizada."):
 a.plan==="ilimitado"?"Plano Ilimitado ativo.":"Plano Investidor · "+a.remaining+" análises disponíveis."
}