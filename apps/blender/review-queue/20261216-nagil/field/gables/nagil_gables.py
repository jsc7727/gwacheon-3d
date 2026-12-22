"""Street-facing details at 129 and 131 Gwacheon-daero 6na-gil.

Coordinates are directed ground edges from the address layer in local ENU
metres. Cladding follows the real stepped frontage. No. 129 receives a true
gable at its registered height. No. 131 retains the flat roof and parapet.
"""
from math import ceil, cos, hypot, pi, sin
from copy import copy

from architecture import block

from daondang import entry, sash
from frontage_grade import Pavement
from lane6_shops import Street
from lane12_panels import clear


CHU, OSU = KEYS = ('B_13391', 'B_14234')
CHU_NE = ((258.944,-247.162),(250.505,-242.652))    # 5 to 4
CHU_NW = (CHU_NE[1],(245.464,-252.085))            # 4 via 3 to 9
CHU_NOTCH = (CHU_NW[1],(244.117,-251.365))         # 9 to 13
CHU_END = (CHU_NOTCH[1],(242.009,-255.298))       # 13 to 12
OSU_NE = ((245.604,-239.717),(235.705,-234.452))  # 12 via 9 to 8
OSU_NW = (OSU_NE[1], (229.879,-245.405))          # 8 to 4
CHU_REAR=(CHU_END[1],(251.8,-260.531))
CHU_EAST=(CHU_REAR[1],CHU_NE[0])
EAVE=9.124


class Elevation(Street):
    def stone(self, l, r, b, t, cols, rows, material='Building'):
        """Thin return at the exposed edge of each tile over a recessed bed."""
        self.panel('Concrete',l,r,b,t,.029)
        for i in range(cols):
            a = l+(r-l)*i/cols+.004
            c = l+(r-l)*(i+1)/cols-.004
            for j in range(rows):
                z = b+(t-b)*j/rows+.004
                y = b+(t-b)*(j+1)/rows-.004
                d = .047+.0008*((i*7+j*13)%5)
                pts = [self.p(x,v,h) for x,v,h in (
                    (a,d,z),(c,d,z),(c,d,y),(a,d,y),(a,.031,z),(c,.031,z),(c,.031,y))]
                self.skin(material,pts,[(0,1,2,3),(4,5,1,0),(1,5,6,2)])

    def standing_seams(self,l,r,b,t,top=None):
        """Dark vertical folded sheet, optionally trimmed under a rake."""
        h = top or (lambda x:t)
        n = max(1,round((r-l)/.316))
        for i in range(n):
            a=l+(r-l)*i/n
            c=l+(r-l)*(i+1)/n
            p=[self.p(x,.072,z) for x,z in ((a,b),(c,b),(c,h(c)),(a,h(a)))]
            self.skin('Obsidian' if i%4 else 'Stone',p)
            self.box('Graphite',a,a+.025,.066,.104,b,min(h(a),h(a+.025))-.009)
            self.box('Steel',a+.003,a+.009,.101,.111,b+.005,min(h(a),h(a+.012))-.014)

    def reveal(self,l,r,b,t,lights=(0,1),blind=None):
        """Black aluminium sash with a flashed head and separate sill."""
        self=copy(self)
        self.x,self.y,_=self.p(0.,.055,0.)
        sash(self,l,r,b,t,lights,blind)
        for x in (l-.052,r+.021):
            self.box('Graphite',x,x+.032,.047,.164,b-.031,t+.036)
        self.box('Alu',l-.066,r+.066,.04,.196,t+.021,t+.061)
        self.box('Zinc',l-.068,r+.068,.179,.204,t+.017,t+.035)
        self.box('Steel',l-.061,r+.061,.043,.196,b-.124,b-.068)

    def jamb(self,l,r,t,depth,mat):
        self.pier(mat,l,r,t,depth)
        for x in (l+.023,r-.036):
            self.box('Zinc',x,x+.013,depth-.014,depth+.014,self.grade(x,depth)-.018,t-.014)
        for j in range(1,ceil(t/.671)):
            z=j*.671
            if z+.014<t:
                self.panel('Concrete',l+.005,r-.005,z,z+.01,depth+.003,self.trim)


def zinc_return(w, l, r, eave, top, depth, seams):
    """An attached folded sheet below the flat roof. Top and foot are level."""
    def point(x, z, extra=0.):
        d = depth+(.059-depth)*(z-eave)/(top-eave)
        return w.p(x,d+extra,z)
    for j in range(seams):
        x=l+(r-l)*j/seams
        y=l+(r-l)*(j+1)/seams
        w.skin('Obsidian' if j%3 else 'Graphite',
               [point(x,eave),point(y,eave),point(y,top),point(x,top)])
        pts=[point(u,z,e) for z in (eave,top) for u,e in
             ((x,.024),(x+.022,.024),(x+.022,-.003),(x,-.003))]
        w.trim('Zinc',pts,[(0,1,5,4),(1,2,6,5),(3,0,4,7),(4,5,6,7)])
    for x,reverse in ((l,False),(r,True)):
        side=[w.p(x,.026,eave),point(x,eave),point(x,top),w.p(x,.026,top)]
        w.trim('Graphite',side[::-1] if reverse else side)
    w.box('Obsidian',l,r,.05,depth+.06,eave-.117,eave+.021)
    w.box('Zinc',l,r,depth-.031,depth+.078,eave-.15,eave-.106)


def chu_gable(w, h):
    eave,peak,mid=EAVE,h-.047,w.w*.5
    def rake(x):
        return peak-abs(x-mid)*(peak-eave)/mid
    for l,r in ((0.,mid),(mid,w.w)):
        a,b=rake(l),rake(r)
        # The black roof edge has an underside, fascia, raised drip and cap.
        for mat,d,t,z,height in (('Obsidian',.037,.433,-.034,.19),
                                ('Graphite',.392,.501,.023,.111),
                                ('Zinc',.489,.524,.031,.035)):
            w.slope(mat,l,r,d,t,a+z,b+z,height)
    w.skin('Frame',[w.p(x,.053,z) for x,z in ((0,eave-.002),(w.w,eave-.002),(mid,peak-.002))])
    # Horizontal tile joints follow the exposed triangle.
    for j in range(1,8):
        z=eave+j*.396
        x=mid*(z-eave)/(peak-eave)
        w.panel('Concrete',x+.051,w.w-x-.051,z,z+.009,.056)
    for i in range(1,15):
        x=w.w*i/15
        w.panel('Concrete',x-.004,x+.004,eave,rake(x)-.146,.057)

    # 1211808065: the lower left opening is above the base and the
    # second vertical strip is inboard of the right corner.
    l,r=1.014,3.086
    w.standing_seams(l,r,1.139,eave,lambda x:rake(x)-.203)
    for b,t in ((1.247,2.427),(4.081,5.314),(6.849,8.436)):
        w.reveal(l+.118,r-.123,b,t,(0,.684,1))
    # The attic light follows the pitch but stops clear of the rake.
    a,b=l+.128,r-.131
    low=8.928
    left,right=rake(a)-.377,rake(b)-.377
    w.glass('Pane3',[w.p(x,.146,z) for x,z in ((a,low),(b,low),(b,right),(a,left))])
    w.slope('Obsidian',a,b,.105,.221,left+.076,right+.076,.086)
    w.box('Obsidian',a-.016,b+.038,.099,.229,low-.082,low+.014)
    for x,t in ((a,left),(a+.693*(b-a),left+.693*(right-left)),(b,right)):
        w.box('Graphite',x-.025,x+.025,.121,.218,low,t+.036)
    w.box('Zinc',a-.017,b+.037,.188,.244,low-.089,low-.066)
    l,r=6.507,7.659
    w.standing_seams(l,r,2.721,9.396)
    for b,t in ((3.767,5.087),(6.512,7.969)):
        w.reveal(l+.078,r-.078,b,t,(0,1))
    for x in (l+.016,r-.031):
        w.box('Zinc',x,x+.014,.061,.133,2.922,9.385)


def rainpipe(w,x,top):
    # Pale downpipe and narrow clips on the near corner.
    d,r=.134,.048
    n=12
    lower=w.grade(x,d)+.065
    for b,t,rad,mat in [(lower,top,r,'Frame')]+[
        (u,u+.043,.058,'Alu') for u in (.39,2.583,5.591,8.475)]:
        pts=[w.p(x+rad*cos(i*2*pi/n),d-rad*sin(i*2*pi/n),z)
             for z in (b,t) for i in range(n)]
        faces=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
        faces+=[tuple(reversed(range(n))),tuple(range(n,2*n))]
        w.trim(mat,pts,faces)
    w.box('Frame',x-.061,x+.061,.043,.218,top-.084,top+.037)


def chuwon(front, flank, notch, end, h):
    w=front
    w.skirt('Curb',0,w.w,.313,.048)
    w.stone(0,w.w,.313,EAVE,15,18,'PearlWhite')
    chu_gable(w,h)
    # A two-light glazed entry, not a door at each vertical strip.
    entry(w,(6.278,7.325,8.413),2.514,door=0)
    w.box('Obsidian',3.098,9.266,.047,.431,2.475,2.891)
    w.box('Zinc',3.098,9.266,.386,.452,2.882,2.922)
    w.box('Graphite',3.12,9.245,.044,.359,2.438,2.493)
    for i in range(15):
        x=3.286+i*.401
        w.box('Graphite',x,x+.011,.424,.439,2.493,2.878)
    # The dark plate is visible, but no characters can be transcribed.
    w.box('Graphite',5.617,5.883,.054,.135,.941,1.661)
    w.box('Obsidian',5.652,5.851,.124,.151,1.422,1.618)
    w.box('Alu',5.661,5.832,.139,.154,1.247,1.268)

    w=flank
    w.skirt('Curb',0,w.w-.043,.312,.043)
    w.stone(0,w.w,.312,EAVE,17,18,'PearlWhite')
    rainpipe(w,.219,EAVE-.044)
    # The lower two windows on the first dark strip are short; the upper
    # opening nearly fills the last panel. The next strip is farther back.
    for i,(l,r) in enumerate(((.746,2.023),(5.955,7.232))):
        w.standing_seams(l,r,1.205,8.453)
        for j,(z,t) in enumerate(((1.307,2.552),(4.194,5.231),(6.966,8.378))):
            if i==1 and j==2:
                continue  # The upper end of the second strip is solid.
            w.reveal(l+.082,r-.084,z,t,(0,.56,1) if j==1 else (0,1))
    for b,t in ((1.396,2.491),(4.163,5.317),(6.867,8.217)):
        w.reveal(8.195,9.384,b,t,(0,1))
    for x in (6.817,7.267,7.703):
        vent_hood(w,x,8.713)
    w.box('Graphite',2.708,2.920,.059,.217,1.997,2.225)
    for u in (3.857,4.197,4.537):
        w.box('Alu',u-.119,u+.119,.053,.188,1.451,1.729)
        w.box('Graphite',u-.069,u+.069,.184,.203,1.507,1.657)
        w.box('Zinc',u-.02,u+.02,.078,.119,.293,1.455)
    dormer(w)
    w=notch
    w.skirt('Curb',.043,w.w,.312,.043)
    w.stone(0,w.w,.312,7.98,3,19,'PearlWhite')
    w.skin('PearlWhite',[w.p(x,.049,z) for x,z in ((0,7.98),(w.w,7.98),(w.w,8.026),(0,EAVE))])
    w.slope('Obsidian',0,w.w,.032,.233,EAVE,8.026,.134)
    w=end
    w.skirt('Curb',0,w.w,.312,.048)
    w.stone(0,w.w,.312,7.991,7,15,'Concrete')
    for z in (1.372,4.067,6.596):
        w.reveal(.317,3.948,z,z+.621,(0,.67,1))
    w.box('Obsidian',.003,w.w-.003,.023,.192,7.864,8.032)

def chu_roof(obj,component,batches,front,h):
    """New triangular cap on the seven existing vertical boundary planes.

    The two ridge vertices are above the original millimetre GIS edges.
    No bisector crosses the bottom, which preserves ground.conform samples.
    """
    mesh=obj.data
    points=[tuple(q.co) for q in mesh.vertices]
    floor={3,4,5,8,9,12,13}
    assert len(points)==14 and floor=={i for i,q in enumerate(points) if q[2]<.01}
    assert (CHU,'Roof','Roof2') in batches
    assert not any(k[0]==CHU and k[1] in ('RoofStudy','Aerial') for k in batches)
    mid=front.w*.5
    pitch=(h-EAVE)/mid
    def local(i):
        x,y,_=points[i]
        return front.local(x+obj.location.x,y+obj.location.y)
    for i,(x,y,z) in enumerate(points):
        if i in floor:continue
        u,_=local(i)
        points[i]=x,y,h-pitch*abs(u-mid)
    def peak(i,j):
        a,b=local(i)[0],local(j)[0]
        ratio=(mid-a)/(b-a)
        assert .40 < ratio < .60
        points.append(tuple(points[i][k]+ratio*(points[j][k]-points[i][k]) for k in (0,1))+(h,))
        return len(points)-1
    f=peak(0,1)
    g=peak(7,11)
    cap=[(7,0,f),(7,f,g),(f,1,2),(f,2,6),(g,f,6),(g,6,10),(g,10,11)]
    faces=[]
    for poly in mesh.polygons:
        ids=tuple(poly.vertices)
        if not floor.intersection(ids):continue
        if ids==(5,4,1,0):ids=(5,4,1,f,0)
        elif ids==(12,8,7,11):ids=(12,8,7,g,11)
        faces.append(ids)
    assert len(faces)==12 and sum(len(face)==5 for face in faces)==2
    mesh.clear_geometry()
    mesh.from_pydata(points,[],faces+cap)
    mesh.update()
    for key in list(batches):
        if key[0]!=CHU:continue
        if key[1] in ('Roof','Equipment') or key[1:]==('Trim','Frame'):
            del batches[key]
    skin=component('Roof')
    for face in cap:
        skin('Zinc',[(x+obj.location.x,y+obj.location.y,min(z+.019,h))
                      for i in face for x,y,z in [points[i]]])
    # Seams stop below the crest so no addition exceeds the register height.
    length=-local(g)[1]
    for j in range(36):
        along=.123+j*.420
        for a,b in ((.012,mid-.071),(mid+.071,front.w-.016)):
            d=min(along,length-.055)
            e=d+.024
            def seam(x,y,z):
                return front.p(x,-y,h-abs(x-mid)*pitch+z)
            block(front.trim,'Graphite',seam,a,b,d,e,.012,.041)
    for x in (0.,front.w):
        along=length if x<1 else 10.694
        front.box('Obsidian',x-.083,x+.083,-along,-.007,EAVE-.127,EAVE+.047)


def clear_chu(obj,batches):
    """Retain the existing generic windows on the two concealed sides.

    Reduce their vertical pitch with the lower eaves. Drop the flat parapet
    separately when the roof is rebuilt. Never touch the other building.
    """
    rear=Elevation(obj,lambda layer: None,None,CHU_REAR)
    east=Elevation(obj,lambda layer: None,None,CHU_EAST)
    for slot,(verts,faces) in list(batches.items()):
        if slot[0]!=CHU or slot[1] not in ('Facade','Trim','Glazing'):continue
        if slot[1:]==('Trim','Frame'):continue
        dst=[]
        cells=[]
        for w,limit in ((east,9.078),(rear,7.978)):
            valid={i for i,(x,y,z) in enumerate(verts) for s,d in [w.local(x,y)]
                   if -.11<s<w.w+.11 and .012<d<.57}
            keep=[face for face in faces if valid.issuperset(face)]
            indices=sorted({i for face in keep for i in face})
            lut={i:len(dst)+j for j,i in enumerate(indices)}
            dst.extend((verts[i][0],verts[i][1],verts[i][2]*limit/12.56) for i in indices)
            cells.extend(tuple(lut[i] for i in face) for face in keep)
        if cells:batches[slot]=(dst,cells)
        else:del batches[slot]


def dormer(w):
    # Front of the horizontal dormer is forward of the NW wall. Return
    # the cheeks and the cap all the way into the sloping zinc roof.
    l,r=3.973,10.475
    width=hypot(CHU_NE[1][0]-CHU_NE[0][0],CHU_NE[1][1]-CHU_NE[0][1])
    pitch=2*(12.56-EAVE)/width
    floor,head=9.711,11.322
    a,b=-(floor-EAVE)/pitch-.043,-(head-EAVE)/pitch-.043
    for x,rev in ((l,False),(r,True)):
        side=[w.p(x,a,floor),w.p(x,.428,floor),w.p(x,.428,head),w.p(x,b,head)]
        w.trim('Graphite',side[::-1] if rev else side)
    w.box('Graphite',l,r,a,.417,floor,floor+.084)
    w.box('Zinc',l-.038,r+.035,b-.137,.511,11.271,11.409)
    w.box('Obsidian',l+.009,r-.009,.378,.439,9.773,11.29)
    # The near end is wrapped in folded dark sheet. The foreshortened
    # glass band does not establish five equal lights across the whole face.
    u,v=l+.987,r-1.113
    for i in range(16):
        x=l+.062+(r-l-.124)*i/15
        w.box('Zinc',x-.012,x+.012,.428,.454,9.808,11.264)
    w.panel('Smoked',u,v,9.967,10.986,.457,w.glass)
    for x in (u,u+.209*(v-u),u+.766*(v-u),v):
        w.box('Obsidian',x-.029,x+.029,.428,.483,9.923,11.077)
    w.box('Graphite',u-.055,v+.055,.435,.496,10.964,11.064)
    w.box('Alu',u-.051,v+.051,.443,.511,9.908,9.985)
    w.box('Zinc',l+.053,r-.052,.368,.526,9.871,9.952)
    w.box('Obsidian',l+.047,r-.044,.371,.479,11.109,11.173)

def slate(w,l,r,top,depth):
    """Long charcoal courses with narrow pale horizontal and end joints."""
    w.pier('Concrete',l,r,top,depth-.034)
    n=max(1,round((r-l)/.605))
    for i in range(round(top/.084)):
        z=.014+i*.084
        for j in range(n):
            a=l+(r-l)*j/n+.004
            b=l+(r-l)*(j+1)/n-.004
            w.panel('Graphite' if (3*i+j)%7 else 'Stone',a,b,z,min(z+.073,top),depth)
    for x in (l,r-.013):
        w.box('Zinc',x,x+.013,depth-.039,depth+.008,.014,top)


def vent_hood(w,x,z):
    # A short pale hood with a dark downward-facing slot.
    w.box('Frame',x-.068,x+.068,.044,.136,z-.049,z+.076)
    w.box('Shade',x-.052,x+.052,.123,.143,z-.045,z-.019)
    w.box('PearlWhite',x-.076,x+.076,.096,.184,z+.038,z+.084)


def osu_return(w,h):
    # 1211808057 looking SE. There is no repeated window grid here.
    # The low rear silhouette is not enough to cut the registered slab.
    w.skirt('Building',0,w.w,2.788,.039)
    w.stone(0,w.w,2.777,h-.108,12,10,'Building')
    w.box('Zinc',0,w.w,.026,.126,h-.146,h-.079)
    for x,z in ((4.051,10.286),(4.56,10.286),(4.938,10.286),(8.994,10.286),
                (4.206,6.619),(5.082,6.619),(8.892,6.619)):
        vent_hood(w,x,z)
    # The shaded parking opening remains closed to routing and collision.
    slate(w,.003,.864,2.775,.169)
    w.skirt('Shade',.863,4.347,2.784,.071)
    w.skirt('Obsidian',1.007,4.244,2.637,.094)
    w.box('Graphite',.841,4.367,.028,.224,2.625,2.771)
    slate(w,4.345,8.741,2.774,.127)
    w.reveal(6.617,7.202,1.847,2.526,(0,1))
    w.box('Frame',4.864,5.951,.117,.223,.989,1.869)
    w.box('Steel',4.958,5.873,.211,.237,1.652,1.781)
    w.box('Alu',9.918,11.126,.038,.164,1.309,2.281)
    w.box('Frame',9.952,11.092,.151,.182,1.344,2.238)
    w.box('Graphite',10.931,10.951,.177,.202,1.679,1.842)
    w.box('Building',8.726,w.w-.005,.041,.182,6.796,6.918)


def osuheon(w,side,h):
    # 1211808065: the two rows have almost aligned heads, but unequal sills.
    top,base=11.614,2.762
    w.skirt('Shade',0,w.w,base,.029)
    w.stone(0,w.w,base,top,12,10,'Building')
    lower=((.631,1.475,5.234,6.557,(0,1)),
           (3.451,4.629,3.942,6.564,(0,1)),
           (6.058,8.092,5.267,6.574,(0,.703,1)),
           (9.382,10.074,5.251,6.561,(0,1)))
    upper=((.692,1.529,7.657,10.301,(0,1)),
           (2.997,4.708,8.968,10.298,(0,.65,1)),
           (6.097,6.733,8.935,10.221,(0,1)),
           (8.068,10.117,8.251,10.302,(0,.323,1)))
    for row in (lower,upper):
        for l,r,b,t,cuts in row:
            w.reveal(l,r,b,t,cuts)
    # Only the smaller left leaf of the square window has a crossbar.
    w.box('Obsidian',8.059,8.761,.127,.219,8.676,8.741)
    for x in (5.198,5.567,5.82):
        vent_hood(w,x,10.514)
    entry(w,(.547,1.636),2.695,door=0,transom=2.133)
    for l,r in ((.005,.506),(1.672,6.955),(9.529,10.177)):
        slate(w,l,r,2.744,.144)
    w.box('Obsidian',1.997,2.291,.143,.225,1.284,2.232)
    w.box('Alu',2.036,2.252,.203,.243,1.315,1.631)
    w.box('Steel',2.047,2.233,.214,.252,1.892,2.137)
    w.skirt('Obsidian',6.963,9.528,2.739,.091)
    w.box('Graphite',6.946,9.547,.027,.243,2.612,2.759)
    w.box('Building',.002,w.w-.003,.039,.298,2.704,2.823)
    w.box('Steel',.003,w.w-.004,.051,.297,2.676,2.711)

    # A short metal slope over the left two thirds; on the right the
    # open rail runs between the slope and the raised end return.
    edge=w.w-.458
    zinc_return(w,.019,7.164,11.641,12.716,.431,21)
    w.box('Building',.009,w.w-.005,.042,.492,11.493,11.653)
    w.box('Zinc',.004,w.w-.006,.412,.511,11.638,11.696)
    w.box('Building',edge,w.w-.004,.041,.49,11.608,h-.077)
    w.box('Zinc',edge-.018,w.w-.002,.046,.514,h-.081,h-.025)
    for i in range(4):
        x=7.202+i*(edge-7.227)/3
        w.box('Alu',x-.017,x+.017,.318,.364,11.687,12.618)
    for z in (11.786,12.089,12.557):
        w.box('Alu',7.185,edge,.315,.372,z,z+.032)
    osu_return(side,h)


def facades(obj,component,pavement):
    edges={CHU:(CHU_NE,CHU_NW,CHU_NOTCH,CHU_END),OSU:(OSU_NE,OSU_NW)}
    return [Elevation(obj,component,pavement,edge) for edge in edges[obj.name]]


def build(obj,component,h,batches):
    key=obj.name
    assert key in KEYS and int(obj['floors'])==3
    assert abs(h-{CHU:12.56,OSU:13.75}[key])<.001
    walls=facades(obj,component,Pavement(obj))
    if key==CHU:
        assert any(abs(x-3.392)<.003 for x,_ in walls[1].top)
        clear_chu(obj,batches)
        chu_roof(obj,component,batches,walls[0],h)
        chuwon(*walls,h)
        obj['profile']='nagil_chuwonjae'
    else:
        assert any(abs(x-1.471)<.003 for x,_ in walls[0].top)
        clear(key,walls,batches)
        osuheon(*walls,h)
        obj['profile']='nagil_osuheon'
    obj['front_grade_estimate']=True
