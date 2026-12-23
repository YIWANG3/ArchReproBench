"""Blender-side checks for the published starters. Read only, optional comparison root."""
from pathlib import Path
import sys,json
import bpy

ROOT=Path(__file__).resolve().parents[1]
ARGS=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []

def load(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    d=bpy.data
    assert len(d.scenes)==1 and len(d.objects)>0
    assert not any([d.libraries,d.texts,d.lights,d.cameras,d.materials,d.node_groups])
    assert not [im for im in d.images if im.filepath]
    values={}
    for ob in d.objects:
        assert ob.type=='MESH' and not ob.material_slots and not ob.modifiers and not ob.animation_data
        assert len(ob.data.polygons)>0
        values[ob.name]=(tuple(tuple(r) for r in ob.matrix_world),
                         tuple(tuple(v.co) for v in ob.data.vertices),
                         tuple(tuple(p.vertices) for p in ob.data.polygons))
    return values

ids=[int(r["id"]) for r in json.loads((ROOT/"catalog.json").read_text())]
for index in ids:
    path=Path('inputs')/f'{index:02}'/'starter.blend'
    data=load(ROOT/path)
    if ARGS:assert data==load(Path(ARGS[0])/path),path
print(f'Verified {len(ids)} mesh-only Blender starters'+(' and matched transforms, vertices and faces' if ARGS else ''))
