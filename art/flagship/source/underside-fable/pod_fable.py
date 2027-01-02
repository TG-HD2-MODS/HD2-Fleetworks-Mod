"""Flagship, new underside (blockout): a command deck sized to the rooms, hung on a stepped neck under the stern. pod_fable.py -> pictures"""
import bpy,bmesh,json,math,sys
from mathutils import Vector,Euler,Matrix
from PIL import Image,ImageDraw,ImageFont
F='/mnt/project-files/super-heavy-weaponry/flagship/';OUT=F+'pictures/'
DY,DZ=-1137.0,-404.0
L=json.load(open(F+'layout.json'))['rooms']
OUTL=[(-1088,56),(-1120,104),(-1150,114),(-1385,114),(-1428,98),(-1442,84)]      # y, half width of the new deck
ZB,ZT=-420.0,-360.0
def mat(n,c,a=1,e=0,metal=.5,rough=.55):
    m=bpy.data.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*c,1);b.inputs['Alpha'].default_value=a;b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
    if e:b.inputs['Emission Color'].default_value=(*c,1);b.inputs['Emission Strength'].default_value=e
    return m
def scene(ghost):
    bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene
    for n in('hull','citadel','guns','systems','bow_gun'):bpy.ops.import_scene.gltf(filepath=F+f'final/2k/models/flagship_{n}.glb')
    for o in list(bpy.data.objects):
        if o.type!='MESH' or 'lod' in o.name:bpy.data.objects.remove(o);continue
        if o.data.materials and 'citadel' in (o.data.materials[0].name+o.name).lower() or len(o.data.vertices)==320767 or abs(len(o.data.polygons)-0)<0:pass
    old=[]
    for o in bpy.data.objects:       # take today's command deck and neck out of the citadel; the fins and the city under the hull stay
        bm=bmesh.new();bm.from_mesh(o.data);W=o.matrix_world;kill=[f for f in bm.faces if (lambda c:abs(c.x)<240 and -1632<c.y<-1070 and c.z<-150)(W@f.calc_center_median())]
        if len(kill)>2000:bmesh.ops.delete(bm,geom=kill,context='FACES');bm.to_mesh(o.data);print('removed',len(kill),'faces of',o.name)
        bm.free()
    G=[mat('g0',(.34,.35,.37)),mat('g1',(.46,.47,.49)),mat('g2',(.2,.2,.21)),mat('glass',(.35,.6,1),1,8,0,.2),mat('dark',(.01,.01,.012),1,0,0,.9),mat('ghost',(.5,.53,.58),.14)]
    new=[]
    def loft(rings,m):
        bm=bmesh.new();R=[[bm.verts.new(p) for p in r] for r in rings];n=len(R[0])
        for a,b in zip(R,R[1:]):
            for i in range(n):bm.faces.new((a[i],a[(i+1)%n],b[(i+1)%n],b[i]))
        bm.faces.new(R[0][::-1]);bm.faces.new(R[-1]);bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);me=bpy.data.meshes.new('pod');bm.to_mesh(me);bm.free();o=bpy.data.objects.new('pod',me);S.collection.objects.link(o);me.materials.append(G[5] if ghost else G[m]);new.append(o);return o
    def ring(k,z,T=OUTL,dy=0):
        s=[(w-k,y+(-k*.6 if i==0 else k*.6 if i==len(T)-1 else 0)+dy,z) for i,(y,w) in enumerate(T)];return s+[(-x,y,zz) for x,y,zz in s[::-1]]
    def box(c,s,m,tp=(1,1),ch=3):
        x,y,z=c;a,b,h=s[0]/2,s[1]/2,s[2];q=lambda k,zz,t=1:[(x+sx*(a*t-k),y+sy*(b*(tp[1] if t<1 else 1)-k),zz) for sx,sy in((-1,-1),(1,-1),(1,1),(-1,1))]
        return loft([q(ch,z),q(0,z+ch),[(x+sx*a*tp[0],y+sy*b*tp[1],z+h) for sx,sy in((-1,-1),(1,-1),(1,1),(-1,1))]],m)
    # the deck: keel, a waist with the gallery windows, an armored rim
    loft([ring(20,ZB),ring(4,ZB+9),ring(0,ZB+13)],0);loft([ring(0,ZB+13),ring(0,ZB+22)],1);loft([ring(3,ZB+22),ring(3,ZB+29)],3 if not ghost else 5);loft([ring(0,ZB+29),ring(0,ZB+46),ring(5,ZB+52),ring(16,ZT)],0)
    # the bridge: a glazed chin at the very front, below everything else so nothing of the ship stands in its view
    y0,w=OUTL[0];n=9
    for i in range(n):
        xa,xb=-w+6+(2*w-12)*i/n+.7,-w+6+(2*w-12)*(i+1)/n-.7;loft([[(xa,y0-1.0,DZ+1),(xb,y0-1.0,DZ+1),(xb*.93,y0+8,DZ+13.5),(xa*.93,y0+8,DZ+13.5)],[(xa,y0-3,DZ+1),(xb,y0-3,DZ+1),(xb*.93,y0+6,DZ+13.5),(xa*.93,y0+6,DZ+13.5)]],3 if not ghost else 5)
    # the neck: three steps up to the hull, as the old one had, but slimmer
    z=ZT-2
    for sx,sy,h,m in((128,250,62,1),(156,290,66,0),(188,330,90,1)):box((0,-1290,z),(sx,sy,h),m,(1.06,1.04),5);z+=h-2
    # on the deck's upper face, either side of the neck: low blocks and two sensor houses
    for sg in(-1,1):
        box((sg*88,-1200,ZT-4),(34,90,14),1,(.8,.9));box((sg*90,-1340,ZT-4),(30,70,11),0,(.8,.9));box((sg*84,-1270,ZT-4),(22,40,20),2,(.7,.8))
    # the hangar's mouth in the stern, and the eight hellpod wells in the keel under the hellpod bay
    if not ghost:
        loft([[(-38,-1443.5,DZ-3),(38,-1443.5,DZ-3),(38,-1443.5,DZ+21),(-38,-1443.5,DZ+21)],[(-38,-1441,DZ-3),(38,-1441,DZ-3),(38,-1441,DZ+21),(-38,-1441,DZ+21)]],4)
        for i in range(4):
            for sg in(-1,1):
                bpy.ops.mesh.primitive_cylinder_add(radius=4.6,depth=1.2,location=(sg*11,DY-137+i*12.5,ZB-.2),vertices=24);bpy.context.object.data.materials.append(G[4]);new.append(bpy.context.object)
    rooms=[]
    COL=dict(bridge=(1,.75,.1),concourse=(.9,.9,.9),hangar=(.2,.6,1),hellpod_bay=(1,.35,.2),gun_deck_port=(.7,.2,.9),gun_deck_starboard=(.7,.2,.9))
    if ghost:
        for n,r in L.items():
            bpy.ops.mesh.primitive_cube_add(size=1,location=((r['x0']+r['x1'])/2,(r['y0']+r['y1'])/2+DY,r['floor']+r['height']/2+DZ));o=bpy.context.object;o.scale=(r['x1']-r['x0'],r['y1']-r['y0'],r['height']);o.data.materials.append(mat(n,COL.get(n,(.3,.8,.45)),1,1.0));rooms.append(o)
    w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;nt=w.node_tree;bg=nt.nodes['Background']
    tc=nt.nodes.new('ShaderNodeTexCoord');sx=nt.nodes.new('ShaderNodeSeparateXYZ');cr=nt.nodes.new('ShaderNodeValToRGB');nt.links.new(tc.outputs['Generated'],sx.inputs[0]);nt.links.new(sx.outputs['Z'],cr.inputs[0]);nt.links.new(cr.outputs[0],bg.inputs[0])
    e=cr.color_ramp.elements;e[0].position=.0;e[0].color=(.03,.09,.2,1);e[1].position=.10;e[1].color=(.004,.005,.01,1);k=cr.color_ramp.elements.new(.025);k.color=(.12,.25,.5,1);bg.inputs[1].default_value=1
    bpy.ops.object.light_add(type='SUN',rotation=(math.radians(125),0,math.radians(40)));bpy.context.object.data.energy=3
    bpy.ops.object.light_add(type='SUN',rotation=(math.radians(170),0,math.radians(-70)));bpy.context.object.data.energy=1.2
    cam=bpy.data.objects.new('c',bpy.data.cameras.new('c'));S.collection.objects.link(cam);S.camera=cam;cam.data.clip_start=1;cam.data.clip_end=30000
    S.render.engine='CYCLES';S.cycles.samples=48;S.cycles.use_denoising=True;S.cycles.transparent_max_bounces=24;S.view_settings.exposure=-1.3
    return S,cam,new,rooms
def look(cam,p,t,fov=None,ortho=None):
    cam.location=p;d=Vector(t)-Vector(p);cam.rotation_euler=d.to_track_quat('-Z','Z').to_euler()
    if ortho:cam.data.type='ORTHO';cam.data.ortho_scale=ortho
    else:cam.data.type='PERSP';cam.data.angle=math.radians(fov)
def rend(S,name,w,h):S.render.resolution_x=w;S.render.resolution_y=h;S.render.filepath=f'/tmp/{name}.png';bpy.ops.render.render(write_still=True);return Image.open(f'/tmp/{name}.png').convert('RGB')
fb=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',30);fs=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',23)
def cap(im,t,sub=()):
    D=ImageDraw.Draw(im);D.text((26,20),t,font=fb,fill=(255,255,255),stroke_width=2,stroke_fill=(0,0,0))
    for i,s in enumerate(sub):D.text((26,62+i*30),s,font=fs,fill=(225,228,235),stroke_width=2,stroke_fill=(0,0,0))
    return im
what=sys.argv[1:]
if 'out' in what:
    S,cam,new,_=scene(False)
    cam.data.type='ORTHO';cam.data.ortho_scale=3900;cam.matrix_world=Matrix(((0,0,-1,-6000),(-1,0,0,130),(0,1,0,-60),(0,0,0,1)));a=cap(rend(S,'a',2600,640),'New underside, whole Flagship from the side',['The command deck under the stern is now sized to the rooms: 228 m wide, 355 m long, 60 m thick (was 456 by 544 by 82).'])
    look(cam,(-520,-700,-640),(0,-1270,-330),fov=42);b=cap(rend(S,'b',1300,800),'From below and ahead',['Glazed bridge at the front, hellpod wells in the keel'])
    look(cam,(560,-1900,-560),(0,-1290,-330),fov=40);c=cap(rend(S,'c',1300,800),'From below and astern',['The hangar opens through the stern'])
    look(cam,(0,-1076,DZ+6),(0,0,DZ-50),fov=80);d=cap(rend(S,'d',1300,650),'View from the bridge, looking ahead',['Eye height on the bridge floor, hull at its real size'])
    look(cam,(0,-1076,DZ+6),(0,-300,DZ+330),fov=80);e=cap(rend(S,'e',1300,650),'View from the bridge, looking up',['The hull and the lit decks under it'])
    W=Image.new('RGB',(2600,640+800+650));W.paste(a,(0,0));W.paste(b,(0,640));W.paste(c,(1300,640));W.paste(d,(0,1440));W.paste(e,(1300,1440));W.save(OUT+'flagship-new-underside-fable-1.jpg',quality=90);print('out done')
if 'rooms' in what:
    S,cam,new,rooms=scene(True)
    for o in bpy.data.objects:
        if o.type=='MESH' and o not in new and o not in rooms:o.hide_render=True
    def lab(im,c,x,y,scale,W,H,side):
        D=ImageDraw.Draw(im)
        for n,r in L.items():
            p=Vector(((r['x0']+r['x1'])/2,(r['y0']+r['y1'])/2+DY,r['floor']+r['height']/2+DZ))-Vector(c);t=n.replace('_',' ').replace(' port','').replace(' starboard','')
            if side and n not in('bridge','concourse','hellpod_bay','hangar'):continue
            q=(W/2+p.dot(Vector(x))*W/scale,H/2-p.dot(Vector(y))*W/scale);bb=D.textbbox((0,0),t,font=fs);D.text((q[0]-bb[2]/2,q[1]-bb[3]/2),t,font=fs,fill=(0,0,0))
    c=(0,-1265,-390);cam.data.type='ORTHO';cam.data.ortho_scale=420;cam.matrix_world=Matrix(((0,1,0,0),(1,0,0,-1265),(0,0,-1,-3000),(0,0,0,1)))     # from below, bow to the right
    a=rend(S,'ra',1700,1000);lab(a,c,(0,1,0),(1,0,0),420,1700,1000,False);cap(a,'The rooms in the new command deck, seen from below (bow to the right)',['No room changes: same floor plan, same doors. 16 to 18 m of structure round them.'])
    cam.matrix_world=Matrix(((0,0,-1,-3000),(1,0,0,-1265),(0,1,0,-330),(0,0,0,1)));b=rend(S,'rb',1700,620);lab(b,(0,-1265,-330),(0,1,0),(0,0,1),420,1700,620,True);cap(b,'From the side',['The stepped neck above carries it 150 m below the hull, as today.'])
    W=Image.new('RGB',(1700,1620));W.paste(a,(0,0));W.paste(b,(0,1000));W.save(OUT+'flagship-new-underside-rooms-fable-1.jpg',quality=90);print('rooms done')
