"""Hillstate Gwacheon Decentro. See gwacheon-gate-review.json.

u runs right and v down in the published leasing plans. The two buildings
face opposite sides of Gwacheon-daero. The original survey determines the
podium perimeter; the construction company's drone views determine the
upper massing, open courts and roof features. Dimensions inside the survey
loops and relative floor levels are estimates in metres.
"""
from math import cos, sin, radians, hypot, pi

from architecture import block
from frontage_grade import Pavement
from fieldwork import lettering

ONE, TWO = 'B_14092','B_14091'
BASE = {ONE:(31,5,29,33,26,25,27,21,20,16,15,17,10,9,11,4,3),
        TWO:(5,29,26,25,27,21,20,19,33,11,15,14,10,9,31,4,3)}
# Third-floor garden, residential roof, office roof, office crown.
LEVELS = {ONE:(11.65,62.35,69.7,75.6), TWO:(11.48,62.18,67.16,73.08)}
RESIDENCE = {
    ONE:((-31.12,-20.42),(12.97,-20.42),(12.97,-11.79),(1.48,-11.79),
         (1.48,-4.09),(-6.72,-4.09),(-6.72,-11.79),(-14.92,-11.79),
         (-14.92,-4.09),(-23.06,-4.09),(-23.06,4.09),(-14.92,4.09),
         (-14.92,11.81),(-6.72,11.81),(-6.72,4.09),(1.48,4.09),
         (1.48,11.81),(12.97,11.81),(12.97,21.07),(-31.12,21.07)),
    TWO:((-10.66,-20.05),(25.12,-20.05),(25.12,-11.21),(34.05,-11.21),
         (34.05,15.32),(15.67,15.32),(15.67,-1.52),(-10.66,-1.52))}
OFFICE = {
    ONE:((13.94,-22.04),(30.93,-22.04),(30.93,10.18),(29.98,10.18),
         (29.98,21.31),(13.94,21.31),(13.94,11.18),(10.36,11.18),
         (10.36,1.84),(9.32,1.84),(9.32,-1.52),(10.36,-1.52),
         (10.36,-11.11),(13.94,-11.11)),
    TWO:((-31.69,-20.06),(-15.47,-20.06),(-15.47,-16.91),(-11.64,-16.91),
         (-11.64,8.24),(-10.33,8.24),(-10.33,20.04),(-31.69,20.04))}
CROWN = {ONE:((10.86,-10.4),(18.63,-10.4),(18.63,10.56),(10.86,10.56)),
         TWO:((-22.45,-16.47),(-12.08,-16.47),(-12.08,8.01),(-22.45,8.01))}


def _cw(loop):
    return loop if sum(a[0]*b[1]-b[0]*a[1] for a,b in _edges(loop))<0 else loop[::-1]


def _edges(loop):
    return zip(loop,loop[1:]+loop[:1])


class Site:
    def __init__(self,obj,component):
        self.obj,self.key,self.component = obj,obj.name,component
        self.one = self.key==ONE
        self.pavement = Pavement(obj)
        self.deck,self.house,self.office,self.top = LEVELS[obj.name]
        a = radians(26 if self.one else 29.365)
        self.c,self.s = cos(a),sin(a)
        self.roof,self.detail = component('Roof'),component('Detail')

    def local(self,u,v,z):
        return u*self.s+v*self.c,u*self.c-v*self.s,z

    def point(self,u,v,z):
        x,y,_ = self.local(u,v,z)
        return self.obj.location.x+x,self.obj.location.y+y,z

    def box(self,mat,l,r,b,t,low,high):
        assert l<r and b<t and low<high
        block(self.detail,mat,lambda x,y,z:self.point(x,-y,z),l,r,-t,-b,low,high)

    def envelope(self):
        """Triangulate around both upper wings, with an open third-floor court."""
        from mathutils import Vector
        from mathutils.geometry import delaunay_2d_cdt
        mesh = self.obj.data
        order = BASE[self.key]
        assert len(mesh.vertices)==2*len(order)
        assert set(_edges(order))=={tuple(f.vertices[:2]) for f in mesh.polygons if len(f.vertices)==4}
        original = [tuple(mesh.vertices[i].co) for i in order]
        assert all(abs(z)<.001 for x,y,z in original)
        base = tuple((x*self.s+y*self.c,x*self.c-y*self.s) for x,y,_ in original)
        vertices,faces = list(original),[tuple(order.index(i) for i in f.vertices)
                          for f in mesh.polygons if f.normal.z<-.99]
        ids = {(*p,0.):i for i,p in enumerate(base)}
        def vid(p,z):
            if (*p,z) not in ids:
                ids[*p,z] = len(vertices)
                vertices.append(self.local(*p,z))
            return ids[*p,z]
        def sides(loop,z,t):
            for a,b in _edges(_cw(loop)):
                faces.append((vid(a,z),vid(b,z),vid(b,t),vid(a,t)))
        def slab(z,mat,ring,*holes):
            loops = [_cw(ring)]+[_cw(h)[::-1] for h in holes]
            pts = [p for poly in loops for p in poly]
            links = [(pts.index(a),pts.index(b)) for poly in loops for a,b in _edges(poly)]
            _,_,triangles,source,_,_ = delaunay_2d_cdt([Vector(p) for p in pts],links,[],0,1.e-6)
            assert all(len(indices)==1 for indices in source)
            for tri in triangles:
                a,b,c = (pts[source[i][0]] for i in tri)
                x,y = (sum(t)/3 for t in zip(a,b,c))
                count = sum((v>y)!=(w>y) and x<u+(q-u)*(y-v)/(w-v)
                            for poly in loops for (u,v),(q,w) in _edges(poly))
                if count%2==0:continue
                cross = (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
                if abs(cross)<1.e-7:continue
                order = (a,b,c) if cross<0 else (a,c,b)
                faces.append(tuple(vid(p,z) for p in order))
                if mat:
                    self.roof(mat,[self.point(*p,z+.019) for p in order])
        home,office,cap = RESIDENCE[self.key],OFFICE[self.key],CROWN[self.key]
        sides(base,0.,self.deck)
        slab(self.deck,'Paving',base,home,office)
        sides(home,self.deck,self.house)
        slab(self.house,'Roof1',home)
        sides(office,self.deck,self.office)
        slab(self.office,'Roof1',office,cap)
        sides(cap,self.office,self.top)
        # Roof screen sits below the outside lip, not coplanar with its cap.
        l,b = cap[0]
        r,t = cap[2]
        recess = ((l+.58,b+.83),(r-.58,b+.83),(r-.58,t-.83),(l+.58,t-.83))
        slab(self.top,None,cap,recess)
        for a,b in _edges(_cw(recess)):
            faces.append((vid(a,self.top-.34),vid(a,self.top),
                          vid(b,self.top),vid(b,self.top-.34)))
        slab(self.top-.34,'Shade',recess)
        mesh.clear_geometry()
        mesh.from_pydata(vertices,[],faces)
        mesh.update()
        assert abs(sum(f.area for f in mesh.polygons if f.normal.z>.99)-self.obj['area']) < .055
        return base


class Face:
    """Horizontal x increases to the right when viewed from outdoors."""
    def __init__(self,site,a,b):
        self.site = site
        self.u,self.v = a
        self.w = hypot(b[0]-a[0],b[1]-a[1])
        self.du,self.dv = (b[0]-a[0])/self.w,(b[1]-a[1])/self.w
        self.skin,self.trim = site.component('Facade'),site.component('Trim')
        self.glass,self.sign = site.component('Glazing'),site.component('Sign')
        self.detail = site.detail

    def at(self,x,y,z):
        return self.site.point(self.u+self.du*x+self.dv*y,self.v+self.dv*x-self.du*y,z)

    def box(self,mat,l,r,b,t,s,e,layer=None):
        if l<r and b<t and s<e:
            block(layer or self.trim,mat,self.at,l,r,-e,-s,b,t)

    def panel(self,mat,l,r,b,t,d,layer=None):
        if l<r and b<t:
            (layer or self.skin)(mat,[self.at(x,-d,z) for x,z in ((l,b),(r,b),(r,t),(l,t))])

    def floor(self,x,d):
        east,north,_ = self.at(x,-d,0)
        return self.site.pavement(east,north)

    def apron(self,mat,l,r,s,e,top,layer=None):
        """Follow the actual TIN under the outer edge, not the plinth maximum.
        Split long spans at sub-metre spacing so a road slope change cannot
        leave the middle of the entrance suspended. The top may be a profile.
        """
        n = max(1,round((r-l)/.34))
        def vertex(x,y,upper):
            z = top(x) if callable(top) else top
            if not upper:
                z = min(z-.08,self.floor(x,-y)-.085)
            return self.at(x,y,z)
        for i in range(n):
            block(layer or self.trim,mat,vertex,l+(r-l)*i/n,l+(r-l)*(i+1)/n,-e,-s,0,1)

    def floor_panel(self,mat,l,r,t,d,layer=None,sill=-.045):
        n = max(1,round((r-l)/.45))
        for i in range(n):
            a,b = l+(r-l)*i/n,l+(r-l)*(i+1)/n
            (layer or self.skin)(mat,[self.at(a,-d,self.floor(a,d)+sill),
                                     self.at(b,-d,self.floor(b,d)+sill),
                                     self.at(b,-d,t),self.at(a,-d,t)])

    def text(self,label,color,x,z,d,w,h):
        lettering(self.sign,self.at,label,color,x,z,d,w,h)

    def louver(self,l,r,b,t):
        self.panel('Obsidian',l,r,b,t,.127)
        n = max(3,round((t-b)/.185))
        for i in range(n):
            z = b+i*(t-b)/n
            self.box('Zinc',l,r,z,z+.082,.129,.251)
        for x in (l,r-.09):
            self.box('Steel',x,x+.09,b,t,.118,.27)

    def screen(self,l,r,top,pattern,columns):
        """Thirteen upper storeys; deep white fins or fine green curtain wall."""
        n = max(1,columns)
        step = (r-l)/n
        pitch = (top-self.site.deck)/13
        thick = pattern in ('grid','home','fin')
        self.panel('Shade',l,r,self.site.deck,top,.041)
        for j in range(13):
            low = self.site.deck+j*pitch
            hi = low+pitch
            sill = .76 if thick else .195
            self.panel('Pearl' if thick else 'Pane3',l,r,low,low+1.19,.061)
            for i in range(n):
                x = l+i*step
                a,b = x+.073,x+step-.071
                if pattern=='home':
                    color = 'Pane3' if j<2 else 'Pane0'
                elif pattern=='green':
                    color = ('Teal','Pane1','Pane0','Teal','Pane3')[(i//3+j//4)%5]
                else:
                    color = ('Pane0','Pane3','Pane0','Pearl')[(i//2+j//5)%4]
                self.panel(color,a,b,low+sill,hi-.25,.084,self.glass)
                if (i*7+j*5)%19<2 and step>1.24:
                    self.panel('Blind',a+.036,b-.046,hi-.75,hi-.28,.094,self.glass)
                if step>1.8:
                    self.panel('Steel',x+.5*step-.038,x+.5*step+.038,low+sill,hi-.2,.118)
                if pattern=='home' and step>2.5:
                    self.panel('Graphite',a,b,low+.97,low+1.025,.126,self.glass)
            if thick:
                mat = 'Concrete' if pattern=='home' and j<2 else 'Frame'
                # The apartment bays have pale aprons at their bottom
                # edges. Retain the darker spandrels of the glass offices.
                if pattern=='home' and j>=2:
                    self.panel('Building',l,r,low+.033,low+.606,.161)
                self.box(mat,l,r,hi-.28,hi+.02 if j<12 else hi,.064,.216)
                self.box('Zinc',l,r,hi-.345,hi-.28,.135,.247)
            else:
                for z in (hi-.21,low+1.26):
                    self.panel('Steel',l,r,z,z+.097,.148)
                self.box('Graphite',l,r,hi-.085,hi,.115,.204)
        for i in range(n+1):
            x = l+i*step
            fin = .183 if thick else .041
            if pattern=='fin':fin=.404
            if pattern=='home':fin=.237
            self.box('Frame' if thick else 'Steel',max(l,x-fin),min(r,x+fin),
                     self.site.deck,top,.04,.41 if thick else .177)
        self.box('Alu',l,r,top-.18,top,.076,.249)

    def cladding(self,l,r,b,t,mat='PearlWhite'):
        self.panel(mat,l,r,b,t,.073)
        n = max(1,round((r-l)/1.36))
        for i in range(1,n):
            x = l+i*(r-l)/n
            self.panel('Concrete',x,x+.022,b,t,.096)
        for j in range(1,round((t-b)/2)):
            z = b+(t-b)*j/round((t-b)/2)
            self.panel('Concrete',l,r,z,z+.023,.097)

    def retail(self,open_bay=False,terracotta=False):
        w,h = self.w,self.site.deck
        if w<1.47:
            self.floor_panel('Stone',0,w,h,.052)
            return
        self.floor_panel('Obsidian',0,w,h,.044)
        n = max(1,round(w/1.63))
        for i in range(n):
            x = i*w/n
            for b,t in ((.203,3.42),(3.53,4.6),(6.18,8.0),(8.08,9.46)):
                if open_bay and t<5. and i%7 in (0,1,2):
                    continue
                if b<1:
                    self.floor_panel('Smoked',x+.031,x+w/n-.031,t,.082,self.glass,.015)
                else:
                    self.panel('Smoked' if b<5 else 'Pane0',x+.031,x+w/n-.031,b,t,.082,self.glass)
            self.apron('Steel',x,x+.052,.071,.112,9.46)
        self.apron('Stone',0,w,.045,.32,lambda u:self.floor(u,.32)+.095)
        for z,t,mat in ((4.61,6.16,'Stone'),(9.47,h-.42,'Graphite'),(h-.42,h,'Curb')):
            self.box(mat,0,w,z,t,.045,.32)
        m = max(1,round(w/5.55))
        for i in range(m+1):
            x = i*w/m
            a,b = max(0.,x-.455),min(w,x+.455)
            self.apron('PearlWhite' if terracotta else 'Stone',a,b,.132,.652,h-.42)
            if terracotta:
                self.floor_panel('Clay',a+.09,b-.09,h-.59,.658)
                for j in range(1,22):
                    z = .17+j*.49
                    self.panel('Brick' if j%4 else 'Sand',a+.09,b-.09,z,z+.079,.663)
        if open_bay:
            self.box('Curb',0,w,5.35,5.64,.22,1.02)
            self.box('Steel',0,w,6.49,6.56,.9,.98)
            for j in range(n):
                self.panel('Pane1',j*w/n+.035,(j+1)*w/n-.033,5.73,6.491,.952,self.glass)
            for j in range(1,n):
                x = j*w/n
                self.box('Alu',x,x+.046,5.64,6.52,.914,.983)
        if terracotta:
            # South-facing covered terrace and banded pier returns in
            # Hyundai Engineering's completed first-phase photographs.
            for j in range(2,m):
                x = w*j/m
                self.apron('Curb',x-.48,x+.48,.46,1.39,h-.36,self.detail)
                self.floor_panel('Clay',x-.323,x+.323,h-.53,1.41)
                for i in range(1,23):
                    z = .05+i*.473
                    self.panel('Sand' if i%4==0 else 'Brick',x-.319,x+.319,z,z+.093,1.42)
                for x0 in (x-.339,x+.291):
                    self.apron('Alu',x0,x0+.049,1.39,1.43,h-.49)
            self.box('Curb',0,w,h-.47,h-.082,.27,1.49,self.detail)
            for j in range(10):
                depth = .52+j*.09
                self.box('Alu',w/m,w-w/m,h-.529,h-.471,depth,depth+.033,self.detail)

    def flight(self,l,r,count,rail='Steel'):
        # Nearest tread to the door is the highest. Work back from the
        # pavement at the toe to avoid referencing the uphill plinth level.
        run,rise = .285,.148
        end = 1.04+count*run
        level = self.floor((l+r)/2,end)+count*rise
        for i in range(count):
            a = .57 if i==0 else 1.04+i*run
            b = 1.04+(i+1)*run
            z = level-i*rise
            self.apron('Curb',l,r,a,b,z,self.detail)
            self.box('Zinc',l+.02,r-.02,z-.024,z-.008,b,b+.012,self.detail)
        if rail:
            def slope(x,y,z):
                return self.at(x,y,z+level+(y+1.04)*rise/run)
            x = r-.128
            block(self.detail,rail,slope,x-.038,x+.038,-end,-1.04,.966,1.026)
            for i in range(count):
                d = 1.04+(i+.5)*run
                low = level-i*rise
                self.box(rail,x-.028,x+.028,low,low+.919,d-.028,d+.028,self.detail)
        return level

    def entrance(self,c,w,color='Curb',steps=0):
        l,r = c-w/2,c+w/2
        level = self.floor(c,.77)
        if steps:
            level = self.flight(l-.31,r+.31,steps,'Obsidian' if steps>3 else 'Steel')
        self.apron('Shade',l,r,.27,.73,4.86,self.detail)
        for x in (l-.32,r):
            self.apron(color,x,x+.32,.194,1.04,4.97,self.detail)
        self.box(color,l,r,4.65,4.97,.271,1.041,self.detail)
        if steps:
            self.panel('Smoked',l+.13,r-.13,level+.012,3.68,.747,self.glass)
        else:
            self.floor_panel('Smoked',l+.13,r-.13,3.68,.747,self.glass,-.015)
            self.apron('Steel',l,r,.732,.826,lambda x:self.floor(x,.826)+.035,self.detail)
        for i in range(5):
            x = l+.14+i*(w-.28)/4
            self.box('Steel',x-.035,x+.035,level if steps else self.floor(x,.827),3.66,.762,.827)
        for x in (c-.11,c+.11):
            self.box('Alu',x-.026,x+.026,level+.84,level+1.65,.792,.956,self.detail)
        self.box('Steel',l+.12,r-.12,level+2.85,level+2.93,.745,.84)
        return level

    def access_ramp(self,landing):
        # The Boram shop's three shallow steps meet the sloping pavement.
        # The glazed ramp runs up to the bronze entrance on the right.
        self.flight(7.2,9.44,3,None)
        l,r = 9.44,18.06
        start = self.floor(l,1.37)+.025
        def height(x):return start+(landing-start)*(x-l)/(r-l)
        def ramp(x,y,z):return self.at(x,y,z+height(x))
        self.apron('Concrete',l,r,.52,1.37,height,self.detail)
        block(self.detail,'Alu',ramp,l,r,-1.415,-1.345,.934,.991)
        for j in range(8):
            x = l+(r-l)*j/8
            block(self.detail,'Steel',ramp,x,x+.04,-1.38,-1.34,-.025,.951)
            block(self.glass,'Pane1',ramp,x+.05,x+(r-l)/8-.018,-1.39,-1.373,.09,.93)
        block(self.detail,'Steel',ramp,r-.04,r,-1.38,-1.34,-.025,.951)


def _shops(site,base):
    for i,(a,b) in enumerate(_edges(base)):
        f = Face(site,a,b)
        f.retail(site.one and i in (9,11,14),site.one and i==1)
        w = f.w
        if site.one and i==11:
            # Left to right from Gwacheon-daero 5-gil.
            f.entrance(w*.44,6.15)
            f.box('Frame',w*.44-3.48,w*.44+3.48,4.73,5.61,.67,1.12)
            f.box('Obsidian',w*.44-3.16,w*.44+3.16,4.78,5.48,1.115,1.16)
            f.text('TOP','Frame',w*.44-1.0,5.127,1.22,1.44,.53)
            f.text('부동산','Ochre',w*.44+.76,5.13,1.22,1.81,.55)
            for j,label in enumerate(('OUT','IN')):
                x = w-9.15+j*4.04
                f.apron('Obsidian',x-1.92,x+1.92,.28,.731,4.56,f.detail)
                f.box('Zinc',x-1.92,x+1.92,3.88,4.56,.71,.895,f.detail)
                f.text(label,'Frame',x,4.23,.953,1.36,.425)
                for p in (x-1.8,x+1.8):
                    f.apron('Yellow',p-.055,p+.055,.81,.974,f.floor(p,.974)+.77,f.detail)
        if site.one and i==14:
            f.entrance(w/2,4.5,steps=2)
            f.louver(.18,2.39,.31,4.42)
            f.louver(w-2.39,w-.18,.31,4.42)
            f.text('OFFICETEL 6,7,8','Frame',w/2,3.98,.84,3.86,.41)
        if not site.one and i==16:
            f.entrance(4.37,4.11)
            f.panel('Curb',1.85,6.82,4.93,5.91,.672)
            f.text('OFFICETEL','Obsidian',4.35,5.37,.779,3.99,.46)
            f.box('Graphite',8.21,14.84,3.57,4.64,.48,.868,f.detail)
            f.text('보람','Frame',9.71,4.07,.945,2.12,.77)
            f.text('공인중개사','Yellow',12.76,4.07,.945,3.79,.57)
            landing = f.entrance(21.23,5.72,'Brass',steps=7)
            f.text('112','Frame',24.25,landing+1.77,1.066,.287,.14)
            f.louver(25.18,w-.08,.31,4.52)
            f.box('Graphite',6.36,17.92,9.49,11.03,.277,.702,f.detail)
            f.text('소월애산부인과','Frame',12.14,10.21,.83,10.6,.88)
            f.access_ramp(landing)
        if not site.one and i==0:
            f.louver(.11,4.84,.39,4.38)
            f.box('Graphite',2.91,12.49,9.49,11.03,.277,.702,f.detail)
            f.text('디센트로약국','Frame',7.7,10.22,.832,8.79,.81)
        if not site.one and i==4:
            f.entrance(w*.72,3.98,'Alu')
            f.text('HILLS.AVENUE','Frame',w*.72,4.141,.841,3.12,.32)
            f.louver(.42,4.13,.39,3.77)


def _upper(site):
    """Fit the two commercial-office fronts and the 3F–15F residential grid."""
    for loop,top,is_office in ((RESIDENCE[site.key],site.house,False),
                                (OFFICE[site.key],site.office,True)):
        for a,b in _edges(_cw(loop)):
            f = Face(site,a,b)
            w = f.w
            if w<2.5:
                f.cladding(0,w,site.deck,top)
                continue
            if is_office and site.one:
                if f.dv<-.9:
                    f.screen(0,w,top,'fin',max(2,round(w/3.89)))
                elif f.dv>.9:
                    f.screen(0,w,top,'green',max(2,round(w/1.57)))
                    for i in range(1,round(w/4.4)):
                        x = w*i/round(w/4.4)
                        f.box('Frame',x-.48,x+.48,site.deck,top,.213,.492)
                else:
                    f.screen(0,w,top,'glass',round(w/1.42))
                    for i in range(0,round(w/3.5)+1):
                        x = i*w/round(w/3.5)
                        f.box('Frame',max(0,x-.18),min(w,x+.18),site.deck,top,.11,.41)
            elif is_office:
                if f.dv>.9 or f.du<-.95 or f.du>.95:
                    f.screen(0,w,top,'green',round(w/1.37))
                else:
                    f.cladding(0,w,site.deck,top,'Building')
                    if w>17:
                        for j in range(13):
                            z = site.deck+j*(top-site.deck)/13
                            for x in (w*.64,w*.70):
                                f.panel('Smoked',x,x+.78,z+1.21,z+2.44,.108)
            elif site.one and f.du<-.95 and w>35:
                f.screen(0,4.,top,'glass',3)
                f.screen(4.,w-8.13,top,'home',10)
                f.screen(w-8.13,w,top,'glass',4)
                f.text('HILLSTATE','Crimson',w-4.13,top-1.19,.47,7.03,.94)
            elif site.one and f.dv>.95 and w>30:
                f.screen(0,5.55,top,'glass',3)
                f.screen(5.55,w-5.55,top,'home',9)
                f.screen(w-5.55,w,top,'glass',3)
            elif site.one and f.du>.95 and w>35:
                f.screen(0,w,top,'home',12)
                f.text('HILLSTATE','Crimson',w-4.37,top-1.09,.456,7.35,.92)
            elif not site.one and f.du<-.95 and w>30:
                f.screen(0,w*.31,top,'fin',4)
                f.screen(w*.31,w,top,'grid',8)
            elif not site.one and f.du>.94 and w>16 and a[1]>10:
                f.cladding(0,w*.48,site.deck,top,'Frame')
                for j in range(2):
                    x = .57+j*.214*w
                    f.panel('Concrete',x,x+.193*w,site.deck+.89,top-.73,.109)
                f.screen(w*.48,w,top,'home',4)
            elif not site.one and f.dv<-.94 and w>20:
                f.screen(0,w*.76,top,'grid',8)
                f.cladding(w*.76,w,site.deck,top)
            elif site.one and max(abs(a[1]),abs(b[1]))<12.05:
                f.cladding(0,w,site.deck,top)
                if abs(f.dv)>.9:
                    for j in range(13):
                        z = site.deck+j*(top-site.deck)/13
                        f.panel('Pane3',w*.45,w*.45+.89,z+.93,z+2.39,.11)
            else:
                f.screen(0,w,top,'home',max(2,round(w/3.28)))


def _roof(site):
    """Only large arrays, screens and the four visible 1st-phase returns."""
    for a,b in _edges(_cw(CROWN[site.key])):
        f = Face(site,a,b)
        f.cladding(0,f.w,site.office,site.top)
        f.box('Alu',0,f.w,site.top-.15,site.top,.03,.25)
        if not site.one and f.dv<-.95:
            f.text('HILLSTATE','Crimson',f.w*.707,site.top-1.69,.352,8.12,1.03)
        if f.w>15:
            for i in range(18):
                z = site.office+.78+i*.19
                f.box('Alu',.83,f.w-.83,z,z+.048,.115,.336)
    # Large slatted screens on the caps. The highest edge stays at the title.
    u1,v1 = CROWN[site.key][0]
    u2,v2 = CROWN[site.key][2]
    box = site.box
    for i in range(16):
        v = v1+1.14+(v2-v1-2.58)*i/15
        box('Frame',u1+.44,u2-.44,v,v+.33,site.top-.219,site.top-.024)
    if site.one:
        for x in (-22.1,-6.12):
            for y in (-11.1,4.74):
                box('Concrete',x,x+6.85,y,y+5.95,site.house+.024,site.house+2.62)
                box('Roof0',x-.066,x+6.92,y-.066,y+6.02,site.house+2.62,site.house+2.77)
        arrays = [(x,13.66,9.94,5.94,site.house) for x in (-30.47,-19.59,-8.71,2.17)]
        arrays += [(21.,v,7.78,12.1,site.office) for v in (-20.97,-7.36,6.21)]
    else:
        arrays = [(-31.2,v,7.14,14.32,site.office) for v in (-19.2,3.74)]
        arrays += [(x,5.18,6.48,9.46,site.house) for x in (16.38,26.61)]
        box('Shade',-10.23,14.64,-9.46,-4.66,site.house+.025,site.house+.15)
        for i in range(19):
            x = -10.21+i*1.35
            box('PearlWhite',x,x+.48,-9.46,-4.66,site.house+.15,site.house+.47)
    for u,v,w,d,z in arrays:
        nx,ny = round(w/1.42),round(d/2.14)
        for i in range(nx):
            x = u+i*w/nx
            for j in range(ny):
                y = v+j*d/ny
                def tilt(a,b,h):
                    return site.point(x+a,y-b,z+.32+h+.096*a)
                block(site.detail,'Alu',tilt,.018,w/nx-.017,-d/ny+.03,-.02,-.098,.001)
                site.detail('Solar',[tilt(a,b,.011) for a,b in
                                ((.063,-d/ny+.069),(w/nx-.061,-d/ny+.069),
                                 (w/nx-.061,-.069),(.063,-.069))])
            for du in (.23,w/nx-.23):
                box('Zinc',x+du,x+du+.07,v,v+d,z+.025,z+.234+.096*du)


def _garden(site):
    """Raised planting and paths at the observed third-floor level."""
    box,point = site.box,site.point
    z = site.deck+.032
    def bed(x,y,w,d):
        box('Curb',x,x+w,y,y+d,z,z+.38)
        box('Lawn',x+.12,x+w-.12,y+.12,y+d-.12,z+.38,z+.45)
        for j in range(max(2,round(w*.9))):
            u = x+.5+j*(w-1.)/max(1,round(w*.9)-1)
            v = y+d*.5+.14*cos(j*4.)
            h = 1.14+.22*sin(j*1.7)
            verts = [point(u,v,z+.39),point(u,v,z+h)]
            verts.extend(point(u+.59*cos(t*pi/4),v+.53*sin(t*pi/4),
                               z+.78+.085*(-1)**t) for t in range(8))
            site.detail('Leaf'+str(j%3),verts,[(1,2+(t+1)%8,2+t) for t in range(8)]
                         +[(0,2+t,2+(t+1)%8) for t in range(8)])
    if site.one:
        for x,y,w,d in ((-21.,-3.,6.3,1.6),(-21.,1.1,7.,1.83),
                        (-4.3,-2.7,5.22,1.46),(-4.3,1.46,6.2,1.51),
                        (3.93,5.31,4.38,3.04),(4.42,-9.31,3.81,3.43)):
            bed(x,y,w,d)
        box('Sand',-20.,8.5,-.87,.87,z,z+.044)
        box('Sand',-12.51,-9.68,-10.71,10.65,z,z+.039)
        # Low round play arch in the first courtyard.
        box('Ochre',-14.32,-7.72,-10.94,-5.19,z,z+.091)
        for j in range(14):
            def arc(i,r,v):
                return point(-10.43+r*cos(i*pi/14),v,z+.092+r*sin(i*pi/14))
            verts = [arc(i,r,v) for v in (-8.7,-7.47)
                     for i,r in ((j,1.49),(j+1,1.49),(j+1,1.23),(j,1.23))]
            site.detail('Frame',verts,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(2,6,7,3)])
    else:
        for x,y,w,d in ((-8.7,-.51,20.,2.76),(-9.06,3.44,5.16,6.16),
                         (-9.27,11.11,4.32,4.28),(6.65,3.24,6.73,3.55),
                         (-2.86,14.42,14.89,1.66)):
            bed(x,y,w,d)
        box('Crimson',1.,11.58,7.53,13.77,z,z+.08)
        box('Sand',5.1,7.64,9.11,11.74,z+.081,z+3.16)
        verts = [point(u,v,z+3.16) for u,v in ((4.92,8.93),(4.92,11.92),(7.82,11.92),(7.82,8.93))]
        verts.append(point(6.37,10.4,z+4.85))
        site.detail('Blue',verts,[(i,(i+1)%4,4) for i in range(4)])
        def chute(x,y,t):
            return point(x,-y,z+t+(x-1.73)*.433)
        block(site.detail,'Yellow',chute,1.73,5.2,-10.92,-9.91,.27,.42)
        for i in range(9):
            x = 7.64+i*.359
            box('Bark',x,x+.36,9.94,11.01,z+.082,z+1.86-i*.19)
    x = 3.54 if site.one else -3.34
    for y in ((1.03,-2.64) if site.one else (5.21,11.84)):
        for t in (.17,2.68):
            box('Steel',x+t,x+t+.134,y,y+.49,z,z+.38)
        for j in range(4):
            box('Bark',x,x+2.97,y+.131*j,y+.131*j+.111,z+.38,z+.461)


def build(obj,component,h,batches):
    """Retain observed street properties, including both source links."""
    site = Site(obj,component)
    assert abs(h-site.top)<.001 and obj['floors']==15
    for k in tuple(batches):
        if k[0]==obj.name and k[1] in ('Facade','Trim','Glazing','Roof','Detail',
                                          'Aerial','Equipment','Entry','Sign'):
            del batches[k]
    base = site.envelope()
    _shops(site,base)
    _upper(site)
    _roof(site)
    _garden(site)
    obj['profile']='decentro_1' if site.one else 'decentro_2'
    obj['street_walls']=max(int(obj.get('street_walls',0)),3 if site.one else 2)
    obj['court_estimate_m']=site.deck
    obj['residence_estimate_m']=site.house
    obj['office_estimate_m']=site.office
    obj['roof_approximate']=True
