"""I-PLEX, B_13171. Edge indices from the original cadastral mesh.

The chamfer between 5-gil and Gwacheon-daero carries the parking sign.
The wall across the street from Decentro is clad in long opaque panels.
All bay pitches and storey splits are photographic fits, not register data.
"""

from frontage_grade import Pavement
from xiella import Wall

KEY='B_13171'
BASE=(19,18,17,13,12,11,5,7,4,3)
Z=(0.,4.60,9.08,13.70,17.50,21.30,25.10,28.90,32.49,36.08,39.67,43.835)
PARK_COLOURS=('Ochre','Aqua','Yellow','Lime')


class Face(Wall):
    def __init__(self,obj,component,paving,a,b):
        super().__init__(a,b,obj.location,component,paving)
        self.elevation=component('Elevation')
        self.glass=component('Glazing')

    def sheet(self,mat,l,r,b,t,d):
        self.glass(mat,[self.point(x,-d,z) for x,z in ((l,b),(r,b),(r,t),(l,t))])

    def glazed_base(self,mat,l,r,t,d):
        # A rigid door head over a sill conforming to the pavement.
        # Some mapped paving patches meet the plaza with a sharp step.
        # Split there instead of drawing a sloping sill through the riser.
        def split(a,za,b,zb):
            c=(a+b)*.5
            zc=self.floor(c,d)
            if b-a>.003 and max(abs(za-zc),abs(zb-zc))>.018:
                yield from split(a,za,c,zc)
                yield from split(c,zc,b,zb)
            else:
                yield b,zb
        prev=l
        level=self.floor(l,d)
        data=[(l,level)]
        for end in self.run(l,r)[1:]:
            z=self.floor(end,d)
            data.extend(split(prev,level,end,z))
            prev,level=end,z
        points=[self.point(x,-d,z) for x,level in data for z in (level-.018,t)]
        faces=[(i,i+2,i+3,i+1) for i in range(0,len(points)-2,2)]
        self.glass(mat,points,faces)

    def plinth(self):
        self.pane('Graphite',0,self.w,0,Z[3],.039)
        for x in (0,self.w):
            self.box('Zinc',x-.067,x+.067,0,Z[3],-.04,.252)
        for i in range(1,4):
            z=Z[i]
            self.box('DarkBrick' if i==1 else 'Graphite',0,self.w,z-.179,z+.04,.04,.284)
            self.box('Alu',0,self.w,z-.022,z+.066,.18,.33,True)

    def store(self,a,b,door):
        width=b-a
        n=max(2,round(width/1.42))
        if door:n=max(4,n+n%2)
        center=(a+b)*.5
        base=self.floor(center,.205)
        for j in range(n):
            l,r=a+j*width/n,a+(j+1)*width/n
            moving=door and j in (n//2-1,n//2)
            self.glazed_base('Smoked' if moving else 'Pane1',l,r,3.01,.145)
            self.sheet('Pane0',l,r,3.02,4.49,.152)
            self.box('Steel',l-.033,l+.033,0,4.48,.07,.207)
            if moving:
                u=center+(-.135 if j<n//2 else .135)
                self.box('Alu',u-.022,u+.022,base+.83,base+1.635,.218,.279,True)
                for z in (.87,1.6):
                    self.box('Alu',u-.022,u+.022,base+z-.02,base+z+.02,.145,.255,True)
        self.box('Alu',a,b,2.976,3.064,.151,.221)
        self.box('Stone',a-.105,a+.105,0,4.487,.05,.267)
        if door:
            l,r=center-width/n,center+width/n
            self.foot('Alu',l,r,.019,.141,.315,follow=True,accent=True)
            self.box('Zinc',l,r,base+2.47,base+2.582,.142,.216)
        # Transom film and edge trim. No unreadable tenant names are filled in.
        self.pane('Blind',a+.129,b-.101,3.19,4.26,.2)
        self.box('Frame',a+.095,b-.091,3.155,3.209,.16,.229,True)

    def retail(self,n,doors):
        self.plinth()
        for j in range(n):
            a,b=self.w*j/n,self.w*(j+1)/n
            self.store(a,b,j in doors)
            for i in (1,2):
                lo,hi=Z[i]+.065,Z[i+1]-.18
                tint=('Pane3','Smoked','Pane0','Smoked')[(j+i)%4]
                k=max(2,round((b-a)/1.33))
                for t in range(k):
                    l,r=a+t*(b-a)/k,a+(t+1)*(b-a)/k
                    self.sheet(tint if (t+j)%5 else 'Pane1',l,r,lo,hi,.116)
                    self.box('Steel',l-.028,l+.028,lo,hi,.089,.169)
                self.box('Graphite',a-.091,a+.091,lo,hi,.074,.218)
                self.box('Steel',a,b,lo+.79,lo+.86,.105,.212)
                self.box('Obsidian' if i==1 else 'Graphite',a+.036,b-.036,hi-.98,hi-.015,.128,.267)
                self.box('Alu',a+.031,b-.031,hi-.992,hi-.936,.181,.278,True)

    def screen(self,side,n):
        # Four parking decks with deep, folded fins, coloured edge strips
        # and occasional unfilled ventilation bays.
        for j,tint in enumerate(PARK_COLOURS):
            b,t=Z[j+3]+.069,Z[j+4]-.098
            self.pane('Graphite',0,self.w,b,t,.057)
            for i in range(n):
                a,r=self.w*i/n,self.w*(i+1)/n
                panel=r-a
                gap=(side=='east' and i in ((1,4,8,10),(2,5,7,10),(2,4,8,11),(0,3,5,8))[j])
                self.box('Alu',a-.028,a+.028,b,t,.065,.253)
                count=max(2,round(panel/.39))
                for k in range(count):
                    l=a+k*panel/count+.014
                    u=a+(k+1)*panel/count-.014
                    if gap and k in (1,2):
                        self.pane('Obsidian',l,u,b+.15,t-.12,.083)
                        continue
                    mat=tint if (k==0 or (i%3==0 and k==count-1)) else 'PearlWhite'
                    if side=='east' and k==0 and i%3==1:
                        mat='Ochre' if j%2 else 'Aqua'
                    # The return is a physical lip, not a flat colour decal.
                    pts=[self.point(x,-d,z) for z in (b,t)
                         for x,d in ((l,.122),(l,.225),(u,.225),(u,.146))]
                    self.elevation(mat,pts,[(0,1,5,4),(1,2,6,5),(2,3,7,6)])
            self.box('Graphite',0,self.w,t,t+.141,.038,.269)
            self.box('Alu',0,self.w,t+.088,t+.166,.242,.312,True)

    def glass_top(self,n):
        for j in range(7,10):
            b,t=Z[j]+.066,Z[j+1]-.104
            self.pane('Steel',0,self.w,b,t,.054)
            for i in range(n):
                l=self.w*i/n
                r=self.w*(i+1)/n
                self.sheet(('Pane0','Pane1','Pane0','Pane2','Pane1')[(i*7+j)%5],l,r,b,t,.105)
                self.box('Steel',l-.027,l+.027,b,t,.085,.178)
                self.sheet('Pane3',l+.028,r-.028,b+.13,b+.84,.131)
                if (i+j*3)%5==0:
                    self.box('Shade',l+.127,r-.127,b+.17,b+.74,.129,.172,True)
                    self.sheet('Pane2',l+.169,r-.169,b+.217,b+.695,.181)
            for h in (b+.08,b+.88,t-.039):
                self.box('Zinc',0,self.w,h-.038,h+.038,.101,.202)
            self.box('Graphite',0,self.w,t,t+.163,.04,.257)
            self.box('Alu',0,self.w,t+.128,t+.175,.164,.29,True)

    def cladding(self,b,t,mat,pitch):
        w=self.w
        self.pane(mat,0,w,b,t,.067)
        n=max(1,round((t-b)/pitch))
        m=max(1,round(w/1.72))
        for i in range(1,n):
            z=b+(t-b)*i/n
            self.pane('Zinc',0,w,z-.009,z+.009,.08)
        for i in range(1,m):
            x=w*i/m
            self.pane('Zinc',x-.007,x+.007,b,t,.081)

    def cap(self):
        self.cladding(Z[10]+.066,Z[-1]-.069,'PearlWhite',.62)
        self.box('Frame',0,self.w,Z[-1]-.078,Z[-1],-.055,.178)

    def crown_frame(self):
        # A dark recess behind the open white trim, visible from the west.
        # Keep the register shell and the separately mapped rooftop intact.
        l,r=self.w*.21,self.w*.70
        b,t=Z[10]+.76,Z[-1]-.49
        self.pane('Shade',l,r,b,t,.097)
        for x in (l,r):
            self.box('Frame',x-.157,x+.157,b-.097,t+.115,.088,.373)
        for z in (b,t):
            self.box('PearlWhite',l+.157,r-.157,z-.113,z+.113,.091,.373)
        for i in range(1,5):
            x=l+(r-l)*i/5
            self.box('Zinc',x-.024,x+.024,b+.11,t-.11,.104,.175,True)

    def corner(self):
        w=self.w
        self.box('Crimson',w*.224,w*.776,40.13,43.24,.075,.18,True)
        self.text('P','Frame',w*.5,41.685,.216,w*.412,2.22)
        # Vertical corner louvre and white end caps beside the sign.
        self.box('Graphite',w-.169,w+.065,9.09,28.89,-.082,.285)
        for i in range(51):
            z=9.15+i*.385
            self.box('Alu',w-.224,w+.114,z,z+.094,.184,.423,True)

    def name(self,x):
        self.text('I','Crimson',x-2.56,41.49,.183,.31,1.014)
        self.box('Crimson',x-2.34,x-2.214,41.436,41.562,.081,.209,True)
        self.text('PLEX','Obsidian',x,41.49,.183,3.97,1.014)

    def academy(self):
        self.box('Navy',8.16,22.73,38.01,39.58,.105,.25,True)
        for i,c in enumerate(('Crimson','Yellow','Green','Aqua')):
            self.text('RISE'[i],c,8.7+i*.701,38.76,.31,.682,.814)
        self.text('라이즈','Frame',13.63,38.79,.321,4.29,1.16)
        self.text('어학원','Frame',17.43,38.73,.302,2.93,.721)

    def restaurant(self,side):
        # The name is repeated on the chamfer. The English line wraps onto
        # both long street fronts. No signage is inferred for the rear.
        if side=='corner':
            self.text('샤브올데이','Frame',self.w*.47,8.41,.341,4.08,.764)
            self.box('Green',self.w-.771,self.w-.222,8.18,8.76,.27,.343,True)
            return
        x=8.4 if side=='east' else self.w-8.2
        self.text('Always 365 Fresh','Frame',x,8.411,.323,8.65,.491)
        if side=='east':
            self.text('샤브올데이','Frame',22.1,8.435,.334,4.46,.732)
            self.box('Green',24.46,25.08,8.18,8.75,.265,.334,True)
            self.text('Always 365 Fresh','Frame',31.51,8.411,.326,8.52,.51)
        else:
            self.text('샤브올데이','Frame',10.12,8.435,.334,4.46,.732)
            self.text('Always 365 Fresh','Frame',19.85,8.411,.326,8.52,.51)

    def entrance(self):
        x=self.w*2.5/9
        for u in (x-2.41,x+2.41):
            self.box('Obsidian',u-.132,u+.132,0,4.408,.184,.425)
            self.box('Steel',u-.031,u+.031,0,4.411,.423,.456,True)
        self.box('Obsidian',x-2.54,x+2.54,2.878,4.404,.134,.437)
        self.box('Alu',x-2.54,x+2.54,2.855,2.904,.129,.526,True)
        self.text('I·PLEX','Frame',x,3.644,.495,3.2,.649)
        # Only the generic department is legible on the east side. Do not
        # convert a directory entry into a photographically verified name.
        self.text('치과','Frame',15.8,12.989,.314,2.15,.732)

    def clinic(self):
        for x,title,size in ((4.22,'진심드림내과의원',.704),(11.1,'건강검진',.592),
                            (17.14,'위대장내시경',.592),(24.08,'초음파',.592),
                            (30.28,'만성질환',.592)):
            self.text(title,'Frame',x,13.034,.321,6.21,size)
        for j in (2,4):
            x=(j+.5)*self.w/8
            self.pane('Crimson',x-1.05,x+1.05,3.24,4.167,.215)
            self.text('임대','Frame',x,3.696,.265,1.76,.713)

    def blind(self):
        self.pane('Zinc',0,self.w,0,Z[3],.055)
        self.cladding(Z[3],Z[10]+.066,'Concrete',.96)
        for z in Z[1:10]:
            self.box('Steel',0,self.w,z-.13,z+.02,.058,.175)
            self.pane('Alu',0,self.w,z+.19,z+.241,.126)
        self.cap()


def build(obj,component,h,batches):
    assert obj.name==KEY and abs(h-Z[-1])<.001 and obj['floors']==10
    v=[tuple(p.co) for p in obj.data.vertices]
    assert len(v)==20 and all(abs(v[i][2])<.001 for i in BASE)
    assert set(zip(BASE,BASE[1:]+BASE[:1]))=={
        tuple(p.vertices[:2]) for p in obj.data.polygons if len(p.vertices)==4}
    for slot in list(batches):
        if slot[0]==KEY and slot[1] in ('Facade','Elevation','Glazing','Entry','Trim','Detail'):
            del batches[slot]
    p=Pavement(obj)
    def face(a,b):
        return Face(obj,component,p,v[a],v[b])
    # The three southern segments differ in angle by less than 0.02 degrees.
    # Constrain the fit to their actual surveyed end points.
    south=face(12,7)
    for i in (11,5):
        assert abs((v[i][0]-v[12][0])*south.s-(v[i][1]-v[12][1])*south.c)<.005
    east=face(4,3)
    corner=face(7,4)
    west=face(18,17)
    for wall,side,n,doors,bays in (
        (south,'south',8,(0,2,5,7),11),(east,'east',9,(2,4,6),12),
        (corner,'corner',1,(),1),(west,'west',7,(5,),9)):
        wall.retail(n,doors)
        wall.screen(side,bays)
        wall.glass_top(round(wall.w/1.55))
        wall.cap()
    west.crown_frame()
    corner.corner()
    east.name(10.7)
    south.name(south.w-10.7)
    east.academy()
    east.entrance()
    south.clinic()
    for wall,side in ((east,'east'),(south,'south'),(corner,'corner')):
        wall.restaurant(side)
    for a,b in ((19,18),(3,19),(17,13),(13,12)):
        face(a,b).blind()
    obj['profile']='iplex'
    obj['parkingBands']=4
    obj['front_grade_estimate']=True
