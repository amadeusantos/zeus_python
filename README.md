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
