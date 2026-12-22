"""Open Gwacheon-Day.blend headlessly, extract one local model and render a reference."""
import bpy
from pathlib import Path
from mathutils import Vector
import sys

key=sys.argv[sys.argv.index('--')+1]
scene=bpy.context.scene
building=bpy.data.objects[key]
real='terrain' in __import__('json').loads(bpy.data.texts['map.json'].as_string())
folder=Path(__file__).resolve().parent/'studies'
if real:folder=folder/'real'
folder.mkdir(exist_ok=True,parents=True)
# Remove unrelated objects only from this in-memory copy.
unrelated=[o for o in scene.objects if o!=building and o.get('buildingId')!=key]
bpy.data.batch_remove(ids=unrelated)
bpy.data.orphans_purge(do_recursive=True)
building.location=(0,0,0)
bpy.context.view_layer.update()
bounds=[Vector(v) for v in building.bound_box]
center=sum(bounds,Vector())/8
view=Vector({'B_12873':(.68,-1,.42),'B_11211':(-.52,-1,.44)}.get(key,(.63,-1,.38))).normalized()
if 'street_bearing' in building:
    from math import radians,sin,cos
    heading=radians(building['street_bearing']+30)
    view=Vector((-sin(heading),-cos(heading),.42)).normalized()
bpy.ops.object.camera_add(location=center+view*350)
camera=bpy.context.object
camera.rotation_euler=(-view).to_track_quat('-Z','Y').to_euler()
camera.data.type='ORTHO'
camera.data.clip_end=18000
scene.camera=camera
bpy.context.view_layer.update()
pts=[camera.matrix_world.inverted() @ p for p in bounds]
camera.data.ortho_scale=2.22*max(max(abs(p.x),abs(p.y)*1.5) for p in pts)
bpy.ops.mesh.primitive_plane_add(size=15000,location=(0,0,-.03))
floor=bpy.context.object
floor.visible_glossy=False
floor.name='Studio floor'
mat=bpy.data.materials.new('Studio')
mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.31,.35,.39,1)
floor.data.materials.append(mat)
bpy.ops.object.light_add(type='SUN',location=(60,-100,150))
light=bpy.context.object
light.rotation_euler=Vector((-.65,1,-1.4)).to_track_quat('-Z','Y').to_euler()
light.data.energy=3.4
light.data.angle=.14
light.data.color=(1,.93,.81)
if not real:
    scene.world=bpy.data.worlds.new('Day sky')
    scene.world.color=(.68,.8,1)
else:
    light.rotation_euler=(-view-Vector((.36,-.34,1.2))).to_track_quat('-Z','Y').to_euler()
    light.data.energy=2.6
    light.data.angle=.048
    camera.data.type='PERSP'
    camera.data.lens=56
    camera.location=center+view*(camera.data.ortho_scale*1.9)
    scene.view_settings.exposure=-.43
    scene.render.filepath=str(folder/(key+'.png'))
scene.render.engine='CYCLES'
scene.cycles.samples=24 if real else 16
scene.cycles.max_bounces=4
scene.cycles.use_denoising=True
scene.render.resolution_x=1440
scene.render.resolution_y=960
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.filepath='//'+key+'.png'
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_perspective='CAMERA'
        area.spaces.active.overlay.show_overlays=False
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.objects.active=building
building.select_set(True)
bpy.ops.wm.save_as_mainfile(filepath=str(folder/(key+'.blend')),compress=True)
bpy.ops.render.render(write_still=True)
