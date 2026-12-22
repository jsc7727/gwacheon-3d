"""Compare exported UE FBX tiles to the original city by actual triangle corners.

blender --background --factory-startup --python-exit-code 1 --python \
  apps/blender/verify_tiles.py -- <assets> <tiles> <new-report.json>

Index the binary FBX once. Expand only one source material and one corresponding
tile material at a time, using Blender's binary parser without importing objects.
"""
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys

import numpy as np

TOL = {'positionM': 2e-5, 'uv': 2e-6, 'normal': 3e-5, 'tangent': 3e-5, 'binormal': 3e-5}
AXES = {'UnitScaleFactor': 100., 'OriginalUnitScaleFactor': 100.,
        'UpAxis': 2, 'UpAxisSign': 1, 'FrontAxis': 1, 'FrontAxisSign': 1,
        'CoordAxis': 0, 'CoordAxisSign': -1}
CHUNK = 8192
ROTATION = (0., 0., 180.)


def check(ok, *details):
    if not ok:
        raise ValueError(' '.join(map(str, details)))


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def unique(pairs):
    obj = dict(pairs)
    check(len(obj) == len(pairs), 'Duplicate JSON key')
    return obj


def load(path):
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique)


def child(parent, name):
    matches = [e for e in parent.elems if e.id == name]
    check(len(matches) == 1, parent.id, name, 'expected one, got', len(matches))
    return matches[0]


def props(parent):
    return unique([(e.props[0].decode(), e.props[4:]) for e in child(parent, b'Properties70').elems
                   if e.id == b'P'])


def headers(f):
    # Root elements and Object headers contain scalar properties. Seek across
    # compressed Geometry bodies without allocating their array payloads.
    size = f.seek(0, 1)
    while True:
        start = f.tell()
        end, count, name = parser.read_fbx_elem_start(f.read)
        if not end:
            return
        check(end > start, 'invalid FBX element', name, size)
        values = [parser.read_data_dict[f.read(1)[0]](f.read) for _ in range(count)]
        check(f.tell() <= end, 'invalid property block', name)
        yield start, name, values
        f.seek(end)


def element(f, offset):
    f.seek(offset)
    return parser.read_elem(f.read, f.tell, True, parser._decompress_and_insert_array)


def model_transform(model):
    flags = props(model)
    for key in ('Lcl Translation', 'PreRotation', 'PostRotation', 'RotationOffset', 'RotationPivot',
                'ScalingOffset', 'ScalingPivot', 'GeometricTranslation', 'GeometricRotation'):
        check(not any(flags.get(key, ())), 'unexpected transform', key, flags.get(key))
    for key in ('Lcl Scaling', 'GeometricScaling'):
        check(tuple(flags.get(key, (1, 1, 1))) == (1, 1, 1), 'unexpected scale', key)
    rotation = flags.get('Lcl Rotation', ())
    check(len(rotation) == 3 and np.allclose(rotation, ROTATION, atol=1e-5, rtol=0),
          'FBX Z-axis correction', rotation)
    return tuple(rotation)


def index(path, slots):
    version = parser.parse_version(str(path))
    check(version >= 7400, path, 'unsupported FBX version', version)
    parser.init_version(version)
    objects, links, settings = {}, defaultdict(list), None
    with path.open('rb') as f:
        f.seek(len(parser._HEAD_MAGIC)+4)
        for offset, name, _ in headers(f):
            if name == b'GlobalSettings':
                settings = props(element(f, offset))
            elif name == b'Objects':
                for pos, tag, values in headers(f):
                    check(tag in (b'Model', b'Geometry', b'Material'), path, 'unexpected object', tag)
                    uid, label, kind = values
                    check(uid and uid not in objects and (kind == b'Mesh' or tag == b'Material'),
                          path, 'invalid mesh ID', uid)
                    rotation = model_transform(element(f, pos)) if tag == b'Model' else None
                    objects[uid] = tag, label.split(b'\x00\x01')[0].decode(), pos, rotation
            elif name == b'Connections':
                for link in element(f, offset).elems:
                    kind, source, dest = link.props
                    check(kind == b'OO', path, 'unexpected connection', kind)
                    links[dest].append(source)
    for key, value in AXES.items():
        check(settings[key] == [value], path, key, settings[key])
    result = {}
    seen = set()
    for uid in links[0]:
        check(objects[uid][0] == b'Model' and len(links[uid]) == 2, path, 'invalid model', uid)
        pair = {objects[i][0]: objects[i] for i in links[uid]}
        slot = pair[b'Material'][1]  # Exact slot name, including any accidental .001 suffix.
        check(slot in slots and slot not in result, path, 'unexpected/duplicate material', slot)
        result[slot] = (path, version, pair[b'Geometry'][2], objects[uid][3])
        seen.update((uid, *links[uid]))
    check(set(result) == set(slots) and seen == objects.keys() and len(seen) == 3*len(result),
          path, 'missing or unlinked material/geometry', set(result) ^ set(slots))
    check(set(links) == {0, *links[0]}, path, 'unexpected hierarchy')
    return result


def value(node, field):
    return child(node, field).props[0]


def array(node, field):
    # np.asarray(array.array) is a view into Blender's decoded storage.
    return np.asarray(value(node, field))


class Geometry:
    def __init__(self, record, count):
        path, version, pos, self.rotation = record
        parser.init_version(version)
        with path.open('rb') as f:
            geom = element(f, pos)
        mat = child(geom, b'LayerElementMaterial')
        check(value(mat, b'MappingInformationType') == b'AllSame'
              and array(mat, b'Materials').tolist() == [0], path, 'ambiguous material')
        self.xyz = array(geom, b'Vertices').reshape(-1, 3)
        self.faces = array(geom, b'PolygonVertexIndex').reshape(-1, 3)
        check(len(self.faces) == count and (self.faces[:, :2] >= 0).all()
              and (self.faces[:, 2] < 0).all(), path, 'expected triangles', len(self.faces), count)
        self.faces[:, 2] ^= -1
        check(self.faces.max() < len(self.xyz) and np.isfinite(self.xyz).all(), path, 'invalid vertices')
        self.layers = {}
        for key, name, field, width in (
                ('uv', b'UV', b'UV', 2), ('normal', b'Normal', b'Normals', 3),
                ('tangent', b'Tangent', b'Tangents', 3), ('binormal', b'Binormal', b'Binormals', 3)):
            node = child(geom, b'LayerElement'+name)
            mapping = value(node, b'MappingInformationType')
            ref = value(node, b'ReferenceInformationType')
            check(mapping in (b'ByVertice', b'ByPolygonVertex') and ref in (b'Direct', b'IndexToDirect'),
                  path, name, mapping, ref)
            by_vertex = mapping == b'ByVertice'
            length = len(self.xyz) if by_vertex else count*3
            data = array(node, field).reshape(-1, width)
            indices = None
            if ref == b'IndexToDirect':
                indices = array(node, field+b'Index')
                check(len(indices) == length and indices.min() >= 0 and indices.max() < len(data),
                      path, 'invalid attribute indices', key)
            else:
                check(len(data) == length, path, 'attribute length mismatch', key)
            self.layers[key] = data, indices, by_vertex

    def corners(self, start, count):
        vertex = self.faces[start:start+count].ravel()
        result = {'positionM': self.xyz[vertex]}
        span = slice(3*start, 3*(start+count))
        for name, (data, indices, by_vertex) in self.layers.items():
            index = vertex if by_vertex else span
            result[name] = data[index if indices is None else indices[index]]
        return result


def compare(src, dst, first, local, count, ctx, maxima):
    for offset in range(0, count, CHUNK):
        size = min(CHUNK, count-offset)
        a, b = src.corners(first+offset, size), dst.corners(local+offset, size)
        for key, limit in TOL.items():
            error = float(np.abs(a[key]-b[key]).max())
            check(error <= limit, ctx, 'triangle chunk', offset, key, 'absolute error', error, 'limit', limit)
            maxima[key] = max(maxima[key], error)
        # A zero-length basis or a flipped tangent space is invalid even if
        # the corresponding source had the same defect.
        for data in (a, b):
            n, t, bit = [data[key] for key in ('normal', 'tangent', 'binormal')]
            for vec in (n, t, bit):
                length2 = np.einsum('ij,ij->i', vec, vec)
                check(length2.min() > 1e-8, ctx, 'zero frame vector')
            handed = np.einsum('ij,ij->i', np.cross(n, t), bit)
            check(np.abs(handed).min() > 1e-8, ctx, 'singular tangent frame')
            if data is a:
                source_sign = np.signbit(handed)
            else:
                check(np.array_equal(source_sign, np.signbit(handed)), ctx, 'swapped frame handedness')


def ranges(records):
    counts, objects = {}, {}
    for slot, parts in records.items():
        check(parts, slot, 'empty range table')
        end = 0
        for name, (first, count) in sorted(parts.items(), key=lambda v: v[1][0]):
            check(type(first) is type(count) is int and first == end and count > 0,
                  slot, name, 'gap, overlap or bad interval', first, count, 'expected', end)
            check(name not in objects, 'duplicate object', name)
            objects[name] = slot, first, count
            end += count
        counts[slot] = end
    return counts, objects


def tile_owners(tile, parts, buildings):
    key = tile['id']
    owners = set()
    for name in parts:
        hit = re.match(r'^(B_[0-9]+)(?:_|$)', name)
        if hit:
            owner = hit[1]
            check(owner in buildings and owner in parts, key, name, 'missing building mass', owner)
            owners.add(owner)
        else:
            check(key.startswith('Layer_') and not name.startswith('B_'), key, 'bad non-building', name)
    check(sorted(owners) == sorted(tile['buildings']), key, 'incorrect building list')
    if owners:
        check(key.startswith('Tile_'), key, 'building in non-building layer')
    return owners


def verify(assets, folder):
    # The editable source lives in apps/blender for the released city.
    # An isolated stage_reviewed.py run stores reviewed.blend at its own root.
    root = Path(__file__).resolve().parent
    live = (root.parents[1]/'packages/assets').resolve()
    source = root/'Gwacheon-Real.blend' if assets.resolve()==live else assets.parents[1]/'reviewed.blend'
    files = {'citySHA256': assets/'Gwacheon.fbx', 'sourceBlendSHA256': source,
             'mapSHA256': assets/'map.json', 'rangesSHA256': assets/'fbx-ranges.json',
             'tilesSHA256': folder/'tiles.json'}
    digests = {key: sha(path) for key, path in files.items()}
    manifest, info = load(files['tilesSHA256']), load(files['mapSHA256'])
    check(manifest['format'] == 1, 'unknown tiles format')
    for key in ('citySHA256', 'sourceBlendSHA256'):
        check(digests[key] == manifest[key], 'wrong source digest', key)
    buildings = info['buildings']
    check(info['crs'] == 'EPSG:5186' and info['origin'] == [198450, 534750] and len(buildings) == 435,
          'unexpected city reference frame or building count')
    original = load(files['rangesSHA256'])
    counts, master = ranges(original)
    total = sum(counts.values())
    check(manifest['triangles'] == total and buildings.keys() <= master.keys(), 'invalid source coverage')
    city = index(files['citySHA256'], counts)
    jobs, owners, seen = defaultdict(list), set(), set()
    stats = {}
    for tile in manifest['tiles']:
        key, filename = tile['id'], tile['file']
        check(re.fullmatch(r'(?:Tile_[0-9]{2}_[0-9]{2}|Layer_[0-9]{2})', key)
              and key not in stats and filename == key+'.fbx', key, 'invalid or duplicate tile')
        path = folder/filename
        check(not path.is_symlink() and sha(path) == tile['sha256'], key, 'FBX digest mismatch')
        local, parts = ranges(tile['ranges'])
        check(local and sorted(local) == sorted(tile['materials']), key, 'incorrect material list')
        check(sum(local.values()) == tile['triangles'], key, 'incorrect triangle count')
        check(not (parts.keys() & seen), key, 'duplicate objects', parts.keys() & seen)
        owned = tile_owners(tile, parts, buildings)
        check(not (owners & owned), key, 'split building')
        for name, (slot, _, count) in parts.items():
            check(name in master and master[name][0] == slot and master[name][2] == count,
                  key, name, slot, 'source interval mismatch')
        seen.update(parts)
        owners.update(owned)
        records = index(path, local)
        for slot, record in records.items():
            jobs[slot].append((key, record, local[slot], tile['ranges'][slot]))
        stats[key] = dict(sha256=tile['sha256'], triangles=sum(local.values()), objects=len(parts),
                          buildings=sorted(owned), materials=len(local), minM=np.full(3, np.inf),
                          maxM=np.full(3, -np.inf), maxAbsError=dict.fromkeys(TOL, 0.))
    check({p.name for p in folder.iterdir() if p.suffix.lower() == '.fbx'} ==
          {t['file'] for t in manifest['tiles']}, 'missing or unlisted FBX')
    check(owners == buildings.keys() and seen == master.keys(), 'missing city objects', master.keys()-seen)
    check(jobs.keys() == counts.keys() and sum(t['triangles'] for t in stats.values()) == total,
          'wrong material or triangle coverage')
    print('FBX coverage:', len(owners), 'buildings,', len(master), 'objects,', total, 'triangles', flush=True)
    for slot, intervals in jobs.items():
        source = Geometry(city[slot], counts[slot])
        vertices = 0
        for key, record, size, parts in intervals:
            target = Geometry(record, size)
            check(source.rotation == target.rotation, key, slot, 'changed model orientation')
            vertices += len(target.xyz)
            result = stats[key]
            result['minM'] = np.minimum(result['minM'], target.xyz.min(axis=0))
            result['maxM'] = np.maximum(result['maxM'], target.xyz.max(axis=0))
            for name, (local, count) in parts.items():
                compare(source, target, master[name][1], local, count, (key, slot, name), result['maxAbsError'])
            del target
        check(vertices == len(source.xyz), slot, 'vertex count', vertices, len(source.xyz))
        del source
        print('Compared', slot, counts[slot], 'triangles in', len(intervals), 'tiles', flush=True)
    for tile in manifest['tiles']:
        key = tile['id']
        for field in ('minM', 'maxM'):
            bound = stats[key][field]
            check(len(tile[field]) == 3 and np.allclose(bound, tile[field], rtol=0, atol=TOL['positionM']),
                  key, field, bound, tile[field])
            stats[key][field] = bound.tolist()
        check(sha(folder/tile['file']) == tile['sha256'], key, 'file changed during verification')
    for key, path in files.items():
        check(digests[key] == sha(path), key, 'input changed during verification')
    return dict(format=1, status='verified', **digests, axes=AXES, modelRotationXYZDegrees=list(next(iter(city.values()))[3]),
                crs=info['crs'], origin=info['origin'], absoluteTolerance=TOL,
                maxAbsError={k: max(t['maxAbsError'][k] for t in stats.values()) for k in TOL},
                buildings=len(owners), nonBuildingObjects=sum(not k.startswith('B_') for k in master),
                objects=len(master), triangles=total, corners=3*total, materials=counts, tiles=stats)


def main(args):
    global parser
    import bpy
    sys.path.insert(0, str(Path(bpy.utils.resource_path('LOCAL'))/'scripts/addons_core'))
    from io_scene_fbx import parse_fbx as parser

    assets, folder, report = map(Path, args)
    check(not report.exists() and not report.is_symlink(), 'report path already in use', report)
    report.parent.mkdir(parents=True, exist_ok=True)
    with report.open('x', encoding='utf-8') as out:
        try:
            result = verify(assets.resolve(strict=True), folder.resolve(strict=True))
        except Exception as exc:
            result = dict(status='failed', error=repr(exc), absoluteTolerance=TOL)
            raise
        finally:
            result['finished'] = datetime.now(timezone.utc).isoformat()
            result['blender'] = bpy.app.version_string
            json.dump(result, out, indent=2, ensure_ascii=False, allow_nan=False)
            out.write('\n')
    print('UE_TILES_VERIFIED', len(result['tiles']), result['triangles'], report, flush=True)


if __name__ == '__main__':
    main(sys.argv[sys.argv.index('--')+1:])
