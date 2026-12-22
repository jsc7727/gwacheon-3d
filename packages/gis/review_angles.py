"""Recommend building-local cameras for the map review queue. Never render or approve.

  python review_angles.py --ids B_11931 B_7564 --output /tmp/views.json

Output keys omit the B_ prefix. Values are [eye, focus, lens_mm, sun] relative
to the building anchor, in ENU metres. A sight line is tested against the
registered building prisms. Unknown-height footprints constrain eye positions
and are conservatively avoided on rays. Trees and facade details still need
visual inspection.
"""

import argparse
import json
import math
import re
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import numpy as np
import shapely as sh
from walk import polygon

ROOT = Path(__file__).resolve().parent
QUEUE = ROOT.parents[1] / 'apps/blender/review-queue'


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def unit(vec):
    return vec / np.linalg.norm(vec)


def direction(bearing):
    a = math.radians(bearing)
    return np.array([math.sin(a), math.cos(a)])


def bearing(vector):
    return math.degrees(math.atan2(*vector)) % 360


def review_documents(queue=QUEUE):
    """Use the highest numbered completed snapshot, never a pending scratch revision."""
    result = {}
    for batch, spec in load(queue / 'batches.json').items():
        snapshots = [
            m
            for m in (queue / batch).glob('r*/queue.json')
            if re.fullmatch(r'r[1-9][0-9]*', m.parent.name)
        ]
        folder = None
        if snapshots:
            manifest = max(snapshots, key=lambda m: int(m.parent.name[1:]))
            spec = load(manifest)['recipe']
            folder = manifest.parent / 'sources'
        for _, source, ids in spec['sources']:
            path = (folder or ROOT) / (source + '-review.json')
            if path.is_file():
                for key in ids:
                    result[key] = (path, folder is not None)
    return result


def front_direction(key, centre, doc, street):
    """Author's first facade camera takes precedence over panorama bearings."""
    for shot in doc.get('reviewQueue', {}).get('views', []):
        if len(shot) not in (5, 6):
            continue
        label = shot[0] if len(shot) == 6 else ''
        if re.search(r'roof|above|rear|back|aerial', label, re.IGNORECASE):
            continue
        anchor, eye, focus, _, _ = shot[-5:]
        if anchor not in ('Ground', key):
            continue
        vector = np.array(eye[:2], dtype=float) - focus[:2]
        # Reject an outward-looking shot of the neighbourhood or a
        # steep unlabeled roof inspection. These do not establish a front.
        offset = np.asarray(eye[:2]) - (centre if anchor == 'Ground' else 0)
        if (
            vector @ offset > 0
            and np.linalg.norm(vector) > 0.25
            and eye[2] - focus[2] < np.linalg.norm(vector) * 1.35
        ):
            return bearing(vector), 'reviewQueue.views/' + (label or anchor)
    # Some archived office studies cite an external photo with no pano ID.
    # Only match an explicit directional word, never a district/street name.
    compass = (
        ['북', '북북동', '북동', '동북동', '동', '동남동', '남동', '남남동', '남', '남남서', '남서', '서남서', '서', '서북서', '북서', '북북서']
    )
    match = re.search(r'(?<![가-힣])(' + '|'.join(compass) + r')(?:쪽|측|면|향)', doc.get('view', ''))
    if match:
        return 22.5 * compass.index(match[1]), 'documented face/' + match[0]
    pan = parse_qs(urlparse(doc.get('url', '')).query).get('pan')
    if pan:
        return (float(pan[0]) + 180) % 360, 'review URL'
    az = [direction(street[x]) for x in ('na', 'ka') if isinstance(street.get(x), (int, float))]
    if az and np.linalg.norm(sum(az)) > 0.25:
        return bearing(-sum(az)), 'street na/ka'
    if isinstance(street.get('bearing'), (int, float)):
        return (street['bearing'] + 180) % 360, 'street bearing'
    raise ValueError(f'{key}: no documented frontage')


class District:
    def __init__(self, meta, meshes, terrain=None):
        self.terrain = terrain
        if terrain is not None:
            self.grid = np.asarray(terrain['grid'], dtype=float)
        self.rows = meta['buildings']
        self.origin = np.asarray(meta['origin'])
        self.datum = meta['terrain']['datumM']
        self.keys = list(self.rows)
        self.positions = {k: i for i, k in enumerate(self.keys)}
        lookup = {m['name']: m for m in meshes}
        self.polys = [polygon(lookup[k]) for k in self.keys]
        self.index = sh.STRtree(self.polys)
        self.tops = np.asarray(
            [
                v['groundM'] - self.datum + v['height'] if v.get('height') else math.inf
                for v in self.rows.values()
            ]
        )

    def anchor(self, key):
        b = self.rows[key]
        return np.r_[np.asarray(b['centroid']) - self.origin, b['groundM'] - self.datum]

    def ground(self, xy, fallback):
        # The two triangles in each ten-metre grid square use the same
        # diagonal as terrain.py, so steep streets keep pedestrian eye level.
        if self.terrain is None:
            return fallback
        u, v = (xy - self.terrain['origin']) / self.terrain['step']
        i, j = math.floor(u), math.floor(v)
        if not (0 <= i < self.grid.shape[1] - 1 and 0 <= j < self.grid.shape[0] - 1):
            return fallback
        x, y = u - i, v - j
        grid = self.grid
        return (
            (1 - max(x, y)) * grid[j, i]
            + min(x, y) * grid[j + 1, i + 1]
            + max(x - y, 0) * grid[j, i + 1]
            + max(y - x, 0) * grid[j + 1, i]
        )

    def sight(self, key, eye, target):
        """Minimum camera elevation above the project datum to clear every prism.

        On each intersection segment the ray height varies linearly. Test
        both endpoints, including the exit face of a tall near neighbour.
        """
        ray = sh.LineString([eye[:2], target[:2]])
        required = -math.inf
        for i in self.index.query(ray, predicate='intersects'):
            if self.keys[i] == key:
                continue
            if not math.isfinite(self.tops[i]):
                return math.inf
            for x, y in sh.get_coordinates(ray.intersection(self.polys[i])):
                t = ray.project(sh.Point(x, y), normalized=True)
                if t >= 1 - 1e-8:
                    if target[2] <= self.tops[i] + 0.75:
                        return math.inf
                    continue
                required = max(required, (self.tops[i] + 0.75 - target[2] * t) / (1 - t))
        return required

    def shots(self, key, front):
        anchor = self.anchor(key)
        body = self.polys[self.positions[key]]
        h = self.rows[key]['height']
        if not h:
            raise ValueError(f'{key}: missing registered height')
        centre = (
            anchor[:2]
            if body.contains(sh.Point(anchor[:2]))
            else sh.get_coordinates(body.representative_point())[0]
        )
        xy = sh.get_coordinates(body)
        radius = np.linalg.norm(xy - centre, axis=1).max()
        result = {}
        for kind, axes in (
            ('roof', [front + 24]),
            ('rear', [front + 180]),
            ('side', [front + 90, front - 90]),
            ('low', [front]),
        ):
            roof, low = kind == 'roof', kind == 'low'
            focus_h = h if roof else min(3.05, h * 0.26) if low else h * 0.49
            best = None
            for axis in axes:
                for offset in (0, 9, -9, 18, -18, 28, -28, 39, -39):
                    u = direction(axis + offset)
                    right = np.array([-u[1], u[0]])
                    width = np.ptp((xy - centre) @ right)
                    ray = sh.LineString([centre + u * (radius + 2), centre])
                    face = sh.get_coordinates(ray.intersection(body))
                    outer = float(((face - centre) @ u).max())
                    scale = max(width * 0.8, h if not low else 4.0, 5.0)
                    for scale_factor in (1.16, 0.83, 0.58, 1.51, 0.36, 0.22):
                        dist = max(2.1, scale * scale_factor)
                        eye_xy = centre + u * (outer + dist)
                        if len(self.index.query(sh.Point(eye_xy), predicate='dwithin', distance=0.62)):
                            continue
                        target = np.r_[
                            centre if roof else centre + u * (outer + 0.035), anchor[2] + focus_h
                        ]
                        if not roof and sh.LineString([eye_xy, target[:2]]).intersects(body):
                            continue
                        ground = self.ground(eye_xy, anchor[2])
                        z = (
                            ground + 1.68
                            if low
                            else anchor[2]
                            + (h + max(2 * radius, 1.39 * (dist + outer)) if roof else 0.61 * h)
                        )
                        z = max(ground + 1.68, z)
                        required = self.sight(key, eye_xy, target)
                        if required == math.inf:
                            continue
                        z = max(z, required + 0.05)
                        if low and z - ground > 2.45:
                            continue
                        # Check a strip across the facade as well as the optical axis.
                        thresholds = []
                        for shift in (-0.30, -0.15, 0, 0.15, 0.30):
                            probe = centre + right * width * shift
                            line = sh.LineString([eye_xy, probe])
                            hit = sh.get_coordinates(line.intersection(body))
                            if not len(hit):
                                continue
                            p = hit[np.argmin(np.linalg.norm(hit - eye_xy, axis=1))]
                            ph = h if roof else min(0.7, focus_h) if low else h * 0.18
                            thresholds.append(self.sight(key, eye_xy, np.r_[p, anchor[2] + ph]))
                        # For narrow lots also try an elevated, oblique view.
                        # The camera stays horizontally outside all footprints.
                        elevations = [z]
                        if kind in ('side', 'rear'):
                            elevations.extend((anchor[2] + 1.27 * h, anchor[2] + 1.72 * h))
                            if thresholds and math.isfinite(max(thresholds)):
                                elevations.append(max(thresholds) + 0.12)
                        for altitude in elevations:
                            if altitude < z:
                                continue
                            eye = np.r_[eye_xy, altitude]
                            pitch = math.degrees(
                                math.atan2(altitude - target[2], np.linalg.norm(eye_xy - target[:2]))
                            )
                            if not roof and pitch > 74:
                                continue
                            clear = sum(p < altitude for p in thresholds)
                            lens = frame_lens(eye, target, xy, anchor[2], h, low, roof)
                            if lens < 1:
                                continue
                            score = (
                                abs(offset) * 0.17
                                + abs(scale_factor - 1.05) * 3
                                + max(0, 15 - lens) * 5.15
                                + (5 - clear) * 24
                                + (
                                    abs(pitch - 57) * 0.4
                                    if roof
                                    else abs(pitch) * 0.16 + max(0, pitch - 35) * 0.60
                                )
                            )
                            if best is None or score < best[0]:
                                sun = [round(float(u[0]), 4), round(float(u[1]), 4), 1.32]
                                view = [
                                    (eye - anchor).round(4).tolist(),
                                    (target - anchor).round(4).tolist(),
                                    lens,
                                    sun,
                                ]
                                best = score, view, pitch, clear
            if best is None:
                raise ValueError(f'{key}: cannot place {kind} without obstruction')
            _, view, pitch, clear = best
            label = f'review-{key[2:]}-{kind}'
            if view[2] < 12 or (not roof and pitch > 55) or clear < 5:
                print(
                    f'{label} check framing: {view[2]} mm, pitch {pitch:.1f}°, clear probes {clear}/5',
                    file=sys.stderr,
                )
            result[label] = view
        return result


def frame_lens(eye, focus, xy, z, h, low, roof):
    """Blender's 36 mm horizontal sensor, height ratio .68 in street_render."""
    forward = unit(focus - eye)
    right = unit(np.cross(forward, [0, 0, 1]))
    up = np.cross(right, forward)
    heights = (h, h + 1.4) if roof else (0, min(h, 5.1)) if low else (0, h)
    points = np.concatenate([np.column_stack((xy, np.full(len(xy), z + height))) for height in heights])
    delta = points - eye
    depth = np.maximum(0.1, delta @ forward)
    extent = np.maximum(abs(delta @ right) / 18.0, abs(delta @ up) / 12.24)
    lens = np.min(depth / np.maximum(extent, 1e-7)) * 0.87
    return round(float(np.clip(lens, 0, 65)), 1)


def generate(ids):
    meta = load(ROOT.parent / 'assets/map.json')
    if meta['crs'] != 'EPSG:5186' or len(meta['buildings']) != 435:
        raise ValueError('Expected the complete 435-building EPSG:5186 map')
    world = District(meta, load(ROOT / 'generated/meshes.json'), load(ROOT / 'generated/terrain.json'))
    sources = review_documents()
    streets = load(ROOT / 'street-review.json')
    result = {}
    for key in ids:
        if key not in world.rows:
            raise ValueError(f'Unknown building {key}')
        doc = load(sources[key][0])[key] if key in sources else {}
        front, method = front_direction(key, world.anchor(key)[:2], doc, streets.get(key, {}))
        print(f'{key} front {front:.1f} deg via {method}', file=sys.stderr)
        result[key[2:]] = world.shots(key, front)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ids', required=True, nargs='+')
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    if args.output.resolve().is_relative_to(QUEUE.resolve()):
        parser.error('Write recommendations outside the review queue')
    result = generate(args.ids)
    with args.output.open('x', encoding='utf-8') as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write('\n')


if __name__ == '__main__':
    main()
