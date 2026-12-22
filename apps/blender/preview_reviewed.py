"""Build a local web preview for a verified staging folder, without promotion."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

from draft_queue import ROOT, GIS, sha
from review_status import approved_source, require
from stage_reviewed import copy_verified


def clone_tree(src, dst):
    if sys.platform == 'darwin':
        require(not dst.exists(), str(dst))
        subprocess.run(['/bin/cp','-cR',src,dst],check=True)
    else:
        shutil.copytree(src, dst, symlinks=True)


def preview(folder, audit, out):
    folder = folder.resolve(strict=True)
    audit = audit.resolve(strict=True)
    require(audit.is_relative_to(folder), 'Wrong audit folder')
    doc = json.loads(audit.read_text())
    require(doc['status']=='verified', 'Review comparison did not pass')
    if 'priorManifestSHA256' in doc:
        require(sha(folder/'manifest.json')==doc['priorManifestSHA256'], 'Stale audit')
    ids = doc['ids']
    source = approved_source(doc['batch'],set(ids))
    require(source.parent.name==doc['revision'], 'Different approval revision')
    initial=json.loads((folder/'manifest.json').read_text())['inputSHA256']
    for key in ids:
        record = source.parent/'decisions'/(key+'.json')
        require(initial[str(record)]==sha(record), 'Different approval decision')
    dest = folder/out
    require(dest.parent==folder and out.startswith('preview-'), 'Use a new preview-* directory')
    dest.mkdir()
    root = ROOT.parents[1]
    assets = dest/'packages/assets'
    blender = dest/'apps/blender'
    web = dest/'apps/web'
    for target in (assets,blender,web,dest/'packages/gis',blender/'generated'):
        target.mkdir(parents=True, exist_ok=True)
    require(sha(folder/'reviewed.blend')==doc['reviewedSHA256'], 'Different city')
    copy_verified(folder/'reviewed.blend',blender/'Gwacheon-Real.blend')
    for name in ('Gwacheon.glb','map.json','daylight.json','walk.json','walk-grid.bin','stops.json'):
        rel='packages/assets/'+name
        require(copy_verified(folder/rel,assets/name)==doc['filesSHA256'][rel],rel)
    # Copy the two live folders, never link them. building_patch rewrites selected IDs.
    for tree in ('buildings','editable'):
        clone_tree(ROOT/'generated'/tree, blender/'generated'/tree)
    for name in ('package.json','Walker.glb','Zelkova.glb','Zelkova.png','pbr.sha256','Gwacheon-buildings.zip'):
        copy_verified(GIS.parent/'assets'/name,assets/name)
    clone_tree(GIS.parent/'assets/pbr',assets/'pbr')
    for src, target, patterns in ((ROOT,blender,['*.py','blender.mjs']), (GIS.parent/'assets',assets,['*.mjs']),
                                  (GIS,dest/'packages/gis',['*.json']), (root/'apps/web',web,['*.js','*.mjs','*.html','*.svg','*.css','*.json','*.jsonc'])):
        for pattern in patterns:
            for file in src.glob(pattern):
                copy_verified(file,target/file.name)
    for tree in ('walk','public'):
        clone_tree(root/'apps/web'/tree,web/tree)
    for directory in (web, assets):
        modules = directory/'node_modules'
        modules.mkdir()
        for dep in (root/directory.relative_to(dest)/'node_modules').iterdir():
            if dep.name.startswith('.'):continue
            if dep.name=='@gc':
                (modules/'@gc').mkdir()
                (modules/'@gc/assets').symlink_to(assets,target_is_directory=True)
            else:
                (modules/dep.name).symlink_to(dep.resolve(),target_is_directory=True)
    require((web/'node_modules/@gc/assets').resolve()==assets,'Unexpected workspace binding')
    def run(task, cwd, *args):
        print(task,flush=True)
        with (dest/(task+'.log')).open('x') as log:
            subprocess.run(['node', *args], cwd=cwd, stdout=log, stderr=subprocess.STDOUT,check=True)
    run('01-buildings',blender,'blender.mjs','buildings','--only',*ids)
    run('02-blender-check',blender,'blender.mjs','check')
    run('03-pack',assets,'pack.mjs')
    run('04-web',web,'node_modules/vite/bin/vite.js','build')
    run('05-dist',web,'verify-dist.mjs')
    run('06-worker',web,'test-worker.mjs')
    report=dict(batch=doc['batch'],revision=doc['revision'],ids=ids,auditSHA256=sha(audit),
                zipSHA256=sha(assets/'Gwacheon-buildings.zip'),
                gridSHA256=sha(assets/'walk-grid.bin'),
                city=json.loads((assets/'dist/city.json').read_text()),
                public=False,staticBytes=sum(p.stat().st_size for p in (web/'dist').rglob('*') if p.is_file()))
    (dest/'preview.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('audit', type=Path)
    parser.add_argument('output')
    args=parser.parse_args()
    preview(args.folder,args.audit,args.output)
