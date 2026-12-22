"""Check road markings, signal hardware, walk poles and retained plinths.

uv run --locked test_traffic.py --plans-only
uv run --locked test_traffic.py --before /tmp/gc7/before
The first invocation never opens a stale GLB or walk export.
"""
import argparse
from collections import Counter
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from shapely.affinity import translate

from road_audit import ORIGIN, canonical, records
from test_studies import ROOT, SRC, load, scene

sys.path.insert(0, str(ROOT.parents[1] / 'apps/blender'))
import signals

REVISED = {'B_431', 'B_432'}
CROSS = {'white':'Cross', 'yellow':'Yellow'}
PAINT = {'Cross','Yellow','Frame','Concrete','Stripe','Dash'}


def surface(tris):
    parts = sh.polygons(tris[:,:,:2])
    return sh.union_all(parts[sh.area(parts)>1.e-9])


def check_markings(street, terrain, glb):
    """Registered white bars and extra white/yellow bars share some materials."""
    masks = {}
    selected = {m['name']:m for m in street['overlays']
                if m['name'].startswith(('Road_','Width_')) and m['material'] in PAINT}
    is_mark = lambda name: name.startswith(('Road_','Width_')) and name.split('_',1)[1] in PAINT
    assert selected.keys() == {n for n in terrain['layers'] if is_mark(n)}, 'terrain paint layers'
    if glb:
        assert selected.keys() == {n for n in glb.nodes if is_mark(n)}, 'GLB paint layers'
    for name, overlay in selected.items():
        mat = overlay['material']
        verts,faces = terrain['layers'][name]
        tris = np.asarray(verts)[np.asarray(faces)]
        if glb:
            (material,actual), = glb.triangles(glb.nodes[name],0.)
            assert mat == material, (name,mat,material)
            assert np.array_equal(canonical(tris),canonical(actual)), (name,'draped triangles')
            tris = actual
        painted = surface(tris)
        raw = surface(np.asarray(overlay['vertices'])[np.asarray(overlay['faces'])])
        # Coordinates have been rounded to 1e-5 m in the TIN, then float32.
        assert raw.symmetric_difference(painted).area < .001*raw.length, (name,'wrong plan')
        masks[mat] = masks.get(mat,sh.Polygon()).union(painted)
    assert PAINT <= masks.keys()
    registered = {r.FTR_IDN:translate(p,-ORIGIN[0],-ORIGIN[1])
                  for r,p in records(15129910,'TRL_PDCR_AS')}
    selected_ids = set(street['crossings'])
    assert selected_ids <= registered.keys()
    extra = street['traffic']['crossings']
    review = load(ROOT/'signal-review.json')
    expected = Counter((key,spec['color']) for key,spec in review['reviews'].items()
                       if spec['walk'] for _ in spec['approaches'])
    assert Counter((row['junction'],row['color']) for row in extra) == expected
    loops = [sh.Polygon(row['loop']) for row in extra]
    planned = sh.union_all(loops)
    assert abs(planned.area-sum(p.area for p in loops)) < .001, 'overlapping estimated crossings'
    official = sh.union_all([registered[k] for k in selected_ids])
    assert planned.intersection(official).area < .001, 'estimate overlaps selected survey'
    for row,loop in zip(extra,loops,strict=True):
        color = row['color']
        assert row['estimated'] is True
        own = loop.intersection(masks[CROSS[color]])
        other = loop.intersection(masks[CROSS['yellow' if color=='white' else 'white']])
        # Stripe width is about half the repeated step. Avoid accepting
        # a single stray dash inside the polygon as a complete crossing.
        assert .35 < own.area/loop.area < .62, (row['junction'],color,'missing crossing')
        assert other.area < .01, (row['junction'],'opposite colour')
    surveyed = masks['Cross'].difference(planned)
    for ident,poly in registered.items():
        painted = surveyed.intersection(poly)
        assert (painted.area>.1) == (ident in selected_ids), (ident,'surveyed crossing')
    all_walk = official.union(planned)
    assert masks['Cross'].difference(all_walk.buffer(.01)).area < .01, 'unassigned white bars'
    assert masks['Yellow'].difference(planned.buffer(.01)).area < .01, 'unassigned yellow bars'
    for kind in ('Frame','Stripe','Dash','Concrete'):
        assert masks[kind].area > 0, kind
        overlap = masks[kind].intersection(all_walk.buffer(-.01)).area
        assert overlap < .01, (kind,'crossing intrusion',overlap)
    print('Crossings',len(selected_ids),'official;',dict(Counter(r['color'] for r in extra)),
          'estimated. Stop bars and median areas (m²)',round(masks['Frame'].area,2),round(masks['Concrete'].area,2))


def check_poles(street, terrain, glb, walk):
    """Reconcile site coordinates and ground elevations with actual mast bases."""
    traffic = street['traffic']
    sites = terrain['signals']
    assert [{k:v for k,v in s.items() if k!='z'} for s in sites] == traffic['sites']
    assert sites and all(site['heads'] for site in sites)
    xy = np.array([(s['x'],s['y']) for s in sites])
    assert len(np.unique(xy,axis=0))==len(sites)
    places = {r['id']: r['xy'] for r in load(ROOT/'signal-review.json')['signals'] if r['status']=='mapped'}
    assert all(s['estimatedPosition']==(s['sourceId'] is None) for s in sites)
    assert {s['sourceId']:[s['x'],s['y']] for s in sites if s['sourceId'] is not None} == places
    uv = (xy-terrain['origin'])/terrain['step']
    ix,iy = np.floor(uv).astype(int).T
    u,v = uv.T - np.array([ix,iy])
    grid = np.asarray(terrain['grid'])
    grade = ((1-np.maximum(u,v))*grid[iy,ix]+np.minimum(u,v)*grid[iy+1,ix+1]
             +np.maximum(0,u-v)*grid[iy,ix+1]+np.maximum(0,v-u)*grid[iy+1,ix])
    height = np.array([s['z'] for s in sites])
    assert np.allclose(height,grade-.08,atol=.000051,rtol=0), 'mast root above or below grade'

    design = {}
    def add(layer,mat,pts,faces):
        assert layer=='Signals' and mat not in design
        # A material batch may include points used only by another material.
        used = np.unique(np.fromiter((i for f in faces for i in f),dtype=np.int64))
        design[mat] = (np.unique(np.asarray(pts,dtype=np.float32)[used],axis=0),
                       sum(len(f)-2 for f in faces))
    signals.build(sites,add)
    if glb:
        nodes = [n for n in glb.nodes.values() if n.get('extras',{}).get('layer')=='Signals']
        assert {n['name'] for n in nodes} == {'Signals_'+mat for mat in design}, 'missing mast component'
        for node in nodes:
            (mat,tri), = glb.triangles(node,0.)
            assert node['name'] == 'Signals_'+mat
            points,count = design[mat]
            actual = np.unique(tri.reshape(-1,3).astype(np.float32),axis=0)
            assert len(tri)==count and np.array_equal(actual,points), (mat,'signal shape mismatch')
            design[mat] = actual,count
    # The octagonal concrete foundation has a separate upper and lower ring.
    # Check each surveyed and estimated pole independently, not just the total.
    feet = design['Concrete'][0].astype(float)
    assert len(feet)==16*len(sites)
    for pos,z in zip(xy,height,strict=True):
        delta = feet[:,:2]-pos
        near = np.linalg.norm(delta,axis=1) < signals.BASE_RADIUS+.001
        anchor = feet[near]
        assert len(anchor)==16 and np.allclose(anchor[:,:2].mean(axis=0),pos,atol=.0001,rtol=0), pos
        assert np.allclose([anchor[:,2].min(),anchor[:,2].max()],[z-.21,z+.074],atol=.0001,rtol=0), pos
    if walk is not None:
        collisions = Counter((x,y) for x,y,r in walk['poles'] if r==.28)
        assert collisions == Counter(map(tuple,xy)), 'walk.json mast collisions (0.28 m)'
    print('Verified',len(sites),'masts,',len(places),'official positions,',
          dict(Counter(h['type'] for s in sites for h in s['heads'])))


def check_buildings(before, assets, current):
    old_info, info = load(before/'map.json'), load(assets/'map.json')
    left,right = old_info['buildings'],info['buildings']
    assert left.keys()==right.keys() and REVISED <= right.keys()
    assert old_info['origin']==info['origin']==list(ORIGIN)
    def geometry(data,node):
        return canonical(np.concatenate([t for _,t in data.triangles(node,0.)]))
    with scene(before) as old:
        for key in right:
            assert all(left[key][n]==right[key][n] for n in ('centroid','area','height','register')), key
            if key in REVISED:
                continue
            a,b = old.nodes[key],current.nodes[key]
            assert a['translation']==b['translation'], (key,'origin')
            assert left[key]['groundM']==right[key]['groundM'], (key,'grade')
            assert np.array_equal(geometry(old,a),geometry(current,b)), (key,'body')
            def plinths(data):
                return {p['name']:geometry(data,p) for p in data.parts.get(key,[])
                        if p['extras']['layer']=='Foundation'}
            old_base,new_base = plinths(old),plinths(current)
            assert old_base.keys()==new_base.keys() and bool(new_base)==bool(right[key]['height']), key
            for name in old_base:
                assert np.array_equal(old_base[name],new_base[name]), (key,name,'plinth')
    print('Verified', len(right)-len(REVISED), 'preserved building bodies, grades and foundations')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plans-only', action='store_true', help='Before the city GLB is exported')
    parser.add_argument('--before', type=Path, help='Previous assets containing map.json and Gwacheon.glb')
    parser.add_argument('--assets', type=Path, default=ROOT.parent/'assets')
    args = parser.parse_args()
    street, terrain = load(SRC/'street.json'),load(SRC/'terrain.json')
    if args.plans_only:
        check_markings(street,terrain,None)
        check_poles(street,terrain,None,None)
        print('Plans only. The GLB and walk.json have not been checked.')
    else:
        if not args.before:
            parser.error('--before is required for an exported comparison')
        with scene(args.assets) as glb:
            check_markings(street,terrain,glb)
            check_poles(street,terrain,glb,load(args.assets/'walk.json'))
            check_buildings(args.before,args.assets,glb)


if __name__=='__main__':
    main()
