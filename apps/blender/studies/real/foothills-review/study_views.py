"""Complement the detail cameras with uncropped, sunlit standalone views."""
from pathlib import Path
import bpy, sys, hashlib, json
from mathutils import Vector
import numpy as np

def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()

views={
    'B_13971':{'street':((1,-.105,.05),46), 'hall':((.94,-.66,.39),50), 'north':((.89,.76,.52),45)},
    'B_11460':{'garden':((.77,-.92,1.04),53), 'entry':((.89,-.94,.14),52), 'skylight':((.08,-.12,1),55)}
}
base=Path(__file__).resolve().parents[3]
key=sys.argv[sys.argv.index('--')+1]
folder=base/'review-queue/20261216-foothills/refinements'/key/'v1'
proof=json.loads((folder/'verification.json').read_text())
src=Path(bpy.data.filepath)
assert src==folder/(key+'.blend') and proof['blendSHA256']==sha(src)
assert proof['approved'] is False
scene=bpy.context.scene
origin=scene.objects['Study_'+key].location.copy()
mid=origin+Vector((0,0,proof['height']*.49))
def vertices(obj):
    xyz=np.empty(3*len(obj.data.vertices),dtype='f')
    obj.data.vertices.foreach_get('co',xyz)
    return xyz.reshape(-1,3) @ np.asarray(obj.matrix_world.to_3x3()).T + np.array(obj.matrix_world.translation-mid)
points=np.concatenate([vertices(o) for o in scene.objects if o.type=='MESH'])
dest=folder/'day'
scene.render.engine='CYCLES'
scene.cycles.samples=56
scene.cycles.use_denoising=True
scene.cycles.max_bounces=6
scene.render.resolution_x=1664
scene.render.resolution_y=1120
scene.render.resolution_percentage=100
scene.render.use_persistent_data=True
scene.render.image_settings.file_format='PNG'
if sys.platform=='darwin':
    prefs=bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='METAL'
    prefs.refresh_devices()
    if any(d.type=='METAL' for d in prefs.devices):
        for d in prefs.devices:d.use=d.type=='METAL'
        scene.cycles.device='GPU'
# Render-only reference plane. No site landscaping or terrain is inferred.
bpy.ops.mesh.primitive_plane_add(size=1600,location=origin-Vector((0,0,.035)))
plane=bpy.context.object
m=bpy.data.materials.new('Pale warm stone')
m.diffuse_color=(.38,.355,.307,1)
plane.data.materials.append(m)
world=bpy.data.worlds.new('Daylight')
scene.world=world
if not world.use_nodes:world.use_nodes=True
nodes=world.node_tree.nodes
sky=nodes.new('ShaderNodeTexSky')
sky.sky_type='HOSEK_WILKIE'
sky.turbidity=3.1
light=Vector((.94,-.56,1.105)).normalized()
sky.sun_direction=light
bg=nodes.get('Background')
bg.inputs[1].default_value=1.18
world.node_tree.links.new(sky.outputs[0],bg.inputs[0])
bpy.ops.object.light_add(type='SUN',location=origin+light*32)
sun=bpy.context.object
sun.data.energy=3.47
sun.data.angle=.049
sun.rotation_euler=(-light).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add()
cam=bpy.context.object
cam.data.clip_end=4000
scene.camera=cam
data={}
for name,(direction,lens) in views[key].items():
    cam.data.lens=lens
    v=Vector(direction).normalized()
    cam.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler()
    # Fit projected mesh vertices. The swept roof corners and the stairwell
    # occupy opposite sides of their bounding boxes, at different heights.
    local=points @ np.asarray(cam.rotation_euler.to_matrix())
    slope=np.max(np.abs(np.asarray(cam.data.view_frame(scene=scene)))[:,:2],axis=0)
    slope/=abs(cam.data.view_frame(scene=scene)[0].z)
    margin=np.array([.875,.837])
    distance=(local[:,2]+(np.abs(local[:,:2])/(slope*margin)).max(axis=1)).max()+.025
    cam.location=mid+v*float(distance)
    bpy.context.view_layer.update()
    xyz=points @ np.asarray(cam.matrix_world.to_3x3()) - np.array(cam.matrix_world.to_3x3().transposed()@(cam.location-mid))
    assert (xyz[:,2]<0).all()
    fit=np.max(abs(xyz[:,:2]/xyz[:,2,None]/slope),axis=0)
    assert (fit<=margin).all(),(name,fit,distance)
    if not data:dest.mkdir(exist_ok=False)
    png=dest/(name+'.png')
    scene.render.filepath=str(png)
    bpy.ops.render.render(write_still=True)
    data[name]=dict(sha256=sha(png),eye=list(cam.location-origin),target=list(mid-origin),lens=lens,
                    maxRelativeExtent=fit.tolist())
assert sha(src)==proof['blendSHA256']
(dest/'record.json').write_text(json.dumps(dict(source=sha(src),renderer=sha(Path(__file__)),
    views=data,approved=False,applied=False),indent=2)+'\n')
