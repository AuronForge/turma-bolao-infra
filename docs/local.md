# Ambiente local — TB-EN-002

Pré-requisitos: Docker Engine/Compose v2 (ou Docker Desktop), Python 3 e OpenSSL no PATH. No Windows, executar os comandos pelo PowerShell com Python/Docker/OpenSSL acessíveis.

Mantenha os checkouts turma-bolao-backend e turma-bolao-infra lado a lado no mesmo diretório de trabalho.

O backend deve conter `db/migrations` da entrega TB-EN-001. Se estiver em outro caminho, ajustar TB_BACKEND_PATH no arquivo .env local.

## Preparar e executar

Na raiz deste repositório:

```bash
python scripts/local.py init
python scripts/local.py config
python scripts/local.py up
python scripts/local.py status
python scripts/local.py smoke
```

Acessos: [gateway](https://localhost:8443/healthz) e [caixa de e-mail](https://localhost:8443/mailpit/). O certificado é local e autoassinado; o navegador precisa confiar no certificado público `.local/certs/localhost.crt`. Não compartilhar a chave privada. O smoke usa o certificado público como CA, sem desativar a verificação TLS.

init gera três senhas independentes e certificado de 30 dias fora do Git. Reexecutá-lo preserva configuração e chave existentes. Para renovar certificado expirado, parar os serviços, remover somente o par de certificado/chave local e executar init novamente. Não modificar senhas em .env esperando que um volume MariaDB existente seja reconfigurado; as variáveis de inicialização só são aplicadas em volume novo.

Somente o gateway publica porta, vinculada a 127.0.0.1. Banco e SMTP ficam nas redes internas do projeto. A caixa captura e-mails; não há relay externo configurado. Desenvolvimento não usa Tunnel nem ambiente remoto.

## Migrações e testes

```bash
python scripts/local.py migrate
python scripts/local.py test-db
python -m unittest discover -s tests -v
```

migrate usa dbmate 2.37.0 e conta tb_migrator; a conta tb_app tem apenas DML no banco da aplicação. test-db cria/remove banco temporário, com fixtures sintéticas e cliente do contêiner, sem modificar o banco da aplicação.

O arquivo .local/migrate.lock impede dois comandos de migração neste checkout. Se o processo tiver sido interrompido, verificar que não existe migrador ativo antes de remover um lock antigo. Não executar outro migrador paralelo por outro checkout.

## Aplicações

A base sobe banco, Mailpit e Nginx. /healthz confirma somente o gateway; não certifica a disponibilidade da aplicação. Rotas da aplicação sem componente disponível retornam 503, não respostas simuladas de sucesso.

Quando houver imagens locais implementadas das aplicações, definir TB_FRONTEND_IMAGE e TB_BACKEND_IMAGE e combinar o arquivo opcional:

```bash
docker compose -f compose.yaml -f compose.apps.yaml up -d
```

A integração espera ambos os serviços na porta interna 3000. O backend recebe DATABASE_URL, SMTP_HOST, SMTP_PORT e APP_ORIGIN; os nomes deverão ser consumidos por sua implementação. O frontend é acessado pela mesma origem do gateway, e /api/v1 é preservado no encaminhamento. Não há servidor/frontend/backend fictício nesta entrega.

Alterações de aplicação, comandos de recarga e seus builds pertencem aos respectivos repositórios; serão integrados ao ambiente conforme a implementação.

## Parar e recriar

```bash
python scripts/local.py down
```

down preserva volumes. Para remover explicitamente apenas os dados deste projeto local:

```bash
python scripts/local.py reset --confirm-local-reset
```

O helper aceita APP_ENV=local, projeto com prefixo turmabolao-local e contexto Docker por socket Unix/named pipe local. Rejeita contexto remoto. Não é ferramenta de publicação, backup ou recuperação de homologação/produção.

## Validação e próximos passos

O workflow Local infrastructure confere os guardas, Compose, Nginx e a inicialização/smoke das dependências em runner descartável. Não precisa acessar outros repositórios privados; migração integrada é executada localmente quando o backend está presente.

Ainda faltam implementação das aplicações, jornadas E2E e configuração de homologação/produção. Os gates completos e a promoção de imagens permanecem no planejamento do discovery.

Referências: [Compose profiles](https://docs.docker.com/compose/how-tos/profiles/), [MariaDB healthcheck](https://mariadb.com/docs/server/server-management/automated-mariadb-deployment-and-administration/docker-and-mariadb/using-healthcheck-sh), [Mailpit](https://mailpit.axllent.org/docs/install/docker/) e [discovery em revisão](https://github.com/AuronForge/turma-bolao-discovery/pull/13).
