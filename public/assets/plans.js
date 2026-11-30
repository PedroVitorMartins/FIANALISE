import {api,init,$,status,credits} from "./common.js";
init().then(async user=>{if(user)$("credit").textContent=await credits()}).catch(e=>status(e.message));
for(const b of document.querySelectorAll("[data-plan]"))b.onclick=async()=>{
 b.disabled=true;try{const d=await api("/api/checkout/"+b.dataset.plan,{method:"POST"});location.assign(d.url)}
 catch(e){status(e.message)}finally{b.disabled=false}};