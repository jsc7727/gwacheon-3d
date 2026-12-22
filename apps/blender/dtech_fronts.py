"""Glazing below the established D Tech Tower assemblies. See dtech-fronts-review.json.

Run after dtech.build, before ground.conform. Keep its survey walls, 9.2 m
podium seam, upper panels, terrace gardens, rails and aerial observations.
"""
from frontage_grade import Pavement
from neighbourhood_shops import Front
from dtech import LOW

NORTH,SOUTH=KEYS=('B_11551','B_11552')
PANE={'Pane0','Pane1','Pane2','Pane3','Smoked'}


def _base(obj,component,ground,batches):
    # Retain the exact endpoints, width, outward normal, tint and upper
    # transom height of each dtech shop bay. The two terrace wings are
    # segmented into metre-scale facets. Do not replace them with chords.
    windows=[]
    for part,(vertices,faces) in list(batches.items()):
        owner,layer,material=part
        if owner!=obj.name or layer not in ('Facade','Trim','Glazing'):continue
        kept=[]
        for face in faces:
            p=[vertices[j] for j in face]
            b,t=min(q[2] for q in p),max(q[2] for q in p)
            if layer=='Facade' and material in PANE and b<.20 and 3.75<t<4.5:
                assert len(p)==4 and p[0][2]==p[1][2]==b and p[2][2]==p[3][2]==t
                windows.append((p[0],p[1],material,t))
                continue
            if material=='Stone' and t<.4:continue
            if material=='Blue' and t<.58:continue
            if layer=='Glazing' and material=='Steel' and 1.1<b<t<1.31:continue
            kept.append(face)
        if not kept:
            del batches[part]
            continue
        used=sorted(set(i for f in kept for i in f))
        remap={i:j for j,i in enumerate(used)}
        result=[]
        for i in used:
            x,y,z=vertices[i]
            # Continue existing round piers and side rails down to the
            # ground rather than moving an entire frame or terrace.
            if layer=='Trim' and material in ('Frame','Alu') and any(
                abs(z-u)<.0003 for u in (.028,.16,.27)):
                z=ground(x,y)-.019
            result.append((x,y,z))
        batches[part]=(result,[tuple(remap[i] for i in f)for f in kept])
    assert len(windows)>170, (obj.name,len(windows))
    for a,b,tint,hi in windows:
        def local(p):return (p[0]-obj.location.x,p[1]-obj.location.y)
        f=Front(local(a),local(b),obj,component,ground)
        w=f.w
        f.pane(tint,0,w,0,hi,0.)
        f.foot('Graphite',-.017,w+.017,.104,.004,.079,follow=True)
        strip=[f.point(x,-.082,f.floor(x,.082)+z)
               for x in f.run(-.017,w+.017) for z in (.096,.124)]
        f.detail('Alu',strip,[(i,i+2,i+3,i+1) for i in range(0,len(strip)-2,2)])
        # A horizontal head, vertical extrusions and one slim upper light.
        f.box('Steel',-.031,.026,0,hi,-.019,.052)
        f.box('Steel',w-.026,w+.031,0,hi,-.019,.052)
        f.box('Graphite',0,w,hi-.074,hi,-.011,.048)
        f.box('Steel',0,w,hi-1.22,hi-1.171,-.007,.061,True)
    return len(windows)


def _entrance(f,mid,w,stone,hi):
    # Photo positions are aligned to a wall, not surveyed navigation targets.
    l,r=mid-w*.5,mid+w*.5
    assert l>.25 and r<f.w-.25
    f.pane('Shade',l,r,0,hi,.207)
    for x in (l,r):
        f.box(stone,x-.172,x+.172,0,hi,.134,.411)
        f.foot('Graphite',x-.174,x+.174,.198,.409,.432,follow=True,accent=True)
        for i in range(1,5):
            z=hi*i/5
            f.pane('Steel',x-.171,x+.171,z-.005,z+.005,.417)
    f.box(stone,l-.172,r+.172,hi-.356,hi,.125,.433)
    f.box('Steel',l+.172,r-.172,hi-.414,hi-.358,.151,.447,True)
    door=1.286
    crown=f.floor(mid,.319)+2.68
    for i,(u,v) in enumerate(((l+.176,mid-door),(mid-door,mid),(mid,mid+door),(mid+door,r-.176))):
        f.pane('Pane3' if i in (1,2) else 'Smoked',u+.024,v-.024,0,crown,.233)
        f.sheet('Pane1',u+.017,v-.017,crown+.044,hi-.421,.236)
        f.foot('Alu',u+.007,v-.007,.022,.228,.407,follow=True,accent=True)
        f.box('Alu',u-.017,u+.018,0,hi-.401,.219,.294)
        f.box('Frame',u,v,crown-.043,crown+.036,.228,.329)
        if i in (1,2):
            x=mid+(-.123 if i==1 else .123)
            floor=f.floor(x,.372)
            f.box('Alu',x-.018,x+.018,floor+.79,floor+1.509,.31,.357,True)
            for z in (.829,1.477):
                f.box('Alu',x-.024,x+.024,floor+z-.018,floor+z+.018,.226,.333,True)
    f.box('Shade',mid-.155,mid+.155,crown+.057,crown+.134,.232,.316,True)


def _north(facade,h):
    # A wing. The long rounded NE edge runs south-east to north-west.
    # The white ribs end at the transparent corner behind the cafe.
    wing=facade(16,13)
    assert abs(wing.w-21.55)<.012
    for j in range(15):
        x=.156+(wing.w-.312)*j/14
        wing.box('PearlWhite',x-.203,x+.203,4.612,LOW-.539,.173,.389)
        wing.box('Frame',x-.196,x+.196,6.52,6.549,.391,.404,True)
    cafe=facade(13,12)
    assert 9.95<cafe.w<9.99
    _entrance(cafe,cafe.w*.5,4.248,'Graphite',3.769)
    cafe.box('Graphite',.607,cafe.w-.607,4.053,4.504,.866,.941,True)
    cafe.text('A TWOSOME PLACE','Frame',cafe.w*.5,4.289,.98,cafe.w-1.812,.352)
    cafe.box('Crimson',1.347,1.464,4.213,4.351,.964,.986,True)
    # The black logo is on the top white ribbon above the courtyard.
    tower=facade(4,77)
    assert abs(tower.w-32.948)<.035
    tower.box('Frame',3.2,tower.w-1.61,h-4.87,h-3.31,.148,.379)
    tower.text('D TECH TOWER','Obsidian',tower.w*.534,h-4.05,.492,17.15,1.334)
    court=facade(60,4)
    _entrance(court,court.w*.772,8.494,'Stone',3.734)


def _south(facade):
    # B wing facing the central plaza. The long low waterfront face is
    # supported by the original round piers. Keep shop signs unresolved.
    court=facade(15,27)
    assert 48.8<court.w<49.
    _entrance(court,court.w*.532,7.814,'Stone',3.725)
    for i,j in ((16,43),(43,45),(45,10),(10,9),(9,4)):
        f=facade(i,j)
        f.box('Alu',.032,f.w-.032,3.856,3.951,.201,.662,True)
        for m in range(max(1,round(f.w/3))):
            x=(m+.5)*f.w/max(1,round(f.w/3))
            f.box('Graphite',x-.196,x+.196,3.841,3.864,.355,.523,True)
            f.box('Light',x-.144,x+.144,3.834,3.842,.371,.509,True)


def build(obj,component,h,batches):
    assert obj.name in KEYS and abs(h-68.89)<.001 and obj['floors']==15
    assert abs(obj['terrace_estimate_m']-LOW)<.001
    paving=Pavement(obj)
    def facade(i,j):
        a,b=(obj.data.vertices[n].co for n in (i,j))
        assert abs(a.z)<.001 and abs(b.z)<.001
        return Front(a,b,obj,component,paving)
    n=_base(obj,component,paving,batches)
    if obj.name==NORTH:_north(facade,h)
    else:_south(facade)
    obj['dtech_ground_bays']=n
    obj['dtech_frontage_estimated']=True
