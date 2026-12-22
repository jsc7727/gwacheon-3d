"""Fit the two published site plans and reviewed open-space polygons to the city TIN.

Run after terrain.py. All input coordinates are in metres relative to the
EPSG:5186 district origin. Plans identify uses, never surveyed clearances or
individual tree locations. The building and road sources take precedence.
"""
import json
import math
import hashlib
from collections import defaultdict
from pathlib import Path

import numpy as np
import shapely as sh
from shapely import affinity
from terrain import X,Y,sample
from walk import polygon,polygons,read,root,src

LEVEL=-.025
SEED=165071
SITES=('lecento','grandrev')
SURFACES=('deck','play','court','water','plaza','walk','drive','trail','sand','bed','grove','lawn','park','green')
MATERIALS=dict(deck='Clay',play='Aqua',court='Green',water='Riverbed',plaza='Plaza',
               walk='Walk',drive='Paving',trail='Sand',sand='Sand',bed='Park',
               grove='Park',lawn='Lawn',park='Park',green='Lawn')


def clean(geom,minimum=.02):
    if not geom.is_valid:geom=sh.make_valid(geom)
    return sh.union_all([p for p in polygons(geom) if p.area>minimum],grid_size=.001)


def union(items):
    return clean(sh.union_all(items,grid_size=.001))


def draw_plan(spec,limit):
    areas=defaultdict(list)
    play=[]
    for r in spec['areas']:
        k=r['kind']
        assert k in SURFACES,k
        p=clean(sh.Polygon(r['ring'],r.get('holes',[]))).intersection(limit)
        if p.area<.2:continue
        areas[k].append(p)
        if k=='play' and r.get('model'):
            play.append((p,r['model']))
    for r in spec.get('paths',[]):
        k=r['kind']
        assert k in SURFACES and 0<r['width']<22,(k,r['width'])
        line=sh.LineString(r['line'])
        areas[k].append(line.buffer(r['width']/2,quad_segs=3).intersection(limit))
    return areas,play


def fit_play(poly,name,alt):
    # Maximise an inscribed footprint. Never extend an assembly into a path.
    if name=='zipline':name='forest'
    limits={'train':(5.8,3.5,7.8),'tower':(8,4.9,11.5),'forest':(8,5,13.0)}
    l,w,max_l=limits[name]
    candidates=[]
    for p in sorted(polygons(poly),key=lambda q:-q.area):
        if p.area<l*w:continue
        sh.prepare(p)
        pts=np.asarray(p.minimum_rotated_rectangle.exterior.coords)[:3]
        dx,dy=max(np.diff(pts,axis=0),key=np.linalg.norm)
        initial=math.atan2(dy,dx)
        # Test the interior and nearby points in the original metric frame.
        c=np.array(p.centroid.coords[0])
        base=[p.centroid.coords[0],sh.maximum_inscribed_circle(p).coords[0]]
        x0,y0,x1,y1=p.bounds
        samples=[(x,y) for x in np.arange(x0+l*.15,x1,.65) for y in np.arange(y0+w*.25,y1,.65)]
        base+=sorted(samples,key=lambda a:math.hypot(*(c-a)))[:550]
        for delta in (0,15,-15,30,-30,45,-45,60,90):
            angle=initial+math.radians(delta)
            co,si=math.cos(angle),math.sin(angle)
            offsets=np.array([[u*co-v*si,u*si+v*co] for u,v in
                            [(-l/2,-w/2),(l/2,-w/2),(l/2,w/2),(-l/2,w/2)]])
            centers=np.asarray(base)
            for scale in np.linspace(max_l/l,1.,14):
                if candidates and candidates[0][0]>=scale:break
                ok=sh.covers(p,sh.polygons(centers[:,None,:]+offsets*scale))
                if not ok.any():continue
                x,y=centers[ok][0]
                candidates=[(scale,[x,y,alt(x,y),angle,l*scale,w*scale,name])]
                break
    if not candidates:
        raise ValueError(f'No fit for {name} at {poly.bounds}, {poly.area:.1f} m2')
    return candidates[0][1]


def footprint(row):
    x,y,z,a,l,w,*_=row
    return affinity.rotate(sh.box(x-l/2,y-w/2,x+l/2,y+w/2),a,use_radians=True)


def drape(grid,paints):
    # Match ground.conform: each 10 m square is split SW to NE. Subdivide
    # along that exact diagonal before assigning heights, including the borders.
    xy=np.stack([X,Y],axis=2).reshape(-1,2)
    stride=X.shape[1]
    start=np.arange(X.size).reshape(X.shape)[:-1,:-1].reshape(-1,1)
    tin=sh.polygons(xy[np.concatenate([start+[0,1,stride+1],start+[0,stride+1,stride]])])
    tree=sh.STRtree(tin)
    result={}
    for mat,parts in paints.items():
        region=union(parts)
        if region.area<.01:continue
        p=np.array(list(polygons(sh.set_precision(region,0))))
        targets,source=tree.query(p,predicate='intersects')
        pieces=sh.intersection(tin[source],p[targets],grid_size=0)
        if mat=='Aqua':
            # Subdivide the safety surfacing for local grading. All reference
            # vertices stay on the original terrain before the pad adjustment.
            tiles=[]
            for part in polygons(region):
                x,y,a,b=part.bounds
                u,v=np.meshgrid(np.arange(math.floor(x),a,.5),np.arange(math.floor(y),b,.5))
                tiles.extend(sh.box(u.ravel(),v.ravel(),u.ravel()+.5,v.ravel()+.5))
            tiles=np.asarray(tiles)
            ix,jx=sh.STRtree(tiles).query(pieces,predicate='intersects')
            pieces=sh.intersection(pieces[ix],tiles[jx],grid_size=0)
        tri=sh.get_parts(sh.constrained_delaunay_triangles(pieces))
        tri=tri[sh.area(tri)>1e-7]
        assert abs(sh.area(tri).sum()-region.area)<.015,(mat,region.area,sh.area(tri).sum())
        xyz=sh.get_coordinates(sh.orient_polygons(tri)).reshape(-1,4,2)[:,:3]
        pts,ix=np.unique(xyz.reshape(-1,2).round(5),axis=0,return_inverse=True)
        z=sample(grid,*pts.T)+LEVEL
        result[mat]=[np.column_stack([pts,z.round(5)]).tolist(),ix.reshape(-1,3).tolist()]
    return result


def pads(layer,play,levels,outline):
    # Blend each raised rubber pad into the sloped plaza. The source TIN
    # is retained for testing. Reuse the same lifted mesh in both engines.
    verts,faces=layer
    xyz=np.asarray(verts).copy()
    points=sh.points(xyz[:,:2])
    margin=sh.distance(points,outline.boundary)
    for row,(_,top) in zip(play,levels,strict=True):
        reach=sh.distance(points,footprint(row))
        transition=np.minimum(4.5,reach+margin)
        weight=np.clip(1-reach/np.maximum(transition,.001),0,1)
        weight=weight*weight*(3-2*weight)
        weight[margin<.002]=0
        xyz[:,2]+=np.maximum(0.,top-.045-xyz[:,2])*weight
    return [xyz.round(5).tolist(),faces]


def plant(areas,alt,unavailable):
    rng=np.random.default_rng(SEED)
    plantable=areas['grove']
    # Individual positions and sizes are deterministic estimates, restricted
    # to the canopy symbols on the plan. Reserve sight lines at entrances.
    safe=plantable.buffer(-.45,quad_segs=3).difference(unavailable)
    sh.prepare(safe)
    trees=[]
    for zone in sorted(polygons(safe),key=lambda p:(p.bounds[0],p.bounds[1])):
        x,y,a,b=zone.bounds
        for _ in range(min(20000,math.ceil(zone.area*1.7)+24)):
            px,py=rng.uniform(x,a),rng.uniform(y,b)
            if not sh.contains_xy(zone,px,py):continue
            scale=rng.uniform(.58,.96)
            if any((px-i)**2+(py-j)**2<(2.65*(scale+s))**2 for i,j,_,s in trees):continue
            trees.append([round(px,4),round(py,4),round(alt(px,py)-.08,5),round(scale,5)])
            if len(trees)>900:raise ValueError('Check grove boundaries')
    # Low planting follows the bed edge. Keep gaps at the path junctions.
    rows=[]
    beds=union([areas['bed'],areas['grove']]).difference(unavailable.buffer(-1.25))
    walking=union([areas[k] for k in ('walk','drive','plaza','trail','deck','play','court')])
    border=walking.buffer(1.7,quad_segs=3)
    sh.prepare(beds)
    sh.prepare(border)
    trunks=sh.union_all([sh.Point(x,y).buffer(.82,quad_segs=3) for x,y,_,_ in trees])
    for p in sorted(polygons(beds.buffer(-.64,quad_segs=2)),key=lambda p:p.bounds):
        line=p.exterior
        for d in np.arange(.2,line.length-2.6,2.68):
            a,b=line.interpolate(d),line.interpolate(d+2.43)
            x,y=(a.x+b.x)*.5,(a.y+b.y)*.5
            length=a.distance(b)
            if length<1.95 or not sh.contains_xy(border,x,y):continue
            angle=math.atan2(b.y-a.y,b.x-a.x)
            row=[x,y,alt(x,y),angle,length,.76,rng.uniform(.52,.78)]
            shape=footprint(row)
            if not beds.covers(shape) or trunks.intersects(shape):continue
            if any(math.hypot(i-x,j-y)<2.28 for i,j,*_ in rows):continue
            rows.append(row)
    return trees,rows


def build():
    terrain=read('terrain.json')
    grid=np.asarray(terrain['grid'])
    def alt(x,y):return float(sample(grid,np.asarray(x),np.asarray(y)))+LEVEL
    raw=read('street.json')
    city=read('map.json')
    meshes={m['name']:m for m in read('meshes.json')}
    blocks=union([polygon(meshes[k]) for k in city['buildings']])
    roads=union([polygon(m) for m in [*meshes.values(),*raw['overlays']]
                 if m['name'].startswith(('Road','Width','Highway'))])
    rivers=sh.from_wkb((src/'river-corridor.wkb').read_bytes())
    window=sh.box(*np.subtract(city['bounds'],np.tile(city['origin'],2)))
    reserved=union([roads.buffer(.09,quad_segs=2),blocks.buffer(.17,quad_segs=2),
                    rivers.buffer(.09,quad_segs=2)])
    space=clean(window.difference(reserved))
    sources={}
    collection=defaultdict(list)
    play=[]
    specs=[]
    for label in SITES:
        path=root/(label+'-garden.json')
        spec=json.loads(path.read_text())
        boundary=clean(sh.Polygon(spec['boundary']))
        assert boundary.area>15000
        areas,parts=draw_plan(spec,clean(boundary.intersection(space)))
        for key,value in areas.items():collection[key]+=value
        specs.append(boundary)
        play+=parts
        sources[label]=dict(name=spec['name'],sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            paths=len(spec['paths']),areas=len(spec['areas']))
    lh=root/'source/lh-open-space.json'
    if lh.exists():
        doc=json.loads(lh.read_text())
        # A land-use boundary describes a planned green space, not a tree
        # survey. Keep infrastructure and site plans, and infer no fixtures.
        available=space.difference(union(specs))
        areas,_=draw_plan(doc,available)
        for key,value in areas.items():collection[key]+=value
        sources['lh']=dict(sha256=hashlib.sha256(lh.read_bytes()).hexdigest(),areas=len(doc['areas']))
    zones={}
    covered=sh.Polygon()
    paints=defaultdict(list)
    for key in SURFACES:
        zone=clean(union(collection[key]).difference(covered))
        zones[key]=zone
        if zone.is_empty:continue
        covered=union([covered,zone])
        mat=MATERIALS[key]
        if key in ('walk','drive','plaza','water','play','court','deck','trail'):
            width={'plaza':.43,'drive':.24,'water':.26,'play':.21,'deck':.16}.get(key,.13)
            face=clean(zone.buffer(-width,quad_segs=2))
            trim=clean(zone.difference(face))
            border={'walk':'Concrete','drive':'Stone','water':'Riprap','play':'Sand',
                    'court':'Frame','deck':'Earth','trail':'Curb','plaza':'Curb'}[key]
            paints[border].append(trim)
            paints[mat].append(face)
        else:
            paints[mat].append(zone)
    equipment=[fit_play(p.intersection(zones['play']).buffer(-1.24),name,alt) for p,name in play]
    # The grade grid is too coarse to resolve individual flat play pads.
    # Keep the ground mesh intact, support each pad on the highest sampled
    # point and extend its retaining plinth below the lowest terrain point.
    levels=[]
    for row in equipment:
        shape=footprint(row)
        points=sh.get_coordinates(shape.segmentize(.12))
        elevations=sample(grid,*points.T)+LEVEL
        levels.append([round(elevations.min()-.25,4),round(elevations.max()+.04,4)])
    poles=union([sh.Point(*p['xy']).buffer(3.,quad_segs=3) for p in raw['trees']+raw['lamps']])
    unavailable=union([blocks.buffer(3.25,quad_segs=3),roads.buffer(2.4,quad_segs=3),
                       rivers.buffer(2.5,quad_segs=3),poles])
    trees,hedges=plant(zones,alt,unavailable)
    def rounded(row):return [round(i,5) if not isinstance(i,str) else i for i in row]
    layers=drape(grid,paints)
    formed=pads(layers['Aqua'],equipment,levels,union(paints['Aqua']))
    summary=dict(sources=sources,areaM2={k:round(p.area,2) for k,p in zones.items()},
                 plantingCount=len(trees),hedgeCount=len(hedges),playgrounds=[r[-1] for r in equipment],
                 status='plan',limits='분양 배치도와 공개 사진을 참고한 조경 추정. 보행로 폭, 단차, 수목 위치·크기와 시설 세부는 실측하지 않았다. 놀이대 주위에는 경사를 완화한 추정 조성고를 적용했다.')
    data=dict(summary=summary,layers=layers,gardenSurface=formed,trees=trees,details=dict(
        levels=levels,hedges=[rounded(row) for row in hedges],play=[rounded(row) for row in equipment]),
        regions={k:sh.to_geojson(g) for k,g in zones.items() if not g.is_empty})
    (src/'gardens.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n')
    print(summary,'Surface triangles',sum(len(f) for _,f in layers.values()))
    return data


def navigation(data):
    zones={key:sh.from_geojson(poly) for key,poly in data['regions'].items()}
    paths=union([zones[k] for k in ('walk','trail','plaza','deck','drive') if k in zones])
    soft=union([zones[k] for k in ('bed','grove','lawn','green','park') if k in zones])
    blocked=[footprint(row) for k in ('play','hedges') for row in data['details'][k]]
    if 'water' in zones:blocked.append(zones['water'])
    return paths,soft,blocked


if __name__=='__main__':build()
