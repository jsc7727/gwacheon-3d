"""Distinct northwest frontages at 15-3 Gail-ro, in local east/north metres.

A = commercial wing with the gallery and checkered spandrel.
B = pitched residential wing with the curved windows and garage portal.
B also includes the visible southwest ramp return. The surveyed rings, title heights, roof and foundation remain intact.
"""
from math import ceil,cos,sin,atan2,pi
from random import Random

from frontage_grade import Pavement
from gail_fronts import Wall

B,A=KEYS=('B_8804','B_8805')
HEIGHT={B:9.85,A:11.0}
# Points follow the actual municipal boundaries. The B-mesh was re-indexed
# by pitched_roof, so the endpoint check uses coordinates, not vertex IDs.
FRONT={A:((36.548,443.529),(23.251,434.177)),
       B:((16.968,431.4),(9.515,425.263))}
SIDE={A:((47.508,438.853),FRONT[A][0]),
      B:((31.288,418.541),FRONT[B][0])}


def _replace(batches,key,walls):
    # Only faces on the photographed wall intervals are replaced.
    for part,(pts,faces) in list(batches.items()):
        if part[0]!=key or part[1] not in ('Facade','Trim','Glazing','Entry'):continue
        outside=[{i for i,(x,y,_) in enumerate(pts)
                  for u,d in [w.local(x,y)] if w.start-.07<u<w.w+.07 and .002<d<1.27}
                 for w in walls]
        kept=[face for face in faces if not any(ids.issuperset(face) for ids in outside)]
        if len(kept)==len(faces):continue
        if not kept:
            del batches[part]
            continue
        used=sorted({i for face in kept for i in face})
        indices={i:n for n,i in enumerate(used)}
        batches[part]=([pts[i] for i in used],[tuple(indices[i] for i in face) for face in kept])


def _brick(w):
    # Follow the actual gable knots. The orange and burnt brick accents
    # are sparse over the material's normal and diffuse maps.
    low=min(z for x,z in w.top)-.16
    w.skirt('Brick',w.start,w.w,low,.065)
    for (x,l),(y,r) in zip(w.top,w.top[1:]):
        if y-max(x,w.start)<.001:continue
        if x<w.start:
            l+=(r-l)*(w.start-x)/(y-x)
            x=w.start
        w.skin('Brick',[w.p(u,.065,z)for u,z in ((x,low),(y,low),(y,r-.048),(x,l-.048))])
        w.slope('Graphite',x,y,.024,.124,l,r,.058)
    rng=Random(round(191*w.w))
    for j in range(1,int(low/.083)):
        z=j*.083
        w.panel('Earth',w.start,w.w,z,z+.006,.069,w.trim)
        for i in range(1,int(w.w/.26)-1):
            if rng.random()>.17:continue
            a=.26*(i+.5*(j%2))
            if a<w.start:continue
            w.panel(rng.choice(('Clay','DarkBrick','Brick','Earth')),a,a+.249,z+.008,z+.079,.072,w.trim)


def _sash(w,l,r,b,t,divisions=(),d=.162,deep=False):
    # Brick soldier course, metal reveal and thin projecting sill.
    w.panel('Obsidian',l-.068,r+.068,b-.057,t+.063,d-.04)
    cuts=(l,*[l+fraction*(r-l)for fraction in divisions],r)
    for i,(a,c) in enumerate(zip(cuts,cuts[1:])):
        w.panel('Smoked' if deep else ('Pane3','Pane0','Pane3')[i%3],a+.014,c-.014,b,t,d,w.glass)
    for x in cuts:w.box('Obsidian',x-.021,x+.021,d-.026,d+.023,b-.024,t+.024)
    for z in (b,t):w.box('Graphite',l-.051,r+.051,d-.032,d+.039,z-.019,z+.019)
    w.box('Zinc',l-.074,r+.074,d-.082,d+.076,b-.072,b-.04)
    n=ceil((r-l+.112)/.087)
    for j in range(n):
        a=l-.056+j*(r-l+.112)/n
        w.box('Clay' if j%5==2 else 'Brick',a,a+(r-l+.112)/n-.005,.075,d+.021,t+.042,t+.161)


def _clip(points,axis,value,sign):
    out=[]
    for a,b in zip(points,points[1:]+points[:1]):
        ia=sign*(a[axis]-value)>=0
        ib=sign*(b[axis]-value)>=0
        if ia:out.append(a)
        if ia!=ib:
            f=(value-a[axis])/(b[axis]-a[axis])
            out.append(tuple(u+f*(v-u) for u,v in zip(a,b)))
    return out


def _checks(w):
    # Charcoal and grey diamonds under the strip transom. Every boundary
    # vertex along the bottom is sampled from the same ground as the skirt.
    l,r=9.338,w.w-.034
    w.skirt('Graphite',l,r,2.418,.111)
    rx,ry=.719,.954
    for j in range(5):
        for i in range(-1,6):
            a=l+.096+rx*(i*2+j%2)
            b=-.843+ry*j
            face=[(a-rx+.006,b),(a,b-ry+.007),(a+rx-.006,b),(a,b+ry-.007)]
            for axis,value,sign in ((0,l,1),(0,r,-1),(1,2.397,-1)):
                face=_clip(face,axis,value,sign)
            if not face:continue
            depth=.143
            floor=lambda x:w.surface(*w.p(x,depth,0)[:2],clip=False)-.022
            trimmed=[]
            for start,stop in zip(face,face[1:]+face[:1]):
                u,z=start
                v,t=stop
                s=z-floor(u)
                e=t-floor(v)
                if s>=0:trimmed.append(start)
                if (s<0)!=(e<0):
                    x=u+(v-u)*s/(s-e)
                    trimmed.append((x,floor(x)))
            if len(trimmed)<3:continue
            w.trim('Steel' if j%2 else 'Zinc',[w.p(x,depth,z)for x,z in trimmed])
    for x in (10.186,13.572):
        _sash(w,x-.428,x+.428,.938,1.547,(),.218,True)
    # Further ribbon on the outer end beyond the two isolated openings.
    # The mapped frontage is straight, so keep the return angle unresolved.
    _sash(w,14.462,r-.068,.961,1.472,(.539,),.218,True)
    _sash(w,l+.06,r-.065,2.422,3.207,(.196,.411,.62,.808),.173,True)


def _gallery(w,side,sign):
    from fieldwork import lettering
    _checks(w)
    # Small stepped tower lights, paired grey ribbon windows, and two
    # additional openings by the street corner.
    for i in range(2):
        z=4.139+i*3.148
        _sash(w,5.314,5.949,z+.501,z+1.671,(),.155,True)
        _sash(w,8.51,13.068,z+.312,z+1.404,(.222,.788),.169,True)
        _sash(w,14.397,w.w-.091,z+.361,z+1.444,(.614,),.171,True)
        w.box('DarkBrick',5.574,5.698,.062,.161,z+2.153,z+2.255)
    # Recess shadow and box hood over two wood leaves. The passage stays
    # visually recessed. No interior access or exterior loose furniture.
    l,r=4.931,7.793
    w.skirt('Shade',l,r,3.282,.092)
    w.skirt('Smoked',l+.091,r-.089,2.493,.104,w.glass)
    _sash(w,l+.085,r-.086,2.52,3.098,(.133,.864),.149,True)
    w.box('Obsidian',l-.13,r+.502,.047,.866,3.21,3.306)
    w.skirt('Obsidian',l-.123,l-.031,3.305,.473,w.trim)
    for x in (l+.131,r-.135):
        w.skirt('Steel',x-.031,x+.031,3.216,.273,w.trim)
    for hinge,orient in ((l+.19,1),(r-.19,-1)):
        def leaf(x,z,d):
            return w.p(hinge+orient*(x*.646-d*.763),.218+x*.763+d*.646,z)
        # Hinges and handle lengths are estimated from the public photo,
        # with the two door sweeps kept outside the central walk corridor.
        for j in range(7):
            x,y=j*.144,j*.144+.139
            h=w.surface(*leaf(x,0,0)[:2],clip=False)+.015
            vs=[leaf(u,z,d) for z in (h,2.421) for u,d in ((x,.06),(y,.06),(y,0),(x,0))]
            faces=[(0,3,2,1),(4,5,6,7)]+[(j,(j+1)%4,(j+1)%4+4,j+4)for j in range(4)]
            w.trim('Earth' if j in (0,4) else 'Clay',vs,[f if orient>0 else f[::-1] for f in faces])
        for d in (.092,-.05):
            vs=[leaf(u,z,v)for z in (.272,1.913)for u,v in ((.891,d+.015),(.924,d+.015),(.924,d-.015),(.891,d-.015))]
            w.trim('Graphite',vs,[(i,(i+1)%4,(i+1)%4+4,i+4)for i in range(4)])
    # Sign wraps the corner from the northwest entry to the NE flower icon.
    for a,b,f in ((-.045,2.581,w),(side.w-1.257,side.w+.057,side)):
        f.box('Light',a,b,.077,.139,1.995,2.896)
        f.box('Earth',a-.018,b+.018,.139,.229,1.982,2.91)
    frame=lambda x,y,z:w.p(x,-y,z)
    lettering(sign,frame,'Gallery Café 봄','Light',1.302,2.565,.266,1.966,.271)
    lettering(sign,frame,'SINCE 1998','Light',1.302,2.242,.267,.884,.094)
    x=side.w-.568
    # Corner tulip, two leaves and a square base. The light box is unchanged.
    side.box('Yellow',x-.012,x+.012,.235,.253,2.36,2.536)
    side.box('Yellow',x-.103,x+.103,.236,.251,2.18,2.337)
    flower=[(-.112,2.647),(-.105,2.702),(-.055,2.66),(0,2.722),
            (.053,2.66),(.106,2.702),(.112,2.647),(.099,2.58),
            (.067,2.55),(.032,2.532),(-.032,2.532),(-.067,2.55),(-.099,2.58)]
    # Triangulate the concavities at each notch without changing the face normal.
    for i,(a,b) in enumerate(flower):
        c,e=flower[(i+1)%len(flower)]
        side.trim('Yellow',[side.p(x,.257,2.602),side.p(x+c,.257,e),side.p(x+a,.257,b)])
    for direction in (-1,1):
        leaf=[(0.,2.426),(.016,2.389),(.089,2.385),(.144,2.412),
              (.172,2.471),(.102,2.477),(.034,2.458)]
        side.trim('Yellow',[side.p(x+direction*u,.255,z)
                            for u,z in (leaf if direction>0 else reversed(leaf))])
    # Fixed bronze square to the right of the entrance, no unconfirmed letters.
    w.box('Earth',8.191,8.776,.071,.135,1.108,1.701)
    w.box('Brass',8.214,8.753,.135,.154,1.13,1.678)
    _gallery_return(side)


def _gallery_return(side):
    # Local zero is the garden end. Make a tangent arc entirely outside the
    # retained polygon, turning back only as far as the photographed corner.
    sx,sy=47.508-44.147,438.853-427.163
    a=atan2(-sx,sy)
    end=atan2(-side.a,side.b)
    sweep=(end-a)%(2*pi)
    assert 0<sweep<pi/2
    radius,projection=.456,.248
    inset=(radius-projection)/cos(.5*sweep)
    cx=side.x-inset*cos(a+.5*sweep)
    cy=side.y-inset*sin(a+.5*sweep)
    u=(radius-projection)*sin(.5*sweep)/cos(.5*sweep)
    n=24
    def arc(i,d,z):
        angle=a+i*sweep/n
        return cx+(radius+d)*cos(angle),cy+(radius+d)*sin(angle),z
    assert sum((x-y)**2 for x,y in zip(arc(n,0,0),side.p(u,projection,0)))<1.e-9
    def ribbon(mat,b,t,depth,finish,run=None):
        points=[arc(i,depth,z) for i in range(n+1) for z in (b,t)]
        if run is not None:
            points.extend(side.p(run,projection+depth,z) for z in (b,t))
        finish(mat,points,[(j,j+2,j+3,j+1) for j in range(0,len(points)-2,2)])
    # Only the visible end curves. The upper core and roof stay within the
    # title envelope. The return behind this short arc is still unverified.
    z1,z2=4.638,7.786
    for bottom,top in ((3.132,z1),(z1+.928,z2),(z2+.928,10.94)):
        ribbon('Brick',bottom,top,-.026,side.skin)
    for z in (z1,z2):
        right=2.873
        ribbon('Smoked',z,z+.928,0.,side.glass,right)
        for y in (z-.044,z+.895):
            ribbon('Obsidian',y,y+.072,.016,side.trim,right+.037)
        side.box('Obsidian',right-.025,right+.043,.119,.275,z-.036,z+.957)
        side.box('Zinc',u,right+.066,.113,.294,z-.08,z-.046)
        _sash(side,3.85,7.074,z,z+.934,(.323,.663),.17,True)
    # Three high-set stair windows in one vertical line. Keep the highest
    # opening below the existing 11 m parapet despite the taller photo core.
    for z in (4.172,6.956,9.709):
        _sash(side,side.w-2.036,side.w-1.198,z,z+.791,(),.162,True)
    stop=.65*side.w
    side.skirt('Shade',.018,stop,3.13,.106)
    side.skirt('Smoked',.091,stop-.077,2.992,.123,side.glass)
    side.box('Graphite',.018,stop,.084,.175,3.001,3.128)
    for i in range(5):
        x=.106+i*side.w*.101
        side.skirt('Obsidian',x-.021,x+.021,3.002,.171,side.trim)
    side.box('Steel',stop+.196,stop+.693,.078,.114,1.474,1.781)
    side.box('Blue',stop+.21,stop+.679,.114,.123,1.487,1.768)


def _tube(w,path,d,r):
    # Circle sections in the plane normal to each pipe segment. The short
    # service elbow uses a continuous strip rather than overlapping boxes.
    pts=[]
    count=12
    for j,(x,z) in enumerate(path):
        a,b=path[max(0,j-1)]
        c,e=path[min(len(path)-1,j+1)]
        t=atan2(e-b,c-a)
        for i in range(count):
            s=i*2*pi/count
            pts.append(w.p(x-r*sin(t)*cos(s),d+r*sin(s),z+r*cos(t)*cos(s)))
    faces=[]
    for i in range(len(path)-1):
        for j in range(count):
            a=i*count+j
            b=i*count+(j+1)%count
            faces.append((a,b,b+count,a+count))
    faces.extend([tuple(reversed(range(count))),tuple(range(len(pts)-count,len(pts)))])
    w.trim('Frame',pts,faces)


def _garage_return(w):
    # Look south-east along the access ramp. The first three bays are visible
    # from the southwest. The fourth and fifth stay behind the neighbouring
    # building, with their legacy windows and the gable unaltered.
    w.skirt('Shade',.018,w.w-.07,2.151,.106)
    w.skirt('Obsidian',.036,w.w-.15,1.917,.132)
    w.box('Concrete',.026,w.w-.025,.079,.197,1.936,2.128)
    _sash(w,.521,3.046,2.88,4.063,(.452,),.159,True)
    _sash(w,4.367,5.508,3.308,4.321,(.492,),.165,True)
    _sash(w,6.825,9.206,3.446,4.321,(.48,),.16,True)
    _sash(w,7.503,8.248,2.453,2.964,(),.16,True)
    _sash(w,1.339,2.685,5.769,6.94,(.447,),.163,True)
    _sash(w,3.863,6.067,5.848,6.959,(.503,),.163,True)
    _sash(w,7.486,8.415,5.994,6.828,(),.164,True)
    _tube(w,[(.261,2.133),(.261,w.height(.261)-.132)],.144,.039)
    for z in (2.35,4.021,5.849,7.666):
        w.box('Zinc',.204,.318,.057,.201,z,z+.037)
    # One wall-mounted condenser below the second window. Detail the
    # visible fan, grille, bracket and exposed bent pipe but not the hidden
    # internal service route. Dimensions and pipe termination are estimates.
    for x in (4.528,5.239):
        w.box('Steel',x,x+.043,.066,.501,2.322,2.361)
        w.box('Steel',x,x+.043,.066,.114,2.324,2.875)
    w.box('Frame',4.431,5.411,.128,.471,2.361,2.949)
    x,z,r=4.782,2.653,.225
    w.trim('Graphite',[w.p(x+r*cos(i*pi/18),.477,z+r*sin(i*pi/18)) for i in range(36)])
    for i in range(-6,7):
        v=.033*i
        h=(r*r-v*v)**.5
        w.box('Alu',x-h,x+h,.479,.493,z+v-.006,z+v+.006)
    for i in range(6):
        a=5.067+i*.044
        w.box('Zinc',a,a+.014,.471,.477,2.433,2.878)
    path=[(4.44,2.568),(3.853,2.568)]
    path.extend((3.853-.142*sin(j*pi/12),2.426+.142*cos(j*pi/12)) for j in range(1,7))
    path.append((3.711,2.131))
    _tube(w,path,.219,.035)


def _round_corner(w,s):
    # The room and its balcony turn around the acute corner. Round only the
    # outer cladding and rail; never cut or relocate a footprint vertex.
    a=atan2(-s.a,s.b)
    end=atan2(-w.a,w.b)
    sweep=(end-a)%(2*pi)
    assert 0<sweep<pi
    radius=.591
    inset=.126/cos(sweep/2)
    x=w.x-inset*cos(a+sweep/2)
    y=w.y-inset*sin(a+sweep/2)
    def p(i,z,d):
        angle=a+i*sweep/24
        return x+(radius+d)*cos(angle),y+(radius+d)*sin(angle),z
    def wrap(mat,b,t,d):
        pts=[p(i,z,d)for i in range(25) for z in (b,t)]
        w.trim(mat,pts,[(j,j+2,j+3,j+1)for j in range(0,48,2)])
    foot=[]
    for i in range(25):
        e,n,_=p(i,0.,0.)
        foot.extend([(e,n,w.surface(e,n,clip=False)-.022),(e,n,2.78)])
    w.trim('Brick',foot,[(j,j+2,j+3,j+1)for j in range(0,48,2)])
    for mat,b,t in (('Pane1',2.78,4.047),
                    ('Brick',4.047,5.357),('Shade',5.357,7.427),('Brick',7.427,7.723)):
        wrap(mat,b,t,0)
    for z in (2.773,4.035,5.36,6.311,7.422):
        wrap('Graphite',z,z+.039,.023)
    for i in range(0,25,2):
        w.trim('Steel',[p(i-.106,5.366,.027),p(i+.106,5.366,.027),
                        p(i+.106,6.328,.027),p(i-.106,6.328,.027)])


def _loggia(w,l,r,b,t):
    w.panel('Shade',l,r,b,t,.106)
    w.panel('Smoked',l+.164,r-.164,b+.012,t-.21,.122,w.glass)
    w.box('Concrete',l-.052,r+.054,.067,.389,b-.069,b+.039)
    for x in (l,r):
        w.box('Brick',x-.055,x+.055,.074,.402,b-.04,t+.079)
    w.box('Stone',l,r,.083,.398,t-.136,t+.056)
    for z in (b+.143,b+.958):
        w.box('Graphite',l,r,.307,.342,z,z+.045)
    n=ceil((r-l)/.137)
    for j in range(n+1):
        x=l+(r-l)*j/n
        w.box('Graphite',x-.009,x+.009,.308,.338,b+.038,b+.973)
    # Circular downlight on the underside of the slab.
    for size,z,mat in ((.119,t-.144,'Graphite'),(.09,t-.153,'Light')):
        w.trim(mat,[w.p((l+r)/2+size*cos(i*pi/12),.232+size*sin(i*pi/12),z)for i in range(24)])


def _residential(w,side):
    for l,r in ((.121,3.051),(3.651,6.34)):
        _sash(w,l,r,.338,1.522,(.326,.662),.175)
        for j in range(10):
            z=.412+.106*j
            w.panel('Steel',l+.04,r-.04,z,z+.018,.181,w.trim)
    _sash(side,side.w-3.664,side.w-.105,.36,1.533,(.323,.667),.177)
    _sash(w,.072,3.066,2.788,4.033,(.472,),.245)
    _sash(side,side.w-3.79,side.w-.061,2.788,4.033,(.45,),.247)
    _loggia(w,3.989,6.113,2.281,4.706)
    _loggia(w,.133,3.163,5.319,7.48)
    _sash(w,3.21,6.406,5.953,7.22,(.226,.769),.175)
    _sash(w,6.668,7.439,6.149,6.669,(),.17,True)
    _sash(w,1.9,3.446,7.9,8.413,(.569,),.133)
    _round_corner(w,side)
    # Reproduce the portal at street level only. No route or tunnel is
    # introduced below the official building. The grade varies across it.
    l,r=6.719,w.w-.074
    w.skirt('Obsidian',l,r,2.241,.106)
    w.skirt('Shade',l+.295,r-.042,1.558,.134)
    w.skirt('Concrete',l,l+.226,2.188,.218,w.trim)
    w.box('Graphite',l,r,.061,.284,2.118,2.266)
    for x in (l+.19,r-.29):
        w.skirt('Stone',x,x+.168,.38,.201,w.trim)
        for i in range(3):
            z=-.277+.211*i
            w.box('Yellow',x,x+.165,.201,.226,z,z+.087)


def build(obj,component,h,batches):
    key=obj.name
    assert obj['floors']==3 and abs(HEIGHT[key]-h)<.001
    grade=Pavement(obj)
    front,side=(Wall(obj,component,grade,edge)for edge in (FRONT[key],SIDE[key]))
    front.start=0.
    # The B return is visible only around the rounded corner. Keep its
    # existing rear-side windows instead of covering the whole 19 m run.
    side.start=side.w-4.09 if key==B else 0.
    walls=[front,side]
    if key==B:
        ramp=Wall(obj,component,grade,(FRONT[B][1],(20.767,413.426)))
        assert 16.33<ramp.w<16.34
        ramp.start=0.
        # The legacy glazing gap between columns three and four is 9.46–10.14m.
        # Stop the cladding and replacement inside that gap, on the true edge.
        cut=9.78
        top=ramp.height(cut)
        ramp.top=[(u,z) for u,z in ramp.top if u<cut]+[(cut,top)]
        ramp.w=cut
        walls.append(ramp)
    _replace(batches,key,walls)
    _brick(front)
    _brick(side)
    if key==A:
        _gallery(front,side,component('Sign'))
    else:
        _residential(front,side)
        _brick(ramp)
        _garage_return(ramp)
    obj['profile']='spring_gallery' if key==A else 'spring_residence'
    obj['front_grade_estimate']=True
    obj['street_walls']=len(walls)
