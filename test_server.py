import base64
import os
import sys
import types

import pytest
from databricks.sdk.errors import ResourceDoesNotExist
from databricks.sdk.service.workspace import ImportFormat, Language, ObjectInfo, ObjectType

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["ROOT_DIR"] = "/Workspace/Users/a@b.com/proj"
import server  # noqa: E402

ROOT = "/Users/a@b.com/proj"


class FakeWorkspace:
    def __init__(self):
        self.store = {
            ROOT + "/nb": ("NOTEBOOK", "# Databricks notebook source\nx = 1\n"),
            ROOT + "/a.py": ("FILE", "y = 2\n"),
        }

    def get_status(self, path):
        if path not in self.store:
            raise ResourceDoesNotExist("not found")
        kind = ObjectType(self.store[path][0])
        language = Language.PYTHON if kind == ObjectType.NOTEBOOK else None
        return ObjectInfo(path=path, object_type=kind, language=language)

    def export(self, path, format):
        return types.SimpleNamespace(content=base64.b64encode(self.store[path][1].encode()).decode())

    def import_(self, path, content, format, overwrite, language=None):
        kind = "NOTEBOOK" if format == ImportFormat.SOURCE else "FILE"
        self.store[path] = (kind, base64.b64decode(content).decode())

    def mkdirs(self, path):
        pass

    def list(self, path):
        return [self.get_status(p) for p in self.store]


@pytest.fixture
def ws(monkeypatch):
    fake = FakeWorkspace()
    monkeypatch.setattr(server, "_client", types.SimpleNamespace(workspace=fake))
    return fake


def test_list_files(ws):
    assert {f["path"] for f in server.list_files()} == {"nb", "a.py"}


def test_edit_keeps_notebook_type(ws):
    server.edit_file("nb", "x = 1", "x = 10")
    assert ws.store[ROOT + "/nb"] == ("NOTEBOOK", "# Databricks notebook source\nx = 10\n")


def test_write_new_file(ws):
    server.write_file("new/b.py", "z = 3\n")
    assert server.read_file("new/b.py") == "z = 3\n"


def test_edit_requires_unique_match(ws):
    with pytest.raises(ValueError):
        server.edit_file("a.py", "missing", "x")


@pytest.mark.parametrize("path", ["../x", "/Users/other/x", "../proj_other/x"])
def test_blocks_paths_outside_root(ws, path):
    with pytest.raises(ValueError):
        server.read_file(path)
