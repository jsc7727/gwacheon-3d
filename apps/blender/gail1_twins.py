"""Gail 1-ro 26-12 and 26-8, two separate properties on the bend.

ENU metres before ground.conform. Keep the GIS shell, Foundation, Roof and
aerial assemblies. The north and south fascias use the actual split roof vertices
created by architecture.pitched_roof, not a second roof or an inferred ridge.
"""
from math import ceil

from frontage_grade import Pavement
from lane6_shops import Street
from gail_houses import remove_old

MAPLE, GABLES = KEYS = 'B_8005', 'B_3531'
WEST = ((-273.623, 747.237), (-277.941, 738.855))
SAW = (
    ((-268.009, 747.684), (-270.168, 743.260)),
    ((-262.304, 747.970), (-264.410, 743.567)),
    ((-256.642, 748.362), (-258.780, 743.948)),
)
NORTH = (
    ((-273.019, 728.137), (-279.950, 728.299)),
    ((-279.896, 726.901), (-281.779, 726.740)),
    ((-281.726, 727.761), (-286.837, 726.900)),
)


# Only these short returns are newly in scope, and only the upper part
# of the south face of no. 26-8. The remaining return is behind foliage.
END = ((-277.941, 738.855), (-275.790, 737.754))
SOUTH = ((-285.786, 715.285), (-276.241, 715.218))


def remove_gables(walls, batches):
    """Remove the three former north faces including rake returns and balcony.

    Ordinary façade replacement stops at 59 cm. The old balcony reached 1.341 m,
    and the old rake projected half a metre beyond the short western gable.
    Exclude the adjacent walls, foundations, roof triangles and rear windows.
    """
    for slot, (points, faces) in list(batches.items()):
        if slot[0] != GABLES or slot[1] not in ('Facade', 'Trim', 'Glazing'):
            continue
        keep = list(faces)
        for w in walls:
            cut = set()
            for i, (x, y, z) in enumerate(points):
                s, d = w.local(x, y)
                if z > 7.85 and -.53 < s < w.w+.53 and -.026 < d < .47:
                    cut.add(i)
                elif -.003 < s < w.w+.003 and .009 < d < .47:
                    cut.add(i)
                elif w is walls[2] and .208 < s < w.w-.104 and 2.44 < z < 4.01 and .009 < d < 1.35:
                    cut.add(i)
            keep = [face for face in keep if not cut.issuperset(face)]
        if len(keep) == len(faces):
            continue
        if not keep:
            del batches[slot]
            continue
        ids = sorted({i for face in keep for i in face})
        new = {old: i for i, old in enumerate(ids)}
        batches[slot] = ([points[i] for i in ids], [tuple(new[i] for i in face) for face in keep])


class Front(Street):
    def base_course(self, mat, top, depth):
        # At a recessed corner the very last few mm can lie over the lower
        # substrate, behind the returning wall. Isolate that step instead
        # of interpolating its entire drop across the last full brick.
        if abs(self.grade(self.w, depth)-self.grade(self.w-.009, depth)) > .045:
            self.skirt(mat, 0., self.w-.009, top, depth)
            self.skirt(mat, self.w-.009, self.w, top, depth)
        else:
            self.skirt(mat, 0., self.w, top, depth)

    def courses(self, mat, l, r, b, t, accents):
        """Whitewashed or fired-brick PBR behind short staggered relief courses."""
        self.panel(mat, l, r, b, t, .053)
        for j in range(int((t-b)/.102)):
            z = b+j*.102
            x = l+.124*(j % 2)+.232*((j*7) % 6)
            while x+.219 < r:
                seed = (int(x*29)+j*23) % 19
                self.panel(accents[seed % len(accents)], x+.007, x+.216, z+.009, z+.092, .055+.001*(seed % 4))
                x += 1.176

    def opening_brick(self, l, r, b, t, panes, vents=(), tint='Pane3', frame='Earth'):
        self.window(l, r, b, t, panes, frame, tint, vents)
        for x in (l-.066, r+.032):
            self.box(frame, x, x+.034, .051, .135, b-.039, t+.046)
        n = max(3, round((r-l+.14)/.103))
        step = (r-l+.14)/n
        for i in range(n):
            x = l-.07+i*step
            self.box('Clay' if i % 5 else 'Brick', x+.004, x+step-.004, .051, .123, t+.048, t+.245)
        self.box('Stone', l-.077, r+.077, .055, .249, b-.122, b-.067)
        self.box('Zinc', l-.078, r+.078, .222, .258, b-.105, b-.091)

    def rake(self, mat, deep, base=8.008, stop=None):
        """Interpolate each sloping leg separately over the real roof section."""
        breaks = [0.]
        for x, _ in self.top:
            if breaks[-1]+.005 < x < self.w-.005:
                breaks.append(x)
        breaks.append(self.w)
        for l, r in zip(breaks, breaks[1:]):
            if stop is not None and l >= stop-.003:
                break
            a, b = self.height(l), self.height(r)
            assert min(a, b) > base+.15
            self.skin(mat, [self.p(x, .053, z) for x, z in ((l, base), (r, base), (r, b-.035), (l, a-.035))])
            self.slope('Earth', l, r, .039, deep-.032, a-.029, b-.029, .151)
            self.slope('Obsidian', l, r, deep-.047, deep, a-.004, b-.004, .134)
            self.slope('Graphite', l, r, deep-.02, deep+.021, a-.116, b-.116, .043)
            # Warm timber soffit visible below the dark folded metal lip.
            for j in range(ceil((r-l)/.167)):
                n = ceil((r-l)/.167)
                x,y = l+(r-l)*j/n+.002, l+(r-l)*(j+1)/n-.002
                slope = (b-a)/(r-l)
                self.slope('Bark', x,y, .065, deep-.031, a+slope*(x-l)-.173,
                           a+slope*(y-l)-.173, .024)

    def guard(self, l, r, z, depth, height=1.015):
        """Balustrade with welded end plates and returns at the two jambs."""
        n = max(5, ceil((r-l)/.126))
        for i in range(n+1):
            x = l+(r-l)*i/n
            main = not i % 7 or i == n
            radius = .021 if main else .008
            self.box('Obsidian', x-radius, x+radius, depth-.019, depth+.019,
                     z+.018 if main else z+.128, z+height-.013)
            if main:
                self.box('Graphite', x-.049, x+.049, depth-.052, depth+.053, z, z+.038)
                for u in (x-.033, x+.033):
                    self.box('Steel', u-.006, u+.006, depth-.037, depth-.024, z+.036, z+.045)
        for b, h in ((.11, .043), (height-.038, .056)):
            self.box('Obsidian', l-.027, r+.027, depth-.035, depth+.038, z+b, z+b+h)
            for x in (l, r):
                self.box('Obsidian', x-.023, x+.023, .112, depth-.031, z+b, z+b+h)
        if depth > .5:
            for x in (l, r):
                n = ceil((depth-.19)/.13)
                for i in range(n):
                    d = .162+(depth-.142)*i/n
                    self.box('Graphite', x-.013, x+.013, d-.011, d+.011, z+.142, z+height-.033)

    def garage(self, l, r):
        # Sectional panel door. A level bottom rail covers a separate
        # sloping kicker instead of a roll-up curtain and an exposed gap.
        foot=max(self.grade(s,.193) for s in (l,r))+.052
        head=1.82
        self.skirt('Shade', l, r, head+.056, .117)
        self.skirt('Graphite', l+.081, r-.081, foot+.025, .168, self.trim)
        for j in range(4):
            b = foot+j*(head-foot)/4
            t = b+(head-foot)/4-.009
            self.box('Cover', l+.078, r-.078, .115,.18,b,t)
            for i in range(3):
                step=(r-l-.156)/3
                x=l+.078+i*step+.098
                y=x+step-.196
                # Four bevels around a flat recessed centre.
                lo,hi=b+.109,t-.109
                outer=[(x,lo),(y,lo),(y,hi),(x,hi)]
                inner=[(x+.034,lo+.032),(y-.034,lo+.032),(y-.034,hi-.032),(x+.034,hi-.032)]
                for a,d,c,e in ((outer,.181,inner,.202),(inner,.202,
                        [(x+.049,lo+.047),(y-.049,lo+.047),
                         (y-.049,hi-.047),(x+.049,hi-.047)],.182)):
                    vs=[self.p(u,depth,z) for ring,depth in ((a,d),(c,e)) for u,z in ring]
                    self.trim('Cover',vs,[(n,(n+1)%4,(n+1)%4+4,n+4) for n in range(4)])
        for x in (l+.039,r-.039):
            self.pier('Stone',x-.041,x+.041,head+.065,.209)
            self.box('Steel',x-.013,x+.013,.197,.218,foot,head+.03)
        self.box('Graphite',l,r,.082,.221,head,head+.067)
        self.box('Obsidian',l+.073,r-.073,.123,.200,foot-.031,foot+.021)

    def glazed_guard(self,l,r,z,d):
        # Dark glazing with only the edge posts, fixing discs and thin rails.
        # Return both ends to the wall and leave a gap below each pane.
        for x in (l,r):
            self.box('Obsidian',x-.022,x+.022,d-.021,d+.021,z,z+.96)
            self.box('Obsidian',x-.023,x+.023,.126,d+.025,z+.943,z+.995)
            self.box('Smoked',x-.009,x+.009,.167,d-.035,z+.061,z+.914)
        for i in range(4):
            x=l+i*(r-l)/4
            y=l+(i+1)*(r-l)/4
            self.panel('Smoked',x+.009,y-.009,z+.063,z+.916,d,self.glass)
            for u in (x+.062,y-.062):
                for h in (z+.145,z+.823):
                    self.box('Alu',u-.012,u+.012,d-.015,d+.024,h-.012,h+.012)
        for h in (.018,.942):
            self.box('Obsidian',l-.025,r+.025,d-.023,d+.027,z+h,z+h+.047)

    def apron(self, l, r, b, deep):
        self.box('Stone', l, r, .033, deep, b-.241, b)
        self.box('Graphite', l-.009, r+.009, deep-.074, deep+.036, b-.249, b-.077)
        self.box('Zinc', l-.014, r+.014, deep-.116, deep+.067, b-.086, b-.061)
        self.box('Curb', l, r, .057, deep+.017, b-.053, b+.019)
        for x in (l+.075, r-.074):
            self.box('Graphite', x-.043, x+.043, .061, deep-.042, b-.302, b-.238)


    def pipe(self, x, top, material='Obsidian'):
        """Octagonal downspout, open mouth, bent shoe and collar brackets."""
        from math import cos, pi, sin
        foot = self.grade(x, .211)+.089
        for z, d, h, e, radius in (
                (foot, .275, foot+.138, .165, .047),
                (foot+.138, .165, top-.243, .165, .047),
                (top-.243, .165, top, .352, .047)):
            ring = [(radius*cos(i*pi/4), radius*sin(i*pi/4)) for i in range(8)]
            verts = [self.p(x+a, depth-b, height) for height, depth in ((z, d), (h, e)) for a,b in ring]
            self.trim(material, verts, [(i, (i+1)%8, 8+(i+1)%8, 8+i) for i in range(8)])
        for i in range(ceil((top-foot-.65)/1.652)):
            z = foot+.441+1.652*i
            self.box('Graphite', x-.068, x+.068, .076, .222, z, z+.041)


def gables(left, middle, right):
    # North: high western bay on the viewer's right. The upper windows
    # hidden by the June tree retain the April reading and roof heights.
    for i, w in enumerate((left, middle, right)):
        w.base_course('DarkBrick', .249, .06)
        w.courses('Brick', 0., w.w, .249, 8.008, ('Clay','Brick','Brick','Clay'))
        w.rake('Clay', .224 if i == 1 else .482)
        w.box('Stone', .003, w.w-.003, .048, .101, .201, .269)
    # Narrow openings and vertical soldier band beneath the small gable.
    left.opening_brick(3.96, 4.92, 3.419, 4.926, 1, tint='Smoked')
    left.opening_brick(2.632, 3.579, 6.046, 7.522, 1, tint='Smoked')
    soldier(left,.016,left.w-.016,5.449,5.684)
    left.pipe(.211, left.height(.211)-.133)
    # Recess and low window left of the garage in the June view.
    for z in (3.615, 6.252):
        middle.window(.594, 1.344, z, z+1.661, 1, 'Bark', 'Smoked')
    middle.window(.857,1.729,1.132,1.811,2,'Graphite','Smoked')
    right.garage(.491,3.117)
    # No second garage grille to the right. The continuous brick pier is
    # topped by a row of upright bricks under a short balcony return.
    soldier(right,4.34,right.w-.017,2.174,2.404)
    right.apron(.178,4.422,2.427,1.337)
    right.glazed_guard(.239,4.386,2.446,1.264)
    right.glazed_guard(4.452,right.w-.043,2.446,.527)
    right.box('Stone',4.385,right.w-.017,.049,.624,2.410,2.446)
    # The dark wood band wraps a step in the balcony edge.
    for i in range(5):
        z=1.882+i*.101
        right.box('Earth' if i%2 else 'Bark',.152,4.436,1.315,1.38,z,z+.096)
        right.box('Earth',4.411,4.469,.536,1.375,z,z+.096)
    right.box('Frame',.149,4.454,1.31,1.392,2.383,2.448)
    # Sliding pair at left, a projecting glazed bay with a narrow side
    # return at right, a shared steel flashing above both.
    right.window(.471,1.923,2.505,4.39,2,'Earth','Smoked')
    right.box('Bark',.303,2.146,.073,.492,4.437,4.573)
    for x in (.327,2.033):
        right.box('Obsidian',x-.029,x+.029,.082,.154,3.876,4.101)
    a,b=2.208,4.257
    right.box('Obsidian',a-.077,b+.066,.057,.609,3.365,4.843)
    for i in range(3):
        x=a+i*(b-a)/3
        y=a+(i+1)*(b-a)/3
        right.panel('Pane3',x+.019,y-.019,3.447,4.763,.632,right.glass)
    for x in (a,b):
        right.box('Graphite',x-.043,x+.043,.508,.673,3.363,4.845)
        d=x+.082 if x==b else x-.083
        right.box('Smoked',d-.011,d+.011,.172,.563,3.443,4.762)
    for z in (3.365,4.763):
        right.box('Graphite',a-.055,b+.102,.086,.679,z,z+.083)
    right.box('Steel',.093,4.577,.058,.733,4.853,4.961)
    right.box('Zinc',.086,4.592,.685,.771,4.833,4.886)
    right.opening_brick(.703, 1.485, 6.259, 7.319, 1)
    right.opening_brick(2.016, 4.512, 6.067, 7.423, 3, (2,))
    peak, high = max(right.top, key=lambda p:p[1])
    assert 2.42 < peak < 2.45 and abs(high-10.44) < .002
    for x in (peak-.483, peak+.483):
        right.window(x-.268, x+.268, 8.544, 9.278, 1, 'Earth', 'Smoked')
        right.box('Bark', x-.325, x+.325, .102, .231, 9.313, 9.37)
    right.pipe(right.w-.098, right.height(right.w-.098)-.12)


def rear_crown(w):
    # Only the high western gable above existing generic lights at z=7.808.
    # Three dark upper windows face south, not two as on the north facade.
    peak,h=max(w.top,key=lambda p:p[1])
    valley,z=min(w.top,key=lambda p:p[1])
    assert abs(h-10.44)<.003 and 1.65<peak<1.67 and 4.91<valley<4.95
    w.rake('Brick',.43,base=7.832,stop=valley)
    for x in (peak-.897,peak,peak+.897):
        assert min(w.height(x-.31),w.height(x+.31))>9.505
        w.window(x-.253,x+.253,8.485,9.265,1,'Obsidian','Smoked')
        w.box('Bark',x-.312,x+.312,.08,.219,9.309,9.357)
        w.box('Zinc',x-.301,x+.301,.071,.247,8.389,8.411)


def soldier(w,l,r,b,t):
    n=round((r-l)/.099)
    for i in range(n):
        x=l+i*(r-l)/n
        w.box('Clay' if i%4==0 else 'Brick',x+.004,x+(r-l)/n-.004,.052,.086,b,t)


def maple_bay(w, left, right, h):
    """Applied gable and tiled rake on the visible end of each staggered bay."""
    c = (left+right)/2
    sill, eave, peak = 2.48, h-1.263, h-.044
    w.courses('Ivory', left, right, sill, eave, ('Sand','Ivory','WhiteBrick','Ivory','Sand'))
    # The registered RC roof stays intact. Only the front face has a rake.
    w.skin('Ivory', [w.p(x, .053, z) for x,z in ((left, eave), (right, eave), (c, peak))])
    for l,r,a,b in ((left, c, eave, peak), (c, right, peak, eave)):
        w.slope('Bark', l, r, .05, .436, a-.069, b-.069, .156)
        w.slope('DarkBrick', l, r, .394, .481, a-.054, b-.054, .145)
        n = ceil((r-l)/.163)
        for j in range(n):
            x, y = l+(r-l)*j/n, l+(r-l)*(j+1)/n
            z, t = a+(b-a)*j/n, a+(b-a)*(j+1)/n
            w.slope('Clay' if j%5==0 else 'Brick', x, y, .047, .523, z, t, .075)
            w.slope('Brick', x+.001, x+.032, .064, .541, z+.022, z+.022+(t-z)*.032/(y-x), .063)
    # Two horizontal mullions divide the dark vertical light.
    a, b = c-.743, c+.462
    w.window(a, b, 5.016, 9.238, 1, 'Obsidian', 'Pane3')
    for z in (6.323, 7.661):
        w.box('Obsidian', a, b, .144, .202, z, z+.069)
        w.box('Zinc', a+.01, b-.01, .189, .217, z+.051, z+.072)
    w.panel('Shade', c-.775, c+.506, 2.481, 4.656, .116)
    w.panel('Earth', c-.664, c+.399, 2.534, 4.601, .142, w.trim)
    for i in range(8):
        x = c-.632+i*.128
        w.panel('Bark' if i%3 else 'Earth', x, x+.121, 2.609, 4.512, .16, w.trim)
    for x in (c-.708, c+.449):
        w.box('Obsidian', x-.037, x+.037, .098, .208, 2.493, 4.676)
    w.box('Steel', c+.251, c+.286, .162, .23, 3.327, 3.728)
    w.box('Earth', c-1.083, c+.819, .049, .831, 4.617, 4.792)
    w.box('Bark', c-1.091, c+.824, .819, .852, 4.623, 4.791)
    w.box('Zinc', c-1.101, c+.836, .076, .863, 4.789, 4.835)
    for j in range(8):
        x = c-.923+j*.22
        w.box('Bark', x-.102, x+.102, .171, .811, 4.597, 4.637)
    w.box('Graphite', c-.258, c-.01, .428, .678, 4.549, 4.608)
    w.box('Light', c-.238, c-.029, .447, .656, 4.537, 4.557)
    w.pipe(right-.142, eave-.195)


def low_rail(w,l,r,b):
    for z in (.114,.38):
        w.box('Obsidian',l-.037,r+.037,.239,.282,b+z,b+z+.037)
    for x in (l+.029,r-.029):
        w.box('Graphite',x-.022,x+.022,.15,.269,b+.088,b+.454)


def barrel_canopy(w,l,r,z):
    # Pantile profile, broad semicircular ridges and their turned-down ends.
    # Only the shallow canopy above the brown door, not the main RC roof.
    from math import cos, sin, pi
    fall=.255
    def tile(x,d,v):
        return w.p(x,d,z+v-fall*(d-.076))
    def rib(mat,a,b,drop=.0):
        vs=[tile(x,d,h) for h in (-.057-drop,-drop) for x,d in ((a,.08),(a,.739),(b,.739),(b,.08))]
        w.trim(mat,vs,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    rib('Bark',l,r)
    for x in (l+.042,r-.136):
        rib('Earth',x,x+.093,.057)
    n=round((r-l)/.208)
    pitch=(r-l)/n
    for i in range(n):
        center=l+(i+.5)*pitch
        for j in range(2):
            a=.083+j*.351
            b=a+.373
            # The higher tile overlaps the toe of the one below.
            arc=[(-.46*pitch*cos(q*pi/8),.022+.073*sin(q*pi/8)+.014*(1-j)) for q in range(9)]
            verts=[tile(center+x,d,h)for d in (a,b)for x,h in arc]
            verts+=[tile(center+x,b,h-.024)for x,h in arc]
            faces=[(q,9+q,10+q,1+q) for q in range(8)]
            faces+=[(9+q,18+q,19+q,10+q) for q in range(8)]
            w.trim('Ochre' if (i+3*j)%5 else 'Clay',verts,faces)


def west_entry(w):
    # The road rises to the left. The stairs are shallow relief only.
    # The green service door is on an adjoining retaining wall in the gap
    # between nos. 26-12 and 26-14. Do not move it onto this GIS frontage.
    l,r=2.987,4.135
    w.skirt('Shade',l-.044,r+.043,1.238,.093)
    w.skirt('Earth',l+.045,r-.04,1.171,.152,w.trim)
    for x in (l,r):
        w.pier('Bark',x-.047,x+.047,1.238,.184)
    w.box('Bark',l-.047,r+.048,.064,.194,1.164,1.241)
    for j in range(4):
        z=-.46+j*.433
        w.panel('Bark',l+.043,r-.038,z,z+.009,.156,w.trim)
    for z in (-.553,.739):
        w.box('Steel',l+.02,l+.091,.14,.212,z,z+.088)
    w.box('Alu',r-.159,r-.128,.149,.217,-.047,.284)
    w.box('Graphite',l-.025,r+.041,.143,.226,-.685,-.61)
    w.pier('Curb',l-.147,r+.094,-.689,.368)
    barrel_canopy(w,2.438,4.411,1.879)
    w.window(1.863,2.486,.446,1.056,2,'Earth','Smoked')
    w.box('Zinc',1.804,2.542,.097,.26,.352,.385)

    # Outer brick cheek, metal rail and stepped coping read from the
    # western views. It descends to the right toward this lower door.
    x0,x1=.055,2.823
    top,bottom=2.363,-.649
    n=18
    for i in range(n):
        a=x0+(x1-x0)*i/n
        b=a+(x1-x0)/n
        z=top-(top-bottom)*i/n
        w.skirt('Brick' if i%4 else 'Clay',a,b,z-.035,.256)
        w.box('Stone',a-.004,b+.003,.197,.343,z-.054,z)
    w.slope('Curb',x0,x1,.257,.368,top+.108,bottom+.108,.102)
    w.slope('Graphite',x0,x1,.272,.328,top+.649,bottom+.649,.044)
    for i in range(5):
        x=x0+(x1-x0)*i/4
        z=top+(bottom-top)*i/4
        w.box('Graphite',x-.018,x+.018,.282,.313,z+.073,z+.635)
    for z in (2.63,2.84,3.059):
        w.box('Graphite',.031,.554,.197,.273,z,z+.039)
    for x in (.063,.514):
        w.box('Graphite',x-.024,x+.024,.216,.247,2.328,3.086)


def parking_screen(w):
    # Apparent lower opening with a pale wall seen beyond a low picket
    # fence. No through route is cut in the registered shell.
    l,r=5.336,w.w-.291
    w.skirt('Shade',l,r,1.369,.102)
    w.skirt('PearlWhite',l+.088,r-.132,1.293,.114)
    for x in (l+.016,r-.026):
        w.pier('Earth',x-.035,x+.035,1.362,.185)
    w.box('Frame',l+.046,r-.056,.083,.169,1.253,1.369)
    w.skirt('Earth',7.771,8.995,1.25,.134,w.trim)
    for z in (.42,.711):
        w.box('Bark',6.001,7.21,.113,.135,z,z+.049)
    # Only the left portion is screened. Use a sloped plinth and two ties.
    w.pier('Concrete',l+.015,7.873,-.408,.23)
    for z in (-.31,.034):
        w.box('Earth',l+.024,7.861,.231,.269,z,z+.045)
    for j in range(17):
        x=l+.041+j*.146
        path=((x,-.411),(x+.113,-.411),(x+.113,.197),(x+.0565,.259),(x,.197))
        verts=[w.p(u,d,z)for d in (.26,.311)for u,z in path]
        faces=[(i,(i+1)%5,5+(i+1)%5,5+i) for i in range(5)]
        faces.extend([(0,3,2,1),(0,4,3),(5,6,7,8),(5,8,9)])
        w.trim('Earth' if j%5 else 'Bark',verts,faces)
    soldier(w,l-.048,r+.04,1.385,1.601)


def west_maple(w,h):
    w.base_course('Clay',.052,.057)
    w.courses('Brick',0.,w.w,.052,2.353,('Brick','Clay','Clay','DarkBrick'))
    w.courses('Ivory',0.,w.w,2.354,h-.034,('Ivory','WhiteBrick','Ivory','Sand'))
    west_entry(w)
    parking_screen(w)
    # No. 26-12 has a tall end strip, a narrow light and a wider slider
    # on each of the three levels, then one small light under the apex.
    w.window(.562,1.235,2.672,9.475,1,'Obsidian','Pane3')
    for z in (4.877,7.226):
        w.box('Obsidian',.556,1.239,.133,.198,z,z+.051)
    for low,high in ((2.462,3.703),(4.984,6.093),(7.388,8.52)):
        for x,y,n in ((3.066,4.088,1),(5.735,8.083,2)):
            w.window(x,y,low,high,n,'Obsidian','Pane3')
            low_rail(w,x,y,low)
    w.window(5.002,5.486,9.243,9.796,1,'Earth','Smoked')
    for a,b,v,u in ((0.,5.172,h-1.041,h-.044),(5.172,w.w,h-.044,h-1.014)):
        w.slope('Bark',a,b,.06,.447,v-.092,u-.092,.142)
        w.slope('Earth',a,b,.043,.488,v-.039,u-.039,.127)
        n=ceil((b-a)/.191)
        for j in range(n):
            x,y=a+j*(b-a)/n,a+(j+1)*(b-a)/n
            p,q=v+j*(u-v)/n,v+(j+1)*(u-v)/n
            w.slope('Ochre' if j%4 else 'Clay',x+.002,y-.002,.064,.501,p,q,.063)
    w.pipe(w.w-.102,h-1.136,'Earth')


def maple(walls,end,h):
    west_maple(walls[0],h)
    # Short turn at the downspout. The address plate is indicated only by
    # its blue backing. The adjoining building's 26-14 is never copied.
    end.base_course('Brick',.067,.051)
    end.courses('Brick',0.,end.w,.067,2.354,('Clay','Brick','Clay','Brick'))
    end.courses('Ivory',0.,end.w,2.355,h-.042,('Ivory','WhiteBrick','Ivory','Sand'))
    end.box('Alu',.435,.786,.064,.105,1.012,1.24)
    end.panel('Navy',.45,.771,1.025,1.227,.108,end.trim)
    end.window(1.087,1.683,2.688,9.519,1,'Obsidian','Pane3')
    for z in (4.868,7.242):
        end.box('Obsidian',1.078,1.685,.128,.186,z,z+.053)
    # The three oblique returns remain a partial, repeated approximation.
    for back in walls[1:]:
        back.base_course('Clay',.052,.057)
        back.courses('Clay',0.,back.w,.052,2.478,('Brick','DarkBrick','Clay','Brick','DarkBrick'))
        back.box('Stone',.007,back.w-.007,.054,.212,2.362,2.479)
        maple_bay(back,0.,back.w,h)
        back.guard(.064,back.w-.104,2.48,.283,.961)


def build(obj, component, h, batches):
    key = obj.name
    assert int(obj['floors']) == 3 and abs(h-{MAPLE:10.83, GABLES:10.44}[key]) < .001, key
    paving = Pavement(obj)
    if key == MAPLE:
        walls = [Front(obj, component, paving, edge) for edge in (WEST, *SAW)]
        for wall in walls:
            remove_old(key, wall, batches)
        end = Front(obj, component, paving, END)
        remove_old(key, end, batches)
        maple(walls, end, h)
        obj['profile'] = 'maple_village_sawtooth'
    else:
        walls = [Front(obj, component, paving, edge) for edge in NORTH]
        remove_gables(walls, batches)
        gables(*walls)
        rear_crown(Front(obj, component, paving, SOUTH))
        obj['profile'] = 'gail_26_twin_gables'
    obj['front_grade_estimate'] = True
