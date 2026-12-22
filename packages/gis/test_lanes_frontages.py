"""Offline checks for the 20261216-lanes map studies.

python -B test_lanes_frontages.py --preflight [--assets DIR] [--revision r1|r2|r3|r4|r5]
python -B test_lanes_frontages.py --before OLD --assets NEW [--ids B_13053 ...]

The first mode checks the archive, locations, declared frontage stations and
existing map. The second requires a matching approval per imported ID. Tests
of projected detail are in metres, relative to the existing plinth. They do
not establish occupancy, visual accuracy or access to building interiors.
"""

import argparse
import ast
import csv
import itertools
import re
import sys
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
from test_walk_invariants import solids
from walk import polygon

BATCH = '20261216-lanes'
FIRST = BLENDER / 'review-queue' / BATCH / 'r1'
FIRST_SHA256 = '941731e081cd8b7ed880f71ea89ff19405eb7b98dcdaf8277584afda75974c06'
SECOND_SHA256 = '6ba53f3517f5978b74b0b8ea4ed1b4406e2972f691326b7a2b7f62a9eb5a8827'
THIRD_SHA256 = 'ed319d573b231ed1e2db7203b53561c3ea638d943edce51c0faca2d01fd0e146'
FOURTH_SHA256 = '10572231825a74e17b79c7a829e47269b51a0edceef0fdfd65b6008015f2a4ec'
ARCHIVES = {'r1': FIRST_SHA256, 'r2': SECOND_SHA256, 'r3': THIRD_SHA256, 'r4': FOURTH_SHA256}
REVISIONS = (*ARCHIVES, 'r5')
STORE_REVISIONS = ('r3', 'r4', 'r5')
IRIM_REVISIONS = ('r4', 'r5')
STORE_VIEW = [120.5, -200.5, 25.73]
KARA, IRIM = 'B_13053', 'B_12915'
ROSSA, CENT = 'B_13275', 'B_13071'
ONE, RETAIL = 'B_7725', 'B_13951'
UBER, MINDI = 'B_12192', 'B_13174'
SPLAY, ROUND = 'B_14111', 'B_13091'
SR, MA = 'B_12171', 'B_13273'
FOURTH_DECISIONS = {
    KARA: '6382c4bdc7b73cf5ebe72283b12f5275bf63c52b607b90118b4056b81a27128b',
    IRIM: '02c2ad62a9badacfdbc99031fe68b285e67f5cf3f75e764ee222701cd8b3ab37',
    ROSSA: '2b2c476f21eb2e3b536c7073edef4930717be4470a0eea73e31e7a35944f2b71',
    CENT: 'fc64905ad056cbeedfa9e638ba78c8208d354cfd4fea6da47c6709d958f3af58',
}
MODULES = {
    'lane6ma': (KARA, IRIM),
    'lane6na_pair': (ROSSA, CENT),
    'gail36': (ONE, RETAIL),
    'uber_mindi': (UBER, MINDI),
    'lane6_corners': (SPLAY, ROUND),
    'sr_house': (SR, MA),
}
# Heights and storeys are title values. Ground is the terrain estimate in
# the existing export. A triangular fascia does not imply a pitched roof.
EXPECTED = {
    KARA: (15.95, 4, 52.0237, 'kara_26', '26 · EETA'),
    IRIM: (19.65, 4, 52.7769, 'irim_18', '골프용품 전문 할인매장'),
    ROSSA: (16.3, 4, 51.0956, 'villa_rossa', '155 · BIBLIOPHILE · BOOK STORE & CAFE'),
    CENT: (14.6, 4, 51.0444, 'centauri', 'CENTAURI · FIND U · HAIR · Doremi Cat'),
    ONE: (13.0, 3, 60.4502, 'gail36_zinc_brick', 'PAINT PROTECT FILM · COLOR WRAPPING · WINDOW TINT'),
    RETAIL: (8.28, 2, 63.542, 'gail1_32_brick_gable', '32'),
    UBER: (16.34, 4, 49.1494, 'uber_house_34', '흥미진진 NIE 논술 교습소 · 34'),
    MINDI: (17.016, 4, 49.6626, 'mindi_33', ''),
    SPLAY: (15.25, 4, 50.7953, 'lane6_grey_splay', ''),
    ROUND: (18.9, 4, 52.4731, 'lane6_round_corner', ''),
    SR: (15.019, 4, 50.3646, 'sr_white_tile', '보정골 · 한식뷔페'),
    MA: (17.72, 4, 58.1202, 'lane7ma_dark_brick', '19'),
}
PITCHED = {CENT: 12.3074, ONE: 10.302}
CLIPPED = {ROSSA, CENT, UBER, MINDI}
WALL_COUNTS = {ROSSA: 2, CENT: 3, UBER: 4, MINDI: 3, SR: 1, MA: 1}
PHOTOS = {IRIM: 1, ROSSA: 3, CENT: 3, UBER: 10, MINDI: 8}
# Ordered GIS vertex pairs, looking from outside. The long runs at 26,
# 18, 155, 153, 32 and 78-11 include intermediate collinear vertices.
ARC = (41, 17, 25, 16, 23, 22, 21, 15, 39)
EDGES = {
    KARA: ((4, 9),),
    IRIM: ((4, 26), (26, 23)),
    ROSSA: ((10, 9), (3, 19)),
    CENT: ((19, 15), (14, 9), (23, 20)),
    ONE: ((23, 18), (18, 17), (17, 19), (19, 13), (13, 12)),
    RETAIL: ((7, 4),),
    UBER: ((10, 9), (9, 23), (4, 3), (21, 15), (11, 10)),
    MINDI: ((9, 4), (4, 3), (3, 21), (10, 9), (5, 11)),
    SPLAY: ((4, 3), (3, 19)),
    ROUND: ((31, 41), *itertools.pairwise(ARC)),
    SR: ((4, 3),),
    MA: ((14, 10),),
}
DIMENSIONS = {
    KARA: {
        'retailBand': 3.62,
        'balconyDepth': 0.458,
        'upperSills': [4.255, 7.616, 10.964],
        'atticLightPeak': 15.203,
    },
    IRIM: {'retailBandTop': 3.962, 'guardDepth': 0.285, 'windowSills': [4.821, 9.072, 13.323], 'lampDepth': 0.327},
    ROSSA: {'doorHead': 2.336, 'awningOut': 0.49, 'shopArchRadius': 0.906, 'streetArchRadius': 1.053},
    CENT: {'doorHead': 2.336, 'awningOut': 0.697, 'bladeDepth': 1.017},
    ONE: {
        'shopHead': 2.962,
        'eaveTrimTop': 10.256,
        'steps': 3,
        'stepRise': 0.131,
        'stepProjection': 1.098,
        'railDepth': 0.373,
    },
    RETAIL: {'shopHead': 3.165, 'balconyProjection': 0.889, 'stairCoreWindowTop': 6.949, 'gableFrameTop': 8.271},
    UBER: {'panelPitch': 0.413, 'lowerOpening': 3.183},
    MINDI: {'panelPitch': 0.093, 'lowerOpening': 3.636},
    SPLAY: {'panelTop': 15.122, 'transom': 2.453, 'filmHeight': 0.531, 'upperLevels': [4.416, 7.938, 11.46]},
    ROUND: {
        'panelTop': 18.771,
        'transom': 2.712,
        'upperSills': [4.546, 8.558, 12.57],
        'guardHeight': 0.984,
        'greyBand': [8.223, 12.157],
    },
    SR: {'shopHead': 2.835, 'signDepth': 0.587},
    MA: {'shopHead': 3.482, 'canopyDepth': 0.664},
}


REVISED_SIGNS = {
    IRIM: '골프용품 전문 할인매장 · 인터넷보다 저렴하게 판매합니다!',
    SR: '名品 · 보정골 · 한식뷔페 · 특선메뉴 매일변경 · 직접담은 김치와 30여 가지 음식',
}
REVISED_DIMENSIONS = {
    IRIM: dict(**DIMENSIONS[IRIM], lowerTextZ=3.146, boardBottom=2.886),
    SR: dict(**DIMENSIONS[SR], cloverFace=0.596, cloverX=10.419, signLowerRow=3.006),
}
# Distinguish the two sides of 6na-gil from the adjacent houses at the
# same camera positions. These are the archived road-view headings.
ROAD_VIEWS = {
    KARA: (7804, 195, -18),
    IRIM: (7798, 224, -20),
    ROSSA: (8036, 207, -14),
    CENT: (8038, 198, -15),
    ONE: (5457, 308, -14),
    RETAIL: (5293, 339, -12),
    UBER: (7980, 288, -18),
    MINDI: (7707, 214, -19),
    SPLAY: (8010, 212, -16),
    ROUND: (7966, 111, -15),
    SR: (8008, 195, -17),
    MA: (3165, 279, -19),
}


def evidence(k, row, doc, mesh, title, hashes, revision):
    height, floors, ground, _, text = EXPECTED[k]
    dims = DIMENSIONS[k]
    if revision != 'r1' and k in REVISED_SIGNS:
        text = REVISED_SIGNS[k]
        dims = REVISED_DIMENSIONS[k]
        expected = 'irim-band' if k == IRIM else 'buffet-detail'
        assert expected in {v[0] for v in doc['reviewQueue']['views']}, (k, 'close-up missing')
    assert (row['height'], row['floors'], row['groundM']) == (height, floors, ground), k
    if k == CENT and revision in STORE_REVISIONS:
        assert doc['viewStart'] == STORE_VIEW, (k, 'southwest start')
    else:
        assert 'viewStart' not in doc, (k, 'unexpected start')
    assert row['pitched'] == (k in PITCHED) and doc['sign'] == text, (k, 'profile or lettering')
    assert doc['scope'] == 'visible' and all(
        doc[f] for f in ('view', 'date', 'url', 'note', 'limits', 'addressSource', 'rearEvidence', 'otherViews')
    ), k
    if revision in IRIM_REVISIONS and k == IRIM:
        dims = {
            **dims,
            'boardDepthM': 0.260,
            'upperDepthM': 0.267,
            'lowerTypeDepthM': 0.274,
            'upperTypeDepthM': 0.288,
        }
    if revision == 'r5' and k == CENT:
        dims = dict(dims, storefrontCanopyM=0.906, letteringFrontM=0.714)
    assert doc['estimatesM'] == dims, (k, 'estimated dimensions')
    gis = doc.get('gis', doc.get('lot', doc.get('parcel')))
    assert gis['register'] == row['register'] == title['id'], (k, 'title')
    assert (float(title['height']), int(title['floors'])) == (height, floors), k
    lot = '41290' + title['dong'] + '1' + title['lot'] + title['lotSub']
    pnu = gis['pnu']
    assert lot == (pnu[0] if isinstance(pnu, list) else pnu), (k, 'parcel')
    number = title['main'] + ('-' + title['sub'] if int(title['sub'] or 0) else '')
    assert row['address'].endswith(' ' + number), (k, 'road number')
    for name, value in (
        ('height', height),
        ('heightM', height),
        ('floors', floors),
        ('groundM', ground),
        ('origin', [198450, 534750]),
        ('crs', 'EPSG:5186'),
        ('areaM2', row['area']),
    ):
        if name in gis:
            assert gis[name] == value, (k, name)
    checks = doc['reviewQueue']
    assert checks['check'] and len(checks['views']) >= 2, k
    names = set()
    for name, anchor, eye, target, lens, light in checks['views']:
        assert name not in names and anchor == 'Ground' and 0 < lens < 300, (k, name)
        names.add(name)
        assert np.isfinite([eye, target, light]).all() and np.linalg.norm(np.subtract(eye, target)) > 0.01, k
    # Every archived study includes a June road-view comparison. Web captures
    # are not rebundled or fetched by this offline test.
    links = [doc['url'], *(v[2] for v in doc['otherViews'])]
    pano, pan, tilt = ROAD_VIEWS[k]
    ref = f'panoid=121180{pano}&pan={pan}&tilt={tilt}&'
    assert '2026-06' in doc['date'] and any(ref in u for u in links), (k, 'road-view direction')
    if revision in STORE_REVISIONS and k == KARA:
        assert 'kara-sign' in names and all(
            any(f'panoid=1211807804&pan=195&tilt={t}&' in url for url in links) for t in (3, -30)
        ), k
    if revision in STORE_REVISIONS and k == CENT:
        view = doc['viewStartBasis']
        assert view['previous'] == [151.5, -158.5, 223.36] and view['occludedBy'] == 'B_13311', k
        assert view['toward'] == [123.3309, -194.6257] and view['purpose'], k
        eye, target = next(v[2:4] for v in checks['views'] if v[0] == 'centauri-walk')
        assert eye == [*STORE_VIEW[:2], -2.601] and target[:2] == view['toward'], k
        if revision == 'r5':
            assert 'centauri-fabric' in names, (k, 'new awning close-up')
            assert any('dE05TVRivQTGOpA-7I_djw,208,14,' in u for u in links)
            assert all(t in doc['note'] for t in ('1211808038', '갈색', '3층', '지지선', '9월')), k
            assert '추정' in doc['limits'] and '9월' in doc['limits']
            assert any(p['published'].startswith('2026. 9.') and
                       p['sha256'] == '42de4c11ba474de998996f78980912cf2731e2bce22d4fe0f058f97ff80acbc4'
                       for p in doc['photos']), (k, 'September storefront reference')
    photos = doc.get('photos', [])
    assert len(photos) == PHOTOS.get(k, 0), k
    for p in photos:
        assert p['url'].startswith('https://') and p['bytes'] > 0 and p['observed'], k
        assert re.fullmatch('[0-9a-f]{64}', p['sha256']), k
    sources = dict(doc.get('sourceSHA256', gis.get('sourceSha256', gis.get('sha256', {}))))
    if 'registerExtractSHA256' in gis:
        sources['register.csv'] = gis['registerExtractSHA256']
    for rec in gis.get('sources', ()):
        sources[rec['url'].split('/')[-2] + '.zip'] = rec['sha256']
    assert sources or k in (ROSSA, CENT), k
    for path, sha in sources.items():
        if path.startswith('https://'):
            assert re.fullmatch('[0-9a-f]{64}', sha)
            continue
        name = path if '/' in path else 'source/' + path
        if name not in hashes:
            hashes[name] = digest(ROOT / name)
        assert hashes[name] == sha, (k, name)
    fit = doc['groundFit']
    assert fit['sampleMaxSpacingM'] == 0.15 and fit['baseEmbedM'] == (0.012 if k in CLIPPED else 0.022), k
    assert fit['basis'] and fit['limits'], k
    footprint = polygon(mesh)
    for edge in EDGES[k]:
        a, u, n, w = wall_axis(mesh, edge)
        p = a + np.linspace(0, w, 25)[:, None] * u
        assert sh.distance(footprint.boundary, sh.points(p)).max() < 0.002, (k, edge, 'survey run')
        assert not sh.contains_xy(footprint, *(p[12] + n * 0.01)) and sh.contains_xy(
            footprint, *(p[12] - n * 0.01)
        ), (k, edge, 'reversed')
    if k in (SPLAY, ROUND):
        ids = [4, 3, 19] if k == SPLAY else [31, 30, 41]
        assert np.array_equal(np.asarray(mesh['vertices'])[ids, :2], fit['reference']['wallEN']), k
    rings = doc.get('obstacles', [])
    assert len(rings) == int(k == ONE), (k, 'unexpected obstacles')
    if k == ONE:
        assert doc['obstacleKinds'] == ['stairs']
        a, u, n, w = wall_axis(mesh, EDGES[k][0])
        step = sh.Polygon(rings[0])
        assert step.is_valid and step.area > 2.0, k
        corners = [
            a + x * u + d * n for x, d in ((0.156, 0.09), (w - 0.148, 0.09), (w - 0.148, 1.098), (0.156, 1.098))
        ]
        assert step.hausdorff_distance(sh.Polygon(corners)) < 0.001, (k, 'step position')


def frozen_archive(batch, revision):
    # The old module, evidence and font come from the pinned archive even
    # after the working tree advances. Never use an old decision to import.
    root = FIRST.parent / revision
    assert digest(root / 'queue.json') == ARCHIVES[revision], (revision, 'manifest changed')
    q = load(root / 'queue.json')
    assert q['recipe'] == batch and q['batch'] == BATCH
    assert digest(root / 'district.blend') == q['districtSHA256']
    for path, sha in q['inputs'].items():
        src = Path(path)
        if src.suffix == '.blend':
            parent = ROOT.parents[1] / path
            if digest(parent) != sha:
                parent = BLENDER / 'review-queue/baselines' / sha / src.name
        elif src.parent.name == 'generated':
            parent = SRC / src.name
        else:
            parent = root / 'sources' / src.name
        assert digest(parent) == sha, (path, 'archive')
    for item in q['entries']:
        assert digest(root / item['file']) == item['sha256'], item['id']
    return {v['id']: {**v, 'folder': root} for v in q['entries']}


def unchanged_source(path, revised_functions):
    """Compare statements shared by both houses, ignoring only the new work."""
    return [
        ast.dump(node)
        for node in ast.parse(path.read_text()).body
        if not (isinstance(node, ast.FunctionDef) and node.name in revised_functions)
    ]


def fourth_decisions(previous):
    """Keep the original three approvals and Centauri hold bound to r4 only."""
    root = FIRST.parent / 'r4'
    assert digest(root / 'queue.json') == FOURTH_SHA256, 'r4 manifest changed'
    entries = {v['id']: v for v in previous['entries']}
    for k, expected in FOURTH_DECISIONS.items():
        path = root / 'decisions' / f'{k}.json'
        assert digest(path) == expected, (k, 'r4 decision changed')
        decision = load(path)
        assert decision['id'] == k and decision['result'] == ('held' if k == CENT else 'approved')
        assert decision['manifestSHA256'] == FOURTH_SHA256
        assert decision['districtSHA256'] == previous['districtSHA256']
        assert decision['sha256'] == entries[k]['sha256'] == digest(root / entries[k]['file']), k
        assert decision['renders'], k
        for name, sha in decision['renders'].items():
            assert digest(root / name) == sha, (k, 'r4 evidence changed', name)


def irim_revision(folder, docs):
    # Keep the failed r3 decision and evidence attached to the failed
    # assembly. Only the new r4 source and image hashes can approve r4.
    previous = FIRST.parent / 'r3'
    assert digest(previous / 'queue.json') == THIRD_SHA256
    old = load(previous / 'queue.json')
    new = load(folder / 'queue.json')
    held = load(previous / 'decisions' / f'{IRIM}.json')
    assert held['id'] == IRIM and held['result'] == 'held' and held['manifestSHA256'] == THIRD_SHA256
    assert held['districtSHA256'] == old['districtSHA256']
    assert held['sha256'] == next(e['sha256'] for e in old['entries'] if e['id'] == IRIM)
    assert held['sha256'] == digest(previous / f'{IRIM}.blend')
    assert f'renders/{IRIM}/irim-band.png' in held['renders']
    for path, sha in held['renders'].items():
        assert digest(previous / path) == sha, (IRIM, 'held evidence', path)
    assert new['recipe'] == old['recipe'] and new['inputs'].keys() == old['inputs'].keys()
    changed = {name for name, sha in old['inputs'].items() if new['inputs'][name] != sha}
    assert changed == {'apps/blender/lane6ma.py', 'packages/gis/lane6ma-review.json'}, ('r4 scope', changed)
    module = previous / 'sources/lane6ma.py'
    assert digest(module) == old['inputs']['apps/blender/lane6ma.py']
    assert unchanged_source(module, {'irim'}) == unchanged_source(folder / 'sources/lane6ma.py', {'irim'})
    r3 = {}
    for _, stem, _ in old['recipe']['sources']:
        file = previous / 'sources' / (stem + '-review.json')
        assert digest(file) == old['inputs']['packages/gis/' + file.name]
        r3.update(load(file))
    assert {k for k in docs if docs[k] != r3[k]} == {IRIM}, 'other r3 studies changed'
    assert r3[IRIM].keys() == docs[IRIM].keys()
    assert {f for f in docs[IRIM] if docs[IRIM][f] != r3[IRIM][f]} == {'note', 'estimatesM'}
    return previous, r3


def centauri_revision(folder, docs):
    """Check r5 against the actual inputs and results of the held r4 build."""
    previous = FIRST.parent / 'r4'
    old = load(previous / 'queue.json')
    new = load(folder / 'queue.json')
    assert digest(previous / 'queue.json') == FOURTH_SHA256
    frozen_archive(old['recipe'], 'r4')
    assert old['recipe'] == new['recipe'] and old['inputs'].keys() == new['inputs'].keys()
    changed = {k for k, v in old['inputs'].items() if new['inputs'][k] != v}
    assert changed == {'apps/blender/lane6na_pair.py', 'packages/gis/lane6na-pair-review.json'}, (
        'unexpected r5 input change', changed
    )
    assert old['districtSHA256'] != new['districtSHA256'], 'r4 assembly reused'
    for prior, item in zip(old['entries'], new['entries'], strict=True):
        k = prior['id']
        assert prior.keys() == item.keys()
        allowed = {'sha256', 'limits'} if k == CENT else {'sha256'}
        assert all(prior[f] == item[f] for f in prior.keys() - allowed), (k, 'r5 queue drift')
        if k == CENT:
            assert item['sha256'] != prior['sha256'], (k, 'held copy reused')
    module = previous / 'sources/lane6na_pair.py'
    revised = folder / 'sources/lane6na_pair.py'
    # Require the module's shared Side methods, Villa Rossa and dispatch to
    # stay unchanged. Only Centauri can call the new bond helper.
    def functions(path):
        items = [n for n in ast.parse(path.read_text()).body if isinstance(n, ast.FunctionDef)]
        assert len(items) == len({n.name for n in items}), (path.name, 'shadowed function')
        return {n.name: n for n in items}

    base, updated = functions(module), functions(revised)
    assert updated.keys() == base.keys() | {'charcoal'}
    assert unchanged_source(module, {'centauri'}) == unchanged_source(revised, {'centauri', 'charcoal'}), (
        'shared r5 code drift'
    )
    assert sum(isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'charcoal'
               for n in ast.walk(updated['centauri'])) == 2, 'missing charcoal runs'
    assert ast.dump(base['centauri']) != ast.dump(updated['centauri']), 'missing Centauri change'
    assert ast.dump(base['centauri'].args) == ast.dump(updated['centauri'].args)
    r4 = {}
    for _, stem, _ in old['recipe']['sources']:
        r4.update(load(previous / 'sources' / (stem + '-review.json')))
    assert r4.keys() == docs.keys() and {k for k in docs if docs[k] != r4[k]} == {CENT}, 'other r4 studies changed'
    prior, fresh = r4[CENT], docs[CENT]
    assert prior.keys() == fresh.keys()
    assert {f for f in prior if prior[f] != fresh[f]} == {'note', 'limits', 'estimatesM', 'reviewQueue'}
    assert fresh['reviewQueue'].keys() == prior['reviewQueue'].keys()
    for field in ('status', 'blenderChecked'):
        assert prior['reviewQueue'][field] == fresh['reviewQueue'][field], (CENT, field)
    for field in ('views', 'check'):
        assert fresh['reviewQueue'][field][:-1] == prior['reviewQueue'][field], (CENT, field)
    assert fresh['reviewQueue']['views'][-1][0] == 'centauri-fabric'
    return previous, r4


def revision_delta(folder, docs):
    # The first two manifests pin every source including the sign code.
    # Only two transcriptions and three extra camera records changed in r2.
    if folder.name == 'r5':
        folder, docs = centauri_revision(folder, docs)
    if folder.name == 'r4':
        fourth_decisions(load(folder / 'queue.json'))
        folder, docs = irim_revision(folder, docs)
    initial, second = FIRST, FIRST.parent / 'r2'
    for root in (initial, second):
        assert digest(root / 'queue.json') == ARCHIVES[root.name], root.name
    first_inputs = load(initial / 'queue.json')['inputs']
    second_inputs = load(second / 'queue.json')['inputs']
    additions = {ONE: 'gail36-stair', UBER: 'uber-open', ROUND: 'corner7811-clear'}
    for module in MODULES:
        name = module.replace('_', '-') + '-review.json'
        for root, inputs in ((initial, first_inputs), (second, second_inputs)):
            assert digest(root / 'sources' / name) == inputs['packages/gis/' + name], name
        module_path = folder / 'sources' / (module + '.py')
        original = initial / 'sources' / module_path.name
        earlier = second / 'sources' / module_path.name
        key = 'apps/blender/' + module_path.name
        assert digest(original) == first_inputs[key] and digest(earlier) == second_inputs[key], module
        # Check the unchanged sibling in each shared module independently.
        edits = {'lane6ma': {'irim'}, 'sr_house': {'stamp', 'clover', 'buffet'}}.get(module, set())
        assert unchanged_source(original, edits) == unchanged_source(earlier, edits), (module, 'r2')
        if folder.name == 'r3' and module == 'lane6ma':
            assert unchanged_source(earlier, {'kara'}) == unchanged_source(module_path, {'kara'}), (module, 'r3')
        else:
            assert digest(module_path) == second_inputs[key], module
        old = load(initial / 'sources' / name)
        for k, record in load(second / 'sources' / name).items():
            if k in additions:
                prior = old[k]['reviewQueue']['views']
                current = record['reviewQueue']['views']
                assert current[:-1] == prior and current[-1][0] == additions[k], (k, 'camera revision')
                prior.append(current[-1])
            if k not in REVISED_SIGNS:
                assert record == old[k], (k, 'unexpected r2 evidence')
            if folder.name == 'r3' and k in (KARA, CENT):
                allowed = (
                    {'viewStart', 'reviewQueue', 'note', 'viewStartBasis'}
                    if k == CENT
                    else {'reviewQueue', 'note', 'limits', 'otherViews'}
                )
                for field in (docs[k].keys() | record.keys()) - allowed:
                    assert docs[k][field] == record[field], (k, 'unexpected r3 change', field)
            else:
                assert record == docs[k], (k, 'unexpected change after r2')


def records(buildings, meshes, before, revision=None):
    sys.path.insert(0, str(BLENDER))
    from review_status import current

    batch = load(BLENDER / 'review-queue/batches.json')[BATCH]
    assert not batch['keep'] and not batch['bankGrowth']
    assert {m: tuple(ids) for m, _, ids in batch['sources']} == MODULES
    if revision in ARCHIVES and not before:
        queued = frozen_archive(batch, revision)
    else:
        queued = {r['id']: r for r in current(BATCH, batch, verify=True)}
    assert queued.keys() == EXPECTED.keys() == DIMENSIONS.keys() == EDGES.keys()
    folder = queued[KARA]['folder']
    assert all(r['folder'] == folder for r in queued.values())
    assert not revision or revision == folder.name, (revision, folder.name)
    assert folder.name in REVISIONS, ('review new revision first', folder.name)
    manifest = load(folder / 'queue.json')
    hashes = {}
    for name in ('map.json', 'meshes.json', 'terrain.json', 'gardens.json', 'roof-plan.json'):
        rel = 'generated/' + name
        hashes[rel] = digest(SRC / name)
        assert hashes[rel] == manifest['inputs']['packages/gis/' + rel], name
        if before and (before / rel).is_file():
            assert digest(before / rel) == hashes[rel], name
    with (ROOT / 'source/register.csv').open(encoding='utf-8-sig') as stream:
        titles = {x['id']: x for x in csv.DictReader(stream)}
    docs = {}
    for module, stem, keys in batch['sources']:
        entries = load(folder / 'sources' / (stem + '-review.json'))
        assert entries.keys() == set(keys) and not entries.keys() & docs.keys(), stem
        for k, doc in entries.items():
            item = queued[k]
            assert item['source'] == module and item['limits'] == doc['limits'], k
            assert item['address'] == buildings[k]['address'], k
            evidence(k, buildings[k], doc, meshes[k], titles[buildings[k]['register']], hashes, folder.name)
        docs.update(entries)
    if folder.name != 'r1':
        revision_delta(folder, docs)
    print(folder.name, 'verified source archive and', len(docs), 'title records')
    return queued, docs


def shell(glb, k, row, footprint):
    g, h = row['groundM'] - 55, row['height']
    body = np.concatenate([t for _, t in glb.triangles(glb.nodes[k], g)])
    for side, part in (('base', body[body[:, :, 2].max(1) < 0.001]), ('top', body[body[:, :, 2].min(1) > 0.001])):
        assert plan(part).symmetric_difference(footprint).area < 0.04, (k, side)
    foundation = layer(glb, k, 'Foundation', g)
    z = foundation[:, :, 2]
    assert z.min() < 0 and abs(z.max() - 0.015) < 0.001, k
    top = foundation[(z > 0.014).sum(1) == 2]
    rim = sh.multilinestrings(top[top[:, :, 2] > 0.014][:, :2].reshape(-1, 2, 2))
    assert rim.hausdorff_distance(footprint.boundary) < 0.002 and abs(rim.length - footprint.length) < 0.01, k
    fixed = {
        p['name']
        for p in glb.parts[k]
        if p['extras']['layer'] in ('Roof', 'RoofStudy', 'Equipment', 'Foundation', 'Plant')
    }
    names = {'Foundation_Stone'}
    if k in PITCHED:
        names.add('Roof_Zinc')
    else:
        names.add('Roof_Roof2')
        names.update('Equipment_' + m for m in ('Concrete', 'Frame', 'Shade', 'Steel'))
    assert fixed == {k + '_' + p for p in names}, (k, 'fixed layers', fixed)
    roof = layer(glb, k, 'Roof', g)
    finish = plan(roof)
    if k in PITCHED:
        assert finish.symmetric_difference(footprint).area < 0.04, k
        assert abs(roof[:, :, 2].min() - PITCHED[k]) < 0.002 and abs(roof[:, :, 2].max() - h - 0.032) < 0.001, k
    else:
        assert footprint.buffer(0.001).covers(finish) and finish.area > 0.74 * footprint.area, k
        assert np.allclose(roof[:, :, 2], h + 0.065, atol=0.001, rtol=0), k


def selected(before, after, requested, queue):
    assert before.keys() == after.keys()
    for field in before.keys() - {'buildings'}:
        assert before[field] == after[field], ('map changed', field)
    a, b = before['buildings'], after['buildings']
    assert a.keys() == b.keys() and len(a) == 435
    changed = {k for k in a if a[k] != b[k]}
    assert changed and changed <= EXPECTED.keys(), ('missing or unrelated changes', changed)
    if requested:
        assert changed == set(requested), ('unexpected selection', changed ^ set(requested))
    for k in changed:
        assert queue[k]['status'] == 'approved', (k, 'not approved')
        for f in (a[k].keys() | b[k].keys()) - {'observed', 'architectureReview'}:
            assert f in a[k] and a[k][f] == b[k][f], (k, f)
    return sorted(changed)


def provenance(glb, k, row, doc):
    extra = glb.nodes[k]['extras']
    arch, obs = row['architectureReview'], row['observed']
    assert arch['districtStudy'] == '2026-12-frontage' and extra['profile'] == EXPECTED[k][3], k
    for f in (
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
        assert arch.get(f) == doc.get(f), (k, f)
    assert extra['design_reference'] == doc['url'] and extra['observation_limits'] == doc['limits'], k
    assert doc['note'] in obs['note'] and obs['addressSource'] == doc['addressSource'], k
    assert all(v in obs['otherViews'] for v in doc['otherViews']), k
    assert doc['sign'] == obs['sign'] == extra.get('observed_sign', ''), k
    assert extra['front_grade_estimate'] and extra['roof_approximate'], k
    if k in WALL_COUNTS:
        assert extra['street_walls'] == WALL_COUNTS[k], k


def panes(k, width, axes, revision):
    """Sill strips by survey run, skin, depth, station range and head.

    Return each physical pane separately. Neighbourhood shops leave room
    for the posts. The paired panes at the Gail-ro landing stand
    above the slope and are deliberately excluded from ground tests.
    """

    def run(i, l, r, count, head, doors=(), *, depth=0.153, margin=0.0, pane='Pane3', door='Smoked'):
        for j in range(count):
            a = l + j * (r - l) / count
            b = l + (j + 1) * (r - l) / count
            yield i, door if j in doors else pane, depth, a + margin, b - margin, head

    if k == KARA and revision in STORE_REVISIONS:
        yield from run(0, 2.793, 4.314, 2, 2.447, (0, 1))
        yield from run(0, 4.79, 7.418, 3, 2.56, (1,))
    elif k == KARA:
        yield from run(0, 0.414, 2.455, 2, 2.363, (0, 1))
        yield from run(0, 2.476, 6.792, 4, 2.37)
    elif k == IRIM:
        yield from run(0, 2.923, 6.112, 3, 2.467)
        yield from run(0, 6.524, width[0] - 0.007, 1, 2.471, (0,))
        yield from run(1, 0.036, width[1] - 0.267, 3, 2.462)
    elif k == ROSSA:
        yield from run(0, 0.621, 5.027, 4, 3.178, (3,), depth=0.117, margin=0.02)
        yield from run(1, 3.084, 8.814, 4, 3.501, (0,), depth=0.117, margin=0.02)
        yield 1, 'Smoked', 0.124, 0.464, 2.276, 2.437
    elif k == CENT:
        for i, l, r, n, j, t in (
            (1, 0.147, 3.061, 3, 1, 2.907),
            (2, 0.731, 5.029, 4, 3, 3.204),
            (2, 5.519, 9.726, 4, 0, 3.204),
        ):
            yield from run(i, l, r, n, t, (j,), depth=0.117, margin=0.02)
    elif k == ONE:
        for i in (1, 2, 3):
            yield from run(i, 0.156, width[i] - 0.156, 3, 2.161)
        yield from run(4, 0.185, width[4] - 0.198, 9, 2.188, (1, 2))
    elif k == RETAIL:
        split = width[0] * 0.653
        yield from run(0, 0.36, split - 0.381, 6, 2.367)
        yield from run(0, split + 0.72, width[0] - 0.791, 2, 2.363, (0, 1))
    elif k in (UBER, MINDI):
        runs = (
            (
                (0, 0.529, 4.473, 3, 3.183, 'Smoked'),
                (0, 4.479, 7.988, 3, 3.183, 'Pane3'),
                (0, 8.571, 10.635, 1, 2.864, 'Smoked'),
                (2, 0.091, 2.985, 3, 3.476, 'Smoked'),
                (3, 0.092, 1.893, 1, 2.587, 'Smoked'),
            )
            if k == UBER
            else (
                (0, 3.096, width[0] - 0.044, 5, 3.636, 'Smoked'),
                (1, 0.041, width[1] - 0.041, 4, 3.636, 'Pane0'),
                (2, 0.048, 3.309, 3, 3.636, 'Pane3'),
                (2, 3.684, 6.776, 3, 3.636, 'Smoked'),
                (4, 0.066, 1.712, 1, 2.651, 'Smoked'),
            )
        )
        for i, l, r, count, head, mat in runs:
            yield from run(i, l, r, count, head - 0.08, depth=0.131, margin=0.031, pane=mat)
    elif k in (SPLAY, ROUND):
        if k == SPLAY:
            yield from run(0, 2.856, width[0] - 0.031, 7, 2.453, (1, 2))
        else:
            yield from run(0, 0.709, width[0] - 0.035, 6, 2.712, (2, 3))

        # Half-angle miter at each of the eight facets of the arc.
        def join(i):
            if i == len(axes) - 1:
                return 0.0
            u, v = axes[i][1], axes[i + 1][1]
            return 0.153 * (u[0] * v[1] - u[1] * v[0]) / (1 + u @ v)

        for i in range(1, len(width)):
            yield i, 'Smoked', 0.153, -join(i - 1), width[i] + join(i), 2.453 if k == SPLAY else 2.712
    elif k == SR:
        yield from run(0, 2.848, 10.898, 6, 2.135, (0,), depth=0.103, pane='Smoked', door='Pane1')
    elif k == MA:
        yield from run(0, 1.061, width[0] - 1.033, 4, 2.782, depth=0.103, pane='Smoked')


class Front:
    def __init__(self, k, mesh, row, doc, surface, glb, revision='r1'):
        self.revision = revision
        self.revised = revision != 'r1'
        self.k = k
        self.grade = row['groundM'] - 55
        self.axes = [wall_axis(mesh, edge) for edge in EDGES[k]]
        self.w = [edge[-1] for edge in self.axes]
        self.glb, self.surface, self.cache = glb, surface, {}
        self.embed = doc['groundFit']['baseEmbedM']

    def vertices(self, i, group, material):
        slot = (i, group, material)
        if slot not in self.cache:
            a, u, n, _ = self.axes[i]
            t = layer(self.glb, self.k, group, self.grade, {material}).reshape(-1, 3)
            self.cache[slot] = np.column_stack(((t[:, :2] - a) @ u, (t[:, :2] - a) @ n, t[:, 2]))
        return self.cache[slot]

    def require(self, i, group, material, x, d, z):
        pts = self.vertices(i, group, material)
        distance = np.abs(pts - [x, d, z]).max(axis=1).min()
        assert distance < 0.003, (self.k, EDGES[self.k][i], group, material, 'missing vertex', x, d, z, distance)

    def paving(self, i, x, d):
        a, u, n, _ = self.axes[i]
        points = a + np.asarray(x)[..., None] * u + np.asarray(d)[..., None] * n
        z = self.surface.heights(points.reshape(-1, 2)).reshape(points.shape[:-1]) - self.grade
        assert np.isfinite(z).all(), (self.k, i, 'ground missing')
        return np.minimum(z, 0) if self.k in CLIPPED else z

    def contact(self):
        group = 'Facade' if self.k in CLIPPED else 'Glazing'
        gaps = []
        for i, mat, d, l, r, head in panes(self.k, self.w, self.axes, self.revision):
            assert -0.1 <= l < r <= self.w[i] + 0.1, (self.k, i, l, r)
            x = np.linspace(l, r, ceil((r - l) / 0.15) + 1)
            floor = self.paving(i, x, d)
            low = floor - self.embed
            if self.glb:
                # Find the vertices of this specific pane, not any nearby
                # glass. The top and bottom follow the same subdivision.
                pts = self.vertices(i, group, mat)
                z = pts[(abs(pts[:, 1] - d) < 0.001) & (pts[:, 0] >= l - 0.001) & (pts[:, 0] <= r + 0.001)]
                distance = abs(z[:, 0] - x[:, None])
                for target in (low, head):
                    delta = np.maximum(distance, abs(z[:, 2] - np.broadcast_to(target, x.shape)[:, None]))
                    assert len(z) and delta.min(axis=1).max() < 0.003, (self.k, 'glass station', i, mat, l, r)
                low = z[(distance + abs(z[:, 2] - low[:, None])).argmin(axis=1), 2]
            t = np.linspace(x[:-1], x[1:], 9)
            gap = np.linspace(low[:-1], low[1:], 9) - self.paving(i, t, d)
            assert abs(gap[[0, -1]] + self.embed).max() < 0.003, (self.k, 'sill inset')
            gaps.append(gap)
        gap = np.hstack(gaps)
        print(
            f'{self.k} | {len(gaps)} panes | {gap.shape[1]} ground strips | '
            f'{1000 * gap.min():.2f} to {1000 * gap.max():.2f} mm'
        )
        assert gap.max() < 0.005 and gap.min() > -0.05, (self.k, 'interpolated sill', gap.min(), gap.max())

    def stairs(self):
        w = self.w[0]
        landing = self.paving(0, [0.156, 0.156, w - 0.162, w - 0.162], [0.124, 1.05, 0.124, 1.05]).max() + 0.387
        self.require(0, 'Glazing', 'Smoked', 0.184, 0.141, landing + 0.034)
        for j in range(3):
            d = 1.09 - j * 0.293
            z = landing - 0.131 * (2 - j)
            self.require(0, 'Detail', 'Earth', 0.156, d, z)
            self.require(0, 'Detail', 'Bark', 0.152, d + 0.008, z + 0.003)
        x = np.linspace(0.156, w - 0.162, ceil((w - 0.318) / 0.15) + 1)
        for s, z in zip(x, self.paving(0, x, 1.076)):
            self.require(0, 'Detail', 'Earth', s, 1.076, z - 0.022)

    def irim_boards(self):
        # All measurements are from actual triangles projected into the
        # local front wall frame. Test both piers, including the higher
        # horizontal concrete joints that obscured the lower caption in r3.
        def detail(name, l, r, b, t):
            pts = self.vertices(0, 'Detail', name)
            region = (
                (pts[:, 0] >= l - 0.0005)
                & (pts[:, 0] <= r + 0.0005)
                & (pts[:, 2] >= b - 0.0005)
                & (pts[:, 2] <= t + 0.0005)
            )
            return pts[region]

        front = -np.inf
        for l, r in ((2.525, 2.914), (6.121, 6.515)):
            for mat, depth in (('WhiteBrick', 0.249), ('Zinc', 0.253), ('Concrete', 0.254)):
                pts = detail(mat, l, r, 2.886, 3.962)
                assert len(pts) and abs(pts[:, 1].max() - depth) < 0.0005, (IRIM, 'pier depth', l, mat)
                front = max(front, pts[:, 1].max())
            for i in range(32, 42):
                for x in (l, r):
                    self.require(0, 'Detail', 'Concrete', x, 0.254, 0.092 * i)

        def board(mat, l, r, b, t, depth):
            pts = detail(mat, l, r, b, t)
            for x in (l, r):
                for z in (b, t):
                    corner = pts[(abs(pts[:, 0] - x) < 0.0005) & (abs(pts[:, 2] - z) < 0.0005)]
                    assert len(corner) and abs(corner[:, 1].max() - depth) < 0.0005, (
                        IRIM,
                        mat,
                        'board corner',
                        x,
                        z,
                    )
            assert abs(pts[:, 1].max() - depth) < 0.0005, (IRIM, mat, 'board depth')
            return pts[:, 1].max()

        lower = board('Graphite', 2.52, self.w[0] - 0.02, 2.886, 3.962, 0.260)
        upper = board('Yellow', 2.523, self.w[0] - 0.024, 3.354, 3.894, 0.267)
        assert lower - front > 0.005 and upper - lower > 0.006, (IRIM, 'covered sign', front, lower, upper)
        return lower, upper

    def lettering(self, footprint):
        # Per-board centre, outward projection and physical envelope.
        # On the double-sided blade the long axis is normal to the facade.
        w = self.w
        k = self.k
        signs = {
            KARA: [
                (0, 'Frame', 0.222, 0.322, 1.324, 0.18, 0.125),
                (0, 'Frame', (7.188 + w[0]) / 2, 0.506, 3.252, 1.806, 0.427),
            ],
            IRIM: [(0, 'Obsidian', 5.279, 0.281, 3.626, 5.046, 0.391)],
            ROSSA: [
                (0, 'Ivory', 0.296, 0.168, 1.476, 0.301, 0.116),
                (1, 'Ivory', 9.258, 0.165, 1.341, 0.391, 0.15),
                (1, 'Frame', 3.141, 0.508, 3.377, 1.528, 0.144),
                (1, 'Frame', 7.867, 0.508, 3.377, 1.852, 0.105),
                (1, 'Frame', 3.771, 0.135, 1.71, 0.773, 0.126),
            ],
            CENT: [
                (1, 'Frame', 1.611, 0.327, 3.576, 2.311, 0.247),
                (2, 'Earth', 2.261, 0.357, 3.657, 1.039, 0.286),
                (2, 'Earth', 3.869, 0.357, 3.657, 0.756, 0.269),
                (2, 'PearlWhite', 7.62, 0.238, 3.705, 2.738, 0.389),
                (2, 'Ivory', 0.501, 0.575, 3.61, 0.734, 0.153),
                (2, 'Ivory', 0.625, 0.575, 3.61, 0.734, 0.153),
            ],
            RETAIL: [(0, 'Frame', w[0] - 0.445, 0.235, 1.535, 0.379, 0.231)],
            UBER: [
                (0, 'Frame', 0.374, 0.196, 1.837, 0.188, 0.105),
                (0, 'Graphite', 2.516, 0.252, 3.449, 3.617, 0.287),
            ],
            SR: [
                (0, 'Obsidian', 5.276, 0.585, 3.333, 3.072, 0.731),
                (0, 'Frame', 8.998, 0.598, 3.341, 2.989, 0.564),
            ],
            MA: [(0, 'Frame', w[0] - 0.317, 0.204, 1.259, 0.27, 0.167)],
        }.get(k, [])
        if self.revision in STORE_REVISIONS and k == KARA:
            signs = [
                (0, 'Frame', 2.287, 0.385, 1.481, 0.185, 0.129),
                (0, 'Frame', 8.349, 0.511, 3.501, 1.795, 0.453),
            ]
        if self.revision == 'r5' and k == CENT:
            signs[0] = (1, 'Frame', 1.611, 0.714, 3.025, 1.357, 0.119)
        if self.revision in IRIM_REVISIONS and k == IRIM:
            boards = self.irim_boards()
            signs = [
                (0, 'Frame', 4.431, 0.288, 3.627, 2.849, 0.374),
                (0, 'Crimson', 6.779, 0.288, 3.627, 1.651, 0.374),
                (0, 'Yellow', 4.306, 0.274, 3.146, 1.964, 0.234),
                (0, 'Frame', 6.238, 0.274, 3.146, 1.915, 0.234),
            ]
        elif self.revised and k == IRIM:
            signs = [
                (0, 'Frame', 4.431, 0.282, 3.627, 2.849, 0.374),
                (0, 'Crimson', 6.779, 0.282, 3.627, 1.651, 0.374),
                (0, 'Yellow', 4.306, 0.252, 3.146, 1.964, 0.234),
                (0, 'Frame', 6.292, 0.252, 3.146, 1.915, 0.234),
            ]
        if self.revised and k == SR:
            signs = [
                (0, 'Crimson', 3.198, 0.593, 3.496, 0.591, 0.28),
                (0, 'Obsidian', 4.774, 0.591, 3.493, 2.337, 0.514),
                (0, 'Frame', 8.117, 0.602, 3.484, 3.351, 0.466),
                (0, 'Obsidian', 4.396, 0.591, 3.006, 2.532, 0.201),
                (0, 'Obsidian', 8.113, 0.591, 3.006, 4.443, 0.201),
            ]
        if k == ONE:
            signs = [(i, 'Frame', w[i] * 0.5, 0.219, 2.608, w[i] - 0.379, 0.182) for i in (1, 2, 3)]
        nodes = {p['name'] for p in self.glb.parts[k] if p['extras']['layer'] == 'Sign'}
        assert nodes == {k + '_Sign_' + s[1] for s in signs}, (k, 'sign groups', nodes)
        covered = {}
        for i, mat, x, d, z, width, height in signs:
            pts = self.vertices(i, 'Sign', mat)
            blade = k == CENT and mat == 'Ivory'
            extents = [0.046, width / 2 + 0.005] if blade else [width / 2 + 0.005, 0.08]
            if self.revised and k == SR and mat == 'Crimson':
                # Undo the 0.34-radian seal rotation in the facade plane.
                u, v = pts[:, 0] - x, pts[:, 2] - z
                c, s = np.cos(0.34), np.sin(0.34)
                pts = np.column_stack((x + c * u + s * v, pts[:, 1], z - s * u + c * v))
            mask = (abs(pts - [x, d, z]) < [*extents, height / 2 + 0.005]).all(axis=1)
            glyph = pts[mask]
            assert len(glyph) > 12 and np.ptp(glyph[:, 2]) > 0.035, (k, 'letters', i, mat, x, z)
            if self.revision == 'r5' and k == CENT and mat == 'Frame':
                # The centre of the extrusion is in front of the valance.
                # Even the back of the text must clear the silver trim.
                back, front = glyph[:, 1].min(), glyph[:, 1].max()
                assert abs((back + front) / 2 - d) < 0.001 and 0.704 < back < d < front, (k, 'fabric clearance')
                assert glyph[:, 2].min() > 2.954 and glyph[:, 2].max() < 3.092, (k, 'off valance')
                print(f'{k} lettering back {back:.5f} m, gap to trim {(back - 0.704) * 1000:.2f} mm')
            if self.revised and k == SR:
                assert abs(glyph[:, 1].min() - d) < 0.002, (k, 'sign back depth', mat, x)
            if (self.revised and k == IRIM) or (self.revision in STORE_REVISIONS and k == KARA):
                assert abs(0.5 * (glyph[:, 1].min() + glyph[:, 1].max()) - d) < 0.002, (k, 'letter depth', mat, x)
            if k == IRIM and self.revision in IRIM_REVISIONS:
                upper = z > 3.354
                back = glyph[:, 1].min()
                gap = back - boards[int(upper)]
                assert gap > (0.0045 if upper else 0.0035) and gap < 0.007, (k, 'letter clearance', mat, z, gap)
                assert (0.267 if upper else 0.260) < back < d < glyph[:, 1].max(), (k, 'letter extrusion', mat, z)
                print(f'{k} {mat} z={z:.3f} m | back {back * 1000:.2f} mm | clearance {gap * 1000:.2f} mm')
            long_axis = int(blade)
            assert np.ptp(glyph[:, long_axis]) > width * 0.32, (k, 'letter width', i, mat)
            for j in (long_axis, 2):
                assert abs(0.5 * (glyph[:, j].max() + glyph[:, j].min()) - (x, d, z)[j]) < 0.009, (
                    k,
                    'off-centre sign',
                    i,
                    mat,
                )
            covered[mat] = mask if mat not in covered else covered[mat] | mask
        for mat, mask in covered.items():
            assert mask.all(), (k, 'unexpected lettering', mat)
        if nodes:
            pts = layer(self.glb, k, 'Sign', self.grade).reshape(-1, 3)
            assert sh.contains_xy(footprint.buffer(1.25), *pts[:, :2].T).all(), (k, 'detached sign')

    def centauri_finish(self):
        """r5. Inspect the exported layers, including the street-facing return."""
        assert self.k == CENT and self.revision == 'r5'
        w = self.w
        # A material name alone cannot verify that the new panel exports
        # in grey or the awning in brown. Check their linear glTF factors.
        palette = {m['name']: m['pbrMetallicRoughness'] for m in self.glb.doc['materials']
                   if m['name'] in ('Graphite', 'Earth', 'Zinc', 'WhiteBrick', 'Smoked')}
        for name, rgb in (
            ('Graphite', '4a535d'), ('Earth', '5f5040'), ('Zinc', '59626c'),
            ('WhiteBrick', 'e3dfd7'), ('Smoked', '405564'),
        ):
            srgb = np.frombuffer(bytes.fromhex(rgb), dtype='u1') / 255
            expected = ((srgb + 0.055) / 1.055) ** 2.4
            assert np.allclose(palette[name]['baseColorFactor'][:3], expected, atol=0.00001, rtol=0), (
                CENT, 'finish colour', name
            )
        # DarkBrick has an orange tile map. The return of the untouched
        # building is outside the three measured faces and is left alone.
        for node in self.glb.parts[CENT]:
            if node['extras']['layer'] not in ('Facade', 'Trim', 'Detail'):
                continue
            for mat, tris in self.glb.triangles(node, self.grade):
                if mat not in ('Crimson', 'DarkBrick', 'Brick'):
                    continue
                mid = tris.mean(axis=1)
                for a, u, n, span in self.axes:
                    x, d = ((mid[:, :2] - a) @ np.stack([u, n]).T).T
                    assert not np.any((x > 0.01) & (x < span - 0.01) & (d > 0.04) & (d < 0.72)), (
                        CENT, 'old warm finish on revised face', mat
                    )

        def detail(i, mat, x, d, z):
            self.require(i, 'Detail', mat, x, d, z)

        def skin(i, mat, x, d, z):
            self.require(i, 'Facade', mat, x, d, z)

        # Verify the grey stretcher-bond joints across both walls, including
        # the offset of odd courses and the stop at the shop boundary.
        courses = ceil(12 / 0.113)
        pitch = 12 / courses
        for i, end in ((0, w[0]), (2, 5.23)):
            for x in (0, end):
                skin(i, 'Graphite', x, 0.061, 12.)
                skin(i, 'Graphite', x, 0.061, self.paving(i, x, 0.061) - self.embed)
            pts = self.vertices(i, 'Facade', 'Zinc')
            pts = pts[(abs(pts[:, 1] - 0.068) < 0.001) & (pts[:, 0] >= 0) & (pts[:, 0] < end)]
            for j in range(courses):
                joints = np.arange(0.188 if j % 2 else 0.377, end - 0.015, 0.377)
                expected = np.sort(np.r_[joints, joints + 0.005])
                for height in (pitch * j + 0.004, pitch * (j + 1) - 0.004):
                    found = np.unique(pts[abs(pts[:, 2] - height) < 0.001, 0])
                    assert len(found) == len(expected) and np.allclose(found, expected, atol=0.001, rtol=0), (
                        CENT, 'running bond', i, j, height
                    )
        for x, z in itertools.product((0.01, 3.511), (6.764, 9.552)):
            skin(0, 'WhiteBrick', x, 0.081, z)
        for i, x in ((1, 0.), (1, w[1]), (2, 5.23), (2, w[2])):
            skin(i, 'WhiteBrick', x, 0.061, 12.)
        # The two NE awnings are separate at the 438 mm setback. Check
        # each sloping cloth, its front board and the bright outer lip.
        delta = self.axes[1][0] - self.axes[0][0]
        assert abs(abs(delta @ self.axes[0][2]) - 0.438) < 0.002, (CENT, 'NE wall setback')
        for i in (0, 1):
            for x in (0.071, w[i] - 0.056):
                detail(i, 'Earth', x, 0.670, 3.081)
                detail(i, 'Earth', x, 0.163, 3.412)
            for x in (0.072, w[i] - 0.057):
                detail(i, 'Earth', x, 0.697, 3.092)
            detail(i, 'Graphite', 0.021, 0.292, 3.727)
            detail(i, 'Alu', 0.071, 0.704, 3.102)
            detail(i, 'Steel', 0.071, 0.202, 3.460)
        for x in (0.198, 5.491):
            for x0, d in itertools.product((x - 0.179, x + 0.179), (0.09, 0.281)):
                self.require(0, 'Trim', 'Graphite', x0, d, self.paving(0, x0, d) - self.embed)
                self.require(0, 'Trim', 'Graphite', x0, d, 3.544)
        # Suspended glass canopy and both diagonal ties over the SW door.
        for x, d, z in itertools.product((3.814, 5.106), (0.173, 0.893), (2.615, 2.651)):
            detail(2, 'Smoked', x, d, z)
        for x in (3.808, 5.111):
            detail(2, 'Steel', x, 0.906, 2.673)
        for x in (3.899, 5.023):
            detail(2, 'Steel', x - 0.026, 0.897, 2.674)
            detail(2, 'Alu', x - 0.008, 0.130, 3.298)
            detail(2, 'Alu', x + 0.008, 0.851, 2.667)
            detail(2, 'Zinc', x - 0.038, 0.135, 3.325)

    def openings(self):
        # Anchor selected vertices of each storey to the original directed
        # wall. Opposite-facing glass with the same material must not match.
        k, w = self.k, self.w

        def glass(i, mat, x, d, z):
            self.require(i, 'Glazing', mat, x, d, z)

        def skin(i, mat, x, d, z):
            self.require(i, 'Facade', mat, x, d, z)

        def trim(i, mat, x, d, z):
            self.require(i, 'Detail', mat, x, d, z)

        def row(i, mat, l, r, b, count):
            for j in range(count):
                glass(i, mat, l + (r - l) * j / count + 0.028, 0.141, b + 0.034)

        def split(i, l, r, b, points, corner=False):
            for left, right in itertools.pairwise(points):
                x = l + (r - l) * left
                size = (r - l) * (right - left)
                if corner:
                    glass(i, 'Pane3' if size <= 0.96 else 'Pane0', x + 0.026, 0.133, b + 0.045)
                else:
                    glass(i, 'Pane3' if size < 0.88 else 'Pane0', x + 0.021, 0.086, b + 0.037)

        def sash(i, x, width, b, ratio):
            glass(i, 'Smoked', x - width / 2, 0.121, b)
            glass(i, 'Pane0', x - width / 2 + width * ratio, 0.124, b)

        if k == KARA and self.revision in STORE_REVISIONS:
            # The upper right light has a horizontal head, unlike the
            # left light. Both have their rising edge directed to the right.
            for x, z in (
                (1.174, 13.473),
                (4.375, 13.473),
                (4.375, 15.0743),
                (5.238, 13.5237),
                (8.662, 15.125),
                (5.238, 15.125),
            ):
                skin(0, 'Pane3', x, 0.154, z)
            trim(0, 'Alu', 4.819, 0.301, 15.92)
            skin(0, 'PearlWhite', 0.006, 0.069, 3.627)
            for z in (3.888, 7.249):
                row(0, 'Pane1', 0.714, 2.748, z + 0.672, 2)
                row(0, 'Pane3', 3.757, 6.419, z + 0.367, 3)
                row(0, 'Pane0', 7.518, 9.571, z + 0.509, 2)
                for x in (3.703, 7.462):
                    trim(0, 'Obsidian', x, 0.458, z + 0.298)
                    trim(0, 'Graphite', x, 0.461, z + 1.372)
            row(0, 'Pane3', 0.988, 3.26, 11.046, 2)
            row(0, 'Pane1', 4.713, 9.25, 10.964, 3)
            trim(0, 'Graphite', 2.145, 0.369, 1.303)
            trim(0, 'Graphite', 7.031, 0.476, 3.328)
            for lamp in (1.045, 3.887, 6.472, 9.256):
                trim(0, 'Light', lamp - 0.081, 0.294, 3.384)
            skin(0, 'Steel', 8.818, 0.088, 3.411)
            skin(0, 'Graphite', 0.012, 0.086, 3.407)
            for l, r in ((1.82, 2.746), (8.031, 8.797)):
                x = np.linspace(l, r, ceil((r - l) / 0.15) + 1)
                for a, z in zip(x, self.paving(0, x, 0.344)):
                    trim(0, 'PearlWhite', a, 0.344, z - 0.022)
                trim(0, 'Frame', (l + r) / 2 - 0.071, 0.485, 2.94)
                for edge in (l + 0.024, r - 0.052):
                    for j in range(4):
                        trim(0, 'Yellow', edge - 0.01, 0.382, 0.298 + j * 0.159)
        elif k == KARA:
            for z in (3.888, 7.249):
                row(0, 'Pane1', 0.658, 2.316, z + 0.844, 2)
                row(0, 'Pane3', 3.236, 6.562, z + 0.367, 3)
                row(0, 'Pane0', 7.678, 9.849, z + 0.367, 2)
                for x in (3.182, 7.617):
                    trim(0, 'Obsidian', x, 0.458, z + 0.298)
            row(0, 'Pane3', 1.294, 2.587, 11.446, 2)
            row(0, 'Pane1', 5.259, 9.225, 10.964, 3)
            for sign in (-1, 1):
                skin(0, 'Pane3', w[0] / 2 + sign * 0.203, 0.154, 15.203 - 1.67 * 0.078)
            skin(0, 'Ivory', 0.006, 0.069, 3.627)
        elif k == IRIM:
            for z in (4.346, 8.597, 12.848):
                for x in (0.783, 4.678):
                    row(0, 'Pane0', x, x + 2.403, z + 0.475, 2)
                    glass(0, 'Pane2', x - 0.015, 0.25, z + 0.513)
                row(1, 'Pane1', 0.583, 2.56, z + 0.486, 2)
            for x in (3.352, 7.183):
                trim(0, 'Light', x - 0.114, 0.319, 3.948)
            trim(0, 'Yellow', 2.523, 0.267 if self.revision in IRIM_REVISIONS else 0.259, 3.894)
            trim(0, 'Graphite', 2.52, 0.260 if self.revision in IRIM_REVISIONS else 0.235, 2.886 if self.revised else 3.061)
            skin(1, 'WhiteBrick', 0, 0.063, 3.939)
        elif k in (ROSSA, CENT):

            def light(i, x, z):
                mat = ('Pane1', 'Pane3', 'Pane0', 'Pane3', 'Smoked', 'Pane0', 'Pane3')[int((x + z) * 10) % 7]
                skin(i, mat, x, 0.121, z)

            if k == ROSSA:
                glass(0, 'Shade', 6.492, 0.124, 3.072)
                glass(1, 'Smoked', 1.37, 0.124, 3.343)
                trim(1, 'Teal', 2.24, 0.49, 3.487)
                for z in (4.349, 7.618, 11.276):
                    light(0, 0.94, z)
                light(0, 2.603, 14.133)
                for z in (4.426, 7.689):
                    for x, d in ((0.996, 0.417), (4.574, 0.755), (6.989, 0.641)):
                        light(1, x, z + d)
                light(1, 1.823, 11.506)
            else:
                if self.revision == 'r5':
                    self.centauri_finish()
                for i in range(3):
                    z = 4.149 + i * 2.842
                    light(0, 0.432, z + 0.183)
                    light(1, 0.631 - 0.289, z + 0.121)
                    if self.revision == 'r5':
                        light(0, 4.142, z + 0.818)
                        light(1, 2.028 - 0.289, z + 0.121)
                        for x in (0.432, 2.97):
                            self.require(0, 'Trim', 'Graphite', x - 0.046, 0.226, z + 0.183 - 0.064)
                    z = 4.198 + i * 2.849
                    for x, d in ((1.021, 0.223), (5.516, 0.204), (8.35, 0.204)):
                        light(2, x, z + d)
                for x in (2.721, 4.054):
                    light(0, x - 0.342, 12.376)
                trim(2, 'Earth', 0.524, 1.017, 3.861)
                for i in (0, 1):
                    trim(i, 'Earth', 0.072, 0.697, 2.954)
        elif k == ONE:
            self.stairs()
            for i in (2, 3):
                row(i, 'Teal', 0.391 if i == 2 else 0.029, w[i] - (0.025 if i == 2 else 0.368), 7.171, 2)
            for z in (3.98, 7.247):
                for l, r in ((0.321, 3.399), (4.231, 6.808), (7.691, 10.401)):
                    row(4, 'Pane1', l, r, z, 3)
            for i in (1, 2, 3):
                skin(i, 'Alu', 0.008, 0.082, 3.331)
            skin(4, 'Brick', 0, 0.066, 3.322)
        elif k == RETAIL:
            span = w[0] * 0.653
            row(0, 'Pane3', 0.467, span - 0.46, 4.071, 6)
            row(0, 'Pane0', span + 0.72, w[0] - 0.791, 2.97, 3)
            trim(0, 'Blue', w[0] - 0.714, 0.207, 1.324)
            trim(0, 'Steel', 0.161, 0.889, 3.836)
            skin(0, 'Graphite', w[0] * 0.423, 0.123, 8.271)
        elif k == UBER:
            for z in (4.03, 4.03 + 3.326):
                sash(0, 5.351, 2.812, z + 0.049, 0.261)
                glass(0, 'Pane0', w[0] + 0.077, 0.126, z + 0.274)
                glass(1, 'Smoked', -0.075, 0.126, z + 0.274)
            for z in (4.351, 4.351 + 3.166):
                sash(2, 4.538, 2.692, z, 0.295)
            sash(0, 7.12, 4.224, 10.693, 0.22)
            sash(0, 7.12, 4.224, 13.316, 0.79)
            skin(2, 'Pane1', 3.457, 0.191, 15.269)
            trim(0, 'Teal', 0.528, 0.817, 2.226)
            for j in range(4):
                for x in (1.183, 1.498):
                    trim(4, 'Brass', x, 0.112, 0.931 + 0.153 * j)
        elif k == MINDI:
            for j in range(3):
                z = 4.196 + j * 3.259
                glass(0, 'Pane0', -0.046, 0.126, z + 0.087)
                glass(3, 'Pane0', w[3] + 0.069, 0.126, z + 0.087)
                sash(0, 5.827, 1.356, z + 0.548, 0.338)
                sash(1, w[1] * 0.536, 1.18, z + (0.85 if j == 2 else 0.472), 0.489)
                sash(2, 5.36, 1.512, z + 0.377, 0.421)
            skin(2, 'Pane1', 3.445, 0.165, 15.138)
            for x, z in ((4.616, 16.508), (9.978, 16.512)):
                trim(0, 'Curb', x - 0.062, 0.154, z)
        elif k == SPLAY:
            for z in (4.416, 7.938, 11.46):
                split(0, 0.695, 3.145, z + 0.29, (0, 0.762, 1), True)
                split(0, 4.072, 7.551, z + 0.087, (0, 0.214, 0.786, 1), True)
                split(0, 9.431, 10.682, z + 0.578, (0, 0.5, 1), True)
            for i in (0, 1):
                film = self.vertices(i, 'Detail', 'Ochre')
                on_face = film[abs(film[:, 1] - 0.159) < 0.001]
                assert len(on_face) >= 12 and np.ptp(on_face[:, 0]) > w[i] * 0.70, (k, 'window film', i)
        elif k == ROUND:
            for z in (4.546, 8.558, 12.57):
                split(0, 0.588, 2.81, z, (0, 0.673, 1), True)
                split(0, 3.453, 6.764, z, (0, 0.2, 0.8, 1), True)
                split(0, 7.731, 8.446, z + 0.261, (0, 1), True)
                for x in (0.588, 3.453):
                    trim(0, 'Graphite', x + 0.013, 0.338, z + 1.013)
            skin(0, 'Concrete', 0.004, 0.084, 8.223)
            for i in range(1, 9):
                pts = self.vertices(i, 'Facade', 'PearlWhite')
                hits = pts[(abs(pts[:, 1] - 0.072) < 0.0016) & (pts[:, 0] > -0.01) & (pts[:, 0] < w[i] + 0.01)]
                assert len(np.unique(hits[:, 2])) >= 26, (k, 'rounded panel courses', i)
        elif k == SR:
            for z in (4.051, 7.263):
                split(0, 0.058, 3.743, z + 0.37, (0, 0.29, 0.736, 1))
                split(0, 10.01, w[0] - 0.061, z + 0.376, (0, 0.249, 0.71, 1))
            split(0, 9.162, w[0] - 0.068, 10.784, (0, 0.27, 0.71, 1))
            split(0, 8.915, 12.34, 13.711, (0, 0.5, 1))
            for j in range(6):
                skin(0, 'Crimson', 2.848 + j * 8.05 / 6 + 0.045, 0.132, 0.561)
            trim(0, 'PearlWhite', 2.64, 0.587, 3.854)
            if self.revised:
                skin(0, 'Blue', 6.462, 0.599, 3.175)
                for j in range(4):
                    phi = j * np.pi / 2 + 0.785
                    trim(0, 'Green', 10.419 + 0.105 * np.sin(phi), 0.596, 3.516 + 0.105 * np.cos(phi))
                trim(0, 'Green', 10.471, 0.598, 3.303)
                for x in (-0.35, 0.35):
                    for z in (-0.202, 0.202):
                        trim(
                            0,
                            'Crimson',
                            3.198 + x * np.cos(0.34) - z * np.sin(0.34),
                            0.595,
                            3.496 + x * np.sin(0.34) + z * np.cos(0.34),
                        )
            else:
                skin(0, 'Blue', 7.599, 0.599, 2.932)
        elif k == MA:
            for j in range(3):
                z = 4.052 + j * 3.803
                split(0, 0.957, 3.353, z + 0.807, (0, 0.61, 1))
                split(0, 4.538, 5.735, z + 0.392, (0, 1))
                split(0, 6.264, 6.847, z + 1.894, (0, 1))
                split(0, 7.777, 10.055, z + 0.816, (0, 0.344, 1))
            for x in (1.441, 3.607, 5.51, 7.444, 9.527):
                trim(0, 'Light', x - 0.065, 0.513, 3.438)
            trim(0, 'Obsidian', 0.578, 0.664, 3.676)


def street_view(glb, assets, meshes, footprint, after):
    # The old NE starting point looked through the house at no. 154. A
    # heading check alone would accept that view. Test the line to the
    # actual SW storefront, its route cell and its clearance from foliage.
    walk = load(assets / 'walk.json')
    stops = load(assets / 'stops.json')
    x, y, angle = STORE_VIEW
    if after:
        assert np.allclose(walk['starts'][CENT], STORE_VIEW, rtol=0, atol=0.01), CENT
        assert stops[CENT] == [x, y], (CENT, 'different stop')
    assert not any(p == [x, y] for k, p in stops.items() if k != CENT), (CENT, 'occupied stop')
    west, south, east, north = walk['bounds']
    grid = np.fromfile(assets / 'walk-grid.bin', dtype='u1').reshape(north - south, east - west)
    assert grid[int(y - south), int(x - west)] == 1, (CENT, 'southwest route cell')
    theta = np.deg2rad(angle)
    direction = np.array([np.sin(theta), np.cos(theta)])
    eye = sh.Point(x, y)
    ray = sh.LineString([[x, y], [x, y] + 100 * direction])
    length = eye.distance(footprint.intersection(ray))
    old = np.array([151.5, -158.5])
    angle = np.deg2rad(223.36)
    past = sh.LineString([old, old + 100 * np.array([np.sin(angle), np.cos(angle)])])
    first = sh.Point(old)
    assert first.distance(past.intersection(polygon(meshes['B_13311']))) < first.distance(
        past.intersection(footprint)
    ), CENT
    a, u, _, w = wall_axis(meshes[CENT], (23, 20))
    target = [x, y] + length * direction
    assert np.linalg.norm(target - (a + 0.5 * w * u)) < 0.01, (CENT, 'aim shifted')
    line = sh.LineString([[x, y], target])
    approach = sh.LineString([[x, y], target - 1.05 * direction])
    assert approach.distance(solids(walk)) > 0.4, (CENT, 'intervening collision')
    for group in ('poles', 'gardenTrees'):
        assert all(line.distance(sh.Point(a, b)) > 2 for a, b, *_ in walk[group]), (CENT, group)
    # Include the actual projected trees, not only pole centrelines.
    lo, hi = np.asarray(line.bounds).reshape(2, 2)
    for name, node in glb.nodes.items():
        if name.split('_')[0] not in ('Trees', 'Canopy', 'Grove', 'BankGrowth'):
            continue
        for _, tri in glb.triangles(node, 0):
            box = (tri[:, :, :2].min(1) < hi + 1).all(1) & (tri[:, :, :2].max(1) > lo - 1).all(1)
            assert not box.any(), (CENT, 'vegetation near view', name)
    for file, keys, distance in (
        ('meshes.json', {'Roads', 'RoadWidths'}, 19.0),
        ('street.json', {'Road_Stripe', 'Width_Stripe'}, 24.0),
    ):
        doc = load(SRC / file)
        rows = doc if file == 'meshes.json' else doc['overlays']
        shapes = {m['name']: polygon(m) for m in rows if m['name'] in keys}
        assert shapes.keys() == keys and min(line.distance(p) for p in shapes.values()) > distance, (CENT, file)
    print(f'{CENT} southwest sight line clears nearby solids, trees, roads and striping ({length:.3f} m)')


def verify(before, assets, requested, revision=None):
    info = load(assets / 'map.json')
    buildings = info['buildings']
    snapshot = gis_snapshot(SRC)
    meshes = snapshot[2]
    queue, docs = records(buildings, meshes, before, revision)
    prior = load(before / 'map.json') if before else None
    ids = selected(prior, info, requested, queue) if before else list(EXPECTED)
    footprints = {k: polygon(meshes[k]) for k in ids}
    with scene(assets) as glb:
        bodies = verify_city(glb, info, *snapshot)
        for k in ids:
            shell(glb, k, buildings[k], footprints[k])
        if before:
            with scene(before) as old:
                original = verify_city(old, prior, *snapshot)
                assert not compare_bodies(prior, original, info, bodies)
                count, triangles = unchanged(old, glb, set(ids))
                print(f'435 GIS bodies preserved, {count} unchanged nodes ({triangles} triangles)')
                for k in ids:
                    shell(old, k, prior['buildings'][k], footprints[k])
                    retained(old, glb, k)
        if CENT in ids and queue[CENT]['folder'].name in STORE_REVISIONS:
            street_view(glb, assets, meshes, footprints[CENT], bool(before))
        surface = Surface(glb)
        if CENT in ids and queue[CENT]['folder'].name in STORE_REVISIONS:
            height = surface.heights(np.array([STORE_VIEW[:2]]))[0] + 1.65
            assert abs(height + 2.601) < 0.002, (CENT, 'eye clearance')
        print('Exported sill contact' if before else 'Expected sill contact against baseline surface only')
        for k in ids:
            row, doc = buildings[k], docs[k]
            front = Front(k, meshes[k], row, doc, surface, glb if before else None, queue[k]['folder'].name)
            front.contact()
            if before:
                provenance(glb, k, row, doc)
                front.openings()
                front.lettering(footprints[k])
                obstacle_geometry(glb, k, row, doc)
    guidance(assets, buildings, footprints, before)
    if before:
        # The new Gail-ro stair extends the collision outline, but the
        # nearest existing stop is 6.8 m away. Only Centauri requests a
        # different view. Prevent unrelated start/stop drift inside this set.
        previous_walk, current_walk = load(before / 'walk.json'), load(assets / 'walk.json')
        previous_stops, current_stops = load(before / 'stops.json'), load(assets / 'stops.json')
        for k in ids:
            if 'viewStart' not in docs[k]:
                assert previous_stops[k] == current_stops[k], (k, 'destination shifted')
                assert previous_walk['starts'][k] == current_walk['starts'][k], (k, 'start shifted')
        if ONE not in ids:
            assert previous_walk['lanes'] == current_walk['lanes'], 'pedestrian lanes changed'

        print('Verified approved lanes map changes', queue[KARA]['folder'].name, ', '.join(ids))
    else:
        print('Preflight only. No imported detail, visual approval or publication verified.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--preflight', action='store_true', help='check the archive and baseline only')
    mode.add_argument('--before', type=Path, help='assets snapshot immediately before import')
    parser.add_argument('--assets', type=Path, help='map directory to inspect')
    parser.add_argument(
        '--revision',
        choices=REVISIONS,
        help='require this revision. Historical archives are preflight-only.',
    )
    parser.add_argument('--ids', nargs='+', choices=EXPECTED, help='exact subset expected to change')
    args = parser.parse_args()
    if not __debug__:
        parser.error('Run without -O. Checks use assertions.')
    if args.before and not args.assets:
        parser.error('--before requires --assets')
    if args.preflight and args.ids:
        parser.error('--ids applies only to comparisons')
    if args.ids and len(set(args.ids)) != len(args.ids):
        parser.error('Duplicate building ID')
    verify(args.before, args.assets or ROOT.parent / 'assets', args.ids, args.revision)
