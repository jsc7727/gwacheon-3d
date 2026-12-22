"""South façades on Gwacheon-daero 7da-gil. No changes to either pitched roof.

The front of No.8 is split at a cadastral vertex. Keep the vertex and use the
existing roof's eaves, including the non-symmetric ridge, for the top course.
"""
from math import ceil, cos, sin, pi
from frontage_grade import Pavement
from gail_fronts import Wall

SIXTEEN, EIGHT = 'B_14131','B_13052'
EDGES = {SIXTEEN:((-252.738,355.316),(-236.428,351.236)),
         EIGHT:((-225.482,368.138),(-212.568,364.891))}


def remove_front(key,w,batches):
    # The generic street pass builds the projected mullions and the glazed
    # panes separately. Remove only parts on the front of this ENU edge.
    for label,(pts,faces) in list(batches.items()):
        if label[0]!=key or label[1] not in ('Facade','Trim','Glazing'): continue
        outside={i for i,(x,y,z) in enumerate(pts) if w.local(x,y)[1]>.012}
        keep=[f for f in faces if not all(i in outside for i in f)]
        if not keep:
            del batches[label]
        elif len(keep)!=len(faces):
            indices=sorted({i for f in keep for i in f})
            lookup={idx:i for i,idx in enumerate(indices)}
            batches[label]=([pts[i] for i in indices],[tuple(lookup[i] for i in f) for f in keep])


def grade(w,x,d):
    return w.surface(*w.p(x,d,0)[:2],clip=False)


def storefront(w,l,r,head,n,door,frame):
    cross=head-.70
    for j in range(n):
        a=l+j*(r-l)/n
        b=l+(j+1)*(r-l)/n
        w.skirt('Pane1' if j==door else 'Smoked',a,b,cross,.103,w.glass)
        w.panel('Pane0',a,b,cross,head,.104,w.glass)
        # The lower rail follows the pavement, including the entry leaf.
        steps=ceil((b-a)/.15)
        for k in range(steps):
            x,y=a+k*(b-a)/steps,a+(k+1)*(b-a)/steps
            z,t=grade(w,x,.13),grade(w,y,.13)
            w.slope(frame,x,y,.12,.141,z+.063,t+.063,.089)
        if j==door:
            x=b-.118
            z=grade(w,x,.142)
            w.box('Alu',x-.015,x+.015,.175,.204,z+.868,z+1.45)
            for offset in (.91,1.39):
                w.box('Steel',x-.021,x+.021,.103,.185,z+offset,z+offset+.034)
    for i in range(n+1):
        x=l+i*(r-l)/n
        w.box(frame,x-.033,x+.033,.036,.153,grade(w,x,.152)-.041,head+.03)
    for z in (head,cross):
        w.box(frame,l,r,.062,.158,z-.036,z+.036)


def window(w,l,r,b,t,parts,rail=False):
    w.panel('Shade',l-.023,r+.023,b-.018,t+.02,.092)
    for i,(left,right) in enumerate(zip(parts,parts[1:])):
        a,c=l+(r-l)*left,l+(r-l)*right
        w.panel('Teal' if rail else 'Pane3' if c-a<.87 else 'Pane0',a+.028,c-.028,b+.036,t-.036,.108,w.glass)
        if c-a<1 and t-b>1.67:
            w.box('Steel',a,c,.123,.165,b+.61,b+.655)
    for offset in parts:
        x=l+offset*(r-l)
        w.box('Obsidian',x-.029,x+.029,.10,.168,b,t)
    for z in (b,t):w.box('Obsidian',l-.029,r+.029,.099,.164,z-.033,z+.033)
    w.box('Alu',l-.068,r+.068,.054,.185,b-.071,b-.032)
    if rail:
        segments=max(1,round((r-l)/1.3))
        for i in range(segments):
            a,c=l+i*(r-l)/segments,l+(i+1)*(r-l)/segments
            w.panel('Smoked',a+.018,c-.018,b+.051,b+.981,.27,w.glass)
        for i in range(segments+1):
            x=l+i*(r-l)/segments
            w.box('Obsidian',x-.018,x+.018,.249,.292,b-.066,b+.991)
        for dz in (.015,.965):
            w.box('Obsidian',l-.031,r+.031,.234,.302,b+dz,b+dz+.045)
        for x in (l,r):
            w.box('Steel',x-.025,x+.025,.048,.247,b-.043,b+.033)


def skin(w,material,start):
    # Jointed cladding traced to the existing roof break points.

    for (l,b),(r,t) in zip(w.top,w.top[1:]):
        if r-l<.004:continue
        w.skin('Stone',[w.p(x,.028,z) for x,z in
                  ((l,start-.16),(r,start-.16),(r,t-.035),(l,b-.035))])
        n=ceil((r-l)/1.36)
        for i in range(n):
            left=l+i*(r-l)/n+.006
            right=l+(i+1)*(r-l)/n-.006
            low=start
            while low<min(w.height(left),w.height(right))-.08:
                top=low+.622
                if top>min(w.height(left),w.height(right))-.085:
                    w.skin(material,[w.p(x,.048,z) for x,z in
                            ((left,low),(right,low),(right,w.height(right)-.039),(left,w.height(left)-.039))])
                    break
                w.panel(material,left,right,low,top,.048)
                low=top+.012
        w.slope('Zinc',l,r,.008,.121,b-.01,t-.01,.068)


def pier(w,l,r,mat,head):
    w.skirt(mat,l,r,head,.171)
    for x in (l+.006,r-.006):
        w.box(mat,x-.007,x+.007,.009,.172,grade(w,x,.119)-.067,head)
    for i in range(1,6):
        z=head-i*.634
        if z>.02:w.panel('Stone',l,r,z,z+.008,.174)


def sixteen(w):
    h=3.55
    skin(w,'Frame',h)
    # Two shopfronts with four vertical lights each. No lettering derived
    # from the temporary paper notices or a later business registration.
    for a,b in ((0,.30),(8.085,8.728),(16.51,w.w)):pier(w,a,b,'Frame',h)
    storefront(w,.30,8.085,h,4,3,'Obsidian')
    storefront(w,8.728,16.51,h,4,0,'Obsidian')
    w.box('Frame',0,w.w,.029,.191,h,h+.39)
    for j in range(2):
        z=4.41+j*3.64
        for a,b in ((.93,5.52),(11.29,15.89)):
            window(w,a,b,z,z+2.51,(0,.29,.71,1),True)
        for a in (6.13,8.85):
            window(w,a,a+1.82,z+.87,z+1.79,(0,.62,1))
    # The top storey does not repeat the two lower balconies.
    window(w,1.03,4.44,12.52,14.09,(0,.34,.74,1))
    for a in (5.30,7.03):window(w,a,a+.74,12.92,13.96,(0,1))
    window(w,8.61,11.30,12.57,14.09,(0,.68,1))
    window(w,11.87,15.90,11.84,14.41,(0,.28,.74,1),True)
    for a in (.088,w.w-.64):
        for j in range(3):
            z=4.72+j*3.64
            window(w,a,a+.53,z,z+2.15,(0,1))


def curved_hood(w):
    # Dark curved canopy over the right-hand storefront. The oblique view
    # supports its outline but does not determine the canopy's exact reach.
    center=11.53
    def shell(mat,xrad,reach,b,t):
        ring=[w.p(center+xrad*cos(i*pi/22),.105+reach*sin(i*pi/22),z)
              for z in (b,t) for i in range(23)]
        faces=[(i,i+23,i+24,i+1) for i in range(22)]
        faces += [(0,i,i+1) for i in range(1,22)]
        faces += [(23,i+24,i+23) for i in range(1,22)]
        faces += [(22,45,23,0)]
        w.trim(mat,ring,faces)
    shell('Obsidian',1.208,.886,2.362,2.674)
    shell('Steel',1.234,.914,2.674,2.711)
    for x in (10.93,11.53,12.13):
        w.box('Light',x-.082,x+.082,.43,.562,2.351,2.362)


def eight(w):
    h=2.97
    skin(w,'Concrete',h)
    for a,b in ((0,.39),(4.12,4.47),(8.48,8.87),(12.93,w.w)):pier(w,a,b,'Concrete',h)
    storefront(w,.39,4.12,h,3,None,'Obsidian')
    storefront(w,4.47,8.48,h,3,None,'Obsidian')
    storefront(w,8.87,12.93,h,3,2,'Obsidian')
    w.box('Concrete',0,w.w,.02,.188,h,h+.456)
    curved_hood(w)
    # The tall central opening, slim right recess and dark corner strips
    # follow separate heads at the original broken roof line.
    for left,right,parts in ((.23,1.006,(0,1)),(4.016,7.16,(0,.34,.73,1)),
                            (9.25,10.28,(0,1)),(12.26,13.107,(0,1))):
        base=3.788
        head=min(w.height(left),w.height(right))-1.07
        pitch=(head-base)/3
        w.panel('Obsidian',left-.106,right+.106,base-.106,head+.106,.073)
        for j in range(3):
            z=base+j*pitch
            window(w,left,right,z,z+pitch-.224,parts)
        for a in (left-.09,right+.09):
            w.box('Graphite',a-.036,a+.036,.049,.202,base-.12,head+.111)
        w.box('Steel',left-.133,right+.133,.07,.222,head+.085,head+.145)


def maxcio(w,component):
    # The April street image places both lines above the right-hand bay.
    # Use the shop's listing only to disambiguate the spelling and style.
    from fieldwork import lettering
    sign=component('Sign')
    center=11.48
    def line(text,z,width,height,slant):
        def place(mat,points,faces):
            # Register the back of each relief to the stone lintel. Font
            # extrusion scales with letter height and differs on each line.
            back=min(d for x,d,t in points)
            sign(mat,[w.p(x+slant*(t-z),.186+d-back,t) for x,d,t in points],faces)
        lettering(place,lambda x,y,t:(x,-y,t),text,'Obsidian',center,z,0,width,height)
    line('MAXCIO',3.307,1.34,.198,0)
    line('Wear House',3.106,1.29,.132,.204)


def build(obj,component,h,batches):
    key=obj.name
    assert key in EDGES and obj['floors']==4
    assert abs(h-(17.68 if key==SIXTEEN else 15.97))<.001
    w=Wall(obj,component,Pavement(obj),EDGES[key])
    remove_front(key,w,batches)
    if key==SIXTEEN:
        sixteen(w)
    else:
        eight(w)
        maxcio(w,component)
    obj['front_grade_estimate']=True
    obj['lane7d_front']='south'
