"""Street and construction-photo fit for the two houses across 6ra-gil.

The address meshes, roof meshes and plinths stay untouched. A dark attic
outline registers the observed gable in elevation only. No new interior,
accessible arcade or automatic roof cut is implied by the detail work.
"""
from math import ceil,cos,sin,pi
from frontage_grade import Pavement
from neighbourhood_shops import Front

UBER,MINDI=KEYS=('B_12192','B_13174')
BASE={UBER:(25,20,19,21,15,14,11,10,9,23,5,4,3),
      MINDI:(21,19,18,5,11,15,14,10,9,4,3)}
HEIGHT={UBER:16.34,MINDI:17.016}


class Wall(Front):
    def jacket(self,h,brick):
        if brick:
            self.pane('Concrete',0,self.w,0,h-.073,.034)
            for i in range(1,ceil((h-.1)/.093)):
                z=i*.093
                self.pane('Zinc',0,self.w,z,z+.008,.042)
            self.course('Graphite',h-.082,.082,.172)
        else:
            self.facing('Building',3.338,0,h-.072,.413)
            self.course('Steel',h-.078,.078,.124)

    def sash(self,x,w,b,t,split=.5):
        # A dark return around the fixed pane, with a narrow hinged
        # casement and projecting sill. Width varies even within one floor.
        a,r=x-w/2,x+w/2
        self.box('Obsidian',a-.072,r+.072,b-.087,t+.073,.062,.099)
        m=a+w*split
        if split:
            self.sheet('Smoked',a,m,b,t,.121)
            self.box('Steel',m-.03,m+.03,b,t,.123,.164)
        self.sheet('Pane0',m,r,b,t,.124)
        for u in (a,r):
            self.box('Graphite',u-.038,u+.038,b-.06,t+.06,.094,.179)
        self.box('Steel',a,r,b-.048,b+.018,.098,.204)
        self.box('Graphite',a-.058,r+.058,t-.021,t+.037,.095,.171)
        if split and w>2.28:
            edge=(a,m) if split<.5 else (m,r)
            self.box('Steel',*edge,b+.39,b+.435,.13,.17)

    def corner(self,a,r,b,t,pane='Pane0'):
        # Corner casements meet on the boundary vertex of the two wall runs.
        self.pane('Graphite',a,r,b-.086,t+.084,.088)
        self.sheet(pane,a,r,b,t,.126)
        for x in (a,r):
            self.box('Obsidian',x-.036,x+.036,b-.038,t+.038,.096,.187)
        for z in (b,t):
            self.box('Obsidian',a,r,z-.039,z+.039,.095,.209)

    def flashing(self,x0,x1,z0,z1):
        # Aperture within the fascia directly below a visible roof rake.
        for a,b,mat,d in ((0,.146,'Zinc',.102),(.104,.16,'Graphite',.155)):
            self.trim(mat,[self.point(x,-d,z) for x,z in
                           ((x0,z0+a),(x1,z1+a),(x1,z1+b),(x0,z0+b))])

    def soffit(self,l,r,z):
        self.box('Shade',l,r,z-.16,z,.068,.375,True)
        n=max(2,round((r-l)/.142))
        for i in range(1,n):
            x=l+i*(r-l)/n
            self.box('Steel',x-.009,x+.009,z-.169,z-.155,.079,.372,True)
        for j in range(3):
            x=l+(j+.5)*(r-l)/3
            self.box('Light',x-.049,x+.049,z-.18,z-.158,.201,.31,True)

    def post(self,x,b):
        self.box('Curb',x-.176,x+.176,0,b,.078,.286)
        self.box('Steel',x-.057,x+.057,2.047,2.189,.283,.334,True)
        self.box('Light',x-.044,x+.044,2.057,2.076,.326,.342,True)
        self.foot('Stone',x-.181,x+.181,.093,.074,.29,follow=True,accent=True)

    def drain(self,x,offset,start,top):
        # Thin folded aluminium downpipe with a dogleg above the shop.
        for b,t,l,r in ((.13,start-.82,x+offset,x+offset),
                        (start-.82,start,x+offset,x),
                        (start,top,x,x)):
            for a,c,m in ((-.062,.062,'Curb'),(-.023,-.008,'Frame')):
                d=.154 if m=='Curb' else .159
                self.detail(m,[self.point(u,-d,z) for u,z in
                           ((l+a,b),(l+c,b),(r+c,t),(r+a,t))])
        for z in (1.054,4.881,8.176,11.713):
            u=x+offset if z<start-.82 else x
            self.box('Steel',u-.082,u+.082,z,z+.042,.04,.178,True)


def uber(walls):
    front=walls[10]
    w=front.w
    assert abs(w-11.001)<.01
    # Number plate and paired entry under the green half-round canopy.
    front.shop(.529,4.473,3,1,3.183,'Graphite','Smoked')
    front.shop(4.479,7.988,3,None,3.183,'Graphite','Pane3')
    front.box('Graphite',.254,.493,1.677,1.977,.068,.179,True)
    front.text('34','Frame',.374,1.837,.196,.188,.105)
    for x in (1.967,5.624,6.803):
        front.box('Steel',x-.024,x+.024,2.321,2.39,.14,.198,True)
    front.box('Alu',.546,7.944,2.341,2.382,.161,.191)
    front.box('Building',.525,4.501,3.077,3.725,.074,.221)
    front.text('흥미진진 NIE 논술 교습소','Graphite',2.516,3.449,.252,3.617,.287)
    # Fabric ribs are sampled around the cylinder, not a flat color stripe.
    for j in range(13):
        def point(x,i):
            phi=i*pi/26
            return front.point(x,-.16-.647*sin(phi),2.349+.647*cos(phi))
        front.detail('Teal' if j<10 else 'Green',
                     [point(.53,j+1),point(4.483,j+1),point(4.483,j),point(.53,j)])
    front.box('Teal',.528,4.484,2.226,2.36,.779,.817,True)
    front.pane('Shade',8.038,w,0,3.442,.074)
    front.soffit(8.037,w,3.533)
    front.post(8.153,3.497)
    front.shop(8.571,10.635,1,0,2.864,'Earth','Smoked')
    front.foot('Green',8.597,10.59,.036,.145,.396,follow=True,accent=True)
    # Two return windows project toward both arms of the plan notch.
    small=walls[9]
    for i in range(2):
        z=4.03+i*3.326
        front.sash(1.932,1.193,z+.204,z+1.951,.49)
        front.sash(5.351,2.812,z+.049,z+2.074,.261)
        front.corner(w-1.627,w+.077,z+.274,z+1.877)
        small.corner(-.075,1.219,z+.274,z+1.877,'Smoked')
        front.box('Graphite',w-1.154,w-1.106,z+.306,z+1.876,.12,.18)
    front.sash(1.932,1.778,10.912,12.863,.402)
    front.sash(7.12,4.224,10.693,12.916,.22)
    front.sash(7.12,4.224,13.316,15.526,.79)
    small.pane('Shade',0,small.w,0,3.412,.068)
    small.soffit(0,small.w,3.53)
    # North elevation as seen from the parking court. Three bays with
    # distinct jamb widths, then the high trapezoid under the gable.
    f=walls[4]
    assert 9.57<f.w<9.60
    f.pane('Shade',0,f.w,0,3.592,.072)
    f.shop(.091,2.985,3,None,3.476,'Obsidian','Smoked')
    f.soffit(0,f.w,3.685)
    for x in (3.143,6.069,9.142):f.post(x,3.533)
    for j in range(2):
        z=4.351+3.166*j
        f.sash(.951,1.474,z+.207,z+1.812,.61)
        f.sash(4.538,2.692,z,z+1.918,.295)
        f.sash(7.814,1.426,z+.26,z+1.813,.51)
    f.sash(2.738,4.181,10.492,12.511,.235)
    f.sash(7.622,2.043,10.692,12.297,.52)
    for d,mat,quad in ((.174,'Graphite',((1.09,13.208),(5.207,13.208),(5.207,14.414),(3.459,15.46))),
                       (.191,'Pane1',((1.359,13.346),(5.066,13.346),(5.066,14.343),(3.457,15.269)))):
        f.skin(mat,[f.point(x,-d,z) for x,z in quad])
    f.box('Graphite',4.491,4.553,13.312,14.733,.194,.211)
    f.box('Graphite',4.504,5.153,13.756,13.819,.194,.211)
    f.flashing(.045,3.391,13.636,16.052)
    f.flashing(3.391,9.53,16.052,13.649)
    walls[5].sash(1.24,1.011,10.723,12.883,0)
    # The south return and recessed service entry. Do not duplicate
    # these mailboxes on the arcaded corner.
    walls[21].shop(.092,1.893,1,0,2.587,'Graphite','Smoked')
    walls[14].sash(2.535,1.069,1.81,2.41,.47)
    side=walls[11]
    for j in range(4):
        for i in range(2):
            x=1.183+.315*i
            z=.931+.153*j
            side.box('Brass',x,x+.302,z,z+.142,.062,.112,True)
            side.box('Graphite',x+.073,x+.233,z+.097,z+.121,.112,.119,True)
    side.pane('Smoked',.216,side.w-.12,4.025,10.184,.105)
    for j in range(2):
        walls[25].sash(1.634,1.247,4.665+3.16*j,5.85+3.16*j,.52)
    walls[25].sash(1.654,1.962,13.38,14.763,.309)


def mindi(walls):
    street,corner,west=walls[9],walls[4],walls[3]
    assert 10.19<street.w<10.22 and 4.71<corner.w<4.74
    # Black curtain grids continue onto the short chamfer. Retain an
    # opaque shadowed arcade under the end of the upper volume.
    street.pane('Shade',.012,3.06,0,3.748,.067)
    street.post(.237,3.624)
    street.post(2.858,3.624)
    street.soffit(.01,3.049,3.779)
    street.shop(3.096,street.w-.044,5,2,3.636,'Obsidian','Smoked')
    corner.shop(.041,corner.w-.041,4,None,3.636,'Obsidian','Pane0')
    west.shop(.048,3.309,3,None,3.636,'Obsidian','Pane3')
    west.shop(3.684,6.776,3,1,3.636,'Obsidian','Smoked')
    for f,l,r in ((street,3.091,street.w),(corner,0,corner.w),(west,0,west.w-.192)):
        for z in (1.095,2.399):
            f.box('Obsidian',l,r,z,z+.044,.143,.183)
        # The western end meets the widened road polygon first.
        edge=.222 if f is west else .354
        f.box('Graphite',l,r,3.63,3.783,.055,edge)
        f.box('Steel',l,r,3.709,3.772,edge-.006,edge+.028,True)
    street.drain(4.616,.417,4.512,16.508)
    street.drain(9.978,-.429,4.407,16.512)
    for j in range(3):
        z=4.196+j*3.259
        street.corner(-.046,2.763,z+.087,z+2.296)
        east=walls[10]
        east.corner(east.w-1.668,east.w+.069,z+.087,z+2.296)
        street.box('Graphite',1.86,1.916,z+.106,z+2.286,.124,.189)
        street.sash(5.827,1.356,z+.548,z+1.898,.338)
        street.sash(8.548,1.508,z+.524,z+1.914,.621)
        corner.sash(corner.w*.536,1.18,z+(.85 if j==2 else .472),z+(1.609 if j==2 else 1.991),.489)
        west.sash(1.665,2.421 if j==0 else 2.167,z+.063,z+2.271,.732)
        west.sash(5.36,1.512,z+.377,z+2.021,.421)
    for d,mat,coords in ((.143,'Graphite',((2.937,13.793),(4.365,13.793),(4.365,14.702),(3.42,15.281),(2.937,15.013))),
                         (.165,'Pane1',((3.025,13.891),(4.271,13.891),(4.271,14.614),(3.445,15.138),(3.025,14.961)))):
        west.skin(mat,[west.point(x,-d,z)for x,z in coords])
    west.box('Obsidian',3.278,3.338,13.854,15.076,.168,.198)
    west.flashing(.022,3.119,14.506,16.822)
    west.flashing(3.119,6.934,16.822,13.981)
    for i in (14,21):
        f=walls[i]
        for j in range(3):
            z=4.267+3.213*j
            f.sash(f.w*.47,1.681,z+.681,z+1.902,.502)
    walls[5].shop(.066,1.712,1,0,2.651,'Steel','Smoked')


def build(obj,component,h,batches):
    key=obj.name
    assert key in KEYS and obj['floors']==4 and abs(HEIGHT[key]-h)<.001
    ids=BASE[key]
    runs=list(zip(ids,ids[1:]+ids[:1]))
    assert set(runs)=={tuple(p.vertices[:2])for p in obj.data.polygons if len(p.vertices)==4}
    for slot in list(batches):
        if slot[0]==key and slot[1] in ('Facade','Trim','Glazing','Entry'):
            del batches[slot]
    pavement=Pavement(obj)
    verts=[v.co for v in obj.data.vertices]
    walls={i:Wall(verts[i],verts[j],obj,component,pavement) for i,j in runs}
    for face in walls.values():face.jacket(h,key==MINDI)
    if key==UBER:uber(walls)
    else:mindi(walls)
    obj['profile']='uber_house_34' if key==UBER else 'mindi_33'
    obj['front_grade_estimate']=True
    obj['street_walls']=4 if key==UBER else 3
