import bpy
import json
from pathlib import Path

root = Path(__file__).resolve().parent
out = root/'../../packages/assets'
info = json.loads(bpy.data.texts['map.json'].as_string())
missing = set(info['buildings']) - set(bpy.context.scene.objects.keys())
if missing:
    raise ValueError(f'Lost GIS identifiers: {sorted(missing)}')
style = json.loads(bpy.data.texts['daylight.json'].as_string())
style['colors'] = {mat.name:''.join(f'{round(max(0,1.055*c**(1/2.4)-.055)*255):02x}' for c in mat.diffuse_color[:3])
                   for mat in bpy.data.materials if mat.users and mat.name in style['colors']}
# Sidecar maps are shared between materials. Strip node graphs in memory only
# so FBX and glTF carry identical UVs, base tint and scalar fallbacks.
for name,profile in style['surfaces'].items():
    mat=bpy.data.materials.get(name)
    if not mat:continue
    tree=mat.node_tree
    for node in list(tree.nodes):
        if node.type not in ('BSDF_PRINCIPLED','OUTPUT_MATERIAL'):tree.nodes.remove(node)
    bsdf=tree.nodes.get('Principled BSDF')
    bsdf.inputs['Coat Weight'].default_value=0
    bsdf.inputs['Base Color'].default_value=mat.diffuse_color
bpy.context.view_layer.update()
bounds=[(ob.matrix_world.translation.z+v[2]) for ob in bpy.context.scene.objects
        if ob.type=='MESH' and ob.get('layer') not in ('Entry','Equipment') for v in ob.bound_box]
style['heightSpanM']=max(bounds)-min(bounds)
(out/'daylight.json').write_text(json.dumps(style,indent=2)+'\n')
# Unparent only in this disposable background session. Preserve transforms
# and Blender's editable hierarchy in the saved file.
bpy.context.view_layer.update()
parts=[(o,o.matrix_world.copy()) for o in bpy.context.scene.objects if o.get('buildingId')]
for obj,world in parts:
    obj.hide_set(False)
    obj.hide_render=False
    obj.parent=None
    obj.matrix_world=world
bpy.context.view_layer.update()
bpy.ops.export_scene.gltf(filepath=str(out/'Gwacheon.glb'),export_format='GLB',
    export_yup=True,export_apply=True,export_animations=False,export_extras=True)
import sys
if '--map-only' not in sys.argv:
    # Leave speculative door and HVAC placement out of the Unreal city scene.
    sys.path.insert(0,str(root))
    import fbx_batch
    index=fbx_batch.batch(style['surfaces'])
    (out/'fbx-ranges.json').write_text(json.dumps(index))
    bpy.ops.export_scene.fbx(filepath=str(out/'Gwacheon.fbx'), object_types={'MESH'},use_selection=True,
        apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS',
        axis_forward='-Y', axis_up='Z', mesh_smooth_type="FACE", use_tspace=True, bake_anim=False, use_mesh_modifiers=True)
(out/'map.json').write_text(json.dumps(info, ensure_ascii=False, indent=2)+'\n')
