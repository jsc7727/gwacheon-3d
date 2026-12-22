"""B_12732. June 2026 northwest corner study, Gwacheon E Tower.

The podium and feature strips are fitted to the road view. The survey fixes
each wall and the register fixes the total height. The recessed strip in the
crown is modelled as a set-back skin, leaving the original shell intact.
"""
from math import ceil, dist

from architecture import block
from frontage_grade import Pavement

KEY = 'B_12732'
NORTH = (5, 25)
WEST = (25, 23, 22)
RETURN = (19, 18)
SOUTH = (18, 15)
SOUTH_STEP = (15, 14)
SOUTH_EXT = (14, 10)
PLANTER = (5.482, 7.746, .504, 1.073)
TERRACE = 10.42
CROWN = 1.56


def _edges(obj):
    order = NORTH + WEST[1:] + RETURN + (15,14,10)
    walls = {tuple(p.vertices[:2]) for p in obj.data.polygons
             if len(p.vertices) == 4 and abs(p.normal.z) < .01}
    assert set(zip(order, order[1:])) <= walls
    xy = {i: tuple((obj.matrix_world @ obj.data.vertices[i].co)[:2]) for i in order}
    for i, point in ((5, (-447.405, 515.967)), (25, (-484.95, 527.674)),
                     (22, (-491.79, 504.896)), (18, (-493.155, 496.701))):
        assert dist(xy[i], point) < .002
    # The two surveyed portions of the upper west wall are nearly collinear.
    assert abs(dist(xy[25], xy[23])+dist(xy[23], xy[22])-dist(xy[25], xy[22])) < .00001
    return xy


def _remove_fronts(batches, xy):
    # Delete only legacy panels/frames from the known north and west faces.
    # No mutations to foundations, roof studies, lettering or other buildings.
    strips = []
    for ids in (NORTH, WEST, RETURN, SOUTH, SOUTH_STEP, SOUTH_EXT):
        for a, b in zip(ids, ids[1:]):
            x, y = xy[a]
            w = dist(xy[a], xy[b])
            strips.append((x, y, (xy[b][0]-x)/w, (xy[b][1]-y)/w, w))
    for k, (verts, faces) in list(batches.items()):
        if k[0] != KEY or k[1] not in {'Facade', 'Elevation', 'Trim', 'Glazing'}:
            continue
        masks = []
        for east, north, _ in verts:
            mask = 0
            for j, (x, y, u, v, w) in enumerate(strips):
                s = (east-x)*u+(north-y)*v
                d = (east-x)*v-(north-y)*u
                if -.002 <= s <= w+.002 and -.125 <= d <= .865:
                    mask |= 1 << j
            masks.append(mask)
        kept = []
        for face in faces:
            mask = masks[face[0]]
            for i in face[1:]:
                mask &= masks[i]
            if not mask:
                kept.append(face)
        if not kept:
            del batches[k]
        elif len(kept) < len(faces):
            indices = sorted({i for f in kept for i in f})
            remap = {index: pos for pos, index in enumerate(indices)}
            batches[k] = ([verts[i] for i in indices],
                          [tuple(remap[i] for i in f) for f in kept])


class Wall:
    def __init__(self, xy, order, component, pavement, height):
        a, b = xy[order[0]], xy[order[-1]]
        self.w = dist(a, b)
        self.u, self.v = (b[0]-a[0])/self.w, (b[1]-a[1])/self.w
        self.start = a
        self.pavement = pavement
        self.h = height
        self.pitch = (height-CROWN-TERRACE)/13
        self.skin = component('Facade')
        self.detail = component('Elevation')
        self.glass = component('Glazing')
        self.fine = component('Detail')

    def p(self, x, d, z):
        return (self.start[0]+self.u*x+self.v*d, self.start[1]+self.v*x-self.u*d, z)

    def floor(self, x, d):
        return self.pavement(*self.p(x, d, 0)[:2], clip=False)

    def box(self, mat, l, r, b, t, near, far):
        assert l < r and b < t and near < far
        block(self.detail, mat, lambda x, y, z: self.p(x, -y, z), l, r, -far, -near, b, t)

    def face(self, mat, l, r, b, t, d):
        assert l < r and b < t
        self.skin(mat, [self.p(l, d, b), self.p(r, d, b), self.p(r, d, t), self.p(l, d, t)])

    def base(self, mat, l, r, t, d, glass=False):
        n = ceil((r-l)/.16)
        vertices = [self.p(x, d, z) for i in range(n+1)
                    for x in [l+(r-l)*i/n] for z in (self.floor(x, d)-.021, t)]
        (self.glass if glass else self.skin)(mat, vertices,
            [(i, i+2, i+3, i+1) for i in range(0, 2*n, 2)])

    def podium(self, entrance, lobby=False):
        w = self.w
        self.base('Obsidian', 0, w, TERRACE, .034)
        n = max(2, round(w/1.47))
        for i in range(n):
            a, b = w*i/n, w*(i+1)/n
            self.base('Pane3' if i%4 else 'Smoked', a+.03, b-.03, 4.63, .116, True)
            self.face('Pane0', a+.03, b-.03, 5.35, TERRACE-.47, .116)
            self.box('Steel', a, a+.046, self.floor(a, .16)-.11, TERRACE, .08, .173)
        for z in (3.35, 6.52, 8.86):
            self.face('Graphite', 0, w, z, z+.06, .151)
        for z, depth in ((4.62, .83), (TERRACE-.54, 1.29)):
            self.box('Building', 0, w, z, z+.61, .047, depth)
            self.box('Alu', 0, w, z+.585, z+.636, depth-.12, depth+.035)
        if lobby:return
        if not entrance:
            count = max(1, round(w/7.9))
            for i in range(count+1):
                x = .37+(w-.74)*i/count
                self.box('Building', x-.22, x+.22, self.floor(x, .39)-.16, TERRACE, .08, .62)
        else:
            x = w*.51
            z = self.floor(x, .30)
            for dx in (-2.25, 2.25):
                self.box('Graphite', x+dx-.17, x+dx+.17, self.floor(x+dx, .46)-.12, 4.24, .15, .64)
            self.base('Shade', x-2.1, x+2.1, 4.14, .205)
            for i in range(4):
                l = x-2+i
                self.base('Smoked', l+.023, l+.977, z+2.49, .254, True)
            for dx in (-.116, .116):
                self.box('Alu', x+dx-.017, x+dx+.017, z+.78, z+1.62, .25, .346)
            self.box('Steel', x-2.38, x+2.38, 4.09, 4.46, .174, 1.74)
            self.box('Zinc', x-2.39, x+2.39, 4.4, 4.48, .16, 1.78)
            self.box('Light', x-2.24, x+2.24, 4.061, 4.105, 1.56, 1.66)

    def terrace(self):
        z = TERRACE+.056
        self.box('Graphite', 0, self.w, z+1.01, z+1.075, 1.13, 1.206)
        self.box('Steel', 0, self.w, z+.23, z+.265, 1.152, 1.181)
        count = ceil(self.w/1.23)
        for i in range(count+1):
            x = .03+(self.w-.06)*i/count
            self.box('Steel', x-.023, x+.023, z-.05, z+1.03, 1.144, 1.19)
        # Broken planting ribbons behind the railing. Individual plants,
        # species and spacing were not surveyed.
        for i in range(count):
            if i%9 in (0, 1):
                continue
            l, r = i*self.w/count, (i+1)*self.w/count
            self.box('Graphite', l, r, z, z+.32, .24, .93)
            for j in range(3):
                x = l+(r-l)*(j+.5)/3
                top = z+.54+.076*((3*i+5*j)%5)
                self.fine(('Leaf1','Leaf2','Leaf3')[(i+j)%3], [
                    self.p(x-.21,.26,z+.3), self.p(x+.21,.26,z+.3),
                    self.p(x+.21,.9,z+.3), self.p(x-.21,.9,z+.3),
                    self.p(x,.56,top)], [(1,0,4),(2,1,4),(3,2,4),(0,3,4)])

    def tower(self, north):
        w = self.w
        self.face('Steel', 0, w, TERRACE, self.h, .036)
        n = round(w/1.49)
        for f in range(13):
            z = TERRACE+f*self.pitch
            tint = 'Pane3' if f < 4 else 'Pane0' if f < 9 else 'Pane1'
            for i in range(n):
                l, r = i*w/n, (i+1)*w/n
                self.face(tint, l+.025, r-.025, z+.072, z+self.pitch-.52, .097)
                self.face('Smoked', l+.025, r-.025, z+self.pitch-.51, z+self.pitch-.02, .099)
            self.face('Alu', 0, w, z, z+.052, .153)
        for i in range(n+1):
            x = i*w/n
            self.box('Zinc', x-.023, x+.023, TERRACE, self.h-.26, .089, .166)
        if north:
            for left, right, depth in ((0, .373, .79), (.373,.583,.277), (.583,1.,.79)):
                a, b = w*left, w*right
                self.box('PearlWhite', a+.037, b-.037, self.h-CROWN, self.h-.015, .1, depth)
                self.box('Zinc', a+.037, b-.037, self.h-CROWN-.11, self.h-CROWN, .09, depth)
                for x in (a+.04, b-.29):
                    self.box('Building', x, x+.25, self.h-CROWN-self.pitch, self.h-CROWN, .1, depth-.04)
            bottom = TERRACE+self.pitch*7
            for z in (bottom, bottom+self.pitch):
                self.box('Building', 0, w, z-.52, z+.45, .087, .91)
                self.box('Zinc', 0, w, z-.64, z-.51, .091, .924)
            self.box('Building', 0, .84, bottom+.45, bottom+self.pitch-.52, .11, .91)
        else:
            self.box('Building', 0, w, self.h-CROWN, self.h-.02, .091, .78)
            self.box('Building', 0, .69, TERRACE, TERRACE+7*self.pitch-.52, .17, .89)
            self.box('Building', 0, w, TERRACE+5*self.pitch-.4, TERRACE+5*self.pitch+.43, .17, .89)

    def corner(self, west):
        """Wrap the podium, rails and cornice around the shared GIS point."""
        assert dist(self.p(self.w, 0, 0), west.p(0, 0, 0)) < .001
        for mat, d, low, high in (
                ('Graphite', .118, None, TERRACE), ('Building', .83, 4.62, 5.23),
                ('Building', 1.29, TERRACE-.54, TERRACE+.07),
                ('Steel', 1.181, TERRACE+.286, TERRACE+.321),
                ('Graphite', 1.206, TERRACE+1.066, TERRACE+1.131),
                ('Zinc', .16, TERRACE, self.h-CROWN),
                ('Building', .78, self.h-CROWN, self.h-.02)):
            a = low if low is not None else self.floor(self.w, d)-.021
            b = low if low is not None else west.floor(0, d)-.021
            self.detail(mat, [self.p(self.w, d, a), west.p(0, d, b),
                              west.p(0, d, high), self.p(self.w, d, high)])


    def entrance_west(self, component):
        """Short southern return along 7-gil. Sign over the right recess."""
        from fieldwork import lettering
        # Wrap the white reveal around the dark glass. Keep the original
        # footprint solid and use the depth of the casing for the setback.
        w=self.w
        self.base('Shade',.12,w-.12,4.606,.19)
        for x in (.048,2.742,w-.283):
            self.box('PearlWhite',x,x+.219,self.floor(x,.573)-.074,5.246,.12,.889)
            self.box('Alu',x,x+.217,self.floor(x,.742)-.045,.242,.872,.904)
        self.box('PearlWhite',.028,w-.028,3.483,5.238,.079,.899)
        self.box('Graphite',.266,w-.283,3.403,3.505,.189,.892)
        self.box('Alu',.283,w-.284,3.393,3.428,.816,.904)
        for a,b,n,d in ((.285,2.721,2,.354),(2.984,w-.286,4,.269)):
            for j in range(n):
                l,r=a+j*(b-a)/n,a+(j+1)*(b-a)/n
                self.base('Smoked',l+.024,r-.024,3.376,d,True)
                self.box('Steel',l-.026,l+.026,self.floor(l,d)-.056,3.408,d-.046,d+.081)
                self.box('Alu',l+.026,r-.026,2.426,2.481,d-.014,d+.063)
            self.box('Steel',b-.026,b+.026,self.floor(b,d)-.056,3.408,d-.046,d+.081)
        for x in (1.394,1.612):
            z=self.floor(x,.388)
            self.box('Alu',x-.018,x+.018,z+.707,z+1.508,.451,.489)
            for h in (.791,1.421):
                self.box('Alu',x-.019,x+.019,z+h,z+h+.044,.36,.467)
        for x in (1.39,3.638,5.177,6.941):
            self.box('Light',x-.139,x+.139,3.392,3.417,.576,.656)
        lettering(component('Sign'), lambda x,y,z:self.p(x,-y,z),
                  '과천 E타워','Obsidian',5.418,4.321,1.002,3.825,.636)
        # The horizontal bed is bounded by the south end of the same edge.
        l,r,d,e=PLANTER
        for i in range(4):
            a=l+(r-l)*i/4
            b=l+(r-l)*(i+1)/4
            z=self.floor((a+b)/2,(d+e)/2)
            self.box('Concrete',a+.003,b-.003,z-.136,z+.421,d,e)
            self.box('Earth',a+.006,b-.006,z+.42,z+.446,d+.043,e-.043)
            self.box('Frame',a+.003,b-.003,z+.418,z+.474,e-.037,e+.003)
            for j in range(3):
                u=a+(j+.5)*(b-a)/3
                y=.5*(d+e)
                self.fine(('Leaf1','Leaf2','Leaf3')[(i+j)%3],[
                    self.p(u+dx,y+dy,z+h) for dx,dy,h in
                    ((-.173,0,.633),(0,.183,.588),(.173,0,.651),(0,-.183,.595),
                     (.041,.034,.756+.05*((i+7*j)%4)),(.002,-.02,.433))],
                    [(k,(k+1)%4,4) for k in range(4)]+[((k+1)%4,k,5) for k in range(4)])

    def south(self,zone):
        """Only the visible southern runs and the intervening step."""
        w=self.w
        h=self.h
        # Horizontal cladding and narrow blue glass bands over the base.
        self.base('Concrete',0,w,h-.008,.039)
        n=round((h-TERRACE)/.872)
        for j in range(n):
            z=TERRACE+(h-TERRACE)*j/n
            self.face('Building',0,w,z+.021,z+(h-TERRACE)/n-.003,.067)
        for i in range(1,round(w/1.78)):
            x=w*i/round(w/1.78)
            self.face('Concrete',x-.006,x+.006,TERRACE,h-.046,.073)
        if zone==SOUTH:
            # Two-storey glazed corner beside the western entrance.
            self.podium(False)
            strips=((.546,1.392),(3.74,4.603),(6.82,7.64),(9.07,9.958),(12.02,16.93))
        elif zone==SOUTH_STEP:
            self.box('Graphite',.222,w-.273,.306,4.994,.065,.226)
            for j in range(38):
                z=.422+j*.116
                self.box('Alu',.312,w-.361,z,z+.039,.215,.417)
            for x in (.287,w*.5,w-.33):
                self.box('Steel',x-.035,x+.035,.31,4.994,.21,.443)
            strips=((2.142,3.166),)
        else:
            # Five isolated service windows on the pale lower wall.
            for i in range(5):
                x=1.89+i*2.164
                self.box('Steel',x-.693,x+.693,1.042,3.272,.048,.171)
                self.face('Pane3',x-.632,x+.632,1.131,3.204,.188)
                self.box('Zinc',x-.724,x+.724,1.006,1.092,.067,.251)
            for z in (4.96,9.968):
                self.box('Building',.01,w-.01,z,z+.341,.038,.519)
            strips=((.305,2.285),(4.345,5.338),(7.242,8.159),(10.3,19.912))
        for a,b in strips:
            self.box('Steel',a,b,TERRACE,h-.853,.042,.153)
            count=ceil((b-a)/1.497)
            for j in range(count):
                l=a+(b-a)*j/count
                r=l+(b-a)/count
                for k in range(13):
                    z=TERRACE+k*self.pitch
                    self.face('Pane1' if k>4 else 'Pane0',l+.036,r-.036,z+.061,z+self.pitch-.048,.164)
                    self.face('Pane3',l+.036,r-.036,z+.068,z+.844,.173)
                self.box('Alu',l-.028,l+.028,TERRACE,h-CROWN,.149,.237)
                if b-a>3:
                    self.box('Frame',l-.042,l+.042,TERRACE,h-CROWN,.174,.497)
        if zone==SOUTH_EXT:
            a,b=strips[-1]
            bottom=TERRACE+3*self.pitch
            top=TERRACE+10*self.pitch
            for x in (a-.181,b-.223):
                self.box('Frame',x,x+.404,bottom,top,.079,.776)
            for z in (bottom,top-.472):
                self.box('Frame',a-.192,b+.195,z,z+.472,.092,.793)
        self.box('Zinc',0,w,h-.217,h-.039,.052,.211)


def obstacles():
    x,y=-490.705,504.558
    p,q=-493.155,496.701
    length=dist((x,y),(p,q))
    c,s=(p-x)/length,(q-y)/length
    l,r,d,e=PLANTER
    return [[[round(x+c*a+s*b,4),round(y+s*a-c*b,4)]
             for a,b in ((l,d),(r,d),(r,e),(l,e))]]


def build(obj, component, h, batches):
    assert obj.name == KEY and obj['floors'] == 15 and abs(h-71.1) < .002
    xy = _edges(obj)
    _remove_fronts(batches, xy)
    pavement = Pavement(obj)
    sides = {k: Wall(xy, k, component, pavement, h) for k in (NORTH, WEST, RETURN)}
    for order, wall in sides.items():
        wall.podium(order == NORTH,order == RETURN)
        wall.terrace()
        wall.tower(order == NORTH)
    sides[NORTH].corner(sides[WEST])
    sides[RETURN].entrance_west(component)
    for zone in (SOUTH,SOUTH_STEP,SOUTH_EXT):
        wall=Wall(xy,zone,component,pavement,h)
        wall.south(zone)
        if zone==SOUTH:
            sides[RETURN].corner(wall)
    # Retain the 1.136 m western step between the two glazed surfaces.
    recess = Wall(xy, (22, 19), component, pavement, h)
    recess.base('Graphite', 0, recess.w, TERRACE, .034)
    recess.face('Zinc', 0, recess.w, TERRACE, h, .052)
    obj['profile'] = 'gwacheon_e_tower'
    obj['front_grade_estimate'] = True
