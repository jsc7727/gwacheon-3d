"""Read-only checks for the 14 Gail-ro and Gail 1-ro assemblies.

Use --preflight --revision r1 (historical) or r2 to check the isolated copies.
Use --before OLD --assets NEW --ids B_... to check a staged, approved subset.
Only the latter compares imported meshes. Neither mode grants visual approval.
"""

import argparse
import csv
from functools import cache
import hashlib
from pathlib import Path
import re
import sys
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

import numpy as np
import shapely as sh
from contact_audit import Surface
from test_district_views import unchanged
from test_gail_frontages import Detail, archive, raw_meshes, verify_copy
from test_height_links import plan
from test_local_frontages import guidance, wall_axis
from test_south import layer
from test_street_frontages import BLENDER, digest, obstacle_geometry, retained, shell
from test_studies import ROOT, SRC, compare_bodies, gis_snapshot, load, scene, verify_city
from walk import polygon

BATCH = '20261216-foothills'
BASE = BLENDER / 'review-queue' / BATCH
FIRST = BASE / 'r1'
FIRST_SHA = '6ab01d580c531373d7466bb5bd49ff3f2162d16231cf035fb80446ab384de3ce'
R2_SHA = '752699846d9240a1fc387e67e573f37b5fdf56333bd460c3a52f7acbee84c26a'
BASELINE_SHA = '44d27e23497594b33c352a9aa0d9e087a1872b43f55b4ce81c1a2c58eef80895'
# Ground estimate, register height, storeys, model profile and the frozen roof
# test. For pitched solids this is the eave height of the finish. For flat
# ones it is the ratio of the inset roof finish to the building footprint.
BUILDINGS = {
    'B_6040': (59.7743, 9.85, 3, 'gail19_recess', .773173),
    'B_11892': (59.262, 10.95, 3, 'banya_brick', .792348),
    'B_459': (60.3879, 12.4, 3, 'gail22_balconies', .763498),
    'B_3969': (59.1191, 11.8, 4, 'gail23_terraces', .769057),
    'B_458': (60.065, 9.85, 3, 'gail_blue_canopy', .744192),
    'B_456': (60.1099, 7.9, 2, 'gail_blue_eaves', .766414),
    'B_8309': (62.776, 14.8, 4, 'solheim_east', 11.958904),
    'B_8308': (63.0449, 15.0, 4, 'solheim_west', 13.327277),
    'B_13971': (61.9947, 8.8, 1, 'gail21_basketball', 6.984042),
    'B_417': (64.9039, 9.1, 2, 'gail22_projecting_bay', 7.221008),
    'B_8005': (65.8758, 10.83, 3, 'maple_village_sawtooth', .584328),
    'B_3531': (64.3395, 10.44, 3, 'gail_26_twin_gables', 8.279582),
    'B_429': (62.3391, 11.68, 3, 'gail1_yellow_house', 9.259171),
    'B_11460': (63.713, 11, 3, 'gail1_white_terrace', .835056),
}
RENAMES = {'gail_blue': 'gail_blue_details', 'solheim': 'solheim_details'}
# The two address sources have different unit fields for these footprints.
# Do not turn the title's "A" or "1" into a new sign or map label.
UNITS = {'B_3531': ('', 'A'), 'B_429': ('', '1')}


def frozen():
    """Verify r1 independently of later edits to the dedicated generators."""
    assert digest(FIRST / 'queue.json') == FIRST_SHA, 'changed r1 manifest'
    original = load(FIRST / 'queue.json')
    assert original['batch'] == BATCH
    assert digest(FIRST / 'district.blend') == original['districtSHA256']
    for rel, sha in original['inputs'].items():
        file = Path(rel)
        if file.suffix == '.blend':
            path = ROOT.parents[1] / rel
            if digest(path) != sha:
                path = BASE.parent / 'baselines' / sha / file.name
        elif file.parent.name == 'generated':
            path = SRC / file.name
        else:
            path = FIRST / 'sources' / file.name
        assert digest(path) == sha, (rel, 'r1 source changed')
    assert [row['id'] for row in original['entries']] == list(BUILDINGS)
    for item in original['entries']:
        assert item['file'] == item['id'] + '.blend' and digest(FIRST / item['file']) == item['sha256']
    return original


def reviewed(original, folder):
    """current verifies the live inputs, parent archive, district, copies and decisions."""
    sys.path.insert(0, str(BLENDER))
    from draft_queue import batches
    from review_status import current

    recipe = batches()[BATCH]
    pairs = [[RENAMES.get(m, m), stem, ids] for m, stem, ids in original['recipe']['sources']]
    assert recipe == dict(sources=pairs, keep=[], bankGrowth=False)
    assert folder == BASE / 'r2' and digest(folder / 'queue.json') == R2_SHA, 'unverified assembly revision'
    entries = {item['id']: item for item in current(BATCH, recipe, verify=True)}
    assert list(entries) == list(BUILDINGS) and all(item['folder'] == folder for item in entries.values())
    # No unrelated code, GIS files, baseline building shells or shared font
    # may be silently dropped or changed. A new dependency must be examined.
    old = original['inputs']
    new = load(folder / 'queue.json')['inputs']
    editable = {'apps/blender/Gwacheon-Real.blend'}
    for module, stem, _ in pairs:
        editable.update(('apps/blender/' + module + '.py', 'packages/gis/' + stem + '-review.json'))
    assert editable <= new.keys()
    assert new.keys() == old.keys() | editable, 'dependency inventory changed'
    for name in new.keys() - editable:
        assert old[name] == new[name], (name, 'shared input changed')
    return entries


@cache
def original_sha(name):
    assert name in ('register.csv', '15146680.zip', '15144894.zip', '15145195.zip')
    return digest(ROOT / 'source' / name)


def registration(k, row, title, doc):
    ref = doc.get('gis') or doc['lot']
    grade, height, floors, _, roof = BUILDINGS[k]
    assert (row['groundM'], row['height'], row['floors'], row['pitched']) == (grade, height, floors, roof > 1), k
    assert ref['register'] == row['register'] == title['id'], k
    assert float(title['height']) == height and int(title['floors']) == floors, k
    road = {'412903195002': '가일로', '412903195001': '가일1로'}[title['street']]
    main, sub = int(title['main']), int(title['sub'] or 0)
    assert row['address'] == f'{road} {main}' + (f'-{sub}' if sub else ''), k
    assert (row['unit'], title['unit']) == UNITS.get(k, (title['unit'], title['unit'])), k
    pnu = '41290' + title['dong'] + '1' + title['lot'] + title['lotSub']
    if 'buildingCode' in ref:
        assert ref['buildingCode'].startswith(pnu) and ref['municipalNumber'] == k[2:], k
    else:
        assert ref['pnu'] == pnu, k
    for field, target in [('crs', 'EPSG:5186'), ('origin', [198450, 534750]), ('height', height),
                          ('heightM', height), ('floors', floors), ('groundM', grade),
                          ('centroidEPSG5186', row['centroid']), ('unit', row['unit'])]:
        if field in ref:
            assert ref[field] == target, (k, field)
    assert next(ref[n] for n in ('areaM2', 'footprintM2', 'baseMeshAreaM2') if n in ref) == row['area'], k
    files = dict(doc.get('sourceSHA256', {}))
    for field in ('sha256', 'sourceSha256', 'sourceSHA256'):
        files.update(ref.get(field, {}))
    if 'sources' in ref:
        for src in ref['sources']:
            files[src['url'].split('/')[-2] + '.zip'] = src['sha256']
        files['register.csv'] = ref['registerExtractSHA256']
        assert ref['meshSHA256'] == digest(SRC / 'meshes.json'), k
    assert {'register.csv', '15146680.zip', '15144894.zip'} <= files.keys(), k
    for name, sha in files.items():
        assert original_sha(name) == sha, (k, name)


def evidence(k, doc, old, updated):
    assert doc['scope'] == 'visible' and doc['sign'] == ('34' if updated and k == 'B_11460' else old['sign']), k
    for field in ('date', 'view', 'url', 'note', 'limits', 'roofPhoto', 'rearEvidence', 'otherViews', 'estimatesM'):
        assert doc[field], (k, field)
    assert '2026-04' in doc['date'] and '2026-06' in doc['date'], k
    urls = [doc['url']] + [url for _, _, url in doc['otherViews']]
    assert any('map.kakao.com/?panoid=' in url for url in urls), k
    assert any('map.naver.com/' in url and '&p=' in url for url in urls), k
    assert any('TYPE_SKYVIEW' in url for url in urls), k
    assert any('map.naver.com/' in url and ',dh' in url for url in urls), k
    assert doc['obstacles'] == old['obstacles'] and len(doc['obstacles']) == int(k == 'B_459'), k
    assert not doc.get('viewStart'), k
    fit = doc['groundFit']
    assert fit['baseEmbedM'] == (.012 if k in ('B_458', 'B_456') else .022), k
    assert fit['sampleMaxSpacingM'] == .15 and fit['limits'], k
    review = doc['reviewQueue']
    assert review['status'] == 'pending' and review['blenderChecked'] is False, k
    assert review['check'] and len(review['views']) >= 3 and len({v[0] for v in review['views']}) == len(review['views']), k
    for p in doc.get('photos', []):
        assert p['url'].startswith('https://') and p['observed'] and p['bytes'] > 0, k
        assert re.fullmatch('[a-f0-9]{64}', p['sha256']), k
    if updated and k in ('B_6040', 'B_429', 'B_11460'):
        field = 'banya' if k == 'B_6040' else 'terraces'
        name = 'gail-banya' if field == 'banya' else 'gail1-terraces'
        proof = load(BASE / 'field' / field / (name + '-review.json'))[k]
        assert proof['photos'] and all(p in doc['photos'] for p in proof['photos']), k
    if updated:
        road_views(k, doc)


def road_views(k, doc):
    # Field sources record observations, not a copy of the panorama. Check
    # that the cited camera and the actual link still describe the same ray.
    views = [*doc.get('roadChecks', []), *doc.get('newRoadViews', []), *doc.get('additionalStreetViews', [])]
    if k in ('B_8309', 'B_8308'):
        views.extend(doc['screenReview']['frames'])
    if k == 'B_429':
        views.extend(dict(url=url, date=date) for _, date, url in doc['otherViews'] if 'panoid=1211805311' in url)
    if k in ('B_459', 'B_3969'):
        views.extend(dict(url=url, date=date) for _, date, url in doc['followUp']['confirmed'])
    if k == 'B_11460':
        # The four elevations and sections are the additional source here.
        assert len(doc['photos']) >= 15 and doc['identification']['source'] == '가온건축 Studio GAON', k
    else:
        assert views, (k, 'no added street evidence')
    for item in views:
        url = urlsplit(item['url'])
        assert url.scheme == 'https' and url.hostname == 'map.kakao.com', (k, url)
        params = parse_qs(url.query)
        assert all(len(params[x]) == 1 for x in ('panoid', 'pan', 'tilt')), (k, url)
        month = item.get('date') or item.get('captured') or item.get('month')
        assert params['panoid'][0].isdigit() and month == '2026-06', k
        if 'panoId' in item:
            assert str(item['panoId']) == params['panoid'][0], k
            for field in ('pan', 'tilt'):
                assert float(params[field][0]) == item[field], (k, field)
        if 'redirectURL' in item:
            assert hashlib.sha256(item['redirectURL'].encode()).hexdigest() == item['redirectSHA256'], k
        for sha in ('captureSHA256', 'sha256', 'viewportScreenshotSHA256'):
            if sha in item:
                assert re.fullmatch('[a-f0-9]{64}', item[sha]), (k, sha)


def records(rows, before, revision):
    original = frozen()
    folder = BASE / revision
    if folder == FIRST:
        assert not before, 'r1 is historical'
        queue = {e['id']: dict(e, folder=folder) for e in original['entries']}
    else:
        queue = reviewed(original, folder)
    manifest = load(folder / 'queue.json')
    if folder != FIRST:
        baseline = BASE / 'baseline/sha256.json'
        assert digest(baseline) == BASELINE_SHA, 'v26 baseline manifest changed'
        reference = load(baseline)
        assert reference['Gwacheon-Real.blend'] == manifest['inputs']['apps/blender/Gwacheon-Real.blend']
    if before:
        for name in ('map.json', 'Gwacheon.glb', 'walk.json', 'walk-grid.bin', 'stops.json'):
            assert digest(before / name) == reference[name], (name, 'not the pre-import v26 map')
        for path in (before / 'generated').glob('*.json'):
            assert digest(path) == manifest['inputs']['packages/gis/generated/' + path.name], path
    with (ROOT / 'source/register.csv').open(encoding='utf-8-sig') as stream:
        titles = list(csv.DictReader(stream))
    index = {r['id']: r for r in titles}
    assert len(index) == len(titles), 'duplicate title ID'
    docs = {}
    for module, stem, ids in manifest['recipe']['sources']:
        file = stem + '-review.json'
        initial, papers = (load(path / 'sources' / file) for path in (FIRST, folder))
        assert papers.keys() == initial.keys() == set(ids)
        for k, doc in papers.items():
            item, row = queue[k], rows[k]
            assert item['address'] == row['address'] and item['source'] == module and item['limits'] == doc['limits'], k
            registration(k, row, index[row['register']], doc)
            evidence(k, doc, initial[k], folder != FIRST)
        docs.update(papers)
    assert docs.keys() == BUILDINGS.keys()
    print(revision, 'verified 14 isolated assemblies, title links, source hashes and recorded evidence')
    return queue, docs


def imported(previous, info, ids, queue):
    assert previous.keys() == info.keys()
    for key in info.keys() - {'buildings'}:
        assert previous[key] == info[key], key
    a, b = previous['buildings'], info['buildings']
    assert a.keys() == b.keys() and len(a) == 435
    changes = {k for k in a if a[k] != b[k]}
    assert changes, 'no frontage imported'
    assert changes <= BUILDINGS.keys(), ('unrelated changes', changes - BUILDINGS.keys())
    if ids:
        assert set(ids) == changes, ('selection mismatch', changes ^ set(ids))
    for k in changes:
        assert queue[k]['status'] == 'approved' and queue[k]['folder'] == BASE / 'r2', (k, 'not approved')
        for field in (a[k].keys() | b[k].keys()) - {'architectureReview', 'observed'}:
            assert a[k][field] == b[k][field], (k, field)
    return sorted(changes)


def provenance(glb, k, row, doc):
    extra = glb.nodes[k]['extras']
    arch, obs = row['architectureReview'], row['observed']
    assert extra['profile'] == BUILDINGS[k][3] and extra['front_grade_estimate'] and extra['roof_approximate'], k
    counts = {'B_458': 6, 'B_456': 3, 'B_8309': 11, 'B_8308': 9, 'B_429': 9, 'B_11460': 23}
    if k in counts:
        assert extra['street_walls'] == counts[k], (k, 'wrong number of wall runs')
    fields = ('view', 'scope', 'url', 'date', 'limits', 'rearEvidence', 'roofPhoto', 'groundFit',
              'estimatesM', 'obstacles', 'viewStart', 'displayName')
    assert arch == {'districtStudy': '2026-12-frontage', **{f: doc[f] for f in fields if f in doc}}, k
    assert extra['design_reference'] == doc['url'] and extra['observation_limits'] == doc['limits'], k
    assert doc['sign'] == obs['sign'] == extra.get('observed_sign', ''), k
    assert obs['addressSource'] == doc.get('addressSource', doc['url']) and doc['note'] in obs['note'], k
    assert all(v in obs['otherViews'] for v in doc['otherViews']), k


def retained_parts(folder, k):
    """Compare actual packed positions and face indices with the frozen r1."""
    old, new = raw_meshes(FIRST, k), raw_meshes(folder, k)
    changed = {name for name in old.keys() | new.keys() if old.get(name) != new.get(name)}
    allowed = tuple(k + '_' + layer + '_' for layer in ('Facade', 'Glazing', 'Detail', 'Trim'))
    signs = {n for n in changed if n.startswith(k + '_Sign_')}
    assert all(n.startswith(allowed) for n in changed - signs), (k, 'unrelated parts', changed - signs)
    if k == 'B_8309':
        name = k + '_Sign_Brass'
        assert signs == {name} and old[name][1] == new[name][1], (k, 'A sign topology')
        p, q = (np.frombuffer(m[name][0], '<f4').reshape(-1, 3).astype(float) for m in (old, new))
        assert p.shape == q.shape and np.allclose(q - p, [-3.64086683, -.14949850, 0], atol=.0001, rtol=0), k
    elif k == 'B_13971':
        assert signs == {k + '_Sign_' + mat for mat in ('Frame', 'Ochre', 'Obsidian', 'Navy')}, k
    elif k == 'B_11460':
        assert signs == {k + '_Sign_Alu'}, k
    else:
        assert not signs, (k, 'unplanned lettering change', signs)
    assert changed - signs, (k, 'missing fabrication changes')


def roof_cover(glb, k, row, footprint):
    z = row['groundM'] - 55
    triangles = layer(glb, k, 'Roof', z)
    heights = triangles[:, :, 2]
    cover = plan(triangles)
    reference = BUILDINGS[k][-1]
    if row['pitched']:
        assert abs(heights.min() - reference) < .001 and abs(heights.max() - row['height'] - .032) < .001, k
        assert cover.symmetric_difference(footprint).area < .04, (k, 'pitched roof footprint')
    else:
        assert np.allclose(heights, row['height'] + .065, atol=.001, rtol=0), k
        assert footprint.buffer(.001).covers(cover) and abs(cover.area / footprint.area - reference) < .0001, k


class Frontage:
    """Pavement samples are independent of cameras, photos and wall metadata.

    Vertex numbers are directed bottom edges of generated/meshes.json. The
    source .blend stores coordinates about each centroid. In both modes we
    test the same axes in district metres against actual exported ground.
    """
    coords = Detail.coords
    strip = Detail.strip

    def __init__(self, k, mesh, row, doc, surface, points, updated):
        self.k, self.grade, self.points = k, row['groundM'] - 55, points
        self.updated = updated
        self.obstacles = doc['obstacles']
        self.embed = doc['groundFit']['baseEmbedM']
        self.surface = surface
        if k in ('B_458', 'B_456'):
            # xiella.Wall clips positive grade deltas at the plinth.
            self.surface = SimpleNamespace(heights=lambda xy: np.minimum(surface.heights(xy), self.grade))
        self.axes = {}
        self.gaps, self.cache = [], {}
        self.footprint = polygon(mesh)
        self.mesh = mesh

    def edge(self, i, j):
        key = (i, j)
        if key not in self.axes:
            a, u, n, w = self.axes[key] = wall_axis(self.mesh, key)
            middle = a + u * w / 2
            assert self.footprint.boundary.distance(sh.Point(middle)) < .002, (self.k, key)
            assert self.footprint.contains(sh.Point(middle - n * .01)), (self.k, key, 'inward normal')
        return self.axes[key][-1]

    def point(self, edge, part, x, d, z):
        self.edge(*edge)
        distance = abs(self.coords(edge, part) - [x, d, z]).max(axis=1).min()
        assert distance < .002, (self.k, edge, part, 'missing vertex', x, d, z, distance)

    def base(self, edge, part, d, top, left=0, right=0):
        self.strip(edge, part, left, self.edge(*edge) - right, d, top)

    def contact(self):
        k, b = self.k, self.base
        if k == 'B_6040':
            b((3, 5), 'Facade_Building', .054, 2.689, right=.063)
            b((5, 15), 'Facade_Obsidian', .072, 2.73, left=.041)
            b((15, 14), 'Facade_Building', .054, 2.689)
            b((14, 13), 'Facade_Shade', .079, 2.71, left=1.292)
        elif k == 'B_11892':
            for edge in ((4, 3), (3, 5), (5, 9)):
                b(edge, 'Facade_WhiteBrick', .057, 10.913)
                b(edge, 'Detail_Concrete', .077, .112)
        elif k == 'B_459':
            b((16, 15), 'Facade_Brick', .046, 12.331)
            b((17, 11), 'Facade_Obsidian', .087, 12.308)
            b((10, 9), 'Facade_Brick', .045, 12.344)
            if self.updated:
                b((4, 3), 'Facade_Brick', .044, 12.343)
            # The right-hand level tread is deliberately above the TIN.
            w = self.edge(10, 9)
            self.strip((10, 9), 'Detail_Building', 1.323, w - 1.351, .487, -.201)
            # The ring includes the nosing, which projects 10 mm past the stone.
            a, u, n, _ = self.axes[10, 9]
            ring = (np.asarray(self.obstacles[0]) - a) @ np.column_stack((u, n))
            limits = [[1.276, .048], [w - 1.304, .048], [w - 1.304, .521], [1.276, .521]]
            assert np.allclose(ring, limits, atol=.00001, rtol=0), (k, 'step collision envelope')
            for x in (1.276, w - 1.304):
                self.point((10, 9), 'Detail_PearlWhite', x, .048, -.14)
                self.point((10, 9), 'Detail_PearlWhite', x, .511, -.14)
            for x in (1.316, w - 1.353):
                self.point((10, 9), 'Detail_Alu', x, .521, -.165)
        elif k == 'B_3969':
            b((7, 4), 'Facade_Concrete', .05, 11.757)
            if self.updated:
                b((4, 3), 'Facade_Shade', .071, 2.663, .018, .018)
                b((3, 9), 'Facade_Concrete', .041, 11.713)
                self.strip((3, 9), 'Facade_Shade', 7.615, 9.085, .121, 11.543)
        elif k == 'B_458':
            b((15, 12), 'Facade_PearlWhite' if self.updated else 'Facade_Concrete', .009, 9.838)
            self.edge(5, 7)
            self.strip((5, 7), 'Facade_Smoked', .334, 2.183, .131, 2.437)
        elif k == 'B_456':
            b((7, 5), 'Facade_Brick', .044, .169)
            b((7, 5), 'Facade_Concrete', .031, 7.83)
        elif k in ('B_8309', 'B_8308'):
            if k == 'B_8309':
                edge = (27, 26) if self.updated else (23, 22)
                x = 1.887 if self.updated else 2.227
                top = 2.129
            else:
                edge = (3, 25)
                x = self.edge(*edge) - 1.476
                top = 2.331
            b(edge, 'Facade_Obsidian', .065, top)
            if self.updated and k == 'B_8309':
                self.strip(edge, 'Glazing_Smoked', x - .717, x + .717, .155, 1.812)
                b((9, 8), 'Facade_Concrete', .047, .361)
            else:
                self.strip(edge, 'Glazing_Smoked', x - 1.064, x + 1.064, .155, 1.808)
            if self.updated and k == 'B_8308':
                self.edge(25, 24)
                self.strip((25, 24), 'Facade_Obsidian', 0, 8.143, .061, 2.342)
        elif k == 'B_13971':
            b((3, 5), 'Detail_Stone', .103, .207, .002, .002)
            self.edge(8, 3)
            if self.updated:
                self.strip((8, 3), 'Facade_Obsidian', 5.213, 7.035, .112, 2.262)
                mid = self.edge(9, 8) / 2
                self.strip((9, 8), 'Facade_Cover', mid - .438, mid + .438, .151, 2.187)
            else:
                self.strip((8, 3), 'Facade_Obsidian', 6.14, 8.56, .112, 2.612)
        elif k == 'B_417':
            b((15, 14), 'Detail_Stone', .103, .207, .002, .002)
        elif k == 'B_8005':
            b((46, 45), 'Facade_Clay', .057, .052)
            if self.updated:
                b((45, 41), 'Facade_Brick', .051, .067)
                self.strip((46, 45), 'Facade_Shade', 5.336, self.edge(46, 45) - .291, .102, 1.369)
        elif k == 'B_3531':
            b((28, 27), 'Facade_DarkBrick', .06, .249)
            b((22, 21), 'Facade_DarkBrick', .06, .249)
            if self.updated:
                self.strip((22, 21), 'Facade_Shade', .491, 3.117, .117, 1.876)
            else:
                self.strip((22, 21), 'Facade_Shade', .277, 3.724, .117, 2.475)
        elif k == 'B_429':
            b((4, 3), 'Facade_Stone', .075, .251)
            self.strip((4, 3), 'Detail_Frame', 5.462, 6.945, .147, 2.023)
        elif k == 'B_11460':
            b((5, 38), 'Facade_Shade', .064, 3.046)
            b((35, 34), 'Glazing_Smoked', .107, 2.568, 1.596, .128)
            if self.updated:
                b((34, 31), 'Glazing_Smoked', .079, 2.919, .074, .074)
                b((27, 26), 'Facade_PearlWhite', .049, 10.77)
                self.strip((27, 26), 'Glazing_Smoked', 1.011, 1.785, .105, 2.683)
        assert self.gaps, k
        gaps = np.concatenate(self.gaps, axis=1)
        print(f'{k}: {gaps.shape[1]} ground strips, {gaps.min()*1000:.2f}..{gaps.max()*1000:.2f} mm')

    def signs(self, text):
        names = {n for n in self.points if n.startswith(self.k + '_Sign_')}
        assert bool(names) == bool(text), (self.k, 'sign presence')
        for name in names:
            p = self.points[name]
            assert len(p) >= 16 and 0 < p[:, 2].min() < p[:, 2].max() < BUILDINGS[self.k][1], name
            assert sh.contains_xy(self.footprint.buffer(1), *p[:, :2].T).all(), (name, 'detached sign')
        if self.updated and self.k == 'B_13971':
            self.edge(8, 3)
            frame = self.coords((8, 3), 'Sign_Frame')
            for group, expected in (
                (frame[frame[:, 2] > 3], [2.007, 4.657, 3.201, 3.851]),
                (frame[frame[:, 2] < 3], [4.579, 4.805, 2.1025, 2.2555]),
                (self.coords((8, 3), 'Sign_Navy'), [5.178, 6.230, 3.441, 3.617]),
                (self.coords((8, 3), 'Sign_Ochre'), [2.970, 3.228, 3.197, 3.455]),
            ):
                x, d, z = group.T
                assert np.allclose([x.min(), x.max(), z.min(), z.max()], expected, atol=.003, rtol=0), self.k
                assert d.min() > .18 and d.max() < .32, self.k
        if self.updated and self.k == 'B_11460':
            sign = self.coords((5, 38), 'Sign_Alu')
            assert np.allclose((sign.min(0) + sign.max(0)) / 2, [6.516, .241, 1.393], atol=.003, rtol=0), self.k

    def details(self):
        k, p = self.k, self.point
        # Existing parapets stand 100 mm proud on some flat-roofed houses.
        # The panel on no. 23 is the single new detail above that envelope.
        prefixes = tuple(k + '_' + layer + '_' for layer in ('Facade', 'Glazing', 'Trim', 'Detail'))
        highest = max(pts[:, 2].max() for name, pts in self.points.items() if name.startswith(prefixes))
        if self.updated and k == 'B_3969':
            assert abs(highest - 13.221) < .001, k
        else:
            assert highest <= BUILDINGS[k][1] + .101, (k, 'unexpected projecting detail', highest)
        if k == 'B_6040':
            p((5, 15), 'Detail_Obsidian', .008, .274, 2.709)
            if self.updated:
                p((9, 8), 'Glazing_Pane3', 6.982, .093, 4.179)
                p((8, 4), 'Glazing_Smoked', .649, .093, 4.153)
        elif k == 'B_11892' and self.updated:
            for j in range(5):
                p((8, 4), 'Glazing_Shade', .668 + j * 3.612 / 5, .115, 6.472)
            p((8, 4), 'Detail_Frame', 11.324, .118, 10.786)
        elif k == 'B_459' and self.updated:
            p((4, 3), 'Detail_Graphite', 4.048, .252, 8.259)
            p((10, 9), 'Glazing_Pane3', self.edge(10, 9) / 2, .19, 10.631)
        elif k == 'B_3969' and self.updated:
            for i in range(4):
                p((3, 9), 'Glazing_Teal', 7.665, .167, .091 + 2.95 * i)
            # The tilted metal frame is a detail, not the title height.
            p((3, 9), 'Detail_Alu', 7.68, -1.848, 13.221)
            p((3, 9), 'Detail_Alu', 11.68, -.152, 12.465)
        elif k == 'B_458' and self.updated:
            step = self.edge(15, 12) / 15
            course = (9.85 - .063) / 16
            for i in range(15):
                p((15, 12), 'Facade_PearlWhite', i * step + .004, .044, 10 * course + .004)
            for x in (4 * step, 11 * step):
                p((15, 12), 'Glazing_Pane3', x, .084, 13 * course)
                p((15, 12), 'Glazing_Pane0', x, .086, 13 * course)
        elif k == 'B_456' and self.updated:
            p((7, 5), 'Glazing_Pane3', 1.486, .206, 6.172)
            p((3, 7), 'Glazing_Pane2', 5.211, .228, 5.576)
            p((4, 3), 'Glazing_Smoked', 7.429, .113, 4.488)
        elif k == 'B_8309' and self.updated:
            p((27, 26), 'Detail_Graphite', .501, .275, 2.267)
            p((23, 22), 'Detail_Stone', .546, .354, 1.494)
            p((9, 8), 'Glazing_Pane1', 1.355, .112, 3.153)
        elif k == 'B_8308' and self.updated:
            p((8, 5), 'Detail_Zinc', .272, -.29, 14.986)
            p((8, 5), 'Glazing_Smoked', .6, -.389, 13.843)
        elif k == 'B_13971' and self.updated:
            for i in range(4):
                x = self.edge(9, 8) * (i + .5) / 4
                p((9, 8), 'Glazing_Pane1', x - .867, .128, 4.3225)
            p((8, 3), 'Detail_Navy', 4.501, .198, 2.313)
        elif k == 'B_417' and self.updated:
            p((15, 14), 'Glazing_Pane1', .725, 1.058, 4.076)
            # The half-round window belongs on the short return.
            p((10, 9), 'Glazing_Smoked', self.edge(10, 9) / 2, .143, 6.86)
        elif k == 'B_8005' and self.updated:
            p((46, 45), 'Glazing_Pane3', .59, .141, 2.706)
            p((45, 41), 'Detail_Navy', .45, .108, 1.025)
        elif k == 'B_3531' and self.updated:
            p((22, 21), 'Glazing_Pane3', 2.227, .632, 3.447)
            p((22, 21), 'Glazing_Smoked', .248, 1.264, 2.509)
            self.edge(8, 4)
            south = self.coords((8, 4), 'Glazing_Smoked')
            lower = south[(abs(south[:, 1] - .141) < .001) & (abs(south[:, 2] - 8.519) < .001)]
            s = np.unique(lower[:, 0].round(3))
            assert len(s) == 6 and np.allclose(np.diff(s), [.45, .447, .45, .447, .45], atol=.002), k
            assert 1.65 < s.mean() < 1.67, k
        elif k == 'B_429':
            p((4, 3), 'Detail_Stone', 6.204, .806, 3.441 if self.updated else 2.641)
            if self.updated:
                p((4, 3), 'Glazing_Smoked', 5.792, .122, 3.967)
                p((4, 3), 'Glazing_Smoked', 6.204, .122, 8.174)
        elif k == 'B_11460' and self.updated:
            p((5, 38), 'Detail_Bark', 6.349, .254, 1.927)
            for x in (1.128, 7.343, 8.81, 10.302):
                z = 1.405 if x < 3 else .831
                p((3, 5), 'Detail_Frame', x - .235, .166, z + .668)


def walking(assets, rows, footprints, before):
    guidance(assets, rows, footprints, before)
    if not before:
        return
    old, new = load(before / 'walk.json'), load(assets / 'walk.json')
    old_stops, new_stops = load(before / 'stops.json'), load(assets / 'stops.json')
    # The only possible extra obstacle is the documented tread at Gail-ro 22.
    for k in footprints.keys() - {'B_459'}:
        assert old['starts'][k] == new['starts'][k] and old_stops[k] == new_stops[k], (k, 'unexpected move')
    if 'B_459' not in footprints:
        assert old['walls'] == new['walls'] and old['lanes'] == new['lanes'], 'unexpected wall or lane change'
        assert digest(assets / 'walk-grid.bin') == digest(before / 'walk-grid.bin'), 'walking costs changed'


def verify(before, assets, ids, revision):
    info = load(assets / 'map.json')
    rows = info['buildings']
    queue, docs = records(rows, before, revision)
    previous = load(before / 'map.json') if before else None
    keys = imported(previous, info, ids, queue) if before else list(BUILDINGS)
    snapshot = gis_snapshot(SRC)
    meshes = snapshot[2]
    footprints = {k: polygon(meshes[k]) for k in keys}
    with scene(assets) as glb:
        bodies = verify_city(glb, info, *snapshot)
        if before:
            with scene(before) as old:
                prior = verify_city(old, previous, *snapshot)
                assert not compare_bodies(previous, prior, info, bodies)
                counts = unchanged(old, glb, set(keys))
                print('435 GIS bodies preserved. Unchanged nodes and triangles', counts)
                for k in keys:
                    retained(old, glb, k)
                    # No existing sign is scheduled for removal in this batch.
                    assert not any(p['extras']['layer'] == 'Sign' for p in old.parts[k]), (k, 'prior sign')
        surface = Surface(glb)
        for k in keys:
            row, doc = rows[k], docs[k]
            center = np.subtract(row['centroid'], info['origin'])
            folder = queue[k]['folder']
            points = archive(folder, k, center)
            if folder != FIRST:
                retained_parts(folder, k)
            verify_copy(glb, k, row, points, bool(before))
            shell(glb, k, row, meshes[k], footprints[k], False)
            roof_cover(glb, k, row, footprints[k])
            if before:
                provenance(glb, k, row, doc)
                obstacle_geometry(glb, k, row, doc)
                points = {part['name']: np.unique(np.concatenate([
                    xyz.reshape(-1, 3) for _, xyz in glb.triangles(part, row['groundM'] - 55)
                ]), axis=0) for part in glb.parts[k]}
            check = Frontage(k, meshes[k], row, doc, surface, points, folder != FIRST)
            check.contact()
            check.signs(doc['sign'])
            check.details()
    walking(assets, rows, footprints, before)
    if before:
        print('Verified approved foothills map changes', revision, ', '.join(keys))
    else:
        print('Preflight only. No import or visual approval implied.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--preflight', action='store_true')
    mode.add_argument('--before', type=Path)
    parser.add_argument('--assets', type=Path)
    parser.add_argument('--revision', choices=('r1', 'r2'), default='r2')
    parser.add_argument('--ids', nargs='+', choices=BUILDINGS)
    args = parser.parse_args()
    if not __debug__:
        parser.error('Run without -O. Checks use assertions.')
    if args.before and not args.assets:
        parser.error('--before requires --assets')
    if args.before and args.revision == 'r1':
        parser.error('r1 is historical and preflight-only')
    if args.preflight and args.ids:
        parser.error('--ids applies to comparisons only')
    if args.ids and len(args.ids) != len(set(args.ids)):
        parser.error('Duplicate ID')
    verify(args.before, args.assets or ROOT.parent / 'assets', args.ids, args.revision)
