"""Gwacheon Prugio Bellarte, five surveyed volumes and their street finishes.

The geometry follows municipal wall order. The published stack schedule,
photo references and estimates are separated in bellarte-review.json.
"""
from math import cos, sin, pi
from lecento import Wall as ApartmentWall


KEYS = tuple(f'B_{i}' for i in range(11452,11457))
HEIGHTS = (78.30,84.00,84.00,61.20,55.50)
# Unit line order in the sales schedule. Both limits are inclusive.
STACKS = {
    601: ((1,26),(1,26),(1,27),(1,27)),
    602: ((2,29),(2,29),(2,29),(2,29)),
    603: ((3,29),(1,29),(1,29),(1,24),(1,24)),
    604: ((1,20),(1,21),(3,21),(1,19),(1,19)),
    605: ((3,19),(1,19),(1,19)),
}
LEVELS = {
    KEYS[0]: (75.45,78.30),
    KEYS[2]: (69.75,84.00),
    KEYS[3]: (55.50,58.35,61.20),
}
# XY endpoints on the municipal outline, relative to the body's origin.
# The first cut is the projection of corner 30 onto the 36.7 m long wall.
SEAMS = {
    KEYS[0]: (((-5.859517,-3.490049),(.913,4.653)),),
    KEYS[2]: (((-8.662,-4.015),(-3.047,4.763)),),
    KEYS[3]: (((-7.806,-3.358),(-1.252,4.997)),),
}


# The return on 604 folds back over the split line. Use the actual 11-point
# enclosure so the line cannot cut a second piece out of the front wing.
RETURN_604=((16.583,-10.611),(18.112,-8.802),(20.004,-10.402),(27.052,-2.066),
            (27.199,-2.19),(30.063,1.198),(22.046,7.976),(18.933,4.294),
            (19.205,4.064),(15.278,-.58),(14.694,-.086))


def level_at(key,x,y):
    """Bearing height of each roof zone. Accept scalars and NumPy arrays."""
    def west(i):
        (a,b),(c,d)=SEAMS[key][i]
        return (c-a)*(y-b) > (d-b)*(x-a)
    if key==KEYS[0]:return 75.45+2.85*west(0)
    if key==KEYS[2]:return 84.00-14.25*west(0)
    if key==KEYS[3]:
        inside=False
        for (a,b),(c,d) in zip(RETURN_604,RETURN_604[1:]+RETURN_604[:1]):
            if b!=d:
                inside=inside ^ (((b>y)!=(d>y)) & (x<a+(y-b)*(c-a)/(d-b)))
        return 61.2-5.70*west(0)-2.85*inside
    return HEIGHTS[KEYS.index(key)]+0*x


def stepped(obj,component,base,points):
    """Add only high-level vertices. All original ground edges remain whole."""
    import bmesh
    k=obj.name
    mesh=obj.data
    heights=LEVELS[k]
    first=list(range(len(points)))
    if k==KEYS[0]:
        points.append(SEAMS[k][0][0])
        high=[*range(11),38,*range(30,38)]
        stages=[(first,[38,*range(11,31)]),(high,high)]
    elif k==KEYS[2]:
        high=list(range(4,32))
        stages=[(first,[*range(31,46),*range(5)]),(high,high)]
    else:
        assert all(abs(x-u)+abs(y-v)<.002 for (x,y),(u,v) in zip(RETURN_604,points[13:24]))
        middle=list(range(4,32))
        high=[*range(4,14),*range(23,32)]
        stages=[(first,[*range(31,42),*range(5)]),(middle,list(range(13,24))),(high,high)]
    verts,faces,ids=[],[],{}
    def vertex(i,z):
        if (i,z) not in ids:
            ids[i,z]=len(verts)
            verts.append((*points[i],z))
        return ids[i,z]
    for poly in mesh.polygons:
        if poly.normal.z<-.999:
            faces.append([vertex(base.index(i),0.) for i in poly.vertices])
    for idx,(ring,roof) in enumerate(stages):
        z=heights[idx-1] if idx else 0.
        t=heights[idx]
        for i,j in zip(ring,ring[1:]+ring[:1]):
            face=[vertex(i,z),vertex(j,z),vertex(j,t)]
            if k==KEYS[0] and idx==0 and i==10:face.append(vertex(38,t))
            faces.append([*face,vertex(i,t)])
        faces.append([vertex(i,t) for i in roof])
    mesh.clear_geometry()
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4])
    assert all(e.is_contiguous and e.is_manifold for e in bm.edges),k
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    add=component('Roof')
    for f in mesh.polygons:
        if f.normal.z>.999:
            add('Roof2',[(p.x+obj.location.x,p.y+obj.location.y,p.z+.014)
                         for p in (mesh.vertices[j].co for j in f.vertices)])


# Front modules in increasing edge order. Vertical dark strips use C for
# a paired core and G for full-width glazing. A return can span two edges.
FRONT={
    601:{6:'VB',8:'LSS|G|SBL',10:'B',110:'SSV|C|SSLBV'},
    602:{1:'BBLSS|C|SBLBB',2:'B',4:'LSB|G|SSL',6:'BV'},
    603:{45:'VB',1:'LSS|G|SBL',3:'B',4:'B',6:'BLB|C|SSL',8:'BV',13:'BBL|G|SSL'},
    604:{41:'VB',1:'LSS|G|SBL',3:'B',4:'B',6:'BLB|C|SSL',8:'BV',15:'BLS',17:'BV'},
    605:{12:'VBLSS',13:'G|LB',15:'BV',22:'BSLBV'},
}
ENDS={601:(5,11),602:(0,7),603:(9,16,44),604:(9,18,40),605:(0,11,16)}
CORES={601:(20,36),602:(14,30),603:(25,37),604:(25,35),605:(6,)}
# Only lettering legible in the reference photographs is drawn.
NUMBERS={(601,5):('low',),(601,11):('low','high'),(602,0):('low',),
         (605,11):('low',),(605,16):('high',)}
LOGOS={(602,7),(603,44),(605,11)}
SIGNS={601:'601 · 1 · 2',602:'602 · PRUGIO',603:'PRUGIO',605:'605 · PRUGIO'}
# Stack breaks at floor numbers counting from the entrance level.
BANDS={19:(7,12),20:(7,13),21:(8,14),24:(9,16),26:(10,18),27:(10,18),29:(10,17,23)}
# Rose cells identified in the south-west and internal courtyard photographs.
# (tower, wall, opening group): (first storey, last storey, open crown)
ROSE={
    (601,6,0):(19,27,False),(601,8,0):(19,27,True),(601,110,2):(11,17,False),
    (602,4,2):(24,29,True),(602,6,0):(24,29,False),
    (603,45,0):(10,15,False),(603,1,0):(10,15,False),
    (604,41,0):(9,14,False),(604,1,0):(9,14,False),
    (605,12,0):(13,19,True),(605,22,0):(8,12,False),
}
# Visible ground passages below the stacks with no dwelling at that level.
PILOTIS={(602,1):(0,1),(602,4):(2,1),(603,13):(2,2),
         (604,6):(0,2),(605,22):(0,2)}


class Wall(ApartmentWall):
    def _dark_strip(self,a,b,kind):
        w=b-a
        self.face('Steel',a,b,9.05,self.h-.15,.067)
        for u in (a,b):
            self.box('Graphite',u-.065,u+.065,.25,self.h-.095,.04,.204)
        for j in range(self.rows):
            z=.47+2.85*j
            if kind=='G':
                self.window((a+b)*.5,w-.32,z,'L',j<3)
            else:
                for p in (.255,.745):
                    self.window(a+p*w,min(.34*w,1.28),z,'S',j<3)
            self.face('Zinc',a,b,z+.086,z+.13,.115,True)

    def screen(self,a,b):
        # A short three-bay projection above the deck. The supports sit on
        # the wall line and the openings remain clear through the frame.
        h=self.h
        for j in range(4):
            u=a+.24+j*(b-a-.48)/3
            self.box('Frame',u-.235,u+.235,h-.12,h+2.40,-.31,.24)
        self.box('Frame',a,b,h+2.40,h+2.74,-.32,.25)
        for rise in (.24,1.13):
            self.sill('Steel',a,b,h+rise,h+rise+.061,-.2,-.03)
        count=max(8,round((b-a)/.195))
        for j in range(1,count):
            u=a+j*(b-a)/count
            self.face('Steel',u-.015,u+.015,h+.23,h+1.15,-.07,True)

    def _panel(self,start,end,pattern,group):
        if pattern in ('G','C'):
            self._dark_strip(start,end,pattern)
            return
        top=self.h
        n=self.rows
        width=end-start
        palette=(self.unit,self.i,group)
        self.face('PearlWhite',start,end,9.055,top-.18,.047)
        bands=BANDS[n]
        for j in bands:
            bottom=.47+(j-1)*2.85
            self.face('Graphite',start,end,bottom,bottom+2.85,.058)
        if palette in ROSE:
            first,last,crown=ROSE[palette]
            z=(first-1)*2.85+.48
            t=last*2.85+.45
            self.face('DesianRose',start,end,z,t,.069)
            # The rose panels sit inside a substantial projecting pale return.
            self.box('Frame',start,start+.205,z,t,.032,.338)
            self.box('Frame',end-.205,end,z,t,.032,.338)
            for rise in (z,t-.186):
                self.box('Frame',start+.205,end-.205,rise,rise+.186,.032,.338)
            if crown:self.screen(start,end)
        # On the lower white blocks the narrow horizontal metal panels
        # between adjoining bedroom windows make long rows of shadow.
        if width>7:
            for j in range(3,bands[0]-1):
                z=.47+j*2.85
                self.face('Concrete',start+.17,end-.17,z+.58,z+2.39,.053)
        # A fine vertical joint runs the full height of each column of
        # metallic panels. Keep the tint of the gasket off the glass.
        for edge in (start+.108,end-.108):
            self.face('Alu',edge-.011,edge+.011,9.09,top-.18,.079,True)
        # Fitted window modules, local to this actual wall.
        weights=[dict(B=2.58,L=4.03,V=1.36,S=2.53,G=3.04)[kind] for kind in pattern]
        spans=[v*width/sum(weights) for v in weights]
        slots=[]
        a=start
        for mode,size in zip(pattern,spans):
            slots.append((a+size*.5,size,mode))
            a+=size
            if a<end-.04:
                self.face('Alu',a-.016,a+.016,9.07,top-.18,.071,True)
        passage,skip=PILOTIS.get((self.unit,self.i),(-1,0))
        if passage!=group:skip=0
        if skip:self.arcade(start,end,skip)
        for j in range(skip,n):
            z=.47+j*2.85
            for x,size,mode in slots:
                factor=.86 if mode in ('L','G') else .69 if mode=='B' else .56
                self.window(x,min(size-.29,size*factor),z,'L' if mode=='G' else mode,j<3)
            if width>5.:
                self.face('Alu',start,end,z+.2,z+.217,.077,True)
                if j>2:
                    self.face('Alu',start,end,z+.34,z+.363,.078,True)
            # Shallow shades and hinge-side mullions on the lower rows.
            if j<7:
                for x,size,mode in slots:
                    if mode not in ('B','S'):continue
                    span=size*(.345 if mode=='B' else .28)
                    self.sill('Zinc',x-span-.06,x+span+.06,z+2.434,z+2.48,.117,.227)
                    self.face('Steel',x-.031,x+.031,z+(1.08 if mode=='S' else .57),z+2.42,.136,True)

    def frontage(self,recipe):
        groups=recipe.split('|')
        widths=[sum(dict(S=2.63,L=4.05,B=2.90,C=4.34,G=3.5,V=1.54)[s] for s in g) for g in groups]
        start=0.
        for i,(group,width) in enumerate(zip(groups,widths)):
            end=start+self.w*width/sum(widths)
            self._panel(start,end,group,i)
            start=end

    def gable(self):
        from fieldwork import lettering
        w,h=self.w,self.h
        pos=self.unit,self.i
        flip=pos in ((601,5),(602,0),(603,44),(604,40),(605,11))
        a,b=(w*.22,w) if flip else (0,w*.80)
        if pos==(605,16):
            a,b=.05,w-.05
            for j in range(self.rows):
                z=.47+j*2.85
                self.window(.33*w,1.05,z,'S',j<3)
        self.face('Building',a,b,9.05,h,.048)
        for j in BANDS[self.rows]:
            z=.47+(j-1)*2.85
            self.face('Graphite',a,b,z,z+2.85,.053)
        for j in range(13,4*self.rows+1):
            z=.47+j*.7125
            self.face('Alu',a,b,z,z+.016,.069,True)
        for x in (a,b):
            self.box('Alu',x-.044,x+.044,9.04,h,.033,.158)
        cx=(a+b)*.5
        for tier in NUMBERS.get(pos,()):
            z=12.8 if tier=='low' else h-6.8
            lettering(self.sign,self.frame,str(self.unit),'Steel',cx if pos!=(605,16) else .69*w,z,.174,2.75,1.23)
        if pos in LOGOS:
            def turned(x,y,z):
                return self.frame(cx+z,y,h-7.9-x)
            lettering(self.sign,turned,'PRUGIO','Graphite',0,0,.196,11.35,1.77)
            # Offset oval on the panel below the wordmark. This is a
            # geometric approximation, not a reproduction of the artwork.
            for i in range(28):
                def p(j,r):
                    t=j*pi/14
                    return self.frame(cx+r*(.87*cos(t)+.32*sin(t)),-.185,h-15.73+r*1.11*sin(t))
                self.sign('Steel',[p(i,.78),p(i,1.),p(i+1,1.),p(i+1,.78)])
            if self.unit!=603:self.screen(a+.14,b-.14)

    def portal(self):
        # The 601 court-side door has paired bronze glazed leaves, a dark
        # blade canopy, a ribbed high transom and four shallow steps.
        from fieldwork import lettering
        w=self.w
        cx=w*.5
        half=min(2.37,w*.465)
        a,b=cx-half,cx+half
        self.face('Shade',a,b,.01,6.11,.207)
        self.face('Smoked',a+.28,b-.28,3.93,5.66,.232)
        self.face('Pearl',a+.54,b-.54,.61,3.76,.217)
        for i in range(1,14):
            x=a+.28+i*(2*half-.56)/14
            self.box('Alu',x-.019,x+.019,3.95,5.72,.235,.288)
        for left,right in ((a,a+.45),(b-.45,b)):
            self.box('Concrete',left,right,.012,6.02,.08,.527)
            for j in range(1,9):
                self.face('Alu',left,right,j*.673,j*.673+.017,.542,True)
        self.box('Concrete',a,b,5.68,6.11,.08,.524)
        self.box('Graphite',a+.38,b-.38,3.81,3.96,.132,1.012)
        self.box('Steel',a+.39,b-.39,3.96,4.01,.15,.991)
        for sign in (-1,1):
            x=cx+.21*sign
            self.box('Brass',x-.014,x+.014,1.18,2.03,.28,.336)
            self.box('Light',x-.14,x+.14,3.79,3.819,.40,.74)
        for c in (a+.48,b-.48):
            for d in (.38,1.034):
                self.box('Steel',c-.024,c+.024,.024,1.236,d-.028,d+.028)
            self.box('Steel',c-.026,c+.026,1.204,1.259,.34,1.067)
        for j in range(20):
            u=cx+(j-9.5)*(b-a-.98)/20
            self.face('Alu',u-.021,u+.021,1.43,1.469,.275,True)
        for z in (.6,2.81,3.40,3.71):
            self.box('Brass',a+.52,b-.52,z,z+.057,.22,.28)
        for j in range(5):
            x=a+.54+j*(half-.54)*.5
            self.box('Brass',x-.026,x+.026,.6,3.76,.22,.281)
        for j in range(4):
            self.box('Concrete',a+.45,b-.45,.025,.143*(4-j),.27+j*.213,.48+j*.213)
        if (self.unit,self.i)==(601,20):
            for dx,label,size in ((-1.13,'1',.22),(0.,'601',.38),(1.13,'2',.22)):
                lettering(self.sign,self.frame,label,'Frame',cx+dx,4.009+size*.5,.957,1.1,size)

    def inner(self,core):
        w=self.w
        if core:
            self.face('Alu',.06,w-.06,.13,self.h-.19,.05)
            for side in (0.,w-.175):
                self.box('Frame',side,side+.175,.23,self.h-.19,.08,.288)
            if w>2.5:self.portal()
            if self.unit==602:
                # Recessed glazing in the projecting stair towers. Three
                # unequal depths model the observed paired white and grey piers.
                for x,depth,mat in ((.22,.311,'Frame'),(.36,.225,'Alu'),(w-.39,.237,'Zinc')):
                    self.box(mat,x-.052,x+.052,6.11,self.h-.18,.06,depth)
            for j in range(2 if w>2.5 else 0,self.rows):
                z=.47+j*2.85
                if w>4.:
                    for x in (.325*w,.675*w):self.window(x,1.03,z,'R',j<4)
                else:self.window(w*.5,1.02,z,'R',j<4)
                self.face('Concrete',.14,w-.14,z+.46,z+.48,.066)
            return
        self.rear(False)
        if self.unit==602 and self.i in (12,18,28,33):
            self.box('Frame',w-.22,w-.07,9.02,self.h-.16,.036,.248)
            for j in range(3,self.rows):
                z=.47+j*2.85
                self.face('Concrete',.12,w-.22,z+.23,z+.32,.071,True)
        # Recesses at a staggered rear wall often have full-height
        # aluminium fins and individual ventilation covers.
        if 3.9<w<8.5:
            self.box('Zinc',.035,.109,.11,self.h-.21,.027,.18)
            self.face('Concrete',w-.17,w-.05,9.06,self.h-.23,.067)


def build(obj,component,h,batches):
    k=obj.name
    idx=KEYS.index(k)
    unit=601+idx
    rows=max(last for _,last in STACKS[unit])
    assert rows==obj['floors'] and abs(h-HEIGHTS[idx])<.001
    mesh=obj.data
    base=[f.vertices[0] for f in mesh.polygons if len(f.vertices)==4 and abs(f.normal.z)<.01]
    points=[tuple(mesh.vertices[i].co[:2]) for i in base]
    assert len(base)==(38,39,46,42,23)[idx]
    assert all(abs(mesh.vertices[i].co.z)<.001 for i in base)
    for key in tuple(batches):
        if key[0]!=k or key[1]=='RoofStudy':continue
        if key[1]!='Roof' or k in LEVELS:del batches[key]
    if k in LEVELS:stepped(obj,component,base,points)
    def wall(i,a,b,n):
        side=Wall(unit,i,points[a],points[b],obj.location,component,n)
        if side.w<.28:return
        front=i in FRONT[unit]
        end=i in ENDS[unit]
        side.base(front or end)
        if front:side.frontage(FRONT[unit][i])
        elif end:side.gable()
        else:side.inner(i in CORES[unit])
    for i in range(len(base)):
        j=(i+1)%len(base)
        if unit==601 and i==10:
            wall(10,i,38,27)
            wall(110,38,j,26)
            continue
        n=rows
        if unit==601 and 11<=i<30:n=26
        if unit in (603,604) and not 4<=i<31:n=24 if unit==603 else 19
        if unit==604 and 13<=i<23:n=20
        wall(i,i,j,n)
    if unit==601:Wall(unit,150,points[38],points[30],obj.location,component,27).step_return(75.45)
    if unit==603:Wall(unit,150,points[31],points[4],obj.location,component,29).step_return(69.75)
    if unit==604:
        Wall(unit,150,points[31],points[4],obj.location,component,21).step_return(55.5)
        Wall(unit,151,points[13],points[23],obj.location,component,21).step_return(58.35)
    obj['profile']='bellarte'
    obj['observed_sign']=SIGNS.get(unit,'')
    obj['residential_stacks']=len(STACKS[unit])
    obj['residential_units']=sum(last-first+1 for first,last in STACKS[unit])
    obj['roof_approximate']=True
    if k in LEVELS:obj['stack_roof_levels_m']=list(LEVELS[k])
