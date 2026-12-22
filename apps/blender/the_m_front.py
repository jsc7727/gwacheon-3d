"""B_12651. Low north elevation of The M, Gwacheon-daero 7na-gil 37.

Projected district coordinates in metres. Only the ground-floor front
glazing and the openings over it are replaced. The centre of each vertical
bay is a visual fit to the operator's photograph. Exterior estimates are
not floor plans or surveyed entrance coordinates.
"""
from math import hypot, sin, cos, pi

from frontage_grade import Pavement
from xiella import Wall

KEY='B_12651'
NORTH=((-408.855,506.233),(-427.511,511.877),(-441.082,515.983))
BAYS=(2.87,4.94,7.01,9.08,11.15,13.22,15.29,18.395,20.465,22.535,24.605)
FIRST=74.9/15
JAMBS=((.012,.264,.699),(6.26,6.512,.699),(15.77,16.008,.953),
       (19.252,19.49,.953),(25.419,25.669,.603))


def obstacles():
    """Five solid reveals. Keep the approach between them clear."""
    a,b=NORTH[0],NORTH[-1]
    w=hypot(b[0]-a[0],b[1]-a[1])
    c,s=(b[0]-a[0])/w,(b[1]-a[1])/w
    def at(x,d):
        return [round(a[0]+c*x+s*d,4),round(a[1]+s*x-c*d,4)]
    return [[at(l,.001),at(l,e),at(r,e),at(r,.001)] for l,r,e in JAMBS]


def _replace(wall,batches):
    """Remove only full panels on the two north-facing runs.

    The authored white base, lettering, sign boards, side walls, and hidden
    rear studies must survive. Generated screen shades occupy the same
    footprint as their glass, but use a different layer.
    """
    for slot in list(batches):
        owner,layer,material=slot
        if owner!=KEY or layer not in ('Facade','Elevation','Glazing'):continue
        pts,faces=batches[slot]
        if layer=='Elevation':
            if material=='Zinc' and all(5.06<z<5.13 and wall.local((x,y,z))[1]>.67 for x,y,z in pts):
                # Old 18 sill flashings for the slender slots.
                del batches[slot]
            continue
        keep=[]
        for f in faces:
            local=[wall.local(pts[i]) for i in f]
            inside=all(-.005<=x<=wall.w+.005 and d>.024 for x,d,z in local)
            lo=min(p[2] for p in local)
            hi=max(p[2] for p in local)
            if inside:
                if hi<=FIRST+.001:continue
                if lo>FIRST and hi<FIRST*3 and min(p[1] for p in local)>.689:
                    continue
            keep.append(f)
        if not keep:
            del batches[slot]
        elif len(keep)!=len(faces):
            used=sorted({i for f in keep for i in f})
            ids={j:i for i,j in enumerate(used)}
            batches[slot]=[pts[j] for j in used],[tuple(ids[j] for j in f) for f in keep]


class Front(Wall):
    def __init__(self,obj,component):
        a,b=NORTH[0],NORTH[-1]
        # Anchor once and keep the intermediate surveyed vertex in the
        # untouched building. Its offset from this frame is below 0.3 mm.
        origin=obj.location
        super().__init__((a[0]-origin.x,a[1]-origin.y),(b[0]-origin.x,b[1]-origin.y),
                         origin,component,Pavement(obj))
        self.glass=component('Glazing')

    def local(self,p):
        x,y=p[0]-self.x,p[1]-self.y
        return self.c*x+self.s*y,self.s*x-self.c*y,p[2]

    def low(self,mat,l,r,t,d,submit=None):
        pts=[self.point(x,-d,z) for x in self.run(l,r) for z in (self.floor(x,d)-.021,t)]
        (submit or self.glass)(mat,pts,[(i,i+2,i+3,i+1) for i in range(0,len(pts)-2,2)])

    def slots(self):
        # Eleven dark strips. Seven precede the broad mullion at the lobby.
        # Keep a clear area around the existing THE M letters on the right.
        self.box('Alu',.03,self.w-.03,FIRST-.038,FIRST+.039,.231,.719,True)
        for x in BAYS:
            l,r=x-.497,x+.497
            self.pane('Shade',l,r,FIRST+.037,FIRST*3-.047,.703)
            for a in (l,r):
                self.box('Steel',a-.026,a+.026,FIRST+.036,FIRST*3-.05,.675,.771)
            for z,t,mat in ((5.083,7.46,'Teal'),(7.48,9.963,'Pane3'),
                            (9.985,12.27,'Pane3'),(12.29,14.843,'Teal')):
                self.pane(mat,l+.03,r-.03,z,t,.718)
                self.box('Graphite',l+.022,r-.022,z-.034,z+.012,.709,.761,True)
            for z in (7.52,10.04):
                self.box('Steel',l+.061,r-.061,z,z+.045,.726,.779,True)
                self.box('Steel',l+.061,r-.061,z+2.015,z+2.054,.726,.779,True)
                for a in (l+.085,r-.085):
                    self.box('Steel',a-.025,a+.025,z+.045,z+2.015,.726,.779,True)
            self.box('Zinc',l-.062,r+.062,5.023,5.097,.673,.836,True)
        for j in range(1,10):
            z=FIRST+j*FIRST*.2
            self.pane('Concrete',.047,self.w-.047,z,z+.009,.694)
        for x in (1.06,3.92,5.985,8.056,10.13,12.19,14.26,16.88,19.429,21.5,23.57,
                  26.66,28.3,30.2,32.16):
            self.pane('Concrete',x-.005,x+.005,FIRST+.07,FIRST*3-.056,.695)

    def lights(self,x,z,depth):
        # Two recessed downlights in the entrance soffit.
        for mat,r,h in (('Steel',.139,z-.004),('Ivory',.105,z-.009)):
            pts=[self.point(x+r*cos(i*pi/10),-depth+r*sin(i*pi/10),h) for i in range(20)]
            self.detail(mat,pts,[(0,i+1,i) for i in range(1,19)])

    def portal(self):
        # The left dark recess is modelled as a closed reveal: do not
        # advertise a driveable passage or cut away the GIS volume.
        self.low('Obsidian',0,6.528,FIRST,.152,self.skin)
        for x in (.012,6.26):
            self.box('Concrete',x,x+.252,0,FIRST,.126,.68)
            self.box('PearlWhite',x+.016,x+.236,0,FIRST,.67,.699,True)
        self.box('PearlWhite',0,6.53,4.846,FIRST,.121,.709)
        self.foot('Stone',.27,6.252,.029,.149,.699,follow=True,accent=True)
        for j in range(23):
            z=.148+.175*j
            self.box('Graphite',.272,1.467,z,z+.097,.148,.209,True)
        self.box('Shade',.335,1.414,1.691,1.943,.185,.235,True)
        for x in (1.512,3.175,4.838):
            self.box('Steel',x,x+.023,0,4.839,.153,.171,True)
        self.lights(2.811,4.846,.481)
        self.lights(4.759,4.846,.481)

    def front(self,l,r,n,top,d,frame,doors=(),skirt=0.,transom=2.623):
        pitch=(r-l)/n
        for i in range(n):
            a,b=l+i*pitch,l+(i+1)*pitch
            door=i in doors
            dep=d-.038 if door else d
            self.low('Pane3' if door else 'Smoked',a+.016,b-.016,top-.032,dep)
            self.box(frame,a-.033,a+.033,0,top,d-.107,d+.069)
            self.box(frame,a+.029,b-.029,transom-.04,transom+.039,d-.078,d+.055)
            if door:
                self.foot('Alu',a+.031,b-.031,.019,dep-.01,d+.13,follow=True,accent=True)
                for x in (a+.051,b-.051):
                    self.box(frame,x-.023,x+.023,0,transom,dep-.025,dep+.072,True)
                # Sliding glass, interlock and meeting stile.
                self.pane('Frame',a+.064,b-.064,1.147,1.173,d+.012)
            else:
                self.foot(frame,a+.032,b-.032,.089,d-.045,d+.065,follow=True)
                if skirt:
                    self.foot('Graphite',a+.034,b-.034,skirt,d-.015,d+.019,follow=True,accent=True)
            self.box(frame,a+.031,b-.031,top-.08,top,d-.059,d+.07,True)
        self.box(frame,r-.032,r+.032,0,top,d-.086,d+.069)
        if doors:
            a,b=l+min(doors)*pitch,l+(max(doors)+1)*pitch
            self.box(frame,a,b,transom,transom+.167,d-.064,d+.136)
            mid=(a+b)/2
            self.box('Obsidian',mid-.112,mid+.112,transom+.045,transom+.122,d+.131,d+.17,True)

    def lobby(self):
        # White projecting surround; the doors stay behind both jambs.
        l,r=15.77,19.49
        for x in (l,r-.238):
            self.box('PearlWhite',x,x+.238,0,FIRST,.111,.942)
            self.box('Alu',x,x+.238,0,.17,.915,.953,True)
        self.box('PearlWhite',l,r,4.312,FIRST,.114,.941)
        self.box('Ivory',l+.23,r-.23,4.298,4.321,.141,.934,True)
        for x in (l+1.16,r-1.16):self.lights(x,4.298,.637)
        self.front(l+.242,r-.242,4,4.306,.217,'Frame',(1,2),transom=2.754)
        self.box('Steel',l+.247,r-.247,3.413,3.459,.201,.28)
        self.foot('Paving',l+.249,r-.249,.012,.342,.893,follow=True,accent=True)

    def tenants(self):
        # Existing CU and restaurant lettering and fascia geometry remain.
        self.front(19.523,25.392,6,4.077,.267,'Steel',(1,2),transom=2.621)
        self.front(25.697,self.w-.041,8,4.077,.341,'Frame',(5,6),skirt=.692,transom=2.72)
        self.box('Graphite',25.419,25.669,0,4.12,.133,.603,True)
        for a,b in ((19.562,20.467),(22.495,25.358)):
            for z,t,mat in ((1.298,1.351,'Lime'),(1.375,1.419,'Violet')):
                self.pane(mat,a,b,z,t,.289)
        for i in range(8):
            x=19.68+i*1.941
            if x+.12<self.w:self.lights(x,4.062,.456)
        self.box('Steel',19.505,self.w-.01,4.909,4.965,.118,.615,True)
        self.box('Graphite',self.w-.115,self.w+.017,0,4.08,.063,.49)


def build(obj,component,h,batches):
    assert obj.name==KEY and abs(h-74.9)<.001 and obj['floors']==15
    # The mapped front is two consecutive edges, not a parcel envelope.
    vertices=[v.co for v in obj.data.vertices]
    for idx,(x,y) in zip((8,4,3),NORTH):
        v=vertices[idx]
        assert abs(v[2])<.001 and hypot(v[0]+obj.location.x-x,v[1]+obj.location.y-y)<.002
    front=Front(obj,component)
    assert abs(front.local((*NORTH[1],0))[1])<.001
    assert batches[KEY,'Sign','Frame'][1] and batches[KEY,'Sign','Obsidian'][1]
    _replace(front,batches)
    front.slots()
    front.portal()
    front.front(6.544,15.743,6,4.946,.319,'Steel',transom=2.864)
    front.lobby()
    front.tenants()
    obj['front_grade_estimate']=True
    obj['north_slot_count']=len(BAYS)
