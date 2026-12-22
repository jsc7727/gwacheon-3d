"""Two mixed-use brick houses facing different streets.

All coordinates are local EPSG:5186 metres. Only the road-facing assemblies
are revised. Height, original GIS body, roof, plinth and rear stay untouched.
The northern shop address has a recess that is obscured in the photographs.
Keep this turn in plan rather than bridging it with a long flat sign.
"""
from math import ceil, cos, hypot, pi, sin

from frontage_grade import Pavement
from south_retail import Face

DARK, EDEL = KEYS = ('B_13172','B_11937')
HEIGHT = {DARK:18.19,EDEL:16.0}
# Bottom vertices of the visible wall runs, left to right in the street view.
# Each intermediate collinear vertex is still present on the original shell.
FRONTS = {
    DARK: (((427.843,351.735),(437.381,351.735),(439.735,351.735)),),
    EDEL: (((43.388,-137.911),(39.776,-135.963)),
           ((41.493,-132.780),(39.876,-131.908),(35.856,-129.740)))
}


class Front(Face):
    def __init__(self,obj,component,paving,a,b):
        self.key = obj.name
        self.x,self.y = a
        self.w = hypot(b[0]-a[0],b[1]-a[1])
        self.c,self.s = (b[0]-a[0])/self.w,(b[1]-a[1])/self.w
        self.p = paving
        self.skin,self.trim,self.glass,self.detail,self.sign = (
            component(layer) for layer in ('Facade','Trim','Glazing','Detail','Sign'))

    def grade(self,x,d):
        return self.p(*self.xyz(x,-d,0)[:2],clip=False)

    def on_front(self,point):
        x,y,_ = point
        x-=self.x
        y-=self.y
        along,depth = x*self.c+y*self.s,x*self.s-y*self.c
        # Includes only fittings from the earlier shop3 pass. Its end posts
        # extend 16 cm laterally, the greatest projection is 56 cm.
        return -.163<=along<=self.w+.163 and .045<=depth<=.565

    def brick(self,l,r,b,t,kind):
        # Running bond. A slightly darker joint bed remains visible between
        # the face tiles. Dimensions are visual estimates, not brick surveys.
        course,length,bed,colors = {
            'long':(.091,.51,'Graphite',('Stone','Stone','DarkBrick','Stone')),
            'grey':(.113,.334,'Zinc',('Concrete','Concrete','Curb','Concrete')),
            'white':(.093,.316,'Curb',('WhiteBrick','PearlWhite','WhiteBrick'))
        }[kind]
        d=.33 if kind=='white' else .062
        self.panel(bed,l,r,b,t,d)
        count=ceil((t-b)/course)
        for i in range(count):
            x=l-(i%2)*length/2
            low=b+(t-b)*i/count
            high=b+(t-b)*(i+1)/count
            for j in range(ceil((r-x)/length)):
                a=x+j*length
                material=colors[(i*11+j*7+i*j)%len(colors)]
                self.panel(material,max(l,a)+.003,min(r,a+length)-.003,low+.004,high-.004,
                           d+.009+.001*((i+2*j)%3))

    def window(self,l,r,b,t,partition=None,guard=False):
        # Jamb recesses, lintel, sill drip, sliding sash and lower channel.
        self.box('Obsidian',l-.044,r+.044,b-.043,t+.04,.053,.122)
        self.panel('Shade',l,r,b,t,.124)
        self.box('Graphite',l-.064,r+.064,b-.091,b-.018,.078,.207)
        self.box('Alu',l-.041,r+.041,b-.032,b-.017,.183,.222)
        self.box('Steel',l-.047,r+.047,t,t+.034,.091,.169)
        ticks=[l,r] if partition is None else [l,l+(r-l)*partition,r]
        for i,(a,c) in enumerate(zip(ticks,ticks[1:])):
            self.panel('Pane3' if i else 'Pane0',a+.03,c-.03,b+.039,t-.042,.137+.009*i,self.glass)
        for x in ticks:
            self.box('Obsidian',x-.028,x+.028,b,t,.123,.182)
        for z in (b,t):
            self.box('Graphite',l,r,z-.027,z+.027,.119,.18)
        if guard:
            self.panel('Pane2',l+.021,r-.021,b+.09,b+1.03,.314,self.glass)
            for x in (l,(l+r)/2,r):
                self.box('Alu',x-.018,x+.018,b-.048,b+1.075,.266,.327)
            for z in (b+.073,b+1.046):
                self.box('Alu',l-.022,r+.022,z-.019,z+.019,.273,.344)

    def shop(self,l,r,head,n,door):
        self.base('Shade',l,r,head,.08)
        # All glass and thresholds use the paved TIN. Door and pane counts
        # are unverified behind the lorry on 6na-gil.
        width=(r-l)/n
        for i in range(n):
            a=l+i*width
            b=a+width
            self.base('Pane3' if i%3 else 'Pane1',a+.024,b-.024,head-.048,.125,self.glass)
            if i==door:
                self.door((a+b)/2,min(width-.088,1.82))
            else:
                parts=ceil(width/.147)
                for j in range(parts):
                    x=a+width*j/parts
                    y=a+width*(j+1)/parts
                    z=self.grade((x+y)/2,.18)
                    self.box('Steel',x,y,z-.047,z+.073,.093,.225)
        for i in range(n+1):
            x=l+width*i
            self.box('Obsidian',x-.032,x+.032,self.grade(x,.159)-.031,head,.124,.217)
        for z in (head-.037,head-.848):
            self.box('Obsidian',l,r,z-.031,z+.031,.127,.219)

    def pier(self,l,r,top,light=False):
        foot=max(self.grade(l,.29),self.grade(r,.29))+.16
        material='WhiteBrick' if light else 'Concrete'
        self.base('Stone',l,r,foot,.348)
        self.box(material,l,r,foot-.009,top,.033,.321)
        if light:self.brick(l,r,foot,top,'white')
        self.box('Graphite',l,r,foot-.014,foot+.017,.304,.36)
        for x in (l,r):
            self.box(material,x-.008,x+.008,self.grade(x,.199)-.032,foot,.036,.345)


def remove_repeated_panels(batches,fronts):
    """Strip the repeated shop grids, leaving the other elevations unchanged."""
    for key,(verts,faces) in list(batches.items()):
        if key[0]!=fronts[0].key or key[1] not in ('Facade','Trim','Glazing'):continue
        # The perpendicular return at No. 175 projects metal window casings
        # into the end of the left run. No shop3 frame uses steel casing.
        if key[1]=='Trim' and key[2] not in ('Clay','Concrete','Alu'):continue
        keep=[f for f in faces if not any(all(front.on_front(verts[i]) for i in f) for front in fronts)]
        if len(keep)==len(faces):continue
        if not keep:
            del batches[key]
            continue
        ids=sorted({i for f in keep for i in f})
        remap={i:n for n,i in enumerate(ids)}
        batches[key]=([verts[i] for i in ids],[tuple(remap[i] for i in f) for f in keep])


def dark_front(f,h):
    # The paired shop windows do not follow the two GIS segment lengths.
    # They form a single elevation between three light masonry piers.
    w=f.w
    f.shop(.46,3.96,3.86,2,0)
    f.shop(4.43,w-.46,3.86,4,3)
    for l,r in ((0,.46),(3.96,4.43),(w-.46,w)):f.pier(l,r,3.89,True)
    f.box('Steel',0,w,3.853,3.931,.04,.37)
    f.box('DarkBrick',0,w,3.924,4.162,.03,.345)
    f.brick(0,w,4.158,h-.082,'long')
    for b in (5.103,8.949):
        f.window(.936,1.869,b-.14,b+1.995)
        f.window(3.688,7.431,b,b+2.113,.34)
        f.window(9.537,10.653,b+.46,b+1.634)
    f.window(.823,5.18,12.751,15.102,.646,True)
    f.window(6.654,w-.647,12.932,15.102,.35)
    f.box('Graphite',6.263,w,15.472,15.543,.051,.205)
    f.window(7.48,w-1.393,16.384,17.118,.5)
    f.box('Stone',0,w,h-.096,h,.033,.167)


def edelweiss(left,right,corner,h):
    from fieldwork import lettering
    for f in (left,right):
        f.brick(0,f.w,3.955,h-.06,'grey')
        f.box('Steel',0,f.w,h-.083,h,.035,.171)
        f.box('Concrete',0,f.w,3.326,3.967,.035,.19)
    left.shop(.28,left.w-.22,2.841,2,None)
    left.pier(0,.28,3.342)
    left.pier(left.w-.22,left.w,3.342)
    left.panel('Yellow',.39,1.468,.796,1.804,.143)
    right.shop(.14,3.865,2.841,2,0)
    right.shop(4.022,5.021,2.841,1,None)
    # Naver April view: dark arched residential doorway beside the 175
    # pier. The truck in the more recent panorama obscures the bottom.
    centre,radius=5.601,.474
    spring=right.grade(centre,.16)+1.895
    right.base('Stone',5.021,right.w-.21,2.841,.074)
    right.base('Obsidian',centre-radius,centre+radius,spring,.14,right.glass)
    arc=[(centre+radius*cos(j*pi/18),spring+radius*sin(j*pi/18)) for j in range(19)]
    right.glass('Obsidian',[right.xyz(centre,-.14,spring)]+
                [right.xyz(x,-.14,z) for x,z in arc],[(0,j,j+1) for j in range(1,19)])
    for (x,z),(y,t) in zip(arc,arc[1:]):
        right.detail('Graphite',[right.xyz(centre+(a-centre)*s,-.176,spring+(b-spring)*s)
                      for a,b,s in ((x,z,1.),(x,z,1.092),(y,t,1.092),(y,t,1.))])
    for x in (centre-radius-.022,centre+radius+.022):
        right.box('Graphite',x-.021,x+.021,right.grade(x,.171)-.029,spring,.124,.181)
    right.box('Alu',5.884,5.918,spring-1.02,spring-.545,.142,.211)
    for a,b in ((0,.14),(3.865,4.022),(right.w-.213,right.w)):right.pier(a,b,3.342)
    # Keep the setback clear. Return strip follows the third mapped edge.
    for f in (left,corner,right):
        f.box('Graphite',0,f.w,2.819,3.357,.115,.372,f.detail)
        f.box('Yellow',0,f.w,2.869,3.304,.37,.387,f.detail)
        f.box('Alu',0,f.w,3.344,3.381,.109,.417,f.detail)
    mid=.5*(right.w-left.w)
    right.signboard('emart24','Obsidian','Yellow',mid,3.073,2.023,.529,.437,.704)
    right.signboard('과천사랑부동산','Obsidian','Yellow',right.w-1.263,3.681,2.31,.567,.389,.66)
    right.box('Graphite',right.w-.211,right.w-.006,1.31,1.572,.343,.367,right.detail)
    lettering(right.sign,right.xyz,'175','Frame',right.w-.111,1.448,.391,.188,.114)
    for z in (4.905,8.688):
        left.window(1.398,1.964,z-.108,z+1.919)
        right.window(.395,2.833,z,z+1.911,.36)
        right.window(3.667,6.051,z+.476,z+1.593,.53)
    left.window(1.366,3.015,12.626,14.274,.54)
    for l in (.61,3.908):right.window(l,l+1.647,12.626,14.274,.54)


def build(obj,component,h,batches):
    key=obj.name
    assert key in KEYS and obj['floors']==4 and abs(HEIGHT[key]-h)<.001
    pts=[(v.co.x+obj.location.x,v.co.y+obj.location.y) for v in obj.data.vertices if abs(v.co.z)<.001]
    paving=Pavement(obj)
    fronts=[]
    for ring in FRONTS[key]:
        assert all(min(hypot(a-x,b-y) for a,b in pts)<.003 for x,y in ring),key
        fronts.append(Front(obj,component,paving,ring[0],ring[-1]))
    remove_repeated_panels(batches,fronts)
    if key==DARK:
        dark_front(fronts[0],h)
    else:
        corner=Front(obj,component,paving,FRONTS[key][0][-1],FRONTS[key][1][0])
        edelweiss(*fronts,corner,h)
    obj['street_front_grade_estimated']=True
    obj['frontage_wall_runs']=len(fronts)
