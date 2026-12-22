"""23 and 34 Gail 1-ro. Local ENU metres and the existing plinth datum.

The yellow house has an irregular pitched shell. The white building's street
front turns through four very short GIS segments. Keep the original vertices,
foundation, roof and equipment, and only change finishes along selected edges.
"""
from math import ceil, cos, pi, sin
from random import Random

from frontage_grade import Pavement
from solheim import Bay, _bar

HOUSE, WHITE = KEYS = ('B_429','B_11460')
HEIGHT = {HOUSE:11.68, WHITE:11.0}
RUNS = {
    HOUSE: ((-304.825,684.775),(-304.408,695.702),(-306.942,695.945),
            (-306.908,697.61),(-311.246,697.992),(-311.316,696.084),
            (-315.897,696.431),(-316.001,694.766),(-318.674,694.87),
            (-318.778,687.099)),
    WHITE: ((-373.078,725.2),(-362.918,725.009),(-363.251,728.454),
            (-363.188,728.962),(-362.95,729.407),(-362.458,729.962),
            (-361.824,730.235),(-356.942,730.799)),
}


def clear_front(key,batches,walls):
    # Retain both sides of the original parapet lip in Trim_Frame.
    for slot,(points,faces) in list(batches.items()):
        if slot[0]!=key or slot[1] not in ('Facade','Trim','Glazing','Entry'):
            continue
        lip=key==WHITE and slot[1:]==('Trim','Frame')
        spans=[{i for i,(x,y,z) in enumerate(points) if not (lip and z>10.779)
                for u,d in (w.local(x,y),) if -.15<u<w.right+.15 and .002<d<.595}
               for w in walls]
        keep=[f for f in faces if not any(span.issuperset(f) for span in spans)]
        if not keep:
            del batches[slot]
        elif len(keep)!=len(faces):
            used=sorted({v for face in keep for v in face})
            remap={v:i for i,v in enumerate(used)}
            batches[slot]=([points[i] for i in used],[tuple(remap[j] for j in face) for face in keep])


class Front(Bay):
    def masonry(self, openings, left=0., right=0.):
        # Soft yellow and umber running bond over the grey-beige joints.
        # Omit whole bricks hidden by the glass or the gable insert.
        self.skirt('Stone',left,self.right-right,.251,.075)
        self.box('Concrete',0,self.right,.043,.109,.182,.272)
        for (a,z),(b,t) in zip(self.top,self.top[1:]):
            b=min(b,self.right)
            if b-a<.001:continue
            t=self.height(b)
            self.skin('Sand',[self.p(u,.051,h) for u,h in
                              ((a,.244),(b,.244),(b,t-.054),(a,z-.054))])
            self.slope('DarkBrick',a,b,.014,.242,z-.019,t-.019,.117)
            self.slope('Earth',a,b,.234,.262,z-.038,t-.038,.035)
        rng=Random(round(1000*self.w))
        length,step=.236,.087
        for i in range(ceil((max(t for _,t in self.top)-.25)/step)):
            z=.273+i*step
            for j in range(ceil(self.right/length)+1):
                start=(j-.5*(i%2))*length
                a,b=max(0.,start)+.004,min(self.right,start+length)-.004
                if b-a<.026 or any(l<a and b<r and bot<z and z+step<top
                                   for l,r,bot,top in openings):
                    continue
                high=min(z+step-.008,self.height(a)-.142,self.height(b)-.142)
                if high-z<.023:continue
                mat=rng.choice(('Ochre','Ochre','Ochre','Sand','Clay','Ivory','Brick'))
                self.panel(mat,a,b,z,high,.057+.003*(j%3))

    def white_guard(self,a,b,z,d):
        # Paired square posts flank two groups of white spindles. The
        # intermediate posts and sill are deeper than the pickets.
        for h in (.12,.846):
            self.box('Frame',a,b,d-.029,d+.029,z+h,z+h+.051)
        for x in (a,(a+b)/2,b):
            self.box('PearlWhite',x-.061,x+.061,d-.062,d+.062,z,z+.921)
            self.box('Frame',x-.073,x+.073,d-.07,d+.071,z+.881,z+.943)
        for u,v in ((a+.067,(a+b)/2-.067),((a+b)/2+.067,b-.067)):
            n=ceil((v-u)/.141)
            for j in range(1,n):
                x=u+(v-u)*j/n
                self.box('Frame',x-.012,x+.012,d-.019,d+.019,z+.153,z+.852)
                self.box('Alu',x-.022,x+.022,d-.028,d+.028,z+.671,z+.729)

    def white_return(self,x,z,depth):
        for h in (.12,.846):
            self.box('Frame',x-.027,x+.027,.107,depth,z+h,z+h+.051)
        n=ceil((depth-.107)/.15)
        for j in range(1,n):
            d=.107+j*(depth-.107)/n
            self.box('Frame',x-.013,x+.013,d-.016,d+.016,z+.154,z+.849)

    def gable(self,a,b,eave,rise,face):
        peak=(a+b)*.5
        assert eave+rise<self.height(peak)
        self.skin(face,[self.p(u,.126,h) for u,h in
                        ((a,eave),(b,eave),(peak,eave+rise))])
        self.box('Frame',a,b,.062,.189,eave-.09,eave+.012)
        for u,v,z,t in ((a,peak,eave,eave+rise),(peak,b,eave+rise,eave)):
            self.slope('DarkBrick',u,v,.068,.351,z+.081,t+.081,.116)
            self.slope('Earth',u,v,.343,.368,z+.027,t+.027,.065)


def yellow_front(w,side,wide):
    # The three projecting white balconies belong to 23, not to the low
    # red-brick building at 29 in the foreground of the November photo.
    levels=(.203,3.271,6.339)
    cut=[(.334,w.w-.326,z,z+2.242) for z in levels]
    w.masonry(cut)
    side.masonry([(.087,side.w-.076,z,z+2.193) for z in levels],right=.062)
    wide.masonry([(.315,wide.w-.294,z+.722,z+2.166) for z in levels],left=.062)
    for i,z in enumerate(levels):
        w.window(.334,w.w-.326,z,z+2.242,(.339,.668),'Frame','Smoked')
        side.window(.087,side.w-.076,z+.067,z+2.193,(.478,),'Frame','Smoked')
        w.box('Concrete',.047,w.w-.054,.033,.554,z-.211,z-.019)
        w.box('PearlWhite',.036,w.w-.041,.525,.568,z-.17,z-.015)
        w.white_guard(.182,w.w-.178,z-.029,.468)
        for x in (.182,w.w-.178):
            w.white_return(x,z-.029,.468)
        wide.window(.315,wide.w-.294,z+.722,z+2.166,(.208,.776),'Frame','Smoked')
        wide.box('Frame',.207,wide.w-.196,.048,.214,z+.601,z+.715)
        wide.box('Ivory',.062,wide.w-.087,.059,.192,z+2.19,z+2.271)
        if i==0:
            for j in range(20):
                x=.392+j*(wide.w-.771)/19
                wide.box('Zinc',x-.009,x+.009,.188,.206,z+.711,z+2.161)
    w.gable(.037,w.w-.036,8.887,1.276,'Ivory')


def arch_window(w,x,b,spring,r):
    # Straight sides and a semicircular head, with four real transoms.
    w.panel('Smoked',x-r,x+r,b,spring,.122,w.glass)
    for sign in (-1,1):
        u=x+sign*r
        w.box('Frame',u-.067,u+.067,.072,.199,b-.053,spring)
    def arc(i,radius,d):
        a=pi*i/32
        return w.p(x+radius*cos(a),d,spring+radius*sin(a))
    w.glass('Smoked',[w.p(x,.122,spring)]+[arc(i,r,.122) for i in range(33)],
            [(0,i+1,i+2) for i in range(32)])
    for a,c,m,d in ((r-.061,r+.062,'Frame',.19),(r+.063,r+.213,'Clay',.092)):
        vs=[arc(i,size,d) for i in range(33) for size in (a,c)]
        w.trim(m,vs,[(i,i+1,i+3,i+2) for i in range(0,64,2)])
    for j in range(4):
        z=b+(spring-b)*(j+1)/4
        w.box('Frame',x-r,x+r,.115,.175,z-.028,z+.028)
    w.box('Frame',x-r-.084,x+r+.084,.075,.233,b-.085,b+.023)


def small_block(w,x,z,size):
    # Alternate the reflection and edge bevel on the translucent units.
    s=size/2
    w.panel('Blind',x-s,x+s,z-s,z+s,.119,w.glass)
    w.panel('Pane2',x-s+.017,x+s-.017,z-s+.017,z+s-.017,.129,w.glass)
    w.trim('Alu',[w.p(x+u,.136,z+v) for u,v in
                  ((-s,s),(s,s),(s-.017,s-.017),(-s+.017,s-.017))])


def yellow_entry(w):
    # 1211805311, 260 degrees, 2026-06. The curved head is substantially
    # narrower than the door below. The brick and glass share a centreline.
    x=6.204
    r=.412
    strips=(2.837,5.899,8.721)
    w.masonry([(x-r,x+r,3.967,7.762),(x-1.064,x+1.064,-.5,2.31),
               (4.152,5.138,.3,8.67),(.063,.821,.9,8.36)])
    w.gable(.068,w.w-.093,8.155,1.341,'Ochre')
    arch_window(w,x,3.967,7.762,r)

    # Two angular framed vents, the upper one shallowly tilted out.
    for b,t,depth in ((4.003,4.458,.212),(6.894,7.351,.289)):
        for side in (-1,1):
            u=x+side*(r-.041)
            _bar(w,'Frame',w.p(u,depth,b),w.p(u,.191,t),.024)
        w.glass('Pane3',[w.p(u,d,h) for u,d,h in
                        ((x-r+.052,depth,b),(x+r-.052,depth,b),
                         (x+r-.052,.184,t),(x-r+.052,.184,t))])
        for level,d in ((b,depth),(t,.191)):
            w.box('Frame',x-r+.006,x+r-.006,d-.028,d+.027,level-.026,level+.026)

    # Narrow corner windows and one downpipe. The bands stop at the
    # recessed column of glass blocks to the left of the arch.
    for i,z in enumerate(strips):
        w.box('Frame',.024,4.162,.065,.154,z-.126,z+.128)
        w.box('PearlWhite',4.038,5.229,.064,.342,z+.041,z+.159)
        w.box('Concrete',4.092,5.211,.066,.322,z-.057,z+.04)
        b=z-(1.588 if i!=2 else 1.255)
        w.window(.106,.839,b,z-.176,(.5,),'Frame','Pane2')
        if i!=2:
            w.box('Alu',.118,.829,.168,.188,b+.441,b+.467)
        w.panel('Shade',4.162,5.124,z-2.64,z-.064,.087)
        for row in range(8):
            for col in range(2):
                small_block(w,4.691+col*.251,z-2.337+row*.244,.237)
        for u in (4.546,5.062):
            w.box('Earth',u-.016,u+.016,.092,.166,z-2.485,z-.478)
    pipe=.965
    lo=w.surface(*w.p(pipe,.233,0.)[:2],clip=False)+.093
    _bar(w,'Obsidian',w.p(pipe,.233,lo),w.p(pipe,.233,8.998),.052)
    for z in strips:
        _bar(w,'Graphite',w.p(pipe,.233,z-.21),w.p(pipe,.233,z-.152),.066)
        w.box('Steel',pipe-.031,pipe+.031,.063,.227,z-.199,z-.168)
    _bar(w,'Obsidian',w.p(pipe,.233,8.985),w.p(.057,.274,9.112),.051)

    # A closed white door with a dotted sidelight, dark horizontal inlays,
    # recessed handle, intercom plate and a brown surround. No path changes.
    w.skirt('Stone',x-1.136,x+1.136,2.284,.102)
    w.skirt('Frame',x-.742,x+.741,2.023,.147,w.trim)
    for u in (x-.774,x-.301,x+.774):
        w.post(u-.031,u+.031,2.181,.18,'Alu')
    w.box('Frame',x-.768,x+.763,.087,.191,2.022,2.211)
    for u in (x-1.118,x+1.087):
        w.post(u-.078,u+.078,2.545,.222,'Earth')
    for i in range(10):
        z=.244+i*.183
        w.box('Graphite',x-.079,x+.574,.146,.162,z,z+.056)
        w.box('Alu',x-.09,x+.588,.146,.169,z-.019,z)
        for u in (x-.596,x-.405):
            _bar(w,'Obsidian',w.p(u,.143,z),w.p(u,.169,z),.025)
    w.box('Steel',x-.208,x-.131,.148,.19,.642,1.229)
    w.box('Graphite',x-.19,x-.149,.182,.24,.721,1.067)
    w.box('Frame',x-1.016,x-.829,.103,.184,1.213,1.463)
    w.box('Obsidian',x-.987,x-.856,.179,.193,1.281,1.406)

    # Extruded arched soffit beneath the gable, closed on the front
    # and back with the inner curve carried down to the short spring line.
    # Fill only the upper flashing and spring returns so the soffit
    # remains open from below. The ridge is common to the two panels.
    for sign in (-1,1):
        u=x+sign*.824
        end=x+sign*1.185
        strip=[(x,3.367),(u,2.777),(end,2.555),(end,2.614),(x,3.441)]
        w.trim('Stone',[w.p(q,.806,h) for q,h in (strip if sign>0 else strip[::-1])])
        cheek=[(u,2.446),(end,2.446),(end,2.555),(u,2.777)]
        w.trim('Ivory',[w.p(q,.85,h) for q,h in (cheek if sign>0 else cheek[::-1])])
    for u,v,z,t in ((x-1.365,x,2.557,3.528),(x,x+1.365,3.528,2.557)):
        w.slope('Graphite',u,v,.023,.904,z,t,.089)
        w.slope('Zinc',u,v,.874,.928,z+.034,t+.034,.064)
        for j in range(1,5):
            d=.066+j*.153
            w.slope('Steel',u,v,d,d+.019,z+.022,t+.022,.02)
    for sign in (-1,1):
        a,b=sorted((x+.824*sign,x+1.218*sign))
        w.box('Ivory',a,b,.126,.858,2.446,2.569)
    for j in range(32):
        start=pi*j/32
        stop=pi*(j+1)/32
        arc=lambda a,d:w.p(x+.824*cos(a),d,2.446+.679*sin(a))
        w.trim('Ivory',[arc(start,.164),arc(start,.858),arc(stop,.858),arc(stop,.164)])
        for d in (.164,.858):
            def band(a):
                return w.p(x+.824*cos(a),d,3.367-.716*abs(.824*cos(a)))
            face=[arc(start,d),band(start),band(stop),arc(stop,d)]
            w.trim('Ivory',face if d>.5 else face[::-1])
    _bar(w,'Graphite',w.p(x,.595,2.599),w.p(x,.595,3.132),.014)
    _bar(w,'Steel',w.p(x,.595,2.542),w.p(x,.595,2.631),.089)
    _bar(w,'Ivory',w.p(x,.595,2.395),w.p(x,.595,2.544),.073)
    for sign in (-1,1):
        _bar(w,'Steel',w.p(x+.082*sign,.595,2.383),w.p(x+.082*sign,.595,2.547),.012)
    _bar(w,'Steel',w.p(x,.595,2.359),w.p(x,.595,2.385),.084)


def yellow(walls):
    east,left,side,balcony,inset,right,corner,end,west=walls
    yellow_entry(east)
    yellow_front(balcony,inset,right)
    left.masonry([])
    for z in (1.048,4.126):
        left.window(.538,1.916,z,z+.966,(.497,),'Frame')
        for i in range(9):
            x=.56+i*.166
            left.box('Zinc',x-.008,x+.008,.194,.211,z,z+.969)
        for t in (z+.119,z+.841):
            left.box('Steel',.489,1.943,.158,.223,t,t+.019)
    left.box('Steel',1.576,1.839,.069,.211,.358,.753)
    left.box('Alu',1.593,1.821,.21,.219,.377,.733)
    left.panel('Shade',1.623,1.797,.59,.682,.221,left.trim)
    _bar(left,'Zinc',left.p(1.708,.152,.363),left.p(1.708,.152,.108),.024)
    for w in (side,corner,end):
        w.masonry([])
    # Only the near end of the west wall is visible behind number 29.
    west.masonry([])
    west.gable(.05,west.right-.06,8.126,1.116,'Ochre')
    corner.drain(corner.w-.245)


def timber(w,a,b,top,count):
    # Recessed joints between the long vertical leaves. Every bottom
    # vertex is sampled independently; the frame remains level overhead.
    w.skirt('Earth',a,b,top,.115)
    step=(b-a)/count
    for i in range(count):
        u=a+step*i
        tone='Clay' if i%6!=4 else 'Earth'
        w.skirt(tone,u+.005,u+step-.005,top-.035,.138,w.trim)
        w.skirt('Sand',u+.006,u+.018,top-.051,.142,w.trim)


def stair_guard(w,a,b,h,t):
    def at(x):
        return h+(t-h)*(x-a)/(b-a)
    for z,r in ((.094,.016),(.971,.026)):
        _bar(w,'Frame',w.p(a,.286,h+z),w.p(b,.286,t+z),r)
    n=ceil((b-a)/.132)
    for j in range(n+1):
        x=a+j*(b-a)/n
        p=at(x)
        if j==n:continue
        radius=.017 if j%7==0 else .009
        w.box('Frame',x-radius,x+radius,.286-radius,.286+radius,p,p+.978)
    w.slope('Frame',a,b,.06,.346,h,t,.163)
    w.slope('Alu',a,b,.296,.348,h-.132,t-.132,.019)


def stepped_front(w):
    # A broad wood garage, a dark stair below a continuous white slab.
    # The lower flight is shallow visual relief against the preserved
    # front face. It is not a navigable staircase or a doorway cutout.
    width=w.w
    w.skirt('Shade',0,width,3.046,.064)
    w.post(.017,.299,3.211,.164,'Frame')
    w.post(6.342,6.685,3.211,.164,'Frame')
    timber(w,.322,6.299,2.709,41)
    for x in (2.317,4.308):
        w.skirt('Earth',x-.014,x+.014,2.711,.149,w.trim)
    w.box('Obsidian',.305,6.312,.08,.19,2.702,2.827)
    w.box('Frame',.021,6.712,.073,.237,2.824,3.117)
    w.skirt('Obsidian',6.707,width-.045,2.878,.079)
    a,b=6.82,width-.194
    w.skirt('Steel',a,b,-.146,.346,w.trim)
    for j in range(16):
        l,r=a+.037*j,b-.037*j
        z=-.146+.151*j
        d=.338-.014*j
        w.box('Graphite',l,r,.081,d,z,z+.146)
        w.box('Zinc',l-.026,r+.026,d-.03,d+.023,z+.136,z+.151)
    w.post(width-.137,width-.009,3.031,.164,'Frame')
    # A stepped elevation represented within the official 11 m shell.
    # No change to the upper floor plan is inferred from the floor area.
    w.box('Frame',-.025,width+.026,.028,.259,2.942,3.289)
    w.box('PearlWhite',0,6.657,.048,.138,3.29,6.003)
    w.box('Frame',0,6.698,.115,.355,5.951,6.117)
    w.panel('WhiteBrick',6.657,width,3.29,6.003,.085)
    w.panel('Alu',0,width,6.013,10.936,.044)
    w.panel('Frame',0,4.816,6.023,9.757,.065)
    # High landing at the left, white pickets descending to the right.
    stair_guard(w,.067,3.417,8.602,8.602)
    stair_guard(w,3.417,9.412,8.602,6.114)
    stair_guard(w,9.412,width,6.114,6.114)
    for i in range(21):
        x=3.417+i*5.995/21
        y=x+5.995/21
        z=8.602-(i+1)*2.488/21
        w.box('PearlWhite',x,y,.111,.309,z-.192,z-.033)
    # Dark green folded fascia and raised standing seams over the left
    # terrace; geometry terminates below the retained roof level.
    a,b=-.113,4.962
    for d,e,t,m in ((.021,1.129,.167,'Green'),(1.102,1.147,.065,'Teal')):
        w.slope(m,a,b,d,e,10.893,9.861,t)
    for j in range(13):
        x=a+.085+j*.403
        z=10.893-(x-a)*1.032/(b-a)
        w.box('Teal',x,x+.021,.054,1.135,z-.025,z+.026)


def perforated_band(w):
    # The pale blocks over the corner have two square rows and one row
    # with semicircular apertures. The repeat count is a visual fit.
    size=(w.w-.218)/19
    start=4.199
    w.panel('Concrete',.098,w.w-.098,start-.014,start+3*size+.013,.107)
    for i in range(19):
        x=.109+(i+.5)*size
        for j in range(2):
            small_block(w,x,start+(j+.5)*size,size-.012)
        z=start+2*size
        w.panel('Blind',x-size/2+.006,x+size/2-.006,z+.006,z+size-.006,.129,w.glass)
        r=size*.334
        def arc(n,radius,d):
            return w.p(x+radius*cos(n*pi/12),d,z+.083+radius*sin(n*pi/12))
        w.trim('Steel',[w.p(x,.136,z+.083)]+[arc(n,r,.136) for n in range(13)],
               [(0,n+1,n+2) for n in range(12)])
        w.trim('Alu',[arc(n,radius,.14) for n in range(13) for radius in (r,r+.013)],
               [(n,n+1,n+3,n+2) for n in range(0,24,2)])


def white(walls):
    main,side,*curve,end=walls
    stepped_front(main)
    for w in (side,*curve,end):
        w.skirt('PearlWhite',0,w.w,3.282,.079)
        w.panel('Frame',0,w.w,3.274,6.115,.068)
        w.panel('PearlWhite',0,w.w,6.117,10.937,.044)
        # Preserve the surveyed concave turn, including its short facets.
        w.box('Frame',-.01,w.w+.01,.062,.207,3.147,3.298)
        stair_guard(w,0,w.w,6.114,6.114)
        w.box('Alu',0,w.w,.036,.093,10.882,10.957)
    timber(end,.141,1.524,2.557,9)
    end.box('Brass',1.291,1.332,.135,.19,.516,1.388)
    end.skirt('Smoked',1.596,end.w-.128,2.568,.107,end.glass)
    for x in (.096,1.558,end.w-.093):
        end.post(x-.028,x+.028,2.616,.164,'Graphite')
    end.box('Steel',.069,end.w-.064,.044,.213,2.545,2.609)
    end.box('Zinc',-.117,end.w+.074,.033,.942,2.696,2.782)
    end.box('Alu',-.121,end.w+.081,.931,.961,2.72,2.769)
    perforated_band(end)


# Consecutive original perimeter stations, running east, north, round
# the curved return and down the west wall. No roof or body re-cut.
BACK34 = ((-356.942,730.799),(-358.051,740.398),(-357.283,740.487),
          (-358.267,749.012),(-369.681,747.694),(-369.443,745.535),
          (-370.300,745.329),(-371.348,744.900),(-372.650,744.027),
          (-373.586,742.821),(-374.173,741.614),(-374.412,740.249),
          (-374.373,739.332),(-373.493,739.425),(-373.214,736.774),
          (-374.285,736.661),(-373.078,725.2))


def elevations34(walls,others,component):
    """Studio GAON elevations 45–48. Measurements are drawing fractions.
    The open courtyard and both roof masses require a separate body study.
    """
    from fieldwork import lettering
    for w in others:
        w.skirt('PearlWhite',0,w.w,10.77,.049)
    east,upper,north,west=others[0],others[2],others[3],others[-1]
    assert 9.6<east.w<9.7 and 8.5<upper.w<8.6 and 11.4<north.w<11.6
    # East, drawing 46 and photograph 06. Recesses are represented only
    # by the dark window planes between the retained white piers.
    east.skirt('Smoked',.074,east.w-.074,2.919,.079,east.glass)
    for j in range(6):
        x=.143+(east.w-.286)*j/5
        east.post(x-.065,x+.065,3.201,.195,'Frame')
    east.box('Frame',.005,east.w-.005,.073,.172,2.918,4.992)
    east.box('Alu',.005,east.w-.005,.086,.183,4.972,5.036)
    # The rear wing has two small upright windows and one horizontal
    # opening at each upper level. The ground floor has one long opening.
    upper.window(.586,4.543,1.219,2.849,(.243,.764),'Frame')
    upper.skirt('Shade',5.549,upper.w-.084,3.474,.062)
    upper.skirt('Smoked',6.192,7.952,3.014,.087,upper.glass)
    for z,t in ((4.412,6.239),(7.934,9.264)):
        upper.window(.643,2.889,z+.519,z+1.088,(),'Frame')
        for u in (4.304,6.552):
            upper.window(u,u+.623,z,t,(),'Frame')
    # North, drawing 47. Register height takes precedence over the
    # diagram. Preserve the curved west boundary on its own GIS facets.
    north.skirt('Shade',.047,4.896,3.543,.074)
    for j in range(4):
        a=1.011+j*.822
        north.skirt('Smoked',a,a+.774,2.683,.105,north.glass)
    for z in (4.995,7.922):
        north.window(1.407,2.946,z,z+.938,(.5,),'Frame')
        north.window(3.801,4.455,z,z+1.289,(),'Frame')
    for z,h in ((1.121,1.02),(3.143,1.827),(6.078,1.825)):
        north.window(5.616,6.693,z,z+h,(),'Frame')
    for z in (1.197,4.655,7.953):
        north.window(9.839,north.w-.071,z,z+1.275,(),'Frame')
    # Western garage wall, documented by the south-west oblique photo
    # and the west elevation. Upper volume and roof remain inherited.
    assert 11.5<west.w<11.6
    for x in (1.128,7.343,8.81,10.302):
        z=1.405 if x<3 else .831
        west.window(x-.264,x+.264,z,z+1.747,(),'Frame')
        west.box('Frame',x-.235,x+.235,.121,.166,z+.634,z+.668)
    west.box('Alu',.036,west.w-.036,.051,.139,4.987,5.056)
    # Drawing 45 and photos 02, 03. These two openings are visible
    # above the south terrace screen. Keep the existing stair trajectory.
    front=walls[0]
    front.window(1.169,1.893,6.278,7.177,(),'Frame')
    front.window(3.708,5.934,6.292,7.171,(.324,.707),'Frame')
    # Photo 11 shows a number below a wood nameplate. The script on
    # the plaque is not transcribed. The shops database is not a sign.
    front.box('Obsidian',6.306,6.726,.168,.23,.124,2.83)
    front.box('Bark',6.349,6.683,.231,.254,1.596,1.927)
    lettering(component('Sign'),lambda u,d,z:front.p(u,-d,z),'34','Alu',
              6.516,1.393,.241,.181,.111)


def build(obj,component,h,batches):
    key=obj.name
    assert obj['floors']==3 and abs(h-HEIGHT[key])<.001
    grade=Pavement(obj)
    stations=RUNS[key]
    walls=[Front(obj,component,grade,edge) for edge in zip(stations,stations[1:])]
    if key==HOUSE:
        walls[-1].right=walls[-1].w*2/3
    others = ([Front(obj,component,grade,edge) for edge in zip(BACK34,BACK34[1:])]
              if key==WHITE else [])
    clear_front(key,batches,walls+others)
    if key==HOUSE:
        yellow(walls)
    else:
        white(walls)
        elevations34(walls,others,component)
    obj['profile']='gail1_yellow_house' if key==HOUSE else 'gail1_white_terrace'
    obj['street_walls']=len(walls)+len(others)
    obj['front_grade_estimate']=True
