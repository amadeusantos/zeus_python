# 03e: Entradas inválidas respondem 4xx e não alteram dados

**What to build:** tokens incompletos, `null` indevido, ordenação inválida e roles inexistentes recebem um erro claro, em vez de 500 ou de uma alteração silenciosa. Spec: `../spec.md`, user stories 6, 14, 18, 36 a 38.

**Blocked by:** 03b: Totais da paginação respeitam os filtros (os dois mudam a mesma listagem)

**Status:** ready-for-agent

- [ ] Cada caso tem um teste que falha antes da correção e passa depois dela
- [ ] Token assinado corretamente, mas sem `sub`, com `sub` que não é UUID ou sem `exp`: 401 `Token is invalid or expired`
- [ ] `null` explícito retorna 422 no formato padrão do FastAPI e não altera nada: no PATCH de user (`full_name`, `email`, `active`, `is_admin`), no PATCH de role (`name`, `description`, `active`) e na criação dos dois (`active`, `is_admin`)
- [ ] Omitir esses campos continua funcionando como hoje, e `role_ids: null` no PATCH continua equivalente a não enviar o campo
- [ ] `ordering` só aceita, com ou sem `-`, os campos que aparecem nos itens da listagem; qualquer outro valor, como `password` ou `roles__name`, retorna 422 no formato padrão, com `loc` igual a `["query", "ordering"]`
- [ ] `role_ids` com alguma role inexistente retorna 404 `Role not found`: na criação, nenhum usuário é gravado; no PATCH, nem os campos nem as roles mudam
- [ ] Ids repetidos em `role_ids` e roles inativas continuam aceitos
- [ ] Se o e-mail também estiver repetido, o 409 continua tendo precedência sobre o 404 de role
- [ ] Todos os testes de contrato existentes passam sem edição
