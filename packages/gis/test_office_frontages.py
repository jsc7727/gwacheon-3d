"""Read-only checks for partial 20261216-offices exports.

Run with python -B test_office_frontages.py --preflight [--assets DIR]
or --before OLD --assets NEW [--ids B_11551 ...]. Each directory contains
map.json, Gwacheon.glb, walk.json, walk-grid.bin and stops.json. If present,
OLD/generated/{map,meshes,terrain}.json must match the frozen GIS inputs.
Omit --ids to infer changes. The comparison requires an existing approval
for each imported building. No approvals, edits or renders are produced.
"""
import argparse
from pathlib import Path
import sys

import numpy as np
import shapely as sh

from contact_audit import Surface
from test_district_views import unchanged
from test_height_links import plan
from test_south import layer
from test_street_frontages import BLENDER, digest, retained, walk_checks
from test_studies import ROOT, SRC, compare_bodies, gis_snapshot, load, scene, verify_city
from walk import polygon

BATCH = '20261216-offices'
NORTH, SOUTH = 'B_11551', 'B_11552'
AURORA, GABIA, THE_M, DX, RFHIC = 'B_12091', 'B_12873', 'B_12651', 'B_12851', 'B_12307'
# Register height, floors, export profile, roof zones, ground obstacles, sign.
# The two titles for Gabia have separate storey counts on one GIS polygon.
EXPECTED = {
    NORTH: (68.89, 15, 'dtech', 13, 0, 'D TECH TOWER · A TWOSOME PLACE'),
    SOUTH: (68.89, 15, 'dtech', 13, 0, ''),
    AURORA: (31., 6, 'aurora_square', 9, 31, 'GATE 2'),
    GABIA: (32.43, None, 'gabia', 0, 17, 'gabia · G · COMMA · SOLDAM · Gabia P >>'),
    THE_M: (74.9, 15, 'tealBase', 4, 5, 'THE M · CU · 등촌샤브칼국수'),
    DX: (67.34, 15, 'columns', 5, 3, '거북재한의원 · DXTOWER'),
    RFHIC: (60.95, 12, 'panelGlass', 8, 0, 'RFHIC · GS25 · PARIS BAGUETTE · P · IN'),
}
KEEP = {'B_12873_Sign_PearlWhite', 'B_12651_Sign_Frame', 'B_12651_Sign_Obsidian',
        'B_12851_Sign_Frame'}
# Material and local height ranges include pre-existing lettering.
BANDS = {
    NORTH: [('Frame',4.08,4.5), ('Obsidian',64.1,65.55)],
    SOUTH: [],
    AURORA: [('Frame',3.09,3.66)],
    GABIA: [('PearlWhite',28.7,31.35), ('Frame',3.14,4.26), ('Frame',5.87,6.53)],
    THE_M: [('Frame',4.19,4.8), ('Obsidian',11.65,12.4)],
    DX: [('Frame',4.22,5.04), ('Brass',3.43,3.78)],
    RFHIC: [('Navy',3.67,4.43), ('Navy',50,60), ('Frame',3.29,3.75), ('Frame',3.74,4.36)],
}
# Ground ledge, sample materials, minimum split edges. The final pair is
# a distinctive assembly contributed by this study, independent of signs.
FRONTS = {
    NORTH: ('Facade', {'Pane3','Smoked'}, 2300, 'Detail', 'Steel', 2700),
    SOUTH: ('Facade', {'Pane3','Smoked'}, 2300, 'Detail', 'Light', 230),
    AURORA: ('Facade', {'Pane3','Smoked'}, 1800, 'Elevation', 'Alu', 21000),
    GABIA: ('Glazing', {'Pane3','Smoked'}, 500, 'Detail', 'Alu', 6000),
    THE_M: ('Glazing', {'Pane3','Smoked'}, 160, 'Detail', 'Zinc', 132),
    DX: ('Glazing', {'Pane1','Pane3','Smoked'}, 470, 'Detail', 'PearlWhite', 96),
    RFHIC: ('Facade', {'Pane3'}, 1100, 'Detail', 'Light', 396),
}


def records(buildings, before):
    sys.path.insert(0, str(BLENDER))
    from review_status import current
    batch = load(BLENDER/'review-queue/batches.json')[BATCH]
    assert set(batch['keep']) == KEEP and not batch['bankGrowth'], 'changed office scope'
    queue = {item['id']: item for item in current(BATCH, batch)}
    assert queue.keys() == EXPECTED.keys() == BANDS.keys() == FRONTS.keys()
    folder = queue[NORTH]['folder']
    inputs = load(folder/'queue.json')['inputs']
    for name in ('map.json','meshes.json','terrain.json','gardens.json','roof-plan.json'):
        expected = inputs['packages/gis/generated/'+name]
        assert digest(SRC/name) == expected, ('changed GIS source',name)
        if before and (before/'generated'/name).is_file():
            assert digest(before/'generated'/name) == expected, ('old GIS mismatch',name)
    specs = {}
    for module, source, keys in batch['sources']:
        for path in (BLENDER/(module+'.py'), ROOT/(source+'-review.json')):
            sha = inputs[path.relative_to(ROOT.parents[1]).as_posix()]
            assert digest(path) == digest(folder/'sources'/path.name) == sha, path.name
        docs = load(folder/'sources'/(source+'-review.json'))
        assert docs.keys() == set(keys) and not docs.keys() & specs.keys(), source
        assert all(queue[k]['source'] == module for k in keys)
        specs.update(docs)
    for key, (h,floors,_,zones,count,sign) in EXPECTED.items():
        b, spec = buildings[key], specs[key]
        assert (b['height'],b['floors']) == (h,floors), key
        assert b.get('roofEvidence',{}).get('zones',0) == zones, key
        assert spec['scope'] == 'visible' and spec['sign'] == sign, key
        assert all(spec[f] for f in ('url','view','note','date','limits','otherViews',
                                     'rearEvidence','groundFit','estimatesM')), key
        shapes = [sh.Polygon(r) for r in spec.get('obstacles',())]
        assert len(shapes) == count and all(p.is_valid and p.area>0 for p in shapes), key
    gabia = buildings[GABIA]
    assert len(gabia['register'].split(',')) == 2
    assert [(b['unit'],b['floors'],b['height']) for b in gabia['units']] == [
        ('A동',6,32.43), ('B동',4,32.43)]
    return queue, specs


def selected(before, after, requested, queue):
    assert before.keys() == after.keys()
    for field in before.keys()-{'buildings'}:
        assert before[field] == after[field], ('unrelated map change', field)
    a, b = before['buildings'], after['buildings']
    assert a.keys() == b.keys() and len(a) == 435, 'district ID set'
    changed = {k for k in a if a[k] != b[k]}
    assert changed, 'no imported buildings'
    assert changed <= EXPECTED.keys(), ('unrelated changes', changed-EXPECTED.keys())
    if requested:
        assert changed == set(requested), ('selection mismatch', changed ^ set(requested))
    for key in changed:
        entry = queue[key]
        assert entry['status'] == 'approved', (key,'not approved')
        folder = entry['folder']
        decision = load(folder/'decisions'/f'{key}.json')
        for image, sha in decision['renders'].items():
            path = (folder/image).resolve()
            assert path.is_relative_to((folder/'renders'/key).resolve()), (key, 'render path')
            assert digest(path) == sha, (key, 'render changed', image)
        for field in (a[key].keys() | b[key].keys())-{'architectureReview','observed'}:
            assert field in a[key] and a[key][field] == b[key][field], (key, field)
    return sorted(changed)


def provenance(glb, key, row, spec):
    arch, obs, extra = row['architectureReview'], row['observed'], glb.nodes[key]['extras']
    assert arch['districtStudy'] == '2026-12-frontage' and extra['profile'] == EXPECTED[key][2], key
    for field in ('scope','url','date','view','limits','groundFit','estimatesM','obstacles',
                  'rearEvidence','roofPhoto','displayName','viewStart'):
        assert arch.get(field) == spec.get(field), (key,field)
    assert extra['design_reference'] == spec['url'] and extra['observation_limits'] == spec['limits'], key
    assert extra['roof_approximate'] and spec['note'] in obs['note'], key
    assert all(v in obs['otherViews'] for v in spec['otherViews']), key
    assert obs['sign'] == spec['sign'] == extra.get('observed_sign',''), key
    if key in (NORTH,SOUTH):
        assert extra['dtech_frontage_estimated'] and extra['dtech_ground_bays'] == (
            231 if key == NORTH else 221), key
    elif key == AURORA:
        assert extra['frontage_estimate'], key
    elif key == RFHIC:
        assert extra['rfhic_front_grade_estimated'], key
    else:
        assert extra['front_grade_estimate'], key
    if key == THE_M:
        assert extra['north_slot_count'] == 11
    if key == DX:
        assert extra['dx_front'] == 'North retail, east lobby, south return'


def shell(glb, key, row, footprint):
    grade, h = row['groundM']-55, row['height']
    obj = glb.nodes[key]
    assert obj['extras'].get('roof_zone_count',0) == EXPECTED[key][3], key
    assert any(n['extras']['layer']=='RoofStudy' for n in glb.parts[key]) == bool(EXPECTED[key][3]), key
    body = np.concatenate([t for _,t in glb.triangles(obj,grade)])
    base = body[body[:,:,2].max(axis=1)<.001]
    cap = body[body[:,:,2].min(axis=1)>.001]
    for label, t in (('base',base),('top',cap)):
        assert plan(t).symmetric_difference(footprint).area < .04, (key,label)
    foundation = layer(glb,key,'Foundation',grade)
    z = foundation[:,:,2]
    assert z.min()<0 and abs(z.max()-.015)<.001, (key,'plinth')
    top = foundation[(z>.014).sum(axis=1)==2]
    rim = sh.multilinestrings(top[top[:,:,2]>.014][:,:2].reshape(-1,2,2))
    assert rim.hausdorff_distance(footprint.boundary)<.002 and abs(rim.length-footprint.length)<.01, key
    roof = layer(glb,key,'Roof',grade)
    def level(t, z):
        return plan(t[(np.abs(t[:,:,2]-z)<.001).all(axis=1)])
    if key in (NORTH,SOUTH,AURORA,RFHIC):
        low = {NORTH:9.2,SOUTH:9.2,AURORA:.4,RFHIC:12.4}[key]
        lift = {NORTH:.021,SOUTH:.021,AURORA:.025,RFHIC:.065}[key]
        bottom = level(cap,low)
        assert level(cap,h).symmetric_difference(level(roof,h+lift)).area < .02, (key,'high roof')
        if key == AURORA:
            origin = np.subtract(row['centroid'],[198450,534750])
            court = sh.Polygon(np.asarray([(-23,-2),(-17,-24),(2,-28),(8,4)])+origin)
            assert bottom.symmetric_difference(court).area < .01, 'court base'
            assert plan(roof).intersection(court).area < .01, 'covered court'
        else:
            assert bottom.symmetric_difference(level(roof,low+lift)).area < .02, (key,'podium')
    else:
        assert np.allclose(roof[:,:,2],h+.065,atol=.001,rtol=0), (key,'roof level')
    return z.min()


def fixed_parts(old, new, key):
    # Body, plinth, roof skin, rooftop studies, plant and equipment.
    retained(old,new,key)
    def names(glb):
        result = set()
        for n in glb.parts[key]:
            group, name = n['extras']['layer'], n['name']
            if (name in KEEP or group in ('Entry','Aerial','Planting') or
                (key == AURORA and group == 'Detail') or
                (key in (NORTH,SOUTH) and (group == 'Elevation' or
                 name.startswith((key+'_Detail_Leaf',key+'_Detail_Earth',key+'_Detail_Plaza'))))):
                result.add(name)
        return result
    first,last = names(old),names(new)
    assert first == last, (key,'retained layers',first ^ last)
    for name in first:
        a,b = old.nodes[name],new.nodes[name]
        assert a['extras']['buildingId'] == b['extras']['buildingId'] == key
        for (ma,u),(mb,v) in zip(old.triangles(a,0),new.triangles(b,0),strict=True):
            assert ma==mb and u.shape==v.shape and np.allclose(u,v,atol=.0001,rtol=0), name


def shop_shift(old, new, grade, spec):
    # RFHIC and GS25 share a Navy mesh. Only the lower lettering moves.
    shift = np.asarray(spec['estimatesM']['signMoveENU'])
    expected = layer(old,RFHIC,'Sign',grade,{'Navy'}).copy()
    actual = layer(new,RFHIC,'Sign',grade,{'Navy'})
    low = expected[:,:,2].max(axis=1)<5
    assert low.sum()==1512 and (~low).sum()==672, 'original Navy lettering'
    assert np.allclose(shift,[5.12552702,.2484966],atol=1e-6,rtol=0)
    expected[low,:,:2] += shift
    assert expected.shape==actual.shape and np.allclose(expected,actual,atol=.00012,rtol=0), 'GS25 translation'


def signs(glb, key, row, footprint):
    names = {n['name'] for n in glb.parts[key] if n['extras']['layer']=='Sign'}
    required = {key+'_Sign_'+mat for mat,_,_ in BANDS[key]}
    assert names == required, (key,'sign layers',names ^ required)
    if not names:
        return
    grade = row['groundM']-55
    for mat,lo,hi in BANDS[key]:
        z = layer(glb,key,'Sign',grade,{mat})[:,:,2]
        band = z[((z>=lo)&(z<=hi)).all(axis=1)]
        assert len(band)>=4 and np.ptp(band)>.04, (key,'sign band',mat,lo,hi)
    letters = layer(glb,key,'Sign',grade).reshape(-1,3)
    assert 0 < letters[:,2].min() < letters[:,2].max() < row['height'], (key,'sign height')
    # DX lettering projects from the canopy edge rather than the lobby wall.
    reach = 3.8 if key==DX else 2.5
    assert sh.contains_xy(footprint.buffer(reach),*letters[:,:2].T).all(), (key,'detached sign')


def slots(glb, grade, spec):
    # Inspect the first teal pane of each of the eleven vertical strips.
    a,b = np.array([[-408.855,506.233],[-441.082,515.983]])
    direction = (b-a)/np.linalg.norm(b-a)
    t = layer(glb,THE_M,'Facade',grade,{'Teal'})
    z = t[:,:,2]
    lower = t[(abs(z.min(axis=1)-5.083)<.001)&(abs(z.max(axis=1)-7.46)<.001)]
    assert len(lower)==22, 'The M north strip count'
    x = (lower[:,:,:2]-a) @ direction
    centres = np.sort((x.max(axis=1)+x.min(axis=1))*.5)
    assert np.allclose(centres,np.repeat(spec['estimatesM']['slotCentresFromEast'],2),
                       atol=.001,rtol=0), 'The M north strip positions'


def contact(glb, key, row, spec, surface):
    glass, mats, minimum, group, mat, count = FRONTS[key]
    grade = row['groundM']-55
    assert len(layer(glb,key,group,grade,{mat})) >= count, (key,'missing assembly',group,mat)
    if key == THE_M:
        slots(glb,grade,spec)
    # Select short, segmented lower edges of tall panes, excluding door
    # handles, upper windows, kerb caps and independent stair treads.
    fit = spec['groundFit']
    tris = layer(glb,key,glass,0,mats)
    tris = tris[np.ptp(tris[:,:,2],axis=1)>1.]
    edges = np.stack((tris,np.roll(tris,-1,axis=1)),axis=2).reshape(-1,2,3)
    width = np.linalg.norm(edges[:,1,:2]-edges[:,0,:2],axis=1)
    foot = edges[(width>.01)&(width<=fit['sampleMaxSpacingM']+.001)
                 &(edges[:,:,2].max(axis=1)<grade+.22)]
    assert len(foot) >= minimum, (key,'missing sill sections',len(foot))
    xyz = np.linspace(foot[:,0],foot[:,1],9)
    ground = surface.heights(xyz[:,:,:2].reshape(-1,2)).reshape(xyz.shape[:2])
    if key in (NORTH,SOUTH,AURORA,THE_M):
        ground = np.minimum(ground,grade)
    gap = xyz[:,:,2]-ground
    assert np.isfinite(gap).all() and gap.max()<.005 and gap.min()>-.05, (key,gap.min(),gap.max())
    assert np.max(np.abs(gap[[0,-1]]+fit['baseEmbedM'])) < .004, (key,'sill inset')
    print(f'{key}: {len(foot)} lower edges, gap {gap.min()*1000:.1f} to {gap.max()*1000:.1f} mm')


def obstacle_geometry(glb, key, row, spec):
    if not spec.get('obstacles'):
        return
    # Aurora stores its street fixtures in Elevation to keep the interior
    # courtyard separate. Check low physical geometry as well as walk loops.
    t = np.concatenate([tri for n in glb.parts[key]
                        if n['extras']['layer'] in ('Facade','Trim','Detail','Elevation')
                        for _,tri in glb.triangles(n,row['groundM']-55)]).reshape(-1,3)
    low = t[t[:,2]<1.5,:2]
    for i,ring in enumerate(spec['obstacles']):
        hit = sh.contains_xy(sh.Polygon(ring).buffer(.012),*low.T)
        assert len(np.unique(low[hit],axis=0)) >= 3, (key,'missing ground obstacle',i)


def verify(before, assets, requested):
    info = load(assets/'map.json')
    buildings = info['buildings']
    queue, specs = records(buildings, before)
    previous = load(before/'map.json') if before else None
    ids = selected(previous,info,requested,queue) if before else (requested or list(EXPECTED))
    source = gis_snapshot(SRC)
    footprints = {k:polygon(source[2][k]) for k in ids}
    with scene(assets) as new:
        bodies = verify_city(new,info,*source)
        assert KEEP <= new.nodes.keys(), ('missing retained letters',KEEP-new.nodes.keys())
        bottom = {k:shell(new,k,buildings[k],footprints[k]) for k in ids}
        if before:
            with scene(before) as old:
                prior = verify_city(old,previous,*source)
                assert not compare_bodies(previous,prior,info,bodies)
                nodes, triangles = unchanged(old,new,set(ids))
                print(f'435 bodies checked, {nodes} unchanged nodes ({triangles} triangles)')
                for key in ids:
                    base = shell(old,key,previous['buildings'][key],footprints[key])
                    assert abs(base-bottom[key]) < .002, (key,'foundation moved')
                    fixed_parts(old,new,key)
                    if key==RFHIC:
                        shop_shift(old,new,buildings[key]['groundM']-55,specs[key])
            surface = Surface(new)
            for key in ids:
                row, spec = buildings[key], specs[key]
                provenance(new,key,row,spec)
                signs(new,key,row,footprints[key])
                contact(new,key,row,spec,surface)
                obstacle_geometry(new,key,row,spec)
    walk_checks(assets,buildings,footprints,before)
    if before:
        print('Verified approved office map changes:', ', '.join(ids))
    else:
        print(f'Preflight only: {len(specs)} archived studies, 435 existing bodies. No import verified.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--preflight', action='store_true', help='check sources and the current map')
    mode.add_argument('--before', type=Path, help='asset snapshot immediately before this import')
    parser.add_argument('--assets', type=Path, default=ROOT.parent/'assets', help='candidate map export')
    parser.add_argument('--ids', nargs='+', choices=EXPECTED, help='require exactly these changed IDs')
    args = parser.parse_args()
    if not __debug__:
        parser.error('Run without -O. Checks require assertions.')
    if args.ids and len(args.ids) != len(set(args.ids)):
        parser.error('Repeated building ID')
    verify(args.before,args.assets,args.ids)
