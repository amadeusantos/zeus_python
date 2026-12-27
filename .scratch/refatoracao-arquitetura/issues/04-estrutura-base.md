# 04: Estrutura base: `create_app()`, lifespan, configuração e `common`

**What to build:** o app é montado por uma função, com a infraestrutura compartilhada no lugar definido pelo ADR-0001. As rotas antigas continuam funcionando. Spec: `../spec.md`, user stories 24 a 26.

**Blocked by:** 03a: Listagem com o campo `result`; 03b: Totais da paginação respeitam os filtros; 03c: Coluna `role_id` na associação de usuários e roles; 03d: Argon2 fora do event loop; 03e: Entradas inválidas respondem 4xx e não alteram dados

**Status:** ready-for-agent

- [ ] `create_app()` monta o app sem subir o servidor, e os testes a utilizam
- [ ] As conexões são abertas e fechadas no `lifespan`, e `DATABASE_POOL_SIZE` continua valendo
- [ ] Há uma única configuração do ORM, que pode ser usada pelo app e pela CLI
- [ ] Exceções, schemas e paginação compartilhados estão em `common`
- [ ] Os erros do ORM continuam com o mesmo formato de resposta
- [ ] O comando para subir o servidor está documentado. Se ele mudar, os scripts de deploy fora do repositório que o usam são listados para o usuário
- [ ] Todos os testes de contrato passam sem edição
