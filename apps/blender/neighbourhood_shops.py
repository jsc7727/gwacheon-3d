"""Street-level retail and residential openings at H7 Palace and EG Building.

Keep the GIS footprint, property links, recorded peak and plinth grade.
The photographs resolve the street side. The unobserved parts of the
envelope are recorded separately in neighbourhood-shops-review.json.
"""
from math import ceil, hypot
from architecture import block
from xiella import Wall
from frontage_grade import Pavement

H7='B_13131'
EG='B_12235'
KEYS=(H7,EG)


class Front(Wall):
    def __init__(self,a,b,obj,component,paving):
        super().__init__(a,b,obj.location,component,paving)
        self.glass=component('Glazing')

    def sheet(self,m,a,b,lo,hi,d):
        self.glass(m,[self.point(x,-d,z)for x,z in ((a,lo),(b,lo),(b,hi),(a,hi))])

    def facing(self,mat,pitch,lo,hi,bay):
        # Fine horizontal and vertical joints over the continuous cladding.
        w=self.w
        self.pane(mat,0,w,lo,hi,.055)
        rows=max(1,round((hi-lo)/pitch))
        cols=max(1,round(w/bay))
        for i in range(1,rows):
            z=lo+(hi-lo)*i/rows
            self.pane('Zinc',0,w,z-.004,z+.004,.063)
        for j in range(1,cols):
            x=j*w/cols
            self.pane('Zinc',x-.004,x+.004,lo,hi,.064)

    def glazed(self,a,b,lo,hi,divs=2,rail=False,transom=False,accent='Steel'):
        # Inset the sash behind a four-sided dark aluminium surround.
        self.pane('Obsidian',a-.07,b+.07,lo-.087,hi+.085,.095)
        for i in range(divs):
            l=a+i*(b-a)/divs
            r=l+(b-a)/divs
            tint=int((l+lo)*10)%7
            self.pane(('Pane1','Pane3','Pane0','Pane3','Smoked','Pane0','Pane3')[tint],l,r,lo,hi,.121)
            if tint in (2,4):
                self.sheet('Blind',l+.025,r-.025,hi-(hi-lo)*(.15 if tint==4 else .33),hi-.028,.126)
            if i:self.box('Graphite',l-.027,l+.027,lo,hi,.117,.18)
        for x in (a,b):
            self.box(accent,x-.046,x+.046,lo-.064,hi+.064,.117,.226)
        self.box(accent,a-.051,b+.051,lo-.087,lo+.028,.108,.222)
        self.box(accent,a-.051,b+.051,hi-.03,hi+.069,.109,.216)
        self.box('Alu',a-.08,b+.08,lo-.117,lo-.087,.093,.266,True)
        if transom:
            self.box('Graphite',a,b,lo+.734,lo+.792,.128,.186)
        if rail:self.rail(a-.077,b+.077,lo-.09,.32)

    def rail(self,a,b,z,d):
        self.box('Graphite',a,b,z+.083,z+.12,d-.039,d+.015)
        self.box('Obsidian',a,b,z+1.024,z+1.079,d-.045,d+.023,True)
        n=max(2,ceil((b-a)/.128))
        for i in range(n+1):
            x=a+i*(b-a)/n
            w=.022 if i%7==0 or i==n else .012
            self.box('Obsidian',x-w,x+w,z+.095,z+1.03,d-w,d+w,True)
            if w>.02:self.box('Steel',x-w,x+w,z+.165,z+.222,.15,d-.01,True)

    def shop(self,l,r,n,entry,top,accent='Graphite',tint='Pane3'):
        # Carry the clear opening down to the exact GLB pavement and keep
        # the paired handles, upper rail and door head horizontal per bay.
        self.pane('Obsidian',l-.027,r+.027,0,top+.03,.079)
        step=(r-l)/n
        for i in range(n):
            x=l+i*step
            a,b=x+.031,x+step-.031
            self.pane(tint,a,b,0,top-.08,.131)
            if i==entry:
                mid=(a+b)/2
                self.foot('Alu',a,b,.019,.119,.281,follow=True,accent=True)
                floor=self.floor(mid,.21)
                head=min(top-.32,floor+2.48)
                self.box(accent,mid-.028,mid+.028,0,head,.138,.215)
                for u in (mid-.11,mid+.11):
                    self.box('Alu',u-.018,u+.018,floor+.83,floor+1.54,.238,.285,True)
                    for v in (floor+.884,floor+1.48):
                        self.box('Alu',u-.021,u+.021,v-.016,v+.016,.122,.251,True)
                self.box(accent,a,b,head-.056,head+.057,.117,.228)
            else:
                self.foot(accent,a,b,.078,.115,.186,follow=True,accent=True)
            self.box(accent,x-.028,x+.028,0,top,.104,.218)
        self.box(accent,r-.031,r+.031,0,top,.104,.218)
        self.box(accent,l-.04,r+.04,top-.088,top,.074,.236)

    def course(self,m,z,height,depth=.16):
        self.box(m,-.04,self.w+.04,z,z+height,.032,depth)

    def stem(self,x,lo,hi,w=.078):
        self.box('Zinc',x-w,x+w,lo,hi,.07,.173,True)
        self.box('Steel',x-w+.014,x-w+.028,lo+.06,hi-.09,.17,.18,True)
        for i in range(1,ceil((hi-lo)/2.5)):
            z=lo+i*2.5
            self.box('Alu',x-w-.018,x+w+.018,z-.018,z+.018,.045,.198,True)

    def field(self,upper,materials,sills):
        for mat,b,t in zip(materials,[0,*sills],[*sills,upper]):
            self.facing(mat,.65,b,t,1.42)
        for t in sills:self.course('Zinc',t-.019,.037,.122)

    def vent(self,l,r,lo,hi):
        self.pane('Obsidian',l,r,lo,hi,.135)
        for x in (l,r):self.box('Alu',x-.024,x+.024,lo,hi,.123,.181)
        for i in range(ceil((hi-lo)/.094)):
            z=lo+.094*i
            if z+.035<=hi:self.pane('Zinc',l,r,z,z+.035,.171)

    def condenser(self,x,size):
        from math import cos,sin,pi
        lo=max(self.floor(x+i*size,.32)for i in (-.5,.5))+.085
        h=size*.83
        for sign in (-1,1):
            a=x+sign*size*.36
            self.foot("Steel",a-.044,a+.044,lo+.08,.23,.396,accent=True)
        self.box('Frame',x-size/2,x+size/2,lo,lo+h,.132,.421,True)
        self.box('Curb',x-size/2-.01,x+size/2+.01,lo+h-.02,lo+h+.03,.122,.431,True)
        c,y=x-.093*size,lo+h/2
        r=h*.392
        for mat,d,s in (('Alu',.43,1.1),('Shade',.438,1)):
            v=[self.point(c+r*s*cos(i*pi/12),-d,y+r*s*sin(i*pi/12)) for i in range(24)]
            self.detail(mat,v,[(0,j,j+1)for j in range(1,23)])
        for j in range(-6,7):
            half=r*(1-(j/7)**2)**.5
            z=y+r*j/7
            self.pane('Zinc',c-half,c+half,z-.006,z+.006,.448)
        self.box('Alu',x+size*.302,x+size*.325,lo,lo+h-.022,.42,.439,True)
        self.pane('Blue',x+.341*size,x+.454*size,lo+.7*h,lo+.81*h,.437)

    def core(self,h):
        w=self.w
        self.pane('Building',0,w,0,h,.077)
        self.box('Graphite',.11,w-.53,0,h-.91,.085,.102)
        self.shop(.19,w-.59,1,0,3.51,'Obsidian','Smoked')
        # Thin dark canopy. The column of ventilating windows is in the
        # projected stair core and not the residential upper sash pattern.
        self.box('Obsidian',-.11,w+.11,2.58,2.702,.054,1.02,True)
        self.box('Zinc',-.107,w+.107,2.67,2.708,1.02,1.051,True)
        m=w-.55
        for j in range(4):
            z=3.59+3.36*j
            a,b=.204,m-.03
            c=a+(b-a)*.67
            self.pane('Pane3',a,b,z,z+3.295,.157)
            self.pane('Smoked',a,b,z+.025,z+.79,.179)
            self.box('Obsidian',c-.038,c+.038,z+.028,z+3.317,.136,.218)
            for d in (.025,.786,2.363,3.277):
                self.box('Graphite',a,b,z+d-.037,z+d+.027,.152,.222)
            self.detail('Pane0',[self.point(x,-d,z+t)for x,t,d in
                      ((c+.045,2.429,.351),(b-.04,2.429,.351),(b-.04,3.24,.225),(c+.045,3.24,.225))])
            for d in (c+.029,b-.027):
                self.detail('Obsidian',[self.point(d,-u,z+t)for u,t in
                           ((.194,2.404),(.354,2.404),(.222,3.238),(.194,3.238))])
            self.box('Steel',c+.025,b-.017,z+2.389,z+2.431,.187,.357,True)
        for x in (.124,m):
            self.box('Obsidian',x-.033,x+.033,0,h-.96,.172,.235)
        self.box('Frame',w-.482,w+.067,0,h,.094,.372)
        self.box('PearlWhite',-.05,w+.071,h-.881,h,.09,.384)
        self.course('Alu',h-.048,.072,.405)

    def convenience(self):
        w=self.w
        self.shop(.12,w-.12,5,3,3.83,'Graphite','Pane0')
        for j in range(5):
            if j==3:continue
            a=.12+j*(w-.24)/5
            b=a+(w-.24)/5
            self.pane('Blind',a+.038,b-.038,0,.85,.151)
            self.pane('Violet',a+.038,b-.038,.83,.872,.16)
            self.pane('Lime',a+.038,b-.038,.879,.906,.16)
        self.course('Steel',3.59,.11,.729)
        self.box('Violet',-.02,w+.01,3.67,4.55,.11,.703,True)
        self.box('Frame',.17,1.38,3.846,4.363,.706,.727,True)
        self.box('Lime',.201,1.345,3.868,4.336,.728,.741,True)
        self.box('Lime',3.243,w-.124,3.867,4.371,.703,.731,True)
        self.text('Nice to','Violet',.767,4.10,.768,.949,.269)
        self.text('CU','Frame',2.282,4.114,.767,1.44,.65)
        for x,s in ((.70,.84),(1.767,.92),(2.943,1.062)):
            self.condenser(x,s)
        self.box('Obsidian',w-.445,w+.085,2.808,2.939,.105,.761,True)

    def dwelling(self,side,h):
        w=self.w
        front=side in ('left','right')
        if side=='core':
            self.core(h)
            return
        if side=='south':
            # Visible retail glazing wraps the south-west splay.
            self.pane('Building',0,w,0,h,.079)
            self.shop(.11,min(w-.11,5.94),4,None,3.67)
            self.box('Graphite',-.02,5.97,3.628,3.741,.104,.725,True)
            self.box('Violet',-.02,5.97,3.741,4.51,.122,.451,True)
        elif side=='left':
            self.pane('Stone',0,w,0,4.56,.092)
            self.pane('Obsidian',.52,w-.47,0,3.837,.11)
            self.vent(w-.96,w-.43,2.13,3.255)
            for x in (.292,w-.26):
                self.box('Concrete',x-.26,x+.26,0,4.56,.105,.394)
            self.box('Ivory',.049,w-.03,3.846,4.577,.112,.249)
            self.condenser(w-1.378,.93)
            self.box('Stone',.53,w-.48,3.45,3.77,.082,.29)
            self.box('Graphite',.63,w-.55,3.18,3.27,.137,.37,True)
            for x in (.827,w-.804):
                self.box('Alu',x-.079,x+.079,0,3.49,.174,.259,True)
            self.box('Curb',.09,.36,.47,.508,.39,.404,True)
        elif side=='right':
            self.convenience()
        elif side=='corner':
            self.pane('Smoked',0,w,0,4.47,.096)
            self.box('Violet',-.014,w+.014,3.707,4.521,.12,.442)
            self.box('Obsidian',-.047,w+.047,3.594,3.711,.1,.573)
        else:
            self.pane('Concrete',0,w,0,4.6,.07)
            for j in range(1,ceil(w/1.35)):
                x=j*w/ceil(w/1.35)
                self.pane('Zinc',x-.007,x+.007,0,4.45,.076)
            for j in range(5):
                z=.47+.83*j
                self.pane('Zinc',0,w,z,z+.011,.078)
        self.facing('Ivory',.715,4.503,h-.89,1.31)
        self.course('Curb',4.46,.08,.216)
        self.course('Zinc',h-.921,.11,.226)
        self.pane('Stone',0,w,h-.833,h-.17,.094)
        self.course('PearlWhite',h-.216,.198,.166)
        self.course('Zinc',h-.041,.065,.189)
        if w<2.1:return
        for i in range(3):
            z=4.56+i*4.18
            if front:
                # Missing upper-left second opening, short upper-right slit.
                for j in range(2):
                    if i==2 and side=='left' and j==0:continue
                    x=w*(.244 if j==0 else .738)
                    slim=i==2 and side=='right' and j==1
                    self.glazed(x-1.11,x+1.11,z+(1.92 if slim else .732),z+3.004,2,False,not slim,'Graphite')
            else:
                n=max(1,round(w/4.21))
                for j in range(n):
                    x=(j+.5)*w/n
                    narrow=(i+j)%3==1
                    half=.432 if narrow else .84
                    self.glazed(x-half,x+half,z+(.974 if narrow else .829),z+2.83,1 if narrow else 2)
        if side in ('east','north'):self.stem(.25,0,h-.96)

    def eg(self,side,eave,h):
        w=self.w
        street=side=='north'
        # Continuous outer skin hides the estimated foundation at sloping
        # pavement edges. The four-sided wall is hosted by the original mass.
        self.pane('Stone',0,w,0,3.06,.065)
        self.course('Graphite',2.694,.524,.219)
        self.facing('Concrete',.617,3.186,eave,.94)
        self.course('Steel',eave-.115,.109,.186)
        if street:
            self.shop(.16,w*.653,4,2,2.677,'Steel','Smoked')
            for j in (0,1,3):
                x=.16+j*(w*.653-.16)/4
                self.pane('Blind',x+.04,x+(w*.653-.16)/4-.043,.214,.303,.152)
            self.box('Frame',w*.122,w*.579,2.602,3.54,.206,.721,True)
            self.box('Steel',w*.122,w*.579,2.551,2.606,.197,.748,True)
            self.text('과천검도관','Obsidian',w*.34,3.087,.78,4.02,.594)
            self.box('Crimson',w*.543,w*.557,2.777,2.937,.722,.776,True)
            self.box('Steel',w*.634,w*.679,0,2.557,.168,.229)
            self.pane('Obsidian',w*.675,w-.32,0,2.682,.088)
            self.box('Concrete',w-.35,w+.042,0,2.767,.067,.312)
            self.pane('Stone',0,w*.271,3.205,eave-.115,.082)
            for i in range(16):
                z=3.43+i*.623
                self.pane('Zinc',0,w*.271,z,z+.019,.094)
            for x in (w*.093,w*.176,w*.269):
                self.pane('Zinc',x-.006,x+.006,3.274,eave-.129,.094)
            for i in range(2):
                z=3.303+3.47*i
                self.glazed(.315*w,.641*w,z+.317,z+2.763,3,True,True,'Graphite')
                self.glazed(.722*w,.906*w,z+1.363,z+2.427,2,False,False,'Graphite')
            for x in (.451*w,.819*w):
                self.glazed(x-.792,x+.792,11.315,12.785,2)
        else:
            for j in range(3):
                z=3.284+j*3.463
                for i in range(3):
                    x=w*(.165+.335*i)
                    narrow=(i==1 and side!='south') or (side=='south' and j==2)
                    dx=.54 if narrow else 1.29
                    self.glazed(x-dx,x+dx,z+(1.061 if narrow else .772),z+2.62,
                                1 if narrow else 2,j==0 and side=='south' and not narrow)
            for i in range(1,ceil(w/1.27)):
                x=i*w/ceil(w/1.27)
                self.pane('Graphite',x-.009,x+.009,0,2.65,.076)
            for j in range(4):
                z=.196+.61*j
                self.pane('Zinc',0,w,z,z+.009,.073)
            if side in ('east','west'):
                self.stem(w-.226,0,eave-.24)
                self.vent(w-.989,w-.476,1.017,1.74)

    def verge(self,samples,eave):
        # Clip the top cladding and its horizontal joints to the new gable.
        for (l,a),(r,b) in zip(samples,samples[1:]):
            if r-l<.001:continue
            if max(a,b)>eave+.02:
                pts=[self.point(u,-.061,z) for u,z in
                     ((l,eave),(r,eave),(r,b),(l,a))]
                if a<eave+.001:pts.pop()
                if b<eave+.001:pts.pop(2)
                self.skin('Concrete',pts)
                for i in range(1,ceil((max(a,b)-eave)/.61)):
                    z=eave+i*.61
                    if z+.01>=max(a,b):continue
                    u,v=l,r
                    if a<z:u=l+(r-l)*(z-a)/(b-a)
                    if b<z:v=l+(r-l)*(a-z)/(a-b)
                    if v-u>.02:self.pane('Zinc',u,v,z-.009,z+.009,.074)
            self.detail('Zinc',[self.point(x,-.099,y)for x,y in
                                ((l,a-.115),(r,b-.115),(r,b+.024),(l,a+.024))])


def _eg_cap(obj,component,outline,eave,h):
    # The longest base edge of the triangulated mass was a diagonal.
    # Naver satellite shows a north-south ridge. Keep the four original
    # ground corners, grade, estimated eave and register peak.
    mesh=obj.data
    x1,y1=outline[0]
    x0,y0=outline[2]
    mid=(x0+x1)/2
    points=[(x,y,t) for t in (0.,eave) for x,y in outline]
    points.extend([(mid,y1,h),(mid,y0,h)])
    walls=[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)]
    peaks=[(4,5,8),(6,7,9)]
    slopes=[(5,6,9,8),(7,4,8,9)]
    mesh.clear_geometry()
    mesh.from_pydata(points,[],[(0,2,1),(0,3,2),*walls,*peaks,*slopes])
    mesh.update()
    roof=component('Roof')
    detail=component('Detail')
    def at(x,y,z):
        return obj.location.x+x,obj.location.y+y,z
    def height(x):
        return h-abs(x-mid)*(h-eave)/(mid-x0)
    def panel(x,y,z):return at(x,y,height(x)+z)
    for side,mat in zip(slopes,('Steel','Zinc')):
        roof(mat,[panel(*points[i][:2],.031) for i in side])
    # Narrow folded zinc edges with a metal fascia at the gables.
    for j in (0,2):
        front=Front(outline[j],outline[j+1],obj,component,None)
        front.verge(((0,eave),(front.w/2,h),(front.w,eave)),eave)
    for x in (x0,x1):
        block(detail,'Zinc',at,x-.104,x+.104,y0-.033,y1+.033,eave-.129,eave+.028)
        for j in range(29):
            y=y0+(j+.5)*(y1-y0)/29
            a,b=sorted((mid,x))
            block(detail,'Alu',panel,a+.044,b-.044,y-.012,y+.012,.031,.057)
    block(detail,'Graphite',at,mid-.081,mid+.081,y0-.068,y1+.068,h+.033,h+.069)
    # Two low rectangular returns and a dark roof-light-like panel.
    # Only the approximate photo silhouettes are known, not their use.
    for v in (.31,.68):
        y=y0+v*(y1-y0)
        block(detail,'Graphite',panel,mid-4.37,mid-3.26,y-.82,y+.82,.046,.235)
        block(detail,'Alu',panel,mid-4.43,mid-3.20,y-.874,y+.874,.234,.281)
    y=y0+.592*(y1-y0)
    block(detail,'Zinc',panel,mid+.78,mid+1.54,y-1.106,y+1.106,.042,.115)
    block(detail,'Smoked',panel,mid+.85,mid+1.47,y-1.03,y+1.03,.114,.132)


def _h7_cap(obj,component,verts,h):
    # The existing flat Roof layer remains. Its northern dark rectangle
    # is a single object. It is not evidence of a panel count or capacity.
    detail=component('Detail')
    def at(x,y,z):return obj.location.x+x,obj.location.y+y,z
    x0,y0,_=verts[20]
    x1,y1,_=verts[24]
    for a,b in ((24,21),(21,20),(20,17),(17,16),(16,10),(10,7),(7,5),(5,4),(4,24)):
        side=Front(verts[a],verts[b],obj,component,None)
        side.box('PearlWhite',0,side.w,h-.092,h+.119,-.126,.019,True)
        side.box('Alu',0,side.w,h+.117,h+.151,-.148,.038,True)
    # White return at the head of the projected circulation strip.
    x,y,_=verts[10]
    end=verts[16][1]
    block(detail,'Frame',at,x+.009,x0+.42,y+.057,end-.058,h+.053,h+.289)
    block(detail,'Curb',at,x+.085,x0+.34,y+.141,end-.142,h+.288,h+.311)
    a=x0+.18*(x1-x0)
    b=a+.55*(x1-x0)
    yc=y0-.255*(y0-y1)
    block(detail,'Zinc',at,a,b,yc-1.26,yc+1.26,h+.068,h+.16)
    block(detail,'Smoked',at,a+.06,b-.06,yc-1.2,yc+1.2,h+.159,h+.19)


def build(obj,component,h,batches):
    k=obj.name
    assert k in KEYS and int(obj['floors'])==4
    for slot in list(batches):
        if slot[0]==k and slot[1] in ('Facade','Trim','Glazing','Entry','Equipment','Sign','Detail'):
            del batches[slot]
    terrain=Pavement(obj)
    v=[tuple(q.co) for q in obj.data.vertices]
    def facade(a,b):return Front(a,b,obj,component,terrain)
    if k==H7:
        assert abs(h-18.205)<.001
        ids=(24,21,20,17,16,10,7,5,4)
        assert all(abs(v[i][2])<.001 for i in ids)
        for a,b,side in zip(ids,ids[1:]+ids[:1],('east','north','left','return','core','return','right','corner','south')):
            facade(v[a],v[b]).dwelling(side,h)
        _h7_cap(obj,component,v,h)
        obj['profile']='h7_palace'
        obj['street_walls']=3
    else:
        assert abs(h-16.3)<.001
        xs,ys,zs=zip(*v)
        outline=((max(xs),max(ys)),(min(xs),max(ys)),(min(xs),min(ys)),(max(xs),min(ys)))
        eave=min(t for t in zs if t>.1)
        assert 13<eave<14 and abs(max(zs)-h)<.001
        for a,b,side in zip(outline,outline[1:]+outline[:1],('north','west','south','east')):
            facade(a,b).eg(side,eave,h)
        for slot in list(batches):
            if slot[:2]==(k,'Roof'):del batches[slot]
        _eg_cap(obj,component,outline,eave,h)
        obj['profile']='eg_building'
        obj['street_walls']=1
