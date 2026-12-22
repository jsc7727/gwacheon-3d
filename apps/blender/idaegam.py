"""찬우물로 28, front building only. See packages/gis/idaegam-review.json.

The address is shared by B_3074 and B_5595. Only B_3074 lies on the
restaurant's published lot 11-4. The arch, portal and glazing are fitted
to public exterior photographs and the SE step in the survey footprint.
"""
from math import cos, sin, pi, hypot

from architecture import block
from fieldwork import lettering


BASE = (13,11,10,9,4,3,5)
WING,PORTAL = 5.79,6.50
WIDTH = 3.74
SIGN = '異岱感'
PLASTER = 'PearlWhite'


def _shell(obj,component):
    """Keep all seven ground edges for grade sampling. Split only at roof level."""
    mesh = obj.data
    assert len(mesh.vertices)==14 and all(abs(mesh.vertices[i].co.z)<.001 for i in BASE)
    p = {i:tuple(mesh.vertices[i].co[:2]) for i in BASE}
    dx,dy = (a-b for a,b in zip(p[11],p[13]))
    length = hypot(dx,dy)
    assert abs(length-5.482)<.002
    p[14] = tuple(a+WIDTH*(b-a)/length for a,b in zip(p[13],p[11]))
    p[15] = tuple(a+b-c for a,b,c in zip(p[14],p[5],p[13]))
    verts,indices,faces = [],{},[]
    def face(points):
        row=[]
        for k,z in points:
            if (k,z) not in indices:
                indices[k,z]=len(verts)
                verts.append((*p[k],z))
            row.append(indices[k,z])
        faces.append(tuple(row))
    def wall(a,b,lo,hi):
        face(((a,lo),(b,lo),(b,hi),(a,hi)))
    for f in mesh.polygons:
        if f.normal.z<-.99:
            face([(i,0.) for i in f.vertices])
    for a,b in zip(BASE,BASE[1:]+BASE[:1]):
        wall(a,b,0.,.072)
        if a not in (5,13):
            wall(a,b,.072,WING)
    # Pull the core back through the porch. Its soffit and deck are separate
    # finish geometry so the projected body area counts the overhang once.
    for a,b in ((5,15),(15,14),(14,11)):
        wall(a,b,.072,WING)
    roof = component('Roof')
    def cap(ring,triangles,z,mat):
        for tri in triangles:
            face([(ring[i],z) for i in tri])
        roof(mat,[(obj.location.x+p[i][0],obj.location.y+p[i][1],z+.016)
                  for i in ring],triangles)
    # Two polygons: the setback roof and the slightly taller rectangular
    # portico. Its slim parapet is part of the parent, at the register peak.
    ring = (14,11,10,9,4,3,5,15)
    cap(ring,((0,1,7),(1,2,3),(1,3,7),(7,3,6),(6,3,4),(6,4,5)),WING,'Roof1')
    high = (13,14,15,5)
    center = [sum(p[i][k] for i in high)/4 for k in (0,1)]
    inner = (16,17,18,19)
    for i,j in zip(high,inner):
        p[j] = tuple(.913*x+.087*c for x,c in zip(p[i],center))
    for i in range(4):
        a,b = high[i],high[(i+1)%4]
        l,r = inner[i],inner[(i+1)%4]
        wall(a,b,WING,PORTAL)
        face(((a,PORTAL),(b,PORTAL),(r,PORTAL),(l,PORTAL)))
        wall(r,l,PORTAL-.145,PORTAL)
    cap(inner,((0,1,2),(0,2,3)),PORTAL-.145,'Zinc')
    mesh.clear_geometry()
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    assert abs(sum(f.area for f in mesh.polygons if f.normal.z>.99)-obj['area'])<.03
    return p


class Wall:
    def __init__(self,component,origin,a,b):
        self.x,self.y = a[0]+origin.x,a[1]+origin.y
        self.w = hypot(b[0]-a[0],b[1]-a[1])
        self.dx,self.dy = (b[0]-a[0])/self.w,(b[1]-a[1])/self.w
        self.skin = component('Facade')
        self.detail = component('Detail')
        self.trim = component('Trim')
        self.glass = component('Glazing')
        self.sign = component('Sign')

    def at(self,x,y,z):
        return self.x+self.dx*x-self.dy*y,self.y+self.dy*x+self.dx*y,z

    def box(self,mat,l,r,b,t,start,end,layer=None):
        assert l<r and b<t and start<end
        block(layer or self.trim,mat,self.at,l,r,start,end,b,t)

    def panel(self,mat,l,r,b,t,depth=0.,layer=None):
        (layer or self.skin)(mat,[self.at(x,depth,z) for x,z in ((l,b),(r,b),(r,t),(l,t))])

    def eave(self,z):
        self.box('Graphite',-.032,self.w+.032,z-.099,z,-.128,.037)
        self.box('Zinc',-.036,self.w+.036,z-.046,z-.018,-.142,-.12)

    def arch(self,l,r,spring,rise,ceiling,front,back,light=False):
        """Continuous plaster spandrel with an extruded curved soffit."""
        n = 32
        def edge(i):
            a = pi*i/n
            return l+.5*(r-l)*(1-cos(a)), spring+rise*sin(a)
        for i in range(n):
            a,b = edge(i),edge(i+1)
            ring = [a,b,(b[0],ceiling),(a[0],ceiling)]
            verts = [self.at(u,d,z) for d in (front,back) for u,z in ring]
            self.skin(PLASTER,verts,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(2,6,7,3)])
            if light and 11<=i<=20:
                self.detail('Light',[self.at(x,y,z-.011) for (x,z),y in
                              ((a,front+.08),(a,front+.103),(b,front+.103),(b,front+.08))])

    def glass_bay(self,l,r,b,t,count=1):
        self.panel('Obsidian',l,r,b,t,-.061)
        for x in (l-.08,r):
            self.box(PLASTER,x,x+.08,b,t,-.153,-.04)
        for z in (b-.065,t):
            self.box(PLASTER,l-.08,r+.08,z,z+.065,-.157,-.039)
        for i in range(count):
            a = l+i*(r-l)/count
            self.panel('Smoked',a+.026,a+(r-l)/count-.026,b+.036,t-.036,-.075,self.glass)
        self.box('Zinc',l-.04,r+.04,b-.029,b,-.19,-.07)

    def drain(self,x):
        self.box('Graphite',x-.058,x+.058,.082,WING-.04,-.218,-.088)
        for z in (.42,1.73,3.06,4.35,5.42):
            self.box('Steel',x-.065,x+.065,z,z+.026,-.232,-.008)


def _dining(f):
    w = f.w
    f.panel(PLASTER,0,w,-1.19,WING,-.038)
    f.eave(WING)
    f.glass_bay(2.34,5.74,.56,2.45)
    f.glass_bay(2.38,5.86,3.76,4.77,2)
    f.arch(.44,w-.06,3.64,1.59,WING-.089,-.312,-.094,True)
    f.box(PLASTER,.0,.461,3.64,WING-.089,-.311,-.034)
    f.box(PLASTER,w-.071,w,3.64,WING-.089,-.31,-.032)
    for x in (.54,w-.312):
        f.box(PLASTER,x,x+.237,.082,3.65,-.239,-.039)
    # Narrow light conduit ends to the left of the three raised characters.
    f.box('Ivory',.12,4.17,3.402,3.446,-.129,-.074)
    for x in (.46,1.18,2.47,3.79):
        f.box('Curb',x,x+.036,3.37,3.47,-.142,-.046)
    lettering(f.sign,f.at,SIGN,'Obsidian',5.64,3.27,.121,2.64,.599)
    f.drain(w-.104)


def _porch(f,side):
    w = f.w
    # Tall upper wall niche, with a rounded, closed head. The small arch
    # through the south-west side beneath it opens onto the path.
    l,r = .618,w-.548
    for a,b in ((0,l),(r,w)):
        f.box(PLASTER,a,b,.074,2.84,-.054,.42,f.skin)
    f.box(PLASTER,0,w,2.84,3.81,-.054,.454,f.skin)
    mid = w*.5
    for a,b in ((0,mid-.47),(mid+.47,w)):
        f.box(PLASTER,a,b,3.81,PORTAL-.055,-.054,.45,f.skin)
    f.arch(mid-.47,mid+.47,5.36,.47,PORTAL-.055,-.054,.45)
    f.panel('Curb',mid-.47,mid+.47,3.81,5.86,.442)
    f.eave(PORTAL)
    side.eave(PORTAL)
    for a,b in ((0,.384),(side.w-.518,side.w)):
        side.box(PLASTER,a,b,.072,PORTAL-.062,-.039,.313,side.skin)
    side.arch(.384,side.w-.518,2.12,.767,PORTAL-.062,-.039,.313)
    f.box(PLASTER,.04,w,2.808,3.00,.341,2.39,f.skin)
    f.box(PLASTER,w-.48,w,.079,2.88,.317,2.39,f.skin)
    f.box('Curb',.04,w-.056,-1.32,.104,-.1,2.39,f.detail)
    f.box('Frame',.285,w-.24,.084,2.86,2.134,2.36,f.skin)
    for x in (.97,2.05,2.84):
        for y in (.62,1.8):
            f.box('Light',x-.06,x+.06,2.792,2.816,y-.057,y+.057,f.detail)
    # Two timber leaves, straight pull handles and the round right-hand light.
    a,b,c = .43,1.45,2.47
    f.box('Obsidian',a-.056,c+.056,.115,2.553,2.054,2.173,f.detail)
    for j,left in enumerate((a,b)):
        f.box('Bark',left+.011,left+.99,.132,2.5,1.982,2.072,f.detail)
        for i in range(1,15):
            x = left+.066*i
            f.panel('Earth',x,x+.007,.16,2.46,1.979,f.detail)
    for x in (b-.092,b+.092):
        f.box('Obsidian',x-.022,x+.022,.38,2.22,1.85,1.91,f.detail)
        for z in (.54,2.09):
            f.box('Steel',x-.024,x+.024,z,z+.04,1.89,2.018,f.detail)
    for rad,depth,tone in ((.333,1.967,'Graphite'),(.316,1.962,'Brass'),(.305,1.955,'Smoked')):
        f.detail(tone,[f.at(1.999+rad*cos(i*pi/20),depth,1.765+rad*sin(i*pi/20))
                       for i in range(40)],[(0,i,i+1) for i in range(1,39)])
    for j in range(10):
        for i in range(11):
            x = .077+i*.298
            y = .035+j*.19
            f.box('Paving' if (i+3*j)%5 else 'Curb',x,x+.289,.105,.121,y,y+.179,f.detail)
    f.box('Bark',2.938,3.242,.124,1.015,.56,1.79,f.detail)
    f.box('Earth',2.90,3.274,1.015,1.063,.522,1.826,f.detail)


def _side(f):
    w = f.w
    f.panel(PLASTER,0,w,-1.4,WING,-.038)
    f.eave(WING)
    f.drain(.111)
    f.glass_bay(.418,1.51,3.75,5.01)
    f.glass_bay(w-1.575,w-.484,3.75,5.01)
    f.glass_bay(.645,1.803,1.93,2.46,2)
    def shed(x,y,z):
        return f.at(x,y,z+.12*y)
    block(f.detail,'Earth',shed,.0,w,-.96,-.031,3.082,3.166)
    for j in range(18):
        x = .041+j*(w-.09)/17
        block(f.detail,'Bark',shed,x-.026,x+.026,-.976,-.026,3.15,3.191)
    for x in (.35,1.47,2.85):
        block(f.detail,'Steel',shed,x-.028,x+.028,-.891,-.033,2.996,3.078)


def _plant(f,x,y,z,r,height,mat='Curb'):
    """Potted foliage by the porch. Individual plants vary between views."""
    n = 12
    at = f.at
    for j,(a,b) in enumerate(((r*.64,r),(r,r*.88))):
        base = z if not j else z+r*1.56
        t = z+r*(1.56 if not j else 1.66)
        points = [at(x+rad*cos(i*2*pi/n),y+rad*sin(i*2*pi/n),level)
                  for rad,level in ((a,base),(b,t)) for i in range(n)]
        f.detail(mat,points,[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)])
    f.detail('Earth',points[n:])
    f.box('Bark',x-.026,x+.026,t,z+height*.812,y-.028,y+.028,f.detail)
    for i in range(40):
        a = x+i*2.399963
        base = z+height*(.684+.116*cos(i*1.842))
        length = r*(1.05+.34*sin(a*2.73))
        h = height*(.16+.079*cos(i*1.441))
        pts = [at(x+length*u*cos(a)-v*sin(a),y+length*u*sin(a)+v*cos(a),base+h*rise)
               for u,v,rise in ((0,0,0),(.68,-.087,.512),(.52,0,.61),(.68,.087,.512),(1.,0,1.))]
        f.detail(('Leaf0','Leaf2','Leaf4','Leaf1')[i%4],pts,
                 [(0,1,2),(2,1,4),(0,2,3),(2,4,3)])


def build(obj,component,h,batches):
    """No street-derived frontage is certified by this photo study."""
    assert obj.name=='B_3074' and abs(h-PORTAL)<.001 and obj['floors']==2
    for k in tuple(batches):
        if k[0]==obj.name and k[1] in ('Facade','Trim','Glazing','Roof','Aerial',
                                       'Equipment','Entry','Detail','Sign'):
            del batches[k]
    p = _shell(obj,component)
    def wall(i,j):
        return Wall(component,obj.location,p[i],p[j])
    dining,entrance = wall(3,5),wall(13,14)
    _dining(dining)
    _porch(entrance,wall(5,13))
    _side(wall(14,10))
    for i,j in ((10,9),(9,4),(4,3)):
        f=wall(i,j)
        f.panel(PLASTER,0,f.w,-1.39,WING,-.028)
        f.eave(WING)
        # Interior views establish large garden-facing glazing. The exact
        # number of lights on the concealed returns remains unconfirmed.
        n = 2 if i==10 else 3
        for k in range(n):
            x = f.w*(k+.5)/n
            f.glass_bay(x-1.08,x+1.08,.69,2.48)
            f.glass_bay(x-.86,x+.86,3.79,4.915)
    # Projected grade is below the floor on the SE side. Model the small
    # forecourt as finish geometry; preserve the GIS foundation elevations.
    dining.box('Walk',.024,dining.w-.012,-1.42,.082,-2.37,-.013,dining.detail)
    dining.box('Lawn',.176,dining.w-.13,.082,.106,-2.28,-.12,dining.detail)
    # The district grade is about 1.2 m below the porch threshold here.
    # The steps are an estimated grade transition, not a surveyed stair.
    entrance.box('Paving',-.155,WIDTH+.11,-1.57,.087,-.93,.044,entrance.detail)
    for i in range(7):
        front = -.93-(i+1)*.292
        top = .087-(i+1)*.168
        entrance.box('Curb',.46,WIDTH-.38,-1.57,top,front,front+.292,entrance.detail)
        entrance.box('Zinc',.47,WIDTH-.39,top-.021,top-.008,front-.005,front+.012,entrance.detail)
    for i in range(5):
        x = dining.w-.468-.612*i
        y = -1.05-.30*sin(i*.93)
        dining.detail('Curb',[dining.at(x+.249*cos(j*pi/12),y+.249*sin(j*pi/12),.118)
                              for j in range(24)],[(0,j,j+1) for j in range(1,23)])
    for x,y,r,t in ((.168,-.54,.31,2.31),(2.55,.124,.24,1.30),
                    (2.96,.174,.26,1.79),(3.61,-.41,.301,1.63)):
        _plant(entrance,x,y,.09,r,t,'Graphite' if t>1.54 else 'Curb')
    for x in (1.5,3.31,5.92):
        _plant(dining,x,-.47,.105,.24,1.21+.21*cos(x),'Earth')
    obj['profile']='idaegam'
    obj['observed_sign']=SIGN
    obj['street_walls']=0
    obj['roof_approximate']=True
    obj['photo_frontage']='SE'
