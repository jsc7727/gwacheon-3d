"""Gwacheon traffic survey. Local XY is east/north in metres, north bearing 0°.

uv run --locked signal_plan.py --audit /tmp/signals.json

A road-axis contact is a review candidate. Proximity alone cannot establish
a working signal, the type of head, a permitted turn or a controller link.
"""
import argparse
from itertools import combinations
import json
from math import atan2, cos, degrees, dist, radians, sin
from pathlib import Path

from pyproj import Transformer
import shapely as sh
from shapely.affinity import translate

ROOT = Path(__file__).resolve().parent
LL = Transformer.from_crs(5186, 4326, always_xy=True)
WM = Transformer.from_crs(5186, 3857, always_xy=True)
# Exclude the expressways from at-grade associations. Keep contacts for review.
SEPARATED = {1511, 1591}
KINDS = ('main', 'major', 'local', 'off', 'joint', 'grade')


def xy(point):
    return [round(point.x, 3), round(point.y, 3)]


def bearing(a, b):
    return round(degrees(atan2(b.x - a.x, b.y - a.y))) % 360


def links(point, origin):
    world = point.x + origin[0], point.y + origin[1]
    lon, lat = LL.transform(*world)
    x, y = WM.transform(*world)
    return dict(kakao=f'https://map.kakao.com/link/roadview/{lat:.8f},{lon:.8f}',
                naver=f'https://map.naver.com/p?c={x:.3f},{y:.3f},19,0,0,1,dh')


def contacts(first, second, roads, window):
    for hit in sh.get_parts(roads[first][2].intersection(roads[second][2])):
        if hit.geom_type == 'Point' and not hit.is_empty:
            yield hit, 0.
    # A T-junction may stop at the edge of the receiving road. Never join
    # artificial ends introduced by the clipping window.
    for source, target in ((first, second), (second, first)):
        _, width, line = roads[target]
        for end in roads[source][2].boundary.geoms:
            if window.boundary.distance(end) < .001:
                continue
            gap = end.distance(line)
            if gap <= max(3., width / 2 + .5):
                yield line.interpolate(line.project(end)), gap


def approaches(point, ids, roads, surface):
    arms = []
    for key in ids:
        name, width, line = roads[key]
        s = line.project(point)
        base = line.interpolate(s)
        for shift in (14., -14.):
            ahead = line.interpolate(max(0., s + shift))
            if ahead.distance(base) < 4.:
                continue
            pan = bearing(base, ahead)
            # Two named alignments sometimes share a single approach.
            if any(abs((a['pan'] - pan + 180) % 360 - 180) < 18 for a in arms):
                continue
            arms.append(dict(roadId=key, road=name, width=width, pan=pan,
                             onRoad=surface.covers(ahead)))
    return sorted(arms, key=lambda a: a['pan'])


def junctions(roads, surface, window, origin):
    clusters = []
    for i, j in combinations(roads, 2):
        for point, gap in contacts(i, j, roads, window):
            group = next((g for g in clusters if g[0][0].distance(point) < 9.), None)
            if group is None:
                group = []
                clusters.append(group)
            group.append((point, i, j, gap))
    rows = []
    for group in clusters:
        # Prefer a real intersection to projecting an endpoint onto a road.
        point, _, _, gap = min(group, key=lambda g: (g[3], -max(roads[i][1] for i in g[1:3])))
        ids = sorted({i for item in group for i in item[1:3]}, key=lambda i: (-roads[i][1], i))
        arms = approaches(point, ids, roads, surface)
        if SEPARATED.intersection(ids):
            kind = 'grade'
        elif 199 in ids:
            kind = 'main'
        elif len(arms) < 3:
            kind = 'joint'
        elif surface.distance(point) > 2.:
            kind = 'off'
        else:
            kind = 'major' if roads[ids[0]][1] >= 20. else 'local'
        rows.append(dict(xy=xy(point), roads=list(dict.fromkeys(roads[i][0] for i in ids)),
                         ids=ids, kind=kind, arms=arms, gapM=round(gap, 3),
                         mEdge=round(surface.distance(point), 2), signals=[], crossings=[],
                         controllers=[], review='unreviewed', **links(point, origin)))
    rows.sort(key=lambda r: (KINDS.index(r['kind']), -r['xy'][1], r['xy'][0]))
    for n, row in enumerate(rows, 1):
        row['id'] = f'J{n:02d}'
    return rows


def crossing(geom, surface):
    a, b, c = [sh.Point(p) for p in list(geom.minimum_rotated_rectangle.exterior.coords)[:3]]
    if a.distance(b) < b.distance(c):
        a, b, c = c, b, a
    return dict(polygon=[xy(sh.Point(p)) for p in geom.exterior.coords],
                length=round(a.distance(b), 2), width=round(b.distance(c), 2),
                walkAxis=bearing(a, b) % 180, overlap=round(geom.intersection(surface).area / geom.area, 4))


def inventory(roads, nodes, origin, surface, main, layers, selected):
    groups = {}
    for kind, records in layers.items():
        rows = []
        for record, geom in records:
            p = geom.centroid
            key = min((k for k in roads if k not in SEPARATED), key=lambda k: roads[k][2].distance(p))
            name, width, line = roads[key]
            s = line.project(p)
            eye = line.interpolate(s)
            axis = bearing(line.interpolate(max(0., s - 4)), line.interpolate(s + 4)) % 180
            edge = surface.boundary.distance(p) * (-1 if surface.covers(p) else 1)
            row = dict(id=record.FTR_IDN, xy=xy(p), road=name, roadId=key, roadWidth=width,
                       d=round(p.distance(eye), 2), edge=round(edge, 2), roadXY=xy(eye),
                       aim=bearing(eye, p), axis=axis, lod=record.LOD_YMD or None,
                       roadSource='polygon' if main.covers(eye) else 'width' if surface.covers(eye) else 'outside',
                       review='unreviewed', **links(eye, origin))
            if kind == 'crossings':
                row.update(crossing(geom, surface), selected=record.FTR_IDN in selected)
            else:
                near = sorted((round(g.distance(p), 2), r.FTR_IDN) for r, g in layers['crossings'])
                row.update(crossing=near[0][1], dc=near[0][0],
                           within40=[dict(id=k, distM=d) for d, k in near if d <= 40])
            if kind == 'signals':
                row.update(ftf=record.FTF_IDN, sgn=record.SGN_CDE, count=record.SGN_CNT)
            # Proximity for grouping reviews, not an asset assignment.
            node = min((n for n in nodes if n['kind'] not in ('joint', 'grade')),
                       key=lambda n: dist(n['xy'], row['xy']))
            distance = dist(node['xy'], row['xy'])
            row.update(near=None, distJunction=round(distance, 2))
            if distance < max(30., 12. + .75 * roads[node['ids'][0]][1]):
                node[kind].append(row['id'])
                row['near'] = node['id']
            rows.append(row)
        groups[kind] = rows
    return groups


def audit(src):
    from road_audit import BOUNDS, DATES, ORIGIN, WINDOW, digest, records
    from walk import polygon

    meta = json.loads((src / 'map.json').read_text())
    if (meta['crs'] != 'EPSG:5186' or tuple(meta['origin']) != ORIGIN or tuple(meta['bounds']) != BOUNDS):
        raise ValueError('Unexpected city coordinate frame')
    hashes = {p: h for h, p in (r.split() for r in (ROOT / 'checksums.txt').read_text().splitlines())}
    sources = {}
    for code in (15129910, 15129912, 15145144, 15145195):
        path = f'source/{code}.zip'
        if digest(ROOT / path) != hashes[path]:
            raise ValueError(f'Unexpected source revision: {path}')
        sources[code] = dict(sha256=hashes[path], date=DATES[code])

    def local(g):
        return translate(g, -ORIGIN[0], -ORIGIN[1])

    by_name = {m['name']: m for m in json.loads((src / 'meshes.json').read_text())}
    main = polygon(by_name['Roads'])
    surface = main.union(polygon(by_name['RoadWidths']))
    selected = set(json.loads((src / 'street.json').read_text())['crossings'])
    roads = {r.RDS_MAN_NO: (r.RN, r.ROAD_BT, local(g)) for r, g in records(15145144, 'TL_SPRD_MANAGE')}
    layers = {kind: [(r, local(g)) for r, g in records(15129910, name)] for kind, name in
              (('signals', 'TRL_TRSN_PS'), ('crossings', 'TRL_PDCR_AS'), ('controllers', 'TRL_SICT_PS'))}
    if len(roads) != 60 or [len(rows) for rows in layers.values()] != [17, 22, 3]:
        raise ValueError('Traffic inventory changed. Recheck survey IDs and the extraction window.')
    nodes = junctions(roads, surface, local(WINDOW), ORIGIN)
    # Keep IDs stable when a road repair changes the inferred class.
    survey = json.loads((ROOT / 'signal-review.json').read_text())
    index = {tuple(n['xy']): n for n in survey['junctions']}
    if len(nodes) != len(index):
        raise ValueError('Junction inventory changed')
    for node in nodes:
        record = index[tuple(node['xy'])]
        if record['roadIds'] != node['ids']:
            raise ValueError(f"Road contacts changed at {record['id']}")
        node.update(id=record['id'], review=record['status'])
    nodes.sort(key=lambda n: int(n['id'][1:]))
    groups = inventory(roads, nodes, ORIGIN, surface, main, layers, selected)
    for key, rows in groups.items():
        by_id = {r['id']: r for r in survey[key]}
        for row in rows:
            record = by_id[row['id']]
            if row['xy'] != record['xy']:
                raise ValueError(f"Source position changed at {row['id']}")
            row['review'] = record['status']
    return dict(crs=meta['crs'], origin=ORIGIN, bounds=BOUNDS, sources=sources,
                legend=dict(xy='Local metres east, north', width='ROAD_BT in metres',
                            edge='Negative inside the road polygon, metres to the edge',
                            pan='Clockwise from north, outward from the junction',
                            aim='From roadXY to xy. Does not indicate a signal face.',
                            review='Candidate only. No deductions about current operation.'),
                junctions=nodes, **groups)


def _section(line, center, heading, setback, width, paving):
    """Find the transverse curb pair on this approach, following bends."""
    station = line.project(center)
    direction = bearing(line.interpolate(max(0., station - 2)), line.interpolate(station + 2))
    sign = 1 if abs((direction - heading + 180) % 360 - 180) < 90 else -1
    s = station + sign * setback
    if not 2 < s < line.length - 2:
        return
    point = line.interpolate(s)
    a, b = line.interpolate(s - 2 * sign), line.interpolate(s + 2 * sign)
    # Right vector when looking out from the junction. Incoming vehicles
    # in right-hand traffic approach on the negative side.
    vx, vy = (b.x - a.x) / a.distance(b), (b.y - a.y) / a.distance(b)

    def offset(side, along=0.):
        return sh.Point(point.x + side * vy + along * vx, point.y - side * vx + along * vy)

    probe = sh.LineString([offset(-width), offset(width)])
    parts = [p for p in sh.get_parts(probe.intersection(paving))
             if p.geom_type == 'LineString' and p.distance(point) < 1.5]
    if not parts:
        return
    span = max(parts, key=lambda p: p.length)
    ends = sorted((x - point.x) * vy - (y - point.y) * vx for x, y in span.coords)
    left, right = ends[0], ends[-1]
    if left > -1.8 or right < 1.8 or right - left > width * 1.55:
        return
    return left, right, offset, bearing(a, b)


def _head(kind, facing, arm, length, lenses):
    return dict(type=kind, arm=arm % 360, facing=facing % 360,
                length=round(length, 2), lenses=lenses, state='off')


def _check(sites, crossings, paving, avoid, paint_avoid):
    """Test the rounded coordinates used by the mesh generator."""
    poles = [sh.Point(s['x'], s['y']) for s in sites]
    spans = [sh.Polygon(c['loop']) for c in crossings]
    for p, site in zip(poles, sites):
        if avoid.intersects(p):
            raise ValueError(f"Blocked signal post at {site['junction']}")
        for head in site['heads']:
            if head['type'] != 'vehicle':
                continue
            angle = radians(head['arm'])
            tip = sh.Point(p.x + head['length'] * sin(angle), p.y + head['length'] * cos(angle))
            arm = sh.LineString([p, tip])
            if not paving.covers(tip) or arm.intersects(paint_avoid):
                raise ValueError(f"Check mast clearance at {site['junction']}")
    for region, crossing in zip(spans, crossings):
        if (not region.is_valid or region.area < 1. or paint_avoid.intersects(region)
                or region.intersection(paving).area < .95 * region.area):
            raise ValueError(f"Check crosswalk geometry at {crossing['junction']}")
    if any(a.intersects(b) for a, b in combinations(spans, 2)):
        raise ValueError('Overlapping estimated crossings')
    if any(p.distance(region) < .28 for p in poles for region in spans):
        raise ValueError('Post footing on estimated crossing')


def build(surface, walks, buildings, fixtures):
    """World-space EPSG:5186 masks in. Local metre-space sites and paint out."""
    from road_audit import ORIGIN, records

    review = json.loads((ROOT / 'signal-review.json').read_text())
    if tuple(review['origin']) != ORIGIN or review['crs'] != 'EPSG:5186':
        raise ValueError('Unexpected signal survey frame')

    def local(g):
        return translate(g, -ORIGIN[0], -ORIGIN[1])

    roads = {r.RDS_MAN_NO: (r.ROAD_BT, local(g)) for r, g in records(15145144, 'TL_SPRD_MANAGE')}
    poles = {r.FTR_IDN: local(g) for r, g in records(15129910, 'TRL_TRSN_PS')}
    marked = {r.FTR_IDN: local(g) for r, g in records(15129910, 'TRL_PDCR_AS')}
    if {k: xy(p) for k, p in poles.items()} != {r['id']: r['xy'] for r in review['signals']}:
        raise ValueError('Traffic signal inventory changed. Recheck the site review.')
    paving = local(surface.difference(walks))
    avoid = sh.union_all([paving.buffer(.28), local(buildings).buffer(.8), local(fixtures).buffer(.6)])
    # Keep existing trees, lamp footings and median islands free of fresh paint.
    medians = sh.union_all([local(g) for _, g in records(15129912, 'RDL_MDST_AS')]).buffer(.05)
    paint_avoid = local(fixtures).buffer(.12)
    sh.prepare(paint_avoid)
    sh.prepare(avoid)
    sites, crossings, centers = [], [], []
    used = []

    def clear(p):
        return not avoid.intersects(p) and all(p.distance(q) > 2. for q in used)

    def site(p, key, heads, yellow=False, source=None):
        x, y = xy(p)
        sites.append(dict(x=x, y=y, junction=key, heads=heads, yellow=yellow,
                          sourceId=source, estimatedPosition=source is None, estimatedHeads=True))
        used.append(p)

    # Only the surveyed positions have public provenance. The pedestrian
    # head and its direction towards the crossing are estimates.
    for row in review['signals']:
        if row['status'] != 'mapped':
            continue
        point, target = poles[row['id']], marked[row['crossing']]
        if not clear(point) or target.distance(point) > 3. or paving.distance(point) > 4.:
            raise ValueError(f"Recheck crossing post {row['id']}")
        angle = bearing(point, target.centroid)
        site(point, row['junction'], [_head('pedestrian', angle, angle, 0., 2)], source=row['id'])

    nodes = {j['id']: j['xy'] for j in review['junctions']}
    for key, spec in review['reviews'].items():
        center = spec.get('center') or nodes[key]
        centers.append(center)
        yellow = spec['color'] == 'yellow'
        for road_id, heading, setback in spec['approaches']:
            width, line = roads[road_id]
            # J14 has a historic adjoining road polygon. Use the verified
            # strip only and suppress the disputed far-side installation.
            strip = spec.get('singleEdge', {}).get(str(road_id))
            pavement = paving
            if strip:
                pavement = local(next(g for r, g in records(15145195, 'TL_SPRD_RW') if r.RW_SN == strip))
            # Move a few metres along the surveyed axis if the estimated
            # station is within a corner radius or occupied by a fixture.
            for delta in (0., 1., -1., 2., 3., 4., 5., 6., 8., 10., -2., -3., 12., 14.):
                section = _section(line, sh.Point(center), heading, setback + delta, width, pavement)
                if not section:
                    continue
                left, right, offset, outward = section
                # A narrower bar field fits the existing double tree row.
                half = 1.65 if key == 'J06' and road_id == 199 else min(2.5, max(1.6, width * .105))
                loop = [xy(offset(pos, along)) for pos, along in
                        ((left, -half), (right, -half), (right, half), (left, half))]
                if spec['walk'] and paint_avoid.intersects(sh.Polygon(loop)):
                    continue
                pair = []
                for side, end in ((-1, left), (1, right)):
                    if strip and side == 1:
                        pair.append(offset(end))
                        continue
                    pole = next((p for along in (0., -.9, .9, -1.8, 1.8)
                                 for away in (.75, 1.25, 1.8, 2.4)
                                 if clear(p := offset(end + side * away, along))), None)
                    if pole is None:
                        break
                    pair.append(pole)
                if len(pair) == 2:
                    break
            else:
                raise ValueError(f'No clear curb section at {key} road {road_id} heading {heading}')
            arm = outward + 90
            length = min(10., max(2.4, (right - left) * .28 + .7))
            heads = [_head('vehicle', outward, arm, length, spec['lenses'])]
            if spec['walk']:
                front = bearing(*pair)
                heads.append(_head('pedestrian', front, front, 0., 2))
                reverse = front + 180
                if not strip:
                    site(pair[1], key, [_head('pedestrian', reverse, reverse, 0., 2)], yellow)
                # End the main crossing at the traffic island when present.
                walk = max(sh.get_parts(sh.Polygon(loop).difference(medians)), key=lambda p: p.area)
                loop = [xy(sh.Point(p)) for p in list(walk.exterior.coords)[:-1]]
                crossings.append(dict(junction=key, loop=loop, color=spec['color'], estimated=True))
            site(pair[0], key, heads, yellow)
    _check(sites, crossings, paving, avoid, paint_avoid)
    return dict(sites=sites, crossings=crossings, centers=centers)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--generated', type=Path, default=ROOT / 'generated')
    parser.add_argument('--audit', type=Path, required=True, help='Review queue JSON, outside scene assets')
    args = parser.parse_args()
    data = audit(args.generated)
    args.audit.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    print({k: len(data[k]) for k in ('junctions', 'signals', 'crossings', 'controllers')})
