"""Solheim street details. Public roads and the existing GIS plinth stay closed.

The two wings are on one lot.  All distances along each wall are in metres
from its left edge when seen from outside.  Do not modify solheim.Bay as
other, independently reviewed studies import it.
"""
from math import cos, pi, sin

from frontage_grade import Pavement
from solheim import (A, B, HEIGHT, KEYS, RUNS, Bay, _bar, _sign,
                     clear_visible, east, passage)


def post(w, x, half, head):
    # Both bands run *below* the blue emblem. Height is referenced to the
    # pavement at the column centre, not the higher reference plinth.
    l,r=x-half,x+half
    z=w.surface(*w.p(x,.261,0)[:2],clip=False)
    w.post(l,r,head,.263,'Frame')
    w.post(l-.006,r+.006,z+.107,.27,'Obsidian')
    lower=z+.867
    for y,mat in ((lower,'Brass'),(lower+.07,'Obsidian')):
        w.box(mat,l-.003,r+.003,.028,.268,y,y+.064)
    return z


def lantern(w, x):
    """Capped metal lantern on the black and gold banded column."""
    w.box('Graphite',x-.056,x+.056,.245,.296,1.351,1.56)
    w.box('Stone',x-.021,x+.021,.272,.405,1.465,1.499)
    w.box('Light',x-.070,x+.070,.29,.421,1.201,1.376)
    for u in (x-.08,x+.071):
        w.box('Graphite',u,u+.011,.282,.433,1.188,1.395)
    w.box('Graphite',x-.089,x+.089,.276,.442,1.178,1.203)
    corners=[w.p(x+u,d,1.387) for u,d in ((-.109,.45),(.109,.45),(.109,.27),(-.109,.27))]
    w.trim('Stone',corners+[w.p(x,.354,1.494)],[(0,3,2,1),(0,1,4),(1,2,4),(2,3,4),(3,0,4)])


def guard(w, x, ground):
    """White diagonal bands on the dark wrap beneath the gold line."""
    for face in range(2):
        def point(y,z,offset):
            if face:
                return w.p(x+offset,.273-y,z)
            return w.p(x-y,.273+offset,z)
        def band(mat,coords,depth):
            pts=[point(u,ground+z,depth) for u,z in coords]
            w.trim(mat,pts[::-1] if face else pts)
        band('Obsidian',((.106,.106),(0.,.106),(0.,.861),(.106,.861)),0.)
        for j in range(4):
            z=.116+.187*j
            band('Frame',((.106,z+.087),(0.,z),(0.,z+.085),(.106,z+.172)),.002)


def entrance_a(w, middle, sign):
    # The actual doors sit back under the piloti. The view from 2477 faces
    # them on the LEFT of the Sol/Heim post. Transfer their projection to the
    # neighbouring wall without claiming an interior or cutting the shell.
    from fieldwork import lettering
    x=1.887
    a,b=x-.717,x+.717
    w.skirt('Stone',.471,3.10,2.166,.119)
    w.skirt('Obsidian',.613,1.046,1.734,.152)
    w.skirt('Smoked',a,b,1.812,.155,w.glass)
    for u in (a,x,b):
        w.post(u-.024,u+.024,1.824,.198,'Brass')
    w.box('Brass',a,b,.143,.201,1.687,1.813)
    w.box('Graphite',.501,3.119,.089,.275,1.851,2.267)
    w.box('Alu',.478,3.124,.084,.295,2.243,2.31)
    for u in (x-.058,x+.058):
        w.box('Brass',u-.012,u+.012,.189,.226,.216,.923)
    # Keep the original font, orientation and letter spacing. Only move
    # the A plaque. Sol, Heim, the sunburst and the B plaque do not move.
    to=w.p(x,.296,2.063)
    at=middle.p(2.227,.296,2.063)
    shift=tuple(p-q for p,q in zip(to,at))

    def translated(u,d,z):
        return tuple(a+b for a,b in zip(middle.p(u,-d,z),shift))
    lettering(sign,translated,'A동','Brass',2.227,2.063,.296,.721,.249)
    w.box('Graphite',2.648,2.778,.112,.183,.617,.831)
    w.box('Cover',2.674,2.752,.176,.188,.685,.797)
    # Pale vertical cabinet in the recess. The subdivisions are approximate.
    w.box('Stone',2.815,3.099,.111,.179,-.12,1.531)
    for j in range(5):
        z=-.084+.317*j
        w.box('Ivory',2.827,3.087,.173,.197,z,z+.306)
        for u in (2.898,2.962):
            w.panel('Stone',u,u+.037,z+.155,z+.204,.199,w.trim)
    post(w,.218,.186,2.135)
    base=post(middle,.546,.481,2.147)
    post(middle,middle.w-.205,.171,2.147)
    _sign(middle,.546,sign)
    for bay,u in ((w,.218),(middle,.546)):
        lantern(bay,u)
    guard(middle,1.034,base)


def entrance_b(w, sign):
    """Keep the original gold lettering. The two street piers sit nearer
    the middle-left and right edges than in the first study."""
    from fieldwork import lettering
    x=w.w-1.476
    a,b=x-1.064,x+1.064
    w.skirt('Stone',a-.079,b+.079,2.228,.123)
    w.skirt('Smoked',a,b,1.808,.155,w.glass)
    for u in (a,x-.463,x+.463,b):
        w.post(u-.023,u+.023,1.841,.201,'Brass')
    w.box('Alu',a,b,.149,.216,1.775,1.814)
    w.box('Graphite',a-.118,b+.119,.085,.275,1.864,2.291)
    w.box('Alu',a-.143,b+.145,.086,.294,2.245,2.31)
    w.box('Brass',x+.316,x+.346,.195,.244,.276,.976)
    lettering(sign,lambda u,d,z:w.p(u,-d,z),'B동','Brass',x,2.063,.296,.721,.249)
    for u in (1.741,w.w-.175):
        base=post(w,u,.156,2.333)
        lantern(w,u)
        guard(w,u+.163,base)
    w.box('Steel',a-.632,a-.134,.079,.217,.233,.933)
    for j in range(4):
        z=.251+.166*j
        w.box('Alu',a-.61,a-.155,.211,.235,z,z+.158)
        w.panel('Obsidian',a-.573,a-.203,z+.096,z+.121,.237,w.trim)


def south(front, levels, sign):
    left,_,middle,_,blind=front
    for i,w in enumerate(front):
        w.cladding(2.361,1.048,.507,'Concrete')
        w.pilot(2.129,'Concrete',inner_left=i==4,inner_right=i==3)
    entrance_a(left,middle,sign)
    base=post(blind,blind.w-.26,.199,2.135)
    guard(blind,blind.w-.054,base)
    for z in levels[:2]:
        left.window(.62,2.405,z+.683,z+2.078,(.5,),'Frame')
        middle.window(.638,3.221,z+.078,z+2.224,(.5,),'Frame','Pane1')
        middle.rail(.525,3.331,z,.978)
        for d in (.094,.173,.257,.363):
            middle.box('Steel',.496,3.368,d-.012,d+.012,z-.071,z-.016)
        for i in range(26):
            u=.496+.114*i
            middle.box('Alu',u,u+.018,.086,.376,z-.024,z-.003)
    top=levels[-1]
    left.panel('Stone',.094,left.w-.094,top-.093,top+.29,.079)
    left.rail(.117,left.w-.121,top,.963)
    middle.window(.329,middle.w-.341,top+.974,top+2.027,(.5,),'Frame')


def return_a(w,levels):
    # Only the first return (GIS edge 9 -> 8) is wide enough on the June
    # image to separate the short vents from the larger paired lights.
    w.skirt('Concrete',0,w.w,.361,.047)
    w.cladding(.341,1.012,.512,'Concrete')
    for z in levels[:2]:
        w.window(.318,.893,z+1.343,z+1.937,(),'Frame','Smoked')
        w.window(1.339,3.618,z+.446,z+2.219,(.5,),'Frame','Pane1')
        w.rail(1.31,3.65,z+.357,.642)


def passage_b(w,levels):
    # East wall facing A. The camera sees two dark vertical pipes, three
    # pairs of short windows, longer two-light slots, and separate tall
    # lights. The last northern bay remains as authored.
    end=w.right
    w.skirt('Obsidian',0,8.143,2.342,.061)
    w.skirt('Shade',.025,8.096,2.196,.085)
    w.box('Alu',0,8.143,.015,.17,2.251,2.361)
    w.skirt('Concrete',8.143,end,.332,.059)
    for l,r,start,mat in [(0,2.898,2.343,'Cover'),(2.898,8.143,2.343,'Alu'),(8.143,end,.319,'Alu')]:
        w.left,w.right=l,r
        w.cladding(start,1.011,.506,mat)
    w.left,w.right=0,end
    for u in (3.14,7.536):
        post(w,u,.211,2.337)
    for z in levels:
        w.window(3.38,4.026,z+1.224,z+1.925,(.5,),'Frame','Smoked')
        w.window(4.86,6.504,z+1.197,z+1.676,(.5,),'Frame','Smoked')
        w.window(8.383,8.884,z+1.241,z+1.917,(),'Frame','Smoked')
        w.window(9.24,10.72,z+.61,z+2.038,(.5,),'Frame')
        w.box('Steel',10.766,10.82,.072,.536,z+1.684,z+1.738)
    for u in (.125,8.156):
        w.drain(u)
    # Paired pale metal lines next to the horizontal windows turn toward
    # the back over the parking opening. No guessed connection beyond it.
    for u,z in [(4.561,2.597),(4.668,2.704)]:
        joint=w.p(u,.271,z)
        _bar(w,'Alu',w.p(u,.271,10.98),joint,.026)
        _bar(w,'Alu',joint,w.p(end-.12,.271,z),.026)
        for h in (3.12,4.91,6.72,8.23,9.78,10.92):
            w.box('Steel',u-.033,u+.033,.069,.284,h,h+.033)
    for x in (5.03,6.558,7.853,9.073,10.94,11.966):
        w.box('Steel',x-.021,x+.021,.065,.302,2.563,2.742)


def dormer(w):
    # Four lights above the broad western balcony, not over the short
    # paired window. Fit the cheeks to the existing west plane. This
    # overlay leaves the pitched mass and Roof layer intact.
    lo,hi=.327,w.w-.166
    front,back=-.423,-2.734
    def base(x,d):
        # Roof sheet is .032 above the pitched body. Lap each cheek 6 mm.
        return w.height(x)-.46*d+.026
    top=14.952
    for x in (lo,hi):
        assert base(x,back)<top-.021
        assert base(x,front)<13.818
    w.box('Zinc',lo-.055,hi+.055,back-.02,front+.133,top,top+.034)
    for x,normal in [(lo,-1),(hi,1)]:
        pts=[w.p(x,d,z)for d,z in ((front,base(x,front)),(back,base(x,back)),(back,top),(front,top))]
        w.trim('Zinc',pts if normal==1 else pts[::-1])
        for j in range(7):
            d=front-.169-.321*j
            w.box('Steel',x-.013,x+.013,d-.016,d+.016,base(x,d)-.006,top)
    for d,reverse in ((front,False),(back,True)):
        pts=[w.p(x,d,z)for x,z in ((lo,base(lo,d)),(hi,base(hi,d)),(hi,top),(lo,top))]
        w.trim('Zinc',pts[::-1] if reverse else pts)
    x0,x1=lo+.273,hi-.268
    for j in range(4):
        a=x0+j*(x1-x0)/4
        b=a+(x1-x0)/4
        w.panel(('Smoked','Pane1','Pane0','Pane2')[j],a,b,13.843,14.777,front+.034,w.glass)
    for j in range(5):
        a=x0+j*(x1-x0)/4
        w.box('Frame',a-.026,a+.026,front+.011,front+.084,13.813,14.811)
    for z in (13.812,14.776):
        w.box('Frame',x0-.031,x1+.031,front,front+.088,z,z+.045)
    w.box('Alu',x0-.088,x1+.088,front,front+.142,13.773,13.817)


def condenser(w,x,z):
    """Observed pale box and circular grille behind a guard, no logo."""
    for u in (x-.278,x+.278):
        w.box('Stone',u-.046,u+.046,.175,.311,z-.014,z+.057)
    w.box('Alu',x-.417,x+.417,.17,.313,z+.05,z+.702)
    w.box('Frame',x-.425,x+.425,.163,.317,z+.7,z+.734)
    def rim(i,r,d):
        return w.p(x-.052+r*cos(i*pi/12),d,z+.379+r*sin(i*pi/12))
    for i in range(24):
        w.trim('Steel',[rim(i,.273,.315),rim(i+1,.273,.315),w.p(x-.052,.315,z+.379)])
        w.trim('Frame',[rim(i,.268,.318),rim(i,.287,.318),rim(i+1,.287,.318),rim(i+1,.268,.318)])
    for j in range(-6,7):
        r=(.266**2-(.04*j)**2)**.5
        w.panel('Cover',x-.052-r,x-.052+r,z+.372+.04*j,z+.384+.04*j,.319,w.trim)


def west(front, levels, sign):
    *side,street=front
    for w in front:
        w.cladding(2.568,1.191,.613,'Alu')
        w.pilot(2.331,'Alu')
    small,large=side[2],side[4]
    for w in (small,large):
        w.post(.021,.389,2.337,.208,'Frame')
    side[6].post(.014,side[6].w-.017,2.335,.093,'Concrete')
    entrance_b(street,sign)
    for z in levels:
        small.window(.474,small.w-.492,z+.691,z+2.064,(.5,),'Frame')
        large.window(.416,large.w-.406,z+.078,z+2.27,(.5,),'Frame','Pane1')
        large.box('Frame',.281,large.w-.271,.032,.426,z-.131,z-.01)
        large.rail(.348,large.w-.344,z,.98)
        for a,b in ((1.09,3.095),(4.277,6.497)):
            street.window(a,b,z+.531,z+2.061,(.5,),'Frame')
    for z in levels[:2]:
        condenser(large,large.w-1.004,z)
    small.drain(small.w-.166)
    side[6].drain(side[6].w-.238)
    dormer(large)


def build(obj,component,h,batches):
    key=obj.name
    assert key in KEYS and obj['floors']==4 and abs(h-HEIGHT[key])<.001
    grade=Pavement(obj)
    stations=RUNS[key]
    if key==A:
        passage_ends=((-187.664,550.765),stations[0])
        levels=(2.707,5.775,8.843)
    else:
        passage_ends=(stations[-1],(-192.366,549.072))
        levels=(2.891,6.038,9.185)
    corridor=Bay(obj,component,grade,passage_ends)
    front=[Bay(obj,component,grade,edge)for edge in zip(stations,stations[1:])]
    if key==A:
        corridor.left=corridor.w-5.908
        turn=Bay(obj,component,grade,(stations[-1],(-179.274,543.453)))
        clear_visible(batches,key,[*front,corridor,turn])
        passage(corridor,key,levels)
        south(front[:5],levels,component('Sign'))
        east(front[5:],levels)
        return_a(turn,levels)
    else:
        corridor.right=12.118
        clear_visible(batches,key,[*front,corridor])
        passage_b(corridor,levels)
        west(front,levels,component('Sign'))
    obj['profile']='solheim_east' if key==A else 'solheim_west'
    obj['front_grade_estimate']=True
    obj['street_walls']=len(front)+(2 if key==A else 1)
