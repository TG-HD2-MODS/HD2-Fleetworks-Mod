"""the view out of the bridge windows at the hull's real size. view_fable.py OUT x y z [pitch] [fov]"""
import bpy,sys,math
from mathutils import Vector,Euler
F='/mnt/project-files/super-heavy-weaponry/flagship/';a=sys.argv[1:];out=a[0];p=[float(x) for x in a[1:4]];pitch=float(a[4]) if len(a)>4 else -8;fov=float(a[5]) if len(a)>5 else 75
bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene
for n in('hull','citadel','guns','systems','bow_gun'):bpy.ops.import_scene.gltf(filepath=F+f'final/2k/models/flagship_{n}.glb')
for o in list(bpy.data.objects):
    if o.type!='MESH' or 'lod' in o.name:bpy.data.objects.remove(o)
if len(a)>6:exec(open(a[6]).read())
w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;nt=w.node_tree;bg=nt.nodes['Background']
tc=nt.nodes.new('ShaderNodeTexCoord');sx=nt.nodes.new('ShaderNodeSeparateXYZ');cr=nt.nodes.new('ShaderNodeValToRGB');nt.links.new(tc.outputs['Generated'],sx.inputs[0]);nt.links.new(sx.outputs['Z'],cr.inputs[0]);nt.links.new(cr.outputs[0],bg.inputs[0])
e=cr.color_ramp.elements;e[0].position=.0;e[0].color=(.10,.28,.55,1);e[1].position=.10;e[1].color=(.003,.004,.008,1);k=cr.color_ramp.elements.new(.025);k.color=(.35,.6,.95,1);bg.inputs[1].default_value=1.2   # a planet's limb below, space above
bpy.ops.object.light_add(type='SUN',rotation=(math.radians(120),0,math.radians(40)));bpy.context.object.data.energy=5
bpy.ops.object.light_add(type='SUN',rotation=(math.radians(165),0,math.radians(-60)));bpy.context.object.data.energy=1.2
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c'));S.collection.objects.link(cam);S.camera=cam;cam.location=p;cam.rotation_euler=Euler((math.radians(90+pitch),0,0));cam.data.angle=math.radians(fov);cam.data.clip_start=1;cam.data.clip_end=20000
S.render.engine='CYCLES';S.cycles.samples=40;S.cycles.use_denoising=True;S.render.resolution_x=1280;S.render.resolution_y=640;S.view_settings.exposure=0.6;S.render.filepath=out;bpy.ops.render.render(write_still=True)
