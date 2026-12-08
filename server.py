"""Servidor MCP para agentes lerem e editarem codigo em UMA pasta do workspace."""
import base64
import os
import posixpath

from databricks.sdk import WorkspaceClient
from databricks.sdk.errors import NotFound, ResourceDoesNotExist
from databricks.sdk.service.workspace import ExportFormat, ImportFormat, ObjectType
from mcp.server.fastmcp import FastMCP


def _clean(path: str) -> str:
    path = posixpath.normpath(path)
    return path.removeprefix("/Workspace") if path.startswith("/Workspace/") else path


ROOT = _clean(os.environ["ROOT_DIR"])
if ROOT.count("/") < 2:
    raise SystemExit("ROOT_DIR deve ser uma pasta especifica, ex.: /Users/voce@empresa.com/projeto")

mcp = FastMCP(
    "workspace-files",
    host="0.0.0.0",
    port=int(os.environ.get("DATABRICKS_APP_PORT", "8000")),
    stateless_http=True,
)
_client = None


def _ws() -> WorkspaceClient:
    global _client
    if _client is None:
        _client = WorkspaceClient()
    return _client


def _resolve(path: str) -> str:
    """Converte um caminho relativo em absoluto e bloqueia saidas da pasta ROOT."""
    full = _clean(posixpath.join(ROOT, path))
    if full != ROOT and not full.startswith(ROOT + "/"):
        raise ValueError(f"Caminho fora da pasta permitida: {path}")
    return full


def _status(full: str):
    try:
        return _ws().workspace.get_status(full)
    except (NotFound, ResourceDoesNotExist):
        return None


def _read(full: str) -> str:
    info = _ws().workspace.get_status(full)
    fmt = ExportFormat.SOURCE if info.object_type == ObjectType.NOTEBOOK else ExportFormat.AUTO
    data = _ws().workspace.export(full, format=fmt)
    return base64.b64decode(data.content or "").decode("utf-8")


def _write(full: str, content: str) -> None:
    info = _status(full)
    encoded = base64.b64encode(content.encode("utf-8")).decode("ascii")
    if info and info.object_type == ObjectType.NOTEBOOK:
        _ws().workspace.import_(
            full, content=encoded, format=ImportFormat.SOURCE,
            language=info.language, overwrite=True,
        )
        return
    if info and info.object_type != ObjectType.FILE:
        raise ValueError("O caminho nao e um arquivo nem um notebook")
    _ws().workspace.mkdirs(posixpath.dirname(full))
    _ws().workspace.import_(full, content=encoded, format=ImportFormat.RAW, overwrite=True)


@mcp.tool()
def list_files(path: str = ".") -> list[dict]:
    """Lista arquivos, notebooks e subpastas. Caminhos relativos a pasta do projeto."""
    return [
        {"path": posixpath.relpath(_clean(o.path), ROOT), "type": o.object_type.value}
        for o in _ws().workspace.list(_resolve(path))
    ]


@mcp.tool()
def read_file(path: str) -> str:
    """Le o codigo-fonte de um arquivo ou notebook."""
    return _read(_resolve(path))


@mcp.tool()
def edit_file(path: str, old_text: str, new_text: str) -> str:
    """Troca um trecho exato e unico de um arquivo ou notebook. Prefira a write_file."""
    full = _resolve(path)
    content = _read(full)
    found = content.count(old_text) if old_text else 0
    if found != 1:
        raise ValueError(f"old_text deve aparecer exatamente 1 vez (apareceu {found})")
    _write(full, content.replace(old_text, new_text))
    return f"Editado: {path}"


@mcp.tool()
def write_file(path: str, content: str) -> str:
    """Cria um arquivo ou substitui TODO o conteudo de um arquivo ou notebook."""
    _write(_resolve(path), content)
    return f"Gravado: {path}"


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
