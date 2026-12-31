# Prévia Vercel com API Docker e túnel temporário — TB-EN-006

Esta prévia permite testar a integração antes de ter um domínio próprio. O frontend fica no Vercel. Docker Compose executa API, MariaDB e Mailpit no computador do responsável; um Quick Tunnel do Cloudflare disponibiliza somente o gateway da API.

A configuração usa **APP_ENV=local**, dados fictícios e captura Mailpit. Não usa Brevo, não recebe a chave real e não certifica homologação ou produção. A homologação protegida e a publicação de produção continuam dependentes dos controles operacionais existentes. O Quick Tunnel é temporário, não requer conta/domínio e seu hostname muda ao reiniciar.

## Requisitos e imagem

Use Docker Desktop com contêineres Linux, Docker Compose v2 e Python 3 no Git Bash. A pasta .preview fica fora do Git e do bundle de configuração. O primeiro init gera credenciais locais; as execuções seguintes preservam os valores e o banco.

A referência em [examples/preview-backend.json](../examples/preview-backend.json) foi extraída do [CI de backend 53040212068](https://github.com/AuronForge/turma-bolao-backend/actions/runs/53040212068), execução push aprovada da revisão 45bcf0020dcf28739579bc855c75c1babda6d318. O backend é usado por digest, e sua revisão OCI é conferida depois do pull. As migrações são copiadas dessa mesma imagem para um volume e aplicadas por dbmate antes de iniciar a API. O checkout local do backend não fornece SQL para esse ambiente.

Se o pull do pacote GHCR solicitar autenticação, use `docker login ghcr.io --username Eduk29` e informe no terminal uma credencial do GitHub com leitura do pacote. Não coloque token no comando, no chat ou em arquivo versionado. A permissão de leitura de pacotes é independente do Secret BREVO_API_KEY.

## Subir no notebook

Após revisar e integrar o PR do infra por merge commit:

```bash
cd /d/workspace/git/projetos-auronforge/turma-bolao/turma-bolao-infra
git switch develop
git pull --ff-only
python --version
docker compose version
python scripts/preview.py init --app-origin https://turma-bolao-frontend-git-develop-eduk29s-projects.vercel.app
python scripts/preview.py config
python scripts/preview.py up
python scripts/preview.py smoke
```

A origem acima é o alias estável da prévia da develop no Vercel. Use esse endereço no navegador e nos links, preservando a correspondência com APP_ORIGIN. Um deployment por URL única tem outra origem e pode ser rejeitado pelo backend.

- API local: http://127.0.0.1:9080/api/v1/health, com resposta `{"status":"ready"}`.
- Caixa Mailpit local: http://127.0.0.1:9081. Ela não está publicada no túnel.
- `python scripts/preview.py status` lista os recursos.
- `python scripts/preview.py down` encerra os recursos e preserva os volumes.

O comando up confere a imagem e mantém um lock durante preparação, migrações e inicialização. Falha de migração interrompe o início da aplicação; não apaga o banco. Um lock remanescente após interrupção abrupta deve ser conferido manualmente. Não reutilizar esse projeto/volume para dados reais.

## Abrir o túnel

Em outro terminal Git Bash na pasta do infra:

```bash
python scripts/preview.py tunnel
```

O comando verifica a saúde da API e inicia o cloudflared em um contêiner separado. Copie apenas a URL HTTPS terminada em .trycloudflare.com que aparece no terminal. Deixe esse terminal aberto; Ctrl+C encerra o túnel.

**Esse endereço da API é público durante o teste.** A proteção do frontend Vercel não protege o acesso direto à API. O gateway disponibiliza /api/v1/* e a própria saúde; outros caminhos, Mailpit e banco não são encaminhados. O ambiente aceita somente dados fictícios. O backend continua exigindo origem exata e autenticação/CSRF nas operações privadas.

Depois de obter a URL:
1. Informar o endereço gerado para configurar **TB_API_ORIGIN**, somente no ambiente Preview do projeto Vercel.
2. Criar uma nova prévia do commit revisado da develop, mantendo o alias estável usado por APP_ORIGIN.
3. Conferir a saúde via /api/v1/health no endereço Vercel e validar cookies, Origin e CSRF.
4. Criar uma conta fictícia e usar o Mailpit local para abrir os links de ativação e recuperação. O frontend pode exigir login na conta Vercel do responsável antes do teste.

Se reiniciar o túnel, será necessário atualizar TB_API_ORIGIN e gerar nova prévia. Não configurar BREVO_API_KEY ou dados de banco no Vercel. O encaminhamento HTTPS não altera o IP público de saída de chamadas do backend à Brevo.

## Isolamento e transferência

Somente o gateway publica portas no host, ambas em loopback: 9080 para a API e 9081 para a interface Mailpit. O contêiner Mailpit não publica porta e permanece isolado. O túnel usa somente o listener 8080 da API; a interface da caixa usa o listener separado 8081. Backend e Mailpit ficam em redes internas sem saída para provedores externos. Apenas gateway/túnel participam da rede de borda. Variáveis herdadas do shell não substituem as credenciais/imagem revisadas em .preview/.env, e o nome do projeto é fixado explicitamente nos comandos.

Ao levar para outro computador, preservar a configuração por canal seguro e transferir dados por backup/restauração verificados quando necessário. Clonar repositórios não transfere volumes. Nunca apagar volumes para resolver uma falha sem decidir explicitamente o destino dos dados. Esta entrega não implementa ainda backup agendado, restauração medida, alertas ou deploy de produção.

O CI valida os dois arquivos Compose, sintaxe do gateway, versão do cloudflared, redes/portas, Mailpit restrito, conta de banco limitada e respostas do gateway sem API. Não abre túnel público e não usa credencial Brevo. A inicialização completa da API com a imagem privada e o túnel no notebook precisa ser validada pelo responsável após o merge. A qualificação oficial remota permanece no TB-EN-005.

Referências: [Quick Tunnels](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/), [cloudflared 2026.12.2](https://github.com/cloudflare/cloudflared/releases/tag/2026.12.2), [autenticação GHCR](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry).
