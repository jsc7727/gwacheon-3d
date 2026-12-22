"""Audit exported assets for the 20261216-next batch, including partial imports.

From packages/gis, run uv run --locked python -B test_next_frontages.py --preflight
to check the queue inputs and current city only. For an actual export comparison,
replace --preflight with --before DIR [--ids B_13072 B_12211]. DIR contains the
previous map.json, Gwacheon.glb, walk.json, walk-grid.bin, stops.json and
generated/{map,terrain,meshes}.json. --assets selects the candidate asset folder.
Neither mode grants review approval or checks photographs or rendered output.
"""
import argparse
from collections import deque
from pathlib import Path

import numpy as np
import shapely as sh
from shapely.ops import nearest_points

from contact_audit import PANE, Surface
from test_district_views import unchanged
from test_height_links import plan
from test_south import layer
from test_studies import ROOT, SRC, compare_bodies, gis_snapshot, load, scene, verify_city
from walk import polygon

BATCH = '20261216-next'
BLENDER = ROOT.parents[1]/'apps/blender'
SHOP, DAON = 'B_13671', 'B_12456'
BRASS = 'B_12551_Sign_Brass'
# Export profile, title height, floors, retained roof zones, new obstacles, sign anchors.
EXPECTED = {
    'B_13072': ('soho_plaza', 28.15, 6, 0, 2, ('아동청소년발달센터', '과천부동산')),
    'B_12211': ('urban_plaza', 26.67, 5, 4, 2, ('과천햇살약국', 'baskin BR robbins')),
    SHOP: ('gwacheondaero_12gil_55', 19.09, 4, 0, 0, ()),
    DAON: ('daon_village', 15, 4, 0, 1, ('EASY PEASY LEMON SQUEEZY', '9')),
    'B_12092': ('ground_v', 66.29, 12, 7, 10, ('Visang', 'ground V')),
    'B_12551': ('creation_tower', 64.9, 15, 6, 0, ('PASCUCCI', 'CREATION TOWER', 'OUT', 'IN')),
    'B_13171': ('iplex', 43.835, 10, 6, 0, ('I·PLEX', 'RISE 라이즈', '샤브올데이')),
    'B_13454': ('gf_north', 73.4, 14, 5, 0, ('GF', 'OUT', 'IN')),
    'B_12151': ('ksign_east', 73.5, 14, 4, 4, ('KSIGN',)),
    'B_12732': ('gwacheon_e_tower', 71.1, 15, 6, 1, ('과천 E타워',)),
}
# Material and local elevation windows of independently visible signs. A label
# in extras cannot stand in for missing letters in the exported geometry.
SIGN_BANDS = {
    'B_13072': (('Navy', 4, 5), ('Frame', 22, 24)),
    'B_12211': (('Frame', 4, 5), ('Yellow', 17, 20), ('Frame', 22, 24)),
    DAON: (('Stone', .75, 1.8), ('Frame', .9, 1.3)),
    'B_12092': (('Frame', 1, 2), ('Teal', 63, 66)),
    'B_12551': (('Frame', 3, 5), ('PearlWhite', 63, 65)),
    'B_13171': (('Frame', 3, 4), ('Frame', 8, 9), ('Frame', 38, 40), ('Obsidian', 40, 43)),
    'B_13454': (('Frame', 3, 4),),
    'B_12732': (('Obsidian', 3.9, 4.8),),
}


def reviews(buildings):
    batch = load(BLENDER/'review-queue/batches.json')[BATCH]
    assert batch['keep'] == [BRASS] and not batch['bankGrowth']
    specs = {}
    for module, group, keys in batch['sources']:
        records = load(ROOT/f'{group}-review.json')
        assert (BLENDER/f'{module}.py').is_file() and records.keys() == set(keys), group
        assert not specs.keys() & records.keys() and len(records) == len(keys), group
        specs.update(records)
    assert specs.keys() == EXPECTED.keys(), specs.keys() ^ EXPECTED.keys()
    for key, spec in specs.items():
        _, h, floors, zones, count, anchors = EXPECTED[key]
        b = buildings[key]
        assert (b['height'], b['floors']) == (h, floors), key
        assert b.get('roofEvidence', {}).get('zones', 0) == zones, key
        assert spec['scope'] == 'visible' and all(spec[f] for f in (
            'view', 'date', 'url', 'limits', 'note', 'otherViews', 'groundFit', 'estimatesM')), key
        assert bool(spec['sign']) == bool(anchors) and all(a in spec['sign'] for a in anchors), key
        obstacles = [sh.Polygon(r) for r in spec.get('obstacles', ())]
        assert len(obstacles) == count and all(p.is_valid and p.area > 0 for p in obstacles), key
    assert len(specs['B_12151']['viewStart']) == 3
    return specs


def provenance(key, row, node, spec):
    arch, obs, extra = row['architectureReview'], row['observed'], node['extras']
    assert arch['districtStudy'] == '2026-12-frontage' and extra['profile'] == EXPECTED[key][0], key
    for field in ('url', 'scope', 'view', 'date', 'limits', 'estimatesM', 'groundFit',
                  'rearEvidence', 'roofPhoto', 'obstacles', 'viewStart', 'displayName'):
        assert arch.get(field) == spec.get(field), (key, field)
    assert extra['design_reference'] == spec['url'] and extra['observation_limits'] == spec['limits'], key
    assert extra['roof_approximate'] and spec['note'] in obs['note'], key
    assert all(v in obs['otherViews'] for v in spec['otherViews']), key
    assert spec['sign'] == obs['sign'] == extra.get('observed_sign', ''), (key, 'sign text')


def signs(glb, key, row, footprint):
    names = {p['name'] for p in glb.parts[key] if p['extras']['layer'] == 'Sign'}
    if key == SHOP:
        assert not names, (key, 'unconfirmed sign')
        return
    assert names, (key, 'missing letters')
    grade = row['groundM']-55
    pts = layer(glb, key, 'Sign', grade).reshape(-1, 3)
    assert 0 < pts[:, 2].min() < pts[:, 2].max() < row['height'], (key, 'sign height')
    assert sh.contains_xy(footprint.buffer(2.5), *pts[:, :2].T).all(), (key, 'detached sign')
    for material, lo, hi in SIGN_BANDS.get(key, ()):
        z = layer(glb, key, 'Sign', grade, {material})[:, :, 2]
        assert ((z > lo) & (z < hi)).any(), (key, 'missing sign band', material, lo, hi)
    if key == 'B_12551':
        assert {BRASS, key+'_Sign_Frame', key+'_Sign_PearlWhite'} <= names, (key, names)
    # Original GF and KSIGN letters are deliberately re-centred on the canopy.
    if key in ('B_13454', 'B_12151'):
        mat, a, b, center = (
            ('Alu', (-367.606, 494.690), (-401.673, 505.037), 12.90) if key == 'B_13454' else
            ('Frame', (-350.182, 443.317), (-338., 483.562), 27.06))
        v = np.subtract(b, a)
        x = (layer(glb, key, 'Sign', grade, {mat}).reshape(-1, 3)[:, :2]-a) @ v/np.linalg.norm(v)
        assert abs((x.min()+x.max())/2-center) < .005, (key, 'letter centre')


def shell(glb, key, row, footprint, revised):
    grade, h = row['groundM']-55, row['height']
    body = np.concatenate([t for _, t in glb.triangles(glb.nodes[key], grade)])
    base = body[body[:, :, 2].max(axis=1) < .001]
    cap = body[body[:, :, 2].min(axis=1) > .001]
    for name, t in (('base', base), ('cap', cap)):
        assert plan(t).symmetric_difference(footprint).area < .04, (key, name)
    foundation = layer(glb, key, 'Foundation', grade)
    z = foundation[:, :, 2]
    assert z.min() < 0 and abs(z.max()-.015) < .001, (key, 'plinth height')
    top = foundation[(z > .014).sum(axis=1) == 2]
    rim = top[top[:, :, 2] > .014][:, :2].reshape(-1, 2, 2)
    outline = sh.multilinestrings(rim)
    assert outline.hausdorff_distance(footprint.boundary) < .002, (key, 'plinth outline')
    assert abs(outline.length-footprint.length) < .01, (key, 'plinth continuity')
    zones = EXPECTED[key][3]
    assert any(p['extras']['layer'] == 'RoofStudy' for p in glb.parts[key]) == bool(zones), key
    if revised and key in (SHOP, DAON):
        roof = layer(glb, key, 'Roof', grade)
        assert plan(roof).symmetric_difference(footprint).area < .04, (key, 'roof finish')
        for level in ((4.35, 13.41, h) if key == SHOP else (10.13,)):
            slab = cap[(np.abs(cap[:, :, 2]-level) < .001).all(axis=1)]
            finish = roof[(np.abs(roof[:, :, 2]-level-.022) < .001).all(axis=1)]
            assert len(slab) and len(finish), (key, 'missing terrace', level)
            assert plan(slab).symmetric_difference(plan(finish)).area < .01, (key, 'terrace', level)
        if key == DAON:
            reference = None
            for t, lift in ((cap, 0), (roof, .024)):
                # The closed shell also contains vertical fourth-storey walls
                # and gable ends above the terrace. Only the upward faces
                # with non-zero plan area form the two sides of the roof.
                n = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0])
                rising = np.ptp(t[:, :, 2], axis=1) > .001
                pitched = rising & (np.abs(n[:, 2]) > .001)
                assert pitched.any() and (n[pitched, 2] > 0).all(), (key, 'roof orientation')
                slopes = t[pitched]
                if reference is None:
                    reference = plan(slopes)
                else:
                    assert reference.symmetric_difference(plan(slopes)).area < .01, (key,'roof coverage')
                z = slopes[:, :, 2]-lift
                peaks = np.unique(slopes[z > h-.001], axis=0)
                assert len(peaks) == 2 and abs(z.min()-13.12) < .001 and abs(z.max()-h) < .001, key
                assert 15 < np.linalg.norm(peaks[0]-peaks[1]) < 19, (key, 'ridge')
    return foundation[:, :, 2].min()


def retained(old, new, key):
    # Rebuilt northern shop roofs change triangulation, also along the foundation.
    layers = {'Plant', 'RoofStudy'}
    if key not in (SHOP, DAON):
        layers.update(('Foundation', 'Roof'))
    def meshes(glb):
        names = {p['name'] for p in glb.parts[key] if p['extras']['layer'] in layers}
        if key not in (SHOP, DAON):
            names.add(key)
        if key == 'B_12551':
            names.add(BRASS)
        return names
    names = meshes(old)
    assert names == meshes(new), (key, 'removed/added retained parts', names ^ meshes(new))
    for name in names:
        a, b = old.triangles(old.nodes[name], 0), new.triangles(new.nodes[name], 0)
        for (ma, u), (mb, v) in zip(a, b, strict=True):
            assert ma == mb and u.shape == v.shape and np.allclose(u, v, atol=.0001, rtol=0), name


def contact(glb, key, grade, surface, mesh, fit):
    if key == DAON:
        # The café sits on a level deck. Check its actual door and three glazing
        # sills against that deck rather than treating them as pavement gaps.
        a, b = np.asarray(mesh['vertices'])[[17, 13], :2]
        u = (b-a)/np.linalg.norm(b-a)
        v = np.array([u[1], -u[0]])
        run = np.linspace(4.83, 12.77, int(np.ceil((12.77-4.83)/.15))+1)
        points = np.concatenate([a+run[:, None]*u+d*v for d in (.17, 1.12)])
        floor = min(grade, surface.heights(points).max())+.087
        for mat, left, right, d in [('Smoked', 4.92, 6.11, .134),
                                    *(('Pane3', 6.17+1.6*j, 7.66+1.6*j, .142) for j in range(3))]:
            pts = layer(glb, key, 'Facade', 0, {mat}).reshape(-1, 3)
            for x in (left, right):
                target = [*(a+x*u+d*v), floor+.03]
                assert np.linalg.norm(pts-target, axis=1).min() < .002, (key, 'deck sill', x)
        for mat, left, right, d in [('Brick', 4.83, 6.16, .161), ('Bark', 6.16, 12.77, .171)]:
            pts = layer(glb, key, 'Trim', 0, {mat}).reshape(-1, 3)
            run = np.linspace(left, right, int(np.ceil((right-left)/.15))+1)
            xy = np.concatenate([a+run[:, None]*u+s*v for s in (d, 1.119)])
            base = np.minimum(grade, surface.heights(xy))-fit['baseEmbedM']
            for p, z in zip(xy, base, strict=True):
                nearby = pts[np.linalg.norm(pts[:, :2]-p, axis=1) < .001, 2]
                assert len(nearby) and abs(nearby.min()-z) < .002 and abs(nearby.max()-floor) < .002, key
        print(f'{key}: café deck support and 4 sills')
        return
    t = layer(glb, key, 'Facade' if key == SHOP else 'Glazing', 0, PANE | {'Blind'})
    edges = np.stack((t, np.roll(t, -1, axis=1)), axis=2).reshape(-1, 2, 3)
    length = np.linalg.norm(edges[:, 0, :2]-edges[:, 1, :2], axis=1)
    # Only terrain-following strip edges, not raised windows or door crossbars.
    low = edges[(length > .01) & (length <= fit['sampleMaxSpacingM']+.001)
                & (edges[:, :, 2].max(axis=1) < grade+.30)]
    assert len(low), (key, 'missing low glazing')
    xyz = np.linspace(low[:, 0], low[:, 1], 9).reshape(-1, 3)
    gap = xyz[:, 2]-surface.heights(xyz[:, :2])
    assert gap.min() > -.05 and gap.max() < .005, (key, 'sill gap', gap.min(), gap.max())
    print(f'{key}: {len(low)} glass edges, gap {gap.min()*1000:.1f}..{gap.max()*1000:.1f} mm')


def navigation(assets, buildings, footprints, before=None):
    walk, stops = load(assets/'walk.json'), load(assets/'stops.json')
    starts = walk['starts']
    assert stops.keys() == starts.keys() == buildings.keys() and walk['datumM'] == 55
    west, south, east, north = walk['bounds']
    width = east-west
    grid = np.fromfile(assets/'walk-grid.bin', dtype=np.uint8).reshape(north-south, width)
    if before:
        prior = load(before/'walk.json')
        prior_stops = load(before/'stops.json')
        for field in walk.keys() | prior.keys():
            if field not in ('walls', 'starts', 'lanes'):
                assert walk[field] == prior[field], ('unexpected walking change', field)
        assert starts.keys() == prior['starts'].keys() == prior_stops.keys(), 'missing old start/stop'
        for key in starts.keys()-footprints.keys():
            assert starts[key] == prior['starts'][key] and stops[key] == prior_stops[key], (key, 'unrelated move')
    n = walk['riverWallCount']+1
    walls = [sh.Polygon(np.reshape(r, (-1, 2))) for r in walk['walls'][:-n]]
    solids = sh.symmetric_difference_all(walls)
    obstacles = []
    for key in footprints:
        arch = buildings[key].get('architectureReview', {})
        obstacles.extend(sh.Polygon(r) for r in arch.get('obstacles', ()))
        if 'viewStart' in arch:
            x, y, angle = arch['viewStart']
            # navigation.py snaps the KSIGN viewpoint onto a safe cell. Its
            # heading must still target the original spot on the east wall.
            eye = np.asarray(starts[key][:2])
            theta = np.deg2rad(angle)
            ray = sh.LineString([(x, y), [x+200*np.sin(theta), y+200*np.cos(theta)]])
            target = nearest_points(sh.Point(x, y), ray.intersection(footprints[key]))[1]
            delta = np.subtract(target.coords[0], eye)
            bearing = np.rad2deg(np.arctan2(*delta)) % 360
            assert np.linalg.norm(eye-[x, y]) < 3, (key, 'viewpoint')
            assert abs(starts[key][2]-bearing) < .01, (key, 'direction', bearing)
            approach = sh.LineString([eye, eye+delta*(1-1.05/np.linalg.norm(delta))])
            assert not solids.intersects(approach), (key, 'blocked viewpoint')
    shapes = [*footprints.values(), *obstacles]
    local = sh.union_all(shapes).buffer(.85)
    nearby = solids.intersection(local)
    tolerance = nearby.buffer(.047)  # 45 mm walk.py simplification plus mm rounding
    for p in shapes:
        assert nearby.covers(p.representative_point()) and tolerance.covers(p), p.bounds
    sh.prepare(local)
    blocked = sh.contains_xy(local, np.arange(west, east)[None, :]+.5, np.arange(south, north)[:, None]+.5)
    assert not grid[blocked].any(), 'walk grid crosses a frontage or obstacle'

    def cell(x, y, *unused):
        i, j = int(x-west), int(y-south)
        assert 0 <= i < width and 0 <= j < north-south and grid[j, i] not in (0, 12, 32, 48), (x, y)
        return j*width+i

    origin = cell(*starts['B_13192'])
    remaining = {cell(*table[k]) for table in (starts, stops) for k in footprints}
    assert len({tuple(stops[k]) for k in footprints}) == len(footprints)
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
    print(f'{len(footprints)} starts and stops connected, {len(obstacles)} imported obstacles checked')


def verify(before, assets, ids):
    info = load(assets/'map.json')
    buildings = info['buildings']
    specs = reviews(buildings)
    current = gis_snapshot(SRC)
    footprints = {k: polygon(current[2][k]) for k in ids}
    if not before:
        with scene(assets) as glb:
            verify_city(glb, info, *current)
            assert BRASS in glb.nodes
            for key in ids:
                shell(glb, key, buildings[key], footprints[key], False)
        navigation(assets, buildings, footprints)
        print('PREFLIGHT ONLY: 10 source records, 435 existing GIS bodies. No import or approval verified.')
        return
    previous = load(before/'map.json')
    old_buildings = previous['buildings']
    for field in previous.keys() | info.keys():
        if field != 'buildings':
            assert previous[field] == info[field], ('unrelated map change', field)
    assert buildings.keys() == old_buildings.keys()
    changed = {k for k in buildings if buildings[k] != old_buildings[k]}
    assert changed == set(ids), ('unexpected or missing building changes', changed ^ set(ids))
    for key in ids:
        for field in buildings[key].keys() | old_buildings[key].keys():
            if field not in ('architectureReview', 'observed'):
                assert buildings[key][field] == old_buildings[key][field], (key, field)
    original = gis_snapshot(before/'generated')
    assert original[0] == current[0] and original[2] == current[2], 'GIS footprint or title changed'
    assert np.array_equal(original[1]['grid'], current[1]['grid']), 'terrain grid changed'
    with scene(before) as old, scene(assets) as new:
        a, b = verify_city(old, previous, *original), verify_city(new, info, *current)
        assert not compare_bodies(previous, a, info, b)
        nodes, triangles = unchanged(old, new, set(ids))
        print(f'435 GIS bodies preserved, {nodes} unchanged nodes ({triangles} triangles)')
        surface = Surface(new)
        for key in ids:
            row, spec = buildings[key], specs[key]
            provenance(key, row, new.nodes[key], spec)
            bottom = shell(old, key, old_buildings[key], footprints[key], False)
            rebuilt = shell(new, key, row, footprints[key], True)
            assert abs(bottom-rebuilt) < .002, (key, 'foundation bottom', bottom, rebuilt)
            retained(old, new, key)
            signs(new, key, row, footprints[key])
            contact(new, key, row['groundM']-55, surface, current[2][key], spec['groundFit'])
    navigation(before, old_buildings, footprints)
    navigation(assets, buildings, footprints, before)
    print(f'Export comparison passed for {", ".join(ids)}. Visual review remains separate.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--before', type=Path, help='snapshot folder before importing the selected buildings')
    mode.add_argument('--preflight', action='store_true', help='baseline and source checks only')
    parser.add_argument('--assets', type=Path, default=ROOT.parent/'assets')
    parser.add_argument('--ids', nargs='+', choices=EXPECTED, default=list(EXPECTED))
    args = parser.parse_args()
    if not __debug__:
        parser.error('Assertions required. Run without -O.')
    if len(set(args.ids)) != len(args.ids):
        parser.error('Repeated building ID')
    verify(args.before, args.assets, args.ids)
