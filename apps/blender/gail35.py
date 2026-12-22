"""가일1로 35, two GIS footprints with one linked timber-house title.

See packages/gis/gail35-review.json. Aerial observations guide the roof
directions. Siding and openings use the older address views as a reference.
The current street-level identification of both footprints remains on hold.
"""
from math import cos, sin, radians, floor, hypot

from architecture import block


EAST = 'B_431'
WEST = 'B_432'
TOP = 10.5
BASE = {EAST:(5,21,20,17,16,15,11,10,9,4,3), WEST:(5,7,4,3)}
# Rotated survey coordinates, metres relative to each building origin.
RIDGE = 3.48
PORCH = -1.59
DORMERS = ((-4.38,-2.79),(-.04,1.55))
BROW, BACK = -5.04,-2.51


def _clip(poly,fn):
    """Clip in plan to the positive half of an affine function."""
    if not poly:
        return []
    out = []
    a = poly[-1]
    for b in poly:
        u,v = fn(*a),fn(*b)
        if u*v < 0:
            t = u/(u-v)
            out.append(tuple(x+t*(y-x) for x,y in zip(a,b)))
        if v>=0:
            out.append(b)
        a = b
    return out


def _strip(poly,axis,lo,hi):
    p = _clip(poly,lambda *q:q[axis]-lo)
    return _clip(p,lambda *q:hi-q[axis])


def _main(u,v):
    return TOP - max((RIDGE-u)*.454,(u-RIDGE)*1.49)


def _porch(u,v):
    return 7.94-abs(u-PORCH)*.543


def _cross(u,v):
    return max(TOP-.682*abs(v),9.23-1.03*abs(u-.04))


class House:
    def __init__(self,obj,component):
        self.obj,self.component = obj,component
        self.roof = component('Roof')
        self.detail = component('Detail')
        self.skin = component('Facade')
        self.trim = component('Trim')
        self.glass = component('Glazing')
        self.lines = []
        self.panels = []
        self.base = BASE[obj.name]
        a = radians(5.5 if obj.name==EAST else 6.65)
        self.c,self.s = cos(a),sin(a)
        mesh = obj.data
        assert len(mesh.vertices)==len(self.base)*2
        assert set(self.base)=={i for i,v in enumerate(mesh.vertices) if abs(v.co.z)<.001}
        self.points = []
        for i in self.base:
            x,y = mesh.vertices[i].co[:2]
            self.points.append((x*self.c+y*self.s,y*self.c-x*self.s))

    def local(self,u,v,z):
        return u*self.c-v*self.s, u*self.s+v*self.c,z

    def world(self,u,v,z):
        x,y,h = self.local(u,v,z)
        return x+self.obj.location.x,y+self.obj.location.y,h

    def plane(self,poly,profile):
        if len(poly)<3:
            return
        vertices = [(*p,profile(*p)) for p in poly]
        self.panels.append(vertices)
        # Roof material is offset toward the ridge height; never raise the
        # measured maximum. The subtle courses are illustrative, not a claim
        # that the registered roof material is slate or asphalt.
        self.roof('Graphite',[self.world(x,y,z+min(.013,(TOP-z)*.07)) for x,y,z in vertices])
        low,high = min(q[2] for q in vertices),max(q[2] for q in vertices)
        for j in range(floor(low/.134)+1,floor(high/.134)+1):
            z = j*.134
            if z>TOP-.05:
                continue
            band = _clip(vertices,lambda x,y,h:h-z)
            band = _clip(band,lambda x,y,h:z+.014-h)
            if len(band)>=3:
                self.detail('Zinc',[self.world(x,y,h+.019) for x,y,h in band])

    def join(self,index,profile):
        a,b = self.points[index],self.points[(index+1)%len(self.points)]
        wall = Wall(self,a,b)
        # Take the exact intersections at ridge / valley lines on each
        # surveyed edge. Only the top of the wall is split.
        xs = {0.,wall.width}
        for poly in self.panels:
            for u,v,z in poly:
                x = (u-a[0])*wall.x+(v-a[1])*wall.y
                y = (v-a[1])*wall.x-(u-a[0])*wall.y
                if abs(y)<.00001 and .00001<x<wall.width-.00001:
                    xs.add(round(x,7))
        pts = [wall.plan(x,0) for x in sorted(xs)]
        cap = [(*p,profile(*p)) for p in pts]
        self.lines.append([(*a,0.),(*b,0.),*cap[::-1]])
        wall.siding([(x,p[2]) for x,p in zip(sorted(xs),cap)])
        return wall

    def ridge(self,a,b,profile):
        """Two folded top faces with a dark drip edge, below the title height."""
        wall = Wall(self,a,b)
        for side in (-1,1):
            def fold(x,y,z):
                u,v = wall.plan(x,y)
                return self.world(u,v,min(TOP,profile(u,v)+z))
            lo,hi = sorted((side*.010,side*.132))
            block(self.detail,'Zinc',fold,.02,wall.width-.02,lo,hi,-.022,.037)

    def finish(self):
        """Weld the sloped panels, including the two dormer cheek returns,
        while preserving the original bottom triangles and ground edges.
        """
        import bmesh
        from mathutils import Vector
        mesh = self.obj.data
        verts = [(*p,0.) for p in self.points]
        faces = [tuple(self.base.index(i) for i in f.vertices)
                 for f in mesh.polygons if f.normal.z<-.99]
        def vertex(q):
            for i,p in enumerate(verts):
                if sum((a-b)**2 for a,b in zip(p,q))<1.e-10:
                    return i
            verts.append(q)
            return len(verts)-1
        pieces = [[vertex(p) for p in poly] for poly in self.panels+self.lines]
        # Insert vertices along the interior edges of adjacent cut panels.
        # A roof junction must not leave a T connection or duplicate a slab.
        positions = [Vector(p) for p in verts]
        for piece in pieces:
            row = []
            for i,j in zip(piece,piece[1:]+piece[:1]):
                if i==j:
                    continue
                row.append(i)
                a,d = positions[i],positions[j]-positions[i]
                cuts = []
                for k,p in enumerate(positions):
                    if k in (i,j):
                        continue
                    t = (p-a).dot(d)/d.length_squared
                    if 0<t<1 and (p-(a+t*d)).length<1.e-5:
                        cuts.append((t,k))
                row.extend(k for _,k in sorted(cuts))
            faces.append(tuple(row))
        original = [tuple(mesh.vertices[i].co) for i in self.base]
        xyz = original+[self.local(*p) for p in verts[len(original):]]
        mesh.clear_geometry()
        mesh.from_pydata(xyz,[],faces)
        mesh.update()
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3])
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges),self.obj.name
        bm.normal_update()
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        assert abs(sum(f.area*f.normal.z for f in mesh.polygons if f.normal.z>.01)-self.obj['area']) < .012


class Wall:
    def __init__(self,house,a,b):
        self.h = house
        self.start = a
        self.width = hypot(b[0]-a[0],b[1]-a[1])
        self.x,self.y = (b[0]-a[0])/self.width,(b[1]-a[1])/self.width

    def plan(self,x,y):
        return self.start[0]+self.x*x-self.y*y,self.start[1]+self.y*x+self.x*y

    def point(self,x,y,z):
        return self.h.world(*self.plan(x,y),z)

    def box(self,mat,l,r,b,t,near,far,layer=None):
        block(layer or self.h.trim,mat,self.point,l,r,-far,-near,b,t)

    def face(self,mat,l,r,b,t,d,layer=None):
        (layer or self.h.skin)(mat,[self.point(x,-d,z) for x,z in ((l,b),(r,b),(r,t),(l,t))])

    def siding(self,cap):
        """Horizontal lapped strips cut below the actual roof inclination."""
        w = self.width
        self.box('Curb',0,w,.015,.30,.011,.079)
        self.box('Frame',0,w,.298,.365,.015,.094)
        for (l,a),(r,b) in zip(cap,cap[1:]):
            # A continuous pale backing also closes the short triangular tips.
            self.h.skin('PearlWhite',[self.point(x,-.014,z) for x,z in
                                      ((l,.30),(r,.30),(r,b),(l,a))])
            for i in range(int(max(a,b)/.153)):
                z = .364+i*.153
                if z>=max(a,b)-.01:
                    break
                course = _clip([(l,z),(r,z),(r,z+.149),(l,z+.149)],
                               lambda x,t:a+(b-a)*(x-l)/(r-l)-t)
                if len(course)>=3:
                    self.h.skin('Frame',[self.point(x,-.046+(t-z)*.145,t) for x,t in course])
            self.rake(l,r,a,b)
        if w>.5:
            for x in (0.,w-.094):
                self.box('PearlWhite',x,x+.094,.325,min(cap[0][1],cap[-1][1])-.09,.028,.086)

    def rake(self,l,r,a,b):
        def slope(x,y,z):
            return self.point(x,y,a+(b-a)*(x-l)/(r-l)+z)
        block(self.h.detail,'Frame',slope,l,r,-.183,.021,-.192,-.024)
        block(self.h.detail,'PearlWhite',slope,l,r,-.207,.006,-.062,0.)

    def window(self,center,width,b,t,count=2,transom=None):
        """Painted casing, narrow shadow reveal and individual sash rails."""
        l,r = center-width/2,center+width/2
        self.face('Shade',l,r,b,t,.059)
        for x in (l-.078,r):
            self.box('PearlWhite',x,x+.078,b-.065,t+.092,.026,.138)
        self.box('Frame',l-.092,r+.092,t,t+.086,.023,.157)
        self.box('Frame',l-.106,r+.106,b-.083,b,.034,.191)
        self.box('Alu',l-.109,r+.109,b-.014,b+.009,.04,.196)
        for i in range(count):
            p,q = l+width*i/count,l+width*(i+1)/count
            self.face('Pane3' if i%2==0 else 'Smoked',p+.045,q-.045,b+.05,t-.05,.081,self.h.glass)
            for x in (p,q-.036):
                self.box('Building',x,x+.036,b,t,.069,.114)
            for z in (b,t-.04):
                self.box('Frame',p+.036,q-.036,z,z+.04,.068,.112)
            if transom:
                self.box('Building',p+.033,q-.033,transom,transom+.045,.072,.123)

    def entry(self,center):
        """Indicative door beneath the lower projecting gable, no address text."""
        l,r = center-.52,center+.52
        self.box('Steel',l,r,.18,2.43,.044,.107)
        self.face('Pane3',l+.105,r-.105,1.18,2.28,.126,self.h.glass)
        self.box('Frame',l+.105,r-.105,.356,1.045,.107,.139)
        for z in (1.46,1.91):
            self.box('Alu',l+.12,r-.12,z,z+.023,.12,.144)
        for x in (l-.103,r):
            self.box('Frame',x,x+.103,.148,2.54,.028,.201)
        self.box('Frame',l,r,2.43,2.54,.038,.204)
        self.box('Zinc',r-.162,r-.128,.83,1.27,.115,.19)
        for z in (.87,1.185):
            self.box('Steel',r-.174,r-.114,z,z+.043,.105,.211)
        self.box('Frame',l-.163,r+.163,2.526,2.593,.046,.316)
        self.box('Curb',l-.238,r+.238,.015,.135,.061,.74)
        self.box('Concrete',l-.161,r+.161,.135,.207,.066,.394)


def _axis_intersection(a,b,axis,position):
    t = (position-a[axis])/(b[axis]-a[axis])
    assert 0<=t<=1
    return tuple(x+t*(y-x) for x,y in zip(a,b))


def _dormer(h,near,far):
    """A low shed dormer replaces a rectangular patch of the west roof."""
    x,y = BROW,BACK
    bottom,top = _main(x,near),_main(y,near)-.11
    def lid(u,v):
        return top+.11*(u-x)/(y-x)
    h.plane([(x,near),(y,near),(y,far),(x,far)],lid)
    h.lines.append([(x,far,bottom),(x,near,bottom),(x,near,top),(x,far,top)])
    f = Wall(h,(x,far),(x,near))
    f.face('PearlWhite',0,f.width,bottom,top,.024)
    f.window(f.width*.5,f.width-.32,bottom+.165,top-.168)
    f.box('Frame',-.058,f.width+.058,top-.105,top-.022,.015,.159)
    for v,sign in ((near,-1),(far,1)):
        cheek = [(x,v,bottom),(y,v,lid(y,v)),(x,v,top)]
        if sign==1:
            cheek.reverse()
        h.lines.append(cheek)
        h.skin('PearlWhite',[h.world(u,b+sign*.021,z) for u,b,z in cheek])
        def slope(u,b,z):
            return h.world(u,b,lid(u,b)+z)
        block(h.detail,'Frame',slope,x-.074,y,v-.043,v+.043,-.097,-.022)


def _eastern_roof(h):
    p = h.points
    main = [p[0],*p[3:]]
    # The two dormer openings run down the west slope of the main ridge.
    h.plane(_strip(main,0,-20,BROW),_main)
    strip = _strip(main,0,BROW,BACK)
    last = -20
    for near,far in DORMERS:
        h.plane(_strip(strip,1,last,near),_main)
        _dormer(h,near,far)
        last = far
    h.plane(_strip(strip,1,last,20),_main)
    h.plane(_strip(main,0,BACK,RIDGE),_main)
    h.plane(_strip(main,0,RIDGE,20),_main)
    # The entire smaller northern gable is bounded by survey edges 5–21–20–17.
    h.plane(_strip(p[:4],0,-20,PORCH),_porch)
    h.plane(_strip(p[:4],0,PORCH,20),_porch)
    a,b = p[0],p[3]
    peak = _axis_intersection(a,b,0,PORCH)
    gap = [(*a,_porch(*a)),(*peak,_porch(*peak)),(*b,_porch(*b)),
           (*b,_main(*b)),(*a,_main(*a))]
    h.lines.append(gap)
    h.skin('PearlWhite',[h.world(x,y+.018,z) for x,y,z in gap])
    # Return the gable trim and overlap the horizontal siding on the
    # triangular reveal visible above the lower entrance roof.
    reveal = Wall(h,a,b)
    reveal.rake(0,reveal.width,_main(*a),_main(*b))
    for p0,p1 in ((a,peak),(peak,b)):
        end = [(*p0,_porch(*p0)),(*p1,_porch(*p1)),(*p1,_main(*p1)),(*p0,_main(*p0))]
        for i in range(39,65):
            base = .364+i*.153
            band = _strip(end,2,base,base+.149)
            if len(band)>=3:
                h.skin('Frame',[h.world(x,y+.051-(z-base)*.145,z) for x,y,z in band])
    h.ridge(_axis_intersection(p[7],p[8],0,RIDGE),
            _axis_intersection(p[10],p[0],0,RIDGE),_main)
    h.ridge(peak,_axis_intersection(p[1],p[2],0,PORCH),_porch)
    # The small square northwest roof projection has no identified function.
    u,v = -4.96,3.15
    high = _main(u,v)+.79
    def box(x,y,z):
        return h.world(x,y,(_main(x,y)-.045 if not z else high))
    block(h.detail,'Zinc',box,u-.331,u+.331,v-.331,v+.331,0,1)
    block(h.detail,'Graphite',h.world,u-.373,u+.373,v-.373,v+.373,high,high+.093)


def _western_roof(h):
    # Two shorter opposing ridges die into the higher E–W roof. Splitting
    # each quadrant at equal elevation gives a continuous, exact valley.
    for dx in (1,-1):
        for dy in (1,-1):
            quadrant = _clip(h.points,lambda u,v:dx*(u-.04))
            quadrant = _clip(quadrant,lambda u,v:dy*v)
            def difference(u,v):
                return (TOP-.682*dy*v)-(9.23-1.03*dx*(u-.04))
            h.plane(_clip(quadrant,difference),_cross)
            h.plane(_clip(quadrant,lambda x,y:-difference(x,y)),_cross)
    a,b,c,d = h.points
    h.ridge(_axis_intersection(d,a,1,0.),_axis_intersection(b,c,1,0.),_cross)
    meet = (TOP-9.23)/.682
    h.ridge(_axis_intersection(a,b,0,.04),(.04,-meet),_cross)
    h.ridge((.04,meet),_axis_intersection(c,d,0,.04),_cross)


def _east(h):
    _eastern_roof(h)
    walls = [h.join(i,_porch if i<3 else _main) for i in range(11)]
    # Seen from the old north road the taller, eastern gable is on the left.
    gable = walls[10]
    c = (h.points[10][0]-RIDGE)/(-gable.x)
    for x in (c-.379,c+.379):
        gable.window(x,.501,7.28,8.99,1)
    gable.window(c,2.24,4.09,5.48,3)
    gable.window(c,1.89,1.08,2.42)
    porch = walls[1]
    porch.entry(porch.width*.53)
    porch.window(porch.width*.53,1.66,4.18,5.40)
    # Small conventional lights fill the unobserved returns. No tenant or
    # rear-door use is inferred from the historical views.
    for i,bays in ((0,(.5,)),(2,(.5,)),(4,(.38,.75)),(5,(.25,.74)),
                   (7,(.51,)),(8,(.19,.50,.81))):
        wall = walls[i]
        for j,factor in enumerate(bays):
            width = 1.17 if i in (0,2,4) else 1.54
            wall.window(wall.width*factor,width,3.97,5.31)
            if i!=4 or j:
                wall.window(wall.width*factor,width,1.09,2.34)
    walls[7].window(walls[7].width*.51,.87,7.14,8.53,2)


def _west(h):
    _western_roof(h)
    walls = [h.join(i,_cross) for i in range(4)]
    # The roof identity is distinct from the larger eastern footprint.
    # No current street-level identification is asserted for this one.
    for i in (0,2):
        face = walls[i]
        mid = face.width*.5
        face.window(mid,1.04,6.94,8.16)
        face.window(mid,1.98,4.04,5.48,3)
        if i==0:
            face.window(mid,1.84,1.04,2.32)
        else:
            face.entry(mid+.42)
    for i in (1,3):
        face = walls[i]
        for t in ((.34,.67) if i==1 else (.22,.5,.78)):
            face.window(face.width*t,1.18 if i==1 else 1.45,4.06,5.44)
            if i==3:
                face.window(face.width*t,1.38,1.08,2.39)
        if i==3:
            face.window(face.width*.5,1.21,7.33,8.74)


def build(obj,component,h,batches):
    """Build a roof study. Keep both current street-review flags disabled."""
    assert obj.name in BASE and obj['register']=='110811087' and abs(h-TOP)<.001
    assert obj['floors']==3
    for key in tuple(batches):
        if key[0]==obj.name and key[1] in ('Facade','Trim','Roof','Aerial','Entry',
                                            'Equipment','Glazing','Detail','Sign'):
            del batches[key]
    house = House(obj,component)
    (_east if obj.name==EAST else _west)(house)
    house.finish()
    obj['profile'] = 'gail35'
    obj['street_walls'] = 0
    obj['observed_sign'] = ''
    obj['roof_approximate'] = True
