# 08: Módulo auth

**What to build:** o login e a proteção das rotas ficam no módulo auth, com regras testáveis sem HTTP. Spec: `../spec.md`, user stories 1 a 7, 21 a 23, 35.

**Blocked by:** 07: Módulo user

**Status:** ready-for-agent

- [ ] O service autentica, emite o token e carrega o usuário autenticado
- [ ] Usuário autenticado e exigência de admin são dependências declaradas nas rotas
- [ ] Testes do service cobrem credenciais inválidas, usuário inativo, token inválido ou expirado e filtro de roles ativas
- [ ] O código antigo de auth foi removido
- [ ] Todos os testes de contrato passam sem edição, exceto linhas de `import` cujo caminho mudou
