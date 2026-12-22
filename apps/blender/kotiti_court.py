"""KOTITI Aurora Square, B_12091. An open court in the surveyed mass.

The four corners are estimates in local ENU metres from the two aerial
views. The public photographs show glazing, white bands, a planted garden
and planters. All their dimensions and arrangement below are approximate.
The real garden is at B1. The city has a continuous terrain mesh, so the
visual floor is raised to +0.40 m to avoid cutting through that mesh.
"""
from math import cos, hypot, pi, sin
from random import Random

from architecture import block

COURT = ((-23.,-2.), (-17.,-24.), (2.,-28.), (8.,4.))
FLOOR = .4


def _cut(obj, roof, h):
    """Keep the original bottom triangles and every exterior wall intact."""
    mesh = obj.data
    verts = [tuple(v.co) for v in mesh.vertices]
    keep = [tuple(f.vertices) for f in mesh.polygons if f.normal.z < .99]
    outside = [(f[3],f[2]) for f in keep if len(f)==4]
    assert len(outside)==49
    n = len(verts)
    verts.extend((x,y,z) for z in (h,FLOOR) for x,y in COURT)
    # For this footprint each chain of small rounded exterior segments
    # belongs to the same nearest corner. Insert a bridge triangle every
    # time an outer edge spans two corners of the inner loop.
    def near(index):
        x,y,_ = verts[index]
        return min(range(4),key=lambda i:hypot(COURT[i][0]-x,COURT[i][1]-y))
    cap = []
    for a,b in outside:
        assert abs(verts[a][2]-h)<.001 and abs(verts[b][2]-h)<.001
        i,j = near(a),near(b)
        cap.append((a,b,n+j))
        if i!=j:
            assert j==(i+1)%4
            cap.append((a,n+j,n+i))
    assert len(cap)==len(outside)+4
    for i in range(4):
        a,b = n+i,n+(i+1)%4
        keep.append((a,b,b+4,a+4))  # Normals point into the open court.
    floor = [(n+4,n+5,n+6),(n+4,n+6,n+7)]
    mesh.clear_geometry()
    mesh.from_pydata(verts,[],keep+cap+floor)
    mesh.update()
    assert all(f.normal.z>.999 for f in list(mesh.polygons)[len(keep):])
    cx,cy = (sum(a)/4 for a in zip(*COURT))
    for f in list(mesh.polygons)[len(keep)-4:len(keep)]:
        assert (cx-f.center.x)*f.normal.x+(cy-f.center.y)*f.normal.y>0

    # Bind only referenced roof vertices, so the overlay contains neither
    # spare plinth points nor a triangle across the inner opening.
    ids = sorted({i for tri in cap for i in tri})
    index = {v:i for i,v in enumerate(ids)}
    roof('Roof0',[(obj.location.x+verts[i][0],obj.location.y+verts[i][1],h+.025) for i in ids],
         [tuple(index[i] for i in tri) for tri in cap])


def _glazing(detail, p, h):
    # Reverse the CCW edge for the wall frame. Negative local y is now
    # towards the garden, matching the exterior block convention.
    for i,(x,y) in enumerate(COURT):
        u,v = COURT[i-1]
        w = hypot(u-x,v-y)
        dx,dy = (u-x)/w,(v-y)/w
        def wall(a,b,z):
            return p(x+a*dx-b*dy,y+a*dy+b*dx,z)
        def box(mat,l,r,z,t,near,far):
            block(detail,mat,wall,l,r,-far,-near,z,t)
        def panel(mat,l,r,z,t,d):
            detail(mat,[wall(s,-d,b) for s,b in ((l,z),(r,z),(r,t),(l,t))])
        # Hold the finishes back from the oblique corners. Adjacent wall
        # frames never project through one another at those junctions.
        panel('Shade',.12,w-.12,FLOOR,h-.065,.038)
        columns = round(w/1.58)
        span = (w-.64)/columns
        rise = (h-FLOOR)/6
        for j in range(columns+1):
            a = .32+j*span
            box('Alu',a-.035,a+.035,FLOOR,h-.12,.065,.172)
            if j==columns:
                continue
            l,r = a+.035,a+span-.035
            for k in range(6):
                z = FLOOR+k*rise
                bottom,top = z+.32,z+rise-.53
                panel('Teal' if k<2 else 'Pane0',l,r,bottom,top,.079)
                panel('Pane3',l,r,top,z+rise-.25,.087)
                panel('Steel',l,r,bottom+.94,bottom+1.003,.105)
                panel('Smoked',l,r,bottom+.05,bottom+.93,.092)
        # Miter the slab ends. Offset the adjacent returns from the bisector
        # by 1 cm to avoid overlapping end caps, including the acute NE side.
        def miter(j):
            a,b=COURT[j%4]
            ux,uy=COURT[(j-1)%4]
            vx,vy=COURT[(j+1)%4]
            ux,uy,vx,vy=ux-a,uy-b,vx-a,vy-b
            return (hypot(ux,uy)*hypot(vx,vy)+ux*vx+uy*vy)/abs(ux*vy-uy*vx)
        left,right=miter(i),miter(i-1)
        def ledge(t,d,z):
            a=.01-left*d
            b=w-.01+right*d
            return wall(a+(b-a)*t,d,z)
        for k in range(7):
            z = FLOOR+k*rise
            top = min(h,z+.23)
            block(detail,'Frame',ledge,0,1,-.49,-.18,max(FLOOR,z-.27),top)
            block(detail,'Graphite',ledge,0,1,-.52,-.495,top-.064,top)
        for j in range(1,columns,3):
            a = .32+j*span
            box('PearlWhite',a-.145,a+.145,FLOOR,FLOOR+rise-.29,.19,.56)


def _garden(detail, p):
    # Interpolate concentric borders about an interior point. Each patch
    # meets the next at a shared edge, with no coplanar overlapping fills.
    cx,cy = (sum(a)/4 for a in zip(*COURT))
    def ring(scale,z):
        return [p(cx+(x-cx)*scale,cy+(y-cy)*scale,FLOOR+z) for x,y in COURT]
    edge = ring(1.,.022)
    for mat,scale,z in [('Shade',.963,.022),('Stone',.93,.022),('Walk',.73,.022),
                        ('Concrete',.73,.19),('Frame',.71,.19),('Concrete',.71,.128)]:
        inner = ring(scale,z)
        for i in range(4):
            detail(mat,[edge[i-1],edge[i],inner[i],inner[i-1]])
        edge = inner
    detail('Lawn',edge,[(0,1,2),(0,2,3)])

    # Small specimen trees on the lawn edge. Counts and species inferred.
    rng = Random(12091)
    def pot(x,y):
        base = FLOOR+.128
        def circle(radius,z):
            return [p(x+radius*cos(i*pi/8),y+radius*sin(i*pi/8),base+z) for i in range(16)]
        sides = [(j,(j+1)%16,(j+1)%16+16,j+16) for j in range(16)]
        detail('Concrete',circle(.53,0)+circle(.76,.78),sides)
        detail('Stone',circle(.76,.78)+circle(.76,.87),sides)
        detail('Earth',circle(.76,.87),[(0,j,j+1) for j in range(1,15)])
        detail('Bark',circle(.095,.87)+circle(.041,3.01),sides)
        for i in range(7):
            angle = i*2.4
            dx,dy = cos(angle),sin(angle)
            def branch(u,v,z):
                return p(x+u*dx-v*dy,y+u*dy+v*dx,base+1.77+i*.14+u*1.21+z)
            block(detail,'Bark',branch,0,.76,-.027,.027,-.03,.03)
            for _ in range(74):
                a = rng.random()*pi*2
                r = rng.uniform(.11,.92)
                u,v = .76*dx+r*cos(a),.76*dy+r*sin(a)
                z = base+2.7+i*.14+rng.uniform(-.55,.55)
                extent = rng.uniform(.09,.21)
                ux,uy = cos(a)*extent,sin(a)*extent
                detail(rng.choice(('Leaf0','Leaf1','Leaf2','Leaf4')),
                       [p(x+u+du,y+v+dv,z+dz) for du,dv,dz in
                        [(-ux,-uy,-.08),(uy*.49,-ux*.49,.04),(ux,uy,.08),(-uy*.49,ux*.49,.04)]])
    for x,y in ((-15,-8),(-12.4,-18),(-.1,-6),(-2.5,-19)):
        pot(x,y)


def build(obj,component,h):
    assert obj.name=='B_12091' and abs(h-31)<.001
    _cut(obj,component('Roof'),h)
    def point(x,y,z):
        return (obj.location.x+x,obj.location.y+y,z)
    detail = component('Detail')
    _glazing(detail,point,h)
    _garden(detail,point)
    obj['court_visual_floor_m'] = FLOOR
    obj['court_estimate'] = ('공개 사진과 항공영상의 스퀘어가든. 실제 B1 정원은 연속 지형을 '
                             '뚫지 않도록 추정 지반에서 0.4m 위에 표현했다. 식재와 벽면 치수는 추정이다.')
