"""Check both P5 base collars against historical and current map footprints.

Run from packages/gis with python galhyeon_p5.py --output /tmp/p5.json.
Optional --facility-zip 15129902.zip repeats the municipal road centreline and
road-face cross-check. The two P5 shaft outlines are read from the isolated
r3 structure only. Nothing is installed, approved or removed.
"""

import argparse
import json
import math
import mmap
from pathlib import Path

import numpy as np
import shapely as sh
from galhyeon_heights import RAW, from_zip
from pyproj import Transformer
from road_audit import ORIGIN, ROOT, digest, footprint, load, records, scene
from shapely.affinity import translate
from shapely.ops import nearest_points
from test_galhyeon_section import read_glb
from test_galhyeon_span import enu_matrix

R3 = ROOT.parents[1] / 'apps/blender/review-queue/infrastructure/galhyeon-line/r3'
CENTRELINES = 15145144
FACILITIES = 15129902
SIDES = ('Left', 'Right')
TO_GEO = Transformer.from_crs(5186, 4326, always_xy=True)


def check(value, message):
    if not value:
        raise ValueError(message)


def coords(pt):
    return np.round(pt, 5).tolist()


def metric(v):
    return round(float(v), 5)


def select(rows, field, number):
    (r,) = [(row, geom) for row, geom in rows if getattr(row, field) == number]
    return r


def bases(raw):
    """Measure the actual lowest 64-sided ring, not a buffer of the shaft centre."""
    doc, read = read_glb(raw)
    result = {}
    for node in doc['nodes']:
        x = node.get('extras', {})
        if not (
            x.get('segment') == 'P5'
            and x.get('finish') == 'Pour'
            and x.get('part', '').endswith('_Column')
        ):
            continue
        check(x['estimate'] and x['category'] == 'Pier', 'Expected P5 trial mesh')
        transform = enu_matrix(node)
        vertices = np.concatenate(
            [read(p['attributes']['POSITION'], True) for p in doc['meshes'][node['mesh']]['primitives']]
        )
        vertices = vertices @ transform[:3, :3].T + transform[:3, 3]
        z = min(vertices[:, 2])
        points = vertices[np.abs(vertices[:, 2] - z) < 0.0002, :2]
        poly = sh.convex_hull(sh.multipoints(points))
        check(len(poly.exterior.coords) == 65, 'Base tessellation changed')
        check(x['part'] not in result, 'Duplicate shaft')
        result[x['part']] = translate(poly, *ORIGIN)
    check(len(result) == 2, 'Both collars are required')
    return result


def load_r3():
    report = load(R3 / 'inspection.json')
    path = R3 / 'Galhyeon-P2-P12.glb'
    check(report['sha256'] == digest(path) and not report['applied'], 'Changed trial source')
    with path.open('rb') as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as raw:
        shapes = bases(raw)
    return report, shapes


def footprint_comparison(shape, poly):
    hit = shape.intersection(poly)
    return {
        'overlapM2': metric(hit.area),
        'fraction': round(hit.area / shape.area, 7),
        'gapM': metric(shape.distance(poly)),
    }


def facility_check(archive, rd, rw, axis, points):
    if archive is None:
        return None
    check(digest(archive) == RAW['15129902.zip'], 'Use the published 15129902 snapshot')
    row, area = select(from_zip(archive, 'RDL_RSMN_AS'), 'FTR_IDN', 500204)
    record, trace = select(from_zip(archive, 'RDL_CTLR_LS'), 'SEC_IDN', 500268)
    check(area.equals(rd) and rd.covers(trace) and rw.covers(trace), 'Reference geometry changed')
    check(record.RDN_CDE == axis.RN_CD, 'Different road-name codes')
    return {
        'url': 'https://www.data.go.kr/data/15129902/fileData.do',
        'sha256': RAW['15129902.zip'],
        'portalUpdated': '2026-01-21',
        'folderSuffix': '20250114',
        'RDL_RSMN_AS': {
            'ftrIdn': row.FTR_IDN,
            'rdlIdn': row.RDL_IDN,
            'lodYmd': row.LOD_YMD or None,
            'widthAttributeM': row.TOT_WID,
            'areaM2': metric(area.area),
            'symmetricDifferenceTo100551M2': metric(area.symmetric_difference(rd).area),
        },
        'RDL_CTLR_LS': {
            'secIdn': record.SEC_IDN,
            'rdnCde': record.RDN_CDE,
            'lodYmd': record.LOD_YMD or None,
            'lengthM': metric(trace.length),
            'inside100551M': metric(rd.intersection(trace).length),
            'inside351M': metric(rw.intersection(trace).length),
            'distanceToP5CentresM': [metric(pt.distance(trace)) for pt in points],
        },
        'limits': '도로면 500204의 도형과 차도면 100551은 일치하지만 RDL_IDN이 다르다. 두 자료를 독립 측량값으로 중복 집계하지 않았다. 도로명은 도로 중심선의 코드와 실제 중첩을 근거로 연결했다.',
    }


def observations(points):
    poses = load(ROOT / 'galhyeon-baselines.json')['candidates']
    lookup = {p['panoId']: p for p in poses}
    lookup.update({p['panoId']: p for p in load(ROOT / 'galhyeon-viewpoints.json')['observedKakao']})
    readings = [
        ('1211803794', 222, 7, 'P4와 P6 사이 두 기둥이 녹색 울타리 뒤 흙과 자재가 있는 곳에 보인다.'),
        (
            '1211803806',
            170,
            6,
            '기둥 두 개와 흙바닥 공사로, 흰 가림막과 쇄석·토사 적치, 공사용 차량이 보인다. 펜스 바깥 과천대로5길은 수목과 보도를 따라 차로가 구분된다.',
        ),
        (
            '1211803790',
            239,
            6,
            'P5 표찰과 기둥 한 쌍, 앞쪽 울타리·적치물·녹지를 확인했다. 기둥 주변에서 차선이나 일반 차량용 포장면은 식별되지 않는다.',
        ),
    ]
    result = []
    for pid, pan, tilt, note in readings:
        xy = lookup[pid]['redirectXY']
        rays = []
        for side, pt in zip(SIDES, points, strict=True):
            u, v = np.subtract(pt.coords[0], xy)
            az = math.degrees(math.atan2(u, v)) % 360
            rays.append(
                {
                    'side': side,
                    'rangeM': metric(math.hypot(u, v)),
                    'bearingDeg': metric(az),
                    'offsetDeg': metric((az - pan + 180) % 360 - 180),
                }
            )
        result.append(
            {
                'panoId': pid,
                'month': '2026-06',
                'cameraXY': xy,
                'pan': pan,
                'tilt': tilt,
                'url': f'https://map.kakao.com/?panoid={pid}&pan={pan}&tilt={tilt}&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW',
                'observed': note,
                'rays': rays,
            }
        )
    return result


def distances(centre, shape, rd):
    closest = nearest_points(centre, rd.boundary)[1]
    dist = centre.distance(rd.boundary)
    signed = -dist if rd.contains(centre) else dist
    return {
        'centreInside': bool(rd.covers(centre)),
        'nearestBoundaryXY': coords(closest.coords[0]),
        'signedCentreToBoundaryM': metric(signed),
        'requiredShiftLowerBoundM': metric(max(0, shape.exterior.distance(centre) - signed)),
        'radiusScenarios': [
            {'radiusM': r, 'overlapM2': metric(centre.buffer(r, quad_segs=64).intersection(rd).area)}
            for r in (0.70, 1.01, 1.024, 1.15)
        ],
    }


def analyse(archive):
    audit, shapes = load_r3()
    profile = next(p for p in load(ROOT / 'galhyeon-profile.json')['piers'] if p['label'] == 'P5')
    original = next(p for p in load(ROOT / 'galhyeon-west.json')['piers'] if p['label'] == 'P5')
    origin = np.asarray(profile['centre']) + ORIGIN
    points = [shapes['P5_' + side + '_Column'].centroid for side in SIDES]
    lines = list(records(CENTRELINES, 'TL_SPRD_MANAGE'))
    named, line = select(lines, 'RDS_MAN_NO', 246)
    check(named.RN == '삼현로' and named.RN_CD == '3012036', 'Road identity changed')
    carrows = list(records(15129912, 'RDL_RDAR_AS'))
    car, rd = select(carrows, 'FTR_IDN', 100551)
    areas = list(records(15145195, 'TL_SPRD_RW'))
    old, rw = select(areas, 'RW_SN', 351)
    parcels = list(records(15144894, 'LP_PA_BBND'))
    buildings = list(records(15146680, 'TL_SPBD_BULD', buildings=True))
    meta = load(ROOT.parent / 'assets/map.json')
    excluded = {r['id']: r for r in meta['roadReview']}
    check(351 in excluded, 'Review changed current road selection')
    active = [(r, g) for r, g in areas if r.RW_SN not in excluded]
    with scene(ROOT.parent / 'assets') as project:
        surfaces = {
            n: footprint(np.concatenate([t for _, t in project.triangles(project.nodes[n], 0.0)]))
            for n in ('Roads', 'RoadWidths', 'Garden_Walk', 'Highway_Cover')
        }
    results = []
    for sign, side, pt in zip((-1, 1), SIDES, points, strict=True):
        label = 'P5_' + side + '_Column'
        polygon = shapes[label]
        cast = next(p for p in audit['piers'] if p['part'] == label)
        target = origin + np.array(profile['across']) * sign * 7.85
        check(
            np.linalg.norm(target - pt.coords[0]) < 0.002
            and abs(cast['baseAreaM2'] - polygon.area) < 0.0001,
            label,
        )
        raw = sh.Point(original[side.lower() + 'XY'])
        hits = [r.FTR_IDN for r, g in carrows if g.intersects(polygon)]
        check(hits == [100551], 'Unexpected overlapping carriageway')
        conflict = footprint_comparison(polygon, rd)
        check(
            abs(conflict['overlapM2'] - cast['groundComparison']['RDL_RDAR_AS']['overlapM2']) < 0.0001,
            label + ' collision',
        )
        near = sorted(active, key=lambda row: row[1].distance(pt))[:2]
        areas_near = []
        for ar, g in near:
            matches = [(g.intersection(edge).length, r) for r, edge in lines if g.intersects(edge)]
            length, route = max(matches, key=lambda x: x[0])
            areas_near.append(
                {
                    'rwSn': ar.RW_SN,
                    'operation': ar.OPERT_DE,
                    'dominantRoad': route.RN,
                    'dominantSegment': route.RDS_MAN_NO,
                    'axisOverlapM': metric(length),
                    'nearestXY': coords(nearest_points(pt, g)[1].coords[0]),
                    'gapM': metric(g.distance(polygon)),
                }
            )
        hits_lots = [
            {'pnu': r.PNU, 'lot': r.JIBUN, 'overlapM2': metric(g.intersection(polygon).area)}
            for r, g in parcels
            if polygon.intersection(g).area > 0.00001
        ]
        results.append(
            {
                'part': label,
                'xy5186': coords(pt.coords[0]),
                'local': coords(np.array(pt.coords[0]) - ORIGIN),
                'lonLat': np.round(TO_GEO.transform(*pt.coords[0]), 8).tolist(),
                'shaftRadiusM': 1.01,
                'baseRadiusM': metric(
                    np.max(np.linalg.norm(sh.get_coordinates(polygon) - pt.coords[0], axis=1))
                ),
                'areaM2': metric(polygon.area),
                'photoRayCandidateXY': coords(raw.coords[0]),
                'fromRayCandidateM': metric(raw.distance(pt)),
                'oneCameraOneDegreeSensitivityM': original[side.lower()]['oneDegreeSensitivityM'],
                'RDL_RDAR_AS': dict(ftrIdn=car.FTR_IDN, **conflict, **distances(pt, polygon, rd)),
                'TL_SPRD_RW_351': footprint_comparison(polygon, rw),
                'rawRayPositionBaseOverlapM2': metric(
                    translate(polygon, raw.x - pt.x, raw.y - pt.y).intersection(rd).area
                ),
                'mapLayerComparison': {
                    name: footprint_comparison(polygon, s) for name, s in surfaces.items()
                },
                'mapRoadCandidates': areas_near,
                'parcels': hits_lots,
            }
        )
    iplex = meta['buildings']['B_13171']
    iprec, ip = select(buildings, 'BUL_MAN_NO', 13171)
    first, oldlink = select(lines, 'RDS_MAN_NO', 1631)
    current, street = select(lines, 'RDS_MAN_NO', 1635)
    radius = sh.Point(origin).buffer(30, quad_segs=64)
    mapped = surfaces['Roads'].union(surfaces['RoadWidths'])
    sources = {}
    for code, date in [
        (15129912, '2026-01-14'),
        (15145195, '2026-08-06'),
        (15145144, '2026-08-06'),
        (15146680, '2026-08-06'),
        (15144894, '2026-07-27'),
    ]:
        sources[code] = {
            'date': date,
            'url': f'https://www.data.go.kr/data/{code}/fileData.do',
            'sha256': digest(ROOT / 'source' / f'{code}.zip'),
        }
    return {
        'asOf': '2026-12-16',
        'applied': False,
        'approved': False,
        'scope': '갈현고가교 P5 추정 모형과 삼현로 계통의 시 차도면 기록 간섭 대조',
        'crs': 'EPSG:5186',
        'origin': [*ORIGIN, 55],
        'units': 'm, m²',
        'pointOrder': '동·북 / 경도·위도',
        'status': '일반차도 연결 근거 부족 · 공사장 관찰 · 공식 폐도 및 철거 시점 미확정',
        'decision': 'P5 양 기둥 아래를 일반 차량·보행 통로로 추가하지 않는다. 도면 중첩만으로 추정 교각 위치를 옮기거나 차도면 100551 전체를 삭제하지 않는다.',
        'rationale': [
            '두 지점 모두 시 차도면 100551 안 또는 가장자리와 겹친다. 삼현로 246의 과거 도로 형상이 남아 있을 가능성이 높다. 동일 면은 과천 아이플렉스 건물과도 겹쳐 현행 도로망으로 일괄 적용하기 어렵다.',
            '기존 새주소 실폭 351은 건물과 겹쳐 지도에서 보류됐다. 현재 공용 지도의 차도면은 두 기둥과 겹치지 않는다. 북쪽 과천대로5길과 펜스 안쪽 작업 공간을 구분한다.',
            '2026년 6월 세 시점 모두 울타리 안쪽 흙·쇄석과 공사 공간을 지지한다. 공사용 차량은 일반 도로 개방의 근거가 아니다. 이후 포장 및 출입 여부, 행정상 도로 폐지나 물리적 철거 시점은 미확인이다.',
        ],
        'study': {
            'revision': 'galhyeon-line/r3',
            'glbSHA256': audit['sha256'],
            'inspectionSHA256': digest(R3 / 'inspection.json'),
            'method': '검토 GLB의 P5 Column/Pour 부품에서 월드 축 변환 후 최저점 64각형을 측정했다. 중심선 간격 조정 전 사진 후보와 r3 모형 중심을 구분한다.',
            'precision': 'XY는 도형 대조를 위해 소수점 아래 다섯 자리까지 기록했다. 이는 현장 측량 정밀도가 아니다. 기둥 몸체와 기단 반경은 모형값이고, 시선 민감도는 오차 범위의 확률 추정치가 아니다.',
            'P5centreXY': coords(origin),
            'piers': results,
            'sensitivityNote': 'signedCentreToBoundaryM이 양수면 차도면 밖이다. requiredShiftLowerBoundM은 기단 내접원의 경계 접촉을 해소하려면 필요한 중심 이동량의 수학적 하한이다. 실제 이동 제안이 아니다. radiusScenarios는 가상 반경별 중첩으로, 실제 충돌은 r3 메시로 계산했다.',
        },
        'uncertainty': '왼쪽 기단의 도면 중첩은 한 카메라 1도 변화의 민감도 안에서 달라질 수 있다. 오른쪽은 이 시나리오의 최대 변위보다 차도면 경계까지의 거리가 더 크다. 이는 시나리오 비교이며 실제 위치의 허용오차나 확률 범위를 정하지 않는다.',
        'sourceLayers': {
            'RDL_RDAR_AS': {
                'ftrIdn': car.FTR_IDN,
                'rdlIdn': car.RDL_IDN,
                'ftrCde': car.FTR_CDE,
                'lodYmd': car.LOD_YMD or None,
                'areaM2': metric(rd.area),
                'bounds': coords(rd.bounds),
                'overlapWith351M2': metric(rd.intersection(rw).area),
                'overlapWithMappedStreetM2': metric(rd.intersection(mapped).area),
            },
            'TL_SPRD_MANAGE': {
                'rdsManNo': named.RDS_MAN_NO,
                'road': named.RN,
                'code': named.RN_CD,
                'operation': named.OPERT_DE,
                'movementDate': named.MVMN_DE,
                'within100551M': metric(rd.intersection(line).length),
                'within351M': metric(rw.intersection(line).length),
            },
            'TL_SPRD_RW': {
                'rwSn': old.RW_SN,
                'rdsManNo': old.RDS_MAN_NO,
                'operation': old.OPERT_DE,
                'mapHold': excluded[351],
                'selectionRule': 'prepare.py의 2021-09-01 이전·건물 중첩 1㎡ 초과 제외 규칙이다. 현장 폐도 확인 규칙은 아니다.',
            },
            'TL_SPBD_BULD': {
                'id': 'B_13171',
                'name': iplex['name'],
                'address': iplex['address'],
                'operation': iprec.OPERT_DE,
                'overlapWith100551M2': metric(ip.intersection(rd).area),
                'overlapWith351M2': metric(ip.intersection(rw).area),
                'nearestP5M': metric(ip.distance(sh.Point(origin))),
            },
            'facilityCheck': facility_check(archive, rd, rw, named, points),
            'dateLimits': '원본의 OPERT_DE는 자료 처리일이다. 100551의 LOD_YMD는 비어 있어 2014년 실폭 351이나 2015년 도로명 246의 날짜를 차도면의 관측일로 대신 쓸 수 없다. 도로 지목만으로 통행 여부를 정할 수 없다.',
        },
        'localContext': {
            'diagnosticRadiusM': 30,
            'inside100551M2': metric(rd.intersection(radius).area),
            'alsoMappedStreetM2': metric(rd.intersection(radius).intersection(mapped).area),
            'referenceOnly': '30m는 두 기둥 주변을 요약하는 범위이며 차단·폐도 범위가 아니다.',
            'road': current.RN,
            'roadId': current.RDS_MAN_NO,
            'roadDate': current.OPERT_DE,
            'distanceToAxisM': [metric(street.distance(pt)) for pt in points],
        },
        'screenReview': {
            'provider': '카카오 로드뷰',
            'date': '2026-06',
            'basis': '주 작업자가 실제 영상에서 대조한 기록이다. 촬영점은 지도 링크의 좌표이며 기둥 시선 각도는 r3에서 역산했다. 영상 원본과 지도 캡처는 배포하지 않는다.',
            'views': observations(points),
            'excluded': [
                {
                    'panoId': pid,
                    'date': '2024-03',
                    'reason': '상부 주행면이므로 하부 통행 판독에 쓰지 않았다.',
                }
                for pid in ('1180281989', '1180280951')
            ],
        },
        'closureNotice': {
            'url': 'https://www.gccity.go.kr/portal/newsList/view.do?idx=325&mId=0301140000',
            'date': '2024-05-13',
            'publisher': '과천시',
            'pageSnapshotSHA256': '4a95833ed20fd6c9bdd1c4e7bdd1fbde39d89a7d50a60481e1a262b15de3d9b8',
            'road': first.RN,
            'roadId': first.RDS_MAN_NO,
            'distanceFromP5CentresToRoadAxisM': [metric(oldlink.distance(pt)) for pt in points],
            'distanceFrom100551ToRoadAxisM': metric(rd.distance(oldlink)),
            'limits': '과천대로1길 안양 동편마을 방면 개통과 대체로였던 삼현로 일부 폐쇄를 발표했다. 해당 내용에 P5, 갈현고가교 하부, 100551 또는 해당 지점의 경계 좌표가 없어 P5 폐도·철거일의 직접 근거로 쓰지 않았다.',
        },
        'publicInputs': sources,
        'layerDatesNote': '도로시설물 15129902의 포털 수정일은 2026년 1월 21일이다. ZIP 내부 폴더명은 20250114로 끝나며 이를 개별 도형의 측량일로 사용하지 않았다.',
        'inputSHA256': {
            name: digest(ROOT / name)
            for name in (
                'galhyeon-profile.json',
                'galhyeon-west.json',
                'galhyeon-baselines.json',
                'galhyeon-viewpoints.json',
            )
        },
        'verificationRequired': 'P5 두 기둥의 실측 중심과 기단 반경, 도로 대장 변경·폐지 원문, 공사 완료 뒤의 양방향 지상 영상 또는 현장 측량을 대조한다.',
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--facility-zip', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if (
        args.output.resolve() == (ROOT / 'galhyeon-p5-review.json').resolve()
        and args.facility_zip is None
    ):
        parser.error('Include the original 15129902.zip for the complete evidence record')
    report = analyse(args.facility_zip)
    args.output.write_text(
        json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + '\n', encoding='utf-8'
    )
    print([(p['part'], p['RDL_RDAR_AS']['overlapM2']) for p in report['study']['piers']])


if __name__ == '__main__':
    main()
