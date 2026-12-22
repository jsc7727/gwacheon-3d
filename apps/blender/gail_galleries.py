"""Road-facing studies of the two named Gail-ro buildings.

Their address labels are not proof of the current operation of a gallery.
The municipal wall edges, base roof, plinth and registered
heights are unchanged. All subdivisions within those walls are visual fits.
"""
from math import ceil, cos, pi, sin

from gail_houses import Front, remove_old
from frontage_grade import Pavement

SONG, GAL = KEYS = ('B_897', 'B_3051')
# local EN metres, ordered left to right as seen from the facing street
FRONTS = {
    SONG: ((13.536,543.338), (22.61,525.848)),
    GAL: ((-56.342,417.3), (-48.882,403.141)),
}
HEIGHT = {SONG:14.35, GAL:7.8}


def _slot(w,l,r,b,h):
    """Dark recessed ribbon flanked by cast concrete splays."""
    t=b+h
    w.panel('Shade',l-.048,r+.048,b-.049,t+.047,.078)
    w.panel('Smoked',l+.026,r-.026,b+.043,t-.041,.093,w.glass)
    # Frame, edge of glass, shadow under lintel, cast return and drip.
    for a,c in ((l-.016,l+.028),(r-.028,r+.016)):
        w.box('Obsidian',a,c,.088,.145,b,t)
    for y in (b,t-.034):
        w.box('Obsidian',l-.018,r+.018,.089,.143,y,y+.035)
    for a in (l-.069,r+.022):
        w.box('Concrete',a,a+.047,.069,.199,b-.064,t+.077)
    w.box('Zinc',l-.025,r+.025,.084,.215,b-.056,b-.014)
    w.box('Concrete',l-.071,r+.071,.075,.201,t+.012,t+.082)
    w.box('Steel',l-.024,r+.024,.181,.202,t-.011,t+.012)
    w.panel('Graphite',l+.026,r-.026,t-.08,t-.045,.102,w.glass)
    m=(l+r)*.5
    w.box('Graphite',m-.013,m+.013,.097,.126,b+.024,t-.023)


def _board(w,h,openings):
    """Regular form lines, tie-hole disks and short weathered runs."""
    w.skirt('Concrete',0,w.w,h-.021,.047)
    rows,cols=13,9
    dx=w.w/cols
    dz=(h+1.441)/rows
    for j in range(rows):
        z=h-.082-j*dz
        w.panel('Zinc',0,w.w,z-.012,z,.058,w.trim)
        for i in range(cols):
            x=i*dx
            if i:w.panel('Zinc',x-.006,x+.006,z-dz,z,.061,w.trim)
            for xx in (x+.205,x+dx-.205):
                for yy in (z-.187,z-dz+.18):
                    if any(l-.10<xx<r+.10 and b-.106<yy<b+a+.10 for l,r,b,a in openings):
                        continue
                    # Flush disks keep form ties out of the original concrete.
                    pts=[w.p(xx+.024*cos(k*pi/3),.068,yy+.024*sin(k*pi/3))
                         for k in range(6)]
                    w.trim('Steel',pts,[(0,k,k+1) for k in range(1,5)])
            # Drain marks use subdued grey material. Exact staining is not
            # surveyed; extend variation farther from the parapet.
            if j==0 or (i*13+j*7)%8==1:
                for k in range(4):
                    x0=x+.14+((i*7+j*5+k*17)%23)*.076
                    length=.095+.031*((i*7+j*3+k*11)%17)
                    if not j:length*=1.58
                    span=.019+.008*((i+j+k*4)%4)
                    w.trim('Zinc',[w.p(x0,.067,z-.013),w.p(x0+span*.49,.067,z-length),
                                   w.p(x0+span,.067,z-.013)])
    w.box('Graphite',0,w.w,.035,.195,h-.082,h-.008)
    w.box('Stone',0,w.w,.049,.107,h-.164,h-.083)


def _street_access(w,l,r):
    # The street lies below the rigid plinth's datum. Do not set the lower
    # jamb or glass to Z=0, or invent stairs to reach the first upper band.
    top=.454
    m=l+2.441
    w.skirt('Shade',l,r,top,.095)
    for x in (l,m,r):
        w.pier('Earth',x-.115,x+.115,top,.371)
        w.skirt('Clay',x-.078,x+.078,top-.026,.382,w.trim)
        w.skirt('DarkBrick',x+.045,x+.064,top-.054,.389,w.trim)
    w.box('Earth',l-.131,r+.131,.121,.384,top-.172,top+.09)
    w.box('Clay',l-.086,r+.086,.38,.394,top-.13,top+.066)
    w.box('Steel',l-.129,r+.129,.306,.388,top+.091,top+.127)
    # Static leaf angle is a depiction of the captured instant. This is a
    # shallow reveal; the model contains no accessible interior.
    a,b=l+.148,m-.147
    c=a+(b-a)*.467
    head=.012
    w.skirt('Smoked',a,c,head,.161,w.glass)
    n=ceil((b-c)/.117)
    pts=[]
    for j in range(n+1):
        x=c+(b-c)*j/n
        d=.214-.096*j/n
        pts.extend((w.p(x,d,w.grade(x,d)-.022),w.p(x,d,head)))
    w.glass('Pane3',pts,[(i,i+2,i+3,i+1) for i in range(0,2*n,2)])
    for x in (a,c,b):
        w.pier('Obsidian',x-.033,x+.033,head+.122,.225)
    w.box('Obsidian',a,b,.101,.239,head-.043,head+.093)
    w.panel('Smoked',a,b,head+.095,top-.177,.147,w.glass)
    center=(r+m)*.5
    for x1,x2 in ((m+.14,center-.02),(center+.02,r-.141)):
        w.skirt('Earth',x1,x2,top-.214,.154)
        for x in (x1+.052,x2-.075):
            w.skirt('DarkBrick',x,x+.022,top-.211,.162,w.trim)
        for z in (-1.663,-.734):
            w.panel('DarkBrick',x1+.072,x2-.072,z,z+.016,.164,w.trim)
    for x in (c-.104,c+.113,center-.136,center+.135):
        z=w.grade(x,.224)
        for h in (.917,1.359):
            w.box('Alu',x-.015,x+.015,.136,.265,z+h,z+h+.03)
        w.box('Steel',x-.017,x+.017,.25,.289,z+.895,z+1.416)
    # The small dark plaque lacks legible wording.
    w.box('Earth',r+.384,r+.874,.068,.137,-1.114,-.754)
    for x in (r+.416,r+.838):
        for z in (-1.074,-.805):w.box('Brass',x-.009,x+.009,.137,.145,z,z+.015)


def songwa(w,h):
    # The west plane has three courses of three long horizontal apertures.
    # Two narrower openings flank the access below the main slab.
    assert abs(w.w-19.703745)<.001
    low,high=w.w*.336,w.w*.664
    slots=[(.862,low-.758,-1.240,.496),(high+1.107,w.w-.875,-1.240,.496)]
    width=.202*w.w
    for z in (2.804,7.562,12.321):
        for x in (.167,.5,.833):
            slots.append((x*w.w-width*.5,x*w.w+width*.5,z,.624))
    _board(w,h,slots)
    for row in slots:_slot(w,*row)
    _street_access(w,low,high)


# GIS wall runs in the order seen looking south. The actual fold is retained.
SONG_NORTH = (
    ((47.265,543.095),(29.835,547.395)),  # 7 -> 4, darker east wing
    ((29.835,547.395),(13.536,543.338)),  # 4 -> 3, glazing then pale wing
)
GAL_SOUTH = ((-48.882,403.141),(-43.223,406.313))  # 10 -> 9
GLAZING_STOP = 7.50
ROOF_SKIN = .065


def _formwork(w,h):
    """Long, dark horizontal board impressions on cast concrete."""
    w.skirt('Stone',0,w.w,h-.047,.052)
    pitch=.194
    for i in range(1,int((h-.11)/pitch)+1):
        z=i*pitch
        w.panel('Graphite',.022,w.w-.022,z-.006,z+.004,.059,w.trim)
        # Interrupted fine lines are relief suggestions, not observed knots.
        for j in range(3):
            x=.18+5.12*j+((19*i+13*j)%21)*.094
            length=1.15+((11*i+7*j)%19)*.116
            y=z-.044-.013*((i+5*j)%8)
            w.trim('Zinc',[w.p(x,.061,y),w.p(x+length*.53,.061,y-.006),
                           w.p(x+length,.061,y+.003),w.p(x+length*.54,.061,y+.005)])
        x=.55+((17*i)%12)*.256
        while x<w.w-.018:
            w.panel('Graphite',x,x+.011,z-pitch+.006,z-.007,.060,w.trim)
            x+=3.41
    # Three, two, three lights per visible tier. The entrance is below
    # the right group and follows its own ground profile.
    for b in (2.73,8.04):
        for l,r,offset,height,n in ((.78,7.08,0.,1.372,3),(8.36,10.58,.284,.832,2),
                                    (12.41,16.92,.063,1.246,3)):
            w.window(l,r,b+offset,b+offset+height,n,edge='Obsidian',glass='Smoked')
    l,r=14.92,16.35
    head=w.grade((l+r)*.5,.154)+2.34
    w.skirt('Obsidian',l-.068,r+.068,head+.061,.108)
    w.skirt('Smoked',l+.047,r-.047,head-.043,.145,w.glass)
    for x in (l,r):w.pier('Graphite',x-.039,x+.039,head,.182)
    w.box('Graphite',l-.048,r+.048,.083,.206,head-.044,head+.043)
    w.box('Alu',r-.172,r-.151,.164,.233,head-1.47,head-.63)
    for z in (head-1.446,head-.68):w.box('Alu',r-.171,r-.151,.144,.211,z,z+.025)
    w.box('Steel',l-.405,r+.405,.047,.631,head+.177,head+.253)
    w.box('Alu',l-.418,r+.418,.602,.659,head+.182,head+.233)
    for x in (l-.22,r+.22):
        w.box('Graphite',x-.024,x+.024,.048,.535,head+.092,head+.186)
    w.box('Graphite',0,w.w,.036,.151,h-.112,h-.012)


def _atrium(w,h):
    # Four horizontal fields over two tall levels in the dark central glazing.
    l,r=.128,GLAZING_STOP
    zones=(.186,3.148,6.153,9.121,12.159)
    w.skirt('Concrete',0,w.w,h-.044,.052)
    w.skirt('Stone',l-.042,r+.055,zones[0],.092)
    w.panel('Obsidian',l-.052,r+.052,zones[0]-.044,zones[-1]+.064,.093)
    for i in range(3):
        a=l+(r-l)*i/3
        b=l+(r-l)*(i+1)/3
        for j,(bottom,top) in enumerate(zip(zones,zones[1:])):
            mat='Smoked' if (j+i)%3 else 'Shade'
            w.panel(mat,a+.028,b-.028,bottom+.032,top-.032,.131,w.glass)
    for i in range(4):
        x=l+(r-l)*i/3
        w.box('Obsidian',x-.036,x+.036,.087,.206,zones[0]-.04,zones[-1]+.053)
        w.panel('Graphite',x-.014,x+.014,zones[0],zones[-1],.211,w.trim)
    for z in zones:
        w.box('Obsidian',l-.051,r+.051,.086,.218,z-.041,z+.041)
    w.box('Zinc',l-.083,r+.084,.078,.252,zones[0]-.087,zones[0]-.032)
    # Only the two square upper openings are clear. Avoid inventing a
    # complete second pair on the obscured lower part of this wall.
    for i in range(1,9):
        z=h-1.516*i
        w.panel('Zinc',r+.106,w.w-.058,z-.006,z+.006,.064,w.trim)
    for i in range(23):
        x=r+.236+.383*i
        end=h-.286-((11*i)%17)*.096
        w.trim('Zinc',[w.p(x,.067,h-.108),w.p(x+.017,.067,end),
                       w.p(x+.051,.067,h-.109)])
    for x in (10.337,14.127):
        w.window(x-.792,x+.792,8.024,9.608,1,edge='Graphite',glass='Smoked')
    w.box('Graphite',0,w.w,.036,.151,h-.112,h-.012)


def _roof_screen(east,west,h):
    """Only the north rail and the seen strip of roof enclosure, in Detail."""
    floor=h+ROOF_SKIN
    for w,l,r in ((east,2.077,east.w-.232),(west,.232,15.572)):
        n=ceil((r-l)/1.47)
        for i in range(n+1):
            x=l+(r-l)*i/n
            w.box('Steel',x-.065,x+.065,-1.020,-.88,floor,floor+.037)
            w.box('Alu',x-.019,x+.019,-.971,-.929,floor+.026,floor+.753)
        for b,size in ((.333,.023),(.532,.023),(.741,.036)):
            w.box('Alu',l-.021,r+.021,-.974,-.926,floor+b,floor+b+size)
    # Upper blue glazing and shallow dark mono-pitch profile. No antenna,
    # service equipment or interior. The rear extent is a short visual cap.
    l,r=1.39,8.38
    w=west
    w.box('Zinc',l,r,-3.45,-1.81,floor,floor+1.428)
    w.box('Graphite',l-.056,r+.056,-1.839,-1.746,floor+.273,floor+1.287)
    w.panel('Pane3',l+.214,l+4.514,floor+.333,floor+1.235,-1.735,w.trim)
    for x in (l+.214,l+1.647,l+3.08,l+4.514):
        w.box('Graphite',x-.02,x+.02,-1.758,-1.696,floor+.308,floor+1.262)
    # The front eave is low. Close both ends of the wedge at the cap.
    verts=[]
    for x in (l-.123,r+.123):
        for d,z in ((-1.607,1.411),(-3.596,1.411),(-3.596,1.711),(-1.607,1.487)):
            verts.append(w.p(x,d,floor+z))
    w.trim('Graphite',verts,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    w.box('Alu',l-.132,r+.132,-1.625,-1.592,floor+1.413,floor+1.444)


def _south_light(key,w,batches):
    """Keep the unsighted south windows. Replace one generic corner bay."""
    for slot,(v,faces) in list(batches.items()):
        if slot[0]!=key or slot[1] not in ('Facade','Trim','Glazing'):
            continue
        cut={i for i,(e,n,z) in enumerate(v) for x,d in [w.local(e,n)]
             if .22<x<3.08 and .007<d<.34 and 4.735<z<7.331}
        kept=[f for f in faces if not cut.issuperset(f)]
        if len(kept)==len(faces):continue
        if not kept:
            del batches[slot]
            continue
        ids=sorted({i for f in kept for i in f})
        remap={i:j for j,i in enumerate(ids)}
        batches[slot]=([v[i] for i in ids],[tuple(remap[i] for i in f) for f in kept])
    w.panel('Building',.27,3.03,4.767,7.291,.05)
    w.window(1.292,1.951,5.009,6.638,1,edge='Frame',glass='Pane3')


def _band(w,l,r,b,t,panes,split):
    w.panel('Graphite',l-.014,r+.014,b-.014,t+.019,.084)
    for i in range(panes):
        x=l+(r-l)*i/panes
        u=l+(r-l)*(i+1)/panes
        blind=(i+panes)%4 in (0,3)
        wall='Blind' if blind else 'Teal'
        w.panel(wall,x+.031,u-.031,b+.032,t-.033,.115,w.glass)
        if blind:
            for j in range(1,int((t-b)/.091)):
                z=b+j*.091
                w.panel('Alu',x+.036,u-.036,z,z+.012,.124,w.glass)
        else:
            w.panel('Pane1',x+.035,u-.035,b+.039,split-.043,.121,w.glass)
        w.box('Frame',x-.026,x+.026,.086,.167,b,t)
    w.box('Frame',r-.027,r+.027,.08,.17,b,t)
    for y in (b,split,t):
        w.box('PearlWhite',l-.041,r+.041,.071,.175,y-.036,y+.034)
    w.box('Steel',l-.056,r+.056,.132,.218,b-.107,b-.038)


def _rail(w,l,r,b):
    n=ceil((r-l)/.131)
    w.box('Graphite',l,r,.263,.301,b+.029,b+.064)
    w.box('Obsidian',l,r,.251,.317,b+.892,b+.949)
    for i in range(n+1):
        x=l+(r-l)*i/n
        a=.021 if i%9==0 or i==n else .009
        w.box('Obsidian',x-a,x+a,.284-a,.284+a,b+.044,b+.931)
        if a>.02:
            for z in (.077,.815):
                w.box('Steel',x-.019,x+.019,.135,.268,b+z,b+z+.035)


def _awning(w,l,r):
    # A segmented quarter barrel in section; the outline is fitted to
    # the visible pale canopy. Wave is the shared tinted-glass finish.
    n=14
    def p(x,i,delta):
        a=pi*.5*i/n
        rad=1.061+delta
        return w.p(x,.074+rad*cos(a),2.721+.695*rad*sin(a))
    for k in range(8):
        a=l+(r-l)*k/8
        b=l+(r-l)*(k+1)/8
        pts=[p(x,j,0.) for j in range(n+1) for x in (a,b)]
        w.glass('Wave',pts,[(i,i+1,i+3,i+2) for i in range(0,2*n,2)])
        for t in (3,7,11):
            w.box('Teal',a,b,.074+1.063*cos(t*pi*.5/n),
                  .074+1.076*cos(t*pi*.5/n),p(a,t,.001)[2]-.012,p(a,t,.001)[2]+.012)
    for k in range(9):
        x=l+(r-l)*k/8
        pts=[p(x+dx,j,d) for j in range(n+1)for dx,d in
             ((-.024,-.036),(.024,-.036),(.024,.039),(-.024,.039))]
        faces=[(i+j,i+(j+1)%4,i+(j+1)%4+4,i+j+4) for i in range(0,n*4,4) for j in range(4)]
        faces.extend(((3,2,1,0),tuple(range(n*4,n*4+4))))
        w.trim('Frame',pts,[face[::-1] for face in faces])
        w.box('Frame',x-.028,x+.028,.075,1.15,2.666,2.725)
    w.box('Alu',l-.041,r+.041,1.117,1.173,2.641,2.714)


def _dish(w,x,z):
    n=20
    center=w.p(x,.406,z)
    rim=[w.p(x+.308*cos(i*2*pi/n),.526+.072*sin(i*2*pi/n),z+.254*sin(i*2*pi/n))for i in range(n)]
    w.trim('Frame',[center,*rim],[(0,i+1,(i+1)%n+1)for i in range(n)])
    w.box('Zinc',x-.024,x+.024,.14,.397,z-.21,z-.168)
    w.box('Frame',x-.013,x+.013,.362,.55,z-.211,z+.012)
    w.box('Steel',x-.034,x+.034,.528,.605,z-.029,z+.031)


def galhyeon(w,h):
    assert abs(w.w-16.004027)<.001
    w.skirt('Building',.002,w.w-.002,h-.052,.05)
    w.box('Concrete',0,w.w,.03,.272,3.476,3.692)
    w.box('Steel',0,w.w,.142,.267,h-.109,h-.023)
    # The opposite road panorama was tree-screened. Keep the pre-existing
    # eastern mass and do not infer an entry or a second awning there.
    for l,r,n in ((.254,4.442,4),(4.881,15.72,8)):
        _band(w,l,r,.692,3.303,n,1.534)
        _band(w,l,r,4.311,7.108,n,5.136)
        if n==8:_rail(w,l,r,.594)
        _rail(w,l,r,4.206)
    _awning(w,4.876,15.695)
    _dish(w,4.881+(15.72-4.881)/8,5.327)


def build(obj,component,h,batches):
    key=obj.name
    assert key in KEYS and abs(HEIGHT[key]-h)<.001
    assert obj['floors']==(3 if key==SONG else 2)
    paving=Pavement(obj)
    west=Front(obj,component,paving,FRONTS[key])
    remove_old(key,west,batches)
    if key==SONG:
        east,north=[Front(obj,component,paving,edge) for edge in SONG_NORTH]
        for w in (east,north):remove_old(key,w,batches)
        songwa(west,h)
        _formwork(east,h)
        _atrium(north,h)
        _roof_screen(east,north,h)
    else:
        _south_light(key,Front(obj,component,paving,GAL_SOUTH),batches)
        galhyeon(west,h)
    obj['profile']='songwa_concrete' if key==SONG else 'galhyeon_white'
    obj['front_grade_estimate']=True
