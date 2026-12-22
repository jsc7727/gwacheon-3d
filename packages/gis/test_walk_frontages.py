"""Check the three upgraded buildings against the exported walk assets.

Run from packages/gis after exporting the city and rebuilding navigation:
uv run --locked test_walk_frontages.py [--before path/to/previous/assets]
"""
import argparse
import json
import math
from pathlib import Path

import numpy as np
import shapely as sh

from planting_audit import read_glb
from walk import assets, polygon, read


# World XY of the entrance centre, using each model's own cadastral frame.
TARGETS = {
    'B_494': (13.9, (97.37, 439.24)),       # northern hall steps
    'B_13831': (16.029, (-93.92, 427.88)),  # short gable above the shop
    'B_1952': (66.73, (765.97, 722.26)),    # stone lobby between the two wings
}


def verify(before=None):
    city = json.loads((assets/'map.json').read_text())
    walk = json.loads((assets/'walk.json').read_text())
    goals = json.loads((assets/'stops.json').read_text())
    west, south, east, north = walk['bounds']
    grid = np.fromfile(assets/'walk-grid.bin', dtype=np.uint8).reshape(north-south, east-west)
    outlines = {m['name']: polygon(m) for m in read('meshes.json')
                if m['name'] in city['buildings']}
    names = list(outlines)
    tree = sh.STRtree(list(outlines.values()))
    walls = sh.symmetric_difference_all([
        sh.Polygon(np.asarray(ring).reshape(-1, 2)) for ring in walk['walls'][:-1]])
    poles = sh.MultiPoint([(x, y) for x, y, _ in walk['poles']])
    # Conservative crown radii from the compiled Blender geometry. Only
    # check actual screen obstructions, not whole cadastral park parcels.
    batches = read_glb(assets/'Gwacheon.glb')
    crowns = []
    for name, (centres, verts) in batches.items():
        if name.startswith('Canopy_'):
            radius = np.linalg.norm(verts-centres[:, None, :2], axis=2).max(axis=1)
            crowns.extend(sh.buffer(sh.points(centres[:, :2]), radius))
    canopy = sh.STRtree(crowns)
    lanes = sh.MultiLineString([np.asarray(pair).reshape(2, 2) for pair in walk['lanes']])
    for k, (height, focus) in TARGETS.items():
        body = outlines[k]
        assert city['buildings'][k]['height'] == height, k
        assert walls.covers(body) and body.distance(lanes) > .9, k
        # Every centre in the footprint must be excluded from route planning.
        x0, y0, x1, y1 = body.bounds
        xs = np.arange(math.floor(x0), math.ceil(x1))
        ys = np.arange(math.floor(y0), math.ceil(y1))
        inside = sh.contains_xy(body, xs[None, :]+.5, ys[:, None]+.5)
        assert inside.any() and not grid[np.ix_(ys-south, xs-west)][inside].any(), k
        x, y, angle = walk['starts'][k]
        assert [x, y] == goals[k] and grid[int(y-south), int(x-west)] not in (0, 12, 32, 48), k
        direction = np.array([math.sin(math.radians(angle)), math.cos(math.radians(angle))])
        pos = np.array([x, y])
        camera = pos - 4.55*direction
        assert west < camera[0] < east and south < camera[1] < north, k
        view = sh.LineString([camera, pos+direction*50])
        hit = view.intersection(body)
        assert not hit.is_empty, k
        entrance = sh.shortest_line(sh.Point(camera), hit)
        assert sh.Point(entrance.coords[-1]).distance(sh.Point(focus)) < 1.25, k
        assert all(names[i] == k for i in tree.query(entrance, predicate='intersects')), k
        assert entrance.distance(poles) > 1.5, k
        assert not len(canopy.query(entrance, predicate='intersects')), k
        approach = sh.LineString([camera, entrance.interpolate(entrance.length-2.7)])
        assert approach.distance(walls) > .35, k
        print(k, 'view hits entrance at', tuple(round(v, 2) for v in entrance.coords[-1]))
    # The two lobby piers block lateral movement but leave the door visible.
    assert walls.contains(sh.Point(97.37, 440.68))
    assert walls.contains(sh.Point(112.27, 417.0))
    assert walls.contains(sh.Point(763.64, 723.05))
    assert walls.contains(sh.Point(767.91, 723.78))
    assert not walls.contains(sh.Point(765.78, 723.36))
    if before:
        for filename, values in [('walk.json', walk['starts']), ('stops.json', goals)]:
            previous = json.loads((before/filename).read_text())
            if filename == 'walk.json':
                previous = previous['starts']
            assert previous.keys() == values.keys()
            assert {k for k in values if values[k] != previous[k]} == set(TARGETS)
        print('Unchanged starts and stops:', len(goals)-len(TARGETS))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--before', type=Path)
    verify(parser.parse_args().before)
