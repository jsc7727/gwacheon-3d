"""Read-only source check for 20261216-nagil and 20261216-nagil-east.

The default audits both candidate sets. --revision r1 checks frozen originals.
--require-ready includes live source installation. --require-copies adds r2.
The v27 study data always come from the avenue baseline, never the live GLB.
"""
import argparse
import ast
import csv
import importlib.util
import math
from pathlib import Path
import re
import struct
import sys


FIELD = Path(__file__).resolve().parent
QUEUE, BLENDER = FIELD.parents[1:3]
ROOT = BLENDER.parents[1]
GIS = ROOT/'packages/gis'
V27 = QUEUE/'20261216-avenue/baseline'
V27_SHA = '20ccbf618b5c61f34e3806d557521028ed929b70e608dcd0a82fbed310a132b9'
FIRST = {
    'nagil': '63bc475c731e7303bbd8fead5c35edf0811aaef5303bd70a4ff8c482f5c27fbd',
    'nagil-east': '51c2e7ccea492a37144d1f1e6f886530a039b522bc6114bb3b37a6796573e4d4',
}
OLD = 'nagil_parkview'
DETAIL = 'nagil_parkview_details'
# Frozen field module stem, Python and evidence hashes. The field filename
# for Parkview remains the original name. Only its installation name changes.
PINS = {
    'nagil_gables': ('gables',
        '2e7517cc81481e3ae9d5e53eb7c5439185fbbba33108a140bff0999d1146f1de',
        '484565f193eba2dc7c33e2c2529f1d4c35365ade9378ccd05df6cf2b55ac3422'),
    'nagil_may': ('may',
        '31cad2308a0d09f99f35d1c553f3ff2c31495ab10cd44068fa8d1ab53005981a',
        '6efc965e9e998a9bc9e349fa2c3ef3b7a2bc3ef53c9b52efd965c61b44e574fd'),
    'nagil_mokha': ('mokha',
        'cd276cbf284a1139c79969c7eebe17a90e6ce5e13ef10db0ee0eeb09ee0edd27',
        'd6bb5828e5855a049e96c2801afbee1b5ee365724724f7ca0e96f1505f0b9bdf'),
    'nagil_parkview': ('park',
        '21276aaeb7671b33fbc5823a5730b660e9a3f03648fde4a6c5ccb8a35e2f6ad5',
        '7d8ffff152905ddbecb6d2ff782e255c1afcaa4bb8c7e6e7dcfd16bab64518cc'),
    'gail_ten': ('ten',
        'e755e3e0823fcae4b0f8a1813e44c37bd39a8a28a7ae93498f31dfc42ccbc4cf',
        '06cb3ae9c399ffc5119c116d3e573ca5eda7d81e4eb825f9e3c179ced335debe'),
    'nagil_daon': ('daon',
        'e600833a47f271b95524e78a997bb254a37bcf0f31102b7c11c062daf9888dae',
        '3753d809488838bc9c0e6a63acf298a9c2f87fe092e5a8916668d38962353320'),
    'nagil_grid': ('grid',
        'ac6b92836c671f7202467632ddf21d9414225f4a51258385314cf8e92f1002b8',
        'a5c26e65c4e25a5c313774a216e7259434045200b87f16696d3ea7f481ffafdb'),
    'nagil_summit': ('summit',
        '8dd40f0826c1e10257de0bf006c79c2bd3ff923d13f8e55f665adea209d4e6ba',
        '7ebb14afdc40d4c528ae410fa2d87bca9402aa1d2348f4c91eb164d72d1e0a57'),
}


def utility(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# Reuse the exact no-write selector and binary readers. No candidate module
# or editor logic is imported. Only Python syntax and literal values are read.
tools = utility('avenue_sources', QUEUE/'20261216-avenue/field/check_sources.py')
mesh_arrays = utility('lanes_arrays', BLENDER/'studies/real/lanes-review/rebuild.py').mesh_arrays
read, sha, verify, check = tools.read, tools.sha, tools.verify, tools.check


def root(short):
    return QUEUE/('20261216-'+short)


def locked_input(name, h, folder):
    path = ROOT/name
    if path.suffix == '.blend':
        matches = (QUEUE/'baselines'/h/path.name, folder.parent/'baseline'/path.name, path)
        check(any(f.is_file() and sha(f) == h for f in matches), f'missing parent {name} {h}')
    elif path.parent.name == 'generated':
        verify(V27/'generated'/path.name, h)
    else:
        verify(folder/'sources'/path.name, h)


def frozen(folder, recipe=None):
    manifest = folder/'queue.json'
    info = read(manifest)
    check(info['batch'] == folder.parent.name and not info['recipe']['bankGrowth'], manifest)
    if recipe is not None:
        check(info['recipe'] == recipe, f'{folder.name}: wrong recipe')
    ids = [k for _, _, keys in info['recipe']['sources'] for k in keys]
    check([item['id'] for item in info['entries']] == ids and len(ids) == len(set(ids)), manifest)
    check({p.stem for p in folder.glob('B_*.blend')} == set(ids), folder)
    verify(folder/'district.blend', info['districtSHA256'])
    for path, h in info['inputs'].items():
        locked_input(path, h, folder)
    for item in info['entries']:
        check(item['file'] == item['id']+'.blend' and item['status'] == 'pending', item['id'])
        verify(folder/item['file'], item['sha256'])
    for module, stem, keys in info['recipe']['sources']:
        docs = read(folder/'sources'/(stem+'-review.json'))
        check(set(docs) == set(keys), stem)
        for item in info['entries']:
            if item['id'] in keys:
                check(item['source'] == module and item['limits'] == docs[item['id']]['limits'], item['id'])
    return info


def evidence_hashes(folder, team):
    path = team/'evidence.json'
    if not path.exists():
        return
    info = read(path)
    check(info['batch'] == folder.name and not any(info[k] for k in ('approved','applied','blenderChecked')), path)
    for name, h in info.get('candidateSHA256', {}).items():
        verify(team/name, h)
    for name, h in info.get('inputs', info.get('sourceSHA256', {})).items():
        source = ROOT/name
        if name.startswith('r1/'):
            source = folder/name
        elif source.parent == ROOT/'packages/assets':
            source = V27/source.name
        elif source.parent == GIS/'generated':
            source = V27/'generated'/source.name
        verify(source, h)


def assembly(path, key):
    raw = mesh_arrays({'individualFile': str(path), 'id': key})
    clean = {re.sub(r'\.\d{3}$','',name): data for name,data in raw.items()}
    check(key in clean and len(clean) == len(raw), path)
    check(all(n == key or n.startswith(key+'_') for n in clean), path)
    return clean


def check_kept(folder, spec, rows, glb, ref, finished):
    keep = spec['keep']
    check(len(keep) == len(set(keep)), 'duplicate keep name')
    for k in {n.rsplit('_',2)[0] for n in keep}:
        path, = (V27/'individual/buildings').glob(k+' *.blend')
        verify(path, ref[path.relative_to(V27).as_posix()])
        public = assembly(path, k)
        first = assembly(folder/'r1'/(k+'.blend'), k)
        second = assembly(folder/'r2'/(k+'.blend'), k) if finished else None
        dx,dy = rows[k]['centroid']
        center = (dx-198450, dy-534750, 0.)
        for name in (n for n in keep if n.startswith(k+'_')):
            owner,layer,_ = name.rsplit('_',2)
            extra = glb[name][0]['extras']
            check(extra['buildingId'] == owner == k and extra['layer'] == layer, name)
            check(public[name][1] == first[name][1], f'{name}: face indices changed')
            # Published individual child meshes are in ENU, isolated drafts
            # were recentered on the cadastral centroid. Account for float32.
            a,b = (struct.iter_unpack('<fff', m[name][0]) for m in (public,first))
            err = max(abs(x-y-d) for p,q in zip(a,b,strict=True) for x,y,d in zip(p,q,center))
            check(err < .0002, f'{name}: v27 vs r1 offset {err}')
            if second is not None:
                check(first[name] == second[name], f'{name}: r2 keep changed')


def check_revision(folder, original, saved, sources, docs):
    """Guard shared inputs across both production orders, independent of v27's master."""
    old, new = original['inputs'], saved['inputs']
    editable = {str(p.relative_to(ROOT)) for p in sources}
    legacy = f'apps/blender/{OLD}.py'
    required = (old.keys() | editable) - ({legacy} if folder.name == '20261216-nagil' else set())
    check(required <= new.keys() <= old.keys() | editable, f'{folder.name}: unexpected input inventory')
    for path in new.keys() - editable - {'apps/blender/Gwacheon-Real.blend'}:
        check(old[path] == new[path], f'{folder.name}: changed shared input {path}')
    for path, candidate in sources.items():
        check(new[str(path.relative_to(ROOT))] == sha(candidate), f'unexpected r2 source {path.name}')
    for key in docs:
        a, b = (assembly(folder/rev/(key+'.blend'), key) for rev in ('r1','r2'))
        changed = {n for n in a.keys() | b.keys() if a.get(n) != b.get(n)}
        check(changed and key+'_Foundation_Stone' in a and key+'_Foundation_Stone' not in changed,
              f'{key}: missing edit or changed plinth')
        # May's two estimated ridges retain the same municipal bottom ring.
        # All other production candidates keep their own previous upper mass.
        if key == 'B_12254':
            def ring(m):
                return sorted((x,y) for x,y,z in struct.iter_unpack('<fff',m[key][0]) if abs(z)<.001)
            check(ring(a) == ring(b) and len(ring(a)) == 8, f'{key}: shifted footprint')
        else:
            check(key not in changed and not any(n.startswith(key+'_Roof_') for n in changed),
                  f'{key}: unexpected body or roof change')
        if key == 'B_12914':
            name = key+'_Sign_Frame'
            delta = docs[key]['plateCorrection']['deltaENU']
            check(a[name][1] == b[name][1], f'{name}: address glyph corners')
            old_xyz, new_xyz = (struct.iter_unpack('<fff', m[name][0]) for m in (a,b))
            err = max(abs(y-x-d) for p,q in zip(old_xyz,new_xyz,strict=True) for x,y,d in zip(p,q,delta))
            check(err < .0002, f'{name}: wrong address plate displacement {err}')


def check_row(k, doc, old, row, titles):
    required = ('view','scope','url','limits','date','note','otherViews','sign','gis','reviewQueue')
    check(all(f in doc and (doc[f] or f == 'sign') for f in required), f'{k}: missing field')
    gis = doc['gis']
    for field in ('floors','height','register','groundM'):
        check(gis[field] == row[field], (k, field))
    for field, val in [('address',row['address']), ('centroid', row['centroid']),
                       ('origin', [198450,534750]), ('crs','EPSG:5186')]:
        check(gis.get(field,val) == val, (k, field))
    title = titles[row['register']]
    check(float(title['height']) == row['height'] and int(title['floors']) == row['floors'], k)
    check(doc.get('viewStart') == old.get('viewStart'), f'{k}: unexpected start')
    rings = doc.get('obstacles', [])
    check(rings == old.get('obstacles', []) and len(doc.get('obstacleKinds',rings)) == len(rings),
          f'{k}: obstacle change requires review')
    for ring in rings:
        area = .5*abs(sum(x*y1-x1*y for (x,y),(x1,y1) in zip(ring,ring[1:]+ring[:1])))
        check(math.isfinite(area) and area > .01, f'{k}: invalid obstacle')
    review = doc['reviewQueue']
    check(review['status'] == 'pending' and review['blenderChecked'] is False and review['check'], k)
    views = set()
    for name,anchor,eye,target,lens,light in review['views']:
        check(name not in views and re.fullmatch(r'[a-zA-Z0-9_-]+',name) and anchor in (k,'Ground')
              and 0 < lens < 300 and math.dist(eye,target) > .01
              and all(len(v)==3 and all(map(math.isfinite,v)) for v in (eye,target,light)), (k,name))
        views.add(name)
    check(views, k)
    return len(views),len(rings)


def module_check(py, keys, manifest):
    tree = ast.parse(py.read_text(), filename=str(py))
    fn, = [n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name == 'build']
    check([n.arg for n in fn.args.args] == ['obj','component','h','batches'], py)
    ids = {v.value for v in ast.walk(tree) if isinstance(v,ast.Constant)
           and isinstance(v.value,str) and re.fullmatch(r'B_\d+',v.value)}
    check(ids == set(keys), f'{py.name}: code IDs {ids} vs {keys}')
    for n in ast.walk(tree):
        if not isinstance(n, ast.ImportFrom) or n.module in sys.stdlib_module_names:
            continue
        dep = 'apps/blender/'+n.module+'.py'
        check(dep in manifest['inputs'], f'{py.name}: new dependency {dep}')
        verify(ROOT/dep, manifest['inputs'][dep])
    if py.stem == 'nagil_summit':
        check(any(isinstance(n,ast.ImportFrom) and n.module == OLD and
                  'glass_guard' in {a.name for a in n.names} for n in ast.walk(tree)), 'lost Parkview import')
    return tree


def inspect(short, args, catalog, manifests, rows, titles, glb, ref):
    folder = root(short)
    first = folder/'r1'
    verify(first/'queue.json', FIRST[short])
    original = frozen(first)
    for e in original['entries']:
        check(e['address'] == rows[e['id']]['address'], e['id'])
    recipe = original['recipe']
    is_r2 = args.revision == 'r2'
    proposal = {**recipe, 'sources': []}
    sources, trees, docs, keep = {}, [], {}, []
    views = obstacles = 0
    for module,stem,keys in recipe['sources']:
        name = DETAIL if module == OLD and is_r2 else module
        proposal['sources'].append([name,stem,keys])
        file = stem+'-review.json'
        historic = read(first/'sources'/file)
        py, evidence = first/'sources'/(module+'.py'), first/'sources'/file
        if is_r2:
            team, code_sha, evidence_sha = PINS[module]
            directory = folder/'field'/team
            py, evidence = directory/py.name, directory/file
            verify(py,code_sha)
            verify(evidence,evidence_sha)
            evidence_hashes(folder,directory)
            for target, candidate in ((BLENDER/(name+'.py'),py),(GIS/file,evidence)):
                check(not target.is_symlink() and target not in sources, target)
                sources[target] = candidate
        records = read(evidence)
        check(set(keys)==set(records)==set(historic) and not docs.keys() & records.keys(), stem)
        trees.append(module_check(py,keys,original))
        for key in keys:
            row = records[key]
            if is_r2:
                check(row != historic[key], f'{key}: r1-only evidence')
            n,o = check_row(key,row,historic[key],rows[key],titles)
            views += n
            obstacles += o
            keep.extend(row.get('keep',row.get('preservedMeshes',[])))
        docs.update(records)
        print(' ',name, *keys, sha(py)[:12], sha(evidence)[:12])
    check(sorted(keep) == sorted(recipe['keep']), f'{short}: keep mismatch')
    check(len(docs) == (10 if short == 'nagil' else 6), short)
    if is_r2:
        check(set(folder.glob('field/*/*-review.json')) == {p for p in sources.values() if p.suffix=='.json'},
              f'{short}: unexpected evidence file')
    font = folder/'GwacheonSigns.ttf'
    pins = {str(p.relative_to(ROOT)) for p in (*sources,font)}
    for path, record in manifests.items():
        if record['batch'] != folder.name:
            conflict = pins.intersection(record['inputs'])
            check(not conflict, f'also pinned by {path}: {sorted(conflict)}')
    tools.R1, tools.FONT = first,font
    font_ok = tools.check_font(trees, docs)
    # Current recipes retain all r1 code points. Require exact original bytes.
    verify(font,sha(first/'sources'/font.name))
    installed = 0
    for target, candidate in sources.items():
        rel = str(target.relative_to(ROOT))
        if target.is_file() and sha(target) == sha(candidate):
            installed += 1
        elif rel in original['inputs']:
            verify(target,original['inputs'][rel])
        else:
            check(not target.exists(), f'unknown destination {rel}')
    live = catalog[folder.name]
    finished = is_r2 and (folder/'r2/queue.json').is_file()
    check_kept(folder,recipe,rows,glb,ref,finished)
    print(short, args.revision, 'IDs',len(docs),'keep',len(keep),'views',views,
          'obstacles',obstacles,'other batch path conflicts 0')
    if not is_r2:
        return
    check(live in (recipe, proposal), f'{short}: unexpected live recipe')
    ready = live == proposal and installed == len(sources) and font_ok
    print(' live sources',f'{installed}/{len(sources)}','ready',ready, 'r2 manifest', finished)
    if finished:
        saved = frozen(folder/'r2',proposal)
        check_revision(folder,original,saved,sources,docs)
        print(' r2',sha(folder/'r2/queue.json'),'master',saved['inputs']['apps/blender/Gwacheon-Real.blend'])
    if args.require_ready or args.require_copies or finished:
        check(ready, f'{short}: source installation incomplete')
    if args.require_copies:
        check(finished, f'{short}: r2 not saved yet')


def main(args):
    sha.cache_clear()
    catalog = read(QUEUE/'batches.json')
    ids = [k for spec in catalog.values() for _,_,keys in spec['sources'] for k in keys]
    check(len(ids)==len(set(ids)), 'duplicate ID in batches.json')
    manifests = {p:read(p) for p in sorted(QUEUE.rglob('queue.json'))}
    print('queue manifests',len(manifests))
    # Always guard the original helper, even when only one batch is requested.
    for short,h in FIRST.items():
        first = root(short)/'r1'
        verify(first/'queue.json',h)
        expected = read(first/'queue.json')['inputs']['apps/blender/'+OLD+'.py']
        verify(BLENDER/(OLD+'.py'), expected)
    print('protected Summit import', OLD, '→ glass_guard, candidate →',DETAIL)
    verify(V27/'sha256.json',V27_SHA)
    ref = read(V27/'sha256.json')
    for name in ('map.json','Gwacheon.glb'):
        verify(V27/name,ref[name])
    with (GIS/'source/register.csv').open(encoding='utf-8-sig') as f:
        titles = {r['id']:r for r in csv.DictReader(f)}
    targets = {e['id'] for name in FIRST for e in read(root(name)/'r1/queue.json')['entries']}
    check(len(targets) == 16, 'missing or duplicate study assignment')
    city = read(V27/'map.json')
    check(city['origin'] == [198450,534750] and city['crs'] == 'EPSG:5186', 'v27 coordinate system')
    rows = city['buildings']
    glb = tools.site_meshes(V27/'Gwacheon.glb',targets)
    check(targets <= glb.keys(), 'missing v27 body')
    if args.compare_assets:
        now = read(args.compare_assets/'map.json')['buildings']
        check(all(now[k]==rows[k] for k in targets), '16 target map records changed since v27')
        check(glb == tools.site_meshes(args.compare_assets/'Gwacheon.glb',targets), 'target GLB changed since v27')
        print('v27 vs',args.compare_assets, 'equal target nodes',len(glb))
    for short in FIRST:
        if args.batch in ('all',short):
            inspect(short,args,catalog,manifests,rows,titles,glb,ref)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--batch',choices=('all',*FIRST),default='all')
    parser.add_argument('--revision',choices=('r1','r2'), default='r2')
    parser.add_argument('--require-ready',action='store_true')
    parser.add_argument('--require-copies',action='store_true')
    parser.add_argument('--compare-assets',type=Path,metavar='DIR')
    args = parser.parse_args()
    if args.revision=='r1' and (args.require_ready or args.require_copies):
        parser.error('Live installation checks apply to r2 candidates only.')
    try:
        main(args)
    except (ValueError, OSError, KeyError) as e:
        parser.exit(1,f'check_sources: {e}\n')
