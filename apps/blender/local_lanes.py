"""Additional street/photo study of Gwacheon-daero 7da-gil 12 and 7ma-gil 8.

Reuse the original two_lanes wall frames and components. New detail is confined
to the photographed frontage, including the mapped setback at 7da-gil 12.
All dimensions are estimated in metres. Leave the GIS bodies and roofs alone.
"""

from math import ceil, cos, pi, sin

from frontage_grade import Pavement
from gail_fronts import Wall
from lane7d import grade, storefront
from two_lanes import (
    DA,
    EDGES,
    MA,
    WING,
    brick,
    canopy,
    lettering_on,
    pentagon,
    pier,
    remove,
    ribs,
    window,
)


class Projected:
    """Let the original window helper work on a projecting wall face."""

    def __init__(self, wall, depth):
        self.wall = wall
        self.depth = depth
        self.glass = wall.glass

    def box(self, mat, l, r, near, far, b, t):
        self.wall.box(mat, l, r, self.depth + near, self.depth + far, b, t)

    def panel(self, mat, l, r, b, t, d, submit=None):
        self.wall.panel(mat, l, r, b, t, self.depth + d, submit)


def split_light(w, l, r, b, t, ratio, right=True, frame='Obsidian'):
    """Larger fixed pane beside a narrow, horizontally divided operable sash."""
    split = l + (r - l) * ratio
    a, c = (split, r) if right else (l, split)
    window(w, l, r, b, t, (0, ratio, 1), frame, vent=1 if right else 0)
    w.panel('Smoked', a + 0.036, c - 0.036, b + 0.041, b + 0.524, 0.095, w.glass)
    for x in (a + 0.041, c - 0.067):
        w.box(frame, x, x + 0.026, 0.095, 0.153, b + 0.046, b + 0.525)
    w.box(frame, a + 0.047, c - 0.046, 0.101, 0.154, b + 0.073, b + 0.099)
    x = a + 0.073 if right else c - 0.098
    w.box('Alu', x, x + 0.026, 0.142, 0.18, b + 0.184, b + 0.324)
    for x in (l - 0.028, r + 0.028):
        w.box('Zinc', x - 0.011, x + 0.011, 0.047, 0.113, b - 0.027, t + 0.03)


def closed_pair(w):
    """Two narrow, closed white service doors beside the salon."""
    w.skirt('Shade', 0.19, 2.023, 3.254, 0.058)
    for l, r in ((0.224, 1.087), (1.123, 1.988)):
        w.skirt('Frame', l, r, 2.632, 0.121)
        w.panel('PearlWhite', l, r, 2.67, 3.239, 0.117)
        w.box('Alu', l - 0.007, r + 0.007, 0.102, 0.147, 2.625, 2.668)
        for x in (l + 0.023, r - 0.037):
            w.box('Ivory', x, x + 0.014, 0.121, 0.139, 0.124, 2.586)
        s = r - 0.117
        w.box('Steel', s - 0.017, s + 0.017, 0.124, 0.167, 0.912, 1.049)
        w.box('Alu', s - 0.093, s + 0.019, 0.162, 0.184, 0.987, 1.012)
        w.slope('Alu', l, r, 0.099, 0.144, grade(w, l, 0.138) + 0.087, grade(w, r, 0.138) + 0.087, 0.106)
    for x in (0.203, 1.106, 2.004):
        w.box('Alu', x - 0.018, x + 0.018, 0.059, 0.151, grade(w, x, 0.113) - 0.03, 3.26)
    w.box('Obsidian', 0.975, 1.238, 0.122, 0.224, 2.811, 3.088)
    w.box('Light', 1.004, 1.209, 0.212, 0.237, 2.843, 3.056)


def folded_shade(w, l, r, z):
    """Rolled cloth, end caps and two fastening brackets over the florist."""
    n = 24
    ring = [
        w.p(x, 0.198 + 0.078 * cos(2 * pi * j / n), z + 0.078 * sin(2 * pi * j / n))
        for x in (l, r)
        for j in range(n)
    ]
    w.trim('Sand', ring, [(j, n + j, n + (j + 1) % n, (j + 1) % n) for j in range(n)])
    for x in (l, r):
        w.box('Zinc', x - 0.028, x + 0.028, 0.037, 0.286, z - 0.097, z + 0.101)
    w.box('Ivory', l, r, 0.227, 0.256, z - 0.122, z - 0.054)
    w.box('Alu', l, r, 0.222, 0.259, z - 0.134, z - 0.116)


def salon(w, wing, component):
    head = 3.26
    # Existing long pale courses and the staggered smaller openings to the left.
    brick(w, 0.012, w.w - 0.012, head, 17.465)
    for a, b in ((0, 0.19), (2.023, 2.347), (7.494, 7.892), (12.15, w.w)):
        pier(w, a, b, head, 'Sand')
    closed_pair(w)
    storefront(w, 2.347, 7.494, head, 4, 0, 'Alu')
    storefront(w, 7.892, 12.15, head, 4, 3, 'Alu')
    w.box('Frame', 2.32, 7.52, 0.055, 0.212, 3.239, 3.782)
    w.box('Alu', 2.306, 7.538, 0.081, 0.224, 3.781, 3.815)
    lettering_on(w, component, 'FROM.B.HAIR', 4.92, 3.517, 0.214, 3.12, 0.286, 'Graphite')
    canopy(w, 2.386, 7.453)
    for j in range(1, 6):
        x = 2.386 + j * (7.453 - 2.386) / 6
        points = [
            w.p(u, d, z)
            for u, d, z in (
                (x, 0.17, 3.092),
                (x, 0.797, 2.756),
                (x + 0.009, 0.797, 2.756),
                (x + 0.009, 0.17, 3.092),
            )
        ]
        w.trim('Sand', points)
    w.box('Graphite', 8.889, 11.416, 0.047, 0.177, 3.312, 3.712)
    w.box('Obsidian', 8.914, 11.391, 0.162, 0.191, 3.329, 3.693)
    lettering_on(w, component, 'REST IN FLOWER', 10.152, 3.51, 0.194, 2.128, 0.172, 'Frame')
    lettering_on(w, component, 'Flower', 9.49, 1.442, 0.111, 1.045, 0.224, 'Frame')
    folded_shade(w, 7.943, 12.098, 3.023)
    for j, opens in enumerate(
        (
            ((0.743, 1.515, 0.41, 2.154), (2.232, 4.617, 0.23, 2.47), (5.32, 6.10, 0.74, 1.94)),
            ((0.743, 2.68, 0.63, 1.9), (3.04, 3.815, 0.36, 2.66), (4.82, 6.10, 0.74, 2.113)),
            ((0.743, 1.515, 0.53, 2.16), (2.86, 5.73, 0.30, 2.45)),
        )
    ):
        z = 4.631 + j * 4.145
        for l, r, offset, height in opens:
            window(
                w, l, r, z + offset, z + offset + height, (0, 0.68, 1) if r - l > 1 else (0, 1), 'Alu'
            )
        split_light(w, 6.956, 9.299, z, z + 3.18, 0.731, frame='Alu')
        window(w, 10.221, 11.806, z + 1.143, z + 2.04, (0, 0.59, 1), 'Alu')
        if j < 2:
            w.box('PearlWhite', 6.925, 9.332, 0.05, 0.128, z + 3.218, z + 4.067)
            w.box('Zinc', 6.925, 9.332, 0.126, 0.143, z + 3.216, z + 3.248)
            w.box('Frame', 6.936, 9.32, 0.125, 0.139, z + 4.026, z + 4.068)
        for x in (6.899, 9.358):
            w.box('Alu', x - 0.021, x + 0.021, 0.042, 0.137, z - 0.02, z + (4.145 if j < 2 else 3.217))
    # The 1.28 m step is already in the GIS mesh. Keep the garage shadow
    # on that wall and give the three broad lights equal horizontal spans.
    pier(wing, 0.01, 0.211, 3.531, 'Sand')
    pier(wing, wing.w - 0.215, wing.w - 0.009, 3.531, 'Sand')
    wing.skirt('Obsidian', 0.209, wing.w - 0.211, 3.531, 0.053)
    wing.box('Shade', 0.218, wing.w - 0.221, 0.042, 0.174, 3.268, 3.531)
    for j in range(3):
        wing.box('Steel', 0.22, wing.w - 0.223, 0.158, 0.181, 3.31 + j * 0.073, 3.326 + j * 0.073)
    brick(wing, 0.009, wing.w - 0.011, 3.531, 17.465)
    for j in range(3):
        z = 5.542 + j * 4.145
        window(wing, 0.533, wing.w - 0.533, z, z + 0.927, (0, 0.5, 1), 'Alu')
        wing.box('Concrete', 0.427, wing.w - 0.426, 0.059, 0.252, z - 0.166, z - 0.076)


def wash_mark(w, x, z):
    """Small overlapping colour fields from the store image and the road sign."""

    def disc(u, t, r, d, mat):
        pts = [w.p(u + r * cos(j * pi / 16), d, t + r * sin(j * pi / 16)) for j in range(32)]
        w.trim(mat, pts, [(0, j, j + 1) for j in range(1, 31)])

    disc(x + 0.058, z + 0.067, 0.143, 0.271, 'Crimson')
    disc(x - 0.158, z + 0.012, 0.096, 0.279, 'Aqua')
    disc(x + 0.176, z + 0.077, 0.052, 0.28, 'Blue')
    vs = []
    for j in range(25):
        a = pi * (1 + j / 24)
        dx = 0.225 * cos(a)
        for r in (0.062, 0.194):
            vs.append(w.p(x + dx, 0.284, z + 0.044 + r * sin(a) + dx * 0.216))
    # Join the coincident tips once so the crescent has no zero-area quads.
    faces = [(0, 3, 2)] + [(j, j + 1, j + 3, j + 2) for j in range(2, 46, 2)] + [(46, 47, 48)]
    w.trim('Navy', vs, faces)


def blade(w, component, z):
    from fieldwork import lettering

    x, d = w.w - 0.254, 0.666
    w.box('Steel', x - 0.04, x + 0.04, 0.102, 0.956, z + 0.278, z + 0.341)
    w.box('Navy', x - 0.069, x + 0.069, d - 0.296, d + 0.296, z - 0.302, z + 0.291)
    for side in (-1, 1):
        # Rotating the reading direction with the outward normal avoids
        # displaying mirrored opening hours on the second face.
        def place(mat, points, faces, side=side):
            back = min(s for _, s, _ in points)
            component('Sign')(
                mat,
                [w.p(x + side * (0.073 + s - back), d - side * u, z + t) for u, s, t in points],
                faces,
            )

        lettering(place, lambda u, v, t: (u, -v, t), '24', 'Frame', 0, 0.066, 0, 0.414, 0.247)
        lettering(place, lambda u, v, t: (u, -v, t), 'LAUNDRY', 'Frame', 0, -0.14, 0, 0.492, 0.083)


def washing_glass(w):
    """Slender mullions, return film and visible ceiling edge.

    Only a shallow reveal stands in for the room. No machinery, temporary
    banners, personal information, image textures or occupied space.
    """
    left, right = 3.257, w.w - 0.337
    pitch = (right - left) / 5
    for j in range(5):
        a = left + pitch * j
        b = a + pitch
        w.skirt('Pane1' if j == 0 else 'Pane0', a, b, 3.067, 0.109, w.glass)
        if j == 0:
            w.box('Alu', a + 0.024, b - 0.024, 0.116, 0.178, 2.45, 2.527)
            w.box('Steel', b - 0.153, b - 0.128, 0.174, 0.204, 0.527, 1.418)
            for z in (0.552, 1.349):
                w.box('Alu', b - 0.159, b - 0.121, 0.106, 0.192, z, z + 0.035)
        for s in (a, b) if j == 4 else (a,):
            w.box('Alu', s - 0.032, s + 0.032, 0.046, 0.165, grade(w, s, 0.139) - 0.033, 3.089)
            w.box('Graphite', s - 0.012, s + 0.012, 0.155, 0.169, 0.122, 3.041)
        n = ceil(pitch / 0.143)
        for k in range(n):
            l = a + pitch * k / n
            r = a + pitch * (k + 1) / n
            w.slope(
                'Alu', l, r, 0.096, 0.166, grade(w, l, 0.148) + 0.067, grade(w, r, 0.148) + 0.067, 0.088
            )
    # A partly frosted side light next to the threshold. Its extent is an
    # estimate from the inside view, not a film across the entire shop.
    w.panel('Blind', left + 0.042, left + 0.342, 0.128, 1.573, 0.122, w.glass)
    w.box('Alu', left + 0.343, left + 0.373, 0.088, 0.172, 0.058, 2.469)
    w.box('Frame', left, right, 0.042, 0.256, 3.045, 3.131)
    w.box('Zinc', left, right, 0.233, 0.263, 3.073, 3.118)
    for i in range(5):
        x = left + pitch * (i + 0.5)
        disk = [
            w.p(x + 0.053 * cos(j * pi / 10), 0.179 + 0.053 * sin(j * pi / 10), 3.041) for j in range(20)
        ]
        w.trim('Light', disk, [(0, j, j + 1) for j in range(1, 19)])


def laundry(w, component):
    h = 3.12
    ribs(w, 0.013, w.w - 0.014, h + 0.67, 14.93)
    pier(w, 0.006, 0.346, h + 0.674, 'Ivory')
    pier(w, 2.954, 3.257, h + 0.674, 'Ivory')
    pier(w, w.w - 0.337, w.w - 0.011, h, 'Ivory')
    w.skirt('Shade', 0.343, 2.957, h + 0.27, 0.044)
    w.box('PearlWhite', 0.347, 2.957, 0.024, 0.304, h + 0.239, h + 0.684)
    for i in range(4):
        w.box('Graphite', 0.371, 2.934, 0.057, 0.121, 2.959 + i * 0.079, 2.981 + i * 0.079)
    washing_glass(w)
    w.box('Frame', 3.20, w.w - 0.074, 0.038, 0.258, h, h + 0.68)
    lettering_on(w, component, 'WASHENJOY', 6.979, h + 0.34, 0.26, 4.42, 0.398, 'Obsidian')
    wash_mark(w, 4.06, h + 0.34)
    blade(w, component, h + 0.242)
    for j in range(2):
        z = 4.174 + 3.489 * j
        window(w, 0.623, 1.937, z + 0.671, z + 1.663, (0, 0.496, 1))
        split_light(w, 2.421, 5.471, z, z + 2.322, 0.723)
        split_light(w, 6.666, 9.116, z + 0.01, z + 2.351, 0.714)
    pentagon(w, 2.556, 5.619, 11.133, 14.28)
    # Project the upper-right window and its side returns together. The
    # registered mass, height, and roof finish keep their original extents.
    l, r = 6.494, w.w - 0.132
    w.box('Graphite', l - 0.103, r + 0.076, 0.028, 0.367, 10.968, 13.887)
    w.box('Alu', l - 0.152, r + 0.095, 0.05, 0.567, 10.948, 11.045)
    w.box('Steel', l - 0.149, r + 0.101, 0.043, 0.551, 13.795, 13.914)
    split_light(Projected(w, 0.324), l, r, 11.12, 13.727, 0.237, right=False)
    w.box('Concrete', 0.011, 2.292, 0.019, 0.323, 10.748, 10.91)
    for i in range(16):
        x = 0.093 + i * 0.139
        w.box('Obsidian', x - 0.017, x + 0.017, 0.235, 0.27, 10.901, 11.911)
    for z in (10.987, 11.883):
        w.box('Obsidian', 0.05, 2.216, 0.218, 0.289, z, z + 0.043)
    for x in (0.071, 2.217):
        w.box('Steel', x - 0.022, x + 0.022, 0.013, 0.258, 11.848, 11.926)


def build(obj, component, h, batches):
    key = obj.name
    assert key in (DA, MA) and obj['floors'] == 4
    assert abs(h - (17.72 if key == DA else 15.177)) < 0.001
    surface = Pavement(obj)
    w = Wall(obj, component, surface, EDGES[key])
    if key == DA:
        wing = Wall(obj, component, surface, WING)
        remove(key, (w, wing), batches)
        salon(w, wing, component)
    else:
        remove(key, (w,), batches)
        laundry(w, component)
    obj['front_grade_estimate'] = True
    obj['retail_front'] = 'south setback' if key == DA else 'west'
