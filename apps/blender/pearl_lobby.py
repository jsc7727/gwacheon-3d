"""Street-level study of the NW frontage of Pearl Abyss Home One.

The measured front edge supplies the local axis. Details within the parcel
are visual estimates from the project photographs. In the local frame x
increases to the right when viewed from outside, d points into the plaza,
and z is relative to the unchanged building datum.
"""
from math import ceil, cos, hypot, pi, sin
from random import Random

from architecture import block
from frontage_grade import Pavement

KEY='B_11211'
# Edge in the same local EPSG:5186 frame as the survey and walk collision file.
A=(108.361,-587.345)
B=(65.423,-614.696)
W=hypot(B[0]-A[0],B[1]-A[1])
U,V=(B[0]-A[0])/W,(B[1]-A[1])/W
BEDS=((9.6,17.95,1.76,4.52),(18.2,26.1,1.76,4.52),
      (10.,12.15,5.,15.46),(15.88,22.25,9.2,11.3),
      (19.8,22.26,13.,15.53),(24.8,28.78,6.5,11.3),
      (41.72,47.95,6.3,8.2))
BOLLARDS=((29.65,17.85),(31.57,17.85),(33.25,17.85),(37.8,17.85),(39.54,17.85),(41.15,17.85))
PIERS=((.56,.71,.31),(8.71,.71,.32),(17.16,.64,.31),(25.37,.62,.31),
       (30.12,.66,.33),(39.68,.67,.34),(41.03,4.83,.34),(50.02,4.83,.34))


def xy(x,d):
    return A[0]+U*x+V*d,A[1]+V*x-U*d


def footprint(l,r,b,t):
    return [list(map(lambda a:round(a,4),xy(x,d))) for x,d in ((l,b),(r,b),(r,t),(l,t))]


def obstacles():
    return ([footprint(*bed) for bed in BEDS]+
            [footprint(x-r,x+r,d-r,d+r) for x,d,r in PIERS]+
            [footprint(32.29,38.84,0,1.14),footprint(1.18,8.24,2.41,2.81)]+
            [footprint(x-.103,x+.103,d-.103,d+.103) for x,d in BOLLARDS])


def _remove_front(batches):
    """Replace only the old NW wall. Keep logo, plant, roof and adjacent walls."""
    for k,(verts,faces) in list(batches.items()):
        if k[0]!=KEY or k[1] not in ('Facade','Trim','Elevation','Entry','Glazing'):continue
        selected=set()
        for i,(east,north,_) in enumerate(verts):
            x=(east-A[0])*U+(north-A[1])*V
            d=(east-A[0])*V-(north-A[1])*U
            if -.125<=x<=W+.125 and d>.012:selected.add(i)
        kept=[f for f in faces if any(i not in selected for i in f)]
        if not kept:
            del batches[k]
        elif len(kept)!=len(faces):
            ids=sorted({i for f in kept for i in f})
            remap={i:j for j,i in enumerate(ids)}
            batches[k]=([verts[i] for i in ids],[tuple(remap[i] for i in f) for f in kept])


class Lobby:
    def __init__(self,obj,component,h):
        self.skin=component('Facade')
        self.trim=component('Elevation')
        self.detail=component('Detail')
        self.glass=component('Glazing')
        self.plants=component('Planting')
        self.surface=Pavement(obj,margin=32.)
        self.h=h

    def p(self,x,d,z):
        return (*xy(x,d),z)

    def box(self,mat,l,r,d,e,b,t,layer=None):
        assert l<r and d<e and b<t,(mat,l,r,d,e,b,t)
        block(layer or self.detail,mat,lambda x,y,z:self.p(x,-y,z),l,r,-e,-d,b,t)

    def panel(self,mat,l,r,b,t,d,layer=None):
        (layer or self.skin)(mat,[self.p(x,d,z) for x,z in ((l,b),(r,b),(r,t),(l,t))])

    def foot(self,x,d):
        return self.surface(*xy(x,d))

    def sill(self,mat,l,r,t,d,layer=None):
        n=max(1,ceil((r-l)/.19))
        span=(r-l)/n
        pts=[self.p(x,d,z) for i in range(n+1) for x in [l+span*i]
             for z in (self.foot(x,d)-.022,t)]
        (layer or self.skin)(mat,pts,[(i,i+2,i+3,i+1)for i in range(0,2*n,2)])

    def pier(self,x,d,r):
        if x>25.:
            a=self.foot(x,d)
            self.box('Sand',x-r,x+r,d-r,d+r,a-.184,2.65)
            self.box('Alu',x-r-.014,x+r+.014,d-r-.014,d+r+.014,a-.146,a+.147)
            self.box('Steel',x-.096,x+.096,d+r,d+r+.067,a+2.01,a+2.398)
            self.box('Light',x-.069,x+.069,d+r+.011,d+r+.055,a+1.994,a+2.015)
            return
        n=16
        a=self.foot(x,d)
        for material,b,t,radius in (('Curb',a-.175,2.658,r),('Alu',a-.117,a+.115,r+.013)):
            verts=[self.p(x+radius*cos(i*2*pi/n),d-radius*sin(i*2*pi/n),z)
                   for z in (b,t)for i in range(n)]
            faces=[(i,(i+1)%n,n+(i+1)%n,n+i)for i in range(n)]
            self.detail(material,verts,faces+[tuple(reversed(range(n))),tuple(range(n,2*n))])

    def curtain(self):
        # Number of full-height vertical divisions counted across the flat front.
        n=45
        q=W/n
        band=2.65
        self.panel('Steel',0,W,band,self.h-.08,.044)
        rows=(band,7.996,13.31,18.52)+tuple(18.52+i*(self.h-18.52)/12 for i in range(1,13))
        for i in range(n):
            l,r=i*q,(i+1)*q
            for k,(b,t) in enumerate(zip(rows,rows[1:])):
                # Transoms and opaque spandrels form a second rhythm behind the blades.
                tone='Pane1' if k<6 else 'Pane2'
                if i>=29 and k<3:tone='Wave'
                self.panel(tone,l+.019,r-.019,b+.031,t-.029,.087)
                self.panel('Steel',l+.02,r-.02,t-1.365,t-1.329,.103)
                self.panel('Zinc' if k>=3 else 'Pearl',l+.02,r-.02,b+.041,b+.537,.095)
                if i in (5,20,24,39) and k>2 and (k+i)%3!=0:
                    self.panel('Pane0',l+.022,r-.022,t-2.48,t-2.42,.109)
                if (i+2*k)%17==0 and k>2:
                    self.panel('Blind',l+.03,r-.03,t-2.36,t-1.38,.112,self.glass)
        # Three separate groups of raised extrusions terminate at different
        # levels. Keep the original PEARL ABYSS sign at its existing coordinates.
        for i in range(n+1):
            x=i*q
            s=i/n
            self.box('Steel',x-.023,x+.023,.082,.135,band,self.h,self.trim)
            upper=62.95-4.24*cos(pi*(s-.26)*1.58)
            mid=39.84-1.55*cos(2*pi*s)
            low=26.4-4.25*cos(2*pi*(s+.15))+.71*sin(4*pi*s)
            for b,t in ((upper,self.h),(mid,53.42-2.34*cos(2*pi*s)),(band if i<30 else 18.56,low)):
                self.box('Alu',x-.038,x+.038,.127,.433,b,t,self.trim)
                self.box('Frame',x-.059,x+.059,.43,.467,b,t,self.trim)
                self.panel('PearlWhite',x-.029,x+.029,b+.03,t,.47,self.trim)
                self.box('Graphite',x-.088,x+.088,.337,.497,b-.135,b+.075)
                self.panel('Light',x-.032,x+.032,b-.1,b-.041,.502,self.detail)
        self.box('Steel',0,W,.038,.48,band-.14,band+.01,self.trim)
        self.box('Alu',0,W,.037,.253,self.h-.079,self.h,self.trim)

    def entry(self):
        # Recessed visual opening at the service drive. Do not change the
        # solid GIS collision footprint or create a false passage indoors.
        self.sill('Obsidian',0,W,2.64,.062)
        for i in range(1,7):
            self.panel('Graphite',.61,8.63,2.62-.123*i,2.66-.123*i,.088)
        self.box('Stone',.44,8.81,.1,2.96,2.49,2.61)
        self.box('Alu',.44,8.81,2.95,3.00,2.445,2.62)
        for x in (1.24,8.09):
            z=self.foot(x,2.58)
            self.box('Graphite',x-.145,x+.145,2.412,2.81,z-.12,z+1.1)
            self.box('Frame',x-.137,x+.137,2.806,2.847,z+.627,z+1.069)
        for j in range(14):
            a=1.37+j*.473
            z=self.foot(4.6,2.58)+.893
            self.box('Frame' if j%2 else 'Crimson',a,a+.473,2.55,2.63,z,z+.075)
        for a,b,count in ((8.83,30.1,15),(30.25,32.17,2),(38.91,40.25,1),(40.25,W,7)):
            pitch=(b-a)/count
            for i in range(count):
                x=a+i*pitch
                self.sill('Pane0' if i%4 else 'Smoked',x+.026,x+pitch-.026,2.506,.107,self.glass)
                self.box('Steel',x-.023,x+.023,.102,.182,self.foot(x,.166)-.082,2.621)
                self.box('Graphite',x,x+pitch,.096,.173,.865,.906)
        # The company photograph shows paired glazed vestibules, an overhead
        # transom and short angled returns under a clear, braced canopy.
        d=1.102
        for i in range(6):
            x=32.31+1.08*i
            level=self.foot(x+.54,d)
            self.sill('Smoked' if i in (0,5) else 'Pane1',x+.016,x+1.058,1.267,d,self.glass)
            self.panel('Pane0',x+.018,x+1.058,1.301,1.996,d,self.glass)
            self.box('Steel',x-.031,x+.03,d-.096,d+.031,self.foot(x,d)-.095,2.036)
            self.box('Alu',x,x+1.08,d-.032,d+.035,1.26,1.317)
            self.box('Steel',x,x+1.08,d-.031,d+.047,level+.041,level+.14)
            if i in (1,2,3,4):
                u=x+(.986 if i%2 else .094)
                self.box('Alu',u-.018,u+.018,d+.045,d+.122,level+.85,level+1.51)
        self.box('Steel',32.27,38.87,.086,1.166,2.,2.178)
        for x,side in ((32.31,-1),(38.79,1)):
            x0=x+.71*side
            self.glass('Pane1',[self.p(u,v,z) for u,v,z in
                      ((x,d,self.foot(x,d)-.03),(x0,.136,self.foot(x0,.136)-.03),
                       (x0,.136,2.035),(x,d,2.035))])
            self.box('Steel',x-.03,x+.03,d-.086,d+.018,self.foot(x,d)-.075,2.051)
        for i in range(9):
            x=29.95+i*1.275
            self.box('Steel',x-.046,x+.046,.104,4.11,1.953,2.119)
            self.box('Light',x-.035,x+.035,3.33,3.82,1.941,1.954)
            if i<8:
                self.box('Wave',x+.049,x+1.226,.17,4.011,2.107,2.161,self.glass)
        self.box('Alu',29.87,40.23,4.09,4.177,1.96,2.166)
        # Recreate the slight oblique cant of the glazed conference-room
        # projection. The left end begins above the entrance canopy.
        for j in range(8):
            x=40.13+1.337*j
            q=lambda a:5.105+.086*(a-40.13)
            for k in range(6):
                b,t=2.753+2.31*k,2.753+2.31*(k+1)
                r=x+1.337
                self.glass('Pane1' if k in (2,3) else 'Pearl',
                           [self.p(u,q(u),z) for u,z in ((x,b),(r,b),(r,t),(x,t))])
                self.detail('Graphite',[self.p(u,q(u)+.02,z)for u,z in
                            ((x,b),(r,b),(r,b+.043),(x,b+.043))])
            self.box('Steel',x-.028,x+.028,q(x)-.044,q(x)+.026,2.57,16.7)
        for x in (40.13,50.826):
            length=q(x)
            for j in range(4):
                d0=.08+j*(length-.08)/4
                d1=.08+(j+1)*(length-.08)/4
                for k in range(6):
                    b=2.753+2.31*k
                    self.glass('Pane1' if k in (2,3) else 'Pearl',
                               [self.p(x,u,z) for u,z in ((d0,b),(d1,b),(d1,b+2.29),(d0,b+2.29))])
        for z in (2.61,16.59):
            self.detail('Alu',[self.p(x,d,z) for x,d in
                             ((40.13,.08),(40.13,q(40.13)),(50.826,q(50.826)),(50.826,.08))])
            self.detail('Frame',[self.p(x,d,t) for x,d,t in
                      ((40.13,q(40.13),z-.117),(50.826,q(50.826),z-.117),
                       (50.826,q(50.826),z+.144),(40.13,q(40.13),z+.144))])
        for args in PIERS:self.pier(*args)

    def forecourt(self):
        # The cadastre bends toward the road. Limit the stripes to the
        # part inside parcel 858-1, short of the municipal carriageway.
        # Keep the central strip open in line with the front doors.
        intervals=((.04,1.11,'Curb'),(1.11,8.15,'Width'),(8.15,9.37,'Stone'),
                   (9.37,14.31,'Plaza'),(14.31,15.83,'Concrete'),
                   (15.83,18.2,'Paving'),(18.2,19.29,'Curb'),(19.29,22.37,'Walk'),
                   (22.37,24.3,'Stone'),(24.3,27.82,'Plaza'),(27.82,30.07,'Curb'),
                   (30.07,31.8,'Stone'),(31.8,34.22,'Paving'),(34.22,35.79,'Curb'),
                   (35.79,38.35,'Walk'),(38.35,40.21,'Curb'),(40.21,41.9,'Stone'),
                   (41.9,46.04,'Plaza'),(46.04,47.01,'Curb'),(47.01,50.89,'Paving'))
        for l,r,mat in intervals:
            nx=ceil((r-l)/.52)
            nd=42
            verts=[]
            faces=[]
            for i in range(nx+1):
                x=l+(r-l)*i/nx
                reach=min(19.28,112.77-2*x)
                for j in range(nd+1):
                    d=.027+(reach-.027)*j/nd
                    verts.append(self.p(x,d,self.foot(x,d)+.029))
                    if i and j:
                        k=len(verts)-1
                        faces.extend([(k-nd-2,k-nd-1,k),(k-nd-2,k,k-1)])
            self.detail(mat,verts,faces)
        for x,d in BOLLARDS:
            a=self.foot(x,d)
            self.box('Steel',x-.082,x+.082,d-.082,d+.082,a-.055,a+.738)
            self.box('Frame',x-.088,x+.088,d-.088,d+.088,a+.61,a+.683)
            self.box('Alu',x-.093,x+.093,d-.093,d+.093,a+.738,a+.791)
        for left,right,near,far in BEDS:
            # Planters follow the road slope in independent short courses.
            n=ceil((right-left)/.66)
            m=ceil((far-near)/.66)
            for i in range(n):
                for j in range(m):
                    x0,x1=[left+(right-left)*k/n for k in (i,i+1)]
                    y0,y1=[near+(far-near)*k/m for k in (j,j+1)]
                    for mat,lo,hi in (('Stone',-.11,.28),('Curb',.28,.371)):
                        pts=[self.p(x,y,self.foot(x,y)+z) for z in (lo,hi)
                             for x,y in ((x0,y1),(x1,y1),(x1,y0),(x0,y0))]
                        self.plants(mat,pts,[(0,3,2,1),(4,5,6,7),(0,1,5,4),
                                             (1,2,6,5),(2,3,7,6),(3,0,4,7)])
                    x=(x0+x1)*.5
                    y=(y0+y1)*.5
                    self.shrub(x,y,self.foot(x,y)+.52,.42,.23+.11*sin(i+2*j))
        for x,y,t in ((12.7,3.05,4.48),(20.37,2.85,4.15),(21.01,14.24,4.56),
                      (26.73,8.21,5.68),(45.81,7.14,3.6)):
            self.tree(x,y,t)

    def shrub(self,x,d,z,r,h,*,crown=False):
        # The plaza beds are estimates. Break up their silhouette with
        # visibly separate shoots and lifted tips around a shaded core.
        rng=Random(round(x*1301+d*917+z*1733))
        n=9
        verts=[]
        for j,(a,k) in enumerate(((.52,-.92),(.87,-.18),(.63,.46),(.29,.74))):
            for i in range(n):
                phi=2*pi*i/n+.27*j
                length=r*a*rng.uniform(.77,1.14)
                verts.append(self.p(x+length*cos(phi),d-length*sin(phi),z+h*(k+rng.uniform(-.21,.16))))
        faces=[(q+i,q+(i+1)%n,q+n+(i+1)%n,q+n+i) for q in (0,n,2*n) for i in range(n)]
        self.plants(rng.choice(('Leaf0','Leaf1','Leaf4')),verts,faces+[tuple(range(3*n,4*n))])
        for i in range(42 if crown else 23):
            phi=i*2.39996+rng.uniform(-.39,.39)
            t=rng.uniform(-.42,1.) if crown else rng.uniform(.02,.99)
            radial=(1.-t*t)**.5
            dx,dy=cos(phi),sin(phi)
            reach=r*radial*rng.uniform(.78,1.21)
            height=h*t*rng.uniform(.89,1.16)
            tint=rng.choice(('Leaf1','Leaf2','Leaf3','Leaf4') if t>.35 else ('Leaf0','Leaf1','Leaf2'))
            # Folded clusters, rising out from the body of the crown.
            def tip(scale,cross,raise_z):
                return self.p(x+scale*reach*dx-cross*dy,d+scale*reach*dy+cross*dx,
                              z+scale*height+raise_z)
            width=rng.uniform(.054,.12)*r/.47
            a=tip(.54,0,-.054)
            b=tip(.91,-width,.035)
            c=tip(1.16,0,rng.uniform(.02,.16))
            e=tip(.88,width,.01)
            self.plants(tint,[a,b,c,e],[(0,2,1),(0,3,2)])

    def tree(self,x,d,height):
        from mathutils import Vector
        rng=Random(round(1337*x+d))
        def branch(a,b,r):
            axis=(b-a).normalized()
            u=axis.orthogonal().normalized()
            v=axis.cross(u)
            vs=[tuple(pos+size*(u*cos(i*pi/3)+v*sin(i*pi/3)))
                for pos,size in ((a,r),(b,.66*r))for i in range(6)]
            self.plants('Bark',vs,[(i,(i+1)%6,(i+1)%6+6,i+6) for i in range(6)])
        z=self.foot(x,d)+.32
        base=Vector(self.p(x,d,z))
        fork=Vector(self.p(x+.066,d-.12,z+height*.48))
        branch(base,fork,.106)
        for i in range(11):
            a=i*2.399
            t=rng.uniform(.43,1.43)
            p=x+t*cos(a);q=d+t*sin(a)
            top=z+height*(.83-.17*t)+rng.uniform(-.22,.47)
            end=Vector(self.p(p,q,top))
            branch(fork-Vector((0,0,.095*i)),end,.044)
            for j in range(3):
                theta=a+2.05*j
                xx,yy,zz=p+.49*cos(theta),q+.49*sin(theta),top+.27+rng.uniform(.1,.8)
                branch(fork.lerp(end,.79),Vector(self.p(xx,yy,zz)),.016)
                self.shrub(xx,yy,zz,.55,.49,crown=True)


def build(obj,component,h,batches):
    assert obj.name==KEY and obj['floors']==15 and abs(h-78.4)<.002
    # Anchor to the surveyed edge, keeping this module invalid if the source
    # polygon is revised without a new review.
    footprint=[(v.co.x+obj.location.x,v.co.y+obj.location.y)
               for v in obj.data.vertices if abs(v.co.z)<.001]
    assert all(min(hypot(x-u,y-v) for x,y in footprint)<.003 for u,v in (A,B))
    _remove_front(batches)
    front=Lobby(obj,component,h)
    front.curtain()
    front.entry()
    front.forecourt()
    obj['profile']='pearl_lobby'
    obj['front_divisions']=45
    obj['front_bearing']=327.5
    obj['front_grade_estimate']=True
