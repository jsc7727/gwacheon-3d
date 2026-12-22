"""B_445, 가일로 10. A curved RC slab and a recessed roof terrace.

The road view faces the 5→7 edge. Positive x therefore points right in
the photograph. Only the cadastral corners and register peak are fixed
dimensions. Curve radius, terrace, cladding and partial rear are estimates.
"""
from math import cos, hypot, pi, sin, sqrt

from architecture import block

SPLIT = 1/3
SETBACK = .245
DECK = 6.68
FLAT = 8.12
EAVE = 6.62
STEPS = 36


def _slab(obj,component,h):
    mesh = obj.data
    assert len(mesh.vertices)==8, 'Build the curved slab before any ridge cuts'
    p = [tuple(mesh.vertices[i].co) for i in (5,7,4,3)]
    assert all(abs(c[2])<.001 for c in p)
    a,b,c,d = p
    w = hypot(b[0]-a[0],b[1]-a[1])
    assert 12.50<w<12.54 and a[0]<b[0] and a[1]<b[1]
    # Interpolate across the surveyed trapezoid instead of forcing square
    # corners. The side and rear walls follow the original returns.
    def point(u,v,z):
        return tuple((1-v)*((1-u)*a[i]+u*b[i])+v*((1-u)*d[i]+u*c[i])
                     for i in (0,1))+(z,)
    def vertex(u,v,z):
        p.append(point(u,v,z))
        return len(p)-1
    roof,trim,skin = component('Roof'),component('Trim'),component('Facade')
    front,back = [],[]
    span = (1-SPLIT)*w
    drop = h-EAVE
    radius = (span**2+drop**2)/(2*drop)
    for i in range(STEPS+1):
        t = i/STEPS
        u = SPLIT+(1-SPLIT)*t
        z = h-radius+sqrt(radius**2-(span*t)**2)
        front.append(vertex(u,0,z))
        back.append(vertex(u,1,z))
    f0,f1 = vertex(0,0,DECK),vertex(SPLIT,0,DECK)
    m0,m1 = vertex(0,SETBACK,DECK),vertex(SPLIT,SETBACK,DECK)
    t0,t1 = vertex(0,SETBACK,FLAT),vertex(SPLIT,SETBACK,FLAT)
    b0,b1 = vertex(0,1,FLAT),vertex(SPLIT,1,FLAT)
    faces = [(0,2,1),(0,3,2),                         # footprint
             (f0,f1,m1,m0),(m0,m1,t1,t0),(t0,t1,b1,b0), # flat roof and return
             (1,front[0],f1),(1,f1,f0),(1,f0,0),          # south
             (2,b1,back[0]),(2,b0,b1),(2,3,b0),           # north
             (1,2,back[-1],front[-1]),                    # east
             (3,0,f0),(3,f0,m0),(3,m0,t0),(3,t0,b0),      # west
             (front[0],back[0],b1),(front[0],b1,t1),
             (front[0],t1,m1),(front[0],m1,f1)]           # raised left edge
    def world(v,offset=0):
        return (obj.location.x+v[0],obj.location.y+v[1],v[2]+offset)
    for ids,mat in [((f0,f1,m1,m0),'Paving'),((t0,t1,b1,b0),'PearlWhite')]:
        roof(mat,[world(p[i],.012) for i in ids])
    for i in range(STEPS):
        l,r = front[i],front[i+1]
        s,t = back[i],back[i+1]
        faces.extend([(l,r,t),(l,t,s),(1,r,l),(2,s,t)])
        # Keep even the visible overlay beneath the registered highest point.
        cap = [world(p[j],min(.012,max(0,(h-p[j][2])*.3))) for j in (l,r,t,s)]
        roof('Zinc',cap,[(0,1,2),(0,2,3)])
        # Light precast front fascia follows every segment of the same arc.
        for side,mat,offset in [((l,r),'Frame',.18),((t,s),'Zinc',.09)]:
            x,y = (p[j] for j in side)
            length = hypot(y[0]-x[0],y[1]-x[1])
            nx,ny = (y[1]-x[1])/length,(x[0]-y[0])/length
            strip = [world((v[0]+nx*q,v[1]+ny*q,v[2]-dz))
                     for dz in (.31,0) for v,q in ((x,offset),(y,offset),(y,0),(x,0))]
            # Shared segment ends need no internal caps.
            quads = [(0,3,2,1),(4,5,6,7),(0,1,5,4)]
            if i==0:quads.append((3,0,4,7) if mat=='Frame' else (1,2,6,5))
            if i==STEPS-1:quads.append((1,2,6,5) if mat=='Frame' else (3,0,4,7))
            trim(mat,strip,quads)
            # Cladding below the changing soffit line. Clip each upright
            # edge to the arc so no cladding crosses the fascia at the eave.
            for row in range(8):
                base = 6.264+.272*row
                if min(x[2],y[2])-.316-base<.024:
                    break
                left = .006 if (i+3*(row%2))%6==0 else 0
                right = .006 if (i+1+3*(row%2))%6==0 else 0
                if mat=='Zinc':
                    left,right = right,left
                def tile(v,u,z):
                    return world((v[0]+nx*.047-ny*u,v[1]+ny*.047+nx*u,z))
                skin('PearlWhite' if mat=='Frame' else 'Concrete',[
                    tile(x,left,base),tile(y,-right,base),
                    tile(y,-right,min(y[2]-.316,base+.258)),
                    tile(x,left,min(x[2]-.316,base+.258))])
    mesh.clear_geometry()
    mesh.from_pydata(p,[],faces)
    mesh.update()
    obj['arc_radius_estimate_m'] = radius
    obj['east_eave_estimate_m'] = EAVE
    obj['terrace_estimate_m'] = DECK
    return [world(v) for v in (a,b,c,d)], [world(p[j]) for j in (m0,m1)]


class Wall:
    def __init__(self,a,b,component):
        self.skin = component('Facade')
        self.trim = component('Trim')
        self.detail = component('Detail')
        self.x,self.y = a[:2]
        self.w = hypot(b[0]-a[0],b[1]-a[1])
        self.dx,self.dy = (b[0]-a[0])/self.w,(b[1]-a[1])/self.w

    def point(self,x,y,z):
        return (self.x+x*self.dx-y*self.dy,self.y+x*self.dy+y*self.dx,z)

    def face(self,mat,l,r,z,t,d):
        self.skin(mat,[self.point(x,-d,h) for x,h in ((l,z),(r,z),(r,t),(l,t))])

    def box(self,mat,l,r,z,t,d,e,detail=False):
        block(self.detail if detail else self.trim,mat,self.point,l,r,-e,-d,z,t)

    def tiles(self,north=False):
        self.face('Building',0,self.w,0,6.29,.02)
        self.box('Stone',0,self.w,.01,.27,.03,.085)
        # Staggered horizontal long tiles; northern upper wall is grey.
        for row in range(22):
            z = .28+.272*row
            count = round(self.w/1.32)
            dx = self.w/count
            for j in range(count+(row%2)):
                x = (j-.5*(row%2))*dx
                self.face('Concrete' if north and z>3.4 else 'PearlWhite',
                          max(0,x+.009),min(self.w,x+dx-.009),z,z+.258,.047)

    def window(self,l,r,z,t,n,glass='Teal',frame='Frame'):
        self.face('Shade',l,r,z,t,.077)
        for k in range(n):
            x = l+k*(r-l)/n
            self.face(glass,x+.043,x+(r-l)/n-.043,z+.04,t-.04,.084)
            if k:
                self.box(frame,x-.027,x+.027,z,t,.079,.123)
        for x in (l,r):
            self.box(frame,x-.043,x+.043,z-.042,t+.046,.055,.177)
        self.box(frame,l,r,t-.026,t+.046,.058,.175)
        self.box(frame,l-.069,r+.069,z-.081,z+.026,.051,.223)

    def port(self,x,z):
        def ring(radius,d):
            return [self.point(x+radius*cos(i*pi/16),-d,z+radius*sin(i*pi/16)) for i in range(32)]
        self.detail('Obsidian',ring(.306,.098),[(0,i,i+1) for i in range(1,31)])
        for mat,r0,d0,r1,d1 in [('Frame',.389,.078,.362,.203),
                                ('Steel',.362,.203,.304,.203),
                                ('Graphite',.304,.203,.304,.096)]:
            self.detail(mat,ring(r0,d0)+ring(r1,d1),
                        [(i,(i+1)%32,32+(i+1)%32,32+i) for i in range(32)])

    def rail(self,l,r,z,d,mat):
        for dz in (.095,.96):
            self.box(mat,l,r,z+dz,z+dz+.042,d-.029,d+.029,True)
        n = round((r-l)/(.148 if mat=='Graphite' else .53))
        for j in range(n+1):
            x = l+(r-l)*j/n
            delta = .013 if j%6 else .022
            self.box(mat,x-delta,x+delta,z,z+.96,d-.018,d+.018,True)

    def front(self):
        # Four detached stone piers, each with a short beam back to the wall.
        centres = [1.01+(self.w-2.02)*j/3 for j in range(4)]
        for x in centres:
            # The ground in front of this lot falls 0.39–0.86 m below the
            # common plinth level. Carry the four pads down into the slope.
            self.box('Stone',x-.229,x+.229,-1.08,.005,1.391,1.899,True)
            self.box('Building',x-.201,x+.201,.005,6.64,1.42,1.87,True)
            self.box('Ivory',x-.201,x+.201,6.32,6.64,.02,1.42,True)
            for k in range(11):
                self.face('Ivory',x-.2,x+.2,.015+k*.601,.6+k*.601,1.881)
        for a,b in zip(centres,centres[1:]):
            self.port((a+b)/2,5.79)
        self.window(.82,self.w-.82,3.62,5.01,10)
        self.window(.36,3.47,.23,2.87,3,'Smoked','Steel')
        self.window(3.95,self.w-1.07,.37,2.91,7,'Pane3','Steel')
        # Shallow projecting balcony and the smaller glass canopy to its left.
        l,r = 3.74,self.w-.61
        self.box('Frame',l-.08,r+.08,3.21,3.43,.07,1.04,True)
        self.rail(l,r,3.43,.96,'Graphite')
        for x in (l,r):
            for dz in (.095,.96):
                self.box('Graphite',x-.02,x+.02,3.43+dz,3.475+dz,.109,.931,True)
        self.box('Wave',.17,3.53,3.065,3.147,.055,1.33,True)
        for x in (.17,1.85,3.5):
            self.box('Alu',x-.026,x+.026,2.996,3.083,.05,1.36,True)
        self.box('Frame',.14,3.556,3.02,3.15,1.33,1.39,True)
        self.rail(.095,self.w*SPLIT-.17,DECK+.012,-.104,'Frame')


def build(obj,component,h,batches):
    assert obj.name=='B_445' and abs(h-8.69)<.001
    for key in list(batches):
        if key[0]==obj.name:
            del batches[key]
    corners,terrace = _slab(obj,component,h)
    for i,a in enumerate(corners):
        wall = Wall(a,corners[(i+1)%4],component)
        wall.tiles(north=i==2)
        if i==0:
            wall.front()
        else:
            # The sides are obscured. Keep the framing conservative and
            # leave the circular lights confined to the reviewed elevation.
            for x in (.24*wall.w,.69*wall.w):
                wall.window(x-.8,x+.8,4.01,5.41,2,'Pane3','Alu')
    upper = Wall(*terrace,component)
    upper.window(.09,upper.w-.09,DECK+.12,FLAT-.13,4,'Teal','Steel')
    side = Wall(corners[3],corners[0],component)
    side.rail(side.w*(1-SETBACK)+.05,side.w-.115,DECK+.012,-.1,'Frame')
    obj['street_walls'] = 1
    obj['profile'] = 'curve_slab'
