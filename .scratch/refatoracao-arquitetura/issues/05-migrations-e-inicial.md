# 05: Migrations e migration inicial

**What to build:** o schema passa a ser versionado com as migrations nativas do Tortoise. Spec: `../spec.md`, user stories 27, 28.

**Blocked by:** 04: Estrutura base: `create_app()`, lifespan, configuração e `common`

**Status:** done

- [x] Os comandos para criar, aplicar, desfazer e listar migrations estão documentados
- [x] A migration inicial cria `users`, `roles` e `user_roles` conforme o schema oficial, com índices, unicidades e remoção em cascata
- [x] Gerar uma migration logo depois da inicial não produz diferenças
- [x] Há uma instrução testada para adotar a migration inicial num banco que já existe
- [x] O setup de testes cria o schema com as migrations, e o script antigo de geração foi removido
- [x] Todos os testes de contrato passam sem edição
