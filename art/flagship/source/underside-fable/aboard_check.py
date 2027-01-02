import bpy,json,numpy as np,math
from mathutils import Vector
F='/mnt/project-files/super-heavy-weaponry/flagship/underside-fable/aboard/';R=json.load(open('/home/user/ship/aboard/report.json'));bpy.ops.wm.read_factory_settings(use_empty=True)
for u in('hull','citadel','guns','systems','bow_gun'):bpy.ops.import_scene.gltf(filepath=F+f'aboard_{u}.glb')
bad=0;bpy.context.view_layer.update()
for o in bpy.data.objects:
    if o.type!='MESH':continue
    v=np.empty(len(o.data.vertices)*3);o.data.vertices.foreach_get('co',v);v=v.reshape(-1,3);W=np.array(o.matrix_world);v=v@W[:3,:3].T+W[:3,3]
    t=np.empty(len(o.data.loop_triangles)*3,int) if o.data.loop_triangles else None;o.data.calc_loop_triangles();t=np.empty(len(o.data.loop_triangles)*3,np.int32);o.data.loop_triangles.foreach_get('vertices',t);c=v[t.reshape(-1,3)].mean(1)
    for b in R['boxes']:bad+=int(((c[:,0]>b[0]+.01)&(c[:,0]<b[1]-.01)&(c[:,1]>b[2]+.01)&(c[:,1]<b[3]-.01)&(c[:,2]>b[4]+.01)&(c[:,2]<b[5]-.01)).sum())
    if 'lod' in o.name:o.hide_render=True
print('triangles inside a room box:',bad)
S=bpy.context.scene;w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.02,.04,.09,1)
bpy.ops.object.light_add(type='SUN',rotation=(math.radians(125),0,math.radians(40)));bpy.context.object.data.energy=3;bpy.ops.object.light_add(type='SUN',rotation=(math.radians(170),0,math.radians(-70)));bpy.context.object.data.energy=1.5
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c'));S.collection.objects.link(cam);S.camera=cam;cam.data.clip_start=.5;cam.data.clip_end=30000;cam.data.angle=math.radians(85)
S.render.engine='CYCLES';S.cycles.samples=24;S.cycles.use_denoising=True;S.render.resolution_x=900;S.render.resolution_y=500;S.view_settings.exposure=-1
for n,p,t in(('fwd',(0,-1105,-398),(0,0,-430)),('up',(0,-1105,-398),(0,-600,-150)),('aft',(0,-1300,-396),(0,-3000,-430)),('floor',(0,-1117,-402),(0,-1117,-900))):
    cam.location=p;cam.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Z').to_euler();S.render.filepath=f'/home/user/ship/aboard/{n}.png';bpy.ops.render.render(write_still=True)
