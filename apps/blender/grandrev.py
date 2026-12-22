"""S-7, 과천 그랑레브 데시앙. See packages/gis/grandrev-review.json.

The municipal unit labels and the LH layout do not agree. Keys are always
municipal geometry IDs. LH numbers identify plan families, not corrections
to the register. No absolute vertex indices are used in the wall selectors.
"""
from math import hypot, sqrt, pi, sin, cos, radians
from architecture import block

TERRACE = 'B_13031'
KEYS = tuple('B_'+str(n) for n in range(11954,11961)) + (TERRACE,)
SLABS = {'B_11954','B_11956','B_11959','B_11960'}
ROAD_PAIR = {'B_11959','B_11960'}
# Reader-facing numbers are added only after a separate image review.
NUMBERS = {'B_11956':'701','B_11959':'707','B_11960':'706'}
# The two narrow cooling cabinet rows here follow 55A and 55B unit
# plans, pp. 22 and 26 of the 2020.12 LH S7 brochure. Mirror on handoff
# between units. The final bay sizes scale to each municipal wall.
PLAN_A = (('vent',1.42),('bed',1.83),('living',3.73),('bed',2.52),('bed',2.8))
PLAN_B = (('bed',2.86),('bed',2.86),('living',3.44),('vent',1.51))
PLAN_WIDE = (('vent',1.66),('bed',2.65),('living',4.56),('bed',2.72),('bed',2.76))
# Roof access cores, following the pre-existing observed zones. These
# tuples only place trims on cores that already exist in RoofStudy.
CORES = {
    'B_11954': ((-9.5,12,-45,6,4.2),(11,-8,-45,6,4.2)),
    'B_11955': ((6.5,2.5,45,7,5),),
    'B_11956': ((1,2,-45,6,4.2),),
    'B_11957': ((5,4,45,7,5),),
    'B_11958': ((6.5,2.5,45,7,5),),
    'B_11959': ((-12,12,-45,6,4.2),(9,-8,-45,6,4.2)),
    'B_11960': ((-12,12,-45,6,4.2),(9,-8,-45,6,4.2)),
}


class _Face:
    def __init__(self,obj,component,a,b,h):
        self.key=obj.name
        self.h=h
        self.count=int(obj['floors'])
        self.s=h/self.count
        self.w=hypot(b.x-a.x,b.y-a.y)
        dx,dy=(b.x-a.x)/self.w,(b.y-a.y)/self.w
        self.facing=('S' if dx>0 else 'N')+('W' if dy<0 else 'E')
        self.u=(a.x+b.x-a.y-b.y)/sqrt(8)
        self.v=(a.x+b.x+a.y+b.y)/sqrt(8)
        self.extra=self.key!=TERRACE and self.facing in ('NE','NW') and self.w>=2.55
        self.base=min(3*self.s,.16*h)
        self.skin=component('Facade')
        self.trim=component('Elevation' if self.extra else 'Trim')
        self.detail=component('Detail')
        self.sign=component('Sign')
        self.frame=lambda x,y,z: (obj.location.x+a.x+x*dx-y*dy,
                                  obj.location.y+a.y+x*dy+y*dx,z)

    def panel(self,mat,a,b,z,t,d,submit=None):
        if b-a<.003 or t-z<.003:
            return
        (submit or self.skin)(mat,[self.frame(x,-d,h) for x,h in
                                   ((a,z),(b,z),(b,t),(a,t))])

    def box(self,mat,a,b,z,t,near,far):
        if min(b-a,t-z,far-near)>.003:
            block(self.trim,mat,self.frame,a,b,-far,-near,z,t)

    def pane(self,x,w,z,t,divisions,rail=False,level=0):
        """Three centimetre gaskets, metal sill, returns and outside railing."""
        l,r=x-w/2,x+w/2
        self.panel('Obsidian',l-.056,r+.056,z-.052,t+.051,.124)
        for j in range(divisions):
            a=l+j*w/divisions
            tint=(level*3+j+round(x*3))%11
            m='Smoked' if tint==2 else 'Pane0' if tint==5 else 'Pane3'
            self.panel(m,a+.022,a+w/divisions-.022,z,t,.138)
            if tint in (1,7):
                self.panel('Blind',a+.023,a+w/divisions-.023,t-(t-z)*.31,t,.145)
        if not rail:
            self.panel('Alu',l-.083,r+.083,z-.09,z-.033,.21,self.trim)
            return
        for xx in (l-.042,r+.042):
            self.trim('Graphite',[self.frame(xx,-d,v) for d,v in
                                   ((.123,z-.046),(.253,z-.046),(.253,t+.045),(.123,t+.045))])
        self.trim('Zinc',[self.frame(a,-d,z-.042) for a,d in
                          ((l-.082,.12),(l-.082,.39),(r+.082,.39),(r+.082,.12))])
        self.panel('Steel',l-.082,r+.082,z-.12,z-.042,.39,self.trim)
        chamfer=.26 if self.key=='B_11957' and divisions==3 else 0.
        for dz in (.079,.904,1.013):
            self.panel('Graphite',l+chamfer-.071,r-chamfer+.071,z+dz,z+dz+.041,.343,self.trim)
            if chamfer:
                for xx,side in ((l,1),(r,-1)):
                    self.trim('Steel',[self.frame(xx+side*a,-d,z+dz+dy)
                                       for a,d,dy in ((0,.146,0),(chamfer,.343,0),
                                                      (chamfer,.343,.041),(0,.146,.041))])
        # Keep bars as flat strips in the same batch. A boxed railing for
        # each upright would make this residential block costly at street level.
        n=max(4,round(w/.166))
        for i in range(n+1):
            xx=l+i*w/n
            d=.347-.197*max(0.,1.-min(xx-l,r-xx)/chamfer) if chamfer else .347
            self.panel('Obsidian',xx-.014,xx+.014,z+.104,z+1.035,d,self.trim)
        for xx in (() if chamfer else (l,r)):
            self.trim('Steel',[self.frame(xx,-d,z+v) for d,v in
                               ((.139,1.017),(.34,1.017),(.34,1.052),(.139,1.052))])

    def vent(self,x,width,z,t):
        # Dark open louvres seen in the completion photos. The plan indicates
        # an enclosed AC space, so no exposed condensers are added.
        w=min(.925,width*.77)
        l,r=x-w/2,x+w/2
        self.panel('Graphite',l-.039,r+.039,z,t,.128)
        self.panel('Obsidian',l,r,z+.049,t-.049,.141)
        mid=z+(t-z)*.45
        self.panel('Zinc',l+.035,r-.035,mid,t-.062,.16,self.trim)
        for j in range(7):
            a=z+.086+j*(mid-z-.09)/7
            self.panel('Alu',l+.032,r-.032,a,a+.029,.175,self.trim)

    def belt(self):
        # Narrow joint lines on the polished dark stone plinth.
        self.panel('Stone',0,self.w,.019,self.base,.03)
        for i in range(1,round(self.base/.83)):
            z=self.base*i/round(self.base/.83)
            self.panel('Graphite',0,self.w,z,z+.018,.045,self.trim)
        for i in range(1,round(self.w/1.28)):
            x=self.w*i/round(self.w/1.28)
            self.panel('Graphite',x,x+.023,.052,self.base,.046,self.trim)
        self.box('Zinc',0,self.w,self.base-.058,self.base+.036,.028,.167)

    def roofline(self):
        # Raised white lip with a narrow metal coping. All extra thickness
        # stays outside the observed panel and lift-room footprints.
        h,w=self.h,self.w
        self.box('PearlWhite',0,w,h-.27,h+.068,-.027,.228)
        self.box('Alu',0,w,h+.069,h+.11,-.052,.249)
        if w>3.2:
            for dz in (.31,.61,.99):
                self.box('Steel',0,w,h+dz,h+dz+.037,-.14,-.092)
            n=max(1,round(w/1.57))
            for i in range(n+1):
                x=i*w/n
                self.box('Zinc',x-.022,x+.022,h+.04,h+1.026,-.153,-.097)


def _front_groups(f):
    """Layout types chosen by footprint and face, not by the unit label."""
    k,w=f.key,f.w
    if f.facing=='SW':
        if k=='B_11956' and w>25:
            return (PLAN_A,PLAN_A[::-1])
        if k=='B_11954' and w>50:
            return (PLAN_WIDE,PLAN_A[::-1],PLAN_A,PLAN_A[::-1])
        if k in ROAD_PAIR and w>35:
            return (PLAN_A,PLAN_A[::-1],PLAN_B)
        if k in ROAD_PAIR and w>24:
            return (PLAN_A,PLAN_A[::-1])
        if w>9:
            return (PLAN_B if k!='B_11957' else PLAN_WIDE,)
        if w>6:
            return ((('bed',2.75),('living',3.86)),)
        if w>4.2:
            return ((('living',3.4),('vent',1.5)),)
        if w>2.6 and k=='B_11957':
            return ((('bed',3.4),),)
    if f.facing=='SE':
        if w>19:
            return (PLAN_B[::-1],PLAN_A)
        if k not in SLABS:
            if w>=8.5:
                return (PLAN_B,)
            if w>=5.4:
                return ((('vent',1.47),('living',3.26),('bed',2.61)),)
    return ()


def _paint(f,group,bay,level):
    """Estimated colour blocks scaled to the number of registered levels."""
    k,n=f.key,f.count
    if level<3:
        return 'Stone'
    if k=='B_11956':
        return 'Cover' if level in (11,12) else 'PearlWhite'
    if k in ROAD_PAIR:
        if f.facing=='SE' and group==1:
            return 'Ivory' if 5<=level<11 else 'PearlWhite'
        if group==0 and bay<3 and level>=n-5:
            return 'Ivory'
        if bay in (0,4) or level in (8,9):
            return 'Zinc'
        return 'PearlWhite'
    if k=='B_11954':
        return 'Zinc' if (group==0 or group==3 and level<n-5) else 'PearlWhite'
    if k=='B_11957':
        return 'Concrete' if bay%3==0 else 'Graphite'
    if k=='B_11958':
        if level>=n-5 and f.facing=='SW':
            return 'Ivory'
        return 'Graphite' if bay in (2,3) else 'PearlWhite'
    if k=='B_11955':
        if level>=n-6 and f.facing=='SE':
            return 'Ivory'
        return 'Zinc' if bay in (0,3) else 'PearlWhite'
    return 'PearlWhite'


def _portal(f,x,width):
    """Shaded piloti and projecting stone surround; no inferred lettering."""
    l,r=x-width/2,x+width/2
    h=f.s*.884
    f.panel('Obsidian',l,r,.002,h,.171)
    for a in (l+.05,x-.24,r-.38):
        f.box('Concrete',a,a+.33,.002,h,.124,.465)
    f.box('Building',l-.04,r+.04,h-.093,h+.32,.115,.495)
    f.box('Graphite',l-.12,r+.12,h-.198,h-.095,.13,.552)
    for x0,x1 in ((l+.381,x-.251),(x+.105,r-.395)):
        f.panel('Shade',x0+.11,x1-.111,.055,h-.216,.184)
        f.panel('Graphite',(x0+x1)/2-.024,(x0+x1)/2+.024,.062,h-.214,.195)
        f.panel('Steel',x0,x1,h-.315,h-.271,.208)
    if f.key=='B_11956' and f.facing=='SW' and x<10 and f.key in NUMBERS:
        from fieldwork import lettering
        lettering(f.sign,f.frame,NUMBERS[f.key],'Obsidian',x,h+.137,.539,.84,.313)


def _front(f,groups):
    k,w,n,s=f.key,f.w,f.count,f.s
    f.belt()
    total=sum(v for group in groups for _,v in group)
    pos=0.
    boundaries=[0.]
    for gi,group in enumerate(groups):
        for i,(kind,span) in enumerate(group):
            width=span*w/total
            x=pos+width/2
            for j in range(n):
                z,t=j*s,(j+1)*s
                tone=_paint(f,gi,i,j)
                if j>=3:
                    f.panel(tone,pos,pos+width,z,t,.061)
                if j==0 and not (k=='B_11955' or k in ROAD_PAIR and gi in (1,2)):
                    continue
                if kind=='vent':
                    f.vent(x,width,z+.274,t-.377)
                else:
                    opening=min(width-.39,width*(.79 if kind=='living' else .61))
                    f.pane(x,opening,z+.32,t-.39,3 if kind=='living' else 2,
                           rail=True,level=j)
                if k in ('B_11957','B_11958') and j>=3:
                    if j%3!=2:
                        f.panel('Frame',pos,pos+width,t-.136,t+.042,.083,f.trim)
                    if i%2==0:
                        f.panel('Frame',pos,pos+.15,z,t,.091,f.trim)
                if k in ROAD_PAIR and j in (7,13):
                    f.panel('Frame',pos,pos+width,t-.22,t+.022,.093,f.trim)
            pos+=width
        boundaries.append(pos)
    for x in boundaries[1:-1]:
        f.box('Graphite',x-.10,x+.10,f.base,f.h-.31,.074,.194)
    for x in (.017,w-.191):
        f.box('Frame',x,x+.171,f.base,f.h-.16,.055,.176)
    if f.facing=='SW' and w>18:
        _portal(f,min(6.2,w*.24),min(6.96,w*.31))
        if k=='B_11954':
            _portal(f,w-5.54,6.32)
        if k in ROAD_PAIR:
            f.panel('Graphite',.12,w*.286,n*s-5*s,n*s-.245,.076)
            # Fine reveal along the top five floors, kept behind the glass.
            for i in (0,1):
                f.box('Frame',i*w*.286,i*w*.286+.172,(n-5)*s,n*s-.11,.069,.291)
    elif k=='B_11957' and f.facing=='SE' and w>10:
        _portal(f,w*.49,6.45)
    elif k=='B_11958' and f.facing=='SW' and w>10:
        _portal(f,w*.5,5.29)


def _road_side(f):
    """Differentiate the stair returns from the unit backs on the two road slabs."""
    n,s,w = f.count,f.s,f.w
    east = f.key=='B_11959'
    if f.facing=='NE' and f.v>12:
        # Outside of the projecting L-shaped end. Thin service slots between
        # horizontal bands instead of a residential window on every panel.
        f.panel('Blue',0,w,f.base,f.h,.058)
        f.panel('Zinc',w*.68,w,f.base,f.h,.064)
        for a in (.16,.68):
            f.box('Frame',w*a,w*a+.217,f.base,f.h,.065,.208)
        for j in range(3,n):
            z=j*s
            f.panel('Obsidian',w*.29,w*.53,z+1.41,z+1.91,.112)
            for k in range(3):
                f.panel('Steel',w*.29,w*.53,z+1.48+k*.133,z+1.516+k*.133,.127,f.trim)
            if j%3==0:
                f.box('Frame',0,w,z,z+.34,.081,.269)
        return
    if f.facing=='NE' and f.v>3.6 and w>6.9:
        # Stairs and glazing on the two projecting cores. The landing face
        # changes projection by several decimetres every third storey.
        mirrored=f.u<0
        def interval(l,r):
            return (w*(1-r),w*(1-l)) if mirrored else (w*l,w*r)
        f.panel('Graphite',0,w,f.base,f.h,.057)
        f.panel('PearlWhite',*interval(0,.285),f.base,f.h,.061)
        gl,gr=interval(.294,.466)
        f.panel('Steel',gl,gr,s,f.h-.12,.161)
        f.panel('Blue',*interval(.47,1.),f.base,f.h,.065)
        for xx in (gl,gr):
            f.box('Alu',xx-.06,xx+.06,s,f.h-.093,.16,.29)
        for j in range(1,n):
            z=j*s
            for k in range(2):
                f.panel('Pane0' if (j+k)%4 else 'Smoked', gl+.042,gr-.042,
                        z+k*s/2+.043,z+(k+1)*s/2-.041,.166)
            f.panel('Zinc',gl,gr,z+.036,z+.124,.205,f.trim)
            if j<3:
                continue
            l,r=interval(.537,.948)
            proj=.22+.16*((j//3+int(east))%3)
            f.box('Zinc' if j//3%2 else 'Concrete',l,r,z,z+s-.012,.064,proj)
            f.panel('Graphite',l+.15,r-.15,z+.63,z+2.16,proj+.022)
            for k in range(2):
                start=l+.21+(r-l-.38)*k/2
                f.panel('Pane3',start,start+(r-l-.38)*.5-.043,
                        z+.699,z+2.092,proj+.038)
            if j%3==0:
                f.box('Frame',l-.23,r+.28,z-.09,z+.21,.097,proj+.12)
            x1,x2=interval(.043,.213)
            f.panel('Obsidian',x1,x2,z+1.16,z+1.603,.115)
        _portal(f,w*.5,min(4.12,w*.64))
        return
    # Inset surfaces between projecting cores. Mix a narrow vertical
    # return, horizontal kitchen glazing and the intermittent band.
    tone='PearlWhite' if w>3.65 else 'Graphite'
    f.panel(tone,0,w,f.base,f.h,.061)
    if w<2.35:
        f.panel('Zinc',0,.23,f.base,f.h,.103,f.trim)
        return
    reverse=(f.u<0) != east
    anchor=w*(.27 if reverse else .73)
    for j in range(1,n):
        z=j*s
        if j>=3 and (j+int(reverse))%3==0:
            f.box('Frame',0,w,z-.06,z+.215,.072,.188)
        if j>=3 and (j//3)%2 and f.facing=='NW':
            f.panel('Blue',0,w,z+.244,z+s-.041,.075)
        if w>4.7:
            f.pane(anchor,min(1.92,w*.39),z+1.21,z+2.05,2,level=j)
            f.pane(w-anchor,.65,z+.91,z+2.312,1,level=j)
        elif f.facing=='NW':
            f.pane(w*.55,w*.28,z+.71,z+2.365,1,level=j)
        else:
            f.pane(w*.5,w*.44,z+1.31,z+1.84,1,level=j)


def _back(f):
    """Road-facing core, side walls and small rear service windows."""
    k,w,n,s=f.key,f.w,f.count,f.s
    f.belt()
    if w<1.22:
        f.panel('PearlWhite',0,w,f.base,f.h,.046)
        return
    end = k in SLABS and f.facing=='NW' and f.u<(-10 if k=='B_11956' else -18.)
    if end:
        # Preserve the distinct road observations of the broad west wall,
        # its fine returns, and the white wall by the management entrance.
        if k=='B_11956':
            f.panel('PearlWhite',0,w,f.base,f.h,.051)
            for x in (w*.21,w*.49,w*.77):
                f.panel('Alu',x-.068,x+.068,.12,f.base,.075,f.trim)
            for i in range(3,n):
                f.panel('Alu',0,w,i*s,i*s+.018,.069,f.trim)
        elif k in ROAD_PAIR:
            f.panel('PearlWhite',0,w,f.base,f.h,.057)
            f.panel('Graphite',.16,w*.36,f.base,f.h,.063)
            for i in range(3,n):
                z=i*s
                f.panel('Frame',0,w,z,z+.224,.091,f.trim)
                if w>3:
                    if i==5:
                        continue
                    f.pane(w*.55,1.06,z+1.08,z+1.67,1)
                    f.pane(w*.86,.44,z+.76,z+1.76,1)
        else:
            f.panel('PearlWhite',0,w,f.base,f.h,.052)
            for i in (n//3,2*n//3):
                f.panel('Graphite',0,w,i*s,(i+1)*s,.064)
        if k in NUMBERS and w>5:
            from fieldwork import lettering
            lettering(f.sign,f.frame,NUMBERS[k],'Obsidian',w*.61,5.56*s,.194,2.49,1.33)
        return
    if k in SLABS and f.facing=='SE' and abs(f.u)>11 and w>6.8:
        f.panel('PearlWhite',0,w,f.base,f.h,.051)
        if k=='B_11954':
            f.panel('Graphite',w*.21,w*.89,f.base,f.h,.063)
            for i in range(3,n,2):
                f.panel('Frame',0,w,i*s,i*s+.225,.079)
        return
    if k=='B_11959' and f.facing=='NE' and f.u < -26 and w > 2.5:
        from fieldwork import lettering
        f.panel('Graphite',0,w,f.base,f.h,.065)
        for j in range(3,n):
            f.panel('Alu',0,w,j*s,j*s+.187,.117,f.trim)
        lettering(f.sign,f.frame,NUMBERS[k],'Frame',w/2,5.56*s,.19,2.17,1.08)
        return
    if k in ROAD_PAIR and f.facing in ('NE','NW'):
        _road_side(f)
        return
    core = ((f.facing=='NE' and (w>6.7 or k not in SLABS and w>4.9)) or
            (f.facing=='NW' and k not in SLABS and w>=5.))
    if core:
        count=max(2,round(w/2.79))
        span=w/count
        for i in range(count):
            l,r=i*span,(i+1)*span
            shaft = i==count-1
            surface = 'Graphite' if shaft else 'PearlWhite'
            if k=='B_11957' and i==0:
                surface='Zinc'
            f.panel(surface,l,r,f.base,f.h-.071,.051)
            if shaft:
                f.box('Steel',r-.195,r-.054,f.base,f.h-.046,.064,.18)
                f.box('Frame',l,l+.104,f.base,f.h-.046,.091,.206)
            for j in range(1,n):
                z=j*s
                if shaft and j>=3:
                    if j%2:
                        f.panel('Stone',l+.106,r-.21,z,z+s,.065)
                    f.pane((l+r)/2,min(.73,span*.43),z+.9,z+2.13,1,level=j)
                else:
                    f.pane((l+r)/2,min(1.16,span*.6),z+1.10,z+2.22,2,level=j)
            for j in range(4,n,5):
                f.panel('Frame',l,r,j*s-.16,j*s+.039,.105,f.trim)
        if f.facing=='NE' and w>7.02 and f.v>1.:
            _portal(f,w*.5,min(4.12,w*.64))
        if k=='B_11957' and f.facing=='NW':
            for j in range(3,n):
                for row in range(4):
                    z=j*s+.189+row*.067
                    f.panel('Steel',.19,w-.21,z,z+.041,.121,f.trim)
    else:
        f.panel('PearlWhite' if w>3.6 else 'Zinc',0,w,f.base,f.h,.049)
        if w>2.4:
            bays=2 if w>4.84 else 1
            for j in range(1,n):
                z=j*s
                for i in range(bays):
                    width=min(w/bays*.66,1.39 if i==0 else .847)
                    f.pane(w*(i+.5)/bays,width,z+1.049,z+2.25,2 if width>1. else 1,level=j)
        if k in ROAD_PAIR and f.facing=='NE':
            f.panel('Graphite',.084,min(w-.03,.364),f.base,f.h,.076)
            for i in range(3,n,3):
                f.panel('Alu',0,w,i*s,i*s+.225,.083,f.trim)
        if k=='B_11957' and f.facing=='NW' and w>2.65:
            for j in range(3,n):
                for row in range(4):
                    z=j*s+.189+row*.067
                    f.panel('Steel',.19,w-.21,z,z+.041,.121,f.trim)


def _cores(obj,component,h):
    from architecture import block
    detail=component('Detail')
    for x,y,angle,w,d in CORES[obj.name]:
        c,s=cos(radians(angle)),sin(radians(angle))
        def frame(a,b,z):
            return obj.location.x+x+a*c-b*s,obj.location.y+y+a*s+b*c,h+z
        def box(mat,l,r,a,b,z,t):
            block(detail,mat,frame,l,r,a,b,z,t)
        for sign in (-1,1):
            a=sign*(w/2-.107)
            # Existing enclosures occupy z=.065..2.975 m in RoofStudy.
            # Panel joints and louvres remain within the reviewed roof zones.
            for j in range(5):
                z=.51+j*.417
                box('Zinc',a-.057,a+.057,-d/2+.24,d/2-.24,z,z+.032)
            box('Shade',a-.064,a+.064,-.89,.89,1.14,2.12)
            for j in range(7):
                z=1.17+j*.13
                box('Alu',a-.078,a+.078,-.85,.85,z,z+.037)
        for i in range(3):
            a=-1.01+i*.225
            box('Zinc',a,a+.113,-d/2+.266,d/2-.264,2.76,2.831)
        box('Alu',.62,1.84,-.57,.88,2.761,2.87)
        box('Steel',.67,1.79,-.52,.83,2.87,2.92)


def _terrace(f):
    """The municipal outline is a ~3 m deep riverside strip at this ID.
    No extension beyond its back wall is assumed to complete a dwelling.
    """
    w,s=f.w,f.s
    f.panel('Building',0,w,.018,f.h,.037)
    if f.facing not in ('SW','NE'):
        for z in (.18,s-.24,f.h-.24):
            f.box('Concrete',0,w,z,z+.22,.04,.136)
        return
    # Four planned dwelling bays and one common central bay, both levels.
    cuts=(.0,.22,.438,.562,.78,1.)
    for bay,(l,r) in enumerate(zip(cuts,cuts[1:])):
        l,r=l*w,r*w
        length=r-l
        for j in range(2):
            z=j*s
            if f.facing=='SW':
                f.box('Concrete',l,r,z+.031,z+.242,.024,.53)
                f.box('Frame',l,r,z+s-.366,z+s-.097,.026,.592)
                f.box('PearlWhite',l,l+.295,z+.24,z+s-.12,.019,.659)
                if bay==2:
                    f.panel('Steel',l+.32,r-.39,z+.251,z+s-.371,.063)
                    f.pane((l+r)/2,length*.76,z+.299,z+s-.583,5)
                else:
                    for a,b in ((.085,.315),(.354,.612),(.681,.918)):
                        f.pane(l+length*(a+b)/2,length*(b-a),z+.37,z+s-.604,3)
                    f.box('Alu',l+.112,r-.186,z+.262,z+.306,.14,.819)
                    for dz in (.39,1.19,1.32):
                        f.box('Steel',l+.26,r-.14,z+dz,z+dz+.046,.692,.736)
                    for i in range(1,round(length/.178)):
                        x=l+length*i/round(length/.178)
                        f.panel('Graphite',x,x+.024,z+.37,z+1.32,.706,f.trim)
            else:
                for i in range(3):
                    x=l+length*(i+.5)/3
                    f.pane(x,1.62,z+1.06,z+2.49,2)
            f.box('Zinc',l,r,z+s-.096,z+s-.028,.032,.173)
    if f.facing=='SW':
        # A narrow vegetated terrace, consistent with the 2020 LH rendering.
        for i in range(8):
            x=1.06+(w-2.12)*i/8
            size=(w-2.12)/8-.52
            f.box('Concrete',x,x+size,f.h+.082,f.h+.283,-2.69,-.36)
            f.box('Lawn',x+.109,x+size-.108,f.h+.284,f.h+.376,-2.55,-.49)
            for j in range(6):
                xx=x+.68+j*(size-1.35)/5
                f.box('Leaf'+str(j%4),xx-.474,xx+.474,f.h+.38,f.h+.57+.16*(j%2),-1.54,-.73)


def build(obj,component,h,batches):
    """Replace cladding only. Keep the authoritative body and all RoofStudy geometry."""
    key=obj.name
    assert key in KEYS and abs(obj['height']-h)<.002
    for group in list(batches):
        if group[0]==key and group[1] in {'Facade','Trim','Elevation','Entry','Glazing','Equipment'}:
            del batches[group]
    walls=0
    origin=obj.location.copy()
    for face in obj.data.polygons:
        if len(face.vertices)!=4 or abs(face.normal.z)>.01:
            continue
        a,b=(obj.data.vertices[i].co.copy() for i in face.vertices[:2])
        if hypot(b.x-a.x,b.y-a.y)<.08:
            continue
        f=_Face(obj,component,a,b,h)
        f.roofline()
        if key==TERRACE:
            _terrace(f)
            continue
        if f.extra:
            walls+=1
        groups=_front_groups(f)
        if groups:
            _front(f,groups)
        else:
            _back(f)
    if key!=TERRACE:
        assert walls>0
        obj['extra_walls']=walls
        _cores(obj,component,h)
    obj['profile']='grandrev'
    obj['lh_layout']='https://apply.lh.or.kr/lhapply/apply/wt/wrtanc/selectWrtancInfo.do?aisTpCd=39&ccrCnntSysDsCd=02&mi=1027&panId=0000060891&uppAisTpCd=39'
    assert obj.location==origin
