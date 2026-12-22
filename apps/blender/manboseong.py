"""B_3114 entrance from dated public photographs. All fittings are estimates.

The shopfront frame is fixed to the long SE edge of the mapped footprint.
z=0 is the model plinth, not the car park. Keep the original wall behind
the recess, all other elevations, both signs and the photographed roof.
"""
from math import ceil, cos, hypot, pi, sin
from architecture import block
from frontage_grade import Pavement

KEY='B_3114'
A=(116.130,391.285)
B=(123.567,402.991)
W=hypot(B[0]-A[0],B[1]-A[1])
U,V=(B[0]-A[0])/W,(B[1]-A[1])/W


def xy(x,d):
    return A[0]+U*x+V*d,A[1]+V*x-U*d


def obstacles():
    # Closed frontage. No navigable basement or unverified interior path.
    return [[[round(c,4) for c in xy(x,d)] for x,d in (
        (.06,.01),(W-.06,.01),(W-.06,1.59),(12.91,1.59),
        (12.91,2.28),(1.04,2.28),(1.04,1.59),(.06,1.59))]]


def _clear_shopfront(batches):
    # revisions.apply emitted the storefront as separate, unwelded quads.
    # Keep adjacent and return faces even where they meet a corner.
    for key,(verts,faces) in list(batches.items()):
        owner,layer,mat=key
        if owner!=KEY or layer not in ('Facade','Trim'):continue
        if mat not in ('Pane3','Shade','Frame','Alu','Obsidian'):continue
        def replace(p):
            x,y,z=p
            a,b=x-A[0],y-A[1]
            return (-.14<a*U+b*V<W+.14 and .08<a*V-b*U<1.16 and z<7.91)
        keep=[f for f in faces if not all(replace(verts[i]) for i in f)]
        if len(keep)==len(faces):continue
        if not keep:
            del batches[key]
            continue
        ids=sorted({i for f in keep for i in f})
        remap={i:n for n,i in enumerate(ids)}
        batches[key]=([verts[i] for i in ids],[tuple(remap[i] for i in f) for f in keep])


def build(obj,component,h,batches):
    from fieldwork import lettering
    assert obj.name==KEY and obj['floors']==3 and abs(h-9.9)<.001
    pts=[(v.co.x+obj.location.x,v.co.y+obj.location.y) for v in obj.data.vertices if abs(v.co.z)<.001]
    assert all(min(hypot(a-x,b-y) for a,b in pts)<.003 for x,y in (A,B))
    _clear_shopfront(batches)
    pavement=Pavement(obj)
    detail=component('Detail')
    glass=component('Glazing')
    sign=component('Sign')

    def point(x,d,z):
        return (*xy(x,d),z)

    def wall(x,y,z):
        return point(x,-y,z)

    def box(mat,l,r,a,b,z,t,target=detail):
        block(target,mat,wall,l,r,-b,-a,z,t)

    def face(mat,l,r,z,t,d,target=detail):
        target(mat,[point(x,d,u) for x,u in ((l,z),(r,z),(r,t),(l,t))])

    def floor(x,d):
        return pavement(*xy(x,d),clip=False)

    def footing(mat,l,r,a,b,top):
        # Follow the slope across the full tread, including the lower NE end.
        n=ceil((r-l)/.16)
        for j in range(n):
            x=l+j*(r-l)/n
            xx=l+(j+1)*(r-l)/n
            ring=((x,b),(xx,b),(xx,a),(x,a))
            vs=[point(s,d,floor(s,d)-.022) for s,d in ring]
            vs.extend(point(s,d,top) for s,d in ring)
            detail(mat,vs,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    z=floor(2.52,2.28)+.316
    footing('Stone',.06,W-.06,.012,1.59,z)
    footing('Graphite',1.04,12.91,1.59,1.935,z-.158)
    footing('Stone',1.04,12.91,1.935,2.28,z-.316)
    for i,d in enumerate((1.59,1.935,2.28)):
        box('Alu',1.04,12.91,d-.061,d+.006,z-.158*i-.024,z-.158*i+.005)
    for x in [1.04+i*.694 for i in range(18)]:
        box('Graphite',x,x+.011,.17,1.56,z+.001,z+.005)

    # Granite piers, stainless reveals, light soffit and clear side panels.
    for l,r in ((.06,1.04),(12.91,W-.06)):
        box('Stone',l,r,.088,1.515,z-.005,3.14)
        for i in range(1,5):
            t=z+(3.14-z)*i/5
            face('Graphite',l,r,t,t+.013,1.518)
    box('Graphite',.06,W-.06,.077,1.54,2.986,3.225)
    box('Ivory',1.04,12.91,.08,1.53,2.971,2.988)
    for x in (1.63,3.04,5.93,7.71,10.45,12.33):
        box('Steel',x-.109,x+.109,.95,1.13,2.949,2.972)
        box('Light',x-.09,x+.09,.973,1.106,2.943,2.95)
    box('Blue',.265,.84,1.51,1.557,1.041,1.37)
    lettering(sign,wall,'155','Frame',.553,1.201,1.588,.41,.196)

    # Transom, left sliding entrance and the glazed right return. The raised
    # door sits on the landing, rather than being sunk to car park height.
    face('Concrete',1.04,12.91,z,2.97,.083)
    for l,r in ((1.25,4.525),(9.464,12.77)):
        box('Shade',l,r,.087,.111,z,2.957)
        span=(r-l)/2
        for j in range(2):
            x=l+j*span
            face('Pane2' if l<2 else 'Smoked',x+.024,x+span-.024,z+.036,2.193,.124,glass)
            face('Aqua' if l<2 else 'Pane3',x+.024,x+span-.024,2.241,2.917,.124,glass)
            if l<2:
                face('Blind',x+.029,x+span-.029,z+.061,z+.94,.129)
                face('Crimson',x+.024,x+span-.024,z+.956,z+1.098,.131)
        for x in (l,l+span,r):
            box('Frame' if l<2 else 'Steel',x-.027,x+.027,.112,.182,z,2.95)
        for y in (z+.018,2.217,2.936):
            box('Frame' if l<2 else 'Steel',l,r,.115,.184,y-.022,y+.022)
    box('Steel',1.76,2.21,.172,.241,2.211,2.303)
    box('Zinc',1.25,4.525,.114,.235,z,z+.043)
    # Low light box behind a granite guard with a stainless double rail.
    # Retain both original sign meshes. The existing red channel letters get
    # white faces, following the white-on-red sign visible in the photos.
    box('Concrete',4.544,9.231,.085,.161,z,2.954)
    box('Obsidian',4.577,9.122,.162,.19,.621,2.955)
    box('Crimson',4.617,9.082,.191,.217,.666,2.91)
    old=batches[KEY,'Sign','Crimson']
    sign('Frame',[(x+.058*V,y-.058*U,t) for x,y,t in old[0]],old[1])
    for j,mat in enumerate(('Aqua','Yellow','Rose','Green')):
        l=6.072+j*.39
        box(mat,l,l+.363,.224,.24,1.397,1.751)
    for x in (4.685,9.003):
        box('Brass',x,x+.027,.224,.232,.737,2.846)
    for y in (.736,2.846):
        box('Brass',4.685,9.03,.225,.236,y,y+.016)
    box('Stone',4.689,9.137,1.07,1.393,z,z+.56)
    box('Stone',8.903,9.137,.176,1.07,z,z+.56)
    box('Graphite',4.662,9.171,1.054,1.411,z+.56,z+.616)
    for i in range(1,9):
        x=4.689+.493*i
        face('Alu',x,x+.012,z+.013,z+.554,1.397)
    for x in (4.76,6.194,7.628,9.061):
        box('Alu',x-.026,x+.026,1.215,1.267,z+.599,z+1.364)
    for t in (z+.959,z+1.37):
        box('Alu',4.733,9.088,1.207,1.275,t-.031,t+.031)
        box('Alu',9.03,9.088,.181,1.207,t-.031,t+.031)

    # Two wall lanterns with a six-sided shroud and cap.
    for x in (2.03,11.916):
        box('Brass',x-.036,x+.036,1.523,1.752,3.081,3.17)
        vs=[point(x+r*cos(j*pi/3),1.745+r*sin(j*pi/3),t)
            for r,t in ((.04,2.964),(.099,3.011),(.138,3.224),(.024,3.302)) for j in range(6)]
        for i in range(3):
            for j in range(6):
                a=6*i+j
                b=6*i+(j+1)%6
                detail('Light' if i==1 else 'Brass',[vs[a],vs[b],vs[b+6],vs[a+6]])
    # Blade sign on two brackets. Dates and telephone numbers are omitted.
    for y in (3.741,6.875):
        box('Alu',.473,.666,.08,.582,y,y+.23)
    box('Frame',.489,.668,.573,1.532,3.375,7.53)
    for s in (-1,1):
        def blade(x,y,t):
            return point((.489 if s<0 else .668)-s*y,1.052-s*x,t)
        block(detail,'Crimson',blade,-.455,.455,-.018,-.003,3.396,7.508)
        for j,char in enumerate('만보성'):
            lettering(sign,blade,char,'Frame',0,6.091-j*.785,.069,.719,.68)

    # The narrow operable lights are at the inner jambs, unlike the
    # equally spaced windows from the first street survey.
    for y in (3.43,6.11):
        for l,r,divider in ((.81,W*.48,4.94),(W*.54,W-.72,8.92)):
            face('Shade',l,r,y,y+1.72,.108)
            face('Pane1',l+.033,divider-.033,y+.042,y+1.669,.119,glass)
            face('Pane2',divider+.033,r-.033,y+.042,y+1.669,.121,glass)
            for x in (l,divider,r):
                box('Alu',x-.033,x+.033,.109,.17,y,y+1.71)
            for t in (y,y+1.696):
                box('Frame',l-.03,r+.03,.119,.195,t-.022,t+.039)
            if l<1:
                box('Frame',divider,r,.124,.179,y+1.415,y+1.451)
    for l,r in ((.07,2.931),(4.024,5.833),(7.289,8.035),(10.842,13.78)):
        face('Sand',l,r,5.575,5.619,.079)
    obj['manbo_entrance_estimate']=True
