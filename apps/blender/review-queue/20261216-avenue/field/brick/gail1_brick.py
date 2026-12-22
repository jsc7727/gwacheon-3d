"""Gail 1-ro 29 & 30. Measured plan runs and photographic elevations.

Only the exterior fittings are added. The pre-existing diagonally pitched
roof on 29 and the flat combined shell on 30 remain as supplied. The two
roof discrepancies and the sign location are recorded in the review file.
"""
from math import ceil, cos, dist, pi, sin

from frontage_grade import Pavement
from gail_blue import Run, strip


RED, WHITE = KEYS = ('B_14192','B_423')
HEIGHT = {RED:4.9, WHITE:7.4}
BASE = {RED:(9,8,4,3,5), WHITE:(14,13,9,8,5,4,3,15)}
# The ridge bisector renumbers mesh vertices and splits the northern edge.
# Find its original endpoints again after the roof has been processed.
XY = {RED:{4:(-330.432,704.670),3:(-327.229,712.577),9:(-336.519,716.341),8:(-339.722,708.434)},
       WHITE:{9:(-331.753,747.637),8:(-333.061,737.854),5:(-324.308,736.975),
              4:(-324.653,734.734),3:(-321.495,734.226),15:(-321.025,736.307),
              14:(-314.458,735.579)}}


def frames(obj,component):
    points = [v.co for v in obj.data.vertices if abs(v.co.z)<.001]
    anchors = {}
    for i,xy in XY[obj.name].items():
        def offset(v):
            return dist(xy,(obj.location.x+v.x,obj.location.y+v.y))
        p = min(points,key=offset)
        assert offset(p)<.002,(obj.name,i)
        anchors[i] = p
    pavement = Pavement(obj)
    ids = list(anchors)
    return {i:Run(anchors[i],anchors[j],obj,component,pavement)
            for i,j in zip(ids,ids[1:])}


def slant(f,mat,a,b,h0,h1,t,d):
    f.detail(mat,[f.point(x,-d,z) for x,z in ((a,h0),(b,h1),(b,h1+t),(a,h0+t))])


def brick(f):
    # Long red brick and strongly contrasting bed joints in the November views.
    f.pane('Curb',0,f.w,0,3.73,.034)
    f.pane('DarkBrick',0,f.w,0,.097,.049)
    step = f.w/round(f.w/.56)
    for j in range(32):
        b = .087+j*.114
        for i in range(ceil(f.w/step)+1):
            left = step*(i-.5*(j%2))
            l,r = max(0,left)+.006,min(f.w,left+step)-.006
            if r-l<.04:
                continue
            k = (i*7+j*19+i*j)%23
            f.pane('Brick' if k<17 else 'Clay',l,r,b+.003,b+.106,.053 if k%3 else .058)


def brow(f,l,r,top,d):
    # Shallow dark metal hoods over each window, with folded edges.
    f.box('DarkBrick',l,r,top,top+.079,.071,d)
    f.box('Graphite',l-.01,r+.01,top-.019,top+.053,d-.047,d+.018,True)
    for x in (l+.085,r-.085):
        f.box('Steel',x-.021,x+.021,top-.174,top+.011,.077,.159,True)
        f.detail('Graphite',[f.point(x,-u,z) for u,z in
                             ((.113,top-.17),(d-.039,top),(.113,top))])


def sign_number(f,text,x,z,depth):
    f.box('Blue',x-.146,x+.146,z-.119,z+.119,depth-.05,depth,True)
    f.box('Frame',x-.116,x+.116,z+.062,z+.07,depth-.004,depth+.006,True)
    f.text(text,'Frame',x,z-.023,depth+.014,.184,.113)


def end_siding(f):
    """Inset a shallow plank triangle under the retained diagonal shell.

    The matching end profiles indicate the observed ridge axis without
    cutting the registered body or drawing a second roof over the old one.
    """
    peak = f.w/2
    f.skin('Earth',[f.point(x,-.096,z) for x,z in ((0,3.68),(f.w,3.68),(peak,4.164))])
    for i in range(1,91):
        x = f.w*i/91
        z = 3.68+.484*(1-abs(x/peak-1))
        f.pane('DarkBrick',x-.007,x+.007,3.676,z,.104)
    f.box('DarkBrick',0,f.w,3.655,3.695,.044,.117,True)
    for a,b,u,v in ((-.149,peak,3.674,4.142),(peak,f.w+.146,4.142,3.674)):
        slant(f,'DarkBrick',a,b,u,v,.108,.199)
        slant(f,'Graphite',a,b,u+.105,v+.105,.034,.205)
        # Return to wall along the soffit. Give the rake a real underside.
        f.detail('DarkBrick',[f.point(x,-d,z) for x,d,z in
                              ((a,.064,u),(b,.064,v),(b,.199,v),(a,.199,u))])


def east_opening(f):
    # 1211805302 and 1211805308. The fence masks the sill and no handle
    # can be located. Draw one tall shaded panel, not a navigable door.
    l,r = 4.39,5.77
    f.pane('Obsidian',l-.064,r+.064,.201,2.926,.086)
    f.sheet('Smoked',l,r,.258,2.842,.109)
    for x in (l,r):
        f.box('Graphite',x-.039,x+.039,.206,2.891,.076,.166)
    for z in (.222,2.843):
        f.box('Graphite',l-.051,r+.051,z,z+.053,.083,.175)
    brow(f,3.94,6.188,2.973,.508)
    # Pale disk to the right of the opening. No function assigned.
    for mat,d,radius in (('Graphite',.089,.131),('Curb',.098,.104)):
        f.detail(mat,[f.point(7.202+radius*cos(i*pi/8),-d,2.734+radius*sin(i*pi/8))
                      for i in range(16)],[(0,i,i+1) for i in range(1,15)])


def rainwater(f):
    # The downpipe at the left of the north face turns out under the eave.
    # No trench, ground obstacle or connection to the public drain.
    x = .163
    f.box('DarkBrick',x-.056,x+.056,0,3.209,.077,.179,True)
    for z in (.369,1.748,3.078):
        f.box('Steel',x-.072,x+.072,z,z+.033,.048,.192,True)
    for u in (-.056,.056):
        f.detail('DarkBrick',[f.point(x+u,-d,z) for d,z in
                 ((.077,3.209),(.179,3.209),(.439,3.556),(.331,3.556))],
                 [(0,1,2,3) if u<0 else (3,2,1,0)])
    for a,b in ((.077,.331),(.179,.439)):
        f.detail('DarkBrick',[f.point(x+u,-d,z) for u,d,z in
                 ((-.056,a,3.209),(.056,a,3.209),(.056,b,3.556),(-.056,b,3.556))],
                 [(0,1,2,3) if a>.1 else (3,2,1,0)])
    f.box('DarkBrick',x-.085,x+.085,3.511,3.614,.291,.461,True)


def red(walls):
    f,g = walls[3],walls[9]
    assert abs(f.w-10.024)<.003 and abs(g.w-8.531)<.002
    east = walls[4]
    assert abs(east.w-8.531)<.002
    for face in (f,g,east):
        brick(face)
    for face in (g,east):
        end_siding(face)
    east_opening(east)
    rainwater(f)
    # The northern eave is horizontal in the photograph. Retain the sealed
    # roof above it. The flashing is its own part under the original ridge.
    f.box('DarkBrick',-.225,f.w+.247,3.543,3.766,.035,.443)
    f.box('Graphite',-.236,f.w+.253,3.739,3.795,.352,.466,True)
    f.windows(.953,2.302,1.302,2.861,2)
    brow(f,.352,2.753,2.944,.454)
    # Slender white vertical boards cover the lower part of the left pane.
    for j in range(11):
        x = .986+j*.129
        f.box('Frame',x-.058,x+.058,1.435,1.908,.158,.229,True)
        f.detail('PearlWhite',[f.point(x+u,-.231,z) for u,z in
                               ((-.058,1.907),(.058,1.907),(0,1.97))])
    for z in (1.46,1.823):
        f.box('Alu',.906,2.346,z,z+.043,.118,.169,True)
    f.windows(4.369,5.569,1.543,2.087,2)
    brow(f,4.024,5.902,2.262,.372)
    # Narrow dark sidelight to the left of the pale slab door.
    f.pane('Curb',6.757,8.285,0,3.537,.076)
    f.pane('Obsidian',7.012,8.072,0,2.89,.094)
    f.pane('Smoked',7.067,7.243,0,2.823,.126)
    f.pane('Frame',7.284,8.034,0,2.829,.151)
    for x in (7.037,7.265,8.049):
        f.box('PearlWhite',x-.023,x+.023,0,2.863,.099,.187)
    f.box('Frame',7.011,8.077,2.815,2.879,.092,.187)
    f.box('Graphite',7.244,7.31,.935,1.111,.185,.206,True)
    f.box('Alu',7.269,7.421,1.014,1.045,.19,.244,True)
    f.foot('Green',6.961,8.107,.022,.106,.471,follow=True,accent=True)
    brow(f,6.584,8.432,2.959,.598)
    f.box('DarkBrick',7.431,7.606,3.148,3.346,.083,.211,True)
    f.box('Light',7.448,7.589,3.107,3.169,.128,.204,True)
    sign_number(f,'29',6.297,1.943,.176)
    f.box('Alu',6.133,6.468,1.534,1.745,.061,.151,True)
    f.box('Graphite',6.181,6.414,1.667,1.693,.147,.166,True)
    for x in (2.071,4.101):
        g.windows(x,x+1.031,2.295,2.874,2)
        brow(g,x-.253,x+1.542,2.973,.372)
    g.stem(.723,0,1.701,.034)
    g.box('Zinc',.607,.837,1.473,1.821,.068,.201,True)
    g.box('Obsidian',.632,.809,1.603,1.769,.192,.224,True)
    for x in (3.401,5.031):
        g.box('Alu',x-.042,x+.042,3.767,3.823,.106,.158,True)


def roof_seams(f,batches):
    """Intersect each standing seam with the retained metal roof triangles.

    Do not extrapolate the north eave height or extend above the ridge.
    """
    verts,faces = batches[(RED,'Roof','Zinc')]
    for i in range(18):
        x = (i+.5)*f.w/18
        for face in faces:
            hits = []
            for a,b in zip(face,(*face[1:],face[0])):
                p,q = verts[a],verts[b]
                u = (p[0]-f.x)*f.c+(p[1]-f.y)*f.s
                v = (q[0]-f.x)*f.c+(q[1]-f.y)*f.s
                if min(u,v) <= x < max(u,v):
                    t = (x-u)/(v-u)
                    y = (p[1]+t*(q[1]-p[1])-f.y)*f.c-(p[0]+t*(q[0]-p[0])-f.x)*f.s
                    hits.append((y,p[2]+t*(q[2]-p[2])))
            if len(hits)!=2:
                continue
            (y,z),(v,w) = sorted(hits)
            if min(z,w)>=4.875:
                continue
            if max(z,w)>4.875:
                cut = y+(v-y)*(4.875-z)/(w-z)
                if z>w:
                    y,z = cut,4.875
                else:
                    v,w = cut,4.875
            if v-y<.026:
                continue
            f.detail('Graphite',[f.point(x+dx,dy,h+dh)
                                for dy,h in ((y,z),(v,w))
                                for dx,dh in ((-.026,.001),(0,.021),(.026,.001))],
                     [(0,1,4,3),(1,2,5,4)])


def lattice(f,l,r,b,t,d,pitch=.127):
    """Two families of diagonal battens clipped at the rail boundaries."""
    for reverse in (True,False):
        depth = d+.006 if reverse else d
        n = ceil((r-l+t-b)/pitch)
        for i in range(1,n):
            intercept = l+i*(r-l+t-b)/n
            a,c = max(l,intercept-t+b),min(r,intercept)
            if c-a<.027:
                continue
            z0,z1 = (intercept-a,intercept-c)
            y,v = (t-z0,t-z1) if reverse else (b+z0,b+z1)
            slant(f,'PearlWhite',a,c,y-.016,v-.016,.032,depth)


def railing(f,l,r,z,d):
    for x in (l,r):
        f.box('Frame',x-.037,x+.037,z,z+.859,d-.053,d+.047,True)
        f.box('PearlWhite',x-.055,x+.055,z+.83,z+.889,d-.061,d+.054,True)
    for t in (z+.024,z+.723):
        f.box('Frame',l,r,t,t+.064,d-.051,d+.057,True)
    lattice(f,l+.027,r-.027,z+.075,z+.742,d)


def column(f,x,d,b,t,wide=False):
    # Radial facets and alternating flute depths rather than a flat stripe.
    radius = .158 if wide else .102
    rings = [(b,1.49),(b+.078,1.49),(b+.117,1.16),(b+.152,1.16),
             (b+.181,1),(t-.363,1),(t-.311,1.161),(t-.098,1.24),(t-.054,1.49),(t,1.49)]
    n = 20
    verts = [f.point(x+u*cos(i*2*pi/n),-d+u*sin(i*2*pi/n),z)
             for j,(z,scale) in enumerate(rings) for i in range(n)
             for u in [radius*scale*(.94 if i%2 and j in (4,5,6,7) else 1)]]
    faces = []
    for j in range(len(rings)-1):
        for i in range(n):
            a,c = j*n+i,j*n+(i+1)%n
            faces.append((a,c,c+n,a+n))
    f.detail('Frame',verts,faces)
    f.box('PearlWhite',x-.197,x+.197,t-.082,t+.01,d-.185,d+.185,True)
    if not wide:
        for side in (-1,1):
            v = x+.118*side
            f.detail('Frame',[f.point(v+rad*cos(i*pi/9),-d-.144,t-.151+rad*sin(i*pi/9))
                              for i in range(19) for rad in (.036,.069)],
                     [(i,i+1,i+3,i+2) for i in range(0,36,2)])


def gable(f,mid,w,b,t,d):
    a,c = mid-w/2,mid+w/2
    f.skin('Concrete',[f.point(x,-d,z) for x,z in ((a,b),(c,b),(mid,t))])
    for left,right,u,v in ((a,mid,b,t),(mid,c,t,b)):
        for mat,off,thick,depth in (('Frame',-.006,.104,.023),('PearlWhite',.107,.04,.047),
                                    ('DarkBrick',.153,.052,.053)):
            slant(f,mat,left,right,u+off,v+off,thick,d+depth)
    # Clip the grille into the triangular pediment using two sloping sides.
    for side in (-1,1):
        for i in range(1,ceil(w/.103)):
            x = a+i*.103
            slope = (t-b)*2/w
            y = (t-b-abs(x-mid)*slope)
            if y < .021:
                continue
            # Each rising strip ends where it meets the rake at the far side.
            near,far = (x-a,c-x) if side>0 else (c-x,x-a)
            dy = slope*min(near/(1-slope),far/(1+slope))
            if dy < .02:
                continue
            ends = sorted(((x,b),(x+side*dy,b+dy)))
            slant(f,'Frame',ends[0][0],ends[1][0],ends[0][1],ends[1][1],.031,
                  d+(.012 if side==1 else .017))


def porch(f,x,sign):
    # The provisional signed portico and the numbered southern stair have
    # different columns. Do not turn either into a traversable route.
    top = .594
    a,c = x-1.441,x+1.441
    f.box('Frame',a,c,.423,top,.066,.911)
    f.box('DarkBrick',x-.944,x+.944,top,3.311,.064,.12)
    f.sheet('Smoked',x-.866,x+.866,top+.018,3.212,.162)
    for dx in (-.883,0,.883):
        f.box('Obsidian',x+dx-.033,x+dx+.033,top,3.233,.137,.205)
    f.box('Graphite',x-.891,x+.891,2.849,2.906,.137,.199)
    for dx in (-.093,.093):
        f.box('Alu',x+dx-.014,x+dx+.014,1.336,2.063,.183,.244,True)
    for u in (a+.15,c-.15):
        if sign:
            f.box('Frame',u-.092,u+.092,top,3.702,.607,.805)
            for z in (top,1.291,3.125,3.574):
                f.box('PearlWhite',u-.132,u+.132,z,z+.095,.578,.832,True)
        else:
            column(f,u,.705,top,3.698,True)
    f.box('Frame',a-.099,c+.099,3.658,3.858,.032,1.028)
    f.box('PearlWhite',a-.136,c+.136,3.844,3.909,.033,1.071)
    gable(f,x,3.221,3.906,4.746,1.019)
    if not sign:
        # Projecting roof over the numbered porch. Follow the decorative
        # pediment without covering the address plate on the right column.
        for a1,c1,z0,z1 in ((x-1.6105,x,4.111,4.951),(x,x+1.6105,4.951,4.111)):
            f.detail('DarkBrick',[f.point(u,-d,z) for u,d,z in
                        ((a1,1.072,z0),(c1,1.072,z1),(c1,.021,z1),(a1,.021,z0))])
        for u in (x-1.586,x+1.586):
            f.box('PearlWhite',u-.044,u+.044,3.887,4.12,.023,1.023,True)
        for u in (x-1.291,x+1.291):
            # Fluted collars sit on the existing round columns.
            f.box('PearlWhite',u-.173,u+.173,3.216,3.264,.535,.875,True)
            for j in range(20):
                angle = j*pi/10
                v,d = u+.189*cos(angle),.705+.189*sin(angle)
                f.box('Frame',v-.013,v+.013,3.234,3.627,d-.013,d+.013,True)
        for u in (x-.813,x+.813):
            f.box('Graphite',u-.01,u+.01,3.438,3.67,.826,.848,True)
            f.box('DarkBrick',u-.072,u+.072,3.272,3.455,.771,.905,True)
            f.box('Light',u-.048,u+.048,3.299,3.418,.887,.916,True)
    if sign:
        for dx in (-.826,.826):
            f.box('Graphite',x+dx-.009,x+dx+.009,3.407,3.677,.913,.937,True)
        f.box('Curb',x-1.13,x+1.13,2.948,3.46,.881,.981,True)
        f.text('숲속의 옹달샘','Obsidian',x,3.218,1.019,2.094,.293)
    else:
        sign_number(f,'30',c-.15,2.519,.914)
    # Six treads rising from a sampled street edge. All riser bottoms
    # extend to the local TIN and the landing stays horizontal.
    n = 6
    stairs = .25
    edge = .908+n*stairs
    base = max(f.floor(x+dx,edge) for dx in (-.907,0,.907))
    for j in range(n):
        d = edge-j*stairs
        t = base+(top-base)*(j+1)/n
        f.foot('Curb' if sign else 'Concrete',x-.949,x+.949,t,d-stairs,d)
        f.box('Earth' if sign else 'Stone',x-.951,x+.951,t-.034,t+.002,d-.031,d+.01,True)
    for dx in (-.911,.911):
        for z in (.164,.839):
            f.detail('Frame',[f.point(x+dx+u,-d,t+z+v) for u in (-.03,.03)
                       for d,t in ((.866,top),(edge,base+.102)) for v in (0,.055)],
                     [(0,2,3,1),(4,5,7,6),(1,3,7,5),(0,4,6,2)])
        for j in range(n+1):
            d = edge-j*stairs
            t = base+(top-base)*min(n,j+1)/n
            f.box('Frame',x+dx-.032,x+dx+.032,t-.018,t+.891,d-.033,d+.033,True)
        if not sign:
            stair_screen(f,x+dx,top,base)


def stair_screen(f,x,top,base):
    """Diagonal strips clipped in the sloping plane of the two stair rails."""
    near,far = .884,2.393
    height = .624
    width = far-near
    def point(u,v,side):
        depth = near+u
        z = top+(base+.102-top)*(depth-.866)/(2.408-.866)
        return f.point(x+side,-depth,z+.212+v)
    for direction in (-1,1):
        count = ceil((width+height)/.142)
        for j in range(1,count):
            k = (width+height)*j/count
            a,b = max(0,k-height),min(width,k)
            c,d = k-a,k-b
            if direction<0:
                c,d = height-c,height-d
            strip = [point(u,v,direction*.005+normal) for normal in (-.005,.005)
                     for u,v in ((a,c-.016),(b,d-.016),(b,d+.016),(a,c+.016))]
            f.detail('PearlWhite',strip,[(0,1,2,3),(7,6,5,4),(0,4,5,1),
                                        (1,5,6,2),(2,6,7,3),(3,7,4,0)])


def sky(f):
    # Two roof lights on the brown slope seen on the right of the number.
    # The actual upper slab remains behind this steep apron.
    def pos(x,u,lift=0):
        return f.point(x,-1.049+.97*u-lift,4.032+2.214*u)
    def quad(mat,a,c,b,t,lift):
        f.detail(mat,[pos(x,u,lift) for x,u in ((a,b),(c,b),(c,t),(a,t))])
    for i in range(16):
        b,t = i/16,(i+1)/16
        quad('DarkBrick',0,f.w,b,t,.002)
        quad('Earth',0,f.w,b,b+.009,.008)
        for j in range(30):
            x = f.w*(j+.25+.5*(i%2))/30
            quad('Stone',x,x+.011,b+.009,t,.008)
    for x in (1.646,4.787):
        quad('Graphite',x-.523,x+.523,.431,.824,.042)
        quad('Pane2',x-.451,x+.451,.475,.783,.056)
        quad('Steel',x-.478,x+.478,.56,.597,.072)
        for a,c in ((x-.561,x-.487),(x+.487,x+.561)):
            # Reveals along the skylight turn back into the tiled apron.
            quad('Zinc',a,c,.407,.839,.081)
            for y in (a,c):
                f.detail('Graphite',[pos(y,u,d) for u,d in
                         ((.407,.006),(.839,.006),(.839,.081),(.407,.081))])
        quad('Alu',x-.525,x+.525,.413,.439,.087)
    # The lower eave casts a continuous shadow below the two roof lights.
    f.box('DarkBrick',.002,f.w-.002,3.946,4.074,1.018,1.092,True)


def terrace(f,l,r,parts,high):
    # Recess illusion: the front glass sits behind the deck and railing.
    f.box('Building',l,r,.398,.596,.065,.788)
    f.pane('Shade',l,r,0,.406,.071)
    f.box('PearlWhite',l,r,3.872,4.046,.042,1.053)
    for j in range(parts):
        a,c = l+(r-l)*j/parts,l+(r-l)*(j+1)/parts
        f.windows(a+.153,c-.153,.801,3.62,2 if high else 1)
        railing(f,a+.162,c-.162,.596,.733)
        mid = (a+c)/2
        f.box('Graphite',mid-.009,mid+.009,3.662,3.894,.489,.508,True)
        f.box('DarkBrick',mid-.073,mid+.073,3.517,3.692,.418,.576,True)
        f.box('Light',mid-.049,mid+.049,3.539,3.666,.567,.582,True)
    for j in range(parts+1):
        x = l+.081+(r-l-.162)*j/parts
        column(f,x,.661,.596,3.876)
    if high:
        for j in range(parts):
            a,c = l+(r-l)*j/parts,l+(r-l)*(j+1)/parts
            f.windows(a+.155,c-.157,4.269,6.781,2)
            railing(f,a+.105,c-.105,4.133,.597)
        for j in range(parts+1):
            x = l+.08+(r-l-.16)*j/parts
            column(f,x,.584,4.012,6.927)
        f.box('PearlWhite',l,r,6.89,7.014,.051,.893)
        f.detail('DarkBrick',[f.point(x,-d,z) for x,d,z in
                  ((l,.946,7.008),(r,.946,7.008),(r,.071,7.336),(l,.071,7.336))])
        f.box('Graphite',l,r,6.954,7.049,.875,.955,True)


def white(walls):
    for i,f in walls.items():
        f.pane('Building',0,f.w,0,7.354,.042)
        f.box('PearlWhite',0,f.w,7.282,7.394,.035,.129)
    left,right,center,west = (walls[i] for i in (8,15,4,9))
    assert abs(center.w-3.199)<.005 and abs(left.w-8.797)<.002
    terrace(left,.082,left.w-.311,3,True)
    terrace(right,.335,right.w-.105,2,False)
    sky(right)
    porch(center,center.w*.5,False)
    for i in (3,5):
        f = walls[i]
        f.windows(.281,f.w-.268,.934,3.285,2)
        railing(f,.195,f.w-.195,.58,.214)
    # Keep the r1 sign, backing and collision geometry pending relocation
    # evidence. June views show glazing but no legible sign on this face.
    porch(west,west.w*.486,True)
    for l,r in ((.471,3.065),(6.482,9.361)):
        west.windows(l,r,.987,3.46,2)
        west.box('Building',l-.159,r+.155,.413,.596,.063,.639)
        railing(west,l-.085,r+.067,.59,.591)
    # 1211805288 looking NE: two wide upper lights flank one narrow
    # vertical slot. No balcony rail; leave clearance above the r1 sign.
    for l,r,sill in ((.958,3.647,4.592),(4.471,5.169,5.115),(6.012,9.102,4.592)):
        west.windows(l,r,sill,6.676,1)
    west.box('Frame',.08,west.w-.071,6.909,7.051,.038,.71)
    west.box('DarkBrick',.061,west.w-.052,7.041,7.126,.031,.745)


def build(obj,component,h,batches):
    key = obj.name
    assert key in KEYS and abs(h-HEIGHT[key])<.001
    assert obj['floors']==(1 if key==RED else 2)
    walls = frames(obj,component)
    strip(key,list(walls.values()),batches)
    if key == RED:
        red(walls)
        roof_seams(walls[3],batches)
    else:
        white(walls)
    obj['profile'] = 'gail1_brick_29' if key==RED else 'gail1_terrace_30'
    obj['front_grade_estimate'] = True
    obj['street_walls'] = len(walls)
