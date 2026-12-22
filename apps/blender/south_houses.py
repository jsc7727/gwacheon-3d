"""12da-gil 16 and 19. Detailed street façades on the existing survey grid.

The wall x axis points right for a viewer outside. All plinths, walls, roof
equipment and original signs stay in the original building coordinate frame.
"""
from math import ceil, cos, sin, pi

from frontage_grade import Pavement
from neighbourhood_shops import Front


SOUTH, ARCH = KEYS = ('B_13531', 'B_13431')
BASE = {SOUTH: (7, 5, 4, 3), ARCH: (25, 24, 21, 20, 17, 16, 13, 11, 10, 9, 4, 3, 5)}
HEIGHT = {SOUTH: 14.86, ARCH: 19.18}


def remove_runs(key, walls, batches):
    """Keep the old window grids on surfaces hidden behind neighbours."""
    for slot, (verts, faces) in list(batches.items()):
        if slot[0] != key or slot[1] not in ('Facade', 'Trim', 'Glazing', 'Entry'):
            continue
        masks = [0]*len(verts)
        for j, f in enumerate(walls):
            for i, (east, north, _) in enumerate(verts):
                x, y = east-f.x, north-f.y
                s, d = x*f.c+y*f.s, x*f.s-y*f.c
                if -.045 <= s <= f.w+.045 and .008 <= d <= .91:
                    masks[i] |= 1 << j
        keep = []
        for face in faces:
            matching = masks[face[0]]
            for i in face[1:]:
                matching &= masks[i]
            if not matching:
                keep.append(face)
        if not keep:
            del batches[slot]
        elif len(keep) < len(faces):
            indices = sorted({i for face in keep for i in face})
            remap = {v: i for i, v in enumerate(indices)}
            batches[slot] = ([verts[i] for i in indices],
                             [tuple(remap[i] for i in face) for face in keep])


class Face(Front):
    def stone(self, h):
        # Keep narrow stone returns and the joints at both re-entrant corners.
        self.facing('PearlWhite', .594, 0, h-.074, 1.119)
        self.box('Alu', 0, self.w, h-.079, h-.012, .038, .117)

    def brick(self, h):
        self.pane('Concrete', 0, self.w, 0, h-.066, .044)
        rows = round((h-.066)/.086)
        for i in range(1, rows):
            z = i*(h-.066)/rows
            self.pane('Zinc', 0, self.w, z-.004, z+.004, .054)
        self.box('Graphite', 0, self.w, h-.069, h-.008, .039, .133)

    def sash(self, l, r, b, t, cuts=(), lower=None, tint='Pane3'):
        self.box('Obsidian', l-.069, r+.069, b-.073, t+.064, .045, .097)
        edges = (l,)+tuple(l+(r-l)*u for u in cuts)+(r,)
        for i, (a, v) in enumerate(zip(edges, edges[1:])):
            self.sheet(tint if i%2 == 0 else 'Smoked', a, v, b, t, .12)
        for x in edges:
            self.box('Obsidian', x-.028, x+.028, b-.021, t+.033, .094, .183)
        for z in (b, t):
            self.box('Obsidian', l-.046, r+.046, z-.039, z+.024, .073, .187)
        if lower:
            self.box('Steel', l, r, b+lower-.026, b+lower+.025, .109, .172)
        self.box('Graphite', l-.064, r+.064, b-.089, b-.051, .064, .228, True)

    def arched_glass(self, l, r, spring, top, bias=.5, door=False):
        """An unequal pair of elliptical shoulders with a continuous reveal."""
        mid = l+(r-l)*bias
        def path(delta):
            pts = []
            for j in range(33):
                theta = pi*j/32
                radius = (r-mid if j <= 16 else mid-l)+delta
                pts.append((mid+radius*cos(theta), spring+(top-spring+delta)*sin(theta)))
            return pts
        self.pane('Smoked', l, r, 0, spring, .133)
        arc = [(mid, spring), *path(0)]
        self.glass('Smoked', [self.point(x, -.133, z) for x,z in arc],
                   [(0, i, i+1) for i in range(1, len(arc)-1)])
        # Front face plus inner and outer surfaces of the curved jambs.
        for mat, inner, outer, depth in (('Obsidian', 0, .067, .191),
                                         ('Building', .067, .169, .205)):
            a, b = path(inner), path(outer)
            vertices = [self.point(x,-d,z) for line in (a,b) for x,z in line
                        for d in (.052, depth)]
            faces = []
            for i in range(0, 2*len(a)-2, 2):
                j = i+2*len(a)
                faces.extend(((i+1,j+1,j+3,i+3), (i,i+1,i+3,i+2), (j,j+2,j+3,j+1)))
            self.trim(mat, vertices, faces)
            self.box(mat, l-outer, l-inner, 0, spring, .052, depth)
            self.box(mat, r+inner, r+outer, 0, spring, .052, depth)
        self.foot('Obsidian', l, r, .056, .12, .204, follow=True, accent=True)
        self.box('Obsidian', l, r, spring-.045, spring+.015, .115, .193)
        if door:
            x = (l+r)*.5
            self.box('Obsidian', x-.03, x+.03, 0, spring, .11, .186)
            base = self.floor(x, .19)
            for dx in (-.112, .112):
                self.box('Alu', x+dx-.016, x+dx+.016, base+.82, base+1.57, .196, .237, True)
                for z in (base+.88, base+1.51):
                    self.box('Steel', x+dx-.017, x+dx+.017, z, z+.034, .128, .22, True)


def build(obj, component, h, batches):
    key = obj.name
    assert key in KEYS and obj['floors'] == 4 and abs(h-HEIGHT[key]) < .001
    ids = BASE[key]
    runs = list(zip(ids, ids[1:]+ids[:1]))
    assert set(runs) == {tuple(p.vertices[:2]) for p in obj.data.polygons if len(p.vertices)==4}
    paving = Pavement(obj)
    verts = [v.co for v in obj.data.vertices]
    walls = {i:Face(verts[i],verts[j],obj,component,paving) for i,j in runs}
    selected = (4,5) if key == SOUTH else (25,24,21,20,17,13,10,9,4,3,5)
    replace = [walls[i] for i in selected]
    remove_runs(key, replace, batches)
    if key == SOUTH:
        for wall in replace:
            wall.brick(h)
        rear16(walls[7],batches)
        south(walls)
    else:
        for wall in replace:
            wall.stone(h)
        arches(walls)
    obj['profile'] = 'the_south_16' if key == SOUTH else 'da_gil_19'
    obj['front_grade_estimate'] = True
    obj['street_walls'] = len(replace) + (key == SOUTH)


def plaque(f, number, x, z, depth):
    f.box('Blue', x-.178, x+.178, z-.123, z+.123, depth-.034, depth, True)
    f.box('Frame', x-.16, x+.16, z+.071, z+.085, depth-.003, depth+.004, True)
    f.text(number, 'Frame', x, z-.023, depth+.009, .208, .129)


def dark_brick(f, l, r, b, t):
    """Tie the paired window heads and jambs into the charcoal brick cross."""
    f.pane('Graphite', l, r, b, t, .068)
    rows = ceil((t-b)/.09)
    for i in range(1, rows):
        z = b+(t-b)*i/rows
        f.pane('Stone', l, r, z-.005, z+.005, .077)
    cols = max(1, round((r-l)/.34))
    for j in range(1, cols):
        for i in range(rows):
            x = l+(j-.5*(i%2))*(r-l)/cols
            f.pane('Steel', x-.004, x+.004, b+(t-b)*i/rows, b+(t-b)*(i+1)/rows, .081)


def front16(f):
    """Mirae Housing DSC06741 and DSC06747. Keep the parking bay non-walkable."""
    w = f.w
    # The photographed stainless panel has two independent dark rows, not
    # readable surnames. Project the shaded interior on the preserved wall.
    f.pane('Graphite', .022, w-.023, 0, 3.215, .063)
    f.pane('Concrete', .113, 3.73, 0, 3.132, .106)
    for j in range(1, 34):
        z = .091*j
        f.pane('Steel', .113, 3.73, z, z+.008, .114)
    f.box('Steel', 1.112, 2.782, 1.035, 2.106, .115, .174)
    f.box('Alu', 1.143, 2.751, 1.069, 2.078, .169, .202)
    for z in (1.523, 1.951):
        for i in range(5):
            a = 1.198+.299*i
            f.box('Obsidian', a, a+.273, z, z+.056, .199, .216, True)
            f.box('Steel', a, a+.273, z+.051, z+.075, .205, .227, True)
    f.pane('Obsidian', 3.735, w-.093, 0, 3.18, .093)
    f.pane('Shade', 4.943, 9.089, 0, 2.716, .107)
    for x in (5.511, 6.138, 7.008, 7.962):
        f.box('Steel', x-.026, x+.026, 0, 2.716, .109, .127)
    f.box('Shade', .02, w-.017, 3.103, 3.245, .051, .367)
    for j in range(21):
        x = .29+.609*j
        f.box('Graphite', x-.007, x+.007, 3.094, 3.109, .095, .357, True)
    for x in (.693, 3.282, 5.512, 8.323, 10.982):
        f.box('Light', x-.062, x+.062, 3.085, 3.103, .171, .281, True)
    # Position in the frontal photograph: pier at x=356 of a 168..680 px wall.
    pole = 4.79
    for x in (.615, pole, 10.616):
        f.box('Concrete', x-.231, x+.231, 0, 3.103, .074, .329)
        for j in range(1, 34):
            z = .091*j
            f.pane('Graphite', x-.227, x+.227, z, z+.008, .333)
    f.box('Graphite', pole-.185, pole+.185, 1.327, 1.415, .328, .435, True)
    f.box('Light', pole-.134, pole+.134, 1.304, 1.327, .346, .426, True)
    plaque(f, '16', pole, 1.178, .381)
    # Guard at the two exposed arrises of the outer parking column.
    for centre in (10.451, 10.781):
        z = f.floor(centre,.35)
        f.foot('Obsidian', centre-.059, centre+.059, 1.021, .304, .36, follow=True, accent=True)
        for j in range(5):
            lo = z+.061+j*.184
            f.trim('Ochre',[f.point(centre+dx,-.364,lo+dz) for dx,dz in
                            ((-.057,0),(.057,.085),(.057,.164),(-.057,.079))])
    # Front lighting and horizontal metal rails within one shallow strip.
    posts = [1.116, 2.213, 3.31, 4.407, 5.504]
    for x in posts:
        f.foot('Graphite', x-.037,x+.037,.632,.414,.488,follow=True,accent=True)
        z = f.floor(x,.452)+.632
        f.box('Light', x-.039,x+.039,z-.009,z+.134,.41,.492,True)
        f.box('Steel', x-.041,x+.041,z+.131,z+.158,.409,.493,True)
    for a,b in zip(posts,posts[1:]):
        for h in (.132,.307,.475):
            lo,hi = f.floor(a,.452)+h,f.floor(b,.452)+h
            f.trim('Graphite',[f.point(x,-.452,z) for x,z in
                                ((a,lo),(b,hi),(b,hi+.023),(a,lo+.023))])


def rear16(f,batches):
    """DSC06725 shows only a local stretch of the garden-side ground floor."""
    for slot,(verts,faces) in list(batches.items()):
        if slot[0]!=SOUTH or slot[1] not in ('Facade','Trim','Glazing','Entry'):
            continue
        def selected(p):
            x,y,z = p[0]-f.x,p[1]-f.y,p[2]
            depth = x*f.s-y*f.c
            return (.04<x*f.c+y*f.s<9.71 and .012<depth<.61 and z<3.605 or
                    slot[1:] == ('Facade','Concrete') and -.002<x*f.c+y*f.s<f.w+.002
                    and abs(depth-.16)<.002 and z<.30)
        old = {i for i,p in enumerate(verts) if selected(p)}
        keep = [face for face in faces if not old.issuperset(face)]
        if not keep:
            del batches[slot]
        elif len(keep)<len(faces):
            ids = sorted({j for face in keep for j in face})
            remap = {v:i for i,v in enumerate(ids)}
            batches[slot] = ([verts[j] for j in ids],[tuple(remap[j] for j in face) for face in keep])
    f.pane('Concrete', 9.71, f.w, .04, .28, .16)
    f.pane('Concrete', .02, 9.71, 0, 3.286, .061)
    for i in range(1, 36):
        z = .091*i
        f.pane('Zinc', .02, 9.71, z, z+.008, .074)
    f.shop(1.392, 7.285, 7, None, 2.893, 'Graphite', 'Smoked')
    f.box('Graphite', .022, 8.703, 3.005, 3.292, .071, .556)
    for i in range(6):
        x = .708+i*1.425
        f.box('Light', x-.048,x+.048,2.991,3.005,.265,.371,True)
    for x in (.874, 7.915):
        f.box('Obsidian', x-.059,x+.059,2.016,2.275,.079,.186,True)
        for z in (2.008,2.274):
            f.box('Light', x-.05,x+.05,z,z+.009,.091,.178,True)


def south(walls):
    f, g = walls[4], walls[5]
    assert abs(f.w-13.033) < .002 and abs(g.w-12.724) < .002
    front16(f)
    # Facade photo DSC06741, resized to 860 px: left and right outer
    # edges at 168 and 680. Fractions below refer to the facade alone.
    def x(px):
        return (px-168)*f.w/512
    dark_brick(f,x(347),x(380),4.,9.813)
    for a,b in ((253,347),(380,503),(544,637)):
        dark_brick(f,x(a),x(b),6.25,7.39)
    for a,b in ((486,518),(625,677)):
        dark_brick(f,x(a),x(b),10.79,13.211)
    def bay(a,b,z,top,split,lower):
        cuts = tuple((px-a)/(b-a) for px in split)
        f.sash(x(a),x(b),z,top,cuts,None)
        for lo,hi,fraction in lower:
            t=z+(top-z)*fraction
            f.box('Graphite',x(lo),x(hi),t-.028,t+.028,.115,.17,True)
    for j in range(2):
        z=4.037+j*3.371
        bay(194,233,z+.434,z+2.229,(),())
        bay(254,346,z,z+2.196,(312,),((312,346,.483),))
        bay(381,502,z,z+2.196,(423,),((381,423,.483),))
        bay(545,636,z,z+2.196,(577,),((545,577,.483),))
    bay(197,289,11.346,13.158,(262,),((262,289,.31),))
    bay(321,485,10.824,13.193,(366,441),())
    bay(521,623,10.824,13.193,(543,600),((521,543,.49),(600,623,.49)))
    f.box('Graphite',.006,f.w-.006,13.633,13.718,.048,.264)
    f.box('Alu',.006,f.w-.006,13.714,13.758,.137,.272,True)
    # The west wall faces 1211808541. The tall uninterrupted glass strip
    # in r2 was contradicted by the second reading at 71/-12.
    g.pane('Building',.004,g.w-.004,0,HEIGHT[SOUTH]-.069,.048)
    pitch=(HEIGHT[SOUTH]-.066)/round((HEIGHT[SOUTH]-.066)/.086)
    for j in range(1,round((HEIGHT[SOUTH]-.066)/pitch)-1):
        step=g.w/23
        for i in range(1,24):
            x=(i-.5*(j%2))*step
            if x+.005>=g.w:
                continue
            g.pane('Concrete',x-.004,x+.004,j*pitch+.004,(j+1)*pitch-.004,.052)

    def low_rail(a,b,z):
        # Thin silver lower rails, with clear wall between each window.
        for x in (a,b):
            g.box('Alu',x-.013,x+.013,z-.016,z+.383,.107,.279,True)
        for h in (.052,.332):
            g.box('Alu',a-.021,b+.021,z+h,z+h+.027,.247,.285,True)
    for z in (4.481,7.805):
        for x in (4.196,7.058):
            g.sash(x-.414,x+.414,z,z+1.411,(),None,'Smoked')
            low_rail(x-.467,x+.467,z-.032)
    # Keep the original projected gable line. The actual roof is a
    # separate geometry study and no eave, equipment or body is cut here.
    peak=5.606
    def slope(x):
        return 14.664-(peak-x)*.345 if x<=peak else 14.664-(x-peak)*.292
    g.sash(peak-.968,peak+.968,12.39,13.259,(.5,),None,'Pane3')
    low_rail(peak-1.024,peak+1.024,12.348)
    for a,b in ((.02,peak),(peak,g.w-.02)):
        for mat,off,depth in (('Graphite',0,.145),('Alu',.072,.164)):
            g.trim(mat,[g.point(x,-depth,slope(x)+dz+off) for x,dz in
                        ((a,0),(b,0),(b,.073),(a,.073))])
    # Fine cylindrical rainwater leader at the southern end of the west
    # face. The lower termination and bracket spacing are visual fits.
    x=g.w-.196
    foot=g.floor(x,.127)+.139
    top=slope(x)+.025
    ring=[(x+.043*cos(j*pi/6),-.127+.043*sin(j*pi/6)) for j in range(12)]
    pts=[g.point(a,b,z) for z in (foot,top) for a,b in ring]
    faces=[(j,(j+1)%12,(j+1)%12+12,j+12) for j in range(12)]
    g.detail('Graphite',pts,faces+[tuple(range(11,-1,-1)),tuple(range(12,24))])
    for z in (.573,3.892,7.217,10.551):
        g.box('Steel',x-.052,x+.052,z,z+.032,.043,.181,True)


def north_entry(walls):
    f = walls[25]
    assert abs(f.w-3.301) < .002
    # The road edge runs only 0.227 m in front of the survey face.
    # Hold the canopy, planters and reveals inside that clearance.
    f.arched_glass(.207, .973, 2.254, 3.08, .89)
    f.arched_glass(1.414, 3.084, 2.391, 3.933, .112)
    plaque(f, '19', 1.194, 1.732, .208)
    f.box('Graphite', 1.207, 3.256, 2.216, 2.313, .048, .201)
    f.box('Alu', 1.193, 3.264, 2.293, 2.34, .171, .212, True)
    for j in range(15):
        u = 1.244+.139*j
        f.box('Steel', u, u+.014, 2.205, 2.221, .097, .192, True)
    f.pane('Obsidian', 1.392, 3.104, 0, 2.199, .144)
    for l,r in ((1.463, 2.221), (2.282, 3.039)):
        f.pane('Smoked', l, r, 0, 2.148, .152)
    for x in (2.163, 2.349):
        f.box('Graphite', x-.017, x+.017, .651, 1.45, .151, .193, True)
    # Shallow flower boxes, fixed to the jamb plane, not navigation objects.
    for x in (.414, 2.95):
        z = f.floor(x, .181)
        f.foot('Stone', x-.148, x+.148, .311, .127, .203, follow=True, accent=True)
        for j in range(5):
            u = x+(j-2)*.053
            f.detail(('Leaf2','Leaf3')[j%2],
                     [f.point(u+dx,-d,z+h) for dx,d,h in
                      ((-.036,.167,.273),(.042,.181,.312),((j-2)*.046,.207,.639-.041*abs(j-2)))])
    # Tall graphite louvres, diminishing in width toward the curved bottom.
    for j in range(21):
        x = .157+.104*j
        b = 6.53+7.84*(j/20)**2.57
        f.pane('Shade', x-.052, x+.052, b, 18.729, .077)
        f.box('Graphite', x-.026, x+.026, b-.005, 18.758, .072, .187, True)
        f.pane('Steel', x-.026, x-.018, b+.01, 18.746, .194)
    # Five north-facing sections are staggered over almost five metres.
    for i in (10,9,4,3,5):
        g = walls[i]
        # The first 30 mm of return 5 are behind wall 3. Avoid sampling
        # the lower terrain triangle on the inside of the footprint.
        g.pane('Shade', .03 if i == 5 else 0, g.w, 0, 3.391, .077)
        g.box('Obsidian', .012, g.w-.012, 3.302, 3.506, .067, .241)
    g = walls[3]
    for j in range(3):
        z = 5.232+j*3.674
        for x in (.294, 1.462):
            g.sash(x, x+.739, z, z+.749, (), None, 'Smoked')


def u_window(f, x, r, spring, top):
    """Continuous U-shaped sill below the third-floor pane on 12-gil."""
    def curve(extra):
        return [(x-(r+extra)*cos(i*pi/28), spring-(r+extra)*sin(i*pi/28))
                for i in range(29)]
    f.sheet('Pane3', x-r, x+r, spring, top, .129)
    f.glass('Pane3', [f.point(u,-.129,z) for u,z in [(x,spring),*curve(0)]],
            [(0,i,i+1) for i in range(1,29)])
    for mat, inner, outer, d in (('Obsidian',0,.071,.192), ('Building',.071,.161,.278)):
        ring = [f.point(u,-depth,z) for i in (inner,outer) for u,z in curve(i)
                for depth in (.046,d)]
        faces = []
        for j in range(0,56,2):
            k = j+58
            faces.extend(((j+1,k+1,k+3,j+3),(j,j+1,j+3,j+2),(k,k+2,k+3,k+1)))
        f.trim(mat,ring,faces)
        for sign in (-1,1):
            a,b = sorted([x+sign*(r+inner),x+sign*(r+outer)])
            f.box(mat,a,b,spring,top,.047,d)
    f.box('Obsidian',x-r-.05,x+r+.05,top-.038,top+.056,.076,.193)
    f.box('Obsidian',x-.035,x+.035,spring-r,top,.111,.188)
    f.box('Steel',x-r,x+r,spring-.023,spring+.023,.11,.177)


def return19(walls):
    """Only the two north-facing setbacks on each side of the No.19 arch."""
    west,outer = walls[21],walls[17]
    inner,left,right = walls[3],walls[10],walls[9]
    assert abs(west.w-2.510)<.002 and abs(outer.w-2.103)<.002
    assert abs(inner.w-2.491)<.002 and abs(left.w+right.w-2.097)<.002

    def cylinder(f,mat,x,d,r,b,t):
        # A 16-sided section in the wall's right-handed local coordinates.
        pts = [f.point(x+r*cos(j*pi/8),-d+r*sin(j*pi/8),z)
               for z in (b,t) for j in range(16)]
        faces = [(j,(j+1)%16,(j+1)%16+16,j+16) for j in range(16)]
        faces.extend((tuple(reversed(range(16))),tuple(range(16,32))))
        f.detail(mat,pts,faces)

    def eave(f,existing=False):
        # The r2 dark lintel on the left stays in place. A thin bottom
        # return closes onto the existing stone, without cutting a doorway.
        if not existing:
            f.box('Obsidian',.015,f.w-.015,3.302,3.506,.067,.241)
        f.box('Graphite',.008,f.w-.008,3.248,3.311,.057,.311,True)
        f.box('Obsidian',.006,f.w-.006,3.298,3.444,.239,.312,True)
        f.box('Zinc',.008,f.w-.008,3.444,3.474,.239,.318,True)
        for j in range(1,round(f.w/.59)):
            x=j*f.w/round(f.w/.59)
            f.box('Obsidian',x-.004,x+.004,3.242,3.25,.07,.31,True)
        # Narrow stone corner arrises join the pre-existing horizontal courses.
        for x in (.035,f.w-.035):
            f.box('Zinc',x-.006,x+.006,3.518,18.991,.048,.069,True)
        for z in (3.571,18.93):
            f.box('Building',.012,f.w-.012,z,z+.047,.051,.093,True)

    for f in (west,outer):
        eave(f)
    for f in (inner,left,right):
        eave(f,True)
    for x in (.691,1.816):
        cylinder(west,'Obsidian',x,.181,.094,3.218,3.251)
        cylinder(west,'Alu',x,.181,.078,3.212,3.221)
        cylinder(west,'Light',x,.181,.064,3.207,3.215)

    def east_light(z):
        # Vertex 9 is almost straight. Keep that survey corner and let
        # the central mullion follow each half rather than replacing it.
        for f,l,r in ((left,.353,left.w-.004),(right,.004,right.w-.168)):
            f.box('Obsidian',l,r,z-.053,z+1.001,.049,.099)
            f.sheet('Smoked',l+.026,r-.026,z,z+.938,.122)
            for x in (l+.016,r-.016):
                f.box('Obsidian',x-.016,x+.016,z-.012,z+.962,.096,.175)
            for h in (z,z+.938):
                f.box('Obsidian',l,r,h-.027,h+.026,.098,.186)
            f.box('Graphite',l,r,z-.087,z-.051,.067,.217,True)

    # 1211808543: small square stack, then a wider opening on the
    # next setback. Do not repeat a poorly seen upper light on the east.
    for i,z in enumerate((5.232,8.906,12.58)):
        west.sash(.866,1.605,z,z+.749,(),None,'Smoked')
        if i<2:
            outer.sash(.254,1.838,z-.109,z+.873,(.5,),None,'Smoked')
        else:
            outer.sash(.508,1.579,z-.052,z+.826,(),None,'Smoked')
        east_light(z-.104)
    west.sash(1.004,1.473,16.262,16.68,(),None,'Smoked')

    # The eastern pipe is visible, but its buried continuation is unknown.
    x,d=.172,.152
    cylinder(left,'Zinc',x,d,.049,3.502,18.927)
    for z in (3.621,7.291,10.965,14.639,18.313):
        left.box('Graphite',x-.055,x+.055,z,z+.052,.055,.137,True)
        cylinder(left,'Steel',x,d,.058,z-.006,z+.058)


def arches(walls):
    north_entry(walls)
    return19(walls)
    f = walls[13]
    assert abs(f.w-12.496) < .002
    # Rear storefront facing 12-gil. Its semicircle is distinct from the
    # two unequal arched openings in the entrance on 12da-gil.
    f.arched_glass(.747, 4.156, 2.324, 4.028, .5, True)
    f.shop(4.979, 11.985, 6, None, 3.934, 'Obsidian', 'Pane3')
    f.box('Obsidian', 4.951, 12.017, 2.591, 2.662, .118, .21)
    f.sash(.719, 4.31, 5.436, 6.857, (.334,.667))
    u_window(f, 2.495, 1.166, 9.325, 10.954)
    f.sash(1.271, 3.798, 12.458, 14.366, (.354,))
    # The vertical and horizontal dark bronze fields contain individually
    # profiled vertical fins; neither band crosses over a window.
    for a, b, low, high in ((7.72, 8.89, 5.007, 11.058),
                            (4.953, 7.72, 7.363, 8.603),
                            (8.89, 11.968, 7.363, 8.603)):
        f.pane('DarkBrick', a, b, low, high, .078)
        count = ceil((b-a)/.107)
        for j in range(count):
            x = a+(b-a)*(j+.5)/count
            f.box('Earth', x-.026, x+.026, low, high, .076, .171, True)
            f.pane('DarkBrick', x-.023, x+.023, low, high, .178)
    for z in (5.037, 8.685):
        f.sash(4.986, 7.664, z, z+2.238, (.316,), .72)
        f.sash(8.976, 11.957, z, z+2.238, (.689,), .72)
    f.sash(4.985, 11.966, 12.077, 14.582, (.331,.667), .693)
    # Two parapet glass runs in elevation. Their true roof recess depths
    # are unresolved. The original top slab and equipment remain untouched.
    for a,b,z in ((.684,4.341,15.181),(4.967,11.959,15.181)):
        f.box('Alu',a,b,z-.095,z+.042,.082,.263)
        n = ceil((b-a)/1.232)
        for i in range(n):
            l,r = a+(b-a)*i/n,a+(b-a)*(i+1)/n
            f.sheet('Pane2',l+.013,r-.013,z+.031,z+1.087,.198)
            f.box('Steel',l-.015,l+.015,z+.042,z+1.081,.163,.218,True)
        f.box('Steel',b-.015,b+.015,z+.042,z+1.081,.163,.218,True)
        f.box('Alu',a-.014,b+.014,z+1.061,z+1.108,.174,.236)
