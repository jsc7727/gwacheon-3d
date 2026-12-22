"""Two residential/commercial fronts on Gwacheon-daero 6na-gil.

All panel extents are fits to sight lines, in metres. Keep the original
footprint including the small setback and the diagonal return at no. 30.
Ground elevations are sampled before ground.conform moves the whole assembly.
"""
from math import ceil

from frontage_grade import Pavement
from gail_houses import Front, remove_old

THIRTY, LANE = KEYS = ('B_13012', 'B_12532')
HEIGHT = {THIRTY: 18.3, LANE: 17.25}
WEST = {
    THIRTY: ((19.617, -121.896), (12.352, -135.55)),
    LANE: ((173.928, -91.025), (168.765, -100.631)),
}
CORNER = ((23.582, -120.721), WEST[THIRTY][0])
NORTH = ((29.031, -123.62), CORNER[0])


class Street(Front):
    def light_panels(self, l, r, bottom, top, columns, rows, tint='PearlWhite', offset=0.):
        """Discrete stone panels, recessed seams and unbroken dark backing."""
        self.panel('Concrete', l, r, bottom, top, .056+offset)
        width = (r-l)/columns
        height = (top-bottom)/rows
        for i in range(columns):
            x = l+i*width
            for j in range(rows):
                z = bottom+j*height
                d = .069+offset+.002*((i*5+j*3)%4)
                self.panel(tint, x+.006, x+width-.006, z+.006, z+height-.006, d)

    def opening(self, l, r, bottom, top, bays, operable=(), tint='Pane3', frame='Graphite'):
        """Mullions with separate head, sill, framed vents and stone reveals."""
        self.window(l, r, bottom, top, bays, frame, tint, operable)
        for x in (l-.046, r+.046):
            self.box('Alu', x-.011, x+.011, .064, .197, bottom-.038, top+.07)
            self.box('Zinc', x-.02, x+.02, .194, .207, bottom-.039, top+.069)
        self.box('Alu', l-.064, r+.064, .055, .221, top+.039, top+.079)
        self.box('Graphite', l-.064, r+.064, .211, .228, top+.028, top+.039)

    def sill_strip(self, l, r, z, width):
        self.box('Frame', l, r, .046, width, z-.148, z)
        self.box('Alu', l, r, width-.055, width+.012, z-.024, z+.017)
        self.box('Zinc', l, r, width-.021, width+.007, z-.169, z-.148)

    def lower(self, material, l, r, head, top, depth):
        """Grounded cladding piece with joints above the sloping lower edge."""
        self.pier(material, l, r, top, depth)
        step = head/max(1, round(head/.73))
        for row in range(1, round(head/step)+1):
            z = row*step
            if z<top-.01:
                self.panel('Zinc',l,r,z,z+.008,depth+.004,self.trim)

    def cap(self, h):
        self.box('Alu', .003, self.w-.003, .052, .283, h-.147, h-.019)
        self.box('Steel', .003, self.w-.003, .266, .305, h-.115, h-.084)
        n = ceil(self.w/1.76)
        for j in range(1,n):
            x = self.w*j/n
            self.box('Zinc',x-.009,x+.009,.257,.289,h-.147,h-.016)

    def lantern(self, x, z, depth):
        """Black wall lamp on the stone column, four separate frame rails."""
        self.box('Obsidian',x-.063,x+.063,depth-.012,depth+.032,z-.15,z+.15)
        self.box('Graphite',x-.032,x+.032,depth+.03,depth+.119,z+.087,z+.127)
        self.box('Ivory',x-.071,x+.071,depth+.081,depth+.217,z-.117,z+.127)
        for dx in (-.079,.079):
            for d in (.084,.215):
                self.box('Obsidian',x+dx-.011,x+dx+.011,depth+d-.009,depth+d+.009,z-.146,z+.146)
        for dz in (-.142,.13):
            self.box('Obsidian',x-.099,x+.099,depth+.063,depth+.233,z+dz,z+dz+.021)
        self.box('Graphite',x-.057,x+.057,depth+.099,depth+.201,z+.151,z+.198)

    def inset(self, l, r, b, t):
        """Deep shadow bounded by narrow side returns on the uncut GIS wall."""
        self.panel('Shade',l,r,b,t,.108)
        for s in (l,r):
            self.box('Zinc',s-.018,s+.018,.094,.208,b,t)
        self.box('Graphite',l,r,.076,.197,t-.046,t)

    def tilted_trim(self, l, r, a, b):
        self.slope('Frame',l,r,.071,.281,a,b,.184)
        self.slope('Alu',l,r,.047,.301,a,b,.041)
        self.slope('Zinc',l,r,.278,.321,a-.144,b-.144,.032)


def planter(w,l,r,b):
    """A small irregular patch inside the vertical joint, not a new street tree."""
    from math import sin,cos,pi
    from random import Random
    rng=Random(round(b*173))
    w.box('Stone',l+.034,r-.034,.116,.369,b,b+.207)
    w.box('Earth',l+.059,r-.059,.129,.339,b+.19,b+.223)
    for i in range(18):
        s=rng.uniform(l+.115,r-.115)
        d=rng.uniform(.178,.296)
        top=b+rng.uniform(.36,.773)
        w.box('Bark',s-.006,s+.006,d,d+.014,b+.192,top-.03)
        for j in range(4):
            x=s+rng.uniform(-.041,.041)
            z=top-j*.05
            angle=i*2.4+j*pi/2
            a,c=cos(angle),sin(angle)
            tip=w.p(x+.092*a,d+.092*c,z+.117)
            p=w.p(x,d,z-.022)
            u=w.p(x+.036*a-.037*c,d+.036*c+.037*a,z+.079)
            v=w.p(x+.036*a+.037*c,d+.036*c-.037*a,z+.079)
            w.trim(rng.choice(('Leaf1','Leaf2','Leaf3')),[p,u,tip,v],[(0,1,2),(0,2,3)])


def ground30(w, h):
    """Long frontage including the collinear source vertex at 6.063 m."""
    W=w.w
    w.skirt('Graphite',0,W,4.125,.044)
    w.shop(.438,5.458,3.823,3,2.409,(1,))
    w.shop(6.444,W-.522,3.823,4,2.419,(0,))
    for l,r in ((.005,.408),(5.492,6.411),(W-.494,W-.005)):
        w.lower('PearlWhite',l,r,3.822,3.854,.283)
    for s in (5.636,6.251):
        w.lantern(s,2.016,.284)
    w.light_panels(0,W,3.859,4.743,11,1,'Building')
    w.sill_strip(0,W,3.998,.372)
    w.box('Alu',0,W,.053,.198,4.736,4.771)
    w.light_panels(0,W,4.75,h-.152,15,6)
    # There is a narrow planted break on the left of the large living-room
    # lights. Story breaks and planter levels are approximations.
    w.inset(4.229,5.632,4.768,16.993)
    for j,z in enumerate((4.816,8.542,12.268)):
        w.opening(.639,3.421,z+.43,z+3.269,2,(0,),tint='Pane0')
        w.opening(5.949,8.876,z+.448,z+3.298,2,(1,),tint='Pane0')
        w.opening(9.454,10.647,z+1.394,z+2.696,1,(),tint='Smoked')
        w.opening(11.585,12.322,z+.442,z+3.293,1,(0,))
        w.opening(13.733,W-.048,z+.448,z+3.292,1,(),tint='Pane0')
        # The corner return is part of the existing other street wall.
        w.box('Steel',W-.07,W+.026,.028,.174,z+.38,z+3.335)
        w.box('Pane0',W+.014,W+.03,-.451,.131,z+.48,z+3.267)
        w.box('Graphite',W-.019,W+.047,-.497,-.43,z+.425,z+3.318)
        for b in (z+.416,z+3.268):
            w.box('Steel',W-.031,W+.051,-.466,.161,b,b+.062)
        w.panel('Smoked',4.251,5.61,z+.167,z+3.41,.129,w.glass)
        w.box('Steel',4.897,4.933,.126,.212,z+.175,z+3.483)
        if j<2:
            planter(w,4.257,5.59,z+.195)
        for l,r in ((0.,4.234),(5.63,W)):
            w.light_panels(l,r,z+3.398,z+3.711,round((r-l)/1.07),1,'Building',.027)
            w.box('Zinc',l,r,.066,.109,z+3.399,z+3.429)
    w.tilted_trim(0,W,16.817,h-.013)


def corner30(w,h):
    w.skirt('Graphite',0,w.w,4.112,.044)
    w.shop(.158,w.w-.157,3.823,3,2.41)
    for s in (0.,w.w-.124):
        w.lower('PearlWhite',s,s+.124,3.78,3.83,.251)
    w.light_panels(0,w.w,3.86,4.743,4,1,'Building')
    w.sill_strip(0,w.w,3.996,.347)
    w.panel('Graphite',0,w.w,4.721,h-.023,.068)
    for z in (4.768,8.494,12.22):
        w.window(.08,w.w-.08,z+.069,z+3.533,3,'Steel','Pane3')
    for j in range(6):
        x=.182+j*(w.w-.364)/5
        top=17.428-.611*x/w.w
        w.box('Frame',x-.074,x+.074,.109,.485,4.707,top)
        for z in (8.453,12.18):
            w.box('Alu',x-.079,x+.079,.12,.495,z-.013,z+.021)
    # The narrow flashing follows a projected rake rather than lifting
    # the previously authored roof. Attach each louvre to this reveal.
    for z in (4.761,8.461,12.187):
        w.box('Steel',.012,w.w-.012,.013,.174,z-.028,z+.039)
    w.tilted_trim(0,w.w,17.428,16.817)


def north30(w,h):
    w.skirt('Building',0,w.w,4.129,.061)
    w.light_panels(0,w.w,3.852,h-.047,6,7)
    for j,z in enumerate((4.816,8.542,12.268)):
        w.opening(.702,2.453,z+.676,z+3.034,2,(0,))
        if j<2:
            w.opening(3.268,w.w-.684,z+.676,z+3.034,2,(1,))
        w.light_panels(0,w.w,z+3.389,z+3.714,6,1,'Building',.027)
    w.tilted_trim(0,w.w,h-.013,17.428)


def parking(w,l,r,t):
    """Angular cladding, dark recessed glass and the visible side of stairs."""
    w.skirt('Obsidian',l,r,t,.057)
    # Floor and clearance stay on the outside of the actual shell. The
    # ascending side is a relief set behind the left square support.
    first=l+.393
    for j in range(12):
        x=first+j*.226
        y=w.grade(x,.233)+.16+j*.19
        w.skirt('Graphite',x,x+.224,y,.182,w.trim)
        w.box('Stone',x-.009,x+.239,.153,.302,y-.041,y+.009)
        if j%3==0:
            w.box('Steel',x,x+.022,.279,.305,y,y+.876)
    w.slope('Steel',first,first+2.726,.281,.334,
            w.grade(first,.273)+1.06,w.grade(first+2.726,.273)+3.34,.067)
    # The facing plane represents the shadow behind the piloti. No indoor
    # vehicle path or pedestrian entrance is inferred from the imagery.
    w.shop(l+3.366,r-.575,t-.103,5,2.295,(),edge='Steel')
    for j,s in enumerate((l+.074,r-.431)):
        w.lower('Frame',s,s+.406,t,t,.455)
        w.box('Alu',s-.003,s+.41,.452,.474,.025,.088)
        # Folded side chamfer at each pier. Triangular ends keep both
        # oblique faces closed against the pier and the horizontal lintel.
        edge=s+.406 if j==0 else s
        side=1 if j==0 else -1
        corners=[(edge,.136),(edge,.453),(edge+side*.167,.136)]
        if side<0:corners.reverse()
        vs=[w.p(x,d,w.grade(x,d)-.019) for x,d in corners]
        vs.extend(w.p(x,d,t) for x,d in corners)
        w.trim('PearlWhite',vs,[(0,2,1),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)])
    w.box('Frame',l,r,.035,.473,t-.123,t+.019)
    for i in range(7):
        s=l+.717+i*1.52
        w.box('Graphite',s,s+.016,.122,.411,t-.138,t-.121)


def balcony(w,l,r,b,t):
    w.inset(l,r,b,t)
    w.panel('Smoked',l+.092,r-.093,b+.079,t-.166,.117,w.glass)
    for x in (l+.17, .5*(l+r), r-.17):
        w.box('Graphite',x-.027,x+.027,.121,.191,b+.043,t-.121)
    w.sill_strip(l-.075,r+.075,b,.418)
    for z in (b+.126,b+1.075):
        w.box('Steel',l,r,.348,.395,z,z+.055)
    n=ceil((r-l)/.129)
    for j in range(n+1):
        x=l+(r-l)*j/n
        a=.023 if j%5==0 else .011
        w.box('Graphite',x-a,x+a,.354,.387,b+.014,b+1.079)
    for x in (l,r):
        w.box('Steel',x-.021,x+.021,.141,.392,b+1.072,b+1.13)


def lane785(w,h):
    W=w.w
    parking(w,0,W,3.446)
    w.light_panels(0,W,3.405,4.821,8,1,'Frame')
    w.box('Frame',0,W,.076,.273,3.456,4.793)
    for i in range(1,8):
        x=i*W/8
        w.panel('Alu',x-.008,x+.008,3.456,4.793,.276,w.trim)
    for x in (1.332,5.443,9.561):
        w.box('Obsidian',x-.064,x+.064,.268,.349,3.917,4.307)
        w.box('Steel',x-.092,x+.092,.346,.413,3.989,4.243)
        for z in (3.96,4.242):
            w.box('Ivory',x-.078,x+.078,.351,.409,z,z+.029)
    # Eight blue lights. Just three include a small independently framed top.
    b,t=4.824,8.243
    w.window(.15,W-.15,b,t,8,'Steel','Pane1')
    pitch=(W-.30)/8
    for j in (1,4,6):
        a=.15+j*pitch+.042
        r=a+pitch-.084
        w.panel('Pane0',a,r,t-.772,t-.058,.171,w.glass)
        for x in (a,r):
            w.box('Zinc',x-.018,x+.018,.164,.229,t-.791,t-.054)
        for z in (t-.791,t-.112):
            w.box('Steel',a,r,.164,.215,z,z+.044)
        w.box('Alu',a+.087,a+.19,.211,.247,t-.769,t-.705)
    w.sill_strip(0,W,4.781,.313)
    w.sill_strip(0,W,8.416,.362)
    w.light_panels(0,W,8.408,h-.11,10,9)
    for z in (8.692,12.498):
        balcony(w,.262,3.759,z+.087,z+3.352)
        w.opening(4.69,5.718,z+.472,z+3.203,1,(0,))
        w.opening(7.329,9.263,z+.922,z+2.879,2,(1,),tint='Pane0')
    w.cap(h)


def build(obj,component,h,batches):
    key=obj.name
    assert key in KEYS and abs(h-HEIGHT[key])<.001 and obj['floors']==4
    paving=Pavement(obj)
    west=Street(obj,component,paving,WEST[key])
    remove_old(key,west,batches)
    if key==THIRTY:
        corner=Street(obj,component,paving,CORNER)
        north=Street(obj,component,paving,NORTH)
        remove_old(key,corner,batches)
        remove_old(key,north,batches)
        ground30(west,h)
        corner30(corner,h)
        north30(north,h)
        obj['profile']='lane6_white_corner'
    else:
        lane785(west,h)
        obj['profile']='lane6_piloti'
    obj['front_grade_estimate']=True
