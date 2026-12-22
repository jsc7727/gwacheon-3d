"""Check the five v13 frontages against the unmodified v12 city.

uv run --locked test_south.py --before /tmp/gc13/before
Checks measurements in the exported mesh and walking data, not survey accuracy.
"""
import argparse
from collections import deque
from pathlib import Path
import sys

import numpy as np
import shapely as sh

from contact_audit import PANE, Surface
from test_district_views import unchanged
from test_height_links import plan
from test_studies import ROOT, SRC, compare_bodies, gis_snapshot, load, scene, verify_city
from walk import polygon

sys.path.insert(0, str(ROOT.parents[1]/'apps/blender'))
import roof_levels

PEARL, EG, H7 = 'B_11211', 'B_12235', 'B_13131'
RETAIL = {'B_11671': 'terrace_one', 'B_11831': 'm_tower'}
PROFILES = {**RETAIL, PEARL: 'pearl_lobby', H7: 'h7_palace', EG: 'eg_building'}


def reviews():
    result = {}
    for group, keys in [('south-retail', set(RETAIL)), ('pearl-lobby', {PEARL}),
                        ('neighbourhood-shops', {EG, H7})]:
        records = load(ROOT/f'{group}-review.json')
        assert records.keys() == keys, group
        result.update(records)
    return result


def provenance(key, row, extras, spec):
    review, obs = row['architectureReview'], row['observed']
    assert review['districtStudy'] == '2026-12-frontage' and extras['profile'] == PROFILES[key], key
    for field in ('url', 'scope', 'view', 'date', 'limits', 'estimatesM', 'groundFit', 'roofPhoto'):
        if field in spec:
            assert spec[field] and review[field] == spec[field], (key, field)
    assert extras['design_reference'] == spec['url'] and extras['observation_limits'] == spec['limits'], key
    assert spec['note'] in obs['note'] and all(v in obs['otherViews'] for v in spec['otherViews']), key
    assert spec['sign'] and spec['sign'] == obs['sign'] == extras['observed_sign'], (key, 'sign')
    if key in RETAIL:
        assert tuple(row['roofEvidence']['levelsM']) == roof_levels.LEVELS[key], key


def layer(glb, key, name, grade, materials=None):
    return np.concatenate([t for node in glb.parts[key] if node['extras']['layer'] == name
                           for mat, t in glb.triangles(node, grade) if materials is None or mat in materials])


def glass_contact(glb, key, grade, surface):
    # Sample both endpoints and the interior of each actual storefront sill.
    # Absolute ENU height here includes the building's local grade offset.
    name = 'Facade' if key in {EG, H7} else 'Glazing'
    t = layer(glb, key, name, 0, PANE)
    edges = np.stack((t, np.roll(t, -1, axis=1)), axis=2).reshape(-1, 2, 3)
    length = np.linalg.norm(edges[:, 0, :2]-edges[:, 1, :2], axis=1)
    low = edges[(length > .01) & (edges[:, :, 2].max(axis=1) < grade+.30)]
    assert len(low) > 0, (key, 'missing low glazing')
    xyz = np.linspace(low[:, 0], low[:, 1], 9).reshape(-1, 3)
    gap = xyz[:, 2]-surface.heights(xyz[:, :2])
    assert gap.min() > -.05 and gap.max() < .005, (key, 'sill gap', gap.min(), gap.max())
    print(f'{key}: {len(low)} glass edges, sill minus surface {gap.min()*1000:.1f}..{gap.max()*1000:.1f} mm')


def roof_check(old, glb, key, row, footprint, spec):
    h, grade = row['height'], row['groundM']-55
    body = np.concatenate([t for _, t in glb.triangles(glb.nodes[key], grade)])
    base = body[body[:, :, 2].max(axis=1) < .001]
    cap = body[body[:, :, 2].min(axis=1) > .001]
    roof = layer(glb, key, 'Roof', grade)
    for label, tris in [('base', base), ('cap', cap)]:
        assert plan(tris).symmetric_difference(footprint).area < .04, (key, label)
    # The two existing flat roof finishes stop short of the parapet.
    if key in {H7, PEARL}:
        finish = plan(roof)
        assert footprint.covers(finish) and finish.area > .75*footprint.area, key
    else:
        assert plan(roof).symmetric_difference(footprint).area < .04, (key, 'roof')
    signs = layer(glb, key, 'Sign', grade)
    assert 0 < signs[:, :, 2].min() < signs[:, :, 2].max() < h, (key, 'sign height')
    assert sh.contains_xy(footprint.buffer(2), *signs.reshape(-1, 3)[:, :2].T).all(), (key, 'detached sign')
    if key == EG:
        # Both the cadastral shell and the metal cladding carry the N-S ridge.
        for tris, lift in ((cap, 0), (roof, .031)):
            ridge = np.unique(tris[tris[:, :, 2] > h+lift-.001], axis=0)
            assert len(ridge) == 2 and np.ptp(ridge[:, 0]) < .001, (key, 'ridge axis')
            assert abs(np.ptp(ridge[:, 1])-14.242) < .002, (key, 'ridge length')
            assert abs(tris[:, :, 2].min()-lift-spec['estimatesM']['eave']) < .001, key
            assert abs(tris[:, :, 2].max()-lift-h) < .001, key
    elif key in RETAIL:
        levels = (*spec['estimatesM']['lowerRoofs'], h)
        assert levels == roof_levels.LEVELS[key], (key, 'bearing levels')
        center = np.subtract(row['centroid'], [198450, 534750])
        for z in levels:
            slab = cap[(np.abs(cap[:, :, 2]-z) < .001).all(axis=1)]
            skin = roof[(np.abs(roof[:, :, 2]-z-.021) < .001).all(axis=1)]
            assert len(slab) and len(skin), (key, 'missing tier', z)
            assert plan(slab).symmetric_difference(plan(skin)).area < .01, (key, 'tier outline', z)
            xy = slab[:, :, :2].mean(axis=1)-center
            assert np.all(roof_levels.AT[key](*xy.T) == z), (key, 'tier position', z)
        pts = layer(glb, key, 'RoofStudy', grade).reshape(-1, 3)
        support = roof_levels.AT[key](*(pts[:, :2]-center).T)
        dz = pts[:, 2]-support
        assert dz.min() >= -.002 and dz.max() < 4.1, (key, 'roof plant', dz.min(), dz.max())
        # The reviewed equipment moves vertically with its supporting slab.
        # Compare every corner to v12 so a missing or shifted fan cannot pass.
        expected = layer(old, key, 'RoofStudy', grade).reshape(-1, 3)
        assert expected.shape == pts.shape, (key, 'roof plant count')
        expected[:, 2] += support-h
        assert np.allclose(pts, expected, atol=.0001, rtol=0), (key, 'roof plant relocation')
    else:
        assert np.allclose(roof[:, :, 2], h+.065, atol=.001, rtol=0), key


def navigation(assets, specs, footprints):
    walk, stops = load(assets/'walk.json'), load(assets/'stops.json')
    west, south, east, north = walk['bounds']
    width = east-west
    grid = np.fromfile(assets/'walk-grid.bin', dtype=np.uint8).reshape(north-south, width)
    walls = [sh.Polygon(np.reshape(r, (-1, 2))) for r in walk['walls'][:-(walk['riverWallCount']+1)]]
    solids = sh.symmetric_difference_all(walls)
    pearl = specs[PEARL]
    obstacles = [sh.Polygon(r) for r in pearl['obstacles']]
    assert len(obstacles) == 23 and sh.is_valid(obstacles).all()
    # walk.py simplifies the collision loops by 45 mm before rounding to mm.
    shapes = [*footprints.values(), *obstacles]
    local = sh.union_all(shapes).buffer(.85)
    nearby = solids.intersection(local)
    tolerance = nearby.buffer(.047)
    for p in shapes:
        assert nearby.covers(p.representative_point()) and tolerance.covers(p), p.bounds
    sh.prepare(local)
    blocked = sh.contains_xy(local, np.arange(west, east)[None, :]+.5, np.arange(south, north)[:, None]+.5)
    assert not grid[blocked].any(), 'route crosses a building or a lobby fixture'

    # Demonstrate a path from the district's main start to each arrival using
    # only cardinal neighbours. Diagonal corner cuts cannot join components.
    def cell(x, y, *unused):
        i, j = int(x-west), int(y-south)
        assert 0 <= i < width and 0 <= j < north-south and grid[j, i] not in (0, 12, 32, 48), (x, y)
        return j*width+i

    starts = walk['starts']
    origin = cell(*starts['B_13192'])
    remaining = {cell(*table[k]) for table in (starts, stops) for k in specs}
    assert len({tuple(stops[k]) for k in specs}) == len(specs)
    assert not grid[[0, -1]].any() and not grid[:, [0, -1]].any()
    cells = bytearray(grid.tobytes())
    queue = deque([origin])
    cells[origin] = 0
    while remaining and queue:
        i = queue.popleft()
        remaining.discard(i)
        for j in (i-width, i+width, i-1, i+1):
            if cells[j]:
                cells[j] = 0
                queue.append(j)
    assert not remaining, ('unreachable starts or stops', remaining)
    eye = np.asarray(starts[PEARL][:2])
    assert np.linalg.norm(eye-pearl['viewStart'][:2]) < 2.1, 'lobby view moved'
    angle = np.deg2rad(starts[PEARL][2])
    forward = np.array([np.sin(angle), np.cos(angle)])
    aim = np.subtract(pearl['entrance'], eye)
    assert np.dot(aim, forward)/np.linalg.norm(aim) > .99, 'lobby view direction'
    sight = sh.LineString([eye-4.55*forward, eye+10*forward])
    assert sight.distance(solids) > .355, 'lobby approach blocked'
    assert all(sight.distance(sh.Point(x, y)) > r+.355 for x, y, r in walk['poles']), 'pole in lobby approach'
    print('Five starts and stops connected, 23 lobby obstacles excluded from paths')


def verify(before, assets):
    specs = reviews()
    previous, info = load(before/'map.json'), load(assets/'map.json')
    changes = {k for k, v in previous['buildings'].items() if info['buildings'].get(k) != v}
    assert changes == specs.keys(), ('building metadata changes', changes ^ specs.keys())
    original, current = gis_snapshot(before/'generated'), gis_snapshot(SRC)
    assert original[0] == current[0] and original[2] == current[2], 'GIS footprint or title changed'
    assert np.array_equal(original[1]['grid'], current[1]['grid']), 'terrain grid changed'
    footprints = {k: polygon(current[2][k]) for k in specs}
    with scene(before) as old, scene(assets) as new:
        a, b = verify_city(old, previous, *original), verify_city(new, info, *current)
        assert not compare_bodies(previous, a, info, b)
        growth = {k for k in new.nodes.keys()-old.nodes.keys() if k.startswith('BankGrowth_')}
        assert growth and all(new.nodes[k]['extras']['layer'] == 'Riverside' and
                              not new.nodes[k]['extras'].get('buildingId') for k in growth)
        banks = info['publicRealm']['bankGrowth']
        assert banks.keys() == {'galhyeon', 'jebiul'} and all(0 < r['tufts'] <= r['mats'] for r in banks.values())
        faces = sum(len(t) for k in growth for _, t in new.triangles(new.nodes[k], 0))
        assert faces == sum(r['triangles'] for r in banks.values()), ('bank triangle count', faces)
        nodes, triangles = unchanged(old, new, specs.keys() | growth)
        print(f'435 GIS records preserved, {nodes} unchanged nodes ({triangles} triangles), {len(growth)} new bank meshes')
        surface = Surface(new)
        for key, spec in specs.items():
            row = info['buildings'][key]
            provenance(key, row, new.nodes[key]['extras'], spec)
            roof_check(old, new, key, row, footprints[key], spec)
            glass_contact(new, key, row['groundM']-55, surface)
        for name in ('Foundation', 'Roof', 'Plant', 'Sign'):
            assert np.allclose(layer(old, PEARL, name, 0), layer(new, PEARL, name, 0),
                               atol=.0001, rtol=0), (PEARL, name)
    navigation(assets, specs, footprints)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--before', type=Path, required=True)
    parser.add_argument('--assets', type=Path, default=ROOT.parent/'assets')
    args = parser.parse_args()
    verify(args.before, args.assets)
