"""Inspect and compile source without executing project code."""

import ast
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from types import CodeType

from .api import Exposed


@dataclass(frozen=True, slots=True)
class ScriptSource:
    relative: str
    path: Path
    text: str
    code: CodeType
    digest: str
    properties: dict[str, Exposed]


def describe_source(text):
    """Read literal exposed() declarations in class Script with the AST."""
    tree = ast.parse(text)
    properties = {}
    for node in tree.body:
        if not isinstance(node, ast.ClassDef) or node.name != "Script":
            continue
        for statement in node.body:
            if isinstance(statement, ast.Assign) and len(statement.targets) == 1:
                name, value = statement.targets[0], statement.value
            elif isinstance(statement, ast.AnnAssign):
                name, value = statement.target, statement.value
            else:
                continue
            if (not isinstance(name, ast.Name) or not isinstance(value, ast.Call)
                    or not isinstance(value.func, ast.Name) or value.func.id != "exposed"):
                continue
            try:
                args = [ast.literal_eval(argument) for argument in value.args]
                kwargs = {key.arg: ast.literal_eval(key.value) for key in value.keywords}
                properties[name.id] = Exposed(*args, **kwargs)
            except (ValueError, TypeError) as exc:
                raise ValueError(f"line {value.lineno}: invalid exposed property {name.id}: {exc}") from exc
    return properties


def read_source(project, relative):
    if not relative.startswith("scripts/") or not relative.endswith(".py"):
        raise ValueError("script must be a .py file under scripts/")
    path = project.resolve(relative)
    raw = path.read_bytes()
    text = raw.decode("utf-8-sig")
    code = compile(text, str(path), "exec", dont_inherit=True)
    return ScriptSource(relative, path, text, code, sha256(raw).hexdigest(), describe_source(text))
