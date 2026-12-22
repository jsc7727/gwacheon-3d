"""D Tech Tower Gwacheon. Lower terraces fit the municipal footprint folds.

Use this module in the GIS validators too. Only build() depends on Blender.
Heights and transitions are visual estimates from the second-storey plan,
aerial comparisons and project photographs. Each tower keeps its original
footprint, ground reference and register height.
"""
from math import hypot

# Local EPSG:5186 metres, relative to the surveyed centroid of each polygon.
# Chords follow existing triangulation edges 4 -> 77 and 17 -> 15.
SEAM_POINTS = {
    'B_11551': ((12.836, -4.076), (34.129, 21.065)),
    'B_11552': ((33.380, -14.427), (9.544, 4.308)),
}
LOW = 9.2


def is_low(key, x, y):
    """True on the roof of the low wing. Accept floats and NumPy arrays."""
    (a, b), (c, d) = SEAM_POINTS[key]
    dx, dy = c - a, d - b
    # The long east edge of 11551 continues south of the split and has a
    # slight kink. The infinite chord alone would cut through that tower.
    low = (x-a)*dy - (y-b)*dx > .002*hypot(dx,dy)
    if key == 'B_11551':
        low = low & (((x-a)*dx + (y-b)*dy) >= -.002*hypot(dx,dy))
    return low


def _split(obj, h, component, finish):
    """Re-use every cap triangle and bottom edge of the surveyed solid."""
    from mathutils import Vector
    key, mesh = obj.name, obj.data
    verts = [v.co.copy() for v in mesh.vertices]
    def closest(p):
        anchor = Vector((*p, h))
        i = min(range(len(verts)), key=lambda i: (verts[i]-anchor).length)
        assert (verts[i]-anchor).length < .002, (key, p)
        return i
    first, last = map(closest, SEAM_POINTS[key])
    chord = {first, last}
    joint = {}
    for idx in (first, last):
        joint[idx] = len(verts)
        v = verts[idx].copy()
        v.z = LOW
        verts.append(v)
    low = {i for i, v in enumerate(verts[:-2])
           if v.z > .01 and i not in chord and is_low(key, v.x, v.y)}
    for i in low:
        verts[i].z = LOW
    faces, walls, split = [], [], 0
    roof = component('Roof')
    for face in mesh.polygons:
        f = tuple(face.vertices)
        if face.normal.z < -.99:
            faces.append(f)
            continue
        lower = bool(low.intersection(f))
        if face.normal.z > .99:
            assert len(f) == 3
            if chord.issubset(f):
                split += 1
            if lower:
                assert set(f) <= low | chord
                f = tuple(joint.get(i, i) for i in f)
            faces.append(f)
            level = LOW if lower else h
            assert all(abs(verts[i].z-level)<.001 for i in f)
            roof('Paving' if lower else finish, [
                (verts[i].x+obj.location.x, verts[i].y+obj.location.y, level+.021)
                for i in f])
            continue
        a, b, c, d = f
        assert verts[a].z < .01 and verts[b].z < .01 and abs(face.normal.z) < .001
        walls.append((verts[a], verts[b], lower, False))
        if lower:
            assert {c, d} <= low | chord
            faces.append((a, b, joint.get(c, c), joint.get(d, d)))
        elif c in joint:
            # Share a true vertical edge with the lower wall at each corner
            # rather than a T-junction spanning two overlapping edges.
            k = joint[c]
            faces.extend(((a,b,k),(a,k,d),(d,k,c)))
        elif d in joint:
            k = joint[d]
            faces.extend(((a,b,k),(b,c,k),(k,c,d)))
        else:
            faces.append(f)
    assert split == 2, 'Roof topology changed at '+key
    faces.append((joint[first],joint[last],last,first))
    walls.append((verts[first], verts[last], False, True))
    mesh.clear_geometry()
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj['terrace_estimate_m'] = LOW
    obj['terrace_basis'] = '주동 지상 15층. 낮은 날개는 항공영상과 지상 2층 도면, 준공 사진을 참고한 추정.'
    return walls


class _Wall:
    def __init__(self, obj, a, b, component):
        from mathutils import Vector
        self.key = obj.name
        self.mid = (a+b)/2
        self.w = hypot(b.x-a.x, b.y-a.y)
        u, v = (b.x-a.x)/self.w, (b.y-a.y)/self.w
        self.normal = Vector((v, -u, 0))
        x0, y0 = a.x+obj.location.x, a.y+obj.location.y
        self.point = lambda x,y,z: (x0+x*u-y*v, y0+x*v+y*u, z)
        self.skin = component('Facade')
        self.trim = component('Trim')
        self.glass = component('Glazing')

    def panel(self, mat, a, b, lo, hi, d, submit=None):
        if b <= a or hi <= lo:
            return
        (submit or self.skin)(mat, [self.point(x,-d,z) for x,z in
                                    ((a,lo),(b,lo),(b,hi),(a,hi))])

    def box(self, mat, a, b, lo, hi, near, far):
        from architecture import block
        if b>a and hi>lo:
            block(self.trim, mat, self.point, a,b,-far,-near,lo,hi)


def _tower(wall, h, seam, component, obj):
    import elevations
    w, n, base = wall.w, wall.normal, LOW if seam else 0.
    if w < 1.25:
        wall.panel('PearlWhite', 0,w,base,h,.027)
        return False
    if (wall.key == 'B_11551' and not seam and
            elevations.applies('dtech', n, w, wall.mid)):
        # Preserve the dedicated northeast street survey and its stepped pin
        # cadence. The newly exposed inner elevation is a different surface.
        bay = elevations.Bay(obj.name, component, lambda x,y,z: wall.point(x+w/2,y,z),
                             w,h,15,n,wall.mid)
        bay.render({'style':'dtech'})
        return True

    # In the DL E&C completed view, the two courtyard faces carry
    # different panels of vertical fins over blue horizontal ribbons.
    north = wall.key == 'B_11551'
    court = (north and n.x > .70 and n.y < -.47) or (
             not north and n.x > .54 and n.y > .68)
    count = max(1,round(w/(1.48 if court else 2.2)))
    pitch = w/count
    wall.panel('Steel',0,w,base,h,.035)
    wall.box('Frame',0,w,h-.22,h,.02,.36)
    for j in range(2 if seam else 0,15):
        z = max(j*h/15, base)
        t = (j+1)*h/15
        for i in range(count):
            x = pitch*i
            mat = 'Pane3' if j < 2 else ('Pane1' if j > 9 else 'Pane0')
            if (i*7 + j*5) % 13 < 2:
                mat = 'Smoked'
            wall.panel(mat,x+.046,x+pitch-.046,z+.14,t-.31,.074)
            if (3*i+7*j)%11 in (1,3,8):
                wall.panel('Blind',x+.052,x+pitch-.052,t-1.16,t-.33,.09,wall.glass)
            wall.panel('Steel',x+.035,x+pitch-.035,z+1.24,z+1.298,.11,wall.glass)
        band = 'Frame'
        depth = .31
        thickness = .34
        if court:
            band = 'Teal' if (not north or seam or j in (0,1)) else 'PearlWhite'
            depth = .143
            thickness = .87 if not north or seam else 1.14
        wall.box(band,0,w,t-thickness,t-.055,.039,depth)
        wall.box('Alu',0,w,t-.082,t,.046,depth+.039)
        if j == 0:
            wall.panel('Stone',0,w,.01,.39,.122)
    for i in range(count+1):
        x = min(w-.105,max(.105,i*pitch))
        lo, hi = base+.27,h-.17
        if court:
            if north:
                if not seam and x<w*.39:
                    continue
                lo, hi = h*3/15,h*12/15
            else:
                u = wall.mid.x*.788011-wall.mid.y*.615661 + w/2-x
                lo = max(base+.1,h*(2 if -31.6<u<-18.3 else 10)/15)
        elif i%2:
            continue
        # Keep the thin edge of the court-side fins visible at grazing angles.
        half, depth = (.083,.36) if court else (.106,.645)
        wall.box('Frame',x-half,x+half,lo,hi,.071,depth)
    return False


def _terrace_wall(wall):
    """White two-level ribbons, recessed glazing and the open roof rail."""
    from math import pi, cos, sin
    w = wall.w
    bays = max(1,round(w/1.62))
    width = w/bays
    wall.panel('Shade',0,w,0,LOW,.037)
    for j in range(2):
        z = j*LOW/2
        top = z+LOW/2
        for i in range(bays):
            x = i*width
            wall.panel('Pane3' if j == 0 else 'Pane1',x+.038,x+width-.038,z+.14,top-.52,.069)
            wall.box('Alu',x,x+.05,z+.16,top-.48,.055,.149)
            wall.panel('Steel',x,x+width,z+1.18,z+1.253,.151,wall.glass)
            if i%3 == 1:
                wall.panel('Blind',x+.071,x+width-.058,top-1.13,top-.56,.15,wall.glass)
        # Follow the fine segments of the rounded GIS corner as well.
        depth = .49 if w<2.2 else .88
        wall.box('PearlWhite',0,w,top-.55,top-.026,.025,depth)
        wall.box('Frame',0,w,top-.123,top,.04,depth+.04)
        if w>4:
            wall.box('Alu',0,w,top-.624,top-.55,.05,depth-.02)
    wall.box('Stone',0,w,.026,.29,.049,.194)
    if w>3.4:
        # Round piers at the two storeys. Keep the projecting curved corners
        # uninterrupted where successive footprint segments are very short.
        m = max(1,round(w/5.9))
        for i in range(m):
            x = (i+.5)*w/m
            for z in (0.,LOW/2):
                ring = [wall.point(x+.22*cos(a*pi/8),-.53+.22*sin(a*pi/8),height)
                        for height in (z+.028, z+LOW/2-.55) for a in range(16)]
                wall.trim('Frame', ring, [(k,(k+1)%16,(k+1)%16+16,k+16) for k in range(16)])
    wall.box('Frame',0,w,LOW,LOW+.25,-.135,.17)
    for dz in (.43, .71, 1.1):
        wall.box('Alu',0,w,LOW+dz,LOW+dz+.042,-.012,.049)
    for i in range(max(1,round(w/1.36))):
        x = i*w/max(1,round(w/1.36))
        wall.box('Steel',x,x+.05,LOW+.2,LOW+1.14,-.024,.045)


def _marker(detail, frame):
    """Visible white ring and crossbars on the rounded eastern terrace.

    The marking can be seen in DL E&C's completion photo. Reproduce only
    its appearance. Its use and exact diameter are not established.
    """
    from math import pi, sin, cos
    from architecture import block
    def point(r, i, z):
        return frame(r*cos(i*pi/32), r*sin(i*pi/32), z)
    for i in range(64):
        detail('PearlWhite', [point(4.38,i,.031), point(4.38,i+1,.031),
                              point(4.38,i+1,.7), point(4.38,i,.7)])
        detail('Frame', [point(4.38,i,.7), point(4.38,i+1,.7),
                         point(4.04,i+1,.7), point(4.04,i,.7)])
        detail('Zinc',[frame(0,0,.693),point(4.04,i,.693),point(4.04,i+1,.693)])
    for x in (-1.63, 1.12):
        block(detail,'Frame',frame,x,x+.51,-2.49,2.49,.694,.714)
    block(detail,'Frame',frame,-1.12,1.12,-.247,.247,.694,.714)


def _terrace(obj, component):
    """Bands of walking surface and planters within the inset roof limits.

    The larger mapped planting areas are assembled separately in RoofStudy.
    Keep the path stones below the planting beds, with no cover over them.
    """
    from architecture import block
    from math import cos, sin, pi, radians
    detail = component('Detail')
    def frame(cx,cy,angle):
        dx,dy = cos(radians(angle)),sin(radians(angle))
        return lambda x,y,z: (obj.location.x+cx+x*dx-y*dy,
                              obj.location.y+cy+y*dx+x*dy, LOW+z)
    def path(p, start, end, y, width):
        n = max(1, round((end-start)/1.35))
        for i in range(n):
            a = start+i*(end-start)/n
            b = start+(i+1)*(end-start)/n
            for j in range(2):
                y0 = y+(j-1)*width/2
                block(detail,'Plaza',p,a+.014,b-.014,y0+.014,y0+width/2-.014,.022,.048)
    def planter(p,start,end,y):
        block(detail,'PearlWhite',p,start,end,y-.62,y+.62,.025,.426)
        block(detail,'Earth',p,start+.091,end-.091,y-.52,y+.52,.426,.475)
        # Species, shrub count and precise positions are illustrative.
        n = max(2, round((end-start)/1.18))
        for j in range(n):
            x = start+(j+.5)*(end-start)/n
            height = .92+.12*sin(j*2.17)
            pts = [p(x,y,.43),p(x,y,height+.22)]
            for k in range(8):
                a = k*pi/4
                pts.append(p(x+.61*cos(a),y+.49*sin(a),height-.14+.09*(-1)**k))
            faces = [(1,k+2,(k+1)%8+2) for k in range(8)]
            faces += [(0,(k+1)%8+2,k+2) for k in range(8)]
            detail('Leaf'+str(j%4),pts,faces)

    if obj.name == 'B_11551':
        p = frame(0,0,-38)
        path(p, 16.5, 54, 11.9, 2.94)
        path(p, 17.7, 51.5, 29.93, 2.44)
        path(frame(0,0,52), 13.55, 28.66, -26.2, 2.75)
        planter(p,19.5,30.8,7.4)
        planter(p,34.8,48.3,7.4)
        planter(p,21.6,37.7,33.91)
        _marker(detail,frame(61,-14.6,-38))
    else:
        p = frame(23.,34.,83)
        # Narrow the paved runs at the angled NE setback. The mapped
        # planter occupies the central 40 x 11 m of this tapered wing.
        path(p,-21.8,12.,-6.71,1.94)
        path(p,12.,16.4,-6.15,1.0)
        path(p,16.4,19.,-5.85,.46)
        path(p,-19.5,-10.,6.03,.78)
        path(p,-10.,-5.,5.77,.29)
        path(p,-5.,.2,6.17,1.06)
        path(p,.2,20.1,6.81,1.94)
        path(frame(0,0,0),16.4,31.,10.55,2.54)
        path(frame(0,0,0),12.63,29.16,56.15,2.26)
        planter(frame(0,0,0),20.4,30.6,4.73)
        planter(frame(0,0,0),20.4,30.6,7.63)


def build(obj, component, h, batches):
    """Run after the common façade pass, before terrain placement."""
    key = obj.name
    assert key in SEAM_POINTS and abs(h-68.89) < .001
    finish = 'Roof1'
    for part in list(batches):
        owner, layer, material = part
        if owner != key:
            continue
        if layer == 'Roof':
            finish = material
        if layer in {'Roof','Glazing','Facade','Trim','Elevation','Entry','Equipment'}:
            del batches[part]
    walls = _split(obj,h,component,finish)
    observed = 0
    for a,b,lower,seam in walls:
        wall = _Wall(obj,a,b,component)
        if lower:
            _terrace_wall(wall)
        else:
            observed += _tower(wall,h,seam,component,obj)
    if key == 'B_11551':
        assert observed > 0
        obj['extra_walls'] = observed
    _terrace(obj, component)
