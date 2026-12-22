"""Donwoori Garden, Gurian-ro 149. Only refit the street-level west wall.

fieldwork.garden_terrace has already built the slab, terrace and railing.
Coordinates are ENU metres from the two original cadastral corner vertices.
x increases towards the south end, d increases outwards towards the street.
"""
from math import ceil, cos, hypot, pi, sin
from random import Random

from architecture import block
from frontage_grade import Pavement

KEY = 'B_6359'
A, B = (734.066, -116.656), (731.715, -141.214)
W = hypot(B[0]-A[0], B[1]-A[1])
U, V = (B[0]-A[0])/W, (B[1]-A[1])/W
BAY = (W-2.62)/5
UNITS = (3.27, 6.37)
BED = (6.97, W-.21, .275, 1.015)
EXTRA = (4.07, 5.51, .32, .96)


def xy(x,d):
    return A[0]+U*x+V*d, A[1]+V*x-U*d


def frame(x,y,z):
    return (*xy(x,-y), z)


def obstacles():
    def rect(l,r,a,b):
        return [[round(v,4) for v in xy(x,d)] for x,d in ((l,a),(r,a),(r,b),(l,b))]
    return [rect(x-.491,x+.491,.246,.796) for x in UNITS]+[rect(*BED),rect(*EXTRA)]


def remove_lower(batches):
    # Limit removal to the former six openings. Keep the horizontal strips
    # of the stair window and every part of the raised terrace.
    for group,material in (('Facade','Pane3'),('Trim','Obsidian'),
                           ('Glazing','Smoked'),('Glazing','Steel')):
        key=KEY,group,material
        if key not in batches:continue
        vertices,faces=batches[key]
        keep=[]
        for face in faces:
            low=min(vertices[i][2] for i in face)
            # The top cap of the old shop spandrel is higher than the
            # bottom of the stair glazing at 3.47 m, so test it separately.
            if low>=3.46 and abs(low-3.62)>.001:keep.append(face)
        if not keep:
            del batches[key]
        else:
            indices=sorted({i for face in keep for i in face})
            remap={index:n for n,index in enumerate(indices)}
            batches[key]=([vertices[i] for i in indices],[tuple(remap[i] for i in face) for face in keep])


class Front:
    def __init__(self,component,surface):
        self.skin=component('Facade')
        self.details=component('Detail')
        self.trim=component('Trim')
        self.floor=surface

    def z(self,x,d):
        return self.floor(*xy(x,d),clip=False)

    def box(self,mat,l,r,a,b,lo,hi):
        block(self.details,mat,frame,l,r,-b,-a,lo,hi)

    def panel(self,mat,l,r,d,b,t):
        self.skin(mat,[(*xy(x,d),z) for x,z in ((l,b),(r,b),(r,t),(l,t))])

    def foot(self,mat,l,r,d,top,submit=None,embed=.021):
        # Split the panes at the grade so a single long chord cannot expose
        # the foundation. Keep a horizontal transom and separate sill rail.
        n=ceil((r-l)/.145)
        v=[]
        for i in range(n+1):
            x=l+i*(r-l)/n
            base=self.z(x,d)-embed
            v.extend([(*xy(x,d),base),(*xy(x,d),base+.10 if top is None else top)])
        (submit or self.skin)(mat,v,[(i,i+2,i+3,i+1) for i in range(0,2*n,2)])

    def bay(self,l,r,door=False):
        # The door sits under the original canopy. The restaurant fronts
        # have dark grid glazing above three lower lights per bay.
        top=2.802 if door else 3.62
        split=2.08 if door else 1.38
        n=2 if door else 3
        for i in range(n):
            left=l+i*(r-l)/n
            right=l+(i+1)*(r-l)/n
            self.foot('Pane2' if door else 'Pane3',left,right,.177,split)
            self.foot('Steel' if door else 'Obsidian',left,right,.213,None,self.trim,.025)
            if not door:
                self.panel('Smoked',left,right,.175,split,2.271)
                self.panel('Pane3',left,right,.174,2.271,top)
            else:
                self.panel('Pane1',left,right,.173,split,top)
        for i in range(n+1):
            x=l+i*(r-l)/n
            w=.041 if i in (0,n) else .027
            self.box('Obsidian',x-w,x+w,.128,.232,self.z(x,.23)-.055,top+.021)
        for z in ([split,top-.048] if door else [split,2.271,top-.048]):
            self.box('Obsidian',l,r,.143,.242,z-.049,z+.049)
            self.box('Steel',l,r,.242,.25,z+.017,z+.029)
        if door:
            for s in (-1,1):
                x=(l+r)/2+s*.134
                b=self.z(x,.214)
                for dz in (.86,1.43):
                    self.box('Steel',x-.024,x+.024,.178,.31,b+dz-.018,b+dz+.018)
                self.box('Alu',x-.018,x+.018,.303,.34,b+.827,b+1.465)
            for x in (.61,1.89):
                self.box('Light',x-.105,x+.105,.54,.74,2.795,2.825)
            self.box('Stone',.043,2.603,1.025,1.058,2.832,2.877)
        else:
            self.box('Concrete',l-.075,r+.075,.023,.162,3.62,3.719)
            self.box('Steel',l-.063,r+.063,.167,.231,3.63,3.646)

    def column(self,l,r,t):
        self.foot('Concrete',l,r,.123,t)
        for x in (l+.006,r-.006):
            self.box('Concrete',x-.007,x+.007,.02,.127,self.z(x,.127)-.061,t)
        for z in (.38,1.106,1.832,2.558,3.284):
            if z<t:self.box('Stone',l+.009,r-.009,.124,.129,z,z+.008)

    def condenser(self,x):
        # Two white low street-side units backed by the first window.
        base=max(self.z(x+u,d) for u in (-.46,.46) for d in (.27,.78))
        for dx in (-.34,.34):
            self.box('Stone',x+dx-.065,x+dx+.065,.285,.75,
                     min(self.z(x+dx,.285),self.z(x+dx,.75))-.046,base+.097)
        self.box('Frame',x-.47,x+.47,.27,.764,base+.097,base+1.38)
        for k in range(4):
            b=base+.153+k*.303
            self.box('Steel',x-.423,x+.423,.764,.772,b,b+.239)
            for i in range(7):
                level=b+i*.033
                self.box('PearlWhite',x-.417,x+.417,.772,.791,level,level+.017)
        self.box('Alu',x-.47,x+.47,.267,.782,base+1.38,base+1.405)

    def row(self,bed,n):
        # Irregular tapered crowns. These are low hedge plants, not new
        # street trees. One shared ground obstacle per continuous bed.
        l,r,a,b=bed
        rng=Random(round(l*100))
        for j in range(n):
            x=l+(j+.5)*(r-l)/n
            d=(a+b)/2+rng.uniform(-.048,.048)
            h=rng.uniform(.69,1.02)
            rad=min((r-l)/n*.44,(b-a)*.37)*rng.uniform(.89,1)
            floor=self.z(x,d)
            turns=rng.uniform(-.3,.3)
            self.box('Bark',x-.046,x+.046,d-.042,d+.042,floor-.085,floor+.24)
            rings=[]
            for i,(scale,z) in enumerate(((.54,.027),(1,.18),(.76,.50),(.39,.85),(.13,.96))):
                for k in range(8):
                    ang=turns+k*pi/4+i*.23
                    radius=rad*scale*rng.uniform(.88,1.08)
                    rings.append((*xy(x+radius*cos(ang),d-radius*sin(ang)),floor+h*z+rng.uniform(-.018,.018)))
            rings.append((*xy(x,d),floor+h))
            self.details('Leaf0',rings[:8],[(0,i+1,i) for i in range(1,7)])
            for i in range(4):
                self.details(('Leaf0','Leaf1','Leaf1','Leaf2')[i],rings[i*8:(i+2)*8],
                             [(k,(k+1)%8,(k+1)%8+8,k+8) for k in range(8)])
            self.details('Leaf2',rings[-9:],[(k,(k+1)%8,8) for k in range(8)])


def build(obj,component,h,batches):
    assert obj.name==KEY and obj['floors']==2 and abs(h-8.3)<.001
    # The terrace constructor remaps source vertices 5 and 7 to 0 and 1.
    for i,(x,y) in enumerate((A,B)):
        co=obj.data.vertices[i].co+obj.location
        assert hypot(co.x-x,co.y-y)<.002
    assert (KEY,'Sign','Frame') in batches
    remove_lower(batches)
    f=Front(component,Pavement(obj))
    f.column(.008,.27,2.815)
    f.bay(.27,2.22,True)
    f.column(2.22,2.66,2.817)
    f.column(2.66,2.62+.18,3.722)
    for i in range(5):
        l=2.62+i*BAY
        f.bay(l+.18,l+BAY-.18)
        f.column(l+BAY-.18,min(W-.005,l+BAY+.18),3.722)
    for x in UNITS:f.condenser(x)
    f.row(EXTRA,2)
    f.row(BED,21)
    obj['donwoori_lower_bays']=5
    obj['front_grade_estimate']=True
