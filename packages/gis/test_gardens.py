"""Audit the garden-only city revision without writing project data.

uv run --locked test_gardens.py --before /tmp/gc10/before [--packed]
Use --baseline-only before generation, --plans-only after GIS, or --packed
after the shared build to check the UE transform table as well as the GLB.
"""
import argparse
import hashlib
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import shapely as sh

from gardens import footprint
from terrain import sample
from test_district_views import unchanged
from test_studies import ROOT, SRC, gis_snapshot, load, scene, verify_city
from walk import polygon

LAYERS = {'GardenGround', 'GardenParts', 'Grove'}
LEVEL = -.025
EPS = .002


def equal_xyz(actual, expected, label, tol=EPS):
    a, b = np.asarray(actual), np.asarray(expected)
    assert a.shape == b.shape and a.size, (label, a.shape, b.shape)
    err = np.abs(a-b)
    assert np.max(err) <= tol, (label, 'max absolute error', float(np.max(err)))


def baseline(folder):
    """Exercise the read-only baseline pipeline before a new GLB exists."""
    with scene(folder) as original:
        ids = verify_city(original, load(folder/'map.json'), *gis_snapshot(folder/'generated'))
        assert all(n.get('extras',{}).get('layer') not in LAYERS for n in original.nodes.values())
        nodes, faces = unchanged(original, original, set())
    print('Baseline:', len(ids), 'GIS records,', nodes, 'nodes,', faces, 'triangles')


def retained(before, assets, src, new, summary):
    previous = load(before/'map.json')
    info = load(assets/'map.json')
    assert info['publicRealm'].pop('gardens') == summary, 'map garden provenance'
    assert info == previous, 'unexpected change outside publicRealm.gardens'
    a,b = gis_snapshot(before/'generated'), gis_snapshot(src)
    assert a[0] == b[0] and a[2] == b[2], 'GIS map or footprints changed'
    assert np.array_equal(a[1]['grid'], b[1]['grid']), 'terrain changed'
    with scene(before) as old:
        verify_city(old, previous, *a)
        verify_city(new, info, *b)
        added = new.nodes.keys()-old.nodes.keys()
        layers = {name:new.nodes[name].get('extras',{}).get('layer') for name in added}
        assert set(layers.values()) == LAYERS, ('unexpected new layers',set(layers.values()))
        for name, layer in layers.items():
            assert name.startswith(layer+'_') and 'buildingId' not in new.nodes[name]['extras'],name
        count,faces = unchanged(old,new,added)
        assert count == len(old.nodes), 'an original mesh escaped comparison'
    print('Unchanged: 435 buildings,', count, 'original nodes,', faces, 'triangles')
    return layers


def exclusion_masks(src):
    """Independent metric clearance tests including unextruded footprints."""
    meshes = load(src/'meshes.json')+load(src/'street.json')['overlays']
    buildings = [polygon(m) for m in meshes if m['name'].startswith('B_')]
    assert len(buildings) == 435
    roads = [polygon(m) for m in meshes if m['name'].startswith(('Road','Width','Highway'))]
    assert roads
    rivers = sh.from_wkb((src/'river-corridor.wkb').read_bytes())
    # Prepare the complete setback once instead of recomputing the distance
    # to the district-wide road mesh for every planting triangle.
    masks = {}
    for name,geometry,margin in (('building',sh.union_all(buildings),.12),
                                 ('road',sh.union_all(roads),.06),('river',rivers,.06)):
        masks[name] = geometry.buffer(margin-EPS,quad_segs=12)
        sh.prepare(masks[name])
    return masks


def clearance(masks, shapes, group):
    for name,mask in masks.items():
        hits = np.flatnonzero(sh.intersects(mask,shapes))
        if hits.size:
            raise AssertionError((group,name,'insufficient clearance',shapes[hits[0]].bounds))


def check_plan(data,src):
    grid = np.asarray(load(src/'terrain.json')['grid'])
    masks = exclusion_masks(src)
    summary = data['summary']
    zones = {k:sh.from_geojson(r) for k,r in data['regions'].items()}
    assert summary['limits'] and summary['sources'] and summary['status']=='plan'
    for label,item in summary['sources'].items():
        path = ROOT/'source/lh-open-space.json' if label=='lh' else ROOT/(label+'-garden.json')
        assert hashlib.sha256(path.read_bytes()).hexdigest()==item['sha256'], (label,'source')
    for name,area in summary['areaM2'].items():
        assert abs(zones.get(name,sh.Polygon()).area-area)<.01, (name,'region area')
    layers = {}
    for mat,(vertices,faces) in data['layers'].items():
        pts,ix = np.asarray(vertices),np.asarray(faces)
        assert ix.ndim==2 and ix.shape[1]==3 and ix.min()>=0 and ix.max()<len(pts),mat
        tris = pts[ix]
        # A vertex-only test misses a triangle spanning the terrain diagonal.
        for q in (pts,tris.mean(axis=1),((tris+np.roll(tris,-1,axis=1))*.5).reshape(-1,3)):
            equal_xyz(q[:,2],sample(grid,*q[:,:2].T)+LEVEL,(mat,'TIN'),.0001)
        patches = sh.polygons(tris[:,:,:2])
        assert sh.area(patches).min()>0, (mat,'collapsed face')
        clearance(masks,patches,mat)
        if mat=='Aqua':
            raised,shared=data['gardenSurface']
            raised=np.asarray(raised)
            assert np.array_equal(shared,ix) and np.array_equal(raised[:,:2],pts[:,:2])
            rise=raised[:,2]-pts[:,2]
            assert np.isfinite(rise).all() and rise.min()>=0 and 0<rise.max()<2.8
            # No new step at the unsurfaced boundary.
            edges=np.sort(np.vstack([ix[:,[0,1]],ix[:,[1,2]],ix[:,[2,0]]]),axis=1)
            edge,count=np.unique(edges,axis=0,return_counts=True)
            assert np.max(rise[edge[count==1]])<.002
            for row,(_,top) in zip(data['details']['play'],data['details']['levels'],strict=True):
                covered=sh.contains_xy(footprint(row),*raised[:,:2].T)
                assert covered.any() and np.min(raised[covered,2])>=top-.046
            tris=raised[ix]
        layers[mat]=tris
    trees = np.asarray(data['trees'])
    assert trees.shape==(summary['plantingCount'],4) and len(trees)>0
    assert np.isfinite(trees).all() and np.all(trees[:,3]>0)
    xy = trees[:,:2]
    equal_xyz(trees[:,2],sample(grid,*xy.T)+LEVEL-.08,'tree ground',.0001)
    assert sh.contains_xy(zones['grove'],*xy.T).all(), 'tree beyond designated planting area'
    clearance(masks,sh.buffer(sh.points(xy),.16),'tree trunk')
    details = data['details']
    assert len(details['hedges']) == summary['hedgeCount']
    assert [p[-1] for p in details['play']] == summary['playgrounds']
    obstacles = []
    for name in ('play','hedges'):
        for row in details[name]:
            x,y,z,angle,length,width,_ = row
            box = footprint(row)
            assert box.is_valid and length>0 and width>0, row
            assert abs(z-sample(grid,x,y)-LEVEL)<.0001,(name,row,'ground')
            if name=='play':
                assert zones['play'].buffer(EPS).covers(box), ('playground placement',row)
            obstacles.append(box)
    assert obstacles and layers
    clearance(masks,np.asarray(obstacles),'garden equipment')
    print('Validated TIN and clearances:',sum(map(len,layers.values())),'triangles,',
          len(trees),'trees,',len(obstacles),'hedges and play areas')
    return layers,trees,obstacles,zones,masks


def check_new_meshes(glb,added,assets,layout):
    ground,trees,obstacles,_,masks = layout
    parts = defaultdict(dict)
    ranges = load(assets/'fbx-ranges.json')
    for name,layer in added.items():
        node = glb.nodes[name]
        (material,tris), = glb.triangles(node,0)
        assert material not in parts[layer], (layer,material)
        parts[layer][material] = tris
        if layer=='Grove':
            assert not any(name in entries for entries in ranges.values()), (name,'duplicate FBX tree')
        else:
            first,count = ranges[material][name]
            assert first>=0 and 0<count<=len(tris), (name,'missing FBX range')
    assert parts['GardenGround'].keys()==ground.keys(), 'surface material coverage'
    for mat,actual in parts['GardenGround'].items():
        equal_xyz(actual,ground[mat],('GLB ground',mat))
    # Test the exported hardware as well as its declared collision boxes.
    # A vertical face projects to a line, so use each projected convex hull.
    for material,tris in parts['GardenParts'].items():
        clearance(masks,sh.convex_hull(sh.polygons(tris[:,:,:2])),('GLB equipment',material))
    # Each trunk has two pentagonal rings. Recover position, height and
    # scale in ENU using GLB indices, independently of the UE exporter.
    bark = parts['Grove']['Bark'].reshape(len(trees),30,3)
    low = bark[:,:,2].min(axis=1)
    bottom = np.abs(bark[:,:,2]-low[:,None])<EPS
    assert (bottom.sum(axis=1)==15).all(), 'grove topology'
    equal_xyz(bark[bottom].reshape(-1,15,3).mean(axis=1),trees[:,:3],'GLB tree roots')
    equal_xyz(np.ptp(bark[:,:,2],axis=1),trees[:,3]*3.64,'GLB tree scales')
    leaves = sum(len(tri) for mat,tri in parts['Grove'].items() if mat.startswith('Leaf'))
    assert leaves==96*len(trees), ('missing tree crowns',leaves)
    # Every listed fixture must have actual geometry at its own location.
    xyz = np.concatenate(list(parts['GardenParts'].values())).reshape(-1,3)
    points = sh.STRtree(sh.points(xyz[:,:2]))
    for box in obstacles:
        ids = points.query(box,predicate='intersects')
        assert len(ids)>0 and np.ptp(xyz[ids,2])>.1, ('missing fixture',box.bounds)
    print('Verified new GLB meshes and FBX ranges:',len(added))


def check_walk(before,assets,layout):
    _,trees,obstacles,zones,_ = layout
    walk = load(assets/'walk.json')
    old = load(before/'walk.json')
    for field in ('bounds','origin','datumM','step','zMM','riverSurface','channels'):
        assert walk[field]==old[field], ('walking geometry',field)
    v,i=walk['gardenSurface']
    equal_xyz(np.asarray(v)[i],layout[0]['Aqua'],'garden support heights',1.e-6)
    equal_xyz(walk['gardenTrees'],trees,'web tree list',1.e-6)
    poles = [p[:2] for p in walk['poles'] if p[2]==.16]
    equal_xyz(poles,trees[:,:2],'collision poles',1.e-6)
    assert Counter(tuple(p) for p in walk['poles'] if p[2]!=.16)==Counter(map(tuple,old['poles']))
    solids = [sh.Polygon(np.asarray(ring).reshape(-1,2)) for ring in walk['walls'][:-1]]
    walls = sh.STRtree(solids)
    blocked = list(obstacles)
    if 'water' in zones:
        blocked.extend(sh.get_parts(zones['water']))
    # Collision loops include holes. Count containing rings mod 2 instead
    # of treating courtyards inside an outer perimeter as blocked.
    centres = [p.representative_point() for p in blocked if not p.is_empty]
    rows = walls.query(centres,predicate='within')[0]
    assert np.all(np.bincount(rows,minlength=len(centres))%2==1), 'missing garden collision loop'
    west,south,east,north = map(int,walk['bounds'])
    grid = np.fromfile(assets/'walk-grid.bin',dtype='u1').reshape(north-south,east-west)
    xy = np.vstack([trees[:,:2],sh.get_coordinates(centres)])
    c,r = np.floor(xy-[west,south]).astype(int).T
    assert ((0<=c)&(c<grid.shape[1])&(0<=r)&(r<grid.shape[0])).all()
    assert (grid[r,c]==0).all(), 'walkable cell at a garden obstacle'
    stops = load(assets/'stops.json')
    assert stops.keys()==walk['starts'].keys() and len(stops)==435
    objects = sh.STRtree([*blocked,*sh.buffer(sh.points(trees[:,:2]),.16+.08)])
    for label,points in [('starts',walk['starts']),('stops',stops),('views',walk['viewStarts'])]:
        for key,p in points.items():
            assert not len(objects.query(sh.Point(p[:2]),predicate='dwithin',distance=.355)), (key,label,'garden collision')
    print('Verified Web/UE shared collision geometry and 435 spawn/stop pairs')


def check_packed(assets,trees):
    packed = load(assets/'dist/zelkova-ue.json')
    count = len(trees)
    assert packed['gardenCount']==count
    assert len(packed['instances'])==packed['streetCount']+packed['forestCount']+count
    x,y,z,scale=trees.T
    yaw = -np.rad2deg(x+y)
    yaw -= 360*np.floor(yaw/360+.5)
    expected = np.column_stack((x*100,-y*100,z*100,yaw,scale))
    equal_xyz(packed['instances'][-count:],expected,'UE cm transforms',1.e-5)
    print('Verified',count,'UE garden instance positions, yaw and scale')


def verify(args):
    if args.baseline_only:
        return baseline(args.before)
    data = load(args.generated/'gardens.json')
    layout = check_plan(data,args.generated)
    if args.plans_only:
        return
    with scene(args.assets) as glb:
        added = retained(args.before,args.assets,args.generated,glb,data['summary'])
        check_new_meshes(glb,added,args.assets,layout)
    check_walk(args.before,args.assets,layout)
    if args.packed:
        check_packed(args.assets,layout[1])


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--before',type=Path,required=True)
    parser.add_argument('--assets',type=Path,default=ROOT.parent/'assets')
    parser.add_argument('--generated',type=Path,default=SRC)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--baseline-only',action='store_true')
    mode.add_argument('--plans-only',action='store_true')
    mode.add_argument('--packed',action='store_true')
    verify(parser.parse_args())
