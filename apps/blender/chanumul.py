"""Chanumul-ro 24-6 and 30. Street studies in local EPSG:5186 metres.

RINGS is the ordered set of footline corners in generated/meshes.json.
The sloped-roof building has already been cut by pitched_roof, so use its
resulting ridge vertices without relying on the old polygon indices.
"""
from math import ceil, hypot
from neighbourhood_shops import Front
from frontage_grade import Pavement

GREY, BRICK = KEYS = ('B_11931', 'B_7564')
RINGS = {
    GREY: ((247.386,574.520),(249.886,583.618),(248.211,584.078),
           (248.551,585.426),(232.194,589.815),(231.521,587.230),
           (229.558,587.687),(229.060,585.798),(228.96,585.81),(227.386,579.876)),
    BRICK: ((178.542,507.113),(191.924,522.427),(191.781,524.562),
            (189.670,526.406),(185.969,527.815),(185.580,526.794),
            (179.027,529.287),(172.011,521.258),(171.640,519.140),
            (170.396,512.041),(172.850,509.896),(175.726,507.384))
}


class Wall(Front):
    def __init__(self, a, b, obj, component, paving, roof):
        x, y = obj.location.x, obj.location.y
        super().__init__((a[0]-x, a[1]-y), (b[0]-x, b[1]-y), obj, component, paving)
        # A wall crossing the ridge has two slopes. Avoid coplanar infill
        # through the metal finish, even on the short oblique side faces.
        cap = []
        for u,v,z in roof:
            dx,dy = u-a[0],v-a[1]
            at = dx*self.c+dy*self.s
            if -.001 <= at <= self.w+.001 and abs(dx*self.s-dy*self.c)<.001:
                cap.append((min(self.w,max(0.,at)),z))
        self.cap=sorted(cap)
        assert self.cap[0][0]<.002 and self.cap[-1][0]>self.w-.002
        self.top=min(z for _,z in self.cap)

    def rim(self,mat,lo,hi,d):
        for (a,z),(c,t) in zip(self.cap,self.cap[1:]):
            if c-a<.001:continue
            self.skin(mat,[self.point(a,-d,z-lo),self.point(c,-d,t-lo),
                           self.point(c,-d,t-hi),self.point(a,-d,z-hi)])

    def coat(self,m,b,d):
        for (a,z),(c,t) in zip(self.cap,self.cap[1:]):
            if c-a<.001:continue
            self.skin(m,[self.point(a,-d,b),self.point(c,-d,b),
                         self.point(c,-d,t-.041),self.point(a,-d,z-.041)])

    def masonry(self,m,high):
        # The brick PBR supplies grain; broken rows distinguish the darker
        # and pale units from the clay main field in the office photograph.
        self.pane(m,0,self.w,0,high,.045)
        dz=.082
        for j in range(ceil(high/dz)):
            z=j*dz
            if high-z<.012:continue
            self.pane('Zinc' if m=='Brick' else 'Stone',0,self.w,z+.001,z+.006,.049)
            for i in range(1,ceil(self.w/.246)):
                u=(i-.5*(j%2))*.246
                if u+.007>=self.w:continue
                if m=='Brick' and (i*17+j*11+i*j)%13 in (2,4,8):
                    tint=('DarkBrick','Sand','Rose','Concrete')[(i*17+j*3)%4]
                    self.pane(tint,u+.007,min(u+.245,self.w),z+.007,min(high,z+dz),.05)
                elif (i+j)%3==0:
                    self.pane('Zinc' if m=='Brick' else 'Stone',u,u+.006,z+.007,min(high,z+dz),.05)

    def slit(self,x,w,b,t,mat,split=False):
        a,c=x-w/2,x+w/2
        self.box(mat,a-.101,c+.101,b-.084,t+.111,.021,.114)
        self.pane('Obsidian',a-.054,c+.054,b-.052,t+.057,.12)
        self.sheet('Pane3',a,c,b,t,.135)
        for u in (a,c):
            self.box('Graphite',u-.024,u+.024,b-.05,t+.054,.108,.17,True)
        if split:
            self.box('Graphite',a,c,b+(t-b)*.34,b+(t-b)*.34+.043,.11,.167,True)
        self.box('Alu',a-.084,c+.084,b-.069,b-.033,.078,.219,True)


def showroom(f):
    # Front photographed from the southeast. Upper band follows the prior
    # inferred roof slope; the roof itself is left untouched.
    w=f.w
    left=2.42
    f.masonry('Brick',6.85)
    f.coat('PearlWhite',6.84,.06)
    f.rim('Green',.198,.012,.118)
    f.rim('Frame',.221,.177,.134)
    f.course('Frame',6.74,.115,.182)
    f.shop(.034,left,2,None,3.13,'Obsidian','Pane3')
    f.glazed(.076,left-.032,3.18,6.676,2,accent='Obsidian')
    f.box('Graphite',left-.022,left+.041,0,6.729,.058,.216)
    f.stem(left+.128,.08,6.774,.052)
    bay=(w-left-.16)/6
    for j in range(6):
        x=left+.08+bay*(j+.5)
        # Carry the glazing behind a sloped masonry sill. The taller lintel
        # and horizontal transom remain at a fixed height across the bays.
        a,b=x-.564,x+.564
        f.box('DarkBrick',a-.101,b+.101,0,2.907,.018,.112)
        f.pane('Pane3',a,b,0,2.79,.135)
        for u in (a,b):
            f.box('Graphite',u-.032,u+.032,0,2.842,.105,.187)
        f.foot('Concrete',a-.059,b+.059,.191,.107,.243,follow=True)
        f.foot('Steel',a-.09,b+.09,.232,.124,.233,follow=True,accent=True)
        f.box('Graphite',a,b,.804,.853,.109,.177,True)
        f.box('Graphite',a-.034,b+.034,2.742,2.811,.108,.199,True)
        f.slit(x,1.12,3.733,6.406,'DarkBrick',True)
        f.slit(x,.976,7.095,9.486,'Frame')
        for side in (-1,1):
            u=x+side*.589
            f.box('Ivory',u-.047,u+.047,6.86,9.65,.055,.19)
        f.box('Stone',x-.717,x+.717,6.412,6.488,.06,.2,True)
    center=(w+left)/2
    for mat,depth in (('Ochre',.094),('Frame',.135)):
        f.text('DUNN-EDWARDS PAINTS',mat,center,3.282,depth,11.68,.475)


def glass_corner(f):
    w=f.w
    f.shop(.042,w-.05,3,1,3.119,'Obsidian','Pane3')
    f.glazed(.065,w-.073,3.188,6.661,3,accent='Obsidian')
    f.box('Graphite',0,w,3.083,3.201,.095,.211)
    f.box('Pane2',.061,w-.046,2.894,2.941,.117,1.319,True)
    for x in (.185,w/2,w-.183):
        f.box('Steel',x-.022,x+.022,2.836,2.917,.09,1.336,True)
        f.box('Alu',x-.041,x+.041,2.82,2.963,.122,.241,True)


def painted_wall(f,i):
    if i==0:
        showroom(f)
        return
    w=f.w
    f.pane('Brick',0,w,0,6.842,.046)
    f.coat('PearlWhite',6.831,.058)
    f.rim('Green',.192,.019,.11)
    f.rim('Frame',.219,.172,.139)
    f.course('Frame',6.756,.093,.172)
    if i==11:
        glass_corner(f)
    elif w>3.1:
        count=max(1,round(w/3.56))
        for j in range(count):
            x=(j+.5)*w/count
            for bottom in (1.087,4.245,7.332):
                f.slit(x,.983,bottom,bottom+1.812,'DarkBrick' if bottom<7 else 'Frame')
    if i in (1,7):
        f.stem(.199,.12,9.525,.052)


def downlight(f,x,d,z):
    from math import cos,sin,pi
    for rad,mat,dh in ((.116,'Alu',0),(.094,'Light',-.008)):
        f.detail(mat,[f.point(x+rad*cos(i*pi/8),-d-rad*sin(i*pi/8),z+dh)
                      for i in range(16)],[(0,j,j+1) for j in range(1,15)])


def east_gallery(f):
    w=f.w
    f.masonry('Graphite',13.65)
    f.shop(.376,w-.434,6,5,3.45,'Obsidian','Smoked')
    f.glazed(.448,w-.441,3.768,7.346,6,transom=True,accent='Obsidian')
    for u in (.197,w-.193):
        f.box('Graphite',u-.179,u+.179,0,7.481,.035,.309)
    for z in (3.421,7.412):
        f.course('Graphite',z,.206,.346)
        f.course('Steel',z+.192,.064,.381)
    f.rail(.091,w-.093,7.631,.476)
    for u in (.146,w-.138):
        f.box('Steel',u-.027,u+.027,7.643,8.719,.054,.491,True)
    f.box('Frame',.162,w-.163,9.207,9.254,.107,1.049)
    for j in range(6):downlight(f,.682+(w-1.36)*j/5,.72,9.204)
    # The upper projecting front has a pointed outline. Retain the public
    # horizontal roof and peak; no change of the title's registered height.
    pts=[(.161,9.254),(w-.159,9.254),(w-.159,12.659),(w*.493,13.697),(.161,12.659)]
    f.trim('Graphite',[f.point(x,-d,z) for d in (1.041,.033) for x,z in pts],
           [(0,1,2,3,4)]+[(i,i+5,(i+1)%5+5,(i+1)%5) for i in range(5)])
    f.box('Graphite',.163,w-.164,9.253,12.657,.052,1.043)
    for j in range(35):
        z=9.281+j*.096
        f.pane('Stone',.168,w-.17,z,z+.005,1.048)
    for a,b,n in ((1.161,2.189,1),(4.389,w-.779,3)):
        f.box('Obsidian',a-.071,b+.071,10.275,11.862,1.028,1.077)
        for i in range(n):
            l=a+i*(b-a)/n
            f.sheet('Pane3',l+.026,l+(b-a)/n-.026,10.344,11.794,1.081)
        f.box('Steel',a-.082,b+.082,10.241,10.298,1.06,1.194,True)


def west_entry(f):
    # Western wall looking eastward. The recessed door and drive are only
    # treated as an elevation; they do not change the pedestrian grid.
    w=f.w
    f.shop(.963,2.873,2,0,3.221,'Obsidian','Smoked')
    f.box('Alu',.151,.944,0,3.357,.121,.249)
    f.box('Concrete',.174,.918,.091,2.704,.248,.263)
    f.text('INTREE','Obsidian',.55,1.895,.293,.669,.219)
    f.box('Steel',.31,.783,1.245,1.647,.254,.277,True)
    f.text('24-6','Frame',.541,1.443,.301,.347,.137)
    f.box('Graphite',0,3.076,3.211,3.478,.053,.624)
    f.box('PearlWhite',.134,2.991,3.164,3.219,.095,.615)
    for x in (.611,2.353):
        downlight(f,x,.415,3.163)
    for x in (1.113,w-.501):
        f.box('Obsidian',x-.097,x+.097,5.667,5.984,.092,.254,True)
        f.box('Light',x-.078,x+.078,5.649,5.677,.119,.235,True)
    for j in range(12):
        d=.093+.261*(1-j/12)**2
        x=3.061+.06*j
        f.box('Graphite',x,x+.06,0,13.22,.043,d)


def dark_wall(f,i):
    if i==0:
        east_gallery(f)
    elif i==8:
        f.masonry('Graphite',13.663)
        west_entry(f)
    else:
        w=f.w
        f.pane('Graphite',0,w,0,13.65,.046)
        if i in (4,5,6):
            f.pane('Obsidian',.034,w-.034,0,3.25,.071)
            f.box('Graphite',.03,w-.03,3.214,3.517,.04,.314)
        if w>4.:
            for j in range(1,137):
                f.pane('Stone',0,w,j*.099,j*.099+.005,.053)
            for x in (w*.234,w*.731):
                for z in (4.171,9.967):
                    f.glazed(x-1.144,x+1.144,z,z+1.795,2,accent='Obsidian')
    f.rim('Zinc',.119,.005,.124)


def build(obj,component,h,batches):
    key=obj.name
    assert key in KEYS and abs(h-(13.72 if key==GREY else 12.48))<.001 and obj['floors']==3
    base=RINGS[key]
    ox,oy=obj.location.x,obj.location.y
    points=[(p.co[0]+ox,p.co[1]+oy,p.co[2]) for p in obj.data.vertices]
    bottom=[(x,y) for x,y,z in points if z<.01]
    roof=[p for p in points if p[2]>.01]
    assert all(min(hypot(x-u,y-v) for u,v in bottom)<.002 for x,y in base),key
    for slot in list(batches):
        if slot[0]==key and slot[1] in ('Facade','Trim','Glazing','Detail','Entry'):
            del batches[slot]
    grade=Pavement(obj)
    for i,a in enumerate(base):
        wall=Wall(a,base[(i+1)%len(base)],obj,component,grade,roof)
        (dark_wall if key==GREY else painted_wall)(wall,i)
    obj['profile']='chanumul_intree' if key==GREY else 'chanumul_showroom'
    obj['street_walls']=max(1,obj.get('street_walls',0))
