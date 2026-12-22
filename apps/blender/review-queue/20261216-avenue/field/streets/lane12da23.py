"""No. 23 on Gwacheon-daero 12da-gil. Local ENU metres, before ground.conform.

Read the north frontage, south shop and west return from the original GIS
edges. Leave the mass, Foundation and Roof intact. The parking space
and lobby are shallow front details, with no new passage through the body.
"""
from math import ceil, cos, pi, sin, sqrt

from daondang import clear_fronts, entry, sash
from frontage_grade import Pavement
from gail_fronts import Wall
from lane7d import grade
from lane12_panels import pipe
from two_lanes import lettering_on

KEY = 'B_13611'
# North faces south in the cameras. x increases from east to west.
FRONT = ((412.788, 367.002), (402.999, 366.989))
RETURN = (FRONT[1], (403.004, 363.571))
RECESS = (RETURN[1], (401.484, 363.569))
EAST = ((412.809, 351.667), FRONT[0])
WEST = (RECESS[1], (401.501, 351.651))
SOUTH = (WEST[1], EAST[0])
HEAD = 3.853
# Footprints of the wing wall and stairs, excluding the overhead canopy.
STAIR = (2.376, 4.589, .031, 1.541)


def slabs(w, bottom, cols, material='Building', step=.692):
    """Stone faces and folded joints clipped to every existing roof break."""
    for (l, a), (r, b) in zip(w.top, w.top[1:]):
        if r-l < .004:
            continue
        w.skin('Concrete', [w.p(x, .022, z) for x,z in
                           ((l,bottom), (r,bottom), (r,b-.013), (l,a-.013))])
        w.slope('Zinc', l, r, .031, .137, a-.009, b-.009, .064)
        w.slope('Alu', l, r, .106, .148, a-.015, b-.015, .033)
    rows = ceil((max(z for _, z in w.top)-bottom)/step)
    for i in range(cols):
        l, r = w.w*i/cols+.005, w.w*(i+1)/cols-.005
        for j in range(rows):
            b = bottom+j*step+.005
            t = b+step-.01
            a, c = min(t, w.height(l)-.078), min(t, w.height(r)-.078)
            if min(a,c) < b+.016:
                continue
            d = .044+.001*((i*23+j*5)%4)
            w.skin(material, [w.p(x,y,z) for x,y,z in (
                (l,d,b),(r,d,b),(r,d,c),(l,d,a),(l,.024,b),(r,.024,b),(r,.024,c))],
                [(0,1,2,3),(4,5,1,0),(1,5,6,2)])


def upper(w):
    slabs(w, HEAD, 9)
    for i, b in enumerate((4.228, 7.703)):
        for j, (l,r,sill) in enumerate(((.706,2.162,.0),(3.286,6.227,.0),(7.176,9.108,1.077))):
            sash(w, l, r, b+sill, b+2.348, (0., .5, 1.), blind=1 if (i,j)==(1,1) else None)
            # Narrow inset sash on one light. Black powder-coated perimeter
            # sits beyond the reflective face and returns to the stone jambs.
            x = l if not j else (l+r)*.5
            y = x+(r-l)*.5
            for a in (x+.052,y-.08):
                w.box('Obsidian', a,a+.028,.087,.125,b+sill+.047,b+2.301)
            for t in (b+sill+.048,b+2.277):
                w.box('Obsidian', x+.079,y-.079,.088,.126,t,t+.028)
            w.box('Steel', y-.114,y-.092,.113,.158,b+sill+.477,b+sill+.656)
    # 1211808545 and 1211808539 show three windows in the upper row.
    # The short high light is tucked inside the existing inclined envelope.
    sash(w, .754,2.186,12.281,13.555)
    sash(w, 4.112,5.672,11.207,13.878)
    sash(w, 7.176,9.108,12.281,13.555)
    # An inset peaked front under the current roof. Bound its upper point
    # by the existing mesh instead of moving the diagonal ridge or the eave.
    summit = w.w*.5
    high = w.height(summit)-.119
    high_light = 14.111+(high-14.111)*min(3.91,w.w-5.88)/summit-.424
    assert high_light>14.94
    sash(w,3.91,5.88,high_light-.64,high_light)
    for l,r,a,b in ((.018,summit,14.111,high),(summit,w.w-.018,high,14.111)):
        w.slope('Curb',l,r,.041,.208,a,b,.143)
        w.slope('Zinc',l,r,.169,.233,a-.105,b-.105,.047)


def column(w, l, r):
    w.skirt('Building', l,r,HEAD,.299)
    for x, rev in ((l, False),(r, True)):
        for a,b in ((.015,.153),(.153,.299)):
            pts = [w.p(x,d,grade(w,x,d)-.022) for d in (a,b)]
            pts.extend(w.p(x,d,HEAD) for d in (b,a))
            w.trim('Curb', pts[::-1] if rev else pts)
    for x in (l+.014,r-.027):
        w.box('PearlWhite',x,x+.013,.278,.308,grade(w,x,.298)-.022,HEAD)
    for i in range(6):
        z = HEAD-(i+1)*.684
        w.box('Concrete',l+.012,r-.011,.289,.307,z,z+.009)


def condenser(w, x, z):
    """Four separate outdoor units with housing, circular guard and feet."""
    for u in (x-.298,x+.296):
        w.box('Zinc',u-.051,u+.051,.433,.903,z,z+.077)
        w.box('Alu',u-.067,u+.067,.424,.912,z+.055,z+.078)
    w.box('PearlWhite',x-.43,x+.43,.486,.836,z+.078,z+.664)
    w.box('Frame',x-.442,x+.442,.475,.855,z+.646,z+.684)
    w.box('Alu',x+.188,x+.196,.828,.852,z+.108,z+.645)
    for i in range(5):
        a = z+.173+i*.051
        w.box('Concrete',x+.226,x+.372,.835,.857,a,a+.017)
    c, h = x-.118,z+.367
    n = 24
    # x cross z points outwards in this wall frame.
    verts = [w.p(c+radius*cos(2*pi*i/n),d,h+radius*sin(2*pi*i/n))
             for radius,d in ((.264,.858),(.241,.865),(.05,.876)) for i in range(n)]
    ring = [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    w.trim('Alu',verts[:2*n],ring)
    w.trim('Graphite',verts[n:],ring)
    w.trim('Frame',verts[2*n:])
    for i in range(-7,8):
        a = i*.031
        r = sqrt(.239**2-a*a)
        w.box('Alu',c-r,c+r,.869,.879,h+a-.004,h+a+.004)
    for a in (-.142,-.075,.075,.142):
        r = sqrt(.238**2-a*a)
        w.box('Frame',c+a-.006,c+a+.006,.878,.888,h-r,h+r)


def canopy(w):
    l, r = STAIR[0], w.w-.011
    b, t = 2.209, 2.986
    w.box('Graphite',l,r,.022,1.084,b,t)
    for i in range(7):
        x,y = l+(r-l)*i/7,l+(r-l)*(i+1)/7
        for j in range(3):
            z = b+(t-b)*j/3
            w.box('Stone', x+.005,y-.005,1.062,1.122,z+.006,z+(t-b)/3-.005)
    w.box('Zinc',l-.014,r+.006,.037,1.152,t-.012,t+.028)
    for x in (3.266,5.078,6.923,8.727):
        condenser(w,x,t+.028)
    # The masonry edge wrapping the stairs is a separate grounded object.
    x0,x1 = l,l+.252
    w.skirt('Stone', x0,x1,b,1.124)
    for x, rev in ((x0, False),(x1, True)):
        for i in range(8):
            s, e = .033+i*.1363,.033+(i+1)*.1363
            p = [w.p(x,d,z) for d,z in ((s,grade(w,x,s)-.022),(e,grade(w,x,e)-.022),(e,b),(s,b))]
            w.trim('Stone',p[::-1] if rev else p)
    for j in range(8):
        z = b-(j+1)*(t-b)/3
        w.box('Graphite', x0,x1,1.119,1.129,z,z+.008)
    for x in (3.31,5.44,7.86,9.107):
        w.box('Obsidian', x-.084,x+.084,.559,.727,b-.023,b+.01)
        w.box('Light', x-.059,x+.059,.584,.702,b-.027,b-.02)


def stairs(w):
    l, r, _, front = STAIR
    l += .29
    pitch, rise = .298,.159
    start = max(grade(w,l+(r-l)*i/14,front) for i in range(15))
    level = start+4*rise
    assert 1.917 < 2.151-level < 2.349
    w.skirt('Stone',l,r,start+rise-.019,front-.012)
    for i in range(4):
        d = front-pitch*i
        z = start+(i+1)*rise
        back = d-pitch if i<3 else .042
        w.box('Curb',l,r,back,d,z-.044,z)
        w.box('Graphite',l,r,d-.023,d,z-.06,z-.042)
        if i:
            w.box('Concrete',l,r,d-.042,d-.014,z-rise,z-.051)
        for j in range(3):
            a=d-.073-j*.013
            w.box('Zinc',l+.083,r-.082,a,a+.006,z-.004,z+.003)
        for x in (l,r-.022):
            a = [(d-.015,z-.043),(back,z-.043),(back,grade(w,x,back)-.022),
                 (d-.015,grade(w,x,d-.015)-.022)]
            pts=[w.p(x,u,h) for u,h in a]
            w.trim('Stone',pts if x==l else pts[::-1])
    # Inner landing and four treads share the entry sill. Do not extend the
    # threshold to the lower terrain behind the steps.
    sash(w,l+.048,r-.06,level+.053,2.132,(0,.29,1))
    x = l+.697
    w.box('Steel',x-.021,x+.021,.147,.192,level+.506,level+1.438)
    for z in (level+.568,level+1.399):
        w.box('Alu',x-.024,x+.024,.082,.169,z,z+.029)
    # Both rails and their feet stay over the original stair footprint.
    for x in (l+.105,r-.105):
        for i in range(4):
            d = front-pitch*i
            z = start+(i+1)*rise
            for j in range(3):
                v = d-.071-j*.088
                w.box('Obsidian',x-.013,x+.013,v-.012,v+.012,z,z+.946+.047*j)
            w.box('Graphite',x-.048,x+.048,d-.121,d-.028,z,z+.031)
        a,b=front-.015,front-pitch*4
        for offset in (.902,.189):
            vs = [w.p(x+u,d,start+rise+offset+rise*(front-d)/pitch+z)
                  for z in (0.,.046) for u,d in ((-.023,a),(.023,a),(.023,b),(-.023,b))]
            w.trim('Obsidian',vs,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    return level


def pilotis(w, component):
    w.skirt('Shade',0.,w.w,HEAD,.027)
    entry(w, (.039,.998,1.897), 3.364, transom=2.213)
    entry(w, (7.969,8.624,9.289), 2.192)
    w.skirt('Obsidian',5.087,7.922,2.196,.061)
    for x in (5.153,7.853):
        w.skirt('Stone',x-.031,x+.031,2.184,.09)
    # Black ceiling on the outside of the existing body. Individual recessed
    # luminaires and narrow reveal strips remain editable in the Detail group.
    w.box('Obsidian',.005,w.w-.005,.032,1.204,3.713,HEAD)
    for i in range(11):
        x = .19+i*.934
        w.box('Graphite',x,x+.011,.079,1.166,3.703,3.722)
    for x in (.532,1.528,2.947,4.172,5.951,7.349,8.917):
        w.box('Graphite',x-.078,x+.078,.953,1.109,3.682,3.719)
        w.box('Light',x-.052,x+.052,.981,1.083,3.679,3.689)
    for x,y in ((1.938,2.354),(4.622,5.059),(9.338,w.w-.005)):
        column(w,x,y)
    x = w.w-.229
    z = grade(w,x,.319)+1.62
    w.box('Navy',x-.176,x+.176,.304,.338,z-.139,z+.139)
    w.box('Alu',x-.178,x+.178,.329,.348,z+.136,z+.152)
    lettering_on(w,component,'23',x,z,.342,.258,.176,'Frame')
    canopy(w)
    return stairs(w)


def side_and_recess(east, turn, recess):
    # Return of the corner glass. The east elevation has a small pair of
    # horizontal lights further back. Rows behind the adjoining house are
    # inferred only on this face, never projected to the south.
    w = east
    w.skirt('Building',0,w.w,HEAD,.038)
    entry(w,(w.w-3.592,w.w-2.357,w.w-1.179,w.w-.037),3.364,transom=2.213)
    w.box('Obsidian',w.w-3.648,w.w,.038,.289,3.359,HEAD)
    slabs(w,HEAD,14)
    for b in (5.325,8.812,12.281):
        for x in (2.209,5.436):
            sash(w,x-.624,x+.624,b,b+.883,(0,.54,1))
    x = w.w-1.044
    pipe(w,x,w.height(x)-.118,'Graphite')
    # Mitre the two lower skins in the recessed corner. Extending either
    # strip into the other wall would sample ground under the building.
    along, depth = recess.local(*turn.p(turn.w, .034, 0)[:2])
    delta = (.042-depth)/(turn.a*recess.b-turn.b*recess.a)
    joint = turn.w+delta
    start, _ = recess.local(*turn.p(joint,.034,0)[:2])
    assert 0 < start < .05 and 0 < -delta < .05
    turn.skirt('Building',0,joint,HEAD,.034)
    slabs(turn,HEAD,3)
    recess.skirt('Stone',start,recess.w,HEAD,.042)
    slabs(recess,HEAD,3,'Stone',1.384)
    for x in (.041,.519,1.026,recess.w-.039):
        recess.box('Graphite',x-.022,x+.022,.045,.113,HEAD-.043,recess.height(x)-.098)
    for z in (4.054,7.529,11.004):
        sash(turn,.338,.974,z,z+3.128,(0,1))
        sash(turn,1.321,2.947,z+1.539,z+2.108)
    for z in (7.217,10.692):
        turn.box('Obsidian',.307,1.006,.053,.174,z-.035,z+.281)


def south_shop(w):
    """1211805661 facing 8 degrees. No. 19 with the arch is farther east."""
    assert abs(w.w-11.308)<.002
    w.skirt('Building',0,w.w,HEAD,.033)
    # Two separate dark glazed fields with a pale jamb in the middle.
    # The transoms run level while the shoe follows the pavement.
    for cuts in ((.58,1.83,3.10,4.32,5.36),
                 (5.89,6.89,7.90,8.92,9.94,10.79)):
        entry(w,cuts,3.51,transom=2.172)
        for x in (cuts[0],cuts[-1]):
            w.skirt('Obsidian',x-.043,x+.043,3.527,.156,w.trim)
        w.box('Obsidian',cuts[0]-.041,cuts[-1]+.041,.038,.169,3.509,3.564)
    slabs(w,HEAD,11)
    # Two pairs of side windows flank a tall middle pair on both floors.
    # Brown ribs stop at the window returns. No slats cross the glazing.
    a,b=4.875,7.137
    c,d=9.042,10.558
    for z in (4.604,8.079):
        sash(w,1.147,2.977,z+.916,z+2.112)
        sash(w,a,b,z,z+2.112)
        sash(w,c,d,z+.916,z+2.112)
    regions=((a-.068,w.w-.012,4.057,4.49),
             (b+.071,w.w-.012,4.49,5.405),
             (b+.071,c-.071,5.405,6.802),
             (d+.071,w.w-.012,5.405,6.802),
             (a-.068,w.w-.012,6.802,7.963))
    # Keep a common pitch across the opening heads and sill.
    start=a-.068
    pitch=(w.w-.012-start)/68
    for l,r,low,high in regions:
        w.panel('Obsidian',l,r,low,high,.051)
        for j in range(68):
            x,y=max(l,start+(j+.14)*pitch),min(r,start+(j+.82)*pitch)
            if y-x>.008:
                w.box('Earth',x,y,.052,.078,low+.002,high-.002)
    sash(w,1.272,1.747,11.389,13.507,(0,1))
    w.box('Steel',1.272,1.747,.081,.131,12.352,12.397)
    sash(w,2.556,4.852,11.389,13.507)
    sash(w,6.925,9.948,11.389,13.507,(0,.246,.756,1))
    # The southern roof screen is visible but conflicts with the model's
    # diagonal ridge. Do not trace the screen onto the sloping fascia.


def west_side(w):
    """1211808539 and 1211805658 looking along opposite ends of the wall."""
    assert abs(w.w-11.918)<.002
    w.skirt('Building',0,w.w,HEAD,.035)
    slabs(w,HEAD,11)
    # Dark stair return and adjacent tall slit. The light-coloured rear
    # stretch has just one stack of small horizontal windows.
    w.panel('Graphite',0,3.512,2.208,14.11,.054)
    for i in range(3):
        for j in range(16):
            x,z=i*.809,2.21+j*.743
            w.panel('Stone',x+.008,x+.802,z+.008,z+.736,.073)
    for z in (4.054,7.529,11.004):
        sash(w,2.546,3.419,z,z+3.128,(0,1))
        sash(w,7.781,8.963,z+1.362,z+2.039)
    for z in (7.212,10.687):
        w.box('Obsidian',2.496,3.483,.072,.178,z-.031,z+.292)
    # Narrow low light only. Its function and the concealed interior are unknown.
    sash(w,7.891,8.798,.473,2.717,(0,1))
    w.box('Steel',7.891,8.798,.079,.149,1.574,1.623)
    for x in (5.27,11.488):
        pipe(w,x,w.height(x)-.119,'Building')


def build(obj, component, h, batches):
    assert obj.name==KEY and int(obj['floors'])==4 and abs(h-17.725)<.001
    paving=Pavement(obj)
    walls=[Wall(obj,component,paving,edge) for edge in (FRONT,EAST,RETURN,RECESS,WEST,SOUTH)]
    w=walls[0]
    # The source has a nearly collinear vertex 6.877 m along the front.
    assert any(abs(s-6.877)<.003 for s,_ in w.top)
    clear_fronts(KEY,walls,batches)
    upper(w)
    level=pilotis(w,component)
    side_and_recess(*walls[1:4])
    west_side(walls[4])
    south_shop(walls[5])
    obj['profile']='lane12da_evergreen'
    obj['front_grade_estimate']=True
    obj['entry_level_estimate_m']=level
