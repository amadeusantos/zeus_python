# 02: Contratos de `/users`

**What to build:** a suíte fixa o comportamento atual de todas as rotas de `/users`. Spec: `../spec.md`, user stories 7, 8, 12 a 15, 18.

**Blocked by:** 01: Ambiente de testes e contratos de `/health` e `/auth`

**Status:** ready-for-agent

- [ ] Listagem: paginação, `ordering` crescente e decrescente, e filtros `email`, `active` e `full_name_contains`
- [ ] Criação: 201 com roles, 409 para e-mail repetido e 422 para cada regra de senha
- [ ] Busca, PATCH parcial e DELETE: sucesso e 404; o PATCH para um e-mail existente retorna 409
- [ ] `role_ids` substitui o conjunto anterior, e uma lista vazia remove todas as roles
- [ ] Depois do DELETE, a busca por id retorna 404
- [ ] Todas as rotas respondem 401 sem token e 403 para não-admin
- [ ] Os defeitos dos tickets 03a e 03b são registrados como estão hoje, com um comentário que aponta para o ticket
- [ ] Outros defeitos encontrados são reportados ao orquestrador, sem correção neste ticket
