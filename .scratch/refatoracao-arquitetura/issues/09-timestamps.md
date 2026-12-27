# 09: Timestamps em user e role

**What to build:** user e role registram quando foram criados e atualizados, sem mudar as respostas da API. Spec: `../spec.md`, user stories 29, 31.

**Blocked by:** 05: Migrations e migration inicial; 07: Módulo user

**Status:** ready-for-agent

- [ ] `created_at` é preenchido na criação, e `updated_at` em cada atualização
- [ ] Uma migration própria adiciona as colunas sem perder dados
- [ ] As colunas têm default no banco, e o seed do k6 continua rodando sem alteração
- [ ] Os campos não aparecem nas respostas HTTP
- [ ] Testes dos services cobrem os dois campos
- [ ] Todos os testes de contrato passam sem edição
