"""Compare the reviewed v6 elevations with a v5 export.

uv run --locked test_height_links.py --before /tmp/gc6/before
The baseline must contain Gwacheon.glb, map.json and its generated/ GIS data.
"""
import argparse
import csv
import io
from pathlib import Path
import zipfile

import numpy as np
import shapefile
import shapely as sh

from test_studies import HEIGHT_LINKS, ROOT, SRC, compare_bodies, gis_snapshot, load, scene, verify_city

REVIEWS = {'B_1952': 'schur310', 'B_494': 'gail-hall', 'B_13831': 'magil25'}
AREA_EPS = .04


def check_codes(info):
    """Cross-check DBF identifiers, including mountain plots and a blank road title."""
    rows = load(ROOT/'height-review.json')['candidates']
    assert set(rows) == set(REVIEWS) == HEIGHT_LINKS
    with (ROOT/'source/register.csv').open(encoding='utf-8') as f:
        titles = {row['id']: row for row in csv.DictReader(f)}
    with zipfile.ZipFile(ROOT/'source/15146680.zip') as archive:
        name, = [n for n in archive.namelist() if n.upper().endswith('TL_SPBD_BULD.DBF')]
        records = io.BytesIO(archive.read(name))
    with shapefile.Reader(dbf=records, encoding='cp949', encodingErrors='replace') as reader:
        found = set()
        for item in reader.iterRecords():
            key = f'B_{item.BUL_MAN_NO}'
            if key not in rows:
                continue
            assert key not in found
            found.add(key)
            reviewed = rows[key]
            gis, expected = reviewed['gis'], reviewed['register']
            b = info['buildings'][key]
            record = titles[b['register']]
            dong = item.EMD_CD + item.LI_CD
            pnu = f'{item.SIG_CD}{dong}{int(item.MNTN_YN)+1}{item.LNBR_MNNM:04d}{item.LNBR_SLNO:04d}'
            assert pnu == gis['sourcePnu'] == reviewed['parcel']['pnu'], (key, 'PNU')
            assert (record['dong'], record['lot'], record['lotSub']) == (dong, pnu[-8:-4], pnu[-4:]), key
            road = (item.SIG_CD+item.RN_CD, item.BULD_MNNM, item.BULD_SLNO)
            assert road == (gis['roadCode'], gis['main'], gis['sub']), key
            assert item.BDTYP_CD == b['bdType'] and item.GRO_FLO_CO == gis['aboveGroundRaw'], key
            assert record['id'] == expected['id'] and record['unit'] == expected['unit'], key
            if expected['roadAddress']:
                assert (record['street'], int(record['main']), int(record['sub'] or 0)) == road, key
            else:
                assert not (record['street'] or record['main'] or record['sub']), key
                assert reviewed['counts']['parcelTitles'] == reviewed['counts']['parcelShapes'] == 1, key
            assert b['titles'] == [{k: expected[k] for k in ('structure','use','roof','roofDetail')}], key
        assert found == HEIGHT_LINKS


def stable_nodes(glb):
    """Exclude only the three original plan shapes and their own new parts."""
    return {name: node for name,node in glb.nodes.items()
            if name not in HEIGHT_LINKS and node.get('extras', {}).get('buildingId') not in HEIGHT_LINKS}


def check_unchanged(old, new):
    """Compare actual accessor data, not root bounds or the binary file layout."""
    previous, current = stable_nodes(old), stable_nodes(new)
    assert previous.keys() == current.keys(), ('added or missing meshes', previous.keys() ^ current.keys())
    total = 0
    for name, a in previous.items():
        b = current[name]
        assert a.get('translation') == b.get('translation'), (name, 'translation')
        ma, mb = (s.doc['meshes'][n['mesh']] for s,n in ((old,a),(new,b)))
        assert ma.get('name') == mb.get('name'), (name, 'mesh name')
        for p,q in zip(ma['primitives'], mb['primitives'], strict=True):
            assert p.get('mode',4) == q.get('mode',4) == 4
            assert old.doc['materials'][p['material']] == new.doc['materials'][q['material']], (name, 'material')
            ix, jx = old.read(p['indices']), new.read(q['indices'])
            assert ix.shape == jx.shape and not ix.size % 3, (name, 'triangle count')
            total += ix.size//3
            assert p['attributes'].keys() == q['attributes'].keys(), (name, 'attributes')
            same_indices = np.array_equal(ix, jx)
            for channel in p['attributes']:
                u = old.read(p['attributes'][channel])
                v = new.read(q['attributes'][channel])
                if channel == 'POSITION':
                    assert np.array_equal(u.min(axis=0), v.min(axis=0)), (name, 'minimum bounds')
                    assert np.array_equal(u.max(axis=0), v.max(axis=0)), (name, 'maximum bounds')
                # A changed vertex index may just represent another vertex split.
                if not (same_indices and np.array_equal(u, v)):
                    assert np.array_equal(u[ix.ravel()], v[jx.ravel()]), (name, channel, 'triangle vertices')
    return len(previous), total


def plan(tris):
    polys = sh.polygons(tris[:, :, :2])
    polys = polys[sh.area(polys) > 1.e-7]
    result = sh.union_all(polys)
    assert result.area > 0 and abs(sh.area(polys).sum()-result.area) < AREA_EPS, 'overlapping plan'
    return result


def check_promoted(old, new, before, info, key):
    """Compare old plan, plinth contact, new bottom and complete upper outline."""
    prior = before['buildings'][key]
    b = info['buildings'][key]
    assert not old.parts.get(key) and new.parts[key]
    original = np.concatenate([t for _,t in old.triangles(old.nodes[key], prior['groundM']-before['terrain']['datumM'])])
    assert np.max(np.abs(original[:, :, 2])) < .001
    shape = plan(original)
    grade = b['groundM']-info['terrain']['datumM']
    node = new.nodes[key]
    body = np.concatenate([t for _,t in new.triangles(node,grade)])
    z = body[:, :, 2]
    for mask in (z.max(axis=1)<.001, z.min(axis=1)>.001):
        assert plan(body[mask]).symmetric_difference(shape).area < AREA_EPS, (key,'changed footprint')
    layers = {}
    for part in new.parts[key]:
        for _,t in new.triangles(part,grade):
            layers.setdefault(part['extras']['layer'], []).append(t)
    assert {'Facade','Foundation','Roof'} <= layers.keys(), (key, layers.keys())
    foundation = np.concatenate(layers['Foundation'])
    assert foundation[:,:,2].min() < 0 < foundation[:,:,2].max(), (key,'plinth elevation')
    # Look at the top edge of every vertical skirt quad. The union should
    # trace the whole old footprint, including any inner rings.
    edges = np.stack((foundation, np.roll(foundation,-1,axis=1)), axis=2).reshape(-1,2,3)
    upper = edges[edges[:,:,2].min(axis=1)>0, :, :2]
    rim = sh.union_all(sh.linestrings(upper))
    assert rim.length > 0 and sh.hausdorff_distance(rim,shape.boundary) < .004, (key,'plinth outline')
    assert abs(rim.length-shape.length) < .04, (key,'plinth perimeter')
    review = load(ROOT/(REVIEWS[key]+'-review.json'))[key]
    evidence = b['architectureReview']
    for field in ('url','view','date'):
        assert evidence[field] == review[field], (key,'source',field)
    sign = review.get('sign') or ''
    assert sign == (b.get('observed',{}).get('sign') or '') == (node['extras'].get('observed_sign') or ''), key
    assert ('Sign' in layers) == bool(sign), (key,'sign geometry')
    if sign:
        points = np.concatenate(layers['Sign']).reshape(-1,3)
        assert np.ptp(points[:,2]) > .001 and 0 < points[:,2].min() < points[:,2].max() < b['height'], key
        assert sh.contains_xy(shape.buffer(4), *points[:,:2].T).all(), (key,'detached sign')
    print(key, b['register'], b['floors'], 'floors,', b['height'], 'm, grade', b['groundM'], 'm, sign', sign or 'none')


def verify(baseline, assets):
    before, info = load(baseline/'map.json'), load(assets/'map.json')
    assert load(baseline/'generated/terrain.json') == load(SRC/'terrain.json'), 'terrain changed'
    with scene(baseline) as old, scene(assets) as new:
        previous = verify_city(old,before,*gis_snapshot(baseline/'generated'))
        current = verify_city(new,info,*gis_snapshot(SRC))
        changed = compare_bodies(before,previous,info,current)
        assert changed == HEIGHT_LINKS, ('expected all three reviewed elevations', changed)
        check_codes(info)
        nodes, tris = check_unchanged(old,new)
        print('Unchanged', len(current)-len(changed), 'building bodies and', nodes, 'total meshes,', tris, 'triangles')
        for key in sorted(HEIGHT_LINKS):
            check_promoted(old,new,before,info,key)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--before', type=Path, required=True)
    parser.add_argument('--assets', type=Path, default=ROOT.parent/'assets')
    args = parser.parse_args()
    verify(args.before, args.assets)
