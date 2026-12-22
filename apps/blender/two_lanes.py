"""Two retail fronts on 7da-gil and 7ma-gil, ENU metres in the city frame.

Keep both original masses, roof finishes, side windows and foundations.
Use the actual setback of the short shop wing at No.12, not an extension
of the main frontage. All supports and sills read the shared ground TIN.
"""
from math import ceil, cos, pi, sin
from random import Random

from frontage_grade import Pavement
from gail_fronts import Wall
from lane7d import grade,storefront

DA,MA='B_12371','B_14093'
EDGES={DA:((-235.032,351.088),(-222.943,348.059)),
       MA:((-107.448,348.415),(-110.851,339.005))}
WING=((-222.632,349.299),(-219.379,348.484))


def remove(key,walls,batches):
    for label,(pts,faces) in list(batches.items()):
        if label[0]!=key or label[1] not in ('Facade','Trim','Glazing'):continue
        if label[1:] == ('Trim','Frame'):continue  # original parapet
        masks=[]
        for wall in walls:
            local=[wall.local(x,y) for x,y,z in pts]
            masks.append({i for i,(x,d) in enumerate(local)
                          if -.171<=x<=wall.w+.171 and .012<d<.65})
        keep=[f for f in faces if not any(all(i in mask for i in f) for mask in masks)]
        if not keep:
            del batches[label]
        elif len(keep)<len(faces):
            ids=sorted({i for f in keep for i in f})
            remap={old:i for i,old in enumerate(ids)}
            batches[label]=([pts[i] for i in ids],[tuple(remap[i] for i in f) for f in keep])


def brick(w,l,r,b,t):
    # Alternating half-brick bond with recessed joints in the existing
    # white brick material palette. The geometry sits behind the reveals.
    w.panel('Concrete',l,r,b,t,.024)
    rng=Random(round(l*100+r*10+b))
    pitch=.304
    for j in range(ceil((t-b)/.086)):
        lo,hi=b+.086*j+.004,min(t,b+.086*(j+1)-.004)
        if hi-lo<.008:continue
        for i in range(ceil((r-l)/pitch)+1):
            x=l+(i-.5*(j%2))*pitch
            a,c=max(l,x+.004),min(r,x+pitch-.004)
            if c-a<.012:continue
            tint=rng.random()
            mat='Sand' if tint<.088 else 'Paving' if tint<.19 else 'Ivory'
            w.panel(mat,a,c,lo,hi,.042+rng.uniform(0,.006))


def ribs(w,l,r,b,t):
    # Cream fluted panels. Folded strips make the grooves visible at
    # oblique views and give each vertical two different light normals.
    w.panel('Ivory',l,r,b,t,.028)
    n=max(2,round((r-l)/.046))
    step=(r-l)/n
    for j in range(n):
        x=l+j*step
        ridge=[w.p(x+step*f,d,z) for f,d in ((.0,.031),(.31,.045),(.79,.045),(.95,.031))
               for z in (b,t)]
        w.skin('PearlWhite' if j%23 else 'Ivory',ridge,[(0,2,3,1),(2,4,5,3),(4,6,7,5)])


def pier(w,l,r,t,mat):
    w.skirt(mat,l,r,t,.167)
    for x in (l+.006,r-.006):
        w.box(mat,x-.007,x+.007,.02,.168,grade(w,x,.145)-.041,t)
    for j in range(1,ceil(t/.67)):
        z=j*.67
        if z<t-.008:w.panel('Concrete',l,r,z,z+.008,.169)


def window(w,l,r,b,t,parts,mat='Obsidian',rail=False,vent=None):
    w.panel('Shade',l-.049,r+.049,b-.069,t+.066,.058)
    for j,(left,right) in enumerate(zip(parts,parts[1:])):
        a,c=l+(r-l)*left,l+(r-l)*right
        tone='Pane3' if c-a<.88 else 'Pane0'
        w.panel(tone,a+.021,c-.021,b+.037,t-.033,.086,w.glass)
        if j==vent:
            w.box(mat,a,c,.087,.13,b+.526,b+.587)
            w.box('Steel',a+.067,c-.067,.087,.121,t-.149,t-.107)
    for f in parts:
        x=l+f*(r-l)
        w.box(mat,x-.027,x+.027,.051,.136,b,t)
    for z in (b,t):
        w.box(mat,l-.034,r+.034,.041,.138,z-.033,z+.033)
    w.box('Alu',l-.076,r+.076,.044,.158,b-.073,b-.033)
    if rail:
        for dz in (.119,.979):
            w.box('Obsidian',l-.031,r+.031,.231,.283,b+dz,b+dz+.045)
        n=max(2,round((r-l)/.122))
        for i in range(n+1):
            x=l+(r-l)*i/n
            w.box('Steel',x-.012,x+.012,.243,.267,b+.157,b+.986)
        for x in (l+.021,r-.021):
            w.box('Obsidian',x-.023,x+.023,.113,.279,b+.097,b+.155)


def lettering_on(w,component,text,x,z,d,width,height,mat):
    from fieldwork import lettering
    def commit(material,pts,faces):
        back=min(v for _,v,_ in pts)
        component('Sign')(material,[w.p(u,d+v-back,t) for u,v,t in pts],faces)
    lettering(commit,lambda u,y,t:(u,-y,t),text,mat,x,z,0,width,height)


def canopy(w,l,r):
    # Beige fabric sloping towards the road, with a narrow valance.
    w.box('Alu',l-.06,r+.06,.059,.206,3.018,3.14)
    for z,mat in ((3.087,'Ivory'),(3.057,'Sand')):
        points=[w.p(x,d,z-dz) for x,d,dz in ((l,.171,0),(l,.797,.336),
                                              (r,.797,.336),(r,.171,0))]
        w.trim(mat,points if mat=='Ivory' else points[::-1])
    w.box('Ivory',l,r,.777,.811,2.601,2.754)
    for x in (l+.043,l+(r-l)*.5,r-.043):
        w.box('Steel',x-.024,x+.024,.065,.788,2.686,2.715)


def flower(w,component):
    head=3.26
    brick(w,.012,w.w-.012,head,17.465)
    for a,b in ((0,.19),(2.023,2.347),(7.494,7.892),(12.15,w.w)):
        pier(w,a,b,head,'Sand')
    # Frosted slit glazing beside the hairdresser. Keep the two tenants'
    # frames, door positions and sign panels separate.
    for i in range(2):
        x=.19+i*.9165
        w.skirt('Blind',x,x+.917,head,.107,w.glass)
        w.box('Alu',x-.025,x+.025,.061,.136,grade(w,x,.124)-.043,head)
    storefront(w,2.347,7.494,head,4,0,'Alu')
    storefront(w,7.892,12.15,head,4,2,'Alu')
    w.box('Frame',2.32,7.52,.055,.212,3.239,3.782)
    lettering_on(w,component,'FROM.B.HAIR',4.92,3.517,.209,3.12,.286,'Graphite')
    canopy(w,2.386,7.453)
    w.box('PearlWhite',8.28,11.796,.052,.185,3.25,3.761)
    lettering_on(w,component,'쉴꽃',8.911,3.516,.182,.808,.288,'Obsidian')
    lettering_on(w,component,'REST IN FLOWER',10.50,3.51,.182,1.944,.166,'Graphite')
    lettering_on(w,component,'Flower',9.49,1.442,.101,1.045,.224,'Frame')
    # Narrow and broad openings alternate in a staggered pattern. The main
    # vertical group has pale infill panels between storeys.
    for j in range(3):
        z=4.631+j*4.145
        for l,r,offset,height in (
                ((.743,1.515,.41,2.154),(2.232,4.617,.23,2.47),(5.32,6.10,.74,1.94)),
                ((.743,2.68,.63,1.9),(3.04,3.815,.36,2.66),(4.82,6.10,.74,2.113)),
                ((.743,1.515,.53,2.16),(2.86,5.73,.30,2.45)))[j]:
            window(w,l,r,z+offset,z+offset+height,(0,.68,1) if r-l>1 else (0,1),'Alu')
        window(w,6.956,9.299,z,z+3.18,(0,.27,1),'Alu',vent=0)
        window(w,10.221,11.806,z+1.143,z+2.04,(0,.59,1),'Alu')
        if j<2:
            w.box('PearlWhite',6.925,9.332,.05,.128,z+3.218,z+4.067)
            for x in (6.899,9.358):
                w.box('Alu',x-.021,x+.021,.042,.137,z-.02,z+4.145)


def recessed(w):
    # Cadastral step to the short wing. The dark inner face is a reveal,
    # not an opening through the surveyed solid or a navigable passage.
    pier(w,.01,.211,3.531,'Sand')
    pier(w,w.w-.215,w.w-.009,3.531,'Sand')
    w.skirt('Obsidian',.209,w.w-.211,3.531,.053)
    w.box('Shade',.218,w.w-.221,.042,.174,3.268,3.531)
    brick(w,.009,w.w-.011,3.531,17.465)
    for j in range(3):
        z=5.542+j*4.145
        window(w,.59,w.w-.59,z,z+.927,(0,.67,1),'Alu')


def laundry_sign(w,component,head):
    from fieldwork import lettering
    w.box('Frame',3.20,w.w-.074,.038,.258,head,head+.68)
    lettering_on(w,component,'WASHENJOY',6.979,head+.34,.255,4.42,.398,'Obsidian')
    # Two-colour circular emblem. Fit the two curved sections independently.
    for i,mat in enumerate(('Crimson','Navy')):
        verts=[]
        for j in range(19):
            t=pi*(i+j/18)+.22
            verts.extend([w.p(4.06+r*cos(t),.271,head+.34+r*sin(t)) for r in (.093,.231)])
        w.trim(mat,verts,[(j,j+1,j+3,j+2) for j in range(0,36,2)])
    # Projecting double-faced opening-hours sign at the right jamb.
    x,d,z=w.w-.254,.666,head+.25
    w.box('Steel',x-.04,x+.04,.212,.956,z+.291,z+.352)
    w.box('Navy',x-.069,x+.069,d-.296,d+.296,z-.292,z+.291)
    for side in (-1,1):
        def place(mat,points,faces):
            back=min(s for u,s,t in points)
            component('Sign')(mat,[w.p(x+side*(.067+s-back),d-side*u,z+t)
                                   for u,s,t in points],faces)
        lettering(place,lambda u,v,t:(u,-v,t),'24','Frame',0,0,0,.42,.265)


def pentagon(w,l,r,b,t):
    c=(l+r)/2
    shoulder=t-.783
    pts=((l,b),(r,b),(r,shoulder),(c,t),(l,shoulder))
    w.glass('Pane3',[w.p(x,.086,z) for x,z in pts],[(0,1,2),(0,2,4),(2,3,4)])
    for x in (l,c,r):
        w.box('Obsidian',x-.029,x+.029,.077,.152,b,t if x==c else shoulder)
    for x,y,a,e in ((l,c,shoulder,t),(c,r,t,shoulder)):
        w.slope('Obsidian',x,y,.072,.145,a+.032,e+.032,.064)
        w.slope('PearlWhite',x,y,.043,.193,a+.174,e+.174,.083)
    w.box('Alu',l-.06,r+.06,.062,.17,b-.061,b+.032)


def laundry(w,component):
    h=3.12
    ribs(w,.013,w.w-.014,h+.67,14.93)
    pier(w,.006,.346,h+.674,'Ivory')
    pier(w,2.954,3.257,h+.674,'Ivory')
    pier(w,w.w-.337,w.w-.011,h,'Ivory')
    w.skirt('Shade',.343,2.957,h+.27,.044)
    w.box('PearlWhite',.347,2.957,.024,.304,h+.239,h+.684)
    storefront(w,3.257,w.w-.337,h,5,0,'Obsidian')
    laundry_sign(w,component,h)
    for j in range(2):
        z=4.174+3.489*j
        window(w,.74,1.677,z+.418,z+1.744,(0,1))
        window(w,2.421,5.471,z,z+2.322,(0,.277,1),vent=0)
        window(w,6.336,9.502,z,z+2.322,(0,.714,1),vent=1)
    # The visible gable is a façade treatment. Do not change the roof
    # plane or building-register maximum from the oblique image alone.
    pentagon(w,2.556,5.619,11.133,14.28)
    window(w,6.494,w.w-.132,11.12,13.727,(0,.24,.78,1),vent=0)
    w.box('Concrete',.011,2.292,.019,.323,10.748,10.91)
    for i in range(16):
        x=.093+i*.139
        w.box('Obsidian',x-.017,x+.017,.235,.27,10.901,11.911)
    for z in (10.987,11.883):
        w.box('Obsidian',.05,2.216,.218,.289,z,z+.043)


def build(obj,component,h,batches):
    key=obj.name
    assert key in EDGES and obj['floors']==4
    assert abs(h-(17.72 if key==DA else 15.177))<.001
    surface=Pavement(obj)
    w=Wall(obj,component,surface,EDGES[key])
    if key==DA:
        wing=Wall(obj,component,surface,WING)
        remove(key,(w,wing),batches)
        flower(w,component)
        recessed(wing)
    else:
        remove(key,(w,),batches)
        laundry(w,component)
    obj['front_grade_estimate']=True
    obj['retail_front']='south setback' if key==DA else 'west'
