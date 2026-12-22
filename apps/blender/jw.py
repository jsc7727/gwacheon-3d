"""JW Gwacheon, B_11711. Building local coordinates in metres.

Source photos, interpretation limits and dates: packages/gis/jw-review.json.
The 6-sided GIS loop and 53.85 m register height are fixed. Storeys, the
inset court and roof break are estimated from the two published elevations.
The same level_at() is used by GIS and Blender; no bpy imports at module load.
"""
from math import hypot, sin, cos, pi

MODULE_COUNT = 252  # JW Annual Report 2022, p. 18
LOW, HIGH, SPLIT = 29.30, 53.85, 63.25
C, S = .8577711818377634, -.5140317107033833
BASE = (4,3,5,11,9,8)
PAVE, BRIDGE, SOFFIT = .130, 10.1, 14.94
PENTHOUSE = 50.75
LEVELS = (PAVE,5.07,10.1,14.94,19.52,24.10,28.68,33.25,37.73,42.08,46.40,PENTHOUSE)
WEST_TOP = 33.48
NAME = 'JW'


def u_of(x,y):
    """Distance along the surveyed long axis, northwest to southeast."""
    return (x+39.024)*C+(y-5.142)*S


def level_at(x,y):
    return HIGH+(LOW-HIGH)*(u_of(x,y)>SPLIT)


def _mix(a,b,t):
    return tuple(x+t*(y-x) for x,y in zip(a,b))


def _cut(a,b):
    u=u_of(*a)
    return _mix(a,b,(SPLIT-u)/(u_of(*b)-u))


def _shell(obj,component):
    """Keep the six ground edges intact. Split the top only once at the deck.

    The floor of the inset and the downward-facing bridge soffit are finish
    details. This keeps the projected roof area equal to the municipal outline.
    """
    mesh=obj.data
    assert len(mesh.vertices)==12
    base=[tuple(mesh.vertices[i].co[:2]) for i in BASE]
    a,b,c,d,e,f=base
    assert max(abs(u_of(*p)-x) for p,x in zip(base,(0,25.657,25.641,79.196,64.66,0)))<.005
    front,back=_cut(c,d),_cut(e,f)
    left,reach=11.18,12.1
    dx,dy=d[0]-c[0],d[1]-c[1]
    length=hypot(dx,dy)
    u,v=dx/length,dy/length
    edge=(c[0]+left*u,c[1]+left*v)
    deep=(c[0]-reach*v,c[1]+reach*u)
    other=(edge[0]-reach*v,edge[1]+reach*u)
    vertices,faces,indices=[],[],{}
    def poly(*points):
        face=[]
        for pt,z in points:
            key=(*pt,z)
            if key not in indices:
                indices[key]=len(vertices)
                vertices.append(key)
            face.append(indices[key])
        faces.append(tuple(face))
    def side(p,q,z1,z2):
        poly((p,z1),(q,z1),(q,z2),(p,z2))
    def ring(points,lo,hi):
        for p,q in zip(points,points[1:]+points[:1]):
            side(p,q,lo,hi)
    def world(pt,z):
        return (pt[0]+obj.location.x,pt[1]+obj.location.y,z)
    # Original bottom triangulation, used unchanged by the grade calculation.
    for face in mesh.polygons:
        if face.normal.z<-.99:
            poly(*[(base[BASE.index(i)],0.) for i in face.vertices])
    assert len(faces)==4
    ring(base,0.,PAVE)
    ring([a,b,c,deep,other,edge,d,e,f],PAVE,SOFFIT)
    ring([a,b,c,front,d,e,back,f],SOFFIT,LOW)
    # The upper glass changes direction to the left of the stone corner.
    # The close frontal photo places the bend around the ninth grid opening.
    bend=_mix(a,b,9./17)
    ring([a,b,c,front,back,f],LOW,WEST_TOP)
    ring([a,bend,c,front,back,f],WEST_TOP,HIGH)
    roof=component('Roof')
    poly((bend,WEST_TOP),(b,WEST_TOP),(c,WEST_TOP))
    roof('Zinc',[world(pt,WEST_TOP+.022) for pt in (bend,b,c)])
    for corners,height,finish in [([front,d,e,back],LOW,'Paving'),([a,bend,c,front,back,f],HIGH,'Roof1')]:
        # Fan from the NE return keeps the small recess at C out of the roof.
        if height==HIGH:
            tris=((5,0,1),(5,1,2),(5,2,3),(5,3,4))
        else:
            tris=((0,1,2),(0,2,3))
        for tri in tris:
            poly(*[(corners[j],height) for j in tri])
        roof(finish,[world(pt,height+.021) for pt in corners],tris)
    detail=component('Detail')
    court=(c,edge,other,deep)
    detail('Paving',[world(pt,PAVE) for pt in court])
    detail('Concrete',[world(pt,SOFFIT) for pt in reversed(court)])
    mesh.clear_geometry()
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    assert all(i.normal.z>.999 for i in list(mesh.polygons)[-6:])
    return base,front,back,edge,deep,other,bend


class Wall:
    """X along a CCW edge, Y into the building, Z relative to its grade."""
    def __init__(self,obj,component,a,b):
        self.x,self.y=a[0]+obj.location.x,a[1]+obj.location.y
        self.w=hypot(b[0]-a[0],b[1]-a[1])
        self.u,self.v=(b[0]-a[0])/self.w,(b[1]-a[1])/self.w
        self.skin=component('Facade')
        self.trim=component('Trim')
        self.detail=component('Detail')
        self.sign=component('Sign')

    def at(self,x,y,z):
        return (self.x+self.u*x-self.v*y,self.y+self.v*x+self.u*y,z)

    def panel(self,mat,l,r,z,t,d):
        self.skin(mat,[self.at(x,-d,y) for x,y in ((l,z),(r,z),(r,t),(l,t))])

    def box(self,mat,l,r,z,t,a,b,detail=False):
        from architecture import block
        block(self.detail if detail else self.trim,mat,self.at,l,r,-b,-a,z,t)

    def curtain(self,lo,hi,n,d=.136,back=False,vents=False,windows=False):
        """Flush structural glazing with a recessed spandrel at each slab."""
        w=self.w
        self.panel('Steel',0,w,lo,hi,d-.061)
        pitch=w/n
        levels=[lo]+[z for z in LEVELS if lo+.09<z<hi-.09]+[hi]
        for row,(a,c) in enumerate(zip(levels,levels[1:])):
            is_top=c==HIGH
            lobby=a<LEVELS[2]-.2
            glass='Pane3' if lobby else ('Pane1' if a<LEVELS[7] else 'Pane0')
            # No extra transom inside a partial end band.
            if c-a<1:
                self.panel('Teal',0,w,a+.025,c-.02,d)
                continue
            sill=min(1.02,(c-a)*.25)
            if lobby:
                sill=.235 if a<1 else .101
            for j in range(n):
                l,r=j*pitch,(j+1)*pitch
                x1,x2=l+.024,r-.024
                if vents and 41<a<46 and n-7<=j<n-3:
                    self.panel('Obsidian',x1,x2,a+.05,c-.08,d)
                    for i in range(12):
                        z=a+.17+(c-a-.28)*i/12
                        self.box('Graphite',x1,x2,z,z+.076,d-.03,d+.061)
                    continue
                if is_top:
                    tint='Wave' if j%5 in (1,2) else 'Pane1'
                elif lobby and j%5==0:
                    tint='Smoked'
                elif c>33 and (j+row//2)%13==1:
                    tint='Pane1'
                else:
                    tint=glass
                self.panel(tint,x1,x2,a+sill+.025,c-.029,d)
                self.panel('Pearl' if lobby else ('Teal' if back else 'Pane0'),
                           x1,x2,a+.026,a+sill-.017,d-.012)
                if back and c<=19.6:
                    # Several closely spaced horizontal lines behind the rear panes.
                    for t in (.21,.42,.64,.84):
                        z=a+sill*t
                        self.panel('Graphite',x1,x2,z,z+.027,d+.018)
                if windows and not lobby and not is_top and c-a>2.5 and j%6 in (2,3) and row%2:
                    # Paired outward-tilting upper casements on the east side.
                    z=c-1.06
                    self.skin('Pane3',[self.at(x,-q,y) for x,q,y in
                                        ((x1+.038,d+.158,z),(x2-.038,d+.158,z),
                                         (x2-.038,d+.021,c-.061),(x1+.038,d+.021,c-.061))])
                    self.box('Obsidian',x1,x2,z-.056,z,d,d+.18)
                    for x in (x1,x2-.045):
                        self.box('Graphite',x,x+.045,z,c-.03,d-.011,d+.163)
            self.box('Steel',0,w,a,a+.043,d-.049,d+.023)
            self.panel('Graphite',0,w,a+sill-.02,a+sill+.013,d+.016)
            if back and a<19 and a>1:
                self.box('Alu',0,w,a+.033,a+.079,d+.018,d+.082)
        for j in range(n+1):
            x=pitch*j
            s=.047 if j in (0,n) else .022
            self.box('Teal' if j in (0,n) else 'Steel',max(0,x-s),min(w,x+s),
                     lo,hi,d-.054,d+.027)
        self.box('Zinc',0,w,hi-.078,hi,d-.062,d+.103)
        if d>.33:
            self.box('Graphite',0,w,lo,lo+.062,-.02,d+.063)
            for x in (.013,w-.088):
                self.box('Steel',x,x+.071,lo,hi,.013,d+.028)

    def fins(self,lo,hi,n):
        """Pale, slightly recessed stone frame around the dark west glazing."""
        w=self.w
        pitch=w/n
        self.panel('Graphite',0,w,lo,hi,.038)
        levels=[lo]+[z for z in LEVELS if lo+.24<z<hi-.48]+[hi]
        for i,(a,c) in enumerate(zip(levels,levels[1:])):
            head=c-.43 if i else c-.52
            self.box('Building',0,w,head,c,.027,.466)
            for j in range(n):
                l,r=pitch*j,pitch*(j+1)
                self.panel('Pane3' if i>1 else 'Smoked',l+.158,r-.158,
                           a+.063,head-.031,.116)
                self.box('Alu',l+.104,r-.104,a+.027,a+.086,.029,.278)
                self.panel('Steel',l+.105,r-.105,head-.427,head-.389,.122)
                # Express the horizontal panel joint without engraving new holes.
                if i>=2 and j%5==1:
                    self.panel('Teal',l+.167,r-.167,a+.084,a+.654,.132)
        for j in range(n+1):
            x=j*pitch
            s=.222 if j%5==0 else .167
            l,r=max(0,x-s),min(w,x+s)
            self.box('Frame',l,r,lo,hi,.034,.478)
            self.box('Alu',max(0,l-.017),min(w,r+.017),lo,hi,.147,.187)
            for z in levels[1:-1]:
                self.panel('Alu',l,r,z-.063,z-.046,.481)
        self.box('Ivory',0,w,hi-.152,hi,.114,.518)

    def terrace(self):
        w=self.w
        self.box('Alu',0,w,LOW-.065,LOW,.035,.212)
        n=max(1,round(w/1.62))
        for j in range(n):
            self.panel('Wave',w*j/n+.018,w*(j+1)/n-.018,LOW+.042,LOW+.899,-.122)
        for j in range(n+1):
            x=j*w/n
            self.box('Alu',x-.023,x+.023,LOW,LOW+1.012,-.159,-.083)
        self.box('Alu',0,w,LOW+.956,LOW+1.012,-.165,-.078)

    def logo(self):
        """Blue JW mark at the southeast end, with the curved lower stroke."""
        # Front photo. Outline is a simplified raised stroke rather than a decal.
        x,z,d=self.w-6.15,HIGH-2.85,.765
        pts=[(0.,.19),(.215,.107),(.413,.123),(.602,.207),(.73,.39),
             (1.15,2.21),(1.68,.93),(2.11,2.21),(2.72,.93),(3.26,2.21)]
        edge=[]
        for i,(px,py) in enumerate(pts):
            n=[]
            for a,b in zip(pts[max(0,i-1):i+1],pts[max(0,i-1)+1:i+2]):
                length=hypot(b[0]-a[0],b[1]-a[1])
                n.append(((a[1]-b[1])/length,(b[0]-a[0])/length))
            nx,ny=map(sum,zip(*n))
            scale=.122/(n[0][0]*nx+n[0][1]*ny)
            edge.append(((x+px+nx*scale,z+py+ny*scale),(x+px-nx*scale,z+py-ny*scale)))
        def solid(profile):
            n=len(profile)
            vv=[self.at(a,-t,b) for t in (d,d+.13) for a,b in profile]
            area=sum(profile[i-1][0]*profile[i][1]-profile[i][0]*profile[i-1][1] for i in range(n))
            if area<0:
                vv=vv[:n][::-1]+vv[n:][::-1]
            faces=[tuple(reversed(range(n))),tuple(range(n,n*2))]
            faces.extend((i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n))
            self.sign('Navy',vv,faces)
        for (l0,r0),(l1,r1) in zip(edge,edge[1:]):
            solid([l0,r0,r1,l1])
        solid([(x+1.19+.192*cos(i*pi/12),z+2.635+.192*sin(i*pi/12)) for i in range(24)])


def _entry(w):
    """Low glass lobby. The outer canopy has a narrow warm-metal reveal."""
    a,c=.16,13.74
    w.box('Graphite',a,c,3.45,4.19,.096,2.966,True)
    w.box('Alu',a-.09,c+.08,4.19,4.28,.08,3.04,True)
    w.box('Brass',a,c,3.487,3.575,2.956,3.019,True)
    w.box('Concrete',a,c,3.397,3.455,.138,2.944,True)
    for j in range(9):
        x=a+.78+j*1.475
        w.box('Light',x-.096,x+.096,3.365,3.398,2.423,2.598,True)
    for i in range(6):
        l=1.15+i*1.63
        w.panel('Pane2' if i in (1,2,4,5) else 'Smoked',l,l+1.58,.24,3.286,.361)
        w.box('Alu',l-.044,l+.045,.18,3.39,.141,.408,True)
        w.box('Steel',l,l+1.62,.19,.253,.241,.41,True)
        if i not in (0,3):
            x=l+(.174 if i%3==2 else 1.426)
            w.box('Alu',x-.023,x+.023,.79,1.93,.436,.511,True)
            for z in (.84,1.83):
                w.box('Alu',x-.023,x+.023,z,z+.061,.348,.511,True)
    w.box('Alu',10.91,11.024,.18,3.38,.135,.404,True)
    w.box('Alu',1.115,11.024,3.263,3.36,.138,.408,True)
    # Right jamb, transom and paired threshold form the thin gold perimeter.
    w.box('Brass',c-.138,c,.156,3.475,.138,.376,True)
    w.box('Brass',c,w.w,.16,.282,.134,.316,True)
    for x in (c+.18,w.w-.34):
        w.box('Brass',x,x+.086,.214,9.828,.122,.283,True)
    w.box('Brass',c+.16,w.w-.23,9.794,9.89,.121,.286,True)
    for x in (.25,11.99,19.49,26.93):
        w.box('Concrete',x,x+.312,.18,9.965,.13,.268)
    w.box('Paving',.18,13.93,.014,.166,.013,3.26,True)


def _court(side,opposite,inner):
    # The small bridge crosses behind the recessed opening in the broad slab.
    side.fins(PAVE,SOFFIT,8)
    opposite.curtain(PAVE,SOFFIT,8)
    inner.curtain(PAVE,SOFFIT,7)
    for l in (2.15,4.44,6.73,9.02,11.31):
        side.box('Stone',l-.372,l+.372,PAVE,PAVE+.237,7.03,9.114,True)
        side.box('Alu',l-.392,l+.392,PAVE+.237,PAVE+.286,7.009,9.134,True)
        side.box('Wave',l-.341,l+.341,PAVE+.286,PAVE+.314,7.071,9.065,True)
    for j in range(7):
        x=j*inner.w/7
        r=x+inner.w/7
        inner.panel('Pane1',x+.032,r-.032,BRIDGE+.127,SOFFIT-.337,4.576)
        inner.box('Alu',x-.029,x+.029,BRIDGE,SOFFIT,4.49,4.618)
    inner.box('Steel',0,inner.w,BRIDGE-.413,BRIDGE+.181,.042,4.612)
    inner.box('Concrete',0,inner.w,BRIDGE-.478,BRIDGE-.412,.042,4.612)
    inner.box('Graphite',0,inner.w,SOFFIT-.35,SOFFIT,.042,4.636)
    for z in (BRIDGE+1.21,BRIDGE+3.71):
        inner.box('Steel',0,inner.w,z,z+.044,4.504,4.608)
    for j in range(8):
        u=.38+j*1.48
        inner.box('Steel',0,inner.w,SOFFIT-.088,SOFFIT-.047,u,u+.048,True)
    inner.box('Graphite',0,inner.w,SOFFIT-.215,SOFFIT-.059,11.91,12.32,True)


def build(obj,component,h,batches):
    """Replace only JW's old illustrative envelope, retaining RoofStudy."""
    key=obj.name
    assert key=='B_11711' and abs(h-HIGH)<.001
    for name in list(batches):
        if name[0]==key and name[1] in ('Facade','Trim','Glazing','Entry','Equipment',
                                       'Aerial','Roof','Sign','Detail','Elevation'):
            del batches[name]
    (a,b,c,d,e,f),front,back,edge,deep,other,bend=_shell(obj,component)
    def wall(begin,end):
        return Wall(obj,component,begin,end)

    # Left-hand stone grid. 17 individual narrow windows across 25.95 m.
    west=wall(a,b)
    west.fins(PAVE,WEST_TOP,17)
    west.box('Frame',0,west.w,.018,PAVE,.015,.415)
    wall(b,c).curtain(PAVE,WEST_TOP,2)
    for first,last,n in ((a,bend,9),(bend,c,8)):
        upper=wall(first,last)
        upper.curtain(WEST_TOP+1.04,h,n,.617)
        upper.panel('Obsidian',0,upper.w,WEST_TOP,WEST_TOP+1.04,.079)
        upper.box('Alu',0,upper.w,WEST_TOP+.96,WEST_TOP+1.05,.068,.691)
    _court(wall(c,deep),wall(other,edge),wall(deep,other))
    # The right wing has a second, shallower curtain below the upper band.
    lobby=wall(edge,d)
    lobby.curtain(PAVE,SOFFIT,27)
    _entry(lobby)
    facade=wall(c,front)
    facade.curtain(SOFFIT,h,24,.607)
    facade.box('Steel',0,facade.w,SOFFIT,SOFFIT+.136,.011,.667)
    # Recess behind the projecting office floors extends into the glazed face.
    facade.box('Obsidian',0,16.026,WEST_TOP,WEST_TOP+1.037,.55,.674)
    facade.box('Alu',0,16.026,WEST_TOP+1.,WEST_TOP+1.082,.603,.754)
    facade.logo()
    low=wall(front,d)
    low.curtain(SOFFIT,LOW,10)
    low.terrace()
    east=wall(d,e)
    east.curtain(PAVE,LOW,25,windows=True)
    east.terrace()
    # Paired dark louvre slots above the garden.
    high=wall(front,back)
    high.curtain(LOW,h,23,.148,vents=True,windows=True)
    # Split the louvres into two banks, leaving a central riser.
    pitch=high.w/23
    high.box('Alu',18*pitch-.119,18*pitch+.119,LEVELS[9],LEVELS[10],.13,.241)
    # The NE (rear) wall is a different assembly from the adjoining DX site.
    wall(e,back).curtain(PAVE,LOW,1,back=True)
    wall(e,back).terrace()
    rear=wall(back,f)
    rear.curtain(PAVE,h,40,back=True,windows=True)
    north=wall(f,a)
    north.fins(PAVE,WEST_TOP,22)
    north.panel('Obsidian',0,north.w,WEST_TOP,WEST_TOP+1.04,.071)
    north.curtain(WEST_TOP+1.04,h,22,.617)
    obj['profile']='jw'
    obj['observed_sign']=NAME
    obj['document']='https://www.jw-pharma.co.kr/pharma/ko/prcenter/all_view.jsp?contentsCd=230612091027238DNMUR'
    obj['terrace_estimate_m']=LOW
    obj['court_soffit_estimate_m']=SOFFIT
    obj['stone_grid_bays']=17
