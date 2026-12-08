# mcp-workspace-files

Servidor MCP, hospedado no Databricks Apps, para agentes de IA lerem e editarem código em **uma pasta** do workspace.

| Ferramenta | O que faz |
| --- | --- |
| `list_files` | Lista arquivos, notebooks e subpastas |
| `read_file` | Lê o código de um arquivo ou notebook |
| `edit_file` | Troca um trecho exato e único |
| `write_file` | Cria ou substitui um arquivo |

## Pré-requisitos

- Databricks CLI instalada e autenticada (`databricks auth login --host https://SEU-WORKSPACE`)
- Databricks Apps habilitado no workspace

## Deploy

1. Em `app.yaml`, troque `ROOT_DIR` pela pasta que os agentes podem editar. Comece com uma cópia de teste.
2. Na raiz do repositório:

```bash
databricks apps create mcp-workspace-files
databricks sync . /Workspace/Users/SEU_EMAIL/mcp-workspace-files
databricks apps deploy mcp-workspace-files --source-code-path /Workspace/Users/SEU_EMAIL/mcp-workspace-files
```

3. Compartilhe a pasta do `ROOT_DIR` com o service principal do app, com permissão **Can Edit**.

## Conexão dos agentes

- URL: `https://<app-hostname>/mcp`
- O agente precisa de **CAN USE** no app e de um token **OAuth** (PAT não funciona).
- Para testar: `databricks auth token`

## Segurança

- Quem tem CAN USE no app edita a pasta com a permissão do app.
- Mantenha o código do servidor fora da pasta do `ROOT_DIR`.
- Versione a pasta com Git para poder desfazer alterações dos agentes.

## Testes

Usam um workspace simulado, sem acessar o Databricks.

```bash
pip install -r requirements-dev.txt
pytest
```
