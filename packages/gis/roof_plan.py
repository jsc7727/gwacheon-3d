"""Fit observed roof zones to the actual, often concave GIS outline."""
import json
import sys
from math import cos,sin,radians
from pathlib import Path

import numpy as np
import shapely as sh
from shapely import affinity

from roof_observations import survey,held

root=Path(__file__).resolve().parent
src=root/'generated'
sys.path.insert(0,str(root.parents[1]/'apps/blender'))
from smartk import upper_outline
import urbanhub,prism
from sangsang import A, B, CAP_A, CAP_B, xy as tower_xy, level_at, A_ROOF, B_ROOF, LOW

def tower_levels():
    def footprint(ring):
        return sh.Polygon([tower_xy(*q) for q in ring])
    upper=footprint(A)
    north=footprint(B)
    return {A_ROOF:upper.difference(footprint(CAP_A)),B_ROOF:north.difference(footprint(CAP_B))}


def rotated_box(x,y,angle,width,depth):
    a=radians(angle)
    u,v=cos(a),sin(a)
    return [(x+u*i*width-v*j*depth,y+v*i*width+u*j*depth)
            for i,j in ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5))]


def fit(poly,requested):
    """Stay within 3 m of each estimate. Shrink the zone if necessary."""
    options=[]
    for scale in (1.,.9,.8,.7,.6):
        for x in range(-6,7):
            for y in range(-6,7):
                if x*x+y*y<=36:
                    options.append((x*.5,y*.5,scale))
    options.sort(key=lambda t:(t[0]**2+t[1]**2)**.5+7*(1-t[2]))
    choices=np.array(options)
    room=poly.buffer(-.55)
    zones=[]
    for spec in requested:
        sh.prepare(room)
        xyz=np.array(rotated_box(0,0,spec.angle,spec.width,spec.depth))
        boxes=sh.polygons(xyz*choices[:,2,None,None]+choices[:,None,:2]+[spec.x,spec.y])
        valid=np.flatnonzero(sh.contains(room,boxes))
        if not len(valid):
            raise ValueError(spec)
        best=valid[0]
        dx,dy,scale=options[best]
        zones.append(spec._replace(x=spec.x+dx,y=spec.y+dy,
                                   width=round(spec.width*scale,3),depth=round(spec.depth*scale,3)))
        room=room.difference(boxes[best].buffer(.18))
    return zones


def surfaces():
    meta=json.loads((src/'map.json').read_text())
    for mesh in json.loads((src/'meshes.json').read_text()):
        key=mesh['name']
        if key not in survey:continue
        b=meta['buildings'][key]
        assert b['height'] and not b['pitched'],key
        vertices=np.array(mesh['vertices'])
        triangles=np.array([f for f in mesh['faces'] if len(f)==3])
        roof=sh.union_all(sh.polygons(vertices[triangles,:2]))
        x,y=np.subtract(b['centroid'],meta['origin'])
        surface=affinity.translate(roof,-x,-y)
        if key=='B_11272':
            surface=surface.intersection(sh.Polygon(upper_outline))
        if key=='B_12292':
            court=sh.Polygon([urbanhub.xy(*p) for p in urbanhub._loop(*urbanhub.COURT)])
            assert surface.contains(court)
            surface=surface.difference(court)
        if key in prism.TOWERS:
            surface=surface.intersection(sh.union_all([sh.Polygon(r) for r in prism.TOWERS[key]]))
        if key=='B_12091':
            # Same opening as kotiti_court.build, never bridge the atrium.
            court=sh.Polygon([(-23,-2),(-17,-24),(2,-28),(8,4)])
            assert surface.contains(court)
            surface=surface.difference(court)
        yield key,surface


def main():
    failures=[]
    plans={}
    for key,poly in surfaces():
        observation=survey[key]
        try:
            if key=='B_11853':
                levels=tower_levels()
                levels[LOW]=poly.difference(sh.union_all(list(levels.values())))
                zones=observation['zones']
                for zone in zones:
                    area=sh.Polygon(rotated_box(*zone[1:]))
                    level=min(levels,key=lambda t:abs(t-level_at(zone.x,zone.y)))
                    assert levels[level].buffer(-.1).contains(area),(zone,level)
            else:
                zones=fit(poly,observation['zones'])
        except ValueError as error:
            failures.append((key,str(error)))
            continue
        shapes=[sh.Polygon(rotated_box(*z[1:])) for z in zones]
        assert all(poly.contains(p) and poly.boundary.distance(p)>.54 for p in shapes)
        assert all(p.distance(q)>.17 for i,p in enumerate(shapes) for q in shapes[i+1:])
        plans[key]=dict(note=observation['note'],finish=observation['finish'],
                        zones=[z._asdict() for z in zones])
    for item in failures:print(*item)
    assert set(plans)==set(survey),len(failures)
    assert not set(plans)&set(held)
    (src/'roof-plan.json').write_text(json.dumps(dict(sites=plans,held=held),
                                        ensure_ascii=False,indent=2)+'\n')
    print('Roof plans',len(plans),'zones',sum(len(p['zones']) for p in plans.values()),'held',len(held))


if __name__=='__main__':
    main()
