# 03: Contratos de `/roles` e erros gerais

**What to build:** a suíte fixa o comportamento atual de todas as rotas de `/roles` e o formato dos erros. Spec: `../spec.md`, user stories 7, 9, 16 a 18.

**Blocked by:** 01: Ambiente de testes e contratos de `/health` e `/auth`

**Status:** done

- [x] Listagem: paginação, `ordering` e filtros `name` e `active`
- [x] Criação, busca, PATCH parcial e DELETE: sucesso, 404 e 409 para nome repetido
- [x] Remover uma role associada a usuários responde 204 e apaga as associações, sem remover os usuários
- [x] Todas as rotas respondem 401 sem token e 403 para não-admin
- [x] O formato do 422 e o dos erros da aplicação (`message`) estão cobertos
- [x] Os defeitos dos tickets 03a e 03b são registrados como estão hoje, com um comentário que aponta para o ticket
- [x] Outros defeitos encontrados são reportados ao orquestrador, sem correção neste ticket
