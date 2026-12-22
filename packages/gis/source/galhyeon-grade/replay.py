# /// script
# requires-python = ">=3.12,<3.14"
# dependencies = ["pyshp>=3", "numpy", "scipy", "rasterio", "pyproj", "shapely>=2.1"]
# ///
"""Reconstruct only the public data used in the Galhyeon elevation study.

No network requests. --check verifies bytes. --public recomputes the laser,
control mark and terrain comparisons. --external DIR runs the full archived
grade checker with four separately held source files. --assemble NEW_DIR
keeps only the public inputs in a new folder for inspection.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
GIS = HERE.parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(GIS))
import galhyeon_grade as grade

META = json.loads((HERE/'manifest.json').read_bytes())
check = grade.check


def verified(path, record):
    data = path.read_bytes()
    check(sha256(data).hexdigest() == record['sha256'], f'{path.name} checksum')
    if 'size' in record:
        check(len(data) == record['size'], f'{path.name} byte count')
    return data


def assemble(folder):
    """Validate against the original report as well as the package manifest."""
    report = json.loads(verified(grade.REPORT, {'sha256': META['reportSHA256']}))
    sources = report['sources']
    queries = sources[1]['queries']
    entries = {}
    for name in ('responses.json', 'extra.json'):
        record = META['queryLists'][name]
        data = verified(HERE/name, record)
        rows = json.loads(data)
        check(len(rows) == record['count'], name+' count')
        (folder/name).write_bytes(data)
        for row in rows:
            filename = row['file']
            check(re.fullmatch(r'[LC][0-9]{8}-[0-9]+\.json', filename) and filename not in entries,
                  'Invalid or duplicated query response')
            check(row.items() <= queries[len(entries)].items(), filename+' query mismatch')
            entries[filename] = row
    check(len(entries) == len(queries) == 53, 'Query count')
    shared = META['shared']
    check(set(shared) == {'cmr.json', 'schema.json', 'egm.bin', 'egm-data.bin'}, 'Shared inputs')
    for name, i, key in (('cmr.json', 0, 'sha256'), ('schema.json', 1, 'sha256'),
                         ('egm.bin', 4, 'indexSHA256'), ('egm-data.bin', 4, 'sha256')):
        check(shared[name]['sha256'] == sources[i][key] and
              shared[name]['url'] == sources[i]['url'], name+' source')
    entries.update(shared)
    record = META['archive']
    archive = HERE/'public.zip'
    check(archive.stat().st_size == record['size'] and grade.digest(archive) == record['sha256'],
          'Public archive checksum')
    with ZipFile(archive) as z:
        check(len(z.namelist()) == record['members'] == len(entries) and set(z.namelist()) == set(entries),
              'Unexpected archive inventory')
        for name, item in entries.items():
            check(z.getinfo(name).file_size == item['size'], name+' length')
            buf = z.read(name)
            check(sha256(buf).hexdigest() == item['sha256'], name+' checksum')
            (folder/name).write_bytes(buf)
    cmr = {r['producer_granule_id']: r for r in json.loads((folder/'cmr.json').read_bytes())['feed']['entry']}
    for row in queries:
        obs = cmr[row['source']]
        check(row['granuleStartUtc'] == obs['time_start'][:-1] and row['granuleEndUtc'] == obs['time_end'][:-1],
              row['file']+' granule window')
    # Both ranges are inclusive, with offsets into the original GeoTIFF.
    check(META['sparseSize'] == 80585622, 'Geoid logical length')
    with (folder/'geoid.tif').open('xb') as f:
        for name, key in (('egm.bin', 'indexByteRange'), ('egm-data.bin', 'tileByteRange')):
            lo, hi = shared[name]['range']
            check([lo, hi] == sources[4][key] and hi-lo+1 == shared[name]['size'], name+' byte range')
            f.seek(lo)
            f.write((folder/name).read_bytes())
        f.truncate(META['sparseSize'])
    for i, name in ((2, 'notice.html'), (3, 'gaps.xlsx'), (5, 'fab.tif'), (6, 'gcuc.pdf')):
        entry = META['external'][name]
        check(all(entry[k] == sources[i][k] for k in ('sha256', 'url')), name+' external source')
    print('Verified 53 ATL03 responses, CMR, API schema, 2 EGM2008 ranges and 4 external references.', flush=True)
    return report


def public_replay(folder, report):
    """Use the archived time-gap classification, without substituting a workbook."""
    import numpy as np
    from galhyeon_heights import height_layers
    grade.verify(report)
    study = json.loads(grade.APPROACH.read_bytes())
    source = json.loads((GIS/'source/terrain.json').read_bytes())
    city = json.loads((GIS/'generated/terrain.json').read_bytes())
    fit = json.loads((grade.WHOLE/'metadata.json').read_bytes())['fit']
    stages, _, terrain = grade.terrain_stages(source, city)
    terrain['junctions'] = grade.junctions(study, height_layers(city), stages['cityGridM'])
    for key, value in terrain.items():
        check(report['terrain'][key] == value, 'Terrain mismatch: '+key)
    geoid = grade.raster(folder, 'geoid.tif')
    for end in ('A1', 'A2'):
        points = np.asarray([s['centre'] for s in study['axes'][end]])
        result = [grade.fnum(n) for n in geoid(points)]
        check(result == [r['geoidM'] for r in report['approaches'][end]['stations']], end+' geoid')
    shots = grade.sample_photons(folder, report['sources'][1]['queries'], study['axes'], fit,
                                 source, stages['cityGridM'], geoid)
    for key, value in shots.items():
        check(report['laser'][key] == value, 'Laser mismatch: '+key)
    for key, rows, field, count in (
        ('countsInApproachStripsByRoof', 'approachBySide', 'roofAsOfMarch2024', 'count'),
        ('countsIn13mAxisBandByDate', 'groups', 'phase', 'highCount'),
    ):
        result = Counter()
        for row in shots[rows]:
            result[row[field]] += row[count]
        check(result == Counter(report['laser'][key]), key)
    print('Reproduced the laser groups, control comparisons, EGM samples, terrain grid and junctions.')
    print('Archived pointing flags used. No external tile, workbook, drawing or notice checked.')


def full_replay(folder, external):
    """Only transient references. No external file is copied into the archive."""
    for name in ('notice.html', 'gaps.xlsx', 'fab.tif', 'gcuc.pdf'):
        src = (external/name).resolve()
        if not src.is_file():
            raise FileNotFoundError(f'{name} is held separately. See manifest.json.')
        verified(src, META['external'][name])
        (folder/name).symlink_to(src)
    subprocess.run([sys.executable, '-B', str(GIS/'galhyeon_grade.py'),
                    '--raw-dir', str(folder), '--check'], check=True)
    print('Passed the original full raw-input comparison.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument('--check', action='store_true')
    modes.add_argument('--public', action='store_true')
    modes.add_argument('--assemble', type=Path, metavar='NEW_DIR')
    modes.add_argument('--external', type=Path, metavar='DIR')
    args = parser.parse_args()
    if args.assemble:
        args.assemble.mkdir(parents=True, exist_ok=False)
        assemble(args.assemble)
        return
    with tempfile.TemporaryDirectory(prefix='galhyeon-grade-') as work:
        folder = Path(work)
        report = assemble(folder)
        if args.public:
            public_replay(folder, report)
        elif args.external:
            full_replay(folder, args.external)


if __name__ == '__main__':
    main()
