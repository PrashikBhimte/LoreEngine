"""Package generated meshes through the normal prefab provenance pipeline."""

from pathlib import Path
from tempfile import TemporaryDirectory

from loreengine.assets.prefab_package import MANIFEST, export_prefab, import_prefab
from loreengine.assets.project import Project, Provenance
from loreengine.intelligence.asset_proposal import PropPart, prop_scene
from loreengine.intelligence.ollama import MODEL
from loreengine.intelligence.prop_mesh import write_model
from loreengine.runtime.components import LodModels, ModelAsset, StaticCollision
from loreengine.runtime.scene import Scene


def add_prop(project, draft, finish):
    origin = Provenance("Project author", f"Local Ollama ({MODEL}) and LoreEngine procedural geometry",
                        "Project terms", "Author approved this generated prop for this project.", reusable=True)
    source = prop_scene(draft)
    proxy = source.component(source.entities()[0].id, StaticCollision)
    scene = Scene()
    root = scene.create(draft.name)
    scene.add_component(root.id, proxy)
    lower = PropPart(proxy.center, proxy.size, draft.parts[0].color)
    with TemporaryDirectory(dir=project.root, prefix=".prop-") as temporary:
        work = Path(temporary)
        staged = Project.create(work / "staged", scene)
        high_path = write_model(work / "high", "body", draft.parts, finish=finish)
        high = staged.import_asset(high_path, origin)
        scene.add_component(root.id, ModelAsset(high.id))
        if len(draft.parts) > 1:
            low = staged.import_asset(write_model(work / "low", "silhouette", (lower,), finish=finish), origin)
            scene.add_component(root.id, LodModels((low.id,), (18,)))
        prefab = staged.add_prefab(draft.name, scene, origin)
        package = export_prefab(staged, prefab.id, work / "package")
        return import_prefab(project, package / MANIFEST)[0]
