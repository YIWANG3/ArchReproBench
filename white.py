"""Build independent low-detail massing meshes, then reload and photograph each file.
Run from Blender 5.2 in factory background mode. Optional arguments after -- are case ids.
"""
from pathlib import Path
from math import sin,cos,pi,sqrt,exp
import sys, json
import bpy,bmesh
from mathutils import Vector

BASE=Path(__file__).resolve().parent
TAU=2*pi
def mesh(verts,faces):
    name='Mass_%02d'%(len(bpy.context.scene.objects)+1)
    m=bpy.data.meshes.new(name)
    m.from_pydata(verts,[],faces)
    b=bmesh.new()
    b.from_mesh(m)
    bmesh.ops.recalc_face_normals(b,faces=b.faces[:])
    b.to_mesh(m)
    b.free()
    m.update()
    assert min(p.area for p in m.polygons)>1e-7, name
    ob=bpy.data.objects.new(name,m)
    bpy.context.scene.collection.objects.link(ob)
    return ob

def loft(rings,cap=True,close=False):
    n=len(rings[0])
    k=len(rings)
    assert all(len(r)==n for r in rings)
    faces=[]
    for j in range(k if close else k-1):
        a=j*n
        b=(j+1)%k*n
        for i in range(n):
            u=(i+1)%n
            faces.append([a+i,a+u,b+u,b+i])
    if cap and not close:
        faces+=[list(reversed(range(n))), list(range(n*(k-1),n*k))]
    return mesh([v for r in rings for v in r],faces)

def rect(x,y,z,w,d):
    return [(x+a*w/2,y+b*d/2,z) for a,b in ((-1,-1),(1,-1),(1,1),(-1,1))]

def box(x,y,z,w,d,h,top=1,dx=0,dy=0):
    return loft([rect(x,y,z,w,d),rect(x+dx,y+dy,z+h,w*top,d*top)])

def prism(xy,z,h):
    return loft([[(x,y,k) for x,y in xy] for k in (z,z+h)])

def ellipse(x,y,z,rx,ry,n=24,phase=0):
    return [(x+rx*cos(phase+TAU*i/n),y+ry*sin(phase+TAU*i/n),z) for i in range(n)]

def drum(x,y,z,rx,ry,h,n=24,top=1,dx=0,dy=0):
    loft([ellipse(x,y,z,rx,ry,n),ellipse(x+dx,y+dy,z+h,rx*top,ry*top,n)])

def arc(x,y,z,a,b,t,h,start=0,end=TAU,rise=0,n=32):
    def ring(u):
        g=start+(end-start)*u
        return [(x+(a+w)*cos(g),y+(b+w)*sin(g),z+rise*u+v)
                for w,v in ((0,0),(t,0),(t,h),(0,h))]
    closed=not rise and abs(end-start-TAU)<.0001
    loft([ring(i/n) for i in range(n if closed else n+1)],close=closed)

def surface(nx,ny,f):
    pts=[f(i/nx,j/ny) for i in range(nx+1) for j in range(ny+1)]
    faces=[]
    for i in range(nx):
        for j in range(ny):
            k=i*(ny+1)+j
            faces.append([k,k+1,k+ny+2,k+ny+1])
    mesh(pts,faces)

def massing(i):
    if i==1:
        box(0,0,0,80,78,3.5)
        box(0,0,3.5,64,64,2)
        box(0,0,5.5,54,54,36)
    elif i==2:
        plan=[(-13,-5),(-4,-7),(5,-7),(14,-5),(10,6),(1,8),(-12,7)]
        loft([[(x,y,0) for x,y in plan],[(x,y,7.32+.023*(x+3)**2) for x,y in plan]],cap=False)
        for x,y,r,h in [(-12,-4,3.3,13),(9,6,2.5,10),(-4,6,2,11)]:
            drum(x,y,0,r,r,h,12,.81)
        loft([[(x,y,z+v) for y,v in [(-8,0),(9,-.3),(9,1.6),(-8,2.1+.06*x)]]
              for x in range(-14,17,3) for z in [7.35+.023*(x+3)**2]])
    elif i==3:
        box(0,0,-.5,76,83,.5)
        for s in [-1,1]:
            box(s*26,0,0,19,76,17)
            for y in [-32,-16,0,16,32]:
                prism([(s*16.5,y-6),(s*11,y+1),(s*11,y+6),(s*16.5,y+6)],0,16)
    elif i==4:
        box(0,0,-.3,18.9,28,.3)
        for x in (-6.3,0,6.3):
            loft([[(x+r*cos(a),y,3.4+.78*r*sin(a))
                   for y,r in [(-14,3.03),(14,3.03),(14,3.15),(-14,3.15)]]
                  for a in [pi*j/14 for j in range(15)]])
        for x in (-9.28,-3.15,3.15,9.28):
            for y in (-12,12):box(x,y,0,.33,.36,3.47)
        box(0,13.8,0,18.9,.4,3.47)
    elif i==8:
        arc(0,0,0,15,9,2,11,n=40)
        for phi in [0,pi]:
            arc(0,0,.1,10,5,3,.65,phi,phi+TAU,8)
        drum(0,0,-.3,15,9,.3,40)
    elif i==14:
        box(0,1,0,78,53,8)
        box(-5,14,8,42,30,19)
        for x,y,w,h,s in [(-15,-3,32,39,-1),(13,-2,24,37,1),(-27,-20,20,21,1),(-5,-23,25,18,-1),(24,-19,23,22,1)]:
            surface(7,5,lambda u,v:(x+w*((u-.5)*(.8+.4*v)+s*.23*v*v),
                 y-9*sin(pi*u)+6*s*v*v,5+(h-5)*v*(1-.22*u)))
    elif i==15:
        box(0,0,0,104,42,10)
        box(-34,-10,10,28,27,9)
        for x,y,r,h,dx in [(-10,8,17,47,-7),(11,11,14,36,4),(-18,-10,12,24,-5),(6,-12,13,29,8),(35,-14,14,23,4)]:
            drum(x,y,9,r,11,h-9,12,1.19,dx,-4)
    elif i==17:
        box(0,0,-.3,27,28,.3)
        for x in [-9,0,9]:
            for y in [-5,7]:
                box(x,y,0,.6,6,7.5)
                for s in [-1,1]:
                    surface(9,1,lambda u,v:(x+s*(.29+4.21*(1-cos(pi*u/2))),y+6*(v-.5),7.5+3*sin(pi*u/2)))
        box(0,13.8,0,27,.4,7.7)
    elif i==19:
        drum(0,0,-1,24,62,1,32)
        for s in [-1,1]:
            for y in range(-54,55,9):
                f=sqrt(1-(y/62)**2)
                loft([rect(x*s*f,y,z*f,w,1.1) for x,z,w in [(22,0,1.4),(23,9,1.3),(16,21,1.1),(1.6,32,1)]])
    elif i==20:
        box(0,1.5,-.5,23,20,.5)
        for side in range(3):
            phi=[0,pi/2,-pi/2][side]
            def frame_point(t,r,d):
                x,z=r*cos(t),r*sin(t)
                return (x*cos(phi)-d*sin(phi),x*sin(phi)+d*cos(phi),z+9)
            rs=[]
            for k in range(32):
                a=TAU*k/32
                edge=7.5/max(abs(sin(a)),abs(cos(a)))
                rs.append([frame_point(a,r,d) for r,d in [(6.7,7),(edge,7),(edge,7.5),(6.7,7.5)]])
            loft(rs,close=True)
            for z in (3,7,11,15):
                if side==0:box(0,9,z,15,3,.45)
                else:box(-9 if side==1 else 9,0,z,3,15,.45)
        box(0,7.25,0,15,.5,1.5)
        for s in (-1,1):
            box(7.25*s,0,0,.5,14,1.5)
            box(s*10.7,0,0,.4,15,16.5)
        box(0,10.7,0,15,.4,16.5)
    elif i==21:
        box(0,0,-.4,48,35,.4)
        drum(0,6,0,10,9,17,20)
        for z,rx,ry in [(2,15,12),(6.3,14,12),(10.6,13,11),(14.9,12,10)]:
            drum(0,6,z,rx,ry,3.1,24,1.09)
        for s in [-1,1]:
            loft([rect(17*s,-4,0,5,23),rect(17*s,5,9,6,5)])
            box(22.6*s,0,0,.8,28,15)
            surface(8,5,lambda u,v:(s*23*u,32*v-16,25-8*u**1.7-3*(2*v-1)**2))
    elif i==24:
        loft([ellipse(0,0,36-14*(j/8)**2,90*j/8,90*j/8,40) for j in range(1,9)],cap=False)
        drum(0,0,35.78,11.25,11.25,.01,40)
        for x in [-43,43]:
            for y in [-43,43]: drum(x,y,0,1.8,1.8,30,10)
        for x,y,w,d,h in [(-30,-26,34,21,13),(17,-21,29,24,10),(-39,10,22,35,8),(6,31,60,18,12),(42,5,18,28,9)]:
            box(x,y,0,w,d,h)
    elif i==26:
        box(0,0,0,98,60,35)
        box(0,0,35,94,55,5)
        loft([[(-49+98*u,y,z) for y,z in [(-30,40),(30,40),(30,h-6),(-30,h)]]
              for u in [k/24 for k in range(25)]
              for h in [108-20*u-13*abs(sin(3*pi*u))]])
    elif i==27:
        box(0,0,0,162,90,9)
        box(-7,0,9,140,73,7)
        for y,k,x0 in [(-19,.82,9),(18,1,-5)]:
            for a,w,h,s in [(-38,31,32,-1),(-9,33,48,-1),(18,30,31,1),(45,24,18,1)]:
                def sail(u,v):
                    return (x0+k*(a+s*w*(.72*v+.26*sin(pi*u)*v+.18*sin(pi*v))),y+16*k*(2*u-1)*v,16+k*h*(.045+.955*sin(pi*u)**.86)*v**.61)
                surface(10,5,lambda u,v:sail(u,.018+.982*v))
    elif i==28:
        box(0,0,-.4,138,106,.4)
        for x,y,w in [(0,0,35),(-32,0,9),(32,0,9),(0,31,9)]:
            box(x,y,0,w,w,w*.62,.003)
        for s in [-1,1]:box(64*s,0,0,10,106,21)
        box(0,49,0,118,8,22)
    elif i==31:
        # Detached upper volume, recessed entrance and open terrace.
        box(0,0,-.22,24,23,.22)
        for x in (-9,-4.5,0,4.5,9):
            for y in (-7,-2.4,2.4,7):
                drum(x,y,0,.18,.18,3,12)
        prism([(-6,6),(-6,-1.7)]+[(6*cos(pi+k*pi/12),-1.7+4*sin(pi+k*pi/12)) for k in range(1,13)]+[(6,6)],0,2.9)
        for z,h in [(2.9,1.23),(5.47,1.05)]:
            box(0,0,z,20.3,19,h)
        for side in (-1,1):
            box(0,side*9.24,4.13,20,.09,1.34)
            box(side*9.92,0,4.13,.09,18.4,1.34)
        arc(1.8,1,6.52,4.6,3.6,.28,2.9,-pi*.8,pi*.42,n=18)
        box(-3.65,2,6.52,5.1,.26,2.9)
    elif i==32:
        # Three independent sail shells with open intervals.
        box(0,0,-.32,38,42,.32)
        for j in range(3):
            r=27-j*4.3
            def sail(u,v):
                a=-.48+.96*u
                t=.02+v*.98
                return (.2-j*5.3+r*(.78-cos(a)*cos(t)),r*sin(a)*cos(t)+j*.6,r*sin(t)-.42)
            surface(12,9,sail)
        box(7.5,0,0,7,19,12)
        box(14,-7,0,3,6,18)
        box(1.8,-9.65,0,9.1,.3,10)
    elif i==33:
        # Looking along the crest of the vault towards the organ.
        box(0,0,-.3,21,18,.3)
        box(0,8.85,0,21,.3,11)
        for s in (-1,1):
            for y in (-8,-4,0,4,8):
                box(s*9.7,y,0,.22,.24,3.55)
            surface(12,2,lambda u,v:(s*(2.3+5.8*(2*u-u*u)),18*v-9,5.1+7*(1-u*u)))
            surface(8,2,lambda u,v:(s*(8.1+2.25*u),18*v-9,5.1-1.75*sin(1.6*u)))
        surface(12,3,lambda u,v:(4.6*u-2.3,v*18-9,12.1+.25*sin(pi*u)))
        box(0,7,3.1,17,3.6,.25)
        for x,h in [(-1.5,5),(1.6,3.5)]:
            box(x,7,3.35,2.8,1.6,h)
        box(-7.3,0,0,3.4,13,.32)
    elif i==34:
        # Partial silo group opened to the front. Each shaft remains hollow.
        box(0,0,-.42,26,23,.42)
        for x,y in [(x,8) for x in (-8,0,8)]+[(-8,0),(8,0),(-8,-8),(8,-8)]:
            rings=[]
            for k in range(24):
                a=k*TAU/24
                inc=max(0,-(x*cos(a)+y*sin(a))/sqrt(x*x+y*y))
                z=(16-.035*(x*x+y*y))*inc**.68
                rings.append([(x+r*cos(a),y+r*sin(a),v) for r,v in [(3.68,z),(4,z),(4,24),(3.68,24)]])
            loft(rings,close=True)
        arc(0,0,18,3.68,3.68,.32,6,n=20)
    elif i==35:
        # A single low roof with two open eyes. Halves meet on x=0.
        drum(0,0,-.19,29,19,.19,64)
        for s in (-1,1):
            def roof(u,v):
                # Place samples exactly on the two junctions of the shared diameter.
                # Interpolate in the plan from the oval skylight to this perimeter.
                if u<=.75:
                    phi=pi*(u/.75-.5)
                    px,py=cos(phi),sin(phi)
                else:
                    px,py=0,1-8*(u-.75)
                a,b=px-.38,py
                k=1/sqrt((a/.22)**2+(b/.3)**2)
                x=.38+a*(k+v*(1-k))
                y=b*(k+v*(1-k))
                return (s*x*29,19*y,4.8*max(0,1-x*x-y*y)**.65)
            surface(64,10,roof)
    elif i==36:
        # Inclined discs pass through one another, with upright webs below.
        from mathutils import Euler
        box(0,0,-.8,115,74,.8)
        for x,y,z,r,a,b,c in [
            (-35,7,9,16,.05,1.23,.6),(-28,5,17,26,.18,.1,.1),(-17,7,14,19,-.25,.98,.9),
            (-16,-3,7,22,.18,-.25,.6),(8,5,14,25,.3,1.42,.8),(3,0,22,27,.02,.12,.3),
            (25,5,12,18,-.4,1.4,-1),(33,4,14,20,.13,-.17,.2),(28,-7,6,21,-.25,-.15,0),
            (12,17,21,24,.27,-.24,-.5),(-11,18,26,18,-.28,-.12,0)]:
            rot=Euler((a,b,c)).to_matrix()
            loft([[tuple(Vector((x,y,z))+rot@Vector(p)) for p in ellipse(0,0,h,l,l,24)]
                  for h,l in [(-1.25,r*.84),(-.29,r),(.29,r),(1.25,r*.84)]])
    elif i==37:
        # Series of transverse walls with true arched openings.
        box(0,0,-.4,23,44,.4)
        for y in range(-20,21,5):
            for s in (-1,1):
                box(7.75*s,y,0,6.5,.8,17)
            def profile(t):
                a=pi*t
                x=4.5*cos(a)
                return [(x,y+v,z) for v,z in [(-.4,8+4.5*sin(a)),(.4,8+4.5*sin(a)),(.4,17),(-.4,17)]]
            loft([profile(j/18) for j in range(19)])
        for x in (-10.8,10.8):
            box(x,0,0,.42,44,16)
        box(0,21.77,0,22,.45,16)
    elif i==38:
        # Four saddles rise to the central cross, clear skylights along both axes.
        box(0,0,-.6,62,62,.6)
        for sx in (-1,1):
            for sy in (-1,1):
                def saddle(u,v):
                    return (sx*(.85+28*u),sy*(.85+28*v),47-30*(u+v)+21*u*v)
                surface(9,9,saddle)
                box(sx*26,sy*26,0,4,4,8,.44,sx*2,sy*2)
        box(0,14,0,20,12,1.1)
        box(0,12,1.1,4,1.5,1.2)
    elif i==39:
        # Eight ruled surfaces. Leave the central glass joints recessed.
        box(0,0,-.7,61,62,.7)
        for sx in (-1,1):
            for sy in (-1,1):
                for swap in (False,True):
                    def fold(u,v):
                        x=(1-v)*(2+18*u)+v*2
                        y=(1-v)*(22-2*u)+v*(22-20*u)
                        z=3+v*((23 if swap else 39)*(1-u)+29*u-3)
                        if swap:x,y=y,x
                        return sx*x,sy*y,z
                    surface(16,14,fold)
                box(sx*12,sy*19,0,18,4,4)
                box(sx*19,sy*12,0,4,18,4)
            box(0,sx*20,0,3.95,.25,36)
            box(sx*20,0,0,.25,3.95,21)
        box(-29,-27,0,1.5,1.5,48)


def frame(i):
    angles={3:(.35,-1,.79),4:(.23,-1,.22),8:(.2,-1,1.4),17:(.62,-1,.32),19:(.75,-1,.45),20:(.19,-1,.24),21:(.12,-1,.06),24:(.65,-1,.13),27:(.28,-1,.29),28:(.23,-1,.32),
            31:(-.69,-1,.33),32:(.32,-1,.22),33:(.14,-1,.12),34:(.39,-1,.54),35:(.21,-1,.57),36:(-.29,-1,.32),37:(.24,-1,.22),38:(.27,-1,.08),39:(.12,-1,.08)}
    direction=Vector(angles.get(i,(.55,-1,.37))).normalized()
    q=(-direction).to_track_quat('-Z','Y')
    coords=[q.inverted()@(o.matrix_world@v.co) for o in bpy.context.scene.objects for v in o.data.vertices]
    lo=Vector(tuple(map(min,zip(*coords))))
    hi=Vector(tuple(map(max,zip(*coords))))
    center=q@((hi+lo)*.5)
    size=max((hi.x-lo.x),(hi.y-lo.y)*1.5)*1.15
    return center,q,size

def setup(i):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    sc=bpy.context.scene
    sc.unit_settings.system='METRIC'
    massing(i)
    # Give each disconnected component a meaningful local pivot without changing its world position.
    for obj in sc.objects:
        pivot=sum((v.co for v in obj.data.vertices),Vector())/len(obj.data.vertices)
        for v in obj.data.vertices:v.co-=pivot
        obj.location=pivot
        obj.data.update()
    bpy.context.view_layer.update()
    c,q,s=frame(i)
    for scr in bpy.data.screens:
        for area in scr.areas:
            for space in area.spaces:
                if space.type=='FILE_BROWSER' and space.params:
                    # Clear also the trailing bytes of the fixed-size directory buffer.
                    space.params.directory=b'/'*len(space.params.directory)
                    space.params.directory=b'//'
            if area.type=='VIEW_3D':
                view=area.spaces.active.region_3d
                view.view_location=c
                view.view_distance=s*1.16
                view.view_rotation=q
                view.view_perspective='ORTHO'
                area.spaces.active.clip_end=5000
    path=BASE/'inputs'/('%02d'%i)/'starter.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    data=bpy.data
    assert len(data.scenes)==1 and data.objects and all(o.type=='MESH' and not o.material_slots and not o.modifiers and not o.animation_data for o in data.objects)
    assert not any([data.libraries,data.texts,data.lights,data.cameras,data.materials,data.node_groups])
    assert not [im for im in data.images if im.filepath]
    nc=len(data.objects)
    nf=sum(len(m.polygons) for m in data.meshes)
    print('READY %02d   %s meshes   %s faces'%(i,nc,nf),flush=True)
    return nc,nf

def preview(i):
    sc=bpy.context.scene
    c,q,s=frame(i)
    cam=bpy.data.objects.new('Overview',bpy.data.cameras.new('Lens'))
    sc.collection.objects.link(cam)
    sc.camera=cam
    cam.data.type='ORTHO'
    cam.data.ortho_scale=s
    cam.data.clip_end=5000
    cam.location=c+q@Vector((0,0,s*2.2))
    cam.rotation_euler=q.to_euler()
    sun=bpy.data.objects.new('Sun',bpy.data.lights.new('Sun','SUN'))
    sc.collection.objects.link(sun)
    sun.data.energy=2.6
    sun.data.angle=.18
    sun.rotation_euler=(.74,-.53,-.16)
    sc.world=bpy.data.worlds.new('Ambient')
    sc.world.color=(.47,.51,.56)
    sc.render.engine='CYCLES'
    sc.cycles.samples=4
    sc.cycles.max_bounces=2
    sc.cycles.use_denoising=True
    sc.render.resolution_percentage=100
    sc.render.resolution_x=480
    sc.render.resolution_y=320
    sc.render.image_settings.file_format='JPEG'
    sc.render.use_stamp_filename=False
    sc.render.image_settings.quality=92
    sc.view_settings.view_transform='AgX'
    sc.render.filepath=str(BASE/'previews'/('%02d.jpg'%i))
    bpy.ops.render.render(write_still=True)

if __name__=='__main__':
    active=[int(r["id"]) for r in json.loads((BASE/"catalog.json").read_text())]
    ids=list(map(int,sys.argv[sys.argv.index('--')+1:])) if '--' in sys.argv else active
    (BASE/'previews').mkdir(exist_ok=True)
    for i in ids:
        assert i in active
        (BASE/'inputs'/f'{i:02}').mkdir(parents=True,exist_ok=True)
        setup(i)
        preview(i)
