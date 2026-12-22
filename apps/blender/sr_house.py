"""Two observed street elevations on the existing municipal building shells.

The recessed parking and shop fronts are surface studies. The circulation
network does not enter the building. Do not cut the flat survey roof to
extrapolate the small gable from one perspective.
"""
from math import ceil,cos,sin,pi
from frontage_grade import Pavement
from gail_fronts import Wall
from lane7d import storefront,grade
from two_lanes import remove,window,lettering_on

SR,MA=KEYS=('B_12171','B_13273')
EDGES={SR:((18.229,-185.889),(6.029,-179.338)),
       MA:((-104.135,400.417),(-100.412,410.742))}
HEIGHT={SR:15.019,MA:17.72}


def post(w,l,r,t,mat):
    w.skirt(mat,l,r,t,.172)
    for x in (l+.004,r-.004):
        w.box(mat,x-.007,x+.007,.029,.178,grade(w,x,.173)-.046,t)
    for i in range(1,ceil(t/.589)):
        y=.589*i
        if y<t-.025:w.panel('Concrete',l,r,y,y+.009,.178)
    w.skirt('Stone',l,r,.061,.182)


def screen(w,l,r,b,t,tint):
    # Laminated glass guard and end clamps on the upper balcony.
    n=max(1,ceil((r-l)/1.35))
    for j in range(n):
        x=l+j*(r-l)/n
        a=x+.009
        c=x+(r-l)/n-.009
        w.panel(tint,a,c,b+.036,t,.307,w.glass)
        for p in (a+.097,c-.097):
            w.box('Alu',p-.026,p+.026,.213,.339,b-.008,b+.146)
    w.box('Graphite',l,r,.275,.333,t-.022,t+.027)
    w.box('Steel',l,r,.072,.326,b-.048,b+.036)


def stamp(w,component):
    """Tilted red seal at the left edge, distinct from the green emblem."""
    from fieldwork import lettering
    x,z=3.198,3.496
    c,s=cos(.34),sin(.34)

    def point(u,d,v):
        return w.p(x+c*u-s*v,d,z+s*u+c*v)

    def letters(material,pts,faces):
        back=min(d for _,d,_ in pts)
        component('Sign')(material,[point(u,.593+d-back,v) for u,d,v in pts],faces)

    lettering(letters,lambda u,y,v:(u,-y,v),'名品','Crimson',0,0,0,.591,.28)
    for a,b,l,r in ((-.35,.35,-.202,-.187),(-.35,.35,.187,.202),
                    (-.35,-.335,-.187,.187),(.335,.35,-.187,.187)):
        w.trim('Crimson',[point(u,.595,v) for u,v in ((a,l),(b,l),(b,r),(a,r))])


def clover(w):
    """Four small bilobed leaves above the right end of the nameplate."""
    x,z=10.419,3.516
    for i in range(4):
        angle=i*pi/2+.785
        shape=[]
        for j in range(28):
            t=2*pi*j/28
            u=.073*sin(t)**3
            v=.112+.0053*(13*cos(t)-5*cos(2*t)-2*cos(3*t)-cos(4*t))
            shape.append(w.p(x+u*cos(angle)+v*sin(angle),.596,z-u*sin(angle)+v*cos(angle)))
        centre=w.p(x+.105*sin(angle),.596,z+.105*cos(angle))
        w.trim('Green',[centre]+shape,[(0,1+(j+1)%28,j+1) for j in range(28)])
    w.trim('Green',[w.p(x+u,.598,z+v) for u,v in
            ((.052,-.213),(.076,-.212),(.005,.018),(-.009,.014))])


def buffet(w,component):
    # The text is rebuilt as geometry, never pasted from the photograph.
    # The previous white beam projects .56 m. Seat the sign just beyond it.
    w.box('Steel',2.604,11.143,.536,.564,2.799,3.887)
    w.box('PearlWhite',2.64,11.107,.562,.587,2.839,3.854)
    for x in (2.69,11.05):
        for z in (2.89,3.79):w.box('Alu',x-.014,x+.014,.579,.6,z-.014,z+.014)
    stamp(w,component)
    lettering_on(w,component,'보정골',4.774,3.493,.591,2.337,.514,'Obsidian')
    middle=3.484
    radius=.309
    w.panel('Blue',6.462,9.772,middle-radius,middle+radius,.599)
    for side,x in ((1,9.772),(-1,6.462)):
        angles=[i*pi/18-side*pi/2 for i in range(19)]
        w.trim('Blue',[w.p(x+radius*cos(a),.599,middle+radius*sin(a)) for a in angles],
               [(0,i,i+1) for i in range(1,18)])
    lettering_on(w,component,'한식뷔페',8.117,middle,.602,3.351,.466,'Frame')
    clover(w)
    lettering_on(w,component,'특선메뉴 매일변경',4.396,3.006,.591,2.532,.201,'Obsidian')
    lettering_on(w,component,'직접담은 김치와 30여 가지 음식',8.113,3.006,.591,4.443,.201,'Obsidian')
    for x in (2.985,5.768):
        w.box('Graphite',x-.026,x+.026,.587,.597,2.978,3.03)


def sr_front(w,component,h):
    w.skirt('Shade',0,w.w,3.97,.024)
    for l,r in ((.008,.397),(2.462,2.822),(10.922,11.305),(w.w-.371,w.w-.01)):
        post(w,l,r,3.999,'PearlWhite')
    for l,r in ((.403,2.456),(11.311,w.w-.377)):
        w.panel('Obsidian',l,r,2.964,3.94,.078)
        w.box('Graphite',l,r,.08,.238,3.142,3.271)
    storefront(w,2.848,10.898,2.835,6,0,'Obsidian')
    # Red horizontal film is visible on the lower shop glazing.
    for j in range(6):
        x=2.848+j*(10.898-2.848)/6
        w.panel('Crimson',x+.045,x+1.296,.561,.83,.132)
    buffet(w,component)
    # Separate white tile fields with stagger-free narrow horizontal joints.
    w.panel('Concrete',0,w.w,3.941,h-.02,.022)
    rows=round((h-3.941)/.608)
    for i in range(rows):
        b=3.941+(h-3.941)*i/rows+.004
        t=3.941+(h-3.941)*(i+1)/rows-.013
        for j in range(12):
            x=w.w*j/12
            w.panel('PearlWhite' if (i+j*3)%13 else 'Frame',x+.006,x+w.w/12-.006,b,t,.041)
    for z in (4.051,7.263):
        window(w,.058,3.743,z+.37,z+2.624,(0,.29,.736,1),vent=0)
        window(w,4.988,6.011,z+1.04,z+2.294,(0,.564,1))
        window(w,7.668,8.745,z+1.041,z+2.295,(0,.536,1))
        window(w,10.01,w.w-.061,z+.376,z+2.624,(0,.249,.71,1),vent=2)
        for x in (.039,w.w-.039):
            w.box('Graphite',x-.033,x+.033,.028,.221,z+.338,z+2.699)
    window(w,1.262,3.826,11.045,12.973,(0,.64,1))
    window(w,5.084,6.105,11.565,12.988,(0,1))
    window(w,9.162,w.w-.068,10.784,13.123,(0,.27,.71,1),vent=2)
    screen(w,8.791,w.w-.018,10.666,11.614,'Pane2')
    # Read the attic strip and two rake edges as a facing, without moving
    # the registered highest point or introducing an inferred roof mass.
    window(w,8.915,12.34,13.711,14.189,(0,.5,1))
    for l,r,a,c in ((6.449,10.749,13.226,h-.041),(10.749,w.w,h-.041,13.568)):
        w.slope('Graphite',l,r,.068,.168,a,c,.122)
    w.box('Alu',.01,6.213,.06,.128,h-.083,h-.011)


def ma_front(w,component,h):
    w.skirt('Shade',0,w.w,3.967,.021)
    for l,r in ((.047,.604),(w.w-.573,w.w-.043)):
        post(w,l,r,3.922,'Frame')
    storefront(w,1.061,w.w-1.033,3.482,4,None,'Obsidian')
    for l,r in ((.613,1.036),(w.w-1.009,w.w-.581)):
        w.skirt('Stone',l,r,3.493,.076)
        w.box('Graphite',l,r,.078,.105,3.066,3.286)
    w.box('Graphite',.572,w.w-.526,.091,.636,3.456,3.621)
    w.box('Obsidian',.578,w.w-.522,.635,.664,3.462,3.676)
    for x in (1.441,3.607,5.51,7.444,9.527):
        w.box('Light',x-.065,x+.065,.406,.513,3.438,3.459)
    x=w.w-.317
    w.box('Navy',x-.188,x+.188,.176,.204,1.118,1.421)
    lettering_on(w,component,'19',x,1.259,.204,.27,.167,'Frame')
    # Deep silver-grey joints distinguish the dark running bond.
    w.panel('Stone',0,w.w,3.889,h-.03,.024)
    rows=round((h-3.921)/.101)
    for i in range(rows):
        z=3.913+(h-3.945)*i/rows
        w.panel('Graphite' if i%7 else 'Shade',0,w.w,z,z+.09,.038)
        for j in range(1,21):
            x=(j-.46*(i%2))*w.w/21
            w.panel('Stone',x-.004,x+.004,z,z+.09,.041)
    for j in range(3):
        z=4.052+j*3.803
        window(w,.957,3.353,z+.807,z+2.649,(0,.61,1),vent=1)
        window(w,4.538,5.735,z+.392,z+3.064,(0,1))
        window(w,6.264,6.847,z+1.894,z+2.519,(0,1))
        window(w,7.777,10.055,z+.816,z+2.657,(0,.344,1),vent=0)
    w.box('Graphite',0,w.w,.033,.16,h-.098,h-.012)


def build(obj,component,h,batches):
    key=obj.name
    assert key in KEYS and obj['floors']==4 and abs(h-HEIGHT[key])<.001
    w=Wall(obj,component,Pavement(obj),EDGES[key])
    assert abs(w.w-(13.848 if key==SR else 10.976))<.002
    remove(key,[w],batches)
    if key==SR:sr_front(w,component,h)
    else:ma_front(w,component,h)
    obj['profile']='sr_white_tile' if key==SR else 'lane7ma_dark_brick'
    obj['front_grade_estimate']=True
    obj['street_walls']=1
