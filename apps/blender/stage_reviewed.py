"""Stage an approved subset without replacing the editable city or shared assets.

python3 apps/blender/stage_reviewed.py 20261216-street /tmp/new-stage B_9110
Use a new directory on every invocation. Only a completed manifest with status
"verified" indicates a successful export comparison. No review or promotion
decision is made here.
"""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
from draft_queue import ROOT, GIS, sha
from review_status import approved_source

ASSETS = GIS.parent/'assets'
MASTER = ROOT/'Gwacheon-Real.blend'
MAC = Path('/Applications/Blender.app/Contents/MacOS/Blender')
EXPORTERS = ('export.py', 'fbx_batch.py', 'fbx_basis.py')
WALK_FILES = ('walk.json', 'walk-grid.bin', 'stops.json')
BEFORE = ('map.json', 'Gwacheon.glb', *WALK_FILES)
GENERATED = ('map.json', 'meshes.json', 'terrain.json')
EXPORTS = ('map.json', 'daylight.json', 'Gwacheon.glb', 'Gwacheon.fbx', 'fbx-ranges.json')
MAP_EXPORTS = ('map.json', 'daylight.json', 'Gwacheon.glb')
MAP_TESTS = {
    '20261216-street': 'test_street_frontages.py',
    '20261216-neighbourhood': 'test_neighbourhood_frontages.py',
    '20261216-offices': 'test_office_frontages.py',
    '20261216-local': 'test_local_frontages.py',
    '20261216-lanes': 'test_lanes_frontages.py',
    '20261216-gail': 'test_gail_frontages.py',
    '20261216-north': 'test_north_frontages.py',
    '20261216-foothills': 'test_foothills_frontages.py',
    '20261216-avenue': 'test_avenue_frontages.py',
    '20261216-nagil': 'test_nagil_frontages.py',
    '20261216-nagil-east': 'test_nagil_east_frontages.py',
    '20261216-gail-cafe': 'test_spring_frontage.py',
}


def review_folder(batch):
    # The cafe is still part of Gail-ro. A one-building material correction
    # must not replace the approved 12-building queue or its old baseline.
    queue = ROOT/'review-queue'
    if batch == '20261216-gail-cafe':
        return queue/'20261216-gail/rechecks'
    return queue/batch


def recheck_inputs(batch, folder):
    if batch == '20261216-gail-cafe':
        return (ROOT/'material_recheck.py', GIS/'test_spring_materials.py', folder/'recheck.json')
    return ()

# Both modules bind assets at import time. Redirect both before either writer runs.
WALK = """
import sys
from pathlib import Path
import walk, navigation
out = Path(sys.argv[1]).resolve(strict=True)
if out == walk.assets.resolve() or out == navigation.assets.resolve():
    raise ValueError('Shared walking output is forbidden')
walk.assets = navigation.assets = out
walk.main()
navigation.main()
"""


def now():
    return datetime.now(timezone.utc).isoformat()


def unused(path):
    if path.exists() or path.is_symlink():
        raise FileExistsError(f'Already reserved, choose a new location: {path}')


def copy_verified(source, target):
    """Prefer APFS copy-on-write. Never hard-link snapshots to live assets."""
    unused(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    if sys.platform == 'darwin':
        result = subprocess.run(['/bin/cp', '-c', '-n', source, target], capture_output=True)
        if result.returncode and target.exists():
            raise OSError(result.stderr.decode(errors='replace'))
    if not target.exists():
        with source.open('rb') as src, target.open('xb') as dst:
            shutil.copyfileobj(src, dst, 1024*1024)
    digest = sha(target)
    if digest != sha(source):
        raise ValueError(f'Copy mismatch: {source}')
    return digest


def require_files(folder, names):
    for name in names:
        file = folder/name
        if not file.is_file() or file.is_symlink() or not file.stat().st_size:
            raise ValueError(f'Missing output: {file}')


def stage(batch, out, ids):
    map_only = batch in MAP_TESTS
    if (not map_only and batch != '20261216-next') or not ids or len(set(ids)) != len(ids) or any(
            not re.fullmatch(r'B_[0-9]+', key) for key in ids):
        raise ValueError('Expected a supported batch and distinct approved building IDs')
    comparison = GIS / MAP_TESTS.get(batch, 'test_next_frontages.py')
    exporters = ('export.py',) if map_only else EXPORTERS
    exports = MAP_EXPORTS if map_only else EXPORTS
    unused(out)
    out = out.resolve()
    for protected in (ASSETS, GIS, ROOT/'review-queue'):
        if out.is_relative_to(protected.resolve()):
            raise ValueError(f'Output under a shared data folder: {out}')
    generated = ROOT/'generated'
    candidate = generated/f'Reviewed-{batch}.blend'
    lock = generated/f'.stage-{batch}.lock'
    for file in (candidate, lock):
        unused(file)
    district = approved_source(batch, set(ids))
    folder = district.parent
    blender = os.environ.get('BLENDER') or (str(MAC) if MAC.exists() else 'blender')
    executable = shutil.which(blender)
    if not executable:
        raise FileNotFoundError(f'Blender executable not found: {blender}')
    py = GIS/'.venv/bin/python'
    if not py.is_file():
        raise FileNotFoundError(f'GIS Python environment missing: {py}')
    out.mkdir(parents=True, exist_ok=False)
    scripts, assets, before = out/'apps/blender', out/'packages/assets', out/'before'
    report = dict(status='failed', batch=batch, mapOnly=map_only, revision=folder.name, ids=ids, started=now(),
                  source=str(district), commands=[], inputSHA256={})
    inputs = report['inputSHA256']
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONOPTIMIZE='0', PYTHONUNBUFFERED='1')
    base = [executable, '--background', '--factory-startup', '--disable-autoexec']
    run_py = ['--python-exit-code', '1', '--python']

    def run(label, argv, cwd):
        cmd = list(map(str, argv))
        log = out/(label+'.log')
        step = dict(name=label, argv=cmd, cwd=str(cwd), log=log.name, started=now())
        report['commands'].append(step)
        print(f'{label}  {log}', flush=True)
        with log.open('xb') as stream:
            stream.write((shlex.join(cmd)+'\n').encode())
            stream.flush()
            result = subprocess.run(cmd, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                                    stdout=stream, stderr=subprocess.STDOUT)
        step.update(returncode=result.returncode, finished=now())
        if result.returncode:
            raise RuntimeError(f'{label} failed with exit {result.returncode}. See {log}')

    try:
        assets.mkdir(parents=True)
        for src in (MASTER, district, folder/'queue.json', *recheck_inputs(batch,folder), ROOT/'review_buildings.py',
                    ROOT/'review_status.py', ROOT/'draft_queue.py', Path(__file__).resolve(),
                    GIS/'walk.py', GIS/'navigation.py', comparison,
                    *(folder/'decisions'/(k+'.json') for k in ids),
                    *(folder/(k+'.blend') for k in ids)):
            inputs[str(src)] = sha(src)
        for src, dest, names in ((ROOT, scripts, exporters), (ASSETS, before, BEFORE),
                                 (GIS/'generated', before/'generated', GENERATED)):
            for name in names:
                inputs[str(src/name)] = copy_verified(src/name, dest/name)
        # The queue script itself checks approvals again and only saves a copy.
        # Hold the exclusive reservation just while using its fixed output name.
        with lock.open('x') as marker:
            try:
                marker.write(str(out)+'\n')
                marker.flush()
                unused(candidate)
                run('01-review', [*base, MASTER, *run_py, ROOT/'review_buildings.py',
                                  '--', '--queue', batch, *ids], ROOT)
                require_files(generated, (candidate.name,))
                reviewed = out/'reviewed.blend'
                report['reviewedSHA256'] = copy_verified(candidate, reviewed)
                candidate.unlink()
            finally:
                lock.unlink()
        options = ['--', '--map-only'] if map_only else []
        run('02-export', [*base, reviewed, *run_py, scripts/'export.py', *options], scripts)
        require_files(assets, exports)
        if map_only:
            if {p.name for p in assets.iterdir()} != set(exports):
                raise ValueError('Unexpected file in map-only export')
        else:
            report['fbxBeforeRepairSHA256'] = sha(assets/'Gwacheon.fbx')
            run('03-basis', [*base, *run_py, scripts/'fbx_basis.py'], scripts)
        run('04-walk', [py, '-B', '-c', WALK, assets], GIS)
        require_files(assets, (*exports, *WALK_FILES))
        run('05-compare', [py, '-B', comparison, '--before', before,
                           '--assets', assets, '--ids', *ids], GIS)
        if approved_source(batch, set(ids)) != district:
            raise ValueError('Approval revision changed during staging')
        for path, digest in inputs.items():
            if sha(Path(path)) != digest:
                raise ValueError(f'Input changed during staging: {path}')
        if sha(reviewed) != report['reviewedSHA256']:
            raise ValueError('The exported Blender copy changed')
        report['status'] = 'verified'
    except BaseException as exc:
        report['error'] = repr(exc)
        raise
    finally:
        report['finished'] = now()
        report['filesSHA256'] = {str(p.relative_to(out)): sha(p)
                                 for p in sorted(out.rglob('*')) if p.is_file() and not p.is_symlink()}
        with (out/'manifest.json').open('x', encoding='utf-8') as file:
            json.dump(report, file, ensure_ascii=False, indent=2)
            file.write('\n')
    print('Verified staged export', out/'manifest.json')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('batch', choices=list(MAP_TESTS))
    parser.add_argument('output', type=Path)
    parser.add_argument('ids', nargs='+')
    args = parser.parse_args()
    stage(args.batch, args.output.expanduser(), args.ids)
