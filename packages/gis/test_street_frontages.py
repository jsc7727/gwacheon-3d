"""Check an exported map after a partial 20261216-street import.

From packages/gis run python -B test_street_frontages.py --preflight [--assets DIR]
for a baseline check. Use --before OLD --assets NEW [--ids B_9110] for
an import. Both directories contain map.json, Gwacheon.glb, walk.json,
walk-grid.bin and stops.json. Optional OLD/generated/{map,meshes,terrain}.json
is compared with the archived input hashes. If --ids is omitted, infer the
approved subset from the map delta. This script never grants approval.
"""
import argparse
import hashlib
from pathlib import Path
import sys

import numpy as np
import shapely as sh

from contact_audit import Surface
from test_district_views import unchanged
from test_height_links import plan
from test_next_frontages import navigation
from test_south import layer
from test_studies import ROOT, SRC, compare_bodies, gis_snapshot, load, scene, verify_city
from walk import polygon

BATCH = '20261216-street'
BLENDER = ROOT.parents[1]/'apps/blender'
# Exported profile (some studies deliberately keep the prior profile),
# title height, storeys, number of obstacle polygons, lettering.
EXPECTED = {
    'B_9110': ('street_band', 6.70, 1, 0, ''),
    'B_3552': ('street_shoparch2', 9.10, 2, 0, '점심특선 · 코다리명가'),
    'B_418': ('gail_west_arch', 10.10, 3, 1, ''),
    'B_12411': ('gail_twoi', 13.77, 3, 0, ''),
    'B_13231': ('ra25', 15.15, 4, 0, 'STRUCT · 25'),
    'B_13471': ('chanumul_6_12', 10.00, 3, 0, '6-12'),
    'B_12872': ('lane6n_176', 14.91, 4, 3, '전주밥상 · 176'),
    'B_14196': ('lane6n_178', 15.84, 4, 1, 'sound ON the pub · Since 2015'),
    'B_3114': ('observed_shop', 9.90, 3, 1, '만보성'),
    'B_6359': ('street_terrace', 8.30, 2, 4, '돈우리가든'),
}
KEEP = {'B_3552_Sign_Obsidian', 'B_3552_Detail_Frame', 'B_3114_Sign_PearlWhite',
        'B_3114_Sign_Crimson', 'B_3114_Trim_Crimson', 'B_6359_Sign_Frame'}
# New material and local z bands. The two white address plates follow grade.
LETTERS = {
    'B_3552': [('Navy', 7.8, 9), ('Crimson', 7.8, 9)],
    'B_13231': [('Obsidian', 3.15, 3.6), ('Frame', -1, 1.9)],
    'B_13471': [('Frame', -1, 1.9)],
    'B_12872': [('Obsidian', 3, 3.65), ('Frame', 1., 1.3)],
    'B_14196': [('Light', 2.74, 3.26), ('Ochre', 2.8, 3.3), ('Curb', 2.15, 2.3)],
    'B_3114': [('Frame', 1., 1.4), ('Frame', 4., 6.5)],
}
# Original GIS indices of the reference wall, eave, roof finish lift.
PITCHED = {'B_9110': (3, 23, 4.02, .017), 'B_12872': (3, 19, 12.93, .021),
           'B_14196': (10, 9, 13.49, .021)}


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def records(buildings, before):
    # Reuse the read-only queue parser to verify revision, ID set, approval
    # status and manifest binding. Never use an earlier decision for a new rN.
    sys.path.insert(0, str(BLENDER))
    from review_status import current
    batch = load(BLENDER/'review-queue/batches.json')[BATCH]
    assert set(batch['keep']) == KEEP and not batch['bankGrowth']
    queue = {row['id']: row for row in current(BATCH, batch)}
    assert queue.keys() == EXPECTED.keys()
    folder = queue['B_9110']['folder']
    inputs = load(folder/'queue.json')['inputs']
    for name in ('map.json', 'meshes.json', 'terrain.json'):
        expected = inputs['packages/gis/generated/'+name]
        assert digest(SRC/name) == expected, ('changed district input', name)
        if before and (before/'generated').exists():
            assert digest(before/'generated'/name) == expected, ('prior GIS mismatch', name)
    specs = {}
    for module, source, ids in batch['sources']:
        for path in (BLENDER/(module+'.py'), ROOT/(source+'-review.json')):
            sha = inputs[path.relative_to(ROOT.parents[1]).as_posix()]
            assert digest(folder/'sources'/path.name) == digest(path) == sha, path.name
        docs = load(folder/'sources'/(source+'-review.json'))
        assert docs.keys() == set(ids) and not docs.keys() & specs.keys(), source
        specs.update(docs)
    for key, spec in specs.items():
        _, height, floors, count, sign = EXPECTED[key]
        b = buildings[key]
        assert (b['height'], b['floors']) == (height, floors), key
        assert spec['sign'] == sign and spec['scope'] == 'visible', key
        assert all(spec[name] for name in ('groundFit', 'url', 'view', 'date', 'otherViews', 'limits', 'note')), key
        assert b.get('roofEvidence', {}).get('zones', 0) == (1 if key == 'B_3114' else 0), key
        obstacles = [sh.Polygon(r) for r in spec.get('obstacles', ())]
        assert len(obstacles) == count and all(p.is_valid and p.area > 0 for p in obstacles), key
    return queue, specs


def selected(before, after, requested, queue):
    assert before.keys() == after.keys()
    for field in before.keys()-{'buildings'}:
        assert before[field] == after[field], ('unexpected map change', field)
    a, b = before['buildings'], after['buildings']
    assert a.keys() == b.keys() and len(b) == 435, 'district ID set'
    changes = {key for key in a if a[key] != b[key]}
    assert changes and changes <= EXPECTED.keys(), ('missing or unrelated changes', changes-EXPECTED.keys())
    if requested:
        assert changes == set(requested), ('selection mismatch', changes ^ set(requested))
    for key in changes:
        assert queue[key]['status'] == 'approved', (key, 'not approved')
        folder = queue[key]['folder']
        decision = load(folder/'decisions'/f'{key}.json')
        for image, sha in decision['renders'].items():
            path = (folder/image).resolve()
            assert path.is_relative_to((folder/'renders'/key).resolve()), (key, 'render path')
            assert digest(path) == sha, (key, 'review image changed', image)
        for field in (a[key].keys() | b[key].keys())-{'architectureReview', 'observed'}:
            assert field in a[key] and a[key][field] == b[key][field], (key, field)
    return sorted(changes)


def provenance(glb, key, row, spec):
    arch, obs = row['architectureReview'], row['observed']
    extra = glb.nodes[key]['extras']
    assert arch['districtStudy'] == '2026-12-frontage' and extra['profile'] == EXPECTED[key][0], key
    for field in ('view', 'scope', 'url', 'date', 'limits', 'groundFit', 'estimatesM',
                  'obstacles', 'rearEvidence', 'roofPhoto', 'viewStart', 'displayName'):
        assert arch.get(field) == spec.get(field), (key, field)
    assert extra['design_reference'] == spec['url'] and extra['observation_limits'] == spec['limits'], key
    assert extra['roof_approximate'] and spec['note'] in obs['note'], key
    assert all(v in obs['otherViews'] for v in spec['otherViews']), key
    assert obs['sign'] == spec['sign'] == extra.get('observed_sign', ''), key
    if key in ('B_9110', 'B_3552', 'B_418', 'B_12411', 'B_6359'):
        assert extra['front_grade_estimate'], key
    if key == 'B_3114':
        assert extra['manbo_entrance_estimate'], key
    if key == 'B_6359':
        assert extra['donwoori_lower_bays'] == 5, key


def retained(old, new, key):
    def names(glb):
        fixed = {'Plant', 'RoofStudy'}
        if key not in PITCHED:
            fixed.update(('Roof', 'Foundation', 'Equipment'))
        result = {p['name'] for p in glb.parts[key] if p['extras']['layer'] in fixed}
        result.update(k for k in KEEP if k.startswith(key+'_'))
        if key not in PITCHED:
            result.add(key)
        return result
    first, last = names(old), names(new)
    assert first == last, (key, 'retained layers changed', first ^ last)
    for name in first:
        a, b = old.nodes[name], new.nodes[name]
        if name != key:
            assert a['extras']['buildingId'] == b['extras']['buildingId'] == key, name
        for (ma, u), (mb, v) in zip(old.triangles(a, 0), new.triangles(b, 0), strict=True):
            assert ma == mb and u.shape == v.shape and np.allclose(u, v, rtol=0, atol=.0001), name


def check_pitch(glb, key, row, mesh, footprint, cap):
    i, j, eave, lift = PITCHED[key]
    a, b = np.asarray(mesh['vertices'])[[i,j], :2]
    direction = (b-a)/np.linalg.norm(b-a)
    if key != 'B_12872':
        direction = np.array([-direction[1], direction[0]])
    width = (np.asarray(mesh['vertices'])[:, :2]-a) @ direction
    ridge = {'B_9110': 6.31, 'B_12872': np.linalg.norm(b-a)/2, 'B_14196': width.max()/2}[key]
    far = 12.51 if key == 'B_9110' else width.max()
    h = row['height']
    finish = layer(glb, key, 'Roof', row['groundM']-55)
    mats = {p['name'] for p in glb.parts[key] if p['extras']['layer'] == 'Roof'}
    expected = ('Wave','Teal') if key == 'B_9110' else ('Zinc',)
    assert mats == {key+'_Roof_'+m for m in expected}, (key, 'roof materials', mats)
    for tris, z_offset in ((cap, 0), (finish, lift)):
        assert plan(tris).symmetric_difference(footprint).area < .04, (key,'roof coverage')
        xy = tris[..., :2]
        station = (xy-a) @ direction
        relative = np.where(station < ridge, station/ridge, (far-station)/(far-ridge))
        expected_z = eave+(h-eave)*np.clip(relative, 0, 1)
        z = tris[..., 2]-z_offset
        assert np.allclose(z, expected_z, atol=.001, rtol=0), (key,'profile')
        assert abs(z.max()-h) < .001 and abs(z.min()-eave) < .001, (key,'eave or ridge')
        # A vertical gable can triangulate to a triangle consisting only of
        # upper vertices. Only projected roof faces must stop at each fold.
        normals = np.cross(tris[:, 1]-tris[:, 0], tris[:, 2]-tris[:, 0])
        face = np.abs(normals[:, 2]) > .001
        assert face.any() and (normals[face, 2] > 0).all(), (key, 'roof winding')
        station = station[face]
        assert not ((station.min(axis=1) < ridge-.002) & (station.max(axis=1) > ridge+.002)).any(), key
        if key == 'B_9110':
            assert not ((station.min(axis=1) < far-.002) & (station.max(axis=1) > far+.002)).any(), key
    assert not any(p['extras']['layer'] == 'Equipment' for p in glb.parts[key]), (key,'old roof plant')
    if key == 'B_9110':
        # Three roof lights, distinct from the shopfront glazing.
        lights = layer(glb, key, 'Detail', row['groundM']-55, {'Pane2'}).reshape(-1, 3)
        run = (lights[:, :2]-a) @ ((b-a)/np.linalg.norm(b-a))
        depth = (lights[:, :2]-a) @ direction
        for i in (2, 5, 8):
            centre = .12+i*(np.linalg.norm(b-a)-.24)/11
            near = np.abs(run-centre) < .7
            assert near.any() and np.ptp(run[near]) > 1.38 and np.ptp(depth[near]) > 1.09, (key, i)


def shell(glb, key, row, mesh, footprint, revised):
    grade = row['groundM']-55
    body = np.concatenate([t for _, t in glb.triangles(glb.nodes[key], grade)])
    base = body[body[:, :, 2].max(axis=1) < .001]
    cap = body[body[:, :, 2].min(axis=1) > .001]
    for name, tri in (('floor', base), ('top', cap)):
        assert plan(tri).symmetric_difference(footprint).area < .04, (key, name)
    z = layer(glb, key, 'Foundation', grade)
    height = z[:, :, 2]
    assert height.min() < 0 and abs(height.max()-.015) < .001, (key, 'foundation height')
    top = z[(height > .014).sum(axis=1) == 2]
    rim = sh.multilinestrings(top[top[:,:,2] > .014][:,:2].reshape(-1, 2, 2))
    assert rim.hausdorff_distance(footprint.boundary) < .002, (key, 'foundation outline')
    assert abs(rim.length-footprint.length) < .01, (key, 'foundation continuity')
    assert any(p['extras']['layer']=='RoofStudy' for p in glb.parts[key]) == (key == 'B_3114'), key
    if revised and key in PITCHED:
        check_pitch(glb, key, row, mesh, footprint, cap)
    return height.min()


def signs(glb, key, row, footprint):
    names = {n['name'] for n in glb.parts[key] if n['extras']['layer'] == 'Sign'}
    required = {n for n in KEEP if n.startswith(key+'_Sign_')}
    required.update(key+'_Sign_'+mat for mat, _, _ in LETTERS.get(key, ()))
    assert names == required, (key, 'unexpected or missing lettering', names ^ required)
    if not names:
        return
    grade = row['groundM']-55
    xyz = layer(glb, key, 'Sign', grade).reshape(-1, 3)
    assert np.isfinite(xyz).all() and xyz[:, 2].max() < row['height'], key
    assert sh.contains_xy(footprint.buffer(2.5), *xyz[:, :2].T).all(), (key, 'detached sign')
    for mat, low, high in LETTERS.get(key, ()):
        z = layer(glb, key, 'Sign', grade, {mat})[:, :, 2]
        assert ((z > low) & (z < high)).all(axis=1).sum() >= 4, (key, mat, low, high)


def ground_contact(glb, key, row, spec, surface):
    # Use the actual split edges at the base of the panels. Exclude the
    # restaurant's elevated door, the upper windows and the deck top.
    grade = row['groundM']-55
    fit = spec['groundFit']
    if key == 'B_3114':
        # Sample the underside of the landing and the two independent treads.
        a = np.array([116.130, 391.285])
        along = np.subtract(spec['obstacles'][0][1], spec['obstacles'][0][0])
        along /= np.linalg.norm(along)
        normal = np.array([along[1], -along[0]])
        pts = layer(glb, key, 'Detail', 0, {'Stone', 'Graphite'}).reshape(-1, 3)
        for depth in (1.59, 1.935, 2.28):
            row_xy = (pts[:, :2]-a) @ normal
            edge = pts[(np.abs(row_xy-depth) < .001) & (pts[:, 2] < grade+1)]
            assert len(edge), (key, 'missing tread', depth)
            gap = edge[:, 2]-surface.heights(edge[:, :2])
            assert np.count_nonzero(np.abs(gap+fit['baseEmbedM']) < .003) > 50, (key, depth)
        return
    name, mats = {
        'B_9110': ('Glazing', {'Pane1', 'Teal'}),
        'B_3552': ('Glazing', {'Smoked', 'Pane3'}),
        'B_418': ('Facade', {'Concrete'}),
        'B_12411': ('Glazing', {'Pane1', 'Pane3'}),
        'B_6359': ('Facade', {'Pane2', 'Pane3'}),
    }.get(key, ('Facade', {'Smoked', 'Pane3'}))
    tris = layer(glb, key, name, 0, mats)
    edges = np.stack((tris, np.roll(tris, -1, axis=1)), axis=2).reshape(-1, 2, 3)
    length = np.linalg.norm(edges[:, 1, :2]-edges[:, 0, :2], axis=1)
    foot = edges[(length > .01) & (length <= fit['sampleMaxSpacingM']+.001)
                 & (edges[:, :, 2].max(axis=1) < grade+.035)]
    assert len(foot) >= 4, (key, 'missing ground strips')
    xyz = np.linspace(foot[:, 0], foot[:, 1], 9)
    paving = surface.heights(xyz[:, :, :2].reshape(-1, 2)).reshape(xyz.shape[:2])
    if key in ('B_9110', 'B_3552', 'B_13231', 'B_13471', 'B_12872', 'B_14196'):
        paving = np.minimum(grade, paving)
    gap = xyz[:, :, 2]-paving
    # The split vertices must match the authored inset. Between vertices
    # a kerb may locally stand above the lower edge.
    assert np.isfinite(gap).all() and gap.max() < .01, (key, 'floating sill', gap.max())
    assert np.max(np.abs(gap[[0,-1]]+fit['baseEmbedM'])) < .004, (key, 'sill inset')
    print(f'{key}: {len(foot)} ground edges, min/max {gap.min()*1000:.1f}/{gap.max()*1000:.1f} mm')


def obstacle_geometry(glb, key, row, spec):
    if not spec.get('obstacles'):
        return
    # A metadata ring alone does not prove that a bollard, planter or
    # step was exported. Also require low geometry at its recorded location.
    pts = np.concatenate([t for node in glb.parts[key]
                          if node['extras']['layer'] in ('Facade', 'Detail', 'Trim')
                          for _, t in glb.triangles(node, row['groundM']-55)]).reshape(-1, 3)
    low = pts[pts[:, 2] < 1.5, :2]
    for i, ring in enumerate(spec['obstacles']):
        inside = sh.contains_xy(sh.Polygon(ring).buffer(.01), *low.T)
        assert len(np.unique(low[inside], axis=0)) >= 3, (key, 'missing obstacle', i)


def check_removed_cells(prior, grid, west, south, shapes):
    """Only a new obstacle and the pockets it disconnects may remove cells."""
    changed = grid != prior
    assert not grid[changed].any(), 'unexpected new walk cells or changed costs'
    if not changed.any():
        return
    assert shapes, 'no imported obstacles for changed walk grid'
    # Rasterise the recorded obstacles independently on the prior grid. A
    # short cul-de-sac can be cut off by a column more than 1 m from its tip.
    # Prove every other removed cell belongs to a sealed four-neighbour
    # component. A single connection to a retained cell invalidates the cut.
    j,i=np.nonzero(changed)
    exact=sh.set_precision(sh.union_all(shapes),.001).buffer(.94,quad_segs=4)
    cut=sh.contains_xy(exact, west+i+.5, south+j+.5)
    assert cut.any(), 'no local cause for lost walk cells'
    pocket=np.zeros_like(changed)
    pocket[j[~cut],i[~cut]]=True
    assert not (pocket[0].any() or pocket[-1].any() or pocket[:,0].any() or pocket[:,-1].any())
    # All prior cells were connected. Thus a closed pocket must have lost
    # at least one prior neighbour to a verified direct obstacle.
    y,x=np.nonzero(pocket)
    for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)):
        assert not grid[y+dy,x+dx].any(), 'unexplained removal beside a reachable cell'
    # For each pocket require a link to at least one directly cut cell,
    # even for test fixtures that did not start with a connected graph.
    unseen=set(zip(y.tolist(),x.tolist()))
    while unseen:
        pending=[unseen.pop()]
        cause=False
        while pending:
            row,col=pending.pop()
            for p in ((row+1,col),(row-1,col),(row,col+1),(row,col-1)):
                if p in unseen:
                    unseen.remove(p)
                    pending.append(p)
                elif changed[p] and not pocket[p]:
                    cause=True
        assert cause, 'isolated pocket without a direct closure'
    print(f'{cut.sum()} direct closures and {len(y)} disconnected walk cells verified')


def walk_checks(assets, rows, footprints, before=None):
    navigation(assets, rows, footprints, before)
    walk, stops = load(assets/'walk.json'), load(assets/'stops.json')
    west, south, east, north = walk['bounds']
    grid = np.fromfile(assets/'walk-grid.bin', dtype='u1').reshape(north-south, east-west)
    assert len(set(map(tuple, stops.values()))) == 435, 'duplicate destination'
    for group in (walk['starts'], stops):
        for key, (x, y, *_) in group.items():
            assert west <= x < east and south <= y < north
            assert grid[int(y-south), int(x-west)] not in (0, 12, 32, 48), (key, 'invalid walk point')
    if before:
        prior = np.fromfile(before/'walk-grid.bin', dtype='u1').reshape(grid.shape)
        shapes = [sh.Polygon(p) for k in footprints
                  for p in rows[k]['architectureReview'].get('obstacles', [])]
        check_removed_cells(prior, grid, west, south, shapes)


def verify(before, assets, requested):
    info = load(assets/'map.json')
    rows = info['buildings']
    queue, specs = records(rows, before)
    old_info = load(before/'map.json') if before else None
    ids = selected(old_info, info, requested, queue) if before else (requested or list(EXPECTED))
    source = gis_snapshot(SRC)
    meshes = source[2]
    footprints = {k: polygon(meshes[k]) for k in ids}
    with scene(assets) as new:
        bodies = verify_city(new, info, *source)
        assert KEEP <= new.nodes.keys(), ('missing retained meshes', KEEP-new.nodes.keys())
        bottoms = {}
        for key in ids:
            bottoms[key] = shell(new, key, rows[key], meshes[key], footprints[key], bool(before))
        if before:
            with scene(before) as old:
                old_bodies = verify_city(old, old_info, *source)
                assert not compare_bodies(old_info, old_bodies, info, bodies)
                nodes, triangles = unchanged(old, new, set(ids))
                print(f'435 bodies checked, {nodes} unchanged nodes ({triangles} triangles)')
                for key in ids:
                    z = shell(old, key, old_info['buildings'][key], meshes[key], footprints[key], False)
                    assert abs(z-bottoms[key]) < .002, (key, 'foundation moved')
                    retained(old, new, key)
            surface = Surface(new)
            for key in ids:
                row, spec = rows[key], specs[key]
                provenance(new, key, row, spec)
                signs(new, key, row, footprints[key])
                ground_contact(new, key, row, spec, surface)
                obstacle_geometry(new, key, row, spec)
    walk_checks(assets, rows, footprints, before)
    if before:
        print('Verified approved map changes:', ', '.join(ids))
    else:
        print('Preflight only: 10 archived studies, 435 existing buildings. No approval or import verified.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--preflight', action='store_true', help='check sources and the existing map')
    mode.add_argument('--before', type=Path, help='asset snapshot immediately before this import')
    parser.add_argument('--assets', type=Path, default=ROOT.parent/'assets', help='map export to check')
    parser.add_argument('--ids', nargs='+', choices=EXPECTED, help='require exactly these changed IDs')
    args = parser.parse_args()
    if not __debug__:
        parser.error('Run without -O. Checks require assertions.')
    if args.ids and len(set(args.ids)) != len(args.ids):
        parser.error('Repeated building ID')
    verify(args.before, args.assets, args.ids)
