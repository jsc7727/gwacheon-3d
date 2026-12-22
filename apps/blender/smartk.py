"""Smart-K A tower, B_11272. Fitted from survey edges and published images.

The typical-floor outline is a crop of the city footprint, not a new
registry polygon. See packages/gis/smartk-review.json for uncertainties.
This module is also imported by the GIS roof planner outside Blender.
"""
from math import hypot

# Local east/north, in metres, CCW. Intermediate surveyed points 13 and
# 19 are retained at the junction between the tower and the low podium.
upper_outline = ((-55.258,9.489),(23.239,-37.872),(29.657,-27.234),
                 (41.15210217,-8.18249215),(1.297,15.864),(-37.344,39.178))
BASE = (18,17,13,12,9,8,5,4,3,27,25,24,19,21)
LOBBY = 10.4
LOW = 15.3
NAME = 'SMART-K A TOWER'
PITCH = LOW-LOBBY


def _shell(obj,component,h):
    """Preserve all fourteen GIS ground edges, lower the NE return only."""
    mesh = obj.data
    assert len(mesh.vertices)==28
    base = [tuple(mesh.vertices[i].co[:2]) for i in BASE]
    # The rear/east corner is the intersection of the two long upper lines.
    # Every other corner already exists on the survey boundary.
    outline = [base[0],base[1],base[2],upper_outline[3],base[12],base[13]]
    assert all(hypot(a-x,b-y)<.001 for (a,b),(x,y) in zip(outline,upper_outline))
    points = [(*pt,z) for z in (0.,LOW) for pt in base]
    points.append((*outline[3],LOW))
    points.extend((*pt,h) for pt in outline)
    faces = [tuple(BASE.index(i) for i in f.vertices) for f in mesh.polygons if f.normal.z<-.99]
    assert len(faces)==12
    # Meeting at the same indexed edge avoids cracks at the podium seam.
    for i in range(14):
        j = (i+1)%14
        faces.append((i,j,j+14,i+14))
    joins = (14,15,16,28,26,27)
    for i in range(6):
        j = (i+1)%6
        faces.append((joins[i],joins[j],29+j,29+i))
    # Constrained triangles of the concave NE wing in the original order.
    apron = [*range(16,27),28]
    low = [(11,9,10),(11,7,8),(4,5,6),(4,2,3),(2,0,1),
           (8,9,11),(11,4,6),(2,11,0),(6,7,11),(4,11,2)]
    high = [(0,1,2),(0,2,3),(0,3,4),(0,4,5)]
    roof = component('Roof')
    for ids,triangles,mat in [(apron,low,'Paving'),(range(29,35),high,'Roof0')]:
        faces.extend(tuple(ids[i] for i in tri) for tri in triangles)
        roof(mat,[(points[i][0]+obj.location.x,points[i][1]+obj.location.y,
                   points[i][2]+.021) for i in ids],triangles)
    mesh.clear_geometry()
    mesh.from_pydata(points,[],faces)
    mesh.update()
    assert all(f.normal.z>.999 for f in list(mesh.polygons)[-14:])
    return base,outline


class Wall:
    """X increases from left to right as seen from outside the wall."""
    def __init__(self,a,b,origin,component):
        self.x,self.y = a[0]+origin.x,a[1]+origin.y
        self.width = hypot(b[0]-a[0],b[1]-a[1])
        self.dx,self.dy = (b[0]-a[0])/self.width,(b[1]-a[1])/self.width
        self.skin = component('Facade')
        self.trim = component('Trim')
        self.detail = component('Detail')
        self.sign = component('Sign')

    def point(self,x,y,z):
        return (self.x+self.dx*x-self.dy*y,self.y+self.dy*x+self.dx*y,z)

    def panel(self,mat,a,b,lo,hi,d):
        self.skin(mat,[self.point(x,-d,z) for x,z in ((a,lo),(b,lo),(b,hi),(a,hi))])

    def box(self,mat,a,b,lo,hi,d,e,detail=False):
        from architecture import block
        block(self.detail if detail else self.trim,mat,self.point,a,b,-e,-d,lo,hi)

    def stone(self,first,last,h):
        """Long narrow lights between projecting, jointed stone piers."""
        w = self.width
        step = w/round(w/1.835)
        cols = round(w/step)
        lo = LOBBY+first*PITCH
        hi = LOBBY+last*PITCH
        top = h if last==13 else hi
        self.panel('Ivory',0,w,lo,top,.062)
        # Ten structural bays in the letting plan; five facade panels per
        # bay on the 91.68 m long wall, fitted from the elevation photograph.
        for j in range(cols+1):
            x = j*step
            a,b = max(0,x-.174),min(w,x+.174)
            self.box('Building',a,b,lo,top,.054,.248)
            if j==cols:
                continue
            l,r = x+.206,x+step-.206
            for k in range(first,last):
                z = LOBBY+k*PITCH
                low,high = z+.49,z+PITCH-.69
                self.panel('Steel',l,r,low-.06,high+.045,.094)
                self.panel('Pane3' if k<5 else 'Pane0',l+.052,r-.052,low,high,.111)
                self.box('Alu',l-.03,r+.03,low-.104,low-.051,.092,.22)
                if j%4==1 or (j%5==3 and k%2):
                    # Small projecting lower casement and two shallow reveals.
                    a,b = l+.08,r-.08
                    bottom = low+.04
                    t = bottom+.84
                    self.skin('Smoked',[self.point(x,-d,z) for x,z,d in
                                       ((a,bottom,.238),(b,bottom,.238),
                                        (b,t,.137),(a,t,.137))])
                    for x in (a,b):
                        self.box('Zinc',x-.028,x+.028,bottom,t,.119,.242)
                    self.box('Steel',a,b,t,t+.059,.121,.202)
                    self.box('Steel',a,b,bottom-.05,bottom,.115,.248)
            if last==13:
                self.panel('Pane3',l,r,hi+.3,h-.47,.115)
                for k in range(6):
                    z=hi+.43+.346*k
                    self.box('Alu',l,r,z,z+.047,.123,.22)
        # The joints continue on the pier faces without crossing the glazing.
        for k in range(first,last):
            z = LOBBY+k*PITCH
            self.box('Building',0,w,z,z+.267,.072,.23)
            self.panel('Zinc',0,w,z+.276,z+.298,.252)
            for j in range(1,6):
                t = z+PITCH*j/6
                for i in range(cols+1):
                    x = i*step
                    self.panel('Sand',max(0,x-.174),min(w,x+.174),t,t+.022,.255)

    def curtain(self,first,last,h):
        """Rear glazing with darker spandrels facing the separate B building."""
        w = self.width
        columns = max(1,round(w/1.64))
        lo = LOBBY+first*PITCH
        hi = h if last==13 else LOBBY+last*PITCH
        self.panel('Shade',0,w,lo,hi,.061)
        for i in range(columns):
            x = w*i/columns
            l,r = x+.037,x+w/columns-.037
            for j in range(first,last):
                z = LOBBY+j*PITCH
                self.panel('Pane3',l,r,z+.04,z+1.19,.08)
                self.panel('Pane0' if j<7 else 'Pane1',l,r,z+1.23,z+PITCH-.045,.091)
                self.panel('Steel',l,r,z+2.09,z+2.13,.096)
            self.box('Alu',x,x+.049,lo,hi,.05,.141)
            if last==13:
                self.panel('Smoked',l,r,LOBBY+13*PITCH+.07,h-.11,.095)
        for j in range(first,last):
            z = LOBBY+j*PITCH
            self.box('Zinc',0,w,z,z+.078,.147,.197)

    def low_glass(self,side):
        w = self.width
        n = max(1,round(w/1.835))
        self.panel('Shade',0,w,.015,LOBBY,.047)
        for i in range(n):
            x = w*i/n
            width = w/n
            for j,(bottom,top) in enumerate(((.17,3.56),(3.64,5.11),(5.17,9.93))):
                self.panel(('Pearl','Pane0','Teal')[j],x+.04,x+width-.04,bottom,top,.073)
            self.box('Steel',x,x+.055,.12,LOBBY-.19,.061,.157)
        self.box('Stone',0,w,.01,.155,.058,.217)
        self.box('Graphite',0,w,LOBBY-.33,LOBBY,.083,.255)
        self.box('Zinc',0,w,5.1,5.17,.083,.205)
        if side==0:
            self.canopy()
        if side in (2,3,7,10,13):
            # Sign boards are visible but individual shop names are uncertain.
            self.box('Obsidian',.08,w-.08,3.49,4.69,.157,.396,True)
            if side in (2,3,7):
                self.box('Crimson',.18,w*.29,3.64,4.54,.407,.44,True)
                for j in range(12):
                    z = 4.82+.18*j
                    self.box('Graphite',.11,w-.11,z,z+.055,.119,.39,True)
            if side==13:
                for j in range(3):
                    x = w*.6+j*3.55
                    self.box('Yellow',x,x+3.43,3.28,3.47,.17,1.45,True)
                    self.box('Ochre',x,x+3.43,3.12,3.28,1.36,1.45,True)

    def canopy(self):
        from fieldwork import lettering
        w = self.width
        mid = .5*w
        for i in range(1,10):
            x = i*w/10
            self.box('Wave',x-.35,x+.35,.17,9.92,.16,.71,True)
            self.box('Teal',x+.206,x+.349,.19,9.89,.72,.74,True)
        # Segmented, shallow double fascia on the main lobby. Keep the back
        # of the lowered plate dark so the raised white letters read clearly.
        a,b = mid-w*.123,mid+w*.123
        self.box('Graphite',a,b,4.28,4.99,.73,2.98,True)
        self.box('Frame',a-.17,b+.17,4.17,4.31,.69,3.39,True)
        self.box('Frame',a-.32,b+.32,5.,5.17,.69,3.52,True)
        for j in range(19):
            x = a+(b-a)*(j+.5)/19
            self.box('Alu',x-.023,x+.023,4.132,4.165,.74,3.36,True)
        lettering(self.sign,self.point,'SMART-K','Frame',mid,5.87,3.34,9.85,1.25)
        lettering(self.sign,self.point,'A TOWER','PearlWhite',mid,4.64,3.087,4.75,.44)
        # Subdivide the central ground-level glazing on either side of a pier.
        for s in (-1,1):
            c = mid+s*2.38
            for i in range(4):
                x = c+(i-2)*.99
                self.box('Alu',x,x+.061,.17,3.5,.17,.251,True)
                self.panel('Teal',x+.061,x+.969,.18,3.47,.18)
            self.box('Alu',c-1.98,c+1.98,3.5,3.62,.165,.27,True)
            for x in (c-.16,c+.16):
                self.box('Alu',x-.023,x+.023,1.04,1.86,.205,.331,True)
        self.box('Obsidian',1.1,15.7,3.69,4.69,.17,.417,True)
        for i,colour in enumerate(('Crimson','Frame','Yellow')):
            a = w-22.1+5.24*i
            self.box('Graphite',a,a+5.12,3.64,4.61,.17,.396,True)
            self.box(colour,a+.21,a+.93,3.83,4.39,.417,.451,True)


def build(obj,component,h,batches):
    """Apply after revisions.apply(). RoofStudy remains on the upper footprint."""
    assert obj.name=='B_11272' and abs(h-77.1)<.001
    for name in list(batches):
        owner,layer,_ = name
        if owner==obj.name and layer in {'Facade','Trim','Glazing','Entry','Equipment','Aerial','Roof','Sign','Detail'}:
            del batches[name]
    base,outline = _shell(obj,component,h)
    for i,a in enumerate(base):
        wall = Wall(a,base[(i+1)%len(base)],obj.location,component)
        wall.low_glass(i)
        if i in (0,1,13):
            wall.stone(0,1,h)
        else:
            wall.curtain(0,1,h)
        if 2<=i<=11:
            wall.box('Zinc',0,wall.width,LOW-.29,LOW+.08,.03,.285)
    for i,a in enumerate(outline):
        wall = Wall(a,outline[(i+1)%len(outline)],obj.location,component)
        first = 1
        if i in (0,1,5):
            wall.stone(first,13,h)
        else:
            wall.curtain(first,13,h)
        wall.box('Alu',0,wall.width,h-.22,h,.029,.343)
    obj['observed_sign'] = NAME
    obj['profile'] = 'smartk'
    obj['east_podium_estimate_m'] = LOW
    obj['lobby_estimate_m'] = LOBBY
