"""Gail-ro 36-1 and 48. Survey-based additions below the existing Zinc roofs.

Coordinates are lower-ring survey vertices, prior to the ridge bisector.
Retain the original opaque base behind the displayed parking columns.
2026-12-17 field candidate. No mass or roof replacement based on the plan.
"""
from math import ceil, cos, dist, pi, sin

from frontage_grade import Pavement
from gail_blue import Run, strip


WON, SCHOOL = KEYS = ('B_7726','B_471')
HEIGHT = {WON:14.6,SCHOOL:6.5}
BASE = {WON:(5,29,28,25,24,23,19,18,15,14,11,10,9,31,4,3),
        SCHOOL:(15,14,13,9,8,5,4,3)}
XY = {
    WON:{29:(-168.507,506.324),28:(-167.276,522.922),25:(-171.975,523.231),
         24:(-171.975,523.531),23:(-180.273,524.146),19:(-180.477,522.347),
         18:(-182.177,522.55),15:(-182.586,517.351),14:(-183.686,517.453),
         11:(-183.891,514.653),10:(-184.291,514.654),9:(-184.803,508.655)},
    SCHOOL:{8:(-240.101,450.979),5:(-238.886,444.822),4:(-239.667,444.692),
            3:(-238.8,441.049),15:(-236.63,438.751),14:(-220.85,442.304)}
}


def recover(obj,component,batches):
    low = [v.co for v in obj.data.vertices if abs(v.co.z)<.001]
    coords = XY[obj.name]
    pts = {}
    for i,p in coords.items():
        def offset(v):
            return dist(p,(v.x+obj.location.x,v.y+obj.location.y))
        pts[i] = min(low,key=offset)
        assert offset(pts[i])<.002,(obj.name,i)
    ids = list(coords)
    pavement = Pavement(obj)
    faces = {i:Face(pts[i],pts[j],obj,component,pavement) for i,j in zip(ids,ids[1:])}
    roof = batches[obj.name,'Roof','Zinc'][0]
    assert abs(max(p[2] for p in roof)-HEIGHT[obj.name]-.032)<.002
    for f in faces.values():
        f.profile(roof)
    return faces


class Face(Run):
    def profile(self,roof):
        # Split at any intervening ridge vertex. No new top or wall cuts.
        points = []
        for x,y,z in roof:
            x,y = x-self.x,y-self.y
            a,d = self.c*x+self.s*y,self.s*x-self.c*y
            if abs(d)<.001 and -.002<=a<=self.w+.002:
                points.append((max(0,min(self.w,a)),z-.032))
        path = []
        for a,z in sorted(points):
            if not path or a-path[-1][0]>.001:
                path.append((a,z))
        assert len(path)>=2 and path[0][0]<.002 and abs(path[-1][0]-self.w)<.002
        path[0],path[-1] = (0,path[0][1]),(self.w,path[-1][1])
        self.path = path
        self.eave = min(z for x,z in path)

    def cover(self,stone=False,brick=False):
        # Continuous backing and joints remain separate from the retained slab.
        mat = 'Concrete' if stone else 'Brick' if brick else 'Building'
        h = self.eave-.079
        if stone:
            self.facing('Concrete',.543,0,h,1.017)
        elif brick:
            self.pane('Curb',0,self.w,0,h,.035)
            self.pane('Brick',0,self.w,0,2.83,.047)
            rows = ceil((h-2.82)/.097)
            length = self.w/max(1,round(self.w/.289))
            for i in range(rows):
                b,t = (2.82+(h-2.82)*j/rows for j in (i,i+1))
                for j in range(ceil(self.w/length)+1):
                    a = length*(j-.5*(i%2))
                    l,r = max(a,0)+.004,min(self.w,a+length)-.004
                    if r-l<=.004:
                        continue
                    value = (j*37+i*7+i*j)%23
                    shade = 'DarkBrick' if value==0 else 'Clay' if value<8 else 'Brick'
                    self.pane(shade,l,r,b+.004,t-.004,.057 if value%3 else .051)
        else:
            self.pane('Building',0,self.w,0,h,.045)
        for (a,z),(b,w) in zip(self.path,self.path[1:]):
            self.skin(mat,[self.point(x,-.052,v) for x,v in
                           ((a,h),(b,h),(b,w-.031),(a,z-.031))])
            for d,lo,hi,m in ((.106,.12,.044,'Graphite'),(.148,.044,.007,'Zinc')):
                self.trim(m,[self.point(x,-d,v) for x,v in
                             ((a,z-lo),(b,w-lo),(b,w-hi),(a,z-hi))])

    def piloti(self,positions,marked=()):
        self.pane('Shade',0,self.w,0,2.683,.069)
        self.box('Obsidian',0,self.w,2.583,2.781,.052,.305)
        self.box('Graphite',0,self.w,2.742,3.192,.047,.246)
        self.box('Obsidian',0,self.w,2.702,2.779,.163,.269,True)
        for j in range(1,ceil(self.w/1.132)):
            x = self.w*j/ceil(self.w/1.132)
            self.box('Obsidian',x-.009,x+.009,2.762,3.196,.241,.269,True)
        for x in positions:
            self.box('PearlWhite',x-.192,x+.192,0,2.592,.051,.283)
            self.foot('Stone',x-.198,x+.198,.281,.047,.298,follow=True,accent=True)
            if x in marked:
                for material,low in (('Yellow',.97),('Obsidian',1.124)):
                    self.box(material,x-.196,x+.196,low,low+.116,.052,.29,True)

    def ring(self,x,z):
        # Thin annuli, not filled circles. Av5-6 resolves the motif, not
        # every curl. Leave the repetitive ironwork open to the glass.
        points = [self.point(x+r*cos(j*pi/8),-.332,z+r*sin(j*pi/8))
                  for j in range(16) for r in (.104,.119)]
        self.detail('Obsidian',points,
                    [(i,i+1,(i+3)%32,(i+2)%32) for i in range(0,32,2)])

    def guard(self,x,width,b):
        a,c = x-width/2,x+width/2
        self.box('Obsidian',a-.018,c+.018,b-.033,b+.017,.105,.356,True)
        for z in (b+.071,b+.937,b+1.007):
            self.box('Obsidian',a,c,z,z+.023,.301,.348,True)
        # Reserve the middle panel for two pairs of round ornaments.
        for l,r in ((a,x-.239),(x+.239,c)):
            n = ceil((r-l)/.136)
            for j in range(n+1):
                u = l+(r-l)*j/n
                w = .015 if j in (0,n) else .009
                self.box('Obsidian',u-w,u+w,b+.011,b+1.021,.31,.337,True)
        for u in (a,c):
            self.box('Graphite',u-.021,u+.021,b+.992,b+1.034,.079,.317,True)
        self.box('Obsidian',x-.009,x+.009,b+.012,b+1.01,.313,.339,True)
        for dx in (-.12,.12):
            for dz in (.396,.634):
                self.ring(x+dx,b+dz)

    def unit(self,x,b):
        # Brackets attach to the outside of the rail. Avoid placing the
        # housing through the window, scrollwork or handrail.
        self.box('PearlWhite',x-.416,x+.416,b,b+.581,.395,.755,True)
        self.detail('Zinc',[self.point(x-.098+.217*cos(i*pi/14),-.761,
                                       b+.291+.217*sin(i*pi/14)) for i in range(28)])
        for i in range(-5,6):
            z = b+.291+i*.037
            w = (.217**2-(i*.037)**2)**.5
            self.box('Alu',x-.098-w,x-.098+w,z-.006,z+.006,.753,.774,True)
        for a in (x-.283,x+.291):
            self.box('Steel',a-.023,a+.023,b-.048,b+.003,.342,.76,True)
            self.box('Steel',a-.023,a+.023,b-.344,b+.551,.332,.396,True)
            self.detail('Steel',[self.point(a,-d,b+z) for d,z in
                        ((.358,-.241),(.702,-.046),(.627,-.046),(.358,-.192))])


# 29→28 is read from south to north. The two groups have a wider blank
# pier between them. Condenser centres below are estimates, not a census.
EAST_BAYS = ((1.391,1.916),(3.989,2.847),(6.717,2.011),(10.995,2.332),(14.465,3.515))
EAST_UNITS = ((0,0,.06),(0,3,.22),(1,0,.28),(2,1,-.49),(2,1,.54),(2,3,-.16))


def brick_head(f,l,r,top):
    # Short vertical soldier course immediately above the recessed frame.
    n = max(1,round((r-l+.146)/.09))
    for j in range(n):
        x = l-.073+j*(r-l+.146)/n
        f.box('Clay' if j%4 else 'Brick',x+.004,x+(r-l+.146)/n-.004,
              top+.049,top+.194,.056,.131,True)


def won(walls):
    for i,f in walls.items():
        f.cover(brick=i in (24,23,18,15))
    east,left,main,right = (walls[i] for i in (29,28,24,19))
    assert abs(main.w-8.321)<.003 and abs(east.w-16.644)<.002
    left.piloti((.313,4.367),(.313,4.367))
    main.piloti((2.678,7.915))
    east.piloti((.457,4.233,8.391,12.347,16.237),(16.237,))
    walls[25].piloti(())
    walls[23].piloti(())
    right.box('Building',.013,right.w-.012,0,2.685,.063,.191)
    right.box('Graphite',.006,right.w-.007,2.681,3.177,.066,.233)
    right.box('Obsidian',.472,1.132,1.392,1.694,.18,.239,True)
    right.text('36-1','Frame',.802,1.549,.259,.517,.183)
    # Distinct pipe colours and offsets at the junction between the white
    # return and the mixed brick panel.
    left.box('Obsidian',4.38,4.481,0,3.223,.151,.329,True)
    left.box('Obsidian',4.38,4.481,3.194,12.164,.057,.197,True)
    main.box('Crimson',5.082,5.154,3.402,11.141,.083,.203,True)
    main.box('Crimson',5.086,8.31,3.371,3.434,.082,.191,True)
    main.box('Crimson',7.793,7.849,3.414,4.739,.079,.173,True)
    for z in (1.186,3.275,5.593,7.985,10.347,12.099):
        left.box('Steel',4.36,4.504,z,z+.053,.072,.348 if z<3 else .223,True)
        if 3.402 < z < 11.141:
            main.box('Earth',5.056,5.179,z,z+.047,.064,.219,True)
    for j in range(3):
        b = 3.491+2.907*j
        if j==0:
            left.windows(.609,1.378,b+.48,b+1.631,1,True)
            left.windows(1.962,3.791,b+.48,b+1.631,2,True)
            openings = ((.665,2.186,.217,1.739),(2.967,4.514,.252,.913),
                        (6.457,7.448,.638,1.552))
        else:
            left.windows(.613,3.783,b+.911,b+1.46,3,True)
            openings = ((.786,2.012,.911,1.539),(3.283,4.201,.557,1.622),
                        (5.729,7.681,.365,1.792))
        for l,r,lo,hi in openings:
            main.windows(l,r,b+lo,b+hi,2,True)
            brick_head(main,l,r,b+hi)
        # The guard is in front of full-height glazing, not a transom.
        for bay,(x,width) in enumerate(EAST_BAYS):
            east.windows(x-width/2,x+width/2,b,b+2.037,3 if width>2.6 else 2,True)
            east.guard(x,width+.124,b-.116)
            for level,column,dx in EAST_UNITS:
                if (level,column)==(j,bay):
                    east.unit(x+dx,b+.289)
        walls[14].windows(.532,2.163,b+.394,b+1.971,2,True)
        walls[10].windows(1.981,3.594,b+.373,b+1.982,2,True)
    # One high opening in the brick gable. No additional storey.
    main.windows(3.289,4.192,12.411,12.943,2,True)
    brick_head(main,3.289,4.192,12.943)
    # The stepped west side has a solid brick projection in front of the
    # white window stacks. Do not infer an opening on this projection.
    for i in (18,15,14,11,10):
        f = walls[i]
        f.box('Graphite',0,f.w,2.679,3.189,.078,.169)


def dormer(f,x,b,width,spring,peak):
    """Split lower lights and a triangular light on each side of the pier."""
    a,c = x-width/2,x+width/2
    assert peak+.172 < f.eave
    for l,r,lo,hi in ((a,x,spring,peak),(x,c,peak,spring)):
        # Separated panes leave the horizontal bar visible. No blind
        # rectangular glazing behind the stone above the raking frame.
        f.glass('Pane3',[f.point(u,-.132,z) for u,z in
                         ((l,spring),(r,spring),(x,peak))])
        mid = (l+r)/2
        for start,end in ((l,mid),(mid,r)):
            f.sheet('Smoked',start,end,b,spring,.137)
        f.box('Graphite',mid-.023,mid+.023,b,spring,.108,.177,True)
        f.box('Obsidian',l,r,spring-.038,spring+.012,.106,.192)
        for y0,y1,d,m in ((-.044,.081,.279,'Building'),(.081,.151,.309,'Curb')):
            f.trim(m,[f.point(u,-d,z) for u,z in
                     ((l,lo+y0),(r,hi+y0),(r,hi+y1),(l,lo+y1))])
        for dz in (-.044,.151):
            points = [f.point(u,-d,z+dz) for u,z,d in
                      ((l,lo,.065),(r,hi,.065),(r,hi,.309),(l,lo,.309))]
            f.trim('Steel' if dz<0 else 'Curb',points if dz<0 else points[::-1])
    for u in (a,c):
        f.box('Steel',u-.041,u+.041,b-.074,spring+.067,.064,.179)
        f.box('Building',u-.109,u+.109,spring-.047,spring+.166,.069,.334,True)
    f.box('Graphite',x-.171,x+.171,b-.059,peak+.012,.073,.217)
    f.box('Building',x-.138,x+.138,b-.044,peak+.038,.154,.262,True)
    f.box('Steel',a-.063,c+.063,b-.088,b+.025,.078,.189)
    f.box('Alu',a-.069,c+.069,b-.113,b-.082,.077,.259,True)


def rounded(f,x,d,rx,ry,rise,seed):
    """Trimmed shrubs with a buried base and three green leaf tones."""
    z = f.floor(x,d)
    rings = [(-.076,.56),(.18,.886),(.43,1),(.72,.867),(.911,.576),(.992,.218)]
    n = 12
    pts = []
    for j,(level,rad) in enumerate(rings):
        for i in range(n):
            theta = (i+.31*(j%2))*2*pi/n
            r = rad*(1+.036*sin(4*i+3*j+seed))
            pts.append(f.point(x+rx*r*cos(theta),-d-ry*r*sin(theta),z+rise*level))
    groups = {mat:[] for mat in ('Leaf1','Leaf2','Leaf3')}
    for j in range(len(rings)-1):
        for i in range(n):
            a = n*j+i
            b = n*j+(i+1)%n
            mat = ('Leaf1','Leaf2','Leaf2','Leaf3')[(seed+3*i+j+int(j<1))%4]
            groups[mat].extend(((a,a+n,b+n),(a,b+n,b)))
    groups['Leaf2'].append(tuple(range(len(pts)-1,len(pts)-n-1,-1)))
    for mat,faces in groups.items():
        f.detail(mat,pts,faces)


BED = (4.482,15.812,.331,1.279)


def shrubs(f):
    l,r,d,e = BED
    f.foot('Earth',l,r,.046,d,e,follow=True,accent=True)
    f.foot('Curb',l,r,.095,e-.06,e+.012,follow=True,accent=True)
    # Close-cropped hedge in contiguous sections. Bases follow the TIN,
    # and only the three rounded bushes extend over the clipped top.
    for i in range(19):
        a,c = l+(r-l)*i/19,l+(r-l)*(i+1)/19
        z = f.floor((a+c)/2,.734)
        f.foot(('Leaf1','Leaf2','Leaf1')[i%3],a,c,z+.395+.013*sin(i),
               d+.064,e-.128,accent=True)
        for j in range(2):
            x = a+(c-a)*(.239+j*.49)
            f.detail('Leaf2' if (i+j)%3 else 'Leaf3',
                     [f.point(x+u,-v,z+h) for u,v,h in
                      ((-.14,.463,.383),(.139,.463,.383),(.137,1.117,.382),
                       (-.139,1.117,.382),(.004,.766,.433+.029*sin(i*j)))],
                     [(1,0,4),(2,1,4),(3,2,4),(0,3,4)])
    for i,(x,rx,h) in enumerate(((5.323,.513,.953),(10.384,.574,1.036),(15.029,.586,.914))):
        rounded(f,x,.788,rx,.407,h,i)


def rock_face(f,l,r,b,t):
    """Shallow, split-faced stones, with joints and relief in metres."""
    rows = max(1, round((t-b)/.31))
    cols = max(1, round((r-l)/1.037))
    for row in range(rows):
        for col in range(cols):
            x = l+(r-l)*(col+.5)/cols
            z = b+(t-b)*(row+.5)/rows
            w = (r-l)/cols/2-.007
            h = (t-b)/rows/2-.007
            seed = 11*row+5*col+13*l+2*b
            # Perimeter and irregular bevel around the raised centre.
            rim = [(-1,-1),(1,-1),(1,1),(-1,1)]
            pts = [f.point(x+u*w,-.065,z+v*h) for u,v in rim]
            pts += [f.point(x+u*w*(.76+.087*sin(seed+i)),
                            -.098-.015*cos(seed+2*i),z+v*h*(.66+.146*cos(seed-i)))
                    for i,(u,v) in enumerate(rim)]
            pts.append(f.point(x+.23*w*sin(seed),-.124-.009*sin(seed),z+.21*h*cos(seed)))
            faces = []
            for i in range(4):
                j = (i+1)%4
                faces.extend(((i,j,j+4),(i,j+4,i+4),(i+4,j+4,8)))
            f.detail('Curb' if (row+col)%4==0 else 'Building',pts,faces)


def school(walls):
    f = walls[15]
    assert abs(f.w-16.175)<.002 and abs(walls[4].w-3.745)<.002
    for g in walls.values():
        g.cover(stone=True)
    # Rough lower courses stop at the glazing, the door and the smooth
    # upper slabs. Keep the original TIN-conforming entrance and hedge.
    rock_face(f,3.659,f.w,2.696,3.141)
    for a,c in ((.027,.421),(3.365,3.929),(9.017,9.268),
                (11.139,11.345),(15.644,f.w-.017)):
        rock_face(f,a,c,.056,2.696)
    for a,c in ((4.017,8.939),(11.467,15.531)):
        rock_face(f,a,c,.044,.298)
    f.shop(.611,3.165,1,0,2.623,'Obsidian','Smoked')
    for u in (.51,3.266):
        f.box('Building',u-.091,u+.091,0,2.643,.064,.234)
    f.box('Building',.299,3.557,2.641,2.768,.079,.842)
    f.box('Curb',.285,3.572,2.75,2.814,.119,.873)
    for x in (.764,2.967):
        f.box('Steel',x-.027,x+.027,2.598,2.682,.119,.783,True)
    f.box('Light',.973,2.986,2.607,2.646,.616,.688,True)
    # The first bay is split only below its transom. The last opening
    # is three tall panes with two vertical mullions and no cross rails.
    f.windows(4.024,8.904,.419,2.538,3)
    f.box('Obsidian',4.024,5.651,1.782,1.866,.117,.193,True)
    f.box('Obsidian',4.794,4.867,.419,1.823,.118,.195,True)
    f.windows(9.366,11.034,.266,2.582,1)
    f.windows(11.437,15.524,.424,2.586,3)
    dormer(f,3.739,3.298,4.511,3.689,4.812)
    # Narrow side panes either side of a wider, undivided central light.
    f.windows(6.857,9.758,3.522,4.781,1)
    for u in (7.577,9.038):
        f.box('Graphite',u-.025,u+.025,3.527,4.778,.097,.172,True)
    dormer(f,13.225,3.298,4.497,3.689,4.812)
    # West gable. The narrow upright light occupies the face just north
    # of the jog. Trees hide the bottom, so leave the base closed.
    west,edge = walls[8],walls[4]
    west.windows(1.801,3.172,3.112,4.348,2)
    edge.windows(.771,2.902,3.086,4.322,2)
    west.windows(4.807,5.601,1.236,4.563,1,False,3.067)
    for x in (4.676,5.732):
        west.box('PearlWhite',x-.081,x+.081,.921,4.793,.046,.225)
    for i,(width,z,t) in enumerate(((1.447,4.667,4.879),(1.249,4.879,5.157),
                                     (.973,5.157,5.366),(.702,5.366,5.571))):
        west.box('Building' if i%2 else 'PearlWhite',5.204-width/2,
                 5.204+width/2,z,t,.063,.319-.041*i)
    rock_face(west,5.841,west.w,1.028,4.647)
    rock_face(walls[5],.008,walls[5].w-.008,1.028,4.647)
    rock_face(edge,.011,.459,1.028,4.647)
    for g in (west,edge):
        for a,b in zip(g.path,g.path[1:]):
            g.trim('PearlWhite',[g.point(x,-.171,z+dz) for x,z,dz in
                   ((*a,-.295),(*b,-.295),(*b,-.124),(*a,-.124))])
    shrubs(f)


def build(obj,component,h,batches):
    key = obj.name
    assert key in KEYS and abs(h-HEIGHT[key])<.001
    assert obj['floors']==(4 if key==WON else 2)
    walls = recover(obj,component,batches)
    strip(key,list(walls.values()),batches)
    if key==WON:
        won(walls)
    else:
        school(walls)
    obj['profile'] = 'gail_won_36_1' if key==WON else 'opera_education_48'
    obj['front_grade_estimate'] = True
    obj['street_walls'] = len(walls)
