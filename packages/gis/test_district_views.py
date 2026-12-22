"""Check the 19 reviewed assemblies against the pre-edit city and municipal shells.

uv run --locked test_district_views.py --before /tmp/gc8/before
The baseline contains map.json, Gwacheon.glb and generated GIS snapshots.
This checks geometric consistency and traceability, not visual authenticity.
"""
import argparse
from collections import defaultdict
from pathlib import Path

import numpy as np
import shapely as sh

from test_height_links import plan
from test_studies import ROOT, SRC, compare_bodies, gis_snapshot, load, scene, verify_city


GROUPS = {
    'grandrev': {*range(11954,11961),13031},
    'lecento': set(range(11691,11697)),
    'business-street': {13591,12832,12811},
    'gwacheon-gate': {14091,14092},
}
# Municipal 701–707 in ID order. Plan labels and facade observations are
# separate evidence, never keys with which to move a municipal footprint.
PLAN = {f'B_{11954+i}': f'{unit}동' for i,unit in enumerate((702,703,701,705,704,707,706))}
FIELD = {'B_11956':'701동', 'B_11959':'707동', 'B_11960':'706동'}
PROFILE = {'B_14092':'decentro_1','B_14091':'decentro_2'}
Z_EPS = .002


def reviews():
    result = {}
    for group,numbers in GROUPS.items():
        rows = load(ROOT/(group+'-review.json'))
        assert set(rows)=={f'B_{n}' for n in numbers}, (group, 'review IDs')
        for key,row in rows.items():
            assert key not in result and row['scope'] in ('visible','complex'), key
            assert row['date'] and row['note'] and row['limits'] and row['otherViews'], key
            assert row['url'].startswith('https://'), key
            result[key] = (group,row)
    assert len(result)==19
    return result


def unchanged(old,new,selected):
    """Compare every triangle corner, allowing only equivalent vertex splits."""
    def retained(glb):
        return {k:v for k,v in glb.nodes.items() if k not in selected
                and v.get('extras',{}).get('buildingId') not in selected}
    first,last = retained(old),retained(new)
    assert first.keys()==last.keys(), ('unexpected node changes',first.keys()^last.keys())
    count = 0
    for name,node in first.items():
        revised = last[name]
        assert node.get('translation')==revised.get('translation'), (name,'translation')
        assert node.get('extras',{})==revised.get('extras',{}), (name,'metadata')
        left = old.doc['meshes'][node['mesh']]['primitives']
        right = new.doc['meshes'][revised['mesh']]['primitives']
        for a,b in zip(left,right,strict=True):
            assert a.get('mode',4)==b.get('mode',4)==4, name
            assert old.doc['materials'][a['material']]['name']==new.doc['materials'][b['material']]['name'], name
            assert a['attributes'].keys()==b['attributes'].keys(), (name,'attribute set')
            i,j = old.read(a['indices']).ravel(),new.read(b['indices']).ravel()
            assert len(i)==len(j) and len(i)%3==0, (name,'faces')
            count += len(i)//3
            same = np.array_equal(i,j)
            for attr in a['attributes']:
                u,v = old.read(a['attributes'][attr]),new.read(b['attributes'][attr])
                if not (same and np.array_equal(u,v)):
                    assert np.array_equal(u[i],v[j]), (name,attr,'triangle corners')
    return len(first),count


def provenance(key,group,spec,b,extras):
    doc,obs = b['architectureReview'],b['observed']
    for field in ('url','view','scope','date','limits','estimatesM','unitConflict','planFloors','planUnit','fieldUnit'):
        if field in spec:
            assert doc[field]==spec[field], (key,field)
    assert spec['note'] in obs['note'] and all(v in obs['otherViews'] for v in spec['otherViews']), key
    assert extras['design_reference']==spec['url'] and extras['observation_limits']==spec['limits'], key
    assert extras['profile']==PROFILE.get(key,group.replace('-','_')), (key,'profile')
    assert extras['roof_approximate'], key
    assert spec['sign']==obs['sign']==extras.get('observed_sign',''), (key,'sign')
    if key in PLAN:
        assert b['unit']==f'{701+int(key[2:])-11954}동' and b['unit']!=PLAN[key], key
        assert doc['unitConflict'] is True and extras['unitConflict'], key
        assert doc['planUnit']==extras['planUnit']==PLAN[key], key
        assert doc['planFloors']==extras['planFloors'], key
        assert doc.get('fieldUnit')==extras.get('fieldUnit')==FIELD.get(key), key
        assert (spec['sign']+'동' if spec['sign'] else None)==FIELD.get(key), key
    elif key=='B_13031':
        assert not doc['unitConflict'] and doc['planUnit']==b['unit'], key
    if group=='lecento':
        assert extras['residential_stacks']>0 and extras['residential_units']>0, key
    if key in PROFILE:
        assert doc['roofPhoto'] and b['roofEvidence']['status']=='held', key
        for prop,field in [('court','court'),('residence','residenceRoof'),('office','officeRoof')]:
            assert abs(extras[prop+'_estimate_m']-spec['estimatesM'][field])<Z_EPS,key


def tiers(key,record,height):
    levels = record.get('estimatesM',{})
    if key in PROFILE:
        return [levels['court'],levels['residenceRoof'],levels['officeRoof'],round(height-.34,3),height]
    if key=='B_11696':
        return [levels['lowRoof'],levels['middleRoof'],height]
    if key=='B_13591':
        return [levels['retailTop'],levels['middleTop'],height]
    if key=='B_12811':
        return [levels['rampTop'],levels['lobbyTop'],height]
    return [height]


def check_geometry(glb,key,b,mesh,levels):
    grade = b['groundM']-55
    vertices = np.asarray(mesh['vertices'])
    base = [face for face in mesh['faces'] if len(face)==3 and vertices[face,2].max()==0]
    outline = plan(vertices[base])
    body = np.concatenate([v for _,v in glb.triangles(glb.nodes[key],grade)])
    z = body[:,:,2]
    for mask in (z.max(axis=1)<Z_EPS, z.min(axis=1)>Z_EPS):
        delta = plan(body[mask]).symmetric_difference(outline).area
        assert delta<.04, (key,'outline change (m²)',delta)
    caps = body[(np.ptp(z,axis=1)<Z_EPS)&(z.min(axis=1)>Z_EPS)]
    shelves = {}
    for level in levels:
        tiles = caps[np.abs(caps[:,0,2]-level)<Z_EPS]
        assert len(tiles), (key,'missing roof level',level)
        shelves[level] = plan(tiles)
    assert sh.union_all(list(shelves.values())).symmetric_difference(outline).area<.04,(key,'roof coverage')
    layers = defaultdict(list)
    for node in glb.parts[key]:
        for _,tris in glb.triangles(node,grade):
            layers[node['extras']['layer']].append(tris)
    assert {'Roof','Foundation','Facade'}<=layers.keys(), (key,sorted(layers))
    assert not {'Entry','Equipment'} & layers.keys(), key
    assert ('Sign' in layers)==bool(b['observed']['sign']), (key,'unsubstantiated or missing sign')
    assert ('RoofStudy' in layers)==(b.get('roofEvidence',{}).get('status')=='observed'), key
    foundation = np.concatenate(layers['Foundation'])
    edges = np.stack([foundation,np.roll(foundation,-1,axis=1)],axis=2).reshape(-1,2,3)
    rim = sh.union_all(sh.linestrings(edges[edges[:,:,2].min(axis=1)>0,:,:2]))
    assert sh.hausdorff_distance(rim,outline.boundary)<.004, (key,'foundation alignment')
    assert abs(rim.length-outline.length)<.04 and foundation[:,:,2].min()<0,key
    if 'Sign' in layers:
        xyz = np.concatenate(layers['Sign']).reshape(-1,3)
        assert 0<xyz[:,2].min()<xyz[:,2].max()<b['height'], (key,'sign height')
        assert sh.contains_xy(outline.buffer(4),*xyz[:,:2].T).all(), (key,'detached lettering')
    # A roof finish is slightly lifted to prevent z-fighting. The Decentro
    # screen has a bare top lip above the last finished recessed surface.
    finish = np.concatenate(layers['Roof'])
    covered = np.zeros(len(finish),dtype=bool)
    for level in levels[:-1] if key in PROFILE else levels:
        offset = finish[:,:,2]-level
        mask = (offset.min(axis=1)>0)&(offset.max(axis=1)<.07)
        assert mask.any(), (key,'missing finish at',level)
        surface = plan(finish[mask])
        assert surface.difference(shelves[level].buffer(.002)).area<.04, (key,'floating roof finish',level)
        if len(levels)>1:
            assert surface.symmetric_difference(shelves[level]).area<.04, (key,'incomplete roof finish',level)
        covered |= mask
    assert covered.all(), (key,'unmatched roof finish')
    if 'RoofStudy' in layers:
        points = np.concatenate(layers['RoofStudy']).reshape(-1,3)
        options = np.zeros(len(points),dtype=bool)
        for level,polygon in shelves.items():
            # Check each actual roof level, not just the top of the tower.
            support = polygon.buffer(.005)
            sh.prepare(support)
            options |= (sh.contains_xy(support,*points[:,:2].T)
                        & (points[:,2]>=level-Z_EPS) & (points[:,2]<level+4.1))
        assert options.all(), (key,'roof equipment outside supporting slab',int((~options).sum()))
    return sum(len(t) for values in layers.values() for t in values)


def verify(before,assets):
    from test_traffic import check_markings, check_poles
    records = reviews()
    previous,info = load(before/'map.json'),load(assets/'map.json')
    changes = {k for k,v in previous['buildings'].items() if info['buildings'].get(k)!=v}
    assert changes==set(records), ('unexpected map metadata changes',changes^set(records))
    original = gis_snapshot(before/'generated')
    current = gis_snapshot(SRC)
    assert original[0]==current[0] and original[2]==current[2], 'GIS footprint or title changed'
    assert np.array_equal(original[1]['grid'],current[1]['grid']), 'terrain grid changed'
    with scene(before) as old, scene(assets) as new:
        a = verify_city(old,previous,*original)
        b = verify_city(new,info,*current)
        assert not compare_bodies(previous,a,info,b)
        print('435 GIS records, grades and footprints preserved')
        nodes,triangles = unchanged(old,new,records)
        print('Unchanged outside 19 assemblies:',nodes,'nodes,',triangles,'triangles')
        street = load(SRC/'street.json')
        terrain = load(SRC/'terrain.json')
        check_markings(street,terrain,new)
        check_poles(street,terrain,new,load(assets/'walk.json'))
        homes = 0
        for key,(group,spec) in records.items():
            row,extras = info['buildings'][key],new.nodes[key]['extras']
            provenance(key,group,spec,row,extras)
            if group=='lecento':
                homes += extras['residential_units']
            levels = tiers(key,spec,row['height'])
            total = check_geometry(new,key,row,current[2][key],levels)
            print(key,extras['profile'],levels,total,'detail triangles')
        assert homes==584, ('Le Cento unit count',homes)
        print('Checked 19 assemblies, 7 conflicting plan units, 3 observed field numbers and 584 Le Cento units')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--before',type=Path,required=True)
    parser.add_argument('--assets',type=Path,default=ROOT.parent/'assets')
    args = parser.parse_args()
    verify(args.before,args.assets)
