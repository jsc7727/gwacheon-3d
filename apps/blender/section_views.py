"""Render a disposable copy of the isolated section. Leave city and asset unchanged."""
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

file = Path(bpy.data.filepath)
folder = file.parent
meta = json.loads((folder/'metadata.json').read_text())
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

assert bpy.app.background and file.name == 'section.blend'
assert digest(file) == meta['sha256'][file.name]
output = folder/sys.argv[sys.argv.index('--')+1]
assert output.parent.resolve() == folder.resolve()
output.mkdir(exist_ok=False)

scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 15
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 5
scene.cycles.transparent_max_bounces = 12
scene.render.image_settings.file_format = 'PNG'
scene.render.resolution_percentage = 100
scene.world = bpy.data.worlds.new('Soft daylight')
scene.world.use_nodes = True
world = scene.world.node_tree
ambient = world.nodes.get('Background')
ambient.inputs[0].default_value = (.73,.84,.99,1)
ambient.inputs[1].default_value = .91
visible = world.nodes.new('ShaderNodeBackground')
visible.inputs[0].default_value = (.87,.94,1.,1)
visible.inputs[1].default_value = 1.98
background = world.nodes.new('ShaderNodeMixShader')
world.links.new(world.nodes.new('ShaderNodeLightPath').outputs['Is Camera Ray'],background.inputs[0])
world.links.new(ambient.outputs[0],background.inputs[1])
world.links.new(visible.outputs[0],background.inputs[2])
world.links.new(background.outputs[0],world.nodes.get('World Output').inputs['Surface'])
bpy.ops.object.light_add(type='AREA', location=(6,-11,6))
fill = bpy.context.object
fill.rotation_euler = Vector((-.09,.94,-.2)).to_track_quat('-Z','Y').to_euler()
fill.data.shape = 'RECTANGLE'
fill.data.size = 22
fill.data.size_y = 6
fill.data.energy = 940
bpy.ops.object.light_add(type='SUN', location=(7,-9,14))
sun = bpy.context.object
sun.rotation_euler = Vector((-.43,.57,-.81)).to_track_quat('-Z','Y').to_euler()
sun.data.energy = 3.15
sun.data.angle = .079
sun.data.color = (1,.925,.842)
bpy.ops.object.camera_add()
cam = scene.camera = bpy.context.object
shots = {
    'section': ((0,-35,3.5),(0,0,3.5), 'ORTHO', 35, 1812, 540),
    'oblique': ((23,-40,17),(0,0,3.1), 'PERSP', 43, 1512, 790),
    'lane': ((7,-9.7,1.54),(7,0,3.58), 'PERSP', 18, 1280, 786),
}
report = dict(input=meta['sha256'], script=digest(Path(__file__)), frames={})
for name,(eye,target,lens,scale,w,h) in shots.items():
    cam.location = eye
    cam.rotation_euler = (Vector(target)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
    cam.data.type = lens
    if lens == 'ORTHO':
        cam.data.ortho_scale = scale
    else:
        cam.data.lens = scale
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    dest = output/(name+'.png')
    scene.render.filepath = str(dest)
    bpy.ops.render.render(write_still=True)
    report['frames'][name] = dict(eye=eye,target=target,projection=lens,scale=scale,sha256=digest(dest))
(output/'views.json').write_text(json.dumps(report,indent=2)+'\n')
