"""Two street-front studies on Gwacheon-daero 6ra-gil.

The lower rings and wall directions follow the municipal meshes. Depth, panel
pitch and the unobserved returns are estimates. See lane6r-review.json.
"""
from math import cos, sin, pi

from frontage_grade import Pavement
from neighbourhood_shops import Front

CORNER, FONTES = KEYS = ('B_13173', 'B_13851')
BASE = {
    CORNER: (23,21,20,16,15,17,10,9,11,4,3,5),
    FONTES: (30,25,27,24,23,19,18,14,13,15,9,8,5,4,3,31),
}
HEIGHT = {CORNER:18.19,FONTES:16.85}


class Face(Front):
    def fluted(self,a,b,lo,hi):
        # Fine striations in the vertical cladding between dark reveals.
        self.pane('Ivory',a,b,lo,hi,.047)
        count=max(1,round((b-a)/.089))
        for j in range(count):
            l=a+(b-a)*j/count
            r=a+(b-a)*(j+1)/count
            self.pane('Curb',l,l+.012,lo,hi,.058)
            self.pane('Building',l+.012,r,lo,hi,.062)
            self.pane('Frame',l+.012,l+.018,lo,hi,.064)

    def rounded(self,angle,lo,hi,r):
        # A rounded outer trim, tangent to both sections at a street corner.
        # Do not cut away registered floor space for an inferred radius.
        start=self.w
        for i in range(9):
            a,b=(i*angle/9,(i+1)*angle/9)
            self.trim('Building',[self.point(start+r*sin(t),-r*cos(t),z)
                                  for t,z in ((a,lo),(b,lo),(b,hi),(a,hi))])

    def window(self,l,r,b,t,split=.69,balcony=False):
        # Separate the small opening sash from the larger fixed panel.
        self.box('Obsidian',l-.071,r+.071,b-.057,t+.058,.068,.109)
        mid=l+split*(r-l)
        for a,c,mat in ((l,mid,'Pane1'),(mid,r,'Pane3')):
            self.sheet(mat,a,c,b,t,.116)
        for x in (l,mid,r):
            self.box('Graphite',x-.031,x+.031,b,t,.113,.182)
        for z in (b,t):
            self.box('Graphite',l-.035,r+.035,z-.034,z+.034,.107,.191)
        self.box('Steel',l-.079,r+.079,b-.104,b-.061,.099,.253,True)
        if balcony:self.rail(l-.052,r+.052,b-.061,.332)

    def corner_post(self,x,width,top,depth):
        self.box('Building',x-width/2,x+width/2,0,top,.021,depth)
        self.foot('Zinc',x-width/2-.007,x+width/2+.007,.184,depth-.004,depth+.012,
                  follow=True,accent=True)


def side(f,light,h):
    # Provisional returns. Only window sizes, no invented shop signs.
    w=f.w
    f.facing('Building' if light else 'Frame',.878,0,h-.118,1.211)
    if w>2.8:
        n=max(1,round(w/3.18))
        for j in range(3):
            base=4.182+3.295*j
            for i in range(n):
                x=(i+.5)*w/n
                hw=min(.203*w/n,.799)
                f.window(x-hw,x+hw,base+.984,base+2.296,.439 if i%2 else .621)
        f.stem(w-.158,.186,h-.078)
    f.pane('Steel',0,w,h-.124,h,.142)


def street(f,idx,h):
    w=f.w
    f.fluted(0,w,0,h-.12)
    f.pane('Graphite',0,w,h-.121,h-.03,.079)
    f.pane('Steel',0,w,h-.033,h,.12)
    if idx in (1,2):
        # The glazed shopfront wraps onto the cadastral corner cut.
        f.shop(.074,w-.067,4 if idx==2 else 3,2 if idx==2 else None,
               3.246,'Obsidian','Pane3')
        f.box('Obsidian',-.017,w+.018,2.32,2.396,.115,.238)
        for j in range(2 if idx==2 else 1):
            x=w*(j+1)/(3 if idx==2 else 2)
            f.box('Graphite',x-.023,x+.023,2.373,3.244,.135,.199)
        f.pane('Obsidian',0,w,3.19,3.739,.193)
        f.box('Obsidian',-.016,w+.017,3.598,3.81,.038,.417)
        # Downlights sit directly in the dark soffit.
        if idx==2:
            for i in range(4):
                x=(i+.5)*w/4
                for z,r,m in ((3.591,.102,'Steel'),(3.583,.074,'Light')):
                    f.detail(m,[f.point(x+r*cos(j*pi/7),-.311-r*sin(j*pi/7),z)
                                for j in range(14)],[(0,j+1,j) for j in range(1,13)])
        # Round vertical trim over the two short bends.
        if idx==1:f.rounded(.796,3.74,h-.093,.144)
    if idx==2:
        for j in range(3):
            z=4.074+3.693*j
            if j==2:f.glazed(.295,w-.45,z+.29,z+2.7,3,accent='Obsidian')
            else:f.window(.31,w-.45,z+.248,z+2.659,.257)
    if idx==1:
        for j in range(3):
            z=4.074+3.693*j
            f.window(.283,w-.279,z+.245,z+2.654,.32)
    if idx==4:
        # The recessed-looking vertical strip has a semicircular lower cap.
        a,b=.374,w-.373
        x=(a+b)/2
        r=(b-a)/2
        for rad,z,d,m in ((r,5.398,.076,'Curb'),(r-.042,5.426,.084,'PearlWhite')):
            f.pane(m,x-rad,x+rad,z,15.01,d)
            pts=[f.point(x+rad*cos(pi+i*pi/24),-d,z+rad*sin(pi+i*pi/24)) for i in range(25)]
            f.skin(m,pts,[(0,i,i+1) for i in range(1,24)])
        for j in range(3):
            z=5.372+3.693*j
            f.glazed(a+.126,b-.127,z,z+1.646,2,accent='Obsidian')
            f.box('Alu',a+.026,b-.025,z-.204,z-.179,.081,.096,True)
        for x in (.744,1.215):
            f.box('Steel',x-.153,x+.153,.387,1.149,.082,.236,True)
            for z in (.426,.644,.862):
                f.box('Graphite',x-.14,x+.14,z,z+.204,.234,.259,True)
                f.pane('Alu',x-.101,x+.105,z+.146,z+.163,.266)


def lightbox(f,cols,top):
    # Confirmed reflective infill with canted eaves. The roof behind this
    # elevation remains on hold, so only project the visible frame and glazing.
    w=f.w
    f.pane('Shade',0,w,0,top(w if cols==3 else w/2),.045)
    f.pane('Graphite',0,w,0,3.387,.072)
    f.pane('Steel',0,w,3.395,3.686,.073)
    for j in range(cols):
        a,b=j*w/cols,(j+1)*w/cols
        f.pane('Pane3' if j%2 else 'Pane1',a+.021,b-.021,3.672,6.447,.117)
        f.box('Alu',a-.028,a+.028,3.55,6.521,.106,.172)
        if j%2==0:f.corner_post(a+.146,.283,6.554,.289)
        for z in (4.061,6.073):
            f.box('Steel',a,b,z,z+.038,.105,.184)
        l=a+(.29 if j==0 else .032)
        r=b-(.293 if j==cols-1 else .032)
        for k,(lo,hi) in enumerate(((6.886,9.693),(9.738,12.941),(12.986,20.))):
            tint=('Pane0','Pane1','Pane2','Pane1','Pane0','Smoked')[(j+2*k)%6]
            f.glass(tint,[f.point(u,-.154,z)for u,z in
                          ((l,lo),(r,lo),(r,min(hi,top(r)-.342)),(l,min(hi,top(l)-.342)))])
        for z in (7.415,9.689,10.225,12.934,13.411):
            if z+.057 < min(top(l),top(r))-.335:
                f.box('Steel',l,r,z,z+.057,.124,.207)
        # Inclined fascia has a wall-facing return, a soffit and a front.
        pts=[f.point(x,d,top(x)+z)for x in (a,b)
             for d,z in ((-.093,-.334),(-.422,-.334),(-.422,0.),(-.093,0.))]
        f.trim('PearlWhite',pts,[(4,5,1,0),(5,6,2,1),(6,7,3,2),(7,4,0,3),(1,2,3,0),(7,6,5,4)])
    f.corner_post(w-.139,.278,6.553,.294)
    f.course('Frame',6.445,.432,.404)
    for i in range(cols+1):
        x=w*i/cols
        if i in (0,cols):
            x=.144 if i==0 else w-.144
            f.box('PearlWhite',x-.144,x+.144,6.843,top(x)-.199,.087,.419)
        else:
            f.box('Alu',x-.03,x+.03,6.859,top(x)-.308,.136,.242)


def build(obj,component,h,batches):
    k=obj.name
    assert k in KEYS and obj['floors']==4 and abs(h-HEIGHT[k])<.001
    ids=BASE[k]
    vertices=obj.data.vertices
    assert all(abs(vertices[i].co.z)<.001 for i in ids)
    assert set(zip(ids,ids[1:]+ids[:1]))=={tuple(p.vertices[:2]) for p in obj.data.polygons if len(p.vertices)==4}
    # Only cladding and openings. The original registered base, heights,
    # roof, out-of-view plant and unverified sign state are retained.
    for slot in list(batches):
        if slot[0]==k and slot[1] in ('Facade','Glazing','Trim','Detail','Entry'):
            del batches[slot]
    ground=Pavement(obj)
    def face(i,stop=None):
        a,b=ids[i],ids[(i+1)%len(ids)] if stop is None else ids[stop]
        return Face(vertices[a].co,vertices[b].co,obj,component,ground)
    for i in range(len(ids)):
        if k==CORNER:
            if i in (5,6):continue
            f=face(i,7 if i==4 else None)
            if i in (1,2,3,4):
                street(f,i,h)
            else:side(f,True,h)
        else:
            if i==12:continue
            f=face(i,13 if i==11 else None)
            if i==7:
                assert abs(f.w-9.812)<.003
                lightbox(f,6,lambda x:h-.032-2.691*abs(1-2*x/f.w))
            elif i==11:
                assert abs(f.w-3.955)<.003
                lightbox(f,3,lambda x:13.94+1.978*x/f.w)
            elif i in (8,9,10):
                f.pane('Graphite',0,f.w,0,h,.048)
                if i==9:
                    for j in range(3):
                        z=3.845+3.309*j
                        f.glazed(.172,f.w-.172,z,z+2.473,1,accent='Obsidian')
            else:side(f,False,h)
    obj['profile']='lane6r_3' if k==CORNER else 'lane6r_23'
    obj['street_walls']=3
