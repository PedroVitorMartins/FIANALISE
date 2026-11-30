# FIANALISE
## Abrir no VS Code
Extraia o ZIP e abra a pasta FIANALISE inteira. No Windows com Python 3.11 ou 3.12 instalado, execute INICIAR-WINDOWS.bat. Abra http://localhost:5000. No macOS ou Linux: python3 -m venv .venv, source .venv/bin/activate, pip install -r requirements.txt, python app.py.
Use o servidor, inclusive durante o desenvolvimento. Abrir index.html com Live Server não inicia a API. Para inspecionar apenas a aparência offline, abra public/index.html pelo servidor acima, sem configurar credenciais.

## Pastas
- public/index.html, historico.html, relatorio.html e planos.html: telas.
- public/assets/style.css: tema grafite e verde-lima.
- public/assets/ia.js: envio do PDF à API do próprio servidor.
- app.py: autenticação, controle de acesso, PDFs privados e rotas.
- backend/analysis.py e presentation.py: processamento de evidências e ordenação opcional pela segunda IA.
- backend/billing.py: validação de assinaturas e cobranças.
- instance/: banco SQLite, sessões locais e PDFs privados; criada na primeira execução.
- .env e .env.example: configurações na raiz. Ambos vêm sem credenciais reais. O .gitignore exclui .env e instance/. O servidor publica exclusivamente public/.

## Google
No Google Cloud, configure o consentimento e um cliente OAuth do tipo Aplicativo da Web. Autorize a origem http://localhost:5000 e, para produção, a origem HTTPS do site. Cole o ID público em GOOGLE_CLIENT_ID. Esta integração usa Google Identity Services e valida no servidor o token assinado pelo Google. A conta é identificada pelo sub, não pelo texto do e-mail. Não precisa de um client secret no navegador.

## Leitura de relatórios
Configure GEMINI_API_KEY e em GEMINI_MODELS coloque identificadores atuais disponíveis em sua conta, na ordem desejada. Para documentos escaneados é preciso OCR externo nesta versão. O backend verifica se a citação literal existe na página informada; isso não garante que todo juízo financeiro da IA esteja correto. A interface omite campos ausentes. OPENAI_API_KEY é opcional; a segunda etapa pode ordenar os destaques, sem alterar os números. As barras são renderizadas no navegador.
Conta grátis: um PDF concluído. Reabrir o mesmo documento e falhas de processamento não gastam outra análise.

## Assinaturas Mercado Pago
1. Cadastre sua aplicação em Mercado Pago Developers > Suas integrações. Use as credenciais apropriadas ao ambiente. O token privado vai em MERCADO_PAGO_ACCESS_TOKEN.
2. Para checkout, publique o backend com HTTPS e defina APP_URL com a origem pública (sem caminho). Gere SESSION_SECRET com python -c "import secrets; print(secrets.token_hex(32))". Use disco persistente para instance/. Reinicie.
3. Entre com Google e abra Planos. A criação ocorre no servidor em POST /preapproval. O usuário é direcionado ao checkout do Mercado Pago. A referência da assinatura é vinculada ao usuário no banco.
4. A confirmação é feita por consulta servidor a servidor quando a pessoa consulta o saldo ou pede uma análise. Redirecionamento do navegador sozinho não libera acesso. Este pacote não usa webhook. O servidor confere a assinatura de origem, o pagamento aprovado, moeda, valor e estorno antes de conceder o ciclo. Confira cancelamentos na conta do Mercado Pago.
5. Valide em ambiente de teste com usuários de teste permitidos para sua integração. Teste pagamento pendente, aprovado, renovação, pagamento recusado e estorno. Verifique 30 análises para Investidor e ilimitadas para Ilimitado. Antes de receber clientes, confirme o fluxo inteiro com credenciais próprias. Integração não homologada nesta sessão.
Docs: https://www.mercadopago.com.br/developers/pt/docs/subscriptions/landing

## Cotação
Configure BRAPI_TOKEN com acesso contratado a FIIs. A interface consulta a API ao abrir o relatório e sempre indica o horário recebido. A periodicidade e o atraso dependem do provedor. Os cenários usam o dividendo do relatório aberto. Não constituem promessa. Sem preço verificável, o simulador é omitido.

## Escopo desta entrega
Inclui upload autenticado, histórico privado por conta, verificação de trechos e páginas, gráficos por relatório, simulador, checkout e controle de franquia. Pesquisa automática de relatórios históricos, nota ponderada validada, fluxo multiusuário em múltiplas instâncias, OCR e diagramação automática de 1 a 5 páginas ainda não estão implementados. Acompanhamento do processamento é indeterminado, sem percentuais fictícios. O projeto requer revisão e testes de integração antes de lançamento comercial.
