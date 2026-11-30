import {api,init,$,status,node} from "./common.js";
const labels={dividendo:"Dividendo por cota",resultado:"Resultado de caixa por cota",renda:"Renda recorrente líquida por cota",reserva:"Reserva por cota",liquidez:"Liquidez total"};
const money=n=>n.toLocaleString("pt-BR",{style:"currency",currency:"BRL",maximumFractionDigits:4});
const pct=n=>(100*n).toLocaleString("pt-BR",{maximumFractionDigits:2})+"%";
function card(title){const c=node("section");c.className="card";c.append(node("h2",title));$("content").append(c);return c}
async function load(){if(!await init()){status("Entre para abrir esta análise.");return}
 const id=new URLSearchParams(location.search).get("id");const r=await api("/api/reports/"+encodeURIComponent(id));
 $("ticker").textContent=r.ticker||"Relatório";
 function source(x){const a=node("a","Conferir página "+x.pagina);a.href="/api/pdf/"+encodeURIComponent(id)+"#page="+x.pagina;a.target="_blank";a.rel="noopener";return a}
 const metrics=Object.fromEntries(r.indicadores.map(x=>[x.campo,x.valor]));
 if(r.indicadores.length){const c=card("Resultados documentados");for(const x of r.indicadores){
 const d=node("details");d.append(node("summary",labels[x.campo]+" · "+money(x.valor)),node("blockquote",x.trecho),source(x));c.append(d)}}
 const series=r.indicadores.filter(x=>["dividendo","resultado","renda"].includes(x.campo));
 if(series.length>=2 && series.every(x=>x.valor>=0)){const c=card("Resultado e dividendo por cota");const max=Math.max(...series.map(x=>x.valor));
 for(const x of series){const line=node("div");line.className="row";const bar=node("div");bar.className="bar";bar.style.width=(max?100*x.valor/max:0)+"%";line.append(node("span",labels[x.campo]),bar,node("b",money(x.valor)));c.append(line)}}
 if(r.eventos.length){const c=card("Movimentações e carteira");for(const x of r.eventos){const d=node("details");d.append(node("summary",x.titulo),node("blockquote",x.trecho),source(x));c.append(d)}}
 if(r.ticker && metrics.dividendo>0){let q;try{q=await api("/api/quote/"+r.ticker)}catch{return}if(!(q.price>0))return;
 const c=card("Simulação sobre o preço da cota");c.append(node("p",money(q.price)+" · Cotação de "+new Date(q.time).toLocaleString("pt-BR")));
 if(metrics.renda!==undefined)c.append(node("p","Renda líquida registrada: "+pct(metrics.renda/q.price)+" sobre a cotação."));
 const t=node("table"),head=t.createTHead().insertRow();for(const s of ["Cenário","Dividendo","Mensal","12 meses*"])head.append(node("th",s));
 for(const [name,factor] of [["−30%",.7],["−20%",.8],["Neutro",1],["+20%",1.2],["+30%",1.3]]){
 const n=metrics.dividendo*factor;const row=t.insertRow();for(const v of [name,money(n),pct(n/q.price),pct(12*n/q.price)])row.append(node("td",v))}
 c.append(t,node("small","*Se o valor se repetir por 12 meses, sem reinvestimento. Base: dividendo do relatório consultado."))}}
load().catch(e=>status(e.message));