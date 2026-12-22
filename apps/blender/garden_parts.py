"""Ground planting and photo-referenced Lecento playgrounds in local ENU metres.

See packages/gis/garden-parts-review.json. The free-standing play equipment
is a visual approximation, not a construction plan. Do not infer a play
structure from a generic park polygon. A named, reviewed type is required.
"""
from math import cos, sin, pi, hypot, sqrt
from random import Random

from architecture import block

TAU = 2*pi


def _layout(length,width,kind):
    if kind=='train':
        return 5.79,3.49,min(length/5.81,width/3.51,1.2)
    if kind not in ('tower','forest'):
        raise ValueError('Unknown play study '+str(kind))
    w,d=(9.56,5.34) if kind=='forest' and length>=10 else (7.96,4.84)
    return w-.02,d-.02,min(length/w,width/d,1.23)


def pad_size(length,width,kind):
    """Dimensions of the visible pad. Its underside is 7 mm below input Z."""
    w,d,scale=_layout(length,width,kind)
    return w*scale,d*scale


class Site:
    def __init__(self,add,x,y,z,angle,length,width):
        self.origin = x,y,z
        self.c,self.s = cos(angle),sin(angle)
        self.length,self.width = length,width
        self.scale = 1.
        self.add = add

    def point(self,u,v,t):
        x,y,z = self.origin
        return (x+self.scale*(self.c*u-self.s*v),y+self.scale*(self.s*u+self.c*v),z+self.scale*t)

    def emit(self,mat,points,faces=None):
        self.add('GardenParts',mat,points,faces)

    def box(self,mat,x,y,z,w,d,h):
        block(self.emit,mat,self.point,x-w*.5,x+w*.5,y-d*.5,y+d*.5,z,z+h)

    def rod(self,mat,a,b,r,n=8):
        """Small round metal members, tilted wooden posts and flat medallions."""
        dx,dy,dz = (q-p for p,q in zip(a,b))
        length = hypot(dx,dy,dz)
        run = hypot(dx,dy)
        x,y = (-dy/run,dx/run) if run>.0001 else (1.,0.)
        u,v,w = -dz*y/length,dz*x/length,run/length
        pts=[]
        for i,j,k in (a,b):
            for t in range(n):
                p,q = r*cos(t*TAU/n),r*sin(t*TAU/n)
                pts.append(self.point(i+p*x+q*u,j+p*y+q*v,k+q*w))
        faces=[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
        faces.extend([tuple(reversed(range(n))),tuple(range(n,2*n))])
        self.emit(mat,pts,faces)

    def disc(self,mat,x,y,z,r,d=.034):
        self.rod(mat,(x,y,z),(x,y-d,z),r,24)

    def patch(self,mat,x,y,r,z=.025):
        self.rod(mat,(x,y,z-.007),(x,y,z),r,32)

    def hedge(self,h):
        # Four masonry sides, two long-side joints and one soil surface.
        # 50 + 8 + max. 4 x 35 triangles, irrespective of site length.
        w,d=self.length,self.width
        rng=Random(round(173*self.origin[0]-97*self.origin[1]))
        t=min(.085,d*.112)
        edge=min(.169,h*.26)
        for side in (-1,1):
            self.box('Concrete',0,side*(d-t)/2,-.265,w,t,edge+.265)
            self.box('Curb',side*(w-t)/2,0,-.265,t,d-2*t,edge+.265)
            for x in (-w/6,w/6):
                self.emit('Stone',[self.point(x+a,side*(d*.5+.003),z)
                                   for a,z in ((-.007,-.2),(.007,-.2),(.007,edge),(-.007,edge))])
        self.emit('Earth',[self.point(a*(w*.5-t),b*(d*.5-t),edge-.027)
                           for a,b in ((-1,-1),(1,-1),(1,1),(-1,1))])
        count=min(4,max(2,round(w/.64)))
        span=(w-2*t)/count
        for i in range(count):
            x=(i+.5-count*.5)*span
            y=rng.uniform(-.046,.046)*d
            peak=h*rng.uniform(.90,1.)
            phase=rng.random()*pi
            verts=[]
            for r,z in ((.71,edge-.036),(1.,edge+.33*(peak-edge)),(.77,edge+.78*(peak-edge))):
                for j in range(7):
                    a=phase+j*TAU/7
                    q=r*rng.uniform(.87,1.04)
                    px=x+span*q*.59*cos(a)
                    verts.append(self.point(max(-w*.5+t,min(w*.5-t,px)),y+q*.377*d*sin(a),
                                            z+rng.uniform(-.019,.019)))
            verts.append(self.point(x+.064*span,y,peak))
            sides=[(k+i,k+(i+1)%7,k+7+(i+1)%7,k+7+i) for k in (0,7) for i in range(7)]
            caps=[(14+i,14+(i+1)%7,21) for i in range(7)]
            self.emit(rng.choice(('Leaf0','Leaf1','Leaf1','Leaf2','Leaf4')),verts,sides+caps)

    def deck(self,x,y,z,w,d):
        for side in (-1,1):
            self.box('Bark',x,y+side*(d-.14)/2,z-.18,w,.115,.132)
        n=max(3,round(w/.173))
        for i in range(n):
            self.box('Ochre' if i%4 else 'Bark',x+((i+.5)/n-.5)*w,y,z-.051,w/n-.009,d,.051)

    def stairs(self,x,y,z,n,w):
        # y denotes the front edge of the platform.
        for i in range(n):
            self.box('Bark',x,y-.254*(i+.5),max(.018,z-(i+1)*z/n),w,.243,z/n-.025)
            self.box('Ochre',x,y-.254*(i+.5),z-i*z/n-.044,w+.036,.255,.046)
        for sign in (-1,1):
            u=x+sign*(w*.5+.045)
            self.rod('Bark',(u,y,.015),(u,y,z+.74),.056)
            self.rod('Bark',(u,y-.254*n,.012),(u,y-.254*n,.634),.056)
            self.rod('Ochre',(u,y,z+.71),(u,y-.254*n,.61),.044)

    def slide(self,x,y,z,run,mat):
        # Smooth concave runout, raised cheeks and an underside.
        verts=[]
        for i in range(19):
            t=i/18
            h=.167+(z-.167)*(1-t*t*(3-2*t))
            u=x+run*t
            for off,up in ((-.338,-.052),(.338,-.052),(.338,.142),(.267,.142),
                           (.267,0),(-.267,0),(-.267,.142),(-.338,.142)):
                verts.append(self.point(u,y+off,h+up))
        faces=[(j+k,j+(k+1)%8,j+8+(k+1)%8,j+8+k) for j in range(0,144,8) for k in range(8)]
        faces.extend([tuple(range(7,-1,-1)),tuple(range(144,152))])
        if run<0: faces=[tuple(reversed(f)) for f in faces]
        self.emit(mat,verts,faces)

    def tube(self,path,r):
        """Sewn circular slide sections, with visible openings and flanges."""
        from mathutils import Vector
        line=[Vector(t) for t in path]
        rings=[]
        for i,c in enumerate(line):
            t=(line[min(i+1,len(line)-1)]-line[max(0,i-1)]).normalized()
            a=t.cross(Vector((0,0,1))).normalized()
            b=t.cross(a)
            rings.append([(a*cos(j*TAU/16)+b*sin(j*TAU/16)) for j in range(16)])
        faces=[(j,(j+1)%16,16+(j+1)%16,16+j) for j in range(16)]
        for i in range(len(line)-1):
            for radius,mat in ((r,'Bark' if i%4<3 else 'Sand'),(r-.028,'Earth')):
                pts=[self.point(*(line[j]+u*radius)) for j in (i,i+1) for u in rings[j]]
                self.emit(mat,pts,faces if radius==r else [tuple(reversed(f)) for f in faces])
        for i,c in enumerate(line):
            if i in (0,len(line)-1) or i%3==0:
                pts=[self.point(*(c+u*q)) for q in (r-.028,r+.039) for u in rings[i]]
                self.emit('Graphite' if i%3==0 else 'Ochre',pts,
                          faces if i==0 else [tuple(reversed(f)) for f in faces])

    def spring(self,x,y,colour):
        self.patch('Zinc',x,y,.156,.057)
        pts=[(x+.088*cos(i*pi/4),y+.088*sin(i*pi/4),.065+.011*i) for i in range(33)]
        for a,b in zip(pts,pts[1:]):
            self.rod('Graphite',a,b,.019,6)
        self.box('Ochre',x,y,.405,.51,.268,.051)
        for s in (-1,1):
            self.disc(colour,x-.17,y+.134*s,.531,.158,.027)
            self.rod(colour,(x+.127,y+.134*s,.473),(x+.26,y+.134*s,.66),.067)
            self.disc('Frame',x-.179,y+.134*s-.029,.571,.038,.012)
        self.rod('Alu',(x-.17,y-.23,.639),(x-.17,y+.23,.639),.019)

    def cart(self):
        # Lecento nursery. The observed red-topped Flower Cart is static.
        self.patch('Green',0,-.12,1.32)
        self.patch('Yellow',-1.97,.24,.631)
        self.patch('Ochre',2.01,-.47,.642)
        self.deck(.318,.344,.647,3.29,1.16)
        self.stairs(.08,-.242,.647,3,.79)
        self.slide(-1.28,.341,.66,-1.47,'Sand')
        for x in (-1.244,-.496,.66,1.898):
            for y in (-.2,.88):
                self.rod('Bark',(x,y,.012),(x,y,2.586 if -.5<x<1 else 1.48),.069)
        for x,r in ((-.876,.424),(1.321,.367)):
            self.disc('Earth',x,-.264,r+.051,r,.091)
            self.disc('Ochre',x,-.357,r+.051,r-.037)
            for k in range(8):
                a=k*pi/4
                self.rod('Bark',(x,-.40,r+.051),(x+(r-.034)*cos(a),-.4,r+.051+(r-.034)*sin(a)),.018,6)
            self.disc('Brass',x,-.398,r+.051,.059,.041)
        for x0,x1 in ((-1.26,-.51),(.69,1.85)):
            n=round((x1-x0)/.151)
            for i in range(n):
                x=x0+(i+.5)*(x1-x0)/n
                self.box('Crimson' if i%3 else 'Green',x,-.21,.705,.112,.055,.71)
                if i%3==1:
                    for k in range(5):
                        a=k*TAU/5
                        self.disc('Rose',x+.074*cos(a),-.246,1.19+.074*sin(a),.055,.018)
                    self.disc('Yellow',x,-.271,1.19,.057,.021)
        for i in range(17):
            self.box('Bark',-1.20+i*.192,.861,.639,.116,.057,.682)
        # Rounded red barrel roof with a scalloped wooden valance.
        def cover(x,a,t):
            return self.point(x,.306+(.811+t)*sin(a),1.944+(.811+t)*cos(a))
        for j in range(16):
            a=-1.3+j*.1625
            block(self.emit,'Crimson',cover,-.64,.794,a,a+.1625,0,.065)
            if j%2==0:
                block(self.emit,'Clay',cover,-.633,.787,a,a+.011,.065,.071)
        self.box('Crimson',.077,-.49,2.032,1.44,.078,.195)
        for j in range(10):
            self.disc('Crimson',-.57+j*.144,-.48,2.038,.078,.053)
        # The painted flowers continue on the curved roof front.
        for x in (-.42,.563):
            for j in range(6):
                a=j*pi/3
                self.disc('Rose',x+.084*cos(a),-.513,2.244+.084*sin(a),.058,.023)
            self.disc('Yellow',x,-.557,2.244,.065)
        for j in range(3):
            self.rod('Zinc',(-.32,.694,.824+j*.16),(.471,.694,.824+j*.16),.014)
            for i in range(5):
                self.disc(('Yellow','Green','Crimson')[j],-.25+i*.115,.667,.824+j*.16,.054,.054)
        self.spring(2.208,-.579,'Yellow')

    def mobile(self,forest):
        # Posts and paired timber decks linked by the rope play bridge.
        for x,height in ((-1.64,1.246),(1.392,1.044)):
            self.deck(x,.674,height,1.24,1.28)
            for side in (-1,1):
                for end in (-1,1):
                    xx,yy=x+side*.556,.674+end*.535
                    self.rod('Bark',(xx,yy,.014),(xx,yy,2.59),.071)
                    self.rod('Ochre',(xx,yy,2.59),(xx,yy,2.69),.076)
            for k in range(6):
                self.box('Ochre' if k%3 else 'Bark',x-.485+k*.194,1.204,height,.164,.065,.76)
        def span(t):
            return -1.02+t*1.792,1.246-.202*t-.143*sin(t*pi)
        for j in range(11):
            x,z=span((j+.5)/11)
            self.box('Bark',x,.674,z-.075,.143,.786,.078)
        for y in (.272,1.078):
            for j in range(12):
                x,z=span(j/11)
                self.rod('Steel',(x,y,z),(x,y,z+.804),.014,6)
                if j:
                    a,b=span((j-1)/11)
                    for t in (.092,.436,.788):
                        self.rod('Bark' if forest else 'Blue',(a,y,b+t),(x,y,z+t),.021,6)
        # A curved chute assembled from taper-free, open hollow sections.
        path=[]
        for i in range(16):
            t=i/15
            a=t*pi*.98
            path.append((-2.29-1.06*sin(a),.674+.77*(cos(a)-1),1.634-1.19*(t*t*(3-2*t))))
        self.tube(path,.387)
        self.rod('Steel',(-3.35,-.1,.01),(-3.35,-.1,.682),.049)
        self.slide(1.97,.63,1.055,1.83,'Bark' if forest else 'Yellow')
        self.stairs(-1.64,.019,1.245,5,.839)
        if not forest:
            self.planet()
        else:
            for i in range(7):
                self.box('Bark',1.392-.512+i*.174,.116,1.05,.133,.06,.807)
            for x in (-1.64,1.392):
                for k in (-1,1):
                    self.rod('Bark',(x+k*.56,.133,2.53),(x+k*.622,.133,3.55),.064)
                self.rod('Ochre',(x-.573,.133,2.96),(x+.57,.133,2.96),.075)
            self.hill()

    def planet(self):
        # A yellow circular wood-clad play tower. The open central portal
        # and curved drum are built as a ring, not a printed backdrop.
        x,z=-1.64,2.01
        for i in range(36):
            def frame(radius,t,depth):
                return self.point(x+radius*cos(t),-depth,z+radius*sin(t))
            a,b=-.985+i*(pi+1.97)/36,-.985+(i+1)*(pi+1.97)/36
            block(self.emit,'Ochre' if i%4==1 else 'Yellow',frame,.674,1.362,a,b-.006,-1.369,.045)
            block(self.emit,'Brass',frame,1.342,1.39,a,b,-.054,.073)
        for a in (1.28,2.2,2.82,3.39):
            u,v=x+cos(a)*1.018,z+sin(a)*1.018
            self.disc('Ochre',u,-.062,v,.187)
            self.disc('Frame',u,-.099,v,.139)
            self.disc('Obsidian',u,-.139,v,.12)
        for j in range(3):
            t=2.45-j*.116
            self.rod('Frame' if j!=1 else 'Yellow',(x-.305,-.16,t),(x+1.348,-.16,t+.731),.047)
        # A tilted planetary ring extends from behind the yellow drum.
        for j in range(24):
            def orbital(t):
                u=1.617*cos(t)
                return x+u,1.551+.141*sin(t),z-.686*u
            self.rod('Aqua' if j%2 else 'Ochre',orbital(j*TAU/24),orbital((j+1)*TAU/24),.048,8)
        self.rod('Bark',(x-.734,-.054,3.058),(x-.906,-.217,3.38),.023)
        for u,v,r in ((x-.31,2.44,.231),(x+.035,2.29,.148),(x-.906,3.38,.119)):
            pts=[self.point(u+size*cos(a),-.222,v+size*sin(a)) for i in range(10)
                 for a,size in [(pi*.5+i*pi/5,r*(.51 if i%2 else 1.))]]
            self.emit('Frame' if r>.14 else 'Yellow',pts)
        # Rounded play panel with the spotted planet motif.
        self.disc('Violet',1.392,.196,.868,.828,.116)
        self.disc('Clay',1.392,.073,.868,.824,.092)
        for u,v,r in ((1.038,1.16,.196),(1.778,1.15,.124),(1.43,.641,.271)):
            self.disc('Rose',u,-.034,v,r+.047,.025)
            self.disc('Ivory',u,-.065,v,r,.026)
        for level in (.176,.638):
            self.rod('Aqua',(-1.11,.076,level),(.835,.076,level),.039)
        for k in range(6):
            self.rod('Aqua',(-.944+k*.28,.076,.176),(-.944+k*.28,.076,.638),.031)
            if k%2:
                self.disc('Yellow',-.944+k*.28,.045,.415,.089)

    def hill(self):
        # A narrow pass remains open along the tunnel axis. Both end
        # returns follow the tube instead of capping the opening.
        x,y,z=1.418,-.932,.434
        self.tube([(x,y-.71,z),(x,y+.71,z)],.411)
        for j in range(24):
            a,b=pi*j/24,pi*(j+1)/24
            def surface(t,dy,k):
                return self.point(x+cos(t)*(.415+k*.518),y+dy,z+sin(t)*(.415+k*.109))
            for dy in (-.638,.638):
                verts=[surface(a,dy,0),surface(a,dy,1),surface(b,dy,1),surface(b,dy,0)]
                self.emit('Lawn',verts if dy<0 else verts[::-1])
            self.emit('Leaf2',[surface(a,-.638,1),surface(a,.638,1),
                               surface(b,.638,1),surface(b,-.638,1)])
        for sign in (-1,1):
            self.box('Lawn',x+sign*.673,y,.018,.516,1.276,z-.018)

    def zipline(self):
        # The two timber A-frames carry one non-interactive suspended seat.
        y=-2.098
        for x in (-4.22,4.22):
            for side in (-1,1):
                self.rod('Bark',(x,y+.467*side,.013),(x,y+.293*side,2.69),.069)
                self.rod('Bark',(x-.39*(1 if x>0 else -1),y+.461*side,.013),
                         (x,y+.32*side,2.132),.058)
            self.rod('Ochre',(x,y-.418,2.145),(x,y+.418,2.145),.068)
        self.rod('Graphite',(-4.22,y,2.17),(4.22,y,2.17),.013)
        self.box('Zinc',2.455,y,2.107,.216,.125,.149)
        self.rod('Graphite',(2.455,y,.405),(2.455,y,2.107),.022)
        self.rod('Obsidian',(2.455,y,.387),(2.455,y,.45),.149,n=16)
        for j in range(4):
            self.box('Bark',3.34+j*.236,y,.014,.228,.72,.122+j*.101)

    def play(self,kind):
        w,d,self.scale=_layout(self.length,self.width,kind)
        self.box({'train':'Lawn','forest':'Green','tower':'Aqua'}[kind],
                 0,0,-.007/self.scale,w,d,.018+.007/self.scale)
        if kind=='train':
            self.cart()
            return
        forest=kind=='forest'
        cable=forest and self.length>=10
        for x,y,r in ((-1.52,.344,1.59),(1.42,.512,1.04),(3.11,.596,.604)):
            self.patch('Lawn' if forest else 'Yellow',x,y,r)
        self.mobile(forest)
        self.spring(-.512,-1.534,'Ochre')
        self.spring(.19,-1.493,'Yellow')
        if cable:
            self.zipline()


def build(details,add):
    """Use the existing unparented material batches, never move GIS features."""
    for row in details.get('hedges',()):
        Site(add,*row[:6]).hedge(row[6])
    for row in details.get('play',()):
        if len(row)!=7:
            raise ValueError('A play area requires a reviewed kind')
        Site(add,*row[:6]).play(row[6])
