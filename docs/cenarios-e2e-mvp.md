# Matriz inicial de cenários E2E — Turma Bolão

Versão de trabalho: 0.1. Derivada de [jornadas-mvp.md](jornadas-mvp.md).

Esta é uma matriz candidata para revisão. Os testes e workflows ainda não foram implementados ou executados. A distribuição entre smoke, regressão e pós-deploy é proposta de QA, não gate já aprovado.

## Ambiente e dados propostos

- Playwright Test + TypeScript no repositório turma-bolao-e2e.
- Frontend, gateway, backend e MariaDB em ambiente isolado, com versões identificadas.
- Acesso do navegador à API pelo gateway, usando o contrato versionado.
- Dados sintéticos, organizadores independentes e participantes com e-mails de teste.
- Serviço de e-mail de teste para ativação e recuperação; nenhuma mensagem real para participantes.
- Cenários parametrizados para Mega-Sena, Lotofácil e Quina.
- Execuções desktop e emulação móvel; a matriz de navegadores será fechada com o CI.
- Comparações da imagem PNG com o registro persistido: identificador, modalidade, concurso, jogos, valor, situação inicial e instruções essenciais. A técnica de leitura/validação da imagem será definida na implementação.
- Relatórios HTML, screenshots e traces de falhas como artefatos privados da execução.
- Reset e limpeza restritos ao ambiente de teste. Pagamentos e comunicação por WhatsApp são simulados no teste; não haverá transação bancária nem envio real de mensagem.

## Cenários derivados das decisões de produto

Na coluna Suite, S = smoke candidato; R = regressão candidata. Os cenários são descrições funcionais; a organização dos arquivos e dos testes poderá reunir ou dividir casos.

| ID | Jornada | Cenário e resultado esperado | Suite |
| --- | --- | --- | --- |
| E2E-001 | J01 | Cadastro válido cria conta aguardando confirmação; ativação permite acesso à gestão | S |
| E2E-002 | J01 | Conta ainda não ativada não consegue criar bolão | R |
| E2E-003 | J02 | Organizador recupera senha por link enviado ao e-mail e entra com a nova senha | S |
| E2E-004 | J02 | Link de recuperação expirado ou já usado não permite redefinir a senha | R |
| E2E-005 | J02 | Sair encerra o acesso autenticado à gestão | R |
| E2E-006 | J03/J04 | Organizador configura modalidade, concurso manual, datas, preço, rateio, limite e Pix; abre e compartilha o bolão | S |
| E2E-007 | J03/J04 | Após abrir, preço, rateio, limite por envio, apelido, chave Pix e favorecido ficam fixos | R |
| E2E-008 | J03 | Descrição e instruções podem ser alteradas após a abertura; o histórico registra a edição | R |
| E2E-009 | J05 | Envio válido para cada modalidade cria comprovante pendente com a quantidade simples de dezenas correta | S |
| E2E-010 | J05 | Quantidade incorreta de dezenas, repetição dentro do jogo ou número fora da modalidade bloqueiam o envio | R |
| E2E-011 | J05 | Nome, WhatsApp com DDD e e-mail são obrigatórios; formato inválido impede concluir | R |
| E2E-012 | J05 | Pessoa sem conta envia a participação sem login e sem confirmação de e-mail | S |
| E2E-013 | J05 | Dois envios com o mesmo e-mail no mesmo bolão geram dois comprovantes agrupados para a mesma pessoa | R |
| E2E-014 | J05 | Mesmo e-mail com nome ou WhatsApp divergente é aceito e sinalizado; cada comprovante mantém os dados do envio | R |
| E2E-015 | J05 | Mesma combinação repetida no próprio envio é bloqueada, inclusive com dezenas em outra ordem | R |
| E2E-016 | J05 | Combinação já presente em comprovante pendente ou confirmado do mesmo e-mail e bolão é bloqueada em novo envio | R |
| E2E-017 | J05 | Combinação de comprovante cancelado pode ser enviada novamente enquanto o bolão está aberto | R |
| E2E-018 | J05 | E-mails diferentes podem enviar a mesma combinação no mesmo bolão | R |
| E2E-019 | J05 | Agrupamento e bloqueio de repetição de um bolão não impedem o envio da pessoa em outro bolão | R |
| E2E-020 | J05 | Um envio respeita o limite de jogos configurado pelo organizador; quantidade acima do limite é recusada | R |
| E2E-021 | J05 | Revisão e comprovante apresentam o total consistente com a quantidade de jogos e o preço do bolão | S |
| E2E-022 | J05 | Resposta perdida após gravação e nova tentativa recuperam o mesmo comprovante, sem duplicar participação | R |
| E2E-023 | J05 | Após concluir, resumo e PNG correspondem ao envio persistido e apresentam Aguardando confirmação de pagamento | S |
| E2E-024 | J05/J07 | Jogo enviado fica imutável; correção exige cancelamento e novo envio antes do encerramento | R |
| E2E-025 | J05 | Página pública não revela dados dos envios anteriores ao informar um e-mail já usado | R |
| E2E-026 | J06 | Organizador registra recebimento integral após conferência e o comprovante fica confirmado | S |
| E2E-027 | J06 | Recebimento parcial não é registrado como pagamento integral confirmado | R |
| E2E-028 | J06 | Conferência posterior ao prazo aceita pagamento realizado dentro do prazo configurado | R |
| E2E-029 | J07 | Cancelar comprovante pendente ou confirmado exige motivo e mantém histórico | S |
| E2E-030 | J07/J09 | Cancelar um comprovante não cancela os demais da pessoa; só os confirmados restantes compõem o rateio | R |
| E2E-031 | J08 | Prazo de envio vencido bloqueia novo registro mesmo com formulário aberto anteriormente | S |
| E2E-032 | J08 | Encerramento manual antecipado bloqueia novos envios e preserva a data de pagamento configurada | R |
| E2E-033 | J08 | Após encerramento, conferência e cancelamento dos registros existentes continuam disponíveis | R |
| E2E-034 | J08 | Finalizar conferência com pendências é bloqueado e apresenta os comprovantes a resolver | S |
| E2E-035 | J08 | Todos os comprovantes resolvidos permitem finalizar e congelar a composição | S |
| E2E-036 | J08/J09 | Resultado e apuração ficam indisponíveis antes da finalização da conferência | R |
| E2E-037 | J08/J09 | Reabrir conferência registra a ação, invalida a apuração anterior e mantém novos envios bloqueados | R |
| E2E-038 | J09 | Resultado manual válido apura acertos e jogos premiados conforme a modalidade e a composição finalizada | S |
| E2E-039 | J09 | Rateio igual considera cada e-mail elegível uma vez, mesmo com vários comprovantes confirmados | S |
| E2E-040 | J09 | Rateio proporcional soma apenas os jogos dos comprovantes confirmados de cada e-mail | S |
| E2E-041 | J09 | Distribuição por maiores sobras soma exatamente o total informado; a atribuição de centavos empatados aguarda P04 | R |
| E2E-042 | J09 | Correção do resultado preserva histórico e gera nova apuração | R |
| E2E-043 | J05/J06/J09 | Instruções de comunicação apontam para o WhatsApp do organizador; o teste não envia mensagem real | R |
| E2E-044 | J06 | Organizador aceita recebimento integral realizado fora do prazo, confirma o comprovante e registra a decisão; permanecem inalterados o prazo configurado e o bloqueio de novos envios | R |
| E2E-045 | J06/J07 | Organizador recusa pagamento realizado fora do prazo e cancela o comprovante com motivo e histórico; eventual devolução segue manual | R |

## Verificações técnicas propostas

Estes itens detalham confiabilidade e controle de acesso. Seus contratos exatos serão fechados na implementação.

| ID | Verificação |
| --- | --- |
| TEC-001 | Organizador não consulta nem modifica bolões e comprovantes de outro organizador, inclusive por chamada direta à API |
| TEC-002 | Backend recalcula valores e valida modalidade, limites e prazos, sem confiar apenas na interface |
| TEC-003 | Envios concorrentes não ultrapassam as regras de combinação repetida, nem duplicam uma requisição idempotente |
| TEC-004 | Finalização concorrente com confirmação/cancelamento mantém uma composição consistente e identificável |
| TEC-005 | Falha na geração/entrega da imagem preserva o identificador já gravado para recuperação sem novo envio indevido |
| TEC-006 | Gateway roteia frontend e API versionada e mantém aplicação/banco sem publicação direta de portas externas |
| TEC-007 | Recuperação de senha trata respostas, tentativas e falhas de e-mail conforme a política técnica definida |
| TEC-008 | Datas são comparadas por instantes consistentes; validar antes, no limite exato e depois segundo o contrato de prazo definido |

## Casos aguardando decisões

| Pendência | Casos a fechar |
| --- | --- |
| P01 | Editar modalidade/concurso/datas após abertura e validar ordenação dos prazos |
| P03 | Resolver divergência cadastral e concluir confirmação com rastreabilidade |
| P04 | Empate de sobras fracionárias e identificação de quem recebe cada centavo residual |
| P05 | Finalizar/apurar sem participantes válidos, sem jogos premiados ou com valor total inconsistente |

Os resultados esperados desses casos só serão fixados após a decisão de produto correspondente.

A pendência P02 foi resolvida: aceitar ou recusar o pagamento fora do prazo é decisão do organizador, coberta por E2E-044 e E2E-045. Mantém-se a exigência de reabertura explícita para alterações da composição após a finalização, conforme E2E-037.

## Uso proposto no CI/CD

| Etapa | Execução candidata |
| --- | --- |
| Integração em develop | Smoke em ambiente temporário com as versões exatas dos componentes |
| Preparação de release | Regressão, incluindo cenários negativos e as três modalidades |
| Após implantação | Disponibilidade e navegação não destrutivas; entrada externa pelo Tunnel e verificação interna quando aplicável |

No CI isolado, o gateway é testado na rede temporária. A entrada real pelo Cloudflare Tunnel será verificada depois da implantação no ambiente correspondente.

Retries não devem transformar falhas intermitentes em aprovação silenciosa: a política de tratamento de testes instáveis precisa ser definida antes dos gates. Os casos longos e de concorrência podem ser distribuídos entre integração de backend e E2E, mantendo rastreabilidade nesta matriz.

A promoção deverá aguardar o resultado da suíte; o simples disparo de uma execução não comprova sua aprovação. Ferramentas, triggers, proteções de branch, aprovações, retenção e budgets ainda serão fechados no planejamento de CI/CD.
