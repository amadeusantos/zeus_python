# 03c: Coluna `role_id` na associação de usuários e roles

**What to build:** a API usa o schema oficial, com `user_roles(users_id, role_id)`, e funciona com a massa do k6. Spec: `../spec.md`, user stories 31.

**Blocked by:** 02: Contratos de `/users`; 03: Contratos de `/roles` e erros gerais

**Status:** ready-for-agent

- [ ] O model usa `role_id`
- [ ] O seed do k6 roda sem alteração sobre o schema de teste, e um usuário dele autentica e recebe as suas roles
- [ ] Há uma instrução documentada para renomear a coluna em bancos que usam `roles_id`, sem perder dados
- [ ] Nenhum banco existente é alterado neste ticket
- [ ] Todos os testes de contrato passam sem edição
