# 05: Migrations e migration inicial

**What to build:** o schema passa a ser versionado com as migrations nativas do Tortoise. Spec: `../spec.md`, user stories 27, 28.

**Blocked by:** 04: Estrutura base: `create_app()`, lifespan, configuração e `common`

**Status:** ready-for-agent

- [ ] Os comandos para criar, aplicar, desfazer e listar migrations estão documentados
- [ ] A migration inicial cria `users`, `roles` e `user_roles` conforme o schema oficial, com índices, unicidades e remoção em cascata
- [ ] Gerar uma migration logo depois da inicial não produz diferenças
- [ ] Há uma instrução testada para adotar a migration inicial num banco que já existe
- [ ] O setup de testes cria o schema com as migrations, e o script antigo de geração foi removido
- [ ] Todos os testes de contrato passam sem edição
