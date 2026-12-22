"""Read-only 20261216-avenue/r2 verification against the preserved v27 city.

--preflight --revision r2 verifies the frozen candidates without granting approval.
--before OLD --assets NEW --ids B_... compares a staged subset with the same v27.
Run under the GIS Python environment with -B. No asset writers or Blender calls.
"""
import argparse
import csv
from pathlib import Path
import sys

import numpy as np
import shapely as sh

from contact_audit import Surface
from test_district_views import unchanged
from test_foothills_frontages import original_sha
from test_gail_frontages import archive, verify_copy
from test_height_links import plan
from test_local_frontages import guidance, wall_axis
from test_south import layer
from test_street_frontages import BLENDER, digest, obstacle_geometry, retained, shell
from test_studies import ROOT, compare_bodies, gis_snapshot, load, scene, verify_city
from walk import polygon

BATCH = '20261216-avenue'
BASE = BLENDER/'review-queue'/BATCH
V27, R2 = BASE/'baseline', BASE/'r2'
V27_SHA = '20ccbf618b5c61f34e3806d557521028ed929b70e608dcd0a82fbed310a132b9'
sys.path[:0] = [str(BASE/'field'), str(BLENDER)]
import check_copies as copies
from draft_queue import batches
from review_status import current

# Model profile, grade-following skirt inset (mm), new grid cells cut by
# each footprint set. Counts are from independent v27 route replays, not surveys.
SITES = {
    'B_13192': ('innosphere_ceramic_fins_and_terraces', 22, 12),
    'B_13611': ('lane12da_evergreen', 22, 4),
    'B_472': ('opera_garden', 22, 31),
    'B_14192': ('gail1_brick_29', 12, 0),
    'B_423': ('gail1_terrace_30', 12, 20),
    'B_447': ('street_garage2', 22, 12),
    'B_7726': ('gail_won_36_1', 12, 0),
    'B_471': ('opera_education_48', 12, 8),
    'B_12891': ('lane6_75_grey_brick', 22, 0),
    'B_13032': ('lane6_74_square_panels', 22, 0),
    'B_3113': ('daero157_workshop', 22, 6),
}
# Only these two frontages move a start and a stop in the v27 replay.
SHIFT = {'B_13192': [780.5, 224.5, 297.7], 'B_3113': [143.5, 433.5, 232.77]}
TIRE_LANE = (154.45, 424.671, 129.968, 439.561)
STREETS = {'412903353552': '과천대로12길', '412904860653': '과천대로12다길',
           '412903195001': '가일1로', '412903195002': '가일로',
           '412903353560': '과천대로6길', '412902000004': '과천대로'}


def baseline(before):
    assert digest(V27/'sha256.json') == V27_SHA, 'changed v27 baseline manifest'
    checks = load(V27/'sha256.json')
    # stage_reviewed copies three generated files and the five map/walk files.
    for folder in {V27, before} - {None}:
        for name in ('map.json', 'Gwacheon.glb', 'walk.json', 'stops.json', 'walk-grid.bin',
                     'generated/map.json', 'generated/meshes.json', 'generated/terrain.json'):
            assert digest(folder/name) == checks[name], (folder, name, 'not v27')
    return load(V27/'map.json')


def evidence(k, row, doc, entry, title):
    assert entry['address'] == row['address'] and entry['limits'] == doc['limits'], k
    assert doc['scope'] == 'visible' and doc['reviewQueue']['status'] == 'pending', k
    assert not doc['reviewQueue']['blenderChecked'] and doc['reviewQueue']['views'], k
    assert all(doc[f] for f in ('view','note','url','date','otherViews','rearEvidence','roofPhoto')), k
    ref = {**doc.get('lot', {}), **doc.get('gis', {})}
    sub = int(title['sub'] or 0)
    address = f"{STREETS[title['street']]} {int(title['main'])}" + (f'-{sub}' if sub else '')
    assert row['address'] == address and row['register'] == title['id'], k
    # Preserve the 11-2 block title, not an invented single cadastral lot.
    if k == 'B_13192':
        assert ref['registeredBlock'] == title['block'] == '지식11-2블록'
    else:
        pnu = '41290' + title['dong'] + '1' + title['lot'] + title['lotSub']
        if k == 'B_3113':
            assert ref['buildingCode'].startswith(pnu) and ref['municipalNumber'] == k[2:]
        else:
            assert ref['pnu'] == pnu, k
    for field in ('register', 'floors', 'groundM'):
        assert ref[field] == row[field], (k, field)
    assert ref.get('height', ref.get('heightM')) == row['height'], k
    for field, target in [('centroid', row['centroid']), ('centroidEPSG5186', row['centroid']),
                          ('origin', [198450, 534750]), ('originEPSG5186', [198450, 534750]),
                          ('crs', 'EPSG:5186'), ('areaM2', row['area']), ('footprintM2', row['area'])]:
        assert ref.get(field, target) == target, (k, field)
    files = dict(doc.get('sourceSHA256', {}))
    for name in ('sourceSHA256', 'sourceSha256', 'sha256'):
        files.update({Path(path).name: value for path, value in ref.get(name, {}).items()})
    if 'sources' in ref:
        files.update({s['url'].split('/')[-2]+'.zip': s['sha256'] for s in ref['sources']})
        files['register.csv'] = ref['registerExtractSHA256']
        assert ref['meshSha256'] == digest(V27/'generated/meshes.json'), k
    for name in ('15146680.zip', '15144894.zip', 'register.csv'):
        assert files[name] == original_sha(name), (k, name)
    assert doc.get('groundFit', {}).get('baseEmbedM', SITES[k][1]/1000) == SITES[k][1]/1000, k


def records(previous, selected):
    # This binds both manifests, individual/district hashes, all 8 keep groups,
    # r2 lettering slots, non-target arrays, the archived v27 GLB and title CSV.
    copies.run(False)
    original_sha.cache_clear()
    with (ROOT/'source/register.csv').open(encoding='utf-8-sig') as f:
        titles = list(csv.DictReader(f))
    index = {r['id']: r for r in titles}
    assert len(index) == len(titles), 'duplicate register PK'
    spec = batches()[BATCH]
    queued = {e['id']: e for e in current(BATCH, spec, verify=True)}
    assert list(queued) == list(SITES) and all(e['folder'] == R2 for e in queued.values())
    for k in selected:
        # current(..., verify=True) validates the approval, every image and
        # its digest. Its rows carry status, not a nested decision object.
        assert queued[k]['status'] == 'approved', (k, 'no r2 approval')
        decision = load(R2/'decisions'/(k+'.json'))
        assert decision['id'] == k and decision['result'] == 'approved' and decision['renders'], k
    _, texts, _ = copies.district(R2)
    archived = texts['map.json']['buildings']
    docs = {}
    for module, stem, keys in spec['sources']:
        rows = load(R2/'sources'/(stem+'-review.json'))
        assert set(rows) == set(keys)
        for k, doc in rows.items():
            assert queued[k]['source'] == module
            old, new = previous['buildings'][k], archived[k]
            fields = {n for n in old.keys() | new.keys() if old.get(n) != new.get(n)}
            assert fields == {'observed','architectureReview'}, (k, fields)
            assert new['architectureReview']['obstacles'] == doc['obstacles'], k
            assert new['architectureReview']['districtStudy'] == '2026-12-frontage', k
            assert new['observed']['sign'] == doc['sign'] and doc['note'] in new['observed']['note'], k
            evidence(k, old, doc, queued[k], index[old['register']])
        docs.update(rows)
    return archived, docs, set(spec['keep'])


def check_delta(previous, info, keys, archived):
    assert info.keys() == previous.keys()
    for field in previous.keys() - {'buildings'}:
        assert info[field] == previous[field], ('unrelated map change', field)
    old, new = previous['buildings'], info['buildings']
    assert old.keys() == new.keys() and len(old) == 435
    changed = {k for k in old if old[k] != new[k]}
    assert changed == set(keys), ('unrequested or missing imports', changed ^ set(keys))
    for k in keys:
        assert new[k] == archived[k], (k, 'map record differs from r2')


def retained_geometry(old, new, k, keep):
    retained(old, new, k)
    def names(glb):
        return {n['name'] for n in glb.parts[k] if n['extras']['layer'] not in copies.LAYERS | {'Sign'}
                or n['name'] in keep}
    fixed = names(old)
    assert fixed == names(new) and {n for n in keep if copies.owner(n) == k} <= fixed, k
    for name in fixed:
        a, b = old.nodes[name], new.nodes[name]
        assert a.get('extras') == b.get('extras'), name
        for (ma, u), (mb, v) in zip(old.triangles(a, 0), new.triangles(b, 0), strict=True):
            assert ma == mb and np.array_equal(u, v), (name, 'retained geometry')


def roof(glb, k, row, footprint):
    grade = row['groundM'] - 55
    if k == 'B_13192':
        # The top outline includes the low western terrace. The solid was
        # stepped before r1. Do not substitute a single flat roof finish.
        body = np.concatenate([t for _, t in glb.triangles(glb.nodes[k], grade)])
        z = body[:, :, 2]
        terrace = plan(body[(abs(z - 9.776) < .001).all(axis=1)])
        cap = plan(body[(abs(z - row['height']) < .001).all(axis=1)])
        assert abs(terrace.area - 9.65*42.689) < .06 and cap.area > 2500, k
        assert terrace.union(cap).symmetric_difference(footprint).area < .04, k
        assert any(n['extras']['layer'] == 'Plant' for n in glb.parts[k]), k
        return
    tri = layer(glb, k, 'Roof', grade)
    cover = plan(tri)
    if row['pitched']:
        assert cover.symmetric_difference(footprint).area < .04, k
        assert abs(tri[:,:,2].max() - row['height'] - .032) < .001, k
    else:
        assert k == 'B_423' and abs(cover.area/footprint.area - .782214) < .0001
        assert np.allclose(tri[:,:,2], row['height']+.065, atol=.001, rtol=0)


def opera_stair(points, mesh, ring):
    a, u, n, _ = wall_axis(mesh, (9, 8))
    expected = ((.32,-.01),(.32,4.07),(3.68,4.07),(3.68,2.42),(11.32,2.42),(11.32,-.01))
    assert np.allclose(ring, [a + x*u + d*n for x,d in expected], atol=.00001, rtol=0)
    p = points['B_472_Detail_Paving']
    local = np.c_[(p[:,:2]-a)@u, (p[:,:2]-a)@n, p[:,2]]
    base = local[:,2].max()
    for j in range(6):
        d = 2.42 + (j+1)*.275
        for x in (.32,3.68):
            assert np.any(np.max(abs(local-[x,d,base-.162*j]),axis=1)<.001), ('missing tread', j)


def frontage(k, points, doc, row, surface, footprint, mesh):
    signs = {n for n in points if n.startswith(k+'_Sign_')}
    assert signs == {k+'_Sign_'+m for m in (copies.OLD[k]+' '+copies.NEW.get(k,'')).split()}, k
    assert bool(signs) == bool(doc['sign']), k
    for name in signs:
        p = points[name]
        assert 0 < p[:,2].min() < p[:,2].max() < row['height'], name
        assert sh.contains_xy(footprint.buffer(2.1), *p[:,:2].T).all(), name
    # Test sampled skirt endpoints on actual v27 triangles, not a guessed
    # door height. Exclude only the known hedge leaf meshes at Gail-ro 48.
    low = np.unique(np.concatenate([p[p[:,2] < 1.5] for n,p in points.items()
                    if n != k and n.split('_')[2] in copies.LAYERS
                    and not n.startswith('B_471_Detail_Leaf')]), axis=0)
    gap = low[:,2] + (row['groundM']-55) - surface.heights(low[:,:2])
    inset = SITES[k][1]/1000
    anchors = np.count_nonzero(abs(gap+inset) < .00035)
    assert np.isfinite(gap).all() and anchors >= 240 and gap.min() >= -.045, (k, anchors, gap.min())
    for i, ring in enumerate(doc['obstacles']):
        shape = sh.Polygon(ring)
        assert shape.is_valid and shape.area > .01, (k, i)
        assert sh.contains_xy(shape.buffer(.01), *low[:,:2].T).sum() >= 3, (k, i, 'low geometry')
    if k == 'B_472':
        ring, = doc['obstacles']
        opera_stair(points, mesh, ring)
    print(k, 'sign groups', len(signs), 'ground anchors', anchors, 'obstacles', len(doc['obstacles']))


def closures(rows, keys):
    """Predict exact closed 1 m cells using the approved rings on the v27 grid."""
    west, south, east, north = load(V27/'walk.json')['bounds']
    prior = np.fromfile(V27/'walk-grid.bin', dtype='u1').reshape(north-south,east-west)
    expected = set()
    for k in keys:
        rings = [sh.Polygon(p) for p in rows[k]['architectureReview']['obstacles']]
        region = sh.set_precision(sh.union_all(rings), .001).buffer(.94, quad_segs=4)
        cells = set()
        if not region.is_empty:
            x0, y0, x1, y1 = region.bounds
            assert west < x0 < x1 < east and south < y0 < y1 < north, k
            j, i = np.mgrid[int(y0-south):int(y1-south)+1, int(x0-west):int(x1-west)+1]
            inside = sh.contains_xy(region, i+west+.5, j+south+.5) & (prior[j,i] != 0)
            cells.update(zip(j[inside], i[inside]))
        assert len(cells) == SITES[k][2] and not cells & expected, (k, 'v27 walk mask', len(cells))
        expected.update(cells)
    return prior, expected


def walking(assets, rows, footprints, before, archived):
    guidance(assets, rows, footprints, before)
    prior_grid, expected_cells = closures(archived, footprints)
    if not before:
        print('Predicted closures for all candidates on v27:', len(expected_cells))
        return
    old, new = (load(p/'walk.json') for p in (before, assets))
    old_stops, stops = (load(p/'stops.json') for p in (before, assets))
    for key in footprints:
        if key in SHIFT:
            assert new['starts'][key] == SHIFT[key] and stops[key] == SHIFT[key][:2], key
        else:
            assert new['starts'][key] == old['starts'][key] and stops[key] == old_stops[key], key
    prior, lanes = (set(map(tuple, data['lanes'])) for data in (old,new))
    expected = prior - {TIRE_LANE} if 'B_3113' in footprints else prior
    assert expected == lanes and len(new['lanes']) == len(lanes), 'unexpected pedestrian lane change'
    tail = 1+old['riverWallCount']
    assert old['walls'][-tail:] == new['walls'][-tail:], 'river or boundary changed'
    grid = np.fromfile(assets/'walk-grid.bin', dtype='u1').reshape(prior_grid.shape)
    closed = set(zip(*np.nonzero(prior_grid != grid)))
    assert closed == expected_cells, ('wrong walk cell delta', len(closed ^ expected_cells))


def verify(before, assets, ids):
    previous = baseline(before)
    archived, docs, keep = records(previous, ids)
    info = load(assets/'map.json')
    if before:
        check_delta(previous, info, ids, archived)
    keys = ids or list(SITES)
    source = gis_snapshot(V27/'generated')
    footprints = {k: polygon(source[2][k]) for k in keys}
    rows = info['buildings']
    with scene(assets) as glb:
        current_bodies = verify_city(glb, info, *source)
        if before:
            with scene(V27) as old:
                prior = verify_city(old, previous, *source)
                assert not compare_bodies(previous, prior, info, current_bodies)
                print('435 bodies retained, unchanged non-target nodes/triangles', unchanged(old, glb, set(keys)))
                for k in keys:
                    retained_geometry(old, glb, k, keep)
        surface = Surface(glb)
        for k in keys:
            row, doc = rows[k], docs[k]
            footprint, mesh = footprints[k], source[2][k]
            shell(glb, k, row, mesh, footprint, False)
            roof(glb, k, row, footprint)
            points = archive(R2, k, np.subtract(row['centroid'],info['origin']))
            verify_copy(glb, k, row, points, bool(before))
            if before:
                extra = glb.nodes[k]['extras']
                assert extra['profile'] == SITES[k][0] and extra['front_grade_estimate'] and extra['roof_approximate'], k
                assert extra['design_reference'] == doc['url'] and extra['observation_limits'] == doc['limits'], k
                assert extra.get('observed_sign','') == doc['sign'], k
                obstacle_geometry(glb, k, row, doc)
                points = {node['name']: np.unique(np.concatenate([t.reshape(-1,3)
                          for _,t in glb.triangles(node,row['groundM']-55)]), axis=0) for node in glb.parts[k]}
            frontage(k, points, doc, row, surface, footprint, mesh)
    walking(assets, rows, footprints, before, archived)
    print('Verified selected approved IDs' if before else 'Preflight only, no approval or transfer', *keys)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--preflight', action='store_true')
    mode.add_argument('--before', type=Path)
    parser.add_argument('--revision', choices=('r2',), default='r2')
    parser.add_argument('--assets', type=Path)
    parser.add_argument('--ids', nargs='+', choices=SITES)
    args = parser.parse_args()
    if not __debug__:
        parser.error('Checks require assertions. Run without -O.')
    if args.preflight and (args.assets or args.ids):
        parser.error('--preflight uses the preserved v27 baseline and all eleven r2 copies')
    if args.before and (not args.assets or not args.ids or len(set(args.ids)) != len(args.ids)):
        parser.error('--before requires --assets and distinct --ids')
    verify(args.before, args.assets or V27, args.ids or [])
