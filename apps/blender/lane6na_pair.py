"""Villa Rossa and Centauri. Two different public faces on each lot.

The NE face is the vehicular street. The later shop photographs are from
the SW walk. All sizes except the registered walls and heights are fits.
"""
from math import ceil,cos,pi,sin

from frontage_grade import Pavement
from neighbourhood_shops import Front

ROSSA,CENTAURI=KEYS=('B_13275','B_13071')
HEIGHT={ROSSA:16.3,CENTAURI:14.6}
# Existing GIS vertices in district EN metres. Use projected positions
# here since the pitched roof splits and reindexes the second mesh.
RUNS={
    ROSSA:(((125.226,-175.164),(118.279,-171.423)),
           ((107.970,-186.615),(116.576,-191.222))),
    CENTAURI:(((136.001,-181.706),(130.976,-179.009)),
              ((131.184,-178.623),(128.326,-177.089)),
              ((118.879,-192.236),(127.784,-197.016)))}


class Side(Front):
    def __init__(self,obj,component,paving,edge):
        from mathutils import Vector
        a,b=[Vector((x,y,0))-obj.location for x,y in edge]
        super().__init__(a,b,obj,component,paving)
        # Recover the existing gable rather than projecting a new saddle.
        top=[]; base=[]
        for p in obj.data.vertices:
            x,y,z=p.co+obj.location
            s,d=self.local(x,y)
            if -.003<s<self.w+.003 and abs(d)<.003:
                (base if z<.01 else top).append((s,z))
        for pts in (base,top):
            assert all(any(abs(x-i)<.003 for x,z in pts) for i in (0,self.w))
        self.top=sorted(top)

    def local(self,e,n):
        x,y=e-self.x,n-self.y
        return self.c*x+self.s*y,self.s*x-self.c*y

    def masonry(self,l,r,mat):
        # Visible brick ends turn vertically above the fascia. Retain the
        # deployed PBR brick instead of embedding any photograph.
        self.pane(mat,l,r,0,12.,.061)
        for (a,u),(b,v) in zip(self.top,self.top[1:]):
            x,y=max(a,l),min(b,r)
            if y-x<.003:continue
            h=u+(v-u)*(x-a)/(b-a)
            k=u+(v-u)*(y-a)/(b-a)
            self.skin(mat,[self.point(s,-.061,z) for s,z in ((x,12),(y,12),(y,k-.069),(x,h-.069))])
            self.trim('Graphite',[self.point(s,-.093,z)for s,z in ((x,h-.081),(y,k-.081),(y,k),(x,h))])
        n=ceil(12./(.084 if mat=='Brick' else .113))
        for i in range(1,n):
            z=12*i/n
            self.pane('Graphite' if mat=='DarkBrick' else 'Concrete',l,r,z-.0027,z+.0027,.067)

    def light(self,x,z):
        self.box('Graphite',x-.059,x+.059,z-.12,z+.149,.068,.151,True)
        self.box('Steel',x-.013,x+.013,z+.116,z+.14,.137,.356,True)
        self.box('Light',x-.072,x+.072,z-.068,z+.091,.211,.349,True)
        for u in (x-.078,x+.078):
            self.box('Obsidian',u-.008,u+.008,z-.079,z+.109,.199,.369,True)
        self.box('Graphite',x-.106,x+.106,z+.084,z+.113,.178,.394,True)
        self.box('Graphite',x-.091,x+.091,z-.101,z-.077,.204,.365,True)

    def arch(self,x,r,z,tint,brick):
        n=28
        def p(j,radius,d):
            a=j*pi/n
            return self.point(x+radius*cos(a),-d,z+radius*sin(a))
        self.pane(tint,x-r,x+r,0,z,.124)
        self.glass(tint,[p(i,r,.124)for i in range(n+1)],[(0,j,j+1)for j in range(1,n)])
        for a,b,mat,d in ((r-.017,r+.047,'Obsidian',.194),(r+.047,r+.181,brick,.175)):
            for j in range(n):
                self.trim(mat,[p(j,a,d),p(j,b,d),p(j+1,b,d),p(j+1,a,d)])
                self.detail(mat,[p(j,b,d),p(j,b,.061),p(j+1,b,.061),p(j+1,b,d)])
        for u in (x-r,x+r):self.box('Graphite',u-.03,u+.03,0,z,.136,.195)
        self.box('Graphite',x-r,x+r,z-.052,z+.014,.143,.211)
        self.box('Graphite',x-.015,x+.015,0,z+r-.029,.13,.166)

    def display(self,l,r,count,door,t):
        self.pane('Obsidian',l-.061,r+.061,0,t+.038,.077)
        step=(r-l)/count
        for j in range(count):
            a,b=l+j*step,l+(j+1)*step
            self.pane('Smoked' if j==door else 'Pane3',a+.02,b-.02,0,t,.117)
            self.foot('Graphite',a,b,.064,.125,.171,follow=True,accent=True)
            if j==door:
                mid=a+.127 if j else b-.127
                bottom=self.floor(mid)
                self.box('Alu',mid-.017,mid+.017,bottom+.77,bottom+1.69,.18,.229,True)
                for v in (.812,1.64):
                    self.box('Alu',mid-.019,mid+.019,bottom+v,bottom+v+.032,.124,.225,True)
                self.foot('Alu',a,b,.026,.171,.229,follow=True,accent=True)
        for j in range(count+1):
            x=l+j*step
            self.box('Graphite',x-.024,x+.024,0,t+.011,.122,.167)
        for z in (2.336,t-.017):
            self.box('Obsidian',l-.052,r+.052,z-.031,z+.031,.104,.196)
        self.box('Graphite',l-.103,r+.103,t+.018,t+.064,.074,.25,True)


def villa(n,s):
    n.masonry(0,n.w,'WhiteBrick')
    n.display(.621,5.027,4,3,3.178)
    n.arch(6.492,1.053,2.019,'Shade','WhiteBrick')
    for x in (.363,5.319):n.light(x,3.421)
    n.box('Graphite',.093,.499,1.33,1.634,.08,.153,True)
    n.text('155','Ivory',.296,1.476,.168,.301,.116)
    for l,r,b,t,div in ((.94,2.777,4.349,6.561,2),(.94,2.777,7.618,9.846,2),
                        (5.372,6.401,8.039,9.131,1),(.94,2.828,11.276,12.824,2),
                        (4.387,7.119,11.899,12.783,2),(2.603,5.203,14.133,14.815,2)):
        n.glazed(l,r,b,t,div,accent='Obsidian')
    # The title only states concrete, not the ridge height. A shallow
    # outline describes the apparent slope without cutting the flat shell.
    for a,b,u,v in ((0,3.978,13.68,16.269),(3.978,n.w,16.269,13.68)):
        n.trim('Graphite',[n.point(x,-.102,z)for x,z in ((a,u-.089),(b,v-.089),(b,v),(a,u))])
    s.masonry(0,s.w,'Brick')
    s.arch(1.37,.906,2.437,'Smoked','Brick')
    s.box('Obsidian',.463,2.284,1.94,1.992,.159,.189,True)
    s.display(3.084,8.814,4,0,3.501)
    # Green awning, plus a separate, small logotype on the entry leaf.
    s.box('Steel',2.211,8.989,3.665,3.783,.062,.26,True)
    s.detail('Teal',[s.point(x,-d,z) for x,d,z in ((2.24,.481,3.476),(8.96,.481,3.476),
                                                 (8.96,.195,3.702),(2.24,.195,3.702))])
    s.box('Teal',2.24,8.96,3.263,3.487,.449,.49,True)
    s.text('BIBLIOPHILE','Frame',3.141,3.377,.508,1.528,.144)
    s.text('BOOK STORE & CAFE','Frame',7.867,3.377,.508,1.852,.105)
    s.text('BIBLIOPHILE','Frame',3.771,1.71,.135,.773,.126)
    for x in (4.734,7.513):s.light(x,4.011)
    s.box('Graphite',8.997,9.508,1.183,1.566,.068,.148,True)
    s.text('155','Ivory',9.258,1.341,.165,.391,.15)
    for z in (4.426,7.689):
        s.glazed(.996,2.574,z+.417,z+2.807,2,accent='Graphite')
        s.glazed(4.574,5.606,z+.755,z+1.901,1,accent='Graphite')
        s.glazed(6.989,9.039,z+.641,z+1.945,2,accent='Graphite')
    s.glazed(1.823,5.494,11.506,12.925,2,accent='Graphite')
    s.glazed(7.218,8.938,11.747,12.918,2,accent='Graphite')


def charcoal(f,end):
    """Cool grey stretcher bond on Centauri only, including the return."""
    f.masonry(0,end,'Graphite')
    pitch=12/ceil(12/.113)
    for i in range(ceil(12/.113)):
        z=pitch*i
        x=.188 if i%2 else .377
        while x+.015<end:
            f.pane('Zinc',x,x+.005,z+.004,z+pitch-.004,.068)
            x+=.377


def centauri(left,right,s):
    charcoal(left,left.w)
    right.masonry(0,right.w,'WhiteBrick')
    for f in (left,right):
        f.box('Graphite',.021,f.w-.025,3.391,3.727,.104,.292,True)
        f.detail('Earth',[f.point(x,-d,z) for x,d,z in (
           (.071,.67,3.081),(f.w-.056,.67,3.081),(f.w-.056,.163,3.412),(.071,.163,3.412))])
        f.box('Earth',.072,f.w-.057,2.954,3.092,.614,.697,True)
        f.box('Alu',.071,f.w-.05,3.084,3.102,.664,.704,True)
        f.box('Steel',.071,f.w-.05,3.413,3.46,.136,.202,True)
        for x in (.12,f.w-.12):f.box('Graphite',x-.016,x+.016,3.051,3.079,.116,.695,True)
    left.pane('Shade',.32,5.363,0,3.157,.081)
    left.box('Graphite',.312,5.444,2.917,3.261,.113,.32)
    for x in (.198,5.491):
        left.box('Graphite',x-.179,x+.179,0,3.544,.09,.281)
        left.box('Zinc',x-.079,x+.079,1.732,1.949,.286,.31,True)
    right.display(.147,3.061,3,1,2.907)
    right.text('CENTAURI','Frame',1.611,3.025,.714,1.357,.119)
    # Contrasting surround on the middle storey seen in the April and
    # June panoramas. Stop it before the service window.
    left.pane('WhiteBrick',.01,3.511,6.764,9.552,.081)
    for i in range(3):
        z=4.149+i*2.842
        left.glazed(.432,2.97,z+.183,z+2.261,2,accent='Graphite')
        left.glazed(4.142,4.976,z+.818,z+1.613,1,accent='Graphite')
        for x in (.631,2.028):
            right.glazed(x-.289,x+.289,z+.121,z+2.186,1,accent='Obsidian')
    for x in (2.721,4.054):
        left.glazed(x-.342,x+.342,12.376,13.069,1,accent='Graphite')
    # South commercial facade; the boundary between the tones passes
    # through the shared reveal between the two separate tenant doors.
    charcoal(s,5.23)
    s.masonry(5.23,s.w,'WhiteBrick')
    s.display(.731,5.029,4,3,3.204)
    s.display(5.519,9.726,4,0,3.204)
    s.box('Ivory',1.482,4.414,3.373,3.941,.068,.316,True)
    s.box('PearlWhite',1.543,4.355,3.427,3.886,.315,.335,True)
    s.text('FIND U','Earth',2.261,3.657,.357,1.039,.286)
    s.text('HAIR','Earth',3.869,3.657,.357,.756,.269)
    # Hanging blade is double-sided, readable from either walking direction.
    from fieldwork import lettering
    s.box('Earth',.524,.603,3.34,3.861,.093,1.017,True)
    for sign in (-1,1):
        def project(x,y,z):
            return s.point(.563-sign*y,-.575+sign*x,z)
        lettering(s.sign,project,'FIND U','Ivory',0,3.61,.062,.734,.153)
    s.box('Alu',.169,.197,3.102,4.104,.117,.154,True)
    s.box('Alu',.162,2.989,4.1,4.139,.117,.154,True)
    # The later storefront photo shows a suspended canopy over the door.
    # There are no inferred ground columns or new pedestrian access here.
    s.box('Smoked',3.814,5.106,2.615,2.651,.173,.893,True)
    s.box('Steel',3.808,5.111,2.593,2.673,.862,.906,True)
    for x in (3.899,5.023):
        s.box('Steel',x-.026,x+.026,2.593,2.674,.093,.897,True)
        s.detail('Alu',[s.point(x+u,-d,z) for u,d,z in (
            (-.008,.13,3.298),(.008,.13,3.298),(.008,.851,2.667),(-.008,.851,2.667))])
        s.box('Zinc',x-.038,x+.038,3.275,3.325,.068,.135,True)
    s.text('Doremi Cat','PearlWhite',7.62,3.705,.238,2.738,.389)
    for i in range(3):
        z=4.198+i*2.849
        s.glazed(1.021,4.17,z+.223,z+2.261,2,transom=True,accent='Obsidian')
        s.glazed(5.516,7.98,z+.204,z+2.284,2,accent='Graphite')
        s.glazed(8.35,9.621,z+.204,z+2.284,1,rail=True,accent='Graphite')


def build(obj,component,h,batches):
    key=obj.name
    assert obj['floors']==4 and abs(HEIGHT[key]-h)<.001
    grade=Pavement(obj)
    walls=[Side(obj,component,grade,edge) for edge in RUNS[key]]
    # Keep the original side detail outside the photographed wall runs.
    for slot,(verts,faces) in list(batches.items()):
        if slot[0]!=key or slot[1] not in ('Facade','Glazing','Trim','Entry'):continue
        cut=[{j for j,(east,north,_) in enumerate(verts)
              for x,d in [w.local(east,north)] if -.05<x<w.w+.05 and .002<d<1.42}
             for w in walls]
        remaining=[f for f in faces if not any(set(f)<=group for group in cut)]
        if len(remaining)==len(faces):continue
        if not remaining:
            del batches[slot]
            continue
        ids=sorted({i for f in remaining for i in f})
        indices={j:i for i,j in enumerate(ids)}
        batches[slot]=([verts[i]for i in ids],[tuple(indices[i]for i in f)for f in remaining])
    if key==ROSSA:villa(*walls)
    else:centauri(*walls)
    obj['profile']='villa_rossa' if key==ROSSA else 'centauri'
    obj['street_walls']=len(walls)
    obj['front_grade_estimate']=True
