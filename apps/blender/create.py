import bpy
import json
from pathlib import Path
from mathutils import Vector

root = Path(__file__).resolve().parent
src = root / '../../packages/gis/generated'
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = 1
doc = (src/'map.json').read_text()
info = json.loads(doc)
bpy.data.texts.new('map.json').write(doc)
palette = dict(Building='fafbff', Footprint='a7bace', Ground='e7e9e8', Park='accfa4',
               Forest='94b79c', Water='8bc4e0', Road='9faab9', Width='aebaca')
layers = {}
for key, color in palette.items():
    collection = bpy.data.collections.new(key)
    scene.collection.children.link(collection)
    mat = bpy.data.materials.new(key)
    mat.diffuse_color = [((int(color[i:i+2],16)/255+0.055)/1.055)**2.4 for i in (0,2,4)] + [1]
    mat.roughness = 0.88
    shader = mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = mat.diffuse_color
    shader.inputs['Roughness'].default_value = mat.roughness
    layers[key] = (collection,mat)

for item in json.loads((src/'meshes.json').read_text()):
    name = item['name']
    col,mat = layers[item['material']]
    obj_data = bpy.data.meshes.new(name)
    obj_data.from_pydata(item['vertices'], [], item['faces'])
    obj_data.update()
    # Planar UV projection along the dominant normal, including vertical walls.
    uv = obj_data.uv_layers.new()
    for f in obj_data.polygons:
        skip = max(range(3),key=lambda i: abs(f.normal[i]))
        for i in f.loop_indices:
            co = obj_data.vertices[obj_data.loops[i].vertex_index].co
            uv.data[i].uv = tuple(co[k]/100 for k in range(3) if k != skip)
    obj = bpy.data.objects.new(name, obj_data)
    obj_data.materials.append(mat)
    col.objects.link(obj)
    b = info['buildings'].get(name)
    if b:
        x,y = [a-o for a,o in zip(b['centroid'],info['origin'])]
        obj.location = (x,y,0)
        for v in obj_data.vertices:
            v.co -= obj.location
        for field in ('mapFloors','approvalDate'):
            if field in b:obj[field]=b[field]
        for k in ['name','unit','address','height','floors','register','area']:
            if b[k] is not None:
                obj[k] = b[k]
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            space = area.spaces.active
            space.clip_end = 12000
            space.clip_start = 0.15
            space.region_3d.view_distance = 1850
            space.region_3d.view_rotation = Vector((0.3,1,-1.4)).to_track_quat('-Z','Y')
            space.region_3d.view_perspective = 'ORTHO'
            space.shading.color_type = 'MATERIAL'
            space.shading.show_cavity = True
            space.overlay.show_floor = False
            space.overlay.show_axis_x = space.overlay.show_axis_y = False
path = root/'generated/Gwacheon.blend'
path.parent.mkdir(exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
