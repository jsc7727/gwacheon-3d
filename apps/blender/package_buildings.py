"""Turn the split scenes into ordinary .blend files with a fitted material viewport."""
import bpy
import csv,json,sys
from pathlib import Path
from zipfile import ZipFile,ZIP_STORED
from mathutils import Vector, Matrix
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from building_patch import selection,require
patch=selection(root)
folder=patch.stage if patch else root/'generated'
src=folder/'buildings'
out=folder/'editable'
out.mkdir(parents=True,exist_ok=True)
index=src/'목록.csv'
rows=list(csv.reader(index.open(encoding='utf-8-sig')))[1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
dependencies={}
for row in rows:
    key,filename=row[0],row[7]
    if not filename or (patch and key not in patch.ids):continue
    with bpy.data.libraries.load(str(src/filename),link=False) as (inp,loaded):
        loaded.objects=inp.objects
    for item in loaded.objects:
        scene.collection.objects.link(item)
        item.name=item.name.removesuffix('.001')
        if item.parent:
            item.data.transform(Matrix.Translation(item.location))
            item.location=(0,0,0)
    parent=bpy.data.objects[key]
    bpy.context.view_layer.update()
    assert len(scene.objects)>1 and parent.dimensions.z>0
    center=sum([Vector(v) for v in parent.bound_box],Vector())/8
    for ob in scene.objects:
        lo,hi=ob.bound_box[0],ob.bound_box[6]
        assert (Vector(lo)-center).length<parent.dimensions.length+6, (key,ob.name)
        assert (Vector(hi)-center).length<parent.dimensions.length+6, (key,ob.name)
    for area in bpy.context.screen.areas:
        if area.type!='VIEW_3D':continue
        space=area.spaces.active
        view=space.region_3d
        view.view_perspective='ORTHO'
        view.view_location=center
        view.view_rotation=Vector((-.6,1,-.48)).to_track_quat('-Z','Y')
        view.view_distance=parent.dimensions.length*1.32
        space.overlay.show_overlays=False
        space.shading.color_type='MATERIAL'
        space.shading.show_cavity=True
        space.shading.show_shadows=True
        space.clip_end=5000
    parent.select_set(True)
    bpy.context.view_layer.objects.active=parent
    dependencies[key]=[]
    for image in bpy.data.images:
        if image.source=='FILE' and image.filepath and image.users:
            file=Path(image.filepath).name
            assert (root/'../../packages/assets/pbr'/file).is_file(),file
            image.filepath='//pbr/'+file
            dependencies[key].append(file)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/filename),compress=True,copy=True,relative_remap=False)
    bpy.data.batch_remove(ids=list(scene.objects))
    bpy.data.orphans_purge(do_recursive=True)


def verify_extracted(path,row,textures):
    """Validate the selected model after unpacking it next to the shared PBR files."""
    key=row[0]
    with bpy.data.libraries.load(str(path),link=False) as (source,loaded):
        loaded.objects=source.objects
    objects=loaded.objects
    roots=[ob for ob in objects if ob.get('source_id')==key]
    require(len(roots)==1 and len(objects)>1,'Missing building root: '+key)
    parent=roots[0]
    require(parent.location.length<.001 and
            abs(max(v.co.z for v in parent.data.vertices)-float(row[5]))<.001 and
            abs(parent['estimated_grade_m']-float(row[16]))<.001,'Height or ground mismatch: '+key)
    require(any(ob.get('layer')=='Foundation' for ob in objects),'Missing foundation: '+key)
    for item in objects:
        if item==parent:continue
        require(item.parent==parent and item.get('buildingId')==key and
                item.get('layer') not in ('Equipment','Entry') and len(item.data.polygons)>0,
                'Invalid part: '+item.name)
    files={Path(image.filepath).name for image in bpy.data.images
           if image.source=='FILE' and image.users and image.filepath}
    require(files==set(textures) and all((path.parent/'pbr'/file).is_file() for file in files),
            'Missing extracted textures: '+key)
    bpy.data.batch_remove(ids=objects)
    bpy.data.orphans_purge(do_recursive=True)


if patch:
    patch.publish(dependencies,verify_extracted)
else:
    with ZipFile(root/'../../packages/assets/Gwacheon-buildings.zip','w',compression=ZIP_STORED) as archive:
        archive.write(index,index.name)
        for file in sorted({file for values in dependencies.values() for file in values}):
            archive.write(root/'../../packages/assets/pbr'/file,'pbr/'+file)
        archive.writestr('textures.json',json.dumps(dependencies,sort_keys=True))
        for row in rows:
            if row[7]: archive.write(out/row[7],row[7])
print('Exported',len(dependencies),'editable buildings')
