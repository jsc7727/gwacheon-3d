import bpy,json
from pathlib import Path
base=Path(__file__).resolve().parents[2]
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from dtech import is_low
import roof_levels
info=json.loads((base/'packages/assets/map.json').read_text())['buildings']
reviews=json.loads((base/'packages/gis/street-review.json').read_text())
assert set(reviews)=={k for k,o in info.items() if o['height'] and not o['reference']}
observed=set()
updated=0
for path in (base/'apps/blender/generated/editable').glob('*.blend'):
    k=path.name.split(' ')[0]
    with bpy.data.libraries.load(str(path),link=False) as (data,loaded):
        loaded.objects=data.objects
    objects=loaded.objects
    parent=next(x for x in objects if x.get('source_id')==k)
    assert abs(parent['estimated_grade_m']-info[k]['groundM'])<.001
    assert any(x.get('layer')=='Foundation' for x in objects)
    if info[k].get('observed',{}).get('sign'):
        assert any(x.get('layer')=='Sign' for x in objects),k
    plan=info[k].get('roofEvidence',{})
    assert (plan.get('status')=='observed')==any(x.get('layer')=='RoofStudy' for x in objects),k
    if plan.get('status')=='observed':
        assert parent['roof_zone_count']==plan['zones'] and parent['roof_approximate']
        assert parent['roof_evidence']==plan['note']
        assert not any(x.get('layer')=='Equipment' for x in objects)
        for item in objects:
            if item.get('layer')=='RoofStudy':
                if k in roof_levels.AT:
                    for vertex in item.data.vertices:
                        x,y,z=vertex.co
                        level=roof_levels.AT[k](x,y)
                        assert level-.002<=z<=level+4.1,(k,level,x,y,z)
                    continue
                assert min(v.co.z for v in item.data.vertices)>=plan.get('westPodiumEstimateM',plan.get('podiumEstimateM',info[k]['height']))-.001,k
                if 'splitLine' in plan:
                    for vertex in item.data.vertices:
                        x,y,z=vertex.co
                        expected=plan['podiumEstimateM'] if is_low(k,x,y) else info[k]['height']
                        assert expected-.002<=z<=expected+4.1,k
                if k=='B_12307':
                    for v in item.data.vertices:
                        assert v.co.z>=(plan['westPodiumEstimateM'] if v.co.x< -8.6 else info[k]['height'])-.001
    side=info[k].get('sideEvidence')
    assert bool(side)==any(x.get('layer')=='Elevation' for x in objects),k
    if side:
        assert side['scope']==parent['extra_scope'] and parent['extra_walls']>0
        assert side['url']==parent['extra_view']
    for image in bpy.data.images:
        if image.source=='FILE' and image.users and image.filepath:
            assert (base/'packages/assets/pbr'/Path(image.filepath).name).is_file(),image.filepath
    assert abs(max(v.co.z for v in parent.data.vertices)-info[k]['height'])<.001
    assert parent.location.length < .001 and len(objects)>1
    if k in reviews:
        r=reviews[k]
        assert bool(parent.get('street_walls',0))==r['apply'], k
        if r['apply']:
            assert parent.get('street_observation')==r['noteText']
            assert parent.get('street_naver')==r['naver'] and parent.get('street_kakao')==r['kakao']
            updated+=1
    for x in objects:
        if x==parent:continue
        assert x.parent==parent and x.get('buildingId')==k
        assert x.get('layer') not in ('Entry','Equipment')
        assert len(x.data.polygons)>0
    observed.add(k)
    bpy.data.batch_remove(ids=objects)
    bpy.data.orphans_purge(do_recursive=True)
assert observed=={k for k,o in info.items() if o['height']}
print('PASS',len(observed),'Blender models reopened, metadata, parent, local origin, and height checked')
print('Updated street fronts:',updated,'retained:',len(reviews)-updated)
