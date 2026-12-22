"""Metre-wide navigation cells from the same source as the simulated terrain.

Costs are a rendering/simulation heuristic, not pedestrian routing advice.
"""
from collections import deque
import json
import numpy as np
import shapely as sh
from walk import polygon, assets, read

ROAD_COST = 48


def main():
    shared=json.loads((assets/'walk.json').read_text())
    meshes={m['name']:m for m in read('meshes.json')}
    overlays={m['name']:m for m in read('street.json')['overlays']}
    west,south,east,north=shared['bounds']
    x=np.arange(west,east)[None,:]+.5
    y=np.arange(south,north)[:,None]+.5
    grid=np.full((north-south,east-west),5,dtype=np.uint8)

    def paint(poly,value):
        sh.prepare(poly)
        grid[sh.contains_xy(poly,x,y)]=value

    # Prefer pavement and penalise short unsurveyed road connections.
    paint(polygon(meshes['Forest']),14)
    paint(polygon(meshes['Park']),4)
    paint(polygon(overlays['Garden_Plaza']),3)
    paint(polygon(overlays['Garden_Walk']).buffer(.28,quad_segs=2),2)
    from gardens import navigation
    paths,soft,_=navigation(read('gardens.json'))
    paint(soft,6)
    paint(paths.buffer(.12,quad_segs=2),1)
    streets=sh.union_all([polygon(meshes['Roads']),polygon(meshes['RoadWidths'])])
    pavement=polygon(overlays['Road_Paving'])
    highway=polygon(overlays['Highway_Cover'])
    paint(streets,ROAD_COST)
    paint(pavement.buffer(.15,quad_segs=2),1)
    # Use the actual bars of both mapped and reviewed zebra crossings.
    # Their buffer closes the small gaps between painted strips.
    for name in ('Road_Cross','Width_Cross','Road_Yellow'):
        paint(polygon(overlays[name]).buffer(.72,quad_segs=2),1)
    sand=polygon(overlays['River_Sand']).difference(streets.union(highway))
    paint(sand,1)
    # No surveyed grade separation is available on the expressway overlay.
    # Block after painting crossings so that planar overlap cannot open a
    # route. Stripe is solid yellow paint, separate from zebra bars and dashes.
    # A 1 m square fits inside a 0.708 m radius. Use a conservative 0.72 m
    # prefilter, then test candidate cells against the original polygons.
    for shape in (highway,polygon(overlays['Road_Stripe']),polygon(overlays['Width_Stripe'])):
        near=shape.buffer(.72,quad_segs=8)
        sh.prepare(near)
        j,i=np.nonzero(sh.intersects_xy(near,x,y))
        a,b=i+west,j+south
        sh.prepare(shape)
        hit=sh.intersects(shape,sh.box(a,b,a+1,b+1))
        grid[j[hit],i[hit]]=0
    # Read the exact inflated collision loops. Use parity to preserve public
    # courtyards and drop enclosed islands from the reachable component.
    walls=[sh.Polygon(np.asarray(r).reshape(-1,2)) for r in shared['walls'][:-1]]
    cut=len(walls)-shared['riverWallCount']
    buildings=sh.symmetric_difference_all(walls[:cut])
    banks=sh.symmetric_difference_all(walls[cut:])
    # The lower footways are 2.6 m wide. Leave space for the player capsule
    # and for the 1 m cell raster to round bends without breaking the path.
    paint(buildings.buffer(.94,quad_segs=4),0)
    # The character needs .355 m at each wall. On a bend .40 m leaves
    # a centre corridor wider than a grid diagonal beyond the rail.
    paint(banks.buffer(.40,quad_segs=4),0)
    solids=buildings.union(banks)
    paint(sh.union_all([sh.Point(a,b).buffer(1.03+r,quad_segs=4) for a,b,r in shared['poles']]),0)
    grid[[0,-1],:]=0
    grid[:,[0,-1]]=0
    # A single four-connected component ensures all named stops can be
    # reached without diagonally squeezing through two blocked cells.
    w=east-west
    start=shared['starts']['B_13192']
    i=int(start[1]-south)*w+int(start[0]-west)
    cells=bytearray(grid.tobytes())
    assert cells[i]
    q=deque([i])
    cells[i]|=128
    while q:
        i=q.popleft()
        for j in (i-w,i+w,i-1,i+1):
            if 0<cells[j]<128:
                cells[j]|=128
                q.append(j)
    mask=np.frombuffer(cells,dtype=np.uint8).reshape(grid.shape)
    grid[mask<128]=0
    assert (grid>0).sum()>grid.size*.5
    # Crossings remain in the route graph, but walkers must not appear
    # or finish in a traffic lane. Keep a disc around each point clear.
    forbidden=sh.union_all([streets.difference(pavement),highway]).buffer(.5,quad_segs=4)
    sh.prepare(forbidden)
    sh.prepare(solids)
    pads=(grid!=0)&(grid!=ROAD_COST)&~sh.contains_xy(forbidden,x,y)
    anchors=set()
    adjusted=0
    goals={}
    farthest=0
    for key,(a,b,heading) in shared['starts'].items():
        i,j=int(a-west),int(b-south)
        # Aim at the original frontage point if the view moves laterally.
        theta=np.deg2rad(heading)
        view=np.array([np.sin(theta),np.cos(theta)])
        target=polygon(meshes[key]) if meshes[key]['material']=='Building' else None
        extent=10.
        if target is not None:
            sight=sh.LineString([(a,b),np.array([a,b])+view*200])
            hit=sight.intersection(target)
            if not hit.is_empty:
                extent=sh.Point(a,b).distance(hit)
        focus=np.array([a,b])+view*max(3.,extent)
        radius=45
        left=max(0,i-radius)
        bottom=max(0,j-radius)
        yy,xx=np.nonzero(pads[bottom:j+radius,left:i+radius])
        xx=xx+left
        yy=yy+bottom
        cx,cy=xx+west+.5,yy+south+.5
        delta=np.hypot(cx-a,cy-b)
        dx,dy=focus[0]-cx,focus[1]-cy
        range_m=np.maximum(.001,np.hypot(dx,dy))
        bias=1-(view[0]*dx+view[1]*dy)/range_m
        # Favour a clear front view, not the other side of the building.
        score=delta+.48*grid[yy,xx]+10*bias+1.8*np.maximum(0,np.minimum(extent,7)-range_m)
        chosen=None
        for candidate in np.argsort(score):
            point=(float(cx[candidate]),float(cy[candidate]))
            if point in anchors:continue
            if chosen is None:chosen=candidate
            if delta[candidate]>max(12,delta[chosen]+6):break
            if range_m[candidate]<1.2:continue
            towards=(focus-point)/range_m[candidate]
            end=focus-towards*1.05
            if not solids.intersects(sh.LineString([point,end])):
                chosen=candidate
                break
        assert chosen is not None,key
        goal=[float(cx[chosen]),float(cy[chosen])]
        anchors.add(tuple(goal))
        goals[key]=goal
        farthest=max(farthest,float(delta[chosen]))
        if not pads[j,i] or sh.contains_xy(forbidden,a,b) or delta[chosen]>2.0:
            adjusted+=1
            angle=np.rad2deg(np.arctan2(dx[chosen],dy[chosen]))%360
            shared['starts'][key]=[*goal,round(float(angle),2)]
    assert len(anchors)==len(shared['starts'])
    for values in (goals,shared['starts']):
        xy=np.array([v[:2] for v in values.values()])
        assert not sh.contains_xy(forbidden,*xy.T).any()
    print('Validated starts and unique stops outside roads and the expressway cover:',len(anchors))
    (assets/'walk.json').write_text(json.dumps(shared,separators=(',',':'))+'\n')
    print('Adjusted',adjusted,'spawns for clearance, reachability or arrival distance')
    (assets/'walk-grid.bin').write_bytes(grid.tobytes())
    (assets/'stops.json').write_text(json.dumps(goals,separators=(',',':'))+'\n')
    print('Connected walking mesh',int(np.count_nonzero(grid)),len(goals),'stops, max snap metres',round(farthest,2))


if __name__=='__main__':main()
