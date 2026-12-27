# 03a: Listagem com o campo `result`

**What to build:** as listagens de `/users` e `/roles` devolvem os itens em `result`, como o k6 e o `node-app` esperam. Spec: `../spec.md`, user stories 10.

**Blocked by:** 02: Contratos de `/users`; 03: Contratos de `/roles` e erros gerais

**Status:** ready-for-agent

- [ ] `GET /users` e `GET /roles` devolvem `{ page, size, total_items, total_pages, result }`
- [ ] O campo `results` não existe mais na resposta nem no OpenAPI
- [ ] Só as asserções sobre esse campo mudaram nos testes de contrato
