"""Verify exported street and waterside walking data after navigation.py.

Run with uv run --locked test_walk_rivers.py. Distances are local metres.
"""
import json

import numpy as np
import shapely as sh

from walk import assets, polygon, polygons, read, src


def _highest(triangles,points):
    """Independent vertical ray check against the triangle planes."""
    result=np.full(len(points),-np.inf)
    query,ids=sh.STRtree(sh.polygons(triangles[:,:,:2])).query(sh.points(points),predicate='intersects')
    tri=triangles[ids]
    vectors=tri[:,1:]-tri[:,:1]
    weights=np.linalg.solve(vectors[:,:,:2].transpose(0,2,1),(points[query]-tri[:,0,:2])[...,None])[...,0]
    np.maximum.at(result,query,tri[:,0,2]+np.sum(weights*vectors[:,:,2],axis=1))
    return result


def verify_heights(model,terrain,grid,deck):
    """Match the web top-hit rule to the UE stream-only fallback rule."""
    layers=terrain['layers']
    streams=np.concatenate([np.asarray(v)[f] for k,(v,f) in layers.items()
                            if k.startswith('River_') or k=='Water'])
    roads=np.concatenate([np.asarray(v)[f] for k,(v,f) in layers.items()
                          if k.startswith(('Road','Width','Highway'))])
    vertices,faces=model['riverSurface']
    clipped=np.asarray(vertices)[faces]
    pieces=sh.polygons(clipped[:,:,:2])
    sh.prepare(deck)
    overlap=sh.area(sh.intersection(pieces[sh.intersects(deck,pieces)],deck)).sum()
    assert overlap<.001,('walk surface under a bridge',overlap)
    # The rendered strips are rounded to 5 decimals. Compare to those exact
    # triangles, not to a separately rounded cadastral or centreline mask.
    footprint=sh.union_all(sh.polygons(streams[:,:,:2]))
    sh.prepare(footprint)
    road_parts=sh.polygons(roads[:,:,:2])
    visible_deck=deck.union(sh.union_all(road_parts[sh.intersects(footprint,road_parts)]))
    expected=footprint.difference(visible_deck)
    discrepancy=sh.union_all(pieces).symmetric_difference(expected).area
    assert discrepancy<.001,('stream bank holes or road overlap',discrepancy)
    west,south,_,_=model['bounds']
    j,i=np.nonzero(grid)
    points=np.column_stack((i+west+.5,j+south+.5))
    points=points[sh.contains_xy(footprint,*points.T)]
    # Add both banks and path sections which are thinner than one grid cell.
    centres=clipped[:,:,:2].mean(axis=1)
    points=np.vstack([points,centres])
    river=_highest(streams,points)
    road=_highest(roads,points)
    ue=_highest(clipped,points)
    bridge=np.isfinite(road)
    assert bridge.any() and (~bridge).any()
    assert np.isfinite(ue[~bridge]).all() and not np.isfinite(ue[bridge]).any()
    bank_error=np.max(np.abs(ue[~bridge]-river[~bridge]))
    assert bank_error<.001,('river height',bank_error)
    # Bridge walking uses the original zMM grid. The highest road paint and
    # highway edges sit up to 55 mm above that datum for visibility.
    uv=(points[bridge]-model['origin'])/model['step']
    indices=np.floor(uv).astype(int)
    x,y=indices.T
    u,v=(uv-indices).T
    z=np.asarray(model['zMM'])*.001
    ground=((1-np.maximum(u,v))*z[y,x]+np.minimum(u,v)*z[y+1,x+1]+
            np.maximum(0,u-v)*z[y,x+1]+np.maximum(0,v-u)*z[y+1,x])
    deck_error=np.max(np.abs(ground-np.maximum(river[bridge],road[bridge])))
    assert deck_error<.056,('bridge height',deck_error)
    print(f'{len(points)} height samples, {bridge.sum()} on decks, max error '
          f'{bank_error:.8f} m on banks and {deck_error:.5f} m on bridge surfaces.')


def verify():
    model=json.loads((assets/'walk.json').read_text())
    terrain=read('terrain.json')
    street=read('street.json')
    shapes={m['name']:polygon(m) for m in street['overlays']
            if m['name'].startswith('River_') or m['name'] in ('Road_Cross','Width_Cross','Road_Yellow',
                'Highway_Cover','Road_Stripe','Width_Stripe')}
    assert model['riverSurface']==terrain['riverSurface']
    vertices,faces=map(np.asarray,model['riverSurface'])
    assert vertices.shape[1]==faces.shape[1]==3 and np.isfinite(vertices).all()
    assert faces.min()>=0 and faces.max()<len(vertices)
    signals={(s['x'],s['y'],.28) for s in street['traffic']['sites']}
    assert signals and signals=={tuple(p) for p in model['poles'] if p[2]==.28}
    west,south,east,north=model['bounds']
    grid=np.fromfile(assets/'walk-grid.bin',dtype=np.uint8).reshape(north-south,east-west)
    yy,xx=np.arange(south,north)[:,None]+.5,np.arange(west,east)[None,:]+.5

    def cells(shape):
        sh.prepare(shape)
        return grid[sh.contains_xy(shape,xx,yy)]

    loops=[sh.Polygon(np.reshape(loop,(-1,2))) for loop in model['walls'][:-1]]
    assert all(p.is_valid for p in loops)
    barriers=sh.symmetric_difference_all(loops)
    deck=sh.from_wkb((src/'river-bridges.wkb').read_bytes())
    verify_heights(model,terrain,grid,deck)
    # The stream bed stays closed. The highway overlay is a separate
    # obstruction until the lower walking surface has its own route layer.
    cover=shapes['Highway_Cover']
    stripe=shapes['Road_Stripe'].union(shapes['Width_Stripe'])
    # Independent whole-cell test, including corners touched by smoothing.
    for layer in (cover,stripe):
        sh.prepare(layer)
        for row in range(0,len(grid),64):
            j,i=np.nonzero(grid[row:row+64])
            a,b=i+west,j+south+row
            assert not sh.intersects(layer,sh.box(a,b,a+1,b+1)).any(), 'Open blocked square'
    for name in ('River_Stone','River_Curb','River_Concrete'):
        channel=sh.difference(shapes[name],deck)
        assert not cells(channel).any(),name
        assert channel.difference(barriers.buffer(.03)).area<.01,name
    count=0
    held=0
    for bridge in polygons(shapes['River_Stone'].intersection(deck)):
        if bridge.area<7:continue
        x,y=bridge.centroid.coords[0]
        j,i=int(y-south),int(x-west)
        square=sh.box(i+west,j+south,i+west+1,j+south+1)
        if cover.intersects(square):
            assert not cells(bridge).any(), (x,y,'unverified lower deck')
            held+=1
            continue
        if stripe.intersects(square):
            # The centre is a divider. Ensure that passage on this same
            # bridge section survives at either side of the marking.
            values=cells(bridge)
            assert np.count_nonzero(values)>.5*len(values),(x,y,'closed deck')
        else:
            assert grid[j,i]>0,(x,y)
        count+=1
    assert (count,held)==(11,2), ('changed stream crossings',count,held)
    for name in ('Road_Cross','Width_Cross','Road_Yellow','River_Sand'):
        costs=cells(shapes[name].difference(deck) if name=='River_Sand' else shapes[name])
        minimum=.55 if name=='River_Sand' else .90
        assert np.count_nonzero(costs)>minimum*len(costs),name
        assert costs.max()==1,name
    rails=[]
    for strip in terrain['riverside']:
        if strip['kind']!='rail':continue
        left,right=(np.array(strip[k])[:,:2] for k in ('left','right'))
        rail=sh.LineString((left+right)/2)
        rails.append(rail)
        # Sample parallel to each rail along the middle of the sand path.
        # Clipped steps and the occasional obstruction may displace a cell.
        outward=right-left
        centres=right+outward/np.linalg.norm(outward,axis=1)[:,None]*1.3
        i,j=(centres-[west,south]).astype(int).T
        assert np.mean(grid[j,i]==1)>.75,(strip['key'],strip['lengthM'])
    assert rails and sh.union_all(rails).buffer(.12).difference(barriers).area<.01
    print(f'{count} open and {held} held bridge sections, {len(rails)} rail strips, {len(signals)} signals and {len(faces)} terrain faces verified.')


if __name__=='__main__':verify()
