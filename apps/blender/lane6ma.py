"""Street walls of Kara House and Irim Home. Local ENU metres.

Front and corner edges are fixed by the municipal polygon, including the
two collinear splits and the return of no. 18. Roof and plinth stay as built.
"""
from math import ceil, cos, pi, sin

from frontage_grade import Pavement
from gail_houses import remove_old
from lane6_shops import Street

KARA, IRIM = KEYS = ('B_13053', 'B_12915')
HEIGHT = {KARA: 15.95, IRIM: 19.65}
NORTH = {
    KARA: ((147.018, -135.161), (137.741, -130.208)),
    IRIM: ((115.052, -117.382), (107.936, -113.58)),
}
RETURN = (NORTH[IRIM][1], (106.478, -116.308))


class Bay(Street):
    def label(self,text,x,z,d,width,h,material='Frame'):
        from fieldwork import lettering
        lettering(self.sign,lambda x,y,z:self.p(x,-y,z),text,material,x,z,d,width,h)

    def iron(self,l,r,b):
        # Rectangular black balcony frame with two narrow side returns.
        self.box('Steel',l-.035,r+.035,.092,.445,b-.12,b-.029)
        self.box('Obsidian',l,r,.406,.458,b-.036,b+.028)
        self.box('Graphite',l,r,.407,.461,b+.957,b+1.038)
        n=ceil((r-l)/.124)
        for i in range(n+1):
            x=l+i*(r-l)/n
            a=.022 if i in (0,n) or i%6==0 else .011
            self.box('Obsidian',x-a,x+a,.434-a,.434+a,b+.022,b+.962)
        for x in (l,r):
            self.box('Graphite',x-.023,x+.023,.096,.433,b+.969,b+1.038)
            for d in (.213,.317):
                self.box('Obsidian',x-.011,x+.011,d-.011,d+.011,b-.035,b+.969)

    def guard(self,l,r,b):
        # Half glazed and half horizontal tubes seen from the corner.
        self.panel('Pane2',l+.032,(l+r)/2,b+.035,b+.942,.25,self.glass)
        for z in (.049,.285,.505,.733,.944):
            self.box('Graphite',l if z in (.049,.944) else (l+r)/2,r,.251,.285,b+z,b+z+.034)
        for x in (l,(l+r)/2,r):
            self.box('Obsidian',x-.014,x+.014,.23,.279,b,b+.975)
            self.box('Steel',x-.022,x+.022,.168,.256,b+.912,b+.979)

    def triangle(self,mat,pts,depth):
        self.skin(mat,[self.p(x,depth,z) for x,z in pts])

    def club(self,x,b):
        # Narrow shaft, ferrule and tilted iron head on the dark panel.
        def p(u,v):return self.p(x+u+.152*v,.207,b+v-.152*u)
        self.trim('Alu',[p(-.017,.04),p(.017,.04),p(.017,1.42),p(-.017,1.42)])
        self.trim('Steel',[p(-.037,1.19),p(.037,1.19),p(.034,1.59),p(-.034,1.59)])
        ring=[p(.154+.203*cos(j*pi/9),.017+.086*sin(j*pi/9)) for j in range(18)]
        self.trim('Concrete',ring,[(0,j,j+1) for j in range(1,17)])


def kara(f,h):
    w=f.w
    top=3.62
    f.skirt('Shade',.004,w-.004,top,.042)
    # Two detached-looking pale piers, a shadow at both ends, and the
    # glass lobby between them. Depth stops at the uncut municipal mass.
    f.skirt('Graphite',.012,1.803,3.407,.086)
    f.skirt('Steel',8.818,w-.024,3.411,.088)
    f.shop(2.793,4.314,3.226,2,2.447,(0,1))
    f.shop(4.79,7.418,3.374,3,2.56,(1,))
    f.lower('PearlWhite',4.359,4.752,3.373,3.405,.235)
    f.lower('Ivory',7.467,8.018,3.38,3.403,.248)
    for a,b in ((1.82,2.746),(8.031,8.797)):
        f.lower('PearlWhite',a,b,3.397,3.417,.344)
        f.box('Alu',a+.023,b-.023,.324,.357,.107,.159)
        centre=(a+b)/2
        f.box('Alu',centre-.056,centre+.056,.332,.421,2.602,2.883)
        f.box('Frame',centre-.071,centre+.071,.409,.485,2.576,2.94)
        for edge in (a+.024,b-.052):
            f.box('Obsidian',edge-.009,edge+.028,.347,.379,.182,.852)
            for j in range(4):
                z=.208+j*.159
                f.slope('Yellow',edge-.01,edge+.03,.377,.382,z+.09,z+.127,.067)
    f.box('Graphite',2.145,2.429,.347,.369,1.303,1.622)
    f.label('26',2.287,1.481,.385,.185,.129)
    f.box('Obsidian',2.157,2.42,.346,.4,.254,.544)
    f.box('Zinc',4.419,4.613,.233,.269,1.256,1.529)
    f.box('Steel',0,w,.03,.315,3.385,3.62)
    f.box('Graphite',7.031,9.668,.294,.476,3.328,3.668)
    f.label('EETA',8.349,3.501,.511,1.795,.453)
    for x in (1.045,3.887,6.472,9.256):
        f.box('Light',x-.081,x+.081,.118,.294,3.366,3.384)
    f.light_panels(0,w,3.621,h-.095,9,17,'PearlWhite')
    for j,z in enumerate((3.888,7.249)):
        f.opening(.714,2.748,z+.672,z+2.516,2,(0,),tint='Pane1')
        f.opening(3.757,6.419,z+.367,z+2.521,3,(2,))
        f.opening(7.518,9.571,z+.509,z+2.521,2,(0,),tint='Pane0')
        for l,r in ((3.703,6.477),(7.462,9.622)):
            f.iron(l,r,z+.334)
        for l,r in ((.66,2.8),(7.443,9.634)):
            f.box('Steel',l,r,.058,.242,z+.226,z+.486)
        if j:f.sill_strip(0,w,z+3.308,.233)
    f.opening(.988,3.26,11.046,12.932,2,(1,))
    f.opening(4.713,9.25,10.964,12.948,3,(2,),tint='Pane1')
    # The left light opens towards the ridge. In the second light the
    # sill slopes up to the right. These are not mirror-image apertures.
    for left,right,base,cap,inverted in (
            (.94,4.453,13.395,15.203,False),(5.16,8.896,13.395,15.203,True)):
        def tri(s):
            if inverted:
                return [(left+s,base+1.65*s),(right-3*s,cap-s),(left+s,cap-s)]
            return [(left+3*s,base+s),(right-s,base+s),(right-s,cap-1.65*s)]
        f.triangle('Graphite',tri(0),.123)
        f.triangle('Pane3',tri(.078),.154)
        x=left if inverted else right
        horizontal=cap if inverted else base
        f.box('Steel',left,right,.097,.217,horizontal-.062,horizontal+.032)
        f.box('Steel',x-.032,x+.032,.097,.214,base-.021,cap+.034)
        f.slope('Graphite',left,right,.083,.216,base+.03,cap+.03,.061)
    f.tilted_trim(.023,4.819,13.732,h-.03)
    f.tilted_trim(4.819,w-.019,h-.03,15.261)


def irim(f,side,h):
    w=f.w
    for wall in (f,side):
        wall.skirt('Shade',0,wall.w,3.944,.044)
        wall.panel('WhiteBrick',0,wall.w,3.939,h-.065,.063)
        n=ceil((h-3.939)/.091)
        for j in range(1,n):
            z=3.939+j*(h-4.004)/n
            wall.panel('Concrete',0,wall.w,z,z+.006,.071,wall.trim)
        wall.cap(h)
    f.skirt('Obsidian',.02,2.523,3.754,.083)
    for a,b in ((2.525,2.914),(6.121,6.515)):
        f.lower('WhiteBrick',a,b,3.914,3.957,.249)
        for i in range(1,42):
            z=.092*i
            f.panel('Concrete',a,b,z,z+.006,.254,f.trim)
    f.shop(2.923,6.112,3.688,3,2.467)
    f.shop(6.524,w-.007,3.68,1,2.471,(0,))
    side.shop(.036,side.w-.267,3.67,3,2.462)
    for i in range(3):
        l=2.975+i*1.061
        f.panel('Obsidian',l,l+.953,.099,2.426,.18,f.trim)
        f.club(l+.189,.467)
    # The tile joints reach .254 m. Keep the whole backing ahead of them.
    f.box('Graphite',2.52,w-.02,.088,.260,2.886,3.962)
    f.box('Yellow',2.523,w-.024,.260,.267,3.354,3.894)
    # Separate the colours of the upper line from the two-tone lower row.
    f.label('골프용품 전문',4.431,3.627,.288,2.849,.374,'Frame')
    f.label('할인매장',6.779,3.627,.288,1.651,.374,'Crimson')
    f.label('인터넷보다 저렴',4.306,3.146,.274,1.964,.234,'Yellow')
    f.label('하게 판매합니다!',6.238,3.146,.274,1.915,.234,'Frame')
    for x in (3.352,7.183):
        f.box('Steel',x-.04,x+.04,.078,.279,3.982,4.369)
        f.box('Obsidian',x-.164,x+.164,.197,.327,3.979,4.084)
        f.box('Light',x-.114,x+.114,.221,.319,3.948,3.981)
    for j,z in enumerate((4.346,8.597,12.848)):
        for x in (.783,4.678):
            t=z+2.882
            f.opening(x,x+2.403,z+.475,t,2,(0,),tint='Pane0')
            f.guard(x-.047,x+2.45,z+.478)
        side.opening(.583,2.56,z+.486,z+2.874,2,(1,),tint='Pane1')
        side.guard(.543,2.599,z+.488)
        if j<2:f.panel('Building',0,w,z+3.552,z+3.6,.081)
    # No evidence of a fifth floor. The remaining wall above the
    # uppermost window is left with the same continuous brick finish.


def build(obj,component,h,batches):
    key=obj.name
    assert key in KEYS and obj['floors']==4 and abs(HEIGHT[key]-h)<.001
    paving=Pavement(obj)
    def frame(edge):
        wall=Bay(obj,component,paving,edge)
        wall.sign=component('Sign')
        remove_old(key,wall,batches)
        return wall
    front=frame(NORTH[key])
    if key==KARA:
        kara(front,h)
        obj['profile']='kara_26'
    else:
        irim(front,frame(RETURN),h)
        obj['profile']='irim_18'
    obj['front_grade_estimate']=True
