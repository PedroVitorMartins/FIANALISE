import {api} from "./common.js";
export async function enviarRelatorio(formulario){
 const arquivo = formulario.get("pdf");
 if (!(arquivo instanceof File) || !arquivo.size) throw new Error("Selecione um PDF.");
 if (arquivo.size>11*1024*1024) throw new Error("Selecione um PDF de até 11 MB.");
 return api("/api/analyze",{method:"POST",body:formulario});
}
