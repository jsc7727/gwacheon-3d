"""Gail-ro 8, southern workshop edge 3→11 in local EPSG:5186 metres.

All observed recesses are shallow reliefs on the registered footprint.
Keep the original ridge, plinth, sign case and lettering as separate parts.
"""
from math import cos, pi, sin

from frontage_grade import Pavement
from gail_houses import Front
from two_lanes import lettering_on

KEY = 'B_447'
SOUTH = ((111.202,459.786),(125.629,457.579))
EAST = (SOUTH[1],(126.763,467.0))
KEEP = ('B_447_Sign_Navy','B_447_Detail_Frame','B_447_Detail_Aqua')
# Local extents for the two low yellow runways, tyre display and west reveal.
# x to the right of the frontage, d out towards Gail-ro.
RAMPS = (.981,2.634)
OBSTACLES = tuple((x-.241,x+.241,.018,1.816) for x in RAMPS) + (
    (-3.247,-.213,.046,.681),(.005,.224,.014,1.16))


def clear_bays(w,batches):
    """Retire the former generic two-bay frontage and nothing else."""
    for key,(vertices,faces) in list(batches.items()):
        if key[0]!=KEY or key[1:] not in (
                ('Facade','Shade'),('Facade','Alu'),('Trim','Frame'),('Trim','Alu')):
            continue
        mask={i for i,(e,n,z) in enumerate(vertices)
              for x,d in [w.local(e,n)] if -.081<x<w.w+.081 and .012<d<.36}
        retain=[f for f in faces if not mask.issuperset(f)]
        if not retain:
            del batches[key]
        elif len(retain)<len(faces):
            ids=sorted({i for f in retain for i in f})
            lookup={old:i for i,old in enumerate(ids)}
            batches[key]=([vertices[i] for i in ids],
                          [tuple(lookup[i] for i in f) for f in retain])


def siding(w,l,r,b,t):
    """Folded laps and narrow shadow at each overlap, in front of the core."""
    w.panel('Zinc',l,r,b,t,.027)
    rows=max(1,round((t-b)/.158))
    for i in range(rows):
        z=b+(t-b)*i/rows
        h=(t-b)/rows
        pts=[w.p(x,d,z+dz) for dz,d in ((.004,.047),(.022,.073),(h-.006,.056))
             for x in (l,r)]
        w.skin('Alu',pts,[(0,1,3,2),(2,3,5,4)])
        if i%3==1:
            for x in (l+.057,r-.057):
                w.box('Concrete',x-.009,x+.009,.047,.075,z+.061,z+.08)


def checkers(w,x,d1,d2,base):
    # Inward looking return on a western jamb. Its surface normal is +X.
    def patch(mat,offset,a,b,lo,hi):
        w.trim(mat,[w.p(x+offset,d,z) for d,z in ((b,lo),(a,lo),(a,hi),(b,hi))])
    patch('Steel',0,d1,d2,base,base+1.323)
    for z in (.647,.961):
        patch('Yellow',.004,d1,d2,base+z,base+z+.075)
    for i in range(2):
        z=base+.719+.122*i
        for j in range(4):
            step=(d2-d1)/4
            patch('Obsidian' if (i+j)%2 else 'PearlWhite',.009,
                  d1+step*j,d1+step*(j+1),z,z+.122)


def left_window(w):
    # Looking into the left bay, this glazing is on the inside of the
    # western jamb. Do not transpose its four lights to the front plane.
    a,b=.063,1.127
    for i in range(4):
        u=a+i*(b-a)/4
        v=u+(b-a)/4
        w.box('PearlWhite',.132,.19,u+.01,v-.01,
              min(w.grade(.189,d) for d in (u,v))-.026,.981)
        w.glass('Pane1' if i%2 else 'Pane3',
                [w.p(.19,d,z) for d,z in ((v,.981),(u,.981),(u,2.573),(v,2.573))])
    for i in range(5):
        d=a+i*(b-a)/4
        w.box('Graphite',.161,.214,d-.013,d+.013,w.grade(.20,d)-.035,2.599)
    for z in (.977,2.57):
        w.box('Alu',.163,.218,a-.016,b+.016,z-.024,z+.024)
    w.box('Zinc',.011,.151,.028,1.157,2.579,2.864)


def rear_stripe(w,l,r,z):
    # Visible only on sections of the shadowed bay walls; no inferred
    # workshop machinery, interior depth or floor plan behind them.
    count=max(1,round((r-l)/.129))
    for i in range(count):
        a=l+(r-l)*i/count
        b=l+(r-l)*(i+1)/count
        for j in range(2):
            t=z+j*.127
            w.panel('Stone' if (i+j)%2 else 'Concrete',a,b,t,t+.127,.043)
    for t in (z-.053,z+.254):
        w.panel('Ochre',l,r,t,t+.053,.044)


def spherical_lamp(w,x):
    w.box('Obsidian',x-.069,x+.069,.038,.711,2.763,2.839)
    w.box('Obsidian',x-.041,x+.041,.623,.699,2.664,2.78)
    radius,z,d=.124,2.588,.661
    pts=[w.p(x,d,z-radius)]
    for j in range(1,8):
        phi=pi*(j/8-.5)
        for i in range(16):
            a=i*pi/8
            pts.append(w.p(x+radius*cos(phi)*cos(a),d-radius*cos(phi)*sin(a),z+radius*sin(phi)))
    pts.append(w.p(x,d,z+radius))
    faces=[]
    for i in range(16):
        p,q=1+i,1+(i+1)%16
        faces.append((0,q,p))
        for j in range(6):
            faces.append((p+16*j,q+16*j,q+16*(j+1),p+16*(j+1)))
        faces.append((p+96,q+96,len(pts)-1))
    w.trim('Yellow',pts,faces)


def runway(w,x):
    # 1211805544: yellow upper shoe, dark tapered toe resting on the apron.
    # Follow the local grade across both wheels rather than a level plane.
    n=14
    pts=[]
    for i in range(n+1):
        d=.026+1.779*i/n
        lift=.124 if d<=1.15 else .124-.108*(d-1.15)/.655
        for u in (x-.232,x+.232):
            b=w.grade(u,d)
            pts.extend((w.p(u,d,b-.022),w.p(u,d,b+lift)))
    for start,end,material in ((0,9,'Yellow'),(9,n,'Earth')):
        faces=[(0,1,3,2)] if start==0 else []
        for i in range(end-start):
            faces.extend(tuple(4*i+j for j in f) for f in
                         ((1,5,7,3),(0,2,6,4),(0,4,5,1),(2,3,7,6)))
        if end==n:
            faces.append(tuple(4*(end-start)+i for i in (0,2,3,1)))
        w.trim(material,pts[4*start:4*(end+1)],faces)
    for i in range(9):
        d=.127+i*.117
        z=w.grade(x,d)+.125
        w.box('Ochre',x-.194,x+.194,d-.012,d+.012,z-.009,z+.009)
    for i in range(5):
        d=1.217+i*.122
        z=w.grade(x,d)+.124-.108*(d-1.15)/.655
        w.box('Stone',x-.217,x+.217,d-.012,d+.012,z-.013,z+.009)


def tyre(w,x,d,z):
    """Hollow tyre with moulded bead and narrow tread grooves."""
    profile=((.168,-.078),(.204,-.103),(.277,-.106),(.307,-.091),
             (.316,-.066),(.316,-.049),(.306,-.043),(.316,-.036),
             (.316,-.007),(.307,0),(.316,.007),(.316,.036),(.306,.043),
             (.316,.049),(.316,.066),(.307,.091),(.277,.106),(.204,.103),
             (.168,.078))
    for j,((r,b),(s,e)) in enumerate(zip(profile,profile[1:]+profile[:1])):
        pts=[w.p(x+rho*cos(i*pi/16),d+depth,z+rho*sin(i*pi/16))
             for i in range(32) for rho,depth in ((r,b),(s,e))]
        w.trim('Stone' if j in (2,5,8,11,15) else 'Obsidian',pts,
               [(2*i,(2*i+2)%64,(2*i+3)%64,2*i+1) for i in range(32)])


def rack(w):
    # Repetition and diameter are illustrative. The display is independent
    # of the garage wall and remains inside the same cadastral property.
    z=max(w.grade(x,.367) for x in (-3.207,-.251))+.146
    for x in (-3.207,-.251):
        for d in (.084,.638):
            w.box('Graphite',x-.027,x+.027,d-.028,d+.028,w.grade(x,d)-.025,z+.743)
        for h in (z,z+.691):
            w.box('Steel',x-.023,x+.023,.081,.647,h,h+.041)
    for d in (.252,.431):
        w.box('Steel',-3.206,-.252,d-.021,d+.021,z,z+.053)
    for j in range(4):
        tyre(w,-2.807+j*.716,.343,z+.366)


def shutter(w,l,r):
    # Only the right door hangs below its casing. Fit about one sixth of
    # the clear height, leaving crisp seams between the rolled slats.
    top=2.738
    bottom=top-(top-w.grade((l+r)*.5,.364))/6
    w.panel('Steel',l,r,bottom,top,.317)
    for j in range(9):
        a=bottom+(top-bottom)*j/9
        b=bottom+(top-bottom)*(j+1)/9
        pts=[w.p(x,d,z) for z,d in ((a+.002,.341),(a+.017,.372),(b-.003,.347))
             for x in (l+.009,r-.009)]
        w.trim('Alu',pts,[(0,1,3,2),(2,3,5,4)])
    w.box('Zinc',l,r,.281,.398,bottom-.047,bottom+.007)
    w.box('Obsidian',l+.031,r-.031,.307,.371,bottom-.068,bottom-.042)


def middle_bay(w,l,r):
    """Shallow blue uprights and yellow checked band visible from 1211805547."""
    w.panel('Steel',l+.044,r-.044,1.729,2.532,.051)
    w.panel('Blue',l+.044,r-.044,2.273,2.497,.063)
    w.panel('Yellow',l+.044,r-.044,1.761,2.223,.067)
    span=(r-l)/8
    for x in (l+3*span,l+5*span):
        for i in range(3):
            for j in range(3):
                if (i+j)%2==0:
                    s=x+(i-1.5)*.142
                    z=1.781+j*.141
                    w.panel('Stone',s,s+.142,z,z+.141,.072,w.trim)
    for x in (l+2*span,r-2*span):
        w.pier('Blue',x-.089,x+.089,2.692,.161)
        w.pier('Steel',x-.089,x-.057,2.692,.173)
        for z in (.823,1.682):
            w.box('Alu',x-.035,x+.049,.159,.171,z,z+.066)
    # A small rectangular plaque on the post between the two wide bays.
    # The contents are too small for transcription.
    x=r+.117
    w.box('Graphite',x-.184,x+.184,.481,.547,1.429,2.027)
    w.box('Alu',x-.172,x+.172,.54,.558,1.886,2.011)
    w.box('Steel',x-.126,x+.126,.55,.564,1.521,1.693)


def repair_bays(w):
    mid=w.w*.25
    right=w.w*.625
    head=2.858
    w.skirt('Obsidian',0,w.w,head,.024)
    # The west reveal and centre wall carry a patterned waist band.
    for i,(l,r) in enumerate(((.154,mid-.117),(mid+.117,right-.117),(right+.117,w.w-.201))):
        w.skirt('Shade',l,r,.583,.038)
        w.box('Zinc',l,r,.029,.514,2.729,head)
        w.box('Obsidian',l,r,.467,.536,2.726,2.779)
        for end in (l,r):
            w.box('Steel',end-.032,end+.032,.064,.448,w.grade(end,.394)-.036,2.763)
            w.box('Alu',end-.022,end+.022,.408,.463,w.grade(end,.437)-.028,2.743)
        if i==1:
            checkers(w,l+.035,.051,.427,w.grade(l,.171))
            middle_bay(w,l,r)
        if i>0:
            spherical_lamp(w,(l+r)*.5)
        if i==2:
            shutter(w,l+.028,r-.028)
    for l,r,depth in ((.008,.154,1.143),(mid-.117,mid+.117,.487),
                      (right-.117,right+.117,.487),(w.w-.201,w.w-.008,.502)):
        w.pier('Alu',l,r,head,depth)
        w.skirt('Graphite',l,r,.116,depth+.006)
        for x in (l+.018,r-.018):
            w.box('Steel',x-.011,x+.011,depth-.003,depth+.012,w.grade(x,depth)-.032,head)
    left_window(w)
    rear_stripe(w,.222,1.332,1.761)
    for x in RAMPS:
        runway(w,x)


def upper(w,component):
    lo=2.854
    top=min(w.height(0),w.height(w.w))
    siding(w,0,w.w,lo,top-.114)
    w.box('Steel',.002,w.w-.002,.023,.163,top-.119,top-.041)
    w.box('Alu',.002,w.w-.002,.058,.193,top-.071,top-.017)
    # Match the retained sign case exactly. Preserve the original navy
    # text, the white plate and the aqua stripe in their old draw groups.
    left,right=w.w/2-4.7,w.w/2+5.8
    z=top*.74
    for x in (left,right):
        w.box('Steel',x-.016,x+.016,.034,.542,z-.834,z+.813)
        for dz in (-.754,.586):
            w.box('Alu',x-.024,x+.024,.529,.556,z+dz,z+dz+.032)
    w.box('Zinc',left,right,.153,.541,z-.843,z-.806)
    # The original solid aqua strip is a keep object. Put its curved right
    # return into Trim so restoring Detail_Aqua cannot swallow the addition.
    curve=[]
    for i in range(10):
        a=i*pi/18
        level=z+.064+.606*cos(a)
        curve.extend(w.p(x,.553,level) for x in (right-1.23+.914*sin(a),right-.043))
    component('Trim')('Aqua',curve,[(i,i+2,i+3,i+1) for i in range(0,18,2)])
    # 'anycar' starts at x=10.977 m on the preserved group.
    lettering_on(w,component,'삼성화재',9.468,z,.543,2.202,.431,'Blue')
    # Both views put 8 on the projecting left pier. Keep the same number,
    # colour and size. No additional blue plate on the opposite jamb.
    x=.081
    base=w.grade(x,1.145)+1.642
    w.box('Blue',x-.113,x+.113,1.135,1.187,base-.097,base+.094)
    lettering_on(w,component,'8',x,base,1.188,.122,.128,'PearlWhite')


def east_return(w,batches):
    # Preserve everything above the lower grey return and keep the
    # gable as generated from the municipal roof outline.
    for label,(vertices,faces) in list(batches.items()):
        if label[0]!=KEY or label[1] not in ('Facade','Glazing','Trim'):
            continue
        mask={i for i,(e,n,z) in enumerate(vertices)
              for x,d in [w.local(e,n)] if 0<x<w.w and .016<d<.31 and z<2.477}
        kept=[f for f in faces if not mask.issuperset(f)]
        if not kept:
            del batches[label]
        elif len(kept)<len(faces):
            used=sorted({i for f in kept for i in f})
            lookup={old:i for i,old in enumerate(used)}
            batches[label]=([vertices[i] for i in used],
                            [tuple(lookup[i] for i in f) for f in kept])
    w.skirt('Concrete',.006,w.w-.006,2.613,.043)
    for j in range(1,9):
        x=w.w*j/9
        w.box('Zinc',x-.011,x+.011,.021,.064,w.grade(x,.052)-.022,2.609)
    w.box('Steel',.038,w.w-.061,.043,.223,2.483,2.611)
    l,r=.077,w.w-.214
    for z,mat in ((2.699,'Alu'),(2.661,'Steel')):
        points=[w.p(x,d,z-h) for x,d,h in ((l,.082,0),(l,.739,.147),
                                              (r,.739,.147),(r,.082,0))]
        w.trim(mat,points if mat=='Alu' else points[::-1])
    w.box('Graphite',l,r,.722,.751,2.451,2.559)


def build(obj,component,h,batches):
    assert obj.name==KEY and obj['floors']==2 and abs(h-6.35)<.001
    pavement=Pavement(obj)
    w=Front(obj,component,pavement,SOUTH)
    side=Front(obj,component,pavement,EAST)
    assert abs(w.w-14.595)<.002 and abs(side.w-9.489)<.002
    assert all(abs(z-5.0165)<.002 for x,z in w.top)
    clear_bays(w,batches)
    east_return(side,batches)
    repair_bays(w)
    upper(w,component)
    rack(w)
    obj['front_grade_estimate']=True
    obj['street_walls']=2
