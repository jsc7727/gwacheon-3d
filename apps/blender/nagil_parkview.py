"""Street façades of 80 and 78-7 Gwacheon-daero 6na-gil, local ENU metres.

Only the observed edges are refitted. The original setbacks, registered
heights, roof surfaces, old lettering and the two sign bases stay in place.
"""
from math import ceil
from random import Random

from daondang import entry, pier, sash
from two_lanes import lettering_on
from frontage_grade import Pavement
from gail_fronts import Wall
from lane7d import grade

PARK, MOY = KEYS = ('B_12096','B_12734')
PARK_EDGES = {
    'lobby': ((194.517,-84.654),(188.56,-81.485)),
    'inset': ((188.241,-82.083),(186.205,-81.0)),
    'shop': ((186.523,-80.402),(182.737,-78.388)),
    'short': ((182.049,-79.682),(180.731,-78.981)),
    'jamb1': ((188.56,-81.485),(188.241,-82.083)),
    'jamb2': ((186.205,-81.0),(186.523,-80.402)),
    'jamb3': ((182.737,-78.388),(182.049,-79.682)),
}
MOY_EDGES = {
    'end': ((168.193,-101.705),(166.696,-104.503)),
    'main': ((166.696,-104.503),(162.829,-111.729)),
    'side': ((162.829,-111.729),(172.443,-116.874)),

}
KEEP = ('B_12096_Sign_Brass','B_12096_Trim_Frame',
        'B_12096_Trim_Crimson','B_12096_Trim_Brass')


def clear(key,walls,batches):
    # TIGER VAPE lettering shares Trim_Frame with parapet returns. Leave
    # that entire mesh alone. The black lobby fascia is one cuboid within
    # Trim_Obsidian, separate from the generic upper window frames.
    for label,(pts,faces) in list(batches.items()):
        if label[0]!=key or label[1] not in ('Trim','Facade','Glazing'):
            continue
        if '_'.join(label) in KEEP or label[1:]==('Trim','Frame'):
            continue
        masks=[]
        pad=.17 if label[1:]==('Trim','Concrete') else .012
        for edge,wall in walls.items():
            xy=[wall.local(e,n) for e,n,z in pts]
            # Only the narrow visible strip on the side of 78-7 is resolved.
            if key==MOY and edge=='side':
                masks.append({i for i,(x,d) in enumerate(xy)
                              if 0<x<2.56 and .012<d<.31 and 5.1<pts[i][2]<10.1})
            else:
                masks.append({i for i,(x,d) in enumerate(xy) if -pad<x<wall.w+pad and .012<d<.746})
        protect=set()
        if key==PARK and label[1:]==('Trim','Obsidian'):
            lobby=walls['lobby']
            protect={i for i,(e,n,z) in enumerate(pts) for x,d in [lobby.local(e,n)]
                     if lobby.w-2.731<x<lobby.w-.038 and 4.319<z<4.871 and .279<d<.691}
            assert len(protect)>=8
        keep=[f for f in faces if protect.issuperset(f) or not any(m.issuperset(f) for m in masks)]
        if not keep:
            del batches[label]
        elif len(keep)<len(faces):
            used=sorted({i for f in keep for i in f})
            lookup={i:j for j,i in enumerate(used)}
            batches[label]=([pts[i]for i in used],[tuple(lookup[i]for i in f)for f in keep])


def brick(w,l,r,base,top,tone='cream'):
    # Partial stretchers alternate at the actual survey breaks. Shallow
    # projections let the mortar catch daylight at the end of the course.
    rng=Random(round(w.x*1000+w.y*10+l*100))
    step,pitch,palette={
        'cream':(.328,.094,('Ivory','WhiteBrick','Ivory','Paving','Ivory')),
        'brown':(.262,.092,('Clay','Earth','Brick','Clay','Bark','Clay')),
        'long':(.468,.085,('WhiteBrick','Ivory','WhiteBrick','Paving','PearlWhite')),
    }[tone]
    w.panel('Concrete' if tone!='brown' else 'DarkBrick',l,r,base,top,.028)
    for j in range(ceil((top-base)/pitch)):
        b=base+j*pitch+.004
        t=min(top-.004,b+pitch-.008)
        if t-b<.01:continue
        for i in range(ceil((r-l)/step)+1):
            x=l+step*(i-(j%2)*.5)
            a,c=max(l,x+.004),min(r,x+step-.004)
            if c-a<.016:continue
            w.panel(rng.choice(palette),a,c,b,t,rng.uniform(.04,.047))


def glass_guard(w,left,right,z,d):
    n=max(1,ceil((right-left)/1.202))
    for j in range(n):
        a=left+(right-left)*j/n
        b=left+(right-left)*(j+1)/n
        w.panel('Pane2',a+.014,b-.014,z+.089,z+1.043,d,w.glass)
    for j in range(n+1):
        x=left+(right-left)*j/n
        w.box('Steel',x-.012,x+.012,d-.022,d+.018,z+.041,z+1.055)
        w.box('Alu',x-.037,x+.037,d-.053,d+.041,z+.036,z+.133)
    for h in (.041,1.031):
        w.box('Obsidian',left-.026,right+.026,d-.028,d+.032,z+h,z+h+.039)
    w.box('Zinc',left-.073,right+.073,.079,d+.053,z-.068,z+.052)


def lobby(w):
    # Extend the actual brass jambs down to their individual local grades.
    # Keep the pre-existing metalwork and black fascia in the original group.
    a,b=w.w-2.52,w.w-.23
    w.skirt('Smoked',a,b,3.227,.557,w.glass)
    for dx in (-2.48,-1.37,-.27):
        x=w.w+dx
        w.box('Brass',x-.05,x+.05,.55,.72,grade(w,x,.701)-.022,.002)
    count=ceil((b-a)/.145)
    for j in range(count):
        x,y=a+(b-a)*j/count,a+(b-a)*(j+1)/count
        w.slope('Brass',x,y,.548,.716,grade(w,x,.69)+.046,grade(w,y,.69)+.046,.072)
    for x in (w.w-1.529,w.w-1.211):
        z=grade(w,x,.785)
        w.box('Brass',x-.019,x+.019,.751,.789,z+.692,z+1.64)
        for h in (.744,1.581):
            w.box('Steel',x-.017,x+.017,.55,.764,z+h,z+h+.028)
    w.box('Stone',w.w-2.704,w.w-.052,.063,.416,3.214,4.317)
    w.box('Zinc',w.w-2.722,w.w-.041,.233,.698,4.267,4.314)


def three_rails(w,l,r,z,d):
    for j in range(3):
        t=z+.156+j*.362
        w.box('Obsidian',l-.026,r+.026,d-.024,d+.026,t,t+.044)
    for x in (l,r):
        w.box('Graphite',x-.022,x+.022,d-.022,d+.02,z+.075,z+.924)
        for t in (z+.112,z+.864):
            w.box('Obsidian',x-.026,x+.026,.118,d+.014,t,t+.056)


def brick_screen(w,l,r,z,d):
    """Open stretcher screen with real voids. No holes in the source wall."""
    w.box('WhiteBrick',l-.058,r+.058,.032,d+.064,z-.124,z)
    w.box('Concrete',l-.052,r+.052,.034,d+.047,z,z+.038)
    n=round((r-l)/.286)
    stride=(r-l)/n
    for i in range(7):
        b=z+.041+i*.094
        for j in range(n+(i%2)):
            a=l+(j-(i%2)*.5)*stride
            left=max(l,a+.037)
            right=min(a+stride-.037,r)
            if right-left>.02:
                mat='WhiteBrick' if (j+2*i)%3 else 'Ivory'
                w.box(mat,left,right,d-.122,d+.017,b,b+.091)
    for x in (l,r):
        w.box('WhiteBrick',x-.041,x+.041,d-.143,d+.027,z+.03,z+.694)
    w.box('Concrete',l-.038,r+.038,d-.154,d+.038,z+.695,z+.744)
    for j in range(4):
        x=l+(r-l)*j/3
        w.box('Obsidian',x-.016,x+.016,d-.07,d-.031,z+.732,z+1.147)
    for t in (.886,1.106):
        w.box('Obsidian',l-.047,r+.047,d-.082,d-.021,z+t,z+t+.042)


def downpipe(w,x,h):
    bottom=grade(w,x,.193)
    w.box('WhiteBrick',x-.057,x+.057,.087,.206,bottom-.028,h-.101)
    w.box('PearlWhite',x-.044,x+.044,.19,.223,bottom,h-.105)
    for i in range(7):
        z=.227+i*(h-.65)/6
        w.box('Alu',x-.078,x+.078,.053,.234,z,z+.038)


def parkview(walls,h,component):
    w=walls['lobby']
    # Work around the original plaque and the three brass entrance jambs.
    w.skirt('Shade',0,w.w,4.432,.024)
    for l,r in ((.004,.457),(3.627,4.125),(w.w-.198,w.w-.003)):
        pier(w,l,r,4.46,'Concrete')
    w.box('Graphite',.443,3.659,.054,.354,3.852,4.433)
    w.box('Stone',.459,3.632,.041,.152,3.558,3.849)
    lobby(w)
    x=3.875
    z=grade(w,x,.184)+1.561
    w.box('Navy',x-.181,x+.181,.169,.209,z-.136,z+.136)
    lettering_on(w,component,'80',x,z,.211,.28,.181,'Frame')
    brick(w,0,3.671,4.421,h-.061)
    brick(w,3.671,w.w,4.421,h-.061,'brown')
    for i in range(3):
        z=5.216+i*4.193
        sash(w,.453,3.338,z+.102,z+2.847,blind=1)
        sash(w,4.245,6.163,z+.891,z+2.318)
        three_rails(w,.394,3.408,z+.14,.341)
        three_rails(w,4.19,6.208,z+.914,.316)
    brick_screen(w,.151,3.528,13.475,.624)
    downpipe(w,.116,h)
    # Preserve the surveyed changes of depth on both sides of the stair.
    inset=walls['inset']
    inset.skirt('Stone',0,inset.w,4.436,.023)
    brick(inset,0,inset.w,4.428,h-.064,'brown')
    for z in (5.534,8.517,11.504,14.494):
        sash(inset,.288,inset.w-.263,z,z+.866,(0,.631,1))
    for label in ('jamb1','jamb2','jamb3','short'):
        j=walls[label]
        j.skirt('Stone',.002,j.w-.002,4.435,.024)
        brick(j,0,j.w,4.428,h-.066,'brown' if label!='jamb3' else 'cream')
    s=walls['shop']
    s.skirt('Obsidian',0,s.w,4.619,.029)
    entry(s,[.16,1.482,2.793,s.w-.162],4.238,frame='Obsidian',transom=3.319)
    brick(s,0,s.w,4.448,h-.066)
    # The retained sign and TIGER VAPE letters occupy 4.64–5.61 m.
    for a,b in ((.131,.177),(s.w-.177,s.w-.131)):
        s.box('Graphite',a,b,.176,.632,4.607,5.643)
    s.box('Stone',.129,s.w-.129,.294,.649,4.573,4.637)
    for i,z in enumerate((5.91,9.425,13.722)):
        if i==1:
            sash(s,.377,3.895,z+.133,z+2.849,(0,.32,.68,1),blind=1)
            three_rails(s,.312,3.945,z+.192,.365)
        else:
            sash(s,1.121,3.018,z+.641,z+2.161)
            three_rails(s,1.056,3.074,z+.661,.316)
    brick_screen(s,.371,3.916,13.491,.629)
    downpipe(s,s.w-.223,h)


def glass_blocks(w):
    """Square cast-glass units and mortar beside the clear part of the light."""
    w.box('Alu',.765,2.126,.074,.141,14.61,16.145)
    for j in range(8):
        for i in range(7):
            x=.778+.191*i
            z=14.621+.19*j
            w.box('Blind',x,x+.18,.134,.169,z,z+.18)
            w.panel('Pane2' if (i+j)%3 else 'Pane1',
                    x+.009,x+.171,z+.009,z+.171,.176,w.glass)
            w.panel('Alu',x+.018,x+.156,z+.153,z+.161,.181)
            w.panel('Alu',x+.017,x+.025,z+.017,z+.154,.181)


def moyeora(walls,w,h,component):
    # The two front runs are collinear to within 0.3 mm at vertex 20.
    # Keep both in the municipal mesh, and span only the cladding joints.
    assert abs(w.w-11.369)<.002
    w.skirt('Shade',0,w.w,4.544,.024)
    for a,b in ((.028,.651),(w.w-.666,w.w-.017)):
        pier(w,a,b,4.673,'WhiteBrick')
        for j in range(7):
            z=.441+j*.633
            w.panel('Concrete',a+.016,b-.016,z,z+.012,.179)
    x=.344
    z=grade(w,x,.207)+1.572
    w.box('Obsidian',x-.259,x+.259,.161,.208,z-.143,z+.143)
    lettering_on(w,component,'78-7',x,z,.209,.449,.182,'Yellow')
    # The glazing and parking recess share the dark underside. Keep the
    # recess non-traversable and omit movable vehicles.
    entry(w,[.694,2.006,3.326,4.648,5.971,7.285],3.834,frame='Obsidian',transom=2.941)
    w.box('Obsidian',.617,w.w-.61,.043,.551,3.851,4.539)
    for j in range(81):
        a=.71+j*.123
        w.box('Obsidian' if j%4 else 'Stone',a,a+.068,.081,.539,3.787,3.854)
    # Mailboxes at the left of the undercroft. No names or unit numbers.
    w.box('Graphite',.772,1.758,.097,.241,.649,1.604)
    for i in range(2):
        for j in range(3):
            a=.796+i*.472
            b=.672+j*.306
            w.box('Alu',a,a+.452,.239,.257,b,b+.29)
            w.box('Steel',a+.049,a+.399,.253,.267,b+.184,b+.217)
            w.box('Obsidian',a+.376,a+.403,.254,.269,b+.062,b+.089)
    w.box('WhiteBrick',0,w.w,.035,.283,4.528,4.746)
    brick(w,0,w.w,4.745,h-.077,'long')
    for z in (5.152,9.37):
        sash(w,.569,1.342,z+.261,z+3.085,(0,1))
        sash(w,1.887,5.132,z+.094,z+3.181,(0,1))
        sash(w,5.683,6.376,z+.181,z+3.147,(0,1))
        sash(w,7.332,10.137,z+.374,z+3.089,blind=1)
        for a,b in ((.572,1.339),(5.688,6.373)):
            w.box('Obsidian',a,b,.104,.169,z+1.034,z+1.088)
            w.box('Alu',b-.128,b-.043,.142,.172,z+1.168,z+1.191)
        glass_guard(w,1.798,5.245,z+.034,.384)
        glass_guard(w,7.254,10.216,z+.326,.366)
    sash(w,.757,5.218,14.605,16.147,(0,.313,.658,1))
    glass_blocks(w)
    sash(w,6.127,10.572,14.605,16.147,(0,.331,.669,1))
    # Only one slit was resolved through the narrow gap to the neighbour.
    s=walls['side']
    brick(s,.006,2.562,4.711,h-.244,'long')
    sash(s,.346,2.243,7.323,7.986,(0,.53,1))


def build(obj,component,h,batches):
    key=obj.name
    assert key in KEYS and obj['floors']==4
    assert abs(h-(18.75 if key==PARK else 20.65))<.001
    surface=Pavement(obj)
    edges=PARK_EDGES if key==PARK else MOY_EDGES
    walls={name:Wall(obj,component,surface,edge)for name,edge in edges.items()}
    clear(key,walls,batches)
    if key==PARK:
        assert abs(walls['lobby'].w-6.747)<.002 and abs(walls['shop'].w-4.288)<.002
        parkview(walls,h,component)
    else:
        front=Wall(obj,component,surface,(MOY_EDGES['end'][0],MOY_EDGES['main'][1]))
        moyeora(walls,front,h,component)
    obj['street_walls']=len(walls)
    obj['front_grade_estimate']=True
