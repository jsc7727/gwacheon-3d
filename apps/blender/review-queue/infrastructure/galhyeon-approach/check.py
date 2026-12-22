"""Offline verification for the archived, unapproved Galhyeon approach study.

Use --inspect while preparing images. --seal exclusively creates r1/bundle.json.
With no arguments, verify the previously sealed snapshot. No editor is required.
"""
import argparse
import ast
import base64
from collections import Counter
import gzip
from hashlib import sha256
from itertools import accumulate
import json
from pathlib import Path
import re
import struct

HERE = Path(__file__).resolve().parent
BASE = HERE/'r1'
CITY = BASE/'city'
SRC = BASE/'sources'
WHOLE = HERE.parent/'galhyeon-whole/r1'
V19 = HERE.parents[2]/'studies/real/local-v19/verification.json'
SEAL = BASE/'bundle.json'
ENDS = ('A1','A2')
FINAL_CHECKER = '6cdb440fc81ae00ff693e2a9e37982e7593fe168fb8ae5224504209086e91131'


def unique(items):
    result = {}
    for key,value in items:
        assert key not in result, f'Duplicate key {key}'
        result[key] = value
    return result


def read(file):
    return json.loads(file.read_bytes(),object_pairs_hook=unique)


def digest(file):
    h = sha256()
    with file.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):
            h.update(block)
    return h.hexdigest()


def triplets(values,fmt):
    pack = struct.Struct(fmt).pack
    return sha256(b''.join(pack(*row) for row in values)).hexdigest()


def archived_inputs(files,model,audit,city,export):
    proof = read(V19)
    previous = read(WHOLE/'bundle.json')
    base = read(WHOLE/'city/context.json')
    old = read(WHOLE/'inspection.json')
    meta = read(WHOLE/'metadata.json')
    for obj in (model,audit,city,export,base,meta):
        assert obj['estimate'] is True and obj['approved'] is False and obj['applied'] is False
        assert not obj.get('verifiedElevation')
    for obj in (model,audit,city,export):
        assert obj['crs']=='EPSG:5186' and obj['datumM']==55 and obj['origin']==[198450,534750]
    assert city['span']==export['spanId']=='A1-A2-approach'
    assert city['notNavigable'] and export['notNavigable'] and not model['navigable']
    assert not previous['approved'] and not previous['published']
    original = previous['sha256']
    for name in set(audit['r1SHA256']) | {'Galhyeon-review.html','inspection.json'}:
        assert original[name]==digest(WHOLE/name), name
        if name in audit['r1SHA256']:
            assert audit['r1SHA256'][name]==original[name], name
    assert base['sourceSHA256']==proof['blender']['masterSHA256']
    assert city['sourceSHA256']==model['parentSHA256']==base['packedSHA256']==original['city/Galhyeon-city.blend']
    assert city['sourceContextSHA256']==original['city/context.json']
    assert old['sha256']==meta['outputs']['Galhyeon-A1-A2.glb']==original['Galhyeon-A1-A2.glb']
    assert abs(model['bridgeLengthM']-meta['fit']['spanM'])<.00001
    assert city['bodyCount']==base['bodyCount']==audit['counts']['buildings']==proof['gis']['bodies']==435
    assert city['bridgeNodes']==base['bridgeNodes']==meta['partCount']==city['protectedMeshes']['bridge']['nodes']
    assert city['hold']==base['hold'] and city['riverPathConflictsKept']==base['riverPathConflictsKept']
    assert not city['trialOnlyTreeHold']
    for name,val in model['sources'].items():
        assert files['sources/'+name]==val, name
    assert files['sources/test_galhyeon_approach-final.py']==FINAL_CHECKER
    assert city['contextCode']==files['sources/galhyeon_approach_copy.py']
    assert city['packedSHA256']==files['city/Galhyeon-city.blend']
    assert city['glb']==export['glb']=='Galhyeon-approach.glb'
    assert city['glbSHA256']==export['sha256']==files['city/'+city['glb']]
    assert export['geometry']=='geometry.json'
    assert files['geometry.json']==audit['geometrySHA256']==city['geometrySHA256']==export['geometrySHA256']
    assert export['approachSHA256']==files['sources/galhyeon-approach-review.json']
    # Use the archived city and its inputs, never the current public assets.
    refs = audit['inputSHA256']
    assert refs['assets/Gwacheon.glb']==proof['gis']['sha256']['Gwacheon.glb']
    for path,val in refs.items():
        if not path.startswith('gis/'):
            continue
        source = path[4:]
        if source in model['sources']:
            assert val==model['sources'][source], source
        elif source in old['inputHashes']:
            assert val==old['inputHashes'][source], source
    assert not audit['duplicates']['sameDirection'] and not audit['solidEdges']['unbalancedEdges']
    assert audit['banks']['interfaces']['A2']['Right']['status']=='held'
    for end in ENDS:
        assert not audit['comparison'][end]['hits']
        assert audit['comparison'][end]['pavementOutside581M2']==0
        for side in ('Left','Right'):
            pavement = audit['pavement'][end][side]
            assert max(pavement['r1MaxContactErrorM'],pavement['maxStationErrorM'])<.00025
            assert max(pavement['planDifferenceM2'],pavement['overlapM2'])<.003
            frames = audit['frames'][end][side]
            assert frames['Rafter']['firstClearanceM']>0 and frames['Post']['firstClearanceM']>0
            for stripe in audit['lanes'][end][side].values():
                assert max(stripe[k] for k in ('missingM2','extraM2','overlapM2','beyondPavementM2'))<.001
    for key,cut in city['cartography'].items():
        assert cut['before']==base['cartography'][key][-1]
        assert cut['before']-cut['unchanged']==sum(v['removedOrSplit'] for v in cut['ends'].values())
        assert cut['after']-cut['unchanged']==sum(v['newFaces'] for v in cut['ends'].values())
        assert cut['uvSHA256']==city['overlaySHA256'][key][-1]
    return meta


def compare_parts(model,audit,city,export):
    inputs = unique(((q['name'],q['material']),q) for q in model['parts'])
    numeric = unique(((q['name'],q['material']),q) for q in audit['geometry']['inventory'].values())
    stored = unique(((q['part'],q['finish']),q) for q in city['parts'])
    exported = unique(((q['part'],q['finish']),q) for end in ENDS for q in export['byEnd'][end]['parts'])
    assert inputs.keys()==numeric.keys()==stored.keys()==exported.keys()
    summary = export['summary']
    assert len(inputs)==city['partCount']==audit['geometry']['parts']==summary['objects']
    assert Counter(m for _,m in inputs)==summary['objectsByFinish']
    assert sum(len(q['vertices']) for q in inputs.values())==summary['sourceVertices']
    assert sum(len(q['faces']) for q in inputs.values())==summary['triangles']==audit['geometry']['triangles']==city['triangles']
    assert summary['maxPositionErrorM']<=export['maxAllowedPositionErrorM']<=.00005
    assert summary['maxUVError']<.0001
    for key,src in inputs.items():
        num,saved,out = numeric[key],stored[key],exported[key]
        assert out['node']==saved['object'] and key[0].startswith(saved['segment']+'_'), key
        assert len(src['faces'])==num['triangles']==saved['triangles']==out['triangles'], key
        assert len(src['vertices'])==num['vertices']==saved['vertices']==out['sourceVertices'], key
        assert triplets(src['vertices'],'<3d')==out['sourceENUSHA256'],key
        assert triplets(src['faces'],'<3Q')==out['sourceFacesSHA256'],key
        assert num['minAreaM2']>0 and out['smallestTriangleM2']>0
        assert out['maxPositionErrorM']<=summary['maxPositionErrorM']
    for end in ENDS:
        items = [part for (key,_),part in inputs.items() if key.startswith(end+'_')]
        section = export['byEnd'][end]
        assert section['objects']==len(items)
        assert section['triangles']==sum(len(part['faces']) for part in items)
        rows = model['rows'][end]
        assert [v['distanceM'] for v in rows]==list(range(0,26,5))
        plane = city['terminalPlanes'][end]
        assert plane['start']==rows[0]['centre'] and plane['end']==rows[-1]['centre']
        assert section['lengthM']==plane['distanceM']==25 and section['sections']==len(rows)


def viewer(path):
    html = path.read_text(encoding='utf-8')
    cfg, = re.findall(r'<script id="config"[^>]*>(.*?)</script>',html,re.S)
    settings = json.loads(cfg,object_pairs_hook=unique)
    blocks = unique(re.findall(r'<script id="data-([^"]+)"[^>]*>([^<]+)</script>',html))
    chunks = unique((x['id'],x) for x in settings['chunks'])
    assert chunks.keys()==blocks.keys(), path
    return settings,blocks


def restore(chunk,encoded):
    raw = gzip.decompress(base64.b64decode(encoded,validate=True))
    assert len(raw)==chunk['bytes'] and sha256(raw).hexdigest()==chunk['sha'],chunk['id']
    return raw


def decode(raw,offset,n,width,components):
    # Inverse of archived viewer/codec.js. Each byte lane contains deltas
    # of one component, least significant first. Preserve float bit patterns.
    mask = (1<<(8*width))-1
    result = bytearray(n*width*components)
    for c in range(components):
        start = offset+c*width*n
        octets = [raw[start+i*n:start+(i+1)*n] for i in range(width)]
        step = width*components
        for i,value in enumerate(accumulate(int.from_bytes(bytes(b),'little') for b in zip(*octets))):
            p = i*step+c*width
            result[p:p+width] = (value&mask).to_bytes(width,'little')
    return result


def merged_geometry(items):
    # The compact viewer welds repeated positions within a single source
    # object, never across objects sharing a material.
    vertices = bytearray()
    indices = []
    pack = struct.Struct('<3f').pack
    for part in items:
        ids = {}
        remap = []
        for x,y,z in part['vertices']:
            point = pack(x,z,-y)
            if point not in ids:
                ids[point] = len(vertices)//12
                vertices.extend(point)
            remap.append(ids[point])
        indices.extend(remap[i] for face in part['faces'] for i in face)
    width = 2 if len(vertices)//12<65536 else 4
    return vertices,struct.pack('<'+('H' if width==2 else 'I')*len(indices),*indices)


def compare_viewer(model,meta):
    previous,prior = viewer(WHOLE/'Galhyeon-review.html')
    path = BASE/'Galhyeon-approaches.html'
    config,blocks = viewer(path)
    preview = read(BASE/'preview-build.json')
    old_ids = [v['label'] for v in meta['fit']['piers']]+[s['segment'] for s in meta['segments']]
    extra = [end+'_'+name for end in ENDS for name in ('approach','bank')]
    assert len(old_ids)==27 and set(prior)==set(old_ids)
    assert len(blocks)==31 and set(blocks)==set(old_ids+extra)
    assert config['chunks'][:27]==previous['chunks'] and config['piers']==previous['piers']
    assert config['sha']==previous['sha']==preview['source']==meta['outputs']['Galhyeon-A1-A2.glb']
    assert preview['sourceBytes']==(WHOLE/'Galhyeon-A1-A2.glb').stat().st_size
    assert preview['sourceNodes']==meta['partCount']
    assert preview['htmlBytes']==path.stat().st_size
    add = config['approaches']
    assert add['estimate'] and not add['approved'] and not add['applied'] and not add['navigable']
    assert preview['approachSource']==add['sha']==digest(BASE/'geometry.json')
    assert add['parentSHA256']==model['parentSHA256'] and add['limitations']==model['limitations']
    assert len(model['parts'])==add['parts']==preview['approachParts']
    assert add['maxErrorM']==preview['maxApproachErrorM']<.00005
    palette = list(previous['materials'])
    indices = {}
    for name,values in model['materials'].items():
        indices[name] = len(palette)
        palette.append(dict(name=name,rgba=values[:3]+[values[5]],metal=values[3],rough=values[4]))
    assert palette==config['materials']
    expected = {name:{} for name in extra}
    for p in model['parts']:
        mat = p['material']
        bank = mat.startswith(('Bank','A1'))
        fine = p['name'].endswith(('_Tufts','_Ribs','_Joints')) or mat=='BankMoss'
        group = p['name'][:2]+('_bank' if bank else '_approach')
        key = ('Bank' if bank else 'Approach',indices[mat],fine)
        expected[group].setdefault(key,[]).append(p)
    count = Counter()
    for chunk in config['chunks']:
        tag = chunk['id']
        raw = restore(chunk,blocks[tag])
        if tag in prior:
            # A different gzip stream is allowed only if its decoded bytes
            # match the original group's checked content.
            assert raw==restore(chunk,prior[tag]),tag
        else:
            assert list(expected[tag])==[tuple(item[:3]) for item in chunk['parts']],tag
        cursor = 0
        for category,mat,fine,n,m,width in chunk['parts']:
            assert 0<=mat<len(palette) and n>0 and m>0 and m%3==0 and width==(2 if n<65536 else 4)
            if tag in expected:
                points,ids = merged_geometry(expected[tag][category,mat,fine])
                assert decode(raw,cursor,n,4,3)==points, f'{tag} vertices {mat}'
                assert decode(raw,cursor+12*n,m,width,1)==ids, f'{tag} indices {mat}'
            cursor += 12*n+m*width
            padding = (-cursor)%4
            assert raw[cursor:cursor+padding]==bytes(padding)
            cursor += padding
            count['batches'] += 1
            count['vertices'] += n
            count['triangles'] += m//3
            count[tag] += m//3
            if not fine:
                count['coarse'] += m//3
        assert cursor==len(raw), tag
        count['rawBytes'] += cursor
    for key in ('batches','vertices','triangles','coarse','rawBytes'):
        assert count[key]==preview[key], key
    assert config['coarse']==count['coarse'] and config['triangles']==count['triangles']
    assert sum(count[k] for k in old_ids)==previous['triangles']==meta['triangles']==preview['bridgeTriangles']
    assert sum(count[k] for k in extra)==add['triangles']==preview['approachTriangles']
    for end in ENDS:
        summary = add['ends'][end]
        assert summary['bankTriangles']==count[end+'_bank']>0
        assert summary['triangles']==count[end+'_approach']+count[end+'_bank']
        assert summary['parts']==sum(p['name'].startswith(end+'_') for p in model['parts'])
        assert len(summary['sections'])==6
        for row,ref in zip(summary['sections'],model['rows'][end]):
            assert row=={k:ref[k] for k in ('centre','along','across','crownZ','leftM','rightM','distanceM')}
    print('Verified 27 original and 4 new viewer groups,',count['triangles'],'triangles')


def renders(folder,city,files,minimum):
    directory = folder/'renders'
    cameras = read(directory/'cameras.json')
    pictures = {f.name for f in directory.glob('*.png')}
    assert {v['file'] for v in cameras.values()}==pictures and len(cameras)==len(pictures)>=minimum
    for record in cameras.values():
        image = directory/record['file']
        assert record['city']==city['packedSHA256'] and record['view'], image
        assert record['sha256']==files[str(image.relative_to(BASE))],image
        with image.open('rb') as stream:
            assert stream.read(8)==b'\x89PNG\r\n\x1a\n', image
    return len(cameras)


def shaded_copy(parent,files):
    folder = BASE/'shaded'
    if not folder.exists():
        return
    doc = read(folder/'context.json')
    assert doc['sourceSHA256']==parent['packedSHA256']
    assert doc['sourceContextSHA256']==files['city/context.json']
    assert doc['packedSHA256']==files['shaded/Galhyeon-city.blend']
    assert doc['parentStudy']['glbSHA256']==parent['glbSHA256']
    for key in ('span','estimate','approved','applied','verifiedElevation','notNavigable','geometrySHA256',
                'parts','protectedMeshes','overlaySHA256','partCount','triangles','hold','bodyCount'):
        assert doc[key]==parent[key],key
    shading = doc['shading']
    assert shading['reopened'] and not shading['exported']
    assert shading['scriptSHA256']==files['sources/'+shading['script']]
    for name,h in shading['inputSHA256'].items():
        key = 'sources/'+Path(name).name
        if key in files:
            assert files[key]==h,name
    # Inspect literal role and scale tables without importing any editor code.
    tables = {}
    for statement in ast.parse((SRC/shading['script']).read_text(encoding='utf-8')).body:
        if isinstance(statement,ast.Assign) and isinstance(statement.targets[0],ast.Name):
            field = statement.targets[0].id
            if field in ('STYLES','PERIODS','BANK_Z'):
                tables[field] = ast.literal_eval(statement.value)
    changes = shading['changedMaterials']
    expected = {prefix+name:role for prefix,group in tables['STYLES'].items()
                for role,names in group.items() for name in names.split()}
    assert {k:v['style'] for k,v in changes.items()}==expected
    assert shading['bankZ']=={k:list(v) for k,v in tables['BANK_Z'].items()}
    assert changes and len(changes)<=shading['materialCount']
    roles = Counter()
    for material,item in changes.items():
        assert item['objects'] and item['nodesAdded']>0 and item['beforeSHA256']!=item['afterSHA256'],material
        if material.startswith('GH_Approach_'):
            assigned = sorted(p['object'] for p in parent['parts'] if 'GH_Approach_'+p['finish']==material)
            assert sorted(item['objects'])==assigned, material
        roles[item['style']] += 1
    assert set(roles)=={'earth','cover','blocks','plant','road'}
    maps = shading['maps']
    assert shading['textureCount']==3*len(maps)>0
    assert {k:v['periodM'] for k,v in maps.items()}==tables['PERIODS']
    catalog = SRC/'pbr.sha256'
    if catalog.exists():
        by_name = {name:value for value,name in (s.split() for s in catalog.read_text().splitlines())}
        for entry in maps.values():
            assert all(by_name[name]==value for name,value in entry['sha256'].items())
    for name,entry in maps.items():
        assert entry['periodM']>0 and entry['url']=='https://polyhaven.com/a/'+name
        assert set(entry['sha256'])=={f'{name}_{channel}_1k.jpg' for channel in ('diff','rough','nor_gl')}
        assert all(re.fullmatch('[0-9a-f]{64}',v) for v in entry['sha256'].values())
    n = 0
    if (folder/'renders').exists():
        assert 'sources/galhyeon_line_views-shaded.py' in files
        n = renders(folder,doc,files,1)
    print('Shaded copy:',len(changes),'materials,',shading['textureCount'],'maps,',n,'renders')


def check():
    files = {str(p.relative_to(BASE)):digest(p) for p in sorted(BASE.rglob('*'))
             if p.is_file() and p!=SEAL and p.name!='.DS_Store'}
    model = read(BASE/'geometry.json')
    audit = read(BASE/'audit.json')
    city = read(CITY/'context.json')
    export = read(CITY/'export-audit.json')
    meta = archived_inputs(files,model,audit,city,export)
    compare_parts(model,audit,city,export)
    compare_viewer(model,meta)
    count = renders(CITY,city,files,11)
    shaded_copy(city,files)
    print('Verified',count,'base renders and',len(model['parts']),'exported approach parts')
    return dict(approved=False,published=False,sha256=files)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--inspect',action='store_true')
    mode.add_argument('--seal',action='store_true')
    args = parser.parse_args()
    if not __debug__:
        parser.error('Assertions are required')
    if args.seal and (SEAL.exists() or SEAL.is_symlink()):
        parser.error('The bundle already exists. Never replace an existing seal.')
    manifest = check()
    if args.seal:
        with SEAL.open('x',encoding='utf-8') as out:
            json.dump(manifest,out,indent=2,ensure_ascii=False)
            out.write('\n')
    if not args.inspect:
        assert manifest==read(SEAL),'Archived content changed'
    print('Inspected' if args.inspect else 'Matched',len(manifest['sha256']),'files')
