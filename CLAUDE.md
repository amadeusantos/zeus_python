## Agent skills

### Issue tracker

Issues and specs live as local markdown files under `.scratch/<feature-slug>/`. See `docs/agents/issue-tracker.md`.

### Domain docs

Single-context: one `GLOSSARY.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.

## Como trabalhar nas issues

- **Commits sem assinatura:** não adicione `Co-Authored-By`, "Generated with Claude Code" nem nenhuma outra linha de atribuição em commits ou PRs.
- **Pergunte em vez de assumir:** se uma decisão não estiver no ticket, na spec ou nos ADRs, pergunte antes de implementar.
- **Um branch por issue:** antes de começar um ticket, crie um branch chamado `issue/<NN>-<slug>`, por exemplo `issue/01-ambiente-de-testes-e-contratos-auth`.
- **Modelo por fase:** o Opus faz o planejamento (`/to-spec`, `/to-tickets`, ADRs) e a revisão (`/code-review`); o Sonnet faz a implementação (`/implement`, `/tdd`). Se o modelo da sessão não for o da fase, avise o usuário antes de começar.
- **Orquestração:** a sessão Opus coordena o trabalho e não implementa. Cada issue é feita por um subagent com `model: sonnet`, seguindo as dependências (*Blocked by*) dos tickets. Issues sem dependência entre si rodam em paralelo, cada uma num worktree isolado.
  - **Branch base:** a issue sai do `main` se o que a bloqueia já estiver integrado. Se ainda não estiver, ela sai do branch da issue que a bloqueia.
  - **Subagent:** lê este arquivo, o ticket, a spec e os ADRs; cria o branch; implementa com `tdd` nos pontos de teste combinados na spec (HTTP e services); faz o commit sem assinatura; **não faz push**. Se uma decisão não estiver coberta, ele para e devolve a pergunta ao orquestrador, que a repassa ao usuário.
  - **Revisão:** o orquestrador revisa o diff (`/code-review`) e confere os critérios de aceite do ticket e os testes. Correções voltam para o mesmo subagent ou para um novo. Depois de aprovada, a issue tem o `Status:` atualizado para `done` no ticket e o branch é enviado (push).
  - **Integração:** o usuário abre e faz o merge dos PRs no GitHub, na ordem das dependências. O orquestrador para **ao fim de cada fase**: (1) 01 a 03, testes de contrato; (2) 04, estrutura base; (3) 05 a 08, módulos e banco; (4) 09 a 11, complementos e limpeza. Também para sempre que surgir uma dúvida ou uma falha.
- **Tamanho de commit:** no máximo cerca de 800 linhas alteradas por commit. Se passar disso, divida em commits menores e coerentes. Arquivos gerados (migrations geradas, `dist/`) e lockfiles (`package-lock.json`, `skills-lock.json`) não entram nessa conta.
