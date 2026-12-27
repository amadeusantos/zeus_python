# ADR-0001: Arquitetura modular por feature (FastAPI + Tortoise ORM)

- **Status:** aceito
- **Data:** 2026-12-27

## Contexto

O código atual separa `src/api/` (rotas, schemas, validações) de `src/infrastructure/` (models), com regras de negócio dentro dos handlers. Não há migrations utilizáveis nem testes. Decidimos não nos prender à estrutura atual e adotar o padrão mais comum para FastAPI + Tortoise ORM.

Este projeto é comparado com o `node-app` (Fastify + MikroORM) em testes de carga no TCC. Por isso as duas APIs usam a mesma divisão em módulos e o mesmo schema de banco, cada uma com o padrão idiomático da sua stack.

## Decisão

### Estrutura

```
src/
├── main.py            # create_app(): lifespan, routers e exception handlers
├── config.py          # env validado com pydantic-settings
├── database.py        # TORTOISE_ORM (usado pelo app e pela CLI) e RegisterTortoise
├── create_admin.py    # comando que cria o admin inicial
├── common/            # exceptions.py, schemas.py, pagination.py
├── modules/
│   ├── user/          # models | schemas | service | router | exceptions
│   ├── role/
│   └── auth/          # sem models: schemas | service | router | exceptions | dependencies | password
└── migrations/
tests/
```

### Camadas: router e service

- **`router.py`**: só HTTP. Valida a entrada com Pydantic, declara autenticação e admin com `Depends`, chama o service e define a resposta. Não acessa models.
- **`service.py`**: regras de negócio, consultas e transações (`in_transaction`). Não conhece `Request` nem `Response`, para poder ser testado sem HTTP.
- **Sem camada de repositório**: o Tortoise é Active Record, e o próprio model já expõe as consultas. O service usa o model diretamente. A paginação genérica fica em `common/pagination.py`.

### Acesso ao banco

- `RegisterTortoise` é usado no `lifespan`, que abre e fecha as conexões. A configuração `TORTOISE_ORM` é a mesma para o app e para a CLI.
- O schema muda só por **migrations nativas do Tortoise** (`tortoise makemigrations` e `tortoise migrate`), sem Aerich.
- O schema oficial usa `user_roles(users_id, role_id)` e `users.password` como `text`.

### Erros

- `CoreException(status_code, message)` fica em `common/exceptions.py`, e cada módulo tem as suas exceções. Um único handler as traduz para `{ "message": ... }`.

### Argon2 fora do event loop

- Gerar e verificar o hash é trabalho de CPU e hoje bloqueia o event loop. Passa a rodar em threads (`anyio.to_thread.run_sync`).
- A concorrência é limitada a **4** hashes simultâneos, com um `CapacityLimiter` próprio. Cada hash usa 64 MiB, e o limite padrão do anyio (40 threads) poderia reservar cerca de 2,5 GiB, acima do 1 GiB da t3.micro. O valor 4 é também o tamanho padrão do threadpool do libuv, usado pelo Node.
- Os parâmetros do hash não mudam.

### Testes

- pytest com httpx (`ASGITransport`), sobre o app retornado por `create_app()`.
- Rodam contra um **Postgres de teste definido no `docker-compose.yml`**, separado do banco de desenvolvimento.

## Divergências na implementação

- `src/create_admin.py` não estava previsto. É a entrada de linha de comando do admin inicial (`python -m src.create_admin`) e usa o `UserService`.
- `UserPrincipal` e as exceções de token inválido e de acesso proibido ficam em `modules/auth/`, não em `common/`.
- Nem todo erro passa pelo `CoreException` e tem o corpo `{ "message": ... }`. O 422 de validação é o padrão do FastAPI, o 401 sem `Authorization: Bearer` vem do `HTTPBearer`, e `DoesNotExist` (404) e `IntegrityError` (422) usam os handlers do Tortoise. Todos respondem com `detail`.

## Consequências

- Cada feature fica em um único diretório, e as regras de negócio podem ser testadas sem HTTP.
- Há menos camadas que no `node-app`. A diferença é proposital: repositórios são idiomáticos no MikroORM, não no Tortoise.
- Mudar a execução do Argon2 altera o desempenho do login. Resultados de carga do Python obtidos antes não são comparáveis com os novos.
- Bancos criados com `user_roles.roles_id` precisam renomear a coluna.
- Alternativas descartadas: camada de repositório (só repassaria chamadas ao model), Aerich (o Tortoise 1.x já tem migrations) e organização por tipo de arquivo (`routers/`, `models/`), que espalha cada feature.
