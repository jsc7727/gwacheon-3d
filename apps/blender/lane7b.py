"""Two four-storey homes over commercial fronts on Gwacheon-daero 7ba-gil.

Use GIS wall edges in counterclockwise order. Positive d is outwards.
Only measured wall runs, title heights and local grade anchors are retained
as dimensions. The detail heights are visual fits, not title data.
"""
from math import sin, cos, pi, hypot, ceil

from architecture import block
from frontage_grade import Pavement
from xiella import Wall


FOUR,TWELVE='B_13291','B_13511'
RINGS = {FOUR:(5,35,33,32,29,28,25,24,23,19,18,14,13,15,9,8,4,3),
         TWELVE:(19,18,15,14,11,10,5,7,4,3)}
TOP = {FOUR:16.01,TWELVE:17.29}


class Side(Wall):
    """Mitre bands at the real intersections of adjacent offset wall lines."""
    def __init__(self, a, b, parent, component, grade):
        super().__init__(a,b,parent.location,component,grade)
        self.glass=component('Glazing')

    def seam(self,other):
        # Half-angle tangent. Cramming an acute return into a narrow notch
        # would cross the adjoining face, so keep those seams square.
        if min(self.w,other.w)<.25:return 0.
        return (self.c*other.s-self.s*other.c)/(1+self.c*other.c+self.s*other.s)

    def strip(self,mat,b,t,d,e):
        verts=[self.point(x,-q,z) for z in (b,t) for x,q in (
                (-self.left*e,e),(self.w+self.right*e,e),
                (self.w+self.right*d,d),(-self.left*d,d))]
        self.trim(mat,verts,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(2,3,7,6)])

    def reveal(self,l,r,b,t,cols=2,rail=False,low=False,d=.112):
        # Dark reveals are stepped in front of the uncut municipal shell.
        self.pane('Obsidian',l,r,b,t,d-.042)
        for x in (l+.032,r-.032):
            self.box('Steel',x-.032,x+.032,b,t,.035,d+.043)
        for z in (b+.034,t-.034):
            self.box('Steel',l+.061,r-.061,z-.034,z+.034,.041,d+.044)
        self.box('Alu',l-.038,r+.038,b-.056,b-.012,.039,d+.087,True)
        for i in range(cols):
            p=l+.066+(r-l-.132)*i/cols
            q=l+.066+(r-l-.132)*(i+1)/cols
            self.pane('Pane3' if i==0 else 'Pane0',p,q,b+.067,t-.067,d)
            if i:self.box('Obsidian',p-.027,p+.027,b+.061,t-.061,d-.022,d+.037)
            if low and i==0:
                self.box('Steel',p,q,b+.439,b+.494,d-.016,d+.03)
        if rail:
            for z in (b+.123,b+.984):
                self.box('Graphite',l,r,z,z+.048,d+.105,d+.161,True)
            n=max(3,ceil((r-l)/.123))
            for j in range(n+1):
                x=l+.028+(r-l-.056)*j/n
                self.box('Steel',x-.011,x+.011,b+.121,b+1.023,d+.112,d+.145,True)
            for x in (l+.024,r-.024):
                self.box('Graphite',x-.021,x+.021,b+.968,b+1.031,d-.02,d+.155,True)

    def sheet_window(self,l,r,y,b,t,back=False):
        for mat,u,z,d in (('DarkBrick',0.,0.,.017),('Pane3',.066,.071,.024)):
            pts=[self.point(x,y+(d if back else -d),h)for x,h in
                 ((l+u,b+z),(r-u,b+z),(r-u,t-z),(l+u,t-z))]
            self.glass(mat,pts[::-1] if back else pts)

    def shop(self,n,door,top,mat='Obsidian',d=.115):
        w=self.w
        self.pane('Shade',0,w,0,top,.032)
        for i in range(n):
            l,r=i*w/n,(i+1)*w/n
            pts=[self.point(x,-d,z) for x in self.run(l+.025,r-.025)
                 for z in (self.floor(x,d)-.019,top-.023)]
            self.glass('Pane3' if i in door else 'Smoked',pts,
                       [(j,j+2,j+3,j+1) for j in range(0,len(pts)-2,2)])
            self.box(mat,l-.035,l+.035,0,top,d-.063,d+.074)
            if i in door:
                self.foot('Alu',l+.032,r-.032,.027,d-.017,d+.105,follow=True,accent=True)
                x=(r-.102) if i==min(door) else (l+.102)
                z=self.floor(x,d)
                self.box('Alu',x-.016,x+.016,z+.72,z+1.48,d+.071,d+.106,True)
                for h in (.82,1.38):
                    self.box('Steel',x-.015,x+.015,z+h,z+h+.027,d,d+.087,True)
            else:
                self.foot(mat,l+.03,r-.03,.116,d-.033,d+.047,follow=True)
        self.box(mat,w-.035,w+.035,0,top,d-.063,d+.074)
        self.strip(mat,top-.039,top+.039,.049,d+.08)

    def tile(self,h,mat='Ivory',groove=False):
        w=self.w
        self.pane(mat,0,w,0,h-.074,.028)
        if groove:
            n=ceil(w/.106)
            for i in range(n):
                x=(i+.46)*w/n
                self.pane('Concrete',x,x+.009,3.88,h-.075,.034)
        else:
            for i in range(1,round(h/.72)):
                z=h*i/round(h/.72)
                self.pane('Sand',0,w,z,z+.011,.036)
            n=max(1,round(w/1.28))
            for i in range(1,n):
                x=w*i/n
                self.pane('Sand',x-.005,x+.005,0,h-.075,.035)
        self.strip('Alu',h-.081,h-.009,.017,.134)


def returns(wall,h):
    """Sparse openings on unobserved surfaces, excluded from the photo claim."""
    w=wall.w
    if w<2.23:return
    n=max(1,round(w/3.91))
    for k in range(3):
        z=4.18+(k+.26)*(h-4.18)/3
        for i in range(n):
            x=(i+.5)*w/n
            half=min(.784,w/n*.268)
            wall.reveal(x-half,x+half,z,z+1.429)
    wall.foot('Concrete',.041,w-.041,.268,.041,.136,follow=True)


def _railing(o,b,t,depth):
    for z in (b,t):
        o.strip('Graphite',z,z+.043,depth,depth+.049)
    n=ceil(o.w/.123)
    for i in range(n):
        x=(i+.5)*o.w/n
        o.box('Steel',x-.011,x+.011,b,t,depth+.017,depth+.037,True)


def _brown_window(o,l,r,b,t,cols):
    o.box('DarkBrick',l-.041,r+.041,b-.063,t+.041,.043,.132,True)
    o.reveal(l,r,b,t,cols,d=.177)
    for x in (l+.046,r-.046):
        o.box('DarkBrick',x-.048,x+.048,b,t,.173,.254,True)


def _cafe(o):
    # South-facing shop. The two text groups leave the house silhouette
    # clear of the metal joints in the fascia.
    o.shop(10,(8,),3.03,'DarkBrick')
    o.text('CAFE','PearlWhite',1.445,3.467,.319,1.58,.423)
    o.text('DONGNAE','PearlWhite',4.478,3.467,.319,2.65,.423)
    o.detail('Frame',[o.point(x,-.318,z) for x,z in
        ((2.48,3.286),(2.916,3.286),(2.916,3.612),(2.701,3.771),(2.48,3.612))])
    o.pane('Graphite',2.612,2.741,3.282,3.503,.323)
    o.pane('Graphite',2.791,2.87,3.421,3.509,.323)
    o.box('Obsidian',1.621,3.48,2.362,2.827,.139,.239,True)
    o.text('TAKE OUT','Frame',2.548,2.609,.273,1.536,.287)
    o.box('DarkBrick',1.156,3.788,1.057,1.146,.137,.39,True)
    a,b=6.228,12.275
    # Wine-coloured fabric apron, stripe and the hinged support arms.
    o.detail('Crimson',[o.point(x,-q,z) for x,q,z in
              ((a,.913,2.871),(b,.913,2.871),(b,.231,3.457),(a,.231,3.457))])
    o.box('DarkBrick',a,b,2.503,2.888,.886,.909,True)
    o.pane('Crimson',a,b,2.548,2.877,.916)
    o.text('coffee','Ivory',11.399,2.701,.945,1.217,.283)
    for x in (a+.064,(a+b)/2,b-.064):
        o.box('Obsidian',x-.031,x+.031,2.825,2.877,.188,.89,True)
    x,y=8*o.w/10,9*o.w/10
    for v in (x,y):
        o.box('Yellow',v-.044,v+.044,0,2.49,.166,.231,True)
    o.box('Yellow',x,y,2.395,2.49,.164,.236,True)
    o.foot('Yellow',x,y,.072,.178,.225,follow=True,accent=True)
    for i in range(ceil(o.w/.094)):
        x=(i+.49)*.094
        if x<o.w:o.pane('Sand',x-.013,x+.013,3.915,7.476,.055)
    for z in (4.818,8.55):
        for a,b in ((.397,3.511),(9.316,12.163)):
            _brown_window(o,a,b,z,z+1.984,3)
        for a,b in ((4.465,5.526),(6.981,8.048)):
            o.box('Brick',a-.063,b+.063,z-.347,z+.578,.049,.167,True)
            _brown_window(o,a,b,z+.597,z+1.984,1)
    _brown_window(o,.316,5.462,12.378,14.047,4)
    _brown_window(o,6.809,12.21,12.378,14.047,4)
    o.box('Brick',9.023,10.117,12.417,14.008,.203,.261,True)


# Yoon Joonhwan's completion photographs show the long rear terrace,
# standing seams, a roof light, a projecting dormer and a curved west wall.
# The section below is a fit to these features. Heights are not dimensions
# read from the municipal register except for the highest point.
DECK, EAVE, PEAK = 11.13, 14.27, TOP[FOUR]
RIDGE, BACK = 3.74, 7.13


def layers_cap(obj,walls,component,batches):
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    mesh=obj.data
    face=walls[19]
    def y(p):
        return (p[1]+obj.location.y-face.y)*face.c-(p[0]+obj.location.x-face.x)*face.s
    def z(v):
        if v<RIDGE:return EAVE+(PEAK-EAVE)*max(0,v)/RIDGE
        if v<BACK:return PEAK-(PEAK-DECK)*(v-RIDGE)/(BACK-RIDGE)
        return DECK
    # Split the upper boundary only. Bottom edges and all caps projected
    # onto the ground keep the original cadastral notches and eight chords.
    ids=RINGS[FOUR]
    pts=[tuple(mesh.vertices[i].co) for i in ids]
    faces=[tuple(ids.index(i) for i in f.vertices) for f in mesh.polygons if all(i in ids for i in f.vertices)]
    n=len(ids)
    pts.extend((x,v,z(y((x,v)))) for x,v,_ in pts[:n])
    ring=[]
    for i in range(n):
        j=(i+1)%n
        a,b=pts[i],pts[j]
        ring.append(n+i)
        left,right=y(a),y(b)
        extra=[]
        for station in ((RIDGE,BACK) if left<right else (BACK,RIDGE)):
            if min(left,right)<station<max(left,right):
                u=(station-left)/(right-left)
                extra.append(len(pts))
                pts.append((a[0]+u*(b[0]-a[0]),a[1]+u*(b[1]-a[1]),z(station)))
        ring.extend(extra)
        faces.append((i,j,j+n,*reversed(extra),i+n))
    for k in list(batches):
        if k[:2]==(FOUR,'Roof'):del batches[k]
    roof=component('Roof')
    for a,b,m in ((-.01,RIDGE,'Roof2'),(RIDGE,BACK,'Roof2'),(BACK,10.,'Paving')):
        cap=[i for i in ring if a-.0001<=y(pts[i])<=b+.0001]
        xy=[Vector((*pts[i][:2],0.)) for i in cap]
        polygons=[]
        for i,j,k in tessellate_polygon([xy]):
            if (xy[j]-xy[i]).cross(xy[k]-xy[i]).z<0:j,k=k,j
            faces.append((cap[i],cap[j],cap[k]))
            polygons.append((i,j,k))
        roof(m,[(pts[i][0]+obj.location.x,pts[i][1]+obj.location.y,pts[i][2]+.019) for i in cap],polygons)
    mesh.clear_geometry()
    mesh.from_pydata(pts,[],faces)
    mesh.update()
    def surface(x,v,h):return face.point(x,v,z(v)+h)
    for i in range(34):
        x=.178+.365*i
        if not 3.24<x<6.82 and x<8.53:
            block(face.detail,'Zinc',surface,x,x+.025,.08,RIDGE,.017,.058)
        if not 1.1<x<7.87:
            block(face.detail,'Zinc',surface,x,x+.025,RIDGE,BACK,.017,.058)
    block(face.detail,'Graphite',surface,.015,.89,1.51,2.68,.021,.101)
    block(face.detail,'Pane3',surface,.065,.84,1.572,2.62,.103,.134)
    # The rear faces the open stair and two inset roof gardens.
    for l,r,d,t in ((3.24,6.82,1.02,15.887),(8.56,12.51,.028,15.984)):
        block(face.trim,'PearlWhite',face.point,l,r,d,RIDGE,EAVE-.01,t)
        block(face.detail,'Zinc',face.point,l-.031,r+.031,d-.033,RIDGE,t-.057,t)
        face.sheet_window(l+.31,r-.31,d,14.637,15.469)
    for lo,hi in ((-3.48,5.364),(7.968,12.435)):
        for lift in (.083,1.056):
            block(face.trim,'Graphite',face.point,lo,hi,9.235,9.272,DECK+lift,DECK+lift+.039)
        columns=ceil((hi-lo)/.152)
        for i in range(columns+1):
            x=lo+i*(hi-lo)/columns
            block(face.trim,'Steel',face.point,x-.012,x+.012,9.24,9.267,DECK+.027,DECK+1.077)
        for x in (lo,hi):
            block(face.trim,'Graphite',face.point,x-.037,x+.037,7.102,9.254,DECK+1.043,DECK+1.092)
    for l,r in ((-3.45,-.22),(8.23,12.334)):
        block(face.detail,'Concrete',face.point,l,r,7.5,8.636,DECK+.02,DECK+.32)
        block(face.detail,'Earth',face.point,l+.097,r-.097,7.571,8.544,DECK+.318,DECK+.337)
    for l,r in ((-.084,3.034),(5.62,7.724),(9.227,11.481)):
        block(face.trim,'Building',face.point,l,r,5.06,7.142,DECK,14.296)
        face.sheet_window(l+.157,r-.157,7.143,11.39,13.42,True)


def rear(o):
    # Looking south from the back lot, the cafe return is on the left.
    o.strip('Graphite',3.03,3.892,.039,.207)
    o.shop(3,(),3.03,'DarkBrick')
    _brown_window(o,1.274,2.632,4.035,6.483,1)
    o.box('Brick',1.264,2.65,4.02,5.183,.213,.245)
    _brown_window(o,1.121,2.511,8.63,9.661,1)
    o.box('Graphite',.117,o.w-.109,2.93,3.014,.185,.616,True)


def four(walls):
    """813-6. Keep all eight successive chords of the mapped corner."""
    for k,o in walls.items():
        o.tile(EAVE if k in (19,35,33,32,29,28,25,24,23) else DECK,'PearlWhite')
        if k==14:
            rear(o)
            continue
        if k==4:
            o.pane('Shade',0,o.w,0,3.055,.078)
            o.strip('Graphite',3.031,3.891,.034,.231)
            _brown_window(o,1.907,3.202,4.095,6.61,2)
            _brown_window(o,.61,3.25,8.685,9.684,3)
            continue
        if k in (13,15,9,8):
            o.pane('Brick',0,o.w,0,DECK-.14,.053)
            if k==15:
                for x in (.686,1.753):
                    bottom=max(o.floor(x+d,.361)for d in (-.45,.45))+.146
                    for u in (x-.35,x+.35):
                        o.foot('Steel',u-.045,u+.045,bottom+.056,.207,.457,accent=True)
                    o.box('Concrete',x-.482,x+.482,bottom,bottom+1.142,.083,.487,True)
                    for j in range(2):
                        z=bottom+.31+j*.523
                        o.detail('Shade',[o.point(x+.23*cos(i*pi/12),-.493,z+.23*sin(i*pi/12))
                                           for i in range(24)],[(0,i,i+1) for i in range(1,23)])
                        for i in range(-4,5):
                            y=z+i*.044
                            o.pane('Zinc',x-.224,x+.224,y-.006,y+.006,.501)
                for z in (3.811,7.343):
                    o.reveal(.062,o.w-.062,z,z+2.217,1)
            continue
        if k not in (3,5,35,33,32,29,28,25,24,23,19):
            returns(o,DECK)
            continue
        o.strip('Graphite',3.031,3.841,.031,.237)
        o.strip('Obsidian',3.002,3.083,.063,.291)
        o.strip('Steel',3.829,3.894,.077,.26)
        if k in (35,33,32,29,28,25,24,23):
            o.pane('Shade',0,o.w,0,3.03,.077)
            # The municipal volume stays closed. Shadow, reveal depth and
            # curved rail represent the recessed balcony in elevation.
            o.strip('Shade',4.064,7.337,.041,.098)
            o.pane('Pane3',.025,o.w-.025,4.177,6.998,.104)
            o.strip('Frame',3.895,4.121,.047,.371)
            _railing(o,4.122,5.061,.289)
            if k in (32,29,28,25):
                o.strip('Pane0',8.622,10.584,.048,.117)
                for z in (8.53,10.581):o.strip('DarkBrick',z,z+.097,.042,.174)
    _cafe(walls[19])
    for k in (3,5):
        o=walls[k]
        # The back of the piloti is occluded. No navigable room is inferred.
        o.pane('Shade',0,o.w,0,3.03,.079)
        o.box('Concrete',0,.373,0,3.036,.061,.318)
        o.pane('Obsidian',.381,o.w,.101,2.937,.091)
        for z in (4.91,8.642):
            _brown_window(o,.349,o.w-.301,z,z+1.83,2 if k==3 else 1)
        if k==3:_railing(o,DECK+.034,DECK+1.042,.181)


def twelve(walls):
    """813. The chamfer is one 4.8 m plane between the two street walls."""
    for k,o in walls.items():
        o.tile(TOP[TWELVE],'Frame',True)
        if k not in (4,3,19):
            returns(o,TOP[TWELVE])
            continue
        o.strip('Obsidian',3.218,3.789,.031,.196)
        o.strip('Frame',3.777,3.899,.04,.214)
    west,corner,north=walls[19],walls[3],walls[4]
    west.shop(3,(1,),3.225)
    corner.shop(4,(2,),3.225)
    north.pane('PearlWhite',0,north.w,0,3.424,.094)
    for o in (west,corner):
        for x in (.015,o.w-.368):
            o.box('Frame',x,x+.353,0,3.284,.102,.342,True)
    for z in (5.071,8.963,12.855):
        long=z>12
        west.reveal(.046,3.14 if long else 1.473,z,z+2.113,2 if long else 1)
        west.reveal(3.38,6.147,z+.515,z+2.077,3)
        corner.reveal(.035,4.745,z,z+2.113,3 if long else 2)
        corner.box('Obsidian',.671,.742,z+.019,z+2.106,.079,.182,True)
        corner.box('Steel',.075,.715,z+.421,z+.488,.07,.174,True)
        north.reveal(4.473,5.719,z+.617,z+1.896,1)
        north.reveal(6.313 if long else 8.173,north.w-.038,z,z+2.113,3 if long else 2)
        for o,x in ((north,north.w-.062),(corner,0),(corner,corner.w-.062),(west,0)):
            o.box('Obsidian',x,x+.062,z-.024,z+2.138,.041,.196,True)


def build(obj,component,h,batches):
    key=obj.name
    assert key in RINGS and obj['floors']==4 and abs(h-TOP[key])<.001
    grade=Pavement(obj)
    ring=RINGS[key]
    pairs=list(zip(ring,ring[1:]+ring[:1]))
    mesh=obj.data
    assert set(pairs)=={tuple(p.vertices[:2]) for p in mesh.polygons if len(p.vertices)==4}
    v=[q.co for q in mesh.vertices]
    walls={a:Side(v[a],v[b],obj,component,grade) for a,b in pairs}
    for a,b in pairs:
        walls[a].right=walls[b].left=walls[a].seam(walls[b])
    for slot in list(batches):
        if slot[0]==key and slot[1] in ('Facade','Trim','Glazing','Entry'):
            del batches[slot]
    if key==FOUR:layers_cap(obj,walls,component,batches)
    (four if key==FOUR else twelve)(walls)
    obj['front_grade_estimate']=True
