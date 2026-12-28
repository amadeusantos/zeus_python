# python-app

API de usuários, roles e autenticação (FastAPI + Tortoise ORM).

## Servidor

A API é o `app` de `src/main.py`. Rode os comandos na raiz do projeto.

Ela lê do ambiente, ou do `.env` (modelo em `.env.example`):

| Variável | Obrigatória | Padrão |
| --- | --- | --- |
| `DATABASE_URL` | sim | |
| `SECRET_KEY` | sim | |
| `DATABASE_POOL_SIZE` (conexões por processo) | não | 5 |
| `ARGON2_SALT_LENGTH` | não | 16 |

A API não cria nem altera tabelas ao subir: antes, crie ou atualize o schema com as [migrations](#migrations).

Desenvolvimento, com recarga a cada mudança (usa o `requirements-dev.txt`):

```bash
.venv/bin/uvicorn src.main:app --reload
```

Produção:

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn src.main:app --host 0.0.0.0 --port 8000
```

`GET /health` responde `{"status":"ok"}` sem acessar o banco.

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

**A cada execução o schema `public` é apagado e recriado pelas migrations.** Por isso a suíte se recusa a rodar se o nome do banco não terminar em `_test`.

Os testes das migrations também criam e removem um banco `<nome>_migrations_test` no mesmo servidor (por exemplo, `auth_db_migrations_test`), então o usuário precisa poder criar bancos.

## Vulnerabilidades nas dependências

Para procurar vulnerabilidades conhecidas nas versões fixadas, use o [`pip-audit`](https://pypi.org/project/pip-audit/). Ele não é dependência do projeto: instale-o num ambiente à parte, fora do repositório. Na raiz do projeto, com acesso à internet:

```bash
auditoria="$(mktemp -d)"
python -m venv "$auditoria"
"$auditoria/bin/pip" install pip-audit
"$auditoria/bin/pip-audit" -r requirements.txt
"$auditoria/bin/pip-audit" -r requirements-dev.txt
"$auditoria/bin/pip-audit" -r requirements.txt --vulnerability-service osv
"$auditoria/bin/pip-audit" -r requirements-dev.txt --vulnerability-service osv
rm -rf "$auditoria"
```

Sem `--vulnerability-service`, a consulta é na base do PyPI; com `osv`, na base OSV.

## Migrations

O schema é versionado pelas migrations nativas do Tortoise, em `src/migrations/`. Elas **não rodam sozinhas**: aplicá-las é um comando explícito.

Rode os comandos na raiz do projeto. Eles usam a mesma configuração da API, então `DATABASE_URL` e `SECRET_KEY` precisam estar no ambiente ou no `.env`. Confira para qual banco `DATABASE_URL` aponta antes de rodar.

| Para | Comando |
| --- | --- |
| Criar uma migration a partir das mudanças nos models | `.venv/bin/tortoise -c src.database.TORTOISE_ORM makemigrations` |
| Aplicar as pendentes | `.venv/bin/tortoise -c src.database.TORTOISE_ORM migrate` |
| Ver o que falta aplicar, sem aplicar | `.venv/bin/tortoise -c src.database.TORTOISE_ORM migrate --dry-run` |
| Listar as aplicadas no banco | `.venv/bin/tortoise -c src.database.TORTOISE_ORM history` |
| Listar a última de cada app no código | `.venv/bin/tortoise -c src.database.TORTOISE_ORM heads` |
| Ver o SQL de uma migration | `.venv/bin/tortoise -c src.database.TORTOISE_ORM sqlmigrate models 0001_initial` |
| Desfazer as posteriores a uma migration, que continua aplicada | `.venv/bin/tortoise -c src.database.TORTOISE_ORM downgrade models 0001_initial` |
| Desfazer todas | `.venv/bin/tortoise -c src.database.TORTOISE_ORM downgrade models` |

`models` é o nome do app no `TORTOISE_ORM`. `makemigrations` aceita `-n <nome>` para nomear o arquivo, que deve ser revisado e versionado junto com a mudança do model.

**Desfazer apaga dados:** `downgrade models` remove as tabelas `users`, `roles` e `user_roles` com tudo o que há nelas, e `downgrade models 0001_initial` remove `created_at` e `updated_at`, com as datas registradas.

A `0002_timestamps` adiciona essas duas colunas a `users` e `roles`. As linhas que já existem ficam com o momento em que ela é aplicada. As colunas têm default no banco, então quem insere direto nas tabelas não precisa informá-las.

### Banco novo

Crie um banco vazio, aponte `DATABASE_URL` para ele e aplique as migrations:

```bash
createdb -h localhost -U postgres auth_db
.venv/bin/tortoise -c src.database.TORTOISE_ORM migrate
```

#### Admin inicial

As rotas `/users` e `/roles` exigem um admin. Para criar o primeiro, defina as variáveis abaixo no ambiente ou no `.env`, além das que a API usa. Só este comando precisa delas.

| Variável | Conteúdo |
| --- | --- |
| `ADMIN_EMAIL` | e-mail do admin |
| `ADMIN_PASSWORD` | ao menos 8 caracteres, com maiúscula, minúscula, dígito e caractere especial |

Depois das migrations, rode:

```bash
.venv/bin/python -m src.create_admin
```

Com a API no ar, entre com as mesmas credenciais:

```bash
curl -s http://localhost:8000/auth/authenticate -H 'Content-Type: application/json' \
  -d '{"email": "<ADMIN_EMAIL>", "password": "<ADMIN_PASSWORD>"}'
```

Rodar o comando de novo não altera nada: se o e-mail já for de um admin ativo, ele só avisa, e a senha continua a mesma. Se for de um usuário comum ou inativo, o comando falha, sem promovê-lo nem reativá-lo.

### Banco existente

Um banco criado antes das migrations já tem as tabelas, então a migration inicial é só registrada como aplicada (`--fake`), sem rodar SQL. Se você rodar `migrate` sem `--fake` nele, o comando falha com `relation "roles" already exists` e não altera as tabelas nem os dados.

1. Pare a API e faça um backup.

2. Confira as tabelas com `psql "$DATABASE_URL" -c '\d users' -c '\d roles' -c '\d user_roles'`. O `--fake` não confere nada: o schema precisa ser o que `sqlmigrate models 0001_initial` mostra. Em especial, `users.password` precisa ser `text`.

3. Se `user_roles` tiver a coluna `roles_id`, e não `role_id`, renomeie a coluna. A API não funciona sem isso.

   ```bash
   psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -c "ALTER TABLE user_roles RENAME COLUMN roles_id TO role_id;"
   ```

   A renomeação preserva os dados, os índices e as chaves estrangeiras. O índice único e a chave estrangeira do pivot mantêm os nomes antigos, o que não afeta as migrations: nenhuma operação do Tortoise sobre a associação usa esses nomes.

4. Registre a migration inicial. Informe o nome dela: um `--fake` sem alvo marcaria como aplicadas também as migrations seguintes, sem criar o que elas criam.

   ```bash
   .venv/bin/tortoise -c src.database.TORTOISE_ORM migrate models 0001_initial --fake
   ```

5. Aplique as demais e confira:

   ```bash
   .venv/bin/tortoise -c src.database.TORTOISE_ORM migrate
   .venv/bin/tortoise -c src.database.TORTOISE_ORM history
   ```
