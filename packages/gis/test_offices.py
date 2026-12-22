"""Inspect the five exported office studies. Run with uv run --locked test_offices.py."""
from collections import defaultdict
import sys

import numpy as np
import shapely as sh
from shapely.affinity import translate

from test_studies import ROOT, SRC, load, scene

sys.path.insert(0, str(ROOT.parents[1] / 'apps/blender'))
import jw
import prism
import roof_levels
import urbanhub

JW, MEGAZONE, URBAN = 'B_11711', 'B_12412', 'B_12292'
TARGETS = {JW, MEGAZONE, URBAN, prism.ONE, prism.TWO}
ASSETS = ROOT.parent / 'assets'
# Float32 coordinates at district scale can differ by fractions of a millimetre.
HEIGHT_EPS = .002
AREA_EPS = .09


def triangles(glb, node, grade):
    return np.concatenate([t for _, t in glb.triangles(node, grade)])


def projected(tris):
    polygons = sh.polygons(tris[:, :, :2])
    return polygons[sh.area(polygons) > 1.e-7]


def check_solar(parts):
    """Pair each two separated cell surfaces with one tilted aluminium frame.

    Work from the actual geometry, independent of GLB triangle and vertex
    ordering. The horizontal fan housings share the same aluminium material.
    """
    solar = np.concatenate(parts['RoofStudy', 'Solar'])
    aluminium = np.concatenate(parts['RoofStudy', 'Alu'])
    first, second = (aluminium[:, 1:] - aluminium[:, :1]).transpose(1, 0, 2)
    normals = np.cross(first, second)
    tilted = (normals[:, 2] > 1.e-7) & (np.ptp(aluminium[:, :, 2], axis=1) > HEIGHT_EPS)
    frames = sh.get_parts(sh.union_all(projected(aluminium[tilted])))
    halves = sh.get_parts(sh.union_all(projected(solar)))
    assert len(frames) == jw.MODULE_COUNT, (JW, 'frames', len(frames))
    assert len(halves) == 2 * jw.MODULE_COUNT, (JW, 'halves', len(halves))
    i, j = sh.STRtree(halves).query(frames, predicate='contains')
    assert (np.bincount(i, minlength=len(frames)) == 2).all(), (JW, 'incomplete modules')
    assert (np.bincount(j, minlength=len(halves)) == 1).all(), (JW, 'unattached cells')
    assert solar[:, :, 2].min() >= jw.HIGH - HEIGHT_EPS, (JW, 'panel height')
    return len(frames)


def check_courts(glb, body, base, origin):
    """Check both underground floors and shafts independently of map metadata."""
    expected = [translate(sh.Polygon(ring), *origin) for ring in urbanhub.COURTS]
    actual = sh.union_all(projected(base))
    assert len(sh.get_parts(actual)) == len(expected) == len(urbanhub.OPENINGS)
    assert np.allclose(base[:, :, 2], urbanhub.B2, atol=HEIGHT_EPS, rtol=0)
    assert actual.symmetric_difference(sh.union_all(expected)).area < AREA_EPS, (URBAN, 'court floors')
    # Test entire projected triangles, including slivers crossing a shaft
    # with all of their vertices outside it. Ignore the common boundary.
    ground = triangles(glb, glb.nodes['Ground'], 0.)
    for layer, tris in [('Ground', ground), ('building', body)]:
        xy = tris[:, :, :2]
        lo, hi = xy.min(axis=1), xy.max(axis=1)
        for i, court in enumerate(expected):
            x0, y0, x1, y1 = court.bounds
            nearby = ((hi[:, 0] >= x0) & (lo[:, 0] <= x1) &
                      (hi[:, 1] >= y0) & (lo[:, 1] <= y1))
            inside = court.buffer(-HEIGHT_EPS)
            overlap = sh.intersection(projected(tris[nearby]), inside)
            assert sh.area(overlap).sum() < 1.e-7, (URBAN, layer, 'blocked opening', i)


def check_body(key, mesh, body, base, origin):
    verts = np.asarray(mesh['vertices'])
    bottom = [f for f in mesh['faces'] if len(f) == 3 and verts[f, 2].max() < .001]
    reference = sh.union_all(sh.polygons(verts[bottom, :2]))
    levels = roof_levels.LEVELS[key]
    z = body[:, :, 2]
    assert abs(z.min()) < HEIGHT_EPS and abs(z.max() - max(levels)) < HEIGHT_EPS, key
    upper = body[z.min(axis=1) > .001]
    if key == URBAN:
        upper = np.concatenate([upper, base])
    roofs = projected(upper)
    delta = sh.union_all(roofs).symmetric_difference(reference).area
    assert delta < AREA_EPS, (key, 'GIS perimeter', delta)
    assert abs(sh.area(roofs).sum() - reference.area) < AREA_EPS, (key, 'roof overlap')

    # Require actual supporting faces at both heights, not just isolated
    # vertices at the requested Z. The urban hub adds the two B2 floor plates.
    for level in levels:
        mask = np.all(np.abs(upper[:, :, 2] - level) < HEIGHT_EPS, axis=1)
        patches = projected(upper[mask])
        assert sh.area(patches).sum() > AREA_EPS, (key, 'missing surface', level)
        local = sh.get_coordinates(sh.centroid(patches)) - origin
        expected = roof_levels.AT[key](*local.T)
        assert np.allclose(expected, level, atol=HEIGHT_EPS, rtol=0), (key, 'wrong level', level)
    return delta


def verify():
    meta = load(ASSETS / 'map.json')
    source = {m['name']: m for m in load(SRC / 'meshes.json') if m['name'] in TARGETS}
    records = {}
    for name in ('jw', 'megazone', 'prism', 'urbanhub'):
        records.update(load(ROOT / (name + '-review.json')))
    errors = []
    with scene(ASSETS) as glb:
        for key in sorted(TARGETS):
            row = meta['buildings'][key]
            grade = row['groundM'] - meta['terrain']['datumM']
            origin = np.subtract(row['centroid'], meta['origin'])
            node = glb.nodes[key]
            body = triangles(glb, node, grade)
            parts = defaultdict(list)
            for part in glb.parts[key]:
                layer = part['extras']['layer']
                if layer in {'Sign', 'CourtBase'} or (key == JW and layer == 'RoofStudy'):
                    for mat, tris in glb.triangles(part, grade):
                        parts[layer, mat].append(tris)
            sign = records[key]['sign']
            assert sign and sign == row['observed']['sign'] == node['extras']['observed_sign'], key
            text = [t for (layer, _), group in parts.items() if layer == 'Sign' for t in group]
            assert text and np.ptp(np.concatenate(text)[:, :, 2]) > HEIGHT_EPS, (key, 'empty sign')
            base = None
            if key == URBAN:
                base = np.concatenate(parts['CourtBase', 'Plaza'])
                check_courts(glb, body, base, origin)
            if key == JW:
                panels = check_solar(parts)
            errors.append(check_body(key, source[key], body, base, origin))
    print('Verified', len(TARGETS), 'office outlines, roof levels and signs. Maximum GIS difference',
          round(max(errors), 5), 'm².')
    print('Verified', panels, 'JW modules and', len(urbanhub.COURTS), 'open Urban Hub courts.')


if __name__ == '__main__':
    verify()
