"""Street elevations at Gail-ro 36 and Gail 1-ro 32, local metre coordinates.

The survey at 36 uses the replacement camera on the southeast side. Keep
the two roof solids: the dark gable at 32 is a facade inference only.
"""
from math import ceil

from frontage_grade import Pavement
from gail_houses import Front, rail


ONE, RETAIL = KEYS = 'B_7725', 'B_13951'
# Directed segments run left to right looking at the wall, CCW in plan.
# These anchors must match the GIS plinth. Do not derive a frontage from
# a parcel bbox or an assumed rectangle.
STEP = ((-152.716,501.295),(-152.312,503.694),(-149.413,503.289),
        (-148.907,506.388),(-146.208,505.983),(-144.588,516.780))
SOUTH = ((-354.593,735.951),(-344.043,737.315),(-342.445,737.522))


def remove_old(key,faces,batches):
    # Frame returns extend out on both sides of the shop template.
    # Match entire coplanar faces so no other storeys or neighbours are cut.
    for slot,(pts,polys) in list(batches.items()):
        if slot[0]!=key or slot[1] not in ('Facade','Trim','Glazing'):
            continue
        extra=.166 if slot[1:] == ('Trim','Concrete') else .002
        keep=polys
        for face in faces:
            ids={i for i,(x,y,_) in enumerate(pts) for u,d in (face.local(x,y),)
                 if -extra<=u<=face.w+extra and .008<=d<=.585}
            keep=[poly for poly in keep if not ids.issuperset(poly)]
        if not keep:
            del batches[slot]
        elif len(keep)!=len(polys):
            idx=sorted({i for poly in keep for i in poly})
            old={i:j for j,i in enumerate(idx)}
            batches[slot]=([pts[i] for i in idx],[tuple(old[i] for i in poly) for poly in keep])


class Street(Front):
    def text(self,submit,body,x,z,d,w,h):
        from fieldwork import lettering
        lettering(submit,lambda a,b,c:self.p(a,-b,c),body,'Frame',x,z,d,w,h)

    def courses(self,l,r,b,t,mat):
        """Reddish brown tiles with fine horizontal and staggered joints."""
        self.panel(mat,l,r,b,t,.066)
        for i in range(1,ceil((t-b)/.086)):
            z=b+i*.086
            if z+.006>t:break
            self.panel('Sand',l,r,z,z+.006,.069,self.trim)
            x=l+(.141 if i%2 else .282)
            while x+.006<r and z+.014<t:
                self.panel('Earth',x,x+.006,z+.006,min(t,z+.086),.069,self.trim)
                x+=.282

    def sheet(self,l,r,b,t,breaks):
        self.panel('Graphite',l,r,b,t,.059)
        for i,(a,c) in enumerate(zip(breaks,breaks[1:])):
            for j,(v,w) in enumerate(zip((b,4.6,6.53,8.12,9.38),(4.6,6.53,8.12,9.38,t))):
                if v<w-.023:
                    self.panel('Zinc' if (2*i+j)%5 else 'Alu',
                               a+.008,c-.008,v+.009,w-.008,.082+(i%2)*.011)
        for f in (breaks[1],breaks[-2]):
            self.box('Obsidian',f-.059,f+.061,.095,.139,b,t)
            self.box('Alu',f-.079,f-.056,.082,.169,b,t)

    def base(self,t):
        self.skirt('Stone',.0,self.w,t,.044)
        # Dark stone plinth below the storefront glass follows the terrain.
        n=ceil(self.w/.139)
        strip=[]
        for i in range(n+1):
            s=self.w*i/n
            z=self.grade(s,.226)
            strip.extend((self.p(s,.226,z-.024),self.p(s,.226,z+.224)))
        self.trim('Obsidian',strip,[(i,i+2,i+3,i+1) for i in range(0,2*n,2)])

    def soffit(self,l,r,z,d):
        self.box('Obsidian',l,r,.046,d,z,z+.347)
        self.box('Steel',l,r,d-.056,d+.016,z+.322,z+.375)
        n=ceil((r-l)/1.35)
        for i in range(n):
            x=l+(i+.5)*(r-l)/n
            self.box('Light',x-.063,x+.063,d-.139,d-.056,z-.014,z+.005)


def one(fronts,sign):
    a,b,c,d,e=fronts
    for wall in fronts:
        wall.base(3.34)
        wall.pier('Graphite',0,.121,3.266,.25)
        wall.pier('Graphite',wall.w-.122,wall.w,3.266,.25)
        wall.soffit(.0,wall.w,2.968,.384)
    # Three steps to the recessed black bay. Model only the visible run
    # in front of the door, with independent supports down to the grade.
    l,r=.156,a.w-.162
    landing=max(a.grade(x,y) for x in (l,r) for y in (.124,1.05))+.387
    a.window(l,r,landing,2.969,2,'Obsidian','Smoked')
    for x in (a.w*.5-.104,a.w*.5+.087):
        a.box('Alu',x,x+.022,.158,.267,landing+.763,landing+1.31)
    for i in range(3):
        z=landing-(2-i)*.131
        depth=1.09-i*.293
        a.box('Earth',l,r,.089,depth,z-.131,z)
        a.box('Bark',l-.004,r+.004,depth-.047,depth+.008,z-.04,z+.003)
        for j in range(1,5):
            x=l+(r-l)*j/5
            a.box('Bark',x-.004,x+.004,depth-.278,depth-.046,z-.002,z+.002)
    a.skirt('Earth',l,r,landing-.391,1.076,a.trim)
    for x in (l,r):
        bottom=min(a.grade(x,y) for y in (.1,1.095))
        a.box('Earth',x,x+.014,.094,1.08,bottom-.034,landing-.389)
    a.courses(0,a.w,3.311,10.161,'Brick')
    a.window(.313,a.w-.315,4.413,6.097,2,'Graphite','Pane1',(0,))
    a.window(.313,a.w-.315,7.582,9.29,2,'Graphite','Pane1',(0,))
    for f,label in zip((b,c,d),('PAINT PROTECT FILM','COLOR WRAPPING','WINDOW TINT')):
        f.shop(.156,f.w-.156,2.962,3,2.161,(),edge='Graphite')
        f.text(sign,label,f.w*.5,2.608,.219,f.w-.379,.182)
        f.sheet(0,f.w,3.322,10.211,
                (0,f.w*.209,f.w*.411,f.w*.618,f.w*.757,f.w))
        if f in (c,d):
            # Glazing wraps the return. Keep the upper corner at the
            # same height on both adjoining segments.
            left,right=(.391,f.w-.025) if f==c else (.029,f.w-.368)
            f.window(left,right,7.171,9.693,2,'Steel','Teal',(1,))
    e.shop(.185,e.w-.198,2.951,9,2.188,(1,2),'Obsidian')
    e.courses(0,e.w,3.322,10.217,'Brick')
    for x in (3.714,7.253):
        e.pier('DarkBrick',x-.168,x+.168,3.289,.296)
    for z in (3.98,7.247):
        for l,r in ((.321,3.399),(4.231,6.808),(7.691,10.401)):
            e.window(l,r,z,z+2.031,3,'Graphite','Pane1',(0,))
    rail(e,.254,e.w-.291,3.398,.373,.874)
    for w in fronts:
        w.box('Alu',0,w.w,.046,.234,10.179,10.256)
        # Fit thin zinc seams to each front's existing sloping top.
        for i in range(ceil(w.w/.444)):
            x=min(w.w-.012,.023+.444*i)
            t=w.height(x)-.062
            if t>10.291:w.box('Steel',x,x+.011,.037,.077,10.256,t)


def retail(w,sign):
    W=w.w
    split=.653*W
    w.skirt('Graphite',0,W,3.641,.046)
    w.courses(0,split,3.498,7.061,'Brick')
    w.shop(.36,split-.381,3.165,6,2.367,(),edge='Obsidian')
    for l,r in ((0,.322),(split-.352,split)):
        w.pier('DarkBrick',l,r,3.528,.283)
    w.soffit(0,split,3.132,.782)
    # Projected black balcony slab, wide dark window and slim bars.
    w.window(.467,split-.46,4.071,6.362,6,'Graphite','Pane3',(0,5))
    w.box('Graphite',.18,split-.138,.052,.848,3.492,3.804)
    w.box('Steel',.161,split-.122,.828,.889,3.473,3.836)
    rail(w,.224,split-.18,3.8,.813,1.029)
    for x in (.232,split-.199):
        w.box('Steel',x-.018,x+.018,.128,.862,4.83,4.869)
        for i in range(6):
            d=.148+.127*i
            w.box('Graphite',x-.013,x+.014,d-.01,d+.01,3.81,4.85)
    # Folded zinc stairwell at the right. Keep blank glass for unverified
    # lettering and separate the road number from commercial branding.
    w.skirt('Stone',split,W,7.27,.078)
    n=ceil((W-split)/.311)
    for i in range(n):
        x=split+(W-split)*i/n
        end=split+(W-split)*(i+1)/n
        w.skirt('Graphite' if i%4 else 'Stone',x+.007,end-.007,7.37,.089,w.trim)
        w.pier('Steel',x-.007,x+.006,7.36,.115)
    w.shop(split+.72,W-.791,2.94,2,2.363,(0,1))
    w.window(split+.72,W-.791,2.97,6.949,3,'Obsidian','Pane0',(2,))
    w.box('Blue',W-.714,W-.184,.12,.207,1.324,1.747)
    w.text(sign,'32',W-.445,1.535,.235,.379,.231)
    w.soffit(split+.365,W-.427,2.924,.498)
    # Asymmetric gable suggested by the street image. Keep the existing
    # roof and registered highest point, never cut the survey shell.
    w.panel('Shade',0,W,7.059,8.276,.031)
    apex=W*.423
    for a,b,za,zb in ((0,apex,7.165,8.271),(apex,W,8.271,7.379)):
        w.skin('Graphite',[w.p(a,.123,7.014),w.p(b,.123,7.014),
                           w.p(b,.123,zb),w.p(a,.123,za)])
        w.slope('Obsidian',a,b,.099,.361,za,zb,.105)
        for j in range(1,ceil((b-a)/.232)):
            x=a+j*.232
            z=za+(zb-za)*(x-a)/(b-a)
            if z>7.16:w.box('Steel',x-.009,x+.009,.122,.157,7.022,z-.095)


def build(obj,component,h,batches):
    key=obj.name
    assert key in KEYS and abs(h-{ONE:13.,RETAIL:8.28}[key])<.001
    assert obj['floors']==(3 if key==ONE else 2)
    paving=Pavement(obj)
    outline=STEP if key==ONE else SOUTH
    directed=[Street(obj,component,paving,edge) for edge in zip(outline,outline[1:])]
    remove_old(key,directed,batches)
    sign=component('Sign')
    if key==ONE:
        one(directed,sign)
        obj['profile']='gail36_zinc_brick'
    else:
        # The two near-collinear segments are 0.4 mm apart at the shared
        # vertex. Run a continuous row without modifying this coordinate.
        retail(Street(obj,component,paving,(SOUTH[0],SOUTH[-1])),sign)
        obj['profile']='gail1_32_brick_gable'
    obj['front_grade_estimate']=True
