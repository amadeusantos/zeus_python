# Spec: Refatoração para arquitetura modular (FastAPI + Tortoise ORM)

**Status:** ready-for-agent

**ADR:** `docs/adr/0001-arquitetura-modular-fastapi-tortoise.md`

## Problem Statement

A API de usuários, roles e autenticação é difícil de evoluir e de verificar:

- As regras de negócio ficam dentro dos handlers HTTP, e os models ficam longe das features que os usam.
- Não há migrations utilizáveis nem forma reprodutível de criar o admin inicial.
- Não há testes, então uma mudança pode quebrar um contrato sem ninguém perceber.

Também há defeitos que atrapalham a comparação com o `node-app` no TCC:

- A listagem devolve `results`, e o contrato do k6 espera `result`.
- `total_items` e `total_pages` ignoram os filtros.
- O model usa `user_roles.roles_id`, e o seed do k6 usa `role_id`.
- O Argon2 bloqueia o event loop durante o login.

Os testes de contrato revelaram ainda entradas inválidas que respondem 500 ou alteram dados sem avisar, como `role_ids` inexistentes, que apagam as roles do usuário.

## Solution

Reestruturar o projeto conforme o ADR-0001. Primeiro, criar testes que fixam os contratos atuais. Depois, corrigir os defeitos acima em tickets próprios. Por fim, refatorar módulo a módulo com os testes sempre verdes. Fora as correções listadas, nada muda para quem consome a API.

## User Stories

### Consumidor da API

1. Como consumidor da API, quero que `POST /auth/authenticate` retorne `{ access_token, token_type: "bearer", expires_in: 86400 }`, para que meus clientes não mudem.
2. Como consumidor da API, quero que e-mail inexistente ou senha errada retornem 401 `Invalid email or password`, para que a API não revele quais e-mails existem.
3. Como consumidor da API, quero que um usuário inativo receba 403 `User account is inactive`, para saber por que não consigo entrar.
4. Como consumidor da API, quero que `GET /auth/authenticated` retorne o usuário e só as roles ativas, para conhecer meu acesso.
5. Como consumidor da API, quero que uma requisição sem token retorne 401 com o corpo atual, para tratar a falta de login.
6. Como consumidor da API, quero que um token inválido, expirado, ou de usuário inativo ou removido retorne 401 `Token is invalid or expired`, para autenticar de novo.
7. Como usuário não-admin, quero receber 403 `User not authorized` em `/users` e `/roles`, para que os dados fiquem protegidos.
8. Como admin, quero listar usuários com `page`, `size`, `ordering` e filtros (`email`, `active`, `full_name_contains`), para encontrá-los.
9. Como admin, quero listar roles com `page`, `size`, `ordering` e filtros (`name`, `active`), para encontrá-las.
10. Como consumidor da API, quero receber as listas no campo `result`, para usar o mesmo contrato nas duas APIs.
11. Como admin, quero que `total_items` e `total_pages` considerem os filtros, para paginar corretamente.
12. Como admin, quero criar um usuário com senha validada e receber 201 com as roles dele, para cadastrar pessoas.
13. Como admin, quero que um e-mail repetido retorne 409 `User email already exists`, na criação e na edição, para evitar duplicatas.
14. Como admin, quero substituir as roles de um usuário com `role_ids`, para controlar o acesso dele.
15. Como admin, quero buscar, editar parcialmente e remover um usuário, recebendo 404 `User not found` se ele não existir, para manter o cadastro.
16. Como admin, quero criar, buscar, editar parcialmente e remover roles, recebendo 404 `Role not found` se não existirem, para manter os papéis.
17. Como admin, quero que um nome de role repetido retorne 409 `Role name already exists`, para evitar duplicatas.
18. Como consumidor da API, quero que um payload inválido retorne 422 no formato padrão do FastAPI, para corrigir a entrada.
19. Como operador, quero que `GET /health` retorne `{ "status": "ok" }` sem acessar o banco, para monitorar a API.
20. Como consumidor da API, quero que as outras requisições sejam atendidas enquanto senhas são verificadas, para não esperar pelo login de terceiros.
36. Como consumidor da API, quero que `null` em um campo que não o aceita retorne 422, para corrigir a entrada.
37. Como admin, quero que `ordering` com um campo que não aparece na listagem retorne 422, para perceber o erro.
38. Como admin, quero que `role_ids` com alguma role inexistente retorne 404 `Role not found` sem alterar nada, para não perder as roles do usuário.

### Desenvolvedor

21. Como desenvolvedor, quero cada feature em um único diretório, para achar e mudar o código com facilidade.
22. Como desenvolvedor, quero routers só com HTTP e regras de negócio em services, para testá-las sem HTTP.
23. Como desenvolvedor, quero declarar autenticação e admin de forma explícita na rota, para ver o acesso exigido.
24. Como desenvolvedor, quero uma função que monte o app sem subir o servidor, para reaproveitá-la nos testes.
25. Como desenvolvedor, quero que o app abra e feche as conexões no `lifespan`, para não deixar conexões abertas.
26. Como desenvolvedor, quero a mesma configuração do ORM no app e na CLI, para que não divirjam.
27. Como desenvolvedor, quero criar e aplicar migrations pela CLI, para versionar o schema.
28. Como desenvolvedor, quero uma migration inicial com o schema oficial e instruções para bancos existentes, para adotá-la sem perder dados.
29. Como desenvolvedor, quero que user e role registrem `created_at` e `updated_at`, para saber quando mudaram.
30. Como desenvolvedor, quero um comando que crie o admin inicial a partir do ambiente, para usar a API num banco novo.
31. Como pesquisador, quero que o seed do k6 rode sem alteração no schema oficial, para usar a mesma massa nas duas APIs.

### Testes

32. Como desenvolvedor, quero rodar `pytest` e cobrir todos os contratos acima, para refatorar com segurança.
33. Como desenvolvedor, quero um Postgres de teste separado e dados limpos entre os testes, para que sejam independentes.
34. Como desenvolvedor, quero helpers para criar usuários e emitir tokens, para ter testes curtos.
35. Como desenvolvedor, quero testes dos services contra o banco de teste, para validar as regras sem HTTP.

## Implementation Decisions

- **Contratos:** rotas, parâmetros, payloads, status e mensagens ficam como hoje. As únicas mudanças são:
  - `results` vira `result`;
  - os totais respeitam os filtros;
  - as entradas inválidas do ticket 03e respondem 401, 404 ou 422.
- **Schema:** mesmas tabelas, tamanhos, índices e unicidades. A coluna do pivot passa a ser `role_id`, e a senha é `text`. Os timestamps são a única adição e entram por migration própria, com default no banco, porque o seed do k6 não os informa.
- **UserService:** listar, criar, buscar, atualizar e remover. Criar e atualizar sincronizam as roles na mesma transação.
- **RoleService:** listar, criar, buscar, atualizar e remover, com verificação de nome único.
- **AuthService:** autenticar, emitir o token (HS512, `sub`, 1 dia) e carregar o usuário autenticado com as roles ativas.
- **Dependências de auth:** usuário autenticado e exigência de admin, usadas pelos routers com `Depends`.
- **Senhas:** um único ponto gera e verifica hashes em threads, com no máximo 4 simultâneos.
- **Admin inicial:** comando idempotente que lê `ADMIN_EMAIL` e `ADMIN_PASSWORD`. As variáveis só são obrigatórias para esse comando.
- **Ordem:** testes, correções, estrutura base, módulos e banco, complementos e limpeza.

## Testing Decisions

- **Um bom teste** verifica só o comportamento externo: a resposta HTTP, ou o retorno e os erros de um service, e o estado final no banco. Não há mocks do ORM.
- **Pontos de teste:** HTTP e services, como definido no `CLAUDE.md`.
- **Testes HTTP:** são escritos sobre o código atual. Só os tickets de correção podem editá-los, e só nas asserções do defeito corrigido. Durante a refatoração, precisar editar um teste indica contrato quebrado. A única exceção são as linhas de `import`, nos tickets 06, 07, 08 e 11, quando o código importado muda de lugar.
- **Testes de services:** são escritos junto com a extração de cada service.
- **Isolamento:** o schema é recriado por execução, os dados são limpos entre os testes, e a suíte se recusa a rodar num banco que não seja de teste.
- **Referência:** não há testes neste projeto. A suíte do `node-app` serve de modelo.

## Out of Scope

- Igualar outras diferenças em relação ao `node-app`: `ordering` e `ording`, o corpo do 401 sem token (`detail` aqui, `message` lá), a pontuação das mensagens e a ordem das checagens no login (aqui, inativo vem antes da senha).
- Tratar espaços em nomes, maiúsculas no e-mail, valores de `page` e `size` muito grandes e o caractere nulo em textos.
- Tratar roles com `description` nula gravadas direto no banco: a coluna aceita `null`, mas a resposta não. Pela API, isso deixa de ser possível com o ticket 03e.
- Refresh token, permissões por role, troca de senha e soft delete.
- CI, Dockerfile da aplicação, lint e formatação.

## Further Notes

- `zeus_authority.sql`, na pasta compartilhada `migrations`, define a senha como `bytea`, e `backup.sql`, na pasta `shell`, usa `roles_id`. Os dois ficam fora deste repositório e precisam ser alinhados ao schema oficial.
- Rodadas de carga do Python anteriores à mudança do Argon2 precisam ser refeitas.
- Não existe `GLOSSARY.md`. Os termos seguem o código: user, role, admin, user principal.
