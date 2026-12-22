"""Detached *left* bank study, A2 facing Seongnam. Never edits the terrain.

build(rows) accepts the A2 approach sections with crownZ in local metres.
From packages/gis run .venv/bin/python -B galhyeon_east_bank.py --check
or --write to replace just the evidence record. All inputs are local.
"""

import argparse
import ast
import itertools
import json
import math
from collections import Counter

import numpy as np
import shapely as sh
from shapely.affinity import translate

from galhyeon_abutment import clean
from galhyeon_grade import crown_z
from planting_audit import assets, read_glb
from road_audit import records
from test_galhyeon_span import ORIGIN, ROOT, Site, close, digest, load, require
from walk import polygon

REPORT = ROOT / 'galhyeon-east-bank-review.json'
JOINT = ROOT / 'galhyeon-abutment-review.json'
AXIS = ROOT / 'galhyeon-approach-review.json'
WALL = ROOT.parents[1] / 'apps/blender/galhyeon_a2_wall.py'
GROUND = ROOT / 'generated/terrain.json'
LIMIT = 25.0
COURSES = 20
SETBACK = 0.78
FINISH = {
    'BankJoint': (0.175, 0.179, 0.173, 0, 0.91),
    'BankStone': (0.416, 0.407, 0.371, 0, 0.92),
    'BankPale': (0.524, 0.517, 0.469, 0, 0.88),
    'BankCool': (0.379, 0.388, 0.382, 0, 0.93),
    'BankSoil': (0.236, 0.191, 0.123, 0, 0.97),
    'BankGrass': (0.152, 0.209, 0.076, 0, 0.98),
    'BankMoss': (0.112, 0.164, 0.066, 0, 0.98),
}

PALETTE = {k: v[:3] for k, v in FINISH.items()}
ANGLE_LIMIT = 70.0  # Review cut only. Not a design criterion or a site measurement.


def upstream(name):
    # Read the frozen numeric interfaces, without importing a scene generator.
    for node in ast.parse(WALL.read_text(encoding='utf-8')).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], 'id', '') == name:
            return ast.literal_eval(node.value)
    raise ValueError('Missing upstream constant ' + name)


class Context:
    heights = Site.heights

    def __init__(self, rows):
        self.joint = load(JOINT)
        self.params = upstream('PARAMETERS')
        require(self.params['courses'] == 9 and self.params['leftEndX'] == -15.57, 'Check A2 join')
        self.a = self.joint['candidate']
        self.base = np.array(self.a['centre'])
        self.basis = np.array([self.a['across'], self.a['along']]).T
        self.z = self.a['crownZ']
        self.rows = [r for r in rows if r['distanceM'] <= LIMIT + 1e-6]
        require(len(self.rows) >= 2 and self.rows[0]['distanceM'] == 0, 'Missing A2 outward rows')
        for k in ('centre', 'along', 'across', 'crownZ'):
            close(self.rows[0][k], self.a[k], 'Incorrect A2 ' + k)
        last = -1
        for r in self.rows:
            require(r['distanceM'] > last and r['distanceM'] - last <= 5.001, 'Section gaps or reorder')
            last = r['distanceM']
            close(np.array(r['centre']) - r['leftM'] * np.array(r['across']), r['left'], 'Left hand')
            require(14 < r['leftM'] < 21 and abs(r['crownZ'] - self.z) < 2, 'Check A2 plan or grade')
        self.terrain = load(GROUND)
        require(
            self.terrain['meta']['datumM'] == 55 and self.terrain['meta']['estimated'],
            'Incorrect vertical frame',
        )
        v, f = self.terrain['layers']['Ground']
        tris = np.asarray(v, dtype=np.float32)[f].astype(float)
        near = np.linalg.norm(tris[:, :, :2] - self.base, axis=2).min(1) < 120.0
        self.tri = tris[near]
        self.polys = sh.polygons(self.tri[:, :, :2])
        self.index = sh.STRtree(self.polys)
        self.parcels = {}
        self.road = {}
        self.masks = {}
        window = sh.Point(self.base + ORIGIN).buffer(130.0)
        for key in ('LP_PA_BBND', 'RDL_RDAR_AS', 'RDL_SWAR_AS', 'RDL_MDST_AS'):
            parts = []
            for rec, g in records(15144894 if key == 'LP_PA_BBND' else 15129912, key):
                if g.disjoint(window):
                    continue
                p = translate(g, *-ORIGIN)
                if key == 'LP_PA_BBND':
                    self.parcels[rec.PNU] = (rec.JIBUN, p)
                elif key == 'RDL_RDAR_AS':
                    self.road[str(rec.FTR_IDN)] = p
                parts.append(p)
            if key != 'LP_PA_BBND':
                self.masks[key] = sh.union_all(parts)
        self.masks['channelLots'] = sh.union_all(
            [p for label, p in self.parcels.values() if label.endswith(('구', '천'))]
        )
        self.reserve = sh.union_all(list(self.masks.values())).buffer(SETBACK)
        self.sheet = sh.union_all(
            [
                p
                for label, p in self.parcels.values()
                if label
                in {
                    '244도',
                    '244-2도',
                    '243-3도',
                    '243-5도',
                    '615도',
                    '615-2도',
                    '615-8도',
                    '226-7도',
                    '229-1전',
                    '229-5도',
                }
            ]
        )
        self.safe = self.sheet.buffer(-0.45).difference(self.reserve)
        self.sections = []
        self.parts = {}

    def point(self, x, y):
        return self.base + self.basis @ [x, y]

    def ground(self, xy):
        return float(self.heights(np.array([xy]))[0])

    def span(self, p, vector, region):
        line = sh.LineString([p, p + vector * 40])
        # Only the contiguous interval from the crest is usable.
        return max(
            (
                r.length
                for r in sh.get_parts(line.intersection(region))
                if r.distance(sh.Point(p)) < 1.0e-5
            ),
            default=0.0,
        )

    def mesh(self, name, mat, points, faces):
        name = 'A2_' + name
        key = (name, mat)
        batch = self.parts.setdefault(
            key, {'name': name + '_' + mat, 'material': mat, 'vertices': [], 'faces': []}
        )
        offset = len(batch['vertices'])
        batch['vertices'].extend(np.asarray(points, float).tolist())
        batch['faces'].extend((np.asarray(faces, dtype=int) + offset).tolist())


def solid(ctx, name, mat, top, base, faces):
    """Two corresponding triangulated sheets and only their perimeter."""
    edges = {}
    n = len(top)
    out = list(faces)
    for i, j, k in faces:
        out.append((k + n, j + n, i + n))
        for a, b in ((i, j), (j, k), (k, i)):
            if (b, a) in edges:
                del edges[b, a]
            else:
                edges[a, b] = True
    for a, b in edges:
        out.extend([(a, a + n, b + n), (a, b + n, b)])
    ctx.mesh(name, mat, np.vstack((top, base)), out)


def masonry(ctx):
    """Complete the visible grey pattern only. Preserve all nine existing rows."""
    prm = ctx.params
    y = prm['faceY']
    pitch, rise = prm['blockPitch'], prm['courseHeight']
    bottom = min(z for _, z in prm['terraces']) - prm['capDepth'] - COURSES * rise - 0.105

    def block(mat, x1, x2, high, low, rear, front, bevel):
        # Front faces the oncoming observer in the original skewed A2 frame.
        def corners(d, b):
            return [
                [*ctx.point(x, d), ctx.z + z]
                for x, z in (
                    (x1 + b, low + b),
                    (x2 - b, low + b),
                    (x2 - b, high - b),
                    (x1 + b, high - b),
                )
            ]

        solid(ctx, 'LowerFacing', mat, corners(front, bevel), corners(rear, 0), [(0, 1, 2), (0, 2, 3)])

    a = prm['leftEndX']
    for count, cap in prm['terraces']:
        b = a + count * pitch
        high = cap - prm['capDepth']
        block('BankJoint', a, b, high - prm['courses'] * rise, bottom, y + prm['faceDepth'], y, 0)
        for j in range(prm['courses'], COURSES):
            z = high - j * rise
            for i in range(count + j % 2):
                x = a + pitch * (i - 0.5 * (j % 2))
                mat = (
                    'BankStone',
                    'BankPale',
                    'BankCool',
                    'BankStone',
                    'BankCool',
                    'BankStone',
                    'BankPale',
                )[(i * 3 + j * 2) % 7]
                block(
                    mat,
                    max(x, a) + 0.018,
                    min(x + pitch, b) - 0.018,
                    z - 0.005,
                    z - rise + 0.005,
                    y + 0.014,
                    y - 0.022,
                    0.009,
                )
        block(
            'BankCool',
            a + 0.003,
            b - 0.003,
            high - COURSES * rise - 0.006,
            bottom,
            y + 0.012,
            y - 0.026,
            0.006,
        )
        a = b
    require(a < 0, 'Unobserved half')
    return a, bottom


def section(ctx, row):
    # Lateral lines use the actual plan vector including r1 skew. Never widen
    # towards RDL_RDAR_AS just to reach the estimated Ground.
    t = row['leftM']
    pos = np.array(row['left'])
    outward = -np.array(row['across'])
    outward /= np.linalg.norm(outward)
    z = row['crownZ'] - 0.02 * max(0, t - 0.95) - 0.635
    available = ctx.span(pos, outward, ctx.safe)
    room = ctx.span(pos, outward, sh.Point(pos).buffer(42).difference(ctx.masks['RDL_RDAR_AS']))
    rise = z - ctx.ground(pos)
    run = min(0.88 * rise, available)
    require(run > 1.0, 'No clearance to model an A2 left bank')
    foot = pos + outward * run
    bottom = ctx.ground(foot)
    angle = math.degrees(math.atan2(z - bottom, run))
    d = row['distanceM']
    if d <= LIMIT:
        require(angle < ANGLE_LIMIT, 'Proposed bank too steep')
    ctx.sections.append(
        {
            'distanceM': d,
            'stationM': row['stationM'],
            'roadStationM': row['roadStationM'],
            'crest': [*pos, z],
            'groundAtCrestZ': z - rise,
            'possibleToe': [*foot, bottom],
            'leftM': t,
            'runM': run,
            'riseM': z - bottom,
            'fullInclinationDeg': angle,
            'contact': d <= LIMIT,
            'meshEnd': [*foot, bottom - 0.016] if d <= LIMIT else None,
            'roadGapOnRayM': room if room < 39.999 else None,
            'closestCityRoadM': ctx.masks['RDL_RDAR_AS'].distance(sh.Point(foot)),
            'lotAtCrest': [label for label, p in ctx.parcels.values() if p.covers(sh.Point(pos))],
            'lotAtToe': [label for label, p in ctx.parcels.values() if p.covers(sh.Point(foot))],
        }
    )
    return pos, z, foot


def profiles(ctx):
    stop, low = masonry(ctx)
    prm = ctx.params
    x = prm['leftEndX']
    y = prm['faceY']
    front = []
    for t in np.linspace(stop, x, 17):
        p = ctx.point(t, y + 0.045)
        outward = -ctx.basis[:, 1]
        available = ctx.span(p, outward, ctx.safe)
        run = min(available, 1.08 * (ctx.z + low - ctx.ground(p)))
        front.append((p, ctx.z + low, p + run * outward))
    ctx.front = [{'crest': [*p, z], 'toe': [*toe, ctx.ground(toe)]} for p, z, toe in front]
    # End the stone veneer, then turn the cheek round the visible left corner.
    # Three r1 interfaces identify the coping, lower and upper slope joints.
    cap = prm['terraces'][0][1]
    side = [section(ctx, row) for row in ctx.rows]
    corner = []
    for i, (dy, dz) in enumerate(
        (
            (y + 0.148, cap - 0.11),
            (y + 0.301, cap - 0.027),
            (prm['shelfFront'] + 0.112, prm['shelfTop'] - prm['shelfDepth'] + 0.016),
        )
    ):
        p = ctx.point(x - 0.003, dy)
        v = math.pi / 2 * (i + 1) / 4
        direction = -(math.cos(v) * ctx.basis[:, 1] + math.sin(v) * ctx.basis[:, 0])
        direction /= np.linalg.norm(direction)
        run = min(ctx.span(p, direction, ctx.safe), 0.92 * (ctx.z + dz - ctx.ground(p)))
        corner.append((p, ctx.z + dz, p + direction * run))
    return front + corner + side


def ribbon(ctx, sections):
    # Insert actual terrain triangle crossings along the toe. A straight chord
    # between samples alone can float above convex breaks in the TIN.
    courses = []
    for a, b in itertools.pairwise(sections):
        toe = sh.LineString([a[2], b[2]])
        fractions = [0.0]
        for idx in ctx.index.query(toe, predicate='intersects'):
            for p in sh.get_coordinates(toe.intersection(ctx.polys[idx])):
                f = toe.project(sh.Point(p), normalized=True)
                if 1.0e-4 < f < 0.9999:
                    fractions.append(f)
        fractions.extend(np.arange(1, math.ceil(toe.length)) / math.ceil(toe.length))
        last = -1
        for f in sorted(fractions):
            if f - last > 0.0001:
                courses.append(tuple((1 - f) * m + f * n for m, n in zip(a, b, strict=True)))
                last = f
    courses.append(sections[-1])
    context = []
    for _, _, q in courses:
        g = ctx.ground(q)
        context.append([*q, g])
    ctx.toe = context
    n = 12

    # Broad earth surface with restrained irregular green ribbons. No new tree
    # axes, access tracks, railing geometry or material copied from imagery.
    def vertex(i, j):
        p, z, q = courses[i]
        f = j / n
        foot = context[i][2] - 0.016
        x, y = p * (1 - f) + q * f
        wave = 0.065 * math.sin(math.pi * f) * math.sin(0.78 * x + 0.31 * y + 3 * f)
        return [x, y, z * (1 - f) + foot * f + wave]

    vertices = np.array([vertex(i, j) for i in range(len(courses)) for j in range(n + 1)])
    faces = []

    for i in range(len(courses) - 1):
        for j in range(n):
            a = i * (n + 1) + j
            b = a + n + 1
            pair = [(a, b, b + 1), (a, b + 1, a + 1)]
            faces.extend(pair)
    thickness = np.tile(np.linspace(0.122, 0.027, n + 1), len(courses))
    solid(ctx, 'Apron', 'BankSoil', vertices, vertices - thickness[:, None] * [0, 0, 1], faces)
    # Eroded turf edges, cut inside the sloping surface. Running courses,
    # not a new ground layer. Use the actual triangulation beneath the turf.
    for j0, j1, mat in ((1, 4, 'BankGrass'), (4, 6, 'BankMoss'), (6, 10, 'BankGrass')):
        top = []
        triangles = []
        for i, (_, _, q) in enumerate(courses):
            f = math.sin(0.4 * q[0] - 0.31 * q[1]) + 0.45 * math.sin(1.4 * q[0] + 0.84 * q[1])
            for j in range(j0, j1 + 1):
                a = i * (n + 1) + j
                v = vertices[a]
                if j == j0:
                    v = v + (0.09 + 0.045 * f) * (vertices[a + 1] - v)
                if j == j1:
                    v = v + (0.12 + 0.065 * f) * (vertices[a - 1] - v)
                if i and j != j0:
                    d = len(top)
                    a = d - (j1 - j0 + 1) - 1
                    triangles.extend(((a, d - 1, d), (a, d, a + 1)))
                top.append(v)
        top = np.array(top)
        # Set the back inside the soil skin to avoid daylight at shared corners.
        solid(ctx, 'ApronTurf', mat, top + [0, 0, 0.023], top - [0, 0, 0.021], triangles)


def model(rows):
    ctx = Context(rows)
    sections = profiles(ctx)
    ribbon(ctx, sections)
    return ctx


def build(rows):
    """Review-only city ENU triangle batches. Do not modify input sections."""
    return list(model(rows).parts.values())


def observations(ctx):
    # Only ground cameras with a separately legible corner enter the pair test.
    data = [
        (
            '1211808401',
            152,
            0,
            [507, 328, 3],
            None,
            '잔디와 만나는 회색 옹벽 끝, 아래는 차량과 풀에 가림',
        ),
        (
            '1211808405',
            139,
            0,
            [540, 303, 3],
            [542, 356, 6],
            '어두운 띠와 적갈색 마름모 두 곳, 아래는 풀과 난간에 가림',
        ),
        (
            '1211807974',
            191,
            0,
            [744, 305, 6],
            [744, 364, 7],
            '다른 방향에서 본 오른쪽 끝, 하단 풀과 펜스, 왼쪽 관목과 연속 회색 벽',
        ),
        ('1211807974', 181, 2, None, None, '벽 하부 낮은 풀, 목재형 난간과 하천길'),
        ('1211807885', 234, 0, None, None, '푸른 빗물받이 옆으로 이어지는 벽과 수풀'),
        ('1211807885', 226, 1, None, None, '벽 상부와 바깥쪽의 풀 덮인 경사'),
    ]
    f = ctx.joint['image']['focalPx']
    views = []
    sight = []
    for pid, pan, tilt, high, low, note in data:
        xy = np.asarray(ctx.joint['cameras'][pid]['xy'])
        url = f'https://map.kakao.com/?panoid={pid}&pan={pan}&tilt={tilt}&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW'
        v = {
            'panoId': pid,
            'date': '2026-06',
            'pan': pan,
            'tilt': tilt,
            'xy5186': xy,
            'url': url,
            'note': note,
        }
        if high:
            v.update(topPxYError=high, occludedLowerPxYError=low)
            angle = math.radians(pan) + math.atan((high[0] - 640) / f)
            sight.append((pid, xy - ORIGIN, np.array([math.sin(angle), math.cos(angle)]), pan, high[1]))
        views.append(v)
    pairs = []
    for a, b in itertools.combinations(sight, 2):
        m = np.column_stack((a[2], -b[2]))
        depths = np.linalg.solve(m, b[1] - a[1])
        xy = a[1] + depths[0] * a[2]
        levels = {}
        pixels = {}
        for pid, cam, _, pan, height in sight:
            t = math.radians(pan)
            dx = xy - cam
            depth = dx @ np.array([math.sin(t), math.cos(t)])
            pixels[pid] = 640 + f * (dx @ np.array([math.cos(t), -math.sin(t)])) / depth
            if pid in (a[0], b[0]):
                levels[pid] = (360 - height) * depth / f
        pairs.append(
            {
                'panoIds': [a[0], b[0]],
                'xy5186': xy + ORIGIN,
                'stationRelativeToA2': np.linalg.solve(ctx.basis, xy - ctx.base),
                'condition': np.linalg.cond(m),
                'relativeHeightsFromCameraM': levels,
                'predictedXPx': pixels,
                'used': False,
            }
        )
    return {
        'month': '2026-06',
        'image': ctx.joint['image'],
        'views': views,
        'pairTests': pairs,
        'note': '실화면 판독은 주 작업자가 수행했다. 좌표 순서는 A2 기준 가로·진행 거리, 픽셀은 x·y·y오차다. '
        '차량과 풀에 가린 하단은 지면점으로 볼 수 없다. 첫 두 시점은 교차각이 작고 상대 높이가 다르다. '
        '세 번째 시점은 반대편의 우측 끝으로 같은 모서리인지 알 수 없다. 세 점 모두 사면 측량에 쓰지 않았다.',
    }


def nearby(ctx):
    """All non-expressway terrain classes, fixtures and original map footprints."""
    out = dict(ctx.masks)
    extra = load(ROOT / 'generated/gardens.json')

    def mask(mesh):
        v, f = mesh
        if not f:
            return sh.Polygon()
        t = np.asarray(v, dtype=np.float32)[f][:, :, :2]
        bottom = np.min(t, axis=1)
        top = np.max(t, axis=1)
        near = ((bottom < ctx.base + 130.0) & (top > ctx.base - 130.0)).all(axis=1)
        p = sh.polygons(t[near])
        return sh.union_all(p[sh.area(p) > 1.0e-10])

    for name, mesh in ctx.terrain['layers'].items():
        if name != 'Ground' and not name.startswith('Highway_'):
            out[name] = mask(mesh)
    for name, mesh in extra['layers'].items():
        out['GardenSurface_' + name] = mask(extra['gardenSurface'] if name == 'Aqua' else mesh)
    buildings = [polygon(m) for m in load(ROOT / 'generated/meshes.json') if m['name'].startswith('B_')]
    require(len(buildings) == 435, 'Building set has changed')
    out['buildings'] = sh.union_all(buildings)
    street = load(ROOT / 'generated/street.json')
    for layer in ('trees', 'lamps'):
        out[layer] = sh.MultiPoint([r['xy'] for r in street[layer]]).buffer(0.25)
    out['signals'] = sh.MultiPoint([(p['x'], p['y']) for p in street['traffic']['sites']]).buffer(0.28)
    out['gardenTrees'] = sh.MultiPoint([p[:2] for p in extra['trees']]).buffer(1.5)
    walk = load(assets / 'walk.json')
    out['walkLanes'] = sh.union_all(
        [sh.LineString(np.reshape(x, (-1, 2))).buffer(0.355) for x in walk['lanes']]
    )
    for key in ('channels', 'walls'):
        out[key] = sh.union_all([sh.LineString(np.reshape(x, (-1, 2))) for x in walk[key]])
    for name, (_, points) in read_glb(assets / 'Gwacheon.glb').items():
        out[name] = sh.union_all(sh.convex_hull(sh.multipoints(points)))
    return out


def audit(ctx):
    groups = []
    ground_projection = None
    check = []
    for b in ctx.parts.values():
        vertices = np.array(b['vertices'], dtype='f').astype(float)
        faces = np.asarray(b['faces'])
        require(
            np.isfinite(vertices).all() and faces.min() == 0 and faces.max() == len(vertices) - 1,
            'Missing vertices',
        )
        edges = Counter((i, j) for a, b1, c in faces for i, j in ((a, b1), (b1, c), (c, a)))
        require(all(n == edges[j, i] == 1 for (i, j), n in edges.items()), 'Unclosed triangle group')
        t = vertices[faces]
        normal = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        area = 0.5 * np.linalg.norm(normal, axis=1)
        volume = (normal * (t[:, 0] - np.r_[ctx.base, ctx.z])).sum() / 6
        require(area.min() > 1.0e-8 and volume > 0, 'Degenerate triangle or reversed shell')
        masks = sh.polygons(t[:, :, :2])
        if b['material'] == 'BankSoil':
            upper = masks[: (len(ctx.toe) - 1) * 24]
            require(np.all(normal[: len(upper), 2] > 0), 'Folded bank')
            ground_projection = sh.union_all(upper)
            close(ground_projection.area, sh.area(upper).sum(), 'Folded top triangles')
        check.append(sh.union_all(masks[sh.area(masks) > 1.0e-8]))
        gaps = vertices[:, 2] - ctx.heights(vertices[:, :2])
        require(gaps.min() > -0.045, 'Unexpected terrain penetration')
        groups.append(
            {
                'name': b['name'],
                'material': b['material'],
                'vertices': len(vertices),
                'triangles': len(faces),
                'minAreaM2': area.min(),
                'closed': True,
                'volumeM3': volume,
                'minVertexGapM': gaps.min(),
            }
        )
    shape = sh.union_all(check)
    require(ground_projection.is_valid and shape.is_valid, 'Sheet self intersection')
    clearance = {}
    for name, p in nearby(ctx).items():
        require(shape.disjoint(p), 'Footprint overlap ' + name)
        clearance[name] = {'overlapM2': 0.0, 'gapM': None if p.is_empty else shape.distance(p)}
    lots = [
        {'pnu': pnu, 'label': label, 'areaM2': p.intersection(shape).area}
        for pnu, (label, p) in ctx.parcels.items()
        if p.intersection(shape).area > 0.0001
    ]
    # Each straight toe section has already been split at the exact TIN edges.
    # Sample within each piece to check for endpoint/interpolation mistakes.
    toe = np.asarray(ctx.toe)
    samples = np.concatenate([(1 - t) * toe[:-1] + t * toe[1:] for t in np.linspace(0, 1, 7)])
    err = samples[:, 2] - ctx.heights(samples[:, :2])
    require(max(abs(err)) < 0.0003, 'A2 toe left terrain')
    # Check the stored float mesh itself at each road and terrain interface.
    surface = np.asarray(ctx.parts[('A2_Apron', 'BankSoil')]['vertices'], dtype=np.float32).astype(float)
    end = surface[: len(toe) * 13].reshape(len(toe), 13, 3)
    sample_err = end[:, -1, 2] - ctx.heights(end[:, -1, :2]) + 0.016
    require(max(abs(sample_err)) < 0.0001, 'Mesh toe mismatch')
    top_discrepancy = max(np.linalg.norm(end[:, 0] - r['crest'], axis=1).min() for r in ctx.sections)
    require(top_discrepancy < 0.0001, 'Lost road underside contact')
    return {
        'groups': groups,
        'triangles': sum(g['triangles'] for g in groups),
        'projectedAreaM2': shape.area,
        'outsideSelectedParcelSetM2': shape.difference(ctx.sheet).area,
        'apronAreaM2': ground_projection.area,
        'clearances': clearance,
        'overlappedParcels': lots,
        'cityCarriageways': {
            k: v.distance(shape) for k, v in ctx.road.items() if v.distance(shape) < 50
        },
        'toePoints': len(toe),
        'toeSamples': len(samples),
        'toeInterpolationErrorM': max(abs(err)),
        'toeSinkM': 0.016,
        'float32ToeDepthErrorM': max(abs(sample_err)),
        'float32RoadEdgeErrorM': top_discrepancy,
        'backingSinkM': 0.043,
        'channelSetbackM': SETBACK,
        'frontAndSideToe': toe,
        'lookupRadiusM': 130,
        'buildingCount': 435,
    }


def report(rows):
    ctx = model(rows)
    inspection = audit(ctx)
    n = len(ctx.sections)
    for row in rows:
        if LIMIT < row['distanceM'] <= 35:
            section(ctx, row)
    held = ctx.sections[n:]
    ctx.sections = ctx.sections[:n]
    municipal = {key: ctx.joint['municipal'][key] for key in ('15144894', '15129912')}
    for code, m in municipal.items():
        require(digest(ROOT / 'source' / f'{code}.zip') == m['sha256'], 'Municipal source changed')
    old = []
    for t in (ctx.params['leftEndX'], -11.0, -7.0, -2.0):
        in_row = None
        pos = ctx.params['leftEndX']
        for count, top in ctx.params['terraces']:
            pos += count * ctx.params['blockPitch']
            if t <= pos:
                in_row = top
                break
        p = ctx.point(t, ctx.params['faceY'])
        z = ctx.z + in_row - ctx.params['capDepth'] - ctx.params['courses'] * ctx.params['courseHeight']
        old.append(
            {'rightM': t, 'xy': p, 'oldLowZ': z, 'groundZ': ctx.ground(p), 'gapM': z - ctx.ground(p)}
        )
    files = [
        WALL,
        GROUND,
        ROOT / 'source/terrain.json',
        ROOT / 'generated/meshes.json',
        ROOT / 'generated/gardens.json',
        ROOT / 'generated/street.json',
        assets / 'walk.json',
        assets / 'Gwacheon.glb',
        JOINT,
        ROOT / 'galhyeon-profile.json',
        ROOT / 'galhyeon_grade.py',
        AXIS,
    ]
    return clean(
        {
            'asOf': '2026-12-16',
            'estimate': True,
            'approved': False,
            'applied': False,
            'verifiedFoot': False,
            'notNavigable': True,
            'maxDistanceM': LIMIT,
            'held': '교대 이후 25m 단면에서 끝낸다. 그 너머 도로와 종단 연결, 차도 건너 사면 및 우측과 교대 내부를 보류한다.',
            'scope': '갈현고가교 A2 성남 방향 좌측. r1 원형 유지, 옹벽 회색 단과 녹지 사면 피복을 덧대는 독립 검토 후보.',
            'origin': ORIGIN,
            'datumM': 55,
            'crs': 'EPSG:5186',
            'centre': ctx.base,
            'along': ctx.a['along'],
            'across': ctx.a['across'],
            'inputs': {str(file.relative_to(ROOT.parents[1])): digest(file) for file in files},
            'municipal': municipal,
            'photo': upstream('PHOTO'),
            'roadview': observations(ctx),
            'terrain': ctx.terrain['meta'],
            'r1GroundGap': old,
            'courseEstimate': {
                'kept': 9,
                'added': COURSES - 9,
                'total': COURSES,
                'heightM': ctx.params['courseHeight'],
                'pitchM': ctx.params['blockPitch'],
            },
            'sections': ctx.sections,
            'heldSections': held,
            'frontProfiles': ctx.front,
            'checks': inspection,
            'finishes': FINISH,
            'evidence': [
                (
                    '과천시 2046-1 원본 오른쪽에는 계단식 두겁, 적갈색 가로띠와 마름모, 회색 블록의 엇갈린 홈, 앞쪽 검은 난간이 보인다. '
                    'x 약 2800에서 띠와 난간 사이 약 19~20줄로 읽었으며 맨 아래 열은 가렸다. 전체 단수는 확정할 수 없다.'
                ),
                '기존 9단과 적색 문양은 그대로 두고 실물과 비교할 총 20단까지 회색 하부만 연장했다. 모듈 치수, 색, 줄눈과 깊이는 r1 추정이다.',
                (
                    '지적 244도·244-2도·243-3도 등은 단면별 후보 사면의 바깥점 제한에 썼다. 단면 사이 보간으로 걸친 244-3도와 226-6도를 포함해 수평투영된 필지를 별도 집계했다. '
                    '시 차도와 610-18구 등 수로 필지는 진입 금지 범위다. 구 필지 전체를 물길로 취급하지 않았다.'
                ),
                (
                    '지표는 기존 30m 자료 기반 10m 격자 Ground 삼각망이다. 상판 및 실제 사면 표고를 구분하는 현황 측량 자료는 없다. '
                    '교량조서의 최대 높이 7m와 모형의 상판·지표 간격 역시 일치하지 않으므로 시각 검토 후보로만 쓴다.'
                ),
            ],
            'method': [
                (
                    'r1 교대 좌측 끝과 잔디, 둑의 경사와 도로변 수풀을 기준으로 전면과 북동쪽 비탈을 이어진 얇은 곡면으로 처리했다. '
                    '동남쪽 도로 단면의 좌측 끝을 사용하고 노면에서 0.635m 아래에 맞춘다. 중앙과 우측에 별도 성토나 뒷벽을 만들지 않았다.'
                ),
                (
                    'A2에서 25m까지의 좌측 단면만 접지했다. 30m와 35m는 시 차도면과의 여유를 빼면 경사가 70°를 넘는다. '
                    '70°는 사본에 과도한 급경사면을 추가하지 않기 위한 비교 기준이다. 설계 또는 안정성 판단값이 아니다.'
                ),
                (
                    '실제 흙사면 기울기와 보강재, 옹벽 하단 및 산책로와의 거리는 미상이다. 수평거리는 초기 고저차의 전면 1.08배·측면 0.88배 이내이며 '
                    '단면별 후보 지적 묶음에서 0.45m, 차도와 수로 필지에서 0.78m 이격해 줄였다. 이는 시각화용 선택이며 설계값이 아니다.'
                ),
                (
                    '사면 하단을 기존 Ground의 삼각형 경계마다 분할하고 꼭짓점 표고를 선형 보간했다. 검토용 피복 두께 0.122~0.027m, '
                    '하단 표면 0.016m와 뒤쪽 최대 0.043m의 미세한 겹침만 허용한다. 기존 지면과 지상 레이어는 편집하지 않았다.'
                ),
                (
                    '간섭은 전체 삼각형을 수평 투영해 검사했다. Highway_Cover와 Highway_Alu는 기존 평면 표현이어서 제외했다. '
                    'gapM이 null이면 주변 검사 범위에 해당 원소가 없다. 하부 보행 승인, 어두운 구간·식생 뒤 정밀 검증, 모델 이관은 별개다.'
                ),
            ],
        }
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--write', action='store_true')
    group.add_argument('--check', action='store_true')
    args = parser.parse_args()
    source = load(AXIS)
    require(source['estimate'] and not source['approved'], 'Unreviewed axis expected')
    rows = [dict(r, crownZ=crown_z('A2', r['distanceM'])) for r in source['axes']['A2']]
    result = report(rows)
    if args.write:
        REPORT.write_text(
            json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8'
        )
    else:
        require(load(REPORT) == result, 'A2 bank evidence has changed')
    print(
        'A2 left',
        len(result['sections']),
        'sections,',
        result['checks']['triangles'],
        'triangles, approval pending',
    )


if __name__ == '__main__':
    main()
