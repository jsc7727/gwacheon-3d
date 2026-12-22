"""과천자이엘라 에디션. Survey podium, stepped garden, residential wings.

See xiella-review.json for the June storefronts and the separate design
references. The local garden frame points SE (x) and NE (y) on the GIS
edges. A wall's horizontal axis runs left to right as seen from outdoors.
"""
from math import ceil, cos, sin, pi, hypot

from architecture import block
from fieldwork import lettering
from frontage_grade import Pavement

BASE = (5,21,19,18,15,14,11,10,9,4,3)
DECK = 14.65
ARCH = 9.12
THIRD = 13.14


def _loop(ids):
    return zip(ids, ids[1:]+ids[:1])


def _shell(obj,component,h):
    """Share each terrace seam. No new ground or foundation vertices."""
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    mesh = obj.data
    assert len(mesh.vertices)==22
    assert set(_loop(BASE))=={tuple(f.vertices[:2]) for f in mesh.polygons if len(f.vertices)==4}
    base = [tuple(mesh.vertices[i].co[:2]) for i in BASE]
    left,right = base[7:9]
    d = hypot(right[0]-left[0],right[1]-left[1])
    c,s = (right[0]-left[0])/d,(right[1]-left[1])/d
    def local(x,y):
        return left[0]+c*x-s*y,left[1]+s*x+c*y
    def point(x,y,z):
        a,b = local(x,y)
        return obj.location.x+a,obj.location.y+b,z
    # Fit two recessed balcony stacks and the staggered inner corner to the
    # fourth-floor plan. The final joint divides the existing north edge.
    end = tuple(a+(b-a)*.318 for a,b in zip(base[3],base[4]))
    outline = base+[local(x,y) for x,y in (
        (30.237,25.65),(16.1,25.65),(16.1,30.94),(20.4,30.94),
        (20.4,34.28),(19.1,34.28),(19.1,37.82),(20.4,37.82),
        (20.4,44.39),(19.1,44.39),(19.1,47.93),(20.4,47.93))]+[end]
    home = [0,1,2,*range(11,24),*range(4,11)]
    low = [2,3,*range(23,10,-1)]
    pts = [(*p,0.) for p in base]+[(*p,DECK) for p in outline]
    cap = {v:len(pts)+i for i,v in enumerate(home)}
    pts.extend((*outline[i],h) for i in home)
    faces = [tuple(BASE.index(i) for i in f.vertices) for f in mesh.polygons if f.normal.z<-.99]
    for i,j in _loop(list(range(len(base)))):
        faces.append((i,j,j+11,34,i+11) if i==3 else (i,j,j+11,i+11))
    for i,j in _loop(home):
        faces.append((i+11,j+11,cap[j],cap[i]))
    roof = component('Roof')
    for ids,mat in (([i+11 for i in low],'Paving'),(list(cap.values()),'Graphite')):
        verts = [Vector(pts[i]) for i in ids]
        triangles = []
        for a,b,d in tessellate_polygon([verts]):
            if (verts[b]-verts[a]).cross(verts[d]-verts[a]).z<0:
                b,d = d,b
            faces.append((ids[a],ids[b],ids[d]))
            triangles.append((a,b,d))
        roof(mat,[(obj.location.x+x,obj.location.y+y,z+.019) for x,y,z in verts],triangles)
    mesh.clear_geometry()
    mesh.from_pydata(pts,[],faces)
    mesh.update()
    return outline,home,point


class Wall:
    def __init__(self,a,b,origin,component,paving=None):
        self.x,self.y = a[0]+origin.x,a[1]+origin.y
        self.w = hypot(b[0]-a[0],b[1]-a[1])
        self.c,self.s = (b[0]-a[0])/self.w,(b[1]-a[1])/self.w
        self.skin,self.trim,self.detail,self.sign = map(component,('Facade','Trim','Detail','Sign'))
        self.paving = paving

    def point(self,x,y,z):
        return self.x+self.c*x-self.s*y,self.y+self.s*x+self.c*y,z

    def floor(self,x,d=.19):
        return self.paving(*self.point(x,-d,0)[:2])

    @staticmethod
    def run(l,r):
        n = max(1,ceil((r-l)/.15))
        return [l+(r-l)*i/n for i in range(n+1)]

    def pane(self,mat,l,r,b,t,d):
        if self.paving and b==0:
            pts = [self.point(x,-d,z) for x in self.run(l,r) for z in (self.floor(x,d)-.012,t)]
            self.skin(mat,pts,[(i,i+2,i+3,i+1) for i in range(0,len(pts)-2,2)])
            return
        self.skin(mat,[self.point(x,-d,z) for x,z in ((l,b),(r,b),(r,t),(l,t))])

    def foot(self,mat,l,r,t,d,e,*,follow=False,accent=False):
        """Project both sides of a threshold, or just the foot of a jamb."""
        pts = []
        for x in self.run(l,r):
            outer,inner = self.floor(x,e),self.floor(x,d)
            pts.extend(self.point(x,-depth,z) for depth,z in
                       ((e,outer-.012),(d,inner-.012),
                        (d,t+inner if follow else t),(e,t+outer if follow else t)))
        faces = [(i+j,i+(j+1)%4,i+(j+1)%4+4,i+j+4)
                 for i in range(0,len(pts)-4,4) for j in range(4)]
        faces.extend(((3,2,1,0),tuple(range(len(pts)-4,len(pts)))))
        (self.detail if accent else self.trim)(mat,pts,faces)

    def box(self,mat,l,r,b,t,d,e,accent=False):
        assert l<r and b<t and d<e
        if self.paving and b==0:
            self.foot(mat,l,r,t,d,e,accent=accent)
            return
        block(self.detail if accent else self.trim,mat,self.point,l,r,-e,-d,b,t)

    def text(self,title,mat,x,z,depth,w,h):
        lettering(self.sign,self.point,title,mat,x,z,depth,w,h)

    def arch(self,l,r,portal=False):
        """Segmented stone intrados and a second projecting archivolt."""
        x = (l+r)*.5
        radius = (r-l)*.5-.30
        rise = min(2.42,radius)
        spring = ARCH-.48-rise
        n = 22 if portal else 16
        def arc(extra):
            return [(x+(radius+extra)*cos(i*pi/n),spring+(rise+extra)*sin(i*pi/n))
                    for i in range(n+1)]
        # The spring line caps a glazed rectangle. The dark fanlight sits
        # behind the stepped stone reveal.
        self.skin('Obsidian',[self.point(u,-.094,v) for u,v in arc(0)],
                  [(0,j,j+1) for j in range(1,n)])
        for mat,i,o,d,e in [('DarkBrick',0,.064,.085,.282),
                            ('Sand',.064,.184,.067,.326),('DesianRose',.184,.245,.066,.268)]:
            a,b = arc(i),arc(o)
            vertices = [self.point(u,-depth,v) for u,v in a+b for depth in (d,e)]
            step = 2*(n+1)
            faces = []
            for j in range(0,2*n,2):
                k = step+j
                faces.extend(((j+1,k+1,k+3,j+3),(j,j+1,j+3,j+2),(k,k+2,k+3,k+1)))
            self.trim(mat,vertices,faces)
            for sign in (-1,1):
                u,v=sorted([x+sign*(radius+i),x+sign*(radius+o)])
                self.box(mat,u,v,0,spring,d,e)
        a,b = x-radius,x+radius
        if portal:
            # Keep the GIS boundary closed. Model the shaded reveals of
            # the open portal without claiming an accessible passage.
            self.pane('Obsidian',a,b,0,spring,.103)
            for u in (a+.095,b-.095):
                self.box('Stone',u-.09,u+.09,0,spring,.099,.256)
            for side in (-1,1):
                u=x+side*(radius-.185)
                v=u-side*.46
                panel=[self.point(i,-depth,z) for i,depth,z in
                       ((u,.231,self.floor(u,.231)-.012),(v,.119,self.floor(v,.119)-.012),
                        (v,.119,4.18),(u,.231,4.68))]
                self.detail('DarkBrick',panel if side<0 else panel[::-1])
                self.box('Brass',u-.022,u+.022,0,4.36,.227,.251,True)
            self.foot('Graphite',a+.6,b-.6,.025,.107,.309,follow=True,accent=True)
            for z in (4.31,4.52):
                self.box('Steel',a+.64,b-.64,z,z+.044,.109,.147,True)
        else:
            self.pane('Smoked',a,b,0,spring,.099)
            self.pane('Pane1' if int(x*5)%4 else 'Pane0',a,b,4.63,spring,.11)
            self.pane('Graphite',a,b,3.2,4.63,.11)
            for u in (x-radius*.5,x,x+radius*.5):
                self.box('DarkBrick',u-.038,u+.038,0,spring,.11,.185)
            level = self.floor(x)
            self.foot('Graphite',a,b,.083,.108,.175,follow=True)
            for z in (level+2.47,3.21,4.38,4.63,spring-.78):
                self.box('Graphite',a,b,z-.04,z+.04,.108,.175)
            for u in (x-.102,x+.102):
                self.box('Alu',u-.019,u+.019,level+.9,level+1.53,.168,.246,True)
                for z in (.926,1.507):
                    self.box('Alu',u-.021,u+.021,level+z-.017,level+z+.017,.134,.244,True)

    def _casement(self,l,r,b,t):
        # Tilted sill and metal rails below the transom.
        def quad(mat,x0,x1,z0,z1):
            self.detail(mat,[self.point(x,-(.287-.099*(z-b)/(t-b)),z)
                             for x,z in ((x0,z0),(x1,z0),(x1,z1),(x0,z1))])
        quad('Graphite',l,r,b,t)
        self.detail('Smoked',[self.point(x,-(.30-.099*(z-b)/(t-b)),z)
                               for x,z in ((l+.05,b+.05),(r-.05,b+.05),
                                           (r-.05,t-.05),(l+.05,t-.05))])
        self.box('Steel',l,r,b-.016,b+.026,.205,.304,True)
        for u in (l,r):
            self.box('Graphite',u-.025,u+.025,b+.056,b+.118,.145,.29,True)

    def curtain(self,l,r,b,t,cols,mat):
        self.pane('Pane0' if b else 'Smoked',l,r,b,t,.097)
        for j in range(cols):
            x = l+(r-l)*j/cols
            if j%4==2:
                self.pane('Pane1',x,x+(r-l)/cols,b,t,.102)
        for j in range(cols+1):
            u = l+(r-l)*j/cols
            self.box(mat if j%3==0 else 'Graphite',u-.046,u+.046,b,t,.096,.231 if j%3==0 else .152)
        for z in (2.64,3.26,4.38,6.82,7.85,ARCH,10.91,12.04):
            if b<z<t:
                self.box('Alu' if z in (4.38,ARCH,12.04) else 'Steel',l,r,z-.049,z+.049,.103,.198)

    def retail(self,edge):
        w = self.w
        self.pane('DesianRose',0,w,0,DECK,.058)
        if w<1:return
        # Continuous masonry cornice and thin paired stone string courses.
        self.box('Rose',0,w,THIRD,DECK,.054,.244)
        for z in (THIRD,13.7,13.86,DECK-.12):
            self.box('Sand' if z<14 else 'Curb',0,w,z,z+.072,.222,.301)
        if edge in (1,2,3):
            if edge==1:
                self.curtain(.1,w-.1,0,THIRD,6,'Alu')
            else:
                self.curtain(.11,w-.11,0,THIRD,round(w/1.45),'Frame')
                for x in (.14,w-.14):
                    self.box('Building',x-.12,x+.12,0,THIRD,.19,.321)
            return
        self.curtain(.1,w-.1,ARCH,THIRD,round(w/1.46),'DesianRose')
        self.box('Clay',0,w,ARCH-.072,ARCH+.05,.05,.265)
        if edge==10:
            grid = [.24]+[6.66+(w-6.95)*i/7 for i in range(8)]
        elif edge==7:
            grid = [.33+(w-.66)*i/8 for i in range(9)]
        else: # A glazed end beside the driveway at the NW return.
            grid = [6.81+(w-7.05)*i/12 for i in range(13)]
            self.curtain(.12,6.67,3.84,ARCH,4,'Alu')
            self.pane('Obsidian',.29,6.61,0,3.84,.101)
            self.box('Stone',.18,6.69,3.57,3.84,.102,.262)
        for j,(l,r) in enumerate(zip(grid,grid[1:])):
            self.arch(l,r,edge==10 and j==0)
            if j:
                self.box('DarkBrick',l-.078,l+.078,3.55,3.96,.052,.37,True)
                for z in (3.54,3.94):
                    self.box('Light',l-.065,l+.065,z,z+.03,.205,.368,True)
        return grid

    def homes(self,index,h):
        w = self.w
        pitch = (h-DECK-1.56)/7
        sill = h-1.56
        self.pane('Curb',0,w,DECK,h,.054)
        if w<1.75:
            self.box('Building',0,w,DECK,h,.053,.116)
            return
        if index==23:
            # The NE end is predominantly solid, with one narrow stack.
            self.box('Graphite',0,w,DECK,sill,.048,.121)
            for j in range(6):
                l,r = j*w/6,(j+1)*w/6
                self.box('Frame',l,l+.165,DECK,h,.073,.285)
                if j==2:
                    for k in range(7):
                        z = DECK+k*pitch
                        self.pane('Pane3',l+.18,r,z+.32,z+pitch-.42,.135)
                        self.box('Steel',l+.18,r,z+1.29,z+1.37,.133,.188)
                elif j>2:
                    self.box('Concrete',l+.17,r,DECK+2*pitch,DECK+5*pitch,.113,.145)
                    for row in range(1,9):
                        z = DECK+(2+row/3)*pitch
                        self.pane('Zinc',l+.17,r,z,z+.025,.16)
            self.box('PearlWhite',0,w,sill-.09,sill+.17,.12,.275)
            self.box('Frame',w-.16,w,DECK,h,.076,.29)
        else:
            n = {4:16,7:12,10:10,1:3,11:4,18:2}.get(index,max(1,round(w/3.31)))
            step = (w-.32)/n
            inset = index in (16,20)
            inner = 11<=index<=22
            for j in range(n):
                x = .16+j*step
                l,r = x+.14,x+step-.14
                stripe = j<3 or n-1-j<3
                self.pane('Blue' if stripe else 'Curb',x,x+step,DECK,sill,.077)
                for k in range(7):
                    z = DECK+k*pitch
                    low,top = z+.32,z+pitch-.47
                    glass = (j*9+k*5+index*3+j*k*7+k*k+j*j*4)%13
                    tone = ('Pane0','Smoked','Pane1','Pane0','Pane3')[glass%5]
                    self.pane('Obsidian',l,r,low-.065,top+.062,.101)
                    self.pane(tone,l+.06,r-.06,low,top,.123)
                    if glass in (0,3,4):
                        self.pane('Blind',l+.06,r-.06,top-(.58+.17*glass),top,.13)
                    a,b = l+.27*(r-l),r-.27*(r-l)
                    for u in (a,b):
                        self.box('Graphite',u-.033,u+.033,low,top,.12,.184)
                    self.box('Graphite',l,r,low+1.13,low+1.21,.125,.184)
                    if not inset and glass in (1,5,9):
                        self._casement(a+.034,b-.034,low+.04,low+1.12)
                    if stripe or inner:
                        self.box('Blue',l,r,z+.031,low-.072,.081,.214)
                    if inset:
                        self.box('Concrete',.06,w-.06,z+.025,z+.214,.033,1.39,True)
                        self.box('Alu',.035,w-.035,z+1.26,z+1.333,1.22,1.38,True)
                        self.pane('Pane2',.084,w-.084,z+.205,z+1.248,1.263)
                        for u in (.075,w*.5,w-.075):
                            self.box('Steel',u-.043,u+.043,z+.2,z+1.26,1.236,1.35,True)
                    elif inner and k in (1,4):
                        self.box('Frame',x,x+step,z,z+.183,.11,.397,True)
            for j in range(n+1):
                x=.16+j*step
                end = j<=3 or n-j<=3
                self.box('Frame' if end else 'Building',x-.138,x+.138,DECK,h if end else sill,
                         .065,.306 if end else .189)
            if n>6:
                for z in (DECK+2*pitch,DECK+5*pitch):
                    self.box('PearlWhite',.1,w-.1,z-.103,z+.088,.112,.25)
        # White roof crown with dark returns between ribs.
        self.pane('Shade',0,w,sill,h,.069)
        self.box('Frame',0,w,h-.174,h+.069,-.212,.331)

    def shops(self,edge,grid):
        def center(i):
            return (grid[i]+grid[i+1])*.5
        if edge==10:
            # Pano 1211808228, SE elevation, clinic above the first bays.
            x = center(-2)
            z = self.floor(x)
            self.box('Graphite',x-1.32,x+1.32,z+2.63,z+3.18,.176,.296,True)
            self.text('ENTRANCE','Frame',x,z+2.89,.327,2.24,.294)
            self.box('Alu',x-1.47,x+1.47,z+2.46,z+2.54,.191,.754,True)
            for u in (x-1.31,x+1.31):
                self.box('Steel',u-.044,u+.044,0,z+2.47,.173,.354,True)
                self.foot('Alu',u-.073,u+.073,.189,.177,.383,follow=True,accent=True)
            self.foot('Stone',x-1.35,x+1.35,.019,.084,.328,follow=True,accent=True)
            self.box('Obsidian',.54,14.22,13.34,14.48,.258,.321,True)
            for word,mat,x,width in (('과천','Frame',2.01,1.84),('연세','Brass',4.09,1.86),
                                     ('소아청소년과의원','Frame',9.32,8.46)):
                self.text(word,mat,x,13.91,.368,width,.836)
            self.box('Frame',.63,10.66,10.21,11.99,.215,.248,True)
            self.text('온가족진료','Blue',3.35,11.09,.295,4.59,.73)
            self.text('수액치료','Blue',8.31,11.09,.295,3.75,.73)
        elif edge==7:
            # 2nd bay as seen from the SW. Projecting sign, awning and hem.
            x = center(1)
            self.box('Obsidian',x-1.86,x+1.86,3.02,3.91,.192,.324,True)
            self.text('자이엘라','Yellow',x,3.48,.361,3.01,.679)
            self.detail('Yellow',[self.point(u,-v,z) for u,v,z in
                                   ((x-1.95,1.13,2.5),(x+1.95,1.13,2.5),
                                    (x+1.95,.27,3.02),(x-1.95,.27,3.02))])
            self.box('Yellow',x-1.96,x+1.96,2.36,2.51,1.065,1.145,True)
            self.box('Yellow',x+1.37,x+1.93,4.15,6.12,.196,.345,True)
            for j,letter in enumerate('부동산'):
                self.text(letter,'Obsidian',x+1.65,5.72-j*.593,.379,.45,.471)
        elif edge==4:
            x = center(6)
            self.box('Obsidian',x-1.18,x+1.18,6.92,7.96,.177,.272,True)
            self.text('OFFROAD','PearlWhite',x,7.61,.314,1.91,.255)
            self.text('BARBERSHOP','Frame',x,7.234,.311,1.872,.18)
        elif edge==3:
            x = self.w-5.81
            self.box('Frame',x-4.98,x+4.98,12.01,13.075,.212,.279,True)
            self.box('Green',x-4.77,x-3.92,12.12,12.96,.263,.313,True)
            self.text('리안헤어','Obsidian',x-1.73,12.55,.329,3.71,.731)
            self.text('RIAHN','Green',x+2.27,12.55,.329,3.25,.642)
            self.box('Shade',10.97,18.96,10.22,11.99,.206,.276,True)
            self.text('수학학원','Frame',14.965,11.11,.325,6.38,1.08)


def _garden(point,submit):
    """L-shaped elevated planting beds. Locations follow the indicative plan."""
    def part(mat,l,r,b,t,z,h):
        block(submit,mat,point,l,r,b,t,DECK+z,DECK+h)
    # Glass edge and white coping above the stepped curtain wall.
    for l,r,b,t in ((29.96,30.15,33.55,51.61),(20.72,30.15,51.58,51.74)):
        part('Pane1',l,r,b,t,.035,1.09)
        part('Alu',l-.02,r+.02,b-.02,t+.02,1.09,1.17)
    for l,r,b,t in ((28.25,29.76,34.12,50.77),(21.48,28.21,49.33,50.79),
                    (21.32,22.53,31.71,48.74),(17.14,28.63,26.51,28.81)):
        part('Curb',l,r,b,t,.016,.42)
        part('Earth',l+.12,r-.12,b+.12,t-.12,.409,.454)
        nx,ny = max(1,round((r-l)/.98)),max(1,round((t-b)/.98))
        for i in range(nx):
            for j in range(ny):
                x = l+(i+.5)*(r-l)/nx
                y = b+(j+.5)*(t-b)/ny
                radius = .487+.098*sin(j+3*i+x)
                z = DECK+.72+.12*sin(i+j*2)
                verts = [point(x+radius*size*cos(p*pi/3+phase),
                               y+radius*size*sin(p*pi/3+phase),k)
                         for k,size,phase in ((DECK+.4,.82,0),(z,1.06,.24),(z+.29,.64,0))
                         for p in range(6)]
                cells = [(a+p,a+(p+1)%6,a+(p+1)%6+6,a+p+6) for p in range(6) for a in (0,6)]
                submit('Leaf'+str((i+2*j)%5),verts,cells+[tuple(range(12,18))])
    for i in range(28):
        y=37.89+i*.328
        part('Sand',23.1,27.51,y,y+.314,.021,.111)


def build(obj,component,h,batches):
    assert obj.name=='B_14351' and abs(h-40.84)<.001 and obj['floors']==10
    # Replace the original full-height cap with the two level surfaces.
    # RoofStudy remains owned by the separate aerial review.
    for key in tuple(batches):
        if key[0]==obj.name and key[1] in ('Facade','Trim','Glazing','Roof','Detail',
                                          'Aerial','Equipment','Entry','Sign'):
            del batches[key]
    outline,home,point = _shell(obj,component,h)
    paving = Pavement(obj)
    for i,j in _loop(list(range(len(BASE)))):
        wall = Wall(outline[i],outline[j],obj.location,component,paving)
        grid = wall.retail(i)
        wall.shops(i,grid)
    for i,j in _loop(home):
        Wall(outline[i],outline[j],obj.location,component).homes(i,h)
    _garden(point,component('Detail'))
    obj['street_walls'] = max(5,int(obj.get('street_walls',0)))
    obj['profile'] = 'xiella'
    obj['court_estimate_m'] = DECK
    obj['roof_approximate'] = True
