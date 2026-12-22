"""Editable ENU extension + Y-up GLB. Operate on a new empty scene only.
blender -b --factory-startup --python-exit-code 1 --python galhyeon_extension_copy.py -- geometry.json NEW_DIR
"""
import hashlib
import json
from pathlib import Path
import sys
import bpy
from mathutils import Vector

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def make(path,out):
    assert not bpy.data.filepath and path.is_file()
    data=json.loads(path.read_text())
    assert data['estimate'] and not data['approved'] and not data['applied']
    assert tuple(data['origin'])==(198450,534750) and data['datumM']==55
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=1
    scene['sourceSHA256']=sha(path)
    scene['crs']='EPSG:5186'
    scene['originEN']=[198450.,534750.]
    scene['estimate']=True
    scene['applied']=scene['approved']=scene['navigable']=False
    scene['datumM']=55.
    out.mkdir(exist_ok=False,parents=True)
    mats={}
    for name,value in data['materials'].items():
        r,g,b,metal,rough,opacity=value
        rgba=(r,g,b,opacity)
        mat=bpy.data.materials.new(name)
        mat.diffuse_color=rgba
        mat.use_nodes=True
        bsdf=mat.node_tree.nodes.get('Principled BSDF')
        for k,v in [('Base Color',rgba),('Metallic',metal),('Roughness',rough),('Alpha',rgba[3])]:
            bsdf.inputs[k].default_value=v
        mat.use_backface_culling=False
        mats[name]=mat
    groups={}
    report=[]
    for k,item in enumerate(data['parts']):
        key=item['end']+'-'+item.get('category','road')
        if key not in groups:
            groups[key]=bpy.data.collections.new(key)
            scene.collection.children.link(groups[key])
        v=item['vertices']
        f=item['faces']
        assert v and f and all(len(t)==3 for t in f)
        pivot=Vector([round(sum(axis)/len(v),3) for axis in zip(*v)])
        mesh=bpy.data.meshes.new(item['name'])
        mesh.from_pydata([Vector(x)-pivot for x in v],[],f)
        assert not mesh.validate(),item['name']
        mesh.update()
        ob=bpy.data.objects.new(item['name'],mesh)
        ob.location=pivot
        groups[key].objects.link(ob)
        mesh.materials.append(mats[item['material']])
        ob['partIndex']=k
        ob['end']=item['end']
        ob['category']=item.get('category','road')
        ob['estimate']=True
        ob['approved']=ob['applied']=ob['navigable']=False
        report.append([ob.name,len(mesh.vertices),len(mesh.polygons)])
    bpy.context.view_layer.update()
    blend=out/'Galhyeon-extensions.blend'
    glb=out/'Galhyeon-extensions.glb'
    bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(blend),load_ui=False,use_scripts=False)
    assert len(bpy.context.scene.objects)==len(report)
    for ob in bpy.context.scene.objects:
        row=report[ob['partIndex']]
        assert row==[ob.name,len(ob.data.vertices),len(ob.data.polygons)]
    bpy.ops.export_scene.gltf(filepath=str(glb),export_format='GLB',export_yup=True,export_normals=False,
        export_texcoords=False,export_extras=True,export_animations=False,export_apply=True)
    check=dict(crs='EPSG:5186',origin=[198450,534750],datumM=55,estimate=True,approved=False,applied=False,
               navigable=False,sourceSHA256=sha(path),codeSHA256=sha(Path(__file__)),
               blendSHA256=sha(blend),glbSHA256=sha(glb),triangles=sum(x[2] for x in report),parts=len(report))
    (out/'export.json').write_text(json.dumps(check,indent=2)+'\n')
    print(check)


if __name__=='__main__':
    source,output=sys.argv[sys.argv.index('--')+1:]
    make(Path(source).resolve(),Path(output).resolve())
