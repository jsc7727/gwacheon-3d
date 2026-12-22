"""Third 12da-gil study, using the unchanged shared Daondang wall code.

The new entry point owns all revised wall dispatch. The original is also
used by other batches, so do not rebind names in the shared module.
"""

from math import ceil, cos, pi, sin

from daondang import (
    CAFE, BRICK, EDGES, NW, NORTH, NE, EAST, SE, SOUTH,
    Pavement, Wall, grade, lettering_on,
    round_light, pier, sash, entry, grille,
)

BACK_SIX = ((471.127,394.994),(464.542,395.004))  # 17 to 16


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
                # the new panel joints behind the fourth-floor windows.
                if abs(w.w-13.716) < .005 and label[1:] != ('Facade','Frame'):
                    limit = 12.72
            elif abs(w.w-6.585)<.005:
                limit=6.42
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


def _light_panels(w,low):
    """Uniform ceramic panels with narrow joints on the five measured faces."""
    top=max(z for x,z in w.top)-.079
    w.panel('Concrete',0,w.w,low,top,.025)
    # Continuous backing. Keep each course aligned across the corner.
    # Equal columns avoid a very narrow tile at a municipal plan break.
    cols=max(1,round(w.w/1.088))
    v=low
    while v<top-.001:
        stop=min(top,((v+.0001)//.604+1)*.604)
        if stop-v>.012:
            for j in range(cols):
                a,b=w.w*j/cols,w.w*(j+1)/cols
                w.panel('PearlWhite',a+.003,b-.003,v+.003,stop-.003,.046)
        v=stop
    w.box('Zinc',0,w.w,.022,.119,top-.031,top+.065)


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
    _light_panels(w,3.59)
    for z in (4.601,8.609):
        sash(w,.831,3.447,z,z+2.217,blind=1)
        sash(w,10.087,12.727,z,z+2.217)
    sash(w,5.591,8.163,4.601,6.818,blind=0)
    sash(w,6.257,7.481,9.229,10.826)


def _print_on_fabric(w,component,text,x,t,width,height):
    """t is measured up the actual inclined cloth, never across the glass."""
    from fieldwork import lettering
    fall,run=.957,.667
    length=(fall*fall+run*run)**.5
    def commit(mat,pts,faces):
        back=min(y for _,y,_ in pts)
        mesh=[]
        for u,y,z in pts:
            offset=.006+y-back
            d=.760-z*run/length+offset*fall/length
            v=1.428+z*fall/length+offset*run/length
            mesh.append(w.p(u+.16*(z-t),d,v))
        component('Sign')(mat,mesh,faces)
    lettering(commit,lambda u,y,v:(u,-y,v),text,'Frame',x,t,0,width,height)


def _north_door(w,component):
    # 2026 September + October frontal photos. Four panels, second leaf
    # from the viewer's left. The objects on the path are not permanent.
    w.skirt('Shade',0,w.w,2.396,.023)
    for l,r in ((.001,.447),(4.648,w.w-.001)):
        pier(w,l,r,2.402,'PearlWhite')
    cuts=[.478,1.515,2.55,3.606,4.615]
    entry(w,cuts,1.221,door=1,transom=.987)
    w.box('Obsidian',.457,2.562,.109,.176,.958,1.198)
    w.box('Graphite',.433,4.667,.076,.183,1.181,1.403)
    # The valance and both translucent wall lamps are separate elements.
    l,r=.308,4.802
    for gap in (0.,.029):
        pts=[w.p(x,d,z-gap) for x,d,z in
             ((l,.093,2.385),(l,.760,1.428),(r,.760,1.428),(r,.093,2.385))]
        w.trim('Crimson',pts if gap==0 else pts[::-1])
    w.box('Crimson',l,r,.740,.794,1.272,1.432)
    w.box('Steel',l-.013,r+.013,.054,.142,2.382,2.415)
    for x in (l,r):
        side=[w.p(x,d,z) for d,z in ((.093,2.385),(.760,1.428),(.760,1.272),(.093,1.272))]
        w.trim('Crimson',side[::-1] if x==l else side)
    for x in (.177,5.137):
        w.box('Obsidian',x-.085,x+.085,.164,.242,1.658,1.998)
        w.box('Light',x-.058,x+.058,.239,.263,1.694,1.964)
        w.box('Steel',x-.009,x+.009,.257,.278,1.681,1.982)
    _print_on_fabric(w,component,'BEVERAGE CREATOR',2.552,.921,1.226,.084)
    _print_on_fabric(w,component,'TESTER COFFEE',2.552,.591,3.124,.288)
    lettering_on(w,component,'COFFEE · DESSERT · BRUNCH',1.072,1.350,.800,1.395,.075,'Frame')
    lettering_on(w,component,'테스터커피 과천갈현점',4.229,1.350,.800,.861,.076,'Frame')
    _light_panels(w,2.393)


def daon_north(w,component,section):
    if section==1:
        _north_door(w,component)
    else:
        w.skirt('Shade',0,w.w,3.392,.022)
        for a,b in ((.003,.162),(w.w-.162,w.w-.003)):
            pier(w,a,b,3.382,'Frame')
        inner=w.w-.196
        cuts=[.196,1.29,2.455,inner] if section==0 else [.196,w.w*.5,inner]
        entry(w,cuts,2.559,transom=1.788)
        for a,b in zip(cuts,cuts[1:]):
            w.panel('Teal',a+.036,b-.036,1.841,2.494,.111,w.glass)
            w.box('Obsidian',a,b,.076,.134,.417,.471)
        w.box('Obsidian',0,w.w,.042,.199,2.573,3.347)
        w.box('Graphite',0,w.w,.144,.226,3.317,3.382)
        _light_panels(w,3.38)
    bays=(((.652,3.186),),((.393,2.36),(3.048,5.059)),((.412,2.343),))[section]
    for floor,z in enumerate((4.31,8.335),2):
        for j,(a,b) in enumerate(bays):
            rail = (floor==2 and ((section==1 and j==0) or section==2)) or (floor==3 and section==0)
            if section==1 and floor==2:rail=False
            bottom = z if rail else z+.391
            sash(w,a,b,bottom,z+2.53,blind=1 if j else None)
            if rail:
                grille(w,a-.039,b+.039,bottom)
    if section==0:
        sash(w,.391,3.466,12.476,15.021,(0,.36,.71,1))
        grille(w,.361,3.496,12.476)
    elif section==1:
        sash(w,.342,5.062,13.708,14.979,(0,.25,.5,.75,1),blind=2)


def _raised_name(w,component,x,z):
    # A single glyph mesh. Light front caps and dark extruded returns.
    from fieldwork import lettering
    def commit(mat,pts,faces):
        back=min(v[1] for v in pts)
        front=max(v[1] for v in pts)
        for name,cap in (('Frame',True),('Obsidian',False)):
            loops=[face for face in faces if (min(pts[i][1] for i in face)>front-1e-6)==cap]
            if not loops:continue
            ids=sorted({i for f in loops for i in f})
            index={v:j for j,v in enumerate(ids)}
            component('Sign')(name,[w.p(pts[i][0],.142+pts[i][1]-back,pts[i][2]) for i in ids],
                              [tuple(index[i] for i in f) for f in loops])
    lettering(commit,lambda u,v,t:(u+.14*(t-z),-v,t),'TESTER COFFEE','Frame',x,z,0,4.519,.483)


def daon_east(w,component):
    # Dated November visitor photo and June road view. Leave the printed
    # graphic blank. Its artwork and small wording are not transcribed.
    w.skirt('PearlWhite',0,w.w,2.936,.048)
    for l,r,n in ((4.12,6.081,3),(6.748,11.278,5),(11.986,13.554,2)):
        cuts=[l+i*(r-l)/n for i in range(n+1)]
        entry(w,cuts,1.973,transom=1.021)
        w.box('Obsidian',l-.033,r+.033,.059,.152,.092,.158)
        w.box('Obsidian',l-.033,r+.033,.071,.153,1.976,2.035)
        for x in (l,r):
            w.skirt('Obsidian',x-.047,x+.047,2.035,.155,w.trim)
    w.box('Graphite',6.532,11.483,.051,.137,2.262,2.582)
    _raised_name(w,component,9.008,2.436)
    w.box('Stone',.203,.307,.038,.142,grade(w,.25,.142)-.021,3.251)
    for a,b in ((.69,.734),(3.613,3.657)):
        w.box('Alu',a,b,.045,.147,.058,2.376)
    # Pale unprinted substrate. Only the middle third carries warm colour.
    w.panel('Frame',.726,3.625,.106,2.337,.133,w.trim)
    w.panel('DesianRose',.732,3.62,.668,1.487,.137,w.trim)
    _light_panels(w,2.921)
    for l,r,b,t,rail in ((.748,3.077,4.713,6.041,False),(4.683,7.242,4.218,6.553,True),
                         (8.297,9.691,4.974,6.103,False),(11.144,13.179,4.186,6.574,True),
                         (.748,3.077,8.251,10.532,True),(4.683,7.242,8.686,10.162,False),
                         (8.297,9.691,8.913,10.147,False),(11.144,13.179,8.641,10.103,False)):
        sash(w,l,r,b,t)
        if rail:grille(w,l-.039,r+.039,b)
    # East elevation at 1211888047. The large left light has a dark guard.
    # The shallow three-panel light stops before the chamfer.
    cuts=(0,1/3,2/3,1)
    sash(w,.749,5.244,12.392,14.926,cuts)
    grille(w,.714,5.279,12.392)
    sash(w,7.389,12.152,13.541,14.772,cuts)


def _grey_brick(w,l,r,b,t,depth=.047):
    """Shallow cool-grey stretcher bond over light mortar."""
    for i in range(ceil((t-b)/.086)):
        bottom=b+.086*i
        for j in range(ceil((r-l)/.304)+1):
            a=l+(j-.5*(i%2))*.304
            u,v=max(l+.003,a+.003),min(r-.003,a+.301)
            if v-u<.012:continue
            top=min(bottom+.083,t-.003,w.height(u)-.079,w.height(v)-.079)
            if top-bottom<.016:continue
            # Roof2 is a warm neutral grey in the existing shared palette.
            mat='Roof2' if (i*13+j*7)%11 in (0,4) else 'Concrete'
            w.panel(mat,u,v,bottom+.003,top,depth)


def _brick_wall(w,low):
    for (l,a),(r,b) in zip(w.top,w.top[1:]):
        if r-l<.004:continue
        w.skin('Building',[w.p(x,.031,z)for x,z in ((l,low),(r,low),(r,b-.052),(l,a-.052))])
        w.slope('Zinc',l,r,.022,.119,a-.014,b-.014,.059)
    _grey_brick(w,0,w.w,low,max(z for x,z in w.top))


def _brick_pier(w,l,r,top):
    w.skirt('Building',l,r,top,.092)
    for x in (l+.014,r-.014):
        w.box('Concrete',x-.014,x+.014,.03,.124,grade(w,x,.124)-.022,top)
    bottom=max(grade(w,l,.111),grade(w,r,.111))+.014
    _grey_brick(w,l,r,bottom,top,.109)


def six_east(w):
    w.skirt('Obsidian',0,w.w,2.963,.029)
    for a,b in ((0,.381),(4.498,4.969),(w.w-.796,w.w)):
        _brick_pier(w,a,b,2.958)
    entry(w,[.412,1.692,4.464],2.566,door=0,transom=1.828)
    w.box('Obsidian',.384,4.49,.062,.168,2.557,2.645)
    w.panel('Building',.381,4.498,2.644,2.962,.065)
    _grey_brick(w,.381,4.498,2.644,2.962,.081)
    # Soldier course lining the dark recessed parking head.
    stop=w.w-.796
    w.panel('Building',4.969,stop,2.588,2.962,.062)
    w.box('Graphite',4.965,stop,.035,.188,2.531,2.587)
    count=round((stop-4.969)/.086)
    for i in range(count):
        pitch=(stop-4.969)/count
        a=4.969+i*pitch
        w.box('Concrete',a+.003,a+pitch-.003,.059,.123,2.592,2.882)
    _grey_brick(w,4.969,stop,2.884,2.962,.123)
    _brick_wall(w,2.962)
    for z in (3.318,6.567):
        sash(w,.672,2.849,z+.503,z+2.524,blind=0)
        sash(w,4.029,5.211,z+1.231,z+2.476)
        sash(w,6.141,9.983,z+.173,z+2.573,(0,.256,.494,1),blind=2)
        grille(w,6.106,8.055,z+.193)
    # Asymmetric zinc leading edge, confined to the existing eave.
    for a,b,z,t in ((.067,1.401,10.976,12.988),(1.401,5.785,12.988,11.181)):
        w.slope('Graphite',a,b,.031,.216,z,t,.142)
        w.slope('Zinc',a,b,.172,.232,z,t,.047)
    sash(w,2.069,3.381,10.782,11.913)


def six_chamfer(w):
    # One full-width arched light above a brick sill. No door or pull.
    x=w.w/2
    radius,spring=1.291,1.277
    w.skirt('Building',0,w.w,2.924,.034)
    bottom=max(grade(w,t,.052) for t in (0,x,w.w))+.009
    _grey_brick(w,0,w.w,bottom,2.924,.052)
    l,r=x-radius,x+radius
    w.panel('Shade',l,r,.372,spring,.096,w.glass)
    w.box('Concrete',l-.11,r+.11,.058,.225,.274,.349)
    w.box('Obsidian',l-.055,r+.055,.091,.172,.348,.396)
    for u in (l,r):w.box('Obsidian',u-.033,u+.033,.079,.156,.35,spring+.013)
    def arc(j,r,d):
        a=pi*j/32
        return w.p(x+r*cos(a),d,spring+r*sin(a))
    cap=[w.p(x,.096,spring)]+[arc(j,radius,.096) for j in range(33)]
    w.glass('Shade',cap,[(0,j+1,j+2) for j in range(32)])
    for j in range(32):
        for a,b,d,mat,gap in ((radius,radius+.068,.156,'Obsidian',0.),
                              (radius+.068,radius+.249,.132,'Building',0.),
                              (radius+.074,radius+.244,.145,'Roof2' if j%6==0 else 'Concrete',.026)):
            w.trim(mat,[arc(j+gap,a,d),arc(j+gap,b,d),arc(j+1-gap,b,d),arc(j+1-gap,a,d)])
        w.trim('Obsidian',[arc(j,radius,.088),arc(j,radius,.156),
                           arc(j+1,radius,.156),arc(j+1,radius,.088)])
    _brick_wall(w,2.924)
    for z in (4.157,7.452,10.794):
        sash(w,1.536,2.423,z,z+1.516,(0,1))
    u=.167
    top=w.height(u)-.143
    w.box('Obsidian',u-.058,u+.058,.106,.229,grade(w,u,.191)-.026,top)
    w.box('Graphite',u-.032,u-.019,.226,.236,grade(w,u,.229),top)
    for i in range(7):
        z=.331+i*2.192
        if z+.045<top:w.box('Steel',u-.082,u+.082,.042,.244,z,z+.045)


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
    _brick_wall(w,2.937)
    bays=((.611,3.247),) if outer else ((.623,2.583),(3.38,5.48))
    for z in (3.973,7.166,10.492):
        for i,(a,b) in enumerate(bays):
            sash(w,a,b,z,z+1.954,blind=1 if i==1 else None)


def six_north(w):
    # Only the east end of the north elevation was visible from 1211808561.
    # Keep the existing upper roof profile and the recessed western part.
    w.skirt('Shade',0,w.w,2.964,.034)
    for l,r in ((0,.362),(w.w-.376,w.w)):
        pier(w,l,r,2.978,'Concrete')
    w.box('Graphite',.351,w.w-.358,.061,.203,2.677,2.961)
    w.panel('Building',.006,w.w-.006,2.961,6.414,.034)
    _grey_brick(w,.006,w.w-.006,2.961,6.414,.048)
    sash(w,1.213,2.118,4.365,5.52,(0,1))
    x=.319
    w.box('Obsidian',x-.053,x+.053,.119,.233,grade(w,x,.192)-.022,w.height(x)-.189)
    for i in range(6):
        z=.318+2.03*i
        w.box('Steel',x-.072,x+.072,.063,.249,z,z+.039)


def build(obj,component,h,batches):
    key=obj.name
    assert key in EDGES and obj['floors']==4
    assert abs(h-(17.1 if key==CAFE else 16.021))<.001
    ground=Pavement(obj)
    edges=(EDGES[key],NE,NORTH,NW,EAST) if key==CAFE else (
        EDGES[key],SE,((458.245,381.813),(462.231,381.814)),SOUTH,BACK_SIX)
    walls=[Wall(obj,component,ground,e) for e in edges]
    expected=(13.716,3.873,5.443,2.755,13.872) if key==CAFE else (10.355,4.003,3.986,6.045,6.585)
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
        six_north(walls[4])
    obj['front_grade_estimate']=True
    obj['street_walls']=len(walls)
