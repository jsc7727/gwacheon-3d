"""Reconcile observations with the exported map. --map-only reads the GLB directly."""
import argparse
import struct
import csv
import json
from collections import defaultdict
from pathlib import Path

root=Path(__file__).resolve().parent
assets=root.parent/'assets'
buildings=json.loads((assets/'map.json').read_text())['buildings']
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--map-only',action='store_true')
parser.add_argument('--output',type=Path,default=root/'building-details.csv')
options=parser.parse_args()
reviews=json.loads((root/'street-review.json').read_text())
layers=defaultdict(set)
linked={'B_1952':'항공영상 양 날개 옥탑과 금속 지붕','B_494':'한식 기와와 팔작지붕','B_13831':'거리 영상 맞배지붕과 돌출 다락'}
# A frontage description identifies the camera view. It is not rear evidence.
frontage_rear={
    'B_13454':'남측 후면과 가려진 측벽 창 구성 추정',
    'B_12151':'남측·서측 후면 창 분할과 재료 추정',
    'B_12551':'북측 기존 간판 유지, 동측 후면 미확인',
    'B_12732':'동측과 남측 기존 추정 유지',
    'B_12092':'가려진 후면 창 간격과 외부 계단 치수 추정',
    'B_11211':'후면 저층부 단차·창 구성과 휴게 공간 미확인',
    'B_11671':'뒤쪽과 측벽의 창호 배치 추정',
    'B_11831':'후면 꺾임 대조, 뒤쪽 서비스 창 추정',
    'B_13131':'동측 후면과 가려진 북측의 창 수·벽면 색 추정',
    'B_12235':'양옆과 남쪽 후면이 가려져 창·난간과 입면 분할 추정',
}
if options.map_only:
    # Inspect the exported meshes rather than descriptions or a second
    # engine's range table. The uncompressed city has one owner per part.
    path=assets/'Gwacheon.glb'
    with path.open('rb') as stream:
        magic,version,size,length,kind=struct.unpack('<4sIII4s',stream.read(20))
        assert (magic,version,size,kind)==(b'glTF',2,path.stat().st_size,b'JSON')
        scene=json.loads(stream.read(length))
    for node in scene['nodes']:
        name=node.get('name','')
        if not name.startswith('B_'):continue
        owner='_'.join(name.split('_')[:2])
        assert owner in buildings,name
        primitives=scene['meshes'][node['mesh']]['primitives']
        assert primitives and all(scene['accessors'][p['indices']]['count']>0 for p in primitives),name
        if name==owner:
            assert 'base' not in layers[owner],name
            layers[owner].add('base')
        else:
            extras=node['extras']
            assert extras['buildingId']==owner and name.startswith(owner+'_'+extras['layer']+'_'),name
            layers[owner].add(extras['layer'])
else:
    parts=json.loads((assets/'fbx-ranges.json').read_text())
    for name,ranges in parts.items():
        i=0
        for key,(start,n) in ranges.items():
            assert start==i,(name,key)
            i+=n
            if not key.startswith('B_'):continue
            building='_'.join(key.split('_')[:2])
            if key==building:
                layers[building].add('base')
            elif n>0:
                layers[building].add(key.split('_')[2])
assert set(layers)==set(buildings)
path=options.output
with path.open('w',encoding='utf-8-sig') as f:
    writer=csv.writer(f)
    writer.writerow(['지도 ID','주소','건물명','동','대장 높이(m)','추정 지반 표고(m)','외벽 근거','간판 문자 참고','옥상 근거',
        '후면 근거','세부 대조 내역','공개 자료','거리뷰','로드뷰','추가 관찰 방향','네이버 위성','카카오 스카이뷰','웹 모델','옥상 판독 내용','추가 대조 범위','추가 거리 사진','동 표기 검토','추가 대조 결과','추가 네이버','추가 카카오','배치도 동','배치도 층수','판독한 동','추가 건축 자료','준공 사진 대조'])
    for k,b in buildings.items():
        assert 'base' in layers[k]
        note=b.get('observed',{})
        review=reviews.get(k,{})
        official=b.get('reference') or {}
        assert bool(note.get('sign'))==('Sign' in layers[k]),k
        assert bool(b['height'])==('Foundation' in layers[k]),k
        roof='위성영상 설비군 참고' if 'Plant' in layers[k] else '항공영상 패널 참고' if 'Aerial' in layers[k] else '지붕 형태 추정' if b['pitched'] else '기본 평지붕'
        evidence=review.get('status','건물·단지 공개 자료' if official else '미확인')
        rear='북측 일부 및 동쪽 환기구' if k=='B_12873' else '별도 확인 기록 없음'
        plan=b.get('roofEvidence',{})
        side=b.get('sideEvidence',{})
        assert (plan.get('status')=='observed')==('RoofStudy' in layers[k]),k
        assert bool(side)==('Elevation' in layers[k]),k
        if b.get('documentReview'):
            assert {'Roof','Detail','Sign'}<=layers[k]
            evidence='공개 건축 사진·도면 반영, 거리 판독 보류'
            roof='건축 단면과 위성·항공영상 대조'
            rear=b['documentReview']['view']
        architecture=b.get('architectureReview')
        finish=b.get('roofReview')
        if architecture:
            if k=='B_3550':
                evidence='공개 건축 사진 반영, 거리 판독 보류'
                roof='경사면과 도머, 돌출부의 평지붕'
            rear=architecture['view']
        if k in linked:
            assert {'Roof','Facade','Sign'}<=layers[k]
            roof=linked[k]
        if k=='B_445':roof='대장과 거리 영상의 곡선 슬래브'
        if finish:
            assert 'Roof' in layers[k] and 'Detail' in layers[k],k
            roof='항공 지붕 구조' if finish['type']=='geometry' else '항공 지붕 마감'
        if review.get('timeConflict'):evidence='영상 시점 불일치 · 현존 미확인'
        if plan:
            roof='항공영상 구역 참고' if plan['status']=='observed' else '영상 판독 보류'
        arch=architecture or {}
        roof_note=plan.get('note') or (finish or {}).get('note')
        completion=arch.get('roofPhoto') if k in ('B_14091','B_14092') else None
        if completion:
            roof='준공 사진 대조 · 기존 공사 중 항공영상 판독 보류'
        if arch.get('scope')=='complex':
            evidence='단지 배치도·유사 동 입면 참고'
        elif arch and not review and not official:
            evidence='건축 자료·현장 사진 일부 대조'
        if side and not architecture:
            rear=side['view']+(' 일부 관찰' if side['scope']=='visible' else ' 유사동 참고')
        scope=(architecture or side).get('note') or (architecture or finish or {}).get('limits')
        photo=(architecture or side).get('url')
        if arch.get('districtStudy')=='2026-12-frontage':
            rear=arch.get('rearEvidence') or frontage_rear.get(k,'추가 후면 확인 범위는 건물별 근거 참조')
            fit=arch.get('groundFit') or {}
            scope=' · '.join((arch['date'],arch['view'],' '.join(filter(None,(arch['limits'],fit.get('basis'),fit.get('limits'))))))
            # Keep the architectural source in its own column. Preserve the
            # earlier Pearl Abyss street view and exclude satellite URLs.
            photo=side.get('url') or next((url for _,_,url in note['otherViews']
                                           if url.startswith('https://map.kakao.com/?panoid=')),None)
            evidence='일부 대조 · '+arch['date']
            if review.get('timeConflict'):evidence+=' · 영상 시점에 따라 다름'
            lower=arch.get('estimatesM',{}).get('lowerRoofs')
            if arch.get('roofPhoto'):
                roof='지붕 판독 기록 참조'
                roof_note=arch['roofPhoto']
            elif k=='B_11211':
                # The lobby study left the previously documented roof intact.
                roof_note=json.loads((root/'observed-details.json').read_text())[k]['note']
                assert roof_note in note['note'] and 'Plant' in layers[k],k
            elif lower:
                assert plan['levelsM']==[*lower,b['height']] and 'RoofStudy' in layers[k],k
                heights=' · '.join(f'{h:g}m' for h in lower)
                roof='위성지도·항공영상 대조, 테라스 높이 추정'
                roof_note=f'{roof_note} 기단 기준 낮은 지붕의 추정 높이는 {heights}이다.'
        writer.writerow([k,b['address'],b['name'],b['unit'],b['height'],round(b['groundM'],1),
            evidence if b['height'] else '외곽선만 표시',note.get('sign',''),roof if b['height'] else '',
            rear if b['height'] else '',note.get('note',review.get('noteText',official.get('note',''))),
            official.get('url',note.get('addressSource')),review.get('naver'),review.get('kakao'),
            ' / '.join(f'{label} {date} {url}' for label,date,url in note.get('otherViews',[])),
            b['maps']['naver'],b['maps']['kakao'],f'http://localhost:5173/?building={k}',
            roof_note,scope,photo,
            '배치도와 지도 불일치' if arch.get('unitConflict') else '거리 사진과 지도 원본 대조 필요' if side.get('unitConflict') else '',
            review.get('timeConflict',{}).get('note') or review.get('recheck',{}).get('reason') or review.get('recheck',{}).get('note'),
            review.get('recheck',{}).get('naver'),review.get('recheck',{}).get('kakao'),
            arch.get('planUnit'),arch.get('planFloors'),arch.get('fieldUnit'),arch.get('url'),completion])
print(len(buildings),'GIS footprints,',sum('Sign' in v for v in layers.values()),'signs,',
      sum(bool({'Plant','Aerial','RoofStudy'} & v or buildings[k].get('documentReview') or buildings[k].get('roofReview',{}).get('type')=='geometry' or buildings[k].get('architectureReview',{}).get('roofPhoto') or k in linked or k in ('B_3550','B_445')) for k,v in layers.items()),'roofs. See',path)
