"""West elevation details for the two buildings at Gail 1-ro 12 and 18.

The facade coordinates below are oriented ground edges in local EPSG:5186.
Only the visible facing material is replaced. The existing building core,
plinth, roof and the original sign (including its mounting) survive.
"""
from math import ceil, hypot, pi, sin

from frontage_grade import Pavement
from gail_houses import remove_old
from lane6_shops import Street

WOODS, PLASTER = KEYS = 'B_8311', 'B_416'
WEST = ((-272.107,580.946),(-271.433,563.248))
# North to south, retaining the two transverse jogs of the address map.
WHITE = ((-279.116,629.134),(-277.127,626.1),(-277.65,625.002),
         (-277.023,619.824),(-277.964,619.563),(-277.127,614.49))


class Wall(Street):
    def railing(self,l,r,b,bulge=.0,mat='Obsidian'):
        """Separate balusters, brackets and curved handrail on a shallow bow."""
        n=max(6,ceil((r-l)/.127))
        for i in range(n+1):
            u=i/n
            x=l+(r-l)*u
            d=.293+bulge*sin(pi*u)
            radius=.019 if i in (0,n) or not i%6 else .009
            self.box(mat,x-radius,x+radius,d-.018,d+.018,b+.033,b+.995)
            if not i%6 or i==n:
                self.box('Steel',x-.043,x+.043,d-.042,d+.043,b+.026,b+.08)
                self.box(mat,x-.022,x+.022,.133,d+.018,b+.077,b+.11)
            if i==n:break
            xx=l+(r-l)*(i+1)/n
            dd=.293+bulge*sin(pi*(i+1)/n)
            for z,height,width in ((b+.113,.035,.026),(b+.963,.056,.043)):
                p=[self.p(a,d0+side*width,y) for y in (z,z+height)
                   for a,d0,side in ((x,d,1),(xx,dd,1),(xx,dd,-1),(x,d,-1))]
                self.trim(mat,p,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(2,3,7,6)])
        for x in (l,r):
            self.box(mat,x-.021,x+.021,.145,.33,b+.963,b+1.019)

    def triangle(self,l,r,b,peak):
        """A separate triangular light inset under the unchanged roof edge."""
        x=(l+r)/2
        self.glass('Pane1',[self.p(a,.141,z) for a,z in ((l,b),(r,b),(x,peak))])
        for x1,x2,z1,z2 in ((l,x,b,peak),(x,r,peak,b)):
            self.slope('Frame',x1,x2,.092,.224,z1+.042,z2+.042,.085)
            self.slope('Alu',x1,x2,.215,.243,z1+.01,z2+.01,.029)
        self.box('Frame',l-.031,r+.031,.104,.206,b-.039,b+.04)
        self.box('Alu',x-.022,x+.022,.135,.193,b,peak-.022)

    def shade_panel(self,l,r,b,t,d=0.):
        self.panel('Pane3',l,r,b,t,d+.126,self.glass)
        for x in (l,r):
            self.box('Graphite',x-.026,x+.026,d+.085,d+.188,b,t)
        for j in range(1,round((t-b)/.112)):
            z=b+j*.112
            self.box('Steel',l+.027,r-.027,d+.141,d+.216,z-.014,z+.011)


def wooded(w):
    # Keep the original stone fascia at 2.95..3.58m and the original
    # lettering on its concrete spine, 13.485..14.285m along this wall.
    # Do not add material to Detail_Stone or Detail_Concrete: those meshes
    # are taken verbatim from the previous editable city.
    W=w.w
    w.skirt('Shade',0,W,3.22,.036)
    w.shop(.582,9.012,2.968,8,2.184,(7,))
    w.shop(9.732,14.509,2.968,4,2.184)
    for l,r in ((.004,.555),(9.042,9.701),(14.542,15.037),(W-.321,W-.006)):
        w.lower('Graphite',l,r,2.731,2.996,.376)
        # Granite cladding panels turn onto the outer edge of each pier.
        for x in (l+.021,r-.021):
            w.box('Zinc',x-.01,x+.01,.351,.386,w.grade(x,.373)-.017,2.928)
    w.box('Graphite',15.037,W-.304,.047,.303,2.44,2.965)
    w.box('Steel',15.026,W-.297,.259,.341,2.357,2.491)
    w.box('Light',15.765,16.547,.154,.253,2.341,2.391)
    # Shadow the back of the bay on the existing wall.
    for x in (15.051,W-.357):
        w.pier('Obsidian',x-.025,x+.024,2.395,.218)
    for x in (1.164,3.525,5.868,8.224,10.551,12.916):
        w.box('Steel',x-.11,x+.11,.244,.38,2.886,2.948)
        w.box('Light',x-.09,x+.09,.26,.368,2.879,2.886)
    # Existing estimated pitched shell is asymmetric. The visible band
    # below the roof is an applied edge only, never a new roof deck.
    w.light_panels(0,W,3.534,9.232,17,8,'Curb')
    for a,b in ((.003,.562),(16.962,W-.004)):
        w.box('Graphite',a,b,.063,.203,3.577,9.25)
        for j in range(1,8):
            z=3.571+j*.708
            w.panel('Zinc',a,b,z-.006,z+.006,.205,w.trim)
    for i,z in enumerate((3.791,6.621)):
        for left,right,bottom,top,bays in (
            (.984,2.661,.312,2.274,2),(4.15,5.437,.646,2.069,2),
            (6.042,6.622,1.11,1.711,1),(7.692,9.874,.375,2.235,2),
            (10.699,13.439,.056,2.476,3),(14.818,16.586,.377,2.239,2)):
            w.opening(left,right,z+bottom,z+top,bays,(0,) if bays>1 else (),
                      tint='Pane0' if i==0 else 'Pane3',frame='Graphite')
        w.railing(10.697,13.437,z+.055)
        w.box('DarkBrick',16.895,W-.015,.086,.361,z-.188,z+2.613)
        w.shade_panel(17.061,W-.115,z+.521,z+1.701,.264)
        for x in (16.915,W-.054):
            w.box('Clay',x-.017,x+.017,.332,.389,z-.148,z+2.59)
    # The spine and the lettering remain forward of all adjacent panels.
    w.box('Zinc',13.503,14.265,.058,.136,3.609,8.332)
    w.box('Frame',.001,W*.25,.064,.207,9.138,9.276)
    w.box('Alu',.001,W*.25,.035,.253,9.258,9.32)
    w.box('Graphite',W*.25,W,.069,.508,9.125,9.35)
    w.box('Zinc',W*.25,W,.472,.546,9.328,9.37)
    for j in range(31):
        x=W*.25+.098+j*.422
        w.box('Steel',x,x+.019,.145,.479,9.114,9.127)


def plaster(a,b,c):
    # The three original wall runs have distinct front planes. Maintaining
    # their offsets matters more than the approximate awning depth.
    for w in (a,b,c):
        w.skirt('Frame',0,w.w,7.946,.053)
        w.box('Alu',.002,w.w-.002,.031,.194,7.921,7.984)
    a.opening(.496,a.w-.465,.761,2.941,3,(0,),tint='Pane1',frame='Frame')
    a.opening(.561,a.w-.525,4.5,6.186,2,(1,),tint='Pane2',frame='Frame')
    a.slope('Earth',.273,a.w-.333,.041,.352,6.262,6.371,.106)
    a.slope('Alu',.272,a.w-.329,.348,.368,6.266,6.375,.051)
    # Project a small gable outline on the stepped northern wing. Only
    # the face is known; the original roof itself remains untouched.
    for l,r,z,t in ((.011,a.w*.484,6.675,7.717),(a.w*.484,a.w-.011,7.717,6.675)):
        a.slope('Curb',l,r,.052,.212,z,t,.124)
        a.slope('Zinc',l,r,.194,.241,z,t,.037)
    # Dark blind, flanking lamps and separately folded black and white
    # fabric stripes. No signage is legible in the two summer views.
    b.shade_panel(.531,3.108,.779,2.887)
    for x in (.287,3.364):b.lantern(x,2.169,.076)
    n=13
    start,end=.302,3.367
    for j in range(n):
        l=start+j*(end-start)/n
        r=start+(j+1)*(end-start)/n
        color='PearlWhite' if j%2==0 else 'Obsidian'
        b.trim(color,[b.p(x,d,z) for x,d,z in
                    ((l,.081,3.438),(l,.637,3.001),(r,.637,3.001),(r,.081,3.438))])
        b.box(color,l,r,.616,.65,2.873,3.003)
    for x in (start+.068,end-.068):
        b.box('Steel',x-.014,x+.014,.078,.62,2.932,2.968)
    # On the older cadastral outline this facade partly overlaps a road
    # parcel. Keep the steps as narrow relief inside the wall detail zone.
    b.shop(3.661,5.028,2.848,1,2.316,(0,),edge='Frame')
    for j in range(3):
        d=.307-.057*j
        z=.049+j*.089
        if j==0:b.pier('Curb',3.585,5.102,z-.016,d)
        else:b.box('Curb',3.585,5.102,.047,d,z-.091,z)
        b.box('Alu',3.584,5.104,d-.019,d+.011,z-.026,z+.006)
    for x in (3.607,5.075):
        b.box('Graphite',x-.019,x+.019,.26,.303,-.077,1.058)
        b.box('Obsidian',x-.025,x+.025,.079,.318,1.027,1.088)
    b.box('Frame',.001,b.w-.004,.076,.277,3.712,3.919)
    b.box('Alu',.001,b.w-.004,.242,.322,3.885,3.932)
    # Preserve the actual 8 m roof envelope. The folded outline and fan
    # light refer to the visible parapet and the window below it.
    W=c.w
    c.opening(.403,W-.395,.613,3.249,5,(),tint='Pane1',frame='Frame')
    for z in (1.174,1.813,2.494):
        c.box('Frame',.406,W-.394,.151,.219,z,z+.046)
    c.box('Frame',.19,W-.183,.076,.328,3.581,3.816)
    c.box('Alu',.157,W-.154,.253,.371,3.791,3.868)
    c.opening(.481,W-.482,3.943,6.497,4,(0,3),tint='Pane1',frame='Frame')
    c.triangle(.48,W-.481,6.515,7.651)
    for i in (1,2,4,5):
        x=.48+(W-.961)*i/6
        z=6.515+1.136*(1-abs(i-3)/3)
        c.slope('Frame',min(x,W/2),max(x,W/2),.144,.182,
                z if x<W/2 else 6.515,6.515 if x<W/2 else z,.039)
    for l,r,s,t in ((.144,W/2,6.619,7.922),(W/2,W-.146,7.922,6.619)):
        c.slope('Zinc',l,r,.073,.302,s,t,.149)
        c.slope('Graphite',l,r,.282,.341,s,t,.054)
    c.railing(.455,W-.454,3.975,.241,'Alu')


# Ground coordinates, not angular estimates from the photograph. These are
# the outer basal vertices of the tower return, as ordered in the GIS.
DRUM = ((-270.616,617.126),(-269.739,617.203),(-269.171,617.693),
        (-268.913,618.364),(-269.042,619.396),(-269.687,619.963),
        (-270.332,620.402),(-270.823,620.556))
CENTRE = (-270.608,618.734)
GLASS_Z = (1.487,3.914,6.341)
REAR = ((-270.152,620.969),(-272.732,625.752),(-275.834,631.141))
EAST = ((-255.934,563.825),(-256.22,573.224),(-257.32,573.225),
        (-257.513,577.725),(-258.913,577.727),(-259.107,581.527))
NORTH = (EAST[-1],WEST[0])


def rear_stone(w, north=False):
    # The original window planes stand 90 mm forward of the survey line.
    # Keep those apertures as estimates, behind the frames and in front
    # of the new 44 mm skin. Fit every strip to its existing pitched edge.
    cols = max(1,round(w.w/1.095))
    low=3.203
    for j in range(cols):
        l,r=w.w*j/cols,w.w*(j+1)/cols
        h0,h1=w.height(l),w.height(r)
        w.skin('Concrete',[w.p(x,.026,z) for x,z in
                           ((l,low),(r,low),(r,h1-.144),(l,h0-.144))])
        for i in range(9):
            a,b=l+.006,r-.006
            z=low+.817*i+.006
            ta=min(z+.805,w.height(a)-.221)
            tb=min(z+.805,w.height(b)-.221)
            if min(ta,tb)<=z+.012:continue
            d=.044+.003*((2*i+j)%3)
            w.skin('PearlWhite' if (i+2*j)%6 else 'Building',
                   [w.p(x,d,y) for x,y in ((a,z),(b,z),(b,tb),(a,ta))])
        w.slope('Graphite',l,r,.03,.243,h0-.026,h1-.026,.331)
        w.slope('Zinc',l,r,.201,.283,h0-.016,h1-.016,.061)
        w.slope('Obsidian',l,r,.182,.263,h0-.327,h1-.327,.042)
        for fraction in (.012,.5):
            x=l+(r-l)*fraction
            w.box('Steel',x-.008,x+.008,.226,.258,w.height(x)-.33,w.height(x)-.067)
    if north:
        # Limited to the west end, leaving the old return glazing visible.
        x=w.w-.417
        w.panel('Graphite',x,w.w-.014,3.422,9.006,.077)
        for j in range(6):
            x=w.w-.385+.067*j
            w.box('Obsidian',x-.014,x+.014,.062,.234,3.425,9.015)
        # Bright balusters over the lower west quarter of the north side.
        l,r=w.w-4.11,w.w-.073
        for i in range(33):
            x=l+(r-l)*i/32
            d=.023 if i%8==0 else .012
            w.box('Frame',x-d,x+d,.081,.133,w.height(x)-.161,10.832)
        w.box('Frame',l-.025,r+.025,.066,.147,10.81,10.879)
        w.slope('Frame',l,r,.069,.151,w.height(l)+.092,w.height(r)+.092,.042)


def turret_skin(w,facet,window_face):
    # Preserve all seven footprint segments. A thin, slightly convex plaster
    # coat rounds each facet between continuous radial end offsets.
    n=max(6,ceil(w.w/.09))
    def surface(s,z,offset=0.):
        x,y,_=w.p(s,0,z)
        radius=hypot(x-CENTRE[0],y-CENTRE[1])
        projection=.051+.036*sin(pi*s/w.w)+offset
        return (x+projection*(x-CENTRE[0])/radius,y+projection*(y-CENTRE[1])/radius,z)
    skin=[]
    for j in range(n+1):
        x=w.w*j/n
        e,north,_=surface(x,0)
        z=w.surface(e,north,clip=False)-.022
        skin.extend(((e,north,z),(e,north,7.976)))
    w.skin('Frame',skin,[(i,i+2,i+3,i+1) for i in range(0,2*n,2)])
    # Small relief in addition to the shared plaster surface. Chips are
    # texture detail only and do not describe individually measured stones.
    from random import Random
    rng=Random(416+facet)
    for j in range(round(185*w.w)):
        x=rng.uniform(.017,w.w-.017)
        z=rng.uniform(.065,7.56)
        if window_face and abs(x-w.w/2)<.361 and min(abs(z-y)for y in GLASS_Z)<.41:continue
        a=rng.uniform(.004,.012)
        vertices=[surface(x+dx,z+dy,-.003) for dx,dy in ((-a,-a*.46),(a,-a*.9),(a*.26,a))]
        vertices.append(surface(x,z,.006))
        w.trim('Building' if j%4 else 'PearlWhite',vertices,[(0,1,3),(1,2,3),(2,0,3)])
    if not window_face:return
    # Three square apertures on the same SE-facing facet. Pale stone
    # surround, inner graphite gasket, dark glass and projecting drip lip.
    mid=w.w/2
    for z in GLASS_Z:
        w.panel('Obsidian',mid-.289,mid+.289,z-.289,z+.289,.127)
        w.panel('Shade',mid-.225,mid+.225,z-.225,z+.225,.156,w.glass)
        for x in (mid-.347,mid+.247):
            w.box('Ivory',x,x+.1,.047,.256,z-.357,z+.357)
        for a in (z-.357,z+.247):
            w.box('Ivory',mid-.247,mid+.247,.047,.256,a,a+.11)
        for side in (-1,1):
            x=mid+side*.237
            w.box('Graphite',x-.012,x+.012,.121,.171,z-.247,z+.247)
            b=z+side*.237
            w.box('Graphite',mid-.225,mid+.225,.121,.171,b-.012,b+.012)
        w.box('Frame',mid-.361,mid+.361,.083,.291,z-.384,z-.343)


def turret_cap(detail,h):
    # A separate, estimated rooftop finish. Never replace the recorded
    # horizontal roof, the height-bearing building or the aerial evidence.
    from math import cos
    count=64
    def p(r,z,a):return (CENTRE[0]+r*cos(a),CENTRE[1]+r*sin(a),h+z)
    def ring(mat,profile):
        verts=[p(r,z,j*2*pi/count) for r,z in profile for j in range(count)]
        faces=[]
        for i in range(len(profile)-1):
            for j in range(count):
                a,b=i*count+j,i*count+(j+1)%count
                faces.append((a,b,b+count,a+count))
        detail(mat,verts,faces)
    ring('Ivory',[(1.682,-.304),(1.98,-.304),(1.98,-.176),(1.858,-.146),
                  (1.858,-.068),(2.036,-.068),(2.036,.097),(1.939,.112)])
    ring('Frame',[(1.935,.105),(1.959,.105),(1.959,.157),(1.67,.157)])
    ring('Roof1',[(1.713,.139),(2.047,.139),(2.047,.177)])
    ring('Roof0',[(2.047,.177),(.096,1.375),(.064,1.401)])
    # Low standing seams stay just above the metal surface.
    for j in range(16):
        a=j*pi/8
        vs=[p(r,z,a+f/r) for r,z in ((2.039,.181),(.123,1.358))
            for f in (-.014,0.,.014)]
        vs[1]=p(2.039,.195,a)
        vs[4]=p(.123,1.372,a)
        detail('Roof1',vs,[(0,1,4,3),(1,2,5,4)])
    ring('Roof1',[(.076,1.373),(.087,1.403),(.087,1.45),(.019,1.472),(.013,1.916)])
    detail('Roof1',[p(.013,1.916,2*pi*j/count)for j in range(count)],
           [(0,j,j+1)for j in range(1,count-1)])


def clear_east_glass(w,batches):
    """Only the unobserved generic lights, blinds and sills on 24-11-21."""
    for key,(verts,faces) in list(batches.items()):
        if key[0]!=PLASTER or key[1] not in ('Facade','Trim','Glazing'):continue
        cut={i for i,(x,y,z) in enumerate(verts) if .89<z<7.51
             for s,d in [w.local(x,y)] if .17<s<w.w-.17 and .038<d<.281}
        kept=[f for f in faces if not cut.issuperset(f)]
        if len(kept)==len(faces):continue
        if not kept:
            del batches[key]
            continue
        ids=sorted({i for face in kept for i in face})
        index={i:j for j,i in enumerate(ids)}
        batches[key]=([verts[i] for i in ids],[tuple(index[i] for i in face) for face in kept])


def flue(w):
    # Estimated external axis from the visible junction with the tower.
    # It is an applied detail, independent of the unchanged roof slab.
    from math import cos
    x,d=1.938,.303
    def turn(mat,profile):
        n=32
        verts=[w.p(x+r*cos(2*pi*i/n),d-r*sin(2*pi*i/n),z)
               for r,z in profile for i in range(n)]
        top=len(verts)-n
        faces=[(0,i+1,i) for i in range(1,n-1)]
        faces.extend((j+i,j+(i+1)%n,j+(i+1)%n+n,j+i+n)
                     for j in range(0,top,n) for i in range(n))
        faces.extend((top,top+i,top+i+1)for i in range(1,n-1))
        w.trim(mat,verts,faces)
    turn('DarkBrick',[(.103,3.829),(.103,3.964),(.089,3.978),(.089,8.141)])
    for z in (4.162,5.838,7.572):
        turn('Obsidian',[(.097,z),(.097,z+.036)])
        w.box('Graphite',x-.027,x+.027,.033,.226,z+.002,z+.033)
    turn('Obsidian',[(.099,8.096),(.099,8.144),(.18,8.144),(.18,8.166),
                     (.129,8.194),(.054,8.219),(.018,8.221)])


def honey_hood(w,left):
    # One curved metal sheet follows the two survey faces at vertex 11.
    # Two pale ribs, one on each half. No changes to the southern awning.
    from math import cos
    def arc(l,r,thick,material):
        verts=[]
        for i in range(15):
            a=pi*i/28
            for t in (-thick,thick):
                d=.047+(.528+t)*sin(a)
                z=2.216+(.433+t)*cos(a)
                for x in (l,r):
                    if x is None:x=w.w+.014*d if left else -.014*d
                    verts.append(w.p(x,d,z))
        faces=[(0,2,3,1)]
        for k in range(0,len(verts)-4,4):
            faces.extend(((k,k+1,k+5,k+4),(k+2,k+6,k+7,k+3),
                          (k,k+4,k+6,k+2),(k+1,k+3,k+7,k+5)))
        k=len(verts)-4
        faces.append((k,k+1,k+3,k+2))
        w.trim(material,verts,faces)
    l,r=(w.w-1.414,None) if left else (None,1.414)
    w.box('Ochre',l if left else -.002,w.w+.002 if left else r,.028,.095,2.602,2.669)
    arc(l,r,.012,'Ochre')
    x=w.w-.492 if left else .492
    arc(x-.023,x+.023,.025,'Frame')
    w.box('Brass',l if left else -.008,w.w+.008 if left else r,.551,.594,2.158,2.232)


def white_east(a,b,batches):
    from random import Random
    for j,w in enumerate((a,b)):
        clear_east_glass(w,batches)
        w.skirt('Frame',.003,w.w-.003,7.801,.039)
        # Sparse plaster grain matches the adjacent curved return.
        rng=Random(418+j)
        for i in range(round(w.w*115)):
            x=rng.uniform(.021,w.w-.021)
            z=rng.uniform(.305,7.752)
            r=rng.uniform(.005,.013)
            v=[w.p(x+u,.036,z+t) for u,t in ((-r,-.003),(r,-.006),(.003,r))]
            v.append(w.p(x,.046,z))
            w.trim('Building' if i%4 else 'PearlWhite',v,[(0,1,3),(1,2,3),(2,0,3)])
        l,r=(.008,w.w+.008) if not j else (-.008,w.w-.008)
        w.box('Frame',l,r,.027,.506,3.568,3.866)
        w.box('Alu',l,r,.484,.534,3.802,3.883)
        w.box('Concrete',l,r,.135,.481,3.534,3.57)
        # The seam between the two walls is the centre mullion.
        l,r=(w.w-1.272,w.w-.023) if not j else (.023,1.272)
        w.window(l,r,2.814,3.277,1,'Obsidian','Smoked')
        honey_hood(w,not j)
    # A shallow shadow and successive returns express the step in depth.
    # The threshold is a relief on the solid wall, not a new obstacle.
    a.skirt('Obsidian',.447,2.527,3.497,.061)
    a.skirt('Shade',.738,2.243,2.846,.078)
    for x in (.432,2.516):
        a.box('PearlWhite',x-.082,x+.08,.031,.157,.285,3.536)
        a.box('Graphite',x-.038,x+.039,.163,.227,2.904,3.529)
    for j in range(3):
        a.box('Stone',.523,2.445,.043,.154-.025*j,.277+j*.092,.37+j*.092)
    a.lantern(2.867,2.252,.048)
    a.window(.519,1.374,5.784,6.219,1,'Obsidian','Smoked')
    flue(a)
    for z in (1.037,1.693,2.349):
        b.box('PearlWhite',2.292,b.w-.03,.035,.153,z,z+.127)
        b.box('Frame',2.288,b.w-.027,.14,.173,z+.089,z+.134)


def build(obj,component,h,batches):
    key=obj.name
    floors,expected={WOODS:(3,11.85),PLASTER:(2,8.)}[key]
    assert int(obj['floors'])==floors and abs(h-expected)<.001,key
    paving=Pavement(obj)
    if key==WOODS:
        assert all((key,layer,mat) in batches for layer,mat in
                   (('Sign','Frame'),('Detail','Concrete'),('Detail','Stone')))
        face=Wall(obj,component,paving,WEST)
        remove_old(key,face,batches)
        wooded(face)
        for a,b in zip(EAST,EAST[1:]):
            rear_stone(Wall(obj,component,paving,(a,b)))
        rear_stone(Wall(obj,component,paving,NORTH),north=True)
        obj['profile']='gail_wooded'
    else:
        walls=[Wall(obj,component,paving,WHITE[i:i+2]) for i in (0,2,4)]
        for wall in walls:remove_old(key,wall,batches)
        plaster(*walls)
        for i,edge in enumerate(zip(DRUM,DRUM[1:])):
            turret_skin(Wall(obj,component,paving,edge),i,i==1)
        turret_cap(component('Detail'),h)
        east=[Wall(obj,component,paving,edge) for edge in zip(REAR,REAR[1:])]
        white_east(*east,batches)
        obj['turret_cap_estimate']=True
        obj['turret_cap_peak_m']=h+1.916
        obj['profile']='gail_stucco'
    obj['front_grade_estimate']=True
