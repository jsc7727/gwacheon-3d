"""Observed elevations on the east and upper bends of Gail-ro 14.

All figures other than the registered heights and surveyed wall anchors
are photo fits in metres. The stepped fourth floor and ground-floor parking
are elevation studies. They do not cut the cadastral solid or open a route.
"""
from collections import defaultdict
from math import ceil, cos, dist, pi, sin
from types import SimpleNamespace

from frontage_grade import Pavement
from neighbourhood_shops import Front
from street_facade import elevation
import house_studies

VILLA, OFFICE = KEYS = ('B_896', 'B_7847')
HEIGHT = {VILLA: 13.58, OFFICE: 13.45}
BASE = {VILLA: (5,15,13,12,9,8,4,3), OFFICE: (5,7,4,3)}
# The roof bisector can renumber vertices and split long edges. Match
# coordinates, including only the original end points of each run.
ENDS = {VILLA: ((20.856,504.695), (7.368,524.188)),
        OFFICE: ((.534,600.182), (2.499,591.323), (11.816,593.389))}


def recover(obj,component,paving):
    low=[v.co for v in obj.data.vertices if abs(v.co.z)<.001]
    def point(loc):
        def offset(v):
            return dist(loc,(v.x+obj.location.x,v.y+obj.location.y))
        p=min(low,key=offset)
        assert offset(p)<.002,(obj.name,loc)
        return p
    v=[point(loc) for loc in ENDS[obj.name]]
    return [Run(a,b,obj,component,paving) for a,b in zip(v,v[1:])]


def clear_front(key,runs,h,batches):
    """Remove the old observed template. Preserve blind-side details, roof,
    existing foundation and the single building link from the master."""
    template=defaultdict(list)
    def part(layer):
        def collect(mat,verts,faces=None):
            template[key,layer,mat].extend(verts)
        return collect
    for f in runs:
        def frame(x,y,z):
            return f.point(x+f.w*.5,y,z)
        if key==VILLA:
            old=dict(id=key,frontage=dict(type='house',finish='grey',pattern='rail3'))
            elevation(old,part('Facade'),part('Trim'),frame,f.w,4,h,True,True)
        else:
            normal=SimpleNamespace(x=f.s,y=-f.c)
            assert house_studies.facade(key,part,frame,f.w,h,3,normal,None)
    for slot,(verts,faces) in list(batches.items()):
        if slot[0]!=key:continue
        if slot in template:
            # The same panels can have acquired small float32 local offsets.
            matched={i for i,p in enumerate(verts) if any(dist(p,q)<.00045 for q in template[slot])}
        elif slot[1]=='Glazing':
            matched=set()
            for f in runs:
                for i,(x,y,_) in enumerate(verts):
                    u,v=x-f.x,y-f.y
                    if .001<u*f.c+v*f.s<f.w-.001 and .072<u*f.s-v*f.c<.3:
                        matched.add(i)
        else:
            continue
        keep=[face for face in faces if not matched.issuperset(face)]
        if not keep:del batches[slot]
        elif len(keep)!=len(faces):
            ids=sorted({v for face in keep for v in face})
            remap={v:i for i,v in enumerate(ids)}
            batches[slot]=([verts[i] for i in ids],[tuple(remap[j] for j in face) for face in keep])


class Run(Front):
    def arch(self,x,z,r,thick,d,mat,glass=False):
        # Curved heads above the three stair windows and the repeated
        # metal infills are explicit arcs seen along the same wall frame.
        count=18 if glass else 7
        def pt(i,radius):
            return self.point(x+radius*cos(i*pi/count),-d,z+radius*sin(i*pi/count))
        ring=[pt(i,q) for i in range(count+1) for q in (r,r+thick)]
        self.detail(mat,ring,[(i,i+1,i+3,i+2) for i in range(0,count*2,2)])
        if glass:
            self.glass('Smoked',[self.point(x,-(d-.018),z)]+[pt(i,r) for i in range(count+1)],
                       [(0,i+1,i+2) for i in range(count)])
            self.box('Steel',x-.02,x+.02,z,z+r,d-.013,d+.036,True)

    def metal(self,l,r,z,d,curved):
        # A slim, bright rail, independent pickets and fixing plates.
        self.box('Alu',l,r,z+.103,z+.146,d-.024,d+.034)
        self.box('Frame',l,r,z+1.001,z+1.048,d-.029,d+.037)
        self.box('Steel',l,r,z+.977,z+1.001,d-.028,d+.025,True)
        n=ceil((r-l)/(.175 if curved else .143))
        step=(r-l)/n
        for i in range(n+1):
            x=l+i*step
            main=i%7==0 or i==n
            a=.019 if main else .009
            self.box('Alu' if main else 'Frame',x-a,x+a,z+.109,z+1.007,d-a,d+a,True)
            if main:
                self.box('Alu',x-.035,x+.035,z+.044,z+.103,.142,d+.026,True)
            if curved and i<n:
                self.arch(x+.5*step,z+.844,.5*step-.008,.013,d+.014,'Frame')

    def slider(self,l,r,b,t,n,tone,accent='Frame',transom=True):
        self.box('Graphite',l-.069,r+.069,b-.083,t+.073,.072,.128)
        self.box('Alu',l-.101,r+.101,b-.121,b-.052,.102,.289,True)
        for i in range(n):
            a=l+(r-l)*i/n
            c=l+(r-l)*(i+1)/n
            self.sheet(tone if i%2==0 else 'Pane3',a,c,b,t,.142+.009*(i%2))
            if i in (0,n-1):
                self.sheet('Blind',a+.018,c-.018,t-.16,t-.03,.157)
        for i in range(n+1):
            x=l+(r-l)*i/n
            self.box(accent,x-.03,x+.03,b-.047,t+.041,.128,.197)
        for z in (b,t):
            self.box(accent,l-.035,r+.035,z-.031,z+.031,.128,.208)
        if transom and t-b>1.45:
            self.box(accent,l,r,b+.543,b+.583,.142,.184)
            for x in (l+.091,r-.091):
                self.box('Steel',x-.014,x+.014,b+.85,b+1.062,.166,.201,True)

    def pillar(self,x,w,h):
        self.box('Concrete',x-w*.5,x+w*.5,0,h,.037,.331)
        self.foot('Stone',x-w*.5,x+w*.5,.17,.089,.344,follow=True,accent=True)
        self.box('Curb',x-w*.5-.068,x+w*.5+.068,h-.208,h,.041,.41)


def villa(f,h):
    w=f.w
    assert 23.70<w<23.71
    l,r=w*.421,w*.579
    # First floor. The register lists the stair (17.5 m²), not a row
    # of ground-floor apartments. The receding parking court is shaded.
    f.pane('Shade',0,w,0,2.817,.025)
    f.facing('Concrete',.597,2.862,h-.173,1.128)
    f.course('Graphite',h-.181,.139,.238)
    for a,b in ((.228,l-.219),(r+.219,w-.228)):
        for j in range(4):
            x=a+j*(b-a)/3
            f.pillar(x,.405,2.878)
        for j in range(3):
            x=a+(j+.5)*(b-a)/3
            f.box('Light',x-.174,x+.174,2.582,2.604,.175,.309,True)
        f.box('Stone',a-.203,b+.203,2.722,2.889,.046,.393)
    # 1211802016 (255/-12): solid stone sign base, no glazed entrance.
    # Level letters use the local walking surface at the centre of the panel.
    centre=w*.5
    grade=f.floor(centre,.225)
    ledge=grade+1.640
    sill=ledge+.200
    f.box('Concrete',l,r,0,ledge,.041,.223)
    for x in (centre-1.014,centre+1.014):
        f.box('Zinc',x-.006,x+.006,0,ledge-.003,.217,.226,True)
    for height in (.531,1.201):
        z=grade+height
        f.box('Zinc',l+.011,r-.011,z-.006,z+.006,.218,.228,True)
    f.text('빌라트','Brass',centre,grade+1.379,.243,1.121,.242)
    f.text('해오름','Brass',centre,grade+.898,.255,2.143,.496)
    f.box('Concrete',l-.009,r+.009,ledge,sill,.042,.422)
    f.box('Alu',l-.013,r+.013,sill-.027,sill,.408,.436,True)

    # Carry the existing three dark bays down to the top of the stone lip.
    f.pane('Obsidian',l+.053,r-.053,sill,12.717,.137)
    f.box('Graphite',l+.081,r-.081,sill,sill+.039,.138,.211)
    for j in range(3):
        a=l+.141+(r-l-.282)*j/3
        b=l+.141+(r-l-.282)*(j+1)/3
        f.sheet('Smoked' if j%2 else 'Pane3',a+.026,b-.026,sill+.036,3.584,.163)
        for i in range(6):
            z=3.61+i*1.466
            f.sheet('Smoked' if (i+j)%2 else 'Pane3',a+.026,b-.026,z+.027,z+1.434,.163)
            f.box('Graphite',a,b,z-.027,z+.027,.138,.207)
        f.arch((a+b)*.5,12.436,(b-a)*.5-.057,.059,.187,'Alu',True)
        f.box('Graphite',a-.024,a+.024,sill,12.454,.158,.213)
    for x in (l+.08,r-.08):f.box('Steel',x-.05,x+.05,sill,12.747,.148,.272)

    # The photographed two wings differ. No upper dwelling windows are
    # duplicated above the shorter wing. Its shadow band stays in elevation.
    for left,a,b,levels in ((True,.186,l-.19,2),(False,r+.19,w-.186,3)):
        for i in range(levels):
            z=3.031+i*3.322
            for j,(s,t) in enumerate(zip((0.,.381,.611),(.381,.611,1.))):
                mid=a+(b-a)*(s+t)*.5
                half=(t-s)*(b-a)*.43
                if j==1 and i>0:
                    half=.572
                    f.slider(mid-half,mid+half,z+1.054,z+2.117,2,'Pane1')
                    if not left and i==2:
                        f.box('Curb',mid-.734,mid+.734,z+.912,z+1.046,.118,.368,True)
                else:
                    f.slider(mid-half,mid+half,z+.234,z+2.529,3 if j!=1 else 2,'Pane0','Alu')
            f.box('Stone',a-.025,b+.025,z-.18,z+.057,.082,.421)
            f.box('Curb',a,b,z+.053,z+.091,.32,.447,True)
            f.metal(a+.087,b-.087,z+.094,.389,True)
        if left:
            f.pane('Steel',a,b,9.689,h-.208,.082)
            f.box('Curb',a,b,9.476,9.671,.062,.406)
        else:
            # Open grille under the existing roof line.
            for j in range(9):
                x=a+(b-a)*j/8
                f.box('Alu',x-.022,x+.022,h-.363,h-.246,.051,.641,True)
            for d in (.113,.363,.618):
                f.box('Steel',a,b,h-.315,h-.266,d-.021,d+.021,True)


def hill(f,h,south):
    w=f.w
    f.pane('Stone',0,w,0,3.327,.054)
    f.facing('PearlWhite',.719,3.256,h-.093,1.046)
    f.course('Graphite',h-.167,.125,.376)
    for z in (.842,1.667,2.486):
        f.pane('Zinc',0,w,z,z+.014,.066)
    for j in range(1,8):
        x=j*w/8
        f.pane('Zinc',x-.008,x+.008,0,3.238,.067)
    f.box('Curb',0,w,3.207,3.314,.069,.127)
    for i in range(2):
        z=3.44+i*3.508
        center=w*(.412 if south else .503)
        width=3.241 if south else 3.443
        a,b=center-width*.5,center+width*.5
        f.box('Building',a-.173,b+.173,z+.162,z+2.748,.063,.096)
        f.slider(a,b,z+.304,z+2.612,2 if south else 3,'Pane1',transom=not south)
        if south:
            f.box('Frame',a-.116,b+.116,z+.105,z+.216,.072,.35)
            f.metal(a-.082,b+.082,z+.216,.303,False)
            f.slider(.806*w-.504,.806*w+.504,z+1.133,z+2.114,1,'Pane3')
    if south:
        # Dark ground-level door, with no sign text or interior connection.
        axis=w*.412
        f.pane('Obsidian',axis-.61,axis+.61,0,2.41,.088)
        f.pane('Graphite',axis-.536,axis+.536,0,2.317,.115)
        for jamb in (axis-.563,axis+.563):
            f.box('Graphite',jamb-.034,jamb+.034,0,2.389,.095,.142)
        f.box('Graphite',axis-.603,axis+.603,2.315,2.385,.086,.168)
        x=w*.678
        f.box('Graphite',x-.061,x+.061,0,h-.091,.098,.207,True)
        for z in (.569,2.83,4.49,6.8,9.153):
            f.box('Steel',x-.087,x+.087,z,z+.046,.087,.221,True)



def additional_run(obj, component, paving, a, b):
    """Use only the two original low corners on the observed return."""
    rows = [v.co for v in obj.data.vertices if abs(v.co.z)<.001]
    def corner(xy):
        def error(p):
            return dist(xy,(p.x+obj.location.x,p.y+obj.location.y))
        v=min(rows,key=error)
        assert error(v)<.002
        return v
    return Run(corner(a),corner(b),obj,component,paving)


def remove_window_template(key,f,batches,lo,hi):
    # Restrict replacement to complete projected generic window assemblies.
    # No adjacent return, foundation, sign, roof or roof equipment is removed.
    for slot,(pts,faces) in list(batches.items()):
        if slot[0]!=key or slot[1] not in ('Facade','Trim','Glazing'):
            continue
        def inside(p):
            x,y,z=p
            u,v=x-f.x,y-f.y
            return (lo<z<hi and .08<u*f.c+v*f.s<f.w-.08 and
                    .03<u*f.s-v*f.c<.275)
        select={i for i,p in enumerate(pts) if inside(p)}
        kept=[face for face in faces if not select.issuperset(face)]
        if not kept:
            del batches[slot]
        elif len(kept)!=len(faces):
            ids=sorted({i for face in kept for i in face})
            remap={i:j for j,i in enumerate(ids)}
            batches[slot]=([pts[i] for i in ids],[tuple(remap[i] for i in face) for face in kept])


def rear_upper(f,h):
    """Only the 10.55 m north-west return opposite 1211805497.

    The three light blue bays and bright pickets are visible through trees.
    Steps in depth, bay spacing and vertical extents are approximate.
    """
    assert 10.54<f.w<10.56
    l,r=.31,f.w-.31
    sill=h-3.09
    for i,d in enumerate((.37,.56,.37)):
        a=l+(r-l)*i/3
        b=l+(r-l)*(i+1)/3
        f.box('Alu',a,b,sill-.151,sill,.023,d+.21)
        f.box('Steel',a,b,sill+.012,sill+.07,.06,d+.15)
        f.sheet('Pane2',a+.036,b-.036,sill+.07,h-.474,d)
        for x in (a+.037,b-.037):
            f.box('Alu',x-.033,x+.033,sill+.054,h-.408,.03,d+.054,True)
        f.box('Alu',a,b,h-.514,h-.447,.06,d+.058)
        f.metal(a+.077,b-.077,sill+.061,d+.126,False)
        f.box('Steel',a,b,h-.444,h-.331,.027,d+.269)
        f.box('Graphite',a,b,h-.344,h-.241,d+.21,d+.284,True)


def downpipe(f,x,depth,radius,z0,z1):
    ring=[(x+radius*cos(2*pi*i/12),-depth+radius*sin(2*pi*i/12)) for i in range(12)]
    pts=[f.point(u,v,z) for z in (z0,z1) for u,v in ring]
    faces=[(j,(j+1)%12,(j+1)%12+12,j+12) for j in range(12)]
    f.detail('Obsidian',pts,faces+[tuple(range(11,-1,-1)),tuple(range(12,24))])


def east_brick(f,eave,peak):
    """Exposed east return of the 357-26 office. Keep the original roof."""
    w=f.w
    assert 9.07<w<9.08
    # The r1 diagonal ridge meets the high northern corner of this face.
    # Do not make the earlier roof match a four-sided hip by cutting the body.
    def top(x):
        return eave+(peak-eave)*x/w-.09
    f.pane('Concrete',0,w,0,eave-.09,.047)
    f.skin('Concrete',[f.point(0,-.047,top(0)),f.point(w,-.047,top(0)),
                       f.point(w,-.047,top(w))])
    # Staggered courses with small variations in colour and joint depth.
    pitch=.124
    for j in range(ceil((top(w)-.02)/pitch)):
        z=.024+j*pitch
        for i in range(20):
            left=(i-.5*(j%2))*(w/19)+.006
            a=max(.002,left,(z+.012-top(0))*w/(peak-eave))
            b=min(w-.002,left+w/19-.012)
            if b-a<.018 or top(a)-z<.01:
                continue
            finish=('Sand','Ivory','Sand','Sand','Ivory','Sand','Clay','Ivory','Sand','Sand','Ivory')[(i*5+j*3+i*j)%11]
            d=.056+.001*((i+j*3)%4)
            f.skin(finish,[f.point(x,-d,t) for x,t in ((a,z),(b,z),(b,min(z+.113,top(b))),
                                                       (a,min(z+.113,top(a))))])
    # Narrow bronze-brown edge immediately below the unchanged zinc cap.
    f.skin('Bark',[f.point(x,-.086,top(x)+dz) for x,dz in
                   ((0,-.079),(w,-.079),(w,.077),(0,.077))])
    mid=.5*w
    for z in (4.77,8.278):
        f.slider(mid-.635,mid+.635,z,z+.922,2,'Pane1','Graphite')
    x=.249*w
    downpipe(f,x,.157,.072,f.floor(x,.157)+.205,top(x)-.045)
    for z in (.476,2.534,4.615,6.714,8.798,10.827):
        f.box('Graphite',x-.083,x+.083,z,z+.039,.044,.241,True)
    # Fine line to the side of the glazing. Its purpose cannot be identified.
    f.box('Obsidian',.608*w-.012,.608*w+.012,0,top(.608*w)-.029,.059,.089,True)
    # Small projecting two-light dormer anchored through the existing roof
    # plane. Height is kept below the register peak. No new ridge or skylight.
    a,b=mid-.846,mid+.846
    sill=top(b)+.192
    upper=sill+.438
    assert upper+.205<peak
    f.box('Bark',a,b,top(a)-.075,upper+.082,-.794,.166)
    f.box('Obsidian',a-.084,b+.084,upper+.077,upper+.163,-.851,.297)
    f.box('Bark',a-.094,b+.094,upper+.147,upper+.199,-.864,.307,True)
    for j in range(2):
        start=a+.081+j*(b-a-.162)/2
        f.sheet('Pane2',start,start+(b-a-.162)/2,sill,upper,.177)
    for x in (a+.067,mid,b-.067):
        f.box('Graphite',x-.031,x+.031,sill-.052,upper+.045,.169,.221,True)
    for z in (sill,upper):
        f.box('Graphite',a+.039,b-.039,z-.031,z+.031,.168,.218,True)


def build(obj,component,h,batches):
    key=obj.name
    assert key in KEYS and abs(h-HEIGHT[key])<.001
    assert obj['floors']==(4 if key==VILLA else 3)
    paving=Pavement(obj)
    runs=recover(obj,component,paving)
    if key==VILLA:
        clear_front(key,runs,h,batches)
        rear=additional_run(obj,component,paving,(-6.924,518.224),(-1.364,509.256))
        remove_window_template(key,rear,batches,10.02,13.28)
        villa(runs[0],h)
        rear_upper(rear,h)
        obj['profile']='gail_haeoreum'
    else:
        # Derive eave from the inherited pitched roof rather than assuming
        # height minus a storey. Preserve the two ridge vertices and all caps.
        eave=min(v.co.z for v in obj.data.vertices if v.co.z>.1)
        assert 10.62<eave<10.63
        clear_front(key,runs,eave,batches)
        east=additional_run(obj,component,paving,(11.816,593.389),(9.852,602.248))
        remove_window_template(key,east,batches,.05,eave)
        for f,south in zip(runs,(False,True)):hill(f,eave,south)
        east_brick(east,eave,h)
        obj['profile']='gail_hill_office'
    obj['street_walls']=len(runs)+1
    obj['front_grade_estimate']=True
