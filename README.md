# Turma Bolão — Infraestrutura

Configuração de ambientes e operação da solução. Produto da AuronForge para gestão de bolões.

## Estado atual

Primeira base executável de ambiente local: Docker Compose com MariaDB, Mailpit e Nginx/TLS, comandos de preparação/validação e testes. A integração de cadastro e ativação usa imagens privadas por digest, migrações sob lock e `apps-up`. Veja [Cadastro integrado](docs/registration.md).

## Responsabilidades previstas

- Versionar a configuração de infraestrutura e dos ambientes.
- Documentar execução local, implantação e recuperação.
- Definir a configuração de observabilidade e operação.
- Integrar os componentes da solução, mantendo segredos fora do Git.

As responsabilidades orientam a separação dos projetos. A implementação desta entrega está delimitada abaixo; o [discovery consolidado](https://github.com/AuronForge/turma-bolao-discovery) orienta os contratos e as próximas histórias.

## Repositórios da solução

| Repositório | Responsabilidade |
| --- | --- |
| [turma-bolao-backend](https://github.com/AuronForge/turma-bolao-backend) | API e regras de negócio da plataforma. |
| [turma-bolao-frontend](https://github.com/AuronForge/turma-bolao-frontend) | Interface web para participantes e organizadores. |
| [turma-bolao-infra](https://github.com/AuronForge/turma-bolao-infra) | Configuração de ambientes e operação da solução. |
| [turma-bolao-e2e](https://github.com/AuronForge/turma-bolao-e2e) | Testes ponta a ponta da solução integrada. |

## Desenvolvimento

```bash
git clone https://github.com/AuronForge/turma-bolao-infra.git
cd turma-bolao-infra
git switch develop
```

Consulte [Ambiente local](docs/local.md). Inicie com `python scripts/local.py init`, depois `config`, `up` e `smoke`. Somente o gateway publica porta em loopback; nenhum ambiente remoto é criado.

## Branches

- `main`: referência estável; branch padrão do repositório.
- `develop`: integração do desenvolvimento.
- `feature/<id-da-historia>-<descricao>`: trabalho associado a uma história, criado a partir de `develop`.
- `release/<versao>`: preparação de uma entrega, quando necessária.
- `hotfix/<id>-<descricao>`: correções urgentes, quando necessárias.

O fluxo usa merge commit em todos os PRs; trabalho novo parte de `develop` e atualiza o PR aberto da mesma história. Consulte [CONTRIBUTING.md](CONTRIBUTING.md) e [docs/README.md](docs/README.md).

## Elegibilidade de promoção — TB-EN-004

Os [controles de promoção](docs/promotion.md) vinculam imagens ao CI, validam o fluxo dos PRs e verificam a mesma combinação homologada antes da produção. O gate é manual e reutilizável, sem deploy, e bloqueia evidência ausente ou instável. Consulte a configuração do Secret RELEASE_READ_TOKEN e o contrato operacional dos TB-EN-005/006.

## Prévia com frontend no Vercel — TB-EN-006

[Compose da API e túnel temporário](docs/preview.md) permitem testar com dados fictícios e Mailpit no notebook, sem domínio próprio. A prévia não substitui homologação protegida nem implanta produção. O frontend usa o Vercel; o backend e o banco ficam no Docker local.
