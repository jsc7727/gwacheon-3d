"""Read-only 12na-gil and 12da-gil assembly and staged map verification.

Run with --preflight --revision r2, or --before OLD --assets NEW --ids B_...
Python, zstd and the saved meshes suffice. The checks do not grant approvals.
"""

import argparse
import csv
import hashlib
import itertools
import re
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import shapely as sh
from contact_audit import Surface
from test_district_views import unchanged
from test_gail_frontages import Detail, archive, raw_meshes, verify_copy
from test_height_links import plan
from test_local_frontages import guidance, wall_axis
from test_south import layer
from test_street_frontages import BLENDER, digest, obstacle_geometry, retained, shell
from test_studies import (
    ROOT,
    SRC,
    compare_bodies,
    gis_snapshot,
    load,
    scene,
    verify_city,
)
from test_walk_invariants import solids
from walk import polygon

BATCH = '20261216-north'
BASE = BLENDER / 'review-queue' / BATCH
R1, R2 = BASE / 'r1', BASE / 'r2'
TESTER, SIX, NINE, ELEVEN, SOUTH, NINETEEN = 'B_12071', 'B_13274', 'B_14034', 'B_14031', 'B_13531', 'B_13431'
PAIRS = [
    ('daondang', 'daondang_details', 'daondang', [TESTER, SIX]),
    ('lane12_panels', 'lane12_details', 'lane12-panels', [NINE, ELEVEN]),
    ('south_houses', 'south_houses', 'south-houses', [SOUTH, NINETEEN]),
]
# Grade, title height, profile, wall count, observed label and separate road view.
EXPECTED = {
    TESTER: (62.2397, 17.1, 'street_pilot3', 5, 'TESTER COFFEE', 1211888047),
    SIX: (64.9436, 16.021, 'street_pilot3', 5, '', 1211808561),
    NINE: (63.9256, 17.45, 'street_band3', 3, '9', 1211808516),
    ELEVEN: (67.7426, 17.05, 'street_pilot3', 4, '11', 1211805682),
    SOUTH: (65.9566, 14.86, 'the_south_16', 3, '16', 1211808551),
    NINETEEN: (69.2181, 19.18, 'da_gil_19', 11, '19', 1211805667),
}
EDGES = {
    TESTER: ((13, 12), (8, 4), (4, 3), (5, 15), (9, 8)),
    SIX: ((19, 17), (3, 19), (17, 16)),
    NINE: ((5, 7), (3, 5), (4, 3)),
    ELEVEN: ((3, 17), (17, 14), (8, 4), (4, 3)),
    SOUTH: ((4, 3), (7, 5), (5, 4)),
    NINETEEN: ((25, 24), (13, 11), (21, 20), (17, 16), (3, 5), (10, 9), (9, 4)),
}


# Independently checked revisions to the fitted dimensions, in metres.
REPAIRS = {
    TESTER: {'tileWidth': 1.088, 'tileCourse': 0.604, 'panelJoint': 0.006, 'eastFourthSills': [12.392, 13.541]},
    SIX: {'rakePeakX': 1.401, 'archGlassBase': 0.372, 'rightPierWidth': 0.796, 'entryDivider': 1.692},
    NINE: {'panelProjection': 0.048, 'panelJoint': 0.014, 'panelFold': 0.023, 'upperSilverBase': 11.536},
    ELEVEN: {
        'panelProjection': 0.048,
        'panelFold': 0.023,
        'panelJoint': 0.01,
        'upperBandWidth': 0.3,
        'upperLeftStep': 0.276,
    },
    SOUTH: {
        'westNarrowWidth': 0.828,
        'westNarrowHeight': 1.411,
        'westAtticWidth': 1.936,
        'westRailHeight': 0.383,
        'westPipeRadius': 0.043,
    },
    NINETEEN: {
        'setbackWindowWidth': 0.739,
        'westOuterWidth': 1.584,
        'westUpperLightWidth': 0.469,
        'setbackSoffitZ': 3.248,
        'setbackFasciaDepth': 0.318,
        'roundLampDiameter': 0.128,
        'eastPipeDiameter': 0.098,
    },
}


def historical(folder, recipe):
    """Recheck the originals against their own recorded inputs and decisions."""
    manifest = load(folder / 'queue.json')
    sha = digest(folder / 'queue.json')
    assert manifest['recipe'] == recipe and manifest['batch'] == BATCH
    assert [e['id'] for e in manifest['entries']] == list(EXPECTED)
    assert digest(folder / 'district.blend') == manifest['districtSHA256']
    entries = {}
    for e in manifest['entries']:
        k = e['id']
        assert e['file'] == k + '.blend' and digest(folder / e['file']) == e['sha256']
        entries[k] = {**e, 'folder': folder}
    for rel, expected in manifest['inputs'].items():
        file = Path(rel)
        if file.suffix == '.blend':
            stored = ROOT.parents[1] / rel
            if digest(stored) != expected:
                stored = BASE.parent / 'baselines' / expected / file.name
        elif file.parent.name == 'generated':
            stored = SRC / file.name
        else:
            stored = folder / 'sources' / file.name
        assert digest(stored) == expected, (folder.name, rel)
    for path in (folder / 'decisions').glob('*.json'):
        d = load(path)
        k = path.stem
        assert d['id'] == k and d['result'] in ('held', 'approved') and d['note'].strip(), k
        assert d['manifestSHA256'] == sha and d['districtSHA256'] == manifest['districtSHA256'], k
        assert d['sha256'] == entries[k]['sha256'] and d['renders'], k
        for ref, checksum in d['renders'].items():
            assert (folder / ref).resolve().parent == (folder / 'renders' / k).resolve() and ref.endswith(
                '.png'
            ), ref
            assert digest(folder / ref) == checksum, (k, 'prior image')
        entries[k]['status'] = d['result']
    return entries


def records(buildings, before, revision='r2'):
    sys.path.insert(0, str(BLENDER))
    from review_status import current

    old = load(R1 / 'queue.json')
    assert digest(R1 / 'queue.json') == load(BASE / 'field/candidate.json')['parent']
    historical(R1, {'sources': [[m, s, ids] for m, _, s, ids in PAIRS], 'keep': [], 'bankGrowth': False})
    batch = load(BASE.parent / 'batches.json')[BATCH]
    assert batch == {'sources': [[m, s, ids] for _, m, s, ids in PAIRS], 'keep': [], 'bankGrowth': False}
    latest = max(
        (p.parent for p in BASE.glob('r*/queue.json') if re.fullmatch('r[1-9][0-9]*', p.parent.name)),
        key=lambda p: int(p.name[1:]),
    )
    folder = BASE / revision if revision else latest
    assert folder.name in ('r2', 'r3') and (folder / 'queue.json').is_file(), ('unsupported revision', folder)
    assert digest(R2 / 'queue.json') == '18aaac6b73a4892f1461c5c15d07333bbfa84cebd9cff01491e69d9ea774ea0e'
    previous = historical(R2, batch)
    assert all(e['status'] == 'held' for e in previous.values()), 'r2 hold history changed'
    if not before and folder == R2:
        queued = previous
    else:
        assert latest == folder, 'only latest decisions may be imported'
        queued = {v['id']: v for v in current(BATCH, batch, verify=True)}
    assert queued.keys() == EXPECTED.keys() and all(v['folder'] == folder for v in queued.values())
    inputs = load(folder / 'queue.json')['inputs']
    if folder != R2:
        r2inputs = load(R2 / 'queue.json')['inputs']
        editable = {
            name
            for _, module, stem, _ in PAIRS
            for name in ('apps/blender/' + module + '.py', 'packages/gis/' + stem + '-review.json')
        }
        changes = {f for f in inputs.keys() | r2inputs.keys() if inputs.get(f) != r2inputs.get(f)}
        assert changes <= editable and changes, ('r3 source scope', changes - editable)
        for key in EXPECTED:
            assert queued[key]['sha256'] != previous[key]['sha256'], (key, 'held assembly reused')
            # Comparing .blend hashes alone would accept metadata-only
            # changes. Require new facade geometry and untouched glyphs.
            older, actual = raw_meshes(R2, key), raw_meshes(folder, key)
            changed = {name for name in older.keys() | actual.keys() if older.get(name) != actual.get(name)}
            assert changed and all(
                n.startswith((key + '_Facade_', key + '_Trim_', key + '_Detail_', key + '_Glazing_'))
                for n in changed
            ), (key, 'unexpected new or missing parts', changed)
    for rel, sha in old['inputs'].items():
        file = Path(rel)
        if file.parent.name == 'generated':
            assert inputs[rel] == sha, (rel, 'GIS changed')
            if before and (before / 'generated' / file.name).is_file():
                assert digest(before / 'generated' / file.name) == sha, file.name
    with (ROOT / 'source/register.csv').open(encoding='utf-8-sig') as stream:
        titles = {r['id']: r for r in csv.DictReader(stream)}
    hashes, docs = {}, {}
    for legacy, module, stem, ids in PAIRS:
        if legacy != module:
            path = 'apps/blender/' + legacy + '.py'
            assert inputs[path] == old['inputs'][path], (legacy, 'shared module changed')
        name = stem + '-review.json'
        initial = load(R1 / 'sources' / name)
        papers = load(folder / 'sources' / name)
        if folder != R2:
            earlier = load(R2 / 'sources' / name)
        assert initial.keys() == papers.keys() == set(ids)
        for k, s in papers.items():
            row = buildings[k]
            assert queued[k]['source'] == module and queued[k]['limits'] == s['limits'], k
            assert queued[k]['address'] == row['address'] and s['scope'] == 'visible', k
            assert all(
                s[f]
                for f in (
                    'url',
                    'date',
                    'addressSource',
                    'view',
                    'limits',
                    'note',
                    'otherViews',
                    'rearEvidence',
                    'roofPhoto',
                    'estimatesM',
                )
            ), k
            assert s['reviewQueue']['views'] and s['reviewQueue']['check'], k
            if folder != R2:
                assert all(s['estimatesM'].get(n) == x for n, x in REPAIRS[k].items()), (k, 'r3 sizes')
                assert s['note'] != earlier[k]['note'] and s['limits'] != earlier[k]['limits'], (
                    k,
                    'old evidence',
                )
                assert s['obstacles'] == earlier[k]['obstacles'], (k, 'changed collision outline')
            g, h, _, _, text, pano = EXPECTED[k]
            assert (row['groundM'], row['height'], row['floors'], row['pitched']) == (g, h, 4, k == SIX), k
            assert s['sign'] == text and any(f'panoid={pano}&' in url for _, _, url in s['otherViews']), k
            assert s['groundFit']['baseEmbedM'] == (0.012 if k in (SOUTH, NINETEEN) else 0.022), k
            assert s['groundFit']['sampleMaxSpacingM'] == 0.15, k
            doc = s['gis']
            for field in ('height', 'floors', 'groundM', 'register'):
                assert doc[field] == row[field] == initial[k]['gis'][field], (k, field)
            title = titles[row['register']]
            assert doc['origin'] == [198450, 534750] and doc['crs'] == 'EPSG:5186'
            assert doc['pnu'] == '41290' + title['dong'] + '1' + title['lot'] + title['lotSub'], k
            assert float(title['height']) == h and int(title['floors']) == 4, k
            files = dict(doc.get('sha256', {}))
            if 'sources' in doc:
                files.update(
                    {'source/' + v['url'].split('/')[-2] + '.zip': v['sha256'] for v in doc['sources']}
                )
                files.update(
                    {
                        'source/register.csv': doc['registerExtractSHA256'],
                        'generated/meshes.json': doc['meshSHA256'],
                    }
                )
            assert {'source/register.csv', 'source/15146680.zip', 'source/15144894.zip'} <= files.keys()
            for path, sha in files.items():
                if path not in hashes:
                    hashes[path] = digest(ROOT / path)
                assert hashes[path] == sha, (k, path)
            for item in s.get('newRoadViews', []):
                assert hashlib.sha256(item['redirectURL'].encode()).hexdigest() == item['redirectSHA256'], (
                    k,
                    'camera provenance',
                )
                assert f'panoid={item["panoId"]}&' in item['redirectURL'], k
            if k in (TESTER, SOUTH):
                publisher = s['brandSource' if k == TESTER else 'officialGallery']
                assert publisher['url'].startswith('https://') and re.fullmatch(
                    '[0-9a-f]{64}', publisher['sha256']
                ), k
                index = BASE / 'field' / ('daondang-evidence.json' if k == TESTER else 'south-gallery.json')
                signatures = index.read_text()
                assert len(s['photos']) >= (3 if k == TESTER else 5)
                for photo in s['photos']:
                    assert photo['url'].startswith('https://') and photo['bytes'] > 0 and photo['observed']
                    assert re.fullmatch('[a-f0-9]{64}', photo['sha256'])
                    if folder == R2 or photo in earlier[k].get('photos', []):
                        assert photo['sha256'] in signatures, (k, 'photo proof')
            assert not s.get('viewStart') and len(s.get('obstacles', [])) == int(k == SOUTH), k
            docs[k] = s
    print(folder.name, 'source archive, titles, public photo records and decision hashes verified')
    return queued, docs


def selected(before, after, requested, queue):
    a, b = before['buildings'], after['buildings']
    assert a.keys() == b.keys() and len(a) == 435
    assert before.keys() == after.keys()
    for f in before.keys() - {'buildings'}:
        assert before[f] == after[f], f
    changed = {k for k in a if a[k] != b[k]}
    assert changed and changed <= EXPECTED.keys(), ('unexpected map delta', changed)
    if requested:
        assert changed == set(requested), ('selection', changed ^ set(requested))
    for k in changed:
        assert queue[k]['status'] == 'approved' and queue[k]['folder'].name in ('r2', 'r3'), (k, 'not approved')
        for f in (a[k].keys() | b[k].keys()) - {'observed', 'architectureReview'}:
            assert f in a[k] and a[k][f] == b[k][f], (k, f)
    return sorted(changed)


def provenance(glb, k, b, doc):
    extra = glb.nodes[k]['extras']
    arch, obs = b['architectureReview'], b['observed']
    assert arch['districtStudy'] == '2026-12-frontage' and extra['profile'] == EXPECTED[k][2], k
    assert (
        extra['street_walls'] == EXPECTED[k][3] and extra['front_grade_estimate'] and extra['roof_approximate']
    ), k
    for field in (
        'url',
        'view',
        'scope',
        'date',
        'limits',
        'estimatesM',
        'groundFit',
        'rearEvidence',
        'roofPhoto',
        'obstacles',
        'viewStart',
    ):
        assert arch.get(field) == doc.get(field), (k, field)
    assert extra['design_reference'] == doc['url'] and extra['observation_limits'] == doc['limits'], k
    assert obs['sign'] == doc['sign'] == extra.get('observed_sign', '') and doc['note'] in obs['note'], k
    assert (
        all(v in obs['otherViews'] for v in doc['otherViews']) and obs['addressSource'] == doc['addressSource']
    ), k


class North:
    # Reuse the same vertex, wall-coordinate and profile sampling routines.
    coords = Detail.coords
    point = Detail.point
    strip = Detail.strip

    def __init__(self, k, mesh, row, doc, surface, points, updated=False):
        self.updated = updated
        self.k, self.doc, self.points = k, doc, points
        self.grade = row['groundM'] - 55
        self.embed = doc['groundFit']['baseEmbedM']
        self.axes = [wall_axis(mesh, pair) for pair in EDGES[k]]
        self.width = [entry[-1] for entry in self.axes]
        self.cache, self.gaps = {}, []
        # The two xiella.Wall facades use grade clipping at the fixed plinth.
        self.surface = (
            surface
            if self.embed == 0.022
            else SimpleNamespace(heights=lambda xy: np.minimum(surface.heights(xy), self.grade))
        )
        footprint = polygon(mesh)
        for a, u, n, w in self.axes:
            m = a + u * w / 2
            assert footprint.boundary.distance(sh.Point(m)) < 0.002 and footprint.contains(
                sh.Point(m - n * 0.01)
            ), k

    def ground(self, i, x, d):
        a, u, n, _ = self.axes[i]
        return self.surface.heights((a + x * u + d * n)[None, :])[0] - self.grade

    def contact(self):
        k, w, s = self.k, self.width, self.strip

        def shop(i, cuts, head, door=None):
            for j, (l, r) in enumerate(itertools.pairwise(cuts)):
                s(i, 'Glazing_Pane1' if j == door else 'Glazing_Smoked', l, r, 0.089, head)

        if k == TESTER:
            s(0, 'Facade_Shade', 0, w[0], 0.032, 3.331)
            shop(2, [0.478, 1.515, 2.55, 3.606, 4.615], 0.987, 1)
            for l, r, n in ((4.12, 6.081, 3), (6.748, 11.278, 5), (11.986, 13.554, 2)):
                shop(4, np.linspace(l, r, n + 1), 1.021)
        elif k == SIX:
            if self.updated:
                s(0, 'Facade_Obsidian', 0, w[0], 0.029, 2.963)
                for l, r in ((0, 0.381), (4.498, 4.969), (w[0] - 0.796, w[0])):
                    s(0, 'Facade_Building', l, r, 0.092, 2.958)
                shop(0, [0.412, 1.692, 4.464], 1.828, 0)
                s(1, 'Facade_Building', 0, w[1], 0.034, 2.924)
            else:
                s(0, 'Facade_Shade', 0, w[0], 0.029, 2.935)
                shop(1, [w[1] / 2 - 1.291, w[1] / 2, w[1] / 2 + 1.291], 1.277)
            s(2, 'Facade_Shade', 0, w[2], 0.034, 2.964)
        elif k == NINE:
            shop(0, [0.648, 1.963, 3.286, 4.62, 5.948, 7.276, 8.604, 9.921], 2.191)
            shop(1, [5.684, 6.999, 8.313, 9.62, w[1] - 0.658], 2.191)
            s(2, 'Facade_Graphite', 0, w[2], 0.038, 0.231)
        elif k == ELEVEN:
            for i in (0, 1):
                s(i, 'Facade_Shade', 0, w[i], 0.024, 3.549)
            shop(2, [0.342, 2.444, 4.451], 2.629)
            shop(2, [5.144, 6.208, 7.272, 8.336, 9.4, w[2] - 0.341], 2.629)
        elif k == SOUTH:
            if self.updated:
                s(2, 'Facade_Building', 0.004, w[2] - 0.004, 0.048, 14.791)
            s(0, 'Facade_Concrete', 0.113, 3.73, 0.106, 3.132)
            s(0, 'Facade_Shade', 4.943, 9.089, 0.107, 2.716)
            s(1, 'Facade_Concrete', 0.02, 9.71, 0.061, 3.286)
            for j in range(7):
                s(1, 'Facade_Smoked', 1.423 + j * 5.893 / 7, 1.392 + (j + 1) * 5.893 / 7 - 0.031, 0.131, 2.813)
        elif k == NINETEEN:
            for l, r in ((1.463, 2.221), (2.282, 3.039)):
                s(0, 'Facade_Smoked', l, r, 0.152, 2.148)
            s(1, 'Facade_Smoked', 0.747, 4.156, 0.133, 2.324)
        gap = np.hstack(self.gaps)
        assert gap.min() > -0.06, (k, gap.min())
        print(f'{k}: {gap.shape[1]} ground strips, {gap.min() * 1000:.2f}..{gap.max() * 1000:.2f} mm')

    def signs(self):
        k, w = self.k, self.width
        labels = {n for n in self.points if n.startswith(k + '_Sign_')}
        expected = ['Frame', 'Obsidian'] if k == TESTER else ['Frame'] if EXPECTED[k][4] else []
        assert labels == {k + '_Sign_' + mat for mat in expected}, (k, labels)
        if not labels:
            return
        if k == TESTER:
            self.point(0, 'Detail_Navy', 6.523, 0.201, self.ground(0, 6.691, 0.17) + 1.438)
            west = self.coords(0, 'Sign_Frame')
            north = self.coords(2, 'Sign_Frame')
            east = self.coords(4, 'Sign_Frame')

            def fraction(p, l, r):
                return (p[:, 0] > l) & (p[:, 0] < r) & (p[:, 1] > 0.03) & (p[:, 1] < 0.86)

            m1, m2, m3 = fraction(west, 6.57, 6.8), fraction(north, 0.30, 4.8), fraction(east, 6.65, 11.38)
            assert (m1.astype(int) + m2 + m3 == 1).all(), (k, 'unassigned text')
            self.letter(west[m1], 6.694, self.ground(0, 6.691, 0.17) + 1.58, 0.202, 0.07)
            # Invert the fabric's slope and the printer's skew separately.
            p = north[m2]
            x, d, z = p[p[:, 2] > 1.433].T
            hyp = np.hypot(0.957, 0.667)
            t = ((z - 1.428) * 0.957 - (d - 0.760) * 0.667) / hyp
            lift = ((z - 1.428) * 0.667 + (d - 0.760) * 0.957) / hyp
            for mid, mask in ((0.921, t > 0.79), (0.591, t <= 0.79)):
                flat = np.column_stack((x - 0.16 * (t - mid), lift, t))[mask]
                self.letter(flat, 2.552, mid, 0.006, 1.0)
            for mid, mask in ((1.072, p[:, 0] < 2.5), (4.229, p[:, 0] > 2.5)):
                self.letter(p[mask & (p[:, 2] < 1.433)], mid, 1.350, 0.8, 0.68)
            back = self.coords(4, 'Sign_Obsidian')
            cap = east[m3]
            for pt in (cap, back):
                flat = pt.copy()
                flat[:, 0] -= 0.14 * (flat[:, 2] - 2.436)
                self.letter(flat, 9.008, 2.436, 0.142 if pt is back else back[:, 1].max(), 4.2)
            assert np.ptp(cap[:, 1]) < 0.001 and np.ptp(back[:, 1]) > 0.03, (k, 'raised lettering')
            return
        i = 1 if k in (NINE, ELEVEN) else 0
        if k in (NINE, ELEVEN):
            x = 5.383 if k == NINE else w[1] - 0.273
            z = self.ground(i, x, 0.2) + 1.611
            self.point(i, 'Detail_Navy', x - 0.184, 0.214, z - 0.157)
            self.letter(self.coords(i, 'Sign_Frame'), x, z, 0.216, 0.11)
        else:
            x, z, d = (4.79, 1.155, 0.381) if k == SOUTH else (1.194, 1.709, 0.208)
            p = self.coords(0, 'Sign_Frame')
            self.point(0, 'Detail_Blue', x - 0.178, d, z - 0.10)
            self.letter(p, x, z, d + 0.009 - 0.0066, 0.16)
            assert p[:, 1].min() > d + 0.001 and abs(p[:, 1].mean() - d - 0.009) < 0.004, k

    def letter(self, p, x, z, d, width):
        assert len(p) > 12 and np.ptp(p[:, 0]) > width and np.ptp(p[:, 2]) > 0.04, (self.k, x, z)
        center = (p.min(0) + p.max(0)) * 0.5
        assert max(abs(center[[0, 2]] - [x, z])) < 0.002 and abs(p[:, 1].min() - d) < 0.001, (
            self.k,
            'sign',
            center,
            p[:, 1].min(),
        )

    def normals(self, folder, center, glb=None):
        # The outer sloped cloth faces up and towards the street. Its
        # underside must have the opposite winding, even with the same tint.
        if self.k == SIX and self.updated:
            a, _, n, _ = self.axes[1]
            if glb:
                faces = layer(glb, SIX, 'Glazing', self.grade, {'Shade'})
                tri = faces[(abs((faces[:, :, :2] - a) @ n - 0.096) < 0.001).all(axis=1)]
            else:
                pos, idx = raw_meshes(folder, SIX)[SIX + '_Glazing_Shade']
                corners = (
                    np.frombuffer(pos, dtype='<f4')
                    .reshape(-1, 3)[np.frombuffer(idx, dtype='<i4')]
                    .astype(float)
                )
                corners[:, :2] += center
                pane = corners[abs((corners[:, :2] - a) @ n - 0.096) < 0.001]
                assert len(pane) == 4 + 32 * 3, (SIX, 'sill or arch count')
                tri = np.concatenate((pane[[[0, 1, 2], [0, 2, 3]]], pane[4:].reshape(-1, 3, 3)))
            normal = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
            assert len(tri) == 34 and (normal @ np.r_[n, 0.0] > 0).all(), (SIX, 'arch outward winding')
            return
        if self.k != TESTER:
            return
        raw = raw_meshes(folder, self.k)
        a, u, n, _ = self.axes[2]
        direction = np.r_[0.957 * n, 0.667]
        direction /= np.linalg.norm(direction)
        for side in (0, 1):
            mat = 'Crimson' if side == 0 or self.updated else 'Brick'
            label = self.k + '_Detail_' + mat
            wanted = np.array(
                [
                    np.r_[a + x * u + d * n, z - 0.029 * side]
                    for x, d, z in (
                        (0.308, 0.093, 2.385),
                        (0.308, 0.760, 1.428),
                        (4.802, 0.760, 1.428),
                        (4.802, 0.093, 2.385),
                    )
                ]
            )
            if side:
                wanted = wanted[::-1]
            buf, idx = raw[label]
            p = np.frombuffer(buf, dtype='<f4').reshape(-1, 3).astype(float)
            p[:, :2] += center
            corners = p[np.frombuffer(idx, dtype='<i4')]
            starts = np.where(np.linalg.norm(corners - wanted[0], axis=1) < 0.001)[0]
            assert any(
                i + 4 <= len(corners) and np.allclose(corners[i : i + 4], wanted, atol=0.001, rtol=0)
                for i in starts
            ), (label, 'cloth orientation', side)
            if glb:
                tris = layer(glb, self.k, 'Detail', self.grade, {mat})
                sel = (np.linalg.norm(tris[:, :, None, :] - wanted, axis=-1).min(axis=2) < 0.001).all(axis=1)
                tri = tris[sel]
                normals = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
                assert len(tri) == 2 and ((normals @ direction) * (1 - 2 * side) > 0).all(), (
                    label,
                    'flipped cloth',
                )
        # The face-only cap of each letter is a triangle list. Extruded
        # sidewall faces are absent because they use the obsidian material.
        a, u, n, _ = self.axes[4]
        buf, idx = raw[self.k + '_Sign_Frame']
        xyz = np.frombuffer(buf, dtype='<f4').reshape(-1, 3).astype(float)
        xyz[:, :2] += center
        corners = xyz[np.frombuffer(idx, dtype='<i4')]
        depth = (corners[:, :2] - a) @ n
        caps = corners[(depth > 0.18) & (depth < 0.19)].reshape(-1, 3, 3)
        normal = np.cross(caps[:, 1] - caps[:, 0], caps[:, 2] - caps[:, 0])
        assert len(caps) == 434 and (normal @ np.r_[n, 0.0] > 0).all(), (self.k, 'east lettering normals')
        if glb:
            # Only the front caps of the eastern letters use the pale finish.
            a, u, n, _ = self.axes[4]
            tris = layer(glb, self.k, 'Sign', self.grade, {'Frame'})
            depth = (tris[:, :, :2] - a) @ n
            face = tris[((depth > 0.18) & (depth < 0.19)).all(axis=1)]
            normals = np.cross(face[:, 1] - face[:, 0], face[:, 2] - face[:, 0])
            assert len(face) == len(caps) and (normals @ np.r_[n, 0.0] >= -1.0e-8).all(), (
                self.k,
                'reversed sign cap',
            )

    def supports(self):
        # Five steel lamp posts share a single collision polygon. Read the
        # front and back feet, lamp caps and each sloping rail independently.
        a, u, n, _ = self.axes[0]
        ring = np.asarray(self.doc['obstacles'][0]) - a
        assert self.doc['obstacleKinds'] == ['rail']
        assert np.allclose(
            np.c_[ring @ u, ring @ n],
            [[1.075, 0.409], [5.545, 0.409], [5.545, 0.493], [1.075, 0.493]],
            atol=0.0001,
            rtol=0,
        )
        for i, x in enumerate((1.116, 2.213, 3.310, 4.407, 5.504)):
            for s in (x - 0.037, x + 0.037):
                for d in (0.414, 0.488):
                    g = self.ground(0, s, d)
                    for h in (-0.012, 0.632):
                        self.point(0, 'Detail_Graphite', s, d, g + h)
            g = self.ground(0, x, 0.452)
            self.point(0, 'Detail_Light', x - 0.039, 0.492, g + 0.623)
            self.point(0, 'Detail_Steel', x + 0.041, 0.493, g + 0.79)
            for h in (0.132, 0.307, 0.475):
                self.point(0, 'Trim_Graphite', x, 0.452, g + h)
        for z in (1.523, 1.951):
            for i in range(5):
                self.point(0, 'Detail_Obsidian', 1.198 + 0.299 * i, 0.216, z)
        for x in (0.615, 4.79, 10.616):
            self.point(0, 'Trim_Concrete', x - 0.231, 0.329, 3.103)

    def openings(self):
        k, w, v = self.k, self.width, self.point
        if k == TESTER:
            if self.updated:
                for i, low in enumerate((3.59, 3.38, 2.393, 3.38, 2.921)):
                    v(i, 'Facade_PearlWhite', 0.003, 0.046, low + 0.003)
                for left, right, z in ((0.749, 5.244, 12.392), (7.389, 12.152, 13.541)):
                    for j in range(3):
                        v(
                            4,
                            'Glazing_Pane3' if j == 1 else 'Glazing_Pane0',
                            left + (right - left) * j / 3 + 0.026,
                            0.082,
                            z + 0.034,
                        )
                v(4, 'Detail_Obsidian', 0.687, 0.287, 12.43)
                for l, r in ((4.12, 6.081), (6.748, 11.278), (11.986, 13.554)):
                    for x in (l, r):
                        self.strip(4, 'Detail_Obsidian', x - 0.047, x + 0.047, 0.155, 2.035)
                v(4, 'Detail_DesianRose', 0.732, 0.137, 0.668)
                for pane in ('Pane0', 'Pane1', 'Pane2', 'Pane3'):
                    if k + '_Facade_' + pane in self.points:
                        p = self.coords(4, 'Facade_' + pane)
                        stale = (
                            (abs(p[:, 1] - 0.09) < 0.002)
                            & (p[:, 0] > 0.12)
                            & (p[:, 0] < w[4] - 0.12)
                            & (p[:, 2] > 12.1)
                        )
                        assert not stale.any(), (k, 'old top-storey glass')
            v(2, 'Detail_Crimson', 0.308, 0.760, 1.428)
            v(2, 'Detail_Crimson', 4.802, 0.093, 2.385)
            for x in (0.177, 5.137):
                v(2, 'Detail_Light', x - 0.058, 0.263, 1.964)
            v(4, 'Detail_Graphite', 6.532, 0.137, 2.582)
            for x, z in ((0.748, 4.713), (4.683, 4.218), (8.297, 4.974), (11.144, 4.186)):
                v(4, 'Glazing_Pane0', x + 0.026, 0.082, z + 0.034)
        elif k == SIX:
            v(2, 'Glazing_Pane0', 1.239, 0.082, 4.399)
            for angle in np.linspace(0, np.pi, 33):
                v(
                    1,
                    'Glazing_Shade' if self.updated else 'Glazing_Pane3',
                    w[1] / 2 + 1.291 * np.cos(angle),
                    0.096,
                    1.277 + 1.291 * np.sin(angle),
                )
            if self.updated:
                v(0, 'Detail_Zinc', 1.401, 0.232, 12.988)
                v(0, 'Facade_Roof2', 0.003, 0.047, 2.965)
                v(0, 'Facade_Concrete', 0.307, 0.047, 2.965)
                v(1, 'Detail_Concrete', w[1] / 2 - 1.401, 0.225, 0.349)
                v(1, 'Glazing_Shade', w[1] / 2 - 1.291, 0.096, 0.372)
                old = self.coords(1, 'Glazing_Smoked')
                assert not (
                    (old[:, 0] > 0.5) & (old[:, 0] < w[1] - 0.5) & (abs(old[:, 1] - 0.089) < 0.002)
                ).any(), (SIX, 'old through door')
                for z in (3.318, 6.567):
                    v(0, 'Glazing_Pane0', 0.698, 0.082, z + 0.537)
                    v(0, 'Glazing_Pane0', 6.167, 0.082, z + 0.207)
                for z in (4.157, 7.452, 10.794):
                    v(1, 'Glazing_Pane0', 1.562, 0.082, z + 0.034)
        elif k == NINE:
            for z in (0.947, 4.979, 8.948, 12.914):
                for x in (1.389, w[2] - 3.651):
                    v(2, 'Glazing_Pane0', x + 0.026, 0.082, z + 0.034)
            # This is a projected diagonal, not an extra GIS corner.
            a, u, n, _ = self.axes[0]
            b, r, s, width = self.axes[1]
            left = b + r * (width - 0.354) + s * 0.462
            diff = a + u * 0.354 + n * 0.462 - left
            length = np.linalg.norm(diff)
            self.axes.append((left, diff / length, np.array([diff[1], -diff[0]]) / length, length))
            for z in (4.148, 8.119):
                v(3, 'Glazing_Pane0', 0.192, 0.082, z + 1.246)
            v(3, 'Facade_Zinc', 0.002, 0.031, 17.309)
            if self.updated:
                # A pair of separate horizontal lights above three distinct
                # apertures. No fourth-storey window belongs on the bevel.
                for x in (1.031, 3.643):
                    v(0, 'Glazing_Smoked', x + 0.015, 0.131, 15.908)
                for x, z in ((0.983, 13.089), (4.115, 12.733), (5.356, 12.731)):
                    v(0, 'Glazing_Pane0', x + 0.026, 0.082, z + 0.034)
                for z in (4.148, 8.119):
                    for cut in (0.0, 0.308, 0.698):
                        mat = 'Glazing_Pane3' if cut == 0.308 else 'Glazing_Pane0'
                        v(0, mat, 2.336 + 4.114 * cut, 0.082, z + 0.13)
                for i, start, end in ((0, 3.519, 11.536), (1, 3.532, 11.536), (2, 0.228, 7.547)):
                    v(i, 'Facade_Graphite', 0.007, 0.048, start + 0.007)
                    v(i, 'Facade_Alu', 0.007, 0.048, end + 0.007)
                chamfer = self.coords(3, 'Glazing_Pane0')
                assert not (
                    (chamfer[:, 0] > 0.12)
                    & (chamfer[:, 0] < length - 0.12)
                    & (abs(chamfer[:, 1] - 0.082) < 0.001)
                    & (chamfer[:, 2] > 11.5)
                ).any(), k
        elif k == ELEVEN:
            if self.updated:
                for i, z in enumerate((3.648, 3.648, 3.685, 3.591)):
                    v(i, 'Facade_Frame', 0.005, 0.048, z + 0.005)
                for x in (4.046, 5.883):
                    for z in (11.616, 11.892):
                        v(2, 'Detail_Obsidian', x, 0.349, z)
                for x in (3.746, 5.883, 6.878, 10.31):
                    v(2, 'Detail_Graphite', x, 0.364, 11.616)
                bands = ((4.046, 5.883, 2, 11.924), (6.183, 6.878, 1, 11.648), (7.178, 10.31, 3, 11.648))
                offset, depth = 0.029, 0.294
            else:
                bands = ((3.904, 5.898, 2, 11.744), (6.159, 6.882, 1, 11.499), (7.174, 10.449, 3, 11.579))
                offset, depth = 0.027, 0.336
            for a, b, count, z in bands:
                for i in range(count):
                    v(
                        2,
                        'Glazing_Pane3' if count == 1 else 'Glazing_Pane0',
                        a + offset + i * (b - a) / count,
                        depth,
                        z,
                    )
            v(2, 'Detail_Alu', 4.064, 0.249, 16.988)
        elif k == SOUTH:
            self.supports()
            v(2, 'Trim_Alu', 5.606, 0.164, 14.809)
            if self.updated:
                for material in ('Glazing_Smoked', 'Glazing_Pane3'):
                    p = self.coords(2, material)
                    assert not ((p[:, 0] > 4.68) & (p[:, 0] < 7.04) & (abs(p[:, 1] - 0.123) < 0.001)).any(), (
                        k,
                        'old two-storey strip',
                    )
                for z in (4.481, 7.805):
                    for x in (4.196, 7.058):
                        v(2, 'Glazing_Smoked', x - 0.414, 0.12, z)
                        v(2, 'Detail_Alu', x - 0.488, 0.285, z + 0.3)
                v(2, 'Glazing_Pane3', 4.638, 0.12, 12.39)
                v(2, 'Glazing_Smoked', 5.606, 0.12, 12.39)
                v(2, 'Detail_Alu', 4.561, 0.285, 12.68)
                for z in (0.573, 3.892, 7.217, 10.551):
                    v(2, 'Detail_Steel', w[2] - 0.248, 0.181, z)
            else:
                v(2, 'Glazing_Smoked', 4.692, 0.123, 3.698)
        else:
            for l, r, q, z in ((0.207, 0.973, 0.89, 3.08), (1.414, 3.084, 0.112, 3.933)):
                v(0, 'Glazing_Smoked', l + (r - l) * q, 0.133, z)
            v(1, 'Glazing_Smoked', (0.747 + 4.156) * 0.5, 0.133, 4.028)
            v(1, 'Glazing_Pane3', 2.495, 0.129, 9.325 - 1.166)
            if self.updated:
                for i in range(2, 7):
                    v(i, 'Detail_Graphite', 0.008, 0.311, 3.248)
                    v(i, 'Detail_Zinc', 0.008, 0.318, 3.474)
                for j, z in enumerate((5.232, 8.906, 12.58)):
                    v(2, 'Glazing_Smoked', 0.866, 0.12, z)
                    if j < 2:
                        for x in (0.254, 1.046):
                            v(3, 'Glazing_Smoked', x, 0.12, z - 0.109)
                    else:
                        v(3, 'Glazing_Smoked', 0.508, 0.12, z - 0.052)
                    for i, x in ((5, 0.379), (6, 0.030)):
                        v(i, 'Glazing_Smoked', x, 0.122, z - 0.104)
                v(2, 'Glazing_Smoked', 1.004, 0.12, 16.262)
                for z in (3.621, 7.291, 10.965, 14.639, 18.313):
                    v(5, 'Detail_Graphite', 0.117, 0.137, z)


def verify(before, assets, ids, revision):
    info = load(assets / 'map.json')
    rows = info['buildings']
    queue, docs = records(rows, before, revision)
    previous = load(before / 'map.json') if before else None
    keys = selected(previous, info, ids, queue) if before else list(EXPECTED)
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
        terrain = Surface(glb)
        for k in keys:
            row = rows[k]
            center = np.subtract(row['centroid'], info['origin'])
            pts = archive(queue[k]['folder'], k, center)
            saved = archive(R1, k, center)
            for name, p in saved.items():
                if name == k or name.startswith((k + '_Foundation_', k + '_Roof_')):
                    assert np.array_equal(p, pts[name]), (k, 'r1 body, foundation or roof changed', name)
            verify_copy(glb, k, row, pts, bool(before))
            shell(glb, k, row, meshes[k], footprints[k], False)
            roof = layer(glb, k, 'Roof', row['groundM'] - 55)
            if k == SIX:
                assert plan(roof).symmetric_difference(footprints[k]).area < 0.04
                assert abs(roof[:, :, 2].min() - 13.09) < 0.001 and abs(roof[:, :, 2].max() - 16.053) < 0.001, k
            else:
                assert np.allclose(roof[:, :, 2], row['height'] + 0.065, atol=0.001, rtol=0), k
                assert (
                    footprints[k].buffer(0.001).covers(plan(roof))
                    and plan(roof).area > 0.74 * footprints[k].area
                ), k
            if before:
                provenance(glb, k, row, docs[k])
                obstacle_geometry(glb, k, row, docs[k])
                pts = {
                    node['name']: np.unique(
                        np.concatenate([t.reshape(-1, 3) for _, t in glb.triangles(node, row['groundM'] - 55)]),
                        axis=0,
                    )
                    for node in glb.parts[k]
                }
            check = North(k, meshes[k], row, docs[k], terrain, pts, queue[k]['folder'] != R2)
            check.normals(queue[k]['folder'], center, glb if before else None)
            check.openings()
            check.contact()
            check.signs()
    guidance(assets, rows, footprints, before)
    walk = load(assets / 'walk.json')
    if SOUTH in keys:
        assert solids(walk).covers(sh.Polygon(docs[SOUTH]['obstacles'][0])), (
            SOUTH,
            'rail outside collision outline',
        )
    if before:
        prior = load(before / 'walk.json')
        # The entire 84 mm rail projection is within the existing wall
        # clearance. Costs, routes, sight lines and the solid union stay put.
        assert prior['starts'] == walk['starts'] and prior['lanes'] == walk['lanes']
        assert load(before / 'stops.json') == load(assets / 'stops.json')
        assert digest(before / 'walk-grid.bin') == digest(assets / 'walk-grid.bin')
        assert solids(prior).symmetric_difference(solids(walk)).area < 1.0e-5
        print('Verified approved northern map changes', ', '.join(keys))
    else:
        print(
            'Preflight only. Verified assembly geometry and existing map, not a staged import or visual approval.'
        )


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--preflight', action='store_true')
    mode.add_argument('--before', type=Path)
    parser.add_argument('--assets', type=Path)
    parser.add_argument('--revision', choices=['r2', 'r3'])
    parser.add_argument('--ids', nargs='+', choices=EXPECTED)
    args = parser.parse_args()
    if not __debug__:
        parser.error('Run without -O. Checks use assertions.')
    if args.before and not args.assets:
        parser.error('--before requires --assets')
    if args.preflight and args.ids:
        parser.error('--ids only applies to comparisons')
    if args.ids and len(args.ids) != len(set(args.ids)):
        parser.error('Duplicate ID')
    verify(args.before, args.assets or ROOT.parent / 'assets', args.ids, args.revision)
