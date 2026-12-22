"""Check the 4 revised ground-floor facades against actual exported city triangles."""
import argparse
from pathlib import Path

import numpy as np
import shapely as sh

from contact_audit import low_glass, Surface
from test_district_views import unchanged, reviews, tiers, check_geometry, provenance
from test_studies import load, scene, ROOT, SRC, gis_snapshot, verify_city, compare_bodies
from walk import polygon

KEYS={'B_14351','B_13591','B_14091','B_14092'}


def parts(glb,key):
    return {(p['extras']['layer'],mat):xyz for p in glb.parts[key] for mat,xyz in glb.triangles(p,0)}


def gaps(surface,points):
    xy=points.reshape(-1,3)
    return xy[:,2]-surface.heights(xy[:,:2])


def bottom(triangles,grade):
    # Work on edge pairs, including narrow segments that are subdivided to
    # match a sloping sill. Exclude elevated window heads and diagonals.
    edges=np.stack([triangles,np.roll(triangles,-1,axis=1)],axis=2).reshape(-1,2,3)
    return edges[edges[:,:,2].max(axis=1)<grade+.39]


def inspect_threshold(surface,key,old,new,grade):
    if key=='B_14351':
        prev=gaps(surface,old['Detail','Stone'])
        curr=gaps(surface,new['Detail','Stone'])
        assert prev.min()>.80 and curr.min()>=-.013 and .018<curr.max()<.020
        lo,hi=bottom(new['Facade','Smoked'],grade).transpose(1,0,2)
        probes=np.linspace(lo,hi,11).reshape(-1,3)
        diff=gaps(surface,probes)
        assert len(diff)>1000 and diff.max()<.001 and diff.min()>-.05
        print(key,'threshold above paving, m',np.round([prev.min(),prev.max(),curr.min(),curr.max()],4),len(diff),'sill samples')
    if key in ('B_14091','B_14092'):
        def distances(data):
            a,b=bottom(data['Glazing','Smoked'],grade).transpose(1,0,2)
            return gaps(surface,(a+b)*.5)
        prev=distances(old)
        curr=distances(new)
        assert len(curr)>150 and np.quantile(curr,.95)<.05
        assert np.quantile(curr,.95)<np.quantile(prev,.95)
        print(key,'low glazing p95 vs pavement, m',round(np.quantile(prev,.95),3),'to',round(np.quantile(curr,.95),3))


def lexer(glb,surface,grade,outline):
    # Derive the three photographed elevations by outward normal rather
    # than by node order. Keep the unobserved return out of this statistic.
    ring=sh.orient_polygons(outline).exterior
    points=np.asarray(ring.coords)
    tree=sh.STRtree(sh.linestrings(np.stack([points[:-1],points[1:]],axis=1)))
    dx,dy=np.diff(points,axis=0).T
    angle=np.round(np.degrees(np.arctan2(dy,-dx))%360).astype(int)
    a,c=np.asarray(list(low_glass(glb,'B_13591',grade))).transpose(1,0,2)
    edges=tree.nearest(sh.points(((a+c)*.5)[:,:2]))
    result={}
    for bearing in (116,26,296):
        mask=angle[edges]==bearing
        assert mask.any(),(bearing,'no samples')
        result[bearing]=gaps(surface,np.linspace(a[mask],c[mask],3))
    return result


def verify(before,assets):
    previous,city=load(before/'map.json'),load(assets/'map.json')
    old_sources=gis_snapshot(before/'generated')
    sources=gis_snapshot(SRC)
    observations=reviews()
    assert {k for k,b in city['buildings'].items() if b!=previous['buildings'][k]}==KEYS
    with scene(before) as old,scene(assets) as new:
        a=verify_city(old,previous,*old_sources)
        b=verify_city(new,city,*sources)
        assert not compare_bodies(previous,a,city,b)
        print('Outside ground-floor studies:',unchanged(old,new,KEYS))
        ground=Surface(new)
        for key in sorted(KEYS):
            info=city['buildings'][key]
            assert info['architectureReview']['groundFit']['limits']
            base=info['groundM']-city['terrain']['datumM']
            left,right=parts(old,key),parts(new,key)
            body=lambda g:next(g.triangles(g.nodes[key],0))[1]
            assert np.array_equal(body(old),body(new)),(key,'body moved')
            for layer in ('Foundation','Roof','RoofStudy'):
                prior={n for n in left if n[0]==layer}
                assert prior=={n for n in right if n[0]==layer}
                for n in prior:assert np.array_equal(left[n],right[n]),(key,n,'moved')
            inspect_threshold(ground,key,left,right,base)
            if key in observations:
                group,doc=observations[key]
                provenance(key,group,doc,info,new.nodes[key]['extras'])
                check_geometry(new,key,info,sources[2][key],tiers(key,doc,info['height']))
            if key=='B_13591':
                outline=polygon(sources[2][key])
                start=lexer(old,ground,base,outline)
                end=lexer(new,ground,base,outline)
                for heading,values in end.items():
                    print('Lexer',heading,'max gap, m',round(start[heading].max(),3),'to',round(values.max(),3))
                    assert values.max()<.5<start[heading].max()
    terrain=load(assets/'walk.json')
    walls=sh.STRtree([sh.Polygon(np.asarray(r).reshape(-1,2)) for r in terrain['walls'][:-1]])
    barriers=[sh.Polygon(shape) for doc in load(ROOT/'gwacheon-gate-review.json').values() for shape in doc['obstacles']]
    assert len(barriers)==4 and all(len(walls.query(p.representative_point(),predicate='within'))%2 for p in barriers)
    print('Verified 435 placements, 4 fixed foundations and roofs, 4 stair/ramp collision footprints')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--before',type=Path,required=True)
    p.add_argument('--assets',type=Path,default=ROOT.parent/'assets')
    args=p.parse_args()
    verify(args.before,args.assets)
