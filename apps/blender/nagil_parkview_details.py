"""Street façades of 80 and 78-7 Gwacheon-daero 6na-gil, local ENU metres.

Only the observed edges are refitted. The original setbacks, registered
heights, roof surfaces, old lettering and the two sign bases stay in place.
"""
from math import ceil, cos, pi, sin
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
    'west': ((180.731,-78.981),(175.824,-88.207)),
    'east': ((192.828,-87.83),(194.517,-84.654)),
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
                              if 0<x<2.56 and .012<d<.31 and 4.71<pts[i][2]<20.56})
            elif key==PARK and edge=='east':
                # Only the upper balconies are visible along the narrow gap.
                masks.append({i for i,(x,d) in enumerate(xy)
                              if -.013<x<wall.w+.013 and .01<d<.55 and 4.51<pts[i][2]})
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


def brick(w,l,r,base,top,tone='cream',offset=0.):
    # Partial stretchers alternate at the actual survey breaks. Shallow
    # projections let the mortar catch daylight at the end of the course.
    rng=Random(round(w.x*1000+w.y*10+l*100))
    step,pitch,palette={
        'cream':(.328,.094,('Ivory','WhiteBrick','Ivory','Paving','Ivory')),
        'brown':(.262,.092,('Clay','Earth','Brick','Clay','Bark','Clay')),
        'long':(.468,.085,('Ivory','Ivory','PearlWhite','WhiteBrick','Ivory')),
        'tan':(.286,.094,('Sand','Ivory','Sand','Sand','Paving')),
    }[tone]
    w.panel('Concrete' if tone!='brown' else 'DarkBrick',l,r,base,top,.028+offset)
    for j in range(ceil((top-base)/pitch)):
        b=base+j*pitch+.004
        t=min(top-.004,b+pitch-.008)
        if t-b<.01:continue
        for i in range(ceil((r-l)/step)+1):
            x=l+step*(i-(j%2)*.5)
            a,c=max(l,x+.004),min(r,x+step-.004)
            if c-a<.016:continue
            w.panel(rng.choice(palette),a,c,b,t,offset+rng.uniform(.04,.047))


def lower_light(w,l,r,b,split=False):
    # The glass meets the reveal without a projecting metal balcony.
    top=b+.741
    w.panel('Pane1',l+.029,r-.029,b+.05,top,.095,w.glass)
    w.box('Steel',l,r,.083,.158,top-.031,top+.028)
    w.box('Alu',l,r,.148,.162,top-.028,top-.017)
    if split:
        x=(l+r)/2
        w.box('Graphite',x-.021,x+.021,.091,.147,b+.035,top-.029)


def pipe(w,x,b,t,mat):
    # Round drain, socket at the top, bands and short wall brackets.
    def tube(a,c,r,colour):
        pts=[w.p(x+r*cos(j*pi/7),.159+r*sin(j*pi/7),z)
             for z in (a,c) for j in range(14)]
        w.trim(colour,pts,[(i,14+i,14+(i+1)%14,(i+1)%14)for i in range(14)])
    tube(b,t,.051,mat)
    tube(t-.123,t+.02,.062,mat)
    for j in range(7):
        z=b+.164+(t-b-.521)*j/6
        tube(z,z+.034,.059,'Alu')
        w.box('Steel',x-.019,x+.019,.027,.153,z,z+.026)


def head(w,l,r,z):
    # Header course above the framed window, set forward of the field.
    n=round((r-l)/.094)
    for j in range(n):
        a=l+j*(r-l)/n
        w.panel('Ivory' if j%5 else 'WhiteBrick',a+.004,a+(r-l)/n-.004,
                z+.052,z+.196,.051)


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
    # The metal fascia ends over a brick lintel. Stay behind the saved
    # lettering and above the existing paired door frame (z = 3.244).
    w.box('Stone',w.w-2.704,w.w-.052,.063,.416,3.245,4.317)
    brick(w,w.w-2.704,w.w-.052,3.251,4.313,'tan',.391)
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


def parkview(walls,h,component):
    w=walls['lobby']
    # The fixed plaque and brass jambs must stay in their original groups.
    w.skirt('Shade',0,w.w,4.432,.024)
    for l,r in ((.004,.457),(3.627,4.125),(w.w-.198,w.w-.003)):
        pier(w,l,r,4.46,'Concrete')
        for j in range(6):
            w.panel('Steel',l+.019,r-.019,.57+j*.638,.578+j*.638,.175,w.trim)
    w.box('Graphite',.443,3.659,.054,.354,3.852,4.433)
    w.box('Stone',.459,3.632,.041,.152,3.558,3.849)
    lobby(w)
    x=3.875
    z=grade(w,x,.184)+1.561
    w.box('Navy',x-.162,x+.162,.169,.209,z-.128,z+.128)
    lettering_on(w,component,'80',x,z,.211,.231,.141,'Frame')
    w.box('Graphite',x-.133,x+.133,.175,.209,z-.575,z-.219)
    w.box('Obsidian',x-.104,x+.104,.208,.218,z-.536,z-.252)
    for k in range(3):
        w.box('Alu',x-.066,x+.055,.216,.224,z-.51+k*.031,z-.505+k*.031)
    brick(w,0,w.w,4.421,h-.061)
    for i,z in enumerate((5.324,9.477,13.637)):
        a,b=(.807,2.193) if i==1 else (.711,2.972)
        sash(w,a,b,z+.428,z+2.273)
        sash(w,4.261,5.608,z+.428,z+2.273)
        three_rails(w,a-.06,b+.061,z+.444,.31)
        three_rails(w,4.212,5.661,z+.444,.307)
        head(w,a-.044,b+.047,z+2.273)
        head(w,4.216,5.654,z+2.273)
    # Both pale drains are on the wide left bay in the frontal view.
    for x in (.492,w.w-.319):
        pipe(w,x,4.245,h-.225,'WhiteBrick')
        w.box('Obsidian',x-.046,x+.046,.115,.601,h-.281,h-.196)
    folded_cap(w,h,.619)
    inset=walls['inset']
    inset.skirt('Stone',0,inset.w,4.436,.023)
    brick(inset,0,inset.w,4.428,h-.064,'tan')
    for z in (5.441,8.629,11.894,15.095):
        sash(inset,.159,inset.w-.142,z,z+1.123,(0,.466,1))
    folded_cap(inset,h,.327)
    for label in ('jamb1','jamb2','jamb3','short'):
        j=walls[label]
        if label!='short':
            j.skirt('Stone',.002,j.w-.002,4.435,.024)
        brick(j,0,j.w,4.428,h-.066,'tan' if label in ('jamb1','jamb2') else 'cream')
    s=walls['shop']
    s.skirt('Obsidian',0,s.w,4.619,.029)
    entry(s,[.16,1.482,2.793,s.w-.162],4.238,frame='Obsidian',transom=2.491)
    brick(s,0,s.w,4.448,h-.066)
    # The retained sign and TIGER VAPE letters occupy 4.64–5.61 m.
    for a,b in ((.131,.177),(s.w-.177,s.w-.131)):
        s.box('Graphite',a,b,.176,.632,4.607,5.643)
    s.box('Stone',.129,s.w-.129,.294,.649,4.573,4.637)
    for i,z in enumerate((5.91,9.425,13.722)):
        if i==1:
            sash(s,.377,2.935,z+.413,z+2.422,(0,.32,.68,1))
            three_rails(s,.312,2.991,z+.462,.365)
        else:
            sash(s,.415,1.988,z+.641,z+2.161)
            three_rails(s,.352,2.044,z+.661,.316)
    folded_cap(s,h,.346)
    # Low rail within the existing high roof, not a new accessible level.
    for i in range(27):
        x=.091+i*(s.w-.182)/26
        s.box('Graphite',x-.012,x+.012,.183,.216,h-.619,h-.172)
    s.box('Obsidian',.062,s.w-.062,.167,.234,h-.634,h-.598)
    north_end(walls['short'],component)
    east=walls['east']
    brick(east,.001,east.w-.001,4.521,h-.103)
    for z in (5.322,9.433,13.579):
        brick_screen(east,east.w-1.89,east.w-.067,z,.394)
    west_front(walls['west'],h,component)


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
    for a,b in ((1.611,2.221),(w.w-1.099,w.w-.512)):
        pier(w,a,b,4.673,'WhiteBrick')
        for j in range(7):
            z=.441+j*.633
            w.panel('Concrete',a+.016,b-.016,z,z+.012,.179)
    x=1.912
    z=grade(w,x,.207)+1.572
    w.box('Brass',x-.212,x+.212,.163,.201,z-.177,z+.177)
    w.panel('Yellow',x-.202,x+.202,z-.166,z+.166,.206,w.trim)
    lettering_on(w,component,'78-7',x,z,.207,.296,.125,'Obsidian')
    w.box('Brass',x-.195,x+.195,.166,.193,z-1.228,z-.852)
    w.box('Obsidian',w.w-.973,w.w-.627,.158,.199,.654,.824)
    # The glazing and parking recess share the dark underside. Keep the
    # recess non-traversable and omit movable vehicles.
    entry(w,[2.254,3.616,4.735,5.869,7.097,8.417,9.534,10.221],
          3.834,frame='Obsidian',transom=2.682)
    w.skirt('Sand',.337,1.587,3.835,.057)
    brick(w,.338,1.586,.017,3.828,'long',.039)
    w.box('Obsidian',.617,w.w-.61,.043,.551,3.851,4.539)
    for j in range(81):
        a=.71+j*.123
        w.box('Obsidian' if j%4 else 'Stone',a,a+.068,.081,.539,3.787,3.854)
    # Recessed soffit lights below the dark slats.
    for x in (2.452,7.129):
        for m,r,z in (('Graphite',.134,3.78),('Light',.107,3.773)):
            w.trim(m,[w.p(x+r*cos(j*pi/12),.313+r*sin(j*pi/12),z)
                      for j in range(24)],[(0,j,j+1) for j in range(1,23)])
    # Mailboxes at the left of the undercroft. No names or unit numbers.
    w.box('Earth',.513,1.499,.097,.241,.649,1.604)
    for i in range(2):
        for j in range(3):
            a=.537+i*.472
            b=.672+j*.306
            w.box('Alu',a,a+.452,.239,.257,b,b+.29)
            w.box('Steel',a+.049,a+.399,.253,.267,b+.184,b+.217)
            w.box('Obsidian',a+.376,a+.403,.254,.269,b+.062,b+.089)
    w.box('WhiteBrick',0,w.w,.035,.283,4.528,4.746)
    brick(w,0,w.w,4.745,h-.077,'long')
    # Match three narrow vent leaves and a broad fixed light to the
    # two stacked rows. Lower glazing has only a thin line at its top.
    for z in (6.517,10.345):
        sash(w,1.614,2.291,z,z+2.168,(0,1))
        sash(w,3.398,6.036,z,z+2.168,(0,.277,1))
        sash(w,6.731,7.229,z,z+2.168,(0,1))
        sash(w,8.513,10.165,z+.094,z+2.161,(0,1))
        for a,b in ((1.614,2.291),(3.398,4.129),(6.731,7.229)):
            lower_light(w,a,b,z)
            w.box('Alu',b-.128,b-.043,.142,.172,z+.842,z+.866)
        lower_light(w,8.513,10.165,z+.094,True)
        # Pale folds behind the largest clear pane, with solid dark reveals.
        for j in range(22):
            a=4.186+j*.081
            w.panel('Pane2' if j%3 else 'Blind',a,a+.063,z+.062,z+2.037,.091,w.glass)
    sash(w,.757,5.218,14.605,16.147,(0,.313,.658,1))
    glass_blocks(w)
    sash(w,6.127,10.572,14.605,16.147,(0,.217,.783,1))
    for a,b in ((6.127,7.092),(9.607,10.572)):
        lower_light(w,a,b,14.605)
    # Two short windows on the southwest return, separated by a storey.
    s=walls['side']
    brick(s,.006,2.562,4.711,h-.244,'long')
    for base in (7.323,11.151):
        sash(s,.587,2.243,base,base+.598,(0,1))
    pipe(s,.384,4.613,h-.576,'Zinc')
    s.box('Graphite',.313,.461,.026,.206,h-.663,h-.495)
    s.box('Graphite',.284,.453,.038,.174,4.451,4.733)
    # Glazed upper strip seen above the west corner. An applied finish
    # only. The existing parapet, roof and equipment remain independent.
    for wall,l,r in ((w,w.w-4.335,w.w-.124),(s,.046,2.471)):
        n=round((r-l)/.186)
        wall.box('Alu',l,r,.048,.122,h-.913,h-.331)
        for j in range(n):
            x=l+(r-l)*j/n
            for k in range(3):
                bottom=h-.902+k*.185
                wall.panel('Pane2' if (j+k)%3 else 'Blind',x+.007,
                           x+(r-l)/n-.007,bottom,bottom+.173,.132,wall.glass)
        wall.box('Zinc',l-.021,r+.021,.042,.198,h-.948,h-.914)
    w.box('Graphite',.002,w.w-.002,.031,.336,4.489,4.554)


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


def grille(w,l,r,b,depth):
    # Projecting black steel balconies on the west, not the three
    # horizontal rails on the shorter lights.
    n=ceil((r-l)/.122)
    for j in range(n+1):
        x=l+j*(r-l)/n
        radius=.018 if j in (0,n) else .009
        w.box('Obsidian',x-radius,x+radius,depth-.014,depth+.014,b,b+1.153)
    for z in (b+.027,b+.162,b+1.136):
        w.box('Obsidian',l-.021,r+.021,depth-.022,depth+.022,z,z+.039)
        for x in (l,r):
            w.box('Graphite',x-.019,x+.019,.061,depth+.024,z,z+.039)
    for x in (l,r):
        for j in range(4):
            d=.125+j*.087
            w.box('Obsidian',x-.009,x+.009,d,d+.018,b+.042,b+1.146)


def west_awning(w,component):
    # Thin sloping shell with a vertical valance at its outer edge.
    # The front rail stays inside the parcel, clear of the walk surface.
    l,r=3.652,9.711
    pts=[w.p(x,d,z) for x,d in ((l,.231),(l,.976),(r,.976),(r,.231))
         for z in ((4.477,4.516) if d<.5 else (3.769,3.808))]
    w.trim('Yellow',pts,[(1,3,5,7),(0,6,4,2),(0,2,3,1),(2,4,5,3),(4,6,7,5),(6,0,1,7)])
    w.box('Yellow',l,r,.948,.986,3.557,3.792)
    w.box('Obsidian',l-.046,r+.046,.105,.286,4.431,4.558)
    w.box('Ochre',l,r,.916,.955,3.773,3.807)
    for x in (l+.583,r-.785):
        lettering_on(w,component,'bhc',x,3.652,.989,.32,.124,'Earth')
    for x in (l+.186,r-.186):
        w.box('Graphite',x-.034,x+.034,.102,.214,3.792,4.496)
        w.box('Steel',x-.023,x+.023,.192,.964,3.744,3.782)


def west_front(w,h,component):
    # 20 → 16 → 15 is collinear. The 2026-06 street view at 1211807958
    # separates the two signs, their upper windows and the shop entrances.
    assert abs(w.w-10.45)<.004
    w.skirt('Shade',.002,w.w-.002,4.612,.024)
    for l,r in ((.006,.404),(3.201,3.674),(9.696,w.w-.006)):
        pier(w,l,r,4.599,'Ivory')
        brick(w,l+.015,r-.015,.05,4.58,'cream',.146)
    entry(w,[.431,1.427,3.172],4.549,door=0,frame='Obsidian',transom=2.349)
    w.panel('Obsidian',.452,3.148,2.397,4.518,.161,w.trim)
    w.box('Steel',1.319,1.349,.146,.176,2.394,4.522)
    entry(w,[3.698,4.681,5.371,6.065,6.761,7.458,8.161,8.865,9.668],
          4.432,door=0,frame='Obsidian',transom=2.648)
    for j in range(1,8):
        x=4.681+(j-1)*.698
        for z in (.275,2.207):
            w.box('Steel',x-.025,x+.025,.139,.167,z,z+.098)
    for x in (.266,3.422,10.084):
        w.box('Stone',x-.075,x+.075,.176,.258,2.735,2.834)
        w.box('Frame',x-.057,x+.057,.194,.244,2.652,2.736)
    brick(w,.001,w.w-.001,4.599,h-.079)
    w.box('Obsidian',.483,3.113,.072,.213,5.026,5.283)
    lettering_on(w,component,'과천전자담배',1.939,5.179,.243,2.109,.374,'Crimson')
    w.box('Graphite',3.645,9.693,.073,.219,4.989,5.231)
    lettering_on(w,component,'bhc',5.309,5.182,.246,1.026,.518,'Yellow')
    lettering_on(w,component,'CHICKEN',7.017,5.163,.245,2.224,.363,'Frame')
    west_awning(w,component)
    # Narrow middle light at left. The wider lights at right alternate in
    # offset and have deep vertical rails in front of their three leaves.
    for j,z in enumerate((5.846,9.523,13.194)):
        a,b=((1.267,2.529) if j==1 else (.807,2.699))
        sash(w,a,b,z+.283,z+2.071)
        three_rails(w,a-.022,b+.022,z+.296,.291)
        l,r=((5.193,8.489) if j==1 else (3.661,6.523))
        sash(w,l,r,z+.016,z+2.308,(0,.219,.751,1))
        grille(w,l-.167,r+.166,z+.064,.474)
        head(w,l-.059,r+.059,z+2.313)
    sash(w,4.025,5.981,16.514,17.993)
    pipe(w,.357,grade(w,.357,.165)+.071,h-.163,'WhiteBrick')
    w.box('Graphite',.003,w.w-.003,.061,.321,h-.179,h-.028)


def projecting_disc(w,component):
    # The round projecting panel can be seen head-on from the north.
    x,z=.558,5.862
    w.box('Graphite',x-.026,x+.027,.023,.744,z+.341,z+.388)
    w.box('Obsidian',x-.044,x+.043,.612,.721,z+.227,z+.367)
    r=.361
    pts=[w.p(x+r*cos(i*pi/18),d,z+r*sin(i*pi/18))
         for d in (.648,.754) for i in range(36)]
    w.trim('Obsidian',pts,[(i,(i+1)%36,36+(i+1)%36,36+i)for i in range(36)]
           +[(0,i+1,i) for i in range(1,35)]+[(36,36+i,37+i) for i in range(1,35)])
    lettering_on(w,component,'bhc',x,z+.056,.757,.38,.17,'Yellow')
    lettering_on(w,component,'CHICKEN',x,z-.102,.757,.432,.078,'Frame')


def north_end(w,component):
    w.skirt('Ivory',.005,w.w-.005,4.44,.087)
    brick(w,.005,w.w-.005,.03,4.44,'cream',.065)
    w.box('Stone',.022,.145,.117,.196,.087,4.459)
    w.box('Crimson',.273,.993,.136,.261,1.014,3.932)
    for j,ch in enumerate('전자담배'):
        lettering_on(w,component,ch,.633,3.174-j*.529,.266,.498,.462,'Yellow')
    for base in (5.323,9.442,13.585):
        sash(w,.258,1.24,base+.171,base+2.437,(0,1))
        brick_screen(w,.079,1.409,base,.552)
    projecting_disc(w,component)


def folded_cap(w,h,depth):
    # The dark folded lip remains below the existing parapet.
    w.box('Frame',.003,w.w-.003,.038,depth,h-.218,h-.081)
    w.box('Obsidian',.001,w.w-.001,depth-.041,depth+.032,h-.174,h-.012)
    w.box('Graphite',.001,w.w-.001,depth-.093,depth+.039,h-.037,h-.006)
