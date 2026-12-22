"""7na-gil. Refit two office fronts without changing the city footprint or roof.

Coordinates are district ENU metres, before ground.conform. Looking at a
face, x runs to the right and d runs out of the wall. Original GIS corners
anchor each edge. The long GF north side has a collinear subdivision. The
two KSIGN north walls have a real 127 mm jog and remain independent.
"""
from math import ceil, cos, hypot, pi, sin

from architecture import block
from frontage_grade import Pavement

GF, KS = KEYS = ('B_13454', 'B_12151')
# Ordered bottom edges in generated/meshes.json. GF starts on its north wall,
# KSIGN on its east wall. No mutation of the building body or rooftop equipment.
RINGS = {
    GF: ((-367.606,494.690), (-380.641,498.649), (-401.673,505.037),
         (-411.616,472.301), (-377.549,461.954)),
    KS: ((-350.182,443.317), (-338.,483.562), (-358.070,489.637), (-358.107,489.515),
         (-365.301,491.692), (-374.306,461.943), (-367.264,459.812), (-370.404,449.438))
}
BEDS = {0:(2.8,15.3,.47,1.27), 1:(2.1,11.35,.51,1.37)}
DRUM = (25.65,.46,1.20)
SOUTH_STEPS = (1.754,5.247,.236,1.297)


class Frame:
    def __init__(self,a,b):
        self.a=a
        self.w=hypot(b[0]-a[0],b[1]-a[1])
        self.u,self.v=(b[0]-a[0])/self.w,(b[1]-a[1])/self.w

    def xy(self,x,d):
        return self.a[0]+self.u*x+self.v*d,self.a[1]+self.v*x-self.u*d

    def p(self,x,y,z):
        return (*self.xy(x,-y),z)


def obstacles():
    """Planters and outward half of the revolving door for the walk grid."""
    result=[]
    for i,(l,r,d,e) in BEDS.items():
        f=Frame(*RINGS[KS][i:i+2])
        result.append([f.xy(x,y) for x,y in ((l,d),(r,d),(r,e),(l,e))])
    f=Frame(*RINGS[KS][:2])
    x,d,r=DRUM
    result.append([f.xy(x+r*cos(j*pi/24),d+r*sin(j*pi/24)) for j in range(25)])
    f=Frame(RINGS[KS][7],RINGS[KS][0])
    l,r,d,e=SOUTH_STEPS
    result.append([f.xy(x,y) for x,y in ((l-.013,d),(r+.013,d),(r+.013,e+.019),(l-.013,e+.019))])
    return [[[round(a,4),round(b,4)] for a,b in ring] for ring in result]


class Wall(Frame):
    def __init__(self,a,b,surface,component,secondary):
        super().__init__(a,b)
        self.surface=surface
        self.skin,self.glass,self.trim,self.detail,self.green=(
            component(k) for k in ('Facade','Glazing','Trim','Detail','Planting'))
        # The original sideEvidence is keyed to the north return.
        self.elevation=component('Elevation') if secondary else self.trim

    def grade(self,x,d):
        return self.surface(*self.xy(x,d),clip=False)

    def box(self,mat,l,r,b,t,d,e,layer=None):
        assert l<r and b<t and d<e, (mat,l,r,b,t,d,e)
        block(layer or self.trim,mat,self.p,l,r,-e,-d,b,t)

    def pane(self,mat,l,r,b,t,d,layer=None):
        assert l<r and b<t, (mat,l,r,b,t)
        (layer or self.skin)(mat,[self.p(x,-d,z) for x,z in ((l,b),(r,b),(r,t),(l,t))])

    def base(self,mat,l,r,t,d,layer=None):
        # Keep the upper transom straight while the lower rail follows the
        # slopes of the actual walk surface. Do not lift a whole lobby by
        # the highest sample on the far side of the building.
        n=ceil((r-l)/.15)
        vs=[]
        for i in range(n+1):
            x=l+(r-l)*i/n
            vs.extend((self.p(x,-d,self.grade(x,d)-.021),self.p(x,-d,t)))
        (layer or self.skin)(mat,vs,[(i,i+2,i+3,i+1) for i in range(0,2*n,2)])

    def post(self,x,t,w=.073,d=.19,e=.275,mat='Steel'):
        z=min(self.grade(x,d),self.grade(x,e))
        self.box(mat,x-w/2,x+w/2,z-.046,t,d,e)

    def shift_letters(self,batches,key,mat,x):
        # Reuse each original sign mesh. Shift only in the wall tangent so
        # the old centring on a single cadastral sub-edge no longer puts
        # the GF logo over the right-hand shopwindows.
        v,_=batches[key,'Sign',mat]
        ax,ay=self.a
        local=[(a-ax)*self.u+(b-ay)*self.v for a,b,_ in v]
        delta=x-(min(local)+max(local))/2
        v[:]=[(a+delta*self.u,b+delta*self.v,c) for a,b,c in v]

    def shrub_strip(self,l,r,d,e,level=None):
        # Vegetation masses indicate proximity and scale only.
        n=ceil((r-l)/.42)
        for i in range(n):
            x=l+(i+.5)*(r-l)/n
            z=self.grade(x,(d+e)/2) if level is None else level
            y=(d+e)/2+.043*sin(i*2.3)
            h=z+.69+.096*cos(i*1.72)
            vs=[self.p(x+u,-y+v,w) for u,v,w in
                ((-.32,0,h-.22),(0,-.24,h-.19),(.28,0,h-.20),(0,.24,h-.24),
                 (-.05,0,h+.09),(0,0,z+.29))]
            self.green(('Leaf1','Leaf2','Leaf0','Leaf1','Leaf3')[i%5],vs,
                       [(j,(j+1)%4,4) for j in range(4)]+[((j+1)%4,j,5) for j in range(4)])

    def planter(self,i):
        l,r,d,e=BEDS[i]
        n=ceil((r-l)/1.2)
        for j in range(n):
            a=l+j*(r-l)/n
            b=l+(j+1)*(r-l)/n
            z=self.grade((a+b)/2,(d+e)/2)
            self.box('PearlWhite',a+.003,b-.003,z-.19,z+.45,d,e,self.detail)
            self.box('Earth',a+.034,b-.034,z+.45,z+.464,d+.052,e-.052,self.detail)
            self.box('Frame',a+.003,b-.003,z+.43,z+.485,e-.049,e+.018,self.detail)
        self.shrub_strip(l,r,d,e)

    def sliding(self,x,w):
        a,b=x-w/2,x+w/2
        z=self.grade(x,.41)
        self.base('Smoked',a,b,z+2.74,.37,self.glass)
        for u in (a,x,b):
            self.post(u,z+2.74,.05,.35,.435,'Obsidian')
        self.box('Steel',a,b,z+2.74,z+2.93,.342,.513,self.detail)
        self.box('Obsidian',x-.124,x+.124,z+2.772,z+2.836,.506,.555,self.detail)
        for lo,hi in ((a+.04,x-.04),(x+.04,b-.04)):
            self.pane('Alu',lo,hi,z+.983,z+1.013,.389,self.detail)

    def lobby(self,l,r,t,n,glass,mid,sill=None):
        for i in range(n):
            a,b=l+i*(r-l)/n,l+(i+1)*(r-l)/n
            if sill is None:
                self.base(glass,a,b,mid,.181,self.glass)
            else:
                self.pane(glass,a,b,sill,mid,.181,self.glass)
            for j in range(2):
                self.pane(glass,a,b,mid+j*(t-mid)/2,mid+(j+1)*(t-mid)/2,.181,self.glass)
        for i in range(n+1):
            x=l+i*(r-l)/n
            bottom=self.grade(x,.25)-.05 if sill is None else sill
            w=.0415 if i%2==0 else .0235
            self.box('Obsidian',x-w,x+w,bottom,t,.158,.294)
        for z in (mid,(mid+t)/2,t-.05):
            self.box('Obsidian',l,r,z-.034,z+.034,.14,.259,self.elevation)

    def garage(self,l,r,pale):
        # Only the outside face. No invented underground ramp topology.
        self.base('Obsidian',l,r,4.14,.172)
        for x in (l+.215,r-.215):
            self.post(x,4.14,.43,.147,.55,'PearlWhite' if pale else 'Stone')
            self.box('Steel',x-.035,x+.035,.23,3.46,.55,.59,self.detail)
        self.box('Shade',l+.4,r-.4,3.36,3.51,.19,.58)
        for z in (2.82,2.97,3.12):
            self.pane('Shade',l+.5,r-.5,z,z+.057,.18,self.detail)

    def canopy(self,x,width,d,b,t):
        l,r=x-width/2,x+width/2
        self.box('Obsidian',l,r,b,t,.23,d,self.detail)
        self.box('Steel',l-.03,r+.03,t,t+.053,.193,d+.025,self.detail)
        self.box('Graphite',l,r,b-.037,b,d-.13,d+.008,self.detail)
        for j in range(5):
            a=l+(j+.5)*width/5
            self.box('Light',a-.18,a+.18,b-.022,b+.005,.72,d-.3,self.detail)


def upper(f,h,start,bays,style):
    """Fit 12 remaining storeys above the double-height base."""
    width=f.w
    gf=style=='gf'
    seen=style!='estimate'
    s=(h-start)/12
    f.pane('Shade',0,width,start,h,.067)
    for i in range(bays):
        l,r=i*width/bays,(i+1)*width/bays
        for j in range(12):
            z=start+j*s
            mat=('Pane1','Pane0','Pane1','Pane2','Pane0')[(i*7+j*3+i*j)%5]
            f.pane(mat,l+.023,r-.023,z+.052,z+s-.057,.119)
            f.pane('Pane3' if j%4!=2 else 'Pane0',l+.023,r-.023,z+.049,z+1.09,.134)
            if seen:
                f.pane('Steel',l,r,z+1.09,z+1.132,.149,f.elevation)
                if not gf and (13*i+5*j)%31==5:
                    # A top-hung vent with the bottom edge kicked out.
                    f.pane('Obsidian',l+.09,r-.09,z+1.18,z+2.26,.159,f.elevation)
                    f.detail('Pane3',[f.p(x,-d,t) for x,d,t in (
                        (l+.103,.39,z+1.32),(r-.103,.39,z+1.32),
                        (r-.103,.167,z+2.23),(l+.103,.167,z+2.23))])
                    f.box('Alu',l+.09,r-.09,z+1.282,z+1.328,.353,.406,f.detail)
        if seen:
            f.box('Alu',l-.035,l+.035,start,h-.067,.078,.29 if gf else .212,f.elevation)
    for j in range(1,12):
        z=start+j*s
        f.box('Steel',0,width,z-.059,z+.059,.09,.199)
    f.box('Alu',0,width,h-.143,h,.058,.311)
    if gf:
        for a in (0,width-.63):
            f.box('Stone',a,a+.63,start,h-.07,.14,.45)
        for j in (3,6,9):
            z=start+j*s
            f.box('Graphite',0,width,z-.217,z+.218,.187,.537,f.elevation)
            f.box('Alu',0,width,z+.213,z+.264,.231,.543,f.elevation)
        # Projected return at the upper left, from the two street bearings.
        x=width/4
        b,t=start+6*s,start+10*s
        for a in (.28,x):
            f.box('Alu',a,a+.28,b,t,.087,.91,f.elevation)
        for z in (b,t-.276):
            f.box('Alu',.28,x+.28,z,z+.276,.081,.92,f.elevation)


def glass_shade(f,l,r):
    # A pitched glass sheet with a pair of round diagonal hangers.
    panel=lambda x,y,z:f.p(x,y,z+.078*y)
    block(f.detail,'Pane2',panel,l,r,-1.77,-.31,3.37,3.425)
    f.box('Alu',l,r,3.215,3.296,1.725,1.792,f.detail)
    for x in (l+.29,r-.29):
        rod=lambda a,d,z:f.p(x+a,-d,z)
        vs=[rod(.032*cos(i*pi/4),d+.025*sin(i*pi/4),z+.024*sin(i*pi/4))
            for d,z in ((.326,4.65),(1.68,3.295)) for i in range(8)]
        f.detail('Alu',vs,[(j,(j+1)%8,(j+1)%8+8,j+8) for j in range(8)])
        f.box('Steel',x-.077,x+.077,4.575,4.735,.18,.36,f.detail)


def gf_north(f,h,batches,component):
    from fieldwork import lettering
    t=10.6
    cuts=(0.,8.5,17.3,21.86,26.44,31.02,f.w)
    f.shift_letters(batches,GF,'Alu',12.90)
    f.shift_letters(batches,GF,'Frame',4.25)
    f.garage(.16,8.34,False)
    f.box('Obsidian',.26,8.24,3.47,4.07,.29,.831,f.detail)
    for text,x in (('OUT',2.11),('IN',6.39)):
        lettering(component('Sign'),f.p,text,'Frame',x,3.748,.868,.86,.302)
    for j,(l,r) in enumerate(zip(cuts,cuts[1:])):
        if j==0:
            f.pane('Stone',l,r,4.07,t,.12)
        else:
            f.lobby(l+.29,r-.29,t-.68,6 if j==1 else 3,'Pane3',3.86)
            if j==1:
                f.canopy(12.90,8.49,1.98,4.04,5.54)
                f.sliding(12.90,3.26)
                for x in (9.12,16.68):
                    f.box('Light',x-.05,x+.05,.06,3.92,.198,.304,f.detail)
            else:
                glass_shade(f,l+.16,r-.16)
        f.box('Stone',l,r,t-.68,t,.08,.566)
        f.box('Stone',l,r,5.21,5.91,.06,.461)
    for x in cuts:
        a,b=max(0,x-.397),min(f.w,x+.397)
        f.box('Stone',a,b,f.grade(x,.45)-.12,t,.025,.59)
        for i in range(1,10):
            f.pane('Obsidian',a,b,i*1.047,i*1.047+.016,.596,f.detail)
    upper(f,h,t,17,'gf')
    f.box('Steel',0,f.w,t-.06,t+.13,.125,1.03)
    for z in (t+.23,t+1.02):
        f.box('Alu',0,f.w,z,z+.048,.91,.975,f.detail)
    for i in range(25):
        x=.05+i*(f.w-.1)/24
        f.box('Steel',x-.026,x+.026,t+.086,t+1.045,.91,.975,f.detail)
    f.box('Earth',.55,f.w-.55,t+.124,t+.44,.35,.872,f.detail)
    f.shrub_strip(.72,f.w-.72,.38,.872,t)


def revolving(f):
    x,d,r=DRUM
    floor=f.grade(x,d+r)
    # Opaque building body stays intact. Depict the visible drum and wings.
    for i in range(24):
        a,b=pi*i/24,pi*(i+1)/24
        x0,d0=x+r*cos(a),d+r*sin(a)
        x1,d1=x+r*cos(b),d+r*sin(b)
        if i<8 or i>=16:
            f.glass('Pane2',[f.p(u,-v,z) for u,v,z in (
                (x1,d1,f.grade(x1,d1)-.02),(x0,d0,f.grade(x0,d0)-.02),
                (x0,d0,floor+2.63),(x1,d1,floor+2.63))])
        if i in (0,8,16):
            f.post(x0,floor+2.66,.065,d0-.04,d0+.04,'Alu')
        f.detail('Steel',[f.p(u,-v,z) for u,v,z in (
            (x1,d1,floor+2.63),(x0,d0,floor+2.63),
            (x0,d0,floor+2.94),(x1,d1,floor+2.94))])
        f.detail('Obsidian',[f.p(x,-d,floor+2.94),f.p(x1,-d1,floor+2.94),f.p(x0,-d0,floor+2.94)])
    f.post(x-r,floor+2.66,.065,d-.04,d+.04,'Alu')
    f.post(x,floor+2.67,.097,d-.07,d+.07,'Alu')
    f.glass('Smoked',[f.p(u,-v,z) for u,v,z in (
        (x-.53,d+.92,f.grade(x-.53,d+.92)-.02),(x,d,f.grade(x,d)-.02),
        (x,d,floor+2.61),(x-.53,d+.92,floor+2.61))])


def ksign_east(f,h,batches):
    t=10.48
    f.lobby(0,f.w,t,14,'Pane2',3.62)
    f.shift_letters(batches,KS,'Frame',27.06)
    f.canopy(27.06,8.55,2.10,3.87,5.05)
    f.box('Crimson',25.02,25.39,4.17,4.73,2.101,2.162,f.detail)
    f.sliding(29.09,2.76)
    revolving(f)
    f.planter(0)
    upper(f,h,t,28,'ksign')


def ksign_north(f,h,parking):
    t=10.48
    if parking:
        f.garage(0,f.w,True)
        f.box('PearlWhite',0,f.w,3.48,4.56,.06,.667)
        f.lobby(0,f.w,t,3,'Pane1',6.2,sill=4.56)
        f.pane('Pane2',0,f.w,4.56,5.64,.6)
        f.box('Alu',0,f.w,5.63,5.69,.575,.66)
        for i in range(6):
            x=.035+(f.w-.07)*i/5
            f.box('Steel',x-.023,x+.023,4.56,5.66,.582,.645,f.detail)
    else:
        f.lobby(0,f.w,t,7,'Pane2',3.62)
        f.planter(1)
    f.box('Zinc',0,f.w,t-.16,t,.09,.49,f.elevation)
    upper(f,h,t,5 if parking else 14,'ksign')


def ksign_south(f,h):
    """Southern return seen across the open plot in June 2026."""
    top=10.48
    mid=f.w*.5
    f.lobby(0,mid,top,5,'Pane1',4.46)
    # The eastern half reads as a darker double-height rectangular box.
    f.lobby(mid,f.w,top,6,'Pane3',4.46)
    for x in (mid,f.w-.248):
        f.box('Graphite',x,x+.244,f.grade(x,.41)-.077,top,.152,.514)
    for z in (4.407,top-.391):
        f.box('Graphite',mid,f.w,z,z+.391,.113,.533)
    for i in range(1,6):
        x=mid+(f.w-mid)*i/6
        f.post(x,top,.043,.194,.322,'Obsidian')
    upper(f,h,top,15,'ksign')
    # The steps are a visible rise, not a path through the curtain wall.
    # The count and tread dimensions were estimated under partial tree cover.
    l,r,d,e=SOUTH_STEPS
    base=max(f.grade(x,y) for x in (l,r) for y in (d,e))
    for j in range(3):
        lo=d+(e-d)*j/3
        hi=d+(e-d)*(j+1)/3
        rise=base+(3-j)*.148
        bottom=min(f.grade(x,y) for x in (l,r) for y in (lo,hi))-.148
        f.box('Concrete',l,r,bottom,rise-.034,lo,hi,f.detail)
        f.box('Stone',l-.013,r+.013,rise-.034,rise,lo,hi+.019,f.detail)
        f.box('Alu',l+.012,r-.012,rise-.009,rise+.001,hi-.013,hi+.009,f.detail)
    # A low strip represents the foliage mass without adding trees or
    # implying these are the individual trunk positions in the public GIS.
    l,r,d,e=6.34,9.828,.461,1.163
    count=ceil((r-l)/.42)
    for j in range(count):
        x=l+(j+.5)*(r-l)/count
        y=(d+e)/2+.043*sin(j*2.3)
        z=f.grade(x,y)
        f.box('Bark',x-.026,x+.026,z-.066,z+.46,y-.026,y+.026,f.green)
    f.shrub_strip(l,r,d,e)


def build(obj,component,h,batches):
    key=obj.name
    assert key in KEYS and obj['floors']==14 and abs(h-(73.4 if key==GF else 73.5))<.002
    ring=RINGS[key]
    actual=[(v.co.x+obj.location.x,v.co.y+obj.location.y) for v in obj.data.vertices if abs(v.co.z)<.001]
    assert len(actual)==len(ring) and all(min(hypot(x-a,y-b) for a,b in actual)<.002 for x,y in ring)
    surface=Pavement(obj)
    for slot in list(batches):
        if slot[0]==key and slot[1] in ('Facade','Trim','Entry','Detail','Glazing','Elevation'):
            del batches[slot]
    if key==GF:
        ring=(ring[0],*ring[2:])  # internal north collinear vertex stays on GIS body
    for i,(a,b) in enumerate(zip(ring,ring[1:]+ring[:1])):
        f=Wall(a,b,surface,component,secondary=(key==KS and i in (1,3)))
        if key==GF and i==0:
            gf_north(f,h,batches,component)
        elif key==KS and i==0:
            ksign_east(f,h,batches)
        elif key==KS and i in (1,3):
            ksign_north(f,h,i==3)
        elif key==KS and i==7:
            ksign_south(f,h)
        elif f.w<.3:
            f.base('Steel',0,f.w,h,.038)
        else:
            # The remaining faces are still occluded. Use a plain,
            # unlabelled glass grid with no inferred doors or roof features.
            n=round(f.w/1.84)
            # The two southwest returns meet at a re-entrant corner. End
            # the projecting panes at their intersection, not inside the
            # perpendicular wall where the adjacent paving drops away.
            left=.181 if key==KS and i==6 else 0.
            right=f.w-(.181 if key==KS and i==5 else 0.)
            f.lobby(left,right,10.48,n,'Pane1',4.46)
            upper(f,h,10.48,n,'estimate')
    obj['profile']='gf_north' if key==GF else 'ksign_east'
    obj['reviewed_front']='north' if key==GF else 'east, north and south'
    obj['front_grade_estimate']=True
