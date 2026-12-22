"""Combine only an inspected trial line with a copy of the current city.

Use Blender background with Gwacheon-Real.blend open and -- <line folder>.
The source, editable district and navigation overlays are never written.
"""
import json
import sys
from pathlib import Path
from math import tau,cos,sin
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from galhyeon_crossing import cut_cartography,photo_sightlines,pier_footprint,digest


def main():
    source=Path(bpy.data.filepath).resolve()
    assert bpy.app.background and source==ROOT/'Gwacheon-Real.blend'
    out=Path(sys.argv[sys.argv.index('--')+1]).resolve()
    model=out/'Galhyeon-P2-P12.blend'
    meta=json.loads((out/'metadata.json').read_text())
    inspect=json.loads((out/'inspection.json').read_text())
    assert not meta['approved'] and not inspect['applied'] and not inspect['approved']
    assert digest(model)==meta['outputs'][model.name]
    assert inspect['sha256']==meta['outputs']['Galhyeon-P2-P12.glb']
    assert not any(inspect['summary'][k] for k in ('floatingBases','segmentsHeld','jointsHeld','roadHits'))
    path=out/'Galhyeon-city.blend'
    assert not path.exists() and not (out/'context.json').exists()
    before=digest(source)
    scene=bpy.context.scene
    city=json.loads(bpy.data.texts['map.json'].as_string())
    assert city==json.loads((ROOT.parents[1]/'packages/assets/map.json').read_text())
    def pos(p):
        return Vector((*p['centre'],0))
    stations=meta['fit']['piers']
    a,b=stations[0],stations[-1]
    # Clip only the two schematic highway overlay meshes. Align the end
    # cuts with the terminal crosshead bearings. Leave adjacent cover intact.
    c=(pos(a)+pos(b))/2
    dx=Vector((*(np.mean([a['across'],b['across']],axis=0)),0))
    dy=Vector((-dx.y,dx.x,0)).normalized()
    gap=(pos(b)-pos(a)).dot(dy)/2
    planes=cut_cartography(list(scene.objects),c,dy,gap)
    old=json.loads((ROOT/'review-queue/infrastructure/galhyeon-crossing/r2/metadata.json').read_text())
    ref=old['fit']
    trees=photo_sightlines(scene,Vector((*ref['localCentre'],0)),Vector((*ref['axisX'],0)).normalized(),
                           Vector((*ref['axisY'],0)).normalized(),ref['skew'])
    assert sorted(x['id'] for x in trees)==sorted(x['id']for x in old['masking']['trialOnlyTreeHold'])
    # No new route is implied. The two lower river corridors must await
    # survey, so only the previously inspected plaza patch at J104 is cut.
    removed=pier_footprint(scene,np.array(ref['estimatedPierXY'])-ref['origin'])
    coll=bpy.data.collections.new('P2-P12 · 검토 전용 · 위치와 높이 추정')
    scene.collection.children.link(coll)
    with bpy.data.libraries.load(str(model),link=False) as (src,loaded):
        loaded.objects=list(src.objects)
    groups={}
    for obj in loaded.objects:
        assert obj.get('spanId')=='P2-P12' and obj.get('estimate') and not obj.get('buildingId')
        name=obj['segment']
        if name not in groups:
            groups[name]=bpy.data.collections.new('GH '+name)
            coll.children.link(groups[name])
        groups[name].objects.link(obj)
    bpy.context.view_layer.update()
    assert len(groups)==21 and len(loaded.objects)==meta['partCount']
    count=0
    for im in bpy.data.images:
        if im.source!='FILE' or not im.filepath or not im.users:continue
        assert Path(bpy.path.abspath(im.filepath)).is_file()
        if not im.packed_file:im.pack()
        count+=1
    assert count==31
    measures=dict(estimate=True,applied=False,approved=False,span='P2-P12',sourceSHA256=before,
                  bridgeSHA256=digest(model),inputSHA256=digest(out/'metadata.json'),
                  registry=digest(out/'inspection.json'),cartography=planes,
                  trialOnlyTreeHold=trees,pathCutM2=removed,packedTextures=count,
                  hold=inspect['summary']['columnsHeld'])
    scene['inspectionOnly']='P2-P12'
    bpy.data.texts.new('P2-P12-review.json').write(json.dumps(measures,indent=2,ensure_ascii=False))
    bpy.ops.object.select_all(action='DESELECT')
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.region_3d.view_location=c+Vector((0,0,5))
            sp.region_3d.view_rotation=Vector((.42,.83,-.56)).to_track_quat('-Z','Y')
            sp.region_3d.view_distance=442
            sp.region_3d.view_perspective='PERSP'
            sp.overlay.show_overlays=False
            sp.shading.color_type='MATERIAL'
            sp.shading.show_cavity=True
            sp.shading.show_shadows=True
            sp.clip_end=5000
    bpy.ops.wm.save_as_mainfile(filepath=str(path),copy=True,compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    objects=bpy.context.scene.objects
    assert all(i.packed_file for i in bpy.data.images if i.source=='FILE' and i.filepath and i.users)
    assert json.loads(bpy.data.texts['map.json'].as_string())==city
    for k,v in city['buildings'].items():
        ob=objects[k]
        assert np.linalg.norm(np.array(ob.location)[:2]+np.array(city['origin'])-v['centroid'])<.01
        if v.get('height'):assert abs(max(vert.co.z for vert in ob.data.vertices)-v['height'])<.002
    garden=objects['Garden_Walk']
    tree=BVHTree.FromObject(garden,bpy.context.evaluated_depsgraph_get())
    tests=0
    for point in np.array(ref['estimatedPierXY'])-ref['origin']:
        for radius in (0,.25,.5,.75,1.):
            for angle in np.linspace(0,tau,128,endpoint=False):
                eye=garden.matrix_world.inverted()@Vector((point[0]+radius*cos(angle),point[1]+radius*sin(angle),100))
                assert tree.ray_cast(eye,Vector((0,0,-1)))[0] is None
                tests+=1
    n=sum(1 for o in objects if o.get('spanId')=='P2-P12')
    assert n==meta['partCount'] and before==digest(source)
    measures.update(bridgeNodes=n,bodyCount=len(city['buildings']),gardenJ104Samples=tests,
                    packedSHA256=digest(path),contextCode=digest(Path(__file__)))
    (out/'context.json').write_text(json.dumps(measures,indent=2,ensure_ascii=False)+'\n')
    print('Verified context',n,len(groups),measures['bodyCount'],tests,measures['packedSHA256'])

if __name__=='__main__':
    main()
