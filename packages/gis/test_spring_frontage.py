"""Read-only check of the single B_8805 material recheck after the northern batch.

.venv/bin/python -B test_spring_frontage.py --preflight [--assets CURRENT]
.venv/bin/python -B test_spring_frontage.py --before OLD --assets NEW --ids B_8805

Preflight compares the existing r3 map and the isolated, unapproved material
trial. If r4 has been produced it also compares the individual against that
trial. Only a before/after comparison requires a signed-off r4 with renders.
Nothing is written or approved here.
"""

import argparse
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

import test_spring_materials as materials
from test_district_views import unchanged
from test_gail_frontages import archive, provenance, shell, verify_copy
from test_local_frontages import guidance
from test_spring_materials import CENTRE, DETAIL, ID, OLD, TRANSFERS, require, sha
from test_street_frontages import BLENDER, obstacle_geometry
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

R4 = materials.ROOT / 'rechecks/r4'
EVIDENCE = 'spring-village-review.json'
TRIAL_DOC = materials.TRIAL.parent / ID / EVIDENCE
ASSETS = ROOT.parent / 'assets'
RECIPE = {'sources': [['spring_village', 'spring-village', [ID]]], 'bankGrowth': False, 'keep': []}
ACTIVE = {DETAIL + x for x in TRANSFERS} | {DETAIL + r for r, _, _ in TRANSFERS.values()}
EXTRA = {DETAIL + 'Cover', DETAIL + 'Bark'}


def check_headers(folder, doc):
    queue = load(folder / 'queue.json')
    require(
        queue['batch'] == materials.ROOT.name and queue['recipe'] == RECIPE, 'Not a single-ID recheck'
    )
    (entry,) = queue['entries']
    require(
        entry['id'] == ID and entry['status'] == 'pending' and entry['file'] == ID + '.blend',
        'Selected ID',
    )
    require(sha(folder / 'district.blend') == queue['districtSHA256'], 'District hash')
    require(
        sha(folder / entry['file']) == entry['sha256'] and entry['limits'] == doc['limits'],
        'Individual hash',
    )
    for name, digest in queue['inputs'].items():
        saved = folder / 'sources' / Path(name).name
        if saved.is_file():
            require(sha(saved) == digest, 'Changed archived source ' + name)
    reference = load(TRIAL_DOC)[ID]
    for key in doc.keys() | reference.keys():
        if key in ('note', 'limits', 'reviewQueue'):
            continue
        require(doc[key] == reference[key], 'Changed evidence ' + key)
    require(doc['note'].strip() and doc['limits'].strip(), 'Empty review text')
    before = {row[0]: row[1:] for row in reference['reviewQueue']['views']}
    after = {row[0]: row[1:] for row in doc['reviewQueue']['views']}
    require(
        before.items() <= after.items() and len(after) == len(doc['reviewQueue']['views']),
        'Original cameras',
    )
    return queue


def approval(folder, doc, before):
    # The separate recheck must trace to the old decision and the candidate
    # district. The original twelve-member approval is never a substitute.
    sys.path.insert(0, str(BLENDER))
    import material_recheck as review

    # stage_reviewed checks the live master before writing a copy. Replaying
    # this audit after promotion must still use the *archived* pre-import city.
    require(
        review.FOLDER == folder and review.check(live=False) == 'approved', 'No approved r4 decision'
    )
    baseline = load(review.BASELINE / 'sha256.json')
    for name in ('Gwacheon.glb', 'map.json', 'walk.json', 'walk-grid.bin', 'stops.json'):
        require(sha(before / name) == baseline[name], 'Not the reviewed r4 baseline: ' + name)
    queue = load(folder / 'queue.json')
    decision = load(folder / 'decisions' / f'{ID}.json')
    require(
        decision['id'] == ID
        and decision['result'] == 'approved'
        and decision['note'].strip()
        and decision['recorded'],
        'Missing material review decision',
    )
    for key, path in (
        ('sha256', folder / (ID + '.blend')),
        ('manifestSHA256', folder / 'queue.json'),
        ('districtSHA256', folder / 'district.blend'),
        ('recheckSHA256', folder / 'recheck.json'),
        ('cameraSHA256', folder / 'renders' / ID / 'cameras.json'),
    ):
        require(decision[key] == sha(path), 'Stale approval ' + key)
    cameras = load(folder / 'renders' / ID / 'cameras.json')
    require(queue['districtSHA256'] == decision['districtSHA256'], 'Different approved district')
    for name, *view in doc['reviewQueue']['views']:
        require(cameras.get(name) == view, 'Unreviewed or changed camera ' + name)
    require(
        set(decision['renders']) == {f'renders/{ID}/{name}.png' for name in cameras}, 'Render coverage'
    )
    for name, digest in decision['renders'].items():
        file = (folder / name).resolve(strict=True)
        require(
            file.parent == (folder / 'renders' / ID).resolve()
            and file.suffix == '.png'
            and sha(file) == digest,
            'Invalid reviewed image ' + name,
        )


def evidence(before):
    if before:
        require((R4 / 'queue.json').is_file(), 'No r4 queue. A material trial cannot be imported.')
    candidate = R4 / (ID + '.blend') if (R4 / 'queue.json').is_file() else materials.DEFAULT
    result = materials.verify(candidate)
    require(
        result['unchangedMeshes'] == 27 and result['obstacles'] == 2, 'Incomplete individual comparison'
    )
    require(
        sum(t['faces'] for t in result['transfers']) == 89
        and sum(t['corners'] for t in result['transfers']) == 356,
        'Unexpected changed face or corner count',
    )
    old_doc = load(OLD / 'sources' / EVIDENCE)[ID]
    doc = load(candidate.parent / 'sources' / EVIDENCE)[ID]
    if candidate.parent == R4:
        check_headers(R4, doc)
        if before:
            approval(R4, doc, before)
    print(
        'Individual comparison',
        candidate.parent.name,
        result['candidateSHA256'],
        '27 unchanged meshes; 89 faces / 356 corners',
    )
    return old_doc, doc, candidate


def triangle_data(glb, name):
    node = glb.nodes[name]
    (primitive,) = glb.doc['meshes'][node['mesh']]['primitives']
    require(
        primitive.get('mode', 4) == 4
        and set(primitive['attributes']) == {'POSITION', 'NORMAL', 'TEXCOORD_0'},
        'Unexpected primitive ' + name,
    )
    mat = glb.doc['materials'][primitive['material']]['name']
    if name != ID:
        require(
            name == ID + '_' + node['extras']['layer'] + '_' + mat
            and node['extras']['buildingId'] == ID,
            'Incorrect material or owner ' + name,
        )
    attrs = [glb.read(primitive['attributes'][key]) for key in ('POSITION', 'NORMAL', 'TEXCOORD_0')]
    corners = glb.read(primitive['indices']).reshape(-1, 3)
    rows = np.hstack(attrs)
    require(
        len(corners)
        and np.isfinite(rows).all()
        and corners.max() < len(rows)
        and len(np.unique(corners)) == len(rows),
        'Invalid triangles ' + name,
    )
    return mat, rows, corners


def blend_corners(mesh):
    # The district is ENU, the individual is centroid-relative and its UV
    # origin is at the lower left. Reconstruct the exact GLB float32 fields.
    points = mesh.points[mesh.ids] + np.r_[CENTRE, 0].astype('<f4')
    points = points[:, [0, 2, 1]]
    points[:, 2] *= -1
    uv = mesh.uv.copy()
    uv[:, 1] = 1 - uv[:, 1]
    return np.column_stack((points, uv))


def moved_triangles(glb, mesh, name, mask):
    """Match actual selected face loops to their triangles, not just AABBs."""
    mat, rows, indices = triangle_data(glb, name)
    require(
        name == DETAIL + mat
        and glb.nodes[name]['translation'] == [0, glb.nodes[ID]['translation'][1], 0],
        'Unexpected detail frame ' + name,
    )
    vertex = rows[:, [0, 1, 2, 6, 7]]
    source = blend_corners(mesh)
    require(
        Counter(map(tuple, vertex)) == Counter(map(tuple, source)), 'GLB position/UV mismatch ' + name
    )
    membership = defaultdict(set)
    expected = {}
    for i in np.flatnonzero(mask):
        start, end = mesh.offsets[i : i + 2]
        expected[i] = end - start - 2
        for v in source[start:end]:
            membership[tuple(v)].add(i)
    actual = Counter()
    selected = np.zeros(len(indices), bool)
    for j, (a, b, c) in enumerate(vertex[indices]):
        faces = (
            membership.get(tuple(a), set())
            & membership.get(tuple(b), set())
            & membership.get(tuple(c), set())
        )
        if faces:
            (face,) = faces
            selected[j] = True
            actual[face] += 1
    require(actual == expected, 'Missing or extra triangles in material subset ' + name)
    return rows[indices[selected]], rows[indices[~selected]]


def material_parts(glb, assembly, doc, revised):
    # Each projected polygon must stay in a single material. Retain UVs on
    # both diamond transfers. Only the door receives a different projection.
    moved, kept = {}, {}
    for donor, (dest, count, nc) in TRANSFERS.items():
        name = DETAIL + (dest if revised else donor)
        m = assembly[name]
        mask = (
            materials.door_mask(m, (1, 2, 3, 5, 6), doc) if donor == 'Clay' else materials.tile_mask(m)
        )
        moved[donor], kept[name] = moved_triangles(glb, m, name, mask)
        require(
            mask.sum() == count and len(moved[donor]) == nc - 2 * count, 'Wrong triangle count ' + name
        )
    for name in (ACTIVE & assembly.keys()) - kept.keys():
        _, rows, ix = triangle_data(glb, name)
        require(
            Counter(map(tuple, rows[:, [0, 1, 2, 6, 7]]))
            == Counter(map(tuple, blend_corners(assembly[name]))),
            'Other face loop or UV changed ' + name,
        )
        kept[name] = rows[ix]
    require(sum(map(len, moved.values())) == 178, 'Not exactly 178 transferred GLB triangles')
    return moved, kept


def triangle_bag(tris):
    # A cyclic choice of first index is immaterial. Reversing a loop is not.
    def canonical(t):
        a, b, c = map(tuple, t)
        return min((a, b, c), (b, c, a), (c, a, b))

    return Counter(map(canonical, tris))


def exact_changes(old, new, pre, post):
    before = {ID} | {n['name'] for n in old.parts[ID]}
    after = {ID} | {n['name'] for n in new.parts[ID]}
    require(after == before | EXTRA and EXTRA.isdisjoint(before), 'Unexpected B_8805 mesh set')
    old_mats = {m['name']: m for m in old.doc['materials']}
    new_mats = {m['name']: m for m in new.doc['materials']}
    require(old_mats == new_mats, 'Shared material definitions changed')
    for name in before:
        a, b = old.nodes[name], new.nodes[name]
        require(a.get('translation') == b.get('translation'), 'Changed origin ' + name)
        if name == ID:
            skip = {'observation', 'observation_limits'}
            require(
                {k: v for k, v in a['extras'].items() if k not in skip}
                == {k: v for k, v in b['extras'].items() if k not in skip},
                'Root metadata changed',
            )
        else:
            require(a['extras'] == b['extras'], 'Changed layer or ownership ' + name)
        if name in ACTIVE:
            continue
        ma, u, i = triangle_data(old, name)
        mb, v, j = triangle_data(new, name)
        require(ma == mb and np.array_equal(u[i], v[j]), 'Changed non-target corners ' + name)
    prior, retained = pre
    revised, remaining = post
    for name in remaining.keys() | retained.keys():
        require(
            triangle_bag(retained.get(name, ())) == triangle_bag(remaining.get(name, ())),
            'Unexpected change to retained faces ' + name,
        )
    for donor, a in prior.items():
        b = revised[donor]
        require(
            triangle_bag(a[:, :, :6]) == triangle_bag(b[:, :, :6]), 'Moved triangle or normal ' + donor
        )
        require(
            (triangle_bag(a) != triangle_bag(b)) == (donor == 'Clay'), 'Wrong UV transition ' + donor
        )
    print('178 GLB triangles changed material; preserved all other triangles, UVs and normals')


def map_check(info, doc, old=None):
    require(
        len(info['buildings']) == 435
        and info['origin'] == [198450, 534750]
        and info['crs'] == 'EPSG:5186',
        'District coverage or CRS',
    )
    row = info['buildings'][ID]
    require(
        row['observed']['note'] == doc['note'] and row['architectureReview']['limits'] == doc['limits'],
        'Map does not match archived evidence',
    )
    if old:
        require(
            info.keys() == old.keys() and all(info[k] == old[k] for k in info if k != 'buildings'),
            'District metadata changed',
        )
        require(
            {k: v for k, v in info['buildings'].items() if k != ID}
            == {k: v for k, v in old['buildings'].items() if k != ID},
            'Other buildings changed',
        )
        prior = old['buildings'][ID]
        expected = {
            **prior,
            'observed': {**prior['observed'], 'note': doc['note']},
            'architectureReview': {**prior['architectureReview'], 'limits': doc['limits']},
        }
        require(row == expected, 'Only the note and limits may change on B_8805')
    return row


def exported(glb, info, snapshot, folder, doc, footprint):
    bodies = verify_city(glb, info, *snapshot)
    row = info['buildings'][ID]
    copy = archive(folder, ID, CENTRE)
    verify_copy(glb, ID, row, copy, True)
    provenance(glb, ID, row, doc)
    require(glb.nodes[ID]['extras']['observation'] == doc['note'], 'GLB evidence note')
    shell(glb, ID, row, footprint)
    obstacle_geometry(glb, ID, row, doc)
    assembly = materials.decode(folder / (ID + '.blend'))
    return bodies, material_parts(glb, assembly, doc, folder != OLD)


def verify(before, assets):
    final = before is not None
    old_doc, doc, candidate = evidence(before)
    baseline = before if final else assets
    previous = load(baseline / 'map.json')
    map_check(previous, old_doc)
    snapshot = gis_snapshot(SRC)
    footprint = polygon(snapshot[2][ID])
    for filename in ('meshes.json', 'map.json', 'terrain.json'):
        path = baseline / 'generated' / filename
        if path.is_file():
            require(sha(path) == sha(SRC / filename), 'Changed GIS ' + filename)
    with scene(baseline) as old:
        prior, parts = exported(old, previous, snapshot, OLD, old_doc, footprint)
        if final:
            info = load(assets / 'map.json')
            map_check(info, doc, previous)
            with scene(assets) as new:
                current, revised = exported(new, info, snapshot, candidate.parent, doc, footprint)
                require(not compare_bodies(previous, prior, info, current), 'Changed title or body')
                counts = unchanged(old, new, {ID})
                exact_changes(old, new, parts, revised)
                print('435 GIS bodies preserved, non-target nodes and triangles', counts)
    if final:
        for name in ('walk.json', 'stops.json'):
            require(
                load(before / name) == load(assets / name),
                'Navigation or collision data changed ' + name,
            )
        require(sha(before / 'walk-grid.bin') == sha(assets / 'walk-grid.bin'), 'Route grid changed')
        palette = before / 'daylight.json'
        if not palette.exists():
            palette = R4.parent / 'baseline/daylight.json'
        require(load(palette) == load(assets / 'daylight.json'), 'Map material palette changed')
    guidance(assets, (info if final else previous)['buildings'], {ID: footprint}, before)
    print(
        'Approved B_8805 material-only transfer verified'
        if final
        else 'Preflight only. Compared the r3 map and isolated materials. No approval or transfer.'
    )


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    modes = cli.add_mutually_exclusive_group(required=True)
    modes.add_argument('--preflight', action='store_true')
    modes.add_argument('--before', type=Path)
    cli.add_argument('--assets', type=Path)
    cli.add_argument('--ids', nargs='+', choices=[ID])
    opts = cli.parse_args()
    if not __debug__:
        cli.error('Run without -O')
    if opts.before and (not opts.assets or opts.ids != [ID]):
        cli.error('--before requires --assets and --ids B_8805')
    if opts.preflight and opts.ids:
        cli.error('--ids applies only to a comparison')
    verify(opts.before, opts.assets or ASSETS)
