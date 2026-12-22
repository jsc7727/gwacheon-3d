"""Compare queued obstacle rings with the released city, without Blender.

From packages/gis:
    uv run --locked draft_obstacles.py --output /tmp/draft-obstacles.json
    uv run --locked draft_obstacles.py --output /tmp/draft-obstacles.json --strict

The report includes all assigned IDs, even those without obstacle rings.
Input polygons are local EN metres. Optional obstacleKinds matches the ring
order. Without explicit labels retain the source note and leave kinds unknown.
Strict mode fails after reporting active road conflicts, neighboring buildings,
other owners' obstacles or missing ground samples. An attachment to the same
building, existing collision clearance or archived road is diagnostic only.
"""
import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np
import shapely as sh
from shapely.affinity import translate

from contact_audit import Surface
from road_audit import ASSETS, ORIGIN, ROOT, SRC, digest, exported, load, official, scene
from walk import polygon

QUEUE = ROOT.parents[1]/'apps/blender/review-queue/batches.json'
PITCH = .15


def read_queue(path):
    """Do not import unfinished Python modules or read stale draft exports."""
    owners = {}
    for batch, spec in load(path).items():
        for module, source, ids in spec['sources']:
            filename = ROOT/(source+'-review.json')
            source_sha = digest(filename)
            records = load(filename)
            if not ids or set(records) != set(ids):
                raise ValueError(f'{batch} {filename.name}: assigned IDs disagree with evidence')
            for key in ids:
                if key in owners:
                    raise ValueError(f'{batch}: duplicate assignment for {key}')
                record = records[key]
                rings = record.get('obstacles', [])
                labels = record.get('obstacleKinds', [None]*len(rings))
                if not isinstance(labels, list) or len(labels) != len(rings):
                    raise ValueError(f'{key}: obstacleKinds must match obstacles in order')
                owners[key] = dict(batch=batch, module=module, source=filename.name,
                    sourceSha256=source_sha, obstacleCount=len(rings),
                    basis=record.get('obstacleBasis') or record.get('obstacleNote')
                        or record.get('groundFit', {}).get('basis'), obstacles=[])
                for idx, (ring, label) in enumerate(zip(rings, labels)):
                    xy = np.asarray(ring, dtype=float)
                    if xy.ndim != 2 or xy.shape[1] != 2 or len(xy) < 3 or not np.isfinite(xy).all():
                        raise ValueError(f'{key} #{idx}: expected finite pairs of local EN metres')
                    p = sh.Polygon(xy)
                    if not p.is_valid or p.area < 1e-8:
                        raise ValueError(f'{key} #{idx}: invalid obstacle ({sh.is_valid_reason(p)})')
                    owners[key]['obstacles'].append(dict(index=idx, kind=label, vertices=ring,
                                                        bounds=p.bounds, areaM2=area(p)))
    return owners


def area(geom):
    return round(geom.area, 8)


def local(geom):
    return translate(geom, -ORIGIN[0], -ORIGIN[1])


def ground_check(surface, p, datum):
    # Include both endpoints per edge to keep the sampling convention used by
    # the original audit. A missing triangle is reported explicitly as null.
    xy = np.asarray(p.exterior.coords)
    samples = [np.linspace(a, b, max(3, 1+int(np.ceil(np.linalg.norm(b-a)/PITCH))))
               for a, b in zip(xy, xy[1:])]
    points = np.vstack([*samples, np.asarray(p.representative_point().coords)])
    z = surface.heights(points) + datum
    ok = np.isfinite(z)
    corners = surface.heights(xy[:-1]) + datum
    return dict(sampleCount=len(points), missingGroundCount=int((~ok).sum()),
                missingGroundXY=points[~ok].round(5).tolist(),
                vertexHeightM=[round(float(h), 4) if np.isfinite(h) else None for h in corners],
                groundRangeM=[round(float(v), 4) for v in (z[ok].min(),z[ok].max())] if ok.any() else None)


def overlap(p, geom):
    """A crossing may intersect an edge without containing any input vertex."""
    cross = p.intersection(geom)
    if not area(cross):
        return None
    points = np.asarray(p.exterior.coords)[:-1]
    inside = np.flatnonzero(sh.contains_xy(geom, *points.T))
    return dict(areaM2=area(cross), intersectionBounds=cross.bounds,
                sampleXY=list(cross.representative_point().coords[0]), vertices=inside.tolist(),
                depthAtVerticesM=sh.distance(sh.points(points[inside]), geom.boundary).round(6).tolist())


def check_pairs(entries):
    """Record same-owner contact separately from inter-building conflicts."""
    index = sh.STRtree([p for _, p, _ in entries])
    for i, (key, p, row) in enumerate(entries):
        for j in sorted(index.query(p)):
            if j <= i:
                continue
            other, q, item = entries[j]
            cross = p.intersection(q)
            if area(cross):
                for target, name, idx in ((row, other, item['index']), (item, key, row['index'])):
                    target['otherObstacles'].append(dict(id=name, index=idx, areaM2=area(cross),
                        sameOwner=key == other, intersectionBounds=cross.bounds))
                    if key != other:
                        target['risks'].append('otherOwnerObstacle')


def audit(path=QUEUE):
    queue_sha = digest(path)
    owners = read_queue(path)
    previous = load(ROOT/'road-audit.json')['current']
    sha = digest(ASSETS/'Gwacheon.glb')
    if sha != previous['glbSha256']:
        raise ValueError('road-audit.json and released GLB differ. Refresh the road audit first.')
    masks, stats, city = exported(ASSETS, SRC)
    if not all(v['sameFloat32Vertices'] for v in stats.values()):
        raise ValueError('Road positions in the public GLB and generated terrain differ')
    layers = official()
    used = {r['id'] for r in previous['roadsUsed']}
    excluded = {r['id'] for r in previous['roadsIsolated']}
    widths = {r.RW_SN: local(g) for r, g in layers['rw']}
    if used & excluded or used | excluded != widths.keys():
        raise ValueError('Width inventory differs from the road audit')
    active = sh.union_all([widths[i] for i in sorted(used)])
    road, paving = local(masks['street']), local(masks['paving'])
    carriageways = [(r, local(g)) for r, g in layers['rd']]
    meshes = {m['name']: m for m in load(SRC/'meshes.json')}
    buildings = {k: polygon(meshes[k]) for k in city['buildings']}
    ids = list(buildings)
    neighbors = sh.STRtree(list(buildings.values()))
    walk = load(ASSETS/'walk.json')
    if walk['datumM'] != city['terrain']['datumM']:
        raise ValueError('Walking data and city use different elevation datums')
    rings = walk['walls'][:-(walk['riverWallCount']+1)]
    walls = sh.build_area(sh.MultiLineString([np.reshape(r,(-1,2)) for r in rings]))
    datum = city['terrain']['datumM']
    entries = []
    with scene(ASSETS) as glb:
        surface = Surface(glb)
        for key, owner in owners.items():
            owner['address'] = city['buildings'][key]['address']
            for row in owner['obstacles']:
                p = sh.Polygon(row['vertices'])
                row.update(ground_check(surface, p, datum))
                adjacent = {ids[n]: buildings[ids[n]] for n in sorted(neighbors.query(p)) if ids[n] != key}
                targets = dict(road=road, realWidth=active, own=buildings[key], **adjacent)
                overlaps = {k: detail for k,g in targets.items() if (detail := overlap(p, g))}
                widths_hit = {k: area(p & g) for k,g in widths.items() if p.intersects(g) and area(p & g)}
                cars = [dict(id=r.FTR_IDN, route=r.RDL_IDN, recorded=r.LOD_YMD or None, **detail)
                        for r,g in carriageways if p.intersects(g) and (detail := overlap(p,g))]
                inside, outside = area(p & walls), area(p - walls)
                risks = [k for k in overlaps if k != 'own']
                if row['missingGroundCount']:
                    risks.append('missingGround')
                row.update(overlaps=overlaps, roadAreaM2=area(p & road), roadDistanceM=round(p.distance(road),5),
                    realWidthAreaM2=area(p & active), realWidthIDs={k:v for k,v in widths_hit.items() if k in used},
                    excludedWidthIDs={k:v for k,v in widths_hit.items() if k in excluded},
                    rawCarriageways=cars, pavingM2=area(p & paving), ownFootprintM2=area(p & buildings[key]),
                    otherBuildingsM2={k:v['areaM2'] for k,v in overlaps.items() if k in adjacent},
                    oldWalkWallM2=inside, addedOutsideOldWallsM2=outside,
                    walkOverlap='inside' if not outside else 'partial' if inside else 'none',
                    otherObstacles=[], risks=risks)
                entries.append((key, p, row))
    check_pairs(entries)
    rows = [row for _,_,row in entries]
    summary = dict(batches=len({item['batch'] for item in owners.values()}), records=len(owners),
        withObstacles=sum(bool(item['obstacles']) for item in owners.values()), count=len(rows),
        totalGroundSamples=sum(r['sampleCount'] for r in rows),
        missingGroundSamples=sum(r['missingGroundCount'] for r in rows),
        walkCollisionClasses=Counter(r['walkOverlap'] for r in rows),
        flagged=[dict(id=k, index=r['index'], risks=r['risks']) for k,_,r in entries if r['risks']])
    for field in ('roadAreaM2','realWidthAreaM2','excludedWidthIDs','rawCarriageways','pavingM2',
                  'ownFootprintM2','otherBuildingsM2','otherObstacles'):
        summary[field+'Count'] = sum(bool(r[field]) for r in rows)
    if digest(path) != queue_sha:
        raise ValueError('Draft queue changed during analysis. Run the audit again.')
    return dict(summary=summary, source=layers['sources'], citySha256=sha,
        queueSha256=queue_sha, crs=city['crs'], origin=ORIGIN, datumM=datum,
        widthInventory=dict(used=len(used), excluded=len(excluded)),
        notes='Local EN metres, absolute estimated elevation. Zero-based indices. Heights sampled at '
              'up to 15 cm perimeter spacing plus one interior point. Existing walk clearance, owner '
              'contact, municipal carriageways and excluded widths are separate diagnostics.',
        buildings=owners)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--queue', type=Path, default=QUEUE)
    parser.add_argument('--strict', action='store_true')
    args = parser.parse_args()
    report = audit(args.queue)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    print(json.dumps(report['summary'], ensure_ascii=False))
    if args.strict and report['summary']['flagged']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
