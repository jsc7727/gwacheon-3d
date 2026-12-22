"""Two houses on Gwacheon-daero 12da-gil. Draft façades in local ENU metres.

Ground levels on opposing sides of the road differ significantly. The shared
pavement TIN determines the lower edge of each opening. The structural mass,
plinth, cadastral vertices, roof and original high parapet are never replaced.
"""
from math import ceil, cos, pi, sin
from random import Random

from frontage_grade import Pavement
from gail_fronts import Wall
from lane7d import grade
from two_lanes import lettering_on

CAFE, BRICK = 'B_12071', 'B_13274'
EDGES = {CAFE: ((483.653,410.631), (483.679,396.915)),
         BRICK: ((471.112,384.639), (471.127,394.994))}
NW = ((486.408,410.782), (483.653,410.777))
NORTH = ((491.845,413.509), (486.402,413.498))
NE = ((494.621,410.808), (491.845,413.509))
EAST = ((494.647,396.936), (494.621,410.808))
SE = ((468.276,381.814), (471.112,384.639))
SOUTH = ((462.231,381.814), (468.276,381.814))


def clear_fronts(key, walls, batches):
    # Trim_Frame on No. 3 includes both the old pilotis crosshead and
    # parapets on neighbouring walls. Only the former can be removed.
    for label,(pts,faces) in list(batches.items()):
        if label[0] != key or label[1] not in ('Facade','Trim','Glazing'):
            continue
        masks = []
        margin = .171 if label[1:] == ('Trim','Concrete') else .01
        for w in walls:
            # Upper parts seen only from oblique angles retain their generic
            # windows. Remove low storefronts independently of the roof trim.
            limit = 99.
            if key == CAFE:
                # The plain backing spans all floors and must not hide
                # the new tile courses behind the fourth-floor windows.
                if abs(w.w-13.716) < .005 and label[1:] != ('Facade','Frame'):
                    limit = 12.72
                if abs(w.w-13.872) < .005: limit = 4.49
            if label[1:] == ('Trim','Frame'): limit = min(limit,5.)
            projected = [(i,*w.local(e,n)) for i,(e,n,z) in enumerate(pts) if z < limit]
            masks.append({i for i,x,d in projected if -margin < x < w.w+margin and .012 < d < .62})
        keep = [f for f in faces if not any(all(v in mask for v in f) for mask in masks)]
        if not keep:
            del batches[label]
        elif len(keep) < len(faces):
            ids = sorted({v for f in keep for v in f})
            remap = {i:n for n,i in enumerate(ids)}
            batches[label] = ([pts[i] for i in ids], [tuple(remap[i] for i in f) for f in keep])


def masonry(w, low, white):
    """Course ends are clipped to the existing eaves, including sloping returns."""
    rng = Random(round((w.x+w.y)*100))
    length, pitch = (.592,.298) if white else (.304,.086)
    tones = ('Frame','PearlWhite','PearlWhite','WhiteBrick') if white else (
        'Earth','Clay','Stone','Earth','Clay','DarkBrick','Bark','Graphite')
    for (a,h),(b,k) in zip(w.top,w.top[1:]):
        if b-a < .004:
            continue
        w.skin('Concrete' if white else 'Stone', [
            w.p(x,.025,z) for x,z in ((a,low),(b,low),(b,k-.056),(a,h-.056))])
        w.slope('Zinc',a,b,.022,.119,h-.014,k-.014,.059)
    for row in range(ceil((max(h for _,h in w.top)-low)/pitch)):
        z = low+row*pitch+.004
        for i in range(ceil(w.w/length)+1):
            x = length*(i-(0 if white else .5*(row%2)))
            l,r = max(.004,x+.004), min(w.w-.004,x+length-.004)
            if r-l < .014:
                continue
            top = min(z+pitch-.008,min(w.height(l),w.height(r))-.079)
            if top-z > .012:
                w.panel(rng.choice(tones),l,r,z,top,.043+rng.uniform(0,.004))


def pier(w,l,r,top,mat):
    w.skirt(mat,l,r,top,.169)
    for x in (l+.012,r-.012):
        w.box(mat,x-.012,x+.012,.014,.18,grade(w,x,.17)-.038,top)
    # A constant-height skirting strip follows each section of pavement.
    n = ceil((r-l)/.146)
    for i in range(n):
        a,b = l+i*(r-l)/n,l+(i+1)*(r-l)/n
        za,zb = grade(w,a,.196),grade(w,b,.196)
        w.slope('Graphite',a,b,.158,.196,za+.15,zb+.15,.173)


def sash(w,l,r,b,t,cuts=(0,.5,1),blind=None):
    """Dark returns, offset sash, outer head flashing and sill with drip edge."""
    w.panel('Obsidian',l-.041,r+.041,b-.054,t+.054,.064)
    for i,(a,c) in enumerate(zip(cuts,cuts[1:])):
        x,y = l+a*(r-l),l+c*(r-l)
        w.panel('Pane3' if i%2 else 'Pane0',x+.026,y-.026,b+.034,t-.034,.082,w.glass)
        if blind == i:
            count = max(1,round((t-b)*.38/.056))
            for j in range(count):
                z = t-.043-j*.056
                w.panel('Blind',x+.035,y-.035,z-.041,z,.088,w.glass)
        if i:
            w.box('Steel',x-.041,x+.041,.08,.13,b,t)
            w.box('Obsidian',x-.029,x+.029,.13,.149,b,t)
    for x in (l,r):
        w.box('Obsidian',x-.036,x+.036,.053,.166,b-.024,t+.033)
    for z in (b,t):
        w.box('Obsidian',l-.042,r+.042,.053,.164,z-.032,z+.032)
    w.box('Steel',l-.068,r+.068,.071,.201,b-.073,b-.032)
    w.box('Obsidian',l-.068,r+.068,.187,.205,b-.096,b-.049)


def entry(w, cuts, top, *, door=None, frame='Obsidian', transom=None):
    """Grounded sill and jambs with a level head. Only a visible door gets a pull."""
    cross = top if transom is None else transom
    for j,(l,r) in enumerate(zip(cuts,cuts[1:])):
        w.skirt('Pane1' if door == j else 'Smoked',l,r,cross,.089,w.glass)
        if transom is not None:
            w.panel('Pane0',l,r,cross,top,.093,w.glass)
        n = ceil((r-l)/.144)
        for i in range(n):
            a,b = l+i*(r-l)/n,l+(i+1)*(r-l)/n
            za,zb = grade(w,a,.134),grade(w,b,.134)
            w.slope(frame,a,b,.079,.134,za+.077,zb+.077,.105)
        if door == j:
            x = r-.122
            z = grade(w,x,.141)
            w.box('Alu',x-.016,x+.016,.158,.19,z+.673,z+1.52)
            for dz in (.716,1.446):
                w.box('Steel',x-.017,x+.017,.081,.164,z+dz,z+dz+.032)
            for dz in (.18,1.9):
                w.box('Steel',l+.017,l+.049,.092,.151,z+dz,z+dz+.092)
    for x in cuts:
        w.box(frame,x-.029,x+.029,.042,.144,grade(w,x,.131)-.037,top)
    for z in ((top,) if transom is None else (cross,top)):
        w.box(frame,cuts[0]-.031,cuts[-1]+.031,.055,.146,z-.034,z+.034)


def grille(w,l,r,z):
    n = max(3,round((r-l)/.116))
    for i in range(n+1):
        x = l+i*(r-l)/n
        w.box('Obsidian',x-.012,x+.012,.244,.268,z+.046,z+.964)
    for h in (z+.038,z+.931):
        w.box('Obsidian',l-.027,r+.027,.233,.287,h,h+.046)
        for x in (l,r):
            w.box('Steel',x-.024,x+.024,.061,.259,h,h+.039)


def round_light(w,x,z,rad):
    for d,r,mat in ((.213,rad,'Obsidian'),(.227,rad*.77,'Light')):
        arc = [w.p(x+r*cos(i*pi/12),d,z+r*sin(i*pi/12)) for i in range(24)]
        w.trim(mat,arc,[(0,i,i+1) for i in range(1,23)])
    w.box('Graphite',x-rad*.61,x+rad*.61,.038,.214,z-rad*.61,z+rad*.61)


def daon_west(w,component):
    w.skirt('Shade',0,w.w,3.331,.032)
    for l,r in ((0,.391),(6.428,6.953),(w.w-.472,w.w)):
        pier(w,l,r,3.41,'Frame')
    entry(w,[.421,1.586,2.797,3.918,5.072,6.391],2.882,door=2,transom=2.182)
    # White vertical privacy panels over the dark entry, interrupted at
    # the pull. Keep the envelope of the recess behind the parked vehicles.
    for i in (0,1,3,4):
        x = (.421,1.586,2.797,3.918,5.072)[i]
        r = (1.586,2.797,3.918,5.072,6.391)[i]
        for j in range(3):
            a,b = x+j*(r-x)/3,x+(j+1)*(r-x)/3
            w.skirt('PearlWhite',a+.016,b-.016,1.842,.148)
    w.box('Frame',.382,6.449,.032,.175,2.893,3.442)
    round_light(w,3.321,3.136,.143)
    w.box('Obsidian',1.836,2.271,.147,.265,.601,1.006)
    w.box('Steel',1.863,2.243,.263,.279,.909,.942)
    addr = grade(w,6.691,.17)+1.58
    w.box('Navy',6.523,6.866,.162,.201,addr-.142,addr+.142)
    lettering_on(w,component,'3',6.694,addr,.202,.226,.183,'Frame')
    w.box('Graphite',6.942,w.w-.46,.052,.227,2.911,3.369)
    w.box('Frame',0,w.w,.046,.248,3.31,3.601)
    # Only the lower two residential levels were resolved on this wall.
    masonry(w,3.59,True)
    for z in (4.601,8.609):
        sash(w,.831,3.447,z,z+2.217,blind=1)
        sash(w,10.087,12.727,z,z+2.217)
    sash(w,5.591,8.163,4.601,6.818,blind=0)
    sash(w,6.257,7.481,9.229,10.826)


def daon_north(w,component,section):
    # Left to right from the northern road: chamfer, main plane and
    # recessed western return. No straightening of the two plan steps.
    w.skirt('Shade',0,w.w,3.392,.022)
    for a,b in ((.003,.162),(w.w-.162,w.w-.003)):
        pier(w,a,b,3.382,'Frame')
    inner = w.w-.196
    cuts = [.196+i*(inner-.196)/5 for i in range(6)] if section==1 else [.196,w.w*.5,inner]
    if section==0:
        cuts=[.196,1.29,2.455,inner]
    entry(w,cuts,2.559,door=2 if section==0 else None,transom=1.788)
    for a,b in zip(cuts,cuts[1:]):
        w.panel('Teal',a+.036,b-.036,1.841,2.494,.111,w.glass)
        w.box('Obsidian',a,b,.076,.134,.417,.471)
    w.box('Obsidian',0,w.w,.042,.199,2.573,3.347)
    w.box('Graphite',0,w.w,.144,.226,3.317,3.382)
    if section==1:
        lettering_on(w,component,'TESTER COFFEE',w.w/2,2.964,.204,4.773,.469,'Frame')
    masonry(w,3.38,True)
    bays=(((.652,3.186),),((.393,2.36),(3.048,5.059)),((.412,2.343),))[section]
    for floor,z in enumerate((4.31,8.335),2):
        for j,(a,b) in enumerate(bays):
            rail = (floor==2 and ((section==1 and j==0) or section==2)) or (floor==3 and section==0)
            bottom = z if rail else z+.391
            sash(w,a,b,bottom,z+2.53,blind=1 if j else None)
            if rail:
                grille(w,a-.039,b+.039,bottom)
    if section==0:
        sash(w,.391,3.466,12.476,15.021,(0,.36,.71,1))
        grille(w,.361,3.496,12.476)
    elif section==1:
        sash(w,.342,5.062,13.708,14.979,(0,.25,.5,.75,1),blind=2)


def daon_east(w,component):
    # On this narrow return, keep ground details inside the 23 cm
    # minimum setback from the mapped carriageway. The canopy is overhead.
    w.skirt('Shade',0,w.w,3.296,.027)
    for a,b in ((0,.301),(w.w-.316,w.w)):
        pier(w,a,b,3.291,'Frame')
    entry(w,[.34+i*(w.w-.691)/10 for i in range(11)],2.65,transom=1.935)
    w.box('Obsidian',0,w.w,.039,.183,2.623,3.344)
    # Three printed fields on the street glass. The letter size and
    # exact offsets along this face are estimates, not a logo tracing.
    for text,x,z,width,height in (
        ('BEVERAGE CREATOR',3.317,1.348,3.473,.184),
        ('TESTER COFFEE',3.317,.869,4.914,.449),
        ('COFFEE · DESSERT · BRUNCH',3.317,.434,4.431,.167),
        ('테스터커피 과천갈현점',10.34,1.055,4.129,.323)):
        lettering_on(w,component,text,x,z,.155,width,height,'Frame')
    l,r=.316,w.w-.293
    for z,mat in ((3.422,'Crimson'),(3.387,'Brick')):
        pts = [w.p(x,d,z-fall) for x,d,fall in ((l,.084,0),(l,.887,.34),
                                                 (r,.887,.34),(r,.084,0))]
        w.trim(mat,pts if mat=='Crimson' else pts[::-1])
    w.box('Crimson',l,r,.858,.893,2.821,3.087)
    for x in (l+.007,r-.007):
        side = [w.p(x,.086,3.416),w.p(x,.879,3.079),w.p(x,.879,2.828),w.p(x,.086,2.828)]
        w.trim('Crimson',side[::-1] if x<1 else side)
        w.box('Obsidian',x-.043,x+.043,.124,.487,2.674,2.764)
        w.box('Obsidian',x-.097,x+.097,.348,.502,2.527,2.689)
        w.box('Light',x-.079,x+.079,.364,.49,2.515,2.534)
    for i in range(6):
        x = l+.05+i*(r-l-.1)/5
        w.box('Graphite',x-.018,x+.018,.083,.857,2.917,2.968)
    masonry(w,3.337,True)


def six_east(w):
    w.skirt('Shade',0,w.w,2.935,.029)
    for a,b in ((0,.381),(4.498,4.969),(w.w-.421,w.w)):
        pier(w,a,b,2.956,'Concrete')
    entry(w,[.412,1.377,2.379,3.434,4.464],2.566,door=1,transom=1.828)
    w.box('Graphite',.365,4.496,.062,.192,2.557,2.939)
    w.box('Obsidian',4.95,w.w-.418,.054,.265,2.647,2.968)
    masonry(w,2.928,False)
    for z in (3.318,6.567):
        sash(w,.672,2.849,z+.503,z+2.524,blind=0)
        sash(w,4.029,5.211,z+1.231,z+2.476)
        sash(w,6.141,9.983,z+.173,z+2.573,(0,.256,.494,1),blind=2)
        grille(w,6.106,8.055,z+.193)
    # Corner gable interpreted only as rake trim against the existing
    # slope. No ridge, dormer volume or extra storey is introduced.
    for a,b,z,t in ((.067,2.719,11.672,12.988),(2.719,5.414,12.988,11.672)):
        w.slope('Graphite',a,b,.031,.216,z,t,.125)
        w.slope('Zinc',a,b,.172,.232,z,t,.038)
    sash(w,2.069,3.381,10.782,11.913)


def six_chamfer(w):
    # The shallow arched shop light lives entirely on the diagonal run.
    w.skirt('Stone',0,w.w,2.933,.025)
    for a,b in ((0,.493),(w.w-.486,w.w)):
        pier(w,a,b,2.969,'Clay')
    x = w.w/2
    radius = 1.291
    spring = 1.277
    entry(w,[x-radius,x,x+radius],spring)
    def arc(j,r,d):
        a = pi*j/32
        return w.p(x+r*cos(a),d,spring+r*sin(a))
    cap = [w.p(x,.096,spring)]+[arc(j,radius,.096) for j in range(33)]
    w.glass('Pane3',cap,[(0,j+1,j+2) for j in range(32)])
    for j in range(32):
        for a,b,d,mat in ((radius,radius+.068,.156,'Obsidian'),
                          (radius+.074,radius+.244,.145,('Clay','Earth','Bark')[j%3])):
            gap = 0 if mat=='Obsidian' else .026
            w.trim(mat,[arc(j+gap,a,d),arc(j+gap,b,d),arc(j+1-gap,b,d),arc(j+1-gap,a,d)])
        w.trim('Steel',[arc(j,radius,.088),arc(j,radius,.156),
                        arc(j+1,radius,.156),arc(j+1,radius,.088)])
    w.box('Obsidian',x-.028,x+.028,.093,.158,spring,spring+radius)
    masonry(w,2.924,False)
    for z in (4.157,7.452,10.794):
        sash(w,1.536,2.423,z,z+1.516,(0,1))
    # Capped vertical rainwater pipe and periodic clips on the corner.
    u=.167
    top=w.height(u)-.143
    w.box('Obsidian',u-.058,u+.058,.106,.229,grade(w,u,.191)-.026,top)
    w.box('Graphite',u-.032,u-.019,.226,.236,grade(w,u,.229),top)
    for i in range(7):
        z=.331+i*2.192
        w.box('Steel',u-.082,u+.082,.042,.244,z,z+.045)


def six_south(w, outer):
    w.skirt('Stone',0,w.w,2.97,.03)
    for a,b in ((0,.239),(w.w-.236,w.w)):
        pier(w,a,b,2.932,'Concrete')
    cuts=[.275+i*(w.w-.548)/(3 if outer else 4) for i in range(4 if outer else 5)]
    entry(w,cuts,2.709,transom=2.093)
    for l,r in zip(cuts,cuts[1:]):
        # Local film band on the lower glass, not a projecting solid.
        w.skirt('Blind',l+.036,r-.036,.838,.104,w.glass)
        w.panel('Alu',l+.036,r-.036,.839,.876,.106)
    w.box('Steel',.196,w.w-.193,.054,.168,2.687,2.942)
    masonry(w,2.937,False)
    bays=((.611,3.247),) if outer else ((.623,2.583),(3.38,5.48))
    for z in (3.973,7.166,10.492):
        for i,(a,b) in enumerate(bays):
            sash(w,a,b,z,z+1.954,blind=1 if i==1 else None)


def build(obj,component,h,batches):
    key=obj.name
    assert key in EDGES and obj['floors']==4
    assert abs(h-(17.1 if key==CAFE else 16.021))<.001
    ground=Pavement(obj)
    edges=(EDGES[key],NE,NORTH,NW,EAST) if key==CAFE else (
        EDGES[key],SE,((458.245,381.813),(462.231,381.814)),SOUTH)
    walls=[Wall(obj,component,ground,e) for e in edges]
    expected=(13.716,3.873,5.443,2.755,13.872) if key==CAFE else (10.355,4.003,3.986,6.045)
    assert all(abs(w.w-length)<.002 for w,length in zip(walls,expected))
    clear_fronts(key,walls,batches)
    if key==CAFE:
        daon_west(walls[0],component)
        for index,w in enumerate(walls[1:4]):
            daon_north(w,component,index)
        daon_east(walls[4],component)
    else:
        six_east(walls[0])
        six_chamfer(walls[1])
        six_south(walls[2],True)
        six_south(walls[3],False)
    obj['front_grade_estimate']=True
    obj['street_walls']=len(walls)
