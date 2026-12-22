"""Gwacheon Sangsang Xi Tower. See packages/gis/sangsang-review.json.

The two towers are one municipal footprint. Align the A31 roof plans to
the long surveyed street fronts. The local u direction follows the south
front (16.45 degrees clockwise from east), v runs toward the north front.
All polygons are approximate visual fits, inside the original GIS outline.
"""
from math import cos, sin, radians, pi, hypot

C, S = cos(radians(16.45)), sin(radians(16.45))
LOW = 11.0
SOFFIT = 16.2
A_ROOF, B_ROOF = 71.10, 63.10
A_CORE, B_CORE = 78.07, 68.25
# A33-002 sections. The uppermost extent of A follows the register height.
LEVELS_A = (16.2,21,25.8,30.3,34.4,38.5,42.6,46.7,51.5,56.3,61.1,65.9,A_ROOF)
LEVELS_B = (16.2,20.4,24.2,28,31.8,36,39.8,43.6,47.4,51.2,55,58.8,B_ROOF)

# Mapped outer faces of each tower. The service recesses on their short
# elevations and obtuse bend of B follow drawings A31-020 and A31-021.
A = ((-2.78,-48.2),(53.05,-48.2),(53.05,-38.4),(50.4,-38.4),
     (50.4,-30.4),(52.15,-30.4),(52.15,-18.9),(-2.5,-18.9),
     (-2.5,-30.4),(-.95,-30.4),(-.95,-38.4),(-2.78,-38.4))
B = ((-87.56,5.1),(-79.25,-2.2),(-77.78,-1.34),(-71.5,-6.3),
     (-72.02,-7.8),(-64.1,-15.33),(-16.8,11.95),(35.76,11.95),
     (35.76,22.75),(34.04,22.75),(34.04,30.15),(36.45,30.15),
     (36.45,41.96),(-17.4,41.96),(-17.4,39.64),(-30.16,34.1),(-31.88,38.14))
CAP_A = ((17.8,-30),(33.8,-30),(33.8,-20),(17.8,-20))
CAP_B = ((15.7,13.1),(24.6,13.1),(24.6,26.7),(15.7,26.7))


def xy(u, v):
    return u*C + v*S, -u*S + v*C


def _inside(u, v, polygon):
    mask = False
    for (x0,y0),(x1,y1) in zip(polygon, polygon[1:] + polygon[:1]):
        if y0 != y1:
            mask = mask ^ (((y0>v) != (y1>v)) & (u < x0+(v-y0)*(x1-x0)/(y1-y0)))
    return mask


def level_at(x, y):
    """Height above local grade at a roof-zone point, scalar or array."""
    u,v = x*C-y*S, x*S+y*C
    return (LOW + (A_ROOF-LOW)*_inside(u,v,A) + (B_ROOF-LOW)*_inside(u,v,B)
            + (A_CORE-A_ROOF)*_inside(u,v,CAP_A) + (B_CORE-B_ROOF)*_inside(u,v,CAP_B))

WEST_END = -53.55
PAVEMENT = .125
NAME = '과천상상자이타워'


def _west(p):
    return .8660254038*p[0] + .5*p[1] - WEST_END


def _split(p, q):
    """Intersection with the cutback on the 1F and 2F strip plans."""
    t = _west(p)/(_west(p)-_west(q))
    return tuple(a+(b-a)*t for a,b in zip(p,q))


def _clip(ring, west):
    result = []
    for a,b in zip(ring,ring[1:]+ring[:1]):
        if (_west(a) < 0) == west:
            result.append(a)
        if (_west(a)<0) != (_west(b)<0):
            result.append(_split(a,b))
    return result


def _triangles(outer, *holes):
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    loops = [list(outer)]+[list(reversed(h)) for h in holes]
    order = [p for ring in loops for p in ring]
    for tri in tessellate_polygon([[Vector(p) for p in ring] for ring in loops]):
        a,b,c = (order[i] for i in tri)
        area = (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])
        # The opposite service recesses on A have collinear edges.
        if abs(area) < 1.e-8:
            continue
        yield (a,b,c) if area>0 else (a,c,b)


def _sides(poly):
    return zip(poly,poly[1:]+poly[:1])


def _frame(fn, a, b):
    w = hypot(b[0]-a[0],b[1]-a[1])
    u, v = (b[0]-a[0])/w, (b[1]-a[1])/w
    def frame(x,y,z):
        return fn(a[0]+u*x-v*y,a[1]+v*x+u*y,z)
    return frame, w


def _recess(north, width):
    levels = LEVELS_B if north else LEVELS_A
    low,high = (1,4) if north else (3,7)
    n = round(width/1.59)
    i = int(.36*(n-5))
    return i*width/n, (i+5)*width/n, levels[low], levels[high]


def _body(obj, component, frame):
    """Keep the surveyed ground loop. Split projected roofs at the two decks.

    The paved floor below the cantilever and its downward-facing soffit are
    separate finish parts. The footprint carrier contains each roof only once.
    """
    mesh = obj.data
    next_edge = {p.vertices[0]:p.vertices[1] for p in mesh.polygons
                 if len(p.vertices)==4 and abs(p.normal.z)<.01}
    assert len(next_edge)==76
    i = next(iter(next_edge))
    footprint = []
    while i in next_edge:
        x,y,z = mesh.vertices[i].co
        assert abs(z) < .001
        footprint.append((x*C-y*S,x*S+y*C))
        i = next_edge.pop(i)
    assert not next_edge and len(footprint)==76
    roof, detail = component('Roof'), component('Detail')
    verts, faces, ids = [],[],{}
    def parent(points):
        indices = []
        for u,v,h in points:
            k = (round(u,6), round(v,6), h)
            if k not in ids:
                ids[k] = len(verts)
                verts.append((*xy(u,v), h))
            indices.append(ids[k])
        faces.append(tuple(indices))
    def cap(ring,z,mat=None):
        parent([(*p,z) for p in ring])
        if mat:
            roof(mat,[frame(*p,z+.024) for p in ring])
    for t in _triangles(footprint):
        cap(t[::-1],0)
    for a,b in _sides(footprint):
        parent([(*a,0),(*b,0),(*b,PAVEMENT),(*a,PAVEMENT)])
    lower = _clip(footprint,False)
    for a,b in _sides(lower):
        parent([(*a,PAVEMENT),(*b,PAVEMENT),(*b,LOW),(*a,LOW)])
    for tri in _triangles(footprint,A,B):
        for west in (False, True):
            clipped = _clip(tri,west)
            if clipped:
                cap(clipped, PAVEMENT if west else LOW, 'Walk' if west else 'Paving')
    for ring,core,top,high in ((A,CAP_A,A_ROOF,A_CORE),(B,CAP_B,B_ROOF,B_CORE)):
        for tri in _triangles(ring,core):
            cap(tri,top,'Roof1')
        for tri in _triangles(core):
            cap(tri,high)
        for a,b in _sides(core):
            parent([(*a,top),(*b,top),(*b,high),(*a,high)])
        for j,(a,b) in enumerate(_sides(ring)):
            if (ring is B and j==5) or (ring is A and j==0):
                wall,w = _frame(lambda x,y,z:(x,y,z),a,b)
                left,right,low,highest = _recess(ring is B,w)
                for start,end,z,t in ((0,left,SOFFIT,top),(right,w,SOFFIT,top),
                                      (left,right,SOFFIT,low),(left,right,highest,top)):
                    parent([wall(x,0,alt) for x,alt in ((start,z),(end,z),(end,t),(start,t))])
                continue
            parent([(*a,SOFFIT),(*b,SOFFIT),(*b,top),(*a,top)])
        for tri in _triangles(ring):
            detail('PearlWhite',[frame(*p,SOFFIT) for p in tri[::-1]])
            for west in (False, True):
                clipped = _clip(tri,west)
                if clipped:
                    detail('Walk' if west else 'Paving',
                           [frame(*p,(PAVEMENT if west else LOW)+.024) for p in clipped])
    mesh.clear_geometry()
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    return lower


class _Face:
    def __init__(self, component, frame, a,b):
        from architecture import block
        self.xyz,self.w = _frame(frame,a,b)
        self.skin = component('Facade')
        self.glass = component('Glazing')
        self.trim = component('Trim')
        self.extra = component('Elevation')
        self.block = block

    def panel(self, mat, l,r,lo,hi,depth, layer=None):
        if l < r and lo < hi:
            (layer or self.skin)(mat,[self.xyz(x,-depth,z) for x,z in
                                ((l,lo),(r,lo),(r,hi),(l,hi))])

    def box(self, mat,l,r,lo,hi,start,end,layer=None):
        if l<r and lo<hi:
            self.block(layer or self.trim,mat,self.xyz,l,r,-end,-start,lo,hi)

    def rail(self,l,r,z,depth):
        for h in (.15,.56,1.04):
            self.box('Alu',l,r,z+h,z+h+.044,depth-.056,depth)
        n = max(1, round((r-l)/1.5))
        for i in range(n+1):
            x = l+i*(r-l)/n
            self.box('Steel',x-.024,x+.024,z,z+1.08,depth-.045,depth-.012)


def _podium(lower,component,frame):
    """Three warm-grey stone courses at each slab, shopfronts below."""
    for a,b in _sides(lower):
        f = _Face(component,frame,a,b)
        w = f.w
        for low,high in ((.125,5.4),(5.4,11.0)):
            f.panel('Shade',0,w,low,high,.027)
            count = max(1,round(w/1.53))
            pitch = w/count
            for j in range(count):
                x = j*pitch
                f.panel('Pane3' if low<.2 else 'Pane1',x+.033,x+pitch-.033,low+.17,high-1.46,.087)
                if j%5==1:
                    f.panel('Steel',x,x+pitch,low+.15,high-1.46,.099)
            f.panel('Zinc',0,w,high-2.57,high-2.499,.12)
            for i,mat in enumerate(('Concrete','Building','Roof0','Building','Concrete')):
                z = high-1.45+i*.29
                f.box(mat,0,w,z,z+.29,.026,.79)
            f.box('Alu',0,w,high-1.54,high-1.45,.06,.59)
        if w > 3.2:
            for i in range(1,round(w/4.2)):
                x = i*w/round(w/4.2)
                f.box('Concrete',x-.124,x+.124,.1,3.86,.033,.365)
        if a[0] < -15 and a[1] < -6:
            f.rail(0,w,LOW,.12)


def _tower(ring,levels,component,frame):
    from fieldwork import lettering
    north = ring is B
    roof = levels[-1]
    for edge,(a,b) in enumerate(_sides(ring)):
        f = _Face(component,frame,a,b)
        w = f.w
        court = (not north and edge == 0) or (north and edge == 5)
        if court:
            l,r,low,high = _recess(north,w)
            f.panel('Shade',0,l,levels[0],roof,.034)
            f.panel('Shade',r,w,levels[0],roof,.034)
            f.panel('Shade',l,r,levels[0],low,.034)
            f.panel('Shade',l,r,high,roof,.034)
        else:
            f.panel('Shade',0,w,levels[0],roof,.034)
        if w < 1.6:
            f.panel('Steel',0,w,levels[0],roof,.065)
            continue
        surveyed = north and edge in (12,16)
        # Tall cutouts and protruding two-storey frames are visible in the
        # finished project photographs. Exact glazing depth is inferred.
        n = max(1,round(w/1.59))
        step = w/n
        gap = int(.36*(n-5))
        gap_lo,gap_hi = (1,4) if north else (3,7)
        for j,(z,t) in enumerate(zip(levels,levels[1:])):
            hole = court and gap_lo<=j<gap_hi
            for i in range(n):
                if hole and gap<=i<gap+5:
                    continue
                x = i*step
                color = ('Pane0','Pane0','Pane1','Pane1','Pane3')[(i//4+j//2)%5]
                f.panel(color,x+.036,x+step-.036,z+.11,t-.17,.083)
                if (i*11+j*17)%23 < 4:
                    f.panel('Blind',x+.043,x+step-.043,t-.83,t-.189,.097,f.glass)
                f.panel('Steel',x,x+step,z+1.21,z+1.263,.115,f.glass)
                if i%3==0:
                    f.box('Alu',x,x+.082,z,t,.075,.302 if not surveyed else .41,
                          f.extra if surveyed else None)
            runs = [(0,gap*step),((gap+5)*step,w)] if hole else [(0,w)]
            for l,r in runs:
                f.box('Alu',l,r,t-.206,t-.045,.048,.233)
                f.box('Frame',l,r,t-.148,t-.014,.113,.448 if surveyed else .30,
                      f.extra if surveyed else None)
                if w < 15:
                    for dz in (.46,1.08,1.75,2.55):
                        f.panel('Zinc',l,r,z+dz,z+dz+.074,.179)
        f.box('Alu',0,w,SOFFIT,SOFFIT+.21,.036,.363)
        f.box('PearlWhite',0,.219,SOFFIT,roof,.054,.378)
        f.box('PearlWhite',w-.219,w,SOFFIT,roof,.054,.378)
        if court:
            l,r = gap*step,(gap+5)*step
            low,high = levels[gap_lo],levels[gap_hi]
            f.panel('Smoked',l,r,low,high,-4.62)
            for j in range(gap_lo+1,gap_hi):
                f.box('Steel',l,r,levels[j]-.31,levels[j]+.11,-4.62,-3.66)
            for xx in (l,r-.155):
                f.box('Graphite',xx,xx+.155,low,high,-4.64,.14)
            for z in (low,high-.19):
                f.box('Steel',l,r,z,z+.19,-4.64,.19)
            f.box('Paving',l,r,low+.19,low+.22,-4.56,.226)
            f.rail(l,r,low+.22,.15)
            for i in range(5):
                x = l+.64+i*step
                f.box('Zinc',x-.52,x+.52,low+.22,low+.64,-1.72,-.86)
                f.box('Leaf0',x-.43,x+.41,low+.64,low+.89,-1.68,-.93)
        # Existing north-side evidence from the June 2026 Kakao view.
        # Use the actual floor schedule so the horizontal frame lines meet.
        if surveyed:
            l,r = (.1*w,.48*w) if edge==12 else (.46*w,.86*w)
            low,high = (levels[1],levels[3]) if edge==12 else (levels[7],levels[9])
            for x in (l,r-.29):
                f.box('PearlWhite',x,x+.29,low,high,.122,1.33,f.extra)
            for z in (low,high-.27):
                f.box('Frame',l,r,z,z+.27,.112,1.36,f.extra)
            f.rail(l,r,low+.27,1.25)
        if north and edge==5:
            lettering(component('Sign'),f.xyz,NAME,'Frame',w*.27,roof-1.94,.605,15.85,1.39)
        if not north and edge==0:
            x = w*.78
            f.box('Crimson',x-7.18,x+7.18,roof-.85,roof-.58,.29,.51)
            lettering(component('Sign'),f.xyz,'JUNG KWAN JANG','Frame',x,roof-1.92,.66,14.25,1.41)
            lettering(component('Sign'),f.xyz,'R&D CENTER','Frame',x+2.01,roof-3.28,.66,8.72,.96)
        if not north and edge==5:
            lettering(component('Sign'),f.xyz,'정관장','Frame',w*.54,roof-2.66,.66,4.77,1.42)
        if not north and edge in (0,1):
            # White projecting frame turns the southeast corner at floors 5-6.
            for l,r,low,high in [(w*.64 if edge==0 else 0, w, levels[1], levels[3])]+(
                    [(0,w*.32,levels[8],levels[9])] if edge==0 else []):
                f.panel('Pane3',l,r,low,high,.55)
                for z in (low,high-.4):
                    f.box('Frame',l,r,z,z+.4,.08,.93)
                for x in (l,r-.32):
                    f.box('Frame',x,x+.32,low,high,.08,.93)
                for i in range(1,round((r-l)/1.45)):
                    x = l+i*(r-l)/round((r-l)/1.45)
                    f.panel('Graphite',x,x+.076,low+.41,high-.41,.58)
        if edge in (0,5,6,12,16):
            for z in (.03,.25,.47,.69):
                f.box('Alu',0,w,SOFFIT+z,SOFFIT+z+.108,.31,.5)


def _column(submit,frame,u,v,dx,dy,base,height,radius,green=False):
    # Faceted speckled mosaic on the inclined supports in the NW arcade.
    n,rows = (16,35) if green else (12,1)
    palette = ('Teal','Leaf0','Green','Leaf1','Teal','Alu','Leaf4')
    for j in range(rows):
        for k in range(n):
            pts = []
            for along,around in ((j,k),(j,k+1),(j+1,k+1),(j+1,k)):
                t = along/rows
                a = 2*pi*around/n
                pts.append(frame(u+t*dx+radius*cos(a),v+t*dy+radius*sin(a),
                                 base+t*(height-base)))
            mat = palette[(k*47+j*31+k*j)%len(palette)] if green else 'Concrete'
            submit(mat,pts)


def _garden(frame,component):
    from architecture import block
    detail = component('Detail')
    def box(mat,l,r,b,t,lo,hi):
        block(detail,mat,frame,l,r,b,t,lo,hi)
    # Horizontal skylight at SangSang Library. The overhead grating remains
    # in the independently checked RoofStudy batch, centred at (16,-3.5).
    box('Zinc',-.65,32.65,-11.16,4.16,LOW+.033,LOW+1.19)
    for i in range(14):
        for j in range(7):
            x,y = -.61 + i*2.37,-11.12+j*2.18
            box('Pane3',x,x+2.306,y,y+2.118,LOW+1.19,LOW+1.221)
    def bed(l,r,b,t):
        box('Concrete',l,r,b,t,LOW+.026,LOW+.386)
        box('Lawn',l+.09,r-.09,b+.09,t-.09,LOW+.386,LOW+.452)
        count = max(1,round((r-l)*.67))
        for i in range(count):
            x = l+(r-l)*(i+.5)/count
            y = (b+t)/2 + .19*sin(i*2.38)
            z = LOW+.91+.24*cos(i*1.87)
            points = [frame(x,y,LOW+.44),frame(x,y,z+.31)]
            for j in range(8):
                a = pi*j/4
                points.append(frame(x+.73*cos(a),y+.64*sin(a),z-.14+.12*(-1)**j))
            detail('Leaf'+str(i%4),points,[(1,j+2,(j+1)%8+2) for j in range(8)]
                   + [(0,(j+1)%8+2,j+2) for j in range(8)])
    # Broad planter sweeps and paved paths fit the third-floor plan.
    for area in ((-11.,31.,8.27,10.51),(-4.,32.,-16.,-12.93),
                 (36.,48.,-13.75,-11.),(38.2,48.,5.,8.),(39.,49.,29.,36.),
                 (38.6,44.4,14.,23.),(-18.3,-5.42,-31.,-27.5),
                 (-17.4,-7.2,-23.,-20.),(-16.,-5.5,-36.,-33.),
                 (-16.,-10.2,-11.,-8.44)):
        bed(*area)
    for y in (-18.46,5.18):
        for j in range(30):
            x = -5.+j*1.73
            box('Plaza',x,x+1.688,y,y+2.14,LOW+.027,LOW+.06)
    # Exterior steps along the curved, striped west garden wall.
    def arc(a,r,z):
        return frame(-12.57+r*cos(a), -24.85+r*sin(a), z)
    for i in range(33):
        a = pi+.34-i*.033
        b = a-.033
        z = 5.42+(i+1)*(LOW-5.42)/33
        for rad,outer,lo,hi,mat in ((15.93,19.02,z-.24,z,'Walk'),
                                      (15.75,15.93,z-.38,z+.81,'Building'),
                                      (19.02,19.21,z-.38,z+.81,'Building')):
            pts = [arc(angle,r,level) for level in (lo,hi)
                   for angle,r in ((a,rad),(b,rad),(b,outer),(a,outer))]
            detail(mat,pts,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    # Bridge the returns between the winding stair and both terrace slabs.
    box('Walk',-30.64,-24.71,-31.56,-29.38,5.24,5.42)
    box('Walk',-26.52,-18.14,-14.03,-11.38,LOW-.2,LOW+.09)
    # Tall shrubs in the two long beds and the rounded southern garden.
    for i,(u,v) in enumerate(((-10,-28.9),(-15,-21.4),(-12,-35.),(-4.7,9.31),
                               (5.3,9.31),(17.,9.31),(24.2,9.31),(44.,31.3),
                               (39.6,-12.36),(46.,-12.4),(5.,-14.5),(20.,-14.5))):
        _column(detail,frame,u,v,0,0,LOW+.41,LOW+2.36,.081)
        for j in range(9):
            a = 2.4*j+i
            cx = u+.665*cos(a)
            cy = v+.665*sin(a)
            cz = LOW+2.39+.53*sin(j*2.55)
            pts = [frame(cx,cy,cz-.71),frame(cx,cy,cz+.82)]
            pts.extend(frame(cx+.87*cos(k*pi/4),cy+.87*sin(k*pi/4),cz+.21*(-1)**k)
                       for k in range(8))
            detail('Leaf'+str((i+j)%4),pts,[(1,k+2,(k+1)%8+2) for k in range(8)]
                   + [(0,(k+1)%8+2,k+2) for k in range(8)])


def _understorey(frame,component):
    # The open band below each tower and the long facade recession follow
    # the 3F plan. The setback depths here are estimates.
    for a,b in _sides(A):
        f = _Face(component,frame,a,b)
        n = max(1,round(f.w/1.6))
        f.panel('Pane3',0,f.w,LOW+.026,SOFFIT,-1.17)
        for i in range(n):
            x = i*f.w/n
            f.box('Steel',x,x+.064,LOW+.03,SOFFIT,-1.23,-1.085)
        for j in range(round(f.w/7.1)):
            u = (j+.45)/round(f.w/7.1)
            _column(component('Detail'),frame,a[0]*(1-u)+b[0]*u,a[1]*(1-u)+b[1]*u,
                    0,0,LOW+.026,SOFFIT,.37)
    lower = _clip(B,False)
    for a,b in _sides(lower):
        f = _Face(component,frame,a,b)
        f.panel('Pane3',0,f.w,LOW+.026,SOFFIT,-.69)
        for i in range(max(1,round(f.w/1.54))):
            x = f.w*i/max(1,round(f.w/1.54))
            f.box('Alu',x,x+.067,LOW+.029,SOFFIT,-.78,-.54)
    def inclined(u,v,z):
        return frame(u*.8660254-v*.5,u*.5+v*.8660254,z)
    for d in (22.6,32.6,41.1,46.2):
        _column(component('Detail'),inclined,-61.8,d,0,0,PAVEMENT,SOFFIT,.81,True)
    _column(component('Detail'),inclined,-61.8,46.2,-3.06,0,PAVEMENT,SOFFIT,.8,True)
    for d in (22.4,32.5,43.9):
        _column(component('Detail'),inclined,-55.9,d,0,0,PAVEMENT,SOFFIT,.72,True)


def build(obj,component,h,batches):
    """Rebuild this owner's envelope. Retain prior RoofStudy fittings."""
    key = obj.name
    assert key=='B_11853' and abs(h-A_CORE)<.001
    for k in list(batches):
        if k[0]==key and k[1] in ('Facade','Trim','Glazing','Elevation','Entry','Equipment','Roof'):
            del batches[k]
    def frame(u,v,z):
        dx,dy = xy(u,v)
        return obj.location.x+dx,obj.location.y+dy,z
    lower = _body(obj,component,frame)
    _podium(lower,component,frame)
    _tower(A,LEVELS_A,component,frame)
    _tower(B,LEVELS_B,component,frame)
    for ring,low,high in ((CAP_A,A_ROOF,A_CORE),(CAP_B,B_ROOF,B_CORE)):
        for a,b in _sides(ring):
            f = _Face(component,frame,a,b)
            f.panel('PearlWhite',0,f.w,low+.03,high,.045)
            f.box('Alu',0,f.w,high-.16,high,.044,.244)
            for j in range(16):
                f.box('Zinc',.87,f.w-.87,low+1.04+.14*j,low+1.106+.14*j,.051,.119)
    _understorey(frame,component)
    _garden(frame,component)
    obj['extra_walls'] = 2
    obj['profile'] = 'sangsang'
    obj['document'] = 'https://petty987.tistory.com/210'
    obj['podium_estimate_m'] = LOW
    obj['tower_a_roof_m'] = A_ROOF
    obj['tower_b_roof_m'] = B_ROOF
