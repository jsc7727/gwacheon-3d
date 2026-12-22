"""Cross-check the A1–A2 files, pictures and compact offline viewer data."""
import argparse
import base64
import gzip
import hashlib
import json
from pathlib import Path
import re

HERE=Path(__file__).resolve().parent
FOLDER=HERE/'r1'
CITY=FOLDER/'city'
V19=HERE.parents[2]/'studies/real/local-v19/verification.json'


def read(file):
    return json.loads(file.read_text())


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def check():
    meta=read(FOLDER/'metadata.json')
    audit=read(FOLDER/'inspection.json')
    city=read(CITY/'context.json')
    proof=read(V19)
    summary=audit['summary']
    assert all(p['estimate'] and not p['approved'] and not p['applied'] for p in (meta,audit,city))
    assert not (audit['verifiedElevation'] or city['verifiedElevation'])
    assert city['sourceSHA256']==proof['blender']['masterSHA256']
    assert city['bodyCount']==proof['gis']['bodies']==435
    assert city['bridgeSHA256']==meta['outputs']['Galhyeon-A1-A2.blend']
    assert city['inputSHA256']==audit['metadataSHA256']==digest(FOLDER/'metadata.json')
    assert city['registry']==digest(FOLDER/'inspection.json')
    assert city['packedSHA256']==digest(CITY/'Galhyeon-city.blend')
    assert city['packedTextures']==31 and not city['trialOnlyTreeHold']
    assert not any(city['gardenCut']['residualM2'].values())
    assert city['bridgeNodes']==meta['partCount']==6108
    assert not summary['additionalColumnsHeld'] and not summary['floatingBases']
    assert not summary['segmentsHeld'] and not summary['jointsHeld']
    assert len(summary['columnsHeld'])==5
    assert summary['columns']==24 and summary['longitudinalGirders']==158
    assert summary['bearingContacts']==316 and summary['joints']==12
    assert city['contextCode']==digest(FOLDER/'sources/galhyeon_context_fit.py')
    assert city['checkerSHA256']==digest(FOLDER/'sources/test_galhyeon_context_fit.py')
    for base,files in [(FOLDER,meta['outputs']),(FOLDER/'sources',meta['scripts']),
                       (CITY,city['snapshotSHA256'])]:
        for name,h in files.items():
            assert digest(base/name)==h,name
    for folder,source in [(FOLDER,'galhyeon-a2/r1'),(HERE.parent/'galhyeon-a2/r1','galhyeon-line/r3')]:
        old=read(folder/'metadata.json')['parent']
        parent=HERE.parent/source
        assert old['sha256']==digest(parent/old['name'])
        assert old['metadataSHA256']==digest(parent/'metadata.json')
        assert old['glbSHA256']==digest((parent/old['name']).with_suffix('.glb'))
    renders=CITY/'renders'
    cameras=read(renders/'cameras.json')
    assert {r['file'] for r in cameras.values()}=={p.name for p in renders.glob('*.png')}
    assert len(cameras)==19
    for record in cameras.values():
        assert record['city']==city['packedSHA256']
        assert record['sha256']==digest(renders/record['file'])
    report=read(FOLDER/'median-review.json')
    assert len(report['roadOutsidePaving'])==10 and report['mainAxisCount']==8
    assert report['treeMeshGroup']==city['protectedMeshes']['trees']
    html=(FOLDER/'Galhyeon-review.html').read_text()
    data=json.loads(re.search('<script id="config"[^>]*>(.*?)</script>',html,re.S)[1])
    assert data['sha']==audit['sha256']==meta['outputs'][audit['glb']]
    blocks=dict(re.findall('<script id="data-([^"]+)"[^>]*>([^<]+)</script>',html))
    expected=[p['label'] for p in meta['fit']['piers']]+[s['segment'] for s in meta['segments']]
    assert len(expected)==len(blocks)==27 and {p['id'] for p in data['chunks']}==set(expected)
    count=0
    for chunk in data['chunks']:
        raw=gzip.decompress(base64.b64decode(blocks[chunk['id']],validate=True))
        assert hashlib.sha256(raw).hexdigest()==chunk['sha'] and len(raw)==chunk['bytes']
        count+=sum(part[4]//3 for part in chunk['parts'])
    assert count==data['triangles']==meta['triangles']==3812396
    print(len(cameras),'renders,',len(blocks),'viewer chunks,',count,'triangles verified')
    return {str(p.relative_to(FOLDER)):digest(p) for p in sorted(FOLDER.rglob('*'))
            if p.is_file() and p.name not in ('bundle.json','.DS_Store')}


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--seal',action='store_true')
    args=parser.parse_args()
    if not __debug__:
        parser.error('Assertions are required')
    result=check()
    file=FOLDER/'bundle.json'
    if args.seal:
        with file.open('x') as f:
            json.dump(dict(approved=False,published=False,sha256=result),f,indent=2)
            f.write('\n')
    assert read(file)['sha256']==result
    print('Matched',len(result),'files')
