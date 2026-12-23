"""Render a single trusted, isolated submission in Blender. Never run on unchecked files on the host."""
from pathlib import Path
from statistics import median
import sys,struct,shutil,hashlib,math,json
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from protocol import ROOT, CATALOG, PHOTOS, VIEWS, judge, resolution

def require(cond,reason):
    if not cond:raise ValueError(reason)

def clean_png(path):
    """Drop text, EXIF, time, and private ancillary chunks before judging."""
    raw=path.read_bytes()
    require(raw.startswith(b'\x89PNG\r\n\x1a\n'),"Expected PNG")
    out=bytearray(raw[:8])
    p=8
    while p<len(raw):
        n=struct.unpack_from(">I",raw,p)[0]
        end=p+12+n
        require(end<=len(raw),"Invalid PNG chunk")
        kind=raw[p+4:p+8]
        if kind in (b'IHDR',b'IDAT',b'IEND',b'sRGB',b'gAMA',b'cHRM',b'iCCP',b'PLTE'):
            out.extend(raw[p:end])
        p=end
    path.write_bytes(out)

def check():
    d=bpy.data
    sc=bpy.context.scene
    require(len(d.scenes)==1 and len(sc.view_layers)==1 and sc.view_layers[0].use,"Need one scene with one enabled view layer")
    require(sc.camera and sc.camera.type=='CAMERA' and sc.camera.data.type=='PERSP',"Need active perspective camera")
    require(not d.libraries and not d.texts,"Linked files and embedded code are not allowed")
    require(not d.actions and not sc.timeline_markers,"Static scene only, no animation or camera markers")
    require(not any(o.type=='LIGHT_PROBE' for o in sc.objects),"Light probes not supported")
    for coll in (d.scenes,d.objects,d.meshes,d.materials,d.cameras,d.lights,d.worlds,d.node_groups,d.curves,d.shape_keys):
        for block in coll:
            for owner in (block,getattr(block,'node_tree',None)):
                if getattr(owner,'animation_data',None):
                    require(not owner.animation_data.drivers,"Drivers not allowed")
            tree=getattr(block,'node_tree',block)
            require(not any(node.type=='SCRIPT' for node in getattr(tree,'nodes',[])),'Script nodes not allowed')
    for im in d.images:
        if im.source in ('GENERATED','VIEWER'):continue
        require(im.source=='FILE' and im.packed_file,"Unpacked or unsupported image")
    require(not any([d.cache_files,d.movieclips,d.sounds,d.volumes]),"External caches and media not supported")
    require(any(o.type=='MESH' and len(o.data.polygons)>0 and not o.hide_render for o in sc.objects),"No renderable mesh")
    require(not sc.view_layers[0].material_override,"Remove material override from submission")
    sc.frame_set(1)
    return sc

def settings(sc,r):
    sc.render.engine='CYCLES'
    rr=sc.render
    if hasattr(rr,'use_compositing'):rr.use_compositing=False
    if hasattr(sc,'compositing_node_group'):sc.compositing_node_group=None
    rr.use_sequencer=False
    rr.use_stamp=False
    rr.use_border=False
    rr.use_crop_to_border=False
    rr.use_multiview=False
    rr.use_motion_blur=False
    rr.film_transparent=False
    rr.use_simplify=False
    rr.use_file_extension=True
    rr.resolution_percentage=100
    rr.pixel_aspect_x=rr.pixel_aspect_y=1
    rr.resolution_x,rr.resolution_y=resolution(r)
    im=rr.image_settings
    im.file_format='PNG'
    im.color_depth='8'
    im.color_mode='RGB'
    im.color_management='FOLLOW_SCENE'
    sc.display_settings.display_device='sRGB'
    vs=sc.view_settings
    vs.view_transform='AgX'
    vs.look='None'
    vs.exposure=0
    vs.gamma=1
    vs.use_curve_mapping=False
    if hasattr(vs,'use_white_balance'):vs.use_white_balance=False
    cy=sc.cycles
    cy.device='CPU'
    cy.use_adaptive_sampling=False
    cy.samples=32
    cy.seed=37
    cy.use_animated_seed=False
    cy.use_denoising=True
    cy.denoiser='OPENIMAGEDENOISE'
    cy.max_bounces=10
    cy.glossy_bounces=4
    cy.diffuse_bounces=4
    cy.transparent_max_bounces=12
    cy.transmission_bounces=8
    cy.time_limit=0
    if hasattr(cy,'use_sample_subset'):cy.use_sample_subset=False
    if hasattr(sc.view_layers[0],"samples"):sc.view_layers[0].samples=0
    bpy.context.view_layer.update()

def camera_and_step(sc):
    # Resolve parenting and constraints once. Translate a fresh camera in its local X only.
    deps=bpy.context.evaluated_depsgraph_get()
    src=sc.camera.evaluated_get(deps)
    loc,q,_=src.matrix_world.decompose()
    lens=src.data.copy()
    lens.animation_data_clear()
    lens.dof.use_dof=False
    cam=bpy.data.objects.new('Inspection',lens)
    sc.collection.objects.link(cam)
    cam.location=loc
    cam.rotation_mode='QUATERNION'
    cam.rotation_quaternion=q
    sc.camera=cam
    bpy.context.view_layer.update()
    deps=bpy.context.evaluated_depsgraph_get()
    fr=lens.view_frame(scene=sc)
    xs=[a.x/-a.z for a in fr]
    ys=[a.y/-a.z for a in fr]
    width=max(xs)-min(xs)
    depth=[]
    for col in (.2,.35,.50,.65,.8):
        for row in (.25,.40,.55,.70,.85):
            v=Vector((min(xs)+col*width,min(ys)+row*(max(ys)-min(ys)),-1))
            ray=(q@v).normalized()
            hit,p,*_=sc.ray_cast(deps,loc+ray*lens.clip_start,ray,distance=lens.clip_end)
            if hit:
                z=(p-loc).dot(q@Vector((0,0,-1)))
                if z>lens.clip_start and math.isfinite(z):depth.append(z)
    require(len(depth)>=3,'Too few geometry hits to measure motion. Inspect camera and mesh manually before judging.')
    dist=median(depth)
    delta=q@Vector((width*dist*.065,0,0))
    print("Probe hits",len(depth),"depth",round(dist,4),"offset",round(delta.length,4),flush=True)
    return cam,loc,delta

def neutral(sc,cam,dist):
    for ob in sc.objects:
        if ob.type=='LIGHT':ob.hide_render=True
    mat=bpy.data.materials.new("Inspection gray")
    mat.use_nodes=True
    nodes=mat.node_tree.nodes
    nodes.clear()
    shader=nodes.new('ShaderNodeBsdfDiffuse')
    shader.inputs['Color'].default_value=(.56,.56,.56,1)
    out=nodes.new('ShaderNodeOutputMaterial')
    mat.node_tree.links.new(shader.outputs[0],out.inputs[0])
    sc.view_layers[0].material_override=mat
    sc.world=bpy.data.worlds.new("Inspection sky")
    sc.world.color=(.67,.67,.67)
    # A fill inside the space keeps fully enclosed rooms readable.
    light=bpy.data.lights.new('Inspection fill','AREA')
    ob=bpy.data.objects.new('Inspection fill',light)
    sc.collection.objects.link(ob)
    ob.location=cam.location+cam.rotation_quaternion@Vector((-.04*dist,.05*dist,0))
    ob.rotation_euler=cam.rotation_quaternion.to_euler()
    light.energy=dist*dist*19
    light.shape='DISK'
    light.size=.22*dist

def run(i,filepath,dest):
    r=CATALOG[i]
    dest=Path(dest).resolve()
    require(not dest.exists(),"Use a fresh anonymous output path")
    filepath=Path(filepath).resolve(strict=True)
    bpy.ops.wm.open_mainfile(filepath=str(filepath),load_ui=False,use_scripts=False)
    sc=check()
    settings(sc,r)
    cam,origin,delta=camera_and_step(sc)
    tmp=dest.with_name(dest.name+'.partial')
    tmp.mkdir(parents=True,exist_ok=False)
    for view,shift in [('main',0),('left',-1),('right',1),('clay',0)]:
        cam.location=origin+delta*shift
        if view=='clay':
            rect=cam.data.view_frame(scene=sc)
            f=[v.x/-v.z for v in rect]
            neutral(sc,cam,delta.length/(.065*(max(f)-min(f))))
        bpy.context.view_layer.update()
        path=tmp/(view+'.png')
        sc.render.filepath=str(path)
        require('FINISHED' in bpy.ops.render.render(write_still=True),view+' failed')
        clean_png(path)
    for p in r['photos']:
        ref=ROOT/'inputs'/i/p['file']
        require(hashlib.sha256(ref.read_bytes()).hexdigest()==p['sha256'],'Reference changed')
        shutil.copyfile(ref,tmp/ref.name)
    (tmp/'JUDGE.md').write_text(judge(r),encoding='utf-8')
    require(len(list(tmp.iterdir()))==8,"Unexpected output")
    tmp.rename(dest)
    print("Review ready",dest,flush=True)

if __name__=="__main__":
    run(*sys.argv[sys.argv.index('--')+1:])
