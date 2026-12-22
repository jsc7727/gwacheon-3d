"""Validate a map-only stage, then optionally promote it without running Blender.

    python3 -B apps/blender/apply_reviewed_map.py STAGE
    python3 -B apps/blender/apply_reviewed_map.py STAGE --apply

First preserve the batch baseline and master hash archive. Separately check
textures on apps/blender/.Approved-<batch suffix>-<revision>.blend. This tool
checks its byte identity with reviewed.blend and leaves the candidate intact.
Only --apply writes. A failed replacement rolls back the files already moved.
A forced process exit cannot be atomic across seven files. In that case the
.apply-reviewed-map directories block another attempt and retain old-* copies.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shutil

import stage_reviewed as stage

LOCK = '.apply-reviewed-map'
FILES = (*stage.MAP_EXPORTS, *stage.WALK_FILES)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def regular(path):
    require(path.is_file() and path.resolve(strict=True) == path and path.stat().st_size,
            f'Expected a nonempty regular file without symlinks: {path}')
    return path


def verify(path, expected):
    require(stage.sha(regular(path)) == expected, f'Changed file: {path}')


def read(path):
    def unique(pairs):
        result = dict(pairs)
        require(len(result) == len(pairs), f'Duplicate key in {path}')
        return result
    return json.loads(regular(path).read_text(encoding='utf-8'), object_pairs_hook=unique)


def snapshot(folder, table):
    for name, digest in table.items():
        relative = Path(name)
        require(not relative.is_absolute() and '..' not in relative.parts, f'Invalid path: {name}')
        verify(folder/relative, digest)


def validate(folder):
    doc = read(folder/'manifest.json')
    batch, revision, ids = doc['batch'], doc['revision'], doc['ids']
    require(doc['status'] == 'verified' and doc['mapOnly'] is True and batch in stage.MAP_TESTS,
            'Only a verified, registered map-only stage can be applied')
    require(re.fullmatch(r'r[1-9][0-9]*', revision) and isinstance(ids, list) and ids
            and all(re.fullmatch(r'B_[0-9]+', key) for key in ids) and len(set(ids)) == len(ids),
            'Invalid revision or building IDs')
    queue = stage.ROOT/'review-queue'
    draft = stage.review_folder(batch)/revision
    district = draft/'district.blend'
    require(doc['source'] == str(district) and stage.approved_source(batch, set(ids)) == district,
            'Review revision changed')
    comparison = stage.GIS/stage.MAP_TESTS[batch]
    inputs = doc['inputSHA256']
    expected = {stage.MASTER, district, draft/'queue.json', *stage.recheck_inputs(batch,draft),
                comparison, stage.GIS/'walk.py',
                stage.GIS/'navigation.py', *(draft/'decisions'/f'{k}.json' for k in ids),
                *(draft/f'{k}.blend' for k in ids), *(stage.ASSETS/n for n in stage.BEFORE),
                *(stage.GIS/'generated'/n for n in stage.GENERATED),
                *(stage.ROOT/n for n in ('stage_reviewed.py','draft_queue.py','review_status.py',
                                         'review_buildings.py','export.py'))}
    require(set(inputs) == {str(p) for p in expected}, 'Stage input inventory changed')
    for path in expected:
        verify(path, inputs[str(path)])

    commands = doc['commands']
    require([r['name'] for r in commands] == ['01-review','02-export','04-walk','05-compare']
            and all(r['returncode'] == 0 for r in commands), 'Incomplete stage checks')
    require(commands[0]['argv'][-len(ids)-2:] == ['--queue',batch,*ids]
            and commands[1]['argv'][-2:] == ['--','--map-only']
            and commands[-1]['argv'][2:] == [str(comparison),'--before',str(folder/'before'),
                                            '--assets',str(folder/'packages/assets'),'--ids',*ids],
            'Stage arguments do not match the selected map and building IDs')

    baseline = stage.review_folder(batch)/'baseline'
    before = read(baseline/'sha256.json')
    old = inputs[str(stage.MASTER)]
    verify(queue/'baselines'/old/stage.MASTER.name, old)
    snapshot(baseline,before)
    outputs = doc['filesSHA256']
    snapshot(folder,outputs)
    required = {r['name']+'.log' for r in commands}
    required.update('packages/assets/'+n for n in FILES)
    require(required <= outputs.keys() and outputs['reviewed.blend'] == doc['reviewedSHA256'],
            'Incomplete export or reviewed copy')
    for prefix,base,names in [('before',stage.ASSETS,stage.BEFORE),
                              ('before/generated',stage.GIS/'generated',stage.GENERATED),
                              ('apps/blender',stage.ROOT,('export.py',))]:
        for name in names:
            require(outputs[prefix+'/'+name] == inputs[str(base/name)], 'Stage copy mismatch: '+name)

    candidate = stage.ROOT/f".Approved-{batch.split('-',1)[1]}-{revision}.blend"
    verify(candidate, doc['reviewedSHA256'])
    moves = [(candidate, stage.MASTER, old, doc['reviewedSHA256'])]
    for name in FILES:
        target = stage.ASSETS/name
        path = 'packages/assets/'+name
        moves.append((folder/path,target,before[name],outputs[path]))
    for _,target,previous,_ in moves:
        require(before[target.name] == previous, 'Baseline disagrees with stage: '+target.name)
        verify(target,previous)
    return doc,moves


def promote(folder, doc, moves):
    # Reserve on each target volume, so both replacement and recovery are renames.
    owned = []
    attempted = []
    retain = False
    try:
        for parent in (stage.ROOT,stage.ASSETS):
            lock = parent/LOCK
            lock.mkdir(mode=0o700)
            owned.append(lock)
        for src,dst,old,new in moves:
            work = dst.parent/LOCK
            for path,prefix,digest in ((src,'new-',new),(dst,'old-',old)):
                require(stage.copy_verified(path,work/(prefix+dst.name)) == digest, f'Copy changed: {path}')
        require(validate(folder) == (doc,moves), 'Stage changed while preparing replacements')
        try:
            for _,dst,old,new in moves:
                ready = dst.parent/LOCK/('new-'+dst.name)
                verify(ready,new)
                verify(dst,old)
                attempted.append((dst,old,new))
                os.replace(ready,dst)
            for _,dst,_,new in moves:
                verify(dst,new)
        except BaseException as error:
            failed = []
            for dst,old,new in reversed(attempted):
                try:
                    current = stage.sha(regular(dst))
                    if current != old:
                        require(current == new, f'Concurrent change: {dst}')
                        saved = dst.parent/LOCK/('old-'+dst.name)
                        verify(saved,old)
                        os.replace(saved,dst)
                        verify(dst,old)
                except BaseException as problem:
                    failed.append(f'{dst}: {problem}')
            if failed:
                retain = True
                raise RuntimeError(f'Rollback incomplete. Saved copies in {owned}: {failed}') from error
            raise
    finally:
        if not retain:
            for path in reversed(owned):
                shutil.rmtree(path)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',type=Path)
    parser.add_argument('--apply',action='store_true',help='Replace the master and six map files')
    args = parser.parse_args(argv)
    folder = args.stage.expanduser()
    require(not folder.is_symlink(), 'Refusing a symlinked stage')
    for parent in (stage.ROOT,stage.ASSETS):
        stage.unused(parent/LOCK)
    folder = folder.resolve(strict=True)
    doc,moves = validate(folder)
    if args.apply:
        promote(folder,doc,moves)
    print('Applied' if args.apply else 'Checked only', doc['batch'],doc['revision'],doc['ids'],
          doc['reviewedSHA256'])


if __name__ == '__main__':
    main()
