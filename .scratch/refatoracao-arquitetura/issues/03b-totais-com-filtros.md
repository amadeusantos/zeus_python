# 03b: Totais da paginação respeitam os filtros

**What to build:** ao filtrar uma listagem, `total_items` e `total_pages` contam só os itens que atendem ao filtro. Spec: `../spec.md`, user stories 11.

**Blocked by:** 03a: Listagem com o campo `result`

**Status:** ready-for-agent

- [ ] Um teste falha antes da correção e passa depois dela
- [ ] Os totais estão corretos em `/users` e `/roles`, com filtros, sem filtros e sem resultados
- [ ] Só as asserções sobre os totais mudaram nos testes de contrato
