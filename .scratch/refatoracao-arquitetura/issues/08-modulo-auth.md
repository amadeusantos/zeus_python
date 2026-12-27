# 08: Módulo auth

**What to build:** o login e a proteção das rotas ficam no módulo auth, com regras testáveis sem HTTP. Spec: `../spec.md`, user stories 1 a 7, 21 a 23, 35.

**Blocked by:** 07: Módulo user

**Status:** done

- [x] O service autentica, emite o token e carrega o usuário autenticado
- [x] Usuário autenticado e exigência de admin são dependências declaradas nas rotas
- [x] Testes do service cobrem credenciais inválidas, usuário inativo, token inválido ou expirado e filtro de roles ativas
- [x] O código antigo de auth foi removido
- [x] Todos os testes de contrato passam sem edição, exceto linhas de `import` cujo caminho mudou
