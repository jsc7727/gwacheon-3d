"""Two observed return walls of Gwacheon-daero 6na-gil.

Coordinates are metres in the shared ENU frame. Keep all surveyed edges, the
grade datum, the shell, plinth and roof. A sharp splay and an eight-facet
round corner need different shop glazing and different panel joints.
"""
from math import ceil

from frontage_grade import Pavement
from gail_houses import remove_old
from lane6_shops import Street

TWENTY, ELEVEN = KEYS = 'B_14111', 'B_13091'
HEIGHT = {TWENTY:15.25, ELEVEN:18.9}
# Left to right while facing the wall. No. 78-11 starts with two nearly
# collinear segments. The source vertex at 160.381, -115.958 is retained.
RUN = {
    TWENTY: ((5.267,-177.498),(-4.883,-172.096),(-6.984,-172.716)),
    ELEVEN: ((161.387,-114.075),(160.381,-115.958),(157.116,-122.067),
             (157.012,-122.466),(156.973,-122.876),(157.001,-123.287),
             (157.094,-123.688),(157.25,-124.069),(157.466,-124.42),
             (157.735,-124.731),(158.051,-124.996)),
}


class Corner(Street):
    """Mitred projection of cladding, drip edges and curved-shop transoms."""
    left = right = 0.

    def join(self, other):
        cross = self.a*other.b-self.b*other.a
        self.right = other.left = cross/(1.+self.a*other.a+self.b*other.b)

    def span(self, depth):
        return -depth*self.left, self.w+depth*self.right

    def band(self, material, bottom, top, depth, near=.046):
        def ends(d,z):
            return [self.p(x,d,z) for x in self.span(d)]
        vs=[]
        for z in (bottom,top):
            vs.extend(ends(depth,z)+ends(near,z)[::-1])
        self.trim(material,vs,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(2,3,7,6),
                               (1,2,6,5),(3,0,4,7)])

    def sash(self,l,r,b,t,portions):
        # Black perimeter, dark inset, separate narrow ventilator and sill.
        self.panel('Shade',l-.044,r+.044,b-.038,t+.034,.109)
        self.box('Alu',l-.061,r+.061,.12,.251,b-.079,b-.025)
        self.box('Steel',l-.073,r+.073,.241,.256,b-.093,b-.047)
        self.box('Graphite',l-.058,r+.058,.072,.225,t-.028,t+.046)
        ticks=[l]+[l+q*(r-l) for q in portions]+[r]
        for i,(a,c) in enumerate(zip(ticks,ticks[1:])):
            self.panel('Pane0' if c-a>.96 else 'Pane3',a+.026,c-.026,
                       b+.045,t-.032,.133,self.glass)
            if c-a<.84:
                self.box('Steel',a+.032,c-.032,.125,.186,b+.548,b+.591)
                self.box('Alu',a+.078,a+.097,.174,.23,b+.84,b+1.024)
                for y in (b+.142,t-.214):
                    self.box('Graphite',c-.067,c-.022,.173,.198,y,y+.106)
        for x in ticks:
            self.box('Obsidian',x-.033,x+.033,.084,.195,b-.027,t+.024)
        self.box('Obsidian',l-.029,r+.029,.117,.217,b-.033,b+.042)

    def guard(self,l,r,z):
        # Mounted on the reveal. It is not a walkable balcony.
        n=ceil((r-l)/.115)
        for x in (l+.032,r-.032):
            for level in (z+.102,z+.926):
                self.box('Graphite',x-.028,x+.028,.148,.325,level,level+.053)
        for i in range(n+1):
            x=l+i*(r-l)/n
            a=.017 if i%5==0 else .009
            self.box('Obsidian',x-a,x+a,.289,.318,z+.05,z+.969)
        for level in (z+.064,z+.929):
            self.box('Graphite',l-.019,r+.019,.273,.338,level,level+.055)

    def course(self, l, r, b, t, rows, cols, material):
        self.panel('Zinc',l,r,b,t,.049)
        for j in range(rows):
            z=b+j*(t-b)/rows
            for i in range(cols):
                x=l+i*(r-l)/cols
                self.panel(material,x+.005,x+(r-l)/cols-.005,z+.005,
                           b+(j+1)*(t-b)/rows-.005,.071+.001*((i+3*j)%3))

    def panel_return(self,h,head,split,mat,rows):
        # Keep the corner curve on the original georeferenced facets.
        self.course(*self.span(.071),head,h-.119,rows,1,mat)
        self.band('Zinc',h-.147,h-.084,.201)
        self.band('Alu',h-.09,h-.018,.231)
        self.band('Graphite',head-.125,head+.023,.215)
        l,r=self.span(.153)
        self.skirt('Smoked',l,r,split,.153,self.glass)
        self.panel('Pane1',l,r,split,head-.105,.153,self.glass)
        self.band('Obsidian',split-.027,split+.034,.193,.141)
        self.pier('Graphite',l-.02,l+.02,head-.108,.205)
        self.pier('Graphite',r-.02,r+.02,head-.108,.205)

    def wrap_film(self,l,r):
        # Only the visible orange/red area is modelled. Lettering is unreadable.
        count=ceil((r-l)/.148)
        v=[]
        for j in range(count+1):
            x=l+j*(r-l)/count
            z=self.grade(x,.16)
            v.extend((self.p(x,.159,z+.088),self.p(x,.159,z+.619)))
        self.trim('Ochre',v,[(i,i+2,i+3,i+1) for i in range(0,2*count,2)])


def north(front,corner,h):
    w=front.w
    # The left opening is obscured in both June views; model a shallow
    # recess in the public outline, without inferring a walk-through.
    front.skirt('Shade',0,w,3.791,.033)
    for l,r in ((.008,.295),(2.438,2.826)):
        front.lower('Concrete',l,r,3.589,3.721,.283)
    front.box('Stone',.284,2.456,.054,.261,3.046,3.61)
    front.box('Graphite',.286,2.457,.043,.286,3.029,3.075)
    front.shop(2.856,w-.031,3.577,7,2.453,(1,2))
    step=(w-.031-2.856)/7
    for j in range(7):
        x=2.856+j*step
        front.wrap_film(x+.031,x+step-.031)
    front.band('Graphite',3.509,3.658,.222)
    front.course(*front.span(.071),3.626,h-.128,16,12,'Curb')
    front.band('Zinc',h-.147,h-.084,.201)
    front.band('Alu',h-.09,h-.018,.231)
    for i in range(3):
        z=4.416+i*3.522
        front.sash(.695,3.145,z+.29,z+2.363,(.762,))
        front.sash(4.072,7.551,z+.087,z+2.369,(.214,.786))
        front.sash(9.431,10.682,z+.578,z+2.267,(.5,))
    corner.panel_return(h,3.626,2.453,'Curb',16)
    corner.wrap_film(.036,corner.w-.036)


def west(front,curve,h):
    w=front.w
    front.skirt('Graphite',0,w,4.041,.048)
    front.lower('Concrete',.006,.671,3.946,4.121,.308)
    front.shop(.709,w-.035,3.924,6,2.712,(2,3))
    front.band('Obsidian',3.891,4.039,.224)
    front.course(*front.span(.071),4.013,h-.129,13,7,'Ivory')
    front.band('Zinc',h-.147,h-.084,.201)
    front.band('Alu',h-.09,h-.018,.231)
    # Three-light upper walls facing the street. Use a separate finish
    # behind the 3rd floor window frames, ending where the white curve begins.
    front.panel('Concrete',.004,w-.004,8.223,12.157,.084)
    for j in range(1,8):
        x=w*j/8
        front.panel('Zinc',x-.008,x+.008,8.223,12.157,.089)
    for i,z in enumerate((4.546,8.558,12.57)):
        for a,b,parts in ((.588,2.81,(.673,)),(3.453,6.764,(.2,.8))):
            front.sash(a,b,z,z+2.739,parts)
            front.guard(a+.032,b-.032,z+.029)
        front.sash(7.731,8.446,z+.261,z+2.598,())
    for w in curve:
        w.panel_return(h,4.013,2.712,'PearlWhite',13)


def build(obj,component,h,batches):
    key=obj.name
    assert key in KEYS and abs(HEIGHT[key]-h)<.001 and obj['floors']==4
    surface=Pavement(obj)
    points=RUN[key]
    # No. 78-11 has two aligned edges on the same face. Do not split a
    # window or change the substrate at the internal GIS vertex.
    if key==ELEVEN:
        a=points[1]
        assert any(abs(pt.co[2])<.001 and abs(pt.co[0]+obj.location[0]-a[0])<.003
                   and abs(pt.co[1]+obj.location[1]-a[1])<.003 for pt in obj.data.vertices)
        points=(points[0],*points[2:])
    walls=[Corner(obj,component,surface,(a,b)) for a,b in zip(points,points[1:])]
    for left,right in zip(walls,walls[1:]):left.join(right)
    for wall in walls:remove_old(key,wall,batches)
    if key==TWENTY:
        north(*walls,h)
    else:
        west(walls[0],walls[1:],h)
    obj['profile']='lane6_grey_splay' if key==TWENTY else 'lane6_round_corner'
    obj['front_grade_estimate']=True
