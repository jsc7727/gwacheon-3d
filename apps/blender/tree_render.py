"""Render the actual high-resolution tree for the distant web LOD.

Run with blender -b Zelkova.blend --python tree_render.py. The square is
8 m wide, centred 3.6 m above the trunk base. No change to the .blend.
"""
from pathlib import Path
import bpy
from mathutils import Vector

scene = bpy.context.scene
tree = bpy.data.objects['TreeNear']
bpy.data.objects['TreeFar'].hide_render = True
assert not tree.hide_render
bpy.ops.object.camera_add(location=(0, -30, 3.6))
cam = bpy.context.object
scene.camera = cam
cam.rotation_euler = Vector((0, 1, 0)).to_track_quat('-Z', 'Y').to_euler()
cam.data.type = 'ORTHO'
cam.data.ortho_scale = 8.
assert max(abs(v.co.x) for v in tree.data.vertices) < 4
bpy.ops.object.light_add(type='SUN', location=(8, -4, 8))
sun = bpy.context.object
sun.rotation_euler = Vector((.52, .31, -.89)).to_track_quat('-Z', 'Y').to_euler()
sun.data.energy = 3.4
sun.data.angle = .094
scene.world = bpy.data.worlds.new('Sky')
scene.world.color = (.57, .69, .82)
scene.render.engine = 'CYCLES'
scene.cycles.samples = 14
scene.cycles.max_bounces = 3
scene.cycles.use_denoising = True
scene.render.film_transparent = True
scene.render.resolution_x = scene.render.resolution_y = 512
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.render.filepath = str(Path(__file__).resolve().parents[2] / 'packages/assets/Zelkova.png')
bpy.ops.render.render(write_still=True)
