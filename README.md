# python-app

API de usuários, roles e autenticação (FastAPI + Tortoise ORM).

## Testes

Os testes rodam contra um Postgres próprio (`db-test`, porta 5434), separado do banco de desenvolvimento. O banco é descartável: os dados ficam em memória.

```bash
python -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
docker compose up -d --wait db-test
.venv/bin/pytest
docker compose down   # opcional
```

Não é preciso configurar o `.env`: a suíte define as próprias variáveis. Para usar outro Postgres de teste, defina `TEST_DATABASE_URL`.

**A cada execução o schema `public` é apagado e recriado.** Por isso a suíte se recusa a rodar se o nome do banco não terminar em `_test`.

## Bancos existentes: coluna `user_roles.roles_id`

O schema oficial é `user_roles(users_id, role_id)`. Bancos criados por versões anteriores têm a coluna `roles_id`, e a API não funciona com eles até a coluna ser renomeada. A renomeação preserva os dados, os índices e as chaves estrangeiras.

Pare a API, faça um backup e rode:

```bash
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -c "ALTER TABLE user_roles RENAME COLUMN roles_id TO role_id;"
```

Para conferir, `psql "$DATABASE_URL" -c '\d user_roles'` deve listar `users_id` e `role_id`. O comando falha, sem alterar nada, se a coluna `roles_id` não existir.
