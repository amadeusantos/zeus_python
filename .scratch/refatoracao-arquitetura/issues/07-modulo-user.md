# 07: Módulo user

**What to build:** a feature de usuários fica em um único módulo, na mesma forma do módulo role. Spec: `../spec.md`, user stories 12 a 15, 21 a 23, 35.

**Blocked by:** 06: Módulo role

**Status:** done

- [x] Model, schemas, exceções, service e router de user ficam no módulo
- [x] Criar ou atualizar um usuário e as suas roles é atômico: se a sincronização falhar, nada é gravado, e um teste cobre isso
- [x] Testes do service cobrem e-mail único, hash da senha, sincronização de roles e atualização parcial
- [x] O código antigo de user foi removido
- [x] Todos os testes de contrato passam sem edição, exceto linhas de `import` cujo caminho mudou
