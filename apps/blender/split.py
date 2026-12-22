"""Export one local-origin, editable scene per height-bearing building."""
import bpy
import json
import csv
import re
import sys
from pathlib import Path
from collections import defaultdict

root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from building_patch import selection
patch=selection(root)
out=(patch.stage if patch else root/'generated')/'buildings'
out.mkdir(parents=True,exist_ok=True)
buildings=json.loads(bpy.data.texts['map.json'].as_string())['buildings']
reviews=json.loads((root/'../../packages/gis/street-review.json').read_text())
# The master stays packed. The archive shares a single texture directory.
for image in bpy.data.images:
    if image.packed_file:
        filename=Path(image.filepath).name
        image.unpack(method='REMOVE')
        image.filepath=str((root/'../../packages/assets/pbr'/filename).resolve())
parts=defaultdict(list)
for ob in bpy.context.scene.objects:
    if ob.get('buildingId') and ob['layer'] not in ('Entry','Equipment'):
        parts[ob['buildingId']].append(ob)
with (out/'목록.csv').open('w',encoding='utf-8-sig') as file:
    writer=csv.writer(file)
    writer.writerow(['지도 ID','건물명','동','주소','지상층','높이(m)','참고자료','개별 원본','네이버 위성','카카오 스카이뷰','거리 대조','네이버 촬영월','카카오 촬영월','네이버 거리뷰','카카오 로드뷰','관찰 및 보류 사유','추정 지반 표고(m)','추가 외관 근거','보완 거리 사진','옥상 근거','외벽 대조 범위','배치도 동','배치도 층수','판독한 동','동 표기 차이','추가 건축 자료','추정·보류 범위'])
    for key,b in buildings.items():
        label=re.sub(r'[/\\:*?"<>|]','_',b['name']+' '+b['unit']).strip()
        filename=key+' '+label+'.blend' if b['height'] else ''
        rv=reviews.get(key,{})
        arch=b.get('architectureReview',{})
        side=b.get('sideEvidence',{})
        writer.writerow([key,b['name'],b['unit'],b['address'],b['floors'],b['height'],
                         (arch or b['reference'] or b.get('documentReview') or {}).get('url',''),filename,b['maps']['naver'],b['maps']['kakao'],rv.get('status'),rv.get('nd'),rv.get('kd'),rv.get('naver'),rv.get('kakao'),rv.get('noteText'),b['groundM'],b.get('observed',{}).get('note'),
                         side.get('url'),arch.get('roofPhoto') or b.get('roofEvidence',{}).get('note'),
                         {'visible':'일부 관찰','complex':'유사 동 참고'}.get((arch or side).get('scope')),
                         arch.get('planUnit'),arch.get('planFloors'),arch.get('fieldUnit'),
                         '지도와 배치도 불일치' if arch.get('unitConflict') else '추가 확인' if side.get('unitConflict') else '',
                         arch.get('url'),arch.get('limits')])
        if not filename or (patch and key not in patch.ids): continue
        scene=bpy.data.scenes.new(key)
        scene.unit_settings.system='METRIC'
        obj=bpy.data.objects[key].copy()
        obj.location=(0,0,0)
        obj['source_id']=key
        obj['source_easting'],obj['source_northing']=b['centroid']
        scene.collection.objects.link(obj)
        for ob in parts[key]:
            child=ob.copy()
            child.parent=obj
            scene.collection.objects.link(child)
        scene.view_layers[0].update()
        bpy.data.libraries.write(str(out/filename),{scene},fake_user=True,compress=True)
        objects=list(scene.objects)
        bpy.data.scenes.remove(scene)
        bpy.data.batch_remove(ids=objects)
if patch:
    patch.check_catalog()
print('Wrote',len(list(out.glob('*.blend'))),'buildings')
