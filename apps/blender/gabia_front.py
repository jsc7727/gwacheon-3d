"""Gabia @. Southern street arcade and the SE service facade.

Geometry in local ENU metres; Z is relative to the pre-existing podium.
Keep the registered shell, courtyard void, northern service wing, roof,
planting and the original lettering. The arcade is an external visual
study; it does not imply public access through the office interior.
"""
from math import cos, sin, pi, hypot, ceil
from random import Random

from frontage_grade import Pavement
from gail_houses import Front

KEY='B_12873'
SOUTH=((-395.085,537.722),(-319.867,513.579))
SPLIT=(-375.629,531.477)
SERVICE=(SOUTH[1],(-306.078,543.381))
BAND=8.65
COLUMNS=(1.08,9.87,18.66,27.45,36.24,45.03)
BEDS=((2.2,7.8,3.52,4.85),(20.4,24.73,3.64,4.98),
      (39.45,43.66,3.87,5.21),(52.61,56.63,3.43,4.98),
      (67.42,72.71,3.65,5.25))
STAIRS=((12.04,16.82),(30.1,35.14),(59.39,64.61))
CONDENSERS=(24.14,25.49,26.84)


def obstacle_specs():
    for s in COLUMNS:
        yield SOUTH,(s-.42,s+.42,.706,1.576)
    for bed in BEDS:
        yield SOUTH,bed
    for l,r in STAIRS:
        yield SOUTH,(l,r,.224,1.327)
    for s in CONDENSERS:
        yield SERVICE,(s,s+1.149,.272,.903)


def obstacles():
    rings=[]
    for ((x,y),(u,v)),(l,r,b,t) in obstacle_specs():
        w=hypot(u-x,v-y)
        a,c=(u-x)/w,(v-y)/w
        rings.append([[round(x+a*s+c*d,5),round(y+c*s-a*d,5)]
                      for s,d in ((l,b),(l,t),(r,t),(r,b))])
    return rings


def cut_ground_floor(batches,front,side):
    # The earlier curtain-wall panels were generated up to the base of the
    # white fins. Clip the few full-height reveals at that horizontal seam.
    # Never change adjacent faces whose vertices straddle the wall corners.
    for k,(points,faces) in list(batches.items()):
        if k[0]!=KEY or k[1] not in ('Facade','Glazing','Trim'):
            continue
        if k[1]=='Trim' and k[2]=='Frame':continue
        groups=[]
        for w in (front,side):
            groups.append({i for i,(x,y,z) in enumerate(points) for s,d in [w.local(x,y)]
                           if -.026<s<w.w+.026 and .022<d<1.003})
        fresh=[]
        for face in faces:
            low=min(points[i][2] for i in face)
            if low>=BAND-.001 or not any(g.issuperset(face) for g in groups):
                fresh.append(face)
                continue
            if max(points[i][2] for i in face)<=BAND+.001:continue
            clipped=[]
            for j,i in enumerate(face):
                p=points[i]
                q=points[face[(j+1)%len(face)]]
                if p[2]>=BAND:clipped.append(i)
                if (p[2]-BAND)*(q[2]-BAND)<0:
                    f=(BAND-p[2])/(q[2]-p[2])
                    clipped.append(len(points))
                    points.append((p[0]+f*(q[0]-p[0]),p[1]+f*(q[1]-p[1]),BAND))
            if len(clipped)>=3:fresh.append(tuple(clipped))
        if not fresh:
            del batches[k]
            continue
        ids=sorted({i for f in fresh for i in f})
        index={i:j for j,i in enumerate(ids)}
        batches[k]=([points[i] for i in ids],[tuple(index[i] for i in f) for f in fresh])


class Arcade(Front):
    def label(self,text,x,z,d,width,height):
        from fieldwork import lettering
        lettering(self.sign,lambda s,v,h:self.p(s,-v,h),text,'Frame',x,z,d,width,height)

    def plinth(self,mat,l,r,d,e,t):
        # Sample the four vertical sides separately. The upper surface
        # stays level even where the front garden edge is below the rear.
        sides=((l,e,r,e),(r,e,r,d),(r,d,l,d),(l,d,l,e))
        for x,y,u,v in sides:
            n=max(1,ceil(hypot(u-x,v-y)/.139))
            verts=[]
            for i in range(n+1):
                s=x+(u-x)*i/n
                q=y+(v-y)*i/n
                z=self.grade(s,q)-.028
                assert z<t
                verts.extend((self.p(s,q,z),self.p(s,q,t)))
            self.trim(mat,verts,[(j,j+2,j+3,j+1) for j in range(0,2*n,2)])
        self.trim(mat,[self.p(x,y,t) for x,y,_,_ in sides])

    def automatic(self,l,r):
        mid=.5*(l+r)
        # Central sliding panels and fixed sidelights under a metal transom.
        self.shop(l,r,2.61,4,1.981,(),edge='Alu')
        self.box('Frame',l-.072,r+.072,.083,.343,2.038,2.343)
        for s in (l,r):
            self.pier('Frame',s-.094,s+.094,2.045,.332)
        self.box('Obsidian',mid-.167,mid+.167,.34,.388,2.046,2.108)
        for a,b in ((l+.138,mid-.238),(mid+.238,r-.138)):
            self.box('Steel',a,b,.241,.258,.92,.954)
        self.box('Alu',mid-.035,mid+.035,.199,.261,1.015,1.985)

    def step(self,l,r):
        # Two short exterior risers. The 3D deck does not establish a
        # walkable interior threshold; reserve its footprint in walk.py.
        z=max(self.grade(l+(r-l)*i/32,d) for i in range(33) for d in (.224,.88,1.327))
        self.plinth('Concrete',l,r,.224,1.327,z+.092)
        self.box('Stone',l,r,.225,.94,z+.09,z+.205)
        for d,t in ((1.327,z+.092),(.94,z+.205)):
            self.box('Curb',l-.008,r+.008,d-.093,d+.014,t-.019,t+.004)
        for i in range(1,6):
            x=l+(r-l)*i/6
            for a,b,t in ((.223,.845,z+.206),(.942,1.232,z+.093)):
                self.box('Graphite',x,x+.006,a,b,t-.005,t+.002)

    def planter(self,l,r,d,e):
        z=max(self.grade(s,u) for s in (l,(l+r)*.5,r) for u in (d,e))+.304
        self.plinth('Concrete',l,r,d,e,z)
        for a,b,c,t in ((l,r,d,d+.095),(l,r,e-.095,e),(l,l+.095,d+.095,e-.095),(r-.095,r,d+.095,e-.095)):
            self.box('Curb',a,b,c,t,z-.011,z+.057)
        self.box('Earth',l+.099,r-.099,d+.099,e-.099,z-.002,z+.024)
        rng=Random(round(160*l))
        # Low shrubs only. Keep all existing urban tree anchors and counts.
        for i in range(int((r-l)*14)):
            x=rng.uniform(l+.16,r-.16)
            y=rng.uniform(d+.17,e-.17)
            size=rng.uniform(.119,.249)
            rise=rng.uniform(.145,.379)
            vs=[self.p(x+size*cos(j*pi/3),y+size*sin(j*pi/3),z+.03) for j in range(6)]
            vs.extend(self.p(x+size*.73*cos(j*pi/3),y+size*.73*sin(j*pi/3),z+rise*.78) for j in range(6))
            vs.append(self.p(x,y,z+rise))
            fs=[(j,j+6,6+(j+1)%6,(j+1)%6) for j in range(6)]
            fs.extend((6+j,12,6+(j+1)%6) for j in range(6))
            self.trim(rng.choice(('Leaf1','Leaf2','Leaf4')),vs,fs)

    def office(self):
        # A dark backing separates the sawtooth glass from the original mass.
        self.skirt('Shade',0,self.w,BAND,.073)
        for a,b,n in ((.042,12.114,8),(16.741,30.18,9),(35.074,45.01,7)):
            self.shop(a,b,2.61,n,1.87)
        self.automatic(12.15,16.705)
        self.automatic(30.215,35.04)
        self.window(.076,45.042,2.662,4.126,30,'Steel','Pane2')
        self.window(.076,45.042,4.693,8.142,30,'Steel','Pane0')
        self.box('Graphite',0,45.072,.085,.264,4.159,4.67)
        for x in COLUMNS:
            # Tall square columns behind the outer edge of the slatted soffit.
            self.plinth('Stone',x-.42,x+.42,.706,1.576,.152)
            self.box('Frame',x-.378,x+.378,.755,1.535,.139,8.313)
            self.box('Alu',x-.39,x+.39,.749,1.545,.152,.223)
            self.box('PearlWhite',x-.393,x+.393,.735,1.557,8.065,8.292)
        self.box('Shade',0,45.497,.044,1.713,8.268,8.609)
        for j in range(285):
            x=.078+j*.1597
            self.box('Alu',x-.021,x+.021,.125,1.71,8.204,8.285)
        for i in range(16):
            x=1.85+i*2.776
            self.box('Frame',x-.074,x+.074,.911,1.052,8.194,8.242)
        self.box('Frame',-.039,45.559,1.691,1.775,8.227,BAND)
        # Two storeys of retail glazing, interrupted by the dark sign ribbon.
        self.shop(45.094,59.535,2.805,10,1.92)
        self.shop(59.602,64.366,2.805,4,1.92,(1,2))
        self.shop(64.428,78.93,2.805,10,1.92)
        self.box('Graphite',45.072,self.w,.102,.684,2.793,4.593)
        for i in range(24):
            x=45.12+i*1.409
            self.box('Stone',x,x+1.399,.676,.709,2.832,4.558)
        self.label('COMMA',56.57,3.704,.772,4.552,.628)
        self.label('G',53.141,3.708,.78,1.045,1.038)
        self.label('Gabia  P  >>',73.141,3.685,.778,5.805,.769)
        self.window(45.12,78.931,4.635,8.341,23,'Steel','Pane0')
        self.box('Shade',45.099,self.w,.105,.225,8.387,8.619)
        self.label('SOLDAM',70.136,6.192,.282,4.044,.601)
        for l,r in STAIRS:
            self.step(l,r)
        for row in BEDS:
            self.planter(*row)

    def service(self):
        self.skirt('Stone',0,self.w,4.575,.094)
        for j in range(1,8):
            z=.598*j
            self.panel('Graphite',0,self.w,z,z+.018,.101,self.trim)
        for j in range(1,23):
            x=1.452*j
            self.panel('Graphite',x,x+.012,0.,4.572,.101,self.trim)
        self.box('Graphite',0,self.w,.05,.362,4.553,4.687)
        self.window(.052,self.w-.056,4.685,8.574,22,'Steel','Pane1')
        for i in (2,8,15,19):
            a=.077+i*(self.w-.104)/22
            self.panel('Pane3',a,a+1.423,6.102,6.81,.164,self.glass)
            self.box('Steel',a,a+1.422,.158,.242,6.082,6.136)
        # Closed, shallow aluminium shutter. No traversable garage opening.
        l,r=13.26,21.83
        self.skirt('Steel',l,r,3.734,.144,self.trim)
        for i in range(47):
            z=-.292+i*.084
            self.box('Alu',l,r,.134,.168,z,z+.078)
        for x in (l,r):
            self.pier('Graphite',x-.143,x+.143,3.771,.301)
        self.box('Zinc',l-.175,r+.175,.151,.372,3.697,3.921)
        for x in CONDENSERS:
            y=self.grade(x+.52,.627)+.109
            self.plinth('Concrete',x,x+1.149,.272,.903,y)
            self.box('Frame',x+.031,x+1.121,.308,.867,y,y+.954)
            for j in range(15):
                t=y+.119+.046*j
                self.box('Steel',x+.844,x+1.072,.864,.884,t,t+.021)
            def ring(r,d):
                return [self.p(x+.431+r*cos(j*pi/12),d,y+.48+r*sin(j*pi/12)) for j in range(24)]
            self.trim('Obsidian',ring(.342,.883))
            for i in range(1,6):
                size=.064*i
                self.trim('Alu',ring(size,.886)+ring(size+.011,.886),
                          [(j,j+24,24+(j+1)%24,(j+1)%24) for j in range(24)])
            self.trim('Steel',ring(.046,.899))


def build(obj,component,h,batches):
    assert obj.name==KEY and abs(h-32.43)<.002
    pavement=Pavement(obj)
    front,side=[Arcade(obj,component,pavement,edge) for edge in (SOUTH,SERVICE)]
    assert min(hypot((v.co+obj.location)[0]-SPLIT[0],(v.co+obj.location)[1]-SPLIT[1])
               for v in obj.data.vertices)<.003
    front.sign=component('Sign')
    cut_ground_floor(batches,front,side)
    front.office()
    side.service()
    obj['profile']='gabia'
    obj['front_grade_estimate']=True
