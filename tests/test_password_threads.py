import secrets
import threading

import anyio
import pytest
from anyio import to_thread
from argon2 import PasswordHasher, extract_parameters

from src.modules.auth.password import hash_limiter
from src.modules.user.models import User
from tests.helpers import DEFAULT_PASSWORD, bearer, create_admin_with_token, create_user, login

pytestmark = pytest.mark.anyio

# Só estoura se algo estiver quebrado: impede que uma falha trave a suíte.
DEADLINE = 10


class HashGate:
    """Segura o trabalho do Argon2 até o teste liberar, contando os hashes em andamento."""

    def __init__(self, monkeypatch):
        self.running = 0
        self.peak = 0
        self.timed_out = False
        self.started = threading.Event()
        self._open = threading.Event()
        self._lock = threading.Lock()
        for name in ("hash", "verify"):
            monkeypatch.setattr(PasswordHasher, name, self._gated(getattr(PasswordHasher, name)))

    def _gated(self, work):
        def gated(hasher, *args, **kwargs):
            with self._lock:
                self.running += 1
                self.peak = max(self.peak, self.running)
            self.started.set()
            try:
                if not self._open.wait(DEADLINE):
                    # O próprio hash está impedindo o teste de avançar.
                    self.timed_out = True
                    self._open.set()
                return work(hasher, *args, **kwargs)
            finally:
                with self._lock:
                    self.running -= 1

        return gated

    def open(self):
        self._open.set()


def new_user(email):
    return {"full_name": "Jane Doe", "email": email, "password": DEFAULT_PASSWORD}


async def assert_health_answers_during_a_hash(client, gate, send_request):
    responses = []

    async def hashing_request():
        responses.append(await send_request())

    async with anyio.create_task_group() as task_group:
        task_group.start_soon(hashing_request)
        try:
            assert await to_thread.run_sync(gate.started.wait, DEADLINE)
            health = await client.get("/health")

            assert health.status_code == 200
            assert not gate.timed_out, "the hash blocked the event loop"
            assert gate.running == 1
        finally:
            gate.open()

    return responses[0]


async def test_answers_other_requests_while_a_login_verifies_the_password(client, monkeypatch):
    user = await create_user()
    gate = HashGate(monkeypatch)

    response = await assert_health_answers_during_a_hash(
        client,
        gate,
        lambda: client.post("/auth/authenticate", json={"email": user.email, "password": user.password}),
    )

    assert response.status_code == 200


async def test_answers_other_requests_while_a_user_creation_hashes_the_password(client, monkeypatch):
    _, token = await create_admin_with_token(client)
    gate = HashGate(monkeypatch)

    response = await assert_health_answers_during_a_hash(
        client,
        gate,
        lambda: client.post("/users", json=new_user("jane@example.com"), headers=bearer(token)),
    )

    assert response.status_code == 201


async def wait_until(condition):
    with anyio.fail_after(DEADLINE):
        while not condition():
            await anyio.sleep(0.01)


async def test_runs_at_most_four_hashes_at_once_without_using_the_shared_thread_limit(client, monkeypatch):
    user = await create_user()
    _, token = await create_admin_with_token(client)
    gate = HashGate(monkeypatch)
    statuses = []

    async def login_request():
        response = await client.post("/auth/authenticate", json={"email": user.email, "password": user.password})
        statuses.append(response.status_code)

    async def creation_request(email):
        response = await client.post("/users", json=new_user(email), headers=bearer(token))
        statuses.append(response.status_code)

    async with anyio.create_task_group() as task_group:
        for number in range(5):
            task_group.start_soon(login_request)
            task_group.start_soon(creation_request, f"jane{number}@example.com")
        try:
            # Só decide depois que as 10 requisições chegaram ao hash: rodando ou na fila.
            await wait_until(lambda: gate.running + hash_limiter.statistics().tasks_waiting == 10)
            assert gate.running == 4
            assert to_thread.current_default_thread_limiter().borrowed_tokens == 0
        finally:
            gate.open()

    assert gate.peak == 4
    assert sorted(statuses) == [200] * 5 + [201] * 5


async def test_accepts_a_hash_generated_directly_by_argon2(client):
    # É como os hashes já gravados foram gerados: fora do ponto único e com os parâmetros atuais.
    user = await create_user()
    await User.filter(id=user.id).update(password=PasswordHasher(salt_len=16).hash(user.password))

    assert await login(client, user.email, user.password)


async def test_keeps_the_argon2_parameters_for_new_hashes(client):
    _, token = await create_admin_with_token(client)

    response = await client.post("/users", json=new_user("jane@example.com"), headers=bearer(token))

    stored = (await User.get(id=response.json()["id"])).password
    parameters = extract_parameters(stored)
    assert stored.startswith("$argon2id$v=19$m=65536,t=3,p=4$")
    assert (parameters.salt_len, parameters.hash_len) == (16, 32)


async def test_returns_401_when_the_stored_hash_is_not_a_valid_argon2_hash(client):
    user = await create_user()
    await User.filter(id=user.id).update(password=secrets.token_urlsafe(24))

    response = await client.post("/auth/authenticate", json={"email": user.email, "password": user.password})

    assert response.status_code == 401
    assert response.json() == {"message": "Invalid email or password"}
