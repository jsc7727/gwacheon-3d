"""Repeat only an interrupted/failed comparison, preserving the original audit.

Read an existing stage_reviewed.py output. The tested artifacts, selected
revisions, first four commands and producer inputs must still match. The only
permitted input change is the comparison script, whose two hashes are recorded.
"""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
import subprocess

from stage_reviewed import ASSETS, GIS, EXPORTS, WALK_FILES, BEFORE, GENERATED
from review_status import approved_source, sha, require


def recheck(folder, name):
    folder = folder.resolve(strict=True)
    manifest = folder/'manifest.json'
    report = json.loads(manifest.read_text())
    ids = report['ids']
    source = approved_source(report['batch'], set(ids))
    require(source == Path(report['source']) and source.parent.name == report['revision'], 'Different draft')
    require(report['batch']=='20261216-next' and len(ids)==len(set(ids)), 'Unexpected IDs')
    steps = report['commands']
    require([s['name'] for s in steps]==['01-review','02-export','03-basis','04-walk','05-compare']
            and all(s['returncode']==0 for s in steps[:4]), 'Earlier stages must pass first')
    tool = GIS/'test_next_frontages.py'
    updated = sha(tool)
    inputs = report['inputSHA256']
    hashes = report['filesSHA256']
    for path, names in [('packages/assets', (*EXPORTS,*WALK_FILES)), ('before', BEFORE),
                        ('before/generated', GENERATED)]:
        require(all(f'{path}/{n}' in hashes for n in names), 'Missing hashes for '+path)
    require(hashes['reviewed.blend']==report['reviewedSHA256'], 'Wrong city')
    require(all(hashes['before/'+n]==sha(ASSETS/n) for n in BEFORE), 'Baseline has advanced')
    original = sha(manifest)
    def verify():
        require(sha(manifest)==original and sha(tool)==updated, 'Audit changed')
        for p, digest in inputs.items():
            if Path(p) != tool:
                require(sha(Path(p))==digest, 'Changed input '+p)
        for p, digest in hashes.items():
            target = (folder/p).resolve(strict=True)
            require(target.is_relative_to(folder) and sha(target)==digest,'Changed artifact '+p)
    verify()
    dest = folder/name
    require(dest.parent == folder and name.startswith('recheck-'), 'Use a new recheck-* directory')
    dest.mkdir()
    log = dest/'compare.log'
    cmd = [GIS/'.venv/bin/python','-B',tool,'--before',folder/'before',
           '--assets',folder/'packages/assets','--ids',*ids]
    with log.open('x') as f:
        subprocess.run(cmd, cwd=GIS, stdout=f, stderr=subprocess.STDOUT, check=True)
    verify()
    require(source==approved_source(report['batch'], set(ids)),'Draft changed')
    summary = dict(status='verified', batch=report['batch'],revision=report['revision'],ids=ids,
                   date=datetime.now(timezone.utc).isoformat(),priorStatus=report['status'],
                   priorManifestSHA256=original,priorTestSHA256=inputs[str(tool)],
                   testSHA256=updated,logSHA256=sha(log),reviewedSHA256=hashes['reviewed.blend'],
                   filesSHA256=hashes)
    with (dest/'manifest.json').open('x') as f:
        json.dump(summary,f,indent=2,ensure_ascii=False)
        f.write('\n')
    print(log.read_text())


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('name')
    args=parser.parse_args()
    recheck(args.folder,args.name)
