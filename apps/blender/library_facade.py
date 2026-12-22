"""B_3171, 중앙로 24. Read with packages/gis/library-review.json.

The library's municipal polygon represents the upper curtain wall. The
archive photographs show the NW reading room, columns and stair below it.
Use the measured perimeter as the plinth perimeter and roof projection.
All other dimensions including the roof split are visual estimates.
"""
from math import cos, sin, pi, hypot, radians

from architecture import block

DECK = .12
SOFFIT = 8.42
ROOF = 20.8
NAME = '과천시정보과학도서관'
# The GIS polygon has a 1.66 m return on its NE side. Keep that return.
BASE = (9, 8, 4, 3, 5, 11)
SLAB = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (0, 4, 5)]
# Recess around a single rectangular roof core. Indices 6:10 run CCW.
TERRACE = [(0, 1, 7), (0, 7, 6), (1, 2, 8), (1, 8, 7),
           (2, 3, 9), (2, 9, 8), (3, 4, 9), (4, 5, 9),
           (5, 0, 6), (5, 6, 9)]
CORE = [(30.45, 3.0), (39.72, 3.0), (39.72, 27.2), (30.45, 27.2)]


def _shell(obj, corners, frame, h, detail, roof):
    """Same six foundation edges and six roof corners as the source GIS."""
    mesh = obj.data
    world = [(*pt, level) for level in (0., DECK, SOFFIT, ROOF) for pt in corners]
    world.extend(frame(x, y, ROOF) for x, y in CORE)
    # Step the mechanical bay down so the tops of the service units also
    # stay within the 28.2 m register envelope. The split is an estimate.
    world.extend(frame(x, y, h if i < 2 else h-.51) for i, (x, y) in enumerate(CORE))
    for z in (h, h-.51):
        world.extend([frame(30.45, 22.78, z), frame(39.72, 22.78, z)])
    faces = [f[::-1] for f in SLAB]
    for i in range(6):
        j = (i + 1) % 6
        faces.append((i, j, j + 6, i + 6))
        # The deep openings in the SW wall are built by _front.
        if i != 0:
            faces.append((12 + i, 12 + j, 18 + j, 18 + i))
    faces.extend([(24, 25, 29, 28), (26, 27, 31, 30),
                  (25, 26, 30), (25, 30, 35), (25, 35, 33), (25, 33, 29),
                  (27, 24, 31), (24, 34, 31), (24, 32, 34), (24, 28, 32),
                  (35, 34, 32, 33)])
    faces.extend(tuple(18 + i for i in f) for f in TERRACE)
    faces += [(28, 29, 33, 32), (34, 35, 30, 31)]
    # Distinct soffit and paved plinth materials leave the arcade genuinely open.
    detail('Paving', world[6:12], SLAB)
    detail('PearlWhite', world[12:18], [f[::-1] for f in SLAB])
    roof('Roof0', [(x, y, z + .02) for x, y, z in world[18:28]], TERRACE)
    mesh.clear_geometry()
    mesh.from_pydata([(x - obj.location.x, y - obj.location.y, z) for x, y, z in world],
                     [], faces)
    mesh.update()


def _curtain(skin, frame, n, w, levels, omit=None, *, vents=False):
    """Horizontal clear, dark and spandrel bands in a narrow metal grid."""
    pitch = w / n
    for col in range(n):
        x = col * pitch
        for row, (lo, hi) in enumerate(zip(levels, levels[1:])):
            if omit and omit(col, row):
                continue
            def pane(material, l, r, a, b, bottom, top):
                skin(material, [frame(l, bottom, a), frame(r, bottom, a),
                                frame(r, top, b), frame(l, top, b)])
            pane('Graphite', x, x + pitch, lo, hi, -.036, -.036)
            mat = ('Pane1', 'Pane3', 'Pane0', 'Smoked')[row % 4]
            a, b = x + .031, x + pitch - .031
            opened = vents and row in (2, 6) and col % 3 == 1
            pane(mat, a, b, lo + .027, hi - .027, -.17 if opened else -.058, -.058)
            if opened:
                pane('Alu', a, b, lo, lo + .052, -.172, -.171)


def _cylinder(submit, frame, mat, x, y, radius, lo, hi, steps=24):
    pts = [frame(x + radius * cos(i * 2*pi/steps), y + radius * sin(i * 2*pi/steps), z)
           for z in (lo, hi) for i in range(steps)]
    sides = [(i, (i+1) % steps, (i+1) % steps + steps, i + steps) for i in range(steps)]
    cap = [(steps, steps + i, steps + i + 1) for i in range(1, steps-1)]
    submit(mat, pts, sides + cap)


def _front(skin, detail, sign, frame, width):
    from fieldwork import lettering
    levels = [SOFFIT, 10.39, 10.98, 13.28, 13.9, 14.92, 15.46, 17.92, 19.65, ROOF]
    # Photo references show a slot under the first letters, square tree court
    # and a projecting shade over the smaller southeast balcony.
    voids = [(1, 4, 6, 7), (20, 25, 2, 7), (31, 34, 2, 3)]
    def hole(c, r):
        return any(i <= c < j and k <= r < l for i, j, k, l in voids)
    _curtain(skin, frame, 36, width, levels, hole)
    def box(mat, *args):
        block(detail, mat, frame, *args)
    for i, j, k, l in voids:
        x, end, z, top = width*i/36, width*j/36, levels[k], levels[l]
        setback = 1.65 if i == 20 else 1.22
        box('Stone', x, end, setback, setback + .12, z, top)
        for a in (x, end - .15):
            box('Alu', a, a + .15, -.14, setback, z, top)
        for a in (z, top - .15):
            box('Alu', x + .15, end - .15, -.14, setback, a, a + .15)
        if i == 20:
            # Planting is visible inside this recess in the architect's picture.
            box('Concrete', end - 2.8, end - .32, .12, 1.19, z + .15, z + .6)
            box('Bark', end - 1.42, end - 1.31, .59, .71, z + .6, z + 2.4)
            for s in range(26):
                angle = 2.4*s
                bx, by = end - 1.48 + .91*cos(angle), .72 + .24*sin(angle)
                bz = z + 2.18 + .39*sin(2.5*angle) + (bx-end+1.48)*.27
                r = .39 + .13*cos(3*angle)
                pts = [frame(bx, by, bz-.34), frame(bx, by, bz+.45)]
                pts.extend(frame(bx + r*cos(a*pi/3), by + r*sin(a*pi/3), bz + .14*(-1)**a)
                           for a in range(6))
                top = [(1, i+2, (i+1)%6+2) for i in range(6)]
                bottom = [(0, (i+1)%6+2, i+2) for i in range(6)]
                detail('Leaf'+str(s%3), pts, top + bottom)
        else:
            for a in (z + .41, z + .8, z + 1.06):
                box('Steel', x + .15, end - .15, .08, .135, a, a + .045)
    box('Alu', 44.35, width + 1.33, -1.76, .04, 13.21, 13.41)
    box('PearlWhite', 48.93, 49.11, -.96, -.01, 15.46, ROOF + 1.21)
    box('Alu', -.08, width + .08, -.16, .2, ROOF - .013, ROOF + .19)
    lettering(sign, frame, NAME, 'Frame', 12.45, 18.91, .27, 15.94, 1.36)
    # The front glazing below the overhang stops at the open circular court.
    _curtain(skin, lambda x, y, z: frame(31.2 + x, y, z), 16, width - 31.2,
             [DECK, 2.35, 3.91, 5.57, 7.27, SOFFIT])
    box('Concrete', 28.64, 31.2, -.17, 4.81, DECK, SOFFIT)
    box('Alu', 31.2, 40.96, -3.15, .12, 7.6, 7.85)
    for a in (32.03, 33.84, 35.65, 37.46, 39.27):
        box('Steel', a, a + .092, -.32, -.074, DECK, 3.75)
    for z in (.18, 3.69):
        box('Steel', 32.03, 39.36, -.32, -.074, z, z + .08)
    for x in (35.36, 35.92):
        box('Alu', x, x + .056, -.53, -.31, 1.05, 1.63)


def _court(skin, detail, frame, walls):
    # Curved exposed-concrete wall with the terrace and upper windows recessed.
    cx, cy, radius = 13.9, 15.2, 13.22
    _cylinder(detail, frame, 'Concrete', cx, cy, radius, DECK, 5.11, 80)
    _cylinder(detail, frame, 'Alu', cx, cy, radius + .055, 5.11, 5.22, 80)
    _cylinder(detail, frame, 'Walk', cx, cy, radius - .07, 5.22, 5.27, 80)
    for i in range(64):
        a = 2*pi*i/64
        def edge(x, y, z):
            return frame(cx - x*sin(a) + (radius-y)*cos(a),
                         cy + x*cos(a) + (radius-y)*sin(a), z)
        block(detail, 'Graphite', edge, -.055, .055, -.19, .025, 4.95, 5.12)
    # Horizontal board joints on the curved cast concrete.
    for i in range(80):
        a, b = 2*pi*i/80, 2*pi*(i+1)/80
        for j in range(1, 6):
            level = DECK + j*(5.11-DECK)/6
            detail('Alu', [frame(cx + (radius+.009)*cos(t), cy + (radius+.009)*sin(t), z)
                           for t,z in ((a,level),(b,level),(b,level+.019),(a,level+.019))])
    for x, y in ((.79, .81), (24.34, .81), (1.04, 29.13), (24.4, 29.13), (13.9, 15.2)):
        _cylinder(detail, frame, 'PearlWhite', x, y, .47, DECK, SOFFIT)
        for h in (2.24, 4.34, 6.44):
            _cylinder(detail, frame, 'Alu', x, y, .476, h, h + .032)
    # Recessed eastern half of the court, looking through the pilotis.
    block(detail, 'Shade', frame, 15.94, 31.24, 6.2, 24.59, 5.27, SOFFIT)
    _curtain(skin, lambda x, y, z: frame(15.94+y, 24.59-x, z), 12, 18.39,
             [5.27, 7.34, SOFFIT])
    _curtain(skin, lambda x, y, z: frame(15.94+x, 6.2+y, z), 10, 15.30,
             [5.27, 7.34, SOFFIT])
    levels = [SOFFIT, 10.39, 10.98, 13.28, 13.9, 14.92, 15.46, 17.92, 19.65, ROOF]
    for i, (wall, w) in enumerate(walls[1:], 1):
        if w < 2:
            continue
        _curtain(skin, wall, round(w/1.55), w, levels, vents=i in (2, 4))
        block(detail, 'Alu', wall, 0, w, -.11, .18, ROOF - .025, ROOF + .19)
        if i in (1, 2):
            _curtain(skin, wall, round(w/1.55), w, [DECK, 2.54, 4.03, 5.52, 7.35, SOFFIT])
        if i == 4:
            _curtain(skin, wall, 7, 10.5, [2.57, 4.43, 6.82, SOFFIT])
            block(detail, 'Concrete', wall, 0, 10.5, 0, .14, DECK, 2.57)


def _stairs(skin, detail, sign, frame):
    """NW lift and alternating concrete flights, outside of the GIS plate."""
    from fieldwork import lettering
    def box(mat, *args):
        block(detail, mat, frame, *args)
    def west(x, y, z):
        return frame(-5.8 + y, 13.0 - x, z)
    box('Steel', -5.8, -2.85, 10.15, 13., -.29, 24.02)
    box('Alu', -5.93, -2.72, 10.01, 13.14, 24.02, 24.19)
    levels = [23.94*i/13 for i in range(14)]
    _curtain(skin, west, 3, 2.85, levels)
    _curtain(skin, lambda x, y, z: frame(-5.8+x, 10.15+y, z), 3, 2.95, levels)
    _curtain(skin, lambda x, y, z: frame(-2.85-x, 13.-y, z), 3, 2.95, levels)
    block(detail, 'Blue', west, .31, 1.22, -.205, -.06, 14.08, 22.51)
    for i, char in enumerate(NAME):
        lettering(sign, west, char, 'Frame', .765, 22.03 - .835*i, .259, .77, .74)
    box('Concrete', -5.8, -3.03, 2.10, 2.49, -.29, ROOF + .19)
    # Both opposing runs are visible through the open stair from the NW.
    for start, end in ((2.49, 3.52), (8.69, 9.73)):
        box('Concrete', -4.62, -4.35, start, end, -.29, ROOF + .18)
    # Four flights in each direction. The exact step count is inferred.
    for i in range(9):
        z = .19 + i * (ROOF - .19) / 8
        y = 2.46 if i % 2 == 0 else 8.62
        box('Concrete', -5.8, -3.03, y, y + 1.53, z - .175, z)
        for j in range(6):
            box('Steel', -5.804, -5.76, y, y + 1.53, z+.13+j*.17, z+.16+j*.17)
        for dy in (.04, .76, 1.48):
            box('Steel', -5.788, -5.738, y+dy-.025, y+dy+.025, z, z+1.06)
        if i % 2 == 0:
            box('Concrete', -3.05, .13, y, y + 1.53, z - .19, z)
            for yy in (y, y + 1.47):
                for j in range(4):
                    box('Steel', -3.02, .12, yy, yy + .05, z+.24*j+.22, z+.24*j+.27)
                for x in (-2.98, -1.6, -.12):
                    box('Steel', x, x + .055, yy, yy + .066, z, z+1.01)
        if i == 8:
            break
        x0, x1 = (-5.79, -4.63) if i % 2 else (-4.33, -3.035)
        def flight(x, y, rise):
            return frame(x, y, z + rise + (8.62-y if i % 2 else y-3.99) * (ROOF-.19)/(8*4.63))
        block(detail, 'Concrete', flight, x0, x1, 3.99, 8.62, -.212, -.02)
        for n in range(15):
            yy = 3.99 + n*4.63/15
            high = z + (15-n if i % 2 else n+1) * (ROOF-.19)/120
            box('PearlWhite', x0, x1, yy, yy+4.63/15, high-.21, high)
        outer = x0 + .054 if i % 2 else x1 - .063
        for j in range(6):
            block(detail, 'Steel', flight, outer, outer+.033, 3.99, 8.62, .19+j*.17, .22+j*.17)
        for j in range(5):
            yy = 4.02 + j*(4.55/4)
            block(detail, 'Steel', flight, outer, outer+.044, yy, yy+.043, 0., 1.11)


def _rooftop(skin, detail, frame, h):
    """Roof walk, two discrete optical structures and a screened service core."""
    def box(mat, *args):
        block(detail, mat, frame, *args)
    def drum(mat, x, y, r, lo, hi):
        _cylinder(detail, frame, mat, x, y, r, lo, hi, 48)
    # Circular skylight over the reading room. AURUM shows the radial
    # framing from inside and the dividing line also reads in aerial views.
    x, y = 11.05, 16.3
    drum('Concrete', x, y, 6.37, ROOF+.02, 21.62)
    drum('Alu', x, y, 6.17, 21.62, 21.82)
    drum('Wave', x, y, 6.04, 21.82, 21.931)
    drum('Frame', x, y, .42, 21.931, 22.071)
    for i in range(12):
        a = radians(70 + 15*i)
        def rib(u, v, z):
            return frame(x+u*cos(a)-v*sin(a), y+u*sin(a)+v*cos(a), z)
        w = .32 if i == 0 else .038
        block(detail, 'Zinc' if i == 0 else 'PearlWhite', rib, -6.06, 6.06, -w, w,
              21.932, 22.095 if i == 0 else 21.988)
    # Small raised observatory above the southern roof terrace.
    x, y, r = 25.52, 7.22, 1.75
    box('Zinc', x-2.8, x+2.8, y-2.53, y+2.53, ROOF+.02, 22.06)
    box('Alu', x-2.89, x+2.89, y-2.63, y+2.63, 22.06, 22.21)
    drum('PearlWhite', x, y, r, 22.21, 23.37)
    drum('Steel', x, y, r+.08, 23.37, 23.54)
    for i in range(32):
        mat = 'Alu' if i in (7, 8, 23, 24) else 'Frame'
        def meridian(j, k):
            a, b = j*pi/16, k*pi/16
            return frame(x+r*cos(a)*cos(b), y+r*sin(a)*cos(b), 23.54+r*sin(b))
        for k in range(8):
            arc = [meridian(i,k), meridian(i+1,k), meridian(i+1,k+1)]
            if k < 7:
                arc.append(meridian(i,k+1))
            detail(mat, arc)
    # The register height belongs to the high central mass. The upper
    # window rows mirror the narrow steel-framed core in the SW photo.
    _curtain(skin, lambda a, b, z: frame(32.96+a, 3.+b, z), 6, 6.76,
             [ROOF, 21.82, 23.96, 24.62, 26.99, h-.08])
    for j in range(6):
        box('Alu', 30.45, 32.95, 2.963, 3.01, ROOF + j*1.18, ROOF + j*1.18 + .023)
    for i in range(13):
        box('Earth', 30.32, 30.45, 13.34, 24.71, 24.13+i*.235, 24.21+i*.235)
    for x0 in (31.03, 34.15, 37.26):
        box('Steel', x0, x0 + 1.63, 23.21, 26.21, h-.51, h-.17)
        for yy in (24., 25.41):
            drum('Graphite', x0+.815, yy, .61, h-.17, h-.105)
    # Long canopy with regularly spaced exposed concrete supports.
    box('Walk', .62, 30.44, 7.99, 10.16, ROOF+.028, 20.93)
    box('Concrete', .32, 30.44, 7.87, 10.31, 23.34, 23.62)
    for i in range(8):
        a = 1.04+4.1*i
        box('Concrete', a, a+.23, 8.08, 9.05, 20.93, 23.34)
    for ya in (7.85, 10.23):
        for j in range(5):
            box('Steel', .68, 30.44, ya, ya+.052, 21.18+j*.18, 21.22+j*.18)
        for j in range(20):
            a = .71+j*1.553
            box('Steel', a, a+.052, ya, ya+.057, 20.83, 21.98)
    box('Lawn', 41.17, 52.63, 5.14, 18.81, ROOF+.026, 20.99)
    detail('PearlWhite', [frame(42.1, 19.44, 20.94), frame(53.31, 19.44, 21.18),
                          frame(53.31, 29.61, 20.94)])


def build(obj, component, h):
    """Replace the generic facade once, before ground.conform is called."""
    assert obj.name == 'B_3171' and abs(h-28.2) < .001
    mesh = obj.data
    assert len(mesh.vertices) == 12
    corners = [(mesh.vertices[i].co.x + obj.location.x, mesh.vertices[i].co.y + obj.location.y)
               for i in BASE]
    walls = []
    for (x, y), (x1, y1) in zip(corners, corners[1:] + corners[:1]):
        width = hypot(x1-x, y1-y)
        dx, dy = (x1-x)/width, (y1-y)/width
        def frame(u, v, z, x=x, y=y, dx=dx, dy=dy):
            return x+u*dx-v*dy, y+u*dy+v*dx, z
        walls.append((frame, width))
    front, width = walls[0]
    assert 55.53 < width < 55.55 and 1.65 < walls[3][1] < 1.69
    assert abs(corners[0][0]-608.093) < .002 and abs(corners[0][1]-740.607) < .002
    skin, detail, sign = component('Facade'), component('Detail'), component('Sign')
    _shell(obj, corners, front, h, detail, component('Roof'))
    _front(skin, detail, sign, front, width)
    _court(skin, detail, front, walls)
    _stairs(skin, detail, sign, front)
    _rooftop(skin, detail, front, h)
    obj['profile'] = 'library'
    obj['main_roof_estimate_m'] = ROOF
    obj['roof_note'] = '원형 채광부와 남측 관측 돔을 구분했다. 옥탑 포함 28.2m이며 부품 치수는 추정이다.'
    obj['design_reference'] = 'https://www.aurum.re.kr/Bits/BuildingDoc.aspx?mm=4&num=616&ss=1'
