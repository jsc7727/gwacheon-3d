"""Street studies of the greenhouse and restaurant on Samhyeon-ro.

Use projected edge frames from the district mesh. The two roofs differ:
the greenhouse had no surveyed roof parts, the restaurant already had
a ridge, a separate roof skin and a confirmed banner which must survive.
"""
from math import sin, cos, pi, hypot
from architecture import block
from frontage_grade import Pavement
from xiella import Wall

HOUSE,SHOP='B_9110','B_3552'
EAVE=4.02
RIDGE=6.31
BACK=12.51
GREEN=(23,22,5,19,15,17,14,13,9,8,4,3)


class Face(Wall):
    def __init__(self,obj,component,grade,a,b):
        super().__init__(a,b,obj.location,component,grade)
        self.glass=component('Glazing')

    def glass_base(self,mat,a,b,t,d):
        points=[self.point(x,-d,z) for x in self.run(a,b)
                for z in (self.floor(x,d)-.018,t)]
        self.glass(mat,points,[(i,i+2,i+3,i+1) for i in range(0,len(points)-2,2)])

    def greenhouse(self,north):
        w=self.w
        self.pane('Shade',0,w,0,EAVE,.036)
        n=11 if north else max(2,round(w/1.28))
        for i in range(n):
            l,r=i*w/n,(i+1)*w/n
            # Tuck the pane under the 58 mm mullion. Extending it to the
            # centre of a re-entrant corner crosses the neighbouring curb.
            self.glass_base('Teal' if i%3 else 'Pane1',l+.025,r-.025,1.07,.082)
            self.pane('Wave' if i%4 else 'Teal',l,r,2.591,EAVE-.058,.086)
            # Three pairs of tracks, a single fixed green pane, two pairs.
            if north and i!=6:
                x=l+.026
                self.pane('Pane2' if i%2 else 'Wave',x,r-.026,1.11,2.548,.121)
                self.box('Alu',x,x+.048,1.08,2.56,.096,.184)
                self.box('Alu',r-.074,r-.026,1.08,2.56,.096,.184)
                for z in (1.11,2.531):
                    self.box('Frame',x,r-.026,z-.023,z+.024,.111,.177,True)
                u=l+.152 if i%2 else r-.152
                self.box('Steel',u-.016,u+.016,1.64,1.873,.118,.209,True)
            else:
                self.pane('Teal',l,r,1.091,2.567,.104)
            self.box('Obsidian',l-.029,l+.029,0,EAVE,.065,.158)
        self.box('Obsidian',w-.029,w+.029,0,EAVE,.065,.158)
        for z in (1.089,2.564,EAVE-.048):
            self.box('Obsidian',0,w,z-.036,z+.036,.041,.157)
        # The exposed slab rises in front of the bottom glazing bead.
        self.foot('Concrete',0,w,.456,.039,.186,follow=True)
        self.box('Alu',0,w,EAVE-.103,EAVE-.018,.119,.244,True)

    def doorway(self):
        w=self.w
        self.pane('Obsidian',0,w,0,3.07,.042)
        for i in range(3):
            x=i*w/3
            self.glass_base('Smoked' if i==1 else 'Pane3',x,x+w/3,2.946,.132)
            self.box('Obsidian',x-.048,x+.048,0,3.01,.109,.223)
        self.box('Obsidian',w-.048,w+.048,0,3.01,.109,.223)
        self.box('Obsidian',0,w,2.87,3.067,.111,.224)
        self.foot('Alu',w/3,w*2/3,.017,.088,.285,follow=True,accent=True)
        for i in range(41):
            x=(i+.5)*w/41
            self.pane('Brass',x-.014,x+.014,.28,.51,.148)

    def window(self,l,r,b,t,d=.156):
        self.pane('Obsidian',l,r,b,t,d-.028)
        self.pane('Pane3',l+.078,r-.078,b+.076,t-.076,d)
        for x in (l+.044,r-.044):
            self.box('Obsidian',x-.041,x+.041,b,t,d-.074,d+.043)
        for z in (b+.037,t-.037):
            self.box('Obsidian',l,r,z-.04,z+.04,d-.041,d+.046)
        self.box('Graphite',l-.041,r+.041,b-.073,b-.018,.051,d+.107,True)

    def arch(self,x,z,r):
        # Semi-circular fanlight with central muntin and two diagonal bars.
        self.window(x-r,x+r,z-.70,z)
        def arc(rad):
            return [self.point(x+rad*cos(i*pi/16),-.183,z+rad*sin(i*pi/16)) for i in range(17)]
        self.detail('Shade',arc(r),[(0,i,i+1) for i in range(1,16)])
        self.detail('Obsidian',arc(r)+arc(r-.064),[(i,i+1,i+18,i+17) for i in range(16)])
        for angle in (pi/4,pi/2,3*pi/4):
            c,s=cos(angle),sin(angle)
            self.detail('Steel',[self.point(x+u*c-v*s,-.197,z+u*s+v*c)
                                 for u,v in ((0,-.019),(r,-.019),(r,.019),(0,.019))])

    def brick(self,h):
        # Fine running-bond joints on the pale walls.
        w=self.w
        self.pane('Ivory',0,w,0,h,.041)
        n=round(h/.12)
        for i in range(n):
            z=i*h/n
            self.pane('Sand',0,w,z+.003,z+.011,.047)
            if i<3:continue
            for j in range(int(w/.349)+1):
                x=(j+.5*(i%2))*.349
                if x+.01<w:self.pane('Sand',x,x+.009,z+.011,z+h/n,.047)

    def awning(self,a,b):
        for mat,u,v,y,t in (('Crimson',.15,1.048,3.37,3.098),('Crimson',1.047,1.075,3.10,2.868),
                            ('Frame',1.079,1.082,2.927,2.946)):
            self.detail(mat,[self.point(x,-d,z) for x,d,z in ((a,v,t),(b,v,t),(b,u,y),(a,u,y))])
        self.box('Graphite',a,b,3.347,3.441,.063,.221)
        for x in (a+.062,b-.062):
            self.box('Alu',x-.026,x+.026,3.019,3.076,.118,1.063,True)

    def gable(self):
        # Preserve the existing banner below the front fanlight and the
        # registered roof body. The projecting fascia is a separate detail.
        w=self.w
        self.brick(7.04)
        self.window(.81,w-.81,.195,5.72)
        self.skin('Ivory',[self.point(x,-.057,z) for x,z in ((0,7.033),(w,7.033),(w*.5,8.987))])
        for i in range(1,16):
            z=7.04+i*.114
            d=w*.5*(z-7.033)/1.954
            self.pane('Sand',d,w-d,z,z+.009,.063)
        self.arch(w*.5,7.962,.431)
        for a,b,t,u in ((0,w*.5,7.093,9.026),(w*.5,w,9.026,7.093)):
            for mat,lo,hi,p in (('Obsidian',-.171,-.049,.244),('Graphite',-.054,.052,.298),
                                ('Zinc',.041,.092,.309)):
                vs=[self.point(x,-d,z+dz) for d in (.024,p)
                    for x,z,dz in ((a,t,lo),(b,u,lo),(b,u,hi),(a,t,hi))]
                self.detail(mat,vs,[(4,5,6,7),(0,1,5,4),(3,7,6,2),(0,4,7,3),(1,2,6,5)])
        # Narrow planted border against the wall below the display window.
        self.foot('Concrete',.144,w-.144,.178,.142,.369,follow=True,accent=True)
        self.foot('Earth',.188,w-.188,.191,.169,.324,follow=True,accent=True)
        for i in range(23):
            x=.327+i*(w-.654)/22
            z=self.floor(x,.24)+.188
            for j in range(4):
                a=i*1.82+j*1.57
                u,v=.143*cos(a),.117*sin(a)
                self.detail(('Leaf1','Leaf2','Leaf3')[(i+j)%3],
                      [self.point(x-v*.46,-.247-u*.46,z),self.point(x+v*.46,-.247+u*.46,z),
                       self.point(x+u,-.247+v,z+.19+.032*(i%4))])

    def restaurant(self):
        w=self.w
        self.brick(7.139)
        for l,r in ((.069,1.71),(2.14,4.08),(4.54,w-.38)):
            self.window(l,r,.314,2.992)
            self.awning(l-.036,r+.036)
        for l,r in ((.478,2.309),(2.969,5.97),(7.356,w-.057)):
            self.window(l,r,4.496,6.62)
        # Round, dark-rimmed second-storey sign housing. The illustration
        # on the actual sign was not redrawn.
        x,z=6.68,5.63
        ring=lambda radius,d:[self.point(x+radius*cos(i*pi/16),-d,z+radius*sin(i*pi/16))
                              for i in range(32)]
        self.detail('Graphite',ring(.571,.081)+ring(.571,.237),
                    [(i,(i+1)%32,32+(i+1)%32,32+i) for i in range(32)])
        self.detail('Obsidian',ring(.571,.237)+ring(.532,.241),
                    [(i,(i+1)%32,32+(i+1)%32,32+i) for i in range(32)])
        self.detail('Ivory',ring(.532,.241),[(0,i,i+1) for i in range(1,31)])
        self.box('Graphite',0,w,6.983,7.265,.038,.444)
        self.box('Obsidian',0,w,7.252,7.363,.24,.478,True)
        # Photograph of the main two-storey block, not the separate annex.
        self.box('Steel',.73,7.08,7.834,7.891,.043,.263,True)
        self.box('Steel',.73,7.08,8.831,8.888,.043,.263,True)
        for x in (.811,2.857,4.932,6.999):
            self.box('Graphite',x-.034,x+.034,7.222,8.894,.103,.187,True)
        self.text('코다리','Navy',2.71,8.38,.354,3.56,1.054)
        self.text('명가','Crimson',5.513,8.38,.354,2.183,1.054)


def greenhouse_roof(obj,component,north,v):
    """Clip the existing top triangles on two parallel seams only.

    The lower vertices and edges must not be subdivided. The foundation
    and grade depend on the same 31 samples per original perimeter edge.
    """
    mesh=obj.data
    w=north.w
    def xy(q):
        a,b=q[0]-v[3][0],q[1]-v[3][1]
        return a*north.c+b*north.s,-a*north.s+b*north.c
    def roof(y):
        if y<RIDGE:return EAVE+(6.7-EAVE)*max(y,0.)/RIDGE
        return EAVE+(6.7-EAVE)*max(0.,BACK-y)/(BACK-RIDGE)
    def split(a,b,line):
        t=(line-a[1])/(b[1]-a[1])
        return (a[0]+t*(b[0]-a[0]),line)
    def clip(poly,line,side):
        out=[]
        for a,b in zip(poly,poly[1:]+poly[:1]):
            if side*(a[1]-line)>=0:out.append(a)
            if (a[1]-line)*(b[1]-line)<0:out.append(split(a,b,line))
        return out
    points=list(v)
    cap={}
    for i,q in enumerate(v):
        if q[2]>.01:
            u,y=xy(q)
            cap[round(u,6),round(y,6)]=i
            points[i]=(q[0],q[1],roof(y))
    def top(p):
        u,y=p
        key=round(u,6),round(y,6)
        if key not in cap:
            cap[key]=len(points)
            points.append((v[3][0]+u*north.c-y*north.s,v[3][1]+u*north.s+y*north.c,roof(y)))
        return cap[key]
    faces=[]
    skin=component('Roof')
    for f in mesh.polygons:
        ids=list(f.vertices)
        if len(ids)==4:
            a,b=map(lambda i:xy(v[i]),ids[:2])
            mid=[split(a,b,y) for y in (RIDGE,BACK) if (a[1]-y)*(b[1]-y)<0]
            if b[1]>a[1]:mid.reverse()
            faces.append((ids[0],ids[1],ids[2],*(top(q) for q in mid),ids[3]))
            # The side gables close the new ridge without modifying the
            # building footprint. They use a fitted glass treatment.
            if min(a[1],b[1])<.001 and max(a[1],b[1])>BACK:
                out=1 if b[1]>a[1] else -1
                def sidepoint(q,z,depth):
                    y=q*out
                    u=split(a,b,y)[0]
                    return north.point(u+out*depth,y,z)
                ends=[(0.,EAVE),(RIDGE,6.7),(BACK,EAVE)]
                if out>0:ends.reverse()
                north.skin('Teal',[sidepoint(y*out,z,.063) for y,z in ends])
                for i in range(1,11):
                    y=i*BACK/11
                    block(north.detail,'Steel',sidepoint,y*out-.026,y*out+.026,
                          EAVE-.014,roof(y)-.017,.064,.143)
        elif v[ids[0]][2]<.01:
            faces.append(tuple(ids))
        else:
            tri=[xy(v[i]) for i in ids]
            for a,b in ((-1,RIDGE),(RIDGE,BACK),(BACK,50)):
                poly=clip(clip(tri,a,1),b,-1)
                for i in range(1,len(poly)-1):
                    corners=(poly[0],poly[i],poly[i+1])
                    faces.append(tuple(top(p) for p in corners))
                    skin('Wave' if b==RIDGE else 'Teal',[north.point(x,y,roof(y)+.017) for x,y in corners])
    mesh.clear_geometry()
    mesh.from_pydata(points,[],faces)
    mesh.update()
    def slope(x,y,z):return north.point(x,y,roof(y)+z)
    # Four horizontal runs on the photographed side, three raised lights.
    for i in range(12):
        x=.12+i*(w-.24)/11
        block(north.detail,'Steel',slope,x-.035,x+.035,0,RIDGE,.018,.096)
    for i in range(5):
        y=RIDGE*i/4
        block(north.detail,'Graphite',slope,.131,w-.05,y-.044,y+.044,.023,.099)
    for y in (1.06,4.146):
        block(north.detail,'Alu',slope,.246,w-.263,y-.043,y+.043,.093,.168)
    for i in (2,5,8):
        x=.12+i*(w-.24)/11
        block(north.detail,'Frame',slope,x-.794,x+.794,4.705,5.989,.073,.234)
        block(north.detail,'Pane2',slope,x-.695,x+.695,4.796,5.897,.232,.252)
    for a,b in ((0,RIDGE),(RIDGE,BACK)):
        for x in (.164,w-.131):
            block(north.detail,'Alu',slope,x-.035,x+.035,a,b,.022,.109)


def build(obj,component,h,batches):
    key=obj.name
    assert key in (HOUSE,SHOP)
    grade=Pavement(obj)
    for slot in list(batches):
        if slot[0]!=key:continue
        # The unobserved, hidden placeholder equipment on the old flat roof
        # would hang in mid-air. No surveyed plant exists on this greenhouse.
        if slot[1] in ('Facade','Entry','Trim','Glazing') or (key==HOUSE and slot[1] in ('Roof','Equipment')):
            del batches[slot]
    if key==HOUSE:
        assert abs(h-6.7)<.001 and obj['floors']==1
        v=[tuple(q.co) for q in obj.data.vertices]
        assert set(zip(GREEN,GREEN[1:]+GREEN[:1]))=={
            tuple(p.vertices[:2]) for p in obj.data.polygons if len(p.vertices)==4}
        for i,j in zip(GREEN,GREEN[1:]+GREEN[:1]):
            side=Face(obj,component,grade,v[i],v[j])
            side.greenhouse(i==3)
        greenhouse_roof(obj,component,side,v)
    else:
        assert abs(h-9.1)<.001 and obj['floors']==2
        # The existing pitched shell may have split some edges. Resolve its
        # original GIS corners by position rather than triangulation order.
        def vertex(x,y):
            a,b=x-obj.location.x,y-obj.location.y
            assert min(hypot(q.co.x-a,q.co.y-b) for q in obj.data.vertices if q.co.z<.01)<.002
            return a,b
        east=vertex(-648.341,414.745)
        outer=vertex(-645.009,423.072)
        entry=vertex(-645.548,427.382)
        corner=vertex(-644.764,430.272)
        right=vertex(-650.939,432.329)
        def wall(a,b):return Face(obj,component,grade,a,b)
        wall(corner,right).gable()
        wall(east,outer).restaurant()
        front=wall(entry,corner)
        front.doorway()
        front.awning(0,front.w)
        front.pane('Graphite',0,front.w,3.044,6.962,.075)
        # Set-back segment connecting the projecting entrance and main wing.
        link=wall(vertex(-646.528,423.709),vertex(-645.793,426.647))
        link.pane('Graphite',0,link.w,0,7.127,.068)
        link.window(.31,link.w-.215,4.367,6.641)
        link.awning(.032,link.w-.046)
        # Opposite and rear walls: continue the neutral brick facing only.
        for a,b in [((-650.939,432.329),(-652.017,429.586)),
                    ((-650.204,428.215),(-653.046,429.292)),
                    ((-653.046,429.292),(-653.928,426.256)),
                    ((-655.006,426.647),(-658.289,417.831)),
                    ((-658.289,417.831),(-648.341,414.745))]:
            face=wall(vertex(*a),vertex(*b))
            face.pane('Ivory',0,face.w,0,7.117,.042)
            face.box('Graphite',0,face.w,7.083,7.171,.02,.179)
    obj['front_grade_estimate']=True
