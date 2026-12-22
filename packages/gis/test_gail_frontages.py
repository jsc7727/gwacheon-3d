"""Verify a Gail-ro review copy and an optional approved map delta, read-only.

Run with --preflight [--revision r1] to inspect the available archive.
The stage_reviewed.py invocation is --before OLD --assets NEW --ids B_...
This checks measured model coordinates. It does not certify street imagery.
"""

import argparse
import ast
import csv
import re
import sys
from functools import cache
from math import ceil
from pathlib import Path

import numpy as np
import shapely as sh
from contact_audit import Surface
from test_district_views import unchanged
from test_height_links import plan
from test_local_frontages import guidance, wall_axis
from test_south import layer
from test_street_frontages import BLENDER, digest, obstacle_geometry, retained
from test_studies import (
    ROOT,
    SRC,
    compare_bodies,
    gis_snapshot,
    load,
    scene,
    verify_city,
)
from walk import polygon

BATCH = '20261216-gail'
BASE = BLENDER / 'review-queue' / BATCH
FIRST = BASE / 'r1'
FIRST_SHA = '3706a22b0fabac3d0570ac353286dcead51dccaa3fc6baf801b4858137282d85'
ARCH, OFFICE = 'B_415', 'B_5662'
TEN, ELYSIUM = 'B_3887', 'B_7650'
WOODS, TOWER = 'B_8311', 'B_416'
HAE, HILL = 'B_896', 'B_7847'
SONG, ART = 'B_897', 'B_3051'
HOUSE, CAFE = 'B_8804', 'B_8805'
PAIRS = {
    'gail1_entry': (ARCH, OFFICE),
    'gail1_ten': (TEN, ELYSIUM),
    'gail1_woods': (WOODS, TOWER),
    'gail_villas': (HAE, HILL),
    'gail_galleries': (SONG, ART),
    'spring_village': (HOUSE, CAFE),
}
KEEP = {WOODS + '_' + name for name in ('Sign_Frame', 'Detail_Concrete', 'Detail_Stone')}
# Height and storeys from the linked title, then the model terrain estimate.
EXPECTED = {
    ARCH: (6.4, 2, 58.523, 'street_individual', ''),
    OFFICE: (11.1, 3, 59.8393, 'street_railframe3', ''),
    TEN: (10.58, 3, 61.3746, 'gail10_rear_residence', ''),
    ELYSIUM: (9.3, 3, 60.3995, 'gail10_elysium', 'Elysium · 10-1'),
    WOODS: (11.85, 3, 61.9534, 'gail_wooded', '숲속하우스'),
    TOWER: (8.0, 2, 61.9465, 'gail_stucco', ''),
    HAE: (13.58, 4, 60.8967, 'gail_haeoreum', '빌라트 · 해오름'),
    HILL: (13.45, 3, 65.2702, 'gail_hill_office', ''),
    SONG: (14.35, 3, 64.6997, 'songwa_concrete', ''),
    ART: (7.8, 2, 58.8638, 'galhyeon_white', ''),
    HOUSE: (9.85, 3, 61.5145, 'spring_residence', ''),
    CAFE: (11.0, 3, 61.9769, 'spring_gallery', 'Gallery Café 봄 · SINCE 1998'),
}
EAVES = {ARCH: 5.088, WOODS: 9.393, HILL: 10.657, HOUSE: 7.814}
CLIP = {HAE, HILL}
# Directed, basal municipal edges, ordered left to right as seen from the street.
EDGES = {
    ARCH: ((9, 4), (3, 5)),
    OFFICE: ((5, 23), (3, 5), (23, 21)),
    TEN: ((18, 15), (15, 14), (14, 10), (4, 3)),
    ELYSIUM: ((21, 23), (13, 10), (16, 11)),
    WOODS: ((13, 12), (9, 8), (4, 3), (5, 15), (15, 13)),
    TOWER: ((14, 10), (9, 4), (3, 5), (39, 38), (24, 11), (11, 21)),
    HAE: ((5, 15), (13, 12)),
    HILL: ((7, 4), (4, 3), (3, 5)),
    SONG: ((3, 5), (7, 4), (4, 3)),
    ART: ((15, 10), (10, 9)),
    HOUSE: ((5, 9), (9, 8)),
    CAFE: ((5, 11), (3, 5)),
}
PANOS = {
    ARCH: 5385,
    OFFICE: 5359,
    TEN: 5353,
    ELYSIUM: 5356,
    WOODS: 5347,
    TOWER: 5332,
    HAE: 2016,
    HILL: 2040,
    SONG: 2024,
    ART: 3247,
    HOUSE: 3733,
    CAFE: 3729,
}


def original(batch, folder=FIRST):
    """Validate the frozen parent without requiring old files in the working tree."""
    sha = digest(folder / 'queue.json')
    q = load(folder / 'queue.json')
    if folder == FIRST:
        assert sha == FIRST_SHA, 'changed r1 manifest'
    else:
        assert folder == BASE / 'r2'
        reasons = {
            ARCH: ('반원창', 'gail415-roof'),
            OFFICE: ('금속문', 'gail8-door'),
            TOWER: ('여덟', 'white18-rear'),
            HAE: ('석재판', 'haeoreum-entry'),
        }
        files = {path.stem: path for path in (folder / 'decisions').glob('*.json')}
        assert reasons.keys() <= files.keys() <= EXPECTED.keys(), 'missing hold or unknown ID'
        for key, path in files.items():
            decision = load(path)
            assert decision['manifestSHA256'] == sha and decision['id'] == key, key
            assert decision['districtSHA256'] == q['districtSHA256']
            assert decision['sha256'] == next(v['sha256'] for v in q['entries'] if v['id'] == key)
            assert decision['result'] == ('held' if key in reasons else 'approved'), key
            if key in reasons:
                reason, image = reasons[key]
                assert reason in decision['note'] and f'renders/{key}/{image}.png' in decision['renders'], key
            assert decision['renders'] and decision['note'].strip(), key
            for ref, checksum in decision['renders'].items():
                assert (folder / ref).resolve().parent == (folder / 'renders' / key).resolve(), ref
                assert ref.endswith('.png') and digest(folder / ref) == checksum, ref
    assert q['recipe'] == batch and q['batch'] == BATCH
    assert digest(folder / 'district.blend') == q['districtSHA256']
    for rel, sha in q['inputs'].items():
        path = Path(rel)
        if path.suffix == '.blend':
            p = ROOT.parents[1] / rel
            if digest(p) != sha:
                p = BASE.parent / 'baselines' / sha / path.name
        elif path.parent.name == 'generated':
            p = SRC / path.name
        else:
            p = folder / 'sources' / path.name
        assert digest(p) == sha, (rel, 'archive changed')
    for entry in q['entries']:
        assert (
            entry['file'] == entry['id'] + '.blend' and digest(folder / entry['file']) == entry['sha256']
        ), entry['id']
    return {item['id']: {**item, 'folder': folder} for item in q['entries']}


def evidence(k, row, doc, title, hashes, r2):
    h, floors, grade, _, sign = EXPECTED[k]
    assert (row['height'], row['floors'], row['groundM']) == (h, floors, grade), k
    assert row['pitched'] == (k in EAVES) and doc['sign'] == sign, (k, 'roof or sign')
    assert doc['scope'] == 'visible' and all(
        doc[x]
        for x in (
            'url',
            'addressSource',
            'view',
            'date',
            'rearEvidence',
            'limits',
            'note',
            'otherViews',
            'groundFit',
            'estimatesM',
        )
    ), k
    assert doc['reviewQueue']['check'] and doc['reviewQueue']['views'], k
    names = set()
    for name, anchor, eye, target, lens, light in doc['reviewQueue']['views']:
        assert name not in names and anchor in ('Ground', k) and 0 < lens < 300, (k, name)
        assert np.isfinite([eye, target, light]).all() and np.linalg.norm(np.subtract(eye, target)) > 0.01, k
        names.add(name)
    urls = [doc['url'], *(v[2] for v in doc['otherViews'])]
    assert any(f'panoid=121180{PANOS[k]}' in url for url in urls), (k, 'view ID')
    if r2:
        additions = {
            ARCH: (5382, 5362),
            OFFICE: (5362, 5373),
            TEN: (2501, 2505),
            ELYSIUM: (5359, 2497),
            WOODS: (2509, 2513, 2505),
            TOWER: (2532, 2528, 2536),
            HAE: (5497, 5494),
            HILL: (2093,),
            SONG: (2016,),
            ART: (3243, 3251),
            HOUSE: (3741,),
            CAFE: (5523, 5526),
        }
        for n in additions[k]:
            assert any(f'panoid=121180{n}' in url for url in urls), (k, n)
        if k in (HILL, SONG):
            assert any(('1208327684' if k == HILL else '1208327687') in url for url in urls), k
        if k in (HOUSE, CAFE):
            assert len(doc['photos']) >= (4 if k == HOUSE else 9), k
    fit = doc['groundFit']
    assert fit['baseEmbedM'] == (0.012 if k in CLIP else 0.022) and fit['sampleMaxSpacingM'] == 0.15, k
    gis = doc.get('lot', doc.get('gis'))
    assert gis['register'] == row['register'] == title['id'], k
    assert (float(title['height']), int(title['floors'])) == (h, floors), k
    for field, value in [
        ('height', h),
        ('heightM', h),
        ('groundM', grade),
        ('floors', floors),
        ('areaM2', row['area']),
        ('footprintM2', row['area']),
        ('origin', [198450, 534750]),
        ('crs', 'EPSG:5186'),
    ]:
        if field in gis:
            assert gis[field] == value, (k, field)
    if 'pnu' in gis:
        assert gis['pnu'] == '41290' + title['dong'] + '1' + title['lot'] + title['lotSub'], (
            k,
            'parcel/title mismatch',
        )
    else:
        assert k in (HOUSE, CAFE) and gis['unit'] == row['unit'] and gis['originalLot'] == '갈현동 354-3', k
    files = doc.get('sourceSHA256') or gis.get('sha256') or gis.get('sourceSha256') or gis['sourceSHA256']
    assert {'15144894.zip', '15146680.zip', 'register.csv'} <= {Path(n).name for n in files}, k
    for n, sha in files.items():
        if n.startswith('https://'):
            assert re.fullmatch('[0-9a-f]{64}', sha)
            continue
        path = (ROOT / n) if '/' in n else (ROOT / 'source' / n)
        if path not in hashes:
            hashes[path] = digest(path)
        assert hashes[path] == sha, (k, n)
    if k == CAFE:
        assert doc.get('obstacleKinds') == ['door', 'door'], k
    for record in doc.get('photos', []):
        assert record['url'].startswith('https://') and re.fullmatch('[0-9a-f]{64}', record['sha256']), k
    obstacles = [sh.Polygon(r) for r in doc.get('obstacles', ())]
    assert len(obstacles) == (2 if k == CAFE else 0) and all(
        p.is_valid and p.area > 0.1 for p in obstacles
    ), k


def entry_repairs(queue, batch):
    """Only the four held facades may change. Check data beyond the scene hash."""
    second = original(batch, BASE / 'r2')
    prior = load(BASE / 'r2/queue.json')
    current = load(BASE / 'r3/queue.json')
    assert prior['recipe'] == current['recipe'] and prior['inputs'].keys() == current['inputs'].keys()
    changed = {name for name, sha in prior['inputs'].items() if current['inputs'][name] != sha}
    assert changed == {
        'apps/blender/gail1_entry.py',
        'packages/gis/gail1-entry-review.json',
        'apps/blender/gail1_woods.py',
        'packages/gis/gail1-woods-review.json',
        'apps/blender/gail_villas.py',
        'packages/gis/gail-villas-review.json',
    }, (
        'r3 scope',
        changed,
    )

    def woods_source(path):
        tree = ast.parse((path / 'gail1_woods.py').read_text())
        names = ('wooded', 'rear_stone', 'plaster', 'turret_skin', 'turret_cap')
        pieces = {}
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and node.name in names:
                assert node.name not in pieces, (node.name, 'duplicated tower or woods function')
                pieces[node.name] = ast.dump(node)
        assert pieces.keys() == set(names)
        return pieces, load(path / 'gail1-woods-review.json')[WOODS]

    assert woods_source(BASE / 'r2/sources') == woods_source(BASE / 'r3/sources'), (
        'preserved woods code or evidence'
    )
    assert (
        load(BASE / 'r2/sources/gail-villas-review.json')[HILL]
        == load(BASE / 'r3/sources/gail-villas-review.json')[HILL]
    ), HILL
    for key in (ARCH, OFFICE, TOWER, HAE):
        assert second[key]['sha256'] != queue[key]['sha256'], (key, 'held assembly reused')
    for key in EXPECTED.keys() - {ARCH, OFFICE, TOWER, HAE}:
        previous = raw_meshes(BASE / 'r2', key)
        revised = raw_meshes(BASE / 'r3', key)
        assert previous.keys() == revised.keys(), (key, 'changed parts in entry repair')
        for name in previous:
            assert previous[name] == revised[name], (key, name, 'position or polygon corner changed')
    cap = raw_meshes(BASE / 'r2', TOWER)
    after = raw_meshes(BASE / 'r3', TOWER)
    for suffix in ('Detail_Roof0', 'Detail_Roof1'):
        label = TOWER + '_' + suffix
        assert cap[label] == after[label], (TOWER, suffix, 'cap changed')
    print('r2 holds retained. Other eight assemblies match r3 positions and polygon corners.')


def records(buildings, before, revision):
    sys.path.insert(0, str(BLENDER))
    from review_status import current

    batch = load(BASE.parent / 'batches.json')[BATCH]
    assert not batch['bankGrowth'] and set(batch['keep']) == KEEP
    assert {module: tuple(ids) for module, _, ids in batch['sources']} == PAIRS
    first = original(batch)
    latest = max(
        (p.parent for p in BASE.glob('r*/queue.json') if re.fullmatch('r[1-9][0-9]*', p.parent.name)),
        key=lambda p: int(p.name[1:]),
    )
    assert latest.name in ('r1', 'r2', 'r3'), ('unvalidated revision', latest.name)
    folder = BASE / revision if revision else latest
    if folder == FIRST:
        assert not before, 'r1 is preflight only'
        queue = first
    elif folder != latest or (not before and revision == 'r2' and (folder / 'decisions/B_415.json').exists()):
        assert not before and folder == BASE / 'r2', 'only latest decisions may be imported'
        queue = original(batch, folder)
    else:
        queue = {x['id']: x for x in current(BATCH, batch, verify=True)}
        if folder == BASE / 'r3':
            entry_repairs(queue, batch)
    assert queue.keys() == first.keys() == EXPECTED.keys() == EDGES.keys()
    assert all(v['folder'] == folder for v in queue.values())
    manifest = load(folder / 'queue.json')
    hashes = {}
    for name in ('map.json', 'meshes.json', 'gardens.json', 'terrain.json', 'roof-plan.json', 'street.json'):
        sha = manifest['inputs']['packages/gis/generated/' + name]
        hashes[SRC / name] = digest(SRC / name)
        assert hashes[SRC / name] == sha, name
        if before and (before / 'generated' / name).is_file():
            assert digest(before / 'generated' / name) == sha, name
    with (ROOT / 'source/register.csv').open(encoding='utf-8-sig') as stream:
        titles = {t['id']: t for t in csv.DictReader(stream)}
    docs = {}
    for module, stem, keys in batch['sources']:
        entries = load(folder / 'sources' / (stem + '-review.json'))
        assert entries.keys() == set(keys) and not entries.keys() & docs.keys(), stem
        for k, doc in entries.items():
            rec = queue[k]
            assert (
                rec['source'] == module
                and rec['limits'] == doc['limits']
                and rec['address'] == buildings[k]['address']
            ), k
            evidence(k, buildings[k], doc, titles[buildings[k]['register']], hashes, folder != FIRST)
        docs.update(entries)
    print(folder.name, 'verified 12 archived assemblies, GIS, source hashes and titles')
    return queue, docs


def selected(previous, info, ids, queue):
    assert previous.keys() == info.keys()
    for name in info.keys() - {'buildings'}:
        assert previous[name] == info[name], name
    a, b = previous['buildings'], info['buildings']
    assert a.keys() == b.keys() and len(a) == 435
    changed = {k for k in a if a[k] != b[k]}
    assert changed and changed <= EXPECTED.keys(), ('missing or unrelated changes', changed)
    if ids:
        assert changed == set(ids), ('unexpected selection', changed ^ set(ids))
    for k in changed:
        assert queue[k]['status'] == 'approved' and queue[k]['folder'].name in ('r2', 'r3'), (
            k,
            'not approved',
        )
        for name in (a[k].keys() | b[k].keys()) - {'observed', 'architectureReview'}:
            assert name in a[k] and b[k][name] == a[k][name], (k, name)
    return sorted(changed)


def provenance(glb, k, row, doc):
    extra = glb.nodes[k]['extras']
    arch, obs = row['architectureReview'], row['observed']
    assert arch['districtStudy'] == '2026-12-frontage' and extra['profile'] == EXPECTED[k][3], (k, 'profile')
    for field in (
        'view',
        'url',
        'date',
        'scope',
        'limits',
        'estimatesM',
        'groundFit',
        'rearEvidence',
        'roofPhoto',
        'obstacles',
        'viewStart',
        'displayName',
    ):
        assert arch.get(field) == doc.get(field), (k, field)
    assert extra['design_reference'] == doc['url'] and extra['observation_limits'] == doc['limits'], k
    assert doc['note'] in obs['note'] and obs['addressSource'] == doc['addressSource'], k
    assert all(v in obs['otherViews'] for v in doc['otherViews']), k
    assert doc['sign'] == obs['sign'] == extra.get('observed_sign', ''), k
    assert extra['front_grade_estimate'] and extra['roof_approximate'], k
    wall_counts = {ARCH: 2, OFFICE: 3, HAE: 2, HILL: 3, HOUSE: 3, CAFE: 2}
    if k in wall_counts:
        assert extra['street_walls'] == wall_counts[k], (k, 'observed run count')
    if k == TOWER:
        assert extra['turret_cap_estimate'] and abs(extra['turret_cap_peak_m'] - 9.916) < 0.001, k


@cache
def mesh_reader():
    from importlib.util import module_from_spec, spec_from_file_location

    spec = spec_from_file_location('review_arrays', BLENDER / 'studies/real/lanes-review/rebuild.py')
    reader = module_from_spec(spec)
    spec.loader.exec_module(reader)
    return reader.mesh_arrays


def raw_meshes(folder, k):
    return mesh_reader()({'individualFile': str(folder.resolve() / (k + '.blend')), 'id': k})


def archive(folder, k, center):
    """Use the shared read-only 5.02 mesh decoder. No scene code is run.

    draft_queue centred the individual file on the title centroid and omitted
    Entry and Equipment. Only positions referenced by real polygon corners
    participate. Restore district X,Y and retain plinth-relative Z.
    """
    arrays = raw_meshes(folder, k)
    result = {}
    for label, (buf, corners) in arrays.items():
        name = re.sub(r'\.\d{3}$', '', label)
        assert name not in result and (name == k or name.startswith(k + '_')), name
        pts = np.frombuffer(buf, dtype='<f4').reshape(-1, 3)
        ids = np.frombuffer(corners, dtype='<i4')
        assert len(ids) >= 3 and 0 <= ids.min() <= ids.max() < len(pts), name
        xyz = pts[np.unique(ids)].astype(float)
        assert np.isfinite(xyz).all(), name
        xyz[:, :2] += center
        result[name] = xyz
    return result


def keep_west_and_tower(mesh, center, current):
    """Protect the original west arcade, circular drum and its three lights.
    Rear cladding may share their materials, so compare just the exact
    position sets at these edges in addition to the unchanged cap meshes.
    """
    previous = archive(BASE / 'r2', TOWER, center)
    sections = [
        (14, 10),
        (9, 4),
        (3, 5),
        (31, 39),
        (39, 38),
        (38, 35),
        (35, 34),
        (34, 30),
        (30, 29),
        (29, 25),
    ]

    def protected(assembly):
        selected = {}
        for name, pts in assembly.items():
            visible = np.zeros(len(pts), dtype=bool)
            for edge in sections:
                a, u, n, w = wall_axis(mesh, edge)
                s = (pts[:, :2] - a) @ u
                d = (pts[:, :2] - a) @ n
                # The projected north end of the drum overlaps the east
                # skin at depths above .64 m. Only the 0.3 m reveal and
                # outer coat are part of the protected curved wall.
                depth = 0.69 if edge in sections[:3] else 0.41
                visible |= (s >= -0.001) & (s <= w + 0.001) & (d > 0.01) & (d < depth) & (pts[:, 2] < 8.12)
            if visible.any():
                selected[name] = np.unique(pts[visible], axis=0)
        return selected

    old, new = protected(previous), protected(current)
    assert old.keys() == new.keys(), (TOWER, 'west or curved wall components', old.keys() ^ new.keys())
    for name, pts in old.items():
        assert np.array_equal(pts, new[name]), (name, 'west or curved wall changed')


def positions_match(name, a, b):
    """Account for float32 recentering, UV splits and indexed triangles.

    Use a 0.25 mm grid as a fast lookup, then check the points on bin
    boundaries by distance. Require coverage in both directions.
    """

    def bins(x):
        q = np.ascontiguousarray(np.rint(x * 4000), dtype=np.int32)
        return q.view(np.dtype('V12')).ravel()

    a, b = np.unique(a, axis=0), np.unique(b, axis=0)
    x, y = bins(a), bins(b)
    for left, right, u, v in ((a, b, x, y), (b, a, y, x)):
        missed = left[~np.isin(u, v)]
        if not len(missed):
            continue
        bounds = np.searchsorted(right[:, 0], missed[:, 0, None] + [-0.0002, 0.0002])
        for p, (lo, hi) in zip(missed, bounds, strict=True):
            assert hi > lo and np.max(abs(right[lo:hi] - p), axis=1).min() < 0.0002, (
                name,
                'unmatched vertex',
                p,
            )


def verify_copy(glb, k, row, assembly, imported):
    g = row['groundM'] - 55
    nodes = {
        node['name']: node for node in glb.parts[k] if node['extras']['layer'] not in ('Entry', 'Equipment')
    }
    nodes[k] = glb.nodes[k]
    if imported:
        assert nodes.keys() == assembly.keys(), (k, 'visible mesh set', nodes.keys() ^ assembly.keys())
    fixed = {k, k + '_Foundation_Stone'} | {n for n in nodes if n.startswith(k + '_Roof_') or n in KEEP}
    if k == WOODS:
        assert KEEP <= fixed
    for name in nodes if imported else fixed:
        mats = []
        for mat, t in glb.triangles(nodes[name], g):
            assert name == k or name == k + '_' + nodes[name]['extras']['layer'] + '_' + mat, (k, name, mat)
            mats.append(t.reshape(-1, 3))
        positions_match(name, assembly[name], np.concatenate(mats))


def shell(glb, k, row, footprint):
    g, h = row['groundM'] - 55, row['height']
    body = np.concatenate([t for _, t in glb.triangles(glb.nodes[k], g)])
    for name, t in (
        ('base', body[body[:, :, 2].max(1) < 0.001]),
        ('cap', body[body[:, :, 2].min(1) > 0.001]),
    ):
        assert plan(t).symmetric_difference(footprint).area < 0.04, (k, name)
    base = layer(glb, k, 'Foundation', g)
    z = base[:, :, 2]
    assert z.min() < 0 and abs(z.max() - 0.015) < 0.001, k
    top = base[(z > 0.014).sum(1) == 2]
    rim = sh.multilinestrings(top[top[:, :, 2] > 0.014][:, :2].reshape(-1, 2, 2))
    assert rim.hausdorff_distance(footprint.boundary) < 0.002 and abs(rim.length - footprint.length) < 0.01, k
    roof = layer(glb, k, 'Roof', g)
    finish = plan(roof)
    if k in EAVES:
        assert abs(roof[:, :, 2].min() - EAVES[k]) < 0.002 and abs(roof[:, :, 2].max() - h - 0.032) < 0.001, k
        assert finish.symmetric_difference(footprint).area < 0.04, k
    else:
        assert np.allclose(roof[:, :, 2], h + 0.065, atol=0.001, rtol=0), k
        coverage = {
            OFFICE: 0.75703,
            TEN: 0.73708,
            ELYSIUM: 0.77352,
            TOWER: 0.65427,
            HAE: 0.83924,
            SONG: 0.83983,
            ART: 0.74532,
            CAFE: 0.81145,
        }
        assert (
            footprint.buffer(0.001).covers(finish)
            and abs(finish.area / footprint.area - coverage[k]) < 0.0001
        ), k
    assert not any(p['extras']['layer'] == 'RoofStudy' for p in glb.parts[k]), k


class Detail:
    def __init__(self, k, mesh, b, doc, surface, points, r2, r3=False):
        self.r3 = r3
        self.doc = doc
        self.k, self.grade, self.surface, self.points, self.r2 = k, b['groundM'] - 55, surface, points, r2
        self.axes = [wall_axis(mesh, edge) for edge in EDGES[k]]
        self.width = [axis[3] for axis in self.axes]
        self.embed = doc['groundFit']['baseEmbedM']
        self.cache = {}
        self.gaps = []
        footprint = polygon(mesh)
        for a, u, n, w in self.axes:
            mid = a + u * (w / 2)
            assert footprint.boundary.distance(sh.Point(mid)) < 0.002 and footprint.contains(
                sh.Point(mid - n * 0.01)
            ), k

    def coords(self, i, part):
        if (i, part) not in self.cache:
            p = self.points[self.k + '_' + part]
            a, u, n, _ = self.axes[i]
            self.cache[i, part] = np.column_stack(((p[:, :2] - a) @ u, (p[:, :2] - a) @ n, p[:, 2]))
        return self.cache[i, part]

    def point(self, i, part, x, d, z):
        p = self.coords(i, part)
        assert abs(p - [x, d, z]).max(axis=1).min() < 0.002, (self.k, EDGES[self.k][i], part, x, d, z)

    def strip(self, i, part, l, r, d, head, spacing=0.15):
        a, u, n, _ = self.axes[i]
        pts = self.coords(i, part)
        x = np.linspace(l, r, ceil((r - l) / spacing) + 1)
        xy = a + x[:, None] * u + d * n
        floor = self.surface.heights(xy) - self.grade
        if self.k in CLIP:
            floor = np.minimum(floor, 0)
        match = pts[(abs(pts[:, 1] - d) < 0.001) & (pts[:, 0] >= l - 0.001) & (pts[:, 0] <= r + 0.001)]
        assert len(match) >= 2 * len(x), (self.k, part, 'strip population', len(match), len(x))
        for target in (head, floor - self.embed):
            delta = np.maximum(
                abs(x[:, None] - match[:, 0]), abs(np.broadcast_to(target, x.shape)[:, None] - match[:, 2])
            )
            assert delta.min(axis=1).max() < 0.003, (
                self.k,
                part,
                'strip station',
                i,
                l,
                r,
                d,
                head,
                delta.min(1).max(),
            )
        sill = match[delta.argmin(axis=1), 2]
        xy9 = np.linspace(xy[:-1], xy[1:], 9)
        pavement = self.surface.heights(xy9.reshape(-1, 2)).reshape(xy9.shape[:2]) - self.grade
        if self.k in CLIP:
            pavement = np.minimum(pavement, 0)
        gap = np.linspace(sill[:-1], sill[1:], 9) - pavement
        assert np.isfinite(gap).all() and gap.max() < 0.009, (self.k, 'floating base', i, gap.max())
        self.gaps.append(gap)

    def contact(self):
        k, w, s = self.k, self.width, self.strip
        if k == ARCH:
            s(0, 'Glazing_Smoked', 1.108, 1.412, 0.175, 2.398)
            for i in (0, 1):
                s(i, 'Facade_Stone', 0, w[i], 0.113, 0.194)
        elif k == OFFICE:
            if self.r3:
                entry, post, parking = 0.20 * w[0], 0.74 * w[0], 0.78 * w[0]
                for l, r in ((0.004, 0.357), (entry - 0.357, entry), (post, parking)):
                    s(0, 'Facade_Graphite', l, r, 0.124, 3.444)
                    s(0, 'Facade_Stone', l + 0.035, r - 0.035, 0.182, 0.147)
                s(0, 'Facade_Obsidian', 0.365, entry - 0.365, 0.122, 3.111)
                s(0, 'Facade_Graphite', 0.431, entry - 0.431, 0.147, 2.462)
                for j in range(5):
                    s(
                        0,
                        'Glazing_Smoked',
                        entry + j * (post - entry) / 5 + 0.022,
                        entry + (j + 1) * (post - entry) / 5 - 0.022,
                        0.056,
                        2.512,
                    )
                s(0, 'Facade_Shade', parking, w[0] - 0.012, 0.048, 2.617)
            else:
                for i in range(3):
                    s(
                        0,
                        'Glazing_Pane1' if i == 1 else 'Glazing_Smoked',
                        0.393 + 0.961 * i,
                        0.393 + 0.961 * (i + 1),
                        0.103,
                        2.376,
                    )
            if self.r2:
                s(2, 'Facade_Shade', 0.027, 8.041, 0.071, 3.341)
                for l, r in ((0.004, 0.429), (3.824, 4.256), (7.619, 8.089)):
                    s(2, 'Facade_Concrete', l, r, 0.137, 3.401)
        elif k == TEN:
            for i in range(3):
                s(i, 'Facade_Shade', 0.009, w[i] - 0.009, 0.041, 2.519)
        elif k == ELYSIUM:
            s(1, 'Glazing_Smoked', 0.015, w[1] - 0.015, 0.096, 2.167)
            s(2, 'Glazing_Smoked', 0.015, w[2] - 0.015, 0.096, 2.167)
            x = (w[0] + 0.006) / 2
            for l, r in ((0.252, x), (x, w[0] - 0.246)):
                s(0, 'Glazing_Smoked', l, r, 0.153, 1.673)
        elif k == WOODS:
            for l, r, count in ((0.582, 9.012, 8), (9.732, 14.509, 4)):
                for j in range(count):
                    s(
                        0,
                        'Glazing_Smoked' if j == 7 else 'Glazing_Pane3',
                        l + (r - l) * j / count,
                        l + (r - l) * (j + 1) / count,
                        0.153,
                        2.184,
                    )
        elif k == TOWER:
            s(1, 'Glazing_Smoked', 3.661, 5.028, 0.153, 2.316)
            s(1, 'Detail_Curb', 3.585, 5.102, 0.307, 0.033)
            for i in (0, 1, 2):
                s(i, 'Facade_Frame', 0, w[i], 0.053, 7.946)
            if self.r2:
                for i in (4, 5):
                    s(i, 'Facade_Frame', 0.003, w[i] - 0.003, 0.039, 7.801)
                if self.r3:
                    s(4, 'Facade_Obsidian', 0.447, 2.527, 0.061, 3.497)
                    s(4, 'Facade_Shade', 0.738, 2.243, 0.078, 2.846)
        elif k == HAE:
            s(0, 'Facade_Shade', 0, w[0], 0.025, 2.817)
            if self.r3:
                s(0, 'Trim_Concrete', w[0] * 0.421, w[0] * 0.579, 0.223, self.sign_grade() + 1.64)
            else:
                l, r = w[0] * 0.421 + 0.116, w[0] * 0.579 - 0.116
                for j in range(3):
                    s(
                        0,
                        'Facade_Smoked',
                        l + j * (r - l) / 3 + 0.031,
                        l + (j + 1) * (r - l) / 3 - 0.031,
                        0.131,
                        2.595,
                    )
        elif k == HILL:
            for i in (0, 1):
                s(i, 'Facade_Stone', 0, w[i], 0.054, 3.327)
            if self.r2:
                s(2, 'Facade_Concrete', 0, w[2], 0.047, 10.535)
        elif k == SONG:
            l = w[0] * 0.336
            s(0, 'Facade_Shade', l, w[0] * 0.664, 0.095, 0.454)
            s(0, 'Glazing_Smoked', l + 0.148, l + 0.148 + (2.441 - 0.147 - 0.148) * 0.467, 0.161, 0.012)
            if self.r2:
                s(1, 'Facade_Stone', 0, w[1], 0.052, 14.303)
                s(2, 'Facade_Concrete', 0, w[2], 0.052, 14.306)
        elif k == ART:
            s(0, 'Facade_Building', 0.002, w[0] - 0.002, 0.05, 7.748)
        elif k == CAFE:
            s(0, 'Glazing_Smoked', 5.022, 7.704, 0.104, 2.493)
            if self.r2:
                s(1, 'Facade_Shade', 0.018, 0.65 * w[1], 0.106, 3.13)
                s(1, 'Glazing_Smoked', 0.091, 0.65 * w[1] - 0.077, 0.123, 2.992)
        elif k == HOUSE:
            s(0, 'Facade_Obsidian', 6.719, w[0] - 0.074, 0.106, 2.241)
            if self.r2:
                s(1, 'Facade_Obsidian', 0.036, 9.63, 0.132, 1.917)
        gap = np.hstack(self.gaps)
        print(f'{k} | {gap.shape[1]} ground strips | {gap.min() * 1000:.2f}..{gap.max() * 1000:.2f} mm')

    def sign_grade(self):
        a, u, out, w = self.axes[0]
        sample = a + u * w * 0.5 + out * 0.225
        return min(0.0, self.surface.heights(sample[None, :])[0] - self.grade)

    def signs(self):
        k, w = self.k, self.width
        # Separate the labels even when a single material is shared by
        # different walls. Each tuple gives wall, material, x, depth, z, w, h.
        placements = {
            ELYSIUM: [
                (0, 'Brass', w[0] / 2, 0.384, 2.459, 1.553, 0.322),
                (0, 'Frame', 0.112, 0.355, 1.225, 0.184, 0.103),
            ],
            HAE: [
                (0, 'Brass', w[0] / 2, 0.268, 3.367, 1.121, 0.242),
                (0, 'Brass', w[0] / 2, 0.279, 2.902, 2.143, 0.496),
            ],
            WOODS: [(0, 'Frame', 13.8853, 0.51, 7.43 - 0.62 * j, 0.5, 0.52) for j in range(5)],
            CAFE: [
                (0, 'Light', 1.302, 0.266, 2.565, 1.966, 0.271),
                (0, 'Light', 1.302, 0.267, 2.242, 0.884, 0.094),
            ],
        }.get(k, [])
        if k == HAE and self.r3:
            grade = self.sign_grade()
            placements = [
                (0, 'Brass', w[0] / 2, 0.243, grade + 1.379, 1.121, 0.242),
                (0, 'Brass', w[0] / 2, 0.255, grade + 0.898, 2.143, 0.496),
            ]
        if k == ELYSIUM:
            placements.append((1, 'Brass', w[1] / 2, 0.317, 8.418, 2.13, 0.223))
        actual = {p for p in self.points if '_Sign_' in p}
        assert actual == {k + '_Sign_' + rec[1] for rec in placements}, (k, actual)
        covered = {}
        for i, mat, x, d, z, width, height in placements:
            xyz = self.coords(i, 'Sign_' + mat)
            selected = (abs(xyz - [x, d, z]) < [width / 2 + 0.005, 0.081, height / 2 + 0.005]).all(1)
            glyph = xyz[selected]
            assert len(glyph) > 10 and np.ptp(glyph[:, 0]) > 0.32 * width and np.ptp(glyph[:, 2]) > 0.04, (
                k,
                'label',
                z,
            )
            assert np.allclose((glyph.max(0) + glyph.min(0)) * 0.5, [x, d, z], atol=0.003, rtol=0), (
                k,
                'caption centre',
                z,
            )
            if self.r3 and k == HAE:
                base = self.sign_grade()
                joints = self.coords(0, 'Detail_Zinc')
                mid = w[0] / 2
                seams = joints[
                    (abs(joints[:, 0] - mid) < w[0] * 0.079 + 0.001)
                    & (joints[:, 2] < base + 1.64)
                    & (joints[:, 2] > base + 0.1)
                ]
                assert len(seams) and abs(seams[:, 1].max() - 0.228) < 0.0002, (k, 'front of stone joints')
                back = glyph[:, 1].min()
                gap = back - seams[:, 1].max()
                assert 0.003 <= gap <= 0.006, (k, 'text clearance', d, gap)
                assert abs((glyph[:, 1].max() + back) / 2 - d) < 0.0002, (k, 'text depth', d)
                print(
                    f'{k} lettering at {d * 1000:.0f} mm: back {back * 1000:.3f} mm, seam gap {gap * 1000:.3f} mm'
                )
            covered[mat] = selected if mat not in covered else covered[mat] | selected
        for mat, selection in covered.items():
            assert selection.all(), (k, 'unlocated inscription', mat)
        if k == WOODS:
            backing = self.coords(0, 'Detail_Concrete')
            front = self.coords(0, 'Sign_Frame')
            assert front[:, 1].min() > backing[:, 1].max(), (k, 'recessed letters')
        if k == HAE and self.r3:
            letters = self.coords(0, 'Sign_Brass')
            assert letters[:, 1].max() > 0.239 and letters[:, 2].max() < self.sign_grade() + 1.64, (
                k,
                'low stone lettering',
            )
        if k == CAFE:
            assert self.coords(0, 'Sign_Light')[:, 1].min() > 0.229, k

    def dormers(self, roof):
        """Intersect each curved hood with the unchanged south pitch.

        Solve from the actual GLB triangles, not the title peak or a
        guessed wall height. The two frames have slightly different axes.
        """
        normal = np.cross(roof[:, 1] - roof[:, 0], roof[:, 2] - roof[:, 0])
        valid = abs(normal[:, 2]) > 0.0001
        pitch = roof[valid][normal[valid, 1] / normal[valid, 2] < -0.1].reshape(-1, 3)
        a = np.column_stack((pitch[:, :2], np.ones(len(pitch))))
        plane, _, rank, _ = np.linalg.lstsq(a, pitch[:, 2], rcond=None)
        assert rank == 3 and abs(a @ plane - pitch[:, 2]).max() < 0.001, 'south pitch'
        for i, (origin, u, out, width) in enumerate(self.axes):
            x = width * (0.6 if i == 0 else 0.5)

            def height(station, depth, origin=origin, u=u, out=out):
                return np.r_[origin + u * station + out * depth, 1.0] @ plane

            # r2 held evidence should still have its original below-eave
            # half-round glass. In r3 those panes must not remain in place.
            old = self.points.get(self.k + '_Facade_Pane3')
            if old is not None:
                old = self.coords(i, 'Facade_Pane3')
                mask = (
                    (abs(old[:, 0] - x) < 0.875)
                    & (abs(old[:, 1] - 0.202) < 0.001)
                    & (old[:, 2] > 4.013)
                    & (old[:, 2] < 4.95)
                )
                assert mask.any() != self.r3, (self.k, 'wall arch', i)
            if not self.r3:
                continue
            front = -0.249
            sill = height(x, front) + 0.129
            slope = -out @ plane[:2]
            assert 0.22 < slope < 0.31 and 5.20 < sill < 5.51, (self.k, 'sill', i, sill)
            self.point(i, 'Glazing_Smoked', x, front, sill)
            hood = np.vstack([self.coords(i, 'Detail_' + m) for m in ('Bark', 'Earth')])
            for theta in np.linspace(0, np.pi, 37):
                c, s = np.cos(theta), np.sin(theta)
                self.point(i, 'Glazing_Smoked', x + 0.752 * c, front, sill + 0.752 * s)
                station = x + 0.846 * c
                crown = sill + 0.846 * s
                back = front - (crown - height(station, front)) / (slope + 0.048)
                assert back < front - 0.2 and crown < 6.4, (i, crown, back)
                self.point(i, 'Detail_Zinc', station, front, crown)
                seam = [station, back, height(station, back)]
                assert abs(hood - seam).max(axis=1).min() < 0.002, (i, 'hood seam', seam)
            self.point(i, 'Detail_Zinc', x - 0.877, front + 0.122, sill - 0.079)

    def white_rear(self):
        # The former two-by-two template on both straight rear walls
        # included eight large panes with the same face offset.
        hit = self.point
        for i in (4, 5):
            for material in ('Pane1', 'Pane2', 'Pane3'):
                name = 'Facade_' + material
                if self.k + '_' + name not in self.points:
                    continue
                p = self.coords(i, name)
                stale = (
                    (abs(p[:, 1] - 0.09) < 0.001)
                    & (p[:, 0] > 0.17)
                    & (p[:, 0] < self.width[i] - 0.17)
                    & (p[:, 2] > 0.89)
                    & (p[:, 2] < 7.51)
                )
                assert not stale.any(), (self.k, i, 'template pane on new rear face')
            start = self.width[i] - 1.272 if i == 4 else 0.023
            hit(i, 'Glazing_Smoked', start + 0.028, 0.141, 2.848)
            x = self.width[i] - 1.414 if i == 4 else 1.414
            hit(i, 'Detail_Brass', x, 0.594, 2.158)
            hit(i, 'Detail_Ochre', x, 0.587, 2.216)
        for j in range(3):
            hit(4, 'Detail_Stone', 0.523, 0.154 - 0.025 * j, 0.277 + 0.092 * j)
            hit(5, 'Detail_PearlWhite', 2.292, 0.153, 1.037 + 0.656 * j)
        hit(4, 'Glazing_Smoked', 0.547, 0.141, 5.818)
        # Confirm the flue as separate from the retained turret and cap.
        hit(4, 'Detail_DarkBrick', 2.027, 0.303, 8.141)
        hit(4, 'Detail_Obsidian', 1.956, 0.303, 8.221)

    def west_entry(self):
        """No. 8 has a narrow metal door, five adjacent panes and a solid
        shadow to the right. The raised upper framing stands proud of glass.
        """
        a, u, out, w = self.axes[0]

        def ground(x, d):
            return self.surface.heights((a + x * u + d * out)[None, :])[0] - self.grade

        hit = self.point
        hit(0, 'Glazing_Pane3', 0.582, 0.18, ground(0.676, 0.169) + 0.372)
        handle = 0.2 * w - 0.572
        hit(0, 'Detail_Alu', handle - 0.017, 0.23, ground(handle, 0.184) + 0.835)
        hit(0, 'Facade_Obsidian', 0.78 * w, 0.054, 2.615)
        left, right = 0.59 * w, 0.97 * w
        pitch = (right - left) / 7
        inside = left + pitch
        aperture = (9.462 - 3.445 - 3 * 0.5) / 2
        for y in (3.445, 3.945 + aperture, 8.962):
            for j in range(7):
                hit(0, 'Detail_Stone', left + j * pitch + 0.007, 0.454, y + 0.007)
        for bottom in (3.945, 4.445 + aperture):
            for i in range(5):
                for x in (left, right - pitch):
                    hit(0, 'Detail_Stone', x + 0.007, 0.454, bottom + i * aperture / 5 + 0.007)
            for j in range(3):
                hit(
                    0,
                    'Glazing_Pane3' if j else 'Glazing_Pane1',
                    inside + j * 5 * pitch / 3 + 0.021,
                    0.269,
                    bottom + 0.061,
                )
        for x in (0.694 * w, 0.866 * w):
            hit(0, 'Detail_Zinc', x, 0.492, 11.055)
        for start in (-0.877, 0.023):
            hit(0, 'Glazing_Smoked', 0.78 * w + start, 0.17, 9.827)

    def geometry(self):
        k, w, hit = self.k, self.width, self.point
        if k == ARCH:
            for i, x in ((0, w[0] * 0.6), (1, w[1] / 2)):
                hit(i, 'Detail_Sand', x - 1.447, 0.457, 3.187)
                hit(i, 'Glazing_Teal', x - 1.208, 0.371, 0.754)
                for j in range(5):
                    hit(i, 'Detail_Sand', x - 1.249 + 0.615 * j, 0.401, 3.044)
            hit(0, 'Detail_Steel', 0.111, 0.211, 2.529)
        elif k == OFFICE:
            if self.r3:
                self.west_entry()
            else:
                for z in (3.844, 6.781):
                    for j in range(3):
                        hit(0, 'Glazing_Pane3' if j else 'Glazing_Pane1', 5.203 + 1.365 * j, 0.336, z + 0.083)
            if self.r2:
                for x, mat in ((9.182, 'Teal'), (12.559, 'Smoked')):
                    hit(2, 'Glazing_' + mat, x, 0.095, 0.454)
                for x, z in (
                    (0.908, 4.463),
                    (4.911, 4.463),
                    (8.858, 4.463),
                    (12.556, 4.463),
                    (1.141, 7.749),
                    (5.694, 7.749),
                    (10.781, 7.749),
                    (2.186, 9.648),
                ):
                    hit(2, 'Glazing_Pane0', x + 0.021, 0.086, z + 0.037)
                for x in (8.739, 12.622):
                    hit(2, 'Glazing_Pane3', x + 0.021, 0.086, 9.371)
                hit(2, 'Detail_Graphite', 0.017, 0.181, 3.134)
        elif k == TEN:
            for z in (3.831, 6.977):
                hit(0, 'Glazing_Pane3', 0.615, 0.141, z + 0.034)
                hit(2, 'Glazing_Smoked', 0.477, 0.141, z + 0.4)
            if self.r2:
                split = 0.65 * w[3]
                for i in range(2):
                    hit(3, 'Glazing_Smoked', split - 2.057 + i * 1.473 / 2, 0.401, 7.805)
                hit(3, 'Glazing_Pane3', split + 0.871, 0.141, 7.116)
                hit(3, 'Glazing_Smoked', split + 0.875, 0.149, 7.126)
                hit(3, 'Detail_Frame', 0.142, 1.072, 6.358)
                for z in (9.863, 10.156, 10.414):
                    hit(3, 'Detail_Alu', split - 0.018, 0.499, z - 0.001)
        elif k == ELYSIUM:
            hit(0, 'Detail_Blue', 0.006, 0.332, 1.114)
            hit(2, 'Glazing_Smoked', 0.366, 0.141, 3.003)
            hit(1, 'Detail_Ivory', 0.228, 0.284, 8.536)
        elif k == WOODS:
            for z in (3.791, 6.621):
                mat = 'Glazing_Pane0' if z < 5 else 'Glazing_Pane3'
                for x, y in (
                    (0.984, 0.312),
                    (4.15, 0.646),
                    (6.042, 1.11),
                    (7.692, 0.375),
                    (10.699, 0.056),
                    (14.818, 0.377),
                ):
                    hit(0, mat, x + 0.028, 0.141, z + y + 0.034)
            if self.r2:
                for i in (1, 2, 3, 4):
                    hit(i, 'Facade_PearlWhite', 0.006, 0.050, 4.026)
                    trim = self.coords(i, 'Detail_Zinc')
                    edge = trim[
                        (abs(trim[:, 1] - 0.283) < 0.002)
                        & (trim[:, 0] >= -0.002)
                        & (trim[:, 0] <= w[i] + 0.002)
                    ]
                    assert len(edge) >= 4 and edge[:, 2].max() > 9.3, (k, 'eave', i)
                for j in range(6):
                    hit(4, 'Detail_Obsidian', w[4] - 0.399 + 0.067 * j, 0.234, 9.015)
                hit(4, 'Detail_Frame', w[4] - 4.135, 0.147, 10.879)
        elif k == TOWER:
            for j in range(3):
                hit(1, 'Detail_Alu', 3.584, 0.318 - j * 0.057, 0.055 + j * 0.089)
            hit(2, 'Glazing_Pane1', w[2] * 0.5 - 0.0005, 0.141, 7.651)
            if self.r2:
                for z in (1.487, 3.914, 6.341):
                    for x in (w[3] * 0.5 - 0.225, w[3] * 0.5 + 0.225):
                        for h in (z - 0.225, z + 0.225):
                            hit(3, 'Glazing_Shade', x, 0.156, h)
                    hit(3, 'Detail_Ivory', w[3] / 2 - 0.347, 0.256, z + 0.357)
                if self.r3:
                    self.white_rear()
                else:
                    hit(4, 'Detail_Earth', 0.338, 0.462, 3.239)
                for mat, r, z in (
                    ('Ivory', 2.036, 8.097),
                    ('Roof0', 2.047, 8.177),
                    ('Roof0', 0.064, 9.401),
                    ('Roof1', 0.013, 9.916),
                ):
                    p = self.points[k + '_Detail_' + mat]
                    ring = np.unique(p[abs(p[:, 2] - z) < 0.001, :2], axis=0) - [-270.608, 618.734]
                    assert len(ring) == 64 and abs(np.linalg.norm(ring, axis=1) - r).max() < 0.001, (
                        k,
                        mat,
                        z,
                    )
                    angles = np.sort(np.arctan2(ring[:, 1], ring[:, 0]))
                    assert abs(np.diff(angles) - np.pi / 32).max() < 0.008, (k, 'cap continuity', mat)
        elif k == HAE:
            l, r = w[0] * 0.421, w[0] * 0.579
            if self.r3:
                sill = self.sign_grade() + 1.84
                hit(0, 'Trim_Concrete', l - 0.009, 0.422, sill)
                hit(0, 'Detail_Alu', l - 0.013, 0.436, sill)
                if k + '_Facade_Smoked' in self.points:
                    old = self.coords(0, 'Facade_Smoked')
                    assert not (
                        (old[:, 0] > l)
                        & (old[:, 0] < r)
                        & (old[:, 2] < sill)
                        & (abs(old[:, 1] - 0.131) < 0.003)
                    ).any(), (k, 'door in stone base')
            for j in range(3):
                x = l + 0.141 + (r - l - 0.282) * j / 3 + 0.026
                if self.r3:
                    hit(0, 'Glazing_Smoked' if j % 2 else 'Glazing_Pane3', x, 0.163, sill + 0.036)
                for i in range(6):
                    hit(0, 'Glazing_Smoked' if (i + j) % 2 else 'Glazing_Pane3', x, 0.163, 3.637 + i * 1.466)
            if self.r2:
                for j, depth in enumerate((0.37, 0.56, 0.37)):
                    hit(1, 'Glazing_Pane2', 0.346 + (w[1] - 0.62) * j / 3, depth, 10.56)
        elif k == HILL:
            if self.r2:
                for z in (4.77, 8.278):
                    hit(2, 'Glazing_Pane1', w[2] / 2 - 0.635, 0.142, z)
                for z in (0.476, 2.534, 4.615, 6.714, 8.798, 10.827):
                    hit(2, 'Detail_Graphite', 0.249 * w[2] - 0.083, 0.241, z)
                sill = 10.625 + (13.45 - 10.625) * (0.5 + 0.846 / w[2]) + 0.102
                for x in (-0.765, 0):
                    hit(2, 'Glazing_Pane2', w[2] / 2 + x, 0.177, sill)
            for i, (fraction, width) in enumerate(((0.503, 3.443), (0.412, 3.241))):
                for z in (3.744, 7.252):
                    hit(i, 'Glazing_Pane1', w[i] * fraction - width * 0.5, 0.142, z)
        elif k == SONG:
            for z in (2.804, 7.562, 12.321):
                for x in (0.167, 0.5, 0.833):
                    hit(0, 'Glazing_Smoked', (x - 0.101) * w[0] + 0.026, 0.093, z + 0.043)
            if self.r2:
                for z in (2.73, 8.04):
                    for x, y in ((0.78, 0.0), (8.36, 0.284), (12.41, 0.063)):
                        hit(1, 'Glazing_Smoked', x + 0.028, 0.141, z + y + 0.034)
                for i in range(3):
                    for j, z in enumerate((0.186, 3.148, 6.153, 9.121)):
                        hit(
                            2,
                            'Glazing_Smoked' if (i + j) % 3 else 'Glazing_Shade',
                            0.156 + 7.372 * i / 3,
                            0.131,
                            z + 0.032,
                        )
                hit(2, 'Detail_Pane3', 1.604, -1.735, 14.748)
                hit(2, 'Detail_Graphite', 1.267, -3.596, 16.126)
                for i, x in ((1, 2.056), (2, 0.211)):
                    for z in (0.333, 0.532, 0.741):
                        hit(i, 'Detail_Alu', x, -0.926, 14.415 + z)
        elif k == ART:
            hit(0, 'Detail_Alu', 4.835, 1.173, 2.641)
            hit(0, 'Detail_Frame' if self.r2 else 'Detail_Alu', 6.235875 if self.r2 else 3.898, 0.406, 5.327)
            for z in (0.692, 4.311):
                for l, r, n in ((0.254, 4.442, 4), (4.881, 15.72, 8 if self.r2 else 10)):
                    for j in range(n):
                        hit(
                            0,
                            'Glazing_Blind' if (j + n) % 4 in (0, 3) else 'Glazing_Teal',
                            l + (r - l) * j / n + 0.031,
                            0.115,
                            z + 0.032,
                        )
            if self.r2:
                hit(1, 'Glazing_Pane3', 1.32, 0.141, 5.043)
        elif k == HOUSE:
            for l, z in ((3.989, 2.281), (0.133, 5.319)):
                hit(0, 'Detail_Graphite', l, 0.342, z + 0.958)
            if self.r2:
                hit(1, 'Detail_Frame', 4.431, 0.471, 2.361)
                for i in range(-6, 7):
                    v = 0.033 * i
                    hit(1, 'Detail_Alu', 4.782 - (0.225**2 - v**2) ** 0.5, 0.493, 2.647 + v)
        elif k == CAFE:
            if self.r2:
                for z in (4.172, 6.956, 9.709):
                    hit(1, 'Glazing_Smoked', w[1] - 2.022, 0.162, z)
                for z in (4.638, 7.786):
                    hit(1, 'Glazing_Smoked', 2.873, 0.248, z)
                hit(1, 'Detail_Blue', 0.65 * w[1] + 0.21, 0.123, 1.487)
            hit(0, 'Detail_Obsidian', 4.801, 0.866, 3.306)
            a, u, n, _ = self.axes[0]
            for ring, (hinge, orient) in zip(self.doc['obstacles'], ((5.121, 1), (7.603, -1)), strict=True):
                points = np.asarray(ring) - a
                local = np.c_[orient * (points @ u - hinge), points @ n - 0.218]
                door = local @ np.linalg.inv(np.array([[0.646, 0.763], [-0.763, 0.646]]))
                assert np.allclose(
                    door, [[0, -0.021], [1.009, -0.021], [1.009, 0.118], [0, 0.118]], rtol=0, atol=0.0001
                ), (k, 'wrong door obstacle')
                for j in range(7):
                    x = j * 0.144
                    hit(
                        0,
                        'Detail_Earth' if j in (0, 4) else 'Detail_Clay',
                        hinge + orient * x * 0.646,
                        0.218 + x * 0.763,
                        2.421,
                    )


def verify(before, assets, requested=None, revision=None):
    info = load(assets / 'map.json')
    buildings = info['buildings']
    snapshot = gis_snapshot(SRC)
    meshes = snapshot[2]
    queue, docs = records(buildings, before, revision)
    previous = load(before / 'map.json') if before else None
    ids = selected(previous, info, requested, queue) if before else list(EXPECTED)
    footprints = {k: polygon(meshes[k]) for k in ids}
    folder = queue[ARCH]['folder']
    with scene(assets) as glb:
        bodies = verify_city(glb, info, *snapshot)
        if before:
            with scene(before) as old:
                old_bodies = verify_city(old, previous, *snapshot)
                assert not compare_bodies(previous, old_bodies, info, bodies)
                nodes, tris = unchanged(old, glb, set(ids))
                print(f'435 GIS bodies preserved, {nodes} unchanged nodes ({tris} triangles)')
                for k in ids:
                    shell(old, k, previous['buildings'][k], footprints[k])
                    retained(old, glb, k)
        surface = Surface(glb)
        for k in ids:
            row = buildings[k]
            center = np.subtract(row['centroid'], info['origin'])
            shell(glb, k, row, footprints[k])
            points = archive(folder, k, center)
            verify_copy(glb, k, row, points, bool(before))
            if folder.name == 'r3' and k == TOWER:
                keep_west_and_tower(meshes[k], center, points)
            if folder != FIRST:
                baseline = archive(FIRST, k, center)
                for name, pts in baseline.items():
                    if name == k or name in KEEP or name.startswith((k + '_Roof_', k + '_Foundation_')):
                        assert np.array_equal(pts, points[name]), (name, 'changed since r1')
            if before:
                provenance(glb, k, row, docs[k])
                obstacle_geometry(glb, k, row, docs[k])
                # Run station, grade and lettering checks directly on the
                # exported GLB as well as the all-mesh comparison above.
                points = {
                    node['name']: np.concatenate(
                        [t.reshape(-1, 3) for _, t in glb.triangles(node, row['groundM'] - 55)]
                    )
                    for node in glb.parts[k]
                }
                points = {name: np.unique(pts, axis=0) for name, pts in points.items()}
            detail = Detail(k, meshes[k], row, docs[k], surface, points, folder != FIRST, folder.name == 'r3')
            if k == ARCH:
                detail.dormers(layer(glb, k, 'Roof', row['groundM'] - 55))
            detail.signs()
            detail.geometry()
            detail.contact()
    guidance(assets, buildings, footprints, before)
    if before:
        old, new = load(before / 'walk.json'), load(assets / 'walk.json')
        stops, updated = load(before / 'stops.json'), load(assets / 'stops.json')
        for k in ids:
            if 'viewStart' not in docs[k] and not docs[k].get('obstacles'):
                assert old['starts'][k] == new['starts'][k] and stops[k] == updated[k], (
                    k,
                    'unrelated route change',
                )
        if not any(docs[k].get('obstacles') for k in ids):
            assert digest(before / 'walk-grid.bin') == digest(assets / 'walk-grid.bin'), 'navigation costs'
            assert old['walls'] == new['walls'] and old['lanes'] == new['lanes'], (
                'collision or pedestrian routes'
            )
        print('Verified approved Gail map changes', folder.name, ', '.join(ids))
    else:
        print(
            'Preflight only. Checked archive geometry and current GIS/walk baseline. No import or visual approval implied.'
        )


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--preflight', action='store_true')
    mode.add_argument('--before', type=Path, help='pre-import asset folder')
    parser.add_argument('--assets', type=Path, help='source or staged map folder')
    parser.add_argument('--ids', nargs='+', choices=EXPECTED)
    parser.add_argument('--revision', choices=['r1', 'r2', 'r3'])
    args = parser.parse_args()
    if not __debug__:
        parser.error('Run without -O. Checks use assertions.')
    if args.before and not args.assets:
        parser.error('--before requires --assets')
    if args.before and args.revision == 'r1':
        parser.error('r1 is historical and preflight-only')
    if args.preflight and args.ids:
        parser.error('--ids applies to comparisons')
    if args.ids and len(set(args.ids)) != len(args.ids):
        parser.error('duplicate ID')
    verify(args.before, args.assets or ROOT.parent / 'assets', args.ids, args.revision)
