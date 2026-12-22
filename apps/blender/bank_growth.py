"""Late-summer bank cover from the city's 2026 photo record.

The two waterlines, embankment faces, fences and paths are preserved.
Clump positions are visual estimates within existing bank strips. No new
trees, collision objects or cadastral land cover are inferred here.
"""
from math import sin,cos,pi
from random import Random
import numpy as np
from river_parts import Strip


def build(terrain,add):
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    # Use the heights of the rendered bank triangles, not linear distances
    # above the guide line. Reject protrusions onto the sand walking strip.
    def mesh_tree(names):
        source=[np.asarray(v)[f] for n,(v,f) in terrain['layers'].items() if n in names]
        flat=np.concatenate(source).reshape(-1,3)
        return BVHTree.FromPolygons(flat.tolist(),np.arange(len(flat)).reshape(-1,3).tolist(),all_triangles=True)
    bank=mesh_tree({'River_Stone','River_Curb','River_Concrete','River_Lawn'})
    avoid=mesh_tree({'Water','River_Sand','Roads','RoadWidths','Highway_Cover'})
    def point(x,y):
        start=Vector((x,y,130))
        if avoid.ray_cast(start,(0,0,-1))[0] is not None:return None
        return bank.ray_cast(start,(0,0,-1))[0]

    stats={k:dict(tufts=0,mats=0,triangles=0) for k in ('galhyeon','jebiul')}
    for rec in terrain['riverside']:
        if rec['kind']=='rail':continue
        strip=Strip(rec)
        if strip.length<1:continue
        count=stats[rec['key']]
        rng=Random('summer-'+str(rec['left'][0])+rec['kind'])
        gal=rec['key']=='galhyeon'
        slope=rec['kind']=='blocks'
        # Galhyeon: longer continuous patches over the cellular revetment.
        # Jebiul: exposed stone with individual pockets and a grassy upper bank.
        spacing=.77 if slope else .92 if gal else 1.25
        phase=rng.random()*2*pi
        s=.48
        while s<strip.length-.42:
            s+=spacing*rng.uniform(.74,1.21)
            width=strip.width_at(s-.45,s+.45)
            if width<.94 or s>strip.length-.52:continue
            cover=.58+.27*sin(.21*s+phase)+.21*sin(1.03*s-phase)
            if rng.random()>(.44+.74*cover if gal else .31+.59*cover):continue
            for j in range(2 if gal else 1):
                q=(.27 if j==0 else .73) if gal else rng.uniform(.22,.78)
                at=s+rng.uniform(-.23,.23)
                q+=rng.uniform(-.085,.085)
                px,py,_=strip.point(at,q)
                center=point(px,py)
                if center is None:continue
                # Follow the direction of flow so the patches can overlap along
                # the water without extending the bank over the path.
                length=min(at-.03,strip.length-at-.03,rng.uniform(.7,1.15) if gal else rng.uniform(.5,.87))
                rad=min(width*.36,rng.uniform(.45,.75) if gal else rng.uniform(.33,.59))
                tall=rng.uniform(.18,.36) if slope else rng.uniform(.19,.43)
                alpha=rng.uniform(-pi,pi)
                ring=[]
                for i in range(5):
                    angle=alpha+i*2*pi/5
                    u=at+length*rng.uniform(.74,1)*cos(angle)
                    v=q+rad*rng.uniform(.75,1)*sin(angle)/width
                    x,y,_=strip.point(u,min(.985,max(.015,v)))
                    ring.append((x-px,y-py))
                rim=[point(px+x,py+y) for x,y in ring]
                if any(p is None for p in rim):continue
                # A faceted, earth-hugging crown occupies the joints between
                # stones. Shadows under the tips help retain the slope profile.
                vertices=[(p.x,p.y,p.z-.07) for p in rim]
                vertices += [(px+.63*x,py+.63*y,.63*p.z+.37*center.z+tall*rng.uniform(.47,.89))
                             for (x,y),p in zip(ring,rim)]
                vertices.append((px,py,center.z+tall))
                faces=[(i,(i+1)%5,(i+1)%5+5,i+5) for i in range(5)]
                faces.extend((i+5,(i+1)%5+5,10) for i in range(5))
                add('BankGrowth',rng.choice(('Leaf1','Leaf2','Park','Park','Lawn','Forest')),vertices,faces)
                count['mats']+=1
                count['triangles']+=15
                # Splayed sedge blades. Separate tint and lean from the base.
                verts=[];faces=[]
                for blade in range(8):
                    angle=alpha+blade*2.39996
                    x,y=cos(angle),sin(angle)
                    lean=rng.uniform(.12,.42)
                    h=tall+rng.uniform(.025,.205)
                    blade_width=rng.uniform(.015,.039)
                    dx,dy=rad*.35*x,rad*.35*y
                    ax,ay=px+dx,py+dy
                    tip=point(ax+lean*x,ay+lean*y)
                    if tip is None:continue
                    # On the revetment the two sides of a blade can land
                    # on different triangles. Anchor each in its own soil.
                    roots=[point(ax-y*offset,ay+x*offset)
                           for offset in (-blade_width,blade_width)]
                    if any(v is None for v in roots):continue
                    base=(roots[0].z+roots[1].z)*.5
                    top=max(base+h,tip.z+.07)
                    a=len(verts)
                    verts.extend((v.x,v.y,v.z-.015) for v in roots)
                    if blade%3==0:
                        for v,side in zip(roots,(-blade_width*.69,blade_width*.69)):
                            verts.append((ax+x*lean*.32-y*side,ay+y*lean*.32+x*side,.3*v.z+.7*top))
                        faces.append((a,a+1,a+3,a+2))
                        a+=2
                        count['triangles']+=2
                    verts.append((tip.x,tip.y,top))
                    faces.append((a,a+1,a+2))
                    count['triangles']+=1
                if faces:
                    add('BankGrowth',rng.choice(('Leaf1','Leaf2','Leaf2','Leaf3','Lawn','Park')),verts,faces)
                    count['tufts']+=1
    return stats
