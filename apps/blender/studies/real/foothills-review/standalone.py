"""Save one isolated study, reopen it, check the actual mesh, then render.

Blender --background --factory-startup --disable-autoexec --python-exit-code 1
        --python standalone.py -- B_13971 v1
Input GLBs, review decisions and all live map files remain read only.
"""
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

import bpy
from mathutils import Vector
import numpy as np

BASE=Path(__file__).resolve().parents[3]
GROUP=BASE/'review-queue/20261216-foothills'
STUDIES={
    'B_13971':('centered',11072,{
        'east':((19.2,-2,4.2),(0,0,4.25),42),
        'door':((14.2,1.4,2.45),(9.25,1.2,2.94),27),
        'folds':((20,-18,11.6),(0,0,4),31),
        'ridge':((-14.4,-16,29),(0,0,4),36),
        'return':((-19,16,11),(0,0,3.6),31)}),
    'B_11460':('house',27210,{
        'terraces':((24,-29,28),(0,0,4.2),42),
        'front':((1,-29,4.1),(0,0,4.1),34),
        'east':((30,-4,9),(0,0,4.75),32),
        'rear':((-21,25,16),(0,0,4.3),36),
        'lightwell':((1,-1,42),(0,0,4.4),37),
        'court':((8,-6,21),(0,0,5.5),35)}),
}

def digest(f):
    with f.open('rb') as s:
        return hashlib.file_digest(s,'sha256').hexdigest()

def read(f):
    return json.loads(f.read_text(encoding='utf8'))

def verify(key,glb,origin,height,expected):
    data=glb.read_bytes()
    size=struct.unpack_from('<I',data,12)[0]
    src=json.loads(data[20:20+size])
    def array(i):
        acc=src['accessors'][i]
        view=src['bufferViews'][acc['bufferView']]
        assert 'byteStride' not in view
        dtype={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[acc['componentType']]
        count=acc['count']*(3 if acc['type']=='VEC3' else 1)
        return np.frombuffer(data,dtype,count,28+size+view.get('byteOffset',0)+acc.get('byteOffset',0)).copy()
    nodes={n['name']:n for n in src['nodes']}
    meshes={o.name:o for o in bpy.context.scene.objects if o.type=='MESH'}
    assert nodes.keys()==meshes.keys()
    triangles=0
    maximum=-float('inf')
    max_error=0
    for name,obj in meshes.items():
        assert obj['buildingId']==key and not obj['approved'] and not obj['applied']
        assert obj.parent.name=='Study_'+key
        assert (obj.matrix_world.translation-origin).length<.0001
        assert np.max(abs(np.asarray(obj.matrix_world.to_3x3())-np.eye(3)))<.000001
        v=np.empty(len(obj.data.vertices)*3,dtype=np.float32)
        obj.data.vertices.foreach_get('co',v)
        v=v.reshape(-1,3)
        maximum=max(maximum,float(v[:,2].max()))
        faces=np.empty(len(obj.data.polygons)*3,dtype=np.int32)
        obj.data.polygons.foreach_get('vertices',faces)
        slots=np.empty(len(obj.data.polygons),dtype=np.int32)
        obj.data.polygons.foreach_get('material_index',slots)
        for p in src['meshes'][nodes[name]['mesh']]['primitives']:
            verts=array(p['attributes']['POSITION']).reshape(-1,3)[:,[0,2,1]]
            verts[:,1]*=-1
            if 'indices' in p:verts=verts[array(p['indices'])]
            material=src['materials'][p['material']]['name']
            m=obj.data.materials.find(material)
            assert m>=0,(name,material)
            local=v[faces.reshape(-1,3)[slots==m].flatten()]
            assert local.shape==verts.shape,(name,material,local.shape,verts.shape)
            error=float(np.max(abs(verts-local)))
            assert error<.00001,(name,material,error)
            max_error=max(error,max_error)
        triangles+=len(obj.data.polygons)
    assert abs(maximum-height)<.0002 and triangles==expected,(maximum,height,triangles)
    return dict(objects=len(nodes),triangles=triangles,highestLocalM=maximum,maximumCornerErrorM=max_error)

def build(key,version):
    assert key in STUDIES and re.fullmatch(r'v[1-9][0-9]*',version)
    stem,expected,views=STUDIES[key]
    root=GROUP/'refinements'/key
    src=root/(key+'-'+stem+'.glb')
    source=read(root/'inspection.json')
    assert digest(src)==source['glbSHA256'] and source['buildingId']==key and source['approved'] is False
    assert read(GROUP/'r2/decisions'/(key+'.json'))['result']=='held'
    meta=read(GROUP/'baseline/map.json')['buildings'][key]
    e,n=meta['centroid']
    origin=Vector((e-198450,n-534750,meta['groundM']-55))
    out=root/version
    out.mkdir(exist_ok=False)
    blend=out/(key+'.blend')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ctx=bpy.context
    scene=ctx.scene
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=1.
    bpy.ops.import_scene.gltf(filepath=str(src),merge_vertices=False,import_shading='NORMALS')
    scene=ctx.scene
    meshes=[o for o in scene.objects if o.type=='MESH']
    assert all(not o.parent for o in meshes)
    pivot=bpy.data.objects.new('Study_'+key,None)
    pivot.location=origin
    scene.collection.objects.link(pivot)
    for o in meshes:
        assert (o.location-origin).length<.0001,(o.name,o.location,origin)
        o.location=(0,0,0)
        o.parent=pivot
    for obj in [pivot,*meshes]:
        obj['buildingId']=key
        obj['approved']=obj['applied']=False
        obj['reviewStatus']='trial-only'
    pivot['crs']='EPSG:5186'
    pivot['source_easting']=e
    pivot['source_northing']=n
    for field in ('address','height','groundM','register','floors'):
        pivot[field]=meta[field]
    pivot['sourceGLB']=source['glbSHA256']
    bpy.ops.object.select_all(action='DESELECT')
    ctx.view_layer.objects.active=pivot
    pivot.select_set(True)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                space=area.spaces.active
                space.clip_start=.01
                space.clip_end=5000
                space.region_3d.view_location=origin+Vector((0,0,4))
                space.region_3d.view_distance=29
                space.overlay.show_overlays=False
                space.shading.color_type='MATERIAL'
    ctx.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(blend),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    bpy.context.view_layer.update()
    checks=verify(key,src,origin,meta['height'],expected)
    print('Reopened',blend,checks,flush=True)

    # Lighting, background and cameras exist only during inspection.
    scene.render.engine='CYCLES'
    scene.cycles.samples=36
    scene.cycles.max_bounces=6
    scene.cycles.use_denoising=True
    scene.render.use_persistent_data=True
    if sys.platform=='darwin':
        prefs=bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type='METAL'
        prefs.refresh_devices()
        if any(d.type=='METAL' for d in prefs.devices):
            for dev in prefs.devices:dev.use=dev.type=='METAL'
            scene.cycles.device='GPU'
    scene.render.resolution_x=1440
    scene.render.resolution_y=990
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.world=bpy.data.worlds.new('Daylight')
    scene.world.color=(.67,.78,.96)
    bpy.ops.object.light_add(type='SUN')
    sun=bpy.context.object
    sun.data.energy=3.6
    sun.data.angle=.095
    bpy.ops.mesh.primitive_plane_add(size=190,location=origin-Vector((0,0,.095)))
    bg=bpy.data.materials.new('Study ground')
    bg.diffuse_color=(.53,.55,.55,1)
    bpy.context.object.data.materials.append(bg)
    bpy.ops.object.camera_add()
    cam=bpy.context.object
    scene.camera=cam
    for label,(eye,target,lens) in views.items():
        cam.location=origin+Vector(eye)
        cam.rotation_euler=(Vector(target)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
        cam.data.lens=lens
        sun.rotation_euler=(-Vector((.83 if eye[0]>0 else -.72, -.56 if eye[1]<0 else .48,1.25))).to_track_quat('-Z','Y').to_euler()
        scene.render.filepath=str(out/(label+'.png'))
        bpy.ops.render.render(write_still=True)
    proof=dict(buildingId=key,originENU=list(origin),register=meta['register'],groundM=meta['groundM'],
               height=meta['height'],sourceSHA256=digest(src),blendSHA256=digest(blend),generatorSHA256=digest(Path(__file__)),
               cameras=views,renders={name:digest(out/(name+'.png')) for name in views},
               status='trial-only',approved=False,applied=False,checks=checks)
    (out/'verification.json').write_text(json.dumps(proof,indent=2,ensure_ascii=False)+'\n')

if __name__=='__main__':
    build(*sys.argv[sys.argv.index('--')+1:])
