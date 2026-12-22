"""Read-only avenue r1 / r2 array comparison against the preserved v27 map.

Run with packages/gis/.venv/bin/python -B. Default requires complete r2.
--r1-only checks the baseline. No Blender, font generation or scene execution.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import sys

import numpy as np

FIELD = Path(__file__).resolve().parent
BATCH, QUEUE, BLENDER = FIELD.parents[:3]
GIS = BLENDER.parents[1]/'packages/gis'
BASE, R1, R2 = (BATCH / n for n in ('baseline', 'r1', 'r2'))
sys.path.insert(0, str(GIS))
from test_gail_frontages import mesh_reader, raw_meshes, positions_match
from test_studies import gis_snapshot, load, scene, verify_city

MANIFEST = 'e6ad45a6b271baab40774f8673456061ad67c4388f43490c9d8391cd889a0d9e'
SECOND = 'db24a5f7a984c40837756d17db89ce00be2c5f9971252ee86af5d94ce88ba435'
GLB = '6f184e5847198e7278c0681abe246e0699201c7f302f6357379592e9bf1bd55f'
OLD = {
    'B_13192': 'Blue Graphite Navy Teal', 'B_13611': 'Frame', 'B_472': '',
    'B_14192': 'Frame', 'B_423': 'Frame Obsidian', 'B_447': 'Blue Navy PearlWhite',
    'B_7726': 'Frame', 'B_471': '', 'B_12891': '', 'B_13032': '',
    'B_3113': 'Alu Brass Frame',
}
NEW = {'B_472': 'Obsidian Frame', 'B_12891': 'Frame Green Obsidian', 'B_13032': 'Graphite'}
MOVED = 'B_447_Sign_PearlWhite'
LAYERS = {'Facade', 'Trim', 'Glazing', 'Detail'}

# Directed public ring segments and label envelopes from the candidate modules.
# Each tuple is (text, centre along wall, height, depth, max width, max height).
FRONT = ((53.077,-184.493), (57.422,-176.352))
WING = ((45.869,-183.963), (49.024,-185.646))
GABLE = ((55.226,-175.180), (56.506,-172.782))
C = np.linalg.norm(np.subtract(*WING))/2


def opera(edge, left, z, depth, w, height):
    return [(edge, [('OPERA', left+.397*w, z+.55*height, depth, .794*w, height),
                    ('MUSEUM', left+.5*w, z-.55*height, depth, w, height)])]


LABELS = {
    'B_472_Sign_Frame': opera(((-259.385,447.065), (-261.248,458.911)), .795, 7.206, .162, 1.222, .192),
    'B_472_Sign_Obsidian': opera(((-272.914,445.13), (-259.385,447.065)), 1.586, 8.222, .066, 2.256, .306),
    'B_12891_Sign_Frame': [
        (FRONT, [('샌드로그', 4.018, 1.112, .161, .421, .087),
                 ('SANDLOG', 6.916, 1.618, .155, 1.536, .234),
                 ('SANDWICH / SALAD / COFFEE', 6.916, 1.376, .151, 1.958, .103)]),
        (GABLE, [('75', np.linalg.norm(np.subtract(*GABLE))-.22, 1.421, .211, .263, .126)]),
        (WING, [('샌드로그', .978, 1.057, .161, .392, .086)])],
    'B_12891_Sign_Obsidian': [(FRONT, [('샌드로그', np.linalg.norm(np.subtract(*FRONT))-.821,
                                        2.482, 1.204, .865, .161)])],
    'B_12891_Sign_Green': [(WING, [('SAND.LOG', C-.466, 2.783, .676, 1.866, .326),
                                  ('SANDWICH', C+.91, 2.873, .671, .827, .124),
                                  ('COFFEE', C+.814, 2.692, .671, .635, .124)])],
    'B_13032_Sign_Graphite': [(((69.267,-179.794), (63.578,-190.497)),
                             [('74', .303, 1.042, .219, .222, .154)])],
}


def sign_slots(name, pair, center):
    """Check distinct sign envelopes and vertex ownership. This cannot read text."""
    points = vertices(pair).astype(float)
    points[:, :2] += center
    hit = np.zeros(len(points), dtype=int)
    for (a, b), slots in LABELS[name]:
        u = np.subtract(b, a)
        u /= np.linalg.norm(u)
        local = np.c_[(points[:, :2]-a) @ u, points[:, 2],
                      (points[:, :2]-a) @ [u[1], -u[0]]]
        for text, x, z, depth, w, h in slots:
            relative = local - [x, z, depth]
            inside = np.all(abs(relative) < [w/2+.002, h/2+.002, .02], axis=1)
            selected = relative[inside]
            assert len(selected) and max(np.ptp(selected[:, :2], axis=0) / [w, h]) > .95, (name, text)
            assert abs(selected.min(0)+selected.max(0)).max() < .004, (name, text, 'label centre')
            hit += inside
    assert np.all(hit == 1), (name, 'vertices outside a sign slot')


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def canonical(label):
    return re.sub(r'\.\d{3}$', '', label)


def owner(label):
    match = re.match(r'^(B_\d+)(?:_|$)', label)
    return match[1] if match else None


def digest(data):
    return hashlib.sha256(data).digest()


def district(folder):
    """Stream 5.02 blocks and retain only target arrays, plus background digests."""
    targets = {k: {} for k in OLD}
    bg, texts, active = {}, {}, None
    with subprocess.Popen(['zstd', '-dqc', folder/'district.blend'], stdout=subprocess.PIPE) as proc:
        f = proc.stdout
        assert f.read(17) == b'BLENDER17-01v0502'
        while header := f.read(32):
            kind, _, addr, size, _ = struct.unpack('<4sIQQQ', header)
            buf = f.read(size)
            assert len(buf) == size
            if kind != b'DATA':
                active = None
                if kind in (b'ME\0\0', b'TX\0\0'):
                    active = buf[40:160].split(b'\0', 1)[0].decode()
                continue
            if not active:
                continue
            if active.startswith('TX'):
                if buf.startswith(b'{'):
                    texts[active[2:]] = json.loads(buf.rstrip(b'\0'))
                continue
            if buf not in (b'position\0', b'.corner_vert\0'):
                continue
            name = canonical(active[2:])
            key = owner(name)
            channel = int(buf.startswith(b'.'))
            _, _, ptr, length, _ = struct.unpack('<4sIQQQ', f.read(32))
            array = f.read(length)
            _, _, _, n, _ = struct.unpack('<4sIQQQ', f.read(32))
            meta = f.read(n)
            assert struct.unpack_from('<Q', meta)[0] == ptr
            assert struct.unpack_from('<I', meta, 16)[0] * (4 if channel else 12) == len(array)
            local = key in targets and not name.startswith((f'{key}_Equipment_', f'{key}_Entry_'))
            table = targets[key] if local else bg
            pair = table.setdefault(name, [None, None])
            assert pair[channel] is None, name
            pair[channel] = array if local else digest(array)
        assert proc.wait() == 0
    assert all(None not in pair for pair in bg.values())
    print(folder.name, 'background', len(bg), 'individual parts', sum(map(len, targets.values())))
    return bg, texts, targets


def vertices(pair):
    return np.frombuffer(pair[0], '<f4').reshape(-1, 3)


def individual(folder, key, parts, center):
    raw = raw_meshes(folder, key)
    arrays = {canonical(n): pair for n, pair in raw.items()}
    assert len(arrays) == len(raw) and arrays.keys() == parts.keys(), (key, arrays.keys() ^ parts.keys())
    for name, pair in arrays.items():
        assert owner(name) == key, name
        p, q = vertices(pair), vertices(parts[name])
        indices = np.frombuffer(pair[1], '<i4')
        assert np.isfinite(p).all() and len(indices) >= 3 and 0 <= indices.min() <= indices.max() < len(p), name
        assert pair[1] == parts[name][1] and p.shape == q.shape, (name, 'district corners')
        offset = np.r_[center, 0.] if name != key else np.zeros(3)
        assert np.max(abs(p.astype(float) + offset - q)) < .0002, (name, 'district position')
    return arrays


def fixed(glb, row, key, arrays, keep, districts, baseline):
    center = np.array(row['centroid']) - [198450, 534750]
    base = row['groundM'] - 55
    nodes = {n['name']: n for n in [glb.nodes[key], *glb.parts[key]]}
    def required(n):
        return n == key or n in keep or n.split('_')[2] not in LAYERS | {'Sign', 'Entry', 'Equipment'}
    names = {n for n in nodes if required(n)}
    assert names == {n for n in arrays if required(n)}, (key, 'fixed component set')
    assert {key, key+'_Foundation_Stone'} <= names
    assert all(n in names for n in keep if owner(n) == key)
    # The shipped individual file keeps world-XY child buffers like district.blend,
    # whereas draft_queue recentres its own individual copies at the GIS origin.
    path, = (BASE/'individual/buildings').glob(key+' *.blend')
    assert sha(path) == baseline[path.relative_to(BASE).as_posix()], path
    raw = mesh_reader()({'id': key, 'individualFile': str(path)})
    public = {canonical(n): m for n, m in raw.items()}
    assert len(public) == len(raw) and names == {n for n in public if required(n)}, key
    for name in names:
        for district_parts in districts:
            assert tuple(district_parts[key][name]) == public[name], (name, 'v27 fixed arrays')
        xyz = vertices(arrays[name])[np.unique(np.frombuffer(arrays[name][1], '<i4'))].astype(float)
        xyz[:, :2] += center
        exported = np.concatenate([t.reshape(-1, 3) for _, t in glb.triangles(nodes[name], base)])
        positions_match(name, xyz, exported)
    return len(names)


def compare(key, old, new, keep, center):
    changed = {n for n in old.keys() | new.keys() if old.get(n) != new.get(n)}
    signs = {n for n in changed if n.startswith(key+'_Sign_')}
    expected = {key+'_Sign_'+m for m in NEW.get(key, '').split()}
    if key == 'B_447':
        expected.add(MOVED)
        delta = load(FIELD/'streets/numeric.json')[key]['moved'][0]['delta']
        p, q = vertices(old[MOVED]).astype(float), vertices(new[MOVED]).astype(float)
        assert old[MOVED][1] == new[MOVED][1] and p.shape == q.shape
        assert np.allclose(q-p, delta, atol=.0001, rtol=0), '8 sign geometry or displacement'
    assert signs == expected and not signs - new.keys(), (key, 'sign changes', signs ^ expected)
    for name in signs - {MOVED}:
        sign_slots(name, new[name], center)
    assert not changed & keep, (key, 'keep', changed & keep)
    rest = changed - signs
    unexpected = {n for n in rest if n == key or n.split('_')[2] not in LAYERS}
    assert rest and not unexpected, (key, 'missing edit or unrelated parts', unexpected)
    return len(rest), len(signs)


def queue(folder, baseline):
    manifest = folder/'queue.json'
    assert sha(manifest) == (MANIFEST if folder == R1 else SECOND), manifest
    q = load(manifest)
    assert q['batch'] == BATCH.name and [r['id'] for r in q['entries']] == list(OLD)
    assert [k for _, _, keys in q['recipe']['sources'] for k in keys] == list(OLD)
    assert {p.stem for p in folder.glob('B_*.blend')} == set(OLD)
    assert sha(folder/'district.blend') == q['districtSHA256']
    for record in q['entries']:
        assert record['file'] == record['id'] + '.blend'
        assert sha(folder/record['file']) == record['sha256']
    for path, expected in q['inputs'].items():
        src = Path(path)
        if src.suffix in ('.py', '.ttf') or src.parent.name == 'gis':
            assert sha(folder/'sources'/src.name) == expected, path
        elif src.parent.name == 'generated':
            assert baseline['generated/'+src.name] == expected, path
        elif folder == R2:
            assert baseline[src.name] == expected, path
    if folder == R2:
        assert q['recipe'] == load(QUEUE/'batches.json')[BATCH.name]
        for module, doc, ids in q['recipe']['sources']:
            for name in (module+'.py', doc+'-review.json'):
                candidate, = FIELD.glob('*/'+name)
                assert sha(folder/'sources'/name) == sha(candidate), name
            assert set(load(folder/'sources'/(doc+'-review.json'))) == set(ids)
    return q


def run(r1_only):
    assert __debug__, 'run without -O'
    baseline = load(BASE/'sha256.json')
    assert baseline['Gwacheon.glb'] == GLB
    for name in ('Gwacheon.glb', 'map.json', 'Gwacheon-Real.blend',
                 'generated/map.json', 'generated/terrain.json', 'generated/meshes.json'):
        assert sha(BASE/name) == baseline[name], name
    before = queue(R1, baseline)
    keep = set(before['recipe']['keep'])
    assert len(keep) == 8
    previous, docs, parts = district(R1)
    districts = [parts]
    if not r1_only:
        after = queue(R2, baseline)
        assert before['recipe']['keep'] == after['recipe']['keep']
        current, revised, updated = district(R2)
        districts.append(updated)
        diff = [n for n in previous.keys() | current.keys() if previous.get(n) != current.get(n)]
        assert not diff, ('background array change', len(diff), diff[:12])
        for name in docs:
            if name != 'map.json':
                assert docs[name] == revised[name], name
        a, b = docs['map.json'], revised['map.json']
        assert {k: v for k, v in a.items() if k != 'buildings'} == {k: v for k,v in b.items() if k != 'buildings'}
        assert a['buildings'].keys() == b['buildings'].keys()
        for key, row in a['buildings'].items():
            other = b['buildings'][key]
            changed = {k for k in row.keys() | other.keys() if row.get(k) != other.get(k)}
            assert changed <= ({'observed', 'architectureReview'} if key in OLD else set()), (key, changed)
    city = load(BASE/'map.json')
    with (GIS/'source/register.csv').open(encoding='utf-8-sig') as f:
        titles = {row['id']: row for row in csv.DictReader(f)}
    total = 0
    with scene(BASE) as glb:
        assert len(verify_city(glb, city, *gis_snapshot(BASE/'generated'))) == 435
        for key, labels in OLD.items():
            row = city['buildings'][key]
            title = titles[row['register']]
            assert float(title['height']) == row['height'] and int(title['floors']) == row['floors']
            for field in ('centroid', 'register', 'address', 'height', 'floors', 'groundM'):
                assert row[field] == docs['map.json']['buildings'][key][field], (key, field)
            center = np.array(row['centroid']) - [198450,534750]
            old = individual(R1, key, parts[key], center)
            assert {n for n in old if '_Sign_' in n} == {key+'_Sign_'+m for m in labels.split()}, key
            count = fixed(glb, row, key, old, keep, districts, baseline)
            total += count
            report = ('r1-only',)
            if not r1_only:
                new = individual(R2, key, updated[key], center)
                report = compare(key, old, new, keep, center)
            print(key, 'fixed', count, 'r1 parts', len(old), 'changed facade/sign groups', report)
    print('v27 GIS/GLB 435, targets 11, fixed groups', total, 'keep 8,',
          'baseline only' if r1_only else 'r2 arrays checked', '— no visual approval')
    if not r1_only:
        print('New sign groups', len(LABELS), 'label slots',
              sum(len(slots) for group in LABELS.values() for _, slots in group),
              'moved address number', MOVED)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--r1-only', action='store_true')
    run(p.parse_args().r1_only)
