"""Read-only regression tests for the v17 to offices collision change.

From packages/gis run python -B test_walk_invariants.py for small fixtures.
Pass --after DIR to also compare the corrected offices export with the two
archived stages. No calls to the walking-data writers or Blender are made.
"""
import argparse
from collections import deque
import json
from pathlib import Path
import unittest

import numpy as np
import shapely as sh

from test_street_frontages import check_removed_cells
from walk import collision_union

BLENDER = Path(__file__).resolve().parents[2]/'apps/blender'
V17 = BLENDER/'review-queue/20261216-offices/baseline'
FIRST = BLENDER/'generated/20261216-offices-r2-map/packages/assets'
OPENED = {(53.5, -33.5), (59.5, -22.5)}
POCKET = {(-392.5, 534.5), (-391.5, 534.5), (-390.5, 534.5)}
OFFICES = {'B_12307': 0, 'B_12851': 3, 'B_12873': 17, 'B_12651': 5,
           'B_12091': 31, 'B_11552': 0, 'B_11551': 0}


class WalkTests(unittest.TestCase):
    def setUp(self):
        # The wall takes cell (4,5) only. Both adjacent centres are 0.97 m
        # from it: outside the 0.94 m cut but inside the old 1.01 m shortcut.
        self.prior = np.zeros((9, 12), dtype='u1')
        self.prior[4, 1:9] = 3
        self.wall = sh.box(5.47, 4.47, 5.53, 4.53)

    def check(self, changed):
        check_removed_cells(self.prior, changed, 0, 0, [self.wall])

    def test_cost_and_opening_are_not_removals(self):
        self.check(self.prior.copy())
        for cell, cost in [((4, 5), 48), ((4, 5), 1), ((5, 5), 3)]:
            grid = self.prior.copy()
            grid[cell] = cost
            with self.subTest(cell=cell, cost=cost), self.assertRaises(AssertionError):
                self.check(grid)

    def test_three_cell_pocket_and_diagonal(self):
        # A diagonal to the first pocket cell is not a four-way connection.
        self.prior[3, 4:6] = 1
        grid = self.prior.copy()
        grid[4, 5:9] = 0
        self.check(grid)
        self.prior[3, 6] = grid[3, 6] = 1
        with self.assertRaises(AssertionError):
            self.check(grid)

    def test_near_is_not_direct(self):
        grid = self.prior.copy()
        grid[4, 4] = 0
        self.assertAlmostEqual(sh.Point(4.5, 4.5).distance(self.wall), .97)
        with self.assertRaises(AssertionError):
            self.check(grid)
        grid[4, 5] = 0  # Adding a legitimate closure cannot excuse the other removal.
        with self.assertRaises(AssertionError):
            self.check(grid)

    def test_no_cause_or_unrelated_removal(self):
        grid = self.prior.copy()
        grid[4, 5:9] = 0
        with self.assertRaises(AssertionError):
            check_removed_cells(self.prior, grid, 0, 0, [])
        grid[4, 2] = 0
        with self.assertRaises(AssertionError):
            self.check(grid)

    def test_every_component_requires_its_own_cut(self):
        # A second, previously isolated pair has no link to the wall.
        self.prior[1, 8:10] = 1
        grid = self.prior.copy()
        grid[4, 5:9] = 0
        grid[1, 8:10] = 0
        with self.assertRaises(AssertionError):
            self.check(grid)

    def test_two_independently_sealed_pockets(self):
        self.prior[1:5, 1] = 1
        self.prior[1, 2:9] = 2
        grid = self.prior.copy()
        grid[(1, 4), 5:9] = 0
        check_removed_cells(self.prior, grid, 0, 0, [self.wall, sh.box(5.47, 1.47, 5.53, 1.53)])

    def test_preserve_courtyard_and_small_details(self):
        courtyard = sh.box(0, 0, 12, 12).difference(sh.box(3, 3, 9, 9))
        post = sh.box(5.002, 5.002, 5.029, 5.029)
        blocks = {'building': courtyard}
        before = collision_union(blocks, [], [])
        after = collision_union(blocks, [], [post])
        self.assertTrue(after.equals(before.union(post)))
        self.assertTrue(after.contains(post.centroid))
        self.assertFalse(after.contains(sh.Point(6, 6)))
        self.assertTrue(collision_union(blocks, [], [post, post]).equals(after))

    def test_gail36_stair_intersection(self):
        # Clip the B_7725 corner to a short, fixed polygon. Coordinates of
        # the two split edges come from the exported millimetre wall loop.
        corner = [(-152.164,501.202),(-153,501.202),(-153,504),(-149.49,504),
                  (-149.49,502.734)]
        old = sh.Polygon([*corner, (-151.85,503.064)])
        stair = sh.Polygon([(-152.60134,501.43389),(-152.24783,503.53311),
                            (-151.25382,503.36572),(-151.60734,501.26649)])
        result = sh.Polygon([*corner, (-151.317,502.990),(-151.607,501.266),
                             (-152.138,501.356)])
        self.assertTrue(collision_union({}, [old], [stair]).equals(result))
        check_wall_changes(old, result, [stair])
        with self.assertRaises(AssertionError):
            check_wall_changes(old, old, [stair])
        with self.assertRaises(AssertionError):
            check_wall_changes(old, result.union(sh.box(10,10,10.01,10.01)), [stair])


def load(path):
    return json.loads(path.read_text())


def solids(walk):
    # Use the serialized collision loops, with parity for courtyards. The
    # separately stored river and outer boundary loops are not buildings.
    n = 1+walk['riverWallCount']
    return sh.symmetric_difference_all([sh.Polygon(np.reshape(r, (-1, 2))) for r in walk['walls'][:-n]])


def check_wall_changes(old, walls, obstacles):
    # The serialized baseline is already on a 1 mm grid. Quantize new
    # footprints before intersecting it, just as the collision writer does.
    # Snapping the intersection alone moves the Gail-ro stair join by 1 mm.
    expected = old
    if obstacles:
        details = sh.set_precision(sh.union_all(obstacles), .001)
        expected = sh.union(old, details, grid_size=.001)
    change = expected.symmetric_difference(walls)
    assert change.area < 1e-5, ('unrelated collision boundary change', change.area, change.bounds)


def centres(mask, west, south):
    j, i = np.nonzero(mask)
    return set(zip((i+west+.5).tolist(), (j+south+.5).tolist()))


def reachable(grid, start):
    """Flood from the actual district origin, independently of the delta checker."""
    assert not grid[[0, -1]].any() and not grid[:, [0, -1]].any()
    width = grid.shape[1]
    origin = start[0]*width+start[1]
    todo = bytearray(grid.tobytes())
    assert todo[origin]
    todo[origin] = 0
    queue = deque([origin])
    while queue:
        i = queue.popleft()
        for j in (i+width, i-width, i+1, i-1):
            if todo[j]:
                todo[j] = 0
                queue.append(j)
    return (grid != 0) & (np.frombuffer(todo, dtype='u1').reshape(grid.shape) == 0)


def urban_corner(before, buildings, additions, old, first, corrected):
    """Reproduce the old simplification error on the actual urban plaza polygon."""
    key = 'B_12211'
    mesh = next(m for m in load(before/'generated/meshes.json') if m['name'] == key)
    xyz = np.asarray(mesh['vertices'])
    floor = [f for f in mesh['faces'] if len(f) == 3 and not xyz[f, 2].any()]
    block = sh.union_all(sh.polygons(xyz[floor, :2]))
    beds = [sh.Polygon(r) for r in buildings[key]['architectureReview']['obstacles']]
    raw = sh.union_all([block.buffer(.56, quad_segs=2), *beds])
    assert raw.geom_type == 'Polygon' and not raw.interiors
    marker = sh.Point(53.5, -33.5)
    def nearest(shape):
        return min(sh.get_parts(shape), key=marker.distance)
    good, bad = nearest(old), nearest(first)
    assert not good.equals(bad) and nearest(corrected).equals(good)
    assert collision_union({key:block}, beds, []).equals(good)
    for shapes in (additions, additions[::-1]):
        assert nearest(collision_union({key:block}, beds, shapes)).equals(good)
    # Search cyclic representations instead of depending on GEOS choosing a
    # particular starting vertex. Both inputs describe the same exact ring.
    ring = np.asarray(raw.exterior.coords)[:-1]
    for shift in range(1, len(ring)):
        rotated = sh.Polygon(np.roll(ring, shift, axis=0))
        if sh.set_precision(rotated.simplify(.045), .001).equals(bad):
            assert rotated.equals(raw)
            break
    else:
        raise AssertionError('First export boundary not reproduced by rotating the v17 ring')
    for xy in sorted(OPENED):
        point = sh.Point(xy)
        assert sh.union_all(additions).distance(point) > 550
        assert good.distance(point) < .94 < bad.distance(point)
        assert good.buffer(.94, quad_segs=4).contains(point)
        assert not bad.buffer(.94, quad_segs=4).contains(point)
        print(f'{key} {xy}: {good.distance(point):.6f} -> {bad.distance(point):.6f} m before fix')


def verify(before, first, after):
    dirs = (before, first, after)
    old, trial, new = [load(d/'map.json')['buildings'] for d in dirs]
    assert old.keys() == new.keys() and trial == new and len(old) == 435
    changes = {k: new[k]['architectureReview'].get('obstacles', []) for k in new if old[k] != new[k]}
    assert {k: len(r) for k, r in changes.items()} == OFFICES
    shapes = [sh.Polygon(r) for rings in changes.values() for r in rings]
    assert all(p.is_valid and p.area > 0 for p in shapes)

    walks = [load(d/'walk.json') for d in dirs]
    west, south, east, north = walks[0]['bounds']
    assert all(w['bounds'] == walks[0]['bounds'] and w['datumM'] == 55 for w in walks)
    prior, faulty, fixed = [np.fromfile(d/'walk-grid.bin', dtype='u1').reshape(north-south, east-west)
                            for d in dirs]
    old_shape, trial_shape, new_shape = map(solids, walks)
    additions = sh.set_precision(sh.union_all(shapes), .001)
    assert sh.union(old_shape, additions, grid_size=.001).equals(new_shape), 'unrelated wall change'
    urban_corner(before, old, shapes, old_shape, trial_shape, new_shape)
    assert centres((prior == 0) & (faulty > 0), west, south) == OPENED
    assert centres(fixed != faulty, west, south) == OPENED and np.all(faulty[fixed != faulty] == 3)
    with unittest.TestCase().assertRaises(AssertionError):
        check_removed_cells(prior, faulty, west, south, shapes)

    # Derive the expected result from all old cells, not just changed ones.
    # A dropped direct obstacle or partial deletion of a pocket must fail too.
    x, y = walks[0]['starts']['B_13192'][:2]
    start = int(y-south), int(x-west)
    assert np.array_equal(reachable(prior, start), prior != 0)
    mask = additions.buffer(.94, quad_segs=4)
    sh.prepare(mask)
    blocked = sh.contains_xy(mask, np.arange(west, east)[None, :]+.5, np.arange(south, north)[:, None]+.5)
    direct = (prior != 0) & blocked
    expected = prior.copy()
    expected[direct] = 0
    pocket = (expected != 0) & ~reachable(expected, start)
    expected[pocket] = 0
    assert direct.sum() == 186 and centres(pocket, west, south) == POCKET
    assert np.array_equal(expected, fixed), 'wrong closure, opening or cost'
    check_removed_cells(prior, fixed, west, south, shapes)
    print('Offices: 56 obstacles, 186 direct closures, 3 isolated cells, no openings or cost changes')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--before', type=Path, default=V17)
    parser.add_argument('--first', type=Path, default=FIRST)
    parser.add_argument('--after', type=Path, help='corrected offices assets, enables the archived comparison')
    args = parser.parse_args()
    if not __debug__:
        parser.error('Run without -O; verification uses assertions')
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(WalkTests))
    if not result.wasSuccessful():
        raise SystemExit(1)
    if args.after:
        verify(args.before, args.first, args.after)
