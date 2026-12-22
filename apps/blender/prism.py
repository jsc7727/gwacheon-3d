"""Gwacheon Prism Square. The GIS contains two separate plinths, each
supporting two blocks linked by a lower glazed building. Keep all survey
edges and register heights. See packages/gis/prism-review.json for sources.

The pure Python outline helpers are also used by the GIS roof planner.
"""
from math import cos, hypot, pi, sin

ONE, TWO = 'B_12251', 'B_12252'
BASE = {ONE:(10,9,11,19,4,3,5,18,15,14), TWO:(13,8,5,4,3,9,15,19,18,14)}
LOW = {ONE:11.2, TWO:15.9}
HIGH = {ONE:35.3, TWO:73.6}
NAMES = {ONE:'CU · PARIS BAGUETTE', TWO:'하나은행 · OLIVE YOUNG · STARBUCKS'}
# Local ENU metres before Y-up conversion. Points 10+ are the breaks at the
# heads of the surveyed walls. Cut the roof, never the original ground edges.
POINTS = {
    ONE: ((-53.684,6.7),(-12.908,-14.805),(-11.926,-12.944),(10.879,-24.971),
          (6.218,-33.809),(29.21,-45.935),(33.871,-37.098),(51.615,-3.453),
          (5.818,20.7),(-34.959,42.206),(-15.7821038,-13.2892162),
          (-9.0510876,-14.4601838),(2.9432125,22.2161778),(8.6926124,19.1839506)),
    TWO: ((-44.383,-7.781),(16.349,-39.222),(39.397,5.298),(44.556,15.264),
          (22.41,26.729),(16.973,16.226),(.425,24.793),(.708,25.339),
          (-21.331,36.748),(-21.613,36.202),(-22.3451232,-19.1900246),
          (-5.7971785,-27.7569075),(17.251,16.763))
}
BLOCKS = {ONE:((0,10,12,9),(11,3,4,5,6,7,13)),
          TWO:((0,10,6,7,8,9),(11,1,2,12,5))}
LINKS = {ONE:((10,1,2,11,13,8,12),), TWO:((10,11,5,6),(2,3,4,12))}
CUTS = {ONE:{0:(10,),2:(11,),7:(13,),8:(12,)},TWO:{0:(10,11),4:(12,)}}
TOWERS = {k:tuple(tuple(POINTS[k][j] for j in ring) for ring in rings) for k,rings in BLOCKS.items()}


def _inside(x,y,ring):
    inside = False
    for (a,b),(c,d) in zip(ring,ring[1:]+ring[:1]):
        if b!=d:
            inside = inside ^ (((b>y)!=(d>y)) & (x<a+(y-b)*(c-a)/(d-b)))
    return inside


def level_at(key,x,y):
    """Support elevation above grade for a single point or NumPy arrays."""
    left,right = TOWERS[key]
    return LOW[key]+(HIGH[key]-LOW[key])*(_inside(x,y,left)|_inside(x,y,right))


def _mass(obj,component,h):
    """Split only above the original ten ground edges. No hidden roof planes."""
    import bmesh
    key,mesh = obj.name,obj.data
    mapping = BASE[key]
    bottom = [tuple(mesh.vertices[i].co) for i in mapping]
    pts = POINTS[key]
    assert len(mesh.vertices)==20 and abs(h-HIGH[key])<.001
    assert all(hypot(x-a,y-b)<.001 and abs(z)<.001 for (x,y,z),(a,b) in zip(bottom,pts))
    faces = [tuple(mapping.index(i) for i in f.vertices) for f in mesh.polygons if f.normal.z<-.99]
    assert len(faces)==8
    vertices = bottom+[(x,y,LOW[key]) for x,y in pts]
    for i in range(10):
        j = (i+1)%10
        chain = [i,*CUTS[key].get(i,()),j]
        faces.append((i,j,j+10))
        for a,b in zip(chain,chain[1:]):
            faces.append((i,10+b,10+a))
    for ring in LINKS[key]:
        faces.append(tuple(10+i for i in ring))
    for ring in BLOCKS[key]:
        ids = {}
        for i in ring:
            ids[i] = len(vertices)
            vertices.append((*pts[i],h))
        for a,b in zip(ring,ring[1:]+ring[:1]):
            faces.append((10+a,10+b,ids[b],ids[a]))
        faces.append(tuple(ids.values()))
    mesh.clear_geometry()
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3])
    assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    roof = component('Roof')
    for face in mesh.polygons:
        if face.normal.z<.99:
            continue
        xyz = [mesh.vertices[k].co+obj.location for k in face.vertices]
        mat = 'Paving' if xyz[0].z<h-.5 else 'Roof1' if key==ONE else 'Roof0'
        roof(mat,[(p.x,p.y,p.z+.022) for p in xyz])


def _terrain(obj):
    """Sample the same SW to NE triangles as ground.conform on the plaza."""
    import json
    from pathlib import Path
    terrain = json.loads((Path(__file__).resolve().parents[2]/'packages/gis/generated/terrain.json').read_text())
    field = terrain['grid']
    ox,oy = terrain['origin']
    step = terrain['step']
    def z(x,y):
        u,v = (x-ox)/step,(y-oy)/step
        i,j = int(u),int(v)
        a,b = u-i,v-j
        return ((1-max(a,b))*field[j][i]+min(a,b)*field[j+1][i+1]
                +max(0,a-b)*field[j][i+1]+max(0,b-a)*field[j+1][i])
    pts = [(v.co.x+obj.location.x,v.co.y+obj.location.y) for v in obj.data.vertices if v.co.z<.001]
    assert len(pts)==10
    high = max(z(x+(u-x)*i/30,y+(v-y)*i/30)
               for (x,y),(u,v) in zip(pts,pts[1:]+pts[:1]) for i in range(31))
    return lambda x,y:z(x,y)-high


class Wall:
    def __init__(self,obj,component,a,b,ground):
        self.key = obj.name
        self.x,self.y = a[0]+obj.location.x,a[1]+obj.location.y
        self.w = hypot(b[0]-a[0],b[1]-a[1])
        self.u,self.v = (b[0]-a[0])/self.w,(b[1]-a[1])/self.w
        self.grade = ground
        self.skin = component('Facade')
        self.trim = component('Trim')
        self.detail = component('Detail')
        self.sign = component('Sign')

    def xyz(self,x,y,z):
        return self.x+self.u*x-self.v*y,self.y+self.v*x+self.u*y,z

    def floor(self,x,d):
        return self.grade(*self.xyz(x,-d,0)[:2])

    def panel(self,mat,a,b,lo,hi,d):
        self.skin(mat,[self.xyz(x,-d,z) for x,z in ((a,lo),(b,lo),(b,hi),(a,hi))])

    def box(self,mat,a,b,lo,hi,near,far,detail=False):
        from architecture import block
        block(self.detail if detail else self.trim,mat,self.xyz,a,b,-far,-near,lo,hi)

    def label(self,text,mat,x,z,d,w,h):
        from fieldwork import lettering
        lettering(self.sign,self.xyz,text,mat,x,z,d,w,h)

    def shaft(self,wing):
        """Full-height fin matrix with contrasting recessed floor breaks."""
        key,w = self.key,self.w
        base,top = LOW[key],HIGH[key]
        rows = 4 if key==ONE else 11
        cap = 2.36 if key==ONE else 2.81
        step = (top-base-cap)/rows
        count = max(1,round(w/(1.09 if key==ONE else 1.035)))
        # Seen from the north the western block is on the viewer's right.
        breaks = ([base+2*step] if wing==0 else [base]) if key==ONE else [base+4*step,base+8*step]
        self.panel('Steel',0,w,base,top,.038)
        for j in range(count):
            left,right = j*w/count,(j+1)*w/count
            a,b = left+.033,right-.033
            edge = j<2 or j>=count-2
            vent = key==ONE and j%10==6 and not edge
            for i in range(rows):
                z = base+i*step
                glass = ('Pane2' if (j+i)%7 else 'Wave') if key==ONE else ('Pane1' if i>=5 else 'Pane0')
                if vent:
                    self.panel('Obsidian',a,b,z+.05,z+step-.033,.077)
                    for k in range(21):
                        t = z+.089+k*step/21
                        self.panel('Graphite',a,b,t,t+.065,.095)
                else:
                    self.panel('Smoked' if key==ONE else 'Pane3',a,b,z+.025,z+.97,.068)
                    self.panel(glass,a,b,z+1.016,z+step-.038,.071)
                    # Roller shades in some modules, as in the district's
                    # other glazed offices. Not a survey of interior fittings.
                    if (7*i+3*(j//2)+wing)%13 in (0,2):
                        drop = (.23,.5,.76)[(i+j//2)%3]
                        self.panel('Blind',a,b,z+step-drop*(step-1.14),z+step-.055,.079)
                    self.panel('Alu' if key==ONE else 'Steel',a,b,z+1.9,z+1.945,.083)
            self.panel('Smoked',a,b,top-cap+.038,top-.13,.078)
            if edge or vent:
                self.box('Alu',left,left+.05,base,top-.13,.067,.153)
                continue
            # Projecting silver fins return over
            # the narrow mullion. The strips stop at each black reveal.
            depth = .35 if key==ONE else .43
            for lo,hi in zip([base]+[z+.48 for z in breaks],[z for z in breaks]+[top-.12]):
                if hi-lo<.025:
                    continue
                self.box('Alu',left-.061,left+.061,lo,hi,.054,depth)
                self.box('PearlWhite',left-.069,left+.069,lo,hi,depth,depth+.045)
        for i in range(rows):
            z = base+i*step
            self.box('Zinc',0,w,z,z+.045,.08,.146)
        for z in breaks:
            self.box('Obsidian',0,w,z+.01,z+.445,.157,.211)
            self.box('Steel',0,w,z+.441,z+.48,.131,.33)
        self.box('Alu',0,w,top-.125,top,.035,.227)

    def podium(self,index):
        key,w = self.key,self.w
        top = LOW[key]
        count = max(1,round(w/1.39))
        ground,first = (5.84,2) if key==ONE else (5.9,3)
        pitch = (top-ground)/(first-1)
        self.panel('Graphite',0,w,-.01,top,.035)
        for i in range(count):
            x = i*w/count
            a,b = x+.047,x+w/count-.047
            # The common grade sits at the highest perimeter sample. Extend
            # the lower storefronts against the foundation, without altering
            # that grade or any part of the original footprint.
            base = self.floor((a+b)/2,.12)
            self.panel('Stone',x,x+w/count,base-.42,base+.18,.086)
            transom = 1.24 if key==ONE else 1.41
            self.panel('Pearl',a,b,base+.18,transom,.098)
            self.panel('Pane0' if i%8<4 else 'Smoked',a,b,transom+.09,3.31,.116)
            self.box('Graphite',x,x+w/count,transom,transom+.09,.102,.183)
            self.box('Zinc',x,x+w/count,base+.16,base+.203,.103,.191)
            self.panel('Pane3',a,b,3.415,5.69,.104)
            self.box('Steel',x,x+.064,base-.17,ground,.111,.186)
            for j in range(first-1):
                z = ground+j*pitch
                self.panel('Pane3',a,b,z+.056,z+.92,.072)
                self.panel('Pane2' if key==ONE else 'Pane1',a,b,z+.966,z+pitch-.06,.089)
                self.box('Frame',x,x+.091,z,z+pitch,.074,.303)
                if key==TWO:
                    self.box('Alu',x+.5*w/count-.034,x+.5*w/count+.034,z,z+pitch,.094,.235)
        self.box('Obsidian',0,w,3.35,4.48,.208,.394)
        self.box('Zinc',0,w,4.481,4.56,.151,.435)
        self.box('Graphite',0,w,5.69,ground,.151,.38)
        if key==ONE and index==9:
            self.west_shops()
        if key==TWO and index==9:
            self.west_steps()
        if key==TWO and index==0:
            self.bank()

    def paving(self,material,x0,x1,y0,y1,lift=.018):
        """Terrain-following outdoor surfaces in the photographed frontage."""
        cols,rows = max(1,round((x1-x0)/.65)),max(1,round((y1-y0)/.65))
        pts,faces = [],[]
        for j in range(rows+1):
            d = y1-(y1-y0)*j/rows
            for i in range(cols+1):
                x = x0+(x1-x0)*i/cols
                pts.append(self.xyz(x,-d,self.floor(x,d)+lift))
                if j and i:
                    k = len(pts)-1
                    faces.extend([(k-cols-2,k-cols-1,k),(k-cols-2,k,k-1)])
        self.detail(material,pts,faces)

    def shopfront(self,x,z):
        # Approximate door leaves and thresholds under identified signs.
        # No interior space is added to the model.
        self.box('Steel',x-1.28,x+1.28,z,z+2.88,.21,.318,True)
        for direction in (-1,1):
            center = x+direction*.59
            self.panel('Teal',center-.558,center+.558,z+.088,z+2.706,.327)
            self.box('Alu',center-.558,center+.558,z+.86,z+.908,.329,.354,True)
            handle = x+.145*direction
            self.box('Alu',handle-.019,handle+.019,z+.76,z+1.58,.439,.477,True)
            for offset in (.814,1.48):
                self.box('Alu',handle-.022,handle+.022,z+offset,z+offset+.042,.327,.447,True)
        self.box('Stone',x-1.33,x+1.33,z-.17,z+.037,.105,.44,True)

    def west_shops(self):
        w = self.w
        self.paving('Paving',.1,w-.1,.12,3.05)
        self.box('Obsidian',.73,w*.32,3.04,4.19,.421,.49,True)
        self.box('Frame',w*.365,w*.548,3.195,4.51,.417,.501,True)
        self.box('Violet',w*.369,w*.526,3.238,3.376,.512,.541,True)
        self.box('Lime',w*.526,w*.544,3.238,3.376,.512,.541,True)
        self.label('CU','Violet',w*.46,3.94,.555,2.36,.85)
        self.box('Navy',w*.587,w*.969,3.23,4.47,.423,.516,True)
        self.label('PARIS BAGUETTE','Frame',w*.778,3.861,.553,w*.352,.755)
        for x in (w*.46,w*.778):
            self.shopfront(x,self.floor(x,.376)+.033)

    def west_steps(self):
        self.label('OLIVE YOUNG','Frame',self.w*.31,3.902,.447,10.25,.742)
        self.label('STARBUCKS','Frame',self.w*.687,3.902,.447,9.06,.742)
        for x in (self.w*.31,self.w*.687):
            # Five tread surfaces. The exact storefront sill and landings
            # are estimates because the source terrain is a 30 m grid.
            base = self.floor(x,2.51)
            for j in range(5):
                d = 2.51-.356*j
                self.box('Stone',x-3.2,x+3.2,base-.57,base+(j+1)*.157,d-.356,d,True)
                self.box('Concrete',x-3.2,x+3.2,base+(j+1)*.157,base+(j+1)*.157+.021,d-.356,d+.018,True)
            self.box('Paving',x-3.2,x+3.2,base-.57,base+.806,.05,.73,True)
            self.shopfront(x,base+.806)

    def bank(self):
        self.box('Teal',self.w*.705,self.w*.95,3.15,4.51,.419,.544,True)
        self.label('하나은행','Frame',self.w*.82,3.84,.599,6.11,.88)
        for x in (self.w*.82,34.13,28.43,39.92):
            self.shopfront(x,self.floor(x,.376)+.033)
        # White cylindrical supports at the shared central lobby.
        for x in (25.62,31.24,37.02,42.79):
            z = self.floor(x,1.265)
            pts = [self.xyz(x+.369*cos(j*pi/12),-1.265+.369*sin(j*pi/12),height)
                   for height in (z-.25,5.57) for j in range(24)]
            self.detail('Frame',pts,[(j,(j+1)%24,24+(j+1)%24,24+j) for j in range(24)])
        self.box('Graphite',24.2,44.05,5.57,5.74,.21,2.29,True)
        self.box('Alu',24.2,44.05,5.74,5.841,.21,2.29,True)
        self.paving('Paving',.17,self.w-.17,.11,9.1)
        for a,b in ((7.5,26.31),(42.02,61.04)):
            self.paving('Lawn',a,b,3.49,8.47,.079)
        self.sculpture(17.3,6.17,2.52,4.34,loop=True)
        self.sculpture(34.1,6.43,4.34,4.98)
        self.sculpture(50.7,6.09,3.38,1.76)

    def sculpture(self,c,d,r,height,loop=False):
        """White ribbon silhouettes estimated from the June 2026 street view."""
        from mathutils import Vector
        base = self.floor(c,d)
        def path(t):
            if loop:
                a = t*2*pi
                x = c+r*sin(a)+.52*sin(2*a)
                y = -d+.39*sin(2*a+.57)
                z = base+.14+.5*height*(1-cos(a))
            else:
                x = c-r*cos(pi*t)
                y = -d+.22*sin(2*pi*t)
                z = self.floor(x,-y)-.125+(height+.125)*sin(pi*t)
            return Vector((x,y,z))
        # Swept chamfered strip. The tangent carries the frame around the
        # loop so the geometry remains volumetric at street level.
        pts,faces = [],[]
        n = 80 if loop else 56
        for i in range(n if loop else n+1):
            t = i/n
            center = path(t)
            tangent = (path(t+.001)-path(t-.001)).normalized()
            u = Vector((tangent.z,0,-tangent.x)).normalized()
            v = tangent.cross(u)
            twist = 2*pi*t if loop else .34*sin(2*pi*t)
            a,b = u*cos(twist)+v*sin(twist),v*cos(twist)-u*sin(twist)
            width = .24+.073*cos(2*pi*t)
            for s,q in ((1,-.68),(1,.68),(.87,1),(-.87,1),
                        (-1,.68),(-1,-.68),(-.87,-1),(.87,-1)):
                pts.append(self.xyz(*(center+a*(width*s)+b*(.144*q))))
        for i in range(n):
            m = ((i+1)%n if loop else i+1)*8
            for j in range(8):
                k = (j+1)%8
                faces.append((i*8+j,i*8+k,m+k,m+j))
        if not loop:
            faces.extend([tuple(reversed(range(8))),tuple(range(n*8,n*8+8))])
        self.detail('Frame',pts,faces)


def build(obj,component,h,batches):
    """Rebuild the envelope without touching the existing survey metadata."""
    key = obj.name
    assert key in BASE
    for name in list(batches):
        if name[0]==key and name[1] in {'Facade','Trim','Entry','Glazing','Sign','Detail','Roof','Aerial','Equipment'}:
            del batches[name]
    _mass(obj,component,h)
    grade = _terrain(obj)
    pts = POINTS[key]
    def wall(a,b):
        return Wall(obj,component,pts[a],pts[b],grade)
    for i in range(10):
        wall(i,(i+1)%10).podium(i)
    for wing,ring in enumerate(BLOCKS[key]):
        for a,b in zip(ring,ring[1:]+ring[:1]):
            wall(a,b).shaft(wing)
    # The setback deck edges are level with the flat connecting roof.
    for ring in LINKS[key]:
        for a,b in zip(ring,ring[1:]+ring[:1]):
            if any((b,a) in zip(r,r[1:]+r[:1]) for r in BLOCKS[key]):
                continue
            frame = wall(a,b)
            frame.box('Alu',0,frame.w,LOW[key]-.13,LOW[key]+.135,-.14,.14)
    obj['observed_sign'] = NAMES[key]
    obj['profile'] = 'prism'
    obj['link_estimate_m'] = LOW[key]
