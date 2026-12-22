"""Render a daylight inspection plate from the exact Blender city file."""
import bpy
from mathutils import Vector
from pathlib import Path
scene=bpy.context.scene
base=bpy.data.objects['Ground']
bpy.ops.mesh.primitive_plane_add(size=8500, location=(0,0,-.55))
apron=bpy.context.object
material=bpy.data.materials.new('Backdrop')
material.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.56,.68,.74,1)
apron.data.materials.append(material)
bpy.ops.object.camera_add(location=(535,-1880,1610))
cam=bpy.context.object
cam.data.type='ORTHO'
cam.data.ortho_scale=2020
cam.data.clip_end=6000
cam.rotation_euler=(Vector((0,0,6))-cam.location).to_track_quat('-Z','Y').to_euler()
scene.camera=cam
bpy.ops.object.light_add(type='SUN', location=(0,0,800))
sun=bpy.context.object
sun.rotation_euler=Vector((.78,.58,-1.14)).to_track_quat('-Z','Y').to_euler()
sun.data.energy=3.25
sun.data.color=(1,.92,.82)
sun.data.angle=.085
scene.world=bpy.data.worlds.new('Diffuse sky')
scene.world.color=(.61,.72,.98)
scene.render.engine='CYCLES'
scene.cycles.samples=8
scene.cycles.max_bounces=3
scene.cycles.use_denoising=True
scene.render.resolution_x=2000
scene.render.resolution_y=1340
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.filepath=str(Path(__file__).resolve().parent/'studies/Gwacheon.png')
bpy.ops.render.render(write_still=True)
