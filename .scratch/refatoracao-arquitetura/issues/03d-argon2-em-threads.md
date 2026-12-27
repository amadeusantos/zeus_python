# 03d: Argon2 fora do event loop

**What to build:** a API continua atendendo outras requisições enquanto gera ou verifica senhas. Spec: `../spec.md`, user stories 20.

**Blocked by:** 02: Contratos de `/users`

**Status:** ready-for-agent

- [ ] Gerar e verificar o hash roda em threads, em um único ponto do código usado pelo login e pela criação de usuário
- [ ] No máximo 4 hashes rodam ao mesmo tempo, com um limite próprio que não afeta outras tarefas em thread
- [ ] Os parâmetros do Argon2 não mudam, e os hashes existentes continuam válidos
- [ ] Um teste mostra que o event loop segue respondendo durante os hashes, sem depender de tempos apertados
- [ ] Todos os testes de contrato passam sem edição
