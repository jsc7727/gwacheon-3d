"""Recheck P6-L against the unaltered city, municipal footways and web routing.

cd packages/gis && uv run --locked python -B galhyeon_p6.py > /tmp/p6.json
uv run --locked python -B galhyeon_p6.py --check
No map exports or network calls. Only JSON is written to stdout. The in-memory
grid variants test the data conflict and cannot certify legal or safe access.
"""
import argparse
from collections import Counter
import json
import math
import mmap
from pathlib import Path
import subprocess

import numpy as np
import shapely as sh
from shapely.affinity import translate

from fixture_review import omitted
from navigation import ROAD_COST
from road_audit import records, digest, DATES
from test_galhyeon_section import read_glb
from test_galhyeon_span import enu_matrix
from test_studies import load, scene
from walk import polygon, assets

GIS = Path(__file__).resolve().parent
REPO = GIS.parents[1]
LINE = REPO / 'apps/blender/review-queue/infrastructure/galhyeon-line/r3'
WEB = REPO / 'apps/web/walk'
ORIGIN = np.array([198450, 534750])
LEFT = 'P6_Left_Column'
RAD = .355  # player centre to wall, as used in the existing line inspection


def r(x):
    return round(float(x), 5)


def compare(shape, mask):
    return dict(gapM=r(shape.distance(mask)), overlapM2=r(shape.intersection(mask).area))


def source_layer(code, name, ids, key='FTR_IDN'):
    result = {getattr(d, key): translate(g, *-ORIGIN) for d, g in records(code, name)
              if getattr(d, key) in ids}
    assert set(result) == set(ids), name
    return result


def collars(doc, data):
    """Read the bottom rims, not an ideal circle fitted to an axis."""
    result = {}
    for node in doc['nodes']:
        props = node['extras']
        part = props['part']
        if not part.endswith('_Column') or props.get('finish') != 'Pour':
            continue
        mat = enu_matrix(node)
        for prim in doc['meshes'][node['mesh']]['primitives']:
            xyz = data(prim['attributes']['POSITION'], True) @ mat[:3, :3].T + mat[:3, 3]
            ring = xyz[xyz[:, 2] < xyz[:, 2].min()+.002, :2]
            result[part] = sh.convex_hull(sh.multipoints(ring))
    assert len(result) == 22
    return result


def ground_surfaces(centre):
    """From the shared GLB (not the trial context), within the J104 neighbourhood."""
    result = {}
    with scene(assets) as city:
        for name in ('Garden_Walk', 'Road_Paving', 'Road_Cross', 'Highway_Cover'):
            faces = np.concatenate([t for _, t in city.triangles(city.nodes[name], 0)])
            xy = faces[:, :, :2]
            nearby = ((xy.min(axis=1) < centre+110) & (xy.max(axis=1) > centre-110)).all(axis=1)
            polygons = sh.polygons(xy[nearby])
            result[name] = sh.union_all(polygons[sh.area(polygons) > 1e-9])
    return result


def lane_check(walk, foot, pavement, piers, drive):
    rows = []
    for i, segment in enumerate(walk['lanes']):
        line = sh.LineString(np.reshape(segment, (2, 2)))
        if line.distance(foot) > RAD:
            continue
        remaining = line.difference(foot.buffer(RAD, quad_segs=32))
        # Keep the original direction and length. Step one grid cell away
        # from the north end and search laterally for the widest valid band.
        direction = np.diff(sh.get_coordinates(line), axis=0)[0]/line.length
        inward = np.array([-direction[1], direction[0]])
        poles = sh.union_all([sh.Point(x,y).buffer(rad, quad_segs=32)
                              for x,y,rad in walk['poles'] if sh.Point(x,y).distance(line) < 10])
        steps = np.arange(0, 501)/100
        offsets = direction+steps[:,None]*inward
        candidates = sh.linestrings(sh.get_coordinates(line)[None,:,:]+offsets[:,None,:])
        valid = (sh.contains(pavement.buffer(-.52), candidates) &
                 (sh.distance(candidates, poles)>1.55) &
                 (sh.distance(candidates, piers)>1.55) &
                 (sh.distance(candidates, drive)>.52))
        ix = np.flatnonzero(valid)
        assert len(ix)>1 and np.all(np.diff(ix)==1)
        test = candidates[ix[len(ix)//2]]
        probe = dict(applied=False, shiftAlongM=1, stepM=.01,
                     testedInwardRangeM=[float(steps[ix[0]]),float(steps[ix[-1]])],
                     onlyForInspectionXY=sh.get_coordinates(test).round(5).tolist(),
                     insidePavingMarginM=r(test.distance(pavement.boundary)),
                     poleMarginM=r(test.distance(poles)), pierMarginM=r(test.distance(piers)),
                     driveMarginM=r(test.distance(drive)))
        rows.append(dict(index=i, xy=segment, lengthM=r(line.length), probe=probe,
                         directOverlapM=r(line.intersection(foot).length),
                         overlapWithBodyM2=r(line.buffer(RAD).intersection(foot).area),
                         remainingPiecesM=[r(g.length) for g in sh.get_parts(remaining)]))
    return rows


def tree_check(context, street, walk, centre, foot, masks, corridor, cover):
    held = context['trialOnlyTreeHold']
    ids = {a['id'] for a in held}
    assert len(held) == len(ids) == 33
    s = {t['id']: t for t in street['trees']}
    locations = source_layer(15129912, 'RDL_TREE_PS', ids)
    rows = []
    for tree in held:
        ident, xy = tree['id'], tree['xy']
        point = sh.Point(xy)
        assert tree == s[ident] and not omitted('trees', tree)
        assert [*xy, .19] in walk['poles'] and locations[ident].distance(point) < .001
        rows.append(dict(id=ident, xy=xy, toAxisM=r(point.distance(centre)),
                         poleToFootGapM=r(point.distance(foot)-.19),
                         on=[k for k, geom in masks.items() if geom.covers(point)],
                         onHighwayCover=cover.covers(point),
                         blocksSidewalkCells=bool(sh.intersects(
                             point.buffer(1.22, quad_segs=4), corridor).any())))
    return sorted(rows, key=lambda row: row['toAxisM'])


# Use the same JS path search, visibility smoothing and cost-48 warnings as the
# web route worker. Each scenario edits a fresh copy and has no file output.
NODE = """
import { readFileSync } from 'node:fs'
import { createRouter } from './route.js'
import { smoothRoute } from './sightline.js'
import { roadSpans } from './road-spans.js'
const { bounds, cases, variants } = JSON.parse(readFileSync(0, 'utf8'))
const result = {}
for (const [variant, indices] of Object.entries(variants)) {
  const grid = readFileSync('../../../packages/assets/walk-grid.bin')
  for (const i of indices) {
    if (grid[i] !== 0) throw Error('Only closed cells can be opened')
    grid[i] = 1
  }
  const search = createRouter(grid, bounds)
  result[variant] = Object.entries(cases).map(([name,[a,b]]) => {
    const raw = search(a,b,{allCells:true}), path = smoothRoute(raw,grid,bounds)
    if (!path.length) throw Error('No connected route ' + name)
    const warnings = roadSpans(path,grid,bounds)
    return {name, path, cells:raw.length, road: warnings.reduce((s,[x,y])=>s+y-x,0)}
  })
}
console.log(JSON.stringify(result))
"""


def routes(walk, piers, highway, paint, pavement, crossing, drive, tree_xy, stripe):
    """Only the two recorded municipal footways and their single marked crossing."""
    w, s, e, n = walk['bounds']
    grid = np.fromfile(assets/'walk-grid.bin', dtype='u1')
    assert grid.size == (e-w)*(n-s) and ROAD_COST == 48
    candidate = pavement.union(crossing)
    x0, y0, x1, y1 = candidate.bounds
    i, j = np.meshgrid(np.arange(math.floor(x0)-1, math.ceil(x1)+1),
                       np.arange(math.floor(y0)-1, math.ceil(y1)+1))
    squares = sh.box(i, j, i+1, j+1)
    hit = sh.intersects(highway, squares)
    ix, pts = ((j-s)*(e-w)+i-w)[hit], sh.points(i[hit]+.5, j[hit]+.5)
    assert not grid[ix].any()
    # The pavement is simplified by a few mm in street.py. Use its actual
    # outlines for the buffered case, and the original SHP for the strict case.
    local_paving, local_bars = paint
    eligible = (sh.contains(local_paving.buffer(.15, quad_segs=2), pts) |
                sh.contains(local_bars.buffer(.72, quad_segs=2), pts))
    solids = sh.union_all([sh.Polygon(np.reshape(a, (-1, 2))) for a in walk['walls'][:-1]])
    assert not sh.intersects(solids.buffer(.94), pts[eligible]).any()
    assert not sh.intersects(stripe, squares[hit][eligible]).any()
    allowed = eligible & ~sh.contains(piers.buffer(.94, quad_segs=4), pts)
    tree = np.zeros(len(pts), dtype=bool)
    other = tree.copy()
    for u, v, radius in walk['poles']:
        if x0-2 < u < x1+2 and y0-2 < v < y1+2:
            closed = sh.contains(sh.Point(u, v).buffer(1.03+radius, quad_segs=4), pts)
            if (u, v) in tree_xy and radius == .19:
                tree |= closed
            else:
                other |= closed
    possible = allowed & ~other
    keep = possible & ~tree
    strict = keep & sh.contains(candidate, pts)
    variants = dict(current=[], strictFootway=ix[strict].tolist(), buffered=ix[keep].tolist(),
                    bufferedWithout33=ix[possible].tolist())
    stops = load(assets/'stops.json')
    cases = dict(southToNorth=[[-245.5,-243.5],[-219.5,-142.5]])
    assert all(pavement.covers(sh.Point(p)) for p in cases['southToNorth'])
    for a, b in [('B_13171','B_12675'), ('B_12675','B_13171')]:
        cases[a+'-'+b] = [walk['starts'][a][:2], stops[b]]
    args = dict(bounds=walk['bounds'], cases=cases, variants=variants)
    runs = json.loads(subprocess.check_output(['node','--input-type=module','-e',NODE],
                                             cwd=WEB, input=json.dumps(args), text=True))
    poles = {(u,v):sh.Point(u,v).buffer(rad, quad_segs=32)
             for u,v,rad in walk['poles'] if x0-2<u<x1+2 and y0-2<v<y1+2}
    reports = {}
    for name, paths in runs.items():
        rows = []
        for path in paths:
            line = sh.LineString(path['path'])
            local = line.intersection(highway.intersection(candidate.buffer(2)))
            row = dict(pair=path['name'], cells=path['cells'], totalM=r(line.length),
                       roadCostM=r(path['road']), nearP6UnderCoverM=r(local.length))
            if not local.is_empty:
                nearest = min(poles, key=lambda xy:local.distance(poles[xy]))
                row.update(underCoverXY=np.round(sh.get_coordinates(local), 4).tolist(),
                           centreToBaseM=r(local.distance(piers)),
                           centreToOriginalPoleM=r(local.distance(poles[nearest])),
                           nearestOriginalPoleXY=list(nearest),
                           inSHPZebraM=r(local.intersection(crossing).length),
                           outsideFootwayAndZebraM=r(local.difference(candidate).length),
                           unmarkedDriveM=r(local.intersection(drive.difference(crossing)).length))
            rows.append(row)
        reports[name] = dict(openedCells=len(variants[name]), routes=rows)
    return dict(pairs=cases, scenarios=reports, candidateCells=int(eligible.sum()),
                blockedByPiers=int((eligible & ~allowed).sum()),
                blockedByOtherFixtures=int((allowed & other).sum()),
                blockedOnlyBy33=int((tree & possible).sum())), pts[possible]


def study():
    inspection = load(LINE/'inspection.json')
    context = load(LINE/'context.json')
    fit = load(GIS/'galhyeon-span-fit.json')
    info = next(a for a in inspection['piers'] if a['part'] == LEFT)
    centre = sh.Point(info['localXY'])
    trial = LINE/'Galhyeon-P2-P12.glb'
    assert not context['applied'] and digest(trial) == inspection['sha256']
    assert context['registry'] == digest(LINE/'inspection.json')
    assert context['inputSHA256'] == digest(LINE/'metadata.json')
    assert load(LINE/'metadata.json')['outputs'][trial.name] == inspection['sha256']
    assert fit['origin'] == ORIGIN.tolist()
    with trial.open('rb') as source, mmap.mmap(source.fileno(), 0, access=mmap.ACCESS_READ) as raw:
        piers = collars(*read_glb(raw))
    foot = piers[LEFT]
    all_feet = sh.union_all(list(piers.values()))
    assert foot.distance(centre) == 0 and abs(foot.area-info['baseAreaM2']) < .00001
    sw = source_layer(15129912, 'RDL_SWAR_AS', {100796,100797})
    street_area = source_layer(15129912, 'RDL_RDAR_AS', {100679})[100679]
    zebra = source_layer(15129910, 'TRL_PDCR_AS', {100092})[100092]
    parcels = source_layer(15144894, 'LP_PA_BBND', {'4129010300103130017','4129010300103130014'}, 'PNU')
    lh = load(GIS/'source/lh-open-space.json')
    plan = {a['handle']:sh.Polygon(a['ring'],a.get('holes',[])) for a in lh['areas']}
    plan = {k:v for k,v in plan.items() if v.distance(centre) < 30}
    assert set(plan) == {'1BD870A'}
    walk = load(assets/'walk.json')
    street = load(GIS/'generated/street.json')
    assert 100092 in street['crossings']
    masks = {m['name']:polygon(m) for m in street['overlays']+load(GIS/'generated/meshes.json')
             if m['name'] in ('Roads','RoadWidths','Road_Paving','Road_Cross','Highway_Cover',
                              'Road_Stripe','Width_Stripe','Garden_Walk')}
    cover = masks['Highway_Cover']
    road = masks['Roads'].union(masks['RoadWidths'])
    drive = road.difference(masks['Road_Paving'])
    surface = ground_surfaces(np.array(info['localXY']))
    ground = {name:compare(foot,shape) for name,shape in surface.items()}
    for name in ('Garden_Walk', 'Road_Paving'):
        for k, v in ground[name].items():
            assert abs(v-info['groundComparison'][name][k]) < .0002
    paving = sw[100796].union(sw[100797])
    actual_paint = (masks['Road_Paving'].intersection(paving.buffer(.1)),
                    masks['Road_Cross'].intersection(zebra.buffer(.1)))
    tree_xy = {tuple(t['xy']) for t in context['trialOnlyTreeHold']}
    routes_out, corridor = routes(walk, all_feet, cover, actual_paint, paving, zebra, drive,
                                  tree_xy, masks['Road_Stripe'].union(masks['Width_Stripe']))
    tree_masks = dict(paving=masks['Road_Paving'],westPaving=paving,crossing=zebra,garden=masks['Garden_Walk'],
                      roadOutsidePaving=drive,plannedGreen=plan['1BD870A'])
    trees = tree_check(context, street, walk, centre, foot, tree_masks, corridor, cover)
    lanes = lane_check(walk, foot, sw[100796], all_feet, drive)
    assert len(lanes) == 1 and lanes[0]['index']==136
    sample = fit['sample']
    err = sample['checkBearingDifferenceDeg'][sample['columns'].index('P6-L')]
    delta = np.asarray(info['xy5186']) - sample['checkView']['xy']
    raw = np.asarray(fit['rawPierXY'][1])-ORIGIN
    # Reconstruct the 32 half-planes used by the context's shaft clipping tool.
    theta = (np.arange(32)+.5)*math.tau/32
    cut = sh.Polygon(np.asarray(fit['estimatedPierXY'][1])-ORIGIN +
                     np.column_stack((np.cos(theta),np.sin(theta)))*1.01/math.cos(math.pi/32))
    section = sh.shortest_line(centre,sw[100796])
    offset = np.diff(sh.get_coordinates(section),axis=0)[0]/section.length
    across = sh.LineString([centre,np.asarray(centre.coords[0])+offset*7])
    sources = [GIS/f'galhyeon-{n}.json' for n in ('viewpoints','field-review','span-fit')]
    sources += [GIS/n for n in ('source/lh-open-space.json','generated/street.json',
                'generated/meshes.json','fixture-review.json','navigation.py','walk.py','street.py')]
    sources += [LINE/n for n in ('context.json','inspection.json','metadata.json','sources/galhyeon_crossing.py')]
    sources += [assets/n for n in ('Gwacheon.glb','walk.json','stops.json','walk-grid.bin')]
    sources += [WEB/n for n in ('route.js','sightline.js','road-spans.js','route-worker.js')]
    return dict(asOf='2026-12-16',applied=False,approved=False,estimate=True,accessVerified=False,
                 crs='EPSG:5186',origin=ORIGIN.tolist(),axis=['eastM','northM'],datumM=55,
                 section='J104 · 갈현고가교 P6 왼쪽 (성남 방향 기준)과 과천대로 서측 지상 보행면',
                 decision=decision(),sources=observations(lh),
                 inputsSha256={str(p.relative_to(REPO)):digest(p) for p in sources},
                 glb=dict(trial=str(trial.relative_to(REPO)),sha256=inspection['sha256'],
                          localXY=info['localXY'],xy5186=info['xy5186'],baseAreaM2=r(foot.area),
                          baseVertices=len(foot.exterior.coords)-1,shaftRadiusM=1.01,
                          cityGroundLayers=ground,displaySurfaceCutInR3M2=r(context['pathCutM2']),
                          cutProjectionM2=r(surface['Garden_Walk'].intersection(cut).area),
                          gardenRemainingUnderCollarM2=r(foot.difference(cut).intersection(surface['Garden_Walk']).area)),
                 positioning=dict(rawToModelM=r(centre.distance(sh.Point(raw))),
                          checkPano=sample['checkView']['panoid'],bearingResidualDeg=err,
                          modelToCheckRayM=r(np.linalg.norm(delta)*abs(math.sin(math.radians(err)))),
                          note='별도 시점 시선과 모델의 횡방향 차이다. 측량 오차 범위나 보도 이격의 보증값으로 쓸 수 없다.'),
                 baseVsGIS={name:compare(foot,shape) for name,shape in {
                          'RDL_RDAR_AS 100679':street_area,'RDL_SWAR_AS 100796':sw[100796],
                          'RDL_SWAR_AS 100797':sw[100797],'TRL_PDCR_AS 100092':zebra,
                          'mapRoad':road,'roadExcludingPaving':drive,'Garden_Walk':masks['Garden_Walk'],
                          'LH 1BD870A':plan['1BD870A'],**parcels}.items()},
                 groundLink=dict(sidewalkOrder=[100796,100092,100797],
                          axisToSidewalkBearingDeg=r(math.degrees(math.atan2(*offset))%360),
                          swSectionXY=sh.get_coordinates(across.intersection(sw[100796])).round(4).tolist(),
                          sectionWidthM=r(across.intersection(sw[100796]).length),
                          gapsFromSHPZebraM={k:r(zebra.distance(g)) for k,g in sw.items()},
                          crossingUnderCoverM2=r(zebra.intersection(cover).area),
                          pavingUnderCoverM2=r(paving.intersection(cover).area),
                          nearestStartOrStopM=info['groundComparison']['nearestStartOrStopM'],
                          crossingTrafficMastsAtJ104=sum(t['junction']=='J104' for t in street['traffic']['sites'])),
                 backgroundLanes=lanes,
                 trialTrees=dict(source='RDL_TREE_PS',originalPoles=len(trees),
                          bySurface=dict(Counter(s for t in trees for s in t['on'])),
                          onHighwayCover=sum(t['onHighwayCover'] for t in trees),
                          overlappingFoot=sum(t['poleToFootGapM']<=0 for t in trees),rows=trees),
                 navigation=dict(method=method(),**routes_out))


def decision():
    return [
        'P6 왼쪽 기둥 주위는 두 촬영월 모두 흙과 풀로 보인다. 과천대로 서편 지상 보행면은 기둥에서 차도 쪽이다. 보도 100796에서 과천대로5길 쪽으로 등록 횡단보도 100092를 건너 100797에 이르는 방향과 부합한다. 고가 상판으로 올라가는 연결선은 없다.',
        'Garden_Walk는 street.py가 도로 경계 바깥 2.2m 이내에 만든 보완면이다. 다음 검토 사본에서만 P6 왼쪽 기단 64각 투영과 겹치는 Garden_Walk 삼각형을 자를 수 있다. r3의 32개 절단면은 기둥 반경을 기준으로 하므로 기단과의 중첩이 일부 남는다. 절단된 경사면적과 수평 투영면적을 구별한다.',
        '주변 행인 왕복선은 walk.lanes의 0부터 센 136번이다. 기단과 인체 반경을 제외하면 15m를 유지하는 조각이 없다. 사본에서는 이 선을 보류한다. 보도 안 평행 이동 시험은 구조물 배치 가능성만 나타내며 가설 펜스와 공사 동선이 미확정이다.',
        'RDL_SWAR_AS 보도, 등록 횡단면, 차도, 대지, 계획 녹지를 옮기거나 파지 않는다. 계획 1BD870A 경관녹지와 지적 313-17도 및 313-14도가 중첩한다. 도로 지목은 포장 범위를 보증하지 않는다. 등록 보도와의 간격보다 별도 시점의 위치 잔차가 크다.',
        '가로수 33개는 시야 비교를 위해 r3 도시 사본에서만 가렸다. 검토 모형의 P6 왼쪽 기단과 겹치는 줄기는 없고 5길 쪽 펜스 밖 식재도 관찰된다. 각 가로수 원위치와 표시, 보행 장애물은 함께 보존한다. 근접한 나무의 존치 여부는 준공 후 좌표로 다시 확인한다.',
        '가로수 33개 중 서편 격자 후보를 막는 나무는 6그루다. 33개 제약을 무시한 모의 경로 중 B_12675에서 B_13171 쪽으로 갈 때 기존 104236의 충돌 원 바깥과 안내선 사이가 0.143m로 좁아진다. 인체 여유 0.355m보다 작다. 위치를 보존한 시험에서는 이 충돌이 없다.',
        '현행 Highway_Cover가 지상 경로도 막는다. 비용 1의 횡단보도 완충 범위를 허용하면 거리값이 줄지만 실제 등록 횡단면을 벗어난다. 준공 측량·연석 진입부·교각 기단·펜스 철거와 개방, 볼라드·가로수·신호대 위치를 확인하기 전에는 평면 차단을 해제하지 않는다. 상판과 하부의 충돌 및 안내를 분리해 비교해야 한다.'
    ]


def method():
    return [
        '현행 walk-grid.bin을 복사해 웹 route.js의 역방향 A*, sightline.js의 평활화, road-spans.js의 차도 구간 계산을 순서대로 실행한다. 현재 지도 파일은 바꾸지 않는다. 남북 시험점은 보도 100796과 100797 내부의 통행 가능 셀이다. 건물은 가장 가까운 북측과 남측 출발점 및 상대편 정차점이다.',
        'current는 현재 배포용 격자다. 다른 실험은 Highway_Cover와 닿는 1m 셀 중 보도 두 개 및 횡단보도 한 곳만 대상으로 한다. 경계 폐곡선과 실선에 걸리지 않음을 검사하고 기단 0.94m 여유와 기둥형 장애물 반경에 1.03m를 더한 영역을 제외한다.',
        'buffered는 기존 navigation.py와 같이 보도 외곽에 0.15m, 횡단보도 흰색 막대에 0.72m를 더한 영역 안의 셀 중심에만 비용 1을 준다. strictFootway는 이 중 시 등록 보도 또는 횡단보도 안에 중심이 있는 셀만 연다. bufferedWithout33은 후보 구간에서 가로수 33개에 의한 차단만 무시한다. 그 밖의 나무·가로등과 전체 격자 나머지는 그대로다.',
        'roadCostM은 경로 전체의 비용 48 차도 길이다. nearP6UnderCoverM은 시 보도 및 횡단 다각형 2m 이내와 평면 고속도로 표시가 겹치는 구간 길이다. unmarkedDriveM은 해당 구간 중 지도 차도 도형에서 등록 횡단면을 뺀 부분이다. 완충 판정 때문에 둘은 다를 수 있다. centreToOriginalPoleM은 모든 모의 조건에서 원래 장애물 바깥까지의 거리다.',
        '가로수별 on은 각 점이 속한 면을 중복 집계한다. westPaving은 paving의 두 서편 보도에 한정하며 onHighwayCover는 고가도로 평면 표시다. blocksSidewalkCells는 교각과 다른 장애물을 피한 완충 후보를 가로수만 막는 경우다. 신호대 개수는 지도 내 J104 표식 수로 현장 개수와 다르다.',
        '배경 행인선 검토는 별도다. 남쪽으로 기존 선을 따라 1m 이동한 뒤 0~5m 범위를 보도 안쪽으로 직각 이동해 1cm 단위로 검사한다. 보도 경계와 차도에서 0.52m, 기존 가로수·가로등·교각 표면에서 1.55m의 여유를 둔다. 행인선 길이와 방향은 그대로다.'
    ]


def observations(lh):
    checked = [
        ('1211728507',231,5,'P6 표찰 기둥과 흙·풀, 가설 펜스, 차도 쪽 보행면.'),
        ('1211808450',249,4,'기둥 가까이 가로수 열은 보이지 않는다. 5길 쪽 회색 격자 보도와 점자블록·볼라드가 보인다.'),
        ('1211729099',344,0,'먼 거리에서 적백 울타리와 기둥 둘, 신호대, 낮은 녹지를 확인했다.'),
        ('1211728510',245,7,'공사 중인 하부, 회색 패턴 보도, 차도 사이의 적백 가설 펜스 및 연석 쪽 좁은 포장·흙띠.'),
        ('1211728521',337,6,'P6 표찰, 교각 주위 흙, 임시 펜스와 보도, 소화전 및 서 있는 보행자가 보인다.')
    ]
    kakao = [dict(panoId=pid,pan=pan,tilt=tilt,date='2026-06',note=note,
                  url=f'https://map.kakao.com/?panoid={pid}&pan={pan}&tilt={tilt}&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW')
             for pid,pan,tilt,note in checked]
    naver = dict(panoId='suObD3grhdTLIu9v3bn6bA',pan=244,tilt=0,date='2026-04',
                 url='https://map.naver.com/p?c=16.00,0,0,0,adh&p=suObD3grhdTLIu9v3bn6bA,244,0,90,0,0,Float',
                 note='P6 표찰과 두 기둥, 기둥 주위 흙과 풀, 낮은 적백 임시 펜스와 교차로 회색 포장·볼라드 열, 5길 쪽 펜스 바깥 가로수.')
    progress = dict(title='과천시 과천대로 축소공사',statusDate='2026-07-01',
                    url='https://www.gccity.go.kr/portal/contents.do?mId=0305020200',
                    pageSnapshotSha256='59220a5501d500e246010a437cd857e5fb1a26a707b4f4b8ca47d2cd39e2c973',
                    note='신갈현교차로~갈현삼거리 구간 하행 공정률 65%. 하행 경계석·보도 설치는 향후 일정이다. P6 자체의 공정률이나 12월 통행 상태를 뜻하지 않는다.')
    photos = [dict(published=a['published'],page=a['url'],
                   image={k:img[k] for k in ('key','url','exifDate','sha256')})
              for a in load(GIS/'galhyeon-field-review.json')['fieldEvidence'] for img in a['photos']
              if img['key'] in ('photo2','2046-3','2066-1')]
    checks = {p:sha for sha,p in (row.split() for row in (GIS/'checksums.txt').read_text().splitlines())}
    municipal = []
    for code, layers in [(15129912,['RDL_SWAR_AS','RDL_RDAR_AS','RDL_TREE_PS']),
                         (15129910,['TRL_PDCR_AS'])]:
        name = f'source/{code}.zip'
        assert checks[name] == digest(GIS/name)
        municipal.append(dict(url=f'https://www.data.go.kr/data/{code}/fileData.do',
                              date=DATES[code],layers=layers,sha256=checks[name]))
    assert digest(GIS/'source/15144894.zip') == lh['sources'][2]['sha256']
    return dict(kakao=kakao,naver=naver,
                observationLimits='주 작업자가 두 서비스의 해당 파노라마를 직접 대조했다. 시야에 보이는 포장과 임시 울타리의 배치를 기록했다. 이격거리, 펜스 안쪽 최종 포장, 가로수별 존치, 12월 개방 여부는 미확정이다.',
                municipal=municipal,planAndCadastre=lh['sources'],planLimits=lh['limits'],
                roadWorks=progress,publicPhotos=photos,
                photoLimits='과천시 2025년 복구 현장과 2026년 4월 하부 체육시설 사진이다. 2046-3에서 P8~P11이 보이며 P6 보도 경계를 결정할 자료는 아니다.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Compare to the saved review, without writing.')
    check = parser.parse_args().check
    report = study()
    rows = report['trialTrees']['rows']
    assert sum(t['blocksSidewalkCells'] for t in rows) == 6
    assert report['trialTrees']['overlappingFoot'] == 0
    paths = report['navigation']['scenarios']
    assert paths['current']['routes'] == paths['strictFootway']['routes']
    assert all(x['centreToOriginalPoleM'] > RAD and x['centreToBaseM'] > RAD
               for x in paths['buffered']['routes'])
    test = paths['buffered']['routes'][0]
    assert test['unmarkedDriveM'] > 1 and test['roadCostM'] == 0
    reverse = paths['bufferedWithout33']['routes'][2]
    assert reverse['centreToOriginalPoleM'] < RAD
    assert reverse['nearestOriginalPoleXY'] == next(t['xy'] for t in rows if t['id']==104236)
    text = json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False)
    if check:
        if json.loads(text) != load(GIS/'galhyeon-p6-review.json'):
            raise SystemExit('P6 review changed. Compare the new report before replacing the saved review.')
        print('Verified P6-L: 22 bases, 33 tree IDs, 1 lane, 4 grid variants, 12 JS routes.')
    else:
        print(text)


if __name__ == '__main__':
    main()
