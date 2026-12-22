"""Classify the 33 near-J104 source trees using the released v19 geometry.

Pass --output with a new filename. No city, fixture or navigation file changes.
"""
import argparse
import hashlib
import json
from pathlib import Path

import shapely as sh

from galhyeon_p6 import source_layer
from walk import polygon

GIS=Path(__file__).resolve().parent
ROOT=GIS.parents[1]
Q=ROOT/'apps/blender/review-queue/infrastructure'


def load(path):
    return json.loads(path.read_text())


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args()
    if not __debug__ or args.output.exists():
        parser.error('Use assertions and a fresh report path')
    site=Q/'galhyeon-whole/r1/city'
    prior=Q/'galhyeon-line/r3/context.json'
    inputs=[prior,site/'context.json',site/'renders/j104.png',GIS/'fixture-review.json',
            GIS/'generated/street.json',GIS/'generated/meshes.json',GIS.parent/'assets/walk.json',
            GIS/'galhyeon-p6-review.json',GIS/'source/15129912.zip']
    old,now=load(prior),load(inputs[1])
    assert now['span']=='A1-A2' and not now['trialOnlyTreeHold']
    former=old['trialOnlyTreeHold']
    assert len(former)==33
    street=load(GIS/'generated/street.json')
    walk=load(GIS.parent/'assets/walk.json')
    assert now['sourceSHA256']==digest(ROOT/'apps/blender/Gwacheon-Real.blend')
    layers={m['name']:polygon(m) for m in street['overlays']+load(GIS/'generated/meshes.json')
            if m['name'] in ('Roads','RoadWidths','Road_Paving','Highway_Cover')}
    drive=layers['Roads'].union(layers['RoadWidths']).difference(layers['Road_Paving'])
    source=source_layer(15129912,'RDL_TREE_PS',{t['id'] for t in former})
    reviews={t['id']:t for t in load(GIS/'fixture-review.json')['candidates'] if t['kind']=='trees'}
    before={t['id'] for t in load(GIS/'galhyeon-p6-review.json')['trialTrees']['rows']
            if 'roadOutsidePaving' in t['on']}
    rows=[]
    for t in former:
        x,y=t['xy']
        pt=sh.Point(x,y)
        assert t in street['trees'] and pt.distance(source[t['id']])<.001
        assert [x,y,.19] in walk['poles']
        if not drive.covers(pt):
            continue
        existing=reviews.get(t['id'],{})
        rows.append(dict(id=t['id'],localXY=t['xy'],xy5186=[round(x+198450,3),round(y+534750,3)],
                         road=existing.get('road'),axisM=existing.get('axisM'),
                         priorDecision=existing.get('reason'),driveEdgeDistanceM=round(pt.distance(drive.boundary),3),
                         underCartographicCover=layers['Highway_Cover'].covers(pt)))
    assert len(rows)==10 and {t['id'] for t in rows}==before
    main_axis=[t for t in rows if t['road']=='과천대로']
    assert len(main_axis)==8
    report=dict(asOf='2026-12-16',source='RDL_TREE_PS',applied=False,approved=False,
        crs='EPSG:5186',origin=[198450,534750],sourceTrees=len(former),
        treeMeshGroup=now['protectedMeshes']['trees'],roadOutsidePaving=rows,
        mainAxisCount=len(main_axis),centrelineRangeM=[min(t['axisM'] for t in main_axis),
                                                       max(t['axisM'] for t in main_axis)],
        sourcesSHA256={str(p.relative_to(ROOT)):digest(p) for p in inputs},
        review=[
            'J104 렌더에서 수목이 황색 선 사이로 보인다. 차도와 보도의 평면 차집합, 가로수 원점과 충돌 기둥을 대조했다.',
            '가로수 33개 중 열 점이 보도 밖 차도 도형 안에 있다. 이 가운데 여덟 점은 과천대로의 중앙 식재열 후보이며 나머지 두 점은 측면 별도 판독 대상이다.',
            '네이버 2026년 4월 suObD3grhdTLIu9v3bn6bA 244°와 카카오 2026년 6월 1211728510 245°·1211728521 337°는 P6 공사 중 촬영이다. 중앙분리대 폭과 개별 수목의 잔존 여부를 확정하지 못했다.',
            '중앙부 도로의 준공 후 보도·식수대 경계, 차선과 수목을 다시 대조한다. 10개 모두 원래 좌표와 보행 충돌을 유지했다.'])
    with args.output.open('x') as f:
        f.write(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print('Trees',len(former),'on road polygon',len(rows),'main-axis candidates',len(main_axis))


if __name__=='__main__':
    main()
