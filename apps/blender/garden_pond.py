"""Lecento Green Plaza, fitted to the small plaza TIN in gardens.json.

Both shore loops are derived from the supplied bed triangles, not from
an assumed footprint in the site photograph. Photos inform materials and
the types of planting. No image is packed into the shared assets.
"""
from collections import Counter
from math import cos, sin, pi, hypot, sqrt
from random import Random

import numpy as np

REVIEW = {
    'url':'https://thephilheim.tistory.com/90?category=1120707',
    'date':'2023-05 게시 · 촬영일 미상',
    'view':'그린프라자와 석가산·생태연못, 휴게실 앞 조경',
    'note':'사진의 낮은 수면, 회색 석가산과 밝은 둥근 경계석, 화초와 긴 풀의 군락을 참고했다.',
    'limits':'실제 수위와 바닥고는 미확인이다. 약 5.09m로 파인 지형 표면 전체를 물로 덮지 않고 '
             '서쪽 낮은 구역만 수평으로 표현했다. 돌의 위치·개수·높이, 식재와 갈대 형태는 추정이다.'
}

# Local metres, CCW. Derived from the 4.72 m contour of the 68-triangle
# plaza model, dissolved, inset by 0.57/0.19 m, then simplified by 0.118 m.
# A sloped gravel return joins the water to the existing sloping bed.
WET = ((285.197,8.520),(290.678,5.344),(291.059,5.123),(289.603,6.884),
       (288.011,8.119),(283.932,14.146),(282.943,16.328),(282.126,15.234))
RIM = ((284.902,8.252),(291.094,4.663),(292.021,4.555),(289.868,7.160),
       (288.313,8.349),(284.262,14.334),(283.024,17.072),(281.686,15.280))


def _segments(loop):
    return zip(loop,loop[1:]+loop[:1])


def _clearance(edges):
    ab=np.asarray(list(edges),float)
    a=ab[:,0]
    delta=ab[:,1]-a
    norm=(delta*delta).sum(axis=1)
    def sample(x,y):
        diff=[x,y]-a
        t=np.clip((diff*delta).sum(axis=1)/norm,0.,1.)
        return sqrt(float(np.min(((diff-delta*t[:,None])**2).sum(axis=1))))
    return sample


def build(wet,add):
    """Create one level water patch plus rocks and vegetation as GardenParts."""
    verts,faces=map(np.asarray,wet)
    tri=verts[faces]
    a=tri[:,0]
    u=tri[:,1]-a
    v=tri[:,2]-a
    det=u[:,0]*v[:,1]-u[:,1]*v[:,0]
    assert (np.abs(det)>1.e-10).all()
    def ground(x,y):
        dx,dy=x-a[:,0],y-a[:,1]
        s=(dx*v[:,1]-dy*v[:,0])/det
        t=(u[:,0]*dy-u[:,1]*dx)/det
        inside=(s>=-1.e-8)&(t>=-1.e-8)&(s+t<=1.00000001)
        if not inside.any():
            return None
        return float((a[:,2]+s*u[:,2]+t*v[:,2])[inside].max())

    edges=Counter(tuple(sorted((int(p),int(q)))) for i,j,k in faces
                  for p,q in ((i,j),(j,k),(k,i)))
    room=_clearance(verts[[e for e,n in edges.items() if n==1],:2])
    shore=_clearance(_segments(WET))
    level=round(float(verts[:,2].min())+.495,4)
    # Refuse stale outlines when the plaza footprint or grade changes.
    assert all(ground(x,y) is not None and ground(x,y)<level for x,y in WET)
    assert all(ground(x,y) is not None for x,y in RIM)
    triangles=0
    def emit(mat,points,cells=None):
        nonlocal triangles
        triangles+=sum(len(f)-2 for f in cells) if cells else len(points)-2
        add('GardenParts',mat,points,cells)

    # The two elevations are independent: water is horizontal and the
    # perimeter returns to each individual terrain sample, even on slopes.
    emit('Water',[(x,y,level) for x,y in WET])
    for i in range(len(RIM)):
        p,q=RIM[i-1],RIM[i]
        l,r=WET[i-1],WET[i]
        emit('Riprap',[(*p,ground(*p)+.022),(*q,ground(*q)+.022),
                       (*r,level+.013),(*l,level+.013)],[(0,1,2),(0,2,3)])

    rng=Random(501506)
    detail_rng=Random(516)
    tau=2*pi
    counts=Counter()
    def boulder(x,y,z,r,h,mat,shrub=False):
        # Each silhouette has three irregular rings and a displaced crest.
        # Ranges are bounded by r to preserve the public plaza perimeter.
        n=5 if shrub else 7
        phase=rng.random()*tau
        pts=[]
        lean=detail_rng.uniform(-.26,.26) if not shrub else 0
        for dz,scale in ((-.42,.77),(.37,1.),(.827,.71)):
            for j in range(n):
                angle=phase+j*tau/n+rng.uniform(-.11,.11)
                s=scale*r*rng.uniform(.76,1.)
                pts.append((x+s*cos(angle),y+s*sin(angle)*.89,
                            z+h*(dz+rng.uniform(-.112,.106)+lean*cos(angle)*scale)))
        pts.append((x+r*rng.uniform(-.28,.31),y+r*rng.uniform(-.28,.31),z+h))
        sides=[(k+i,k+(i+1)%n,k+n+(i+1)%n,k+n+i) for k in (0,n) for i in range(n)]
        caps=[(2*n+i,2*n+(i+1)%n,3*n) for i in range(n)]
        emit(mat,pts,sides+caps)
        if shrub:
            # A sparse layer of leaves and flowers breaks up the low core.
            for j in range(23):
                angle=2.4*j+phase
                u,v=cos(angle),sin(angle)
                b=detail_rng.uniform(-.27,.91)
                q=.81*sqrt(1-b*b)
                c=(x+r*q*u,y+r*q*v,z+h*(.45+.56*b))
                size=r*.173
                points=[(c[0]+size*(du*u-dv*v),c[1]+size*(du*v+dv*u),c[2]+size*dz)
                        for du,dv,dz in ((-1,0,-.69),(0,-.61,.32),(1,0,.83),(0,.61,.32))]
                colour=detail_rng.choice(('Leaf0','Leaf1','Leaf2','Leaf3'))
                if j%3==0 and mat in ('Rose','Clay','Lime'):
                    colour='Yellow' if mat=='Lime' else 'Crimson'
                emit(colour,points)
        counts['shrubs' if shrub else 'rocks']+=1

    def reeds(x,y,z,r):
        mat=rng.choice(('Leaf1','Leaf2','Leaf3','Ochre'))
        for i in range(10):
            t=2.4*i+rng.uniform(-.21,.21)
            u,v=cos(t),sin(t)
            w=.026
            dx=r*rng.uniform(.48,.9)
            h=rng.uniform(.39,.86)
            pts=[(x+u*p-v*q,y+v*p+u*q,z+b) for p,q,b in
                 ((0,-w,-.061),(0,w,-.061),(dx*.27,w*.71,h*.68),
                  (dx,0,h),(dx*.27,-w*.71,h*.68))]
            emit(mat,pts,[(0,1,2),(0,2,4),(4,2,3)])
        counts['grassClumps']+=1

    # A rim of low rounded stones anchors both the visible edge of the
    # water and the gravel lip. No hovering boulders over the deep side.
    for (x,y),(bx,by) in _segments(WET):
        count=max(1,round(hypot(bx-x,by-y)/.47))
        for j in range(count):
            t=(j+detail_rng.uniform(.26,.77))/count
            px=x+t*(bx-x)+detail_rng.uniform(-.132,.132)
            py=y+t*(by-y)+detail_rng.uniform(-.115,.115)
            r=min(room(px,py)*.89,rng.uniform(.145,.371))
            z=ground(px,py)
            boulder(px,py,z,r,max(.165,level-z+r*.61),rng.choice(('Riprap','Stone','Sand')))

    # Layer broad angular grey rocks behind the western pool, stepping
    # down to smaller revetment stones beyond the crest. No guessed waterfall.
    for cx,cy,spread,peak,n in ((288.52,10.46,1.65,2.29,28),(291.12,8.16,1.46,1.26,17)):
        for i in range(n):
            t=(i+.25)/n
            x=cx+spread*cos(2.4*i)*sqrt(t)
            y=cy+spread*sin(2.4*i)*sqrt(t)
            z=ground(x,y)
            if z is None or z<level-.03:
                continue
            r=min(room(x,y)*.91,rng.uniform(.43,.92))
            if r>.17:
                boulder(x,y,z,r,peak*(1.09-.72*t)*rng.uniform(.68,1.12),
                        rng.choice(('Riprap','Stone','Zinc','Concrete')))

    # Area-weighted samples of the actual triangles, avoiding the water.
    for idx in rng.choices(range(len(tri)),weights=np.abs(det),k=462):
        s,t=rng.random(),rng.random()
        if s+t>1:
            s,t=1-s,1-t
        x,y,z=a[idx]+u[idx]*s+v[idx]*t
        if z<=level+.005 or (x-288.52)**2+(y-10.46)**2<1.15:
            continue
        r=min(room(x,y)*.94,shore(x,y)*.9,rng.uniform(.116,.438))
        if r<.08:
            continue
        selection=rng.random()
        if selection<.39:
            boulder(x,y,z,r,rng.uniform(.73,1.48)*r,rng.choice(('Stone','Riprap','Riverbed')))
        elif selection<.71 and r>.16:
            reeds(x,y,z,r)
        else:
            boulder(x,y,z,r,rng.uniform(.77,1.52)*r,
                        rng.choice(('Leaf0','Leaf1','Leaf2','Leaf3','Rose','Clay','Lime')),True)
    # Smaller angular ledges at the base of the central rock garden.
    for j in range(90):
        x=detail_rng.uniform(285.8,293.75)
        y=detail_rng.uniform(6.35,12.6)
        z=ground(x,y)
        if z is not None and z>level+.045:
            r=min(room(x,y)*.91,detail_rng.uniform(.17,.51))
            if r>.09:
                boulder(x,y,z,r,r*detail_rng.uniform(.61,1.24),
                        detail_rng.choice(('Riprap','Stone','Concrete')))
    assert triangles<25000
    return dict(counts,waterZ=level,triangles=triangles)
