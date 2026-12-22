"""B_13192 only. Refit the cladding on fieldwork.inno's stepped upper ring.

The camera-facing panel rhythm and ledge depths are approximate. Retain the
authored west setback, roof, glass grid, podium, signs and grade treatment.
"""
from math import hypot

from architecture import block
from innosphere_front import H, KEY, build as podium


STOREY = H / 15
# Top of each storey, above the datum of the original stepped solid.
SHELVES = (3, 7, 11)
BALCONIES = (4, 8, 12)


def strip_upper(batches):
    """Remove individual legacy boxes only. Keep the top band at the roof."""
    removed = {'Frame': 0, 'Alu': 0}
    for mat in removed:
        key = (KEY, 'Trim', mat)
        vertices, faces = batches[key]
        assert len(vertices) % 8 == 0 and len(faces) * 8 == len(vertices) * 6
        pts, cells = [], []
        for i in range(0, len(vertices), 8):
            box = vertices[i:i+8]
            z, top = min(v[2] for v in box), max(v[2] for v in box)
            fin = (mat == 'Frame' and z > 2 * STOREY and top < H
                   and abs(top - z - (STOREY - .13)) < .0001)
            start, end = (-.4, .05) if mat == 'Frame' else (-.49, -.4)
            band = any(abs(z - k * STOREY - start) < .0001 and
                       abs(top - k * STOREY - end) < .0001 for k in SHELVES + BALCONIES)
            group = faces[6*(i//8):6*(i//8+1)]
            assert all(i <= j < i + 8 for face in group for j in face)
            if fin or band:
                removed[mat] += 1
                continue
            offset = len(pts) - i
            pts.extend(box)
            cells.extend(tuple(j + offset for j in face) for face in group)
        batches[key] = pts, cells
    assert removed['Frame'] > 24 and removed['Alu'] == 24, removed


def blade(row, t):
    """Width in m along the facade. t=0 is the SE or NW terrace corner."""
    if row == 0:  # Narrow piers terminate before glazing under the return.
        return .55 - .49 * t if t < .63 else 0.
    if row == 1:
        return 0. if t < .30 else .15 + .94 * ((t - .30) / .70) ** 1.45
    if row == 2:
        return 0. if t < .47 else .13 + .97 * ((t - .47) / .53) ** 1.3
    # The continuous row pinches at the middle of both elevations.
    return .16 + .94 * abs(2*t - 1) ** 1.6


class Elevation:
    def __init__(self, a, b, reverse, trim):
        x, y = a
        u, v = b[0] - x, b[1] - y
        self.width = hypot(u, v)
        u, v = u/self.width, v/self.width
        self.origin = x, y
        self.axis = u, v
        self.reverse = reverse
        self.trim = trim
        self.count = round(self.width / 1.48)  # Register with retained mullions.

    def part(self, mat, x0, x1, near, far, lo, hi, slope=0.):
        """Shear a rail, or taper a beam, to follow the folded outer edge."""
        x, y = self.origin
        u, v = self.axis
        assert x0 < x1 and near < far and lo < hi

        def frame(s, d, z):
            t = (s - x0) / (x1 - x0)
            d += t * slope * (d + near) / (near - far)
            return x + u*s - v*d, y + v*s + u*d, z

        assert far - slope > near
        block(self.trim, mat, frame, x0, x1, -far, -near, lo, hi)

    def fins(self, level):
        lo, hi = (level - 1)*STOREY + .05, level*STOREY - .49
        for i in range(self.count+1):
            x = i * self.width / self.count
            t = (self.count-i if self.reverse else i) / self.count
            w = blade((level-3) % 4, t)
            if w:
                self.part('Frame', max(0., x-w/2), min(self.width, x+w/2),
                          .114, .627, lo, hi)
        # Close the outside of the corner only where the fins turn onto
        # the adjacent wall. Each wall owns its starting corner exclusively.
        if blade((level-3) % 4, float(self.reverse)):
            self.part('Frame', -.627, 0., 0., .627, lo, hi)

    def terrace(self, level):
        z = level*STOREY
        balcony = level in BALCONIES
        deep_at_end = self.reverse == balcony
        peak = 1.98 if balcony else 1.48
        d0, d1 = (.68, peak) if deep_at_end else (peak, .68)
        # Return from the projection to the normal depth close to mid-wall.
        length = self.width * (.48 if balcony else .40)
        start = self.width - length if deep_at_end else 0.
        end = start + length
        for mat, near, recess, bottom, top in (
                ('Frame', .08, 0., z-.4, z+.05), ('Alu', .1, .09, z-.49, z-.4)):
            self.part(mat, start, end, near, d0-recess, bottom, top, d0-d1)
            a, b = (0., start) if deep_at_end else (end, self.width)
            self.part(mat, a, b, near, .68-recess, bottom, top)
            self.part(mat, -d0+recess, 0., 0., d0-recess, bottom, top)
        if not balcony:
            return
        # Glass edges, continuous bottom shoe and cap. An opaque glass
        # sheet would conceal the existing curtain wall behind the balcony.
        def distance(x):
            return d0 + (d1-d0) * (x-start) / length
        a = start + (.07*self.width if deep_at_end else 0.)
        b = end - (0. if deep_at_end else .07*self.width)
        n = round((b-a)/1.47)
        for i in range(n+1):
            x = a+(b-a)*i/n
            d = distance(x)
            self.part('Alu', x-.015, x+.015, d-.16, d-.12, z+.05, z+1.105)
        for mat, thickness, bottom, top in (
                ('Steel', .056, .05, .162), ('Alu', .035, 1.08, 1.132)):
            self.rail(mat, a, b, distance(a)-.14, distance(b)-.14,
                      thickness, z+bottom, z+top)
            if not deep_at_end:
                # Connect both short and long runs at the SE/NW corner.
                d = peak-.14
                self.part(mat, -d, 0., d-thickness, d+thickness, z+bottom, z+top)
                self.part(mat, -d-thickness, -d+thickness, 0., d-thickness,
                          z+bottom, z+top)
        if not deep_at_end:
            self.part('Alu', -peak+.12, -peak+.16, peak-.16, peak-.12, z+.05, z+1.105)

    def rail(self, mat, a, b, da, db, half, lo, hi):
        x, y = self.origin
        u, v = self.axis

        def frame(s, dd, z):
            d = dd - da - (db-da)*(s-a)/(b-a)
            return x + u*s - v*d, y + v*s + u*d, z

        block(self.trim, mat, frame, a, b, -half, half, lo, hi)


def vestibule(east):
    """Metal edging inside the r1 main portal, behind the kept Blue sign."""
    c = east.width / 2
    # The centre leaves and fixed side panes have different depths.
    for direction in (-1., 1.):
        x = c + direction*2.12
        east.part('Steel', x-.025, x+.025, 1.219, 1.263, .114, 2.333)
        x = c + direction*1.174
        east.part('Alu', x-.022, x+.022, 1.216, 1.282, 2.412, 3.017)
    east.part('Graphite', c-3.04, c+3.04, 1.308, 1.439, 3.015, 3.077)
    east.part('Alu', c-3.04, c+3.04, 1.413, 1.454, 3.073, 3.098)


def build(obj, component, h, batches):
    assert obj.name == KEY and abs(h-H) < .001 and obj['floors'] == 15
    podium(obj, component, h, batches)
    points = [tuple((v.co + obj.location)[:2]) for v in obj.data.vertices]
    ring = [points[i] for i in (12, 13, 15, 16)]
    strip_upper(batches)
    for i, a in enumerate(ring):
        wall = Elevation(a, ring[(i+1) % 4], i in (0, 2), component('Trim'))
        assert wall.count == (40 if i in (0, 2) else 29)
        for level in range(3, 16):
            wall.fins(level)
        for level in SHELVES + BALCONIES:
            wall.terrace(level)
        if i == 1:
            vestibule(Elevation(a, ring[2], False, component('Detail')))
    obj['profile'] = 'innosphere_ceramic_fins_and_terraces'
