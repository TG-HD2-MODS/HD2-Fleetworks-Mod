"""Flagship: the light hull that is shown round the rooms while aboard. From the finished units' lower levels of detail, cut clear of every room,
open in front of the bridge glass, under its floor glass and at the hangar's mouth. Design coordinates; the bow gun's own offset is baked in."""
import bpy,bmesh,json,sys,os,numpy as np
from mathutils import Vector,Matrix
sys.path[:0]=['/home/user/ship/src'];import layout
F='/mnt/project-files/super-heavy-weaponry/flagship/';OUT=F+'underside-fable/aboard/';os.makedirs(OUT,exist_ok=True)
SRC={'hull':F+'final/2k/models/flagship_hull.glb','citadel':F+'underside-fable/flagship_citadel.glb','guns':F+'final/2k/models/flagship_guns.glb','systems':F+'final/2k/models/flagship_systems.glb','bow_gun':F+'final/2k/models/flagship_bow_gun.glb'}
DY,DZ,M=-1137.0,-404.0,.5
BOX=[(x0-M,x1+M,y0+DY-M,y1+DY+M,z+DZ-M,z+h+DZ+M) for x0,x1,y0,y1,z,h in layout.ROOMS.values()]
BOX+=[(-20.5,20.5,-1101.5,-1070,DZ-.5,DZ+14.5),(-8.5,8.5,-1119.5,-1114.5,-436,DZ),(-75.5,75.5,-1450,-1421,-408.5,-384.5)]      # ahead of the bridge glass, under its floor glass, the hangar's way out
PIV=json.load(open('/home/user/ship/pivot.json'))
LEVEL={'hull':(2,3,3),'citadel':(2,3,3),'guns':(2,3,3),'systems':(2,3,3),'bow_gun':(2,3,3)}
def cut(o):
    bm=bmesh.new();bm.from_mesh(o.data);bm.transform(o.matrix_world);n0=len(bm.faces)
    for b in BOX:
        lo,hi=Vector((b[0],b[2],b[4])),Vector((b[1],b[3],b[5]))
        def near():
            return [f for f in bm.faces if all(min(v.co[k] for v in f.verts)<hi[k] and max(v.co[k] for v in f.verts)>lo[k] for k in range(3))]
        if not near():continue
        for k in range(3):
            for p,s in((lo,-1),(hi,1)):
                fs=near()
                if not fs:break
                g=list({v for f in fs for v in f.verts})+list({e for f in fs for e in f.edges})+fs;nrm=Vector((0,0,0));nrm[k]=1;bmesh.ops.bisect_plane(bm,geom=g,dist=1e-4,plane_co=p,plane_no=nrm)
        kill=[f for f in near() if all(lo[k]-1e-3<f.calc_center_median()[k]<hi[k]+1e-3 for k in range(3))]
        if kill:bmesh.ops.delete(bm,geom=kill,context='FACES')
    bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3]);o.matrix_world=Matrix();bm.to_mesh(o.data);n1=len(bm.faces);bm.free();return n0,n1
tot={};names=set()
for u,p in SRC.items():
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=p);obs={o.name.split('.')[0]:o for o in bpy.data.objects if o.type=='MESH'};keep=[]
    for i,l in enumerate(LEVEL[u]):
        o=obs['body' if l==0 else f'body_lod{l}']
        if i==2:      # the farthest level: the level before it, thinned to about a tenth
            o=o.copy();o.data=o.data.copy();bpy.context.scene.collection.objects.link(o);md=o.modifiers.new('d','DECIMATE');md.ratio=.105;bpy.context.view_layer.objects.active=o;bpy.ops.object.modifier_apply(modifier='d')
        if u=='guns' and i==0:      # the guns stand mostly on the upper hull, out of sight from the rooms: a fifth fewer triangles
            md=o.modifiers.new('d','DECIMATE');md.ratio=.8;bpy.context.view_layer.objects.active=o;bpy.ops.object.modifier_apply(modifier='d')
        if u=='bow_gun' and i!=2:o.location=Vector(o.location)+Vector(PIV)
        bpy.context.view_layer.update();a,b=cut(o);o.name=o.data.name='body' if i==0 else f'body_lod{i}';keep.append(o);tot.setdefault(i,0);tot[i]+=b;print(u,'level',i,a,'->',b,flush=True)
        for m in o.data.materials:
            if not m.name.startswith('hull_'):m.name='hull_'+m.name.split('.')[0]
            names.add(m.name)
    for o in list(bpy.data.objects):
        if o not in keep:bpy.data.objects.remove(o)
    bpy.ops.object.select_all(action='DESELECT');[o.select_set(True) for o in keep]
    bpy.ops.export_scene.gltf(filepath=OUT+f'aboard_{u}.glb',export_format='GLB',use_selection=True,export_yup=True,export_vertex_color='NONE',export_tangents=False,export_materials='EXPORT',export_image_format='NONE')
print('TOTAL',tot,sorted(names));json.dump(dict(triangles=tot,materials=sorted(names),boxes=BOX),open('/home/user/ship/aboard/report.json','w'))
