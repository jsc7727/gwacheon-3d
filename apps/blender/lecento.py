"""Gwacheon Le Cento Desian, 501–506. Dimensions in local metres.

Six individual layouts follow municipal wall order. Floor schedules and the
limits of the photographic study are in packages/gis/lecento-review.json.
"""
from math import hypot
from random import Random

from architecture import block


KEYS = tuple(f'B_1169{i}' for i in range(1,7))
FLOORS = (23,28,27,26,23,28)
HEIGHTS = (66.9,81.15,78.3,75.45,66.9,81.15)
LEVELS = {'B_11696': (61.2,66.9,81.15)}
# Unit stacks in the sales diagram, first and last occupied floor inclusive.
STACKS = {
    501: ((1,23),(1,23),(1,23),(1,23),(3,23)),
    502: ((3,28),(3,28),(1,28)),
    503: ((3,27),(3,27),(1,27)),
    504: ((2,26),(1,26),(1,26),(1,26)),
    505: ((3,23),(1,23),(1,23),(1,23)),
    506: ((3,21),(1,23),(1,23),(1,28),(1,28)),
}
SIGNS = {501:'501',502:'502',505:'DESIAN · 505',506:'506'}
# Measured 506 wall anchors 12 and 20 separate the short NE wing.
# The split in the long south-west row is estimated between lines 3 and 4.
CUT = -7.0
COS = .8660254037844386


def level_at(key,x,y):
    """Support height above the common foundation, scalar or NumPy XY."""
    if key!='B_11696':
        return HEIGHTS[KEYS.index(key)]+0*x
    low,mid,high = LEVELS[key]
    first = (y+7.833)*11.051+(x-23.864)*7.941>0
    west = COS*x-.5*y<CUT
    return mid+(high-mid)*west-(mid-low)*first


def _shell(obj,component,base,outline):
    """Split the roof and upper walls, preserving all 34 foundation edges."""
    import bmesh
    mesh = obj.data
    points = list(outline)
    levels = LEVELS[obj.name]
    for i in (2,25):
        a,b = points[i],points[i+1]
        u,v = (COS*x-.5*y for x,y in (a,b))
        t = (CUT-u)/(v-u)
        assert 0<t<1
        points.append(tuple(x+t*(y-x) for x,y in zip(a,b)))
    assert len(points)==36 and abs(points[12][0]-23.864)<.002
    loops = (list(range(12,21)),[34,*range(3,13),*range(20,26),35],
             [0,1,2,34,35,*range(26,34)])
    perimeters = (list(range(34)),[*range(13),*range(20,34)],loops[2])
    verts,faces,index = [],[],{}
    def node(i,h):
        if (i,h) not in index:
            index[i,h] = len(verts)
            verts.append((*points[i],h))
        return index[i,h]
    for poly in mesh.polygons:
        if poly.normal.z<-.99:
            faces.append([node(base.index(i),0.) for i in poly.vertices])
    for floor,(loop,perimeter,top) in enumerate(zip(loops,perimeters,levels)):
        bottom = levels[floor-1] if floor else 0.
        for i,j in zip(perimeter,perimeter[1:]+perimeter[:1]):
            face = [node(i,bottom),node(j,bottom),node(j,top)]
            if floor==1 and i in (2,25):
                face.append(node(34 if i==2 else 35,top))
            face.append(node(i,top))
            faces.append(face)
        faces.append([node(i,top) for i in loop])
    mesh.clear_geometry()
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4])
    assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    roof=component('Roof')
    for poly in mesh.polygons:
        if poly.normal.z>.99:
            roof('Roof2',[(obj.location.x+v.x,obj.location.y+v.y,v.z+.014)
                          for v in (mesh.vertices[i].co for i in poly.vertices)])
    return points


# Front edges are split at the real cadastral jogs, including the 61.86 m
# wall on 506. Each tuple describes openings in one section, left to right.
# L = living-room glazing, B = bedroom, S = smaller sash, V = condenser screen.
FRONTS = {
    501:{2:'B',5:'LBLBSBL',7:'BS',10:'LSBBLSB',12:'B',40:'VB',42:'BLB'},
    502:{0:'SBLBBLSB',18:'BBLSB',20:'S',25:'BLB'},
    503:{0:'SBLBBLSB',18:'BBLSB',20:'S',25:'BLB'},
    504:{2:'BBLSB',29:'VB',31:'SLBBLS',33:'BBL',36:'S',38:'B'},
    505:{2:'BBLSB',29:'VB',31:'SLBBLS',33:'BBL',36:'S',38:'B'},
    506:{2:'SBLBBLSB',4:'B',12:'BLBSB'},
}
GABLES = {501:{1,13,39},502:{4,17},503:{4,17},
          504:{6,28,39},505:{6,28,39},506:{1,5,13}}
CORES = {501:{20,33},502:{11},503:{11},504:{12,26},505:{12,26},506:{20,29}}
# Large raised pale rectangles frame groups of painted wall panels. Each
# interval is a run of floors between the darker cross-bands, counted upwards.
PANEL_GROUPS = {
    21:((4,7),(9,14),(16,21)),23:((4,8),(10,15),(17,23)),
    26:((4,8),(10,14),(16,20),(22,26)),27:((4,9),(11,15),(17,21),(23,27)),
    28:((4,9),(11,16),(18,22),(24,28)),
}


class Wall:
    def __init__(self,unit,i,a,b,origin,component,rows):
        self.unit,self.i,self.rows=unit,i,rows
        self.x,self.y=origin.x+a[0],origin.y+a[1]
        self.w=hypot(b[0]-a[0],b[1]-a[1])
        self.dx,self.dy=(b[0]-a[0])/self.w,(b[1]-a[1])/self.w
        self.h=1.35+2.85*rows
        self.skin=component('Facade')
        self.trim=component('Trim')
        self.detail=component('Detail')
        self.sign=component('Sign')
        self.rng=Random(1000*unit+i)

    def frame(self,x,y,z):
        return (self.x+self.dx*x-self.dy*y,self.y+self.dy*x+self.dx*y,z)

    def face(self,mat,a,b,z,t,d=.05,detail=False):
        (self.detail if detail else self.skin)(mat,[self.frame(x,-d,v) for x,v in
                                                   ((a,z),(b,z),(b,t),(a,t))])

    def box(self,mat,a,b,z,t,d=.055,e=.165):
        block(self.trim,mat,self.frame,a,b,-e,-d,z,t)

    def sill(self,mat,a,b,z,t,d,e):
        # The long sash profiles need their exposed front, soffit and top
        # skins only. Their backs and ends disappear into the jambs.
        verts=[self.frame(x,-y,k) for k in (z,t) for x,y in ((a,e),(b,e),(b,d),(a,d))]
        self.trim(mat,verts,[(0,1,5,4),(4,5,6,7),(0,3,2,1)])

    def base(self,front):
        w,h=self.w,self.h
        plinth=3*2.85+.50
        self.face('Stone',0,w,.018,plinth,.032)
        self.face('Graphite' if front else 'Building',0,w,plinth,h,.029)
        self.box('Zinc',0,w,plinth-.14,plinth,.032,.121)
        self.box('Alu',0,w,h-.18,h+.026,-.04,.128)
        # Grey granite plinth courses with staggered vertical joints.
        n=max(1,round(w/1.43))
        for j in range(1,n):
            x=w*j/n
            self.face('Zinc',x-.009,x+.009,.06,plinth-.14,.045)
        for j in range(1,12):
            z=j*plinth/12
            self.face('Graphite',0,w,z,z+.017,.048)
        if w>1.:
            for j in range(4,self.rows+1):
                z=2.85*j+.5
                self.face('Concrete',0,w,z,z+.02,.063)

    def window(self,x,width,z,mode,stone=False):
        if mode=='V':
            self.louver(x,min(1.23,width-.1),z)
            return
        large=mode=='L'
        rear=mode=='R'
        low=z+(.36 if large else .59 if mode=='B' else 1.12)
        top=z+2.42
        split=4 if large else 2 if width>1.05 else 1
        a,b=x-width*.5,x+width*.5
        self.face('Obsidian',a-.068,b+.068,low-.075,top+.075,.086)
        frame='Zinc' if rear else 'Steel'
        # Distinct colour for each leaf, with occasional blinds or drawn curtains.
        choice=self.rng.choice(('Pane3','Pearl','Smoked','Pane0','Pane3','Shade'))
        for j in range(split):
            l=a+j*width/split
            r=a+(j+1)*width/split
            glass='Blind' if self.rng.random()<.11 else choice
            self.face(glass,l+.025,r-.025,low+.017,top-.026,.098)
            if self.rng.random()<.15:
                self.face('Alu',l+.035,r-.035,top-.45,top-.035,.107,True)
        # Returned sill and side reveals give the frame depth at oblique views.
        if rear and not stone:
            self.face('Zinc',a-.08,b+.08,low-.081,low-.02,.128,True)
        else:
            self.sill(frame,a-.081,b+.081,low-.081,low-.021,.035,.184)
        self.face('Alu',a-.032,b+.032,top-.04,top+.015,.115)
        if stone:
            for u in (a,b):
                self.box(frame,u-.037,u+.037,low-.024,top+.052,.04,.153)
            self.box('Zinc',a-.053,b+.053,top,top+.064,.038,.15)
        elif large:
            for u in (a,b):
                self.face('Zinc',u-.03,u+.03,low-.024,top+.052,.13)
        if mode in ('L','B'):
            # Black Juliet railing just outside the sliding sash. Pickets
            # are plates at upper levels, solid posts at the podium.
            rail=z+1.27
            self.sill('Steel',a-.059,b+.059,rail,rail+.05,.15,.215)
            self.face('Graphite',a,b,low+.08,low+.124,.191,True)
            count=max(4,round(width/(.16 if z<15 else .224)))
            for j in range(1,count):
                u=a+j*width/count
                self.face('Steel',u-.012,u+.012,low+.119,rail,.19,True)
            for u in (a,b):
                self.face('Steel',u-.027,u+.027,low-.04,rail,.192,True)
        if rear and not stone:
            self.face('Concrete',a-.055,b+.055,z+.24,low-.095,.076)
            for j in ((1,2,3) if z<14 else (1,3)):
                self.face('Zinc',a-.055,b+.055,z+.19+j*.18,z+.208+j*.18,.082,True)

    def louver(self,x,w,z):
        a,b=x-w/2,x+w/2
        self.face('Shade',a,b,z+.4,z+2.39,.094)
        count=14 if z<11 else 10
        span=1.87/count
        for j in range(count):
            y=z+.454+span*j
            self.face('Alu',a+.03,b-.03,y,y+.72*span,.145,True)
            if z<11:
                self.detail('Frame',[self.frame(x,-d,h) for x,d,h in
                    ((a+.03,.174,y+.69*span),(b-.03,.174,y+.69*span),
                     (b-.03,.10,y+.91*span),(a+.03,.10,y+.91*span))])
        self.sill('Steel',a-.028,b+.028,z+.35,z+.415,.035,.175)

    def surround(self,a,b,first,last,rose):
        z=(first-1)*2.85+.50
        t=last*2.85+.5
        self.face('DesianRose' if rose else 'PearlWhite',a,b,z,t,.055)
        for x,y in ((a,a+.20),(b-.20,b)):
            self.box('Frame',x,y,z,t,.028,.32)
        for y in (z,t-.19):
            self.box('Frame',a+.2,b-.2,y,y+.19,.028,.32)
        if rose:
            for x,y in ((a+.2,a+.31),(b-.31,b-.2)):
                self.face('Alu',x,y,z,t,.092)
            self.box('Steel',a,b,z-.12,z,.03,.313)

    def crown(self,a,b):
        # Three open sky slots in the two framed sections on 506. A
        # separate rooftop screen, independent of the registry body.
        h=self.h
        for i in range(4):
            x=a+.22+(b-a-.44)*i/3
            self.box('PearlWhite',x-.22,x+.22,h+.008,h+2.45,-.27,.27)
        self.box('Frame',a,b,h+2.45,h+2.75,-.28,.28)
        for y in (.61,1.12):
            self.sill('Zinc',a,b,h+y,h+y+.045,-.11,-.035)
        for i in range(1,round(b-a)):
            x=a+i
            self.face('Zinc',x-.016,x+.016,h+.066,h+1.134,-.05,True)

    def arcade(self,a,b,levels):
        # The GIS floor outline is retained behind the recessed entrance.
        top=.47+levels*2.85-.12
        self.face('Obsidian',a,b,.024,top,.108)
        n=max(1,round((b-a)/5.1))
        for j in range(n+1):
            x=a+.32+(b-a-.64)*j/n
            self.box('Stone',x-.297,x+.297,.02,top,.038,.474)
            for k in range(1,int(top/.65)):
                self.face('Graphite',x-.297,x+.297,k*.65,k*.65+.014,.48,True)
        self.box('Concrete',a,b,top-.32,top-.045,.09,.53)
        self.box('Alu',a,b,top-.045,top+.046,.09,.557)
        self.box('Steel',a,b,.04,.125,.09,.40)
        for j in range(n):
            x=a+.32+(b-a-.64)*(j+.5)/n
            self.box('Light',x-.46,x+.46,top-.374,top-.31,.14,.289)

    def step_return(self,z):
        # The stepped ends are exposed above the lower roof only.
        self.face('Building',0,self.w,z+.03,self.h-.035,.043)
        self.box('Zinc',0,self.w,z+.024,z+.22,.013,.123)
        self.box('Frame',0,self.w,self.h-.16,self.h+.02,-.047,.156)
        for x in (.14,self.w-.14):
            self.box('Alu',x-.107,x+.107,z+.02,self.h-.16,.024,.118)
        for i in range(1,round((self.h-z)/.7125)):
            t=z+i*.7125
            self.face('Alu',.24,self.w-.24,t,t+.019,.057)

    def front(self,pattern):
        w=self.w
        weights=[{'S':2.61,'L':4.44,'B':3.05,'V':1.79}[k] for k in pattern]
        widths=[x*w/sum(weights) for x in weights]
        # Some rectangles straddle two homes. Offset the dark central axis
        # relative to the openings as in the gate photograph.
        split=len(pattern)//2
        grouped=w>18
        axis=sum(widths[:split]) if grouped else w
        groups=PANEL_GROUPS[self.rows]
        shaft=self.unit==506 and self.i in (2,102)
        left=widths[0]+.035 if shaft and self.i==102 else 0.
        right=w-widths[-1]-.035 if shaft and self.i==2 else w
        if shaft:
            x=left-.04 if left else right+.04
            self.box('Steel',x-.062,x+.062,9.06,self.h-.18,.04,.227)
            # 506, seen from Gate 1: separate sky frames over the two
            # differently stepped halves of the long frontage.
            if self.i==2:self.crown(.04,axis+widths[4]-.08)
            else:self.crown(axis+.05,w-.05)
        for n,(first,last) in enumerate(groups):
            rose=(self.unit in (504,505,506) and
                  ((self.i in (2,31) and n==1) or (self.i in (33,102) and n==len(groups)-1)))
            if self.i==102 and n==len(groups)-1:
                self.surround(left,axis-.045,first,last,False)
                self.surround(axis+.045,right,first+2,last,True)
            elif grouped and n%2:
                self.surround(left,axis-.045,first,last,rose and self.i!=102)
                self.surround(axis+.045,right,first,last,False)
            elif grouped and n==0:
                self.surround(left,right,first,last,False)
            else:
                self.surround(left,right,first,last,rose)
        void={(501,42):2,(502,0):2,(503,0):2,(504,2):1,(505,2):2,(506,12):2}.get((self.unit,self.i),0)
        if void:self.arcade(0,w,void)
        for row in range(void,self.rows):
            z=.47+row*2.85
            x=0.
            for j,(kind,width) in enumerate(zip(pattern,widths)):
                glazing=width*(.84 if kind=='L' else .60 if kind=='B' else .53)
                self.window(x+width*.5,min(glazing,width-.48),z,kind,row<3)
                x+=width
        if w>8:
            for j in range(1,len(pattern)):
                x=sum(widths[:j])
                self.face('Concrete',x-.011,x+.011,9.07,self.h-.2,.069)
        if grouped:
            self.box('Steel',axis-.08,axis+.08,9.06,self.h-.18,.03,.258)
            for j in range(3,self.rows):
                z=.47+j*2.85
                self.face('Alu',axis-.078,axis+.078,z+.62,z+.73,.26,True)

    def end(self,number):
        w=self.w
        for floor,top in PANEL_GROUPS[self.rows]:
            z=(floor-1)*2.85+.5
            t=top*2.85+.5
            side=.27 if self.unit in (502,503,506) else .12
            self.face('PearlWhite',side*w,w,z,t,.053)
            for j in range(1,4*(top-floor+1)):
                y=z+.7125*j
                self.face('Alu',side*w,w,y,y+.017,.076)
        self.box('Alu',w-.14,w,9.05,self.h-.2,.041,.136)
        if number:
            from fieldwork import lettering
            x=w*.58
            lettering(self.sign,self.frame,str(self.unit),'Graphite',x,14.05,.193,3.5,1.42)
            if self.unit==506 and self.i==1:
                lettering(self.sign,self.frame,'506','Graphite',x,self.h-7.72,.193,3.45,1.45)
            if self.unit==505:
                z=self.h-7.73
                lettering(self.sign,self.frame,'DESIAN','Crimson',x,z,.179,6.38,1.46)
                for level in (z+1.,z-1.21):
                    self.box('Crimson',x-1.62,x+1.62,level,level+.18,.08,.22)

    def rear(self,core):
        w=self.w
        if core:
            a,b=.14*w,.86*w
            self.face('Alu',a,b,.24,self.h-.22,.053)
            self.box('Zinc',a,a+.104,.24,self.h-.22,.038,.17)
            self.box('Zinc',b-.104,b,.24,self.h-.22,.038,.17)
            if w>4.1:
                self.entry()
        if w<1.4:return
        n=max(1,round(w/3.08))
        for j in range(self.rows):
            z=.47+j*2.85
            if core:
                if j==0 and w>4.1:continue
                self.window(w*.5,min(1.6,.39*w),z,'R',j<3)
                if w>6.:
                    for x in (w*.235,w*.765):
                        self.window(x,1.07,z,'R',j<3)
            elif w>=3.:
                for index in range(n):
                    x=(index+.5)*w/n
                    code='V' if index==0 and self.i%3==2 else 'R'
                    self.window(x,min(1.35,w/n-.62),z,code,j<3)
            elif self.i%3==1:
                self.louver(w*.5,min(1.16,w-.25),z)

    def entry(self):
        x=self.w*.5
        w=min(self.w*.46,2.7)
        self.face('Obsidian',x-w,x+w,.03,3.24,.185)
        for j in range(4):
            a=x-w+j*w/2
            self.face('Pearl',a+.028,a+w/2-.028,.14,2.46,.206)
            self.face('Smoked',a+.028,a+w/2-.028,2.5,3.16,.206)
        for s in (-1,1):
            c=x+s*(w-.17)
            self.box('Concrete',c-.22,c+.22,.02,3.51,.10,.389)
            for i in range(1,7):
                self.face('Alu',c-.217,c+.217,.50*i,.50*i+.018,.396,True)
            mid=x+s*.105
            self.box('Alu',mid-.02,mid+.02,.95,1.714,.20,.272)
        self.box('Concrete',x-w-.16,x+w+.16,3.14,3.58,.12,.44)
        self.box('Zinc',x-w-.04,x+w+.04,3.02,3.14,.17,1.015)
        self.box('Light',x-.89,x+.89,3.013,3.024,.67,.842)
        if self.unit==506 and self.i==20:
            from fieldwork import lettering
            lettering(self.sign,self.frame,'506','Frame',x,3.35,.489,.96,.28)


def build(obj,component,h,batches):
    """Replace façade details only, retaining mapped roof equipment and origin."""
    k=KEYS.index(obj.name)
    unit=501+k
    assert abs(h-HEIGHTS[k])<.001 and obj['floors']==FLOORS[k]
    mesh=obj.data
    base=[f.vertices[0] for f in mesh.polygons if len(f.vertices)==4 and abs(f.normal.z)<.01]
    assert len(base)==(48,29,29,44,44,34)[k]
    outline=[tuple(mesh.vertices[j].co[:2]) for j in base]
    assert all(abs(mesh.vertices[j].co.z)<.001 for j in base)
    for key in tuple(batches):
        if key[0]==obj.name and key[1] not in ('RoofStudy','Roof'):
            del batches[key]
    if unit==506:
        batches.pop((obj.name,'Roof','Roof2'),None)
        outline=_shell(obj,component,base,outline)
    def wall(i,a,b,count):
        side=Wall(unit,i,outline[a],outline[b],obj.location,component,count)
        if side.w<.28:return
        front=i in FRONTS[unit] or i==102
        gable=i in GABLES[unit]
        side.base(front or gable)
        if front:
            side.front('LSBBLSBB' if i==102 else FRONTS[unit][i])
        elif gable:
            number=(unit,i) in ((501,39),(502,17),(505,28),(506,1),(506,13))
            side.end(number)
        else:
            side.rear(i in CORES[unit])
    for i in range(len(base)):
        j=(i+1)%len(base)
        if unit!=506:
            wall(i,i,j,FLOORS[k])
        elif i==2:
            wall(i,i,34,28)
            wall(102,34,j,23)
        elif i==25:
            wall(i,i,35,23)
            wall(125,35,j,28)
        else:
            wall(i,i,j,21 if 12<=i<20 else 28 if i<2 or i>25 else 23)
    if unit==506:
        Wall(unit,201,outline[34],outline[35],obj.location,component,28).step_return(66.90)
        Wall(unit,202,outline[12],outline[20],obj.location,component,23).step_return(61.20)
    obj['profile']='lecento'
    obj['observed_sign']=SIGNS.get(unit,'')
    obj['residential_stacks']=len(STACKS[unit])
    obj['residential_units']=sum(b-a+1 for a,b in STACKS[unit])
    obj['roof_approximate']=True
    if unit==506:
        obj['main_roof_estimate_m']=h
        obj['stack_roof_levels_m']=list(LEVELS[obj.name])
