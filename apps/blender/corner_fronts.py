"""Ground contact at two small street corners, using surveyed wall vertices.

Pan angles in corner-fronts-review.json are camera headings. In a wall's
local frame the viewer's right follows the oriented lower edge of that wall.
The thin reveal panels and applied framing never change the GIS footprint.
"""
from math import ceil, cos, hypot, pi, sin

from frontage_grade import Pavement
from neighbourhood_shops import Front

RA, CHAN = KEYS = ('B_13231', 'B_13471')
HEIGHT = {RA: 15.15, CHAN: 10.}
STOREYS = {RA: (0., 4.03, 7.65, 11.27, 15.15), CHAN: (0., 3.41, 6.62, 10.)}
BASE = {RA: (28, 5, 24, 21, 20, 19, 11, 15, 13, 12, 25, 4, 7, 3, 29),
        CHAN: (10, 5, 4, 7, 3, 11)}


def joint(a, b, c):
    """Half-angle offsets leave no daylight between the short corner facets."""
    x, y = b[0]-a[0], b[1]-a[1]
    u, v = c[0]-b[0], c[1]-b[1]
    return (x*v-y*u)/(hypot(x, y)*hypot(u, v)+x*u+y*v)


class Edge(Front):
    def __init__(self, obj, component, paving, prev, start, end, following):
        a, b, c, d = (tuple(obj.data.vertices[i].co) for i in (prev, start, end, following))
        super().__init__(b, c, obj, component, paving)
        self.left, self.right = joint(a, b, c), joint(b, c, d)

    def wrap(self, mat, b, t, depth):
        l, r = -self.left*depth, self.w+self.right*depth
        self.pane(mat, l, r, b, t, depth)

    def band(self, mat, b, t, depth):
        def frame(x, y, z):
            return self.point(x+y*(self.left-(self.left+self.right)*x/self.w), y, z)
        from architecture import block
        block(self.trim, mat, frame, 0, self.w, -depth, -.029, b, t)

    def flutes(self, l, r, bottom, top, phase=0):
        # Fine shadows in the light-coloured vertical grooves. Keep their
        # phase through the eight bends, including the 17 mm GIS edge.
        pitch = .091
        start = ceil((l+phase)/pitch)
        for i in range(start, ceil((r+phase)/pitch)):
            u = i*pitch-phase
            if u+.016 < r:
                self.pane('Sand', u, u+.009, bottom, top, .068)
                self.pane('Curb', u+.009, u+.016, bottom, top, .071)

    def black_window(self, l, r, b, t, bays=2, depth=.161, rail=False):
        # Recessed dark perimeter with a continuous lower drip and slim stiles.
        self.box('Obsidian', l-.067, r+.067, b-.065, t+.065, .061, depth-.034)
        for j in range(bays):
            a, c = l+(r-l)*j/bays, l+(r-l)*(j+1)/bays
            tint = ('Smoked', 'Pane3', 'Pane0', 'Pane3')[(j+int(t*3)) % 4]
            self.sheet(tint, a+.024, c-.024, b+.019, t-.023, depth)
            if bays > 1 and j == bays-1:
                self.sheet('Blind', a+.037, c-.037, t-.33, t-.035, depth+.005)
            self.box('Obsidian', a-.025, a+.025, b-.03, t+.044, depth-.046, depth+.052)
        self.box('Obsidian', r-.025, r+.025, b-.039, t+.044, depth-.046, depth+.052)
        for z in (b, t):
            self.box('Obsidian', l-.043, r+.043, z-.029, z+.03, depth-.053, depth+.061)
        self.box('Steel', l-.069, r+.069, b-.087, b-.058, depth-.094, depth+.104, True)
        if rail:
            self.rail(l-.083, r+.083, b-.055, depth+.246)
            for x in (l-.043, r+.043):
                self.box('Graphite', x-.02, x+.02, b+.839, b+.887, depth+.031, depth+.259)

    def plate(self, text, x, width, z):
        self.box('Graphite', x-width/2, x+width/2, z-.143, z+.143, .253, .291, True)
        self.box('Frame', x-width/2, x+width/2, z+.089, z+.099, .29, .296, True)
        self.text(text, 'Frame', x, z-.022, .311, width-.071, .141)

    def barber_light(self, x, z):
        """Black and warm white helical bands between polished collars."""
        sides = 20
        for k in range(2):
            verts, faces = [], []
            for j in range(25):
                a = j*pi*4/24
                for i in range(sides//2+1):
                    theta = a+pi*k+2*pi*i/sides
                    verts.append(self.point(x+.096*cos(theta), -.321-.096*sin(theta), z+.584*j/24))
                if j < 24:
                    for i in range(sides//2):
                        p, step = j*(sides//2+1)+i, sides//2+1
                        faces.append((p, p+step, p+step+1, p+1))
            self.detail('Obsidian' if k else 'Light', verts, faces)
        for end, s in ((z, -1), (z+.584, 1)):
            self.box('Steel', x-.032, x+.032, end-.019, end+.019, .065, .33, True)
            ring = []
            for rad, dz in ((.099, 0), (.119, .021), (.118, .042), (.094, .063), (.038, .092)):
                for i in range(sides):
                    a = -s*2*pi*i/sides
                    ring.append(self.point(x+rad*cos(a), -.321-rad*sin(a), end+s*dz))
            faces = [(j*sides+i, j*sides+(i+1)%sides, (j+1)*sides+(i+1)%sides, (j+1)*sides+i)
                     for j in range(4) for i in range(sides)]
            faces.extend((4*sides, 4*sides+i, 4*sides+i+1) for i in range(1, sides-1))
            self.detail('Alu', ring, faces)


def charcoal(f, l, r, b, t, rounded=False):
    """Run the dark masonry around a U-shaped toe without rectangular infill."""
    h = .088
    radius = (r-l)/2 if rounded else 0.
    for j in range(ceil((t-b)/h)):
        z = b+h*j
        inset = radius-(max(0, radius**2-max(0, radius-z+b-.043)**2))**.5
        a, c = l+inset, r-inset
        top = min(t, z+h)
        if top-z < .009:
            continue
        f.pane('Stone' if j % 9 in (2, 7) else 'DarkBrick', a, c, z, top-.007, .085)
        f.pane('Zinc', a, c, top-.007, top, .082)
        for i in range(1, ceil((c-a)/.36)):
            x = a+i*.36-(j % 2)*.18
            if x+.009 < c:
                f.pane('Zinc', x, x+.009, z, top-.007, .09)


def barber_front(f):
    w = f.w
    # The street rises across the shop. Sills and door pulls are referred to
    # actual mesh grade, while headers and the residential panes are level.
    f.shop(.348, 5.699, 4, 3, 2.891, 'Obsidian', 'Pane3')
    f.shop(6.032, w-.239, 4, 0, 2.891, 'Obsidian', 'Smoked')
    for a, b in ((0., .347), (5.699, 6.032), (w-.239, w)):
        f.box('PearlWhite', a, b, 0, 2.94, .047, .259)
    f.plate('25', .173, .288, f.floor(.173, .265)+1.716)
    f.box('Obsidian', .011, w-.021, 2.876, 2.954, .043, .239, True)
    x = .73*w
    f.text('STRUCT', 'Obsidian', x, 3.372, .136, 2.174, .398)
    f.box('Graphite', x-.415, x+.415, 3.719, 3.738, .068, .089, True)
    for u in (x-.407, x+.407):
        f.box('Obsidian', u-.078, u+.078, 3.654, 3.797, .056, .095, True)
        f.box('Graphite', u-.036, u+.036, 3.692, 3.769, .054, .383, True)
        f.box('Obsidian', u-.11, u+.11, 3.723, 3.763, .251, .47, True)
        f.box('Light', u-.08, u+.08, 3.708, 3.723, .295, .446, True)
    f.barber_light(6.394, 3.116)
    charcoal(f, .324, 2.934, 3.351, 14.993, True)
    charcoal(f, 9.951, w, 4.03, 11.27)
    for j, z in enumerate(STOREYS[RA][1:-1]):
        if j == 2:
            # The top storey breaks the two lower rows' repeated rhythm.
            f.black_window(.996, 1.756, z+1.154, z+2.517, 1)
            f.black_window(3.374, 5.017, z+1.355, z+2.62, 2)
            f.black_window(6.318, 6.953, z+1.748, z+3.21, 1)
            f.black_window(7.975, 11.719, z+.786, z+2.754, 3)
        else:
            f.black_window(.809, 2.421, z+.593, z+2.719, 2)
            f.black_window(3.572, 4.197, z+.643, z+2.678, 1)
            f.black_window(5.117, 7.777, z+.42, z+2.684, 2, rail=True)
            f.black_window(8.688, 9.239, z+.731, z+2.682, 1)
            f.black_window(10.371, w-.39, z+.636, z+2.637, 2)


def rounded_house(f, edge, phase):
    # The south-east curve is sampled by the original survey, not a fitted arc.
    street = edge == 28
    bend = edge in (24, 21, 20, 19, 11, 15, 13, 12, 25)
    w = f.w
    f.wrap('DarkBrick', 0, 2.949, .05)
    f.wrap('Ivory', 2.949, 15.082, .059)
    f.band('Graphite', 15.082, 15.15, .129)
    if street or bend or edge == 7:
        f.flutes(0, w, 2.949, 15.072, phase)
    if street:
        barber_front(f)
    elif bend:
        f.band('Obsidian', 2.873, 2.949, .192)
        f.wrap('Smoked', 0, 2.873, .124)
        if w > .12:
            f.box('Obsidian', -.014, .014, 0, 2.873, .096, .17)
        f.wrap('DarkBrick', 4.03, 11.27, .082)
        for i in range(81):
            z = 4.03+i*.088
            f.wrap('Zinc', z, z+.007, .093)
    elif w > 3:
        # Unobserved sides keep a restrained residential rhythm.
        count = max(1, round(w/4.38))
        for z in STOREYS[RA][1:-1]:
            for j in range(count):
                x = (j+.5)*w/count
                f.black_window(x-.766, x+.766, z+1.029, z+2.513)
        f.band('Steel', 2.869, 2.949, .146)


def gallery_front(f):
    # Black window strips, white slab shades and left-hand pier on Chanumul-ro.
    w = f.w
    # The parked vehicle occludes the lower part. No door can be identified.
    f.shop(.749, w-.517, 7, None, 2.594, 'Obsidian', 'Smoked')
    f.box('Shade', .73, w-.513, 2.587, 3.077, .045, .224)
    for a, b in ((0., .749), (w-.517, w)):
        f.box('Frame', a, b, 0, 3.106, .051, .541)
    f.box('PearlWhite', 0., w, 3.031, 3.411, .061, .554)
    f.box('Concrete', .732, w-.501, 2.952, 3.033, .147, .552)
    for i in range(4):
        x = .94+(i+.5)*(w-1.67)/4
        f.box('Light', x-.292, x+.292, 2.928, 2.958, .219, .413, True)
    floor = f.floor(.302, .56)
    f.box('Navy', .126, .592, floor+1.539, floor+1.832, .54, .563, True)
    f.text('6-12', 'Frame', .359, floor+1.679, .579, .387, .129)
    for j in range(14):
        a, c = j*pi/14, (j+1)*pi/14
        x1, x2 = .646+.052*cos(a), .646+.052*cos(c)
        d1, d2 = .539+.052*sin(a), .539+.052*sin(c)
        f.detail('Alu', [f.point(x, -d, z) for x, d, z in (
            (x2, d2, f.floor(x2, d2)-.021), (x1, d1, f.floor(x1, d1)-.021),
            (x1, d1, 3.019), (x2, d2, 3.019))])
    for z in (.16, 1.288, 2.404):
        f.box('Steel', .586, .706, z, z+.021, .538, .599, True)
    for z in STOREYS[CHAN][1:-1]:
        l, r = .301*w, .881*w
        f.black_window(l, r, z+.712, z+2.175, 3, depth=.139)
        f.box('Frame', l-.215, r+.186, z+2.233, z+2.388, .062, .679)
        f.box('Curb', l-.209, r+.18, z+2.216, z+2.233, .194, .647, True)
        f.box('PearlWhite', l-.164, r+.144, z+.545, z+.634, .064, .298)


def gallery(f, edge):
    w = f.w
    f.wrap('PearlWhite', 0, 3.414, .054)
    f.wrap('Frame', 3.414, 9.928, .056)
    f.band('Alu', 9.928, 10., .132)
    for j in range(1, ceil(w/1.329)):
        x = w*j/ceil(w/1.329)
        f.pane('Curb', x-.006, x+.006, 3.415, 9.927, .067)
    for j in range(1, 7):
        z = 3.414+j*.93
        f.wrap('Curb', z, z+.011, .071)
    if edge == 11:
        gallery_front(f)
    elif edge == 3:
        f.shop(w*.48, w-.42, 3, None, 2.512, 'Obsidian', 'Pane3')
        f.box('Obsidian', w*.42, w-.26, 2.54, 2.67, .046, .936)
        f.box('Zinc', w*.42, w-.26, 2.661, 2.683, .063, .943, True)
        for z in STOREYS[CHAN][1:-1]:
            f.black_window(w*.394, w-.528, z+.808, z+2.081, 2)
    elif w > 6:
        for z in STOREYS[CHAN][1:-1]:
            f.black_window(w*.266, w*.734, z+.962, z+2.13, 3)


def build(obj, component, h, batches):
    key = obj.name
    assert key in KEYS and abs(h-HEIGHT[key]) < .001 and obj['floors'] == len(STOREYS[key])-1
    loop = BASE[key]
    assert set(zip(loop, loop[1:]+loop[:1])) == {
        tuple(face.vertices[:2]) for face in obj.data.polygons if len(face.vertices) == 4}
    paving = Pavement(obj)
    # No alteration of signs, roof, plant, foundations or other owners.
    for slot in list(batches):
        if slot[0] == key and slot[1] in ('Facade', 'Trim', 'Glazing', 'Entry', 'Detail'):
            del batches[slot]
    # One continuous storefront across two collinear edges of 7ra-gil. Leave
    # the intermediate GIS vertex in the body and in the grade calculation.
    runs = tuple(i for i in loop if not (key == RA and i == 5))
    phase = 0.
    for n, edge in enumerate(runs):
        f = Edge(obj, component, paving, *(runs[(n+j) % len(runs)] for j in (-1, 0, 1, 2)))
        if key == RA:
            rounded_house(f, edge, phase)
        else:
            gallery(f, edge)
        phase += f.w
    obj['profile'] = 'ra25' if key == RA else 'chanumul_6_12'
    obj['reviewed_front'] = 'south and curved corner' if key == RA else 'west and part of northwest'
    obj['street_walls'] = max(1, obj.get('street_walls', 0))
