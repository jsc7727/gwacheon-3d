"""Content keys for selective UE tile reimport, after verify_tiles.py.

python3 -B apps/blender/tile_fingerprints.py TILES NEW.json --checked CHECKED.json
    [--previous LAST_IMPORTED.json] [--addon /path/to/io_scene_fbx]

Use tiles[id].contentSHA256 only after the corresponding UE import succeeds.
A report describes the FBX inputs. It does not establish the state of UE.
"""
import argparse
from array import array
import hashlib
from importlib import import_module
import json
from pathlib import Path
import re
import sys
from types import ModuleType

import verify_tiles as vt

ALGORITHM = 'gwacheon-fbx-content-v1'


def parser_module(addon):
    # Blender ships a standalone Python reader. Avoid io_scene_fbx.__init__
    # which registers Blender operators and imports bpy.
    if addon is None:
        root = Path('/Applications/Blender.app/Contents/Resources')
        paths = sorted(root.glob('*/scripts/addons_core/io_scene_fbx/parse_fbx.py'))
        vt.check(paths, 'Supply --addon pointing to the Blender io_scene_fbx directory')
        addon = paths[-1].parent
    vt.check((addon/'parse_fbx.py').is_file(), 'Missing FBX reader', addon)
    package = ModuleType('_gwacheon_fbx')
    package.__path__ = [str(addon.resolve())]
    sys.modules[package.__name__] = package
    return import_module(package.__name__+'.parse_fbx')


def feed(digest, value):
    """Length-prefix every field, hashing decompressed arrays without a copy."""
    if isinstance(value, array):
        value = memoryview(value).cast('B')
    elif not isinstance(value, bytes):
        value = json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
    digest.update(len(value).to_bytes(8, 'little'))
    digest.update(value)


def node_hash(digest, node, skip_uid=False):
    feed(digest, node.id)
    start = 1 if skip_uid else 0
    feed(digest, bytes(node.props_type[start:]))
    for prop in node.props[start:]:
        feed(digest, prop)
    feed(digest, len(node.elems))
    for child in node.elems:
        node_hash(digest, child)


def content(path, tile, checked):
    """Digest import data, independent of header timestamps, paths and FBX UIDs.

    Keep geometry, topology, layer indices, smoothing, frames, transforms,
    material properties, slot order and ownership exact. No rounding.
    """
    digest = hashlib.sha256()
    feed(digest, ALGORITHM)
    feed(digest, {k: checked[k] for k in ('crs', 'origin', 'axes', 'modelRotationXYZDegrees')})
    feed(digest, {k: tile[k] for k in ('id', 'materials', 'ranges', 'triangles')})
    feed(digest, sorted(tile['buildings']))
    reader = vt.parser
    version = reader.parse_version(str(path))
    vt.check(version >= 7400, path, 'invalid FBX version')
    feed(digest, version)
    reader.init_version(version)
    names = {0: b'Root'}
    sections = set()
    with path.open('rb') as f:
        f.seek(len(reader._HEAD_MAGIC)+4)
        for off, tag, _ in vt.headers(f):
            if tag in (b'GlobalSettings', b'Definitions'):
                node_hash(digest, vt.element(f, off))
            elif tag == b'Objects':
                # One mesh at a time, never the whole tile or city in memory.
                for pos, kind, (uid, label, _) in vt.headers(f):
                    vt.check(kind in (b'Model', b'Geometry', b'Material') and uid not in names,
                             path, 'unexpected object', kind, uid)
                    names[uid] = label  # includes the FBX class suffix
                    node_hash(digest, vt.element(f, pos), skip_uid=True)
                vt.check(len(set(names.values())) == len(names), path, 'ambiguous FBX labels')
            elif tag == b'Connections':
                for link in vt.element(f, off).elems:
                    kind, a, b = link.props
                    vt.check(kind == b'OO', path, 'unsupported connection', kind)
                    feed(digest, names[a])
                    feed(digest, names[b])
            else:
                # FileId, FBXHeaderExtension and Documents carry export metadata.
                vt.check(tag in (b'FBXHeaderExtension', b'FileId', b'CreationTime', b'Creator',
                                 b'Documents', b'References', b'Takes'), path, 'unexpected section', tag)
                continue
            vt.check(tag not in sections, path, 'duplicate section', tag)
            sections.add(tag)
    vt.check(len(sections) == 4, path, 'incomplete static FBX')
    return digest.hexdigest()


def fingerprints(folder, report):
    manifest = folder/'tiles.json'
    report_sha = vt.sha(report)
    checked, data = vt.load(report), vt.load(manifest)
    vt.check(checked['format'] == data['format'] == 1 and checked['status'] == 'verified'
             and checked['tilesSHA256'] == vt.sha(manifest), 'Missing or outdated tile verification')
    for key in ('citySHA256', 'sourceBlendSHA256', 'triangles'):
        vt.check(checked[key] == data[key], 'Different source', key)
    result = {}
    for tile in data['tiles']:
        key = tile['id']
        vt.check(re.fullmatch(r'(?:Tile_\d\d_\d\d|Layer_\d\d)', key) and key not in result
                 and tile['file'] == key+'.fbx', 'Bad tile ID', key)
        path = folder/tile['file']
        vt.check(not path.is_symlink() and vt.sha(path) == tile['sha256'] == checked['tiles'][key]['sha256'],
                 key, 'FBX differs from the verified export')
        digest = content(path, tile, checked)
        vt.check(vt.sha(path) == tile['sha256'], key, 'file changed while hashing')
        result[key] = dict(contentSHA256=digest, sha256=tile['sha256'], triangles=tile['triangles'])
    vt.check(result.keys() == checked['tiles'].keys() and checked['tilesSHA256'] == vt.sha(manifest)
             and report_sha == vt.sha(report), 'Tile list or verification changed')
    # A whole-set key for a quick equality check. Keep raw file hashes and
    # report provenance out of it, just as for each individual UE asset.
    digest = hashlib.sha256()
    feed(digest, {key: item['contentSHA256'] for key, item in result.items()})
    return dict(format=1, algorithm=ALGORITHM, tilesSHA256=checked['tilesSHA256'],
                citySHA256=data['citySHA256'], checkedSHA256=report_sha,
                contentSHA256=digest.hexdigest(), tiles=result)


def compare(current, previous):
    old, new = {}, current['tiles']
    if previous:
        baseline = vt.load(previous)
        vt.check(baseline['format'] == 1 and baseline['algorithm'] == ALGORITHM, 'Incompatible baseline')
        old = baseline['tiles']
        current['previousSHA256'] = vt.sha(previous)
    same = {k for k in new.keys() & old.keys() if new[k]['contentSHA256'] == old[k]['contentSHA256']}
    current.update(unchanged=sorted(same), reimport=sorted(new.keys()-same),
                   added=sorted(new.keys()-old.keys()), removed=sorted(old.keys()-new.keys()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--checked', required=True, type=Path)
    parser.add_argument('--previous', type=Path)
    parser.add_argument('--addon', type=Path, help='Blender io_scene_fbx directory')
    args = parser.parse_args()
    vt.check(not args.output.exists() and not args.output.is_symlink(), 'Output already exists', args.output)
    vt.parser = parser_module(args.addon)
    result = fingerprints(args.folder, args.checked)
    compare(result, args.previous)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x', encoding='utf-8') as out:
        json.dump(result, out, indent=2, sort_keys=True)
        out.write('\n')
    print('UE_TILE_KEYS', {k: len(result[k]) for k in ('reimport', 'added', 'unchanged', 'removed')}, args.output)


if __name__ == '__main__':
    main()
