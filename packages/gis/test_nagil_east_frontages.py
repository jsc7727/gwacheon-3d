"""Read-only checks for the six 20261216-nagil-east/r2 map candidates.

--preflight --revision r2 reads v28 and frozen copies, with no approval required.
--before OLD --assets NEW --ids B_... compares an approved subset to OLD.
OLD may already include western 6na-gil imports. Only the eastern input
assemblies are compared to v28. No Blender processes or writes are needed.
"""
import argparse
import csv
from functools import cache
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

import numpy as np
import shapely as sh

from contact_audit import Surface
from test_district_views import unchanged
from test_gail_frontages import archive, positions_match, raw_meshes, verify_copy
from test_height_links import plan
from test_local_frontages import guidance
from test_south import layer
from test_street_frontages import BLENDER, digest, obstacle_geometry, shell
from test_studies import ROOT, compare_bodies, gis_snapshot, load, scene, verify_city
from test_walk_invariants import solids
from walk import polygon

sys.path.insert(0, str(BLENDER))
from draft_queue import batches
from review_status import current

BATCH = '20261216-nagil-east'
QUEUE = BLENDER/'review-queue'
V28 = QUEUE/'20261216-nagil/baseline'
R2 = QUEUE/BATCH/'r2'
BASE_SHA = '5d8dd839b768855043f0d11c22aa053d1d8e38fc9c6180961bb328acf2ba17df'
QUEUE_SHA = '6833c5898b333a74d641aee0801a934b9b96de746fbb5f0c8da802c182e1590f'
SUMMIT, WHITE, DAON = 'B_13271', 'B_12914', 'B_12678'
# Profile, sign, deck material, local deck elevation, minimum measured
# anchors on v28. Four revised gables retire the legacy service boxes.
SITES = {
    'B_13332': ('nagil_timber_151', '151', 'Paving', 10.971, 150),
    'B_13871': ('nagil_grid_152', '152', 'Paving', 11.062, 140),
    'B_13311': ('nagil154_meditation', '명상공간 · 154', 'Concrete', 9.531, 215),
    DAON: ('nagil156_daon', '156', 'Concrete', 9.531, 220),
    SUMMIT: ('street_relief3', '169', None, None, 36),
    WHITE: ('street_frame3', '171', 'Paving', 9.981, 190),
}
# Envelope centres from the frozen inscriptions, relative to the ENU
# origin and local plinth. 154 has two independent labels in one mesh.
LABELS = {
    'B_13332': [(142.976422, -184.913993, 1.641992)],
    'B_13871': [(146.748180, -172.866241, 1.349000)],
    'B_13311': [(141.794532, -170.543427, 1.344000), (135.796775, -167.440850, 2.924000)],
    DAON: [(131.090551, -164.771479, 1.344000)],
    SUMMIT: [(62.467008, -143.131608, 1.518742)],
    WHITE: [(55.089392, -140.988623, 1.121811)],
}
LAYERS = {'Facade', 'Trim', 'Glazing', 'Detail'}


@cache
def original(path):
    return digest(ROOT/path)


def baseline(before):
    assert digest(V28/'sha256.json') == BASE_SHA, 'changed v28 manifest'
    checks = load(V28/'sha256.json')
    assert digest(R2/'queue.json') == QUEUE_SHA, 'wrong eastern revision'
    queue = load(R2/'queue.json')
    assert digest(V28/'Gwacheon-Real.blend') == checks['Gwacheon-Real.blend']
    assert checks['Gwacheon-Real.blend'] == queue['inputs']['apps/blender/Gwacheon-Real.blend']
    for name in ('map.json', 'Gwacheon.glb', 'walk.json', 'stops.json', 'walk-grid.bin',
                 'generated/map.json', 'generated/meshes.json', 'generated/terrain.json'):
        assert digest(V28/name) == checks[name], (name, 'v28 changed')
        if before and name.startswith('generated/'):
            assert digest(before/name) == checks[name], (name, 'changed GIS input')
    return load(V28/'map.json')


def evidence(k, row, doc, title):
    sign = SITES[k][1]
    assert doc['sign'] == sign
    assert title['street'] == '412904860662' and not int(title['sub'] or 0)
    assert row['address'] == '과천대로6나길 '+title['main'] and title['main'] == sign[-3:]
    assert float(title['height']) == row['height'] and int(title['floors']) == row['floors'] == 4
    gis = doc['gis']
    assert gis['pnu'] == '41290'+title['dong']+'1'+title['lot']+title['lotSub']
    for name in ('register', 'height', 'floors', 'groundM'):
        assert gis[name] == row[name], (k, name)
    for name, target in [('crs','EPSG:5186'), ('origin',[198450,534750]), ('address',row['address']),
                         ('areaM2',row['area']), ('footprintM2',row['area'])]:
        assert gis.get(name, target) == target, (k, name)
    hashes = gis.get('sha256') or {'source/'+n: h for n,h in gis['sourceSHA256'].items()}
    assert {'source/register.csv','source/15146680.zip','source/15144894.zip'} <= hashes.keys()
    for path, value in hashes.items():
        assert original(path) == value, (k, path, 'source changed')
    review = doc['reviewQueue']
    assert review['status'] == 'pending' and not review['blenderChecked']
    assert review['views'] and review['check'] and doc['scope'] == 'visible'
    assert all(doc[n] for n in ('url','view','note','limits','date','otherViews','roofPhoto','rearEvidence'))
    assert doc['groundFit']['baseEmbedM'] == .022
    assert len(doc['obstacles']) == {DAON:2, SUMMIT:1}.get(k, 0)


def records(base, selected):
    original.cache_clear()
    spec = batches()[BATCH]
    assert not spec['keep'] and not spec['bankGrowth']
    queued = {e['id']: e for e in current(BATCH, spec, verify=True)}
    assert list(queued) == list(SITES) and all(e['folder'] == R2 for e in queued.values())
    for k in selected:
        # current also verifies the district, candidate and render digests.
        assert queued[k]['status'] == 'approved', (k, 'no r2 approval')
        decision = load(R2/'decisions'/(k+'.json'))
        assert decision['id'] == k and decision['result'] == 'approved' and decision['renders']
    # Use the avenue binary decoder in a private module. OLD is its target
    # selector, not a list of buildings to alter in the source district.
    path = QUEUE/'20261216-avenue/field/check_copies.py'
    reader_spec = spec_from_file_location('east_district_reader', path)
    reader = module_from_spec(reader_spec)
    reader_spec.loader.exec_module(reader)
    reader.OLD = dict.fromkeys(SITES)
    _, texts, parts = reader.district(R2)
    archived = texts['map.json']['buildings']
    with (ROOT/'source/register.csv').open(encoding='utf-8-sig') as f:
        titles = list(csv.DictReader(f))
    index = {t['id']: t for t in titles}
    assert len(titles) == len(index)
    docs = {}
    for module, stem, ids in spec['sources']:
        group = load(R2/'sources'/(stem+'-review.json'))
        assert set(group) == set(ids)
        for k, doc in group.items():
            old, row = base['buildings'][k], archived[k]
            assert queued[k]['source'] == module and queued[k]['address'] == old['address']
            assert queued[k]['limits'] == doc['limits']
            assert {f for f in old.keys()|row.keys() if old.get(f)!=row.get(f)} == {'observed','architectureReview'}
            arch = row['architectureReview']
            assert arch['districtStudy'] == '2026-12-frontage'
            assert all(value == doc[f] for f,value in arch.items() if f!='districtStudy'), k
            assert row['observed']['sign'] == doc['sign'] and doc['note'] in row['observed']['note']
            evidence(k, old, doc, index[old['register']])
            reader.individual(R2, k, parts[k], np.subtract(old['centroid'], base['origin']))
        docs.update(group)
    return archived, docs


def check_delta(previous, info, selected, archived):
    assert previous.keys() == info.keys()
    assert all(info[f] == previous[f] for f in info if f != 'buildings')
    a, b = previous['buildings'], info['buildings']
    assert a.keys() == b.keys() and len(a) == 435
    changed = {k for k in a if a[k] != b[k]}
    assert changed == set(selected), ('unrequested or missing imports', changed ^ set(selected))
    for k in selected:
        assert b[k] == archived[k], (k, 'map differs from frozen r2')


def check_east_input(base, previous, old):
    # The western subset may be at a newer revision than v28. Require
    # v28 only for the six eastern assemblies, including every attribute.
    for k in SITES:
        assert base['buildings'][k] == previous['buildings'][k], (k, 'eastern input changed')
    with scene(V28) as frozen:
        excluded = {name for glb in (old, frozen) for name,node in glb.nodes.items()
                    if name not in SITES and node.get('extras',{}).get('buildingId') not in SITES}
        print('Unchanged v28 eastern inputs, nodes and triangles:', unchanged(frozen, old, excluded))


def retained(old, new, k):
    # Only 169 keeps its original flat roof and body. The two summit
    # candidates keep hidden service meshes. Four gable recipes remove them.
    def names(glb):
        return {n['name'] for n in glb.parts[k] if n['extras']['layer'] not in LAYERS|{'Sign','Roof'}}
    fixed = names(old)
    if k not in (SUMMIT, WHITE):
        fixed = {n for n in fixed if not n.startswith(k+'_Equipment_')}
    assert fixed == names(new) and k+'_Foundation_Stone' in fixed, (k, fixed ^ names(new))
    if k == SUMMIT:
        fixed.update((k, k+'_Roof_Roof2'))
    for name in fixed:
        a, b = old.nodes[name], new.nodes[name]
        if name != k:
            assert a['extras'] == b['extras'], name
        for (ma,u),(mb,v) in zip(old.triangles(a,0), new.triangles(b,0), strict=True):
            assert ma == mb and np.array_equal(u,v), (name, 'retained triangles')


def roof(k, row, points, footprint, exported):
    h = row['height']
    _, _, deck, level, _ = SITES[k]
    mats = {n.split('_')[-1] for n in points if n.startswith(k+'_Roof_')}
    body = points[k]
    if k == SUMMIT:
        assert mats == {'Roof2'}
        assert np.allclose(points[k+'_Roof_Roof2'][:,2],h+.065,atol=.001,rtol=0)
    else:
        assert mats == {'Zinc',deck} | ({'Roof2'} if k == WHITE else set()), (k,mats)
        assert np.allclose(points[k+'_Roof_'+deck][:,2],level+.019,atol=.001,rtol=0)
        assert abs(body[:,2].max()-h)<.001 and np.any(abs(body[:,2]-level)<.001)
        peak = h+.019 if k == WHITE else h
        assert abs(points[k+'_Roof_Zinc'][:,2].max()-peak)<.001
        if exported:
            t = layer(exported,k,'Roof',row['groundM']-55)
        else:
            # The five new roof finishes are emitted as triangles. Check
            # the real archived corners as well as the exported projection.
            arrays = raw_meshes(R2,k)
            patches = []
            for material in sorted(mats):
                buf, corners = arrays[k+'_Roof_'+material]
                vertices = np.frombuffer(buf,'<f4').reshape(-1,3).astype(float)
                vertices[:,:2] += np.subtract(row['centroid'],[198450,534750])
                patches.append(vertices[np.frombuffer(corners,'<i4')].reshape(-1,3,3))
            t = np.concatenate(patches)
        assert plan(t).symmetric_difference(footprint).area < .04, (k,'roof outline')
        # Every point on the finish must trace back to a roof or deck
        # vertex. 171 lifts the ridge as well, the others cap it at h.
        upper = body[body[:,2] > .01].copy()
        upper[:,2] += .019
        if k!=WHITE:
            upper[:,2] = np.minimum(upper[:,2],h)
        for p in np.unique(t.reshape(-1,3),axis=0):
            assert abs(upper-p).max(axis=1).min()<.0003, (k,'unsupported roof vertex',p)
    assert sh.contains_xy(footprint.buffer(.002), *body[:,:2].T).all(), k


def signs(k, points):
    name = k+'_Sign_'+('Graphite' if k=='B_13871' else 'Frame')
    assert {n for n in points if n.startswith(k+'_Sign_')} == {name}
    pts = points[name]
    hit = np.zeros(len(pts),dtype=bool)
    for center in LABELS[k]:
        select = abs(pts[:,2]-center[2])<.18
        cluster = pts[select]
        assert len(cluster)>50 and not hit[select].any(), (k,center)
        assert np.max(abs((cluster.min(0)+cluster.max(0))*.5-center))<.001, (k,'sign moved')
        hit |= select
    assert hit.all(), k


def curb_check(glb, assets, road, prior, revised):
    # Use both the road union and the visible curb overlay. Check the
    # nearest-ground band separately from the full 1.5 m facade band.
    t = np.concatenate([t[:,:,:2] for _,t in glb.triangles(glb.nodes['Road_Curb'],0)])
    curb = sh.union_all(sh.polygons(t[(t.min(1)<[85,-130]).all(1)&(t.max(1)>[42,-176]).all(1)]))
    interior = road.difference(curb)
    wall = solids(load(assets/'walk.json'))
    depths = []
    for pts in (prior,revised):
        xy = sh.points(pts[pts[:,2]<.35,:2])
        overlap = xy[sh.contains(road,xy)]
        assert len(overlap) and sh.covers(curb,overlap).all(), '169 beyond curb'
        assert sh.contains(wall,overlap).all(), '169 outside existing collision boundary'
        depths.append(float(sh.distance(road.boundary,overlap).max()))
    clear = float(sh.distance(interior,overlap).min())
    margin = float(sh.distance(wall.boundary,overlap).min())
    assert abs(depths[0]-.160005)<.0001 and abs(depths[1]-.039013)<.0001
    assert clear>.28 and margin>.5, (clear,margin)
    print(f'169 below plinth +0.35 m: {depths[0]*1000:.3f} -> {depths[1]*1000:.3f} mm, '
          f'curb only, {clear:.3f} m to non-curb road, {margin:.3f} m inside collision boundary')


def roadside(k, points, row, doc, mesh, ground, roads, prior, glb, assets):
    # Absolute ENU X/Y, plinth-relative Z for all input and archive points.
    def low(data):
        return np.unique(np.concatenate([v[v[:,2]<1.5] for n,v in data.items()
                         if n!=k and n.split('_')[2] in LAYERS]),axis=0)
    near = low(points)
    grade = row['groundM']-55
    gap = near[:,2]+grade-ground.heights(near[:,:2])
    anchors = np.count_nonzero(abs(gap+.022)<.00035)
    assert np.isfinite(gap).all() and anchors >= SITES[k][4], (k, anchors)
    deep = near[gap<-.045]
    if len(deep):
        # Only 169 applies shallow(): at a kerb it uses the lower of
        # the centre and ±0.15 m along the wall. Demand a local seam,
        # not an unconditional allowance for a deeper foundation.
        assert k == SUMMIT and gap.min()>-.167 and len(deep)<=34, (k,gap.min(),len(deep))
        v = np.asarray(mesh['vertices'])[:,:2]
        candidates = []
        for i,j in ((25,24),(3,5),(5,25),(4,3),(9,4)):
            a,b = v[i],v[j]
            u = (b-a)/np.linalg.norm(b-a)
            close = sh.distance(sh.LineString([a,b]),sh.points(deep[:,:2]))<.055
            datum = np.minimum.reduce([ground.heights(deep[:,:2]+d*u) for d in (-.15,0,.15)])
            delta = deep[:,2]+grade-datum
            candidates.append(close & (delta>=-.041) & (delta<=-.015))
        assert np.any(candidates,axis=0).all(), (k,'unexplained deep contact')
    for ring in doc['obstacles']:
        shape = sh.Polygon(ring)
        assert shape.is_valid and shape.area>.01
        assert sh.contains_xy(shape.buffer(.001),*near[:,:2].T).sum()>=3, (k,'missing obstacle')
    # Compare the same height band before and after. Max depth is a
    # horizontal projection of low facade vertices into the road polygon,
    # not the height of a kerb or an intrusion of the complete building.
    x,y = np.subtract(row['centroid'], [198450,534750])
    local = (roads.min(1) <= [x+30,y+30]).all(1) & (roads.max(1) >= [x-30,y-30]).all(1)
    paving = sh.union_all(sh.polygons(roads[local]))
    assert not paving.is_empty
    def depth(xyz):
        p = sh.points(xyz[:,:2])
        inside = p[sh.covers(paving,p)]
        return float(max(sh.distance(inside,paving.boundary), default=0.))
    initial, final = depth(low(prior)), depth(near)
    if k==SUMMIT:
        area = polygon(mesh).intersection(paving).area
        assert abs(area-.000975)<.00001 and abs(initial-.26001)<.0001, (k,area,initial)
        assert .0389<final<.0391 and final<initial, (k,final,initial)
        curb_check(glb,assets,paving,low(prior),near)
        ring, = doc['obstacles']
        assert sh.Polygon(ring).distance(paving)>.80
        print(f'{k} residual body/road area {area:.6f} m², {len(deep)} seam vertices checked')
    else:
        assert final == 0., (k,'unexpected road intrusion',final)
    print(f'{k} ground anchors {anchors}, lowest offset {gap.min()*1000:.2f} mm, '
          f'low facade road depth {initial*1000:.3f} -> {final*1000:.3f} mm')


def walking(assets, rows, footprints, before, docs):
    guidance(assets, rows, footprints, before)
    prior = before or V28
    old = load(prior/'walk.json')
    west,south,east,north = old['bounds']
    grid = np.fromfile(prior/'walk-grid.bin',dtype='u1').reshape(north-south,east-west)
    for k in footprints:
        rings = [sh.Polygon(p) for p in docs[k]['obstacles']]
        if not rings:
            continue
        region = sh.set_precision(sh.union_all(rings),.001).buffer(.94,quad_segs=4)
        x0,y0,x1,y1 = region.bounds
        j,i = np.mgrid[int(y0-south):int(y1-south)+1,int(x0-west):int(x1-west)+1]
        hit = sh.contains_xy(region,i+west+.5,j+south+.5) & (grid[j,i]!=0)
        affected = set(zip(i[hit]+west,j[hit]+south))
        assert affected == ({(122,-162)} if k==DAON else set()), (k,affected)
        grid[j[hit],i[hit]] = 0
    if before:
        new = load(assets/'walk.json')
        assert new['starts']==old['starts'] and load(assets/'stops.json')==load(before/'stops.json')
        assert new['lanes']==old['lanes'], 'pedestrian lane change'
        tail = 1+old['riverWallCount']
        assert new['walls'][-tail:]==old['walls'][-tail:], 'river or outer wall change'
        assert (assets/'walk-grid.bin').read_bytes()==grid.tobytes(), 'unexpected walk cell delta'
    print('Expected blocked cell centres:', [(122.5,-161.5)] if DAON in footprints else [])


def geometry(glb,k,row):
    return {node['name']:np.unique(np.concatenate([t.reshape(-1,3) for _,t in
            glb.triangles(node,row['groundM']-55)]),axis=0) for node in [glb.nodes[k],*glb.parts[k]]}


def verify(before, assets, ids):
    reference = baseline(before)
    archived, docs = records(reference, ids)
    previous = load(before/'map.json') if before else reference
    info = load(assets/'map.json')
    if before:
        check_delta(previous,info,ids,archived)
    keys = ids or list(SITES)
    source = gis_snapshot(V28/'generated')
    footprints = {k:polygon(source[2][k]) for k in keys}
    with scene(before or V28) as old, scene(assets) as glb:
        if before:
            check_east_input(reference,previous,old)
            prior = verify_city(old,previous,*source)
        bodies = verify_city(glb,info,*source)
        if before:
            assert not compare_bodies(previous,prior,info,bodies)
            print('435 GIS bodies verified, unchanged non-target nodes/triangles:',
                  unchanged(old,glb,set(keys)))
        ground = Surface(glb)
        roads = np.concatenate([t[:,:,:2] for _,t in glb.triangles(glb.nodes['Roads'],0)])
        for k in keys:
            row, doc, mesh = info['buildings'][k],docs[k],source[2][k]
            footprint = footprints[k]
            prior = geometry(old,k,previous['buildings'][k])
            points = archive(R2,k,np.subtract(row['centroid'],info['origin']))
            shell(glb,k,row,mesh,footprint,False)
            foundation = k+'_Foundation_Stone'
            positions_match(foundation,points[foundation],prior[foundation])
            if k==SUMMIT or before:
                verify_copy(glb,k,row,points,bool(before))
            if before:
                retained(old,glb,k)
                extra = glb.nodes[k]['extras']
                assert extra['profile']==SITES[k][0] and extra['front_grade_estimate'] and extra['roof_approximate'], k
                assert extra['observed_sign']==doc['sign'] and extra['design_reference']==doc['url'], k
                assert extra['observation_limits']==doc['limits'], k
                obstacle_geometry(glb,k,row,doc)
                points = geometry(glb,k,row)
            signs(k,points)
            roof(k,row,points,footprint,glb if before else None)
            roadside(k,points,row,doc,mesh,ground,roads,prior,glb,assets)
    walking(assets,info['buildings'],footprints,before,docs)
    print('Verified approved subset' if before else 'Preflight only, no approval or transfer',*keys)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--preflight',action='store_true')
    mode.add_argument('--before',type=Path)
    parser.add_argument('--assets',type=Path)
    parser.add_argument('--ids',nargs='+',choices=SITES)
    parser.add_argument('--revision',choices=('r2',),default='r2')
    args = parser.parse_args()
    if not __debug__:
        parser.error('Run without -O. Checks require assertions.')
    if args.preflight and (args.assets or args.ids):
        parser.error('--preflight reads all six frozen r2 candidates against v28')
    if args.before and (not args.assets or not args.ids or len(set(args.ids))!=len(args.ids)):
        parser.error('--before requires --assets and distinct --ids')
    verify(args.before,args.assets or V28,args.ids or [])
