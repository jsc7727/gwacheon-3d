"""Estimate western shaft centres from the archived J101–J103 panorama reads.

Run in packages/gis with python galhyeon_west.py --output /tmp/west.json.
This reads map evidence only. No span, alignment or proposed pier is installed.
"""

import argparse
import hashlib
import json
import math
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np
import shapely as sh
from terrain import sample

ROOT = Path(__file__).resolve().parent
ORIGIN = np.array([198450.0, 534750.0])
LIMIT = 3.0
# One record per camera. The inner keys are horizontal view bearings, the
# values are shaft-centre image columns (1280 x 720, tilt and zoom zero).
PIXEL_SOURCE_SHA256 = '91a55b8f5ac8e62297ad994077b60582aa46dcbb7cbea08eabed45f98819355f'
PIXELS = {
    1211808938: {
        37: {'1L': 540, '2R': 847, '2L': 756, '3R': 1125, '3L': 955},
        85: {'2R': 518, '2L': 433, '3R': 674, '3L': 596, '4R': 748, '5R': 783},
        13: {'1L': 694, '2R': 1132, '2L': 965},
        110: {'2R': 302, '2L': 129, '3R': 510, '3L': 417, '4R': 585, '5R': 622},
    },
    1211803845: {
        216: {'1R': 706, '1L': 766, '2R': 497, '2L': 465, '3R': 267, '3L': 140},
        175: {'1R': 1093, '2R': 770, '2L': 739, '3R': 611, '3L': 554, '4L': 453},
        236: {'1R': 575, '1L': 634, '2R': 315, '2L': 258},
        138: {'2R': 1174, '2L': 1120, '3R': 860, '3L': 800, '4L': 695},
    },
    1211803979: {
        205: {'3R': 1027, '3L': 1230, '4R': 752, '4L': 805, '5R': 525, '5L': 487, '6R': 290, '6L': 176},
        250: {'1L': 882, '2R': 752, '2L': 825, '3R': 653, '3L': 730, '4R': 450, '4L': 504},
        158: {'5R': 843, '5L': 798, '6R': 656, '6L': 608},
        282: {'1L': 652, '2R': 544, '2L': 607, '3R': 430, '3L': 521, '4L': 171},
    },
    1211803794: {
        214: {'4L': 1107, '4R': 925, '5L': 697, '5R': 654, '6R': 295, '6L': 148},
        175: {'5R': 957, '5L': 1039, '6R': 607, '6L': 544},
        256: {'5R': 340, '5L': 405, '4L': 703, '4R': 616, '3R': 734, '3L': 812, '2R': 790, '2L': 862},
        282: {'4L': 538, '4R': 434, '3L': 635, '3R': 570, '2L': 688, '2R': 627},
    },
}


# Further June 2026 horizon reads supplied after the initial table. The
# second pass at pan 256 supersedes the first; it is not an extra ray.
EXTRA = {
    1211803841: {236: {'1R': 635, '1L': 728}, 222: {'1R': 724, '1L': 829}},
    1211803845: {244: {'1R': 523, '1L': 588}, 233: {'1R': 598, '1L': 656}},
    1211803794: {256: {'4L': 704, '4R': 616, '5L': 403, '5R': 341}},
}
for pid, updates in EXTRA.items():
    for bearing, readings in updates.items():
        PIXELS.setdefault(pid, {}).setdefault(bearing, {}).update(readings)


def load(name):
    return json.loads((ROOT / name).read_text(encoding='utf-8'))


def sha(name):
    return hashlib.sha256((ROOT / name).read_bytes()).hexdigest()


def check(ok, message):
    if not ok:
        raise ValueError(message)


def rounded(p):
    return np.round(p, 4).tolist()


def val(x):
    return round(float(x), 5)


def unit(v):
    return v / np.linalg.norm(v)


def wrap(degrees):
    return (degrees + 180) % 360 - 180


def heading(xy):
    return math.degrees(math.atan2(*xy)) % 360


def median(values):
    a = np.asarray(values)
    return float((a[0] + np.median(wrap(a - a[0]))) % 360)


def triangulate(positions, angles):
    """One unit line normal per camera, minimizing perpendicular error in metres."""
    rad = np.radians(angles)
    n = np.column_stack((np.cos(rad), -np.sin(rad)))
    p, _, rank, singular = np.linalg.lstsq(n, np.sum((positions - ORIGIN) * n, axis=1), rcond=None)
    check(rank == 2, 'No triangulation from parallel viewing rays')
    return ORIGIN + p, float(singular[0] / singular[-1])


def residual(p, positions, angles):
    d = p - positions
    return wrap(np.degrees(np.arctan2(d[:, 0], d[:, 1])) - angles)


def sensitivity(positions, angles, point):
    """Stress one input at a time. These are not probability bounds."""

    def change(camera, headings):
        return val(np.linalg.norm(triangulate(camera, headings)[0] - point))

    output = []
    for i in range(len(angles)):
        turn = np.zeros_like(angles)
        turn[i] = 1
        shift = np.zeros_like(positions)
        movements = []
        for step in ((0.4, 0), (-0.4, 0), (0, 0.4), (0, -0.4)):
            shift[i] = step
            movements.append(change(positions + shift, angles))
        d = {
            'turnOneDegMaxM': max(change(positions, angles + turn), change(positions, angles - turn)),
            'shiftCameraBy40cmMaxM': max(movements),
        }
        if len(angles) >= 3:
            d['leaveOneOutM'] = change(np.delete(positions, i, axis=0), np.delete(angles, i))
        output.append(d)
    return output


def fit_column(label, observations, cameras, fixed=None):
    # Repeated pans are alternative reads from ONE projection centre.
    # First reject a panned read only relative to its camera's median.
    selected = {}
    dropped = []
    for key, items in observations.items():
        mid = median([item[2] for item in items])
        good = []
        for pan, pixel, az in items:
            err = wrap(az - mid)
            if abs(err) > LIMIT:
                dropped.append(
                    {
                        'panoId': str(key),
                        'pan': pan,
                        'x': pixel,
                        'observedAzimuth': val(az),
                        'differenceDeg': val(err),
                        'reason': '동일 카메라 회전 판독의 중앙값과 3도 초과',
                    }
                )
            else:
                good.append(az)
        if good:
            selected[key] = median(good)
    ids = list(selected)
    check(len(ids) >= 2, label + ': a separate second viewpoint is required')
    positions = np.asarray([cameras[k] for k in ids])
    angles = np.asarray(list(selected.values()))
    point, condition = triangulate(positions, angles)
    if fixed is None:
        dif = residual(point, positions, angles)
        # A mismatch alone cannot show which of two cameras is wrong.
        # Only discard a camera when three other independent views agree.
        if max(abs(dif)) > LIMIT:
            candidates = []
            for i in range(len(ids)):
                mask = np.arange(len(ids)) != i
                if mask.sum() < 3:
                    continue
                proposed, _ = triangulate(positions[mask], angles[mask])
                trial = residual(proposed, positions, angles)
                if max(abs(trial[mask])) <= LIMIT and abs(trial[i]) > LIMIT:
                    candidates.append((i, trial[i]))
            check(len(candidates) == 1, label + ': ambiguous camera disagreement')
            i, diff = candidates[0]
            dropped.append(
                {
                    'panoId': str(ids.pop(i)),
                    'differenceDeg': val(diff),
                    'reason': '독립 3개 시선의 해와 유일하게 3도를 넘는 카메라',
                }
            )
            positions = np.delete(positions, i, axis=0)
            angles = np.delete(angles, i)
            point, condition = triangulate(positions, angles)
    shift = sensitivity(positions, angles, point)
    actual = point if fixed is None else np.asarray(fixed)
    err = residual(actual, positions, angles)
    check(max(abs(err)) <= LIMIT, label + ': inconsistent retained camera bearings')
    miss = np.linalg.norm(actual - positions, axis=1) * np.sin(np.radians(err))
    angles_between = [min(abs(wrap(a - b)), 180 - abs(wrap(a - b))) for a, b in combinations(angles, 2)]
    results = []
    for i, key in enumerate(ids):
        observed = observations[key]
        results.append(
            {
                'panoId': str(key),
                'bearingDeg': val(angles[i]),
                'distanceM': val(np.linalg.norm(actual - positions[i])),
                'errorDeg': val(err[i]),
                'crossTrackErrorM': val(miss[i]),
                'sensitivity': shift[i],
                'readings': [
                    {
                        'pan': pan,
                        'x': px,
                        'azimuthDeg': val(az),
                        'errorDeg': val(wrap(heading(actual - positions[i]) - az)),
                    }
                    for pan, px, az in observed
                ],
            }
        )
    return actual, {
        'label': label,
        'camerasUsed': len(ids),
        'independentCheckPossible': len(ids) > 2 or fixed is not None,
        'status': 'fixed_r2_comparison'
        if fixed is not None
        else 'pair_only'
        if len(ids) == 2
        else 'candidate',
        'raySolutionXY': rounded(point),
        'adoptedXY': rounded(actual),
        'deltaToRaySolutionM': val(np.linalg.norm(point - actual)),
        'conditionNumber': val(condition),
        'largestAcuteCrossingDeg': val(max(angles_between)),
        'rmsDeg': val(np.sqrt(np.mean(err**2))),
        'maxAbsDeg': val(max(abs(err))),
        'oneDegreeSensitivityM': max(row['turnOneDegMaxM'] for row in shift),
        'cameras': results,
        'rejected': dropped,
    }


def observation_table(viewpoints, focal):
    public = {int(p['panoId']): (j['id'], p) for j in viewpoints['junctions'] for p in j['kakao']}
    ground = {int(p['panoId']): p for p in viewpoints['observedKakao'] if p['useForLowerLevel']}
    adjacent = load('galhyeon-baselines.json')
    extra = next(c for c in adjacent['candidates'] if c['panoId'] == '1211803841')
    check(extra['samePanoAndRawXY'] and extra['queryRoadId'] == 361, 'Additional camera location')
    public[1211803841] = ('J101', extra)
    # Only this follow-up read establishes its month. The baseline file
    # records a redirect, with an unknown image date at the time of lookup.
    ground[1211803841] = {'date': '2026-06', 'junction': 'J101'}
    cameras = {}
    table = defaultdict(lambda: defaultdict(list))
    notes = []
    for pid, views in PIXELS.items():
        junction, entry = public[pid]
        pos = np.array(entry['redirectXY'])
        check(
            np.allclose(pos, np.asarray(entry['rawXY']) * 0.4 + [0, 100000], rtol=0, atol=0.0001),
            'Camera transform',
        )
        check(
            ground[pid]['date'] == '2026-06' and ground[pid]['junction'] == junction, 'Camera reference'
        )
        cameras[pid] = pos
        notes.append(
            {
                'panoId': str(pid),
                'junction': junction,
                'date': ground[pid]['date'],
                'xy': rounded(pos),
                'queryURL': entry['queryURL'],
                'redirectURL': entry['locationURL'],
                'views': [
                    {
                        'pan': p,
                        'url': f'https://map.kakao.com/?panoid={pid}&pan={p}&tilt=0&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW',
                    }
                    for p in views
                ],
            }
        )
        for pan, shafts in views.items():
            for label, x in shafts.items():
                check(0 <= x < 1280 and 0 <= pan < 360, 'Invalid image coordinate')
                az = (pan + math.degrees(math.atan2(x - 640, focal))) % 360
                table[label][pid].append((pan, x, az))
    return cameras, table, notes


def ground_context():
    tr = load('generated/terrain.json')
    grid = np.asarray(tr['grid'])
    check(
        tr['meta']['datumM'] == 55 and tr['origin'] == [-870, -820] and tr['step'] == 10,
        'Unexpected terrain grid',
    )
    surfaces = {}
    for name in ('Roads', 'RoadWidths', 'Road_Paving', 'Width_Paving', 'Garden_Walk', 'Water'):
        points, faces = tr['layers'].get(name, ([], []))
        if not faces:
            continue
        t = np.asarray(points)[faces, :2]
        surfaces[name] = sh.union_all(sh.polygons(t))

    def test(p):
        xy = p - ORIGIN
        shift = sh.Point(xy)
        return {
            'gridZ': val(sample(grid, *xy)),
            'centreDistanceToMappedSurfacesM': {
                name: val(shift.distance(geom)) for name, geom in surfaces.items()
            },
        }

    return test


def solve():
    cameras_doc = load('galhyeon-viewpoints.json')
    fit = load('galhyeon-span-fit.json')
    reg = load('galhyeon-viaduct-sources.json')['bridgeRegister']['commonRecord']
    check(reg['facilityNo'] == '715366' and reg['widthM'] == fit['widthM'], 'Bridge identity')
    check(
        fit['origin'] == cameras_doc['origin'] == ORIGIN.tolist() and fit['crs'] == 'EPSG:5186', 'Origin'
    )
    check(fit['sample']['columns'] == ['P6-R', 'P6-L', 'P7-R', 'P7-L'], 'R2 shaft order')
    check(
        fit['inputs']['galhyeon-viewpoints.json'] == sha('galhyeon-viewpoints.json'),
        'Check source revision',
    )
    # P6 and P7 are immutable connection points. The more closely aligned
    # western cameras are diagnostic there, not alternate placement candidates.
    focal = fit['sample']['fittedFocalPx']
    snapshot = (
        ROOT.parents[1] / 'apps/blender/review-queue/infrastructure/galhyeon-crossing/r2/metadata.json'
    )
    if snapshot.exists():
        check(load(snapshot)['fit'] == fit, 'Archived r2 fit changed')
    cams, table, views = observation_table(cameras_doc, focal)
    coords = {}
    stats = {}
    for num in range(1, 7):
        for side in ('L', 'R'):
            label = f'{num}{side}'
            fixed = fit['estimatedPierXY'][int(side == 'L')] if num == 6 else None
            coords[label], stats[label] = fit_column(label, table[label], cams, fixed)
    nodes = np.stack([0.5 * (coords[f'{i}L'] + coords[f'{i}R']) for i in range(1, 7)])
    existing = np.asarray(fit['estimatedPierXY'])
    p7 = existing[2:].mean(axis=0)
    centres = np.vstack([nodes, p7])
    lengths = np.linalg.norm(np.diff(centres, axis=0), axis=1)
    check(
        np.all(lengths[:5] > 0.0) and np.max(lengths[:5]) < reg['maxSpanM'],
        'Span outside register envelope',
    )
    check(abs(lengths[5] - fit['spanM']) < 0.001, 'R2 connection')
    to_seongnam = np.asarray(fit['axisY'])
    check((np.diff(centres, axis=0) @ to_seongnam > 0).all(), 'Pier order')
    hold_first = stats['1R']['camerasUsed'] == 2 and stats['1R']['largestAcuteCrossingDeg'] < 10
    ground = ground_context()
    piers = []
    for i, c in enumerate(nodes):
        number = i + 1
        vector = unit(centres[i + 1] - c)
        if i and i < 5 and not (i == 1 and hold_first):
            vector = unit(vector + unit(c - centres[i - 1]))
        if i == 5:
            vector = unit(to_seongnam)
        right = np.array([vector[1], -vector[0]])
        l, r = coords[f'{number}L'], coords[f'{number}R']
        transverse = (r - l) @ right
        check(transverse > 0, 'Left/right orientation')
        pier = {
            'label': 'P' + str(number),
            'centreXY': rounded(c),
            'leftXY': rounded(l),
            'rightXY': rounded(r),
            'centreLocal': rounded(c - ORIGIN),
            'leftLocal': rounded(l - ORIGIN),
            'rightLocal': rounded(r - ORIGIN),
            'axisY': rounded(vector),
            'axisX': rounded(right),
            'headingDeg': val(heading(vector)),
            'signedPathFromP6m': val(-sum(lengths[i:5])),
            'toNextCentreM': val(lengths[i]),
            'shaftSeparationM': val(np.linalg.norm(r - l)),
            'normalSeparationM': val(transverse),
            'rightMinusLeftAlongM': val((r - l) @ vector),
            'skew': val(((r - l) @ vector) / transverse),
            'fixedFromR2': (number == 6),
            'left': stats[f'{number}L'],
            'right': stats[f'{number}R'],
            'terrain': {'left': ground(l), 'right': ground(r)},
        }
        if i == 0 and hold_first:
            held = {
                field: pier[field]
                for field in (
                    'centreXY',
                    'rightXY',
                    'centreLocal',
                    'rightLocal',
                    'axisX',
                    'axisY',
                    'headingDeg',
                    'signedPathFromP6m',
                    'toNextCentreM',
                    'shaftSeparationM',
                    'normalSeparationM',
                    'rightMinusLeftAlongM',
                    'skew',
                )
            }
            for field in held:
                pier[field] = None
            pier['heldPairTrial'] = held
            pier['right']['status'] = 'held_near_parallel'
            pier['right']['adoptedXY'] = None
            pier['right']['deltaToRaySolutionM'] = None
            pier['terrain']['right'] = None
            pier['reason'] = (
                '우측은 독립점 2곳, 교차각 10도 미만이다. 카메라 하나를 1도 회전하면 교차점이 6m 넘게 움직인다. 두 기둥 사이와 다음 경간의 비교값만 기록하고 우측과 중앙 위치는 보류했다.'
            )
        piers.append(pier)
    checks = [
        {
            'junction': j['id'],
            'xy': j['xy'],
            'otherRoad': j['otherRoad'],
            'distanceToFittedAxisM': val(
                sh.LineString(centres[int(hold_first) :]).distance(sh.Point(j['xy']))
            ),
        }
        for j in cameras_doc['junctions']
        if j['id'] in ('J101', 'J102', 'J103', 'J104')
    ]
    ambiguous = [
        ('1211803979', '2026-06', 278, 625, 'P1 우측과 P2 좌측이 겹쳐 구분하기 어렵다.'),
        ('1211803810', '2026-06', 284, None, 'P2와 겹쳐 기둥을 구분하기 어렵다.'),
        ('1208328184', '2026-04', 22, 628, '한 기둥과 다른 기둥이 거의 일직선으로 보인다.'),
    ]
    return {
        'applied': False,
        'approved': False,
        'crs': 'EPSG:5186',
        'origin': ORIGIN.tolist(),
        'datumM': 55,
        'scope': '갈현고가교 북서쪽 여섯 교각쌍의 평면 추정이다. P1~P5는 신규 검토 후보이며 P6는 독립 J104 사본의 기존 추정위치를 고정했다.',
        'piers': piers,
        'fromP1ToP6M': None if hold_first else val(sum(lengths[:5])),
        'fromP2ToP6M': val(sum(lengths[1:5])),
        'continuousCandidateStartsAt': 'P2' if hold_first else 'P1',
        'connection': {
            'label': 'P7',
            'centreXY': rounded(p7),
            'leftXY': rounded(existing[3]),
            'rightXY': rounded(existing[2]),
            'P6P7SpanM': fit['spanM'],
            'source': 'galhyeon-span-fit.json',
            'revision': 'r2',
        },
        'orientation': '성남 쪽을 바라보며 왼쪽 L, 오른쪽 R이다. 좌표는 동·북 순서이며 Local은 원점 상대 m다. P6까지의 꺾은선 거리는 음수로 표시한다. 설계 측점이 아니다.',
        'method': {
            'provider': '카카오 로드뷰',
            'date': '2026-06',
            'viewport': [1280, 720],
            'tilt': 0,
            'zoom': 0,
            'focalPx': focal,
            'rejectionThresholdDeg': LIMIT,
            'numberOfCameras': len(cams),
            'frameReadCount': sum(len(v) for data in table.values() for v in data.values()),
            'excludedCount': sum(len(col['rejected']) for col in stats.values()),
            'procedure': '화면 x에서 640을 빼고 보정 초점거리와의 역탄젠트를 구해 카메라 방위각에 더했다. 같은 지점의 여러 회전은 원형 중앙값 하나로 합쳤다. 카메라마다 단위 법선 한 개를 쓰고 시선에 수직인 거리의 제곱합을 최소화했다.',
            'rule': '회전별 중앙값에서 3도를 넘는 판독을 먼저 보류한다. 서로 다른 세 점 이상이 모두 3도 이내로 일치하고 한 지점만 3도를 넘을 때에만 그 카메라를 추가 제외한다. 적용 내역은 기둥별 rejected에 남긴다.',
            'residual': 'errorDeg는 후보점 방향에서 관찰 방향을 뺀 값이다. crossTrackErrorM은 부호 있는 시선 수직 거리다. P6는 고정한 기존 좌표와 비교하며 raySolutionXY는 대조에만 사용했다.',
            'sensitivity': '한 카메라의 방위각을 ±1도 또는 위치를 동서남북 40cm 이동한 경우의 최대 교차점 변위다. leaveOneOutM은 해당 카메라를 뺐을 때의 변화다. P6는 고정 이전의 불안정한 두 시선 해에 대한 민감도다. 신뢰구간이나 측량 정확도가 아니다.',
        },
        'cameras': views,
        'checks': checks,
        'sourceSha256': {
            name: sha(name)
            for name in (
                'galhyeon-span-fit.json',
                'galhyeon-viewpoints.json',
                'galhyeon-viaduct-sources.json',
                'generated/terrain.json',
            )
        },
        'observationsSourceSha256': PIXEL_SOURCE_SHA256,
        'unresolvedReadCount': len(ambiguous),
        'maximumObservedResidualDeg': max(
            abs(v['errorDeg'])
            for shaft in stats.values()
            for cam in shaft['cameras']
            for v in cam['readings']
        ),
        'baselineInputSHA256': sha('galhyeon-baselines.json'),
        'additionalReadings': {
            'date': '2026-06',
            'pixels': EXTRA,
            'notes': [
                '초기 표의 3794 방위각 256도는 재판독값으로 대체했다. 최초 좌표는 4L 703, 4R 616, 5L 405, 5R 340이었다.',
                '3845 방위각 233도는 자른 영상의 x 238 및 296에 시작점 360을 더한 값이다.',
                '3841의 위치는 추가 촬영 후보 자료의 두 번 일치한 좌표를, 월과 판독값은 추가 현장 영상 대조 기록을 사용한다. 후보 자료의 원래 날짜는 비어 있다.',
            ],
        },
        'ambiguousViews': [
            {
                'panoId': pid,
                'date': date,
                'pan': pan,
                'approxX': px,
                'reason': reason,
                'url': f'https://map.kakao.com/?panoid={pid}&pan={pan}&tilt=0&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW',
            }
            for pid, date, pan, px, reason in ambiguous
        ],
        'widthReference': {
            'portal': load('galhyeon-viaduct-sources.json')['bridgeRegister']['portal'],
            'facility': reg['facilityNo'],
            'registeredBridgeWidthM': reg['widthM'],
            'recordedBridgeLengthM': reg['lengthM'],
            'maxSpanM': reg['maxSpanM'],
            'source': 'galhyeon-viaduct-sources.json',
            'explanation': 'shaftSeparationM은 두 원형 기둥의 중심 간 거리다. normalSeparationM은 국소 진행축에 직각인 성분이다. 상판 폭·교대 위치를 계산하는 자료로 삼지 않았다.',
        },
        'limitations': [
            '교각 번호는 영상 판독과 인접 순서에 따른 후보이며 모든 표찰이 독립 판독된 것은 아니다.',
            '카메라 위치 정밀도, 가림, 렌즈 보정, 화면 중심과 기둥 중심의 판독 오차가 있다. 같은 카메라의 여러 방위각으로 깊이를 정하지 않는다.',
            '두 지점만 사용하면 수직 오차가 0에 가까워도 독립 대조가 없다. P6-L과 P6-R은 두 시선의 교차각이 작아 기존 r2 좌표를 이동하지 않았다.',
            '50m 도로 면과 등록 폭은 교각 배치에 사용하지 않았다. 지형 gridZ는 표시 기준에서 55m를 뺀 보간값이며 상판고나 기초 깊이를 뜻하지 않는다.',
            '표면 거리는 기둥 중심에서 현행 지도 면까지의 평면 최소 거리다. 기둥 반경과 높이, 공사 중 변화, 보행 및 충돌 검증은 별도다.',
        ],
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, default=ROOT / 'galhyeon-west.json')
    args = p.parse_args()
    result = solve()
    args.output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8'
    )
    print([(x['label'], x['centreXY'], x['toNextCentreM']) for x in result['piers']])


if __name__ == '__main__':
    main()
