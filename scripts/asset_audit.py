"""Read the released scene's external data dependencies and inspect native rig identities."""
from collections import Counter
from pathlib import Path
import json
import bpy

root=Path(__file__).resolve().parents[1]
parts=[o for o in bpy.context.scene.objects if o.get("part_id")]
textures=[(m.name,n.name) for m in bpy.data.materials if m.node_tree
          for n in m.node_tree.nodes if n.type=="TEX_IMAGE"]
report={"external_libraries":[lib.filepath for lib in bpy.data.libraries],
        "external_images":[im.filepath for im in bpy.data.images if im.source=="FILE" and im.filepath],
        "image_texture_nodes":textures,
        "text_objects":[o.name for o in bpy.context.scene.objects if o.type=="FONT"],
        "geometry_types":dict(Counter(o.type for o in parts)),
        "objects_with_missing_part_metadata":[o.name for o in parts if any(k not in o for k in ("grp","lift","seed","onpath","pathpos"))]}
report["passed"]=not any(report[k] for k in ("external_libraries","external_images","image_texture_nodes","text_objects","objects_with_missing_part_metadata"))
(root/"board/asset-audit.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
print(json.dumps(report))
