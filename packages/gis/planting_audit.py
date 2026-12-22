"""Audit existing planting, without editing the city or synthesizing coordinates.

cd packages/gis && uv run --locked planting_audit.py --glb ORIGINAL.glb [--after REVISED.glb]

Only a procedural crown axis strictly inside a mapped road or the separately
rendered expressway is eligible for removal. Survey fixtures are never removed.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import warnings

import numpy as np
import shapefile
import shapely as sh
from shapely.affinity import translate

from survey import layers
from walk import assets, polygon, read, root, src


REPORT = src / 'planting-audit.json'
FIXTURES = {'trees': ('RDL_TREE_PS', 'Trees_Bark', .19),
            'lamps': ('RDL_STLT_PS', 'Lamps_Lamp', .15)}
ROADS = ('Roads', 'Highway_Cover')
TOLERANCE = .002  # metres, for float32 GLB coordinates


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read_glb(path):
    """Read only indexed foliage and pole batches from the Blender Y-up export."""
    with path.open('rb') as stream:
        magic, version, length, size, tag = struct.unpack('<4sIII4s', stream.read(20))
        if (magic, version, length, tag) != (b'glTF', 2, path.stat().st_size, b'JSON'):
            raise ValueError(f'Expected a complete glTF 2.0 binary: {path}')
        data = json.loads(stream.read(size))
        if stream.read(8)[4:] != b'BIN\0':
            raise ValueError('Missing binary buffer')
        start = stream.tell()

        def accessor(index):
            a = data['accessors'][index]
            view = data['bufferViews'][a['bufferView']]
            dtype = {5123: '<u2', 5125: '<u4', 5126: '<f4'}[a['componentType']]
            n = {'SCALAR': 1, 'VEC3': 3}[a['type']]
            if view.get('byteStride', n*np.dtype(dtype).itemsize) != n*np.dtype(dtype).itemsize:
                raise ValueError('Interleaved GLB attributes require a revised extractor')
            stream.seek(start + view.get('byteOffset', 0) + a.get('byteOffset', 0))
            return np.fromfile(stream, dtype=dtype, count=a['count']*n)

        batches = {}
        for node in data['nodes']:
            key = node.get('name', '')
            crown = key.startswith('Canopy_Leaf')
            if not crown and key not in {v[1] for v in FIXTURES.values()}:
                continue
            if set(node).intersection(('matrix', 'translation', 'rotation', 'scale')):
                raise ValueError(f'Expected baked coordinates in {key}')
            primitive, = data['meshes'][node['mesh']]['primitives']
            positions = accessor(primitive['attributes']['POSITION']).reshape(-1, 3)
            indices = accessor(primitive['indices']).reshape(-1, 60 if crown else 30)
            vertices = positions[indices][:, :, [0, 2, 1]] * np.array([1., -1., 1.])
            if crown:
                # daylight.crown: the low apex is exactly on the placement axis.
                xyz = vertices[np.arange(len(vertices)), vertices[:, :, 2].argmin(axis=1)]
                radius = np.linalg.norm(vertices[:, :, :2]-xyz[:, None, :2], axis=2).max(axis=1)
                if np.any((radius < 3) | (radius > 9.3)):
                    raise ValueError(f'Unexpected crown topology in {key}')
            else:
                # Five side quads per pole. Each bottom vertex occurs three times.
                low = vertices[:, :, 2] == vertices[:, :, 2].min(axis=1, keepdims=True)
                if not np.all(low.sum(axis=1) == 15):
                    raise ValueError(f'Unexpected pole topology in {key}')
                xyz = vertices[low].reshape(-1, 15, 3).mean(axis=1)
            batches[key] = (xyz, vertices[:, :, :2])
    return batches


def source(code, layer, city):
    # The municipal SHP files have a zero header length. Use the SHX index,
    # on the same checksummed source ZIPs as prepare.py.
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', shapefile.PossiblyCorruptFileHeader)
        with layers(code, layer) as reader:
            for entry in reader.iterShapeRecords(bbox=tuple(city['bounds'])):
                yield entry.record, sh.geometry.shape(entry.shape.__geo_interface__)


def surfaces(city, street):
    meshes = {m['name']: m for m in read('meshes.json') + street['overlays']}
    masks = {key: polygon(meshes[key]) for key in (
        *ROADS, 'RoadWidths', 'Road_Paving', 'Forest', 'Park', 'Water',
        'Road_Cross', 'Road_Stripe', 'Width_Stripe', 'Road_Dash', 'Width_Dash')}
    masks['buildings'] = sh.union_all([polygon(meshes[k]) for k in city['buildings']])
    masks['roadWithoutPaving'] = (masks['Roads'] | masks['RoadWidths']) - masks['Road_Paving']
    window = sh.box(*city['bounds'])
    x, y = city['origin']
    for name in ('RDL_RDAR_AS', 'RDL_MDST_AS', 'RDL_SWAR_AS'):
        parts = [sh.make_valid(g).intersection(window) for _, g in source(15129912, name, city)]
        masks[name] = translate(sh.union_all(parts), -x, -y)
    # Rendered land use has been cut around roads. Read the original parcels
    # independently so that real overlaps aren't silently hidden.
    parcels = {'공': [], '임': [], '천': []}
    for record, g in source(15144894, 'LP_PA_BBND', city):
        suffix = record.JIBUN[-1:]
        if suffix in parcels:
            parcels[suffix].append(sh.make_valid(g).intersection(window))
    for name, suffix in [('parkParcel', '공'), ('forestParcel', '임'), ('riverParcel', '천')]:
        masks[name] = translate(sh.union_all(parcels[suffix]), -x, -y)
    return masks


def classify(masks, xy):
    hits = {name: sh.contains_xy(shape, *xy.T) for name, shape in masks.items()}
    hits['roadOutsideRDAR'] = hits['roadWithoutPaving'] & ~hits['RDL_RDAR_AS']
    hits['roadOnMedian'] = hits['roadWithoutPaving'] & hits['RDL_MDST_AS']
    hits['insideBothBy50cm'] = (
        sh.contains_xy(masks['roadWithoutPaving'].buffer(-.5), *xy.T)
        & sh.contains_xy(masks['RDL_RDAR_AS'].buffer(-.5), *xy.T)
        & ~hits['RDL_MDST_AS'] & ~hits['RDL_SWAR_AS'])
    return hits, {'count': len(xy), **{k: int(v.sum()) for k, v in hits.items()}}


def fixtures(city, street, batches, masks, report):
    poles = []
    for kind, (layer, key, radius) in FIXTURES.items():
        xyz = batches[key][0]
        xy = np.array([row['xy'] for row in street[kind]])
        np.testing.assert_allclose(xyz[:, :2], xy, atol=TOLERANCE, rtol=0)
        original = {r.FTR_IDN: (r, p) for r, p in source(15129912, layer, city)}
        hits, report['summary'][kind] = classify(masks, xy)
        distances = sh.distance(sh.points(xy), masks['RDL_RDAR_AS'].boundary)
        report[kind] = []
        for i, row in enumerate(street[kind]):
            record, point = original[row['id']]
            local = np.array(point.coords[0]) - city['origin']
            if np.linalg.norm(local-xy[i]) > .001:
                raise ValueError(f'Changed municipal point {layer} {row["id"]}')
            poles.append([*row['xy'], radius])
            report[kind].append(dict(
                **row, sourceXY=np.round(point.coords[0], 6).tolist(),
                RDL_IDN=record.RDL_IDN, LOD_YMD=record.LOD_YMD or None,
                hits=[k for k, match in hits.items() if match[i]],
                insideRDARm=round(float(distances[i]) * (1 if hits['RDL_RDAR_AS'][i] else -1), 3)))
    if (assets/'walk.json').is_file():
        nav = json.loads((assets/'walk.json').read_text())
        if poles != nav['poles']:
            raise ValueError('Official pole coordinates/radii do not match walk.json')
        report['navigationPoleCount'] = len(poles)


def canopy(batches, masks, city, report):
    keys = sorted(k for k in batches if k.startswith('Canopy_Leaf'))
    xyz = np.concatenate([batches[k][0] for k in keys])
    projected = sh.convex_hull(sh.multipoints(np.concatenate([batches[k][1] for k in keys])))
    hits, stats = classify(masks, xyz[:, :2])
    remove = hits['Roads'] | hits['Highway_Cover']
    review = hits['RDL_RDAR_AS'] & ~remove
    stats['retainedRDARReview'] = int(review.sum())
    stats['overhangOnly'] = {}
    for key in (*ROADS, 'RoadWidths', 'Water', 'buildings'):
        sh.prepare(masks[key])
        stats['overhangOnly'][key] = int((sh.intersects(masks[key], projected) & ~hits[key]).sum())
    report['summary']['canopy'] = stats
    expected = {}
    start = 0
    for key in keys:
        stop = start + len(batches[key][0])
        expected[key] = xyz[start:stop][~remove[start:stop]]
        for index in np.flatnonzero((remove | review)[start:stop]):
            i = start + index
            action = 'exclude' if remove[i] else 'retainedRDARReview'
            report[action].append(dict(
                id=f'{key}:{index}', xy=xyz[i, :2].round(6).tolist(), xyz=xyz[i].round(6).tolist(),
                sourceXY=(xyz[i, :2]+city['origin']).round(6).tolist(),
                reasons=[name for name in ROADS if hits[name][i]] if remove[i] else ['RDL_RDAR_AS']))
        start = stop
    stats['retained'] = int((~remove).sum())
    return expected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--glb', '--before', type=Path, default=assets/'Gwacheon.glb', help='Original city GLB')
    parser.add_argument('--after', type=Path, help='Verify retained canopy and all official XYZs')
    args = parser.parse_args()
    city, street = read('map.json'), read('street.json')
    hashes = {}
    for line in (root/'checksums.txt').read_text().splitlines():
        sha, name = line.split()
        if name.endswith('.zip'):
            if digest(root/name) != sha:
                raise ValueError(f'Unexpected GIS source revision: {name}')
            hashes[name] = sha
    report = dict(crs=city['crs'], origin=city['origin'], sha256=hashes,
                  originalSha256=digest(args.glb), summary={}, exclude=[], retainedRDARReview=[],
                  roadFixtures='https://www.data.go.kr/data/15129912/fileData.do',
                  notes=[
                      'Only synthetic canopy axes inside Roads or Highway_Cover are excluded.',
                      'Zero-based IDs are local to the original GLB. xyz is the low crown apex, not ground elevation.',
                      'sourceXY is in the city CRS. Synthetic sites are not municipal tree records.',
                      'insideRDARm is signed edge distance, positive inside. Overlap does not prove a live traffic lane.',
                      'overhangOnly counts projected GLB crown envelopes with the axis outside the named surface.',
                      'Water is a cadastral river parcel, not the surveyed waterline. RoadWidths is supplemental.'])
    batches = read_glb(args.glb)
    masks = surfaces(city, street)
    fixtures(city, street, batches, masks, report)
    expected = canopy(batches, masks, city, report)
    if args.after:
        revised = read_glb(args.after)
        expected.update({key: batches[key][0] for _, key, _ in FIXTURES.values()})
        if set(revised) != set(expected):
            raise ValueError('Planting batch names changed')
        for key, xyz in expected.items():
            np.testing.assert_allclose(revised[key][0], xyz, atol=TOLERANCE, rtol=0, err_msg=key)
        report['verifiedAfterSha256'] = digest(args.after)
    print(json.dumps(report['summary'], indent=2))
    REPORT.write_text(json.dumps(report, ensure_ascii=False, separators=(',', ':'))+'\n')
    print(REPORT, len(report['exclude']), 'synthetic exclusions', 'verified' if args.after else 'proposed')


if __name__ == '__main__':
    main()
