import {enviarRelatorio} from "./ia.js";
import {api,init,$,status,credits} from "./common.js";
const form=$("upload");
async function start(){const user=await init();$("credit").textContent=user?await credits():"Uma análise grátis ao entrar com Google."}
start().catch(e=>status(e.message));
form.onsubmit=async e=>{
 e.preventDefault();const button=form.querySelector("button"),progress=document.querySelector("progress");
 button.disabled=true;progress.hidden=false;$("plans").hidden=true;status("Enviando o PDF e conferindo os dados do relatório…");
 try{const data=await enviarRelatorio(new FormData(form));location.href="/relatorio.html?id="+encodeURIComponent(data.id)}
 catch(err){status(err.message);if(err.code===402){$("plans").hidden=false;location.assign("/planos.html")}}
 finally{button.disabled=false;progress.hidden=true}
};