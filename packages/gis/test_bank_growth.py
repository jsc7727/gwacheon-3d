"""Check the exported bank cover against water, paths, bridges and both banks.

From packages/gis:
    uv run --locked test_bank_growth.py --before /tmp/gc13/before
    uv run --locked test_bank_growth.py --assets PATH --report /tmp/bank.json
    uv run --locked test_bank_growth.py --assets PATH --diagnose-legacy

Run after export and navigation. Coordinates are local ENU metres. This checks
the uncompressed city GLB and shared river walking data. Run test_south.py
for building and non-target triangle comparisons, and test_walk_rivers.py
for route and bridge heights. --diagnose-legacy also quantifies detached
old blades; the 15 mm root requirement still fails on the old geometry.
This test does not establish photo fidelity.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import shapely as sh

from test_studies import ROOT, SRC, load, scene
from test_walk_rivers import _highest

BANK = ('River_Concrete', 'River_Lawn', 'River_Riprap', 'River_Riverbed')
# One float32 rounding step is up to 0.061 mm at the edge of this extract.
# This allowance applies only to tiny seams within the supporting bank mesh.
# Never shrink water, paths or road surfaces to fit the vegetation.
SEAM_M = .0001
DEPTH_TOL_M = .001  # allow for float32 XY coordinates on inclined surfaces


def triangles(glb, names):
    return np.concatenate([t for k in names for _, t in glb.triangles(glb.nodes[k], 0)])


def footprint(data):
    polygons = sh.polygons(data[:, :, :2])
    return sh.union_all(polygons[sh.area(polygons) > 0])


def intrusion(vertices, patches, tree, mask):
    """Include crossed edges with no vertices inside. Don't count overlap twice."""
    if mask.is_empty:
        return dict(vertices=0, faces=0, unionM2=0., exampleXY=None)
    sh.prepare(mask)
    inside = np.flatnonzero(sh.contains_xy(mask, *vertices[:, :2].T))
    hits = tree.query(mask, predicate='intersects')
    cuts = sh.intersection(patches[hits], mask)
    nonempty = cuts[sh.area(cuts) > 0]
    example = None
    if len(nonempty):
        example = list(nonempty[0].representative_point().coords[0])
    elif len(inside):
        example = vertices[inside[0], :2].tolist()
    return dict(vertices=len(inside), faces=len(nonempty),
                unionM2=sh.union_all(nonempty).area, exampleXY=example)


def compare(before, assets, info, walk):
    """The existing non-target mesh audit does not check these sidecar fields."""
    prior = load(before/'map.json')
    def shared(data):
        # The batch may also change entries in the building catalogue.
        # Compare everything else, excluding only the new per-stream counts.
        data = dict(data)
        data.pop('buildings')
        data['publicRealm'] = dict(data['publicRealm'])
        data['publicRealm'].pop('bankGrowth', None)
        return data
    if shared(info) != shared(prior):
        raise ValueError('Unexpected shared terrain or public realm metadata change')
    if load(before/'daylight.json') != load(assets/'daylight.json'):
        raise ValueError('Bank cover must reuse the released material palette')
    for name in ('river-bridges.wkb', 'river-corridor.wkb', 'terrain.json'):
        if (before/'generated'/name).read_bytes() != (SRC/name).read_bytes():
            raise ValueError('Changed river support or bridge definition: '+name)
    old = load(before/'walk.json')
    for field in ('riverSurface', 'riverWallCount', 'channels', 'origin', 'bounds',
                  'datumM', 'zMM', 'step', 'poles', 'gardenSurface', 'gardenTrees'):
        if walk[field] != old[field]:
            raise ValueError('Unexpected walking data change: '+field)
    # walk.py appends bank rings and one final window after building walls.
    tail = walk['riverWallCount']+1
    if walk['walls'][-tail:] != old['walls'][-tail:]:
        raise ValueError('Changed river barriers')


def components(growth):
    """Weld UV/normal splits by XYZ and label each crown or blade separately."""
    xyz, inverse = np.unique(growth.reshape(-1, 3), axis=0, return_inverse=True)
    faces = inverse.reshape(-1, 3)
    labels = np.arange(len(xyz))
    while True:
        prior = labels.copy()
        np.minimum.at(labels, faces, labels[faces].min(axis=1)[:, None])
        labels = labels[labels]
        if np.array_equal(prior, labels):
            break
    sizes = np.bincount(labels, minlength=len(labels))
    if not np.isin(sizes, (0, 3, 5, 11)).all():
        raise ValueError('Unexpected connected mesh in BankGrowth')
    return xyz, faces, labels, sizes


def roots(xyz, labels, sizes, level, stats):
    """Check the two *actual* root corners, not just the lowest pair by Z.

    In bank_growth.py, lean is at least 120 mm and blade half-width is
    at most 39 mm. The free tip is farthest from the XY centroid for both
    straight and folded leaves. The two corners farthest from it are the base.
    """
    order = np.argsort(labels)
    def groups(n):
        return order[sizes[labels[order]] == n].reshape(-1, n)
    crowns = groups(11)
    if len(crowns) != sum(row['mats'] for row in stats.values()):
        raise ValueError('Crown count differs from the exported inventory')
    dz = xyz[:, 2]-level
    anchored = np.count_nonzero(np.abs(dz[crowns]+.07) <= DEPTH_TOL_M, axis=1)
    bases = []
    for n in (3, 5):
        ids = groups(n)
        xy = xyz[ids, :2]
        tip = np.argmax(np.linalg.norm(xy-xy.mean(axis=1, keepdims=True), axis=2), axis=1)
        distance = np.linalg.norm(xy-xy[np.arange(len(ids)), tip, None], axis=2)
        bases.append(np.take_along_axis(ids, distance.argsort(axis=1)[:, -2:], axis=1))
    bases = np.vstack(bases)
    tufts = sum(row['tufts'] for row in stats.values())
    if not tufts <= len(bases) <= 8*tufts:
        raise ValueError('Invalid blade count for exported tufts')
    error = np.abs(dz[bases]+.015)
    bad = error > DEPTH_TOL_M
    peak = bases.flat[error.argmax()]
    maximum = float(error.max())
    return dict(crowns=len(crowns), crownsOffGrade=int((anchored != 5).sum()),
                blades=len(bases), rootVertices=bases.size, rootDepthM=.015,
                rootToleranceM=DEPTH_TOL_M, rootsOffGrade=int(bad.sum()),
                bladesOffGrade=int(bad.any(axis=1).sum()),
                maxRootErrorM=maximum if np.isfinite(maximum) else None,
                worstRootENU=xyz[peak].tolist() if bad.any() else None)


def plane_z(tri, xy):
    sides = tri[:, 1:]-tri[:, :1]
    coeff = np.linalg.solve(sides[:, :, :2].transpose(0, 2, 1), (xy-tri[:, 0, :2])[..., None])[..., 0]
    return tri[:, 0, 2]+np.sum(coeff*sides[:, :, 2], axis=1)


def legacy_gaps(glb, xyz, faces, labels, sizes, level, bank):
    """Find whole leaves above all bank, grass-mat and riprap surfaces.

    Height difference between two triangle planes is affine. Its minimum
    on their XY intersection occurs at a vertex of the clipped polygon,
    including edge crossings that are vertices of neither input triangle.
    """
    face_labels = labels[faces[:, 0]]
    crown = xyz[faces[sizes[face_labels] == 11]]
    top = np.maximum(level, _highest(crown, xyz[:, :2]))
    minimum = np.full(len(xyz), np.inf)
    np.minimum.at(minimum, labels, xyz[:, 2]-top)
    candidate = np.flatnonzero(np.isin(sizes, (3, 5)) & (minimum > 0))
    if not len(candidate):
        return dict(detached=0, aboveOneCm=0, maxClearanceM=0.)
    selected = np.isin(face_labels, candidate)
    leaves = xyz[faces[selected]]
    outlines = sh.polygons(leaves[:, :, :2])
    details = triangles(glb, [k for k in glb.nodes if k.startswith('Riverside_')])
    support = np.concatenate((bank, crown, details))
    support = support[sh.area(sh.polygons(support[:, :, :2])) > 1e-11]
    surfaces = sh.polygons(support[:, :, :2])
    i, j = sh.STRtree(outlines).query(surfaces, predicate='intersects')
    xy, ix = sh.get_coordinates(sh.intersection(surfaces[i], outlines[j]), return_index=True)
    gaps = plane_z(leaves[j[ix]], xy)-plane_z(support[i[ix]], xy)
    np.minimum.at(minimum, face_labels[selected][j[ix]], gaps)
    owner = candidate[minimum[candidate].argmax()]
    return dict(detached=int((minimum[candidate] > SEAM_M).sum()),
                aboveOneCm=int((minimum[candidate] > .01).sum()),
                maxClearanceM=max(0.,float(minimum[owner])), worstBladeENU=xyz[labels == owner].tolist())


def audit(assets, before=None, diagnose_legacy=False):
    info = load(assets/'map.json')
    walk = load(assets/'walk.json')
    if before is not None:
        compare(before, assets, info, walk)
    banks = info['publicRealm']['bankGrowth']
    if set(banks) != {'galhyeon', 'jebiul'} or any(
            not 0 < r['tufts'] <= r['mats'] for r in banks.values()):
        raise ValueError('Missing bank cover inventory')
    if walk['riverSurface'] != load(SRC/'terrain.json')['riverSurface']:
        raise ValueError('Stale river surface in walk.json')
    with scene(assets) as glb:
        names = sorted(k for k in glb.nodes if k.startswith('BankGrowth_'))
        if not names:
            raise ValueError('No BankGrowth meshes in this export')
        for k in names:
            node = glb.nodes[k]
            meta = node.get('extras', {})
            if meta.get('layer') != 'Riverside' or meta.get('buildingId'):
                raise ValueError('Misclassified vegetation: '+k)
            if any(k != 'BankGrowth_'+m for m, _ in glb.triangles(node, 0)):
                raise ValueError('Vegetation material mismatch: '+k)
        growth = triangles(glb, names)
        if len(growth) != sum(r['triangles'] for r in banks.values()):
            raise ValueError('Vegetation triangle count differs from map.json')
        vertices, indices, labels, sizes = components(growth)
        patches = sh.polygons(growth[:, :, :2])
        if not (sh.area(patches) > 0).all():
            raise ValueError('Degenerate projected vegetation faces need separate edge review')
        tree = sh.STRtree(patches)
        masks = {'water': footprint(triangles(glb, ['Water'])),
                 'path': footprint(triangles(glb, ['River_Sand'])),
                 'deck': sh.from_wkb((SRC/'river-bridges.wkb').read_bytes())}
        # Include actual GLB overhangs, paint and curbs outside the deck WKB.
        # Prefilter with complete triangles, not just their vertices.
        roads = [k for k in glb.nodes if k.startswith(('Road_', 'Width_', 'Highway_'))
                 or k in ('Roads', 'RoadWidths')]
        road_faces = sh.polygons(triangles(glb, roads)[:, :, :2])
        touching = np.unique(tree.query(road_faces, predicate='intersects')[0])
        masks['roadsAndCurbs'] = sh.union_all(road_faces[touching])
        blocked = {k: intrusion(vertices, patches, tree, mask) for k, mask in masks.items()}

        faces = triangles(glb, BANK)
        support = footprint(faces)
        sh.prepare(support)
        outside = patches[~sh.covers(support, patches)]
        spill = sh.difference(outside, support)
        beyond = sh.difference(spill, support.buffer(SEAM_M)) if len(spill) else spill
        level = _highest(faces, vertices[:, :2])
        absent = np.flatnonzero(~np.isfinite(level))
        valid = np.isfinite(level)
        dz = vertices[valid, 2]-level[valid]
        if not len(dz):
            raise ValueError('No vegetation above the bank mesh')
        anchors = roots(vertices, labels, sizes, level, banks)
        report = dict(meshes=names, triangles=len(growth), uniqueVertices=len(vertices),
                      blocked=blocked, unsupportedVertices=len(absent),
                      outsideFaces=len(outside), summedSpillM2=float(sh.area(spill).sum()),
                      beyondSeamM2=float(sh.area(beyond).sum()), seamToleranceM=SEAM_M,
                      anchors=anchors,
                      minRelativeM=float(dz.min()), maxRelativeM=float(dz.max()),
                      highestRelativeVertexENU=vertices[valid][np.argmax(dz)].tolist())
        if diagnose_legacy:
            report['legacy'] = legacy_gaps(glb, vertices, indices, labels, sizes, level, faces)
        report['ok'] = (not any(x['vertices'] or x['faces'] for x in blocked.values())
                        and not len(absent) and not report['beyondSeamM2']
                        and not anchors['crownsOffGrade'] and not anchors['rootsOffGrade'])
        return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, default=ROOT.parent/'assets')
    parser.add_argument('--before', type=Path)
    parser.add_argument('--report', type=Path)
    parser.add_argument('--diagnose-legacy', action='store_true')
    args = parser.parse_args()
    result = audit(args.assets, args.before, args.diagnose_legacy)
    summary = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)
    if args.report:
        args.report.write_text(summary+'\n', encoding='utf-8')
    print(summary)
    if not result['ok']:
        raise SystemExit(1)
