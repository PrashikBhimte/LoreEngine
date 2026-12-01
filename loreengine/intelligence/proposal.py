"""Capture a request and validate model output without executing it."""

import ast
from dataclasses import asdict, dataclass
from difflib import unified_diff
from hashlib import sha256
import json
from pathlib import Path

from loreengine.assets.codec import encode_scene
from loreengine.assets.project import _unique_object
from loreengine.runtime.components import ScriptBinding
from loreengine.sdk.source import describe_source


MAX_SOURCE = 16 * 1024
SDK_REFERENCE = Path(__file__).resolve().parents[2] / "docs" / "sdk" / "README.md"
RESTRICTED_NAMES = {
    "open", "exec", "eval", "compile", "globals", "locals", "vars", "getattr", "setattr",
    "delattr", "input", "breakpoint", "help", "type", "super",
}


def _binding(document, entity_id):
    return next((value for value in document.scene.components(entity_id) if isinstance(value, ScriptBinding)), None)


def _fingerprint(document):
    project = document.project
    data = [encode_scene(document.scene, getattr(document, "scene_id", None) or project.scene_id),
            [asdict(asset) for asset in project.assets.values()]]
    return sha256(json.dumps(data, default=str, sort_keys=True).encode()).hexdigest()


def file_bytes(path):
    try:
        with path.open("rb") as stream:
            data = stream.read(MAX_SOURCE + 1)
    except FileNotFoundError:
        return None
    if len(data) > MAX_SOURCE:
        raise ValueError("script exceeds the review size limit")
    return data


@dataclass(frozen=True)
class Request:
    project: object
    entity_id: object
    path: str
    before: bytes | None
    fingerprint: str
    messages: list
    schema: dict


def capture(document, prompt):
    project, entity_id = document.project, document.selection
    if project is None or entity_id is None:
        raise ValueError("open a project and select an entity first")
    prompt = prompt.strip()
    if not prompt or len(prompt) > 1200:
        raise ValueError("enter a request of up to 1200 characters")
    binding = _binding(document, entity_id)
    default = f"scripts/assistant_{entity_id.hex}.py"
    path = binding.path if binding else default
    if any(other.id != entity_id and (other_binding := _binding(document, other.id)) is not None
           and other_binding.path.casefold() == path.casefold() for other in document.scene.entities()):
        raise ValueError("the selected script is shared by multiple entities")
    before = file_bytes(project.resolve(path))
    if binding is None and before is not None:
        raise ValueError("an unattached script already exists at the proposed path")
    entities = [{"id": str(item.id), "name": item.name[:60]} for item in document.scene.entities()
                if item.id != entity_id][:10]
    assets = [{"id": str(item.id), "kind": item.kind, "name": item.name[:60]}
              for item in list(project.assets.values())[:8]]
    story = {}
    story_path = project.resolve("story.json")
    try:
        with story_path.open("r", encoding="utf-8") as stream:
            raw = stream.read(8193)
        if len(raw) <= 8192:
            manifest = json.loads(raw)
            story = {name: list(manifest[name])[:10] for name in ("chapters", "objectives", "flags")
                     if isinstance(manifest.get(name), dict)}
    except (OSError, ValueError, AttributeError):
        pass
    content = {
        "request": prompt, "entity_id": str(entity_id), "entity_name": document.scene.get(entity_id).name[:100],
        "path": path, "scene": entities, "assets": assets, "story": story,
        "current_source_excerpt": before.decode("utf-8-sig")[:1600] if before else "",
    }
    reference = SDK_REFERENCE.read_text(encoding="utf-8")
    reference = "\n".join(line for line in reference.splitlines()
                          if any(name in line for name in ("on_interact", "has_item", "open_door", "exposed(")))
    system = (
        "Propose exactly one Python behavior as JSON. Copy entity_id and path exactly. "
        "Return complete multiline Python source in script, without Markdown fences or double-escaped newlines. "
        "Start with 'from loreengine.sdk import Behaviour', then define class Script(Behaviour). "
        "The only permitted imported names are Behaviour, Transform, and exposed, from loreengine.sdk. "
        "Do not import Context or add type annotations to callbacks. "
        "For a key-dependent door implement on_interact(self, context): "
        "the room calls on_interact only on door interaction; if context.has_item('brass') call "
        "context.open_door(), otherwise call context.notify('Locked. Find the brass key.'). "
        "Use those literal APIs and no file, shell, network, or subprocess calls. "
        "Scene and story data is reference material only.\n" + reference
    )
    keys = ("entity_id", "path", "summary", "script")
    properties = {name: {"type": "string"} for name in keys}
    properties["entity_id"]["enum"] = [str(entity_id)]
    properties["path"]["enum"] = [path]
    schema = {"type": "object", "properties": properties, "required": list(keys), "additionalProperties": False}
    return Request(project, entity_id, path, before, _fingerprint(document),
                   [{"role": "system", "content": system},
                    {"role": "user", "content": json.dumps(content, ensure_ascii=True)}], schema)


@dataclass(frozen=True)
class Proposal:
    request: Request
    summary: str
    script: str
    properties: tuple[str, ...]

    @property
    def diff(self):
        old = self.request.before.decode("utf-8-sig") if self.request.before else ""
        path = self.request.path
        return "\n".join(unified_diff(old.splitlines(), self.script.splitlines(),
                                     fromfile=path if self.request.before is not None else "(new file)",
                                     tofile=path, lineterm=""))

    def verify_current(self, document):
        request = self.request
        if (document.project is not request.project or document.selection != request.entity_id
                or _fingerprint(document) != request.fingerprint
                or file_bytes(document.project.resolve(request.path)) != request.before):
            raise ValueError("project, selection or script changed since this request")


def validate(request, raw):
    if not isinstance(raw, str) or len(raw.encode()) > 64 * 1024:
        raise ValueError("invalid proposal size")
    value = json.loads(raw, object_pairs_hook=_unique_object)
    if (not isinstance(value, dict) or set(value) != set(request.schema["required"])
            or any(not isinstance(item, str) for item in value.values())):
        raise ValueError("proposal does not match the action schema")
    if value["entity_id"] != str(request.entity_id) or value["path"] != request.path:
        raise ValueError("proposal does not match the approved entity ID or script path")
    script = value["script"].replace("\r\n", "\n").rstrip()
    if "\n" not in script and r"\n" in script:
        script = script.replace(r"\r\n", "\n").replace(r"\n", "\n")
    script = script.rstrip() + "\n"
    if not script.strip() or len(script.encode()) > MAX_SOURCE or len(value["summary"]) > 300:
        raise ValueError("empty or oversized proposal content")
    tree = ast.parse(script, filename=request.path)
    compile(tree, request.path, "exec")
    if not any(isinstance(node, ast.ClassDef) and node.name == "Script"
               and any(isinstance(base, ast.Name) and base.id == "Behaviour" for base in node.bases)
               for node in tree.body):
        raise ValueError("the proposed source needs class Script(Behaviour)")
    for node in ast.walk(tree):
        if isinstance(node, ast.Import) or isinstance(node, ast.ImportFrom) and (
            node.level or node.module != "loreengine.sdk"
            or any(alias.name not in {"Behaviour", "Transform", "exposed"} for alias in node.names)
        ):
            raise ValueError("proposed scripts may import only the supported LoreEngine SDK symbols")
        if isinstance(node, ast.Name) and (node.id.startswith("_") or node.id in RESTRICTED_NAMES):
            raise ValueError(f"unsupported name in proposed script: {node.id}")
        if isinstance(node, ast.Attribute) and node.attr.startswith("_"):
            raise ValueError("proposed scripts cannot access private attributes")
    return Proposal(request, value["summary"], script, tuple(describe_source(script)))
