# 06: Módulo role

**What to build:** a feature de roles fica em um único módulo, com router e service separados, e define a forma dos próximos módulos. Spec: `../spec.md`, user stories 16, 17, 21 a 23, 35.

**Blocked by:** 04: Estrutura base: `create_app()`, lifespan, configuração e `common`

**Status:** ready-for-agent

- [ ] Model, schemas, exceções, service e router de role ficam no módulo
- [ ] O router só trata HTTP, e o service não depende de HTTP
- [ ] Testes do service cobrem nome único, busca inexistente, filtros e atualização parcial
- [ ] O código antigo de role foi removido
- [ ] Todos os testes de contrato passam sem edição, exceto linhas de `import` cujo caminho mudou
