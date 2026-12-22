"""Opposite sides of 6na-gil, house numbers 151 and 152.

Frames follow the left-to-right ground edges of the address polygons in
local ENU metres. No.151 has a measured-in-plan 76 mm centre return.
Neither entrance is cut through the GIS body or made into a walkable path.
"""
from math import ceil, cos, pi, sin
from copy import copy
from two_lanes import lettering_on

from daondang import entry, sash
from frontage_grade import Pavement
from lane6_shops import Street

TAN, GRID = KEYS = 'B_13332', 'B_13871'
PANEL_RUNS = (
    ((146.569,-187.178),(143.439,-185.508)),   # 12 to 9
    ((143.475,-185.441),(141.369,-184.317)),   # 8 via 4 to 3
    ((141.333,-184.385),(138.205,-182.715)),   # 5 to 17
)
MINT = ((144.117,-171.281),(153.183,-176.144))  # 4 via 3 to 9


class Elevation(Street):
    def porcelain(self,l,r,b,t,d=.061):
        # Full-height pale panels with staggered head joints, no dark ribs.
        self.panel('Concrete',l,r,b,t,d)
        n=ceil((r-l)/.464)
        pitch=(r-l)/n
        for j in range(n):
            x=l+j*pitch
            y=x+pitch
            z=b-.419*(j%2)
            while z<t:
                a=max(b,z)+.004
                c=min(t,z+.948)-.004
                if c-a>.018:
                    self.panel('PearlWhite' if j%5 else 'Building',x+.004,y-.004,a,c,d+.012)
                z+=.948

    def timber_field(self,l,r,b,top):
        # One dark plane and regularly spaced raised splines. Avoid placing
        # panels inside the ridge recess above the screen.
        n=round((r-l)/.102)
        for j in range(n):
            a=l+j*(r-l)/n
            c=l+(j+1)*(r-l)/n
            high=top(a)
            other=top(c)
            self.skin('Earth',[self.p(x,.171,z) for x,z in
                      ((a,b),(c,b),(c,other),(a,high))])
            self.box('Bark' if j%4 else 'Earth',a+.011,c-.011,.169,.196,b,min(high,other))

    def screen(self,l,r,b,t,d=.188):
        """Perforated metal, with through-holes, an inner lip and a recessed back."""
        self.panel('Shade',l,r,b,t,d-.048)
        for x in (l,r):
            self.box('Frame',x-.028,x+.028,d-.064,d+.038,b-.015,t+.015)
        for z in (b,t):
            self.box('PearlWhite',l,r,d-.066,d+.024,z-.023,z+.023)
        nx=max(2,round((r-l)/.078))
        ny=max(2,round((t-b)/.078))
        a,c=(r-l)/nx,(t-b)/ny
        rim=min(a,c)*.203
        vertices,faces=[],[]
        for j in range(ny):
            for i in range(nx):
                x=l+(i+.5)*a
                z=b+(j+.5)*c
                start=len(vertices)
                for ring in range(3):
                    for k in range(8):
                        u,v=cos(pi*k/4),sin(pi*k/4)
                        if not ring:
                            m=.5/max(abs(u),abs(v))
                            vertices.append(self.p(x+m*a*u,d,z+m*c*v))
                        else:
                            vertices.append(self.p(x+rim*u,d-.018*(ring-1),z+rim*v))
                for k in range(8):
                    p=start+k
                    q=start+(k+1)%8
                    faces.extend(((p,q,q+8,p+8),(p+8,q+8,q+16,p+16)))
        self.trim('Wave',vertices,faces)

    def lamp(self,x,z,d):
        """A flush light body and lower diffuser, no baked illumination."""
        self.box('Obsidian',x-.074,x+.074,d-.073,d+.074,z,z+.039)
        self.box('Light',x-.053,x+.053,d-.053,d+.053,z-.007,z+.003)

    def jamb(self,l,r,t,d,mat):
        self.pier(mat,l,r,t,d)
        for x in (l+.016,r-.026):
            self.box('Alu',x,x+.01,d-.015,d+.008,self.grade(x,d)-.021,t-.019)
        for j in range(1,ceil(t/.719)):
            z=.719*j
            if z<t-.01:self.panel('Concrete',l+.011,r-.011,z,z+.008,d+.004,self.trim)



# Storeys are estimates from the street images, not register levels.
TAN_DECK,TAN_EAVE=10.971,12.871
GRID_DECK,GRID_EAVE=11.062,13.962


def lower_hidden_walls(obj,pavement,component,batches,h):
    """Keep the inferred side and back windows below the new lower edges."""
    k=obj.name
    if k==TAN:
        corners=(PANEL_RUNS[-1][1],(129.856,-198.362),(138.220,-202.825),PANEL_RUNS[0][0])
        levels=(TAN_EAVE,TAN_EAVE,TAN_EAVE)
    else:
        corners=(MINT[1],(159.340,-164.712),(150.273,-159.860),MINT[0])
        levels=(GRID_EAVE,GRID_DECK,GRID_DECK)
    walls=[Elevation(obj,component,pavement,(a,b)) for a,b in zip(corners,corners[1:])]
    assert not any(q[0]==k and q[1] in ('RoofStudy','Aerial','Sign') for q in batches)
    for slot,(pts,faces) in list(batches.items()):
        if slot[0]!=k:continue
        if slot[1] in ('Roof','Equipment') or slot[1:]==('Trim','Frame'):
            # Plain slab cover, parapet and generic flat-roof boxes only.
            del batches[slot]
            continue
        if slot[1] not in ('Facade','Trim','Glazing'):continue
        dst=[];result=[]
        for w,level in zip(walls,levels):
            keep={i for i,(x,y,z) in enumerate(pts) for s,d in [w.local(x,y)]
                  if -.071<s<w.w+.071 and .009<d<.56}
            fs=[face for face in faces if keep.issuperset(face)]
            ids=sorted({i for face in fs for i in face})
            remap={i:len(dst)+j for j,i in enumerate(ids)}
            dst.extend((pts[i][0],pts[i][1],pts[i][2]*(level-.041)/h) for i in ids)
            result.extend(tuple(remap[i] for i in face) for face in fs)
        if result:batches[slot]=dst,result
        else:del batches[slot]


def roof_shell(obj,component,front,h):
    """Only the top is re-cut. Every bottom vertex, edge and face is reused.

    Coordinates before ground.conform are object-local in the body and
    district-local in the surface batches. No apex exceeds registry height.
    """
    mesh=obj.data
    pts=[tuple(v.co) for v in mesh.vertices]
    bottom={i for i,v in enumerate(pts) if v[2]<.01}
    base=[tuple(f.vertices) for f in mesh.polygons if set(f.vertices)<=bottom]
    outline={tuple(f.vertices[:2]) for f in mesh.polygons if len(f.vertices)==4}
    def x(i):
        return front.local(pts[i][0]+obj.location.x,pts[i][1]+obj.location.y)[0]
    def set_z(i,z):
        pts[i]=(*pts[i][:2],z)
    def point(u,y,z):
        a,b,_=front.p(u,-y,z)
        pts.append((a-obj.location.x,b-obj.location.y,z))
        return len(pts)-1
    def split(i,j,u,z):
        ratio=(u-x(i))/(x(j)-x(i))
        assert 0<ratio<1
        a,b=pts[i],pts[j]
        pts.append(tuple(a[t]+ratio*(b[t]-a[t]) for t in range(2))+(z,))
        return len(pts)-1
    if obj.name==TAN:
        assert bottom=={3,4,5,8,9,12,13,16,17} and len(pts)==18
        mid=front.w/2
        pitch=(h-TAN_EAVE)/mid
        def roof(u):return h-abs(u-mid)*pitch
        for i in (0,6,10,11,14,15):set_z(i,roof(x(i)))
        for i in (7,1,2):set_z(i,TAN_DECK)
        # The triangular opening is a shallow recessed bay, open at its
        # front. Its floor meets the raised 76 mm portion of the GIS ring.
        a,b=len(pts),len(pts)+1
        pts.extend((*pts[i][:2],TAN_DECK) for i in (9,5))
        c=point(x(9),1.095,TAN_DECK)
        d=point(x(5),1.095,TAN_DECK)
        e=point(x(9),1.095,roof(x(9)))
        f=point(x(5),1.095,roof(x(5)))
        peak=point(mid,1.095,h)
        rear=split(10,15,mid,h)
        sides=[(12,9,a,6,11),(9,8,7,a),(8,4,1,7),(4,3,2,1),(3,5,b,2),
               (5,17,14,0,b),(17,16,15,14),(16,13,10,rear,15),(13,12,11,10)]
        inside=[(a,c,e,6),(c,d,f,peak,e),(d,b,0,f)]
        paving=[(a,7,1),(a,1,b),(1,2,b),(a,b,d),(a,d,c)]
        slopes=[(11,6,e),(11,e,10),(10,e,peak),(10,peak,rear),
                (0,14,f),(14,15,f),(15,peak,f),(15,rear,peak)]
    else:
        assert bottom=={3,4,5,7,9} and len(pts)==10
        cut=front.w*.25
        mid=(cut+front.w)*.5
        pitch=(h-GRID_EAVE)/(mid-cut)
        def roof(u):return h-abs(u-mid)*pitch
        for i in (0,1):set_z(i,GRID_DECK)
        for i in (2,6,8):set_z(i,roof(x(i)))
        a=split(4,3,cut,GRID_DECK)
        b=split(4,3,cut,GRID_EAVE)
        c=split(5,7,cut,GRID_DECK)
        d=split(5,7,cut,GRID_EAVE)
        peak=split(3,9,mid,h)
        rear=split(5,7,mid,h)
        sides=[(4,3,2,b,a,1),(3,9,8,peak,2),(9,7,6,8),(7,5,0,c,d,rear,6),(5,4,1,0)]
        inside=[(a,b,d,c)]
        paving=[(1,a,c),(1,c,0)]
        slopes=[(b,2,d),(d,2,peak),(d,peak,rear),(peak,8,6),(peak,6,rear)]
    assert {f[:2] for f in sides}==outline
    mesh.clear_geometry()
    mesh.from_pydata(pts,[],base+sides+inside+paving+slopes)
    mesh.update()
    skin=component('Roof')
    for mat,fs in (('Zinc',slopes),('Paving',paving)):
        for face in fs:
            skin(mat,[(pts[i][0]+obj.location.x,pts[i][1]+obj.location.y,
                       min(h,pts[i][2]+.019)) for i in face])
    return mid,pitch


def railing(w,l,r,z,d):
    count=ceil((r-l)/.125)
    for j in range(count+1):
        a=.019 if j%6==0 or j==count else .009
        x=l+(r-l)*j/count
        w.box('Obsidian',x-a,x+a,d-.016,d+.016,z+.029,z+1.068)
        if a>.015:w.box('Steel',x-.045,x+.045,d-.052,d+.052,z,z+.052)
    for t in (z+.096,z+1.045):
        w.box('Graphite',l-.021,r+.021,d-.03,d+.03,t,t+.043)


def roof_edge(w,h,mid,pitch,segments):
    for a,b,y in segments:
        lo,hi=[h-abs(u-mid)*pitch for u in (a,b)]
        w.slope('Obsidian',a,b,y+.023,y+.296,lo-.018,hi-.018,.171)
        w.slope('Graphite',a,b,y+.271,y+.338,lo-.009,hi-.009,.087)
        w.slope('Zinc',a,b,y+.319,y+.345,lo-.075,hi-.075,.027)


def guards(w,x,z):
    """Wrap the exposed parking jamb with alternating safety bands."""
    w.box('Obsidian',x-.065,x+.065,.224,.299,z,z+1.037)
    for i in range(5):
        b=z+.033+i*.193
        w.slope('Yellow',x-.062,x+.062,.296,.309,b+.093,b+.17,.072)


def wall_lamp(w,x,z):
    w.box('Obsidian',x-.052,x+.052,.053,.139,z-.055,z+.057)
    w.box('Light',x-.061,x+.061,.131,.221,z-.091,z+.075)
    for a in (x-.073,x+.061):
        w.box('Graphite',a,a+.012,.128,.232,z-.096,z+.098)
    for y in (z-.097,z-.047,z+.006,z+.076):
        w.box('Obsidian',x-.071,x+.073,.125,.232,y,y+.016)
    w.box('Obsidian',x-.093,x+.093,.117,.241,z+.092,z+.117)


def timber(w,runs,h,mid,pitch,component):
    left,c,right=runs
    head=3.584
    # The left opening is shadowed, not an extra storefront. On the right
    # the pale column has two corner protectors and two dark side bays.
    for face in runs:
        face.skirt('Shade',0,face.w,head,.032)
    left.skirt('Obsidian',.023,1.937,head-.274,.086)
    left.box('Graphite',.012,1.957,.029,.221,head-.285,head-.084)
    left.jamb(.004,.148,head,.184,'Stone')
    left.jamb(1.914,left.w-.005,head,.185,'Frame')
    left.porcelain(2.044,left.w-.008,.167,head,.191)
    guards(left,1.976,left.grade(1.976,.294)+.134)
    c.jamb(.003,.459,head,.184,'Frame')
    c.jamb(.463,.914,head,.191,'Obsidian')
    c.box('Graphite',.476,c.w-.005,.079,.235,head-.322,head-.061)
    # A narrow fixed dark entry and the visible bank of mail slots. Keep
    # the interior closed and give no hinge or handle to an obscured door.
    entry(c,(.949,1.581,2.346),3.188,frame='Obsidian',transom=2.373)
    z=c.grade(.683,.231)+1.708
    c.box('Navy',.524,.853,.192,.223,z-.136,z+.136)
    lettering_on(c,component,'151',.688,z,.225,.224,.135,'Frame')
    for j in range(3):
        a=.985+j*.371
        c.box('Obsidian',a,a+.363,.091,.201,.887,1.126)
        c.box('Graphite',a+.016,a+.347,.198,.212,.916,1.108)
        c.box('Alu',a+.029,a+.332,.211,.219,1.014,1.052)
    right.skirt('Obsidian',.006,right.w-.005,head-.22,.118)
    right.box('Graphite',.004,right.w-.003,.072,.362,head-.384,head-.119)
    right.jamb(2.003,2.432,head,.254,'Frame')
    for x in (2.076,2.369):
        guards(right,x,right.grade(x,.272)+.302)
    for x in (.794,2.985):
        right.lamp(x,head-.386,.286)

    # The centre run projects 76 mm in the original polygon. Follow it in
    # the lower finish and use a second plane outside it for the dark frame.
    for face in runs:
        face.box('Graphite',.002,face.w-.002,.033,.322,head-.116,head+.018)
        face.porcelain(.002,face.w-.002,head+.018,7.405)
    for face,x in ((left,.269),(c,1.642),(right,3.059)):
        wall_lamp(face,x,head+.473)
    left.porcelain(.003,1.451,7.404,TAN_EAVE)
    right.porcelain(.015,right.w-.003,7.406,10.387)
    # Smaller operable lights at the inner and outer edges of the large
    # fixed glazing. Keep the two short horizontal windows one floor apart.
    front=copy(w)
    front.x,front.y,_=w.p(0,.108,0)
    sash(front,1.786,3.892,4.991,7.153,(0,.318,1))
    front.box('Graphite',1.786,2.454,.113,.173,5.822,5.884)
    for base in (5.833,8.972):
        sash(front,6.334,8.391,base,base+1.177,(0,.272,1))
    # 191° upper view: a single L-shaped surround. The right return sits
    # one storey higher. The small square light belongs left of the next.
    edge=1.477
    cut=5.979
    cap=13.764
    def roof(x):
        return h-abs(x-mid)*pitch
    def wood(x):
        return min(cap,roof(x)-.193)
    w.timber_field(edge,cut,7.495,wood)
    w.timber_field(cut,w.w-.029,10.444,wood)
    for x,a,b in ((edge,7.341,wood(edge)),(cut,7.353,10.493),
                  (w.w-.106,10.376,wood(w.w-.106))):
        w.box('Obsidian',x-.108,x+.108,.079,.267,a,b)
    for l,r,b in ((edge-.106,cut+.106,7.322),(cut-.108,w.w-.002,10.275)):
        w.box('Obsidian',l,r,.078,.267,b,b+.212)
    # Extend the pale left margin to the original sloping line.
    w.skin('PearlWhite',[w.p(x,.068,z) for x,z in
                         ((.002,TAN_EAVE),(edge,TAN_EAVE),(edge,roof(edge)-.069))])
    v=copy(w)
    v.x,v.y,_=w.p(0,.161,0)
    for l,r,b,t,cuts in ((1.731,3.927,8.001,9.942,(0,.716,1)),
                         (1.751,3.438,10.997,12.978,(0,.315,1)),
                         (4.716,5.302,12.174,12.807,(0,1)),
                         (6.459,7.386,11.899,12.864,(0,.5,1))):
        w.box('Obsidian',l-.061,r+.061,.168,.219,b-.065,t+.082)
        sash(v,l,r,b,t,cuts)
    v.box('Graphite',3.314,3.937,.074,.153,8.746,8.786)
    v.box('Graphite',1.745,2.291,.074,.153,11.796,11.838)
    # Screen in front of the r1 bay. The floor and all ridge cuts are
    # unchanged. Set a guard at the visible upper lip, not at the lower sill.
    inner=copy(w)
    inner.x,inner.y,_=w.p(0.,-1.095,0.)
    inner.panel('Graphite',3.551,5.924,TAN_DECK+.018,14.863,.042)
    sash(inner,3.77,5.706,13.869,14.698,(0,.477,1))
    inner.skin('Graphite',[inner.p(x,.052,z) for x,z in
                           ((3.552,14.861),(5.929,14.861),(mid,h-.086))])
    w.box('Graphite',3.551,5.928,-1.084,.209,cap-.119,cap+.011)
    railing(w,3.597,5.881,cap+.015,.042)
    for x in (3.548,5.934):
        w.box('Obsidian',x-.016,x+.016,-1.081,.071,cap+1.057,cap+1.1)
        top=roof(x)
        w.box('Obsidian',x-.051,x+.051,-1.073,.321,top-.178,top-.042)
        w.box('Zinc',x-.053,x+.053,-1.079,.339,top-.063,top-.029)
    roof_edge(w,h,mid,pitch,((.002,3.548,0),(3.548,mid,-1.095),
                              (mid,5.934,-1.095),(5.934,w.w-.002,0)))
    # Infill below each rake to meet the raised screen. These strips sit
    # on the solid shoulders only and never cover the central triangular sky.
    for a,b in ((edge,3.548),(5.934,w.w-.017)):
        n=ceil((b-a)/.171)
        for i in range(n):
            l,r=a+(b-a)*i/n,a+(b-a)*(i+1)/n
            w.skin('Bark',[w.p(x,.183,z) for x,z in
                           ((l,wood(l)),(r,wood(r)),(r,roof(r)-.032),(l,roof(l)-.032))])


def mint_bricks(w,l,r,b,t,rows,d):
    """Tinted horizontal strips under white frame bands."""
    w.panel('Alu',l,r,b,t,d)
    height=(t-b)/rows
    for j in range(rows):
        a=b+height*j+.005
        end=a+height-.009
        x=l-(.277 if j%2 else 0.)
        while x<r:
            x0,x1=max(x,l)+.004,min(r,x+.554)-.004
            if x1-x0>.011:
                w.panel('Wave',x0,x1,a,end,d+.016)
                w.panel('Zinc',x0,x1,a,a+.006,d+.017)
            x+=.554


def mint_light(w,l,r,b,t,cuts=(0,1)):
    # Thin light-coloured reveals and a dark inner seal. A broad wall
    # remains beside the narrow centre window in the larger middle bay.
    w.panel('Shade',l-.031,r+.031,b-.041,t+.039,.076)
    for a,c in zip(cuts,cuts[1:]):
        x=l+a*(r-l)
        y=l+c*(r-l)
        w.panel('Pane3' if a==0 else 'Pane1',x+.014,y-.014,b+.026,t-.035,.107,w.glass)
        if a:
            w.box('Alu',x-.021,x+.021,.094,.149,b,t)
    for x in (l,r):
        w.box('PearlWhite',x-.03,x+.03,.058,.168,b-.026,t+.052)
    for z in (b,t):
        w.box('PearlWhite',l-.048,r+.048,.063,.203,z-.032,z+.034)
    w.box('Zinc',l-.01,r+.01,.107,.196,t-.063,t-.035)


def mint(w,h,mid,pitch,component):
    q=w.w/4
    head=3.719
    w.skirt('Shade',0.,w.w,head,.026)
    # The address plate is to the LEFT of the two square ground lights.
    # Parking on both sides remains dark relief, without a through-route.
    l,r=q+.055,3*q-.055
    for a,b in ((.004,l-.011),(r+.011,w.w-.004)):
        w.skirt('Obsidian',a,b,head-.313,.044)
        w.box('Graphite',a,b,.033,.356,head-.483,head-.336)
        for x in (a+.632,b-.622):
            w.lamp(x,head-.485,.224)
        for j in range(6):
            x=a+(j+.5)*(b-a)/6
            w.box('Steel',x-.014,x+.014,.065,.343,head-.508,head-.48)
    w.skirt('Stone',l,r,.045,.111)
    mint_bricks(w,l,r,.041,head-.142,34,.095)
    for x in (l+.015,r-.015):
        w.box('Alu',x-.018,x+.018,.041,.114,.016,head-.134)
    for x in (4.133,6.127):
        v=copy(w)
        v.x,v.y,_=w.p(0,.07,0)
        sash(v,x-.613,x+.613,.689,2.012,(0.,1.))
        w.box('Zinc',x-.689,x+.689,.118,.338,.547,.598)
    w.box('PearlWhite',2.856,3.203,.108,.147,1.227,1.572)
    lettering_on(w,component,'152',3.068,1.349,.149,.184,.099,'Graphite')

    # Each floor has a single wide bay between two half-width bays. White
    # infill is visible between apertures, rather than a full-width window.
    for z in (head,7.367):
        top=z+3.648
        for index,(a,b) in enumerate(((0,q),(q,3*q),(3*q,w.w))):
            a+=.109
            b-=.109
            mint_bricks(w,a,b,z+.089,z+.972,11,.159)
            w.box('Steel',a,b,.118,.212,z+.964,z+.991)
            w.panel('PearlWhite',a,b,z+.986,top-.119,.049)
            w.box('Frame',a,b,.049,.344,top-.222,top-.124)
            for u in (a,b):
                w.box('Frame',u-.014,u+.014,.055,.283,z+.115,top-.147)
        mint_light(w,1.048,1.953,z+1.02,top-.676)
        mint_light(w,4.109,5.442,z+1.02,top-.676,(0,.33,1))
        mint_light(w,8.159,9.048,z+1.02,top-.676)
        for a,b in ((.537,1.019),(2.975,3.382),(6.859,7.263),(9.077,9.565)):
            w.screen(a,b,z+1.018,top-.678,.164)
    for x in (0.,q,3*q,w.w):
        w.box('Frame',max(x-.107,.001),min(x+.107,w.w-.001),
              .027,.379,head-.451,GRID_DECK-.047)
    for z in (head,7.367,GRID_DECK):
        w.box('Frame',.001,w.w-.001,.035,.389,z-(.571 if z==head else .303),z-.008)
        w.box('Alu',.003,w.w-.003,.326,.392,z-.064,z-.042)
        if z<GRID_DECK:w.box('Frame',.002,w.w-.002,.036,.353,z-.01,z+.118)

    # Keep the terrace outline and carry its thin railing back on the
    # open side. The rear return is an unmeasured continuation of the guard.
    railing(w,.093,q-.091,GRID_DECK+.019,-.112)
    side=copy(w)
    side.a,side.b=w.b,-w.a
    side.x,side.y,_=w.p(.093,-12.866,0)
    railing(side,0.,12.754,GRID_DECK+.019,0.)
    railing(w,.093,q-.091,GRID_DECK+.019,-12.866)
    w.box('Frame',q+.023,q+.211,.065,.304,GRID_DECK,GRID_EAVE-.038)
    w.box('Frame',w.w-.226,w.w-.002,.053,.309,GRID_DECK,GRID_EAVE-.038)
    w.panel('PearlWhite',q+.005,w.w-.01,GRID_DECK,GRID_EAVE,.046)
    w.skin('PearlWhite',[w.p(x,.046,z) for x,z in
                        ((q,GRID_EAVE),(w.w,GRID_EAVE),(mid,h-.01))])
    w.box('Frame',q,w.w,.047,.367,GRID_EAVE-.227,GRID_EAVE+.018)
    mint_light(w,4.109,5.442,11.569,13.344,(0,.33,1))
    mint_light(w,8.159,9.048,11.569,13.344)
    w.screen(9.077,9.565,11.57,13.344,.164)
    mint_light(w,mid-.481,mid+.481,14.275,14.966)
    roof_edge(w,h,mid,pitch,((q,mid,0.),(mid,w.w,0.)))


def build(obj,component,h,batches):
    k=obj.name
    assert k in KEYS and int(obj['floors'])==4
    assert abs(h-(15.90 if k==TAN else 15.97))<.001
    paving=Pavement(obj)
    edges=(PANEL_RUNS[0][0],PANEL_RUNS[-1][1]) if k==TAN else MINT
    front=Elevation(obj,component,paving,edges)
    runs=[Elevation(obj,component,paving,edge) for edge in PANEL_RUNS] if k==TAN else []
    lower_hidden_walls(obj,paving,component,batches,h)
    mid,pitch=roof_shell(obj,component,front,h)
    if k==TAN:
        timber(front,runs,h,mid,pitch,component)
        obj['profile']='nagil_timber_151'
    else:
        mint(front,h,mid,pitch,component)
        obj['profile']='nagil_grid_152'
    returns(front,k,h,mid,pitch)
    obj['front_grade_estimate']=True


def returns(w,key,h,mid,pitch):
    # Follow the r1 body vertices. The side eaves and rear folds are
    # continuations of the front detail, not independent roof observations.
    if key==TAN:
        boundary=(PANEL_RUNS[-1][1],(129.856,-198.362),
                  (138.220,-202.825),PANEL_RUNS[0][0])
    else:
        boundary=(MINT[1],(159.340,-164.712),(150.273,-159.86),MINT[0])
    for i,((a,b),(c,d)) in enumerate(zip(boundary,boundary[1:])):
        side=copy(w)
        side.x,side.y=a,b
        side.w=((c-a)**2+(d-b)**2)**.5
        side.a,side.b=(c-a)/side.w,(d-b)/side.w
        lo,hi=w.local(a,b)[0],w.local(c,d)[0]
        if i==1:
            peak=side.w*(mid-lo)/(hi-lo)
            stop=side.w if key==TAN else side.w*(w.w/4-lo)/(hi-lo)
            for l,r in ((0.,peak),(peak,stop)):
                z,t=[h-abs(lo+(hi-lo)*x/side.w-mid)*pitch for x in (l,r)]
                side.slope('Zinc',l,r,.002,.189,z-.012,t-.012,.135)
                side.slope('Graphite',l,r,.163,.212,z-.09,t-.09,.059)
            if key==GRID:
                side.box('Frame',stop,side.w,.011,.183,GRID_DECK-.147,GRID_DECK-.013)
        else:
            z,t=[h-abs(x-mid)*pitch for x in (lo,hi)]
            if key==GRID and i==2:
                z=t=GRID_DECK
            side.slope('Graphite',0,side.w,.004,.201,z-.019,t-.019,.145)
            side.slope('Zinc',0,side.w,.169,.222,z-.076,t-.076,.028)
