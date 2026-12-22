"""T Station at Gwacheon-daero 157. ENU metres, NE shop and SE roadside.

The GIS shop has a short return between the two service fronts. Keep the
recess at ground level and extend only the upper fascia over the left bay.
The workshop is visual relief against the closed, registered structure.
"""
from math import ceil, cos, hypot, pi, sin

from frontage_grade import Pavement
from gail_houses import Front
from solheim import _bar
from two_lanes import lettering_on

KEY = 'B_3113'
KEYS = (KEY,)
KEEP = ('B_3113_Sign_Alu', 'B_3113_Sign_Brass',
        'B_3113_Detail_Obsidian', 'B_3113_Detail_Ochre')
# Each endpoint is a ground corner, even where the existing ridge reindexed
# vertices. The unmapped rear and the far end of the northwest side stay as is.
RUNS = {KEY: ((133.81,411.995), (142.864,423.268), (144.302,423.045),
              (144.765,423.536), (145.087,424.095), (144.977,424.811),
              (144.623,425.32), (142.206,427.477), (142.91,428.993),
              (137.239,432.713), (134.237,428.75), (126.192,418.184))}
RAMPS = (4.034,5.632)
STACKS = ((2.457,.44,5), (3.089,.427,6), (7.182,.288,5), (7.281,-.404,4))


def obstacles():
    """Only ground-level projections. The canopy is overhead."""
    a,b = RUNS[KEY][8:10]
    dx,dy = b[0]-a[0],b[1]-a[1]
    width = hypot(dx,dy)
    def point(x,d):
        return [round(a[0]+(dx*x+dy*d)/width,5),round(a[1]+(dy*x-dx*d)/width,5)]
    rings = [[point(x+u,d) for u,d in ((-.254,.071),(.254,.071),(.254,1.806),(-.254,1.806))]
             for x in RAMPS]
    for x,d,_ in STACKS:
        rings.append([point(x+.313*cos(i*pi/8),d+.313*sin(i*pi/8)) for i in range(16)])
    return rings


class Shop(Front):
    def __init__(self,obj,component,grade,edge):
        super().__init__(obj,component,grade,edge)
        # Keep the two original Detail slots independent from the new trim.
        trim = component('Trim')
        detail = self.trim
        def add(mat,points,faces=None):
            target = trim if mat in ('Obsidian','Ochre') else detail
            target(mat,points,faces)
        self.trim = add
        self.component = component
        self.stop = self.w

    def label(self,title,x,z,d,width,height):
        lettering_on(self,self.component,title,x,z,d,width,height,'Frame')

    def badge(self,x,z,d,r):
        for depth,radius,mat in ((d,r,'Ochre'),(d+.009,.77*r,'Obsidian')):
            pts=[self.p(x+radius*cos(i*pi/16),depth,z+radius*sin(i*pi/16)) for i in range(32)]
            self.trim(mat,pts,[(0,i,i+1) for i in range(1,31)])
        self.label('T',x,z,d+.014,r*.935,r*.994)

    def vertical_panels(self,l,r,base,top,d):
        self.panel('Alu',l,r,base,top,d)
        n = max(1,round((r-l)/.089))
        for i in range(n):
            x = l+(i+.5)*(r-l)/n
            self.panel('Zinc',x-.012,x+.003,base,top,d+.006,self.trim)
            self.panel('Concrete',x+.003,x+.014,base,top,d+.011,self.trim)

    def bay(self,l,r,t):
        self.skirt('Obsidian',l,r,t,.042)
        self.skirt('Shade',l+.083,r-.081,t-.387,.064)
        # Backlit workshop panels and the dark ceiling beam.
        for i in range(4):
            a = l+.125+i*(r-l-.25)/4
            self.panel('Graphite',a,a+(r-l-.25)/4-.018,1.024,t-.683,.082)
        self.box('Steel',l,r,.014,.264,t-.18,t+.011)
        self.box('Alu',l,r,.237,.276,t-.161,t-.127)
        self.box('Concrete',l,r,.068,.233,t-.35,t-.19)
        for x in (l+(r-l)*.28,l+(r-l)*.711):
            self.trim('Light',[self.p(x+.059*cos(i*pi/8),.155+.059*sin(i*pi/8),t-.352)
                               for i in range(16)])

    def post(self,x,t,d):
        self.pier('Concrete',x-.128,x+.128,t,d)
        for u in (x-.125,x+.098):
            self.pier('Alu',u,u+.027,t,d+.053)
        for z in (.843,2.754,3.421):
            if z<t:
                self.box('Zinc',x-.095,x+.095,d-.023,d+.011,z,z+.018)

    def ceiling(self,mat='Alu'):
        for (a,z),(b,t) in zip(self.top,self.top[1:]):
            b=min(b,self.stop)
            if b-a<.001:continue
            t=self.height(b)
            self.skin(mat,[self.p(x,.037,h) for x,h in
                           ((a,4.221),(b,4.221),(b,t-.06),(a,z-.06))])
            self.slope('Zinc',a,b,.029,.213,z-.028,t-.028,.089)


def clear_walls(batches,walls):
    for k,(pts,faces) in list(batches.items()):
        if k[0]!=KEY or k[1] not in ('Facade','Trim','Glazing','Entry'):
            continue
        masks = [{i for i,(x,y,z) in enumerate(pts) for s,d in (w.local(x,y),)
                  if -.152<s<w.stop+.152 and .001<d<.623 and (n!=0 or z>3.46)}
                 for n,w in enumerate(walls)]
        kept=[f for f in faces if not any(mask.issuperset(f) for mask in masks)]
        if len(kept)==len(faces):continue
        if not kept:
            del batches[k]
            continue
        ids=sorted({i for f in kept for i in f})
        order={old:i for i,old in enumerate(ids)}
        batches[k]=([pts[i] for i in ids],[tuple(order[v] for v in face) for face in kept])


def gable(w):
    # The gable trim is independent of the existing (estimated) roof. Five
    # panes meet under the peak, with four mullions and a horizontal sill.
    left,right = -3.447,w.w
    # Close the thin side reveal over the inset left opening without
    # stretching its ground-level wall or replacing the original roof.
    w.trim('Alu',[w.p(left,d,z) for d,z in
                  ((-2.132,4.238),(.213,4.238),(.213,8.818),(-2.132,8.818))])
    w.box('Steel',left-.027,left+.037,-2.135,.235,8.769,8.883)
    w.box('Zinc',left,0,-2.081,.192,4.217,4.29)
    w.box('Graphite',left,right,.051,.198,4.281,4.616)
    # 1211805556 shows broad folded panels either side of the glazing.
    # The fine corrugations are concentrated behind the raised sign.
    w.panel('Zinc',left,right,7.135,8.795,.214)
    peak=1.778
    for a,b,z,t in ((left,peak,8.823,10.783),(peak,right,10.783,8.845)):
        w.skin('Zinc',[w.p(x,.214,h) for x,h in ((a,8.795),(b,8.795),(b,t),(a,z))])
        n=6
        for i in range(n):
            x,y=a+i*(b-a)/n+.009,a+(i+1)*(b-a)/n-.009
            w.skin('Graphite',[w.p(u,.226,h) for u,h in
                               ((x,7.156),(y,7.156),(y,z+(t-z)*(y-a)/(b-a)),
                                (x,z+(t-z)*(x-a)/(b-a)))])
        w.slope('Zinc',a,b,.026,.311,z,t,.124)
        w.slope('Alu',a,b,.276,.337,z-.016,t-.016,.039)
        w.slope('Steel',a,b,.296,.351,z-.108,t-.108,.048)
        w.slope('Zinc',a,b,.229,.316,z-.163,t-.163,.044)
    for i in range(41):
        x=1.694+i*.099
        w.box('Steel',x,x+.021,.222,.248,7.174,8.131)
    cuts = [(-1.411,8.478),(-.536,8.876),(.569,9.379),
            (peak,9.927),(3.189,9.363),(4.534,8.824)]
    sill = 8.212
    for i,((a,z),(b,t)) in enumerate(zip(cuts,cuts[1:])):
        w.glass(('Pane0','Pane1','Smoked','Pane1','Pane3')[i],
                [w.p(x,.287,h) for x,h in ((a,sill),(b,sill),(b,t),(a,z))])
        w.slope('Graphite',a,b,.211,.352,z+.027,t+.027,.061)
    for x,z in cuts:
        w.box('Steel',x-.019,x+.019,.221,.341,sill-.034,z+.012)
    w.box('Graphite',cuts[0][0]-.03,cuts[-1][0]+.03,.223,.361,sill-.056,sill+.014)
    # Existing aluminium raised lettering is centred at x=3.391. Leave its
    # original geometry in place and add only the rail and separate round T.
    w.box('Graphite',1.718,5.848,.245,.453,7.641,7.763)
    w.badge(5.429,7.73,.493,.318)


def tyre_graphic(w,x,z,r,d):
    # Geometric wheel silhouettes only, no raster photographs or car emblems.
    for radius,depth,mat in ((r,d,'Stone'),(.78*r,d+.009,'Steel'),(.61*r,d+.018,'Alu'),(.51*r,d+.024,'Graphite')):
        vs=[w.p(x+.73*radius*cos(i*pi/16),depth,z+radius*sin(i*pi/16)) for i in range(32)]
        w.trim(mat,vs,[(0,i,i+1) for i in range(1,31)])
    for i in range(7):
        a=2*pi*i/7
        w.trim('Alu',[w.p(x+.732*s*cos(u),d+.028,z+s*sin(u)) for s,u in
                      ((0,a),(.558*r,a-.107),(.558*r,a+.107))])


def header(w):
    # Extend the existing black case above the set-back opening, without
    # editing either retained sign. The lower line is from the summer photos.
    w.box('Obsidian',-3.447,-.002,.173,.489,4.6,7.16)
    w.label('수입·국산차 타이어/경정비 서비스 제공',2.924,5.396,.509,5.012,.218)
    w.label('과천청사점',5.574,4.963,.508,1.182,.189)
    w.label('T Station',5.846,6.829,.508,.994,.127)
    w.badge(6.526,6.83,.513,.111)
    tyre_graphic(w,-2.191,5.466,.658,.512)
    for a,b,z,t,m in ((-3.427,-2.486,6.213,6.592,'Crimson'),(-2.486,-1.27,6.592,6.732,'Clay'),
                      (-1.27,-.432,6.732,6.358,'Zinc'),(-3.413,-2.886,5.906,6.055,'Alu')):
        w.slope(m,a,b,.494,.518,z,t,.071)
    # The awning runs over the full opening. Keep the old ochre strip and
    # build a separate extension, soffit brackets and alternating valance.
    w.box('Ochre',-3.449,-.004,.13,1.256,4.348,4.546)
    w.box('Zinc',-3.468,w.w+.051,1.238,1.293,4.529,4.59)
    w.box('Frame',-3.471,w.w+.056,1.269,1.305,4.533,4.551)
    # Centre cover over the old valance, and the two angled end brackets.
    # Retained Detail_Ochre stays intact below the separate pale cover.
    w.box('Alu',.151,1.806,1.258,1.291,4.331,4.524)
    for x in (-3.389,w.w-.05):
        _bar(w,'Steel',w.p(x,.196,3.689),w.p(x,1.192,4.332),.044)
        _bar(w,'Steel',w.p(x,.196,4.332),w.p(x,1.192,4.332),.038)
        w.box('Zinc',x-.074,x+.074,.097,.236,3.642,4.348)
        _bar(w,'Graphite',w.p(x-.047,1.25,4.47),w.p(x+.047,1.25,4.47),.098)
    for z in (4.604,7.139):
        w.box('Steel',-3.447,w.w,.473,.506,z-.013,z+.017)
    for x in (-3.447,w.w-.026):
        w.box('Zinc',x,x+.026,.196,.519,4.613,7.15)
    for i in range(15):
        x=-3.388+i*(w.w+3.264)/14
        w.box('Alu',x-.024,x+.024,.134,1.193,4.269,4.351)
    for a,b in ((-3.386,-2.556),(-1.814,-.711),(1.813,2.873),(4.487,5.612),(6.434,w.w)):
        w.box('Obsidian',a,b,1.249,1.282,4.337,4.524)
        if b-a>.96:
            w.label('T Station',(a+b)/2-.067,4.428,1.286,.779,.107)
            w.badge(b-.107,4.426,1.288,.06)
    for x in (-.096,1.166):
        w.box('Steel',x-.091,x+.091,1.279,1.369,4.372,4.492)
        w.box('Light',x-.064,x+.064,1.347,1.375,4.401,4.467)


def runway(w,x):
    # The two steel approach plates are graded separately. Grooves and edge
    # folds follow the same floor samples rather than floating above the apron.
    n=16
    def surface(s,d):
        return w.grade(s,d)+.026+.157*min(1.,(1.795-d)/.89)
    for i in range(n):
        d=.083+i*.107
        e=d+.107
        for a,b,mat in ((x-.244,x-.211,'Zinc'),(x-.211,x+.211,'Alu'),(x+.211,x+.244,'Zinc')):
            w.trim(mat,[w.p(u,v,surface(u,v)) for u,v in ((a,e),(b,e),(b,d),(a,d))])
        for u in (x-.244,x+.244):
            pts=[w.p(u,v,w.grade(u,v)-.017) for v in (d,e)]
            pts.extend(w.p(u,v,surface(u,v)) for v in (e,d))
            w.trim('Steel',pts if u<x else pts[::-1])
        if i<10:
            w.trim('Graphite',[w.p(u,v,surface(u,v)+.004)
                               for u,v in ((x-.211,d+.081),(x+.211,d+.081),
                                           (x+.211,d+.066),(x-.211,d+.066))])
    for d in (.083,1.795):
        pts=[w.p(u,d,w.grade(u,d)-.017) for u in (x-.244,x+.244)]
        pts.extend(w.p(u,d,surface(u,d)) for u in (x+.244,x-.244))
        w.trim('Steel',pts if d>1 else pts[::-1])


def stack(w,x,d,count):
    # Stacked tyres lie flat. Recessed beads and circumferential tread
    # channels are visible in the low-angle view of the right-hand post.
    depth = [.31*cos(i*pi/12) for i in range(24)]
    z = min(w.grade(x+dx,d+.31*sin(i*pi/12)) for i,dx in enumerate(depth))-.004
    profile = ((.177,.005),(.271,.003),(.302,.023),(.31,.055),(.31,.077),
               (.302,.083),(.31,.089),(.31,.135),(.302,.141),(.31,.149),
               (.31,.17),(.297,.195),(.27,.207),(.175,.207))
    for n in range(count):
        h=z+.208*n
        for j,((r,b),(s,t)) in enumerate(zip(profile,profile[1:]+profile[:1])):
            vs=[w.p(x+radius*cos(i*pi/12),d+radius*sin(i*pi/12),h+v)
                for i in range(24) for radius,v in ((r,b),(s,t))]
            w.trim('Stone' if j in (1,4,7,11) else 'Obsidian',vs,
                   [(i,i+1,(i+3)%48,(i+2)%48) for i in range(0,48,2)])
        if n%2==0:
            w.panel('Ivory',x-.043,x+.043,h+.063,h+.173,d+.314,w.trim)


def workshop(w,left,turn):
    left.bay(0,left.w,3.916)
    left.post(.133,3.913,.315)
    left.post(left.w-.127,3.913,.315)
    left.skirt('Concrete',.161,.378,2.692,.268,left.trim)
    # Left operating-hours plate, omitting time-sensitive hours.
    left.box('Steel',-.077,.352,.36,.399,.879,1.508)
    left.box('Frame',-.077,.352,.391,.422,1.279,1.489)
    left.box('Ochre',-.077,.352,.401,.424,1.489,1.513)
    for i in range(3):
        left.panel('Alu',-.013,.282,.945+i*.082,.956+i*.082,.409,left.trim)
    # Steel frame around the left lift and narrow return at the bay junction.
    turn.bay(.031,turn.w-.019,3.921)
    for x in (.638,left.w-.295):
        left.pier('Graphite',x-.075,x+.075,3.473,.421)
        left.box('Steel',x-.127,x+.127,.103,.449,.019,.201)
        left.box('Alu',x-.046,x+.046,.412,.436,1.109,1.663)
    left.box('Steel',.554,left.w-.211,.218,.441,3.411,3.502)
    w.bay(0,w.w,3.926)
    w.post(.154,3.924,.244)
    w.post(w.w-.194,3.924,.284)
    w.box('Graphite',-3.452,-.009,-2.09,.266,3.923,4.244)
    w.box('Steel',-3.455,w.w+.004,.035,.323,3.925,4.263)
    w.vertical_panels(-3.448,w.w,3.962,4.284,.325)
    for i in range(12):
        x=-3.313+i*.906
        w.box('Alu',x-.021,x+.021,-1.936 if x<0 else .073,.196,3.852,3.927)
    # Inner service door, black steel portal and the two approach lanes.
    w.skirt('Zinc',5.109,6.326,2.332,.112,w.trim)
    for x in (5.104,5.699,6.31):
        w.pier('Steel',x-.023,x+.023,2.33,.158)
    w.box('Clay',4.538,6.46,.078,.161,2.291,2.946)
    w.label('T Station',5.448,2.625,.178,1.162,.18)
    for x in RAMPS:runway(w,x)
    for x,d,count in STACKS:stack(w,x,d,count)
    # Confirmed address plate. Preserve only the large, legible lines.
    x=w.w-.194
    w.box('Graphite',x-.184,x+.184,.329,.379,.83,1.451)
    w.label('157',x,1.295,.385,.268,.128)
    w.panel('Alu',x-.136,x+.136,1.134,1.14,.388,w.trim)
    w.label('과천대로',x,1.066,.389,.228,.056)
    # White rainwater leader and its two elbows behind the address plate.
    u=w.w+.015
    pts=[w.p(u,d,z) for d,z in ((.898,4.351),(.898,4.126),(.315,3.694),
                                 (.315,w.grade(u,.315)+.145))]
    for a,b in zip(pts,pts[1:]):
        _bar(w,'Frame',a,b,.041)
    for h in (.435,2.213,3.528):
        w.box('Alu',u-.066,u+.066,.138,.369,h,h+.033)


def northwest(near,far):
    # The taut screen drops away from the side wall below the metal gutter.
    for w in (near,far):
        w.ceiling('PearlWhite')
        w.skirt('Shade',.015,w.stop-.008,4.242,.053)
        w.box('Concrete',.003,w.stop-.004,.042,.881,4.144,4.223)
        w.box('Alu',0,w.stop,.842,.898,4.184,4.308)
        w.box('Zinc',0,w.stop,.043,.157,3.782,3.908)
        w.skirt('Concrete',.014,w.stop-.019,1.057,.096)
        w.panel('Graphite',.02,w.stop-.021,1.057,3.836,.082)
    near.window(.587,near.w-.392,5.129,7.491,3,'Graphite','Smoked')
    far.window(3.088,5.371,5.393,6.366,2,'Steel','Pane3')
    # The large white triangle by the tyre stacks is a folded screen,
    # not another wall in the cadastral footprint.
    for w in (near,far):
        width=near.w if w==near else 1.307
        n=ceil(width/1.148)
        for j in range(n):
            a,b=width*j/n,width*(j+1)/n
            w.trim('PearlWhite',[w.p(x,d,z)for x,d,z in ((a,.629,1.054),(b,.629,1.054),
                                                          (b,.109,3.56),(a,.109,3.56))])
            w.trim('Alu',[w.p(x,d,z)for x,d,z in ((a,.635,1.054),(a+.026,.635,1.054),
                                                   (a+.026,.117,3.56),(a,.117,3.56))])
        w.box('Alu',0,width,.568,.673,1.023,1.083)
    near.trim('Frame',[near.p(0,.11,1.039),near.p(0,.629,1.039),near.p(0,.109,3.556)])
    for x in (.292,near.w-.414):
        near.box('Frame',x-.032,x+.032,.127,.184,3.778,4.246)
        near.box('Graphite',x-.084,x+.084,.199,.317,7.946,8.06)


def roadside(w):
    # The foreground blocks a reliable reading of the lower workshop and
    # the left side of this advertisement. Do not duplicate the NE text.
    w.ceiling('PearlWhite')
    w.box('Obsidian',1.102,w.w-.496,.071,.153,5.107,7.003)
    # 1211729322: the conspicuous silver wheel is to the right of a
    # cluster of dark treads. A row of six identical hubs is not visible.
    centre=1.102+(w.w-1.598)*.57
    for i in range(3):
        x=centre-2.638+i*.816
        w.box('Stone',x-.366,x+.366,.154,.176,5.358,6.567)
        for j in range(3):
            s=x-.221+j*.205
            w.box('Graphite',s,s+.035,.176,.185,5.362,6.554)
    tyre_graphic(w,centre,6.028,.746,.196)
    for z in (5.08,7.012):
        w.box('Alu',1.048,w.w-.451,.07,.199,z,z+.045)
    for x in (1.067,w.w-.494):
        w.box('Zinc',x,x+.038,.063,.206,5.088,7.019)
    # Broken pale/orange horizontal band below the billboard. No lettering
    # or relief on the screened lower storey across Gwacheon-daero.
    w.box('Zinc',1.094,w.w-.488,.034,.243,4.416,4.836)
    w.box('Alu',1.11,w.w-.503,.241,.281,4.484,4.818)
    w.box('Ochre',centre-2.33,centre+1.931,.276,.294,4.491,4.809)


def build(obj,component,h,batches):
    assert obj.name==KEY and obj['floors']==2 and abs(h-11.08)<.001
    assert all(tuple(name.rsplit('_',2)) in batches for name in KEEP)
    grade=Pavement(obj)
    walls=[Shop(obj,component,grade,edge) for edge in zip(RUNS[KEY],RUNS[KEY][1:])]
    main,near,far=walls[8:]
    far.stop=6.275
    clear_walls(batches,walls)
    roadside(walls[0])
    for w in walls[1:6]:
        w.skirt('Alu',0,w.w,4.235,.048)
        w.ceiling()
    for w in walls[6:9]:w.ceiling()
    gable(main)
    header(main)
    workshop(main,walls[6],walls[7])
    northwest(near,far)
    obj['profile']='daero157_workshop'
    obj['street_walls']=len(walls)
    obj['front_grade_estimate']=True
