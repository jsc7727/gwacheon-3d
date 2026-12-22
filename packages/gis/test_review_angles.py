"""Read-only checks for building-local angle recommendations. No Blender needed."""

import contextlib
import io
import json
import math
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import review_angles as angles
import shapely as sh

IDS = ['B_11931', 'B_7564', 'B_13291', 'B_13511', 'B_14131', 'B_13052', 'B_13172', 'B_11937']


def sample(neighbour_height=10):
    # The second rectangle is at a different foundation height and only 2 m
    # thick. An eye above it can still have its downward ray hit the exit face.
    meta = {
        'origin': [198450, 534750],
        'terrain': {'datumM': 55},
        'buildings': {
            'B_1': {'centroid': [198450, 534750], 'groundM': 55, 'height': 6},
            'B_2': {'centroid': [198455, 534750], 'groundM': 56, 'height': neighbour_height},
        },
    }
    meshes = []
    for name, x in [('B_1', 0), ('B_2', 5)]:
        meshes.append(
            {
                'name': name,
                'vertices': [[x - 1, -1, 0], [x + 1, -1, 0], [x + 1, 1, 0], [x - 1, 1, 0]],
                'faces': [[0, 1, 2], [2, 3, 0]],
            }
        )
    return angles.District(meta, meshes, {'origin': [0, 0], 'step': 10, 'grid': [[1, 3], [6, 9]]})


class TestRecommendation(unittest.TestCase):
    def test_direction_sources(self):
        view = ['Ground', [30, 15, 4], [20, 15, 4], 23, [1, 0, 1]]
        doc = {'reviewQueue': {'views': [['roof', *view], view]}, 'url': 'https://map.kakao.com/?pan=20'}
        self.assertEqual(angles.front_direction('B_1', [20, 15], doc, {'na': 350, 'ka': 10})[0], 90)
        self.assertEqual(angles.front_direction('B_1', [0, 0], {}, {'na': 350, 'ka': 10})[0], 180)
        self.assertEqual(angles.front_direction('B_1', [0, 0], {'view': '북서쪽 정면'}, {})[0], 315)
        self.assertEqual(angles.front_direction('B_1', [0, 0], {'url': doc['url']}, {})[0], 200)
        with self.assertRaises(ValueError):
            angles.front_direction('B_1', [0, 0], {}, {})

    def test_line_clearance_and_unknown_height(self):
        city = sample()
        self.assertEqual(city.sight('B_1', (10, 3), [1, 3, 3]), -math.inf)
        # x=4 is the far edge of the occluder. From x=10 to x=1 it is 2/3 along the ray.
        self.assertAlmostEqual(city.sight('B_1', (10, 0), [1, 0, 3]), (11.75 - 2) / (1 - 2 / 3))
        unknown = sample(None)
        self.assertEqual(unknown.sight('B_1', (10, 0), [1, 0, 3]), math.inf)
        with self.assertRaises(ValueError):
            unknown.shots('B_2', 180)

    def test_terrain_diagonal(self):
        city = sample()
        self.assertAlmostEqual(city.ground(np.array([7, 2]), 0), 0.3 * 1 + 0.2 * 9 + 0.5 * 3)
        self.assertAlmostEqual(city.ground(np.array([2, 7]), 0), 0.3 * 1 + 0.2 * 9 + 0.5 * 6)
        self.assertEqual(city.ground(np.array([-1, 2]), 4), 4)

    def test_snapshot_choice_is_numeric(self):
        with tempfile.TemporaryDirectory() as tmp:
            q = Path(tmp)
            spec = {'sources': [['demo', 'demo', ['B_1']]]}
            (q / 'batches.json').write_text(json.dumps({'study': spec}))
            for rev in ('r1', 'r2', 'r10', 'r11'):
                folder = q / 'study' / rev
                (folder / 'sources').mkdir(parents=True)
                (folder / 'sources' / 'demo-review.json').write_text('{"B_1":{}}')
                if rev != 'r11':
                    (folder / 'queue.json').write_text(json.dumps({'recipe': spec}))
            path, archived = angles.review_documents(q)['B_1']
            self.assertTrue(archived)
            self.assertEqual(path.parent.parent.name, 'r10')

    def test_no_queue_output(self):
        args = [
            'review_angles.py',
            '--ids',
            'B_11931',
            '--output',
            str(angles.QUEUE / 'do-not-write.json'),
        ]
        with (
            mock.patch('sys.argv', args),
            contextlib.redirect_stderr(io.StringIO()),
            self.assertRaises(SystemExit),
        ):
            angles.main()

    def test_requested_eight_against_all_buildings(self):
        root = angles.ROOT
        city = angles.District(
            angles.load(root.parent / 'assets/map.json'),
            angles.load(root / 'generated/meshes.json'),
            angles.load(root / 'generated/terrain.json'),
        )
        docs = angles.review_documents()
        street = angles.load(root / 'street-review.json')
        result = angles.generate(IDS)
        self.assertEqual(len(city.polys), 435)
        self.assertEqual(set(result), {k[2:] for k in IDS})
        rays = 0
        for k in IDS:
            anchor = city.anchor(k)
            body = city.polys[city.positions[k]]
            xy = sh.get_coordinates(body)
            h = city.rows[k]['height']
            doc = angles.load(docs[k][0])[k]
            front, _ = angles.front_direction(k, anchor[:2], doc, street[k])
            shots = result[k[2:]]
            for kind in ('roof', 'rear', 'side', 'low'):
                eye, focus, lens, sun = shots[f'review-{k[2:]}-{kind}']
                self.assertTrue(np.isfinite([eye, focus, sun]).all())
                self.assertTrue(1 <= lens < 300)
                eye, focus = anchor + eye, anchor + focus
                self.assertFalse(
                    len(city.index.query(sh.Point(eye[:2]), predicate='dwithin', distance=0.61))
                )
                self.assertGreater(eye[2], city.ground(eye[:2], anchor[2]) + 1.62)
                self.assertGreater(eye[2], city.sight(k, eye, focus))
                self.assertLessEqual(
                    lens,
                    angles.frame_lens(eye, focus, xy, anchor[2], h, kind == 'low', kind == 'roof') + 0.1,
                )
                u = angles.unit(eye[:2] - focus[:2])
                if kind == 'roof':
                    self.assertAlmostEqual(focus[2], anchor[2] + h, places=3)
                else:
                    error = abs((angles.bearing(u) - front + 180) % 360 - 180)
                    self.assertLessEqual(abs(error - {'rear': 180, 'side': 90, 'low': 0}[kind]), 39.1)
                    self.assertTrue(sh.LineString([eye[:2], focus[:2]]).disjoint(body))
                # Five horizontal probes at three elevations, or a single
                # elevation on a roof. Intersect with the actual visible face.
                right = np.array([-u[1], u[0]])
                width = np.ptp((xy - anchor[:2]) @ right)
                for shift in (-0.30, -0.15, 0, 0.15, 0.30):
                    end = anchor[:2] + shift * width * right
                    hit = sh.get_coordinates(body.intersection(sh.LineString([eye[:2], end])))
                    p = hit[np.argmin(np.linalg.norm(hit - eye[:2], axis=1))]
                    levels = (
                        [0.7, 1.8, 3.4]
                        if kind == 'low'
                        else [h]
                        if kind == 'roof'
                        else [0.18 * h, 0.48 * h, 0.77 * h]
                    )
                    for z in levels:
                        self.assertGreater(
                            eye[2], city.sight(k, eye, np.r_[p, anchor[2] + z]), (k, kind, shift, z)
                        )
                        rays += 1
        self.assertEqual(rays, 400)


if __name__ == '__main__':
    unittest.main()
