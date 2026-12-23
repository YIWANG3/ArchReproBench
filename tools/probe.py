"""Make a disposable organizer fixture. No contender, no score."""
from pathlib import Path
from mathutils import Vector
import bpy
w=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(w.parent/'inputs/03/starter.blend'),load_ui=False,use_scripts=False)
sc=bpy.context.scene
cam=bpy.data.objects.new('Camera',bpy.data.cameras.new('Lens'))
sc.collection.objects.link(cam)
sc.camera=cam
cam.location=(0,-40,2.4)
cam.rotation_euler=(Vector((0,4,7))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.lens=25
sc.world=bpy.data.worlds.new('Sky')
sc.world.color=(.67,.75,.94)
sun=bpy.data.objects.new('Sun',bpy.data.lights.new('Sun','SUN'))
sc.collection.objects.link(sun)
sun.data.energy=3.4
sun.rotation_euler=(.95,-.64,.4)
for j,ob in enumerate(sc.objects):
    if ob.type=='MESH':
        mat=bpy.data.materials.new('Surface')
        mat.diffuse_color=(.51,.38,.25,1) if j else (.37,.37,.37,1)
        ob.data.materials.append(mat)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(w.parent/'demo/probe.blend'),compress=True)
