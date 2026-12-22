"""DX Tower street façades and southern return, in local ENU metres.

The surveyed front edge runs east to west. Its left end in the street view
is the eastern corner. Re-panel the lowest two floors on the north wall and
the lowest four on the east. The southern screen leaves those panels, both
company signs, the roof studies and the grade-mounted sills unchanged.
"""
from math import ceil, hypot
from frontage_grade import Pavement
from tech_fronts import Wall

KEY='B_12851'
A,B=(-366.063,346.67),(-412.178,359.746)
S=67.34/15
C=(-374.153,318.142)
D=(-420.23,331.207)
PORTAL=7.82


def trim_podium(f,batches):
    """Leave the Korean sign, its dark fascia, the upper grid and roof intact."""
    for label,(pts,faces) in list(batches.items()):
        owner,group,mat=label
        if owner!=KEY or group not in ('Elevation','Facade','Glazing'):continue
        if group=='Elevation' and mat not in ('PearlWhite','Frame'):continue
        if group=='Facade' and mat in ('Shade','PearlWhite','Steel'):continue
        mask=[]
        for x,y,z in pts:
            d=(x-A[0])*f.v-(y-A[1])*f.u
            east=((x-C[0])*(A[1]-C[1])-(y-C[1])*(A[0]-C[0]))/hypot(A[1]-C[1],A[0]-C[0])
            if east>.009 and d<.005 and group in ('Facade','Glazing') and z<4*S-.005:
                mask.append(True)
            elif group=='Elevation' and mat=='Frame':
                mask.append(d>.065 and z<2*S+.012)
            else:
                mask.append(d>.018 and z<2*S-.01)
        keep=[face for face in faces if any(not mask[i] for i in face)]
        if not keep:
            del batches[label]
        elif len(keep)<len(faces):
            ids=sorted({i for face in keep for i in face})
            remap={old:i for i,old in enumerate(ids)}
            batches[label]=([pts[i] for i in ids],[tuple(remap[i] for i in face) for face in keep])


def extend_other_sills(f,batches):
    """Only the bottom strip changes on the unverified rear and returns.

    Re-use the original four-point wall panels. Cut intermediate edges
    at the grade, leaving upper vertices and horizontal extents fixed.
    """
    for (key,group,mat),(vertices,faces) in list(batches.items()):
        if key!=KEY or group!='Facade' or mat not in ('Pane0','Pane1','Pane2','Pane3','Frame','Steel'):
            continue
        for face in list(faces):
            if len(face)!=4:continue
            left,right,top,back=[vertices[i] for i in face]
            if not (left[2]<.30 and abs(left[2]-right[2])<.001 and top[2]-left[2]>3):continue
            if any((a-A[0])*f.v-(b-A[1])*f.u>.005 for a,b,z in (left,right)):continue
            if any((a-C[0])*(A[1]-C[1])-(b-C[1])*(A[0]-C[0])>.24 for a,b,z in (left,right)):continue
            # Append the low strip rather than replacing a pane, so all
            # upper glazing and pre-existing shades retain their corners.
            a,b,z=left
            dx,dy=right[0]-a,right[1]-b
            n=ceil(hypot(dx,dy)/.145)
            if not n:continue
            vs=[]
            for i in range(n+1):
                x,y=a+dx*i/n,b+dy*i/n
                low=f.surface(x,y,clip=False)-.021
                vs.extend(((x,y,low),(x,y,z)))
            f.skin(mat,vs,[(j,j+2,j+3,j+1) for j in range(0,2*n,2)])


def entry_panels(f,l,r,door=False):
    n=4 if door else 3
    top=S-.368
    transom=2.49 if door else 2.65
    for i in range(n):
        a=l+i*(r-l)/n
        b=l+(i+1)*(r-l)/n
        leaf=door and i in (1,2)
        f.base('Pane1' if leaf else ('Pane3','Smoked','Pane3')[i%3],a,b,transom,.129,f.glass)
        f.pane('Pane0',a,b,transom,top,.127,f.glass)
        if leaf:
            x=b-.109 if i==1 else a+.109
            z=f.grade(x,.183)
            for dz in (.845,1.472):
                f.box('Steel',x-.016,x+.016,z+dz,z+dz+.031,.13,.227)
            f.box('Alu',x-.016,x+.016,z+.796,z+1.558,.211,.243)
            f.pane('Blind',a+.03,b-.03,1.219,1.242,.138,f.detail)
        else:
            f.box('Steel',a,b,1.291,1.326,.129,.169)
        pieces=ceil((b-a)/.145)
        bottom=[]
        for j in range(pieces+1):
            x=a+j*(b-a)/pieces
            z=f.grade(x,.169)
            bottom.extend([f.p(x,-.169,z+v) for v in (-.026,.068)])
        f.trim('Graphite',bottom,[(j,j+2,j+3,j+1) for j in range(0,2*pieces,2)])
    for i in range(n+1):
        x=l+i*(r-l)/n
        f.post(x,top,.055,.094,.195,'Obsidian')
    for z in (transom,top-.047):
        f.box('Obsidian',l,r,z-.048,z+.048,.109,.207)
    if door:
        f.box('Steel',l+.1,r-.1,transom+.051,transom+.17,.146,.254)


def second(f,l,r):
    b,t=S+.634,2*S
    for i in range(3):
        a=l+(r-l)*i/3
        c=l+(r-l)*(i+1)/3
        f.pane('Pane0' if i==1 else 'Pane3',a,c,b,t,.122,f.glass)
    for i in range(4):
        x=l+(r-l)*i/3
        f.box('Obsidian',x-.027,x+.027,b,t,.086,.185)
    for z in (b+.032,b+.543,t-.175):
        f.box('Steel',l,r,z-.03,z+.03,.104,.17)
    # Narrow dark foot rail beneath the full-height second-storey windows.
    f.box('Obsidian',l,r,b+.11,b+.172,.139,.233)


def white_grid(f):
    step=(f.w-.65)/12
    for i in range(13):
        x=.325+i*step
        f.box('Frame',x-.244,x+.244,S+.606,2*S,.059,.735,f.elevation)
        for j in range(1,7):
            z=S+.634+.51*j
            f.pane('Concrete',x-.242,x+.242,z,z+.008,.737,f.detail)
        if i%2==0:
            f.post(x,S-.29,.492,.037,.44,'PearlWhite')
            f.box('Frame',x-.248,x+.248,.134,S-.29,.432,.449,f.elevation)
        if i<12:
            second(f,x,x+step)
    f.box('Frame',0,f.w,S-.357,S+.635,.045,.56,f.elevation)
    for j in range(25):
        x=.15+j*(f.w-.3)/24
        f.pane('Concrete',x-.007,x+.007,S-.347,S+.624,.563,f.detail)
    f.box('Zinc',0,f.w,S+.607,S+.638,.307,.587,f.elevation)


def street(f):
    pitch=(f.w-.65)/12
    for i in range(12):
        x=.325+pitch*i
        entry_panels(f,x,x+pitch,i in (1,4,8,10))
    white_grid(f)
    for i in (8,10):
        x=.325+pitch*i
        f.box('Steel',x-.25,x+pitch+.25,3.04,3.191,.13,1.40,f.detail)
        f.box('Alu',x-.29,x+pitch+.29,3.147,3.24,1.365,1.433,f.detail)
        for a in (x+.27,x+pitch-.27):
            f.box('Steel',a-.026,a+.026,3.19,3.88,.149,.22,f.detail)


def obstacles():
    # Only the stair run and the two load-bearing canopy posts. All in ENU.
    f=Wall(C,A,None,lambda _:None,False)
    x=PORTAL
    rectangles=[(x-3.55,x+3.55,.16,2.144)]
    rectangles.extend((a-.127,a+.127,2.684,2.938) for a in (x-3.05,x+3.05))
    return [[[round(v,4) for v in f.xy(a,b)] for a,b in ((l,d),(r,d),(r,e),(l,e))]
            for l,r,d,e in rectangles]


def canopy(f,component):
    from fieldwork import lettering
    x=PORTAL
    f.box('Frame',x-3.88,x+3.88,3.364,3.84,.32,3.42,f.detail)
    f.box('Steel',x-3.91,x+3.91,3.833,3.88,.314,3.448,f.detail)
    for j in range(8):
        a=x-3.575+j*1.023
        f.box('PearlWhite',a-.045,a+.045,3.247,3.366,.395,3.12,f.detail)
    for a in (x-3.05,x+3.05):
        f.post(a,3.37,.254,2.684,2.938,'Frame')
        z=f.grade(a,2.811)
        f.box('Steel',a-.129,a+.129,z-.055,z+.181,2.681,2.941)
    for i in range(3):
        depth=2.144-.384*i
        x0,x1=x-3.55,x+3.55
        z=(i+1)*.139+f.grade(x,2.144)
        lo=min(f.grade(a,d) for a in (x0,x1,x) for d in (depth,.155))-.067
        # The next tread occupies the back of the one below.
        f.box('Stone',x0,x1,depth-.384 if i<2 else .16,depth,lo,z,f.detail)
        f.box('Alu',x0,x1,depth,depth+.012,z-.016,z,f.detail)
    lettering(component('Sign'),f.p,'DXTOWER','Brass',x,3.605,3.469,1.846,.314)
    for a in (x-1.96,x+1.96):
        f.box('Alu',a-.063,a+.063,.12,3.193,.182,.328)
    f.box('Steel',x-2.13,x+2.13,2.65,2.92,.128,.31)


def east(f,component):
    pitch=(f.w-.58)/11
    for j in range(11):
        l=.29+pitch*j
        entry_panels(f,l,l+pitch,j in (2,3))
        for k in range(1,4):
            b,t=S*k+.557,S*(k+1)
            for a in (l,l+pitch/2):
                f.pane('Pane0' if k>1 else 'Pane3',a,a+pitch/2,b,t,.137,f.glass)
                f.box('Obsidian',a-.024,a+.024,b,t,.094,.176)
            for z in (b+.428,t-.291):
                f.box('Steel',l,l+pitch,z,z+.046,.146,.181)
    for i in range(1,5):
        z=i*S
        f.box('Frame',0,f.w,z-.371,z+.557,.082,.807,f.elevation)
        for j in range(22):
            x=.29+pitch*j/2
            f.pane('Concrete',x-.006,x+.006,z-.366,z+.55,.809,f.detail)
    for j in range(12):
        x=.29+pitch*j
        f.box('Frame',x-.221,x+.221,S+.553,4*S-.367,.067,.77,f.elevation)
        for k in range(1,4):
            b=k*S+.557
            for i in range(1,7):
                z=b+.49*i
                f.pane('Concrete',x-.219,x+.219,z,z+.007,.772,f.detail)
            f.box('Obsidian',x-.056,x+.056,b+.105,b+.214,.767,.854,f.detail)
        if j in (0,1,5,8,11):
            f.post(x,S-.302,.453,.121,.598,'PearlWhite')
    canopy(f,component)


def south(f):
    # View 1211803315 from the SE. D is the western end on this elevation.
    # Keep the original generic glazing behind the new skin. 0.29 m is the
    # outermost existing horizontal flashing, so start the skin beyond it.
    # Match the observed module spacing of the east return, not its bay count.
    bays=18
    pitch=(f.w-.58)/bays
    f.pane('Graphite',.012,f.w-.012,S-.34,15*S-.058,.301)
    for k in range(1,5):
        z=k*S
        f.box('Frame',.008,f.w-.008,z-.371,z+.557,.142,.807,f.elevation)
        for i in range(2*bays):
            x=.29+i*pitch/2
            f.pane('Concrete',x-.006,x+.006,z-.365,z+.542,.809,f.detail)
        if k==4:break
        for j in range(bays):
            x=.29+j*pitch
            for u in (x,x+pitch/2):
                f.pane('Pane0' if k>1 else 'Pane3',u,u+pitch/2,z+.557,z+S-.371,.324,f.glass)
            f.box('Steel',x+pitch/2-.023,x+pitch/2+.023,z+.557,z+S-.371,.305,.368,f.detail)
            f.box('Obsidian',x,x+pitch,z+.993,z+1.039,.319,.364,f.detail)
    for j in range(bays+1):
        x=.29+j*pitch
        f.box('Frame',x-.221,x+.221,S+.553,4*S-.367,.244,.771,f.elevation)
        for k in range(1,4):
            for i in range(1,7):
                z=k*S+.557+.49*i
                f.pane('Concrete',x-.219,x+.219,z,z+.007,.773,f.detail)

    # A continuous blue ribbon breaks at each floor. Keep the short glass
    # return at the east corner within the existing end wall footprint.
    lights=bays*2
    step=(f.w-.12)/lights
    for k in range(4,15):
        b=k*S+(.558 if k==4 else .071)
        t=(k+1)*S-.081
        for j in range(lights):
            x=.06+j*step
            f.pane('Pane0',x+.015,x+step-.015,b,b+.71,.327,f.glass)
            f.pane('Pane1',x+.015,x+step-.015,b+.73,t,.327,f.glass)
        f.box('Zinc',.047,f.w-.047,b+.687,b+.731,.315,.363,f.detail)
        f.box('Steel',.04,f.w-.04,t-.061,t,.31,.371,f.detail)
        for i in range(6):
            x=.19+i*step
            f.box('PearlWhite',x-.079,x+.079,b-.025,t+.012,.309,.692,f.elevation)
    for x in (.04,f.w-.04):
        f.box('Steel',x-.023,x+.023,4*S+.558,15*S-.08,.012,.37,f.detail)


def build(obj,component,h,batches):
    assert obj.name==KEY and obj['floors']==15 and abs(h-67.34)<.001
    assert (KEY,'Sign','Frame') in batches
    coords=[tuple(v.co+obj.location) for v in obj.data.vertices if v.co.z<.002]
    for x,y in (A,B,C,D):
        assert any(hypot(a-x,b-y)<.002 for a,b,z in coords)
    surface=Pavement(obj)
    f=Wall(A,B,surface,component,True)
    trim_podium(f,batches)
    extend_other_sills(f,batches)
    street(f)
    east(Wall(C,A,surface,component,True),component)
    south(Wall(D,C,surface,component,True))
    obj['dx_front']='North retail, east lobby, south return'
    obj['front_grade_estimate']=True
