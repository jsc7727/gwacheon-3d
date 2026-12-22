"""Shopfronts on Gwacheon-daero 6ga-gil, fitted to the original GIS walls.

Wall distance increases towards the right of each street view. The wrapping
north and west faces of Urban meet at a separate 7.51 m diagonal frontage.
HEIGHT is from the register. FLOORS holds the fitted storey lines below
the coping. These estimates are independent of the pavement grade.
"""
from math import ceil, hypot

from frontage_grade import Pavement
from south_retail import Face

SOHO, URBAN = KEYS = ('B_13072', 'B_12211')
FLOORS = {SOHO: (0., 5.04, 9.72, 14.29, 18.86, 23.43, 28.15),
          URBAN: (0., 5.21, 9.88, 14.55, 19.22, 24.01)}
HEIGHT = {SOHO: 28.15, URBAN: 26.67}


class Shop(Face):
    """Reuse the grade, door fittings and lettering of the 2-gil frontages."""
    def __init__(self, obj, component, paving, start, end):
        a, b = (obj.data.vertices[i].co for i in (start, end))
        self.key = obj.name
        self.z = FLOORS[self.key]
        self.p = paving
        self.x, self.y = a[0]+obj.location.x, a[1]+obj.location.y
        self.w = hypot(b[0]-a[0], b[1]-a[1])
        self.c, self.s = (b[0]-a[0])/self.w, (b[1]-a[1])/self.w
        self.skin, self.trim, self.glass, self.detail, self.sign = [
            component(name) for name in ('Facade', 'Trim', 'Glazing', 'Detail', 'Sign')]

    def legend(self, text, mat, l, r, z, h, depth=.455):
        from fieldwork import lettering
        lettering(self.sign, self.xyz, text, mat, (l+r)/2, z, depth, r-l, h)

    def joints(self, l, r, b, t, columns, rows, d, mat='Zinc'):
        for i in range(1, columns):
            x = l+(r-l)*i/columns
            self.panel(mat, x-.009, x+.009, b, t, d)
        for j in range(1, rows):
            z = b+(t-b)*j/rows
            self.panel(mat, l, r, z-.008, z+.008, d+.003)

    def show(self, l, r, bays, entrance=None, head=3.79):
        """Single horizontal shop header above a grade-following sill."""
        self.base('Obsidian', l, r, head, .059)
        width = (r-l)/bays
        for i in range(bays):
            a = l+i*width
            b = a+width
            tint = ('Pane0', 'Pane3', 'Smoked', 'Pane3')[i % 4]
            self.base(tint, a+.03, b-.03, head-.04, .108, self.glass)
            if i == entrance:
                self.door((a+b)/2, min(1.88, width-.09))
            else:
                steps = ceil(width/.14)
                for j in range(steps):
                    x = a+width*j/steps
                    y = x+width/steps
                    floor = self.grade((x+y)/2, .189)
                    self.panel('Steel', x, y, floor-.031, floor+.103, .189)
            self.box('Obsidian', a-.031, a+.031, self.grade(a, .16)-.034, head, .09, .196)
        self.box('Obsidian', r-.031, r+.031, self.grade(r, .16)-.034, head, .09, .196)
        self.box('Obsidian', l, r, 2.65, 2.727, .094, .198)
        self.box('Steel', l-.035, r+.035, head-.085, head, .074, .218)

    def window(self, l, r, b, t, count, light=False, operable=False):
        """Recessed pane, spandrel, small side lights and aluminium drip edge."""
        frame = 'Alu' if light else 'Obsidian'
        self.panel('Shade', l, r, b, t, .093)
        if operable:
            cuts = [l, l+.65, (l+r)/2, r-.65, r]
        else:
            cuts = [l+(r-l)*i/count for i in range(count+1)]
        for i, (a, c) in enumerate(zip(cuts, cuts[1:])):
            k = (i+int(b*11)+int(l*3)) % 7
            tint = ('Pane1', 'Pane0', 'Pane1', 'Pane2', 'Pane0', 'Pane1', 'Pane2')[k]
            self.panel(tint, a+.023, c-.023, b+.032, t-.037, .116, self.glass)
            if k in (0, 4):
                self.panel('Blind', a+.044, c-.044, t-.46-k*.12, t-.044, .123, self.glass)
            if operable and i in (0, 3):
                low, high = b+.76, t-.61
                for u in (a+.066, c-.066):
                    self.box('Graphite', u-.018, u+.018, low, high, .121, .204)
                for z in (low, high):
                    self.box('Graphite', a+.047, c-.047, z-.029, z+.029, .12, .211)
                self.panel('Pane3', a+.088, c-.088, low+.027, high-.027, .166, self.glass)
            self.box(frame, a-.026, a+.026, b, t, .094, .186)
        self.box(frame, r-.026, r+.026, b, t, .094, .186)
        for z in (b, b+.742, t):
            self.box(frame, l-.03, r+.03, z-.03, z+.03, .091, .192)
        self.box('Alu', l-.066, r+.066, b-.078, b-.032, .06, .277)

    def service(self):
        """Unconfirmed returns and side walls. Keep the actual notches and omit lettering."""
        w = self.w
        h = HEIGHT[self.key]
        stone = 'Concrete' if self.key == SOHO else 'Building'
        self.base('Zinc', 0, w, self.z[1], .043)
        self.panel(stone, 0, w, self.z[1], h, .048)
        self.joints(0, w, self.z[1], h, ceil(w/1.56), round((h-self.z[1])/.96), .058,
                    'Zinc' if self.key == SOHO else 'Concrete')
        if w > 3.2:
            bays = max(1, round(w/4.32))
            for j in range(1, len(self.z)-1):
                b, t = self.z[j:j+2]
                self.box('Curb', 0, w, b-.093, b+.021, .046, .146)
                for i in range(bays):
                    if bays > 3 and i == bays//2:
                        continue
                    x = (i+.5)*w/bays
                    self.window(x-.93, x+.93, b+1.19, t-1.06, 2, self.key == URBAN)
        self.box('Alu', 0, w, h-.19, h, .021, .189)


def brick(f, l, r, b, t):
    """Mixed red brick facing with running-bond joints on both podium levels."""
    f.box('Clay', l, r, b, t, .041, .209)
    rows = max(1, round((t-b)/.118))
    for j in range(rows):
        z = b+(t-b)*j/rows
        top = b+(t-b)*(j+1)/rows
        f.panel('Earth', l, r, z, z+.009, .216)
        for i in range(ceil((r-l)/.39)+1):
            a = l+.39*i-(j % 2)*.195
            if l < a < r:
                f.panel('Earth', a, min(r, a+.01), z+.01, top, .216)
            k = (i*17+j*23+i*j*3) % 13
            if k < 7:
                f.panel(('Brick', 'Brick', 'Brick', 'Brick', 'Earth', 'DarkBrick', 'Brick')[k],
                        max(l, a+.012), min(r, a+.388), z+.011, top-.002, .219)


def soho(f, main):
    w = f.w
    g, s = f.z[1:3]
    f.base('DarkBrick', 0, w, s, .046)
    if main:
        shops = ((.29, 6.13, 4, 3), (6.61, 13.24, 4, 0), (13.72, w-.29, 4, 2))
    else:
        shops = ((.21, w-.19, 2, None),)
    for l, r, n, door in shops:
        f.show(l, r, n, door, 3.91)
        if not main:f.window(l, r, g+.08, s-.82, n+1)
        if l > .5:
            f.base('Stone', l-.48, l, .31, .21)
            brick(f, l-.48, l, .31, 3.91)
    if main:
        # The June 6ga-gil photo shows one long second-storey ribbon.
        # The wider brick piers belong to the shop floor only.
        f.window(.29, w-.29, g+.048, s-.79, 17)
        for x in (3.43,6.31,9.91,11.35,15.18,17.64):
            f.box('Obsidian',x-.043,x+.043,g+.05,s-.78,.16,.218)
        f.box('Concrete',0,w,s-.53,s+.29,.041,.612)
        f.joints(.06,w-.06,s-.49,s+.246,17,1,.616,'Zinc')
    for a, b in ((0, shops[0][0]), (shops[-1][1], w)):
        f.base('Stone', a, b, .31, .21)
        brick(f, a, b, .31, 3.91)
        brick(f, a, b, g, s-.82)
    for low, high in ((3.91, g), (s-.82, s)):
        brick(f, 0, w, low, high)
        f.box('Stone', 0, w, low-.077, low, .079, .249)
        f.box('Zinc', 0, w, high-.037, high+.032, .061, .283)
    f.panel('Concrete', 0, w, s, f.z[-1], .058)
    for j in range(2, 6):
        b, t = f.z[j:j+2]
        f.joints(0, w, b, t, round(w/1.25), 5, .069)
        if main:
            if j in (2,3):
                f.window(5.29,9.76,b+.87,t-1.18,4,operable=True)
                f.window(10.31,w-5.26,b+.87,t-1.18,4,operable=True)
            elif j==4:
                f.window(10.31,w-5.26,b+.87,t-1.18,4,operable=True)
            else:
                f.window(10.31,w-5.26,b+.34,t-.62,4,operable=True)
                for i in range(3):
                    x=w-4.67+1.678*i
                    f.window(x,x+1.025,b+.42,t-.74,1)
        else:
            f.window(.23,w-.23,b+.32,t-1.04,3)
    if main:
        # Continuous side glazing with narrow dark spandrels instead of
        # full-width ledges cutting through the stone every storey.
        for a,c,lo,hi,n in ((.27,4.734,3,6,4),(w-4.66,w-.236,2,5,4),(5.285,9.771,4,6,4)):
            f.window(a,c,f.z[lo]+.386,f.z[hi]-.651,n)
            for j in range(lo,hi):
                for z in (f.z[j]+1.005,f.z[j]+2.871):
                    f.box('Graphite',a,c,z-.029,z+.029,.13,.215)
                if j>lo:
                    y=f.z[j]
                    f.panel('Pane0',a,c,y-.594,y+.336,.126,f.detail)
                    for dz in (-.594,.336):
                        f.box('Graphite',a,c,y+dz-.028,y+dz+.031,.124,.192)
        for i in range(8):
            x=5.364+.592*i
            f.box('Steel',x,x+.077,f.z[4]+.24,f.z[-1]-.027,.174,.492)
            f.box('Alu',x,x+.081,f.z[4]+.24,f.z[-1]-.027,.49,.543)
        # Tenant name prefix and temporary real estate banners are unreadable.
        f.signboard('아동청소년발달센터','Frame','Obsidian',14.961,f.z[5]-.482,9.147,.843,.41)
        for x in (10.34,15.43):
            f.panel('Blue',x,x+4.15,f.z[5]-2.54,f.z[5]-.929,.138,f.detail)
            f.box('Yellow',x,x+4.15,f.z[5]-1.247,f.z[5]-.942,.147,.176,f.detail)
            for dx in (1.347,2.781):
                f.box('Graphite',x+dx,x+dx+.044,f.z[5]-2.54,f.z[5]-.94,.171,.211)
    f.cap('Zinc')


def parapet(f, spans):
    # Inset look behind the open white frame. Keep the roof plane, core and
    # PV supports at register height and the entire trim within that height.
    w, z, h = f.w, f.z[-1], HEIGHT[URBAN]
    f.panel('Smoked', 0, w, z, h, .051)
    f.box('PearlWhite', 0, w, h-.558, h, -.083, .482)
    f.box('Building', 0, w, z, z+.266, .04, .385)
    for i in range(spans+1):
        x = i*w/spans
        f.box('PearlWhite', max(0, x-.31), min(w, x+.31), z+.266, h-.558, .019, .482)
    for i in range(4):
        y = z+.348+i*.189
        f.box('Alu', 0, w, y, y+.037, .198, .237)
    for i in range(spans*3):
        x = w*i/(spans*3)
        f.box('Steel', x, x+.028, z+.267, z+1, .183, .222)
    f.joints(0, w, h-.558, h, spans*3, 1, .49, 'Concrete')


def urban_glazing(f, spans, zones):
    w = f.w
    for j in range(1, 5):
        b, t = f.z[j:j+2]
        f.panel('Building', 0, w, b, t, .058)
        f.joints(0, w, b, t, ceil(w/1.11), 5, .068, 'Concrete')
        for a, c, n in zones:
            f.window(a, c, b+.111, t-1.038, n, True)
            f.box('Alu', a, c, b+2.43, b+2.483, .109, .183)
        f.box('PearlWhite', 0, w, t-.971, t-.121, .066, .202)
        f.joints(0, w, t-.971, t-.121, ceil(w/1.08), 1, .213, 'Concrete')
        f.box('Brass', 0, w, t-.117, t+.026, .033, .314)
        f.box('Yellow', 0, w, t-.067, t+.012, .31, .326)
    parapet(f, spans)


def film(f,l,r,b,t,count,mat):
    """Opaque window vinyl separated by the existing glazing mullions."""
    width=(r-l)/count
    for i in range(count):
        start=l+width*i+.049
        stop=l+width*(i+1)-.049
        f.panel(mat,start,stop,b,t,.14,f.detail)
        f.box('Alu',start,stop,b+.822,b+.869,.149,.19)
        f.box('Alu',start,stop,t-.398,t-.352,.149,.19)


def urban(f, edge):
    w = f.w
    _, g, second, third, fourth, fifth = f.z
    f.base('Zinc', 0, w, g, .047)
    f.box('Brass', 0, w, g-.116, g+.018, .044, .329)
    f.joints(0, w, 0, g-.12, ceil(w/1.08), 5, .056)
    if edge == 4:  # The diagonal face of the corner, not a straightened wall.
        f.show(.18, w-.18, 5, None)
        urban_glazing(f, 1, ((.26, w-.26, 6),))
        f.signboard('어반부동산', 'Frame', 'Navy', w/2, g-.719, w-.17, 1.072)
        f.signboard('Dion hair', 'Frame', 'Obsidian', w/2, second-.588, w-.14, .889)
        f.signboard('과천바른담한의원', 'Frame', 'Obsidian', w/2, third-.65, w-.12, .997)
        # Colour break and lettering on the corner in the November publication.
        f.box('Crimson',.395,w-.395,fourth-1.017,fourth-.159,.188,.367,f.detail)
        f.legend('파워점핑','Yellow',.613,w*.573,fourth-.588,.582,.416)
        f.legend('줄넘기','Frame',w*.59,w-.55,fourth-.588,.582,.416)
        film(f,.26,w-.26,third-3.939,third-1.213,6,'Obsidian')
        f.legend('한의원','Yellow',1.07,w-1.07,third-2.296,1.13,.246)
        film(f,.26,w-.26,fifth-4.25,fifth-1.32,6,'Navy')
        dentist(f,w*.5,fifth-2.66)
        f.signboard('이주영치과의원', 'Frame', 'Navy', w/2, fifth-.709, w-.1, 1.117)
    elif edge == 3:  # 6ga-gil. Broad lobby glazing, pharmacy, then the dark portal.
        f.show(.17, 3.89, 3)
        f.show(4.31, 6.81, 1, 0)
        f.show(7.23, w-3.64, 5, 1)
        for a, b in ((3.89, 4.31), (6.81, 7.23), (w-3.64, w-3.14), (w-.42, w)):
            f.base('Steel', a, b, g-.13, .223)
        f.base('Obsidian', w-3.14, w-.42, 3.64, .067)
        f.box('Stone', w-3.14, w-.42, 3.64, 3.99, .052, .398)
        f.box('Light', w-2.5, w-1.06, 3.565, 3.626, .289, .369)
        urban_glazing(f, 4, ((.171, 3.89, 3), (4.31, 6.81, 2), (7.23, w-.23, 9)))
        # Narrow full-height glazed bay above the double doors.
        f.panel('Pane1', 4.31, 6.81, g, fifth, .334, f.glass)
        for x in (4.31, 5.56, 6.81):
            f.box('Alu', x-.039, x+.039, g, fifth, .257, .391)
        for y in f.z[1:-1]:
            for d in (0., 1.03, 2.58, 3.64):
                f.box('Alu', 4.31, 6.81, y+d, y+d+.052, .33, .399)
        for y in f.z[1:]:
            f.box('Brass', 4.29, 6.83, y-.117, y+.023, .327, .416)
        f.box('Frame', 7.23, w-3.61, g-1.314, g-.158, .217, .411, f.detail)
        for a, b, h in ((7.65, 8.46, .248), (7.928, 8.182, .83)):
            f.box('Green', a, b, g-.731-h/2, g-.731+h/2, .41, .46, f.detail)
        for i, c in enumerate('과천햇살약국'):
            x = 8.693+1.045*i
            f.legend(c, 'Crimson' if c == '약' else 'Navy', x, x+.941, g-.748, .817, .477)
        f.signboard('한의원', 'Yellow', 'Obsidian', 2.03, third-.65, 3.68, .99)
        # The 205 name cannot be read reliably. Retain the green sign band.
        f.box('Green',7.37,w-.48,second-1.02,second-.282,.227,.388,f.detail)
        f.signboard('REON FIT','PearlWhite','Obsidian',10.684,third-.597,6.635,.879,.396,.731)
        f.signboard('PT','Crimson','Obsidian',14.735,third-.597,1.39,.879,.396,.715)
        f.box('Green',15.441,w-.47,third-1.028,third-.157,.227,.394,f.detail)
        f.panel('Green',8.56,9.427,second-4.001,second-1.36,.147,f.detail)
        for i in range(5):
            x=7.53+i*2.13
            f.panel('Green',x,x+1.82,third-1.614,third-1.262,.152,f.detail)
        # The second of five shop bays is the door. Both decals
        # belong to the film on fixed panes, clear of its frame.
        pitch=(w-3.64-7.23)/5
        for i in (0,2,3,4):
            l=7.23+i*pitch
            sill=max(f.grade(l,.134),f.grade(l+pitch,.134))
            f.panel('PearlWhite',l+.051,l+pitch-.051,sill+.114,2.62,.136,f.detail)
            if i in (0,4):
                f.legend('약','Crimson',l+.264,l+pitch-.264,1.612,.87,.153)
        # Translucent green cross represented by an opaque window graphic.
        mid=7.23+3*pitch
        for a,c,low,high in ((mid-.588,mid+.588,1.33,1.677),(mid-.178,mid+.178,.915,2.1)):
            f.panel('Green',a,c,low,high,.147,f.detail)
        film(f,7.23,w-.23,fifth-4.539,fifth-1.154,9,'Rose')
        f.signboard('원탑수학', 'Frame', 'Navy', 12.48, fourth-.611, 7.36, .836)
        f.legend('MATH', 'Navy', 12.97, 16.7, fourth-1.89, .797, .233)
        f.signboard('디지털치과', 'Frame', 'Navy', 2.03, fifth-.709, 3.71, 1.119)
        f.signboard('오발레아카데미', 'Crimson', 'PearlWhite', 12.95, fifth-.621, 6.47, .912)
        f.signboard('BALLET', 'Crimson', 'Frame', 11.327, fifth-2.289, 7.752, 1.638, .316)
    else:  # Northern face, with a GIS step before the chamfer.
        large = edge == 9
        f.show(.16, w-.16, 8 if large else 2)
        urban_glazing(f, 3 if large else 1, ((.192, w-.192, 10 if large else 2),))
        if large:
            f.signboard('DIGITAL DENTISTRY', 'Steel', 'PearlWhite', w/2, fifth-2.48, w-.77, 1.15, .281)
            f.signboard('이주영치과의원', 'Frame', 'Navy', w/2, fifth-.709, w-.139, 1.113)
            f.box('Crimson', .12, w-.12, fourth-1.017, fourth-.159, .188, .367, f.detail)
        else:
            f.signboard('5F', 'Frame', 'Navy', w/2, fifth-.709, w-.087, 1.113)


# The shallow outer plaza is not an interior route. Footprints here and
# in the evidence file are in metres along and out from the directed wall.
STOP = (.832, 5.88, .372, .714)
STEPS = (9.426, 12.311, .246, 1.316)
PIERS = ((.026, .654, .042, .592), (6.108, 6.791, .042, .592))


def plinth(f, mat, l, r, d, e, top):
    """Level cap, with all four toes shaped to the triangulated ground."""
    corners = ((l, e), (r, e), (r, d), (l, d))
    for i, (x, y) in enumerate(corners):
        u, v = corners[(i+1) % 4]
        pts = []
        count = max(1, ceil(hypot(x-u, y-v)/.143))
        for j in range(count+1):
            s, a = x+(u-x)*j/count, y+(v-y)*j/count
            bottom = f.grade(s, a)-.025
            assert bottom < top
            pts += [f.xyz(s, -a, bottom), f.xyz(s, -a, top)]
        f.detail(mat, pts, [(j, j+2, j+3, j+1) for j in range(0, 2*count, 2)])
    f.detail(mat, [f.xyz(s, -a, top) for s, a in corners])


def rear_steps(f):
    l, r, d, e = STEPS
    ground = max(f.grade(l+(r-l)*i/16, a) for i in range(17) for a in (d, e))
    for i in range(3):
        edge, z = e-i*.348, ground+.123+i*.156
        if i:
            f.box('Concrete', l, r, z-.162, z, d, edge)
        else:
            plinth(f, 'Concrete', l, r, d, edge, z)
        f.box('Curb', l, r, z, z+.029, d, edge+.026)
        f.box('Graphite', l, r, z+.029, z+.036, edge-.073, edge-.044)
    for x in (l+.075, r-.075):
        for i in range(3):
            z = ground+.152+i*.156
            a = e-.108-i*.348
            f.box('Steel', x-.026, x+.026, z, z+.957, a-.026, a+.026)
        # Rails follow the nosings instead of the irregular slope below.
        for dz in (.614, 1.087):
            p = []
            for a in (d-.031, e+.084):
                z = ground+dz+(e-a-.108)*.156/.348
                p.extend(f.xyz(x+dx,-a,z+b) for dx, b in
                         ((-.027,0),(.027,0),(.027,.053),(-.027,.053)))
            f.detail('Steel',p,[(0,3,2,1),(4,5,6,7)]+[(j,(j+1)%4,(j+1)%4+4,j+4) for j in range(4)])


def parking(f):
    # A shaded mouth with receding soffit strips. The GIS body remains
    # closed and the descent is not extended under an unmeasured parcel.
    f.base('Obsidian', .352, 6.401, 3.542, .094)
    f.box('Steel', .287, 6.447, 3.532, 3.956, .066, .437)
    for x in (.349, 6.106):
        f.base('Stone', x, x+.239, 3.529, .399)
        for i in range(5):
            f.box('Yellow' if not i%2 else 'Graphite', x, x+.239,
                  -.174+i*.235, .061+i*.235, .379, .418)
    for i in range(3):
        a, b = .795+i*.334, 5.97-i*.334
        f.panel('Graphite', a, b, 3.309-i*.147, 3.383-i*.147, .101+i*.002)
    l,r,d,e = STOP
    z = f.grade(l+.127,e)
    plinth(f,'Curb',l,l+.337,d,e,z+.105)
    f.box('Graphite',l+.018,l+.317,z+.094,z+1.179,d+.008,e-.008)
    f.box('Alu',l+.03,l+.292,z+.131,z+.902,e-.009,e+.011)
    f.box('Steel',l+.253,r,z+.931,z+1.036,d+.125,d+.192)
    for i in range(15):
        s = l+.33+(r-l-.33)*i/15
        f.box('Crimson' if i%2 else 'Frame',s,s+(r-l-.33)/15,z+.933,z+1.036,d+.19,d+.21)


def soho_east(f, short=False):
    w = f.w
    g, s = f.z[1:3]
    f.base('DarkBrick', 0, w, s, .043)
    if short:
        f.show(.173,w-.172,2)
    else:
        parking(f)
        f.panel('Concrete',6.535,9.292,.229,3.923,.061)
        f.window(6.841,9.039,1.319,2.422,2)
        f.base('Graphite',9.407,12.337,3.916,.072)
        f.show(9.65,12.059,2,None,3.097)
        f.door(11.36,1.221)
        rear_steps(f)
        f.show(12.782,w-.229,5,1)
        f.signboard('과천부동산','Navy','Yellow',16.28,4.486,6.954,.93,.354)
        f.box('Navy',12.803,19.756,3.956,4.039,.346,.376)
        for l,r in ((.015,.33),(6.451,6.699),(9.187,9.392),(12.358,12.729),(w-.203,w)):
            f.base('Stone',l,r,.219,.202)
            brick(f,l,r,.213,3.924)
    for low,high in ((3.924,g),(s-.796,s)):
        brick(f,0,w,low,high)
        f.box('Zinc',0,w,high-.038,high+.037,.121,.29)
    f.window(.146,w-.146,g+.079,s-.82,3 if short else 15)
    f.panel('Concrete',0,w,s,f.z[-1],.049)
    for j in range(2,6):
        b,t=f.z[j:j+2]
        f.joints(0,w,b,t,ceil(w/1.21),5,.063)
        f.box('Alu',0,w,b+.074,b+.158,.046,.28)
        if short:
            if j>=3:
                f.window(.214,w-.176,b+.232,t-.497,3)
            continue
        if j==5:
            for i in range(3):
                x=.413+i*1.727
                f.window(x,x+.953,b+.792,t-.779,1)
        else:
            f.window(.234,5.497,b+.25,t-.438,4)
        f.window(5.989,10.526,b+.872,t-1.026,3)
        for x in (10.987,13.206):
            f.window(x,x+1.562,b+1.182,t-1.036,2)
        if j==2:
            f.window(15.194,w-.244,b+.872,t-1.026,3)
        else:
            f.window(15.194,w-.146,b+.219,t-.414,4)
    if not short:
        for a,c,lo,hi in ((.234,5.497,2,5),(15.194,w-.146,3,6)):
            for j in range(lo+1,hi):
                z=f.z[j]
                f.panel('Pane1',a,c,z-.445,z+.29,.134,f.detail)
                for i in range(5):
                    x=a+(c-a)*i/4
                    f.box('Graphite',x-.027,x+.027,z-.469,z+.31,.137,.21)
                f.box('Graphite',a,c,z-.196,z-.134,.133,.199)
    f.cap('Zinc')


def dentist(f,x,z):
    """Two shallow curved roots and crown read against a dark sign."""
    outline = ((0,.349),(-.225,.412),(-.384,.393),(-.442,.265),(-.426,.117),
               (-.354,.008),(-.313,-.239),(-.207,-.408),(-.144,-.388),
               (-.078,-.119),(0,-.078),(.078,-.119),(.144,-.388),
               (.207,-.408),(.313,-.239),(.354,.008),(.426,.117),(.442,.265),
               (.384,.393),(.225,.412))
    n=len(outline)
    pts=[f.xyz(x+a,-d,z+b) for d in (.398,.456) for a,b in outline]
    f.detail('PearlWhite',pts,[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]+
             [tuple(reversed(range(n))),tuple(range(n,2*n))])


def urban_east(f):
    w=f.w
    _,g,second,third,fourth,fifth=f.z
    f.base('Zinc',0,w,g,.049)
    f.joints(.481,w,0,g-.133,23,5,.061)
    # Visible left-hand opening. No inferred access through the building.
    f.base('Obsidian',.291,6.564,3.658,.073)
    for l,r,d,e in PIERS:
        plinth(f,'Concrete',l,r,d,e,3.68)
        for z in (.539,1.612,2.684):
            f.box('Steel',l,r,z,z+.016,e-.012,e+.009)
    f.box('Stone',0,6.813,3.653,4.119,.048,.631)
    for x in (1.471,3.338,5.201):
        f.box('Frame',x-.213,x+.213,3.563,3.668,.305,.378)
    f.window(7.217,9.315,1.138,2.638,2,True)
    f.show(10.071,11.731,1,0,3.071)
    for x in (9.647,12.114,13.936):
        f.base('Graphite',x-.018,x+.018,4.919,.092)
    # The canopy is clear of ground. A pale valance backs the white letters.
    f.show(14.318, w-.248, 8, 3, 3.625)
    f.box('Rose',14.177,w-.14,3.713,g-.102,.072,.383,f.detail)
    f.awning(14.229,w-.204,3.063,'Rose')
    f.box('Crimson',14.23,w-.205,2.878,2.922,1.217,1.245,f.detail)
    f.box('Crimson',16.008,25.18,3.827,4.819,.384,.421,f.detail)
    f.legend('baskin','Frame',17.128,19.569,4.311,.441,.462)
    f.legend('BR','Frame',19.737,20.858,4.337,.738,.477)
    f.legend('robbins','Frame',21.056,23.888,4.311,.441,.462)
    # Recessed frame and ribbed timber panel between the two glazing runs.
    # Align the panel to the glazing post beside the door, not across
    # the glass. Each vertical edge terminates at the paving elevation.
    post=14.318+(w-.248-14.318)*.5
    plinth(f,'Earth',post-.294,post+.294,.112,.252,3.688)
    for i in range(7):
        x=post-.267+.079*i
        f.box('Ochre',x,x+.046,min(f.grade(u,.303) for u in (x,x+.046))-.022,
              3.69,.232,.303,f.detail)
    for x in (14.111,w-.135):
        f.base('Rose',x-.078,x+.078,3.734,.264)
    for j in range(1,5):
        b,t=f.z[j:j+2]
        f.panel('Building',0,w,b,t,.058)
        f.joints(.04,w,b,t,23,5,.068,'Concrete')
        if j<4:
            for a,c in ((.227,4.662),(4.953,8.186)):
                f.window(a,c,b+.173,t-1.158,3,True)
            f.box('PearlWhite',.041,8.295,t-.977,t-.055,.102,.264)
        else:
            # Shadowed setback behind the four-storey end. Keep the surveyed
            # roof, aerial patches and body unchanged at their original levels.
            f.panel('Shade',0,8.232,b+.038,t-.094,.087)
            f.box('PearlWhite',0,8.316,b-.116,b+.241,.082,.654)
            for i in range(19):
                x=.165+i*.438
                f.box('Steel',x-.019,x+.019,b+.227,b+1.156,.427,.468)
            f.box('Alu',.04,8.216,b+1.14,b+1.195,.411,.489)
        for a,c,n in ((8.698,10.724,2),(11.184,13.925,2),(14.346,20.133,5),(20.48,w-.211,5)):
            f.window(a,c,b+.134,t-1.029,n,True)
        f.box('Brass',8.23,w,t-.074,t+.034,.108,.386)
        f.box('Yellow',8.223,w,t-.065,t+.011,.381,.407)
    for a,c,n in ((.227,4.662,3),(4.953,8.186,3),(8.698,10.724,2),(14.346,20.133,5),(20.48,w-.211,5)):
        film(f,a,c,g+.224,second-1.051,n,'Navy' if a>13 else 'Blue')
        if a>13:
            film(f,a,c,third+.284,fourth-1.047,n,'Crimson')
            film(f,a,c,fourth+.239,fifth-1.127,n,'Navy')
    f.legend('시원숨','Frame',1.067,4.236,g+2.459,.77,.174)
    f.legend('이비인후과','Frame',5.034,8.156,g+2.459,.753,.174)
    f.legend('보청기','Ivory',14.69,17.575,g+2.319,.876,.251)
    f.legend('어지럼증','Ivory',21.058,25.13,g+2.319,.876,.251)
    f.legend('파워점핑','Yellow',15.592,20.031,third+2.318,.892,.215)
    f.legend('줄넘기','Yellow',20.562,w-1.633,third+2.318,.892,.215)
    f.legend('치과','PearlWhite',18.69,w-.74,fourth+2.046,1.948,.256)
    f.signboard('시원숨이비인후과','Frame','Blue',20.338,second-.602,11.91,.953,.393)
    f.box('Zinc',14.348,w-.234,third-.983,third-.146,.106,.355,f.detail)
    f.signboard('필라테스','Frame','Graphite',4.165,third-.573,6.869,.87,.349)
    f.signboard('파워점핑줄넘기','Yellow','Crimson',20.338,fourth-.618,11.91,.984,.398)
    f.box('Navy',14.326,w-.144,fifth-1.141,fifth-.162,.115,.397,f.detail)
    dentist(f,15.575,fifth-.651)
    f.legend('이주영치과의원','Frame',16.663,w-1.132,fifth-.649,.723,.461)
    parapet(f,5)


def build(obj, component, h, batches):
    key = obj.name
    assert key in KEYS and abs(h-HEIGHT[key]) < .001 and obj['floors'] == len(FLOORS[key])-1
    pavement = Pavement(obj)
    edges = {p.vertices[0]: p.vertices[1] for p in obj.data.polygons if len(p.vertices) == 4}
    # Fail early on a re-indexed map rather than decorating a different face.
    if key == SOHO:
        assert (edges[9], edges[4], edges[5]) == (4, 3, 21)
        assert (edges[20], edges[16], edges[11]) == (17, 11, 13)
    else:
        assert (edges[14], edges[13]) == (13, 9)
        assert (edges[9], edges[5], edges[4], edges[3]) == (8, 4, 3, 33)
    for slot in list(batches):
        if slot[0] == key and slot[1] in ('Facade', 'Trim', 'Glazing', 'Detail', 'Sign', 'Entry'):
            del batches[slot]
    for i, j in edges.items():
        if (key == SOHO and i in (11, 4)) or (key == URBAN and i == 13):
            continue  # Two collinear segments, kept in the original GIS body.
        end = {(SOHO,16):13, (SOHO,9):3, (URBAN,14):9}.get((key,i),j)
        f = Shop(obj, component, pavement, i, end)
        if key == SOHO and i in (20, 16):
            soho(f, i == 16)
        elif key == URBAN and i in (9, 5, 4, 3):
            urban(f, i)
        elif key == SOHO and i in (9, 5):
            soho_east(f, i == 5)
        elif key == URBAN and i == 14:
            urban_east(f)
        else:
            f.service()
    obj['profile'] = 'soho_plaza' if key == SOHO else 'urban_plaza'
    obj['reviewed_front'] = 'west' if key == SOHO else 'north, chamfer and west'
    obj['reviewed_rear'] = 'southeast'
    obj['street_walls'] = max(1 if key == SOHO else 3, obj.get('street_walls', 0))
