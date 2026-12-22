"""Two observed houses on 6na-gil in local EPSG:5186 metres.

The eastern side of 169 and both corners meet a municipal road edge.
Do not move the survey ring or open a pedestrian route into either house.
"""
from copy import copy
from math import ceil,hypot


from daondang import entry, pier, sash
from frontage_grade import Pavement
from gail_fronts import Wall
from lane7d import grade

SUMMIT, WHITE = KEYS = 'B_13271','B_12914'
SUMMIT_RUNS = {
    'front': ((70.434,-147.586),(61.682,-142.911)),
    'corner': ((71.134,-149.878),(69.637,-149.078)),
    'return': ((69.637,-149.078),(70.434,-147.586)),
    'east': ((64.199,-162.863),(71.134,-149.878)),
    'rear': ((53.664,-157.235),(64.199,-162.863)),
}
WHITE_RUNS = {
    'short': ((57.582,-142.576),(54.944,-141.166)),
    'front': ((54.944,-141.166),(45.948,-136.362)),
    'east': ((50.518,-155.799),(57.582,-142.576)),
    'west': ((45.948,-136.362),(38.885,-149.585)),
    'rear': ((38.885,-149.585),(50.518,-155.799)),
}


def clear(key,walls,batches):
    for label,(points,faces) in list(batches.items()):
        if label[0]!=key or label[1] not in ('Facade','Trim','Glazing'):
            continue
        if label[1:]==('Trim','Frame'):
            continue  # flat-roof coping
        masks=[]
        pad=.164 if label[1:]==('Trim','Concrete') else .002
        for w in walls.values():
            local=[w.local(e,n) for e,n,z in points]
            masks.append({i for i,(x,d) in enumerate(local)
                          if -pad<x<w.w+pad and .01<d<.477})
        keep=[f for f in faces if not any(m.issuperset(f) for m in masks)]
        if not keep:
            del batches[label]
        elif len(keep)<len(faces):
            used=sorted({i for f in keep for i in f})
            remap={i:j for j,i in enumerate(used)}
            batches[label]=([points[i]for i in used],[tuple(remap[i]for i in f)for f in keep])


def shallow(w):
    """Tighten only the applied finish at the roadside. Use the corresponding
    XY position for both grade sampling and the visible lower edge."""
    surface=copy(w)
    surface.p=lambda x,d,z:w.p(x,d*.19,z)
    # A short step at the roadway seam can occur between two successive
    # sill vertices. Check the neighbouring TIN samples on both sides.
    def lower(e,n,clip=True):
        return min(w.surface(e+w.a*t,n+w.b*t,clip=clip) for t in (-.15,0,.15))
    surface.surface=lower
    return surface


def bond(w,base,top,left=0.,right=None):
    if right is None:right=w.w
    # One continuous metre-scaled masonry field. Repeating separate
    # brick textures on each header introduced a second set of joints.
    w.panel('DarkBrick',left,right,base,top,.042)


def relief(w,l,r,b,t):
    """Groups of projecting ends above openings, fading down the jambs."""
    for j in range(4):
        z=t+.087*j
        n=max(2,round((r-l)/.218)-2*j)
        for i in range(n):
            x=(l+r)*.5+.218*(i-(n-1)/2)+.032*(j%2)
            if (i+2*j)%7==3 or x<.079 or x>w.w-.079:
                continue
            d=.099 if (i+j)%2 else .124
            w.box('Graphite' if j%2 else 'Stone',x-.061,x+.061,.036,d,z,z+.071)
    for side in (l-.158,r+.158):
        if not .094<side<w.w-.094:continue
        for i in range(4):
            z=t-.117-.174*i
            if z<b+.021:break
            w.box('Stone',side-.059,side+.059,.035,.108,z,z+.075)


def corner_relief(w,h,at_end):
    # Taper the density away from the upper corners visible at 8375 and
    # 8377. The positions of individual headers are an approximation.
    for i in range(20):
        b=h-.302-.169*i
        for j in range(max(1,14-i)):
            x=.128+.207*j+.089*(i%2)
            if at_end:x=w.w-x
            if (i+3*j)%13==5:continue
            w.box('Stone',x-.058,x+.058,.032,.106,b,b+.072)


def tiles(w,b,t):
    w.panel('Concrete',0,w.w,b,t,.024)
    nx=max(1,round(w.w/.519))
    nz=max(1,round((t-b)/1.186))
    for i in range(nx):
        l,r=w.w*i/nx+.005,w.w*(i+1)/nx-.005
        for j in range(nz):
            lo,hi=b+(t-b)*j/nz+.005,b+(t-b)*(j+1)/nz-.005
            w.panel('PearlWhite' if (i+2*j)%13 else 'Frame',l,r,lo,hi,.044)


def box_frame(w,l,r,b,t):
    # Four broad panelled returns around a recessed rectangular opening.
    # The aperture remains clear all the way back to the dark sash.
    x,y=3.493,5.716
    lo,hi=8.198,9.467
    w.panel('Obsidian',x,y,lo,hi,.059)
    for a,c,u,v in ((l,x,b,t),(y,r,b,t),(x,y,b,lo),(x,y,hi,t)):
        w.box('Concrete',a,c,.036,.368,u,v)
        w.panel('Roof0',a,c,u,v,.371,w.trim)
    for j in range(1,6):
        u=l+(r-l)*j/6
        spans=((b,t),) if u<x or u>y else ((b,lo),(hi,t))
        for z0,z1 in spans:
            w.panel('Zinc',u-.005,u+.005,z0,z1,.377,w.trim)
    for z in (lo,hi):
        for a,c in ((l,x),(y,r)):
            w.panel('Zinc',a,c,z-.005,z+.005,.377,w.trim)
    for u in (x,y):
        w.box('Graphite',u-.018,u+.018,.08,.379,lo,hi)
    for z in (lo,hi):
        w.box('Zinc',x,y,.083,.408,z-.024,z+.024)


EAVE=12.96
DECK=9.981
SETBACK=4.42


def terrace_shell(coords,h):
    """Keep the five original ground points, including the north seam.
    The transverse offset of the terrace and the rear cap are estimates.
    """
    width=hypot(coords[2][0]-coords[0][0],coords[2][1]-coords[0][1])
    def lerp(p,q,t):
        return tuple(a+t*(b-a) for a,b in zip(p,q))
    a,b,c,d,e=coords
    u=hypot(b[0]-a[0],b[1]-a[1])/width
    def front(t):
        return lerp(b,c,(t-u)/(1-u))
    r,s=front(.375),front(.75)
    far=lerp(e,d,.75)
    rear=lerp(e,d,.375)
    t=SETBACK/hypot(d[0]-c[0],d[1]-c[1])
    right,left=lerp(c,d,t),lerp(s,far,t)
    vertices=[(*p,0.)for p in coords]
    vertices.extend((*p,z) for p,z in (
        (a,EAVE),(b,EAVE+(h-EAVE)*u/.375),(r,h),(s,EAVE),(s,DECK),
        (c,DECK),(right,DECK),(right,EAVE),(d,EAVE),(far,EAVE),
        (rear,h),(e,EAVE),(left,EAVE),(left,DECK)))
    # The same three downward triangles as the source, then vertical faces.
    faces=[(3,2,1),(1,0,4),(1,4,3),(0,1,6,5),(1,2,10),(1,10,9),
           (1,9,8),(1,8,7),(1,7,6),(2,3,11),(2,11,10),(3,13,12),
           (3,12,11),(3,4,16),(3,16,15),(3,15,14),(3,14,13),
           (4,0,5,16),(8,9,18,17),(18,11,12,17)]
    top=[(5,6,15),(5,15,16),(6,7,15),(7,8,17),(7,17,14),(7,14,15),
         (17,12,13),(17,13,14),(9,10,11),(9,11,18)]
    return vertices,faces,top


def terrace(obj,component,h,batches):
    coords=[tuple(obj.data.vertices[i].co)[:2] for i in (8,5,4,3,9)]
    verts,sides,roof=terrace_shell(coords,h)
    obj.data.clear_geometry()
    obj.data.from_pydata(verts,[],sides+roof)
    obj.data.update()
    # Retire the flat cap and old upper storey that would float above the
    # new silhouette. No revised geometry on the unobserved lower walls.
    for label,(points,faces) in list(batches.items()):
        if label[0]!=WHITE:continue
        if label[1]=='Roof':
            del batches[label]
        elif label[1] in ('Facade','Trim','Glazing'):
            remain=[f for f in faces if max(points[i][2]for i in f)<11.57]
            if not remain:
                del batches[label]
            elif len(remain)<len(faces):
                used=sorted({i for f in remain for i in f})
                ix={old:i for i,old in enumerate(used)}
                batches[label]=([points[i]for i in used],[tuple(ix[i]for i in f) for f in remain])
    for index,tri in enumerate(roof):
        mat='Zinc' if index<6 else 'Roof2' if index<8 else 'Paving'
        component('Roof')(mat,[(verts[i][0]+obj.location.x,verts[i][1]+obj.location.y,verts[i][2]+.019)for i in tri])
    obj['roof_approximate']=True


def decorated_arch(w,x,r,b,spring,door=False):
    from math import pi,sin,cos
    if door:
        entry(w,[x-r,x,x+r],spring,door=1)
    else:
        w.panel('Smoked',x-r,x+r,b,spring,.089,w.glass)
    def arc(j,radius,d):
        a=j*pi/30
        return w.p(x+radius*cos(a),d,spring+radius*sin(a))
    w.glass('Smoked',[w.p(x,.089,spring)]+[arc(i,r,.089) for i in range(31)],
            [(0,i+1,i+2) for i in range(30)])
    for i in range(30):
        for a,c,d,mat,gap in ((r,r+.053,.141,'Obsidian',0),
                              (r+.061,r+.236,.107+.029*(i%2),'Stone' if i%3 else 'DarkBrick',.021)):
            w.trim(mat,[arc(i+gap,a,d),arc(i+gap,c,d),arc(i+1-gap,c,d),arc(i+1-gap,a,d)])
        w.trim('Graphite',[arc(i,r,.077),arc(i,r,.143),arc(i+1,r,.143),arc(i+1,r,.077)])
    for u in (x-r,x+r):
        bottom=grade(w,u,.166)-.029 if door else b-.042
        w.box('Obsidian',u-.031,u+.031,.056,.168,bottom,spring+.015)
    if not door:
        # Three semicircular terracotta ends below the high arched slit.
        pitch=(r*2+.142)/3
        for i in range(3):
            u=x+pitch*(i-1)
            pts=[w.p(u+rad*cos(j*pi/10),d,b-.106+rad*.83*sin(j*pi/10))
                 for j in range(11) for rad in (pitch*.367,pitch*.486) for d in (.049,.235)]
            fs=[]
            for k in range(0,40,4):
                fs.extend(((k+1,k+3,k+7,k+5),(k+2,k+6,k+7,k+3),
                           (k,k+1,k+5,k+4)))
            w.trim('Ochre',pts,fs)


def condenser(w):
    # Freestanding at the outer end of the five lights. Each support
    # touches its own spot on the sloping apron behind the road edge.
    from math import cos,pi,sin
    x=4.387
    z=max(grade(w,x+u,.421)for u in (-.411,.411))+.134
    for dx in (-.347,.347):
        for d in (.249,.506):
            w.box('Steel',x+dx-.031,x+dx+.031,d-.039,d+.039,
                  grade(w,x+dx,d)-.025,z+.042)
    w.box('PearlWhite',x-.499,x+.499,.153,.573,z,z+.694)
    w.box('Alu',x-.51,x+.51,.144,.585,z+.667,z+.713)
    for r,d,mat in ((.283,.58,'Alu'),(.258,.587,'Shade')):
        points=[w.p(x-.113+r*cos(i*pi/16),d,z+.341+r*sin(i*pi/16))for i in range(32)]
        w.trim(mat,points,[(0,i,i+1)for i in range(1,31)])
    for i in range(-8,9):
        half=.26*(1-(i/9)**2)**.5
        w.box('Alu',x-.113-half,x-.113+half,.588,.603,z+.334+i*.028,z+.348+i*.028)
    for j in range(9):
        x1=x+.222+j*.028
        w.box('Concrete',x1,x1+.011,.571,.583,z+.089,z+.588)


def rounded_edge(w,h):
    """Shallow corner return outside the retained 9→4→3 base vertex."""
    from math import cos,pi,sin
    n=ceil((h-4.1)/.087)
    for row in range(n):
        b=4.1+row*.087
        if b+.079>h:break
        r=.093 if row%3==1 else .084
        pts=[w.p(w.w+r*sin(i*pi/16),r*cos(i*pi/16),z)
             for i in range(9)for z in (b,b+.079)]
        w.skin('DarkBrick' if row%2 else 'Graphite',pts,
               [(i,i+2,i+3,i+1)for i in range(0,16,2)])


def summit(faces,h,component):
    from two_lanes import lettering_on
    from lane12_panels import pipe
    w=faces['front']
    f=shallow(w)
    f.skirt('Graphite',0,f.w,4.114,.035)
    entry(f,[.174,1.168,2.162,3.156,4.15,5.144],3.721,transom=2.865)
    for i in range(5):
        x=.208+i*.994
        f.skirt('Blind',x,x+.923,2.388,.112,f.glass)
    condenser(w)
    w.skirt('DarkBrick',5.205,w.w,4.115,.049)
    bond(w,.119,4.115,5.205,w.w)
    sash(w,6.471,7.068,.427,3.655,(0,1))
    w.panel('Blind',6.505,7.034,.497,2.362,.089,w.glass)
    z=grade(w,9.126,.177)+1.598
    w.box('Obsidian',8.885,9.367,.076,.166,z-.156,z+.156)
    lettering_on(w,component,'169',9.126,z,.167,.36,.184,'Frame')
    # Brick relief bands alternate checkerwork and projecting arch rings.
    bond(w,4.111,h-.118)
    # 8024 and the April frontal view show two compact large lights
    # and a much smaller left opening on both middle floors.
    for z in (5.608,9.314):
        for l,r,b,t in ((1.916,2.892,z-.173,z+.763),
                        (4.32,5.767,z,z+1.628),(7.436,8.91,z,z+1.634)):
            sash(w,l,r,b,t)
            relief(w,l,r,b-.068,t+.083)
    for l,r in ((3.119,4.532),(7.45,8.903)):
        sash(w,l,r,13.295,14.917)
        relief(w,l,r,13.219,15.006)
    decorated_arch(w,5.926,.313,12.151,14.982)
    w.box('Zinc',.027,1.946,.047,.291,12.131,12.217)
    w.box('Stone',1.934,2.018,.029,.161,12.183,16.688)
    w.box('Graphite',.042,2.018,.043,.174,16.672,16.762)
    corner_relief(w,h,True)
    pipe(shallow(w),.207,12.297,'Alu')
    w.box('Alu',.155,1.797,.046,.123,12.219,12.284)
    for label in ('corner','return'):
        c=faces[label]
        shallow(c).skirt('Stone',0,c.w,4.123,.041)
        bond(c,4.11,h-.117)
    for label in ('east','rear'):
        wall=faces[label]
        low=shallow(wall)
        low.skirt('Shade',0,low.w,4.116,.031)
        decorated_arch(low,1.137,.791,0,2.861,True)
        count=6 if label=='east' else 7
        right=wall.w-(2.469 if label=='east' else 1.335)
        cuts=[2.391+(right-2.391)*i/count for i in range(count+1)]
        entry(low,cuts,3.679,transom=2.897,door=count-1 if label=='rear' else None)
        for i,(l,r) in enumerate(zip(cuts,cuts[1:])):
            low.panel('Pane2',l+.033,r-.033,.184,2.235,.109,low.glass)
            if label=='east' and i>=3:
                for k in range(13):
                    z=2.971+k*.051
                    low.panel('Blind',l+.036,r-.036,z,z+.034,.106,low.glass)
        bond(wall,4.095,h-.119)
        if label=='east':
            for z in (5.812,9.501):
                for l,r,b,t in ((3.088,3.768,z+.289,z+1.288),(4.678,6.176,z,z+1.591),
                                (7.63,9.187,z,z+1.603),(11.239,13.691,z-.091,z+2.151)):
                    sash(wall,l,r,b,t)
                    relief(wall,l,r,b-.093,t+.094)
            sash(wall,.896,2.416,13.341,14.862)
            decorated_arch(wall,4.987,.319,12.984,14.756)
            sash(wall,7.719,9.144,13.571,14.339)
            sash(wall,10.081,10.797,13.759,14.492)
            sash(wall,11.311,13.587,13.136,15.059)
            pipe(low,2.181,15.281,'Alu')
            corner_relief(wall,h,False)
            corner_relief(wall,h,True)
        else:
            # 8375 and 8377: narrow third opening beside a taller
            # second bay. The top level has only two visible groups.
            for z in (5.436,9.123):
                for l,r,b,t in ((1.289,2.841,z+.478,z+1.598),
                                (4.017,5.962,z-.152,z+2.094),
                                (7.034,7.887,z+.533,z+1.676),
                                (8.792,10.197,z+.414,z+1.849)):
                    sash(wall,l,r,b,t,(0,1) if l==7.034 else (0,.5,1))
            sash(wall,1.317,2.856,13.121,14.873)
            sash(wall,5.022,7.895,12.969,14.825,(0,.715,1))
            for j in range(7):
                x=7.131+.116*j
                wall.box('Graphite',x-.013,x+.013,.167,.193,12.947,13.701)
            wall.box('Graphite',7.083,7.891,.166,.207,13.67,13.724)
            corner_relief(wall,h,True)
    rounded_edge(faces['rear'],h-.186)


def white(w,h,component):
    from two_lanes import lettering_on
    from nagil_parkview import glass_guard
    w.skirt('Shade',0,w.w,3.891,.032)
    for a,b in ((0,.628),(2.674,3.219),(6.497,7.138),(10.238,10.922)):
        pier(w,a,b,3.953,'PearlWhite')
    entry(w,[.668,1.685,2.632],3.504,door=0,transom=2.884)
    entry(w,[3.251,4.308,5.389,6.455],3.644,transom=3.051)
    entry(w,[7.167,8.181,9.187,10.203],3.644,transom=3.051)
    # 8022 and the frontal April view put the same plate on the door's
    # right pier. Keep the local height above grade and lettering recipe.
    x=2.9465
    z=grade(w,x,.199)+1.562
    w.box('Navy',x-.23,x+.23,.149,.217,z-.142,z+.142)
    lettering_on(w,component,'171',x,z,.218,.338,.169,'Frame')
    w.box('Graphite',x-.129,x+.129,.157,.219,z-.792,z-.391)
    w.box('Obsidian',x-.101,x+.101,.203,.235,z-.754,z-.489)
    for x in (6.815,10.582):
        w.box('Graphite',x-.068,x+.068,.156,.244,2.239,2.609)
    for col in range(2):
        for row in range(3):
            a=.038+.279*col
            b=1.237+.154*row
            w.box('Graphite',a,a+.266,.155,.229,b,b+.146)
            w.box('Alu',a+.016,a+.251,.217,.237,b+.066,b+.105)
    w.box('Graphite',10.915,w.w-.029,.043,.386,3.476,3.927)
    w.box('PearlWhite',0,w.w,.045,.209,3.869,4.034)
    tiles(w,4.032,DECK-.106)
    end=.75*w.w
    for j in range(17):
        l=.006+end*j/17
        r=end*(j+1)/17-.006
        w.panel('Frame' if j%3 else 'PearlWhite',l,r,DECK-.108,EAVE,.045)
    for z in (4.191,7.219):
        w.box('Concrete',9.624,w.w-.041,.047,.238,z-.148,z+2.748)
        for j in range(1,5):
            x=9.624+(w.w-9.662)*j/5
            w.panel('Graphite',x-.005,x+.005,z-.138,z+2.733,.242)
        sash(w,.717,2.406,z+.119,z+2.352,(0,.644,1))
        w.box('Graphite',.723,2.401,.072,.151,z+1.692,z+1.743)
        sash(w,3.589,5.624,z+1.09,z+2.153)
        sash(w,6.306,8.742,z+.152,z+2.385,blind=0 if z>7 else None)
        # Fully cover the projecting stone band with a separate sash.
        w.panel('Obsidian',10.139,12.639,z+.971,z+2.248,.253)
        for x in (10.198,11.418):
            w.panel('Pane3',x,x+1.16,z+1.036,z+2.18,.276,w.glass)
        for x in (10.178,11.39,12.604):
            w.box('Graphite',x-.029,x+.029,.252,.321,z+1.005,z+2.197)
        for h0 in (z+.998,z+2.215):
            w.box('Graphite',10.14,12.644,.241,.331,h0-.031,h0+.031)
    box_frame(w,3.017,6.105,7.048,9.938)
    # Four openings below the gable. The third is a small single vent,
    # not another floor-height pair. The attic slit sits separately above.
    sash(w,.724,2.416,10.306,12.341,(0,.644,1))
    w.box('Graphite',.732,2.404,.072,.151,11.735,11.783)
    sash(w,3.591,5.606,11.096,12.149)
    sash(w,6.421,7.104,11.285,11.883,(0,1))
    sash(w,7.906,9.402,11.053,12.133)
    # White vertical joints follow the two roof pitches under dark coping.
    peak=end*.5
    w.skin('PearlWhite',[w.p(0,.04,EAVE),w.p(end,.04,EAVE),w.p(peak,.04,h-.046)])
    for j in range(1,17):
        x=end*j/17
        level=EAVE+(h-EAVE)*(1-abs(x-peak)/peak)
        if level>EAVE+.124:w.panel('Concrete',x-.005,x+.005,EAVE,level-.121,.049)
    for l,r,a,b in ((0,peak,EAVE,h),(peak,end,h,EAVE)):
        w.slope('Graphite',l,r,.016,.266,a,b,.156)
        w.slope('Zinc',l,r,.215,.299,a,b,.042)
    sash(w,peak-.866,peak+.866,13.577,14.237)
    glass_guard(w,end+.116,w.w-.128,DECK+.032,.183)
    # The setback depth is illustrative. Keep its wall behind the terrace.
    w.panel('PearlWhite',end+.004,w.w-.006,DECK+.026,EAVE-.039,-SETBACK+.013)
    for j in range(1,6):
        x=end+.25*w.w*j/6
        w.panel('Concrete',x-.006,x+.006,DECK+.023,EAVE-.027,-SETBACK+.017)


def east_return(w):
    # Only the first bay on this side is readable through the gap
    # beside 169. Do not extrapolate the small windows rearwards.
    w.skirt('PearlWhite',0,w.w,3.948,.044)
    tiles(w,3.942,EAVE-.034)
    for z in (1.617,5.496,8.524,11.292):
        sash(w,.611,1.421,z,z+.786,(0,1))
    w.box('Graphite',w.w-.081,w.w-.017,.046,.155,.345,EAVE-.086)
    w.box('Zinc',.012,w.w-.009,.028,.178,EAVE-.121,EAVE)


def build(obj,component,h,batches):
    key=obj.name
    assert key in KEYS and obj['floors']==4
    assert abs(h-(17.18 if key==SUMMIT else 15.47))<.001
    surface=Pavement(obj)
    if key==SUMMIT:
        walls={name:Wall(obj,component,surface,edge)for name,edge in SUMMIT_RUNS.items()}
        assert abs(walls['front'].w-9.922)<.002
        clear(key,walls,batches)
        summit(walls,h,component)
    else:
        walls={name:Wall(obj,component,surface,WHITE_RUNS[name])for name in ('short','front')}
        w=Wall(obj,component,surface,(WHITE_RUNS['short'][0],WHITE_RUNS['front'][1]))
        assert abs(w.w-13.189)<.002
        east=Wall(obj,component,surface,WHITE_RUNS['east'])
        east.x,east.y,_=east.p(east.w-2.817,0.,0.)
        east.w=2.817
        walls['east']=east
        clear(key,walls,batches)
        terrace(obj,component,h,batches)
        white(w,h,component)
        east_return(east)
    obj['street_walls']=len(walls)
    obj['front_grade_estimate']=True
