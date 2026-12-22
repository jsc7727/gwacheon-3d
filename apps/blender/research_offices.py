"""Huons Dongam and Gwacheon Platform. See research-offices-review.json.
The surveyed shells and the separately reviewed roof assemblies stay intact.
Dimensions of the applied skins, including the exposed soffits, are photo fits.
"""
from math import hypot, sin, cos, tau
from bisect import bisect_right
from architecture import block
from fieldwork import lettering

HUONS = 'B_12971'
PLATFORM = 'B_14011'
KEYS = (HUONS, PLATFORM)


class _Run:
    """Arclength along consecutive survey edges. Keep the bent southern frontage."""
    def __init__(self, obj, component, points, h):
        self.h = h
        self.skin = component('Facade')
        self.trim = component('Trim')
        self.sign = component('Sign')
        self.glass = component('Glazing')
        self.xy = [(obj.location.x+p.x, obj.location.y+p.y) for p in points]
        self.s = [0.]
        n = []
        for (x,y),(u,v) in zip(self.xy,self.xy[1:]):
            w = hypot(u-x,v-y)
            n.append(((y-v)/w,(u-x)/w))
            self.s.append(self.s[-1]+w)
        self.w = self.s[-1]
        self.n = [n[0]]
        for (x,y),(u,v) in zip(n,n[1:]):
            d = 1+x*u+y*v
            self.n.append(((x+u)/d,(y+v)/d))
        self.n.append(n[-1])

    def frame(self,x,y,z):
        i = min(len(self.xy)-2,max(0,bisect_right(self.s,x)-1))
        t = (x-self.s[i])/(self.s[i+1]-self.s[i])
        a,b = self.xy[i]
        c,d = self.xy[i+1]
        u,v = self.n[i]
        r,s = self.n[i+1]
        return a+(c-a)*t+y*(u+(r-u)*t), b+(d-b)*t+y*(v+(s-v)*t), z

    def cuts(self,l,r):
        # Do not span the curve with a chord. Split all broad panels and caps.
        stops = [l]+[x for x in self.s[1:-1] if l+.003<x<r-.003]+[r]
        return zip(stops,stops[1:])

    def plate(self,m,l,r,z,t,d,submit=None):
        if min(r-l,t-z)<.003:
            return
        for a,b in self.cuts(l,r):
            (submit or self.skin)(m,[self.frame(x,-d,y) for x,y in
                                      ((a,z),(b,z),(b,t),(a,t))])

    def box(self,m,l,r,z,t,d,e):
        if min(r-l,t-z,e-d)<.003:
            return
        for a,b in self.cuts(l,r):
            block(self.trim,m,self.frame,a,b,-e,-d,z,t)

    def vents(self,l,r,z,t,d):
        self.plate('Obsidian',l,r,z,t,d)
        for i in range(1,round((t-z)/.125)):
            y = z+i*.125
            self.plate('Zinc',l+.04,r-.04,y,y+.052,d+.04,self.trim)
        n = max(1,round((r-l)/1.25))
        for i in range(n+1):
            x = l+i*(r-l)/n
            self.box('Alu',x-.032,x+.032,z,t,d-.04,d+.062)

    def door(self,x,w,start):
        l,r = x-w/2,x+w/2
        t = start+2.95
        self.box('Steel',l-.09,r+.09,start,t+.22,.14,.38)
        for i in range(4):
            a,b = l+w*i/4,l+w*(i+1)/4
            self.plate('Pearl' if i in (1,2) else 'Smoked',
                       a+.032,b-.032,start+.064,t,.396,self.glass)
            self.plate('Blind',a+.038,b-.038,start+.91,start+.964,.418)
        for p in (x-.12,x+.12):
            self.box('Alu',p-.023,p+.023,start+.72,start+1.53,.39,.49)
        self.box('Obsidian',x-.13,x+.13,t+.025,t+.12,.38,.432)

    def round_post(self,x,z,t,d,r):
        for i in range(12):
            a,b = tau*i/12,tau*(i+1)/12
            self.trim('PearlWhite',[self.frame(x+r*cos(q),-d+r*sin(q),h)
                                     for q,h in ((a,z),(b,z),(b,t),(a,t))])

    def plinth(self,depth):
        # A dark skirt covers only the terrain reveal beneath the screen.
        # It is independent of the registered footprint and its foundation.
        self.box('Stone',0,self.w,-1.74,.016,.009,depth)
        self.box('Zinc',0,self.w,.016,.063,.009,depth+.03)

    def text(self,s,x,z,w,h,d):
        lettering(self.sign,self.frame,s,'Frame',x,z,d,w,h)


def _huons_entry(f):
    """Tall glazed reveal. The left jamb leans in, the right jamb is vertical."""
    unit = f.w/48
    a,b,c = 30*unit,33*unit,40*unit
    z,t = 5.27,.773*f.h
    # Continuous tinted atrium behind the frame. A thin grid and projecting
    # structural glass fins continue above the canopy into the second storey.
    def left(y):
        return a+(b-a)*max(0,min(1,(y-z)/(t-z)))
    def face(m,l,r,lo,hi,d):
        f.glass(m,[f.frame(x,-d,y) for x,y in ((left(lo)+l,lo),(c-r,lo),
                                               (c-r,hi),(left(hi)+l,hi))])
    for lo,hi in zip((0,z,8,11.2,14.4,17.6,20.8,24,27.2,29.2),
                     (z,8,11.2,14.4,17.6,20.8,24,27.2,29.2,t)):
        m = 'Pane2' if 14<lo<29 else 'Pane3' if lo else 'Pearl'
        face(m,0,0,lo,hi,.149)
        face('Steel',0,0,lo,lo+.049,.171)
    for i in range(1,10):
        x = c-i*unit
        top = t if x>=b else z+(t-z)*(x-a)/(b-a)
        f.plate('Steel',x-.023,x+.023,.01,top,.184)
        if top>8:
            f.box('Wave',x-.04,x+.04,z,min(14.45,top),.194,.44)
            f.box('Alu',x-.065,x+.065,z,min(14.45,top)-.11,.44,.473)
    def diagonal(x,y,height):
        return f.frame(left(height)+x,y,height)
    block(f.trim,'PearlWhite',diagonal,-.38,.1,-1.06,-.138,z,t)
    block(f.trim,'Alu',diagonal,-.41,-.38,-1.067,-.13,z,t)
    f.box('Frame',c-.085,c+.28,.02,t,.151,1.04)
    f.box('PearlWhite',b-.37,c+.28,t-.43,t,.12,1.065)
    for i in range(1,7):
        x = b+i*unit
        f.plate('Concrete',x,x+.022,t-.43,t,1.07)
    x = c-4.38
    f.door(x,5.7,.058)
    f.box('PearlWhite',x-4.22,x+4.22,4.89,5.19,.12,3.26)
    f.box('Alu',x-4.21,x+4.21,4.96,5.076,3.26,3.32)
    # Panel joints on the underside, visible when walking toward the entrance.
    for j in range(1,7):
        p = x-4.22+j*8.44/7
        f.box('Zinc',p,p+.019,4.877,4.894,.15,3.255)
    for q in (1.17,2.21):
        f.box('Zinc',x-4.215,x+4.215,4.876,4.891,q,q+.018)
    # DEM samples at the corresponding facade range from -0.36 to -0.60 m.
    for j in range(3):
        f.box('Paving',x-4.35,x+4.35,-.78 if j==0 else -.389+j*.149,
              -.24+j*.149,.052,1.29-j*.335)


def _huons_logo(f):
    # The company photo resolves the small 'hu' roundel and Huons lettering.
    x,z = f.w-5.87,f.h-1.93
    for i in range(24):
        a,b = tau*i/24,tau*(i+1)/24
        f.sign('Aqua',[f.frame(x,-.98,z),f.frame(x+.717*cos(a),-.98,z+.717*sin(a)),
                       f.frame(x+.717*cos(b),-.98,z+.717*sin(b))])
    f.text('hu',x,z,.98,.64,1.048)
    f.text('Huons',x+3.18,z+.01,4.57,1.26,1.085)


def _huons(f,side):
    front = side=='S'
    n = 48 if front else max(1,round(f.w/1.13))
    unit = f.w/n
    levels = [0,.184,.331,.478,.626,.773,.919,1.]
    f.plinth(.145 if front else .278)
    f.plate('Shade',0,f.w,.01,f.h,.027)
    if f.w<.75:
        f.plate('Frame',0,f.w,.02,f.h,.075)
        return
    for k,(p,q) in enumerate(zip(levels,levels[1:])):
        z,t = f.h*p,f.h*q
        for i in range(n):
            l,r = unit*i,unit*(i+1)
            m = ('Pane2' if k==6 else 'Pearl' if not k else
                 ('Pane0','Pane3','Pane1','Pane0','Pane3')[(i//4+k//2)%5])
            f.plate(m,l+.026,r-.026,z+.044,t-.042,.062,f.glass)
            f.plate('Shade',l,r,t-(.69 if k else .33),t-.028,.084)
            if k!=6:
                f.plate('Steel',l,r,z+.68,z+.725,.099)
                f.plate('Steel',l,r,z+.61*(t-z),z+.61*(t-z)+.035,.099)
            if k in (2,3,4,5) and (i+2*k)%5==0 and not (front and k<5 and 30<=i<40):
                f.box('Steel',l+.09,r-.09,z+.07,z+.57,.103,.26)
                f.plate('Obsidian',l+.14,r-.14,z+.15,z+.46,.278)
            elif k in (1,2,3,4) and (i//3+k*2)%9==3:
                f.plate('Blind',l+.05,r-.05,t-1.59,t-.72,.119)
        # Stop the floor caps and individual blades where the atrium cuts in.
        cut = front and k<5
        a = unit*(30+3*max(0.,z-5.27)/(.773*f.h-5.27)) if cut else f.w
        if k:
            for l,r in ((0,a-.14 if cut else a),(40*unit,f.w) if cut else (0,0)):
                f.box('PearlWhite',l,r,z-.14,z+.101,.045,.893)
                f.box('Alu',l,r,z-.054,z+.022,.892,.941)
        for i in range(n+1):
            x = min(f.w-.074,max(.074,i*unit))
            low = 5.26 if not k and front and i<40 else z+.015
            if cut and 30<=i<=40:
                if i>=33 or k==0:
                    continue
                low = max(low,5.27+(.773*f.h-5.27)*((i-30)*unit+.43)/(3*unit))
            high = t+.54 if k==6 else t-.051
            f.box('Frame',x-.073,x+.073,low,high,.082,.807)
            f.plate('PearlWhite',x-.071,x+.071,low,high,.812)
    f.box('Alu',0,f.w,f.h-.093,f.h,-.13,.28)
    if front:
        for i in range(30):
            x = i*unit
            f.box('Steel',x,x+.049,.07,5.255,.065,.155)
            f.box('PearlWhite',x,x+.135,5.21,5.39,.065,.872)
        f.box('Alu',0,30*unit,5.166,5.226,.064,.861)
        _huons_entry(f)
        _huons_logo(f)


def _fold(f,x,w,z,t,mirror=False):
    """Light face, rolled edge, darker return. Folded sheet, not a painted stripe."""
    a,b,c,e = -.36*w,.105*w,.14*w,.205*w
    section = [(a,.236),(b,.851),(c,.864),(e,.248)]
    if mirror:
        section = [(-u,v) for u,v in reversed(section)]
    vertices = [f.frame(x+u,-d,h) for h in (z,t) for u,d in section]
    f.trim('Alu',vertices,[(0,1,5,4),(4,5,6,7),(0,3,2,1)])
    f.trim('Frame',[vertices[j] for j in (1,2,6,5)])
    f.trim('Concrete',[vertices[j] for j in (2,3,7,6)])
    # A folded vertical seam and a horizontal lap in the panel.
    (a,d),(b,e) = section[:2]
    for i in range(1,round((t-z)/3.)):
        lo = z+(t-z)*i/round((t-z)/3.)
        f.trim('Cover',[f.frame(x+u,-v-.008,y) for u,v,y in
                        ((a,d,lo),(b,e,lo),(b,e,lo+.023),(a,d,lo+.023))])


def _platform_entry(f):
    # The two grille panels flank the glazed doors beneath the landing rails.
    x = f.w*.526
    f.door(x,5.1,.063)
    f.box('Alu',x-2.87,x+2.87,3.57,3.75,.16,.65)
    # Model terrain at the outer nosing is 1.04 m below the rigid slab.
    for j in range(6):
        f.box('Plaza',x-3.48,x+3.48,-1.25 if j==0 else -1.017+.18*j,
              -.837+.18*j,.17,1.65-.272*j)
    for d in (-1,1):
        mid = x+d*6.18
        a,b = mid-2.59,mid+2.59
        f.box('Concrete',a,b,-1.25,.093,.16,1.29)
        f.vents(a+.14,b-.14,-.85,-.072,1.298)
        f.box('Alu',a-.024,b+.024,.041,.123,.22,1.33)
        for i in range(4):
            l,r = a+i*(b-a)/4,a+(i+1)*(b-a)/4
            f.plate('Wave',l+.018,r-.018,.124,1.161,1.209,f.glass)
            f.box('Steel',l+.03,l+.095,.117,.355,1.167,1.239)
        f.box('Alu',a,b,1.161,1.201,1.18,1.232)


def _platform(f,side):
    h,w = f.h,f.w
    f.plinth(.145)
    if w<2.5:
        f.box('Alu',0,w,.025,h,.017,.18)
        return
    south = side=='S' and w>40
    east = side=='E' and w>30
    n = 26 if east else 32 if south else max(2,round(w/1.39))
    unit = w/n
    levels = [0.,.166*h,.317*h,.469*h,.627*h,.808*h,h]
    f.plate('Steel',0,w,.015,h,.04)
    for k,(z,t) in enumerate(zip(levels,levels[1:])):
        f.box('Alu',0,w,t-.069,t,.07,.236)
        for i in range(n):
            a,b = unit*i,unit*(i+1)
            tint = ('Pane1','Pane0','Pane1','Pane2','Pane0','Pane1','Pane1')
            m = ('Pearl' if i%5 in (1,2) else 'Smoked') if not k else tint[(i//3+2*k)%7]
            f.plate(m,a+.026,b-.026,z+.024,t-.057,.084,f.glass)
            f.plate('Smoked' if k<4 else 'Blind',a+.025,b-.025,t-.81,t-.074,.098)
            if k==5:
                f.plate('Alu',a+.022,b-.022,t-2.22,t-.085,.105)
            for y in (z+.216*(t-z),t-.826):
                f.plate('Cover' if k==0 else 'Alu',a,b,y,y+.048,.132)
            if k in (2,3) and (i//3+2*k)%8==3:
                f.plate('Blind',a+.03,b-.03,t-1.73,t-.85,.139)
    for j in range(n+1):
        x = min(w-.029,max(.029,unit*j))
        f.box('Alu',x-.029,x+.029,levels[1],h,.11,.24)
        f.box('Steel',x-.03,x+.03,.05,levels[1],.07,.215)
    # Ground fascia, square soffit seams and free-standing round columns.
    belt = levels[1]
    f.box('PearlWhite',0,w,belt-.79,belt+.072,.15,.982)
    f.box('Alu',0,w,belt-.023,belt+.113,.19,1.016)
    for j in range(1,n):
        x = j*unit
        f.plate('Alu',x,x+.016,belt-.78,belt-.04,.987)
    cols = max(1,round(w/8.45))
    for i in range(cols+1):
        x = .56+(w-1.12)*i/cols
        if not south or abs(x-w*.526)>8.84:
            f.round_post(x,-1.29,belt-.77,.63,.272)
    # The horizontal reveal under the crown separates it from the mid-level L.
    crown = levels[4]+.64
    f.box('Shade',0,w,crown-.648,crown,.122,.211)
    f.box('Alu',0,w,crown-.021,crown+.077,.146,.62)
    for j in range(n):
        x = unit*(j+.5)
        _fold(f,x,unit,crown,h)
        if south:
            top = levels[4]-.55 if j<5 else levels[2]-.22 if j<11 else 0
            if top:
                _fold(f,x,unit,belt+.095,top)
        elif east:
            if j>=n-12:
                _fold(f,x,unit,levels[2] if j<n-5 else belt+.095,levels[4]-.55)
        elif side=='W' and j<round(.38*n):
            _fold(f,x,unit,belt+.095,levels[4]-.55)
    if south:
        _platform_entry(f)
    if east:
        # Read at the north end of the east crown, not the curved south wall.
        for z in (h-2.81,h-1.96):
            f.box('Zinc',w-13.4,w-1.31,z,z+.085,.772,.94)
        lettering(f.sign,f.frame,'과천','Navy',w-12.14,h-2.32,1.095,2.55,1.53)
        f.text('PLATFORM',w-6.015,h-2.32,9.04,1.51,1.095)
    f.box('Alu',0,w,h-.088,h,-.29,.25)


def _runs(obj):
    # Group collinear edges and the shallow arc by facade direction. Derive
    # connectivity from the foot of each wall, independent of face ordering.
    vertices = obj.data.vertices
    nxt = {p.vertices[0]:p.vertices[1] for p in obj.data.polygons
           if len(p.vertices)==4 and abs(p.normal.z)<.01}
    direction = {}
    for i,j in nxt.items():
        v = vertices[j].co-vertices[i].co
        direction[i] = ('S' if v.x>0 else 'N') if abs(v.x)>abs(v.y) else ('E' if v.y>0 else 'W')
    # Bridge the 4 cm east survey notch with the outer curtain wall only.
    # The original two vertices and all foundation edges remain on the object.
    for i,j in tuple(nxt.items()):
        if (vertices[nxt[j]].co-vertices[j].co).length<.06 and direction[i]==direction[nxt[j]]:
            nxt[i] = nxt.pop(j)
    for i,j in nxt.items():
        if direction[i]==direction[j]:
            continue
        side = direction[j]
        run = [vertices[j].co]
        while direction[j]==side:
            j = nxt[j]
            run.append(vertices[j].co)
        yield side,run


def build(obj,component,h,batches):
    """Re-clad the original shells. Leave Roof, RoofStudy and survey vertices alone."""
    assert obj.name in KEYS and abs(h-obj['height'])<.002
    for k in list(batches):
        if k[0]==obj.name and k[1] in {'Facade','Glazing','Trim','Equipment','Entry'}:
            del batches[k]
    huons = obj.name==HUONS
    for side,points in _runs(obj):
        f = _Run(obj,component,points,h)
        (_huons if huons else _platform)(f,side)
    obj['profile'] = 'huons' if huons else 'platform'
