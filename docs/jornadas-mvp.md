# Jornadas do MVP — Turma Bolão

Versão de trabalho: 0.1. Consolidação das decisões tomadas no refinamento de produto em 22/12/2026.

Este documento registra comportamentos acordados e identifica pendências. Não representa implementação, execução de testes ou aprovação das decisões ainda abertas. A matriz derivada está em [cenarios-e2e-mvp.md](cenarios-e2e-mvp.md).

## Escopo e atores

- Organizador: cadastro público, confirmação do e-mail e acesso autenticado à gestão dos seus bolões.
- Participante: participação sem conta ou login, com nome completo, WhatsApp com DDD e e-mail obrigatórios. O e-mail informado não exige confirmação.
- O MVP atende somente Mega-Sena, Lotofácil e Quina, com um concurso por bolão e apostas simples.
- O uso da plataforma pelo organizador será gratuito no MVP.
- A gestão e os dados de cada organizador devem permanecer isolados.

| Modalidade | Dezenas distintas por jogo | Números disponíveis |
| --- | ---: | --- |
| Mega-Sena | 6 | 01 a 60 |
| Lotofácil | 15 | 01 a 25 |
| Quina | 5 | 01 a 80 |

As quantidades da tabela delimitam o formato aceito no MVP. A validação específica das faixas de premiação será detalhada com a implementação da apuração.

## J01 — Cadastro e ativação do organizador

**Objetivo:** permitir que uma pessoa obtenha acesso para organizar bolões.

**Fluxo principal:**

1. Selecionar Criar conta.
2. Informar nome, e-mail, senha e confirmação da senha.
3. A conta aguarda confirmação do e-mail; a plataforma envia a ativação.
4. Confirmar o e-mail.
5. A conta fica ativa e pode acessar a gestão e criar bolões.

A criação de bolões fica bloqueada antes da ativação. Link expirado, reutilizado, reenvio da ativação, e-mail já cadastrado e falha de envio compõem os cenários alternativos a detalhar. Textos de resposta, expiração e limites de reenvio serão definidos no refinamento técnico.

## J02 — Login, saída e recuperação de senha

**Objetivo:** permitir acesso à gestão e recuperação autônoma da conta.

- O organizador entra com sua conta ativa e pode encerrar a sessão.
- Para recuperar a senha, informa o e-mail e recebe um link temporário, de uso único.
- O link permite definir uma nova senha.
- Expiração, limites de tentativas, comportamento das sessões anteriores e mensagens serão definidos no refinamento técnico.

A recuperação autônoma por e-mail está aprovada.

## J03 — Configurar um bolão

**Objetivo:** preparar as condições apresentadas aos participantes.

O organizador escolhe a modalidade e informa manualmente o número do concurso e a data/hora prevista do sorteio. Cada bolão pertence a um único concurso.

| Configuração | Decisão |
| --- | --- |
| Apelido do concurso naquele bolão | Opcional; fixo após a abertura |
| Descrição | Opcional; editável após a abertura, com histórico |
| Instruções adicionais | Opcionais; editáveis após a abertura, com histórico |
| Preço por jogo | Definido pelo organizador; fixo após a abertura |
| Regra de rateio | Escolhida pelo organizador; fixa após a abertura |
| Limite de jogos por envio | Definido pelo organizador; fixo após a abertura |
| Prazo de recebimento de envios | Data/hora configuradas para encerramento automático |
| Prazo de pagamento | Data/hora próprias, definidas pelo organizador na configuração |
| Pagamento | Somente Pix no MVP |
| Chave Pix e favorecido | Obrigatórios; fixos após a abertura |

A apresentação mantém modalidade e número do concurso visíveis junto ao apelido. Descrição e instruções complementam as regras estruturadas. O contato de WhatsApp do organizador deverá estar disponível para o fluxo manual; o local de sua configuração será detalhado.

A política de alteração de modalidade, concurso, data/hora do sorteio e prazos após a abertura ainda precisa ser fechada.

## J04 — Abrir e compartilhar

**Objetivo:** disponibilizar o bolão para recebimento de participações.

O organizador abre o bolão e compartilha seu link. A página permite consultar suas informações, condições, prazos, regra de rateio e dados de pagamento antes do envio.

Os campos explicitamente fixos em J03 passam a ser bloqueados para edição. A abertura exige configuração consistente; as regras completas de ordenação das datas ainda serão refinadas.

## J05 — Registrar participação e obter imagem

**Objetivo:** permitir que a pessoa envie seus jogos e receba um comprovante de participação.

1. Acessar o link e consultar as condições do bolão.
2. Informar nome completo, WhatsApp com DDD e e-mail.
3. Preencher um ou mais jogos simples da modalidade, respeitando o limite por envio definido no bolão.
4. Revisar os dados, os jogos e o valor total.
5. Concluir o envio.
6. Receber resumo na tela e comprovante em imagem PNG, inicialmente Aguardando confirmação de pagamento.
7. Baixar a imagem e encaminhá-la ao WhatsApp do organizador.

O comprovante contém identificador, dados do participante, modalidade, concurso, jogos, valor, regra de rateio e instruções de pagamento, incluindo o prazo configurado.

**Identificação e vários envios:**

- Uma pessoa pode fazer vários envios no mesmo bolão.
- Cada envio possui identificador, comprovante, jogos, valor e situação de pagamento próprios.
- O agrupamento de participantes usa o e-mail dentro de cada bolão.
- E-mail e telefone têm validação de formato; o e-mail do participante não exige confirmação.
- Um novo envio com o mesmo e-mail e nome ou WhatsApp divergentes é aceito e sinalizado ao organizador.
- Cada comprovante preserva os dados daquele envio. A divergência deve ser conferida antes da confirmação; o procedimento de resolução será detalhado.
- A página pública não apresenta os dados de envios anteriores.

**Combinações repetidas:**

- Para o mesmo e-mail no mesmo bolão, uma combinação já presente em comprovante pendente ou confirmado é bloqueada, inclusive em outro envio.
- A ordem de seleção das dezenas não torna a combinação diferente.
- Comprovantes cancelados não impedem novo envio da combinação.
- Pessoas identificadas por e-mails diferentes podem informar combinações iguais.
- Dentro de um jogo, as dezenas são sempre distintas.

**Consistência do envio:**

- Nova tentativa após falha de conexão recupera o mesmo comprovante quando o envio já tiver sido gravado.
- Jogos enviados ficam imutáveis.
- Para corrigi-los, o organizador cancela o comprovante original e a pessoa faz novo envio, com outro identificador e imagem, enquanto o bolão estiver aberto.
- O backend valida o prazo mesmo quando o formulário foi aberto antes do encerramento.
- O acompanhamento posterior é manual pelo WhatsApp, sem portal de consulta do participante no MVP.

## J06 — Conferir pagamentos

**Objetivo:** registrar a conferência integral do recebimento.

- O participante envia o comprovante bancário ao WhatsApp do organizador, acompanhado do identificador da participação.
- O organizador verifica o recebimento no banco e confirma o comprovante na plataforma.
- A confirmação exige o recebimento integral do valor daquele comprovante.
- Até a confirmação, seus jogos não compõem o rateio.
- O prazo para realizar o pagamento é configurado no bolão. A conferência pode acontecer depois, considerando a data do pagamento.
- Não há acompanhamento de pagamentos parciais no MVP.
- O organizador decide se aceita ou recusa um pagamento efetivamente realizado fora do prazo. O atraso, por si só, não impõe recusa automática.
- Ao aceitar, o organizador pode confirmar o recebimento integral; ao recusar, cancela o comprovante e trata eventual devolução manualmente.
- A decisão fica no histórico e respeita o bloqueio da composição após a finalização. Correções posteriores seguem a reabertura explícita da conferência prevista em J08.
- A decisão sobre um pagamento atrasado não altera automaticamente o prazo configurado nem reabre novos envios.

## J07 — Cancelar comprovante

**Objetivo:** invalidar um envio, preservando o histórico.

- O organizador pode cancelar comprovantes pendentes ou confirmados.
- O motivo é obrigatório, e a ação fica no histórico.
- O comprovante cancelado deixa de contar no rateio.
- Os demais comprovantes da pessoa permanecem independentes.
- Se houver outro comprovante confirmado, a pessoa continua elegível ao rateio.
- Uma eventual devolução é tratada manualmente pelo organizador.
- A correção de jogos segue o fluxo de cancelamento e novo envio descrito em J05.

## J08 — Encerrar envios e finalizar conferência

São duas etapas distintas.

**Encerrar envios:**

- Acontece automaticamente na data/hora configuradas ou por ação manual antecipada.
- Bloqueia novos envios de forma definitiva no MVP.
- Não impede a conferência dos pagamentos e os cancelamentos dos registros existentes.

**Finalizar conferência:**

- Exige que todos os comprovantes estejam confirmados ou cancelados.
- Havendo pendências, a plataforma lista os comprovantes a resolver e bloqueia a finalização.
- Congela a composição válida do bolão para o rateio.
- Deve ocorrer antes do registro do resultado e da apuração.

**Correções posteriores:**

- Exigem reabertura explícita da conferência e histórico.
- Invalidam a apuração anterior até nova finalização e apuração.
- Reabrir a conferência não reabre o recebimento de participações.

## J09 — Informar resultado, apurar e calcular rateio

**Objetivo:** conferir os jogos e calcular a divisão do valor informado pelo organizador.

1. Com a conferência finalizada, informar manualmente o resultado do concurso.
2. Revisar e confirmar as dezenas.
3. Comparar o resultado com os jogos e identificar os acertos e as faixas premiadas conforme a modalidade.
4. Identificar os jogos premiados válidos e seus comprovantes.
5. Informar o valor total destinado ao rateio.
6. Calcular as proporções e os valores individuais sobre a composição congelada.
7. O organizador comunica o resultado e o rateio pelo WhatsApp.

O total destinado ao rateio é informado pelo organizador; sua obtenção automática a partir de um provedor não foi definida. O pagamento do prêmio aos participantes não é automatizado por esta jornada.

| Regra escolhida no bolão | Base do cálculo |
| --- | --- |
| Igual por pessoa confirmada | Uma parte por e-mail com pelo menos um comprovante confirmado, independentemente da quantidade de jogos ou envios |
| Proporcional aos jogos pagos | Soma dos jogos dos comprovantes confirmados de cada e-mail |

O prêmio compartilhado segue a regra do bolão para todos os participantes elegíveis, não apenas para quem enviou o jogo premiado.

**Centavos:** distribuir todo o valor informado usando as maiores sobras fracionárias. Empates seguem um critério fixo e documentado, ainda a definir. A soma dos valores individuais deve ser exatamente igual ao total destinado ao rateio.

Correções do resultado ficam no histórico e geram nova apuração. Alterações da composição seguem a reabertura de conferência de J08.

## Pendências de produto

| ID | Ponto a fechar |
| --- | --- |
| P01 | Alteração de modalidade, concurso, datas/prazos e contato do organizador após a abertura; validações de ordem entre as datas |
| P03 | Procedimento para resolver divergências de nome/WhatsApp no mesmo e-mail antes de confirmar |
| P04 | Critério fixo de desempate na distribuição dos centavos |
| P05 | Tratamento de zero participantes válidos, ausência de jogos premiados e valores inconsistentes na apuração |

Essas pendências não têm opção escolhida neste documento. Não devem ser convertidas em critérios aprovados ou em checks obrigatórios que presumam uma decisão.

## Decisões de pendências resolvidas

| ID | Decisão |
| --- | --- |
| P02 | Aceitação ou recusa de pagamento fora do prazo a critério do organizador, com histórico e respeito à finalização da conferência |

## Refinamento técnico posterior

- Política de senha, expiração e reenvio de links, sessão, normalização do e-mail e dos contatos.
- Limites técnicos de payload e geração de imagens para envios grandes.
- Concorrência entre fechamento, envio, cancelamento, confirmação e finalização.
- Persistência do histórico e identificação das versões de resultado/composição.
- Integração de e-mail e isolamento dos testes de desenvolvimento.
- Contratos da API e comportamento dos erros, sem expor dados de outros organizadores ou participantes.

## Contexto técnico e CI/CD

**Confirmado na conversa:** React + TypeScript; Node.js + Fastify; MariaDB; hospedagem inicial no servidor local; Cloudflare Tunnel; gateway entre a entrada pública e o backend; API versionada.

**Proposto e ainda a detalhar:** Nginx; prefixo /api/v1; Playwright Test + TypeScript; GitHub Actions; imagens versionadas; coordenação de deploy no repositório de infraestrutura; suites smoke, regressão e pós-deploy; runners e limites de cobertura.

O refinamento das jornadas antecede a criação dos workflows. Este registro não cria pipelines, provisiona ambientes ou publica aplicações.

## Evoluções futuras

| Item | Situação |
| --- | --- |
| Jogos com mais dezenas nas três modalidades | [Backlog backend #1](https://github.com/AuronForge/turma-bolao-backend/issues/1), pós-MVP |
| Integração com plataformas de pagamento | [Backlog backend #2](https://github.com/AuronForge/turma-bolao-backend/issues/2), possibilidade pós-MVP |
| Cobrança ao organizador pelo uso da plataforma | Intenção de evolução; modelo e preços a definir; MVP gratuito |
