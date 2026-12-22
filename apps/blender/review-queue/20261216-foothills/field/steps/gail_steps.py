"""Gail-ro 22 and 23. Surveyed wall chains in district ENU metres.

The elevation studies keep the existing roof, plinth, body, unaffected faces and
registered height intact. All relief and fenestration depths are estimates.
"""
from math import ceil

from frontage_grade import Pavement
from gail_houses import Front, remove_old

BRICK, STEPS = KEYS = ('B_459','B_3969')
HEIGHT = {BRICK:12.4, STEPS:11.8}
CHAIN = {
    BRICK: ((-6.648,503.616),(2.238,492.51),(3.682,493.458),
            (5.846,490.987),(5.279,490.452),(11.936,482.374)),
    STEPS: ((-24.842,481.891),(-32.822,493.565)),
}


def _slab(w,l,r,z,d):
    """White projecting slab with a darker soffit and a thin drip lip."""
    w.box('Concrete',l+.01,r-.01,.06,d-.032,z-.233,z-.199)
    w.box('PearlWhite',l,r,.043,d,z-.205,z-.021)
    w.box('Frame',l-.015,r+.015,d-.051,d+.027,z-.194,z)
    w.box('Alu',l-.019,r+.019,d-.075,d+.041,z-.014,z+.014)


def _black(w,l,r,z,d):
    """Grouped square pickets, axial handrail, returns and small feet."""
    a,b=l+.081,r-.081
    span=b-a
    n=max(1,ceil(span/1.32))
    for i in range(n+1):
        x=a+span*i/n
        w.box('Graphite',x-.065,x+.065,d-.132,d-.016,z,z+.039)
        w.box('Obsidian',x-.025,x+.025,d-.095,d-.046,z+.032,z+1.068)
    for h,t in ((.097,.033),(1.012,.057)):
        w.box('Obsidian',a-.025,b+.025,d-.107,d-.035,z+h,z+h+t)
        for x in (a,b):
            w.box('Obsidian',x-.022,x+.022,.152,d-.071,z+h,z+h+t)
    for i in range(n):
        for j in range(1,9):
            x=a+(i+j/9)*span/n
            _twist(w,x,d-.071,z)
    count=max(2,ceil((d-.22)/.138))
    for x in (a,b):
        for j in range(1,count):
            y=.15+(d-.22)*j/count
            w.box('Obsidian',x-.011,x+.011,y-.009,y+.009,z+.126,z+1.013)


def _white(w,l,r,z,d):
    """Bright horizontal rails fixed along a stepped balcony edge."""
    a,b=l+.064,r-.064
    n=max(1,ceil((b-a)/1.45))
    for i in range(n+1):
        x=a+(b-a)*i/n
        w.box('Alu',x-.052,x+.052,d-.106,d-.014,z,z+.042)
        w.box('Frame',x-.024,x+.024,d-.093,d-.047,z+.039,z+1.035)
    for j in range(5):
        y=z+.139+j*.216
        t=.059 if j==4 else .034
        w.box('Frame',a-.026,b+.026,d-.051,d-.009,y,y+t)
        for x in (a,b):
            w.box('Frame',x-.018,x+.018,.173,d-.048,y,y+t)


def _sash(w,l,r,b,t,n,edge='Graphite',glass='Smoked'):
    """Slider tracks and operable pane in the visible street plane."""
    w.window(l,r,b,t,n,edge,glass,(0,n-1))
    for i in range(n):
        u=l+(r-l)*i/n
        v=l+(r-l)*(i+1)/n
        if i%3==1:
            w.panel('Blind',u+.055,v-.055,t-.349,t-.055,.157,w.glass)
            for j in range(6):
                z=t-.343+.047*j
                w.panel('Alu',u+.055,v-.055,z,z+.008,.165,w.trim)
        w.box('Steel',u+.037,v-.037,.146,.172,b+.03,b+.056)


def _twist(w,x,d,z):
    """Square-section steel baluster with a half turn between end collars."""
    from math import cos,pi,sin
    n=7
    pts=[]
    for j in range(n+1):
        a=pi*j/n
        for u,v in ((-.014,-.007),(.014,-.007),(.014,.007),(-.014,.007)):
            pts.append(w.p(x+u*cos(a)-v*sin(a),d-u*sin(a)-v*cos(a),z+.123+j*.898/n))
    faces=[(i+k,i+(k+1)%4,i+4+(k+1)%4,i+4+k)
           for i in range(0,4*n,4) for k in range(4)]
    w.trim('Obsidian',pts,faces)


def _screen(w,l,r,z,d):
    """Pale reed slats fastened across the balcony rail."""
    w.panel('Sand',l,r,z+.088,z+.938,d+.041,w.trim)
    n=ceil((r-l)/.043)
    for i in range(n):
        x=l+i*(r-l)/n
        mat=('Ivory','Sand','Ivory','Sand','Ivory','Building','Ivory')[i%7]
        w.panel(mat,x,x+(r-l)/n-.005,z+.081,z+.927+(i%3)*.006,d+.053,w.trim)
    for j in range(4):
        y=z+.155+j*.236
        w.panel('Earth',l,r,y,y+.009,d+.06,w.trim)


def _awning(w,component,l,r):
    from fieldwork import lettering
    # A short rose-coloured cover over the shop, with wrapped ends. The
    # historical registry business name is longer than the observed sign.
    z=2.447
    a,b=.088,.832
    for x in (l+.16,(l+r)/2,r-.16):
        w.box('Steel',x-.027,x+.027,a,b-.029,z+.311,z+.359)
    for start in (l,r-.051):
        side=[w.p(start,d,y) for d,y in ((a,z),(b,z),(b,z+.391),(a,z+.775))]
        w.trim('DesianRose',side if start==l else side[::-1])
    w.trim('DesianRose',[w.p(x,y,t) for x,y,t in
        ((l,b,z+.391),(r,b,z+.391),(r,a,z+.775),(l,a,z+.775))])
    w.box('DesianRose',l,r,b-.062,b+.011,z,z+.391)
    w.box('Rose',l,r,b-.019,b+.019,z-.031,z+.017)
    w.box('Brass',l+.024,r-.024,b-.006,b+.015,z+.377,z+.395)
    lettering(component('Sign'),lambda x,y,v:w.p(x,-y,v),'과천정보부동산',
              'Yellow',(l+r)/2,z+.198,b+.036,min(r-l-.52,3.947),.295)


def _left(w,component):
    w.skirt('Brick',0,w.w,12.331,.046)
    w.box('PearlWhite',0,w.w,.053,.306,12.11,12.366)
    w.box('Steel',0,w.w,.077,.317,12.33,12.385)
    # Only the street side of the pilotis is known.
    w.skirt('Shade',.09,6.477,3.101,.083)
    for x in (.096,3.088,6.121):
        w.pier('Concrete',x,x+.343,3.054,.343)
        w.skirt('Stone',x,x+.343,.255,.353,w.trim)
    w.box('Concrete',.046,6.531,.061,.387,2.967,3.148)
    w.shop(6.792,w.w-.244,2.843,5,2.203,(2,),edge='Graphite')
    _awning(w,component,6.592,w.w-.073)
    for z in (3.641,7.443):
        l,r=3.101,10.758
        _slab(w,l,r,z,.903)
        _black(w,l,r,z,.888)
        _screen(w,l+.175,r-.204,z,.888)
        for x in (3.328,7.147):
            _sash(w,x,x+3.102,z+.131,z+2.705,3,'Alu')
        _sash(w,11.434,13.569,z+.872,z+2.533,2,'Alu','Pane3')
        for x in (3.328,7.147,11.434):
            w.box('Concrete',x-.11,x+(2.244 if x>11 else 3.218),.042,.199,z+2.717,z+2.828)


def _center(w,h):
    w.skirt('Obsidian',0,w.w,h-.092,.087)
    for z,t in ((-.21,2.987),(3.192,6.481),(6.662,9.515),(9.721,h-.228)):
        for j in range(3):
            x=j*w.w/3
            w.panel('Smoked',x+.029,x+w.w/3-.029,z,t,.104,w.glass)
        w.box('Graphite',0,w.w,.06,.213,t-.034,t+.086)
    for j in range(4):
        x=.035+j*(w.w-.07)/3
        w.pier('Obsidian',x-.03,x+.03,h-.114,.183)
    w.box('Graphite',0,w.w,.052,.215,h-.151,h-.021)


def _gable(w,h):
    half=w.w*.5
    eave=10.229
    # A triangular finish on the actual wall. The unverified roof plane
    # behind the return remains at the original height.
    w.panel('Graphite',0,w.w,eave,h-.04,.071)
    w.skin('Brick',[w.p(x,.096,z) for x,z in ((0,eave),(w.w,eave),(half,h-.131))])
    for l,r,z0,z1 in ((0,half,eave,h-.033),(half,w.w,h-.033,eave)):
        w.slope('Frame',l,r,.061,.49,z0,z1,.191)
        w.slope('Zinc',l,r,.127,.517,z0+.026,z1+.026,.045)
    w.box('PearlWhite',0,w.w,.094,.469,eave-.141,eave+.036)
    from math import pi,cos,sin
    def pt(i,r,d):
        return w.p(half+r*cos(i*pi/16),d,11.128+r*sin(i*pi/16))
    ring=[pt(i,r,d) for i in range(32) for r,d in ((.306,.131),(.384,.158))]
    w.trim('Building',ring,[(i,i+1,(i+3)%64,(i+2)%64) for i in range(0,64,2)])
    w.trim('Obsidian',[pt(i,.317,.123) for i in range(32)],
           [(0,i,i+1) for i in range(1,31)])


# Survey chains. In the 3137 approach the left edge of the visible house
# includes the return; it is not the first point of the back wall.
BRICK_BACK = ((22.155,490.865),(15.574,498.850))          # 4 -> 3
GREY_SIDE = ((-32.822,493.565),(-40.654,487.950))         # 4 -> 3
GREY_BACK = ((-40.654,487.950),(-33.265,476.127))         # 3 -> 9
GLASS_AXIS = 8.35
PANEL_AXIS = 9.68


def _recessed(w,x):
    """Two downlights at the underside of the lower projecting slab."""
    from math import pi,cos,sin
    z=3.405-.233
    n=24
    pts=[w.p(x+r*cos(i*2*pi/n),.466+r*sin(i*2*pi/n),z-t)
         for r,t in ((.105,.003),(.084,.014)) for i in range(n)]
    w.trim('Graphite',pts,[(i,(i+1)%n,n+(i+1)%n,n+i)for i in range(n)])
    w.trim('Light',pts[n:],[(0,i,i+1)for i in range(1,n-1)])


def _attic_light(w):
    x=w.w/2
    for mat,half,low,peak,d in (('Frame',.699,10.326,10.713,.179),
                                ('Obsidian',.602,10.357,10.668,.185),
                                ('Pane3',.513,10.38,10.631,.19)):
        fn=w.glass if mat=='Pane3' else w.trim
        fn(mat,[w.p(s,d,z)for s,z in ((x-half,low),(x+half,low),(x,peak))])
    w.box('Alu',x-.717,x+.717,.115,.226,10.303,10.331)


def _rear_brick(w,batches,h):
    # The foliage obscures the lower levels. Remove only the three default
    # third-storey windows on this gable face. Preserve their lower neighbours.
    for key,(pts,faces) in list(batches.items()):
        if key[0]!=BRICK or key[1] not in ('Facade','Trim','Glazing'):continue
        cut={i for i,(x,y,z) in enumerate(pts)if 8.14<z<h-.252
             for s,d in [w.local(x,y)] if .13<s<w.w-.13 and .025<d<.30}
        kept=[face for face in faces if not cut.issuperset(face)]
        if len(kept)==len(faces):continue
        if not kept:
            del batches[key]
            continue
        ids=sorted({i for face in kept for i in face})
        remap={i:j for j,i in enumerate(ids)}
        batches[key]=([pts[i] for i in ids],[tuple(remap[i]for i in face)for face in kept])
    w.skirt('Brick',0,w.w,h-.057,.044)
    _gable(w,h)
    # Black single light with a recessed reveal and a square drip.
    w.window(4.16,5.273,8.326,9.816,1,'Obsidian','Smoked')
    w.box('Graphite',4.048,5.39,.098,.252,8.198,8.259)
    # Vertical pipe and clips. Position and diameter are estimated.
    x=w.w-.318
    w.box('Obsidian',x-.052,x+.052,.092,.215,w.grade(x,.156)-.022,10.182)
    for z in (.518,2.647,4.776,6.905,9.034):
        w.box('Graphite',x-.071,x+.071,.028,.232,z,z+.043)


def _jointed(w,l,r,b,t,cols,rows):
    w.panel('Concrete',l,r,b,t,.056)
    for i in range(1,cols):
        s=l+(r-l)*i/cols
        w.panel('Zinc',s-.007,s+.007,b,t,.068,w.trim)
    for j in range(1,rows):
        z=b+(t-b)*j/rows
        w.panel('Zinc',l,r,z-.008,z+.008,.069,w.trim)


def _pilotis(w):
    # Two visible columns bound the opening. No interior parking layout,
    # temporary tent, door or traversable passage follows from the photo.
    w.skirt('Shade',.018,w.w-.018,2.663,.071)
    w.box('Graphite',.056,w.w-.056,.067,.237,2.49,2.672)
    for x in (.117,w.w-.528):
        w.pier('Concrete',x,x+.411,2.713,.25)
        w.skirt('Stone',x+.002,x+.409,.199,.254,w.trim)
        w.box('Alu',x-.006,x+.417,.196,.269,2.578,2.692)
    w.box('Concrete',0,w.w,.026,.339,2.673,2.884)
    w.box('Frame',0,w.w,.298,.358,2.842,2.938)


def _return(w,h):
    _pilotis(w)
    _jointed(w,0,w.w,2.89,h-.118,8,14)
    w.window(.493,1.712,3.919,5.119,1,'Frame','Pane3')
    l,r=2.279,7.113
    _slab(w,l-.15,r+.15,3.111,.592)
    w.window(l,r,3.241,5.368,3,'Frame','Pane1')
    for x in (l,(l+r)*.5,r):
        w.box('Frame',x-.026,x+.026,.491,.554,3.114,4.084)
    for j in range(4):
        z=3.28+j*.25
        w.box('Frame',l-.04,r+.04,.531,.574,z,z+.044)
        for x in (l,r):
            w.box('Frame',x-.019,x+.019,.172,.547,z,z+.044)
    w.window(7.61,w.w-.375,4.141,5.037,2,'Frame','Pane3')
    for z,d,l,r,n in ((5.985,.764,.205,w.w-.222,7),(8.868,.526,.865,w.w-.536,6)):
        _slab(w,l,r,z,d)
        w.window(l+.129,r-.129,z+.194,z+2.297,n,'Frame','Pane2')
        _white(w,l,r,z,d-.018)
        w.box('Frame',l-.016,r+.016,.084,d-.042,z+2.359,z+2.481)
    w.box('Frame',0,w.w,.074,.358,h-.236,h-.054)
    w.box('Alu',0,w.w,.341,.401,h-.092,h-.041)


def _top_panel(w,h):
    # A single slanted panel over the existing flat roof. The box and the
    # panel are separate from the title-height body and the original roof.
    x=PANEL_AXIS
    w.box('Concrete',x-1.726,x+1.726,-1.644,-.314,h+.038,h+.338)
    w.box('Frame',x-1.767,x+1.767,-1.69,-.276,h+.326,h+.379)
    a,b=x-2,x+2
    high,low=h+1.397,h+.641
    def top(s):return high+(low-high)*(s-a)/(b-a)
    for s in (x-1.465,x+1.465):
        for d in (-1.526,-.426):
            w.box('Steel',s-.042,s+.042,d-.046,d+.046,h+.369,top(s)-.051)
    w.slope('Graphite',a,b,-1.84,-.16,high,low,.107)
    w.slope('Pane3',a+.043,b-.043,-1.8,-.2,top(a+.043)+.013,top(b-.043)+.013,.016)
    for d in (-1.843,-.204):
        w.slope('Alu',a,b,d,d+.046,high+.022,low+.022,.106)
    for s in (a,b-.042):
        w.slope('Alu',s,s+.042,-1.848,-.152,top(s)+.024,top(s+.042)+.024,.104)


def _rear_grey(w,h):
    left,right=GLASS_AXIS-.735,GLASS_AXIS+.735
    w.skirt('Concrete',0,w.w,h-.087,.041)
    _jointed(w,0,left,.111,h-.249,7,17)
    _jointed(w,right,w.w,.111,h-.249,4,17)
    # Upper setback is represented by ledges of different depths and a
    # shadow band. The title areas do not locate the interior floor edges.
    w.box('Zinc',0,left,.073,.379,8.585,8.813)
    w.box('Frame',0,left,.329,.419,8.738,8.874)
    w.box('Frame',0,w.w,.06,.421,h-.232,h-.052)
    w.box('Alu',0,w.w,.403,.441,h-.094,h-.04)
    w.skirt('Shade',left,right,h-.257,.121)
    for x in (left,right):
        w.pier('Frame',x-.056,x+.056,h-.191,.207)
    for i in range(4):
        z=i*h/4
        w.panel('Teal',left+.05,right-.05,z+.091,z+2.788,.167,w.glass)
        w.box('Alu',left+.036,right-.036,.135,.199,z+1.44,z+1.485)
        w.box('Frame',left-.061,right+.061,.114,.242,z+2.773,z+2.911)
    for z,d,r in ((5.985,.725,w.w-.196),(8.868,.529,w.w-.553)):
        l=right+.257
        _slab(w,l,r,z,d)
        w.window(l+.084,r-.084,z+.194,z+2.297,3,'Frame','Pane2')
        _white(w,l,r,z,d-.018)
    for z in (1.516,4.362):
        for x in (1.232,4.618):
            w.window(x,x+.931,z,z+.683,1,'Alu','Smoked')
        x=3.018
        w.box('Steel',x,x+.651,.059,.135,z+.079,z+.547)
        for j in range(6):
            y=z+.102+j*.067
            w.box('Alu',x+.019,x+.632,.121,.174,y,y+.024)
    _top_panel(w,h)


def _right(w,h):
    w.skirt('Brick',0,w.w,h-.056,.045)
    _gable(w,h)
    _attic_light(w)
    for x in (w.w*.332,w.w*.668):_recessed(w,x)
    for z in (3.405,6.777):
        l,r=1.227,w.w-1.224
        _slab(w,l,r,z,.829)
        _black(w,l,r,z,.809)
        w.box('Earth',l+.045,r-.045,.695,.782,z+1.065,z+1.084)
        _sash(w,l+.217,r-.215,z+.147,z+2.566,3,'Frame','Pane3')
    # Follow the varying paving only at the base. The tread and the three
    # panels above it share a single level and do not create a through path.
    l,r=1.421,w.w-1.449
    z=-.201
    w.pier('Building',l-.098,r+.098,z,.487)
    w.box('PearlWhite',l-.145,r+.145,.048,.511,z+.009,z+.061)
    w.box('Alu',l-.105,r+.096,.487,.521,z+.013,z+.036)
    _sash(w,l,r,z+.152,2.739,3,'Steel','Smoked')
    for x in (l+(r-l)/3+.096,r-(r-l)/3-.096):
        for t in (.847,1.368):
            w.box('Steel',x-.022,x+.022,.151,.246,t,t+.028)
        w.box('Alu',x-.016,x+.016,.222,.258,.825,1.423)


def brick(faces,component,h):
    left,return_l,center,return_r,right=faces
    _left(left,component)
    _center(center,h)
    _right(right,h)
    for w in (return_l,return_r):
        w.skirt('Brick',0,w.w,h-.063,.056)
        w.box('PearlWhite',0,w.w,.058,.163,h-.215,h-.024)


def steps(w,h):
    # The open lower frontage is observed. The tent hides the details.
    _pilotis(w)
    w.skirt('Concrete',0,w.w,h-.043,.05)
    for i in range(1,12):
        x=i*w.w/12
        w.panel('Zinc',x-.009,x+.009,h/4,h-.055,.061,w.trim)
    for i in range(14):
        z=h/4+i*.632
        w.panel('Zinc',0,w.w,z,z+.015,.062,w.trim)
    for i in range(3):
        x=(i+.5)*w.w/3
        _sash(w,x-.863,x+.863,3.563,5.299,2,'Frame','Pane3')
    for n,l,r,z,d in ((10,.225,w.w-.236,5.985,.874),(8,1.219,w.w-1.433,8.868,.631)):
        _slab(w,l,r,z,d)
        _sash(w,l+.169,r-.169,z+.194,z+2.297,n,'Frame','Pane2')
        _white(w,l,r,z,d-.018)
        w.box('Building',l,r,.095,d-.084,z+2.361,z+2.53)
        w.box('Frame',l-.027,r+.027,.129,d-.061,z+2.486,z+2.578)
    # Only the short upper rail is on the front wall.
    w.box('Graphite',0,w.w,.042,.198,h-.127,h-.049)
    _white(w,.087,1.125,h-1.121,.451)


def build(obj,component,h,batches):
    key=obj.name
    assert key in KEYS and abs(HEIGHT[key]-h)<.001
    assert obj['floors']==(3 if key==BRICK else 4)
    ground=Pavement(obj)
    chain=CHAIN[key]
    faces=[Front(obj,component,ground,edge) for edge in zip(chain,chain[1:])]
    # Clear all the overlapping legacy rail panels before adding the new
    # faces at a recessed corner. The original roof and parapet stay intact.
    trim=(key,'Trim','Frame')
    parapet=batches.pop(trim,None)
    if key==STEPS:
        flank=Front(obj,component,ground,GREY_SIDE)
        back=Front(obj,component,ground,GREY_BACK)
        remove_old(key,flank,batches)
        remove_old(key,back,batches)
    for w in faces:
        remove_old(key,w,batches)
    if parapet is not None:
        batches[trim]=parapet
    if key==BRICK:
        _rear_brick(Front(obj,component,ground,BRICK_BACK),batches,h)
        brick(faces,component,h)
        obj['profile']='gail22_balconies'
    else:
        steps(faces[0],h)
        _return(flank,h)
        _rear_grey(back,h)
        obj['profile']='gail23_terraces'
    obj['front_grade_estimate']=True
