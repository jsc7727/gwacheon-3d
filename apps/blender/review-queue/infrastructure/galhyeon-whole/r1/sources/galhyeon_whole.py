"""A1–A2 visual comparison. Open only the verified P2–A2 study, never the city."""
import json
from pathlib import Path
import shutil
import sys

import bmesh
import bpy
import numpy as np

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import galhyeon_a1_wall as north
import galhyeon_a2 as south
from galhyeon_line import GIS, HASH, crossing, light, piers, transform

SPAN='A1-A2'
SOURCE=GIS/'galhyeon-north-end-review.json'


def append_span(a,b):
    """At P1 and P2 the adjacent span already owns the end frame and fasteners."""
    key=a['label']+'-'+b['label']
    length=float(np.linalg.norm(np.subtract(a['centre'],b['centre'])))
    assert abs(length-a['axisM'])<.001
    first=key=='A1-P1'
    count=2*round(length/6)
    half=length/2
    items=crossing.deck(length,bays=count,first_frame=first)
    if first:
        items.extend(south.plates(length,'A1'))
    for obj in items:
        part=obj['part']
        if not first and part.endswith('_Frame_'+str(count)):
            bpy.data.objects.remove(obj,do_unlink=True)
            continue
        if not first and part.endswith(('_WebPlates','_Conduits')):
            # Each closed bolt, plate and duct belongs to a single frame.
            # Test the partition before dropping the two coincident groups.
            bm=bmesh.new()
            bm.from_mesh(obj.data)
            drop={v for v in bm.verts if abs(v.co.y)>half-.14}
            assert drop and all((f.verts[0] in drop)==(v in drop)
                                for f in bm.faces for v in f.verts)
            bmesh.ops.delete(bm,geom=list(drop),context='VERTS')
            assert bm.faces and not any(abs(v.co.y)>half-.14 for v in bm.verts)
            bm.to_mesh(obj.data)
            bm.free()
            obj.data.update()
        transform(obj,key,'Deck',a,b)
    for obj in light.build_girders(-half,half,0.,median_screen=False):
        transform(obj,key,'Girders',a,b)
    return dict(segment=key,lengthM=length,bays=count,kind='light',medianScreen=False)


def main():
    source=Path(bpy.data.filepath).resolve()
    assert bpy.app.background and source.name=='Galhyeon-P2-A2.blend'
    parent=source.parent
    meta=json.loads((parent/'metadata.json').read_text())
    inspection=json.loads((parent/'inspection.json').read_text())
    assert not meta['approved'] and not inspection['applied'] and not inspection['approved']
    assert meta['estimate'] and inspection['spanId']=='P2-A2'
    assert HASH(source)==meta['outputs'][source.name]
    assert HASH(parent/'metadata.json')==inspection['metadataSHA256']
    assert HASH(parent/'Galhyeon-P2-A2.glb')==inspection['sha256']
    scene=bpy.context.scene
    assert scene['inspectionOnly']=='P2-A2' and len(scene.objects)==meta['partCount']
    directory=Path(sys.argv[sys.argv.index('--')+1]).resolve()
    directory.mkdir(parents=True,exist_ok=False)
    files=directory/'sources'
    files.mkdir()
    inputs=[Path(__file__),Path(north.__file__),SOURCE,GIS/'galhyeon_north_end.py']
    for name,sha in meta['scripts'].items():
        path=ROOT/name if (ROOT/name).is_file() else GIS/name
        assert HASH(parent/'sources'/name)==sha
        if name!='galhyeon_a2.py':
            assert HASH(path)==sha,name
        inputs.append(path)
    for f in inputs:
        shutil.copyfile(f,files/f.name)
    fit=meta['fit']
    source_data=json.loads(SOURCE.read_text())
    a1=source_data['candidate']
    p1=source_data['pierCandidate']
    p2=fit['piers'][0]
    assert [a1['label'],p1['label'],p2['label']]==['A1','P1','P2']
    assert all(r['estimate'] and not r['approved'] for r in (source_data,a1,p1))
    changed=south.seat_alignment(p2,p1)
    additions=[append_span(a1,p1),append_span(p1,p2)]
    for obj in piers.build_pier('P1',0,p1['crownZ'],[-7.85,7.85],p1['footingZs']):
        if obj['part']=='P1_Number':
            # The three low-level photographs establish the pair, not the digits.
            bpy.data.objects.remove(obj,do_unlink=True)
            continue
        obj['labelObserved']=False
        obj['source']='Estimated order. Kakao 1208328186, 1208328185, 1211803848.'
        transform(obj,'P1','Pier',p1,prev=a1,nxt=p2)
    for obj in north.build_a1(a1['crownZ']):
        transform(obj,'A1','Abutment',a1,nxt=p1)
    scene['inspectionOnly']=SPAN
    bpy.context.view_layer.update()
    for obj in scene.objects:
        assert obj.type=='MESH' and obj['estimate'] and obj['notNavigable']
        obj['spanId']=SPAN
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_distance=559
    fit['piers']=[a1,p1]+fit['piers']
    fit['segmentLengthsM']=[r['lengthM'] for r in additions]+fit['segmentLengthsM']
    fit['spanM']=sum(fit['segmentLengthsM'])
    fit['sourceSHA256'][SOURCE.name]=HASH(SOURCE)
    fit['scope']='A1과 A2의 이음 추정 위치를 기준으로 한 교량 13경간. 양쪽 접속로 및 교대 아래 지반은 미연결.'
    fit['limits'].append('양쪽 신축이음 위치와 조서의 흉벽 기준 길이는 별개다. 길이 차이에 맞추기 위한 축척 변경은 없다.')
    data=dict(estimate=True,approved=False,applied=False,verifiedElevation=False,notNavigable=True,
              fit=fit,segments=additions+meta['segments'],
              wallSources={'A1':north.sources(),'A2':meta['wallSources']},
              scripts={f.name:HASH(files/f.name) for f in inputs},
              partCount=len(scene.objects),triangles=sum(len(o.data.polygons) for o in scene.objects),
              parent=dict(name=source.name,sha256=HASH(source),glbSHA256=inspection['sha256'],
                          metadataSHA256=inspection['metadataSHA256'],partCount=meta['partCount'],changedSeats=changed),
              terminalDetail=dict(jointInsetM=.45,plaqueInsetM=.666,plaqueCount=4),
              limitations=[fit['scope'],fit['limits'][-1],*meta['limitations'][1:],
                  'P1 기둥 순서는 추정이며 표찰은 생략했다. A1 양쪽의 명패와 이음은 2024년 3월 영상을 대조했다.',
                  'A1 교대는 가시 우측 경사부와 상부 지지턱만 모델링했다. 양단 흙쌓기와 현재 사면은 확인되지 않았다.'])
    bpy.data.texts.new('Estimated-A1-A2.json').write(json.dumps(data,ensure_ascii=False,indent=2))
    blend,glb=[directory/('Galhyeon-'+SPAN+ext) for ext in ('.blend','.glb')]
    bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=True,copy=True)
    bpy.ops.export_scene.gltf(filepath=str(glb),export_format='GLB',export_yup=True,export_extras=True,
                              export_normals=True,export_animations=False)
    assert HASH(source)==meta['outputs'][source.name]
    assert all(HASH(f)==data['scripts'][f.name] for f in inputs)
    data['outputs']={f.name:HASH(f) for f in (blend,glb)}
    (directory/'metadata.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    print('A1-A2 estimated alignment',fit['spanM'],data['partCount'],data['triangles'])


if __name__=='__main__':
    main()
