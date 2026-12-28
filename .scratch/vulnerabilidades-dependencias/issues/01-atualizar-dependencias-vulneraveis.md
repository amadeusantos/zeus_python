# 01: Atualizar dependências com vulnerabilidades conhecidas

**What to build:** as versões fixadas em `requirements.txt` e `requirements-dev.txt` deixam de ter vulnerabilidades conhecidas, sem mudar o comportamento da API.

**Blocked by:** nenhum

**Status:** ready-for-agent

## Vulnerabilidades

Levantadas com o `pip-audit` (bases PyPI e OSV) sobre os dois arquivos do `main` (`af25637`), em 2026-12-27:

| Pacote | Arquivo | Atual | Nova | Aviso | Gravidade |
| --- | --- | --- | --- | --- | --- |
| dnspython | `requirements.txt` | 2.9.0 | 2.9.2 | CVE-2026-128089 (GHSA-vvf4-9x63-8xvv) | alta |
| opentelemetry-api | `requirements.txt` | 1.45.1 | 1.45.2 | CVE-2026-126360 (GHSA-mf5v-w3w3-f6cg) | moderada |
| certifi | `requirements-dev.txt` | 2026.7.22 | 2026.10.19 | CVE-2026-144304 (GHSA-6q48-6c7w-9gw2) | crítica |

- **dnspython:** consumo excessivo de memória e CPU ao ler um arquivo de zona DNS malicioso. Vem do `email-validator`, que o Pydantic chama com `check_deliverability=False`, e o projeto não lê arquivos de zona.
- **opentelemetry-api:** negação de serviço ao ler um `traceparent` malicioso com quebra de linha. Vem do `fastapi`. Segundo o aviso, um header HTTP válido não pode conter essa quebra.
- **certifi:** o pacote confia em uma autoridade certificadora com chaves intermediárias comprometidas. Vem do `httpx`, usado só nos testes, em memória. A correção saiu na 2026.10.18, mas o aviso recomenda a 2026.10.19 ou posterior.

Não encontramos um caminho para explorá-las nesta API, mas a atualização é pequena e elimina os avisos.

## Escopo

Só essas três versões mudam. As outras dependências ficam como estão, mesmo com versões mais novas disponíveis: atualizar FastAPI, Starlette, Uvicorn ou uvloop pode mudar o desempenho e, com isso, os testes de carga do TCC.

## Critérios de aceite

- [ ] As três dependências estão nas versões novas, e nenhuma outra versão mudou
- [ ] O `pip-audit` não encontra vulnerabilidades em `requirements.txt` nem em `requirements-dev.txt`
- [ ] Num ambiente novo com cada arquivo, o `pip check` não acusa conflitos
- [ ] Só com `requirements.txt`, o servidor sobe e responde em `/health`
- [ ] Todos os testes passam sem edição, e o OpenAPI continua idêntico
- [ ] O README explica como repetir a verificação com o `pip-audit`, sem incluí-lo nas dependências do projeto
