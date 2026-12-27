# 10: Admin inicial

**What to build:** num banco novo, o desenvolvedor aplica as migrations, roda um comando e consegue entrar como admin. Spec: `../spec.md`, user stories 30.

**Blocked by:** 05: Migrations e migration inicial; 07: Módulo user

**Status:** ready-for-agent

- [ ] O comando cria um admin ativo com `ADMIN_EMAIL` e `ADMIN_PASSWORD`, usando o mesmo hash do service de usuários
- [ ] As variáveis estão no `.env.example` e só são obrigatórias para esse comando
- [ ] Rodar o comando de novo não duplica o admin, não altera a senha dele nem dá erro
- [ ] Um teste autentica com as credenciais criadas pelo comando
- [ ] Todos os testes de contrato passam sem edição
