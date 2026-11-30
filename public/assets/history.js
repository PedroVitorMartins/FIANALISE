import {api,init,$,status,node} from "./common.js";
async function load(){if(!await init()){status("Entre para ver seus relatórios.");return}
 const items=await api("/api/reports");if(!items.length)status("Seu primeiro relatório aparecerá aqui.");
 for(const i of items){const a=node("a",i.ticker+" · "+new Date(i.created*1000).toLocaleDateString("pt-BR"));a.className="item";a.href="/relatorio.html?id="+encodeURIComponent(i.id);$("list").append(a)}}
load().catch(e=>status(e.message));