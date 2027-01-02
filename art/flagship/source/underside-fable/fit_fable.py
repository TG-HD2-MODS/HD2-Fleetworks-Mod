"""Flagship: where the rooms sit in the command deck hung under the hull. Pictures only, nothing is changed."""
import bpy,json,math,sys
from mathutils import Vector
from PIL import Image,ImageDraw,ImageFont
F='/mnt/project-files/super-heavy-weaponry/flagship/';OUT=F+'pictures/'
DY,DZ=-1137.0,-404.0          # ship (rooms) -> hull design: the bridge's front at the inner end of the deck's front glass, floor 10 m above the deck's lower face
L=json.load(open(F+'layout.json'))['rooms']
COL=dict(bridge=(1,.75,.1),concourse=(.9,.9,.9),hangar=(.2,.6,1),hellpod_bay=(1,.35,.2),gun_deck_port=(.7,.2,.9),gun_deck_starboard=(.7,.2,.9))
bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene
for n in('citadel','hull'):
    bpy.ops.import_scene.gltf(filepath=F+f'final/2k/models/flagship_{n}.glb')
for o in list(bpy.data.objects):
    if o.type!='MESH' or 'lod' in o.name:bpy.data.objects.remove(o)
def mat(n,c,a=1,e=0):
    m=bpy.data.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*c,1);b.inputs['Alpha'].default_value=a;b.inputs['Roughness'].default_value=.7
    if e:b.inputs['Emission Color'].default_value=(*c,1);b.inputs['Emission Strength'].default_value=e
    return m
G=mat('ghost',(.55,.58,.62),.16)
for o in bpy.data.objects:o.data.materials.clear();o.data.materials.append(G)
def box(n,x0,x1,y0,y1,z0,z1,m):
    bpy.ops.mesh.primitive_cube_add(size=1,location=((x0+x1)/2,(y0+y1)/2,(z0+z1)/2));o=bpy.context.object;o.scale=(x1-x0,y1-y0,z1-z0);o.name=n;o.data.materials.append(m);return o
for n,r in L.items():
    box(n,r['x0'],r['x1'],r['y0']+DY,r['y1']+DY,r['floor']+DZ,r['floor']+r['height']+DZ,mat(n,COL.get(n,(.3,.8,.45)),1,1.2))
box('sd',-700,-690,-1101-244,-1101,-430,-420,mat('sd',(1,1,1),1,2))      # 244 m: the game's Super Destroyer, for scale
w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.02,.025,.035,1);w.node_tree.nodes['Background'].inputs[1].default_value=1
bpy.ops.object.light_add(type='SUN',rotation=(math.radians(200),0,math.radians(30)));bpy.context.object.data.energy=4
bpy.ops.object.light_add(type='SUN',rotation=(math.radians(60),0,math.radians(-40)));bpy.context.object.data.energy=2
S.render.engine='CYCLES';S.cycles.samples=48;S.cycles.transparent_max_bounces=24;S.cycles.use_denoising=True
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c'));S.collection.objects.link(cam);S.camera=cam;cam.data.type='ORTHO';cam.data.clip_end=20000
fnt=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',30);fs=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',24)
def shot(name,c,d,up,scale,W,H,title,notes,labels=True,hide=()):
    c=Vector(c);d=Vector(d).normalized();cam.location=c-d*6000;cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
    import mathutils
    z=-d;x=Vector(up).cross(z).normalized();y=z.cross(x);cam.matrix_world=mathutils.Matrix(((x.x,y.x,z.x,cam.location.x),(x.y,y.y,z.y,cam.location.y),(x.z,y.z,z.z,cam.location.z),(0,0,0,1)))
    cam.data.ortho_scale=scale;S.render.resolution_x=W;S.render.resolution_y=H
    for o in bpy.data.objects:
        if o.type=='MESH':o.hide_render=o.name in hide
    S.render.filepath='/tmp/_s.png';bpy.ops.render.render(write_still=True);im=Image.open('/tmp/_s.png').convert('RGB');D=ImageDraw.Draw(im)
    def px(p):q=Vector(p)-c;return (W/2+q.dot(x)*W/scale,H/2-q.dot(y)*W/scale)
    D.text((30,24),title,font=fnt,fill=(255,255,255))
    for i,t in enumerate(notes):D.text((30,70+i*32),t,font=fs,fill=(210,215,225))
    if labels:
        for n,r in L.items():
            p=px(((r['x0']+r['x1'])/2,(r['y0']+r['y1'])/2+DY,r['floor']+r['height']/2+DZ));t=n.replace('_',' ').replace(' port','').replace(' starboard','');b=D.textbbox((0,0),t,font=fs);D.text((p[0]-b[2]/2,p[1]-b[3]/2),t,font=fs,fill=(0,0,0),stroke_width=0)
    im.save('/tmp/%s.png'%name);return im
A=shot('a',(0,130,50),(1,0,0),(0,0,1),3900,2600,700,'Whole Flagship from the side (3.6 km). The coloured blocks are every room of the interior.',['The structure under the stern is the command deck. White bar = the game\'s Super Destroyer, 244 m.'],labels=False)
B=shot('b',(0,-1350,-330),(0,0,1),(0,1,0),660,1300,1500,'Command deck from below','')
C=shot('c',(0,-1350,-300),(1,0,0),(0,0,1),660,1300,700,'Command deck from the side',['Rooms sit in the lowest slab (82 m thick).','Three more levels above are empty.'],hide=('sd',))
W=2600;im=Image.new('RGB',(W,700+1500),(5,6,9));im.paste(A,(0,0));im.paste(B,(0,700));im.paste(C,(1300,700))
D=ImageDraw.Draw(im);t=['How it fits, measured on the finished hull:','','Rooms together: 188 m wide, 306 m long, up to 28 m high.','Lowest slab of the deck: 240 to 456 m wide, 544 m long, 82 m thick.','','Spare room: at least 55 m on each side, about 215 m','behind the hangar, 50 m above the ceilings,','and the three levels of the neck (about 155 m more).','','The bridge windows line up with the deck\'s front glass.']
for i,s in enumerate(t):D.text((1340,1440+i*36),s,font=fs if i else fnt,fill=(235,235,240))
im.save(OUT+'flagship-rooms-in-command-deck-fable-1.jpg',quality=90);print(im.size)
