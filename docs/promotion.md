# Controles de promoção — TB-EN-004

O CI produz imagens verificadas e o gate de elegibilidade avalia uma combinação imutável. Nenhum comando deste pacote implanta ambiente, altera banco ou envia e-mail. A execução de deploy, a obtenção da evidência real de homologação e o histórico operacional ficam nos TB-EN-005/006.

## Fluxo de código e publicação

Os quatro repositórios de implementação validam a origem no job já obrigatório. Features usam feature/TB-EN-004-descricao ou feature/TB-US-001-descricao e entram em develop ou em uma release para correção da candidata. Releases usam release/0.1.0 ou release/0.1.0-rc.1 e entram em main. Hotfixes usam hotfix/TB-US-002-descricao e entram em main e develop. As regras do GitHub continuam exigindo PR, checks, conversas resolvidas e merge commit. A checagem de nomes não prova onde uma branch foi originalmente criada; a criação deve seguir o fluxo aprovado. A elegibilidade verifica também a inclusão dos commits nas branches selecionadas.

O CI executa em PRs e em pushes de develop, release/** e hotfix/**. Assim o commit incorporado possui seus próprios checks; o SHA temporário de merge de um PR não é confundido com o commit integrado. Criar uma release protegida exige partir de um commit com os checks exigidos aprovados. Não há bypass para criar branches.

Backend publica somente depois de schema / schema e verify; frontend depois de verify; bundle de infraestrutura depois de local. As imagens de PR continuam úteis ao teste isolado, mas não são elegíveis para promoção operacional. Não se constrói/publica imagem no PR destinado a main nem em uma execução manual de main. O fluxo de produção seleciona o digest homologado e não invoca docker build.

Cada publicação grava release-image.json no artefato <componente>-release-image-<tentativa>. O recibo contém repositório, SHA completo do checkout, digest efetivamente publicado, workflow, evento, execução e tentativa. A imagem também recebe o label OCI org.opencontainers.image.revision. Credenciais não entram nos recibos. O artefato image-ref.txt anterior é preservado para compatibilidade.

## Manifesto revisado

Copie examples/release-manifest.json para releases/<entrega>.json, substitua todos os valores pelos recibos reais e submeta o arquivo a PR. O exemplo é sintético e nunca representa uma versão elegível.

| Campo | Conteúdo |
| --- | --- |
| schemaVersion | 1 |
| id | Identificador imutável, por exemplo TB-REL-0.1.0 |
| candidateRef | release/<versão> ou hotfix/<ID>-<descrição>, existente nos quatro repositórios |
| components | backend, frontend e infra; cada um com revision, image, runId e runAttempt |
| image | Pacote privado esperado no GHCR, seguido de @sha256:<64 hexadecimais>; tags são recusadas |
| revision | Commit completo de 40 hexadecimais, pertencente à candidata selecionada |
| testRevision | Commit exato do repositório E2E, pertencente à candidata |
| migrations | Catálogo completo de db/migrations/*.sql do backend selecionado, sem duplicatas ou caminhos relativos ascendentes |

A configuração de infraestrutura é versionada pelo commit e digest do bundle. O gate confere o catálogo de migrações pela árvore do commit remoto, sem executá-las. Aplicar apenas as pendentes e verificar compatibilidade é tarefa operacional do TB-EN-006.

## Consulta de elegibilidade

Depois de o workflow estar em main, use Actions → Check promotion eligibility → Run workflow, selecionando main. Informe environment e o caminho do manifesto revisado. Produção também exige os números da execução e tentativa de homologação.

O gate consulta o GitHub com um repository Secret **RELEASE_READ_TOKEN**, cadastrado no repositório de infraestrutura. Para o MVP, pode ser um token fine-grained limitado aos quatro repositórios de implementação da AuronForge, com **Contents: read** e **Actions: read**, além de Metadata de leitura. Não precisa de escrita nem permissão de administração. Aprovação da organização pode ser necessária. Cadastre o valor diretamente em Settings → Secrets and variables → Actions; nunca no chat ou no Git. Um GitHub App com as mesmas permissões pode fornecer essa credencial futuramente.

O GITHUB_TOKEN comum do infra não oferece automaticamente leitura dos outros repositórios privados. A falta do novo Secret ou qualquer falha de leitura bloqueia o gate. Esta implementação não instala nem recebe essa credencial. Ela não usa ou substitui BREVO_API_KEY.

O workflow roda somente no infra, em main e sob acionamento manual, usa runner hospedado e não possui permissão de escrita. É também reutilizável por workflow_call: o futuro workflow manual de deploy pode chamá-lo com as entradas e o Secret declarados. Deve depender do sucesso desse job e exigir o output eligible == 'true', sem continue-on-error ou alternativa que dispense o gate. A conexão desse gate ao runner de implantação permanece no TB-EN-006.

O CLI scripts/promotion.py não aceita modo fixture. Ele exige o mesmo contexto operacional e consulta somente os repositórios fixos da solução. Exemplos de teste são usados apenas pelos unitários, por injeção de um adaptador em memória.

## O que bloqueia

- Manifesto fora de releases/*.json, campos inesperados, tags, pacote errado ou migrações divergentes.
- Commit fora da candidata; para produção, commit ainda não incorporado à main. Hotfix exige incorporação também à develop.
- Imagem sem execução de push em develop/release/hotfix, sem sucesso completo na tentativa atual ou com recibo de outro commit/digest/tentativa.
- Check ausente, duplicado, ignorado, falho ou terminado depois do início da publicação.
- Evidência ausente, expirada, duplicada ou de outro workflow/repositório. Os recibos não dispensam acesso às evidências oficiais.
- Produção sem homologação real, completa e limpa da mesma entrega, imagens, configuração, catálogo de migrações e commit E2E.

Um resultado aprovado grava promotion-eligibility.json e o output eligible=true; não publica nem implanta a aplicação. Uma falha escreve eligible=false, termina com código diferente de zero e não expõe token ou resposta bruta do GitHub. Antes de implantar, o consumidor deve executar o gate novamente, preservando o mesmo manifesto/digests. Alterar a combinação exige nova homologação.

## Contrato da evidência de homologação

A produção exige um run manual do E2E, na candidateRef e no testRevision, produzido por .github/workflows/homologation.yml, com checks e qualification aprovados. Esse workflow remoto ainda será implementado/ligado ao ambiente nos TB-EN-005/006. Sua ausência bloqueia produção; o CI isolado existente não é aceito em seu lugar.

O artefato homologation-qualification-<tentativa> deverá conter homologation-qualification.json com schemaVersion=1, status=passed, target=homologation, productionOrHomologationCertified=true, deliveryId, manifestSha256, images (os três digests exatos), testCommit, runId, runAttempt, passedCases=expectedCases positivo e flaky=skipped=failed=0. O produtor deve comprovar a regressão completa e a configuração realmente instalada, com os controles de destino/Access previstos no E2E. Um arquivo local fornecido pelo operador não substitui o artefato da execução oficial.

manifestSha256 é SHA-256 do JSON do manifesto serializado com chaves ordenadas, separadores compactos e UTF-8 sem escapes ASCII. A função fingerprint em scripts/promotion.py é a referência. Mudança em qualquer campo invalida a homologação anterior.

## Evidências, retenção e limite desta entrega

Os artefatos detalhados/recibos de CI duram 30 dias. Evidência expirada bloqueia uma nova promoção e exige nova comprovação. O manifesto revisado permanece no Git. O histórico resumido e durável de implantações e a identidade da última versão estável pertencem ao TB-EN-006; o relatório de elegibilidade não declara uma implantação executada.

Os testes locais/CI cobrem aceitações sintéticas e rejeições de origem, status, tentativa, digest, sequência dos jobs, expiração, migrações, homologação isolada/instável/incompleta e ausência de segredo. Não comprovam homologação ou produção reais. Nenhuma branch protegida foi contornada para demonstrar os bloqueios.

Referências: [eventos e SHA de pull_request](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows), [permissões de leitura dos jobs](https://docs.github.com/en/rest/actions/workflow-jobs), [workflows reutilizáveis](https://docs.github.com/en/actions/how-tos/reuse-automations/reuse-workflows).
