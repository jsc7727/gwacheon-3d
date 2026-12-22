"""Read-only comparison of two r3 bridge bases with the existing river paths.

From packages/gis run .venv/bin/python -B galhyeon_paths.py --check.
Add --probe for a two-way web collider test in memory.
--write regenerates only galhyeon-paths-review.json. No map or route is edited.
"""
import argparse
import json
import math
import mmap
import subprocess

import numpy as np
import shapely as sh
from shapely.affinity import affine_transform, translate

from galhyeon_west import triangulate
from river_plan import LINES, PLAN
from test_galhyeon_line import samples
from test_galhyeon_section import read_glb
from test_galhyeon_span import ORIGIN, ROOT, close, digest, enu_matrix, load, require

REPO = ROOT.parents[1]
R3 = REPO / 'apps/blender/review-queue/infrastructure/galhyeon-line/r3'
REPORT = ROOT / 'galhyeon-paths-review.json'
GLB = R3 / 'Galhyeon-P2-P12.glb'
ASSETS = ROOT.parent / 'assets'
GEN = ROOT / 'generated'
WALK = REPO / 'apps/web/walk'
TARGETS = {'P3': ('galhyeon', 'west'), 'P12': ('jebiul', 'east')}
# simulation.js uses a .33 m circle and a .025 m controller offset.
PAD = .355
RUN = 6.
VIEWS = {
    'P3': [
        ('1211808938', 90, 5, 'P2·P3 표찰, 주차 차량과 녹색 가설펜스. 오른쪽 둑에 갈색 난간과 낮은 다리.'),
        ('1211803979', 252, 4, '과천대로5길에서 본 P3 앞 흙막이와 강재 가설 구조. 공사 구간에 가려짐.'),
        ('1211803845', 170, 6, '삼현로에서 돌제방과 목제형 난간, 밝은 포장길과 녹지가 교량 쪽으로 휨. 하부에 장비와 주차 차량.'),
    ],
    'P12': [
        ('1211808405', 177, 4, '과천대로6길'),
        ('1211808401', 192, 7, '과천대로6길'),
        ('1211808411', 158, 7, '과천대로6길'),
    ],
}
OBSERVATIONS = {
    'P3': 'P3의 바닥 접점은 가려짐. 난간과 포장길이 어느 쪽으로 통과하는지는 판독 보류.',
    'P12': '세 구도 종합. 횡단보도·보도·검정 울타리 뒤의 교각, 녹색 운동장과 낮은 수변, P12 뒤 계단식 회색 옹벽과 사면. 하부 길과 기둥 사이의 정량 이격은 확인 불가.',
}
DECISIONS = {
    'P3': '양쪽 모두 모형 보행 폭이 부족하다. 중앙의 보행 시험점은 충돌 검사용이다. 실제 갈현천 길이 끊겼다는 근거는 없다. 가설물 철거 후 기단과 보행면 양 끝이 함께 보이는 시점 또는 준공 측점이 필요하다. 길과 기둥을 옮기거나 호안과 잔디를 통행 면적으로 편입하지 않는다.',
    'P12': '제비울천 길의 둑 쪽에 기둥과 보행자 간격을 확보할 수 있다. 기존 외곽 안의 시험선으로 검증한다. 호안의 강한 횡경사를 길 폭으로 산입하지 않는다. 두 기하를 고정하고 기단과 옹벽 쪽 길 폭을 재확인하기 전까지 경로를 개방하지 않는다.',
}


def limits(a):
    return [float(np.min(a)), float(np.max(a))]


def clean(v):
    if isinstance(v, dict):
        return {k: clean(x) for k, x in v.items()}
    if isinstance(v, (list, tuple, np.ndarray)):
        return [clean(x) for x in v]
    if isinstance(v, (float, np.floating)):
        return round(float(v), 5) or 0.
    if isinstance(v, np.generic):
        return v.item()
    return v


def read_columns(raw):
    doc, data = read_glb(raw)
    result = {k: {} for k in TARGETS}
    for node in doc['nodes']:
        meta = node['extras']
        key = meta['segment']
        if key not in result or meta['part'] != key + '_Right_Column':
            continue
        require(meta['estimate'] and meta['spanId'] == 'P2-P12', 'Unexpected bridge')
        matrix = enu_matrix(node)
        pts = [data(p['attributes']['POSITION'], True) for p in doc['meshes'][node['mesh']]['primitives']]
        result[key][meta['finish']] = np.vstack(pts) @ matrix[:3, :3].T + matrix[:3, 3]
    return result


def local_triangles(mesh, centre):
    tris = np.asarray(mesh[0], dtype=np.float32)[mesh[1]].astype(float)
    low, high = tris[:, :, :2].min(1), tris[:, :, :2].max(1)
    near = np.all((high >= centre-10) & (low <= centre+10), axis=1)
    tris = tris[near]
    return tris[sh.area(sh.polygons(tris[:, :, :2])) > 1.e-9]


def slopes(tris, line, u, n):
    """Restrict gradients to nonzero intervals of the test line, not nearby banks."""
    pieces = sh.intersection(sh.polygons(tris[:, :, :2]), line)
    keep = sh.length(pieces) > 1.e-7
    require(sh.union_all(pieces[keep]).length >= line.length-.001, 'Path surface discontinuity')
    t = tris[keep]
    normal = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0])
    gradient = -normal[:, :2]/normal[:, 2:] * 100
    return dict(alongPct=limits(gradient @ u), acrossPct=limits(gradient @ n))


def contact(tris, base, shaft, u, n, z):
    """Measure only where a triangle meets the footprint, preserving its own plane."""
    shapes = sh.polygons(tris[:, :, :2])
    projected = sh.union_all(shapes)
    hit = sh.intersection(shapes, base)
    take = sh.area(hit) > 1.e-10
    result = dict(gapM=base.distance(projected), baseOverlapM2=projected.intersection(base).area,
                  shaftOverlapM2=projected.intersection(shaft).area)
    if take.any():
        t = tris[take]
        normal = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0])
        gradient = -normal[:, :2] / normal[:, 2:]
        xy, idx = sh.get_coordinates(hit[take], return_index=True)
        levels = t[idx, 0, 2] + np.sum((xy-t[idx, 0, :2])*gradient[idx], axis=1)
        require(levels.min() > z[0] and levels.max() < z[1], 'Shaft does not cross terrain')
        result.update(localZ=limits(levels), alongPct=limits(100*gradient @ u),
                      acrossPct=limits(100*gradient @ n))
    return result


def clearance(path, base, edges):
    """The ends of this 12 m test section are artificial, so pad the approach probes inwards."""
    free = path.buffer(-PAD, quad_segs=64).difference(base.buffer(PAD, quad_segs=64))
    spans = [s for s in sh.get_parts(free) if s.area > .000001]
    blocked = sh.LineString([(-RUN+.5, 0), (RUN-.5, 0)])
    for s in spans:
        blocked = blocked.difference(sh.LineString([(s.bounds[0], 0), (s.bounds[2], 0)]))
    result = dict(connected=any(s.bounds[0] < -RUN+.5 and s.bounds[2] > RUN-.5 for s in spans),
                  noCentreIntervalM=[[p.bounds[0], p.bounds[2]] for p in sh.get_parts(blocked)
                                     if not p.is_empty and p.length > 1.e-5])
    for side, edge in edges.items():
        gap = base.distance(edge)
        result[side] = dict(gapM=gap, remainingCentreWidthM=max(0., gap-2*PAD),
                            deficitM=max(0., 2*PAD-gap))
    return result


def bearings(label, side, c, n, path, base, edges, transform):
    record = load(R3 / 'sources' / ('galhyeon-' + side + '.json'))
    cam = {r['panoId']: r for r in record['cameras']}
    shaft = next(r for r in record['piers'] if r['label'] == label)['right']
    poses = np.asarray([cam[v['panoId']]['xy'] for v in shaft['cameras']])
    angle = np.asarray([v['bearingDeg'] for v in shaft['cameras']])
    fitted = triangulate(poses, angle)[0]
    close(fitted, shaft['raySolutionXY'], 'Camera solution', .0001)
    delta = fitted-ORIGIN-c
    cases = {'turnOneDegree': [], 'cameraShift40cm': [], 'omitOne': []}
    for i in range(len(angle)):
        for sign in (-1., 1.):
            rotated = angle.copy()
            rotated[i] += sign
            cases['turnOneDegree'].append(triangulate(poses, rotated)[0] - fitted)
            for j in (0, 1):
                moved = poses.copy()
                moved[i, j] += .4*sign
                cases['cameraShift40cm'].append(triangulate(moved, angle)[0] - fitted)
        use = np.arange(len(angle)) != i
        cases['omitOne'].append(triangulate(poses[use], angle[use])[0] - fitted)
    tests = {}
    for k, offsets in cases.items():
        # Preserve the original left/right spacing correction in every perturbation.
        checks = [clearance(path, translate(base, *(transform @ d)), edges) for d in offsets]
        tests[k] = dict(trials=len(checks), maximumXYM=max(np.linalg.norm(v) for v in offsets),
                        bankwardChangeM=limits(np.asarray(offsets) @ n),
                        connectedCount=sum(r['connected'] for r in checks),
                        maximumSideGapRangeM=limits([max(r['bank']['gapM'], r['water']['gapM']) for r in checks]))
    close(tests['turnOneDegree']['maximumXYM'], shaft['oneDegreeSensitivityM'], 'Angle sensitivity', .0001)
    views = []
    for pano, pan, tilt, note in VIEWS[label]:
        v = cam[pano]
        vector = c+ORIGIN-v['xy']
        views.append(dict(panoId=pano, date=v['date'], cameraXY5186=v['xy'], distanceM=np.linalg.norm(vector),
                          bearingToModelDeg=math.degrees(math.atan2(*vector)) % 360,
                          pan=pan, tilt=tilt, note=note,
                          url=f'https://map.kakao.com/?panoid={pano}&pan={pan}&tilt={tilt}&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW'))
    return dict(centreFromRays5186=fitted, rayMinusModelXYM=delta, centreDifferenceM=np.linalg.norm(delta),
                rawFitBankwardDeltaM=delta @ n, camerasUsed=len(poses), rmsDeg=shaft['rmsDeg'],
                maximumCrossTrackM=max(abs(x['crossTrackErrorM']) for x in shaft['cameras']),
                sensitivity=tests, comparisonViews=views, observation=OBSERVATIONS[label])


def probe_web(label, path, base, trace):
    """Add the two outlines to a disposable walk map. This only tests XY collisions."""
    script = """
    import {readFileSync} from 'node:fs'
    import {simulation} from './apps/web/walk/simulation.js'
    const map = JSON.parse(readFileSync('packages/assets/walk.json'))
    const {walls,trace} = JSON.parse(readFileSync(0))
    const sim = await simulation({...map, walls: [...map.walls,...walls]}, ()=>0)
    const distances = []
    for (const direction of [1,-1]) {
      const start = trace.points.at(direction===1 ? 0 : -1)
      const end = trace.points.at(direction===1 ? -1 : 0)
      sim.place([...start.localXY,trace.headingDeg+(direction===1 ? 0 : 180)])
      for(let i=0;i<330;i++) sim.move(1/60,1,0,false)
      distances.push(Math.hypot(sim.state.x-end.localXY[0],sim.state.y-end.localXY[1]))
    }
    sim.free()
    console.log(JSON.stringify(distances))
    """
    walls = [sh.get_coordinates(g.exterior).ravel().tolist() for g in (path, base)]
    raw = subprocess.check_output(['node', '--input-type=module', '-e', script], cwd=REPO,
                                  input=json.dumps(clean(dict(walls=walls, trace=trace))), text=True)
    gaps = json.loads(raw)
    require(len(gaps)==2 and all(x < .1 if trace['through'] else x > 5 for x in gaps), label+' collider')
    print(label, 'distance to opposite endpoint (m), forward and reverse', clean(gaps))


def study(label, column, ref, terrain, walk, grid, deck, probe):
    stream, side = TARGETS[label]
    river = LINES[stream]
    shaft3 = column['Cast']
    c = (shaft3[:, :2].max(0)+shaft3[:, :2].min(0))*.5
    close(c, ref['localXY'], 'Placement')
    low, high = limits(shaft3[:, 2])
    rim = column['Pour']
    base = sh.convex_hull(sh.multipoints(rim[abs(rim[:, 2]-low) < .002, :2]))
    shaft = sh.convex_hull(sh.multipoints(shaft3[:, :2]))
    close(base.area, ref['baseAreaM2'], 'Collar')
    centre = sh.Point(c)
    offset = river.distance(centre)
    q = np.asarray(river.interpolate(river.project(centre)).coords[0])
    n = (c-q)/offset
    u = n[::-1]*[1, -1]
    transform = np.array([u, n])
    affine = [*u, *n, -u @ c, -n @ c]
    layers = {}
    projected = {}
    for name, mesh in terrain['layers'].items():
        if not mesh[1]:
            continue
        tri = local_triangles(mesh, c)
        if not len(tri):
            continue
        layers[name] = tri
        projected[name] = contact(tri, base, shaft, u, n, [low, high])
    close(projected['River_Sand']['baseOverlapM2'], ref['groundComparison']['River_Sand']['overlapM2'], 'Footway')
    close(sum(v['baseOverlapM2'] for k, v in projected.items() if k.startswith('River_')), base.area, 'Banks')
    sand = layers['River_Sand']
    sandShape = sh.union_all(sh.polygons(sand[:, :, :2]))
    frame = sh.box(-RUN, -4, RUN, 4)
    strip = affine_transform(sandShape, affine)
    path = strip.intersection(frame)
    require(path.geom_type == 'Polygon', 'Separate opposed bank in study window')
    cross = strip.intersection(sh.LineString([(0, -4), (0, 4)]))
    a, b = cross.bounds[1], cross.bounds[3]
    close(cross.length, 2.6, 'Nominal reconstructed path', .001)
    edges = {'water': strip.boundary.intersection(sh.box(-RUN, -4, RUN, (a+b)/2)),
             'bank': strip.boundary.intersection(sh.box(-RUN, (a+b)/2, RUN, 4))}
    shape = affine_transform(base, affine)
    grip = clearance(path, shape, edges)
    # A centred probe stops on both sides at P3. P12 permits a separate
    # straight test trace halfway between the actual outer rim and bank.
    traceY = (a+b)/2 if not grip['connected'] else (shape.bounds[3]+b)/2
    station = [-5, -2, 0, 2, 5]
    points = c + np.outer(station, u) + traceY*n
    line = sh.LineString(points)
    wallDistance = min(line.distance(sh.LineString(np.reshape(r, (-1, 2)))) for r in walk['walls'])
    poleDistance = min(line.distance(sh.Point(x, y))-r-.08 for x, y, r in walk['poles'])
    ground = samples(sand, points, True)
    cover = samples(layers['Highway_Cover'], points, True)
    require(np.isfinite([ground, cover]).all(), 'Probe outside map')
    clear = line.distance(base) > PAD and line.distance(sandShape.boundary) > PAD
    require(clear == grip['connected'] and min(poleDistance, wallDistance) > PAD, 'Test trace')
    west, south = walk['bounds'][:2]
    window = sh.Polygon(c+np.asarray(frame.exterior.coords) @ transform)
    selected = sandShape.intersection(window)
    x0, y0, x1, y1 = selected.bounds
    x, y = np.meshgrid(np.arange(math.floor(x0), math.ceil(x1)), np.arange(math.floor(y0), math.ceil(y1)))
    hit = sh.intersects(selected, sh.box(x, y, x+1, y+1))
    values = grid[y[hit]-south, x[hit]-west]
    require(not values.any() and deck.covers(selected), 'Existing cover assumption changed')
    foot = local_triangles(walk['riverSurface'], c)
    lowerArea = sh.union_all(sh.polygons(foot[:, :, :2])).intersection(selected).area if len(foot) else 0.
    require(lowerArea < .00001, 'Current lower walking surface changed')
    probes = []
    for s, xy, z, z0 in zip(station, points, ground, cover):
        point = sh.Point(xy)
        probes.append(dict(stationM=s, localXY=xy, riverLocalZ=z, legacyCoverLocalZ=z0, coverAbovePathM=z0-z,
                           edgeGapM=point.distance(sandShape.boundary), baseGapM=point.distance(base),
                           centreFits=point.distance(base)>PAD and point.distance(sandShape.boundary)>PAD,
                           routeCost=int(grid[math.floor(xy[1])-south, math.floor(xy[0])-west])))
    ray = bearings(label, side, c, n, path, shape, edges, transform)
    result = dict(part=ref['part'], stream=PLAN[stream]['name'], localXY=c, xy5186=c+ORIGIN,
                axisFootXY=q, distanceToAxisM=offset, along=u, bankward=n,
                source=PLAN[stream]['reference'], riverEvidence=load(ROOT/'river-review.json')['evidence'][stream]['siteNotes'],
                collarM2=base.area, castM2=shaft.area, shaftZ=[low, high], ground=projected,
                existingRoadGapM={k: ref['groundComparison'][k]['gapM'] for k in ('mapRoad', 'Road_Paving', 'RDL_RDAR_AS')},
                stationZeroPathM=[a, b], collarAcrossM=[shape.bounds[1], shape.bounds[3]],
                clearance=grip, shaftOnly=clearance(path, affine_transform(shaft, affine), edges),
                trace=dict(offsetFromBaseM=traceY, bankwardFromPathCentreM=traceY-(a+b)/2,
                           through=clear, headingDeg=math.degrees(math.atan2(*u))%360,
                           minEdgeGapM=line.distance(sandShape.boundary), minBaseGapM=line.distance(base),
                           minCurrentWallGapM=wallDistance, minCurrentPoleGapM=poleDistance,
                           slopes=slopes(sand, line, u, n), points=probes),
                legacy=dict(coveredAreaM2=selected.area, lowerWalkTinM2=lowerArea, routeCells=int(hit.sum()),
                            openRouteCells=int(np.count_nonzero(values)), deckMaskBoundaryM=deck.boundary.distance(centre)),
                imageFit=ray, decision=DECISIONS[label])
    if probe:
        probe_web(label, selected, base, result['trace'])
    return result


def report(probe=False):
    sources = [GLB, R3/'inspection.json', R3/'metadata.json', GEN/'terrain.json', GEN/'river-bridges.wkb',
               ASSETS/'walk.json', ASSETS/'walk-grid.bin', ROOT/'river-review.json', ROOT/'waterways.json',
               ROOT/'river_plan.py', ROOT/'navigation.py', WALK/'simulation.js', WALK/'surface.js',
               R3/'sources/galhyeon-west.json', R3/'sources/galhyeon-east.json']
    hashes = {p: digest(p) for p in sources}
    inspection = load(R3/'inspection.json')
    close(inspection['origin'], ORIGIN, 'Map and study origin')
    close(PLAN['origin'], ORIGIN, 'River origin')
    require(inspection['estimate'] and not inspection['approved'] and not inspection['applied'], 'Unexpected state')
    require(hashes[GLB] == inspection['sha256'] and hashes[R3/'metadata.json'] == inspection['metadataSHA256'],
            'Wrong reference revision')
    for path in (GEN/'terrain.json', ASSETS/'walk.json', ASSETS/'walk-grid.bin'):
        key = ('assets/' if path.parent == ASSETS else 'generated/') + path.name
        require(hashes[path] == inspection['inputHashes'][key], 'Reference map changed ' + key)
    with GLB.open('rb') as f:
        with mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as raw:
            columns = read_columns(raw)
    terrain = load(GEN/'terrain.json')
    walk = load(ASSETS/'walk.json')
    require(terrain['riverSurface'] == walk['riverSurface'] and walk['datumM'] == 55, 'TIN mismatch')
    west, south, east, north = walk['bounds']
    grid = np.fromfile(ASSETS/'walk-grid.bin', 'u1').reshape(north-south, east-west)
    deck = sh.from_wkb((GEN/'river-bridges.wkb').read_bytes())
    refs = {x['part']: x for x in inspection['piers']}
    sites = {key: study(key, col, refs[key+'_Right_Column'], terrain, walk, grid, deck, probe)
             for key, col in columns.items()}
    require(not sites['P3']['trace']['through'] and sites['P12']['trace']['through'], 'Review connectivity again')
    return clean(dict(asOf='2026-12-16', estimate=True, approved=False, applied=False, verifiedElevation=False,
                      crs='EPSG:5186', origin=ORIGIN, datumM=55, avatarRadiusM=.33, controllerOffsetM=.025,
                      requiredDiameterM=2*PAD, halfWindowM=RUN,
                      scope='갈현고가교 r3의 성남 방향 오른쪽 기둥과 현행 하천 지형 비교. 미승인 모형의 수치이며 실제 하부 통행, 수직고 또는 법정 보행 폭 판정에는 사용할 수 없다.',
                      method=[
                          '좌표는 동·북 순서, 높이는 기준 표고 55m를 뺀 값이다. XY5186 이외 좌표는 원점 기준이다. along은 하천 안내선의 국소 접선, bankward는 하상에서 기둥을 향한 직교 단위벡터다. 양의 횡방향은 둑 쪽이다.',
                          'GLB 기둥의 실제 정점에서 하단 띠(Pour)와 몸통(Cast)의 평면 외곽을 각각 구했다. 띠는 매입되어 기단 투영은 보수적인 충돌 범위다. 각 지형 삼각형과의 교차부에서 높이와 기울기를 확인했다. Highway_Cover는 중복되는 기존 도로 도형으로 하천 지면 합계에서 제외한다.',
                          '기둥 중심 전후 6m에서 River_Sand를 길로 한정한다. 기단과 길 양 경계 간 최단거리를 재고 웹 반경과 간격을 합한 0.355m만큼 길 안쪽과 기단 바깥쪽을 제외했다. 양끝을 잇는 연속 다각형과 중심점 배치 불가 구간을 구했다. deficitM은 남은 폭 대비 부족분으로 호안 침범 깊이를 포함하지 않는다.',
                          '--check --probe는 메모리의 현행 웹 보행 장애물 목록에 기단과 길 외곽 두 폐곡선만 추가한다. 시험선 양끝에서 각 330프레임 동안 60Hz로 직진한다. 수평 충돌 검증으로, 높이는 별도 지형 삼각형으로 확인한다.',
                          '시험점은 양쪽 5m 범위의 모형용 좌표다. trace의 경사는 시험선과 길이 방향으로 만나는 삼각형의 종·횡 경사 범위다. ground는 각 기단 투영에 닿는 삼각형만 집계한다. 양의 값은 해당 축 방향의 오르막이다.',
                          '현재 웹은 상부 도형을 포함한 최고면을 밟는다. 기존 하천 보행 TIN은 덮개에서 잘려 있으며 1m 안내 격자 비용 0은 차단이다. 단면상의 통과 판정으로 웹 길 안내나 현장 통행을 확정하지 않는다.',
                          '카카오 로드뷰 2026년 6월 여섯 구도는 주 작업자가 직접 대조했다. 수평 방위선 계산에는 별도로 r3의 촬영점별 기존 판독값을 사용했다. 한 점씩 ±1° 회전, 동서남북 0.4m 이동, 한 점씩 제외해 재교차하고 그 변화량만 원래 기둥에 가상 적용했다. 시도별 통과 횟수는 확률 또는 위치 신뢰구간이 아니다.',
                          '하천 안내선과 2.6m 길 폭은 추정이다. 이 오차가 영상 시선 민감도에 포함되지는 않는다. 준공 후 단면과 독립적인 양안 관측을 확보할 때까지 공용 도로·지형·기둥·격자는 유지한다.',
                      ],
                      inputs={str(p.relative_to(REPO)): h for p,h in hashes.items()},
                      piers=sites))


if __name__ == '__main__':
    arg = argparse.ArgumentParser(description=__doc__)
    mode = arg.add_mutually_exclusive_group()
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--write', action='store_true')
    arg.add_argument('--probe', action='store_true', help='Also test the web XY controller in memory')
    args = arg.parse_args()
    if args.probe and not args.check:
        arg.error('--probe requires --check')
    result = report(args.probe)
    if args.write:
        REPORT.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    elif args.check:
        require(result == load(REPORT), 'Review or source changed')
        print('Verified two isolated path comparisons. Map unchanged.')
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
