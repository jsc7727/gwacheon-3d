"""Shared metre-space walking boundaries derived from the city GIS and grade."""
from pathlib import Path
import json
import math
from urllib.parse import urlparse,parse_qs
import shapely as sh
from shapely.ops import nearest_points
import numpy as np
from fixture_review import omitted

root=Path(__file__).resolve().parent
src=root/'generated'
assets=root.parent/'assets'

# The nine frontage sets with collision polygons in the v17 release.
# Their union with the city was simplified once. A new polygon added before
# that step can change the start vertex of an unrelated boundary and make
# Douglas-Peucker drop a different corner, even hundreds of metres away.
V17_COLLISIONS=frozenset(('B_10191','B_6359','B_11211','B_12151','B_13072',
                           'B_12211','B_12092','B_12456','B_12872'))


def collision_union(blocks,beds,additions):
    base=sh.union_all([p.buffer(.56,quad_segs=2) for p in blocks.values()]+beds)
    stable=sh.set_precision(base.simplify(.045),.001)
    if not additions:
        return stable
    # Later reviewed obstacles are small and already polygonal. Use the
    # same millimetre precision, without simplifying the surrounding city.
    details=sh.set_precision(sh.union_all(additions),.001)
    return sh.union(stable,details,grid_size=.001)


def read(name):return json.loads((src/name).read_text())


def polygon(m):
    points=np.asarray(m['vertices'])
    faces=np.array([f for f in m['faces'] if len(f)==3 and (points[f,2]==points[0,2]).all()])
    return sh.union_all(sh.polygons(points[faces,:2]))


def polygons(shape):
    if shape.geom_type=='Polygon':yield shape
    elif hasattr(shape,'geoms'):
        for item in shape.geoms:yield from polygons(item)


def rings(shape):
    for poly in polygons(shape):
        for ring in (poly.exterior,*poly.interiors):
            yield np.round(sh.get_coordinates(ring),3).ravel().tolist()


def frontage_obstacles(blocks):
    """Ground projections only, in the same edge frames as the Blender studies."""
    def frame(key,a,b):
        edge=sh.LineString([a,b])
        assert blocks[key].boundary.buffer(.002).covers(edge),key
        along=np.subtract(b,a)/edge.length
        normal=np.array([along[1],-along[0]])
        def box(l,r,near,far):
            return sh.Polygon([a+along*u+normal*v for u,v in
                               ((l,near),(r,near),(r,far),(l,far))])
        return box,edge.length

    # Gail hall steps and fenced side yard. Neither changes the legal footprint.
    if 'B_494' in blocks:
        box,_=frame('B_494',(108.671,439.705),(91.267,438.991))
        yield box(9.36,13.25,0.,1.75)
        yield sh.Polygon(np.array([(9.81,-10.34),(12.20,-12.76),(11.52,-2.12)])
                         +np.array([101.054,427.419]))
    # Keep the space between the two stone piers at Schur 310 clear.
    if 'B_1952' in blocks:
        box,w=frame('B_1952',(771.007,723.105),(760.928,721.415))
        # Keep both low planting beds out of pedestrian and route cells.
        yield box(.22,2.44,.19,1.44)
        yield box(w-2.44,w-.22,.19,1.44)
        for x in (w/2-2.17,w/2+2.17):
            yield box(x-.413,x+.413,.19,1.316)


def riverside(terrain,overlays):
    """Return bank barriers and low paths, with all bridge decks cut out."""
    deck=sh.from_wkb((src/'river-bridges.wkb').read_bytes())
    sand=polygon(overlays['River_Sand']).difference(deck)
    closed=[polygon(overlays[k]) for k in ('River_Stone','River_Curb','River_Concrete')]
    for strip in terrain['riverside']:
        if strip['kind'] not in ('rail','blocks'):continue
        left=np.asarray(strip['left'])[:,:2]
        right=np.asarray(strip['right'])[:,:2]
        if strip['kind']=='rail':
            # Posts and the three horizontal rails follow the strip midpoint.
            closed.append(sh.LineString((left+right)*.5).buffer(.15,quad_segs=4))
        else:
            closed.append(sh.make_valid(sh.Polygon(np.vstack([left,right[::-1]]))))
    # Block steep bank triangles and clipped ends using the final elevation,
    # so the gently sloped approaches still connect to their footways.
    for key in ('River_Lawn','River_Sand'):
        vertices,faces=terrain['layers'][key]
        tri=np.asarray(vertices)[faces]
        normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        steep=np.hypot(normal[:,0],normal[:,1])>.40*np.abs(normal[:,2])
        if key=='River_Sand':
            # At a tight inside bend a 4 cm wide triangulation sliver can
            # span the entire path. A 6 cm height variation over that sliver
            # is a step, not a bank. Still block steep, high path termini.
            steep &= np.ptp(tri[:,:,2],axis=1)>.15
        closed.extend(sh.polygons(tri[steep,:,:2]))
    bank=sh.union_all(closed,grid_size=.001).difference(deck)
    bank=sh.set_precision(bank.simplify(.012),.001)
    return bank,sand.difference(bank)


def main():
    city=json.loads((assets/'map.json').read_text())
    reviews=json.loads((root/'street-review.json').read_text())
    street=read('street.json')
    meshes={m['name']:m for m in read('meshes.json')}
    overlays={m['name']:m for m in street['overlays']}
    terrain=read('terrain.json')
    bounds=np.array(city['bounds'])-np.tile(city['origin'],2)
    window=sh.box(*bounds)
    blocks={k:polygon(meshes[k]) for k,b in city['buildings'].items() if b['height']}
    # Modelled planters at Innosphere and the Ga-il frontage. Do not turn
    # unverified property lines into fences or block roofs of unknown height.
    def relative(key,offset):
        x,y=np.subtract(city['buildings'][key]['centroid'], city['origin'])
        return sh.box(*(np.tile([x,y],2)+offset))
    beds=[relative('B_13192',[39.4,a,44.8,c]) for a,c in [(-17,-3.8),(4,16.7)]]
    beds.append(relative('B_12873',[47.3,21.8,50.5,62.4]))
    beds.extend(frontage_obstacles(blocks))
    from gardens import navigation
    gardens=read('gardens.json')
    assert city['publicRealm']['gardens']==gardens['summary'], 'Re-export the reviewed garden layers'
    garden_paths,_,fixed=navigation(gardens)
    beds.extend(fixed)
    # Intersect only the bases of the plinths, footings and stair runs.
    # The air below the span between the sculptures stays passable.
    sites=('prism','research-offices','pentaone','idaegam','business-street','gwacheon-gate')
    studies=[row for name in sites for row in json.loads((root/(name+'-review.json')).read_text()).values()]
    # Source work in the queue cannot affect walking until exported with a
    # reviewed building. Use the same evidence revision as the visible mesh.
    starts_override={}
    additions=[]
    for key,row in city['buildings'].items():
        review=row.get('architectureReview',{})
        if review.get('districtStudy')!='2026-12-frontage':continue
        if 'viewStart' in review:starts_override[key]=tuple(review['viewStart'])
        if key in V17_COLLISIONS:
            studies.append(review)
        else:
            for ring in review.get('obstacles',()):
                obstacle=sh.Polygon(ring)
                assert obstacle.is_valid and window.intersects(obstacle)
                additions.append(obstacle)
    for study in studies:
        for ring in study.get('obstacles',()):
            obstacle=sh.Polygon(ring)
            assert obstacle.is_valid and window.intersects(obstacle)
            beds.append(obstacle)
    # Separate footprint of the external stairs read from the library plans.
    # Its estimated outline only affects the walkable space, never the GIS.
    for study in json.loads((root/'library-review.json').read_text()).values():
        if study.get('obstacles'):
            stairs=sh.Polygon(study['obstacles'])
            # Like the municipal building body this outline straddles
            # the northern extraction limit. Clip only the walkable space.
            assert stairs.is_valid and window.intersects(stairs)
            beds.append(stairs)
    # The four offset stone posts are separate from the curved slab's
    # cadastral rectangle. Keep pedestrian collision around each base.
    corner=meshes['B_445']['vertices']
    a,b=(np.asarray(corner[i][:2]) for i in (5,7))
    d=(b-a)/np.linalg.norm(b-a)
    out=np.array((d[1],-d[0]))
    for j in range(4):
        offset=(np.linalg.norm(b-a)-2.02)*(j/3-.5)
        c=(a+b)/2+offset*d+1.645*out
        beds.append(sh.Polygon([c+i*d+j*out for i,j in ((-.229,-.254),(.229,-.254),(.229,.254),(-.229,.254))]))
    solids=collision_union(blocks,beds,additions)
    bank,sand=riverside(terrain,overlays)
    # Keep the fine bank edges separate from simplified building boundaries.
    bank=bank.difference(solids)
    banks=list(rings(bank))
    poles=[[*p['xy'],radius] for kind,radius in [('trees',.19),('lamps',.15)] for p in street[kind] if not omitted(kind,p)]
    poles.extend([s['x'],s['y'],.28] for s in street['traffic']['sites'])
    poles.extend([x,y,.16] for x,y,_,_ in gardens['trees'])
    obstacles=sh.union_all([solids,bank,*[sh.Point(x,y).buffer(r+.08,quad_segs=2) for x,y,r in poles]])
    free=window.buffer(-1).difference(obstacles.buffer(.95,quad_segs=4))
    sh.prepare(free)
    streets=sh.union_all([polygon(meshes[k]) for k in ('Roads','RoadWidths')])
    pavement=polygon(overlays['Road_Paving'])
    paths=polygon(overlays['Garden_Walk']).union(garden_paths)
    # Use mapped pavement first. Include the existing edge paving from the
    # 3D landscape where the municipal sidewalk layer has gaps.
    walks=sh.union_all([pavement,paths,sand]).intersection(free)
    pads=walks.buffer(-.32,quad_segs=2)
    sh.prepare(pads)
    starts={}
    # Spawn toward the matching elevation, aiming slightly down the road.
    manual={
        # Centre the approach on the individual first-floor elevation. At
        # Schur 310 the two wings frame the lobby from the north-west;
        # the southern roadside view is screened by the park tree belt.
        'B_494':(105.5,460.5,201),
        'B_13831':(-72.5,422.5,287),
        'B_1952':(754.5,740.5,148),
        'B_3171':(611,701,36),
        'B_11272':(-318.7,193.2,31),
        'B_10651':(-373.64,719.8,177),
        'B_3550':(-847.3,511.2,177),
        'B_445':(103.5,465.5,10),
        'B_13192':(778.7,222.5,302),'B_12873':(-343,501,356),
        'B_12307':(694,332,235),'B_12651':(-422,522,211),
        'B_11211':(68,-556,166),'B_12851':(-390,372,183),
        'B_12095':(-398,-491,193),'B_12463':(552,321,184),
        'B_10879':(-55,-567,186),'B_12091':(-543,660,185),
    }
    manual.update(starts_override)
    for k,b in city['buildings'].items():
        x,y=np.subtract(b['centroid'],city['origin'])
        side=b.get('sideEvidence') or {}
        angle=reviews.get(k,{}).get('bearing')
        if angle is None:
            angle=float(parse_qs(urlparse(side.get('url','')).query).get('pan',[0])[0])
        direction=math.radians(angle)
        target=blocks.get(k,sh.Point(x,y))
        if target.geom_type=='Polygon' and not target.contains(sh.Point(x,y)):
            x,y=target.representative_point().coords[0]
        if k in manual:
            a,c,angle=manual[k]
            point=sh.Point(a,c)
            if not free.contains(point):point=nearest_points(free,point)[0]
        else:
            ray=sh.LineString([(x,y),(x-170*math.sin(direction),y-170*math.cos(direction))])
            edge=ray.intersection(target)
            if edge.is_empty:edge=sh.Point(x,y)
            dist=max(math.hypot(a-x,c-y) for a,c in sh.get_coordinates(edge))
            candidate=ray.interpolate(dist+min(17,max(6,(b['height'] or 8)*.35)))
            point=nearest_points(pads,candidate)[0]
            if point.distance(candidate)>6:point=nearest_points(free,candidate)[0]
            angle=math.degrees(math.atan2(x-point.x,y-point.y))%360
        assert point.distance(obstacles)>.82, k
        starts[k]=[round(point.x,3),round(point.y,3),round(angle,2)]
    # Pedestrians shuttle along long, straight portions of the actual walk
    # polygons. No lane crosses a building, lamp or road carriageway.
    lanes=[]
    safe=walks.difference(streets.difference(pavement)).buffer(-.30,quad_segs=2)
    sh.prepare(safe)
    for poly in sorted(polygons(safe.buffer(-.22,quad_segs=2)),key=lambda p:-p.area):
        for ring in (poly.exterior,*poly.interiors):
            coords=list(ring.simplify(.18).coords)
            for a,b in zip(coords,coords[1:]):
                seg=sh.LineString([a,b])
                if seg.length<15 or not safe.contains(seg):continue
                if any(seg.distance(other)<8 for other in lanes):continue
                lanes.append(seg)
    scenic=json.loads((root/'walk-places.json').read_text())
    model={'viewStarts':{k:v['start'] for k,v in scenic.items()},'bounds':bounds.tolist(),'step':terrain['step'],'origin':terrain['origin'],'datumM':terrain['meta']['datumM'],
           'zMM':np.rint(1000*np.array(terrain['grid'])).astype(int).tolist(),
           'walls':list(rings(solids))+banks+list(rings(window)),
           'riverWallCount':len(banks),'riverSurface':terrain['riverSurface'],
           'channels':list(rings(polygon(overlays['River_Stone']).difference(
               sh.from_wkb((src/'river-bridges.wkb').read_bytes())).simplify(.10))),
           'gardenSurface':gardens['gardenSurface'],'gardenTrees':gardens['trees'],'poles':poles,'streets':list(rings(streets.simplify(.15))),
           'paving':list(rings(sh.union_all([pavement,sand,garden_paths]).simplify(.07))),'starts':starts,
           'lanes':[np.round(sh.get_coordinates(s),3).ravel().tolist() for s in lanes]}
    assert len(starts)==len(city['buildings']) and len(lanes)>15
    (assets/'walk.json').write_text(json.dumps(model,separators=(',',':'))+'\n')
    print(len(model['walls']),'boundaries,',len(poles),'street fixtures,',len(starts),'starts,',len(lanes),'pedestrian paths')
    for k in manual:print(k,starts[k])

if __name__=='__main__':main()
