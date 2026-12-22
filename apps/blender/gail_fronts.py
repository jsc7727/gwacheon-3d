"""Gail-ro street fronts only. Deferred studies, never invoked on import.

Retain the two pitched solids and their present roof geometry. The house
receives additive trim. The commercial building replaces only the generic
street panels on the southwest wall and adjoining narrow south return.
"""
from math import atan2, ceil, cos, hypot, pi, sin

from architecture import block
from frontage_grade import Pavement


HOUSE, TWOI = 'B_418', 'B_12411'
WEST = ((-253.103, 702.802), (-252.99, 694.922))
SOUTHWEST = ((-295.296, 443.252), (-278.502, 431.174))
RETURN = (SOUTHWEST[1], (-272.459, 429.299))


class Wall:
    """Left-to-right wall axis in the district's local ENU system."""
    def __init__(self, obj, component, surface, edge):
        (x,y),(u,v) = edge
        self.w = hypot(u-x,v-y)
        self.a,self.b = (u-x)/self.w,(v-y)/self.w
        self.x,self.y = x,y
        self.skin = component('Facade')
        self.trim = component('Detail')
        self.glass = component('Glazing')
        self.surface = surface
        # pitched_roof may split this wall at the ridge. Use its current
        # vertices, even for the asymmetric roof over the short return.
        low,top = [],[]
        for pt in obj.data.vertices:
            east,north,z = pt.co+obj.location
            s,d = self.local(east,north)
            if abs(d)<.003 and -.003<=s<=self.w+.003:
                (low if z<.01 else top).append((s,z))
        assert all(any(abs(s-u)<.003 for s,z in low) for u in (0,self.w))
        self.top = sorted(top)
        assert len(top)>1 and abs(self.top[0][0])<.003 and abs(self.top[-1][0]-self.w)<.003

    def local(self,e,n):
        u,v = e-self.x,n-self.y
        return self.a*u+self.b*v,self.b*u-self.a*v

    def p(self,x,d,z):
        return self.x+self.a*x+self.b*d,self.y+self.b*x-self.a*d,z

    def height(self,x):
        for (a,h),(b,t) in zip(self.top,self.top[1:]):
            if b-a>.0001 and x<b:
                return h+(t-h)*max(0.,(x-a)/(b-a))
        return self.top[-1][1]

    def box(self,mat,l,r,d,e,b,t):
        assert l<r and d<e and b<t
        block(self.trim,mat,lambda x,y,z:self.p(x,-y,z),l,r,-e,-d,b,t)

    def panel(self,mat,l,r,b,t,d,submit=None):
        (submit or self.skin)(mat,[self.p(x,d,z) for x,z in ((l,b),(r,b),(r,t),(l,t))])

    def skirt(self,mat,l,r,top,d,submit=None):
        n = max(1,ceil((r-l)/.15))
        vs = []
        for i in range(n+1):
            x = l+i*(r-l)/n
            e,north,_ = self.p(x,d,0.)
            bottom = self.surface(e,north,clip=False)-.022
            assert bottom<top
            vs.extend([(e,north,bottom),(e,north,top)])
        (submit or self.skin)(mat,vs,[(j,j+2,j+3,j+1) for j in range(0,n*2,2)])

    def slope(self,mat,l,r,d,e,b,t,thickness):
        def f(x,y,z):
            return self.p(x,-y,b+(x-l)*(t-b)/(r-l)+z)
        block(self.trim,mat,f,l,r,-e,-d,-thickness,0.)


def _house(w,h):
    # Existing house_studies uses 47% of this wall for the centre of
    # the upper three-light window. Preserve its frame and original glass.
    eave = h-h*.21
    center = w.w*.47
    arch = eave-.992
    for i in range(32):
        def arc(j,r):
            a = pi*j/32
            return w.p(center+r*cos(a),.294,arch+r*sin(a))
        w.trim('Obsidian',[arc(i,.913),arc(i,.955),arc(i+1,.955),arc(i+1,.913)])
        w.trim('Frame',[arc(i,.955),arc(i,1.054),arc(i+1,1.054),arc(i+1,.955)])
    for x in (center-.972,center+.935):
        w.box('Frame',x,x+.037,.211,.286,eave-2.203,arch+.04)
    w.box('Frame',center-1.121,center+1.121,.088,.364,eave-2.321,eave-2.222)
    w.box('Alu',center-1.074,center+1.074,.326,.372,eave-2.334,eave-2.312)
    # The rakes describe the observed west gable, independent of the
    # current approximate roof ridge. Clip the apex to the existing mass.
    apex = min(w.height(center)-.04,arch+1.51)
    # Continue the pale face above the original rectangular wall up to
    # the rake. The underlying roof edge slopes toward the south.
    w.skin('Ivory',[w.p(center+(ex-center)*(apex-eave+.03)/(apex-arch+.034),.041,eave-.03)
                    for ex in (0.,w.w)] + [w.p(center,.041,apex)])
    for a,b,lo,hi in ((-.064,center,arch-.034,apex),(center,w.w+.064,apex,arch-.034)):
        w.slope('Frame',a,b,.05,.304,lo-.088,hi-.088,.128)
        w.slope('Obsidian',a,b,.04,.369,lo,hi,.095)
        w.slope('Zinc',a,b,.359,.383,lo-.076,hi-.076,.026)
    # Add fine ivory brick joints over the blank material only. No facade
    # coverage or invented door on the ivy-obscured north wall.
    for row in range(1,94):
        z = .24+.082*row
        if z>=eave-.09: break
        w.panel('Sand',.02,w.w-.02,z,z+.006,.044,w.trim)
        for j in range(32):
            x = .063+(j+.5*(row%2))*.249
            if x<w.w-.02:
                w.panel('Sand',x,x+.006,z+.006,z+.082,.044,w.trim)
    w.skirt('Concrete',.014,w.w-.014,.106,.077)
    # The dark opening in the shaded recess could be either a window or
    # a door. Its height above the ground is left as in the previous study.
    z = eave*.34
    # One rectangular projection is visible. Keep the hidden side free
    # of extra supports. Sample each corner to avoid a floating base.
    corners = [(w.w*.54-.41,.504),(w.w*.54-.033,.504),
               (w.w*.54-.033,.051),(w.w*.54-.41,.051)]
    pillar = [w.p(x,d,w.surface(*w.p(x,d,0)[:2],clip=False)-.034) for x,d in corners]
    pillar += [w.p(x,d,z+.12) for x,d in corners]
    w.trim('Ivory',pillar,[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)]
           +[(0,3,2,1),(4,5,6,7)])
    left,right = .19,w.w*.54+.054
    def canopy(x,y,h):
        return w.p(x,-y,z+.42+.31*y+h)
    block(w.trim,'Frame',canopy,left,right,-.847,-.025,-.114,0.)
    block(w.trim,'Graphite',canopy,left-.02,right+.02,-.872,-.011,0.,.047)
    for i in range(10):
        x=left+.065+i*(right-left-.14)/9
        block(w.trim,'Zinc',canopy,x,x+.018,-.853,-.02,.044,.084)


def _remove_panels(batches,walls):
    """Discard only faces outside the two photographed planes.

    The source polygon is convex. A face wholly on an exterior side of
    either street plane is part of the original trim there. The other
    sides, equipment, roof and any sign geometry are never replaced.
    """
    for k,(pts,faces) in list(batches.items()):
        if k[0]!=TWOI or k[1] not in ('Facade','Trim','Glazing'):continue
        def outside(w):
            return {i for i,(x,y,_) in enumerate(pts)
                    for s,d in [w.local(x,y)] if -.05<s<w.w+.05 and .005<d<.9}
        cut = [outside(w) for w in walls]
        kept = [f for f in faces if not any(group.issuperset(f) for group in cut)]
        if len(kept)==len(faces): continue
        if not kept:
            del batches[k]
        else:
            ids = sorted({i for f in kept for i in f})
            remap = {i:j for j,i in enumerate(ids)}
            batches[k] = ([pts[i] for i in ids],[tuple(remap[j] for j in f) for f in kept])


def _vent(w,x,y,z):
    # Pairs of small opening lights sit in the two-storey glazed field.
    w.panel('Graphite',x,y,z,z+.589,.189,w.trim)
    half = .5*(x+y)
    for a,b in ((x+.05,half-.024),(half+.024,y-.05)):
        w.panel('Pane2',a,b,z+.061,z+.533,.208,w.glass)
        w.box('Zinc',a,b,.194,.238,z+.04,z+.068)
        for s in (a+.041,b-.113):
            w.box('Alu',s,s+.072,.207,.242,z+.519,z+.557)
    for a in (x,half-.021,y-.042):
        w.box('Steel',a,a+.042,.133,.248,z,z+.589)
    for level in (z,z+.552):
        w.box('Obsidian',x,y,.139,.247,level,level+.043)


def _twoi(w,corner,miter):
    left = -miter if corner else 0.
    right = w.w if corner else w.w+miter
    x0 = left if corner else .157*w.w
    panes = 3 if corner else 9
    sill,head,break_z = 4.17,.804,7.34
    # Use one continuous brick finish under both glaze zones. The top
    # and the flashing inherit slopes from the actual triangulated roof.
    w.skirt('Brick',left,right,sill,.103)
    knots = sorted(set([left,right]+[x for x,z in w.top if left+.01<x<right-.01]))
    for a,b in zip(knots,knots[1:]):
        lo,hi=w.height(a),w.height(b)
        w.skin('Brick',[w.p(a,.103,sill),w.p(b,.103,sill),w.p(b,.103,hi),w.p(a,.103,lo)])
        w.slope('Graphite',a,b,.025,.218,lo,hi,.132)
        w.slope('Zinc',a,b,.216,.241,lo-.105,hi-.105,.035)
    if not corner:
        l,r=x0,.909*w.w
        step=(r-l)/8
        w.box('Shade',l-.071,r+.071,.117,.192,3.235,3.327)
        for i in range(8):
            a,b=l+i*step,l+(i+1)*step
            w.skirt('Pane1' if i in (0,1,2) else 'Pane3',a,b,3.236,.145,w.glass)
        for i in range(9):
            a=l+i*step
            w.skirt('Graphite',a-.027,a+.027,3.284,.201,w.trim)
        # Projecting brick reveals frame the inset shop window. Joints
        # on the vertical returns are turned relative to the spandrel.
        for a,b in ((l-.127,l-.027),(r+.027,r+.127)):
            w.skirt('Brick',a,b,3.32,.238,w.trim)
            for x,reverse in ((a,True),(b,False)):
                east,north,_=w.p(x,.239,0.)
                low=w.surface(east,north,clip=False)-.033
                pts=[w.p(x,d,z) for d,z in ((.238,low),(.1,low),(.1,3.32),(.238,3.32))]
                w.trim('DarkBrick',pts[::-1] if reverse else pts)
        w.box('Brick',l-.127,r+.127,.097,.238,3.326,3.43)
        w.box('DarkBrick',l-.127,r+.127,.198,.238,3.292,3.326)
        w.box('DarkBrick',x0-.125,x0,.104,.208,sill,w.height(x0)-head)
        # Two small projecting pale fixtures on the brick pier. Their
        # function cannot be identified from this camera angle.
        for z in (7.19,9.95):
            w.box('Frame',1.13,1.275,.092,.193,z,z+.128)
            w.box('Ivory',1.163,1.242,.165,.278,z-.021,z+.106)
    else:
        # Small pale projection below the corner glazing. Omit the lettering
        # behind the windows and the unconfirmed uses of the fixtures.
        w.box('Frame',w.w*.759,w.w*.759+.118,.096,.256,3.675,3.79)
    step=(right-x0)/panes
    for i in range(panes):
        a,b=x0+i*step,x0+(i+1)*step
        w.panel('Pane0',a,b,sill,break_z,.147)
        w.panel('Pane3',a,b,break_z,break_z+.698,.147)
        # Split the pane that crosses the ridge. A single quad there
        # would leave visible brick triangles under the flashing.
        bounds=[a]+[s for s in knots if a+.01<s<b-.01]+[b]
        for l,r in zip(bounds,bounds[1:]):
            w.skin('Pane1',[w.p(l,.147,break_z+.698),w.p(r,.147,break_z+.698),
                            w.p(r,.147,w.height(r)-head),w.p(l,.147,w.height(l)-head)])
            w.slope('Steel',l,r,.132,.187,w.height(l)-head+.041,w.height(r)-head+.041,.058)
        if i in ((1,) if corner else (3,7)):
            for z in (5.18,8.884):
                _vent(w,a+.047,b-.047,z)
    for i in range(panes+1):
        x=x0+i*step
        w.box('Steel',x-.027,x+.027,.129,.187,sill-.048,w.height(x)-head+.014)
    for z in (sill,break_z,break_z+.698):
        w.box('Steel',x0,right,.119,.192,z-.027,z+.027)
    for edge in (sill-.234,sill-.181,sill-.127):
        w.panel('DarkBrick',x0,right,edge,edge+.009,.114,w.trim)


def build(obj,component,h,batches):
    assert obj.name in (HOUSE,TWOI) and obj['floors']==3
    surface = Pavement(obj)
    if obj.name==HOUSE:
        assert abs(h-10.1)<.002
        _house(Wall(obj,component,surface,WEST),h)
        obj['profile']='gail_west_arch'
    else:
        assert abs(h-13.77)<.002
        main,side=[Wall(obj,component,surface,edge) for edge in (SOUTHWEST,RETURN)]
        _remove_panels(batches,[main,side])
        turn=atan2(main.a*side.b-main.b*side.a,main.a*side.a+main.b*side.b)
        miter=.145*sin(turn)/(1+cos(turn))
        _twoi(main,False,miter)
        _twoi(side,True,miter)
        obj['profile']='gail_twoi'
    obj['front_grade_estimate']=True
