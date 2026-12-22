"""Reproduce the south-east Galhyeon P8–P12 image-bearing estimates.

Run in packages/gis with python galhyeon_east.py --output /tmp/east.json.
The P7 shaft positions remain fixed at the archived J104 r2 fit. This report
does not modify a city asset or establish a surveyed bridge alignment.
"""

import argparse
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import numpy as np
from galhyeon_west import (
    LIMIT,
    ORIGIN,
    ROOT,
    check,
    fit_column,
    ground_context,
    heading,
    load,
    rounded,
    sha,
    unit,
    val,
    wrap,
)

PIXEL_SOURCE_SHA256 = 'df30096eb42ded43212d245e3dd31c9df465f7f6dee64381bb79c19f4d213a96'
REPEAT_SOURCE_SHA256 = '63adc9663d77bf59ba39cd34010e823c023d5b16b165d59a9a0ae20157c7d229'
# Each key is a panorama and each inner key a horizontal pan. The occluded
# P7-R mark from 8442 at pan 213 is intentionally absent from the data.
PIXELS = {
    1211808442: {
        213: {'7L': 611, '8L': 95, '8R': 250},
        169: {'7L': 935, '8L': 550, '8R': 620, '9L': 460, '9R': 517},
    },
    1211808434: {
        213: {'7L': 1080, '7R': 914, '8L': 538, '9L': 60, '9R': 234},
        169: {'8L': 835, '9L': 549, '9R': 615},
    },
    1211808427: {
        213: {'8L': 1050, '8R': 872, '9L': 530, '10R': 223},
        169: {'9L': 825, '10L': 539, '10R': 606, '11L': 393, '11R': 444},
    },
    1211808411: {
        213: {'10L': 1071, '10R': 888, '11L': 448, '11R': 498, '12R': 114},
        248: {'10L': 740, '10R': 633, '9L': 886, '9R': 797},
    },
    1211808407: {213: {'12L': 113, '12R': 293, '11L': 722, '11R': 671, '10R': 1062}},
    1211808401: {213: {'12L': 472, '12R': 503, '11L': 877, '11R': 792, '10R': 1080}},
    1211808188: {213: {'9R': 862, '9L': 970, '10L': 636, '10R': 619, '11L': 255, '11R': 341}},
    1211808415: {169: {'11L': 587, '11R': 659, '12L': 449, '12R': 520, '10L': 1160}},
    1211808405: {247: {'11L': 619, '11R': 532, '10R': 770, '10L': 871}},
    1211808423: {247: {'9L': 566, '8R': 738, '8L': 836}},
    1211808430: {246: {'8L': 572, '8R': 500, '7R': 758, '7L': 855}},
}
# Additional reads from the same June 2026 campaign, supplied after the
# first fit. Endpoint labels are geometric candidates; no sign was readable.
ADDITIONAL = {
    1211808403: {184: {'12L': 610, '12R': 651}},
    1211808405: {171: {'12L': 608, '12R': 676}},
    1211808413: {149: {'12L': 610, '12R': 671, '11L': 784, '11R': 866}},
    1211808401: {180: {'12L': 691, '12R': 716, '11L': 1170}},
}


def _bearing(pan, x, focal):
    return (pan + math.degrees(math.atan2(x - 640.0, focal))) % 360


def _position(rec):
    """Check both recorded public redirects against the same KGD2002 point."""
    check(rec['side'] == 'SE' and rec['samePanoAndRawXY'], 'Unconfirmed east camera')
    key = rec['panoId']
    for url, hashkey in [('locationURL', 'locationSHA256'), ('repeatLocationURL', 'repeatLocationSHA256')]:
        original = rec[url]
        check(hashlib.sha256(original.encode()).hexdigest() == rec[hashkey], key + ' redirect checksum')
        q = parse_qs(urlsplit(original).query)
        check(q['panoid'] == [key], key + ' ID')
        x, y = [float(q[k][0]) for k in ('urlX', 'urlY')]
        check([x, y] == rec['rawXY'], key + ' coordinates')
        check(math.dist((x / 2.5, y / 2.5 + 100000), rec['redirectXY']) < 0.001, key + ' CRS')
    return np.asarray(rec['redirectXY'], dtype=float)


def _inputs(focal):
    catalogue = load('galhyeon-baselines.json')
    check(
        catalogue['sources']['galhyeon-viewpoints.json']['sha256'] == sha('galhyeon-viewpoints.json'),
        'Viewpoint inputs changed',
    )
    baseline = {int(r['panoId']): r for r in catalogue['candidates']}
    views = {k: dict(v) for k, v in PIXELS.items()}
    for key, extra in ADDITIONAL.items():
        check(not views.get(key, {}).keys() & extra.keys(), 'Repeated camera and orientation')
        views.setdefault(key, {}).update(extra)
    check('7R' not in views[1211808442][213], 'Occluded P7-R reading')
    table = defaultdict(lambda: defaultdict(list))
    cams = {}
    links = []
    for key, panos in views.items():
        rec = baseline[key]
        cams[key] = _position(rec)
        rows = []
        for pan, marks in panos.items():
            for label, x in marks.items():
                check(0 <= x < 1280 and 0 <= pan < 360, 'Invalid viewport')
                if (key, pan, label) == (1211808403, 184, '12R'):
                    # A car covers the base. Even a small reprojection error
                    # cannot establish that this mark is the shaft centre.
                    continue
                table[label][key].append((pan, x, _bearing(pan, x, focal)))
            rows.append(
                {
                    'pan': pan,
                    'pixelX': marks,
                    'additional': pan in ADDITIONAL.get(key, {}),
                    'url': f'https://map.kakao.com/?panoid={key}&pan={pan}&tilt=0&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW',
                }
            )
        links.append(
            {
                'panoId': str(key),
                'date': '2026-06',
                'xy': rounded(cams[key]),
                'road': rec['queryRoad'],
                'rawXY': rec['rawXY'],
                'queryURL': rec['queryURL'],
                'redirectURL': rec['locationURL'],
                'repeatURL': rec['repeatURL'],
                'repeatLocationSHA256': rec['repeatLocationSHA256'],
                'views': rows,
            }
        )
    check(len({tuple(x) for x in cams.values()}) == len(cams), 'Duplicate camera coordinates')
    return table, cams, links


def _record_rejections(stats, point, obs, cams, focal):
    """Keep rejected readings auditable even if both repeated pans disagree."""
    label = stats['label']
    if label == '12R':
        stats['rejected'].append(
            {
                'panoId': '1211808403',
                'pan': 184,
                'x': 651,
                'reason': '차량이 기둥 하단을 가려 위치 산정에서 제외했다.',
            }
        )
    for row in stats['rejected']:
        key = int(row['panoId'])
        if 'pan' not in row:
            ((pan, x, _),) = obs[key]
            row.update(pan=pan, x=x)
        pan, x = row['pan'], row['x']
        az = _bearing(pan, x, focal)
        angle = heading(point - cams[key])
        delta = wrap(angle - pan)
        predicted = 640 + focal * math.tan(math.radians(delta)) if abs(delta) < 90 else None
        row.update(
            observedAzimuth=val(az),
            reprojectionErrorDeg=val(wrap(angle - az)),
            projectedX=val(predicted) if predicted is not None else None,
            withinView=predicted is not None and 0 <= predicted < 1280,
        )
    retained = stats['cameras']
    if label.startswith('7'):
        return
    check(
        len(retained) >= 3 and stats['largestAcuteCrossingDeg'] > 20,
        label + ' lacks a strong independent third view',
    )
    stats['maxLeaveOneOutM'] = max(c['sensitivity']['leaveOneOutM'] for c in retained)
    check(stats['maxLeaveOneOutM'] < 1.0, label + ' requires a wider baseline')


def solve():
    fit = load('galhyeon-span-fit.json')
    ref = load('galhyeon-viewpoints.json')
    reg = load('galhyeon-viaduct-sources.json')['bridgeRegister']['commonRecord']
    check(reg['facilityNo'] == '715366' and fit['widthM'] == reg['widthM'], 'Bridge identity')
    check(
        fit['origin'] == ref['origin'] == ORIGIN.tolist() and fit['crs'] == ref['crs'] == 'EPSG:5186',
        'CRS and origin',
    )
    check(
        fit['inputs']['galhyeon-viewpoints.json'] == sha('galhyeon-viewpoints.json'), 'R2 reference changed'
    )
    check(fit['sample']['columns'] == ['P6-R', 'P6-L', 'P7-R', 'P7-L'], 'Shaft order')
    archived = ROOT.parents[1] / 'apps/blender/review-queue/infrastructure/galhyeon-crossing/r2/metadata.json'
    if archived.exists():
        check(load(archived)['fit'] == fit, 'Archived r2 fit differs')
    focal = fit['sample']['fittedFocalPx']
    table, cameras, links = _inputs(focal)
    points = {}
    stats = {}
    old = np.asarray(fit['estimatedPierXY'])
    for i in range(7, 13):
        for side in 'LR':
            label = f'{i}{side}'
            fixed = old[3 if side == 'L' else 2] if i == 7 else None
            point, info = fit_column(label, table[label], cameras, fixed)
            _record_rejections(info, point, table[label], cameras, focal)
            points[label] = point
            stats[label] = info
    rejected = {(lab, int(r['panoId']), r['pan']) for lab, data in stats.items() for r in data['rejected']}
    check(
        rejected
        == {
            ('11L', 1211808427, 169),
            ('11R', 1211808427, 169),
            ('10L', 1211808415, 169),
            ('11L', 1211808401, 180),
            ('11L', 1211808401, 213),
            ('12R', 1211808403, 184),
        },
        'Changed angular exclusions require a new review',
    )
    centre = np.array([(points[f'{i}L'] + points[f'{i}R']) / 2 for i in range(7, 13)])
    p6 = old[:2].mean(axis=0)
    check(np.array_equal(centre[0], old[2:].mean(axis=0)), 'P7 changed')
    check(abs(np.linalg.norm(centre[0] - p6) - fit['spanM']) < 0.001, 'J104 span')
    diff = np.diff(centre, axis=0)
    lengths = np.linalg.norm(diff, axis=1)
    check(np.all(diff @ fit['axisY'] > 0) and max(lengths) < reg['maxSpanM'], 'Order or span')
    ground = ground_context()
    piers = []
    for i, c in enumerate(centre):
        n = i + 7
        if n == 7:
            forward = unit(np.asarray(fit['axisY']))
        elif n == 12:
            forward = unit(diff[-1])
        else:
            forward = unit(unit(diff[i - 1]) + unit(diff[i]))
        right = np.asarray([forward[1], -forward[0]])
        l, r = points[f'{n}L'], points[f'{n}R']
        gap = (r - l) @ right
        check(0 < gap < reg['widthM'], 'Transverse order')
        piers.append(
            {
                'label': f'P{n}',
                'centreXY': rounded(c),
                'leftXY': rounded(l),
                'rightXY': rounded(r),
                'centreLocal': rounded(c - ORIGIN),
                'leftLocal': rounded(l - ORIGIN),
                'rightLocal': rounded(r - ORIGIN),
                'axisY': rounded(forward),
                'axisX': rounded(right),
                'headingDeg': val(heading(forward)),
                'signedPathFromP6m': val(fit['spanM'] + sum(lengths[:i])),
                'fromP7m': val(sum(lengths[:i])),
                'toNextCentreM': val(lengths[i]) if n < 12 else None,
                'shaftSeparationM': val(np.linalg.norm(r - l)),
                'normalSeparationM': val(gap),
                'rightMinusLeftAlongM': val((r - l) @ forward),
                'skew': val(((r - l) @ forward) / gap),
                'fixedFromR2': n == 7,
                'left': stats[f'{n}L'],
                'right': stats[f'{n}R'],
                'terrain': {'left': ground(l), 'right': ground(r)},
            }
        )
    raw_count = sum(len(v['pixelX']) for c in links for v in c['views'])
    used = sum(len(c['readings']) for col in stats.values() for c in col['cameras'])
    check(raw_count == used + len(rejected), 'Unaccounted image columns')
    return {
        'applied': False,
        'approved': False,
        'crs': fit['crs'],
        'origin': ORIGIN.tolist(),
        'datumM': 55,
        'scope': '갈현고가교 남동측 각 교각의 좌우 기둥 중심을 영상 방위선 교차로 추정했다. P8~P12는 검토 후보이고 P7은 J104 r2 위치로 고정했다. 설계 좌표 또는 현장 실측값이 아니다.',
        'piers': piers,
        'fromP7ToP12M': val(sum(lengths)),
        'continuousCandidateStartsAt': 'P7',
        'connection': {
            'label': 'P6',
            'centreXY': rounded(p6),
            'leftXY': rounded(old[1]),
            'rightXY': rounded(old[0]),
            'P6P7SpanM': fit['spanM'],
            'source': 'galhyeon-span-fit.json',
            'revision': 'r2',
        },
        'orientation': '성남 방향을 기준으로 좌측 L과 우측 R이다. 좌표는 동·북 순서이며 Local은 원점 상대 m다. 구간 길이는 인접 중점 간 직선 거리이며 설계 측점이 아니다.',
        'method': {
            'provider': '카카오 로드뷰',
            'date': '2026-06',
            'viewport': [1280, 720],
            'tilt': 0,
            'zoom': 0,
            'focalPx': focal,
            'rejectionThresholdDeg': LIMIT,
            'numberOfCameras': len(cameras),
            'frameReadCount': raw_count,
            'excludedCount': len(rejected),
            'retainedReadCount': used,
            'procedure': '수동 판독 x에서 640을 뺀 값과 초점거리로 역탄젠트를 계산해 수평 방위각에 더한다. 같은 파노라마의 여러 각도는 원형 중앙값 하나로 합치고, 촬영점별 단위 법선으로 수직 거리 제곱합을 최소화한다.',
            'rule': '가림이 확실하거나 의심되는 판독은 먼저 제외한다. 같은 지점의 회전 판독이 중앙값과 3도를 넘게 다르면 보류한다. 다른 촬영점 셋 이상이 동의하고 유일하게 3도를 넘는 시선은 다시 제외한다.',
            'residual': 'errorDeg는 후보점 방위에서 판독 방위를 뺀 값이다. crossTrackErrorM은 평면에서 시선에 직각인 거리다. P7의 raySolutionXY는 비교용이며 adoptedXY는 r2 기준이다.',
            'sensitivity': '한 번에 한 시점의 방향을 ±1도 바꾸거나 위치를 동서남북으로 40cm 이동하고 한 지점을 빼는 시험이다. P8 이후는 세 지점 이상과 20도 초과의 교차각, 지점 하나를 제외할 때 최대 1m 미만 변화를 확인한다. 신뢰구간이 아니다.',
        },
        'cameras': links,
        'checks': {
            'p7MovedM': val(np.linalg.norm(centre[0] - old[2:].mean(axis=0))),
            'minIndependentCamerasP8ToP12': min(
                data['camerasUsed'] for name, data in stats.items() if not name.startswith('7')
            ),
            'maxLeaveOneOutP8ToP12M': max(data.get('maxLeaveOneOutM', 0) for data in stats.values()),
            'maxRetainedCameraErrorP8ToP12Deg': max(
                data['maxAbsDeg'] for name, data in stats.items() if not name.startswith('7')
            ),
        },
        'sourceSha256': {
            name: sha(name)
            for name in (
                'galhyeon-span-fit.json',
                'galhyeon-viewpoints.json',
                'galhyeon-baselines.json',
                'galhyeon-viaduct-sources.json',
                'generated/terrain.json',
            )
        },
        'observationsSourceSha256': PIXEL_SOURCE_SHA256,
        'baselineInputSHA256': sha('galhyeon-baselines.json'),
        'repeatedRedirectsSHA256': REPEAT_SOURCE_SHA256,
        'additionalReadings': {
            'date': '2026-06',
            'pixelX': ADDITIONAL,
            'note': '추가 판독의 번호 표찰은 읽히지 않았다. 차량이 가리는 8403의 P12-R과 회전 각도별 차이가 큰 8401의 P11-L 두 판독은 해에서 뺐다.',
        },
        'ambiguousViews': [
            {
                'panoId': '1211808442',
                'date': '2026-06',
                'pan': 213,
                'label': '7R',
                'reason': '기둥 가림 의심. 입력 단계부터 제외해 방위 계산과 영상 열 수 집계에 사용하지 않았다.',
            }
        ],
        'unresolvedReadCount': 1,
        'maximumObservedResidualDeg': max(
            abs(v['errorDeg']) for col in stats.values() for cam in col['cameras'] for v in cam['readings']
        ),
        'widthReference': {
            'facility': reg['facilityNo'],
            'registeredBridgeWidthM': reg['widthM'],
            'recordedBridgeLengthM': reg['lengthM'],
            'maxSpanM': reg['maxSpanM'],
            'source': 'galhyeon-viaduct-sources.json',
            'explanation': '두 기둥 중심 간 거리는 상판 폭과 다르다. 등간격·등록 폭·도로 경계로 해를 보정하지 않았다.',
        },
        'limitations': [
            'P7은 새로운 위치로 옮기지 않았다. P8~P12의 번호는 인접 순서에 맞춘 후보이며 표찰을 모두 식별하지 못했다.',
            '좌표 표시는 축별 0.4m 간격이며 실제 측위 오차는 미상이다. 화각과 가림, 표면 반사 및 기둥 중심 판독에 따른 불확실성이 있다.',
            'P12는 관측 지점이 한쪽에 치우친 끝단으로, 방향과 끝 경간 추정에 유의한다. 동쪽 교대 위치와 그 사이의 실제 길이는 미확인이다.',
            '지형 gridZ는 기준 표고 55m를 뺀 지면 보간값이다. 상판고·기초 깊이·통행 높이는 산출하지 않았다. 하부 보행과 충돌은 별도 검토한다.',
        ],
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'galhyeon-east.json')
    args = parser.parse_args()
    result = solve()
    args.output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8'
    )
    print([(p['label'], p['centreXY'], p['toNextCentreM']) for p in result['piers']])
