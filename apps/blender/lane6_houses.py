"""Two distinct four-storey houses at 35 and 46 Gwacheon-daero 6ra-gil.

All wall runs follow survey vertices. Trim, window dimensions, stairs and
the street-facing roof details are visual estimates. Preserve both shells.
"""
from math import ceil,cos,sin,pi

from neighbourhood_shops import Front
from frontage_grade import Pavement

SUN,CASA=KEYS=('B_13272','B_12191')
HEIGHT={SUN:16.50,CASA:18.013}
BASE={SUN:(5,21,20,16,15,10,9,11,17,4,3),
      CASA:(17,15,14,10,9,4,3,5,11)}


class Wall(Front):
    def corner_post(self,x,w,top,d):
        self.box('Building',x-w*.5,x+w*.5,0,top,.052,d)
        self.foot('Stone',x-w*.5,x+w*.5,.137,d,d+.014,follow=True,accent=True)

    def masonry(self,h,light=False):
        # The pale shop corner is finer than the buff horizontal
        # masonry on the riverside house. Keep the ground seam on grade.
        mat='WhiteBrick' if light else 'Ivory'
        self.pane(mat,0,self.w,0,h-.054,.024)
        if self.w>.52:
            n=round((h-.12)/(.093 if light else .116))
            for j in range(n):
                z=.096+j*(h-.13)/n
                self.pane('Concrete' if light else 'Sand',0,self.w,z,z+.007,.031)
        self.pane('Graphite',0,self.w,h-.067,h,.048)

    def sash(self,l,r,b,t,vent=.68):
        # Dark return reveals and the small opening casement.
        w=r-l
        self.box('Obsidian',l-.068,r+.068,b-.074,t+.064,.034,.104)
        m=l+vent*w
        for a,c,color in ((l,m,'Pane1'),(m,r,'Pane3')):
            self.sheet(color,a+.012,c-.012,b,t,.128)
        for x in (l,m,r):
            self.box('Graphite',x-.027,x+.027,b-.021,t+.029,.109,.188)
        for z in (b,t):
            self.box('Obsidian',l-.049,r+.049,z-.034,z+.034,.096,.212)
        a,c=(l,m) if vent<.5 else (m,r)
        self.box('Graphite',a,c,b+.422,b+.466,.114,.174)
        self.box('Steel',l-.073,r+.073,b-.091,b-.049,.087,.243,True)

    def arc(self,x,r,spring,door):
        # Two stepped arch bands. The outer pale ring is made up of
        # separate voussoirs seated over the dark semicircular fanlight.
        n=46 if door else 20
        def p(i,radius,d):
            return self.point(x+radius*cos(i*pi/n),-d,spring+radius*sin(i*pi/n))
        for a,b,d,m in ((r-.02,r+.045,.184,'Obsidian'),
                        (r+.045,r+.115,.157,'Concrete'),
                        (r+.115,r+.21,.209,'Building')):
            vertices=[p(i,s,d) for i in range(n+1)for s in (a,b)]
            self.trim(m,vertices,[(i,i+1,i+3,i+2)for i in range(0,2*n,2)])
        for j in range(n):
            for a,b,d in ((r+.047,r+.114,.174),(r+.119,r+.204,.217)):
                face=[p(i,s,z)for i,s,z in ((j+.035,a,d),(j+.035,b,d),
                                             (j+.958,b,d),(j+.958,a,d))]
                self.detail('WhiteBrick' if j%4 else 'Building',face)
            for radius,near,far in ((r+.114,.155,.219),(r+.203,.021,.215)):
                self.trim('Building',[p(j,radius,near),p(j+1,radius,near),
                                      p(j+1,radius,far),p(j,radius,far)])
        self.glass('Smoked',[p(i,r,.132)for i in range(n+1)],[(0,i,i+1)for i in range(1,n)])
        self.box('Graphite',x-.028,x+.028,spring,spring+r,.151,.19)
        self.box('Obsidian',x-r,x+r,spring-.041,spring+.023,.153,.208)
        bottom=0 if door else spring-1.17
        for sign in (-1,1):
            a=x+sign*r
            self.box('Obsidian',a-.038,a+.038,bottom,spring,.092,.185)
            self.box('Building',a+sign*.14-.052,a+sign*.14+.052,bottom,spring,.038,.216)
        if not door:
            self.sash(x-r+.037,x+r-.037,bottom,spring-.054,.49)
            return
        for a,b in ((-1,-.608),(-.608,.608),(.608,1)):
            self.pane('Smoked',x+a*r,x+b*r,0,spring-.032,.132)
        for a in (x-.608*r,x+.608*r):
            self.box('Obsidian',a-.036,a+.036,0,spring-.017,.156,.236)
        for a,b in ((x-r,x-.608*r),(x+.608*r,x+r)):
            self.box('Graphite',a,b,.793,.844,.127,.207,True)
        self.foot('Concrete',x-r-.124,x+r+.124,.035,.106,.39,accent=True,follow=True)
        self.foot('Obsidian',x-r,x+r,.086,.141,.229,accent=True,follow=True)
        self.box('Alu',x-.565*r-.014,x-.565*r+.014,0,spring-.086,.229,.265,True)
        _handle(self,x,1.128)
        self.text('Sunhaus','Frame',x,1.131,.239,.57,.132)
        z=spring+r+.427
        self.box('Steel',.148,x-.073,z+.319,z+.337,.047,.088,True)
        self.box('Steel',x-.01,x+.01,z,z+.254,.047,.079,True)
        self.box('Obsidian',x-.155,x+.155,z-.098,z+.085,.092,.186,True)
        self.box('Sand',x-.131,x+.131,z-.064,z+.066,.186,.201,True)



def _joints(f,height,pitch,length):
    """Staggered light vertical mortar joints on the documented elevations."""
    count=round((height-.12)/pitch)
    stride=(height-.13)/count
    for i in range(min(count-1,round(5.09/pitch))):
        y=.103+i*stride
        x=length*(.5 if i%2 else 1.)
        while x<f.w-.013:
            f.pane('Concrete' if pitch<.1 else 'Sand',x,x+.007,y,y+stride-.008,.033)
            x+=length


def _handle(f,x,z):
    """Raised pull with two stand-offs, separate from the full-height stile."""
    a=x-.424
    for level in (z-.436,z+.443):
        f.box('Obsidian',a-.026,a+.026,level-.023,level+.023,.131,.32,True)
        f.box('Brass',a-.029,a+.029,level-.017,level+.017,.304,.359,True)
    for j in range(10):
        pts=[]
        for k,h in ((j,z-.493),(j+1,z-.493),(j+1,z+.498),(j,z+.498)):
            t=k*pi/5
            pts.append(f.point(a+.019*cos(t),-.345+.019*sin(t),h))
        f.detail('Brass' if j not in (6,7) else 'Ivory',pts)
    f.box('Graphite',x-.567,x+.547,2.014,2.071,.142,.194,True)
    f.box('Alu',x+.351,x+.535,1.962,2.014,.164,.231,True)
    # Bricks turning the arch continue vertically to the threshold.
    for sign in (-1,1):
        for dx,width,far in ((.968,.071,.17),(1.047,.085,.222)):
            l,r=sorted((x+dx*sign,x+(dx+width)*sign))
            floor=f.floor((l+r)/2,far)
            n=max(1,round((2.119-floor)/.096))
            for k in range(n):
                lo=floor+(2.119-floor)*k/n
                f.pane('Building' if k%5 else 'PearlWhite',l,r,lo+.003,
                       floor+(2.119-floor)*(k+1)/n-.004,far+.004)
    f.foot('Graphite',x-.584,x+.584,.098,.229,.249,follow=True,accent=True)
    # Bent conduit seen in the close oblique photo, above the wall light.
    for i in range(6):
        t,u=i*pi/12,(i+1)*pi/12
        f.detail('Steel',[f.point(x-.073+r*cos(a),-.093,3.716+r*sin(a))
                          for a,r in ((t,.063),(t,.084),(u,.084),(u,.063))])
    for j in (.377,.984,1.54):
        f.box('Graphite',j-.015,j+.015,3.755,3.804,.067,.105,True)


def _condensers(p):
    # Shallow relief in the parking shadow; neither the actual depth nor
    # the rear support is visible. Retain the GIS wall as collision surface.
    x=2.982
    y=p.floor(x,.18)+.128
    for level in (y,y+.719):
        p.box('Steel',x-.582,x+.584,level-.039,level+.013,.059,.241,True)
        p.box('Building',x-.519,x+.519,level+.012,level+.668,.111,.207,True)
        p.box('Graphite',x+.271,x+.294,level+.056,level+.619,.204,.215,True)
        fan=x-.113
        z=level+.341
        circle=[p.point(fan+.284*cos(i*pi/14),-.218,z+.284*sin(i*pi/14)) for i in range(28)]
        p.detail('Zinc',circle,[(0,i,i+1)for i in range(1,27)])
        for j in range(-7,8):
            span=(.283**2-(j*.037)**2)**.5
            p.box('Alu',fan-span,fan+span,z+j*.037-.005,z+j*.037+.005,.217,.231,True)
        for j in (-1,1):
            a=fan+j*.131
            p.box('Concrete',a-.008,a+.008,z-.245,z+.245,.23,.242,True)
        for j in range(6):
            low=level+.147+j*.052
            p.box('Alu',x+.331,x+.473,low,low+.009,.209,.222,True)


def _river_lights(f):
    """Narrow operable lights and fixed centre pane behind the deep reveals."""
    for base in (4.426,7.763):
        b,t=base+.381,base+2.523
        for a,c in ((3.771,4.322),(6.192,6.752)):
            f.sheet('Smoked',a,c,b+.023,t-.032,.141)
            for x in (a,c):
                f.box('Obsidian',x-.022,x+.022,b,t,.143,.195,True)
            for z in (b+.49,t-.382):
                f.box('Graphite',a,c,z-.025,z+.024,.152,.197,True)
            f.box('Steel',a+.045,a+.065,b+.888,b+1.037,.181,.211,True)
        f.sheet('Pane3',4.353,6.165,b+.026,t-.041,.143)
    # Recessed dark belt crossing the diagonal upper light, and a narrow
    # ventilator beneath its higher corner. The aperture follows the slope.
    f.box('Obsidian',1.169,4.934,13.788,13.856,.219,.243,True)
    f.box('Graphite',1.178,4.922,14.238,14.308,.22,.236,True)
    f.box('Obsidian',4.233,4.293,14.289,16.216,.157,.212,True)
    f.box('Graphite',4.246,4.896,15.847,15.907,.164,.217,True)
    f.box('Steel',4.715,4.756,15.492,15.636,.18,.236,True)
    for j in range(4):
        s=6.166+1.171*j
        f.box('Steel',s-.028,s+.028,14.221,15.384,.154,.192,True)
    # Glazed ground-floor transom and dark sliding tracks.
    for i in range(5):
        a=.294+(f.w-.597)*i/5
        b=.294+(f.w-.597)*(i+1)/5
        f.sheet('Pane3',a+.042,b-.041,2.613,3.422,.151)
        f.box('Steel',a+.045,b-.044,3.398,3.447,.163,.211,True)
        f.box('Obsidian',a-.037,a+.037,2.522,3.488,.137,.227,True)
    f.box('Obsidian',.255,f.w-.237,3.474,3.581,.13,.214,True)


def _cafe(f):
    w=f.w
    # Two pale fabric awnings over separate large bays, thin dark lintel
    # and exposed black arms. Lettering follows the facade, not a decal.
    for i in range(2):
        l=.89+i*4.178
        r=l+4.146
        f.pane('Obsidian',l-.031,r+.031,0,3.564,.071)
        f.pane('Smoked',l,r,0,3.363,.094)
        f.foot('Graphite',l,r,.099,.081,.145,follow=True,accent=True)
        for j in range(2):
            x=l+.012+j*2.056
            f.sheet('Blind' if i==0 else 'Sand',x+.035,x+2.019,.622 if i==0 else 1.766,3.318,.117)
        for x in (l,r):
            f.box('Graphite',x-.031,x+.031,0,3.51,.078,.171)
            f.box('Steel',x-.021,x+.021,2.918,2.954,.108,1.102,True)
        f.box('Obsidian',l-.067,r+.065,3.374,3.489,.078,.259,True)
        f.detail('Ivory',[f.point(x,-d,z) for x,d,z in
                          ((l,1.132,2.902),(r,1.132,2.902),(r,.14,3.421),(l,.14,3.421))])
        # The two folds meet above the shared pale post. The leading
        # edge is thinner than the canopy represented in the first study.
        f.box('Sand',l,r,2.661,2.913,1.111,1.136,True)
        f.box('Ivory',l+.017,r-.017,2.678,2.901,1.136,1.145,True)
        for a in (l+.026,r-.044):
            f.detail('Zinc',[f.point(x,-d,z)for x,d,z in
                     ((a,1.14,2.909),(a+.022,1.14,2.909),(a+.022,.141,3.429),(a,.141,3.429))])
        for a in (l+.29,r-.29):
            f.box('Zinc',a-.033,a+.033,3.361,3.477,.064,.31,True)
        f.box('Graphite',l+.012,r-.012,3.398,3.461,.149,.249,True)
        f.box('Steel',l+2.06,l+2.079,.067,3.315,.102,.132,True)
        f.text('Sunhaus','Stone',(l+r)/2,2.786,1.164,.557,.111)
        f.box('Graphite',l,r,2.621,2.669,1.115,1.148,True)
    f.box('Building',4.937,5.164,0,3.364,.101,.173,True)
    f.box('Blue',w-.604,w-.293,1.223,1.489,.082,.146,True)
    f.text('46','Frame',w-.456,1.351,.167,.219,.103)
    for j in range(3):
        z=4.037+j*3.391
        f.sash(.886,2.966,z+.439,z+2.57,.706)
        f.sash(8.173,9.995,z+.773,z+2.286,.425)
        if j==1:f.arc(6.155,.437,z+1.813,False)
        else:
            f.glazed(5.669,6.644,z+(.831 if j==0 else 1.487),z+2.277,1,accent='Graphite')


def summer(walls):
    # The cafe wraps the diagonal face between the parking return and
    # sunlit awnings. No inferred duplicate entry in the long display wall.
    f=walls[21]
    assert 3.77<f.w<3.81
    f.arc(f.w*.5,.927,2.119,True)
    for j in range(3):
        z=4.047+j*3.391
        f.sash(.917,f.w-.924,z+.79,z+2.261,.493)
    _cafe(walls[20])
    for i in (5,21,20):_joints(walls[i],16.5,.093,.306)
    p=walls[5]
    p.pane('Shade',.013,4.086,0,3.658,.064)
    p.shop(4.454,p.w-.125,4,None,3.627,'Graphite','Smoked')
    p.box('Obsidian',4.421,p.w-.086,2.574,2.641,.134,.227,True)
    p.box('Concrete',3.642,p.w-.068,3.609,3.771,.072,.264,True)
    _condensers(p)
    p.box('Concrete',3.694,4.449,0,3.683,.055,.211)
    for x in (4.562,p.w-.162):
        for j in range(6):
            p.box('Yellow' if j%2 else 'Graphite',x-.033,x+.033,.062+.148*j,.2+.148*j,.216,.277,True)
    # Round the visible brick returns without altering the GIS chamfer.
    for obj in (p,f):
        for j in range(9):
            a,b=(j*pi/36,(j+1)*pi/36)
            def corner(t,top):
                x,d=obj.w+.207*sin(t),.207*cos(t)
                return obj.point(x,-d,14.063 if top else obj.floor(x,d)-.018)
            obj.trim('WhiteBrick',[corner(a,False),corner(b,False),corner(b,True),corner(a,True)])
    for j in range(3):
        z=4.027+3.391*j
        p.sash(.725,3.067,z+.459,z+2.53,.716)
        p.sash(4.854,6.156,z+.831,z+2.188,.41)
    for i in (15,10,17,3):
        o=walls[i]
        for j in range(3):
            z=4.027+3.391*j
            n=max(1,round(o.w/4.5))
            for index in range(n):
                x=o.w*(index+.5)/n
                o.glazed(x-.816,x+.816,z+.798,z+2.273,2,accent='Graphite')


def _gable(f,points,depth,mat):
    f.skin(mat,[f.point(x,-depth,z) for x,z in points],
           [(0,j,j+1) for j in range(1,len(points)-1)])


def _west(o):
    # Street side. Preserve the shadow line below the wide cantilever.
    w=o.w
    assert 11.18<w<11.20
    o.pane('Shade',0,w,0,3.937,.068)
    o.shop(.161,3.241,2,1,3.289,'Obsidian','Smoked')
    o.shop(4.165,w-.373,4,None,3.476,'Graphite','Pane3')
    o.box('Graphite',.144,w-.033,2.41,2.513,.146,.285)
    o.box('Steel',0,w,3.667,3.92,.146,.734)
    for x in (3.663,w-.291):
        o.corner_post(x,.473,3.716,.332)
        for j in range(4):
            z=.232+j*.852
            for dx in (-.148,.148):
                o.pane('Concrete',x+dx-.014,x+dx+.014,z,z+.03,.343)
    o.box('Graphite',3.491,3.823,1.076,1.401,.332,.351,True)
    o.text('35','Frame',3.659,1.235,.362,.226,.166)
    for z in (4.43,7.823):
        o.sash(.702,2.432,z+1.02,z+2.321,.714)
        o.sash(3.207,6.31,z+.46,z+2.578,.79)
        o.sash(7.276,9.682,z+.978,z+2.31,.365)
    o.glazed(1.483,2.547,11.851,14.422,1,accent='Graphite')
    o.glazed(4.47,6.139,12.597,13.207,1,accent='Graphite')
    o.glazed(6.713,10.446,12.07,13.999,2,accent='Graphite')
    # Pentagonal opening and linear balustrade in the gable.
    _gable(o,[(3.582,14.691),(6.68,14.691),(6.68,16.264),(5.1,16.793),(3.582,15.976)],.118,'Obsidian')
    _gable(o,[(3.725,14.806),(6.55,14.806),(6.55,16.134),(5.094,16.644),(3.725,15.834)],.15,'Pane3')
    o.rail(3.704,6.579,14.771,.287)


def _east(f):
    # Waterside. The dark transom and mullion count can be distinguished
    # from the contractor's exterior image and the later interior view.
    w=f.w
    f.shop(.294,w-.303,5,None,3.532,'Graphite','Smoked')
    f.box('Obsidian',.269,w-.23,2.512,2.589,.18,.242)
    for z in (4.426,7.763):
        f.sash(1.124,2.868,z+.975,z+2.259,.674)
        f.sash(3.75,6.771,z+.381,z+2.523,.191)
        f.sash(7.649,9.846,z+.963,z+2.331,.325)
    # A two-level asymmetric bay ending below the slope of the zinc cap.
    _gable(f,[(1.041,11.16),(5.042,11.16),(5.042,16.942),(1.041,14.563)],.091,'Graphite')
    _gable(f,[(1.193,11.294),(4.889,11.294),(4.889,16.675),(1.193,14.45)],.145,'Pane3')
    for a in (1.818,4.234):
        f.box('Obsidian',a-.037,a+.037,11.232,14.062,.147,.207)
        f.box('Graphite',a-.514 if a<3 else a,a if a<3 else 4.91,12.415,12.471,.149,.204)
    f.box('Steel',1.153,4.938,13.792,14.299,.156,.222)
    f.glazed(5.848,6.461,11.921,13.461,1,accent='Graphite')
    f.sash(7.281,9.973,11.884,13.601,.26)
    for j in range(4):
        x=6.17+j*1.171
        f.sheet('Pane2',x+.02,x+1.151,14.263,15.327,.149)
        f.box('Steel',x-.013,x+.013,14.156,15.354,.143,.177,True)
    f.box('Alu',6.151,10.85,15.296,15.337,.12,.191,True)


def casa(walls):
    _west(walls[14])
    _east(walls[9])
    _river_lights(walls[9])
    for i in (9,10,14):_joints(walls[i],18.013,.116,.374)
    # High-level glazing and the lower solid rail of the western opening.
    a=walls[14]
    a.box('Obsidian',3.658,6.608,15.641,15.717,.153,.218,True)
    for x in (4.664,5.626):
        a.box('Graphite',x-.028,x+.028,14.786,15.711,.158,.232,True)
    for x in (3.684,6.575):
        a.box('Steel',x-.037,x+.037,14.689,15.902,.185,.282,True)
    for z in (4.43,7.823):
        a.box('Obsidian',7.265,9.69,z+1.935,z+2.002,.149,.205,True)
        a.box('Graphite',3.175,6.343,z+.424,z+.467,.164,.231,True)
    # The construction portfolio shows four small windows and two
    # drainpipes by the vertical folded-metal strip on the north wall.
    north=walls[15]
    for j in range(4):
        z=.893+3.636*j
        north.glazed(.717,1.718,z,z+1.662,1,accent='Graphite')
    north.stem(.228,.137,17.42,.044)
    walls[4].stem(3.581,.137,14.283,.044)
    for i in (3,5,11):
        o=walls[i]
        o.pane('DarkBrick',0,o.w,0,17.698,.169)
        n=ceil(o.w/.156)
        for j in range(n):
            x=(j+.5)*o.w/n
            o.pane('Graphite',x-.015,x+.015,0,17.67,.194)
    p=walls[10]
    p.pane('Shade',0,10.378,0,3.704,.089)
    for x in (.211,3.882,7.305,10.224):
        p.corner_post(x,.358,3.759,.267)
    for j in range(3):
        z=4.309+j*3.462
        p.glazed(4.522,5.38,z+.74,z+1.785,1,accent='Graphite')
        if j<2:p.glazed(9.792,10.687,z+.599,z+1.684,1,accent='Graphite')
    p.glazed(5.873,7.04,11.91,14.289,1,accent='Graphite')
    for x in (3.618,10.864,13.682):p.stem(x,.104 if x>13 else 3.7,14.016,.039)
    p.box('Sand',3.625,13.684,3.878,3.954,.077,.131,True)
    p.box('Zinc',3.61,10.926,3.89,3.937,.134,.183,True)
    for x in (4.515,9.83):
        for z in (6.086,9.548):
            p.box('Steel',x+.152,x+.658,z-.017,z+.041,.06,.237,True)
    for z in (3.722,7.371,10.981,14.581):
        north.box('Steel',.691,1.739,z-1.155,z-1.099,.09,.251,True)


def build(obj,component,h,batches):
    key=obj.name
    assert key in KEYS and obj['floors']==4 and abs(HEIGHT[key]-h)<.001
    ring=BASE[key]
    pairs=list(zip(ring,ring[1:]+ring[:1]))
    assert set(pairs)=={tuple(f.vertices[:2]) for f in obj.data.polygons if len(f.vertices)==4}
    for slot in list(batches):
        if slot[0]==key and slot[1] in ('Facade','Trim','Glazing','Entry'):
            del batches[slot]
    ground=Pavement(obj)
    pts=[v.co for v in obj.data.vertices]
    walls={i:Wall(pts[i],pts[j],obj,component,ground) for i,j in pairs}
    for o in walls.values():o.masonry(h,key==SUN)
    if key==SUN:summer(walls)
    else:casa(walls)
    obj['profile']='sunhaus_46' if key==SUN else 'casabella_35'
    obj['street_walls']=3 if key==SUN else 4
    obj['front_grade_estimate']=True
