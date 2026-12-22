"""B_12412. South fin screen, roof court and open link at Megazone.

Dimensions other than the survey perimeter and register height are visual
estimates. See packages/gis/megazone-review.json. Pure Python at import time
so the GIS roof checks can evaluate the same levels for arrays of points.
"""
from math import cos, sin, pi, hypot, radians

NAME = 'MEGAZONE 산학연센터 · AC'
C, S = .9561322727503945, .2929352778433578  # parallel to edge 29–24
HIGH, LOW = 36.62, 31.15
LEVELS = (0., 7.65, 13.55, 19.45, 25.35, LOW, HIGH)
CUT = -28.5
MOUTH = (-7.65, 5.65)
SOFFIT = 7.22
LIFT = 2.60
# The two short southern PV zones in roof-plan.json sit on separate
# enclosures in the company's aerial photo. All three south arrays face -17°.
SHORT_ARRAYS = ((-29.,-34.,17.,4.2),(11.,-46.,18.,4.2))
BASE = (29, 24, 23, 25, 33, 19, 17, 16, 15, 10, 9, 11, 4, 3, 5, 31, 30)


def level_at(x, y):
    """Roof bearing level in m. Input is relative to the building centroid."""
    v = S*x + C*y
    # The northern join runs from survey vertex 5 to 19, almost parallel
    # to the south wall. The west stair extends just beyond that line.
    u = C*x - S*y
    north = 14.10240 - .000175*(u+37.3025)
    return HIGH - (HIGH-LOW)*((v > CUT) & (v < north) & (u > -37.88))


def _cut(a, b, v):
    t = (v-S*a[0]-C*a[1])/(S*(b[0]-a[0])+C*(b[1]-a[1]))
    return tuple(x+t*(y-x) for x,y in zip(a,b))


def _edges(loop):
    return zip(loop, loop[1:]+loop[:1])


def _envelope(obj, component):
    """Keep every ground vertex. Finish passage floor/ceiling as separate parts
    so each patch of roof is counted only once in the GIS projected area.
    """
    mesh = obj.data
    assert len(mesh.vertices) == 34
    p = {i:tuple(mesh.vertices[i].co[:2]) for i in BASE}
    assert all(abs(mesh.vertices[i].co.z)<.001 for i in BASE)
    assert {tuple(f.vertices[:2]) for f in mesh.polygons if len(f.vertices)==4} == set(_edges(BASE))
    p[70], p[71] = _cut(p[24],p[23],CUT), _cut(p[29],p[30],CUT)
    for i,v in enumerate(MOUTH):
        p[72+i] = _cut(p[33],p[19],v)
        p[74+i] = _cut(p[31],p[5],v)
    verts, faces, ids = [], [], {}
    roof = component('Roof')
    def body(indices, z):
        points = []
        for i,level in zip(indices,z):
            if (i,level) not in ids:
                ids[i,level] = len(verts)
                verts.append((*p[i],level))
            points.append(ids[i,level])
        faces.append(tuple(points))
    def wall(a,b,bottom,top):
        body((a,b,b,a),(bottom,bottom,top,top))
    def top(tri, z):
        body(tri,(z,)*3)
        roof('Roof1' if z==HIGH else 'Paving',[
            (obj.location.x+p[i][0],obj.location.y+p[i][1],z+.024) for i in tri])
    north = (5,19,17,16,15,10,9,11,4,3)
    for f in mesh.polygons:
        if f.normal.z < -.99:
            tri = tuple(f.vertices)
            body(tri,(0.,)*3)
            if all(i in north for i in tri):
                top(tri[::-1],HIGH)
    # Stitch from one ground edge to several aperture or roof-edge segments.
    # Keep the 17 bottom edges unsplit for ground.conform's terrain samples.
    def split_wall(row,bottom,top):
        a,b = row[0],row[-1]
        body((a,b,b),(bottom,bottom,top))
        for l,r in zip(row,row[1:]):
            body((a,r,l),(bottom,top,top))
    for a,b in _edges(BASE):
        if (a,b) in ((33,19),(5,31)):
            left,right = (72,73) if a==33 else (75,74)
            row = (a,left,right,b)
            split_wall(row,0.,.12)
            wall(a,left,.12,SOFFIT)
            wall(right,b,.12,SOFFIT)
            body((a,b,a),(SOFFIT,LOW,LOW))
            for l,r in zip(row,row[1:]):
                body((l,r,b),(SOFFIT,SOFFIT,LOW))
        else:
            wall(a,b,0.,.12)
            if a not in (23,25):  # Set-back glazed lobby faces the court.
                wall(a,b,.12,SOFFIT)
            if a in (24,30):
                split_wall((a,70 if a==24 else 71,b),SOFFIT,LOW)
            else:
                wall(a,b,SOFFIT,LOW)
    for a,b in ((72,74),(75,73)):
        wall(a,b,.12,SOFFIT)
    for a,b in _edges(north):
        wall(a,b,LOW,HIGH)
    for a,b in _edges((29,24,70,71)):
        wall(a,b,LOW,HIGH)
    for tri in ((29,24,70),(29,70,71)):
        top(tri,HIGH)
    for tri in ((71,70,23),(71,23,25),(71,25,33),(71,33,31),(71,31,30),
                (31,33,19),(31,19,5)):
        top(tri,LOW)
    mesh.clear_geometry()
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    assert abs(sum(f.area for f in mesh.polygons if f.normal.z>.99)-obj['area']) < .04
    return p


class Wall:
    """Along-face X, positive depth toward the observer."""
    def __init__(self, component, origin, a, b):
        self.x,self.y = a[0]+origin.x, a[1]+origin.y
        self.w = hypot(b[0]-a[0],b[1]-a[1])
        self.dx,self.dy = (b[0]-a[0])/self.w,(b[1]-a[1])/self.w
        self.skin = component('Facade')
        self.glass = component('Glazing')
        self.trim = component('Trim')
        self.detail = component('Detail')
        self.elevation = component('Elevation')
        self.sign = component('Sign')

    def xyz(self,x,y,z):
        return self.x+x*self.dx-y*self.dy,self.y+x*self.dy+y*self.dx,z

    def pane(self,mat,l,r,b,t,depth,layer=None):
        if r > l and t > b:
            (layer or self.skin)(mat,[self.xyz(x,-depth,z) for x,z in ((l,b),(r,b),(r,t),(l,t))])

    def box(self,mat,l,r,b,t,d,e,layer=None):
        from architecture import block
        if r > l and t > b:
            block(layer or self.trim,mat,self.xyz,l,r,-e,-d,b,t)

    def curtain(self,style,first,last,west=False):
        """Blue-green insulated panels, vent lights, dark spandrels and fins."""
        w = self.w
        layer = self.elevation if west else self.trim
        n = max(1,round(w/(1.65 if style in ('street','end') else 1.51)))
        step = w/n
        self.pane('Shade',0,w,LEVELS[first],LEVELS[last],.045)
        for j in range(first,last):
            b,t = LEVELS[j:j+2]
            for i in range(n):
                x = i*step
                l,r = x+.035,x+step-.035
                window = 'Teal' if style in ('street','end') and (j in (1,2,3) or i%5==1) else (
                    'Pane3' if j==0 else ('Pane1' if style=='north' else 'Pane0'))
                # Full storey glazing interrupted by a deep shadow strip at the slab.
                self.pane(window,l,r,b+.13,t-1.16,.083)
                self.pane('Smoked' if style=='north' else 'Pearl',l,r,t-1.118,t-.04,.085)
                if (i+j*5)%11 in (2,3):
                    self.pane('Blind',l+.04,r-.04,t-1.85,t-1.22,.089,self.glass)
                if j and i%2==0:
                    # Narrow top-hung light with a projecting bottom rail.
                    low,high = b+1.05,b+1.85
                    self.pane('Steel',l-.01,r+.01,low-.054,high+.06,.106,self.glass)
                    d = .21 if (i//2+j)%7==0 else .126
                    self.glass('Pane3',[self.xyz(x,-depth,z) for x,depth,z in (
                        (l+.05,d,low),(r-.05,d,low),(r-.05,.122,high),(l+.05,.122,high))])
                    if d>.13:
                        self.box('Alu',l,r,low-.07,low,.1,d,layer)
            if style=='north':
                for level in (b+.16,t-1.09):
                    self.box('Steel',0,w,level-.09,level+.06,.06,.39,layer)
                    self.pane('Alu',0,w,level+.022,level+.065,.392,layer)
            if not j:
                self.box('Concrete',0,w,.024,.19,.064,.204,layer)
                self.pane('Steel',0,w,3.41,3.52,.124,self.glass)
        for i in range(n+1):
            x = i*step
            self.box('Steel',max(0,x-.036),min(w,x+.036),LEVELS[first],LEVELS[last],.044,.145,layer)
        if style in ('street','end') and first==0:
            # The silver screen changes levels at the southwest corner.
            for tier in (0,2):
                silver = (style=='street') == (tier==2)
                bottom = LEVELS[tier] if tier else .31
                top = LEVELS[tier+2]
                for i in range(1,n):
                    x = i*step
                    if not tier and ((style=='street' and .37*w<x<.66*w) or
                                     (style=='end' and west and x<13.5)):
                        start = LEVELS[1]
                    else:
                        start = bottom
                    self.box('Frame' if silver else 'Pearl',x-.109,x+.109,start,top,.093,.57,layer)
                self.box('Alu',0,w,top-.147,top+.127,.068,.67,layer)
                self.pane('Frame',0,w,top-.08,top+.097,.676,layer)
        if style=='court':
            for z in (LEVELS[1],LEVELS[3],LOW):
                self.box('Alu',0,w,z-.19,z,.11,.48,layer)
        self.box('Zinc',0,w,LEVELS[last]-.145,LEVELS[last],.045,.28,layer)

    def rail(self,z):
        n = max(1,round(self.w/1.48))
        for i in range(n):
            x = i*self.w/n
            self.pane('Pane1',x+.026,x+self.w/n-.026,z+.16,z+1.03,-.103,self.glass)
            self.box('Steel',x,x+.045,z+.08,z+1.08,-.16,-.05)
        self.box('Alu',0,self.w,z+1.03,z+1.11,-.21,-.025)

    def piers(self):
        n = max(1,round(self.w/7.42))
        for i in range(n):
            x = self.w*(i+.5)/n
            self.box('Building',x-.39,x+.39,.04,SOFFIT,.125,1.03,self.elevation)
            for j in range(1,9):
                self.pane('Zinc',x-.39,x+.39,j*.81,j*.81+.018,1.034,self.elevation)
        self.box('PearlWhite',0,self.w,SOFFIT-.08,SOFFIT,.089,1.31,self.elevation)


def _south(f):
    """Raised white letters and three interwoven strokes on the upper glazing."""
    from fieldwork import lettering
    def ribbon(i,side,depth):
        t = 2*pi*i/96
        dx,dz = cos(t)+4*cos(2*t),sin(t)-4*sin(2*t)
        r = side*.129/hypot(dx,dz)
        x = .41*(sin(t)+2*sin(2*t))-r*dz
        z = .41*(-cos(t)+2*cos(2*t))+r*dx
        return f.xyz(3.43+x,-depth-.043*sin(3*t),33.24+z)
    for i in range(96):
        f.sign('PearlWhite',[ribbon(i+j,side,d) for d in (.318,.372)
                             for j,side in ((0,-1),(1,-1),(1,1),(0,1))],
               [(4,5,6,7),(0,1,5,4),(2,3,7,6),(0,3,2,1)])
    lettering(f.sign,f.xyz,'MEGAZONE','PearlWhite',10.62,33.49,.34,11.74,1.57)
    f.box('Obsidian',16.78,20.87,32.87,34.09,.13,.226,f.detail)
    lettering(f.sign,f.xyz,'산학연센터','PearlWhite',18.82,33.48,.31,3.84,.76)
    # The stone plinth and recessed dark glazing are visible below a thin
    # glass canopy on the street looking north.
    l,r = f.w*.372,f.w*.665
    f.pane('Smoked',l,r,.08,7.24,.164)
    for i in range(17):
        x = l+i*(r-l)/16
        f.box('Steel',x-.038,x+.038,.095,7.25,.173,.244)
    for x in (l+.69,(l+r)*.5,r-.69):
        f.box('Building',x-.37,x+.37,.04,7.29,.14,1.15,f.detail)
    f.box('Frame',l-.44,r+.44,5.56,5.78,.42,2.46,f.detail)
    for i in range(12):
        x = l+i*(r-l)/12
        f.box('Pane1',x,x+(r-l)/12-.036,5.79,5.859,.34,2.54,f.detail)
        f.box('Alu',x,x+.071,5.46,5.77,.34,2.56,f.detail)
    for i in range(7):
        z = .15-.17*i
        f.box('Concrete',l+2.,l+11.,-1.27,z,.18,1.23+.30*i,f.detail)
    for x in (l+11.2,l+14.6):
        f.box('Alu',x,x+.1,-1.24,4.96,.26,2.87,f.detail)
    f.box('Teal',l+11.29,l+14.59,-1.19,4.8,.28,2.86,f.detail)
    for z in (1.24,3.84,4.86):
        f.box('Steel',l+11.21,l+14.69,z,z+.07,.29,2.91,f.detail)


def _ac(f):
    """AC entrance. Four glazed canopy modules, a door pair and revolving bay."""
    from fieldwork import lettering
    l,r = 2.45,11.71
    for i in range(4):
        z = .12-i*.17
        f.box('Curb',l-.67,r+.73,-.87,z,.09,1.46+.32*i,f.detail)
        if i in (0,3):
            f.box('Yellow',l-.63,r+.69,z,z+.012,1.2+.32*i,1.38+.32*i,f.detail)
    for x in (l,r):
        f.box('Alu',x-.187,x+.187,.11,4.54,.09,.397,f.detail)
    f.box('Alu',l,r,4.08,4.53,.085,.39,f.detail)
    f.pane('Smoked',l+.19,r-.19,.12,4.08,.188)
    for i in range(5):
        x = l+i*(r-l)/4
        f.box('Steel',x-.052,x+.052,4.64,4.81,.13,2.21,f.detail)
        if i<4:
            f.box('Pane1',x+.06,x+(r-l)/4-.06,4.82,4.89,.15,2.19,f.detail)
    f.box('Alu',l-.09,r+.09,4.62,4.73,2.15,2.23,f.detail)
    for d in (.64,1.15,1.69):
        f.box('Alu',l,r,4.74,4.79,d,d+.049,f.detail)
    for i in range(4):
        x = l+.19+i*1.085
        f.pane('Pane1',x+.047,x+1.037,.17,3.28,.225,f.detail)
        f.box('Alu',x-.036,x+.036,.12,4.08,.204,.291,f.detail)
        f.box('Alu',x+.967 if i%2==0 else x+.071,x+.999 if i%2==0 else x+.103,
              1.02,1.73,.22,.365,f.detail)
    f.box('Alu',l+.19,l+4.56,3.27,3.39,.18,.31,f.detail)
    f.pane('Frame',l+.2,l+4.53,1.42,1.46,.302,f.detail)
    center = l+6.06
    def ring(j,z):
        return f.xyz(center+1.38*cos(j*pi/16),-.21-1.38*sin(j*pi/16),z)
    for j in range(16):
        for b,t,mat in ((.14,.23,'Steel'),(.23,3.86,'Smoked' if j%5 else 'Pane1'),(3.86,4.1,'Alu')):
            f.detail(mat,[ring(j+1,b),ring(j,b),ring(j,t),ring(j+1,t)])
        if j%4==0:
            x = center+1.38*cos(j*pi/16)
            d = .21+1.38*sin(j*pi/16)
            f.box('Alu',x-.035,x+.035,.17,3.96,d-.029,d+.029,f.detail)
    f.detail('Alu',[ring(j,4.1) for j in reversed(range(17))])
    f.box('Alu',center+1.38,center+1.47,.16,4.1,.196,.33,f.detail)
    f.pane('Pane1',center+1.49,r-.24,.2,4.03,.218,f.detail)
    # Recessed in-wall lighting, edge channels and stainless handrail.
    for i in range(7):
        x = l+i*1.45
        f.box('Light',x-.05,x+.05,4.49,4.55,.394,.44,f.detail)
    for d in (1.35,2.38):
        f.box('Steel',r+.46,r+.504,-.4,1.15-.5*(d-1.35),d,d+.048,f.detail)
    for i in range(2):
        f.detail('Alu',[f.xyz(x,-d,1.15-.5*(d-1.35)+.035*i)
                        for x,d in ((r+.46,1.28),(r+.46,2.51),(r+.504,2.51),(r+.504,1.28))])
    f.box('PearlWhite',l-.99,l-.34,.115,3.12,.4,.68,f.detail)
    f.box('Graphite',l-1.14,l-.99,.115,2.51,.395,.704,f.detail)
    lettering(f.sign,f.xyz,'AC','Obsidian',l-.66,2.81,.727,.53,.27)


def _passage(wall,component,obj,p):
    """The two side returns face a clear strip under the glazed bridge."""
    for a,b in ((72,74),(75,73)):
        f = wall(a,b)
        f.curtain('link',0,1)
    def deck(indices,z):
        return [(obj.location.x+p[i][0],obj.location.y+p[i][1],z) for i in indices]
    detail = component('Detail')
    detail('Walk',deck((74,72,73,75),.12))
    detail('PearlWhite',deck((75,73,72,74),SOFFIT))
    f = wall(72,74)
    width = MOUTH[1]-MOUTH[0]
    f.box('Yellow',0,f.w,.12,.135,width*.5-.14,width*.5+.14,detail)
    for j in range(4):
        for i in range(14):
            x = (i+.5)*f.w/14
            d = (j+.5)*width/4
            f.box('Light',x-.084,x+.084,SOFFIT-.026,SOFFIT,d-.084,d+.084,detail)


def _courtyard(f):
    """Recess the ground-floor glazing under the four-storey court face."""
    w = f.w
    f.curtain('court',1,5)
    f.rail(LOW)
    f.pane('Smoked',0,w,SOFFIT,LEVELS[1],.095)
    f.box('PearlWhite',0,w,SOFFIT-.09,SOFFIT,-3.26,.09,f.detail)
    f.box('Walk',0,w,.02,.12,-3.26,.09,f.detail)
    for x in (0,w-.17):
        f.box('Steel',x,x+.17,.12,SOFFIT,-3.26,-.03,f.detail)
    f.pane('Shade',0,w,.12,SOFFIT,-3.24)
    n = 30
    step = w/n
    for i in range(n):
        x = i*step
        f.pane('Pane3',x+.034,x+step-.034,.17,3.36,-3.20,f.glass)
        f.pane('Pane0',x+.034,x+step-.034,3.45,SOFFIT-.14,-3.20,f.glass)
        f.box('Alu',x,x+.048,.15,SOFFIT,-3.25,-3.11)
        f.box('Light',x+.5,x+.65,SOFFIT-.128,SOFFIT-.081,-2.03,-1.87,f.detail)
    for x in (1.1,7.63):
        f.box('Concrete',x-.39,x+.39,.12,SOFFIT,-1.45,-.66,f.detail)
        for i in range(1,9):
            z = .84*i
            f.pane('Zinc',x-.39,x+.39,z,z+.021,-.655,f.detail)
    for j in (20,26):
        left = step*j
        f.box('Alu',left,left+step*2,3.23,3.46,-3.23,-2.82,f.detail)
        for k in (0,1):
            x = left+k*step
            f.pane('Smoked',x+.049,x+step-.04,.17,3.23,-3.07,f.detail)
            f.pane('Frame',x+.058,x+step-.05,1.37,1.415,-2.99,f.detail)
            h = x+(.13 if k else step-.16)
            f.box('Alu',h,h+.041,1.,1.69,-3.06,-2.918,f.detail)
    # Two projecting frames visible over the glazed terrace edge.
    for x in (w*.28,w*.56):
        f.box('Alu',x-1.72,x+1.72,HIGH-.11,HIGH+.093,-11.32,-9.81,f.detail)
        for k in (-1,1):
            r = x+k*1.65
            f.box('Alu',r-.056,r+.056,LOW+.045,HIGH,-9.98,-9.87,f.detail)
            f.box('Pane1',r-.041,r+.041,LOW+.078,HIGH-.38,-11.31,-9.98,f.detail)


def _plant_rooms(obj,component,batches):
    """Raise the short PV racks with their posts. Preserve their XY and faces."""
    from architecture import block
    c,s = cos(radians(17)),sin(radians(17))
    detail = component('Detail')
    for x,y,w,d in SHORT_ARRAYS:
        cx,cy = obj.location.x+x,obj.location.y+y
        def frame(u,v,z):
            return cx+c*u+s*v,cy-s*u+c*v,HIGH+z
        def box(mat,*bounds):
            block(detail,mat,frame,*bounds)
        for (key,layer,mat),(verts,faces) in batches.items():
            if key!=obj.name or layer!='RoofStudy' or mat not in ('Alu','Zinc','Steel','Solar'):
                continue
            for i,(a,b,z) in enumerate(verts):
                u,v = c*(a-cx)-s*(b-cy),s*(a-cx)+c*(b-cy)
                if abs(u)<=w/2+.001 and abs(v)<=d/2+.001:
                    verts[i] = (a,b,z+LIFT)
        l,r = -.5*w-.36,.5*w+.36
        near,far = -.5*d-.41,.5*d+3.24
        box('Concrete',l,r,near,far,.024,.27)
        box('Building',l+.08,r-.08,near+.08,far-.08,.27,LIFT-.13)
        box('Zinc',l,r,near,far,LIFT-.13,LIFT-.056)
        box('Roof0',l-.08,r+.08,near-.08,far+.08,LIFT-.056,LIFT+.047)
        for i in range(1,11):
            x = l+(r-l)*i/11
            box('Alu',x-.018,x+.018,near+.047,near+.081,.27,LIFT-.13)
        box('Steel',l+.84,l+2.08,far-.089,far-.014,.12,2.33)
        box('Zinc',l+.92,l+2.,far-.015,far+.047,.16,2.24)
        box('Alu',l+1.81,l+1.86,far+.04,far+.124,1.02,1.29)
        box('Shade',l+3.17,r-1.,far-.08,far-.017,.67,2.23)
        for i in range(11):
            z = .72+i*.138
            box('Steel',l+3.16,r-.99,far-.018,far+.076,z,z+.047)
        # Narrow service ladder on the street-facing plant-room wall.
        for u in (l+1.19,l+1.64):
            box('Alu',u-.025,u+.025,near-.19,near-.134,.13,LIFT+.52)
        for i in range(10):
            z = .27+.28*i
            box('Alu',l+1.16,l+1.675,near-.202,near-.158,z,z+.036)


def build(obj,component,h,batches):
    """Rebuild the envelope and west observation. Retain all RoofStudy zones."""
    assert obj.name=='B_12412' and abs(h-HIGH)<.001 and obj['floors']==6
    for key in list(batches):
        if key[0]==obj.name and key[1] in ('Facade','Trim','Glazing','Entry','Detail','Roof',
                                           'Sign','Aerial','Equipment','Elevation'):
            del batches[key]
    p = _envelope(obj,component)
    def wall(i,j):
        return Wall(component,obj.location,p[i],p[j])
    front = wall(29,24)
    front.curtain('street',0,6)
    _south(front)
    west = wall(30,29)
    west.curtain('end',0,5,True)
    _ac(west)
    wall(71,29).curtain('end',5,6,True)
    wall(24,23).curtain('end',0,5)
    wall(24,70).curtain('end',5,6)
    wall(70,71).curtain('link',5,6)
    wall(31,30).curtain('link',0,5)
    _courtyard(wall(23,33))
    for a,b in ((33,19),(5,31)):
        f = wall(a,b)
        f.curtain('link',1,5,a==5)
        f.pane('Smoked',0,f.w,SOFFIT,LEVELS[1],.08)
        f.rail(LOW)
    for a,b in ((33,72),(73,19),(5,75),(74,31)):
        wall(a,b).curtain('link',0,1,a in (5,74))
    _passage(wall,component,obj,p)
    # Three large returns and the shorter step on the projecting NW wing.
    for a,b in ((19,17),(17,16),(16,15),(15,10),(10,9),(9,11),(11,4),(4,3),(3,5)):
        f = wall(a,b)
        f.curtain('north',0,6,a in (9,4))
        if a in (19,9,4,3):
            f.piers()
    wall(5,19).curtain('north',5,6)
    _plant_rooms(obj,component,batches)
    obj['profile'] = 'megazone'
    obj['observed_sign'] = NAME
    obj['extra_walls'] = 4
    obj['bridge_soffit_estimate_m'] = SOFFIT
    obj['terrace_estimate_m'] = LOW
    obj['south_array_lift_estimate_m'] = LIFT
