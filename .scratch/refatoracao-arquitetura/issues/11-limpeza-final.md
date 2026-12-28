# 11: Limpeza final

**What to build:** não sobra nada da estrutura antiga, e o projeto segue o ADR-0001 de ponta a ponta. Spec: `../spec.md`, user stories 21.

**Blocked by:** 08: Módulo auth; 09: Timestamps em user e role; 10: Admin inicial

**Status:** done

- [x] Os diretórios `api` e `infrastructure` foram removidos, e nada os referencia
- [x] Dependências diretas sem uso foram removidas
- [x] O `mypy` roda sem erros novos em relação ao início da refatoração
- [x] O servidor sobe com o comando documentado e responde em `/health`
- [x] A estrutura bate com o ADR-0001, ou a divergência foi registrada nele
- [x] Todos os testes de contrato e de services passam, sem edição dos testes de contrato, exceto linhas de `import` cujo caminho mudou
