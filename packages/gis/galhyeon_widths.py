"""Compare road 1591 cross-sections with the actual source polygons.

From packages/gis, run python galhyeon_widths.py in the GIS environment.
Reads the common map; writes only the independent JSON evidence report.
Distances are along the published NW-to-SE path, not engineering stations.
"""

import argparse
import hashlib
import itertools
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np
import shapely as sh
from pyproj import Transformer
from road_audit import (
    BOUNDS,
    ORIGIN,
    ROOT,
    WINDOW,
    canonical,
    digest,
    footprint,
    load,
    records,
    scene,
)


def rnd(value):
    return round(float(value), 3)


def xy(value):
    return list(map(rnd, value))


def normal(line, station):
    """Local tangent by a 2 cm chord. At a bend this gives the angle bisector."""
    a = line.interpolate(max(0, station - 0.01))
    b = line.interpolate(min(line.length, station + 0.01))
    v = np.array([b.x - a.x, b.y - a.y])
    return np.array([-v[1], v[0]]) / np.linalg.norm(v)


def section(point, n, geom):
    """Only the contiguous slice containing the axis counts, excluding distant islands."""
    cross = sh.LineString([point - 3000 * n, point + 3000 * n])
    parts = cross.intersection(geom)
    if parts.geom_type == 'MultiLineString':
        parts = sh.line_merge(parts)
    for segment in sh.get_parts(parts):
        if segment.geom_type != 'LineString' or segment.is_empty:
            continue
        signed = (sh.get_coordinates(segment) - point) @ n
        lo, hi = float(np.min(signed)), float(np.max(signed))
        if lo <= 1e-7 and hi >= -1e-7:
            return max(0.0, hi), max(0.0, -lo)
    return None


def measured(c, n, geometry):
    pair = section(c, n, geometry)
    if pair is None:
        return None
    left, right = pair
    a, b = c + left * n, c - right * n
    return {
        'leftM': rnd(left),
        'rightM': rnd(right),
        'widthM': rnd(left + right),
        'leftXY': xy(a),
        'rightXY': xy(b),
        'windowClipped': any(WINDOW.boundary.distance(sh.Point(v)) < 0.001 for v in (a, b)),
    }


def intervals(axis, geometry):
    parts = []
    for segment in sh.get_parts(axis.intersection(geometry)):
        if segment.geom_type != 'LineString' or segment.is_empty:
            continue
        a, b = sorted(axis.project(sh.Point(segment.coords[i])) for i in (0, -1))
        if b - a > 1e-7:
            parts.append((a, b))
    combined = []
    for a, b in sorted(parts):
        if combined and a <= combined[-1][1] + 1e-7:
            combined[-1][1] = max(b, combined[-1][1])
        else:
            combined.append([a, b])
    return combined


def location(axis, s):
    return xy(axis.interpolate(s).coords[0])


def span(axis, a, b):
    return {
        'fromM': rnd(a),
        'toM': rnd(b),
        'lengthM': rnd(b - a),
        'fromXY': location(axis, a),
        'toXY': location(axis, b),
    }


def partition(axis, features, junctions):
    """Break at true polygon entries and exits. No fixed buffers around junctions."""
    cuts = {0.0, axis.length}
    pieces = []
    for family, number, geom in features:
        for a, b in intervals(axis, geom):
            cuts.update((a, b))
            pieces.append((family, number, a, b))
    cuts = sorted(cuts)
    detail = []
    for a, b in itertools.pairwise(cuts):
        if b - a <= 1e-7:
            continue
        ids = defaultdict(list)
        for family, number, x, y in pieces:
            if x < (a + b) / 2 < y:
                ids[family].append(number)
        detail.append((a, b, dict(sorted(ids.items()))))
    groups = []
    for a, b, ids in detail:
        if not groups or bool(ids) != bool(groups[-1][-1][2]):
            groups.append([])
        groups[-1].append((a, b, ids))
    spans = []
    totals = defaultdict(float)
    for parts in groups:
        a, b = parts[0][0], parts[-1][1]
        ids = [j['id'] for j in junctions if a <= j['fromNWm'] <= b]
        keys = {family for _, _, sources in parts for family in sources}
        records_used = {k: sorted({n for _, _, v in parts for n in v.get(k, [])}) for k in sorted(keys)}
        if not keys:
            label = 'noIndependentSurface'
        elif ids:
            label = 'namedCrossing'
        elif any(len(v) > 1 for v in records_used.values()):
            label = 'adjoiningRecords'
        else:
            label = 'unassignedOverlap'
        totals[label] += b - a
        item = dict(**span(axis, a, b), kind=label, junctions=ids, records=records_used)
        if keys:
            item['slices'] = [dict(intervalM=[rnd(x), rnd(y)], **v) for x, y, v in parts]
        spans.append(item)
    if not math.isclose(sum(totals.values()), axis.length, abs_tol=1e-6):
        raise ValueError('Uncovered station or double counting')
    return {'metresByKind': {k: rnd(v) for k, v in totals.items()}, 'segments': spans}


def coverage(axis, geom):
    runs = intervals(axis, geom)
    return {'totalM': rnd(sum(b - a for a, b in runs)), 'intervalsM': [xy(r) for r in runs]}


def layers():
    """Check both the unmodified terrain arrays and their public map projection."""
    terrain = load(ROOT / 'generated/terrain.json')['layers']
    surfaces = {}
    checks = {}
    with scene(ROOT.parent / 'assets') as glb:
        for key in ('Highway_Cover', 'Roads', 'RoadWidths'):
            tri = np.concatenate([t for _, t in glb.triangles(glb.nodes[key], 0.0)])
            xyz, ix = terrain[key]
            expected = np.asarray(xyz)[ix]
            buf = canonical(tri)
            if not np.array_equal(buf, canonical(expected)):
                raise ValueError(f'{key}: generated terrain and GLB differ')
            surfaces[key] = footprint(tri)
            checks[key] = {
                'triangles': len(tri),
                'canonicalFloat32Sha256': hashlib.sha256(buf.tobytes()).hexdigest(),
                'areaM2': rnd(surfaces[key].area),
            }
    return surfaces, checks


def independent_points(axis, data):
    tr = Transformer.from_crs(4326, 5186, always_xy=True)
    result = []
    for label, coords in data['fieldsLonLat'].items():
        p = sh.Point(tr.transform(*coords))
        s = axis.project(p)
        sign = np.dot(normal(axis, s), np.array(p.coords[0]) - axis.interpolate(s).coords[0])
        result.append(
            {
                'field': label,
                'lonLat': coords,
                'xy': xy(p.coords[0]),
                'footXY': location(axis, s),
                'fromNWm': rnd(s),
                'leftOffsetM': rnd(sign),
            }
        )
    return {
        'points': result,
        'source': data['url'],
        'stationDifferenceM': rnd(abs(result[1]['fromNWm'] - result[0]['fromNWm'])),
        'adopted': False,
        'limits': '일반 경도·위도는 시작점 표기가 없다. EPSG:4326 가정의 직교 투영으로, 두 좌표 모두 교대 위치로 채택하지 않았다.',
    }


def station_samples(axis, areas, deck_width):
    # One midpoint per metre, plus the true remaining fraction of the last metre.
    # Values are cross-checks, never a centreline-width replacement for the mapped boundary.
    names = list(areas)
    samples = []
    near = []
    for i in range(math.ceil(axis.length)):
        end = min(i + 1, axis.length)
        s = (i + end) / 2
        c = np.array(axis.interpolate(s).coords[0])
        n = normal(axis, s)
        row = [section(c, n, g) for g in areas.values()]
        samples.append((i, end, row))
        item = row[names.index('roadLots')]
        if item and abs(sum(item) - deck_width) <= 1:
            if near and near[-1][1] == i:
                near[-1][1] = end
            else:
                near.append([i, end])
    stats = {}
    for j, name in enumerate(names):
        present = [(b - a, v[j]) for a, b, v in samples if v[j] is not None]
        if not present:
            stats[name] = None
            continue
        vals = np.asarray([v for _, v in present])
        # Matching a width at a single point is not evidence of longitudinal
        # continuity. Keep the lateral result unadjusted by the registry width.
        stats[name] = {
            'sampleCount': len(vals),
            'estimatedCoveredM': rnd(sum(d for d, _ in present)),
            'nearRegisteredWidthSamples': int(np.sum(abs(vals.sum(axis=1) - deck_width) <= 1)),
            'nearBothHalfWidthsSamples': int(np.sum((abs(vals - deck_width / 2) <= 1).all(axis=1))),
        }
        for field, data in [('leftM', vals[:, 0]), ('rightM', vals[:, 1]), ('totalM', vals.sum(axis=1))]:
            stats[name][field] = {
                'min': rnd(data.min()),
                'median': rnd(np.median(data)),
                'max': rnd(data.max()),
            }
    subsamples = []
    for i, _, values in samples[::10]:
        station = i + 0.5
        subsamples.append(
            [
                station,
                *location(axis, station),
                *[xy(value) if value is not None else None for value in values],
            ]
        )
    return {
        'stepM': 1,
        'sampleCount': len(samples),
        'summary': stats,
        'parcelWidthWithin1mOfRegister': {
            'criterion': '도로 지목의 연속 폭이 조서 총폭과 ±1m 안에 든 표본. 토지 경계의 우연한 일치도 포함한다.',
            'estimatedLengthM': rnd(sum(b - a for a, b in near)),
            'sampleIntervalsM': [xy(i) for i in near],
        },
        'columns': ['fromNWm', 'easting', 'northing', *names],
        'proximityRule': '조서 값에서 ±1m 이내인 단면과 양쪽이 각각 반폭에서 ±1m 이내인 단면의 수다. 위치 판정이 아닌 비교용이며 표본 기반 길이와 sourceCoverage의 실제 교선 길이를 구분한다.',
        'columnNote': '10개 중 첫 표본을 제시한다. 각 면의 값은 축에서 왼쪽과 오른쪽까지의 거리(m)다. null은 중심점을 포함하는 면이 없음을 뜻한다.',
        'everyTenthSample': subsamples,
    }


def junctions(axis, reference, lines, features, areas, parcels, excluded):
    result = []
    for j in reference['intersections']:
        r, g = next((r, g) for r, g in lines if r.RDS_MAN_NO == j['otherRoadId'])
        p = g.intersection(axis)
        if p.geom_type != 'Point' or p.distance(sh.Point(j['xy'])) > 0.002:
            raise ValueError(j['id'] + ' intersection changed')
        s = axis.project(p)
        if abs(j['fromNWm'] - s) > 0.002:
            raise ValueError('Station mismatch')
        c = np.array(p.coords[0])
        n = normal(axis, s)
        other = normal(g, g.project(p))
        crossing = math.degrees(math.acos(np.clip(abs(n @ other), 0, 1)))
        own = []
        for family, number, geom in features:
            if not geom.covers(p):
                continue
            run = next((a, b) for a, b in intervals(axis, geom) if a <= s <= b)
            status = (
                'carriagewayInventory'
                if family == 'RDL_RDAR_AS'
                else 'excludedOldRW'
                if number in excluded
                else 'retainedRW'
            )
            own.append(
                {
                    'layer': family,
                    'id': number,
                    'mapUse': status,
                    'along1591': span(axis, *run),
                    'normalToOtherRoad': measured(c, other, geom),
                    'normalTo1591': measured(c, n, geom),
                }
            )
        result.append(
            {
                'id': j['id'],
                'xy': xy(c),
                'local': xy(c - ORIGIN),
                'fromNWm': rnd(s),
                'otherRoad': r.RN,
                'otherRoadId': r.RDS_MAN_NO,
                'otherRegisteredWidthM': r.ROAD_BT,
                'acuteCrossingAngleDeg': rnd(crossing),
                'otherDirectionDeg': rnd(math.degrees(math.atan2(other[1], -other[0])) % 360),
                'independentSurfaces': own,
                'normalTo1591': {key: measured(c, n, g) for key, g in areas.items()},
                'lots': [r.PNU for r, poly in parcels if poly.covers(p)],
                'verifiedDeckEdges': None,
            }
        )
    return result


def analyse():
    ref = load(ROOT / 'highway-review.json')
    sources = load(ROOT / 'galhyeon-viaduct-sources.json')
    reg = sources['bridgeRegister']['commonRecord']
    threshold = reg['widthM']
    if tuple(ref['origin']) != ORIGIN or tuple(ref['bounds']) != BOUNDS:
        raise ValueError('Map context changed')
    if digest(ROOT / 'highway-review.json') != sources['roadContext']['sha256']:
        raise ValueError('Review snapshot mismatch')
    source_files = {}
    for label, code in [
        ('roadNames', 15145144),
        ('roadAreas', 15145195),
        ('parcels', 15144894),
        ('streetFacilities', 15129912),
    ]:
        record = ref['sourceFiles'][label]
        sha = digest(ROOT / 'source' / f'{code}.zip')
        if sha != record['zipSha256']:
            raise ValueError(f'Source revision changed: {code}')
        source_files[str(code)] = {'sha256': sha, 'date': record['date'], 'url': record['url']}
    lines = list(records(15145144, 'TL_SPRD_MANAGE'))
    seg, axis = next((r, g) for r, g in lines if r.RDS_MAN_NO == 1591)
    rw = list(records(15145195, 'TL_SPRD_RW'))
    area, raw = next((r, g) for r, g in rw if r.RW_SN == 581)
    if axis.geom_type != 'LineString' or not axis.is_simple or axis.coords[0][0] > axis.coords[-1][0]:
        raise ValueError('Invalid station direction')
    if not raw.covers(axis):
        raise ValueError('RW581 no longer spans 1591')
    # Diagnostic control ONLY. It must never be substituted for a road, deck,
    # sidewalk or any other map surface.
    control = axis.buffer(seg.ROAD_BT / 2, quad_segs=8, cap_style='round')
    discrepancy = raw.symmetric_difference(control)
    delta = sh.hausdorff_distance(raw.boundary, control.boundary, densify=0.1)
    if delta > 0.005 or discrepancy.area > 1:
        raise ValueError('Re-evaluate the constant-offset coincidence before interpreting the coverage')
    surfaces, checks = layers()
    cover = surfaces['Highway_Cover']
    parcels = [(r, g) for r, g in records(15144894, 'LP_PA_BBND')]
    roadlots = sh.union_all([g for r, g in parcels if r.JIBUN.strip().endswith('도')])
    car = [(r, g) for r, g in records(15129912, 'RDL_RDAR_AS') if raw.intersects(g)]
    others = [(r, g) for r, g in rw if r.RW_SN != 581 and raw.intersects(g)]
    features = [('TL_SPRD_RW', r.RW_SN, g) for r, g in others]
    features.extend(('RDL_RDAR_AS', r.FTR_IDN, g) for r, g in car)
    review = load(ROOT.parent / 'assets/map.json')['roadReview']
    excluded = {v['id']: v for v in review}
    if 581 not in excluded:
        raise ValueError('Highway layer provenance changed')
    inventory = []
    for layer, field, rows in [('TL_SPRD_RW', 'RW_SN', others), ('RDL_RDAR_AS', 'FTR_IDN', car)]:
        for r, g in rows:
            number = getattr(r, field)
            inventory.append(
                {
                    'layer': layer,
                    'id': number,
                    'rdLink': getattr(r, 'RDL_IDN', None),
                    'excludedRW': excluded.get(number) if layer == 'TL_SPRD_RW' else None,
                    'operation': getattr(r, 'OPERT_DE', None) or None,
                    'lodYmd': getattr(r, 'LOD_YMD', None) or None,
                    'overlapWith581M2': rnd(raw.intersection(g).area),
                    'axis': coverage(axis, g),
                }
            )
    auxiliaries = {}
    for layer in (
        'RDL_PAVE_AS',
        'RDL_PROT_LS',
        'RDL_MDST_AS',
        'RDL_SMRW_LS',
        'RDL_OCUP_AS',
        'RDL_OVPS_AS',
    ):
        hits = []
        for r, g in records(15129912, layer):
            part = g.intersection(raw)
            if part.is_empty:
                continue
            s = sh.line_locate_point(axis, sh.points(sh.get_coordinates(part)))
            hits.append(
                {
                    'id': r.FTR_IDN,
                    'code': r.FTR_CDE,
                    'projectedVertexRangeM': xy([min(s), max(s)]),
                    'lengthM': rnd(part.length) if part.geom_type.endswith('LineString') else None,
                    'areaM2': rnd(part.area) if part.area else None,
                }
            )
        auxiliaries[layer] = hits
    areas = {
        'rw581': raw,
        'cover': cover,
        'roadLots': roadlots,
        'otherRW': sh.union_all([g for _, g in others]),
        'carriageway': sh.union_all([g for _, g in car]),
        'modelStreet': surfaces['Roads'].union(surfaces['RoadWidths']),
    }
    junc = junctions(axis, ref, lines, features, areas, parcels, excluded)
    active = sh.union_all([g for r, g in others if r.RW_SN not in excluded])
    stale = sh.union_all([g for r, g in others if r.RW_SN in excluded])
    if len(junc) != 6 or any(not j['independentSurfaces'] for j in junc):
        raise ValueError('Reassess the named crossing evidence')
    linked = partition(axis, features, junc)
    by_lot = []
    for r, g in parcels:
        if not g.intersects(axis):
            continue
        for a, b in intervals(axis, g):
            by_lot.append({'pnu': r.PNU, 'lot': r.JIBUN, 'intervalM': xy((a, b))})
    by_lot.sort(key=lambda v: v['intervalM'])
    return {
        'applied': False,
        'crs': 'EPSG:5186',
        'origin': list(ORIGIN),
        'bounds': list(BOUNDS),
        'scope': '공공 도형의 평면 재대조다. 상판 경계·높이·교각·진출입로·보행 연결을 생성하지 않는다.',
        'determination': {
            'verifiedLeftDeckEdgeM': 0,
            'verifiedRightDeckEdgeM': 0,
            'verifiedMergeIntervals': [],
            'heldM': rnd(axis.length),
            'adoptableDeckCoordinates': [],
            'reason': '실폭도로 581은 중심선 1591의 25m 등거리 확장과 거의 일치한다. 기존 덮개도 같은 원본을 사용한다. 별도 차도면과 다른 도로는 축을 부분적으로 가로지르며 본선 양 가장자리를 식별하지 못한다.',
            'limit': '0은 지지되는 상판 경계 길이가 없다는 뜻이다. 상판·합류부가 없다는 뜻이 아니다. 지적 경계·도로 점용·옹벽은 층간 높이나 상판 위치를 제공하지 않는다.',
        },
        'station': {
            'road': seg.RN,
            'rdsManNo': seg.RDS_MAN_NO,
            'rwSn': area.RW_SN,
            'rwRdsManNo': area.RDS_MAN_NO,
            'fromNWLengthM': rnd(axis.length),
            'rule': '1591 북서쪽 첫 좌표에서 남동쪽으로 진행한 폴리라인 거리다. 설계 측점과 다르다. 좌우는 진행 방향 기준이며 타 도로 횡단폭의 좌우는 해당 원본 선의 순서를 따른다.',
            'vertices': [{'xy': xy(p), 'fromNWm': rnd(axis.project(sh.Point(p)))} for p in axis.coords],
        },
        'inputChecks': {
            'sourceFiles': source_files,
            'sourceReviewSha256': {
                name: digest(ROOT / name)
                for name in ('highway-review.json', 'galhyeon-viaduct-sources.json')
            },
            'mapLayers': checks,
        },
        'control': {
            'registeredRoadWidthM': seg.ROAD_BT,
            'roadOperation': seg.OPERT_DE,
            'areaOperation': area.OPERT_DE,
            'statedMethod': '등거리 도형과의 차이를 검산할 때만 등록 폭 절반을 사용한다. 사분원당 8개 선분과 둥근 끝을 쓴 선형 확장 대조이며, 원본 제작 방법을 단정하거나 모델 형상에 쓰지 않는다.',
            'rwAreaM2': rnd(raw.area),
            'controlAreaM2': rnd(control.area),
            'rwPoints': int(sh.get_num_coordinates(raw)),
            'controlPoints': int(sh.get_num_coordinates(control)),
            'differenceM2': round(float(discrepancy.area), 6),
            'differencePercent': round(100 * discrepancy.area / raw.area, 8),
            'boundaryHausdorffM': round(float(delta), 7),
            'rawVsMapDifferenceM2': round(raw.symmetric_difference(cover).area, 5),
            'commonOrigin': 'prepare.py에서 RW_SN 581에서 건물 투영을 뺀 뒤 Highway_Cover를 생성한다. 동일 계통의 두 도형이므로 독립 측량 근거로 중복 계산하지 않는다.',
        },
        'referenceDimensions': {
            'facilityNo': reg['facilityNo'],
            'deckLengthM': reg['lengthM'],
            'deckWidthM': threshold,
            'repairedShellWidthM': sources['restorationDesign']['specification'][
                'bridgeNoiseTunnelRepair'
            ]['widthM'],
            'frameAxisWidthM': sources['restorationDesign']['drawing']['crossSection'][
                'overallAxisWidthMm'
            ]
            / 1000,
            'note': '조서상 총폭과 복구 설계 폭, 지주 축 간격은 각각의 제원이다. 1591을 상판 중심으로 가정해 좌우 15.9m 선을 만들지 않는다.',
        },
        'sourceCoverage': {k: coverage(axis, g) for k, g in areas.items()},
        'currentRoadSelection': {
            'selectedOtherRW': coverage(axis, active),
            'excludedOtherRW': coverage(axis, stale),
            'excludedOtherIDs': sorted(r.RW_SN for r, g in others if r.RW_SN in excluded),
            'retainedOtherIDs': sorted(r.RW_SN for r, g in others if r.RW_SN not in excluded),
            'note': '581을 제외한 새주소 실폭도로 중 현행 지도에서 채택된 면과 과거 기록으로 보류된 면의 축 교차 길이다. J100·J103에 있던 395·351은 건물 중첩으로 제외했다. 차도면 RDL_RDAR_AS는 별도 자료이며 해당 교차 기록의 LOD_YMD가 비어 있다.',
        },
        'sourceRoles': {
            'rw581': '실폭도로 원본 581',
            'cover': '공통 GLB의 Highway_Cover',
            'roadLots': '지목 도인 연결 필지',
            'otherRW': '581과 겹치는 다른 새주소 실폭도로 원본 전체',
            'carriageway': '581과 만나는 시 차도면',
            'modelStreet': '공통 GLB의 Roads 및 RoadWidths 합집합',
        },
        'overlapPartition': linked,
        'classification': '본선과 독립적인 차도면 및 581 이외 실폭도로를 중심선에서 잘라 인접한 구간끼리 묶었다. namedCrossing은 J100~105를 포함하는 구간, adjoiningRecords는 같은 레이어의 여러 기록이 맞닿는 무명 구간, unassignedOverlap은 나머지 중첩, noIndependentSurface는 해당 독립 면 없음이다. 맞닿음은 실제 합류나 램프 증거가 아니다.',
        'crossingRule': 'normalToOtherRoad는 교차도로 자체의 법선으로 본 횡단폭이다. along1591은 고속도로 축이 해당 도로면 내부를 통과하는 거리다. normalTo1591은 고속도로 법선과 만나는 연속 면의 길이로, 평행에 가까운 교차도로를 따라 길어질 수 있다. 어느 값도 고속도로 상판 폭이 아니다. 모든 거리의 단위는 m다.',
        'intersections': junc,
        'independentInventory': inventory,
        'ancillaryIn581': auxiliaries,
        'parcelRuns': by_lot,
        'parcelNote': '연속지적도에서 지번 문자열이 도로 지목으로 끝나는 필지들을 합쳤다. 도로끼리 맞닿은 부분은 토지 폭이 커진다. 조사 창 밖으로 이어지는 필지는 경계에서 잘렸다. 차도와 구조물 경계로 해석하지 않는다.',
        'profiles': station_samples(axis, areas, threshold),
        'coordinateCheck': independent_points(axis, sources['coordinateCrossCheck']),
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, default=ROOT / 'galhyeon-widths.json')
    args = p.parse_args()
    data = analyse()
    args.output.write_text(
        json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2) + '\n', encoding='utf-8'
    )
    print(data['control'])
    print(data['overlapPartition']['metresByKind'])


if __name__ == '__main__':
    main()
