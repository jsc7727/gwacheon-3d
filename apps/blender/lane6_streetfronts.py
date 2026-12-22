"""Second study of Gwacheon-daero 6na-gil 30 and 78-5.

Wall endpoints are municipal vertices. Horizontal subdivisions, trim modules,
recesses and apparent storey levels are visual fits, not surveyed dimensions.
All details live outside the cadastral shell. No navigable indoor space.
"""
from math import ceil, cos, pi, sin
from random import Random

from frontage_grade import Pavement
from gail_houses import remove_old
from lane6_shops import (
    Street, THIRTY, LANE, WEST, CORNER, NORTH, HEIGHT, parking, balcony, planter,
)

SOUTH = (WEST[THIRTY][1], (23.549, -141.508))
BACK = ((182.752, -108.148), (187.915, -98.542))
LEVELS = (4.83, 8.66, 12.49)


def light(w, l, r, b, t, n=1, tint='Pane1', top=None, blind=False):
    """A dark inner sash behind stone jambs. No extruded black outer capping."""
    w.window(l, r, b, t, n, 'Steel', tint)
    for x in (l-.053, r+.053):
        w.box('PearlWhite', x-.028, x+.028, .066, .302, b-.08, t+.065)
    w.box('Concrete', l-.077, r+.077, .062, .291, t+.036, t+.078)
    w.box('Alu', l-.077, r+.077, .073, .322, b-.081, b-.049)
    if top:
        w.box('Graphite', l, r, .136, .221, top-.027, top+.027)
        w.panel('Smoked', l+.043, r-.043, top+.043, t-.054, .163, w.glass)
    if blind:
        step=(r-l)/n
        w.panel('Blind', l+.053, l+step-.055, b+.076, t-.06, .151, w.glass)
        for i in range(1, ceil((t-b-.14)/.081)):
            z=b+.069+.081*i
            w.panel('Alu', l+.058, l+step-.06, z, z+.007, .155, w.trim)


def band(w, l, r, b, t, finish='Building'):
    """Long pale strips, with a slim shadow at the horizontal joint."""
    w.box(finish, l, r, .053, .333, b, t)
    w.box('Zinc', l, r, .196, .339, b-.022, b)
    w.box('Alu', l, r, .132, .34, t, t+.018)
    n=ceil((r-l)/1.57)
    for j in range(1,n):
        x=l+(r-l)*j/n
        w.panel('Concrete', x-.006, x+.006, b+.006, t-.006, .335, w.trim)


def base(w, runs, jambs, lamps):
    w.skirt('Graphite', 0, w.w, 3.88, .044)
    for a,b,n,doors in runs:
        w.shop(a,b,3.823,n,2.419,doors)
    for a,b in jambs:
        w.lower('Stone',a,b,3.82,3.852,.285)
    for x in lamps:
        w.lantern(x,2.39,.285)
    w.light_panels(0,w.w,3.86,18.138,ceil(w.w/1.14),17)
    band(w,0,w.w,3.85,4.994)


def strips(w, split=False):
    for i,z in enumerate(LEVELS):
        if split and i:
            band(w,0,4.071,z+2.62,z+3.756)
            band(w,5.547,w.w,z+2.62,z+3.756)
        else:
            band(w,0,w.w,z+2.62,z+3.756)


def screens(w, z, seed):
    """Clipped evergreen mass and discrete sprigs, contained behind the rails."""
    rng=Random(seed)
    for x in (4.295,4.643,4.984,5.326):
        height=rng.uniform(2.94,3.68)
        def sprig(angle, level, size):
            width=.156*(1-.66*max((level-.81)/.19,0))
            return w.p(x+size*width*sin(angle),.241+size*width*.59*cos(angle),
                       z+.265+level*height)
        verts=[]
        for j in range(14):
            for i in range(9):
                verts.append(sprig(2*pi*i/9+.21*j,j/13,rng.uniform(.86,1.08)))
        faces=[(j*9+i,j*9+i+9,j*9+(i+1)%9+9,j*9+(i+1)%9)
               for j in range(13) for i in range(9)]
        w.trim('Leaf1',verts,faces)
        for j in range(118):
            a=j*2.39996
            b=rng.uniform(.027,.945)
            pts=[sprig(a,b,.66),sprig(a-.37,b+.024,1.15),
                 sprig(a,b+.056,1.22),sprig(a+.37,b+.022,1.1)]
            w.trim(rng.choice(('Leaf1','Leaf1','Leaf2','Leaf3')),pts,[(0,1,2),(0,2,3)])


def west30(w,h):
    # 1211808160: a lantern on each grey pier, not two on the centre pier.
    end=w.w
    base(w,[(.73,5.674,3,()),(6.61,end-.798,4,())],
         [(.005,.705),(5.703,6.577),(end-.763,end-.005)],
         [.352,6.141,end-.381])
    strips(w,True)
    w.inset(4.071,5.547,8.58,16.95)
    for i,z in enumerate(LEVELS):
        if i==0:
            light(w,.718,1.978,z+.73,z+2.532)
            light(w,2.936,4.918,z+.73,z+2.532,2)
        else:
            light(w,.763,3.247,z+.734,z+2.535,2,'Pane0')
            planter(w,4.1,5.512,z+.059)
            screens(w,z,13012+i)
            for j in range(11):
                x=4.101+j*.141
                w.box('Steel',x-.01,x+.01,.371,.392,z+.062,z+1.005)
            w.box('Graphite',4.075,5.549,.36,.417,z+.989,z+1.023)
        if i<2:
            light(w,5.95,8.669,z+.743,z+2.537,2,blind=i==0)
        else:
            light(w,6.287,7.619,z+.68,z+2.539)
        light(w,9.441,10.533,z+1.128,z+2.459,tint='Pane0')
        light(w,11.594,12.427,z+.25,z+2.538)
        light(w,13.807,end-.079,z+.725,z+2.539)
        if i<2:
            # Round caps and short sloped metal projections on the two friezes.
            for x in (2.55,8.877,10.82):
                w.box('Alu',x-.045,x+.045,.323,.413,z+3.024,z+3.113)
            for x in (2.26,9.345):
                w.slope('Steel',x-.032,x+.032,.11,.415,z+2.42,z+2.42,.055)
    w.tilted_trim(0,end,16.82,h-.013)


def bevel30(w,h):
    base(w,[(.297,w.w-.297,3,())],[(.004,.268),(w.w-.268,w.w-.004)],[])
    strips(w)
    # Six fins in each opening stop at the white band. The underside is
    # visible from the road. The central guard projects beyond the glazing.
    for z in LEVELS:
        w.window(.161,w.w-.161,z+.164,z+2.591,3,'Graphite','Smoked')
        for j in range(6):
            x=.282+j*(w.w-.564)/5
            w.box('PearlWhite',x-.107,x+.107,.117,.484,z+.048,z+2.62)
            w.box('Alu',x-.11,x+.11,.469,.487,z+1.324,z+1.336)
        w.box('Alu',w.w*.406,w.w*.594,.202,.437,z+.048,z+.967)
        w.box('Steel',w.w*.406,w.w*.594,.414,.447,z+.964,z+.989)
    w.tilted_trim(0,w.w,17.428,16.82)


def north30(w,h):
    w.skirt('Graphite',0,w.w,3.875,.062)
    w.light_panels(0,w.w,3.86,h-.17,6,17)
    band(w,0,w.w,3.85,4.994)
    strips(w)
    for i,z in enumerate(LEVELS):
        light(w,.7,2.442,z+.729,z+2.54,2)
        if i<2:
            light(w,3.335,w.w-.593,z+.729,z+2.54,2,tint='Pane0')
    w.tilted_trim(0,w.w,h-.013,17.428)


def south30(w,h):
    # New SW return from 1211808164, same source corner as the long wall.
    end=w.w
    base(w,[(1.118,5.722,4,(1,2)),(6.99,end-.885,4,(1,2))],
         [(.004,1.085),(5.754,6.956),(end-.849,end-.005)],
         [.685,6.379,end-.463])
    strips(w)
    for i,z in enumerate(LEVELS):
        light(w,.078,3.434,z+.725,z+2.539,2)
        light(w,5.71,8.776,z+.317,z+2.539,2,'Pane0',blind=i==0)
        light(w,10.27,end-.86,z+.784,z+2.511,2)
        if i==2:
            light(w,5.774,8.764,z+3.917,z+4.642)
    w.tilted_trim(0,end,h-.013,16.824)


def front785(w,h):
    """The glazed terrace is to the left of the eight lights, not one of them."""
    parking(w,0,w.w,3.446)
    w.light_panels(0,w.w,3.469,4.768,9,3,'Frame',.249)
    for x in (1.525,5.539,9.58):
        w.box('Obsidian',x-.055,x+.055,.314,.413,3.901,4.304)
        w.box('Zinc',x-.067,x+.067,.405,.492,3.931,4.28)
        for z in (3.921,4.281):
            w.box('Ivory',x-.061,x+.061,.426,.485,z,z+.018)
    for x in (3.68,6.566,9.436):
        w.box('Graphite',x-.102,x+.102,.233,.431,3.283,3.326)
        w.box('Frame',x-.076,x+.076,.245,.415,3.276,3.289)
    w.light_panels(0,w.w,4.764,h-.131,10,18)
    w.inset(.02,2.589,4.784,12.15)
    for j in range(2):
        l=.086+j*1.227
        w.panel('Smoked',l,l+1.212,4.859,6.046,.405,w.glass)
        for z in (4.962,5.957):
            for x in (l+.074,l+1.141):
                w.box('Alu',x-.018,x+.018,.391,.423,z-.018,z+.018)
    for s in (.026,2.551):
        w.box('Frame',s-.038,s+.037,.084,.414,4.816,6.134)
    l,r=2.637,w.w-.162
    w.window(l,r,4.828,8.241,8,'Graphite','Pane2')
    pitch=(r-l)/8
    for j in (0,4,7):
        a=l+j*pitch+.038
        end=a+pitch-.076
        w.panel('Pane0',a,end,6.679,8.197,.17,w.glass)
        for x in (a,end):
            w.box('Zinc',x-.018,x+.018,.165,.228,6.646,8.188)
        w.box('Steel',a,end,.163,.215,6.621,6.695)
        w.box('Alu',a+.093,a+.195,.207,.249,6.67,6.718)
    w.sill_strip(0,w.w,4.809,.332)
    w.sill_strip(2.591,w.w,8.412,.361)
    balcony(w,.556,2.521,8.486,11.756)
    light(w,5.197,6.452,8.943,11.696,tint='Pane1',top=10.914)
    light(w,7.747,9.002,9.851,11.328,tint='Pane1')
    light(w,3.789,4.592,13.064,15.295,tint='Pane0',top=14.575)
    light(w,6.099,8.511,12.759,15.018,2,'Pane1')
    for j in range(11):
        x=7.204+j*.119
        w.box('Graphite',x-.011,x+.011,.302,.332,12.612,13.717)
    w.box('Graphite',7.154,8.441,.288,.345,13.704,13.748)
    w.tilted_trim(.03,4.808,16.063,h-.017)
    w.tilted_trim(4.808,w.w,h-.017,15.328)


def back785(w,h):
    # 6ba-gil 1211807928, looking through the then-vacant lot. The outline
    # behind the banners and the advertised business name are not inferred.
    w.skirt('PearlWhite',0,w.w,3.96,.059)
    w.light_panels(0,w.w,3.88,h-.159,11,19)
    for l,r in ((1.281,4.324),(5.428,8.069)):
        light(w,l,r,1.006,2.817,3,'Teal',top=2.114)
        for j in (1,2):
            x=l+(r-l)*j/3
            w.box('Steel',x-.022,x+.022,.168,.222,2.14,2.777)
    for l,r,b,t in ((.243,1.795,5.765,7.335),(2.798,3.582,5.636,7.282),
                    (5.428,6.228,4.564,7.22),(6.776,7.978,5.279,7.154)):
        light(w,l,r,b,t,tint='Pane0',top=t-.671)
    for z in (8.251,12.134):
        light(w,3.541,4.591,z+.269,z+3.269,tint='Pane1',top=z+2.334)
        light(w,6.812,7.435,z+1.086,z+3.02,tint='Smoked',top=z+2.364)
        balcony(w,7.799,w.w-.379,z+.151,z+3.201)
    w.cap(h)


def build(obj,component,h,batches):
    key=obj.name
    assert key in HEIGHT and abs(h-HEIGHT[key])<.001 and obj['floors']==4
    paving=Pavement(obj)
    faces=([(WEST[key],west30),(CORNER,bevel30),(NORTH,north30),(SOUTH,south30)]
           if key==THIRTY else [(WEST[LANE],front785),(BACK,back785)])
    walls=[(Street(obj,component,paving,edge),make) for edge,make in faces]
    for wall,_ in walls:
        remove_old(key,wall,batches)
    for wall,make in walls:
        make(wall,h)
    obj['profile']='lane6_white_corner' if key==THIRTY else 'lane6_piloti'
    obj['front_grade_estimate']=True
