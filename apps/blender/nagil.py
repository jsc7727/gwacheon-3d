"""Two new houses on 과천대로6나길. See nagil-review.json for view dates.

All edges use the original GIS frame. The municipal title fixes the highest
point; window reveals, screens, floor breaks and parapets are visual fits.
Neither a business name nor a sign is inferred from a register title.
"""
from math import cos, hypot, pi, sin

from architecture import block


SCAPE, CORNER = 'B_14332', 'B_14272'
HEIGHT = {SCAPE:11.1, CORNER:18.032}
BASE = {SCAPE:(25,5,27,21,23,20,19,14,13,15,9,8,4,3),
        CORNER:(13,12,9,8,4,3,5)}
DECK = 4.17


def _pair(a,b):
    dx,dy = b[0]-a[0],b[1]-a[1]
    n = hypot(dx,dy)
    return dx/n,dy/n


def _body(obj,component,h):
    """Retain the contact loop. Give the roof rim and inner surface real depth."""
    key = obj.name
    mesh = obj.data
    order = BASE[key]
    n = len(order)
    assert len(mesh.vertices)==n*2
    assert {tuple(f.vertices[:2]) for f in mesh.polygons if len(f.vertices)==4}==set(zip(order,order[1:]+order[:1]))
    p = {i:tuple(mesh.vertices[i].co[:2]) for i in order}
    assert all(abs(mesh.vertices[i].co.z)<.001 for i in order)
    verts = [(*p[i],0.) for i in order]
    bottom = [tuple(order.index(i) for i in f.vertices) for f in mesh.polygons if f.normal.z<-.99]
    faces = bottom.copy()
    # Preserve a narrow top lip just inside each original survey wall, even
    # along the reentrant edges of the two-box plan.
    rim = []
    for j,i in enumerate(order):
        a,b = _pair(p[order[j-1]],p[i])
        c,d = _pair(p[i],p[order[(j+1)%n]])
        r = .145/(1+a*c+b*d)
        rim.append((p[i][0]-(b+d)*r,p[i][1]+(a+c)*r))
    for z in (.096,DECK,h):
        verts.extend((*p[i],z) for i in order)
    verts.extend((*q,h) for q in rim)
    verts.extend((*q,h-.234) for q in rim)
    def world(i,dz=0.):
        x,y,z = verts[i]
        return obj.location.x+x,obj.location.y+y,z+dz
    detail,roof = component('Detail'),component('Roof')
    for j,i in enumerate(order):
        k = (j+1)%n
        for row in range(5):
            # Finish the open car shelter in Detail. The body carries a
            # single horizontal projection for the area and terrain checks.
            if row==1 and key==CORNER and i not in (9,12):
                continue
            a,b = j+row*n,k+row*n
            faces.append((a,b,b+n,a+n))
        if key==CORNER:
            a,b=j+n,k+n
            # Keep all of the slab edge visible above the columns.
            detail('Curb',[world(a,-.005),world(b,-.005),world(b,.009),world(a,.009)])
    for tri in bottom:
        upper = tuple(i+5*n for i in reversed(tri))
        faces.append(upper)
        roof('Roof1',[world(i,.017) for i in upper])
        if key==CORNER:
            detail('Walk',[world(i+n) for i in reversed(tri)])
            detail('Frame',[world(i+2*n) for i in tri])
    mesh.clear_geometry()
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    assert abs(sum(f.area for f in mesh.polygons if f.normal.z>.999)-obj['area'])<.024
    return p


class Face:
    """Positive x to the observer's right. Positive y into the building."""
    def __init__(self,component,origin,a,b,mat):
        self.x,self.y = a[0]+origin.x,a[1]+origin.y
        self.dx,self.dy = _pair(a,b)
        self.w = hypot(b[0]-a[0],b[1]-a[1])
        self.mat = mat
        self.skin = component('Facade')
        self.trim = component('Trim')
        self.detail = component('Detail')
        self.glass = component('Glazing')

    def point(self,x,y,z):
        return self.x+self.dx*x-self.dy*y,self.y+self.dy*x+self.dx*y,z

    def pane(self,mat,l,r,b,t,d,layer=None):
        assert r>l and t>b
        (layer or self.skin)(mat,[self.point(x,-d,z) for x,z in ((l,b),(r,b),(r,t),(l,t))])

    def box(self,mat,l,r,b,t,d,e,layer=None):
        assert r>l and t>b and e>d,(mat,l,r,b,t,d,e)
        block(layer or self.trim,mat,self.point,l,r,-e,-d,b,t)

    def bond(self,l,r,b,t):
        # Horizontal bed joints continue between openings, never over glass.
        self.pane(self.mat,l,r,b,t,.179)
        pitch = .076 if self.mat=='WhiteBrick' else .081
        for i in range(int(b/pitch)+1,int(t/pitch)+1):
            z = i*pitch
            if z+.005<t:
                self.pane('Concrete' if self.mat=='WhiteBrick' else 'Earth',
                          l,r,z,z+.005,.183,self.trim)

    def wall(self,b,t,holes=()):
        last = 0.
        for l,r,z,h in holes:
            assert last<=l<r<=self.w and b<=z<h<=t
            if last<l:self.bond(last,l,b,t)
            if z>b:self.bond(l,r,b,z)
            if h<t:self.bond(l,r,h,t)
            last = r
        if last<self.w:self.bond(last,self.w,b,t)

    def light(self,l,r,b,t,split=.30,blind=False):
        """Inset dark casement with projecting mullion and folded metal sill."""
        self.pane('Obsidian',l,r,b,t,.036)
        for x in (l,r-.081):
            self.box('Graphite',x,x+.081,b,t,.021,.182)
            self.box('Obsidian',x,x+.081,b,t,.158,.195)
        self.box('Graphite',l,r,t-.082,t,.021,.182)
        self.box('Steel',l,r,b,b+.077,.018,.221)
        self.box('Alu',l,r,b+.021,b+.035,.212,.227)
        self.pane('Smoked',l+.087,r-.087,b+.095,t-.094,.062,self.glass)
        if split:
            x = l+split*(r-l)
            self.pane('Pane3',l+.111,x-.044,b+.124,t-.126,.078,self.glass)
            self.box('Obsidian',x-.037,x+.037,b+.086,t-.085,.046,.131)
            for z in (b+.19,t-.32):
                self.box('Zinc',l+.063,l+.097,z,z+.112,.073,.115,self.detail)
            self.box('Steel',x-.093,x-.065,b+.43*(t-b),b+.43*(t-b)+.155,.071,.135,self.detail)
        if blind:
            for i in range(6):
                z = t-.16-i*.052
                self.pane('Blind',l+.09,r-.09,z-.041,z,.09,self.glass)

    def entrance(self,l,r,b,t,d=0.):
        self.box('Obsidian',l,r,b,t,d+.012,d+.082,self.detail)
        self.pane('Smoked',l+.089,r-.089,b+.114,t-.09,d+.108,self.glass)
        self.box('Zinc',l+.04,r-.04,b+2.36,b+2.425,d+.077,d+.168,self.detail)
        self.box('Alu',l-.041,r+.041,b,b+.088,d+.046,d+.32,self.detail)
        x = r-.246
        for z in (b+.79,b+1.44):
            self.box('Graphite',x-.024,x+.024,z,z+.057,d+.1,d+.226,self.detail)
        self.box('Steel',x-.018,x+.018,b+.742,b+1.554,d+.20,d+.238,self.detail)

    def cap(self,h):
        self.box('Zinc',0,self.w,h-.121,h-.017,.004,.231)
        self.box('Alu',0,self.w,h-.048,h,.036,.241)

    def louvers(self,l,r,b,t):
        self.pane('Shade',l,r,b,t,.039,self.glass)
        for x in (l,r-.047):
            self.box('Steel',x,x+.047,b,t,.031,.12)
        for i in range(int((t-b)/.104)):
            z = b+i*.104
            def slope(x,y,h):
                return self.point(x,y,h+y*.33)
            block(self.detail,'Zinc',slope,l+.041,r-.041,-.154,-.031,z+.046,z+.086)


def _scape_front(f,garage):
    # Both wings have a vertical three-level glazed strip on their left.
    dark = 1.47 if garage else 1.36
    end = 10.42
    f.pane('Obsidian',.094,dark,.082,end,.037)
    for x in (.08,dark-.082):
        f.box('Obsidian',x,x+.082,.08,end,.022,.185)
    for i,(b,t) in enumerate(((.108,3.58),(3.58,6.89),(6.89,end))):
        if not i and garage:
            f.entrance(.174,dark-.09,b,t)
        else:
            f.pane('Smoked',.181,dark-.102,b+.076,t-.067,.064,f.glass)
            f.pane('Pane3',.205,dark-.113,b+.128,b+1.1,.075,f.glass)
            f.box('Graphite',.158,dark-.072,b+1.065,b+1.14,.04,.132)
        f.box('Obsidian',.162,dark-.075,t-.176,t,.034,.167)
    f.bond(0,.08,.025,11.1)
    f.bond(.08,dark,end,11.1)
    if not garage:
        f.bond(dark,f.w,.025,11.1)
        return
    l,r = dark+.048,f.w-.204
    f.bond(dark,l,.025,11.1)
    f.bond(r,f.w,.025,11.1)
    f.bond(l,r,2.91,11.1)
    f.box('Graphite',l,r,.027,2.91,.016,.074)
    for i in range(24):
        x = l+.066+i*(r-l-.13)/24
        f.box('Bark' if i%5 else 'Earth',x,x+(r-l-.13)/24-.008,.141,2.783,.067,.12,f.detail)
    for z in (.814,1.48,2.15):
        f.pane('Obsidian',l+.06,r-.06,z,z+.019,.126,f.detail)
    f.box('Steel',l,r,.042,.139,.067,.171)


def _screen(f):
    """Offset stretcher courses with actual open slots, in front of a dark return."""
    l,r = f.w-4.13,f.w-.438
    f.pane('Shade',l,r,.12,10.49,.023)
    pitch = (r-l)/11
    for i in range(82):
        z = .135+.126*i
        for j in range(-1,11):
            x = l+pitch*(j+.5*(i%2))
            a,b = max(l,x),min(r,x+.731*pitch)
            if b-a<.055:continue
            # Face and two returns down to the recessed shadow plane.
            f.detail('WhiteBrick',[f.point(u,-d,h) for d in (.029,.178)
                                    for u,h in ((a,z),(b,z),(b,z+.111),(a,z+.111))],
                     [(4,5,6,7),(0,4,7,3),(1,2,6,5),(3,7,6,2),(0,1,5,4)])
    f.bond(r,f.w,.014,11.1)
    f.bond(l,r,.014,.12)
    f.bond(l,r,10.49,11.1)
    mid = f.w*.47
    for b,t in ((.014,3.61),(3.61,6.95),(6.95,11.1)):
        if b<1:
            f.bond(0,l,b,t)
        else:
            f.bond(0,mid-.364,b,t)
            f.bond(mid+.364,l,b,t)
            f.bond(mid-.364,mid+.364,b,b+.83)
            f.bond(mid-.364,mid+.364,b+2.22,t)
            f.light(mid-.364,mid+.364,b+.83,b+2.22,0)


def _scape(wall):
    _scape_front(wall(19,13),True)
    _scape_front(wall(8,4),False)
    _screen(wall(20,19))
    middle = wall(15,9)
    middle.wall(.017,11.1,[(.48,1.29,4.57,5.92),(1.71,2.87,4.51,6.19)])
    middle.light(.48,1.29,4.57,5.92,0)
    middle.louvers(1.71,2.87,4.51,6.19)
    for a,b in ((13,15),(9,8),(25,5),(21,23)):
        f = wall(a,b)
        f.wall(.012,11.1)
    # The rear elevation is partly screened by trees. Preserve the dark
    # stair slot and gallery proportions without inferring interior rooms.
    rear = wall(5,21)
    rear.wall(.01,11.1,[(.59,2.69,.18,10.35)])
    rear.light(.59,2.69,.18,10.35,.52)
    for i in range(1,6):
        z = .3+1.66*i
        rear.box('Graphite',.64,2.64,z,z+.129,.081,.151)
    for a,b in ((23,20),(3,25)):
        f = wall(a,b)
        for z,t in ((.016,3.58),(3.58,6.93),(6.93,11.1)):
            f.wall(z,t,[(.77,f.w-.69,z+.84,z+2.36)])
            f.light(.77,f.w-.69,z+.84,z+2.36,.51)
            f.louvers(.779,1.32,z+.867,z+2.31)
    quiet = wall(4,3)
    quiet.wall(.013,11.1,[(6.69,7.44,4.51,5.79),(8.18,8.93,7.91,9.14)])
    quiet.light(6.69,7.44,4.51,5.79,0)
    quiet.light(8.18,8.93,7.91,9.14,0)


def _glazed(f,l,r,panes):
    """Ground-level glazing and the pale spandrel below the first brick band."""
    f.pane('Shade',l,r,.106,DECK-.27,.062)
    for i in range(panes):
        a = l+(r-l)*i/panes
        end = a+(r-l)/panes
        f.pane('Pane3',a+.063,end-.056,.238,2.98,.083,f.glass)
        f.pane('Smoked',a+.063,end-.056,3.08,DECK-.296,.083,f.glass)
        f.box('Obsidian',a,a+.058,.129,DECK-.279,.074,.136)
    f.box('Steel',r-.064,r,.129,DECK-.28,.074,.139)
    for z in (.142,2.98):
        f.box('Steel',l,r,z,z+.092,.062,.15)


def _returns(points,order,origin,component,bottom,h,mat):
    """Mitred returns on exposed corners of the recessed brick skin."""
    for j,i in enumerate(order):
        x,y = points[i]
        a,b = _pair(points[order[j-1]],points[i])
        c,d = _pair(points[i],points[order[(j+1)%len(order)]])
        if a*d-b*c<.1:
            continue
        k = 1./(1.+a*c+b*d)
        offsets = ((b,-a),((b+d)*k,-(a+c)*k),(d,-c))
        for t,u in zip(offsets,offsets[1:]):
            def point(p,depth,z):
                return (origin.x+x+p[0]*depth,origin.y+y+p[1]*depth,z)
            for material,depth,lo,hi in ((mat,.179,bottom,h-.121),
                                         ('Zinc',.231,h-.121,h-.046),
                                         ('Alu',.241,h-.046,h)):
                component('Trim')(material,[point(t,depth,lo),point(u,depth,lo),
                                             point(u,depth,hi),point(t,depth,hi)])
            component('Roof')('Alu',[point(t,0.,h),point(t,.241,h),point(u,.241,h)])


def _corner(wall):
    # Straight section toward 6na-gil and its 1.05 m return.
    f = wall(8,3)
    side = wall(13,12)
    right = wall(5,13)
    step = wall(3,5)
    rear = wall(12,9)
    east = wall(9,8)
    # June views precede the October use approval. The pale lintels and
    # square piers are visible. No business or tenant lettering is placed.
    for panel in (f,side,right,step,rear,east):
        panel.box('Curb',0,panel.w,DECK-.412,DECK,.015,.198)
        panel.box('Graphite',0,panel.w,DECK-.027,DECK+.005,.179,.213)
        for j in range(1,round(panel.w/1.19)):
            x = panel.w*j/round(panel.w/1.19)
            panel.pane('Concrete',x,x+.014,DECK-.407,DECK-.049,.203)
    for x in (.041,3.184):
        f.box('Curb',x,x+.476,.092,DECK-.398,-.361,.17,f.detail)
        for j in range(1,5):
            z = .103+j*.702
            f.pane('Concrete',x,x+.476,z,z+.016,.178)
        f.box('Stone',x-.015,x+.491,.094,.219,-.38,.189,f.detail)
    f.box('Graphite',.49,3.197,.102,DECK-.412,-.796,-.724)
    f.entrance(.686,2.12,.15,3.53,-.689)
    f.pane('Pane3',2.18,3.04,.192,3.42,-.586,f.glass)
    for x in (.515,3.077):
        f.box('Building',x,x+.11,.123,DECK-.412,-.76,.052,f.detail)
    f.box('Concrete',.46,3.149,-.14,.172,-.796,.329,f.detail)
    # Inner L-shaped return of the open shelter. Keep all pavement and
    # soffit triangles inside the measured stepped front boundary.
    f.box('Building',.29,3.35,.096,DECK-.088,-8.39,-.732,f.detail)
    f.box('PearlWhite',3.26,9.37,.099,DECK-.093,-9.56,-9.38,f.detail)
    for x in (4.66,7.69):
        for y in (2.21,5.55,8.01):
            f.box('Steel',x-.094,x+.094,DECK-.082,DECK,-y-.096,-y+.096,f.detail)
            f.box('Light',x-.078,x+.078,DECK-.096,DECK-.08,-y-.084,-y+.084,f.detail)
    side.box('Building',.048,2.337,.096,DECK-.396,-1.92,.028,f.detail)
    side.entrance(.51,1.78,.147,3.48)
    side.box('Curb',2.27,2.64,.093,DECK-.38,-.413,.171,f.detail)
    side.box('Curb',8.255,8.69,.093,DECK-.38,-.413,.171,f.detail)
    _glazed(side,8.69,side.w,4)
    _glazed(rear,0,3.12,2)
    rear.pane('Curb',3.12,rear.w,.014,DECK-.392,.078)
    east.pane('Curb',0,east.w,.014,DECK-.392,.078)
    side.box('Zinc',8.64,side.w,.098,.184,.038,.206,f.detail)
    # Set the larger lights back in their masonry reveals. The narrower
    # operable sash takes the left 30 percent of each two-leaf opening.
    levels = ((DECK,8.421),(8.421,12.68),(12.68,17.02))
    for j,(b,t) in enumerate(levels):
        holes = [(.526,2.997,b+.753,b+3.23)]
        if j<2:
            holes.append((3.693,6.164,b+.753,b+3.23))
        f.wall(b,t,holes)
        for l,r,z,h in holes:
            f.light(l,r,z,h,.30)
        right.wall(b,t)
        step.wall(b,t)
        # West street return, looking toward the southeast. The 4F bank
        # terminates before the two farther pairs below.
        if j==2:
            spans = ((1.009,1.978,0),(3.028,5.345,.30),(6.487,7.483,0))
        else:
            spans = ((.569,2.863,.30),(3.976,4.925,0),(6.047,8.341,.30),
                     (9.463,10.412,0),(11.51,13.804,.30))
        side.wall(b,t,[(l,r,b+.76,b+3.064) for l,r,_ in spans])
        for l,r,split in spans:
            side.light(l,r,b+.76,b+3.064,split)
        # The back and neighbouring wall are not verified in the street
        # views. Keep the returns simple and do not add signage or plant.
        rear.wall(b,t,[(1.07,3.04,b+.97,b+2.98),(6.05,7.92,b+.97,b+2.98)])
        rear.light(1.07,3.04,b+.97,b+2.98)
        rear.light(6.05,7.92,b+.97,b+2.98)
        east.wall(b,t,[(7.03,7.96,b+1.16,b+2.704)])
        east.light(7.03,7.96,b+1.16,b+2.704,0)
    for panel in (f,side,right,step,rear,east):
        panel.wall(17.02,HEIGHT[CORNER])


def build(obj,component,h,batches):
    """Use the new title height with the unchanged address geometry."""
    key = obj.name
    assert abs(h-HEIGHT[key])<.001 and obj['floors']==(3 if key==SCAPE else 4)
    for k in tuple(batches):
        if k[0]==key and k[1] in ('Facade','Trim','Glazing','Roof','Detail',
                                    'Entry','Equipment','Aerial','Sign'):
            del batches[k]
    points = _body(obj,component,h)
    def wall(a,b):
        return Face(component,obj.location,points[a],points[b],
                    'WhiteBrick' if key==SCAPE else 'Sand')
    order = BASE[key]
    _returns(points,order,obj.location,component,.025 if key==SCAPE else DECK,h,
             'WhiteBrick' if key==SCAPE else 'Sand')
    for a,b in zip(order,order[1:]+order[:1]):
        wall(a,b).cap(h)
    if key==SCAPE:
        _scape(wall)
        obj['profile']='nagil135'
    else:
        _corner(wall)
        obj['profile']='nagil163'
    obj['observed_sign']=''
    obj['roof_approximate']=True
