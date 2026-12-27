# 03c: Coluna `role_id` na associação de usuários e roles

**What to build:** a API usa o schema oficial, com `user_roles(users_id, role_id)`, e funciona com a massa do k6. Spec: `../spec.md`, user stories 31.

**Blocked by:** 02: Contratos de `/users`; 03: Contratos de `/roles` e erros gerais

**Status:** done

- [x] O model usa `role_id`
- [ ] O seed do k6 roda sem alteração sobre o schema de teste, e um usuário dele autentica e recebe as suas roles
- [x] Há uma instrução documentada para renomear a coluna em bancos que usam `roles_id`, sem perder dados
- [x] Nenhum banco existente é alterado neste ticket
- [x] Todos os testes de contrato passam sem edição

## Resultado

O critério do seed do k6 ficou **pendente**, por decisão do usuário de focar na arquitetura. O seed roda sem erro e preenche `role_id`, mas os usuários dele não autenticam:

- os e-mails usam `@test.local`, que o `EmailStr` recusa com 422;
- a senha é gravada como `bytea`, e a coluna oficial é `text`, então o hash não confere (401).

Os dois ajustes são na massa de testes, fora deste repositório, e precisam ser feitos antes da próxima campanha de carga.
