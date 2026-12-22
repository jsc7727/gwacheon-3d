"""Render each new end with the adjacent, previously verified 25 m strip."""
import bpy
from pathlib import Path
from mathutils import Vector
import sys

infra=Path(__file__).resolve().parent/'review-queue/infrastructure'
source=infra/'galhyeon-extensions/r1/city/Galhyeon-extensions.blend'
assert Path(bpy.data.filepath).resolve()==source
dest=Path(sys.argv[sys.argv.index('--')+1]).resolve()
dest.mkdir(exist_ok=False,parents=True)
scene=bpy.context.scene
assert scene['estimate'] and not scene['navigable']
bpy.ops.import_scene.gltf(filepath=str(infra/'galhyeon-approach/r1/city/Galhyeon-approach.glb'))
scene.world=bpy.data.worlds.new('Study sky')
scene.world.color=(.68,.76,.8)
bpy.ops.object.light_add(type='SUN')
sun=bpy.context.object
sun.rotation_euler=Vector((.45,.56,-.8)).to_track_quat('-Z','Y').to_euler()
sun.data.energy=2.9
sun.data.angle=.07
bpy.ops.object.camera_add()
camera=bpy.context.object
camera.data.type='ORTHO'
camera.data.clip_end=5000
scene.camera=camera
scene.render.engine='CYCLES'
scene.cycles.samples=5
scene.cycles.use_denoising=True
scene.cycles.max_bounces=2
scene.render.resolution_x=1260
scene.render.resolution_y=640
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
for name,point,view,span in (
    ('A1',(-596,88,16),(-615,-765,880),542),
    ('A2',(205,-469,16),(-510,-775,790),469),
    ('A1-seam',(-432,-56,7),(-115,-146,100),117),
    ('A2-seam',(56,-376,12.76),(-109,-157,121),117)):
    camera.location=Vector(point)+Vector(view)
    camera.rotation_euler=(-Vector(view)).to_track_quat('-Z','Y').to_euler()
    camera.data.ortho_scale=span
    scene.render.filepath=str(dest/(name+'.png'))
    bpy.ops.render.render(write_still=True)
