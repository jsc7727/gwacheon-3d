"""Gail-ro 24 & 26, separate blue canopy and tiled eaves.

Only documented exterior runs receive new fabric. In particular B_455
shares the address of B_456 but is not part of this elevation model.
The registered slabs, heights, body, apron and roof details stay in place.
"""
from math import ceil, cos, pi, sin

from frontage_grade import Pavement
from neighbourhood_shops import Front


CANOPY, TILES = KEYS = ('B_458', 'B_456')
BASE = {CANOPY:(19,18,13,15,12,11,5,7,4,3), TILES:(7,5,4,3)}
HEIGHT = {CANOPY:9.85, TILES:7.90}


def strip(key, walls, batches):
    """Cut only whole legacy panels and frame faces along selected runs."""
    for slot, (verts,faces) in list(batches.items()):
        if slot[0] != key or slot[1] not in ('Facade','Glazing','Trim','Entry'):
            continue
        masks = []
        for x,y,_ in verts:
            match = 0
            for j,f in enumerate(walls):
                a,b = x-f.x,y-f.y
                s,d = a*f.c+b*f.s, a*f.s-b*f.c
                if -.022 <= s <= f.w+.022 and .009 < d < .89:
                    match |= 1 << j
            masks.append(match)
        keep = []
        for face in faces:
            match = masks[face[0]]
            for v in face[1:]:
                match &= masks[v]
            if not match:
                keep.append(face)
        if not keep:
            del batches[slot]
        elif len(keep) < len(faces):
            ids = sorted({i for face in keep for i in face})
            remap = {i:j for j,i in enumerate(ids)}
            batches[slot] = ([verts[i] for i in ids],
                             [tuple(remap[i] for i in face) for face in keep])


class Run(Front):
    def panels(self,h,end):
        # Survey vertex 12 is only 19.7 mm from the road surface. Take the
        # metal skin and its joints back to the masonry line at this corner.
        left,right = (.058 if end == 'left' else 0), self.w-(.197 if end == 'right' else 0)
        self.pane('Concrete',0,self.w,0,h-.012,.009)
        self.pane('Concrete',left,right,0,h-.063,.035)
        n = max(1,round(self.w/1.127))
        rows = round(h/.644)
        for j in range(1,rows):
            z = j*h/rows
            self.pane('Zinc',left,right,z-.005,z+.005,.044)
        for j in range(1,n):
            x = j*self.w/n
            self.pane('Steel',x-.004,x+.004,0,h-.065,.049)
        self.box('Zinc',left,right,h-.069,h-.009,.026,.066)

    def masonry(self,h):
        """Alternate bond, narrow mortar beds and slightly proud headers."""
        self.pane('Concrete',0,self.w,0,h-.07,.031)
        self.pane('Brick',0,self.w,0,.169,.044)
        rows = round((h-.225)/.088)
        length = self.w/max(1,round(self.w/.265))
        for i in range(rows):
            b,t = .161+i*(h-.225)/rows, .161+(i+1)*(h-.225)/rows
            for j in range(ceil(self.w/length)+1):
                l = (j-.5*(i%2))*length
                a,r = max(l,0)+.004,min(l+length,self.w)-.004
                if r-a < .006:
                    continue
                variant = (31*i+11*j+3*i*j)%23
                self.pane('Clay' if variant < 4 else 'Brick',a,r,b+.003,t-.003,
                          .055 if variant < 4 else .049)

    def windows(self,l,r,b,t,n,white=False,transom=None):
        mat = 'Frame' if white else 'Graphite'
        self.pane('Obsidian',l-.061,r+.061,b-.064,t+.068,.082)
        for i in range(n):
            a,c = l+(r-l)*i/n,l+(r-l)*(i+1)/n
            self.sheet('Smoked' if i%3 == 0 else 'Pane0',a,c,b,t,.113+i%2*.012)
        for i in range(n+1):
            x = l+(r-l)*i/n
            self.box(mat,x-.033,x+.033,b-.035,t+.036,.083,.174)
            if 0 < i < n:
                self.box('Alu' if white else 'Steel',x+.033,x+.048,b,t,.117,.161,True)
        for z in (b,t):
            self.box(mat,l-.047,r+.047,z-.035,z+.036,.078,.184)
        if transom is not None:
            self.box(mat,l,r,transom-.026,transom+.026,.089,.161)
        self.box('Alu',l-.074,r+.074,b-.083,b-.045,.064,.211,True)

    def tiles(self,l,r,z,rise,depth,peak=0):
        """Fluted blue tile rows with curved end caps and a dark drip rail."""
        def rake(x):
            return z+peak*(1-abs(2*(x-l)/(r-l)-1))
        self.box('Shade',l,r,z-.085,z+.012,.044,depth-.067)
        self.box('Blue',l,r,z-.079,z-.009,depth-.11,depth-.037,True)
        if peak:
            for mat, d, extra in (('Obsidian',depth-.073,.014),('Navy',depth-.043,-.051)):
                for a,b in ((l,(l+r)/2),((l+r)/2,r)):
                    self.trim(mat,[self.point(x,-d,value) for x,value in
                                   ((a,z-.072),(b,z-.072),(b,rake(b)+extra),(a,rake(a)+extra))])
        cols = max(1,round((r-l)/.238))
        rows = max(1,ceil((depth-.049)/.246))
        for j in range(rows):
            def point(i,v):
                # The raised lip of the next uphill course covers this edge.
                x = l+(r-l)*i/(cols*8)
                t = (j+v)/rows
                d = depth-(depth-.059)*t
                lift = .034*(1+cos(pi*i/4))+.027*(1-v)
                return self.point(x,-d,rake(x)+rise*t+lift)
            verts = [point(i,v) for i in range(8*cols+1) for v in (0,1)]
            faces = [(i,i+2,i+3,i+1) for i in range(0,16*cols,2)]
            self.detail('Blue',verts,faces)
            lip = [v for i in range(0,len(verts),2) for v in
                   ((verts[i][0],verts[i][1],verts[i][2]-.035),verts[i])]
            self.detail('Navy',lip,faces)
        for j in range(1,cols):
            x = l+(r-l)*j/cols
            rim = [self.point(x+.061*cos(i*pi/8),-depth-.008,rake(x)+.022+.061*sin(i*pi/8))
                   for i in range(16)]
            self.detail('Blue',[self.point(x,-depth-.022,rake(x)+.022),*rim],
                        [(0,i+1,(i+1)%16+1) for i in range(16)])


def build(obj,component,h,batches):
    key = obj.name
    assert key in KEYS and abs(h-HEIGHT[key]) < .001
    assert obj['floors'] == (3 if key == CANOPY else 2)
    ids = BASE[key]
    runs = list(zip(ids,ids[1:]+ids[:1]))
    assert set(runs) == {tuple(f.vertices[:2]) for f in obj.data.polygons if len(f.vertices) == 4}
    paving = Pavement(obj)
    v = [p.co for p in obj.data.vertices]
    walls = {i:Run(v[i],v[j],obj,component,paving) for i,j in runs}
    selected = (18,13,15,12,11,5) if key == CANOPY else (7,)
    strip(key,[walls[i] for i in selected],batches)
    if key == CANOPY:
        for i in selected:
            walls[i].panels(h, {12:'left',15:'right'}.get(i))
        commercial(walls)
    else:
        for i in selected:
            walls[i].masonry(h)
        house(walls)
    obj['front_grade_estimate'] = True
    obj['profile'] = 'gail_blue_canopy' if key == CANOPY else 'gail_blue_eaves'
    obj['street_walls'] = len(selected)


def awning(f,l,r,d,brand=False):
    """Blue folded canvas with front valance, paired brackets and ribs."""
    z = 2.496 if brand else 2.626
    n = max(3,ceil((r-l)/.485))
    for j in range(n):
        a = l+(r-l)*j/n
        b = l+(r-l)*(j+1)/n
        for v, w in ((0,.56),(.56,1)):
            def panel(x,u):
                return f.point(x,-d+u*(d-.114),z+.375*u-.016*sin(u*pi))
            f.detail('Blue',[panel(a,v),panel(b,v),panel(b,w),panel(a,w)])
        if j:
            f.detail('Navy',[f.point(x,-depth,h) for x,depth,h in
                             ((a-.006,d,z+.003),(a+.006,d,z+.003),
                              (a+.006,.112,z+.378),(a-.006,.112,z+.378))])
    f.box('Blue',l,r,z-.218,z+.014,d-.051,d+.009,True)
    f.box('Navy',l-.003,r+.003,z-.224,z-.201,d-.036,d+.012,True)
    f.box('Alu',l-.008,r+.008,z+.345,z+.408,.056,.158,True)
    for x in (l+.022,r-.022):
        f.box('Steel',x-.019,x+.019,z-.025,z+.018,.065,d-.029,True)
        f.detail('Blue',[f.point(x,-depth,h) for depth,h in
                         ((.119,z-.017),(d-.035,z),(.119,z+.369))])
    if brand:
        f.text('Gien','Frame',(l+r)*.5,z-.096,d+.022,.842,.159)


def ironwork(f,l,r,z):
    # Paired scrolls just below the cap are an ornamental approximation.
    f.box('Obsidian',l,r,z-.038,z+.039,.111,.311)
    for dz in (.097,.745,.881):
        f.box('Obsidian',l,r,z+dz-.017,z+dz+.017,.277,.323,True)
    n = ceil((r-l)/.189)
    for j in range(n+1):
        x = l+(r-l)*j/n
        f.box('Graphite',x-.013,x+.013,z+.012,z+.883,.283,.311,True)
        if j in (0,n):
            f.box('Steel',x-.018,x+.018,z+.829,z+.862,.119,.304,True)
        if j < n:
            x += (r-l)/(2*n)
            ring = [f.point(x+radius*cos(pi*i/6),-.306,z+.589+1.58*radius*sin(pi*i/6))
                    for i in range(13) for radius in (.069,.084)]
            f.detail('Obsidian',ring,[(i,i+1,i+3,i+2) for i in range(0,24,2)])


def commercial(walls):
    front, entry = walls[15], walls[5]
    assert abs(front.w-9.244)<.002 and abs(entry.w-2.506)<.002
    # Glazing and the projecting blue sunshades stop before vertex 12.
    for x in (.564,4.694):
        front.shop(x,x+3.429,3,None,2.672,'Graphite','Pane0')
        awning(front,x-.074,x+3.507,.719 if x<4 else .331)
        front.windows(x,x+3.429,3.47,5.819,3)
        ironwork(front,x-.051,x+3.48,3.438)
        front.windows(x+.132,x+3.296,6.82,8.639,4)
        for u in (x-.121,x+3.412):
            front.box('Graphite',u-.095,u+.095,6.539,8.892,.053,.143)
            for j in range(1,4):
                z = 6.539+j*.588
                front.box('Stone',u-.096,u+.096,z-.009,z+.009,.087,.15,True)
    for j in range(4):
        z = 9.142+.203*j
        front.box('Steel',.266,8.795,z,z+.031,.087,.133,True)
    for j in range(9):
        x = .29+1.057*j
        front.box('Zinc',x-.022,x+.022,9.072,9.799,.046,.134,True)
    # The short western jog is parallel to the storefront, behind the
    # corner. The Gien inscription belongs on this canopy only.
    entry.shop(.303,2.214,1,0,2.517,'Graphite','Smoked')
    awning(entry,.149,2.356,.611,True)
    entry.box('Blue',.014,.277,1.369,1.567,.071,.159,True)
    entry.text('24','Frame',.145,1.468,.173,.157,.102)
    for z in (3.465,4.885,6.305):
        entry.windows(.442,2.073,z,z+.578,2)
    entry.windows(.734,1.771,7.719,8.746,1)


def stair(f,mid):
    # A tall glazed flight with a semicircular head and separate radial
    # mouldings. The masonry apron covers the existing shell only.
    lo, spring, radius = .893, 5.962, .723
    f.box('DarkBrick',mid-1.316,mid+1.316,0,7.042,.071,.173)
    f.sheet('Smoked',mid-radius,mid+radius,lo,spring,.209)
    def points(rad,d):
        return [f.point(mid+rad*cos(pi*j/32),-d,spring+rad*sin(pi*j/32)) for j in range(33)]
    f.glass('Pane3',[f.point(mid,-.209,spring),*points(radius,.209)],
            [(0,i,i+1) for i in range(1,33)])
    for mat,r1,r2,d in (('Frame',radius,radius+.065,.257),('Brick',radius+.065,radius+.204,.237)):
        ring = points(r1,d)+points(r2,d)
        f.trim(mat,ring,[(i,i+33,i+34,i+1) for i in range(32)])
        for sign in (-1,1):
            a,b = sorted([mid+sign*r1,mid+sign*r2])
            f.box(mat,a,b,lo,spring,.164,d)
    for z in (lo,2.556,4.329,spring):
        f.box('Frame',mid-radius,mid+radius,z-.038,z+.034,.174,.263,True)
    f.box('Frame',mid-.034,mid+.034,lo,spring+radius,.179,.269,True)
    f.tiles(mid-1.469,mid+1.469,6.969,.218,.466,.589)


def house(walls):
    f = walls[7]
    assert abs(f.w-12.843)<.002
    mid = 6.462
    stair(f,mid)
    for l,r in ((.015,mid-1.432),(mid+1.432,f.w-.021)):
        f.tiles(l,r,5.995,.414,.52)
        # Raised terrace rails seen through the edge of the blue tiles.
        for z in (6.68,7.083):
            f.box('Steel',l+.146,r-.151,z,z+.04,.151,.207,True)
        for j in range(5):
            x = l+.169+(r-l-.343)*j/4
            f.box('Alu',x-.022,x+.022,6.261,7.124,.148,.189,True)
    f.windows(.638,4.479,3.79,5.479,3,True,4.219)
    f.windows(8.897,11.769,3.846,5.514,2,True,4.265)
    # The street-side gate is detached. Do not reproduce its address on
    # the house or the neighbouring building with the same street number.
    walls[3].tiles(.12,walls[3].w-.018,5.995,.414,.483)
    hip(f,walls[3])


def hip(front,side):
    """Join the end tiles over the measured, slightly oblique corner."""
    u,v = front.point(0,0,0)[:2]
    assert abs(side.point(side.w,0,0)[0]-u) < .002
    def edge(t,lip):
        z = 5.995+.414*t+.068+lip
        a = front.point(.015,-.52+.461*t,z)
        b = side.point(side.w-.018,-.483+.424*t,z)
        c = (a[0]+b[0]-u,a[1]+b[1]-v,z+.035)
        return b,c,a
    for j in range(3):
        low = edge(j/3,.027)
        high = edge((j+1)/3,0)
        for i in range(2):
            front.detail('Blue',[low[i],low[i+1],high[i+1],high[i]])
            front.detail('Navy',[(x,y,z+dz) for (x,y,z),dz in
                                ((low[i],-.035),(low[i+1],-.035),(low[i+1],0),(low[i],0))])
