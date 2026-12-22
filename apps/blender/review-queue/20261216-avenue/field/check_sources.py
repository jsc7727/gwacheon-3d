"""Read-only 20261216-avenue r1 → proposed r2 source and font check. See README.md."""
import argparse
import ast
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path
import re
import struct

from fontTools.ttLib import TTFont


FIELD = Path(__file__).resolve().parent
BATCH, QUEUE, BLENDER = FIELD.parents[:3]
ROOT = BLENDER.parents[1]
GIS, ASSETS = ROOT/'packages/gis', ROOT/'packages/assets'
R1 = BATCH/'r1'
V26 = QUEUE/'20261216-foothills/baseline'
FONT = BATCH/'GwacheonSigns.ttf'
MANIFEST = 'e6ad45a6b271baab40774f8673456061ad67c4388f43490c9d8391cd889a0d9e'
# Relative stem, candidate Python SHA-256, candidate evidence SHA-256.
PINS = {
    'brick/gail1_brick': (
        '7e86d30d94287e3ff23f526cc4fc64d8dc8caf81c98dcaf50b88d60d0dd032c5',
        '30c27457d1b68c92194c5158316220a4cd501b87da9d18420a77507f0acd6a8e'),
    'innosphere/innosphere_details': (
        '2c5d08360b3bb9888ae692720a790a9bc175075de3b2562601defcf6d52662de',
        '11846acf7f07fe12c4ff4ed076dcdd2f05a05514fe4f431c13979d1e2c5cbf36'),
    'opera/gail_opera': (
        '42907eaa9410cd06846d706071798d81e6cbcf60bdb46175d8d2ac4eb01c0208',
        '71ff3bbfeee392c644ecbf07e95b8488d20abb38ac27c23b4187d1edb11fa98d'),
    'pair/lane6_pair': (
        '7216969d37731847debc6feebe974df2c18316407c127c53b73103d3918785b1',
        '18b99e749809b88e3a7dc26aaf59a6f2a543e54243f9dc6cd9d972f75daf8634'),
    'streets/daero157': (
        '7c1c6d10a1a00d590d0c2b55a7f3163002e9aa241a68487f125d9ad58b768927',
        '9a11956eb176ba4202d39c24beaa281edb52007b04ef9c4c35269eeaa70b0247'),
    'streets/gail_service': (
        '3cc9f6787776aae6f5bcfc05b0d375738362c01c3702ef6ae074e3c91235df9d',
        '5f5ea313024a4979a1e6c7a0301f501accdddb4a2e18999205ec6f2b82893ce4'),
    'streets/lane12da23': (
        'a27836840e9ffe2d2f6caca792d1a86489626403bfc7d2c702ce6481de5beaea',
        '9a005e18f3e67be6fbbfbf0df71151995c3d3335cbb366c2dcd3c2cee6b132be'),
    'won/gail_won': (
        'ade01cd1170897a0d285223fe59a6798f6234b3b67f57bfdabcd8338c3775767',
        '2ee53d381bdee31a2c64809ed8e1d716e333d92b4288e7c6777759677a0d7111'),
}


def check(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    def unique(pairs):
        out = dict(pairs)
        check(len(out) == len(pairs), f'duplicate JSON key in {path}')
        return out
    return json.loads(path.read_text(), object_pairs_hook=unique)


@lru_cache(None)
def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def verify(path, digest):
    check(sha(path) == digest, f'SHA-256 changed: {path.relative_to(ROOT)}')


def r1_archive():
    verify(R1/'queue.json', MANIFEST)
    q = read(R1/'queue.json')
    verify(R1/'district.blend', q['districtSHA256'])
    for entry in q['entries']:
        check(entry['file'] == entry['id']+'.blend', entry['id'])
        verify(R1/entry['file'], entry['sha256'])
    for path, digest in q['inputs'].items():
        src = ROOT/path
        if (src.parent in (BLENDER, GIS) and src.suffix in ('.py', '.json')) or src == FONT:
            verify(R1/'sources'/src.name, digest)
        elif src == BLENDER/'Gwacheon-Real.blend' and sha(src) != digest:
            verify(QUEUE/'baselines'/digest/src.name, digest)
            print('preserved master', digest, 'current', sha(src))
        else:
            verify(src, digest)
    return q


def check_team_hashes(sources):
    # Historical inputs point to the map before the preceding batch was applied.
    for path in sorted([*FIELD.glob('*/candidate.json'), *FIELD.glob('*/evidence.json')]):
        record = read(path)
        check(record['batch'] == BATCH.name and
              all(record[k] is False for k in ('approved', 'applied', 'blenderChecked')), path)
        for name in ('filesSha256', 'candidateSHA256', 'filesSHA256'):
            for file, digest in record.get(name, {}).items():
                verify(path.parent/file, digest)
        for name in ('sourceSHA256', 'inputsSHA256', 'inputsSha256'):
            for file, digest in record.get(name, {}).items():
                src = ROOT/file
                if src.parent == ASSETS:
                    src = V26/src.name
                elif src in sources:
                    src = R1/'sources'/src.name
                verify(src, digest)


def site_meshes(path, ids):
    """Compare local accessor bytes, independent of GLB buffer order."""
    out = {}
    with path.open('rb') as f:
        magic, version, _, size, kind = struct.unpack('<4sIII4s', f.read(20))
        check((magic, version, kind) == (b'glTF', 2, b'JSON'), 'GLB header')
        glb = json.loads(f.read(size))
        _, kind = struct.unpack('<I4s', f.read(8))
        check(kind == b'BIN\0', 'binary chunk')
        start = f.tell()

        def data(index):
            item = glb['accessors'][index]
            view = glb['bufferViews'][item['bufferView']]
            check(not item.get('sparse') and not view.get('byteStride') and view['buffer'] == 0, index)
            width = {5123: 2, 5125: 4, 5126: 4}[item['componentType']]
            count = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}[item['type']]
            size = item['count'] * width * count
            f.seek(start + view.get('byteOffset', 0) + item.get('byteOffset', 0))
            blob = f.read(size)
            check(len(blob) == size, 'short accessor')
            return item['type'], item['componentType'], hashlib.sha256(blob).digest()

        for node in glb['nodes']:
            name = node['name']
            if name not in ids and node.get('extras', {}).get('buildingId') not in ids:
                continue
            check(name not in out, name)
            mesh = glb['meshes'][node.pop('mesh')]
            out[name] = node, [(p.get('mode', 4), glb['materials'][p['material']]['name'],
                                data(p['indices']), {k: data(a) for k, a in p['attributes'].items()})
                               for p in mesh['primitives']]
    return out


def compare_sites(keys, keep):
    old, current = (read(folder/'map.json')['buildings'] for folder in (V26, ASSETS))
    check(all(old[k] == current[k] for k in keys), 'target map row changed since v26')
    before, after = (site_meshes(folder/'Gwacheon.glb', keys) for folder in (V26, ASSETS))
    check(before == after and keys <= after.keys(), 'target GLB changed since v26')
    for name in keep:
        owner, layer, _ = name.rsplit('_', 2)
        extra = after[name][0]['extras']
        check(extra['buildingId'] == owner and extra['layer'] == layer, name)
    print('v26 → current, identical target rows', len(keys), 'nodes', len(after))


def check_row(key, row, old, site, address):
    for field in ('url', 'limits', 'view', 'scope', 'date', 'note', 'otherViews', 'sign'):
        check(field in row and (row[field] or field == 'sign'), f'{key}: {field}')
    gis = {**row.get('lot', {}), **row.get('gis', {})}
    check(address == site['address'] and gis.get('height', gis.get('heightM')) == site['height'], key)
    for field in ('register', 'groundM', 'floors'):
        check(gis[field] == site[field], f'{key}: {field}')
    for field in ('centroid', 'centroidEPSG5186'):
        check(field not in gis or gis[field] == site['centroid'], f'{key}: {field}')
    if key == 'B_472':
        check(not old['obstacles'] and len(row['obstacles']) == 1, key)
    else:
        check(old['obstacles'] == row['obstacles'], f'{key}: moved obstacles')
    check(len(row.get('obstacleKinds', row['obstacles'])) == len(row['obstacles']), key)
    review = row['reviewQueue']
    check(review['status'] == 'pending' and review['blenderChecked'] is False and review['check'], key)
    names = set()
    for name, anchor, eye, target, lens, light in review['views']:
        check(name not in names and re.fullmatch(r'[-_a-zA-Z0-9]+', name) and anchor in ('Ground', key)
              and 0 < lens < 300 and math.dist(eye, target) > .01
              and all(len(v) == 3 and all(map(math.isfinite, v)) for v in (eye, target, light)), name)
        names.add(name)
    check(names, key)
    return len(names)


def candidate_set(q):
    recipe = {**q['recipe'], 'sources': []}
    sources, trees, docs, keep = {}, [], {}, []
    entries = {e['id']: e for e in q['entries']}
    city = read(ASSETS/'map.json')
    check(city['origin'] == [198450, 534750] and city['crs'] == 'EPSG:5186', 'map origin')
    views = 0
    for old_module, old_doc, keys in q['recipe']['sources']:
        module = 'innosphere_details' if old_module == 'innosphere_front' else old_module
        doc = module.replace('_', '-')
        stem, = [s for s in PINS if Path(s).name == module]
        py = FIELD/(stem+'.py')
        evidence = py.parent/(doc+'-review.json')
        for dest, path, digest in zip((BLENDER/py.name, GIS/evidence.name), (py, evidence), PINS[stem]):
            verify(path, digest)
            check(dest not in sources and not dest.is_symlink(), str(dest))
            sources[dest] = path
        recipe['sources'].append([module, doc, keys])
        tree = ast.parse(py.read_text())
        trees.append(tree)
        for n in ast.walk(tree):
            if isinstance(n, ast.ImportFrom) and n.module != 'math':
                check(f'apps/blender/{n.module}.py' in q['inputs'], f'new dependency {n.module}')
        build, = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'build']
        check([a.arg for a in build.args.args] == ['obj', 'component', 'h', 'batches'], stem)
        literals = {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and
                    isinstance(n.value, str) and re.fullmatch(r'B_\d+', n.value)}
        if module == 'innosphere_details':
            check(any(isinstance(n, ast.ImportFrom) and n.module == old_module and
                      'KEY' in {a.name for a in n.names} for n in tree.body), module)
            literals.add('B_13192')
        for n in tree.body:
            if isinstance(n, ast.Assign) and any(getattr(t, 'id', None) == 'KEEP' for t in n.targets):
                keep.extend(ast.literal_eval(n.value))
        rows = read(evidence)
        prior = read(R1/'sources'/(old_doc+'-review.json'))
        check(set(keys) == set(rows) == set(prior) == literals and not docs.keys() & rows.keys(), stem)
        for key in keys:
            row, entry = rows[key], entries[key]
            check(entry['source'] == old_module, key)
            views += check_row(key, row, prior[key], city['buildings'][key], entry['address'])
            keep.extend(row.get('originalParts', []))
            docs[key] = row
        print(stem, *keys, *(h[:12] for h in PINS[stem]))
    expected = [k for _, _, ids in recipe['sources'] for k in ids]
    check(expected == list(docs) == list(entries) and len(expected) == len(set(expected)) == 11, 'IDs')
    check(set(FIELD.glob('*/*-review.json')) == {p for p in sources.values() if p.suffix == '.json'},
          'unassigned evidence file')
    check(keep == recipe['keep'] and len(keep) == len(set(keep)) == 8, 'keep names')
    check_team_hashes(sources)
    compare_sites(set(docs), keep)
    print('IDs', len(expected), 'keep', len(keep), 'camera proposals', views,
          'obstacles', sum(len(r['obstacles']) for r in docs.values()))
    return recipe, sources, trees, docs


def check_font(trees, docs):
    # Mirror the selector only. Never invoke draft_font.build or save a font.
    verify(BLENDER/'draft_font.py', '407cd78e50e1539bfd37ace8f7f3452fd71bca096c414ea2b4cc1f362d457e69')
    fonts = BLENDER/'fonts'
    info = read(fonts/'source.json')
    full = fonts/info['staticSource']
    verify(full, info['staticSHA256'])
    with TTFont(full) as source, TTFont(fonts/FONT.name) as base, \
            TTFont(R1/'sources'/FONT.name) as prior, TTFont(FONT) as used:
        cmap = source.getBestCmap()
        selected = set(base.getBestCmap())
        for row in docs.values():
            selected.update(map(ord, row['sign']))
        for tree in trees:
            for n in ast.walk(tree):
                if isinstance(n, ast.Constant) and isinstance(n.value, str) and len(n.value) < 55:
                    selected.update(ord(c) for c in n.value if ord(c) in cmap and not c.isspace())
        if selected.intersection(map(ord, '<>')):
            selected.update(map(ord, '<>'))
        old, live = set(prior.getBestCmap()), set(used.getBestCmap())
        check(old <= selected <= cmap.keys(), 'candidate glyphs unavailable')
        check(live in (old, selected), 'unexpected batch font')
        for font in (base, prior, used):
            glyphs = font['glyf']
            for cp, name in font.getBestCmap().items():
                check(glyphs[name].getCoordinates(glyphs)[0] ==
                      source['glyf'][cmap[cp]].getCoordinates(source['glyf'])[0], f'outline: {chr(cp)}')
        print('glyphs', len(old), '→', len(selected), 'new', ''.join(map(chr, sorted(selected-old))),
              'live', len(live), 'font', sha(FONT))
        return live == selected


def main(strict):
    sha.cache_clear()
    q = r1_archive()
    recipe, sources, trees, docs = candidate_set(q)
    pins = {str(p.relative_to(ROOT)) for p in (*sources, FONT)}
    queues = sorted(QUEUE.rglob('queue.json'))
    for manifest in queues:
        other = read(manifest)
        if other['batch'] != BATCH.name:
            conflicts = pins.intersection(other['inputs'])
            check(not conflicts, f'also pinned by {manifest}: {sorted(conflicts)}')
    print('manifests', len(queues), 'destination paths', len(pins), 'other-batch conflicts 0')
    batches = read(QUEUE/'batches.json')
    live = batches[BATCH.name]
    check(live in (q['recipe'], recipe), 'unexpected live recipe')
    ids = [k for b in batches.values() for _, _, keys in b['sources'] for k in keys]
    check(len(ids) == len(set(ids)), 'duplicate batch ID')
    for path, digest in q['inputs'].items():
        src = ROOT/path
        if src.suffix in ('.py', '.json') and src not in sources:
            verify(src, digest)
    installed = 0
    for dest, candidate in sources.items():
        before = q['inputs'].get(str(dest.relative_to(ROOT)))
        if dest.exists() and sha(dest) == sha(candidate):
            installed += 1
        else:
            check((not dest.exists() and before is None) or
                  (dest.is_file() and sha(dest) == before), f'unknown live input: {dest}')
    font_ready = check_font(trees, docs)
    if not font_ready:
        verify(FONT, q['inputs'][str(FONT.relative_to(ROOT))])
    ready = installed == len(sources) and live == recipe and font_ready
    print(f'live files {installed}/{len(sources)}, recipe {"candidate" if live == recipe else "r1"}, '
          f'source + font ready: {ready}')
    check(not strict or ready, 'candidate modules, evidence, recipe or batch font not yet staged')
    print('Source checks passed. Blender, review decisions and navigation not tested.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--require-ready', action='store_true', help='also require staged sources, recipe and font')
    try:
        main(parser.parse_args().require_ready)
    except (ValueError, OSError) as error:
        parser.exit(1, f'check_sources: {error}\n')
