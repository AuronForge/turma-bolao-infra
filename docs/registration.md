# Cadastro integrado — TB-US-001

A API e as telas são propostas nos PRs [backend #4](https://github.com/AuronForge/turma-bolao-backend/pull/4) e [frontend #1](https://github.com/AuronForge/turma-bolao-frontend/pull/1).

Reexecute python scripts/local.py init: a nova chave TB_ADDRESS_KEY_SECRET é acrescentada uma vez, sem substituir senhas/certificados existentes. Ela precisa permanecer estável para identificar os contadores por endereço.

Defina TB_BACKEND_IMAGE e TB_FRONTEND_IMAGE no .env com as referências por digest exportadas pelos workflows dos PRs. Depois execute python scripts/local.py apps-up. O comando aplica migrações sob lock antes de iniciar as aplicações. A API não publica porta externa; apenas o gateway atende HTTPS local.

A combinação pode ser exercitada pelo repositório E2E. O bundle OCI contém somente a configuração versionada do infra, sem segredos ou certificados, para permitir que a validação de uma combinação use exatamente estes arquivos. Não é imagem de aplicação nem aciona publicação de ambiente.

A publicação do bundle privado exige os checks Local infrastructure; consumidores precisam de leitura do pacote GHCR concedida aos repositórios de validação. O mesmo vale para as imagens privadas de backend/frontend.
