# Documentação do Turma Bolão

Solução iniciada do zero, com repositórios separados de backend, frontend, infraestrutura e E2E. O [discovery](https://github.com/AuronForge/turma-bolao-discovery) concentra as decisões e o backlog. O fluxo de implementação usa `feature/* → develop → release/* → main`, com merge commit.

- [Ambiente local](local.md): preparação, comandos, isolamento e validação da base Compose.
- [Cadastro integrado — TB-US-001](registration.md): chave estável de contadores, migrações e `apps-up`.

O bundle privado contém somente configuração versionada para a validação da combinação. Homologação, produção e recuperação permanecem no planejamento do discovery.

- [Prévia Vercel com API Docker](preview.md): inicialização isolada, Mailpit local e Quick Tunnel sem domínio. Somente testes com dados fictícios.
