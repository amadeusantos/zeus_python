# 01: Ambiente de testes e contratos de `/health` e `/auth`

**What to build:** o desenvolvedor roda `pytest` e uma suíte HTTP executa contra um Postgres de teste separado, fixando os contratos de `/health` e `/auth` sobre o código atual, sem refatorá-lo. Spec: `../spec.md`, user stories 1 a 7, 19, 32 a 34.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [ ] O docker-compose deste projeto tem um Postgres de teste, separado do banco de desenvolvimento e sem conflito de porta com os serviços do `node-app` (5432 e 5433)
- [ ] pytest e as dependências de teste estão no requirements de desenvolvimento, e o README ou o `CLAUDE.md` diz como rodar a suíte
- [ ] O schema é recriado uma vez por execução, e os dados são limpos entre os testes
- [ ] A suíte se recusa a rodar se o banco configurado não for de teste
- [ ] Há helpers para criar um admin e um usuário comum e obter o token de cada um
- [ ] Testes de `GET /health` e de `POST /auth/authenticate`: sucesso (`token_type` `bearer`, `expires_in` 86400), e-mail inexistente e senha errada (401 com a mesma mensagem) e usuário inativo (403)
- [ ] Testes de `GET /auth/authenticated`: sucesso só com roles ativas, sem token (401 com o corpo atual), token inválido, token expirado e usuário inativado ou removido depois de receber o token
- [ ] Nenhum comportamento de produção mudou
