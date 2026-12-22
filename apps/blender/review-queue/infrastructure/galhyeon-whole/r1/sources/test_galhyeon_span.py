"""Check the independent J104 trial without launching a renderer.

  python test_galhyeon_span.py [--glb /path/to/span.glb] [--report /tmp/check.json]

A passing check means the observations reproduce the fitted coordinates.
It cannot certify the deck elevation, road clearance or pedestrian access.
"""

import argparse
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path

import galhyeon_span
import numpy as np
import shapely as sh
from road_audit import records
from shapely.affinity import translate
from walk import polygon

ROOT = Path(__file__).resolve().parent
FIT = ROOT / 'galhyeon-span-fit.json'
PARTS = ('P6_Right_Column', 'P6_Left_Column', 'P7_Right_Column', 'P7_Left_Column')
ORIGIN = np.array([198450.0, 534750.0])


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def require(value, msg):
    if not value:
        raise ValueError(msg)


def close(value, expected, msg, atol=0.00011):
    require(np.allclose(value, expected, rtol=0, atol=atol), msg)


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def rounded(a):
    return np.round(a, 5).tolist()


def wrap(angles):
    return (angles + 180) % 360 - 180


def reproduce(fit):
    for name, sha in fit['inputs'].items():
        path = (ROOT / 'generated' if name == 'terrain.json' else ROOT) / name
        require(digest(path) == sha, 'Source revision changed: ' + name)
    require(
        not fit['applied'] and fit['crs'] == 'EPSG:5186' and fit['datumM'] == 55,
        'Expected isolated map fit',
    )
    close(fit['origin'], ORIGIN, 'Map origin')
    require(json.loads(json.dumps(galhyeon_span.solution())) == fit, 'Stored reconstruction is stale')
    ref = load(ROOT / 'galhyeon-viewpoints.json')
    junction = next(x for x in ref['junctions'] if x['id'] == 'J104')
    cameras = {r['panoId']: r for r in junction['kakao']}
    observations = {r['panoId']: r for r in ref['observedKakao'] if r['junction'] == 'J104'}
    close(junction['xy'], fit['J104XY'], 'J104 crossing')
    sample = fit['sample']
    require(
        sample['columns'] == ['P6-R', 'P6-L', 'P7-R', 'P7-L']
        and sample['viewport'] == [1280, 720]
        and sample['tilt'] == sample['zoom'] == 0,
        'View conventions',
    )
    f = sample['fittedFocalPx']

    def angle(pan, x):
        return np.asarray(pan) + np.degrees(np.arctan((np.asarray(x) - 640) / f))

    positions = {}
    bearings = {}
    rotation = []
    for key, (raw, pan, columns, other) in sample['correspondences'].items():
        pos = np.array(cameras[key]['redirectXY'])
        close(pos, np.array(raw) * 0.4 + [0, 100000], key + ' redirect')
        positions[key] = pos
        angles = {v['pan'] for v in observations[key]['views'] if v['tilt'] == 0}
        require({pan, *[v[0] for v in other]} <= angles, key + ' missing viewpoint')
        a = angle(pan, columns)
        b = angle(*np.transpose(other))
        diff = wrap(b - a)
        rotation.extend(diff)
        bearings[key] = a + 0.5 * diff
    close(np.sqrt(np.mean(np.square(rotation))), sample['rotationRmsDeg'], 'rotation residual')

    # Solve perpendicular line equations rather than the original ray-depth system.
    def triangulate(keys):
        angles = np.deg2rad(np.array([bearings[k] for k in keys]))
        rows = np.stack([np.cos(angles), -np.sin(angles)], axis=-1)
        rhs = np.sum(rows * np.asarray([positions[k] for k in keys])[:, None, :], axis=-1)
        return np.array([np.linalg.lstsq(rows[:, i], rhs[:, i], rcond=None)[0] for i in range(4)])

    training = list(positions)
    raw = triangulate(training)
    close(raw, fit['rawPierXY'], 'Independent sight intersection')
    ctr = raw.mean(axis=0)
    dy = raw[2:].mean(axis=0) - raw[:2].mean(axis=0)
    span = np.linalg.norm(dy)
    forward = dy / span
    right = forward[::-1] * [1, -1]
    across = raw[::2].mean(axis=0) - raw[1::2].mean(axis=0)
    skew = (across @ forward) / (across @ right)
    register = load(ROOT / 'galhyeon-viaduct-sources.json')['bridgeRegister']['commonRecord']
    require(
        register['facilityNo'] == '715366' and register['widthM'] == fit['widthM'] == 31.8,
        'Bridge identity',
    )
    close(span, fit['rawSpanM'], 'Raw span', 0.00051)
    close(min(span, register['maxSpanM']), fit['spanM'], 'Registry span cap')
    close(ctr, fit['centreXY'], 'Centre')
    close(ctr - ORIGIN, fit['localCentre'], 'Local centre')
    close([forward, right], [fit['axisY'], fit['axisX']], 'Bridge axes')
    close(skew, fit['skew'], 'Skew', 0.000001)
    centres = np.array(
        [
            ctr + right * x + forward * (y + skew * x)
            for y in (-fit['spanM'] / 2, fit['spanM'] / 2)
            for x in reversed(fit['xs'])
        ]
    )
    close(centres, fit['estimatedPierXY'], 'Constrained centres')
    lower = fit['lowerHeightFit']
    held = sample['checkView']
    pos = np.asarray(cameras[held['panoid']]['redirectXY'])
    close(pos, held['xy'], 'Check view location')
    positions[held['panoid']] = pos
    bearings[held['panoid']] = angle(held['pan'], held['columns'])
    px = np.asarray(lower['pixels'])
    base = np.asarray(cameras[lower['panoid']]['redirectXY'])
    positions[lower['panoid']] = base
    bearings[lower['panoid']] = angle(px[:, 3], px[:, 0])
    require(len(positions) == 4, 'Independent camera count')

    def residual(points, key):
        v = points - positions[key]
        return wrap(np.degrees(np.arctan2(v[:, 0], v[:, 1])) - bearings[key])

    errors = {}
    for key, position in positions.items():
        err = residual(centres, key)
        loo = triangulate([k for k in positions if k != key])
        errors[key] = {
            'role': 'fit' if key in training else 'heightView' if key == lower['panoid'] else 'heldOut',
            'xy': position.tolist(),
            'bearingDifferenceDeg': rounded(err),
            'rmsDeg': round(float(np.sqrt(np.mean(err**2))), 5),
            'independentThreeViewDifferenceDeg': rounded(residual(loo, key)),
            'lateralMissM': rounded(
                np.linalg.norm(centres - position, axis=1) * np.sin(np.radians(err))
            ),
        }
    close(residual(centres, held['panoid']), sample['checkBearingDifferenceDeg'], 'Check view errors')
    require(max(abs(residual(centres, held['panoid']))) < 5, 'Independent check exceeded fit tolerance')
    yaw = np.radians(px[:, 3])
    depths = np.sum((centres - base) * np.stack((np.sin(yaw), np.cos(yaw)), axis=1), axis=1)
    lengths = (px[:, 2] - px[:, 1]) * depths / f
    close(lengths, lower['apparentShaftM'], 'Shaft height projections')
    levels = np.array(fit['groundZ']) + lengths + lower['assumedCapToDeckM']
    close(levels, lower['inferredCrownZ'], 'Crown estimates')
    close(np.median(levels), lower['modelCrownZ'], 'Median estimate', 0.0051)
    return (
        centres - ORIGIN,
        np.stack([right, forward]),
        {
            'matchedInputHashes': True,
            'focalPx': f,
            'rotationRmsDeg': sample['rotationRmsDeg'],
            'observationOrder': sample['columns'],
            'byPano': errors,
            'rawToFittedShiftM': rounded(np.linalg.norm(centres - raw, axis=1)),
            'estimatedSpanBeforeCapM': round(float(span), 5),
            'headingDifferenceDeg': round(
                math.degrees(math.atan2(*forward)) - junction['highwayTangent'], 5
            ),
            'crownSpreadM': round(float(np.ptp(levels)), 5),
            'note': '각 촬영점의 수평 회전은 하나의 시선으로 합쳤다. 네 기둥의 순서는 P6 우·좌, P7 우·좌다. 교차 대조는 한 점을 빼고 다른 세 점에서 구한 직선 최소제곱이다. 촬영 높이와 경사, 가림은 보정하지 않았다.',
        },
    )


def grid_height(grid, p):
    u = (p - grid['origin']) / grid['step']
    i, j = np.floor(u).astype(int).T
    x, y = (u - np.floor(u)).T
    g = np.asarray(grid['grid'])
    return (
        (1 - np.maximum(x, y)) * g[j, i]
        + np.minimum(x, y) * g[j + 1, i + 1]
        + np.maximum(x - y, 0) * g[j, i + 1]
        + np.maximum(y - x, 0) * g[j + 1, i]
    )


class Site:
    def __init__(self, centre):
        self.terrain = load(ROOT / 'generated/terrain.json')
        self.masks = {}
        patches = []
        for name, (pts, indices) in self.terrain['layers'].items():
            if name.startswith('Highway_') or not indices:
                continue
            tris = np.asarray(pts, dtype=float)[indices]
            near = (
                (tris[:, :, :2].min(axis=1) <= centre + 105)
                & (tris[:, :, :2].max(axis=1) >= centre - 105)
            ).all(axis=1)
            t = tris[near]
            if not len(t):
                continue
            patches.append(t)
            if name in ('Roads', 'RoadWidths', 'Road_Paving', 'Width_Paving', 'Garden_Walk'):
                self.masks[name] = sh.union_all(sh.polygons(t[:, :, :2]))
        t = np.concatenate(patches)
        polygons = sh.polygons(t[:, :, :2])
        keep = sh.area(polygons) > 1.0e-9
        self.tri = t[keep]
        self.index = sh.STRtree(polygons[keep])
        meshes = load(ROOT / 'generated/meshes.json')
        buildings = [polygon(m) for m in meshes if m['name'].startswith('B_')]
        require(len(buildings) == 435, 'Expected all municipal outlines')
        self.masks['buildings'] = sh.union_all(buildings)
        for name in ('RDL_RDAR_AS', 'RDL_SWAR_AS'):
            self.masks[name] = translate(sh.union_all([g for _, g in records(15129912, name)]), *-ORIGIN)
        self.masks['mapRoad'] = sh.union_all(
            [self.masks[n] for n in ('Roads', 'RoadWidths') if n in self.masks]
        )

    def heights(self, xy):
        q, i = self.index.query(sh.points(xy), predicate='intersects')
        t = self.tri[i]
        d = t[:, 1:] - t[:, :1]
        w = np.linalg.solve(d[:, :, :2].transpose(0, 2, 1), (xy[q] - t[:, 0, :2])[..., None])[..., 0]
        values = t[:, 0, 2] + np.sum(w * d[:, :, 2], axis=1)
        z = np.full(len(xy), -np.inf)
        np.maximum.at(z, q, values)
        require(np.isfinite(z).all(), 'Missing terrain triangle')
        return z

    def footprint(self, outline):
        result = {}
        for name, mask in self.masks.items():
            result[name] = {
                'gapM': round(float(outline.distance(mask)), 5),
                'overlapM2': round(float(outline.intersection(mask).area), 5),
            }
        for name in ('buildings', 'mapRoad', 'RDL_RDAR_AS'):
            require(outline.disjoint(self.masks[name]), 'Column overlaps ' + name)
        return result


def placement(fit, pts, axes, site):
    g = grid_height(site.terrain, pts)
    close(g, fit['groundZ'], 'Pier ground')
    visible = site.heights(pts)
    require(np.max(abs(visible - g)) < 0.20, 'Check visible levels against grid')
    r = fit['radiusAssumedM']
    report = []
    for i, p in enumerate(pts):
        ring = sh.Point(p).buffer(r, quad_segs=64)
        road = sh.Point(p).distance(site.masks['Roads']) - r
        close(road, fit['clearanceToRoadsM'][i], 'Road distance', 0.00051)
        z = site.heights(sh.get_coordinates(ring))
        report.append(
            {
                'part': PARTS[i],
                'localXY': rounded(p),
                'groundZ': round(float(g[i]), 5),
                'ringZ': rounded([z.min(), z.max()]),
                'surfaceZ': round(float(visible[i]), 5),
                'layers': site.footprint(ring),
            }
        )
    xs = np.repeat([-13.05, -7.85, -2.65, 2.65, 7.85, 13.05], 131)
    ys = np.tile(np.linspace(-fit['spanM'] / 2, fit['spanM'] / 2, 131), 6)
    samples = pts.mean(axis=0) + np.column_stack([xs, ys + xs * fit['skew']]) @ axes
    lowest = fit['lowerHeightFit']['modelCrownZ'] - 2.242
    gap = lowest - max(grid_height(site.terrain, samples))
    close(gap, fit['lowerHeightFit']['lowestSampledGirderToTerrainM'], 'Grid clearance', 0.00051)
    z = site.heights(samples)
    inside = sh.contains_xy(site.masks['mapRoad'], samples[:, 0], samples[:, 1])
    require(np.any(inside) and lowest > max(z), 'Missing crossing or girder-ground conflict')
    return {
        'piers': report,
        'gridClearanceM': round(float(gap), 5),
        'count': len(z),
        'surfaceClearanceM': round(float(lowest - max(z)), 5),
        'roadSamples': int(np.sum(inside)),
        'conservativeRoadGapM': round(float(lowest - max(z[inside])), 5),
        'note': '지형 삼각망의 최고 표면을 사용했다. 기존 평면 덮개 Highway_Cover와 Highway_Alu는 제외했다. 차도와 보도, 조경 보행면을 별도로 비교했다.',
    }


def enu_matrix(node):
    """Conjugate a glTF node transform because read_glb already maps XYZ to X,-Z,Y."""
    if 'matrix' in node:
        require(not {'rotation', 'translation', 'scale'}.intersection(node), 'Ambiguous glTF transform')
        transform = np.asarray(node['matrix'], dtype=float).reshape(4, 4).T
    else:
        transform = np.eye(4)
        x, y, z, w = node.get('rotation', [0, 0, 0, 1])
        close(x * x + y * y + z * z + w * w, 1.0, 'Unit quaternion', 1e-5)
        rotation = np.array(
            [
                [1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)],
            ]
        )
        transform[:3, :3] = rotation @ np.diag(node.get('scale', [1, 1, 1]))
        transform[:3, 3] = node.get('translation', [0, 0, 0])
    c = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]])
    t = c @ transform @ c.T
    require(np.isfinite(t).all(), 'Nonfinite transform')
    close(t[3], [0, 0, 0, 1], 'Affine node')
    close(t[:3, :3].T @ t[:3, :3], np.eye(3), 'Expected unscaled metre geometry', 1e-5)
    close(np.linalg.det(t[:3, :3]), 1.0, 'No mirrored nodes', 1e-5)
    return t


def read_span(path):
    from test_galhyeon_section import read_glb

    doc, data = read_glb(path.read_bytes())
    groups = defaultdict(list)
    counts = defaultdict(int)
    for node in doc['nodes']:
        props = node.get('extras', {})
        category = props.get('category')
        require(
            props.get('spanId') == 'J104-P6-P7'
            and not props.get('buildingId')
            and category in ('Deck', 'Pier', 'Girders'),
            f'Unexpected asset: {node.get("name")}',
        )
        require(props.get('estimate') is True and props.get('notNavigable') is True, 'Trial flags')
        part, finish = props['part'], props['finish']
        matrix = enu_matrix(node)
        for primitive in doc['meshes'][node['mesh']]['primitives']:
            require(primitive.get('mode', 4) == 4, 'Expected triangles')
            attrs = primitive['attributes']
            xyz = data(attrs['POSITION'], True) @ matrix[:3, :3].T + matrix[:3, 3]
            normals = data(attrs['NORMAL'], True) @ matrix[:3, :3].T
            require(xyz.shape == normals.shape, 'Normal count')
            close(np.linalg.norm(normals, axis=1), 1.0, 'Non-unit normals', 0.002)
            ix = data(primitive['indices'], False)
            require(ix.max() < len(xyz), 'Invalid vertex reference')
            tri = xyz[ix]
            n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
            require((np.linalg.norm(n, axis=1) > 1.0e-10).all(), 'Degenerate triangle: ' + part)
            require(
                (np.einsum('ij,ij->i', n, normals[ix].mean(axis=1)) > 0).all(),
                'Normal/winding mismatch: ' + part,
            )
            groups[category, part, finish].append(xyz)
            counts[category] += len(tri)
    require(set(counts) == {'Deck', 'Pier', 'Girders'}, 'Missing span layers')
    return {k: np.concatenate(v) for k, v in groups.items()}, dict(counts), len(doc['nodes'])


def verify_glb(path, fit, pts, axes, site):
    groups, counts, nodes = read_span(path)
    metadata = path.parent / 'metadata.json'
    if metadata.is_file() and path.name == 'J104-span.glb':
        record = load(metadata)
        require(
            record['fit'] == fit and record['estimate'] and record['approved'] is False,
            'Wrong trial snapshot or release state',
        )
        require(record['outputs'][path.name] == digest(path), 'Archive output checksum')
        require(
            record['partCount'] == nodes and record['triangles'] == sum(counts.values()),
            'Archive counts',
        )
    centre = np.asarray(fit['localCentre'])
    skew = fit['skew']
    top = fit['lowerHeightFit']['modelCrownZ']
    # Read the rounded axes used by the generator, independently checked above.
    used = np.array([fit['axisX'], fit['axisY']])
    used /= np.linalg.norm(used, axis=1)[:, None]
    close(used, axes, 'Exported axes')

    def local(v):
        xy = (v[:, :2] - centre) @ used.T
        xy[:, 1] -= xy[:, 0] * skew
        return np.column_stack([xy, v[:, 2]])

    def vertices(cat, part, finish=None):
        rows = [
            v for (c, p, m), v in groups.items() if (cat, part) == (c, p) and (not finish or m == finish)
        ]
        require(rows, f'Missing {cat} {part} {finish}')
        return np.concatenate(rows)

    piers = []
    for idx, name in enumerate(PARTS):
        v = vertices('Pier', name, 'Cast')
        low, high = v[:, 2].min(), v[:, 2].max()
        ring = v[np.abs(v[:, 2] - low) < 0.0001, :2]
        centre_xy = (ring.min(axis=0) + ring.max(axis=0)) / 2
        close(centre_xy, pts[idx], name + ' position', 0.004)
        close(np.linalg.norm(ring - centre_xy, axis=1), fit['radiusAssumedM'], name + ' radius', 0.001)
        close(low, fit['groundZ'][idx] - 0.25, name + ' 25 cm embedment', 0.002)
        close(high, top - fit['lowerHeightFit']['assumedCapToDeckM'], name + ' soffit', 0.002)
        outline = sh.convex_hull(sh.multipoints(ring))
        require(len(outline.exterior.coords) >= 33, 'Shaft polygon is too coarse')
        ground = site.heights(sh.get_coordinates(outline))
        require(ground.min() > low, name + ' floating above actual surface')
        cap = vertices('Pier', name.replace('_Column', '_Cap'), 'Cap')
        close(cap[:, 2].min(), high, name + ' cap contact', 0.002)
        piers.append(
            {
                'part': name,
                'localXY': rounded(centre_xy),
                'radialErrorM': round(float(np.linalg.norm(centre_xy - pts[idx])), 6),
                'bottomZ': round(float(low), 5),
                'topZ': round(float(high), 5),
                'rimEmbeddedM': rounded([ground.min() - low, ground.max() - low]),
                'footprintM2': round(float(outline.area), 5),
                'layers': site.footprint(outline),
            }
        )
    asphalt = local(
        np.concatenate([vertices('Deck', side + '_Pavement') for side in ('Anyang', 'Seongnam')])
    )
    close(asphalt[:, 2].max(), top, 'Deck crown level', 0.002)
    half = fit['spanM'] / 2
    close([asphalt[:, 1].min(), asphalt[:, 1].max()], [-half, half], 'Station bounds', 0.005)
    edge = local(np.concatenate([vertices('Deck', side + '_Coping') for side in ('Anyang', 'Seongnam')]))
    close(
        [edge[:, 0].min(), edge[:, 0].max()],
        [-fit['widthM'] / 2, fit['widthM'] / 2],
        'Outer coping width',
        0.005,
    )
    girders = []
    for side, sign in (('Anyang', -1), ('Seongnam', 1)):
        for idx, distance in enumerate((2.65, 7.85, 13.05), 1):
            name = 'GH_Box_' + side + str(idx)
            panel = local(vertices('Girders', name, 'Flange'))
            x = (panel[:, 0].min() + panel[:, 0].max()) / 2
            low = panel[:, 2].min()
            close(x, sign * distance, name + ' axis', 0.003)
            close(low, top - 2.0 - 0.02 * (distance - 0.95), name + ' underside', 0.003)
            close(
                [panel[:, 1].min(), panel[:, 1].max()],
                [-half + 0.06, half - 0.06],
                name + ' length',
                0.004,
            )
            for pier in ('P6', 'P7'):
                bearing = pier + ('_Right' if sign > 0 else '_Left') + '_Bearing' + str(idx)
                seat = local(vertices('Pier', bearing, 'Steel'))
                close(seat[:, 2].max(), low, bearing + ' contact', 0.002)
                close((seat[:, 0].min() + seat[:, 0].max()) / 2, x, bearing + ' axis', 0.003)
            y = np.linspace(-half + 0.06, half - 0.06, 131)
            line = centre + np.column_stack([np.full_like(y, x), y + skew * x]) @ used
            terrain = site.heights(line)
            on_road = sh.contains_xy(site.masks['mapRoad'], line[:, 0], line[:, 1])
            require(on_road.any() and low > terrain.max(), name + ' road crossing')
            girders.append(
                {
                    'part': name,
                    'xM': round(float(x), 5),
                    'undersideZ': round(float(low), 5),
                    'sampledRoadGapM': round(float(low - terrain[on_road].max()), 5),
                }
            )
    xyz = np.concatenate(list(groups.values()))
    shape = sh.convex_hull(sh.multipoints(xyz[:, :2]))
    require(shape.disjoint(site.masks['buildings']), 'Structure overlaps a building')
    return {
        'sha256': digest(path),
        'nodes': nodes,
        'triangles': counts,
        'boundsENU': rounded([xyz.min(axis=0), xyz.max(axis=0)]),
        'buildingPlanGapM': round(float(shape.distance(site.masks['buildings'])), 5),
        'piers': piers,
        'girders': girders,
    }


def verify(glb=None):
    fit = load(FIT)
    centres, axes, angles = reproduce(fit)
    site = Site(centres.mean(axis=0))
    ground = placement(fit, centres, axes, site)
    mesh = verify_glb(glb, fit, centres, axes, site) if glb else None
    conflicts = [row['part'] for row in ground['piers'] if row['layers']['Garden_Walk']['overlapM2'] > 0]
    return {
        'fitSHA256': digest(FIT),
        'fitChecked': True,
        'glbChecked': glb is not None,
        'approved': False,
        'coordinateSystem': 'EPSG:5186 ENU m, origin 198450 534750 55',
        'angles': angles,
        'ground': ground,
        'glb': mesh,
        'baselineGardenWalkConflicts': conflicts,
        'limitations': [
            '한 경간의 독립 추정 모형만 대조했다. 지도 이관과 승인, 보행 연결 검증은 포함하지 않는다.',
            'P6 왼쪽 기둥은 기존 지도 조경 보행면과 겹친다. 검토 사본에서 잘라낸 면과 보행 격자는 별도로 대조해야 한다.',
            '높이 추정은 조서상 교고 7m와 충돌한다. 지표와 거더의 차이는 모형의 표본값이며 실측 통과 높이가 아니다.',
            '화면 중심 640px, 수평 시점과 핀홀 투영을 가정했다. P6 발은 공사 가림이 있으며 투영 오차가 기둥과 보도 사이 여유보다 클 수 있다.',
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--glb', type=Path, help='Optional isolated J104-span.glb')
    parser.add_argument('--report', type=Path, help='Optional JSON output')
    args = parser.parse_args()
    result = verify(args.glb)
    if args.report:
        args.report.write_text(
            json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2) + '\n', encoding='utf-8'
        )
    print(
        json.dumps(
            {
                'fitChecked': True,
                'glbChecked': result['glbChecked'],
                'approved': False,
                'roadSamples': result['ground']['roadSamples'],
                'baselineGardenWalkConflicts': result['baselineGardenWalkConflicts'],
                'warnings': result['limitations'],
            },
            ensure_ascii=False,
        )
    )


if __name__ == '__main__':
    main()
