# Como contribuir

## Fluxo de trabalho

1. Atualize `develop` antes de iniciar uma história.
2. Crie uma branch `feature/<id-da-historia>-<descricao>`, usando o identificador e o nome da história correspondente.
3. Faça commits pequenos e claros; utilize prefixos como `feat:`, `fix:`, `docs:`, `test:` e `chore:`.
4. Abra um pull request para `develop`, relacionando a história e descrevendo a mudança e sua validação.
5. Use `release/<versao>` para preparar entregas e promover para `main`. Hotfix parte de `main`, com PR para `main` e PR para `develop`.
6. Integre todos os PRs por merge commit. Atualize PR existente do mesmo trabalho antes de abrir outro.

`main` é a branch padrão. A base inicial existe em `main` e `develop`. Proteções de branches e checks estão ativos, sem bypass e somente merge commit. A política de origem é verificada nos jobs obrigatórios. Consulte docs/promotion.md para a elegibilidade das imagens e da combinação homologada.

## Validação

Documente comandos e resultados. Execute `python -m unittest discover -s tests -v`, `python scripts/local.py config` e a validação Nginx/Compose descrita em [docs/local.md](docs/local.md). O workflow Local infrastructure inicia e verifica somente dependências locais em runner descartável.

Mudanças funcionais devem incluir validação compatível com seus riscos. Testes e cenários E2E devem utilizar dados sintéticos e ambientes de desenvolvimento ou teste.

## Configuração

Mantenha segredos e dados reais de participantes fora do Git. Exemplos de configuração devem conter apenas valores fictícios. Atualize a documentação quando uma mudança afetar contratos, configuração ou operação.
