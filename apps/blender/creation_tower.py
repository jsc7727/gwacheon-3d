"""B_12551. Photo study of the curved west frontage and the short south end.

The sixteen western cadastral edges form a single station axis. Do not replace
that axis by a circular fit. Projected frames, glazing and storey divisions
are photo estimates. The shell, existing northern cafe lettering, east and
north elevations and surveyed roof zones are independent of this study.
"""
from bisect import bisect_right
from math import ceil, cos, dist, pi, sin

from architecture import block
from frontage_grade import Pavement

KEY = 'B_12551'
WEST = (85, 83, 81, 80, 89, 74, 95, 91, 70, 69, 65, 64, 61, 60, 93, 57, 56)
SOUTH = (56, 52)
PODIUM = 9.38
CROWN = 4.12
BAYS = 9
OFFICES = 13


def _walls(obj):
    """Recover actual vertex coordinates, verifying the surveyed order first."""
    edges = {tuple(f.vertices[:2]) for f in obj.data.polygons
             if len(f.vertices) == 4 and abs(f.normal.z) < .01}
    order = WEST + SOUTH[1:]
    assert set(zip(order, order[1:])) <= edges, 'Creation Tower footprint changed'
    points = {i: tuple((obj.matrix_world @ obj.data.vertices[i].co)[:2]) for i in order}
    for i, xy in ((85, (-494.746, 383.486)), (56, (-452.282, 304.171)),
                  (52, (-439.380, 315.286))):
        assert dist(points[i], xy) < .003, (KEY, i)
    west, south = ([points[i] for i in side] for side in (WEST, SOUTH))
    assert abs(sum(dist(a, b) for a, b in zip(west, west[1:])) - 90.736) < .003
    assert abs(dist(*south) - 17.02953) < .003
    return west, south


def _clear_old_panels(batches, polyline):
    # Each previous pane / trim primitive lies on just one wall. Test all
    # vertices against that wall's finite strip to keep adjacent returns.
    edges = []
    for (x, y), (u, v) in zip(polyline, polyline[1:]):
        width = dist((x, y), (u, v))
        edges.append((x, y, (u-x)/width, (v-y)/width, width))

    for key, (verts, faces) in list(batches.items()):
        if key[0] != KEY or key[1] not in {'Facade', 'Trim', 'Glazing'}:
            continue
        masks = []
        for px, py, _ in verts:
            mask = 0
            for i, (x, y, ux, uy, width) in enumerate(edges):
                dx, dy = px-x, py-y
                if (-.002 <= dx*ux + dy*uy <= width+.002 and
                        -.151 <= dx*uy - dy*ux <= .291):
                    mask |= 1 << i
            masks.append(mask)
        kept = []
        for face in faces:
            common = masks[face[0]]
            for i in face[1:]:
                common &= masks[i]
            if not common:
                kept.append(face)
        if not kept:
            del batches[key]
        elif len(kept) != len(faces):
            ids = sorted({i for face in kept for i in face})
            remap = {old: new for new, old in enumerate(ids)}
            batches[key] = ([verts[i] for i in ids],
                            [tuple(remap[i] for i in f) for f in kept])


class Front:
    def __init__(self, points, component, pavement, h):
        self.points = points
        self.station = [0.]
        normals = []
        for (x, y), (u, v) in zip(points, points[1:]):
            w = dist((x, y), (u, v))
            self.station.append(self.station[-1]+w)
            normals.append(((v-y)/w, (x-u)/w))
        self.width = self.station[-1]
        # Miter both adjacent panels at bends, including their projecting caps.
        self.offset = [normals[0]]
        for (x, y), (u, v) in zip(normals, normals[1:]):
            factor = 1 + x*u + y*v
            self.offset.append(((x+u)/factor, (y+v)/factor))
        self.offset.append(normals[-1])
        self.h = h
        self.pitch = (h-CROWN-PODIUM)/OFFICES
        self.pavement = pavement
        self.skin = component('Facade')
        self.frames = component('Elevation')
        self.glass = component('Glazing')
        self.detail = component('Detail')
        self.sign = component('Sign')

    def p(self, s, d, z):
        i = min(len(self.station)-2, max(0, bisect_right(self.station, s)-1))
        t = (s-self.station[i])/(self.station[i+1]-self.station[i])
        a, b = self.points[i:i+2]
        n, m = self.offset[i:i+2]
        return (*(a[k]*(1-t)+b[k]*t+d*(n[k]*(1-t)+m[k]*t) for k in (0, 1)), z)

    def frame(self, s, y, z):
        return self.p(s, -y, z)

    def foot(self, s, d):
        return self.pavement(*self.p(s, d, 0)[:2], clip=False)

    def spans(self, left, right):
        assert 0 <= left < right <= self.width+.001, (left, right)
        marks = [left] + [x for x in self.station if left+.001 < x < right-.001] + [right]
        return zip(marks, marks[1:])

    def face(self, mat, left, right, bottom, top, d, layer=None):
        assert bottom < top, (mat, bottom, top)
        for l, r in self.spans(left, right):
            (layer or self.skin)(mat, [self.p(l, d, bottom), self.p(r, d, bottom),
                                       self.p(r, d, top), self.p(l, d, top)])

    def box(self, mat, left, right, bottom, top, near, far, layer=None):
        assert bottom < top and near < far, (mat, bottom, top, near, far)
        for l, r in self.spans(left, right):
            block(layer or self.frames, mat, self.frame, l, r, -far, -near, bottom, top)

    def base(self, mat, left, right, top, d, layer=None):
        # Sample every bend and independently fit the lower edge of each pane.
        for l, r in self.spans(left, right):
            n = ceil((r-l)/.16)
            verts = [self.p(x, d, z) for i in range(n+1) for x in [l+(r-l)*i/n]
                     for z in (self.foot(x, d)-.021, top)]
            (layer or self.skin)(mat, verts, [(i, i+2, i+3, i+1) for i in range(0, n*2, 2)])

    def window(self, l, r, floor, bay):
        # Five large panes and two taller side lights with operable inserts.
        z = PODIUM + floor*self.pitch
        top = z+self.pitch-.42
        col = (r-l)/7
        for j in range(7):
            a, b = l+j*col+.018, l+(j+1)*col-.018
            side = j in (0, 6)
            low = z+(.22 if side else .51)
            high = top if side else top-.37
            tint = 'Teal' if floor < 4 else 'Pane1' if floor < 9 else 'Pane2'
            self.face('Pane0' if side else tint, a, b, low, high, .142)
            self.face('Steel', a-.018, a+.006, low, high, .154)
            self.face('Steel', b-.006, b+.018, low, high, .154)
            if not side:
                continue
            u = low+.84
            self.box('Steel', a, b, u-.026, u+.026, .145, .185)
            self.box('Steel', a, b, u+.95, u+1.002, .145, .185)
            mid = .5*(a+b)
            self.face('Steel', mid-.019, mid+.019, u, u+.97, .177)
            # A few awnings were open in the May completion photographs.
            # Their position and tilt are illustrative.
            if (bay, floor, j) in {(2, 5, 6), (3, 7, 0), (4, 8, 0), (5, 4, 6),
                                    (6, 6, 6), (7, 2, 0), (8, 0, 6), (8, 7, 0)}:
                self.detail('Pane2', [self.p(a, .435, u), self.p(b, .435, u),
                                      self.p(b, .19, u+.95), self.p(a, .19, u+.95)])
                self.box('Alu', a, b, u-.018, u+.021, .409, .448, self.detail)
        self.face('Zinc', l, r, top+.17, top+.187, .132)

    def crown(self, l, r, bay):
        low, high = self.h-CROWN+.57, self.h-1.02
        self.face('Shade', l, r, low, high, .146)
        if 3 <= bay <= 5:
            # Open terrace behind a slender metal railing. No cut in GIS shell.
            self.face('Smoked', l, r, low, low+.84, .184)
            self.box('Alu', l, r, low+.85, low+.9, .17, .245)
            for i in range(1, 8):
                x = l+(r-l)*i/8
                self.face('Alu', x-.018, x+.018, low, low+.88, .208)
        else:
            # Suggest the diagonal mesh at the two ends with crossed strips.
            for direction in (-1, 1):
                for i in range(-9, ceil((r-l)/.34)+10):
                    origin = l+i*.34
                    x0 = max(l+.02, origin + min(0, direction*(high-low)))
                    x1 = min(r-.02, origin + max(0, direction*(high-low)))
                    if x1-x0 < .04:
                        continue
                    z0, z1 = (low+direction*(x-origin) for x in (x0, x1))
                    d = .214+.013*direction
                    strip = [self.p(x0-.017, d, z0), self.p(x1-.017, d, z1),
                             self.p(x1+.017, d, z1), self.p(x0+.017, d, z0)]
                    if direction > 0:
                        strip.reverse()
                    self.detail('Concrete', strip)

    def west(self):
        from fieldwork import lettering
        step = self.width/BAYS
        self.face('Graphite', 0, self.width, PODIUM, self.h, .036)
        for i in range(BAYS):
            l, r = i*step, (i+1)*step
            self.face('Building', l+.11, r-.11, PODIUM+.1, self.h-.09, .114)
            for f in range(OFFICES):
                self.window(l+.52, r-.52, f, i)
            self.crown(l+.52, r-.52, i)
            self.box('PearlWhite', l+.065, r-.065, PODIUM-.17, PODIUM+.26, .06, .53)
            self.box('Building', l+.065, r-.065, self.h-1.05, self.h-.03, .06, .54)
            right = r if i == BAYS-1 else r-.063
            for a, b in ((l+.063, l+.514), (r-.514, right)):
                self.box('Building', a, b, PODIUM, self.h-.05, .054, .535)
                for f in range(1, OFFICES+1):
                    z = PODIUM+self.pitch*f
                    self.face('Concrete', a, b, z, z+.018, .543, self.frames)
        lettering(self.sign, self.frame, 'CREATION TOWER', 'PearlWhite',
                  step*8-.63, self.h-.66, .659, 15.6, 1.26)
        self.shops(step)

    def pier(self, x, top):
        # The photographed round piers stand at the lobby and the vehicle opening.
        d, radius = .258, .355
        n = 16
        for mat, h, r in (('Graphite', top, radius), ('Zinc', self.foot(x, d)+.24, radius+.015)):
            pts = []
            for i in range(n):
                s = x+r*cos(2*pi*i/n)
                y = d-r*sin(2*pi*i/n)
                pts.extend((self.p(s, y, self.foot(s, y)-.063), self.p(s, y, h)))
            faces = [(2*i, 2*j, 2*j+1, 2*i+1)
                     for i in range(n) for j in [(i+1)%n]]
            faces.append(tuple(range(1, 2*n, 2)))
            self.detail(mat, pts, faces)

    def doors(self, x):
        bottom = self.foot(x, .182)
        top = bottom+2.45
        for a, b in ((x-1.05, x), (x, x+1.05)):
            self.base('Pane0', a+.021, b-.021, top, .182, self.glass)
            self.box('Steel', a, a+.04, bottom-.20, top, .166, .224)
            self.box('Steel', b-.04, b, bottom-.20, top, .166, .224)
        self.box('Steel', x-1.08, x+1.08, top, top+.092, .155, .255)
        for s in (x-.118, x+.118):
            self.box('Alu', s-.014, s+.014, bottom+.72, bottom+1.53, .231, .268, self.detail)
            for z in (bottom+.75, bottom+1.49):
                self.box('Alu', s-.014, s+.014, z, z+.031, .178, .249, self.detail)

    def shops(self, step):
        from fieldwork import lettering
        # A dark full-height recess below bay 3 and two vehicle bays at
        # the south end. The covered passage is shown from outside only.
        self.base('Shade', 0, self.width, PODIUM, .035)
        for i in range(BAYS):
            l, r = i*step, (i+1)*step
            if i == 2:
                self.pier(l+.44, PODIUM)
                self.pier(r-.44, PODIUM)
                self.doors((l+r)/2)
                self.face('Smoked', l+1, r-1, 2.54, 7.9, .081)
                continue
            self.box('Zinc', l, r, 4.23, 4.97, .049, .462)
            for j in range(6):
                a, b = l+j*step/6, l+(j+1)*step/6
                self.face('Pane0', a+.024, b-.024, 5, PODIUM-.21, .103)
                self.face('Graphite', a, b, 6.02, 6.075, .126)
                if i < 7:
                    self.base('Pane1' if i < 2 else 'Teal', a+.024, b-.024, 4.2, .108, self.glass)
                    self.face('Steel', a, b, 3.15, 3.215, .123)
            if i < 7:
                self.box('Graphite', l+.03, l+.53, self.foot(l, .32)-.19, PODIUM, .08, .408)
                if i in (1, 3, 4, 5, 6):
                    self.doors(.5*(l+r))
        self.pier(step*7+.48, 4.3)
        self.pier(step*8-.15, 4.3)
        self.pier(self.width-.46, 4.3)
        self.box('Zinc', step*7, self.width, 3.76, 4.26, .068, 1.07)
        self.box('Alu', step*7, self.width, 4.26, 4.33, .08, 1.105)
        for name, position, width in (('OUT', 8.18, 1.04), ('P', 8.47, .33), ('IN', 8.77, .61)):
            lettering(self.sign, self.frame, name, 'Frame', step*position, 4, 1.126, width, .35)

    def south(self):
        # The end wall above the garage has five narrow vertical strips.
        w = self.width
        self.base('Graphite', 0, w, PODIUM, .041)
        self.face('Concrete', 0, w, PODIUM, self.h, .067)
        for i in range(5):
            x = w*(.5+.128*(i-2))
            self.face('Steel', x-.621, x+.621, PODIUM+1, self.h-CROWN, .083)
            for f in range(OFFICES):
                z = PODIUM+f*self.pitch
                self.face('Pane0', x-.573, x+.573, z+(1.02 if f == 0 else .025),
                          z+self.pitch-.034, .109)
                self.face('Smoked', x-.57, x+.57, z+self.pitch-1, z+self.pitch-.065, .124)
                self.box('Zinc', x-.584, x+.584, z+self.pitch-.066, z+self.pitch, .09, .155)
        self.face('Pane3', w*.2, w*.8, PODIUM-2.85, PODIUM-.8, .105)
        self.box('Alu', w*.2, w*.8, PODIUM-.86, PODIUM-.76, .104, .827)
        self.box('Zinc', 0, w, 3.76, 4.26, .068, .47)

    def return_to(self, end):
        # West and south have different cladding depths. Close the corner
        # between their outermost faces without changing the footprint.
        assert self.points[-1] == end.points[0]
        for mat, left, right, low, high in (
                ('Graphite', .035, .041, None, PODIUM),
                ('Building', .53, .067, PODIUM, self.h),
                ('Zinc', 1.07, .47, 3.76, 4.26)):
            u, v = self.width, 0.
            a = low if low is not None else self.foot(u, left)-.021
            b = low if low is not None else end.foot(v, right)-.021
            self.frames(mat, [self.p(u, left, a), end.p(v, right, b),
                              end.p(v, right, high), self.p(u, left, high)])


def build(obj, component, h, batches):
    assert obj.name == KEY and obj['floors'] == 15 and abs(h-64.9) < .002
    west, south = _walls(obj)
    assert any(k[:2] == (KEY, 'Sign') and data[1] for k, data in batches.items()), 'PASCUCCI'
    _clear_old_panels(batches, west + south[1:])
    pavement = Pavement(obj)
    arc = Front(west, component, pavement, h)
    end = Front(south, component, pavement, h)
    arc.west()
    end.south()
    arc.return_to(end)
    obj['profile'] = 'creation_tower'
    obj['west_bays'] = BAYS
    obj['front_grade_estimate'] = True
