"""Opera Museum Gwacheon. Street parking, garden entrance and south gable.

B_472 only, metres in local ENU. The corner gable, lantern and portico
are detail components over the retained pitched mass. The footprint of
the entrance terrace and stair run is supplied separately for navigation.
"""
from math import ceil, cos, pi, sin

from architecture import block
from frontage_grade import Pavement
from gail_houses import Front, remove_old

KEY = 'B_472'
WEST = ((-275.261,460.458),(-272.914,445.13))
SOUTH = (WEST[1],(-259.385,447.065))
EAST = (SOUTH[1],(-261.248,458.911))
HEIGHT = 10.5
BANDS = (2.697,5.481)


def _masonry(w,eave):
    """Shared physical brick texture with projecting cut-stone floor bands."""
    w.skirt('Ivory',0,w.w,eave-.031,.048)
    w.skirt('Concrete',0,w.w,.107,.071,w.trim)
    w.box('Building',0,w.w,.044,.104,.108,.197)
    for z in BANDS:
        w.box('Zinc',0,w.w,.037,.106,z-.158,z+.082)
        n=ceil(w.w/.649)
        for j in range(n):
            l,r=j*w.w/n,(j+1)*w.w/n
            for y in (z-.243,z-.026):
                w.box('Building',l+.009,r-.009,.062,.156,y,y+.199)
        w.box('Building',0,w.w,.059,.173,z+.174,z+.196)
        w.box('Steel',0,w.w,.087,.144,z-.268,z-.246)
        # End returns terminate on the two unverified side walls.
        for x in (0,w.w-.042):
            w.box('Concrete',x,x+.042,-.071,.14,z-.148,z+.076)
    w.box('Building',0,w.w,.013,.194,eave-.176,eave-.055)
    w.box('Graphite',0,w.w,.016,.219,eave-.079,eave-.003)


def _dark(w,l,r,sill,height,n):
    """Narrow dark ribbon windows with cast returns, drip and layered sash."""
    t=sill+height
    w.panel('Stone',l-.038,r+.038,sill-.055,t+.052,.063)
    w.panel('Obsidian',l,r,sill,t,.082)
    pitch=(r-l)/n
    for i in range(n):
        a=l+pitch*i
        b=a+pitch
        w.panel('Smoked',a+.047,b-.047,sill+.045,t-.044,.101,w.glass)
        w.panel('Shade',a+.045,b-.045,t-.118,t-.044,.106,w.glass)
        if i==n-1:
            for x in (a+.056,b-.076):
                w.box('Graphite',x,x+.019,.112,.144,sill+.051,t-.045)
            w.box('Steel',b-.116,b-.092,.136,.168,sill+.204,sill+.329)
    for j in range(n+1):
        x=l+pitch*j
        w.box('Obsidian',x-.026,x+.026,.079,.161,sill,t)
    for z in (sill,t-.04):
        w.box('Obsidian',l-.022,r+.022,.085,.174,z,z+.04)
    for a in (l-.064,r+.028):
        w.box('Building',a,a+.036,.042,.188,sill-.073,t+.075)
    w.box('Concrete',l-.066,r+.066,.053,.201,t+.019,t+.085)
    w.box('Alu',l-.075,r+.075,.062,.215,sill-.062,sill-.009)
    w.box('Zinc',l-.063,r+.063,.181,.212,sill-.077,sill-.061)


def _garage(w):
    # The panorama shows two dark openings and their shared support. The
    # underlying GIS footprint stays closed and there is no interior route.
    l,m,r=2.557,6.981,11.412
    hi=2.281
    for a,b in ((l,m),(m,r)):
        w.skirt('Shade',a,b,hi,.085)
        w.skirt('Obsidian',a+.224,b-.224,hi-.117,.104)
        w.box('Graphite',a+.162,b-.162,.112,.368,hi-.079,hi+.017)
        w.box('Concrete',a,b,.081,.407,hi+.019,hi+.181)
        w.box('Stone',a+.17,b-.17,.093,.324,hi-.133,hi-.078)
    for x in (l,m,r):
        w.pier('Concrete',x-.197,x+.197,hi+.061,.391)
        w.skirt('Building',x-.183,x+.183,hi+.038,.402,w.trim)
        w.skirt('Stone',x-.191,x+.191,.082,.409,w.trim)
        for z in (.614,1.221,1.828):
            w.panel('Concrete',x-.18,x+.18,z,z+.01,.41,w.trim)


def _canopy(w):
    # Only the rooflet is clear enough to model. Avoid placing a door from
    # the closer, separate roadside address.
    l,r=12.044,14.917
    w.box('Concrete',l,r,.056,.838,2.092,2.184)
    w.box('Graphite',l-.026,r+.026,.044,.867,2.179,2.239)
    w.box('Alu',l-.033,r+.033,.804,.881,2.215,2.248)
    for x in (l+.278,r-.278):
        w.box('Steel',x-.024,x+.024,.059,.138,1.773,2.107)
        # A narrow triangular return under each supporting arm.
        pts=[w.p(u,d,z) for u in (x-.021,x+.021) for d,z in
             ((.131,1.793),(.648,2.094),(.549,2.094),(.131,1.865))]
        w.trim('Graphite',pts,[(0,1,2,3),(7,6,5,4),(4,5,1,0),(5,6,2,1),(6,7,3,2),(7,4,0,3)])


def _marks(w):
    """Only the visible strokes on the pale wall, with no inferred text."""
    from math import cos,radians,sin
    # A broad open arc. Its opening faces the small upper ribbon window.
    n=26
    verts=[]
    for i in range(n+1):
        a=radians(39+282*i/n)
        for r,d in ((.347,.139),(.537,.139),(.537,.061),(.347,.061)):
            verts.append(w.p(1.958+r*cos(a),d,6.668+r*sin(a)))
    faces=[]
    for j in range(0,n*4,4):
        for k in range(4):
            s=(k+1)%4
            faces.append((j+k,j+s,j+4+s,j+4+k))
    faces.extend(((3,2,1,0),tuple(range(n*4,n*4+4))))
    w.trim('Crimson',verts,faces)
    # The lower angular strokes are truncated where the image becomes
    # obscured. Do not extrapolate the rest of the museum's wordmark.
    w.box('Crimson',1.409,1.57,.064,.139,3.195,4.122)
    for a,b,z,t in ((1.42,1.937,4.235,3.699),
                    (1.937,2.247,3.699,4.141),
                    (2.247,2.913,4.141,3.133)):
        w.slope('Crimson',a,b,.062,.141,z,t,.193)


def _upper(w,eave):
    """Small raised light volume with two dark stepped eaves and pale rail."""
    # Reconstruct the same across-roof gradient as architecture.pitched_roof
    # from the retained ridge points. Do not alter the original roof mesh.
    def slope(d):
        return eave-d*w.rise+.032

    l,r,near,far=3.844,7.839,-.763,-3.598
    verts=[w.p(x,d,z) for upper in (False,True) for x,d in
           ((l,near),(r,near),(r,far),(l,far))
           for z in (9.909 if upper else slope(d)-.012,)]
    w.trim('PearlWhite',verts,[(0,3,2,1),(4,5,6,7),(0,1,5,4),
                               (1,2,6,5),(2,3,7,6),(3,0,4,7)])
    for x in (l+.07,r-.127):
        w.box('Building',x,x+.057,near-.028,near+.053,slope(near),9.858)
    for j in range(2):
        z=9.847+j*.286
        a=l-.218+j*.189
        b=r+.218-j*.189
        outer=near+.242-j*.163
        inner=far-.242+j*.163
        w.box('Obsidian',a,b,inner,outer,z,z+.079)
        w.box('Zinc',a+.035,b-.035,inner+.039,outer-.043,z+.079,z+.112)
        w.box('Graphite',a+.178,b-.178,inner+.151,outer-.151,z+.109,z+.295)
    w.box('Obsidian',l+.036,r-.036,far+.021,near-.027,10.42,10.467)
    # Roof1 is the shared desaturated green finish.
    a,b=2.987,9.413
    y=-.268
    floor=slope(y)
    for i in range(9):
        x=a+(b-a)*i/8
        w.box('Steel',x-.074,x+.074,y-.071,y+.074,floor-.029,floor+.061)
        w.box('Roof1',x-.024,x+.024,y-.018,y+.026,floor+.056,floor+.867)
    for h in (.169,.508,.833):
        w.box('Roof1',a-.029,b+.029,y-.038,y+.043,floor+h,floor+h+.042)


# Coordinates in the east wall frame, facing the garden.
TERRACE = (.32,11.32,2.42)
STAIRS = (.32,3.68,4.07)
ARCH_X = 2.


def _lettering(w,sign,mat,left,z,out,width,height):
    from fieldwork import lettering
    for text,ratio,y in (('OPERA',.794,z+height*.55),('MUSEUM',1.,z-height*.55)):
        lettering(sign,lambda s,v,t:w.p(s,-v,t),text,mat,
                  left+width*ratio/2,y,out,width*ratio,height)


def _arch(w,x,z,rx,rz,thick,back,front,mat,full=False):
    """Annular or barrel-vault section with closed ends and inner soffit."""
    count=48 if full else 24
    verts=[]
    faces=[]
    for i in range(count if full else count+1):
        a=i*pi/24
        for offset,d in ((0,front),(thick,front),(thick,back),(0,back)):
            verts.append(w.p(x+(rx+offset)*cos(a),d,z+(rz+offset)*sin(a)))
    for i in range(count):
        j=4*i
        k=(j+4)%len(verts)
        for u in range(4):
            v=(u+1)%4
            faces.append((j+u,j+v,k+v,k+u))
    if not full:
        faces.extend(((3,2,1,0),tuple(range(count*4,count*4+4))))
    w.trim(mat,verts,faces)


def _oculus(w,x,z,r):
    w.glass('Pane0',[w.p(x+r*cos(i*pi/24),.171,z+r*sin(i*pi/24)) for i in range(48)])
    _arch(w,x,z,r-.008,r-.008,.048,.113,.214,'Obsidian',True)
    _arch(w,x,z,r+.035,r+.035,.097,.044,.231,'Building',True)
    _arch(w,x,z,r+.128,r+.128,.033,.041,.183,'Concrete',True)


def _south(w,sign):
    ridge=w.w/2
    assert abs(w.height(ridge)-HEIGHT)<.002
    w.skirt('Ivory',0,w.w,8.294,.051)
    w.skin('Ivory',[w.p(0,.051,8.294),w.p(w.w,.051,8.294),w.p(ridge,.051,10.49)])
    for a,b in ((0,ridge),(ridge,w.w)):
        w.slope('Obsidian',a,b,-.016,.31,w.height(a)-.008,w.height(b)-.008,.177)
        w.slope('Graphite',a,b,.278,.327,w.height(a)-.071,w.height(b)-.071,.028)
    for z in BANDS:
        w.panel('Concrete',0,w.w,z-.26,z+.184,.062)
        for i in range(22):
            for bottom in (z-.25,z-.035):
                w.box('Building',w.w*i/22+.007,w.w*(i+1)/22-.007,.057,.134,bottom,bottom+.201)
        w.box('Steel',0,w.w,.05,.143,z-.284,z-.259)
    # Only the small openings visible above the shrub line below the band.
    for a,b,base,top in ((5.46,5.91,3.68,5.06),(9.28,10.33,3.68,4.11)):
        w.window(a,b,base,top,1,'Graphite','Smoked')
    for x in (2.665,ridge,11.002):
        w.window(x-1.279,x+1.279,6.031,7.819,2,'Graphite','Smoked')
        w.box('Concrete',x-1.376,x+1.376,.037,.256,5.917,5.967)
    _oculus(w,ridge,9.038,.581)
    _lettering(w,sign,'Obsidian',1.586,8.222,.066,2.256,.306)


def _cross_gable(w,west):
    """Terminate the two new pitches where they meet the retained Zinc roof."""
    center=w.w/2
    peak=10.071
    eaves=8.369
    def seam(x):
        # At the east slope the height increases towards the west by the
        # pitch times the projection onto the original cross-roof axis.
        def roof(depth):
            u,v=west.local(*w.p(x,depth,0)[:2])
            return west.height(0)+(2*(HEIGHT-west.height(0))+v*west.rise)+.032
        h=eaves+(peak-eaves)*(1-abs(x-center)/center)
        d=(h-roof(0))/(roof(1)-roof(0))
        assert -5.6<d<0
        return w.p(x,d,h),w.p(x,.357,h),h
    w.skin('Concrete',[w.p(0,.036,8.268),w.p(w.w,.036,8.268),
                       w.p(w.w,.036,eaves),w.p(center,.036,peak),w.p(0,.036,eaves)])
    for a,b in ((0,center),(center,w.w)):
        near,front,ha=seam(a)
        far,right,hb=seam(b)
        w.trim('Zinc',[front,right,far,near])
        w.slope('Obsidian',a,b,.015,.359,ha-.005,hb-.005,.162)
        w.slope('Graphite',a,b,.347,.381,ha-.081,hb-.081,.033)
    # The barrel-shaped rooflight is separate from the west raised volume.
    # Its wall enters the parent slope below both intersecting pitches.
    x=3.146
    z=9.913
    w.box('Ivory',x-1.102,x+1.102,-3.77,-.622,8.51,z)
    for i in range(7):
        y=z-.124*(i+1)
        w.panel('Concrete',x-1.09,x+1.09,y,y+.008,-.611,w.trim)
    w.box('Graphite',x-1.17,x+1.17,-3.84,-.566,z-.029,z+.045)
    _arch(w,x,z,1.062,.463,.039,-3.814,-.594,'Pane2')
    for d in (-3.842,-2.758,-1.672,-.618):
        _arch(w,x,z,1.051,.457,.071,d,d+.067,'Graphite')
    for d in (-3.793,-.584):
        pts=[w.p(x+1.075*cos(i*pi/24),d,z+.476*sin(i*pi/24)) for i in range(25)]
        w.glass('Pane2',pts if d> -1 else pts[::-1])


def _column(w,x,base):
    # Turn the round shafts, plinths and capitals about the ENU vertical.
    profile=[(.322,base),(.322,base+.092),(.27,base+.118),(.241,base+.163),
             (.218,base+.198),(.194,3.814),(.265,3.879),(.281,3.935),
             (.248,3.995),(.334,4.037),(.334,4.136)]
    vertices=[]
    faces=[]
    for r,z in profile:
        i=len(vertices)
        for j in range(24):
            a=j*pi/12
            vertices.append(w.p(x+r*cos(a),2.005-r*sin(a),z))
            if i:
                k=(j+1)%24
                faces.append((i+j-24,i+k-24,i+k,i+j))
    faces.extend((tuple(reversed(range(24))),tuple(range(len(vertices)-24,len(vertices)))))
    w.trim('Building',vertices,faces)


def _portico(w,base):
    x=ARCH_X
    for axis in (x-1.138,x+1.138):
        _column(w,axis,base)
        w.box('Building',axis-.319,axis+.319,.103,2.361,4.096,4.247)
        w.box('Concrete',axis-.352,axis+.352,.078,2.418,4.238,4.287)
        w.box('Building',axis-.391,axis+.391,.071,2.462,4.278,4.355)
    _arch(w,x,4.247,.928,.794,.071,.127,2.376,'Stone')
    _arch(w,x,4.247,.996,.858,.105,.121,2.389,'Building')
    _arch(w,x,4.247,.917,.775,.207,2.356,2.452,'Building')
    _arch(w,x,4.247,.941,.811,.033,2.437,2.473,'Concrete')
    for d in (.13,.68,1.23,1.78,2.335):
        _arch(w,x,4.247,1.097,.959,.021,d,d+.033,'Concrete')


def _ball(w,x,d,z):
    radius=.142
    verts=[w.p(x,d,z-radius)]
    faces=[]
    for j in range(1,8):
        lat=pi*(j/8-.5)
        for i in range(12):
            a=i*pi/6
            verts.append(w.p(x+radius*cos(lat)*cos(a),d-radius*cos(lat)*sin(a),z+radius*sin(lat)))
    verts.append(w.p(x,d,z+radius))
    for i in range(12):
        a,b=i+1,1+(i+1)%12
        faces.extend(((0,b,a),(a+72,b+72,len(verts)-1)))
        for jump in range(0,72,12):
            faces.append((a+jump,b+jump,b+jump+12,a+jump+12))
    w.trim('Building',verts,faces)


def _terrace(w):
    """One external stair with six rises. Sample skirts at every exposed edge."""
    l,r,edge=TERRACE
    a,b,end=STAIRS
    n=6
    base=max(w.grade(a+(b-a)*i/24,end) for i in range(25))+.972
    def side(x,lo,hi,top,reverse):
        for j in range(ceil((hi-lo)/.15)):
            u=lo+j*.15
            v=min(hi,u+.15)
            pts=[w.p(x,d,w.grade(x,d)-.022) for d in (u,v)]
            pts += [w.p(x,d,top) for d in (v,u)]
            w.trim('Concrete',pts[::-1] if reverse else pts)
    w.skirt('Concrete',b,r,base-.069,edge)
    side(l,.012,edge,base-.069,False)
    side(r,.012,edge,base-.069,True)
    w.box('Paving',l,r,.012,edge,base-.073,base)
    for j in range(n):
        front=edge+(j+1)*(end-edge)/n
        back=edge+j*(end-edge)/n
        z=base-.162*j
        w.box('Paving',a,b,back,front,z-.048,z)
        w.box('Building',a,b,front-.029,front,z-.073,z-.047)
        if j<n-1:
            w.box('Concrete',a,b,back,front-.018,z-.162,z-.048)
        else:
            w.skirt('Concrete',a,b,z-.048,front-.018)
        for x in (a,b):
            side(x,back,front,z-(.162 if j<n-1 else .048),x==b)
    for x in (a+.157,b-.157):
        for f in (edge+.142,end-.142):
            z=base if f<3 else base-.81
            w.box('Building',x-.137,x+.137,f-.137,f+.137,z,z+.427)
            w.box('Concrete',x-.153,x+.153,f-.137,f+.137,z+.425,z+.488)
            # Ball-topped stone posts on the ends of the stair and terrace.
            _ball(w,x,f,z+.623)
    for x in (6.218,8.746,r-.173):
        w.box('Building',x-.136,x+.136,edge-.302,edge-.035,base,base+.668)
        w.box('Concrete',x-.151,x+.151,edge-.321,edge-.017,base+.667,base+.702)
        _ball(w,x,edge-.168,base+.833)
    w.box('Concrete',b-.249,r-.172,edge-.243,edge-.108,base+.363,base+.421)
    w.box('Building',b-.249,r-.172,edge-.261,edge-.094,base+.411,base+.484)
    w.box('Building',b-.267,b-.086,edge-.262,edge+.148,base+.319,base+.431)
    return base


def _garden(w,sign,west):
    _cross_gable(w,west)
    w.skirt('Concrete',0,w.w,8.276,.038)
    mid=w.w/2
    # Shallow relief of the squared stone blocks over a continuous bed.
    n=18
    for j in range(17):
        bottom=1.021+j*.522
        for i in range(n):
            l,r=w.w*i/n+.009,w.w*(i+1)/n-.009
            top=min(bottom+.507,8.351+1.7*(1-max(abs(l-mid),abs(r-mid))/mid))
            if top>bottom+.012:
                d=.093+.005*((i+2*j)%4)
                w.box('Building',l,r,.034,d,bottom,top)
    _oculus(w,mid,8.894,.464)
    for l,r in ((.666,2.369),(2.705,4.394)):
        w.window(l,r,5.531,7.743,1,'Graphite','Pane0')
    _lettering(w,sign,'Frame',.795,7.206,.162,1.222,.192)
    w.window(4.98,10.993,5.54,7.747,1,'Obsidian','Pane1')
    for x in (6.165,9.81):
        w.box('Obsidian',x-.054,x+.054,.123,.204,5.551,7.718)
    w.box('Steel',7.974,7.986,.142,.154,5.557,7.722)
    base=_terrace(w)
    w.window(.813,3.213,base+.069,4.061,2,'Obsidian','Smoked')
    for x in (1.921,2.105):
        w.box('Steel',x-.021,x+.021,.169,.257,base+.899,base+1.55)
    _portico(w,base)
    w.window(4.998,10.974,base+.384,4.205,1,'Graphite','Shade')
    for x in (5.691,10.218):
        w.box('Graphite',x-.043,x+.043,.125,.201,base+.402,4.189)
    # Brown textile awning. No temporary furniture or advertising.
    block(w.trim,'Bark',lambda s,v,z:w.p(s,-v,z+.29*v),4.817,11.171,-1.647,-.132,4.76,4.822)
    w.box('Earth',4.817,11.171,1.578,1.651,4.143,4.309)
    w.box('Stone',4.791,11.199,.074,.212,4.72,4.836)


def build(obj,component,h,batches):
    assert obj.name==KEY and obj['floors']==3 and abs(h-HEIGHT)<.001
    surface=Pavement(obj)
    west,south,east=[Front(obj,component,surface,edge) for edge in (WEST,SOUTH,EAST)]
    assert abs(west.w-15.506644)<.001 and abs(east.w-11.991601)<.001
    assert abs(south.w-13.666677)<.001 and abs(west.height(0)-8.295)<.003
    ridge=[-west.local(x,y)[1] for v in obj.data.vertices
           for x,y,z in (v.co+obj.location,) if abs(z-h)<.003]
    assert ridge and min(ridge)>6.7 and max(ridge)<7.0
    west.rise=(h-west.height(0))/(sum(ridge)/len(ridge))
    for wall in (west,south,east):
        remove_old(KEY,wall,batches)
    _masonry(west,west.height(0))
    _garage(west)
    _canopy(west)
    for x,z in ((4.14,6.039),(8.574,6.039),(8.574,3.237)):
        _dark(west,x-.941,x+.941,z,1.423,2)
    _marks(west)
    _upper(west,west.height(0))
    sign=component('Sign')
    _south(south,sign)
    _garden(east,sign,west)
    obj['profile']='opera_garden'
    obj['front_grade_estimate']=True
