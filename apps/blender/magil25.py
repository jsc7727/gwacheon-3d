"""B_13831, 과천대로7마길 25. The short street face has two survey edges.

Coordinates are metres from the south end of the street face. Local X runs
along the elevation, Y toward the back of the plot. Apart from the GIS
perimeter and register height, dimensions are visual fits. See
packages/gis/magil25-review.json for the views and unobserved areas.
"""
from math import cos, hypot, pi, sin

from architecture import block


HIGH = 16.029
BASE = (8,4,3,5,9)


class Site:
    def __init__(self,obj,component):
        mesh = obj.data
        assert len(mesh.vertices)==10 and obj.name=='B_13831'
        assert all(abs(mesh.vertices[i].co.z)<.001 for i in BASE)
        self.base = [tuple(mesh.vertices[i].co[:2]) for i in BASE]
        a,m,b,c,d = self.base
        def length(p,q):
            return hypot(p[0]-q[0],p[1]-q[1])
        self.joint = length(a,m)
        self.w = self.joint+length(m,b)
        self.d = length(a,d)
        assert 10.13<self.w<10.15 and 15.73<self.d<15.75 and a[1]<b[1] and c[0]<b[0]
        self.obj = obj
        self.component = component
        self.roof = component('Roof')
        self.detail = component('Detail')

    def local(self,x,y,z):
        a,m,b,c,d = self.base
        # Keep the surveyed middle point (less than 1 mm off the chord).
        if x<self.joint:
            left,right,t = a,m,x/self.joint
        else:
            left,right,t = m,b,(x-self.joint)/(self.w-self.joint)
        u,v = x/self.w,y/self.d
        return tuple(((1-t)*left[i]+t*right[i])*(1-v)
                     + ((1-u)*d[i]+u*c[i])*v for i in range(2))+(z,)

    def at(self,x,y,z):
        a,b,_ = self.local(x,y,z)
        return a+self.obj.location.x,b+self.obj.location.y,z

    def box(self,mat,l,r,b,t,low,high,layer=None):
        assert l<r and b<t and low<high
        block(layer or self.detail,mat,self.at,l,r,b,t,low,high)

    def wall(self,x,y,dx,dy):
        def point(u,v,z):
            return self.at(x+dx*u-dy*v,y+dy*u+dx*v,z)
        return Wall(point,self.component)


class Wall:
    def __init__(self,point,component):
        self.at = point
        self.component = component
        self.skin = component('Facade')
        self.trim = component('Trim')
        self.glass = component('Glazing')
        self.detail = component('Detail')

    def face(self,mat,l,r,b,t,d=.034,layer=None):
        assert l<r and b<t,(mat,l,r,b,t)
        (layer or self.skin)(mat,[self.at(x,-d,z) for x,z in ((l,b),(r,b),(r,t),(l,t))])

    def box(self,mat,l,r,b,t,d,e,layer=None):
        assert l<r and b<t and d<e,(mat,l,r,b,t,d,e)
        block(layer or self.trim,mat,self.at,l,r,-e,-d,b,t)

    def window(self,l,r,b,t,n=2,*,split=None,blind=None,frame='Obsidian',tone='Pane3'):
        """Separate jambs, sill, recessed double sash and shallow light reveals."""
        self.face('Shade',l,r,b,t,.056)
        for x in (l,r-.058):
            self.box(frame,x,x+.058,b,t,.044,.174)
        for z in (b,t-.058):
            self.box(frame,l+.058,r-.058,z,z+.058,.044,.174)
        self.box('Zinc',l-.035,r+.035,b-.052,b,.023,.212)
        self.box('Alu',l-.035,r+.035,b-.038,b-.024,.209,.216)
        pitch = (r-l-.116)/n
        for i in range(n):
            x = l+.058+i*pitch
            p,q = x+.023,x+pitch-.023
            depth = .081 + .017*(i%2)
            self.face(tone,p,q,b+.07,t-.067,depth,self.glass)
            if i:
                self.box(frame,x-.027,x+.026,b+.058,t-.058,.062,.157)
            if i==blind:
                z = (split or b)+(t-(split or b))*.45
                self.face('Blind',p+.02,q-.02,z,t-.096,.117,self.glass)
                for j in range(int((t-z-.12)/.069)):
                    self.face('Alu',p+.02,q-.02,z+j*.069,z+j*.069+.009,.12,self.glass)
        if split:
            self.box(frame,l+.058,r-.058,split,split+.049,.108,.151)

    def handle(self,x,z):
        self.box('Steel',x-.017,x+.017,z,z+.62,.211,.248,self.detail)
        for b in (z+.046,z+.541):
            self.box('Alu',x-.016,x+.016,b,b+.026,.093,.224,self.detail)

    def inset(self,depth):
        return Wall(lambda u,v,z:self.at(u,v+depth,z),self.component)

    def brick(self,l,r,b,t):
        """Thin horizontal joints on the pale long-format brick facing."""
        self.face('WhiteBrick',l,r,b,t,.026)
        step = .081
        for j in range(int(b/step)+1,int(t/step)+1):
            z = j*step
            if z+.005<t:
                self.face('Concrete',l,r,z,z+.005,.030,self.trim)

    def reveal(self,l,r,b,t,depth):
        self.box('WhiteBrick',l-.045,l,b,t,-depth,.025)
        self.box('WhiteBrick',r,r+.045,b,t,-depth,.025)
        self.box('Concrete',l,r,t,t+.025,-depth,.023)
        self.box('Zinc',l-.012,r+.012,b-.046,b,-depth,.065)
        return self.inset(depth)

    def openings(self,w,b,t,holes):
        """Make real cut-outs in the masonry instead of projecting a window grid."""
        last = 0.
        for x,y,lo,hi in holes:
            assert last<=x<y<=w and b<lo<hi<t
            if x>last:self.brick(last,x,b,t)
            self.brick(x,y,b,lo)
            self.brick(x,y,hi,t)
            last = y
        if last<w:self.brick(last,w,b,t)


SOFFIT = 3.50
TERRACE = 10.33
EAVE = 13.84
RECESS = 1.76
DORMER = (6.55,10.69)
TOP = 15.26


def _shell(site):
    """Model the gable and the south dormer with one projected roof face per XY.

    The garage paving, underside of the raised house, and balcony floor are
    finish layers. No extra sites are introduced into the terrain contact loop.
    """
    mesh = site.obj.data
    w,d = site.w,site.d
    verts = [(*p,0.) for p in site.base]
    faces = [tuple(BASE.index(i) for i in f.vertices) for f in mesh.polygons if f.normal.z<-.99]
    assert len(faces)==3
    verts.extend((*p,.065) for p in site.base)
    for i in range(5):
        j = (i+1)%5
        faces.append((i,j,j+5,i+5))
    ids = {}
    def face(coords,material=None):
        indices = []
        for xyz in coords:
            if xyz not in ids:
                ids[xyz] = len(verts)
                verts.append(site.local(*xyz))
            indices.append(ids[xyz])
        faces.append(tuple(indices))
        if material:
            # The apex itself is exactly at the registered height.
            site.roof(material,[site.at(x,y,z+min(.016,(HIGH-z)*.03)) for x,y,z in coords])
    def wall(a,b,z,t):
        face([(*a,z),(*b,z),(*b,t),(*a,t)])
    # Solid backing to the recessed windows above the open parking level.
    for b,t,front in ((SOFFIT,TERRACE,.45),(TERRACE,EAVE,RECESS)):
        loop = ((.31,front),(w-.31,front),(w-.31,d-.31),(.31,d-.31))
        for a,c in zip(loop,loop[1:]+loop[:1]):
            wall(a,c,b,t)

    ridge = w*.5
    def height(x):
        return EAVE+(HIGH-EAVE)*(1.-abs(x-ridge)/ridge)
    near,far = DORMER
    x0 = .58
    x1 = (TOP-EAVE)*ridge/(HIGH-EAVE)
    strips = (0.,x0,x1,ridge,site.joint,w)
    for l,r in zip(strips,strips[1:]):
        for b,t in ((0,near),(near,far),(far,d)):
            dormer = l==x0 and b==near
            a,c = (TOP,TOP) if dormer else (height(l),height(r))
            face([(l,b,a),(r,b,c),(r,t,c),(l,t,a)],'Graphite')
    wall((x0,far),(x0,near),height(x0),TOP)
    face([(x0,near,height(x0)),(x1,near,TOP),(x0,near,TOP)])
    face([(x1,far,TOP),(x0,far,height(x0)),(x0,far,TOP)])
    for y in (RECESS,d-.31):
        gable = [(.31,y,EAVE),(w-.31,y,EAVE),(ridge,y,HIGH-.14)]
        face(gable if y==RECESS else gable[::-1])
    mesh.clear_geometry()
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    projected = sum(f.normal.z*f.area for f in mesh.polygons if f.normal.z>.01)
    assert abs(projected-site.obj['area'])<.009,(projected,site.obj['area'])


def _roof(site):
    w,d = site.w,site.d
    ridge = w/2
    k = (HIGH-EAVE)/ridge
    near,far = DORMER
    left = .58
    right = (TOP-EAVE)/k
    def slope(x,y,z):
        return site.at(x,y,EAVE+k*min(x,w-x)+z)
    # Raised folded seams break off at the actual rectangular dormer cut.
    for i in range(1,32):
        y = d*i/32
        runs = [(0.,ridge-.12),(ridge+.12,w)]
        if near-.025<y<far+.025:
            runs = [(0.,left),(right+.02,ridge-.12),(ridge+.12,w)]
        for l,r in runs:
            block(site.detail,'Zinc',slope,l,r,y-.014,y+.014,.011,.047)
    # Turn the fascia over both eaves, leaving clearance at the ridge.
    for l,r in ((0,.124),(w-.124,w)):
        block(site.roof,'Zinc',slope,l,r,0,d,-.159,.009)
    for l,r in ((.0,ridge-.094),(ridge+.094,w)):
        for y in (0,d-.066):
            block(site.roof,'Zinc',slope,l,r,y,y+.066,-.145,.019)
    for y in (near,far-.069):
        site.box('Zinc',left-.05,right+.02,y,y+.069,TOP-.13,TOP+.023)
    f = site.wall(left,far,0,-1)
    span = far-near
    b = EAVE+left*k
    f.face('Graphite',0,span,b,TOP,.018)
    f.window(.21,span-.21,b+.16,TOP-.16,4,tone='Smoked')
    f.box('Zinc',-.08,span+.08,TOP-.091,TOP+.04,-.04,.116)
    for y,direction in ((near,1),(far,-1)):
        bounds = [(left,b),(right,TOP),(left,TOP)]
        site.roof('Graphite',[site.at(x,y-.016*direction,z) for x,z in
                              (bounds if direction>0 else bounds[::-1])])


def _front(site):
    w = site.w
    f = site.wall(0,0,1,0)
    center = site.joint
    for i,b in enumerate((SOFFIT,6.91)):
        t = 6.91 if not i else TERRACE
        holes = [(1.37,3.61,b+.67,t-.46),
                 (center-.215,center+.215,b+.56,t-.43),
                 (w-3.61,w-1.37,b+.67,t-.46)]
        f.openings(w,b,t,holes)
        for j,(l,r,lo,hi) in enumerate(holes):
            inner = f.reveal(l,r,lo,hi,.385 if j!=1 else .245)
            if j==1:
                inner.window(l,r,lo,hi,1,tone='Smoked')
            else:
                inner.window(l,r,lo,hi,2,tone='Smoked',blind=1 if j==2 and i==0 else None)
                for x in ((l+r)/2-.071,(l+r)/2+.071):
                    inner.box('Steel',x-.013,x+.013,lo+.86,lo+1.16,.12,.171)
    # The brass-coloured strip frames the two narrow stacked lights.
    for x in (center-.279,center+.221):
        f.box('Brass',x,x+.058,SOFFIT,TERRACE,.024,.071)
    for b,t in ((SOFFIT,SOFFIT+.56),(6.91-.43,6.91+.56),(TERRACE-.43,TERRACE)):
        f.box('Brass',center-.222,center+.222,b,t,.024,.067)
    f.box('Zinc',0,w,SOFFIT-.068,SOFFIT,.018,.077)
    f.box('Concrete',0,w,TERRACE-.19,TERRACE,.024,.087)
    # Inset top-floor terrace with a broad continuous gable surround.
    for l,r in ((0,.54),(w-.54,w)):
        f.box('WhiteBrick',l,r,TERRACE,EAVE,-RECESS,.026)
        f.brick(l,r,TERRACE,EAVE)
    site.box('Curb',.54,w-.54,0,RECESS,TERRACE-.095,TERRACE)
    for i in range(1,15):
        x = .54+i*(w-1.08)/15
        site.box('Concrete',x,x+.009,0,RECESS,TERRACE,TERRACE+.004)
    inside = f.inset(RECESS-.035)
    inside.face('Graphite',.54,w-.54,TERRACE,EAVE)
    for l,r in ((1.39,3.59),(w-3.59,w-1.39)):
        inside.window(l,r,TERRACE+.145,EAVE-.52,2,tone='Smoked')
        inside.box('Steel',l-.05,r+.05,TERRACE+.036,TERRACE+.141,.02,.208)
    k = (HIGH-EAVE)/(w/2)
    for l,r in ((0,w/2),(w/2,w)):
        def rake(x,y,z):
            return site.at(x,y,EAVE+k*min(x,w-x)+z)
        block(f.trim,'WhiteBrick',rake,l,r,-.027,RECESS,-.52,-.018)
        block(f.trim,'Zinc',rake,l,r,-.063,.01,-.135,0.)
    inside.skin('Graphite',[inside.at(x,-.032,z) for x,z in
                            ((.54,EAVE),(w-.54,EAVE),(w/2,HIGH-.22))])
    # Slim terrace edge. The rails sit behind the masonry returns.
    for z in (.095,1.041):
        site.box('Graphite',.53,w-.53,.18,.226,TERRACE+z,TERRACE+z+.043)
    for i in range(7):
        x = .565+(w-1.13)*i/6
        site.box('Steel',x-.019,x+.019,.17,.232,TERRACE+.01,TERRACE+1.08)


def _pipe(f,x,offset):
    """Bent rainwater leader in the exposed side wall frame."""
    def slope(a,d,z):
        return f.at(a-offset*(4.96-z)/1.02,d,z)
    f.box('Graphite',x-.062,x+.062,4.96,EAVE,.05,.173)
    block(f.detail,'Graphite',slope,x-.062,x+.062,-.173,-.05,3.94,4.96)
    x -= offset
    f.box('Graphite',x-.062,x+.062,.27,3.94,.05,.173)
    f.box('Graphite',x-.063,x+.063,.211,.316,.05,.273)
    for z in (.52,2.84,3.83,5.05,7.61,9.94,12.8):
        p = x+(offset if z>4 else 0)
        f.box('Zinc',p-.077,p+.077,z,z+.046,-.113 if z<SOFFIT else .015,.188)


def _other_walls(site):
    w,d = site.w,site.d
    south = site.wall(0,d,0,-1)
    north = site.wall(w,0,0,1)
    rear = site.wall(w,d,-1,0)
    for j,(b,t) in enumerate(zip((SOFFIT,6.91,TERRACE),(6.91,TERRACE,EAVE))):
        # The south return faces a vacant lot. The near neighbour obscures
        # the north wall. Use a restrained version of the same window there.
        window = (d*.44-.50,d*.44+.50,b+.66,t-.54)
        south.openings(d,b,t,[window])
        south.reveal(*window,.26).window(*window,1,tone='Smoked')
        window = (d*.55,d*.55+.61,b+.86,t-.48)
        north.openings(d,b,t,[window])
        north.reveal(*window,.26).window(*window,1,tone='Smoked')
        back = [(.91,3.91,b+.74,t-.52),(w-3.89,w-.95,b+.74,t-.52)]
        rear.openings(w,b,t,back)
        for l,r,lo,hi in back:
            inner = rear.reveal(l,r,lo,hi,.246)
            inner.window(l,r,lo,hi,blind=0 if j==1 else None)
    rear.skin('WhiteBrick',[rear.at(x,-.026,z) for x,z in ((0,EAVE),(w,EAVE),(w/2,HIGH))])
    for f in (south,north):
        f.box('Graphite',0,d,EAVE-.14,EAVE,.024,.137)
        f.box('Alu',0,d,EAVE-.035,EAVE,.127,.158)
        f.box('Concrete',0,d,SOFFIT-.08,SOFFIT,.012,.064)
    _pipe(south,d*5/6,1.85)


def _parking(site):
    """Covered hardscape, exposed structure and setback pedestrian door."""
    from fieldwork import lettering
    w,d = site.w,site.d
    site.box('Brick',0,w,0,d,.033,.073)
    site.box('PearlWhite',0,w,0,d,SOFFIT-.12,SOFFIT)
    # Narrow linear white markings and paired black/yellow rubber stops.
    for x in (2.94,5.23,7.57,9.99):
        site.box('Frame',x-.039,x+.039,.075,5.29,.074,.081)
    for x in (4.08,6.40,8.84):
        for center in (x-.696,x+.696):
            end = ((4.203,.076),(4.246,.204),(4.37,.204),(4.412,.076))
            points = [site.at(x,y,z) for x in (center-.32,center+.32) for y,z in end]
            site.detail('Obsidian',points,[(0,1,2,3),(7,6,5,4),(0,4,5,1),
                                          (1,5,6,2),(2,6,7,3),(3,7,4,0)])
            for dx in (-.216,.127):
                for ((y,z),(u,v)) in zip(end,end[1:]):
                    site.detail('Yellow',[site.at(a,b,c+.006) for a,b,c in (
                        (center+dx,y,z),(center+dx+.089,y,z),(center+dx+.089,u,v),(center+dx,u,v))])
    # Board-formed dividing wall leaves the last right-hand bay unobstructed.
    site.box('Building',7.48,7.72,.47,5.51,.073,SOFFIT-.12)
    for x,y in ((.16,.21),(.16,5.31),(.16,11.12),(w-.53,5.16),(w-.53,11.2)):
        site.box('PearlWhite',x,x+.421,y,y+.51,.073,SOFFIT-.12)
        site.box('Curb',x-.013,x+.433,y-.009,y+.519,.073,.212)
    # Circular formwork ties on the exposed cast concrete.
    for x,sign in ((7.478,-1),(7.722,1)):
        wall = site.wall(x,.47 if sign==1 else 5.51,0,sign)
        for i in range(6):
            for j in range(4):
                u,z = .4+.84*i,.45+.802*j
                wall.detail('Zinc',[wall.at(u+.023*cos(t*pi/5),-.005,z+.023*sin(t*pi/5))
                                    for t in range(10)])
    # Dark glass at the inner left entrance, and the white-on-black 25 plate.
    site.box('WhiteBrick',.10,2.84,4.19,8.48,.074,SOFFIT-.12)
    door = site.wall(.1,4.19,1,0)
    door.window(1.07,2.69,.134,3.21,2,split=2.47,tone='Smoked')
    door.handle(1.798,.96)
    door.handle(1.964,.96)
    door.face('Obsidian',.018,1.056,.121,3.284,.042)
    door.box('Graphite',.521,1.042,.12,3.284,.048,.131,door.detail)
    door.box('Obsidian',.545,1.018,1.454,2.231,.123,.15,door.detail)
    lettering(site.component('Sign'),door.at,'25','Frame',.782,1.984,.179,.371,.247)
    door.box('Steel',.696,.878,1.15,1.397,.13,.157,door.detail)
    door.box('Obsidian',.718,.853,1.249,1.38,.15,.163,door.detail)
    door.box('Alu',1.05,2.74,.123,.165,.04,.344,door.detail)
    # The return in the glazing meets the back of the two left bays.
    jamb = site.wall(2.84,4.19,0,1)
    jamb.window(.01,1.31,.132,3.31,1,split=2.47,tone='Smoked')
    garage = site.wall(2.84,5.5,1,0)
    garage.window(.0,4.64,.132,3.31,4,split=2.47,tone='Smoked')
    for x in (1.41,4.12,6.51,8.78):
        for y in (1.45,4.35,8.61):
            site.box('Steel',x-.112,x+.112,y-.116,y+.116,SOFFIT-.153,SOFFIT-.119)
            site.box('Light',x-.092,x+.092,y-.092,y+.092,SOFFIT-.168,SOFFIT-.153)
    # Internal enclosed portion is indicative; no claim about the tenant.
    site.box('Concrete',.104,w-.127,10.48,d-.18,.071,SOFFIT-.12)
    rear = site.wall(w-.127,d-.18,-1,0)
    rear.window(.61,w-1.12,.188,3.12,6,split=2.41,tone='Smoked')
    rear.handle(3.18,1.12)


def build(obj,component,h,batches):
    assert abs(h-HIGH)<.001 and obj['floors']==4
    site = Site(obj,component)
    for key in tuple(batches):
        if key[0]==obj.name and key[1] in ('Facade','Trim','Roof','Aerial','Entry',
                                            'Equipment','Glazing','Detail','Sign'):
            del batches[key]
    _shell(site)
    _roof(site)
    _front(site)
    _other_walls(site)
    _parking(site)
    obj['profile'] = 'magil25'
    obj['street_walls'] = 2
    obj['observed_sign'] = '25'
    obj['eave_estimate_m'] = EAVE
    obj['terrace_estimate_m'] = TERRACE
    obj['soffit_estimate_m'] = SOFFIT-.12
