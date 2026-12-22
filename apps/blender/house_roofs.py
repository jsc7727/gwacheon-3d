"""Three aerial roof studies; no street-level observations are inferred.

The registered ridge and GIS base are fixed. Pitches, glazing dimensions,
planting, and module groupings are fits to the public aerial views recorded
in packages/gis/house-roofs.json. All coordinates are in metres.
"""
from math import cos, hypot, pi, radians, sin

from architecture import block

KEYS = {'B_11252','B_419','B_3532'}
PANEL = {
    'B_419':  (-5.6,-3.9,5.8,2.7,6,2,'Blue'),
    'B_3532': (-.4,-5.1,4.6,3.5,4,2,'Solar'),
}


class Plate:
    """Roof-aligned coordinates relative to the original GIS origin."""
    def __init__(self,obj,h,component,angle):
        self.obj,self.height = obj,h
        self.c,self.s = cos(radians(angle)),sin(radians(angle))
        self.roof,self.detail = component('Roof'),component('Detail')
        mesh = obj.data
        self.pts = [tuple(v.co) for v in mesh.vertices]
        self.base = [f.vertices[0] for f in mesh.polygons if len(f.vertices)==4]
        self.foot = [tuple(f.vertices) for f in mesh.polygons if f.normal.z<-.99]
        assert len(self.pts)==2*len(self.base)
        self.edges = [self.align(*self.pts[i][:2]) for i in self.base]
        self.coords = []
        self.walls = []
        self.caps = []

    def align(self,x,y):
        return self.c*x+self.s*y,-self.s*x+self.c*y

    def world(self,x,y,z):
        p = self.obj.location
        return p.x+self.c*x-self.s*y,p.y+self.s*x+self.c*y,z

    def add(self,x,y,z):
        self.coords.append((x,y,z))
        return len(self.coords)-1

    def cap(self,mat,*ids):
        self.caps.append(ids)
        # Offset vertical flashing along its normal rather than lifting it
        # through an adjacent pitched face. All roof planes stay affine.
        du,dv = 0.,0.
        if mat=='Steel':
            a,b,c = [self.coords[i] for i in ids[:3]]
            u,v,w = [x-y for x,y in zip(b,a)]
            r,s,t = [x-y for x,y in zip(c,a)]
            nx,ny = v*t-w*s,w*r-u*t
            factor = .007/hypot(nx,ny)
            du,dv = nx*factor,ny*factor
        def top(x,y,z):
            return self.world(x+du,y+dv,z+(self.height-z)*.006)
        self.roof(mat,[top(*self.coords[i]) for i in ids])

    def finish(self):
        import bmesh
        mesh = self.obj.data
        # Only the upper perimeter is split at roof lines. No new vertices
        # are inserted in the ground loop used for the terrain calculation.
        pts = [self.pts[i] for i in self.base]
        n = len(pts)
        pts.extend((self.c*x-self.s*y,self.s*x+self.c*y,z) for x,y,z in self.coords)
        faces = [tuple(self.base.index(i) for i in f) for f in self.foot]
        assert len(self.walls)==n
        for j,chain in enumerate(self.walls):
            assert chain[-1]==self.walls[(j+1)%n][0]
            faces.append((j,(j+1)%n,*(n+i for i in reversed(chain))))
        faces.extend(tuple(n+i for i in f) for f in self.caps)
        mesh.clear_geometry()
        mesh.from_pydata(pts,[],faces)
        mesh.update()
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3])
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
        bm.normal_update()
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        eave = min(p[2] for p in self.coords)
        assert abs(max(p[2] for p in self.coords)-self.height)<.001
        self.obj['eave_estimate_m'] = eave
        return eave


def _array(plate,profile):
    x,y,w,d,n,m,mat = PANEL[plate.obj.name]
    cx,cy = plate.align(x,y)
    def plane(u,v,z):
        return plate.world(u,v,profile(v)+z)
    def rail(material,l,r,b,t,lo,hi):
        block(plate.detail,material,plane,l,r,b,t,lo,hi)
    left,bottom = cx-w/2,cy-d/2
    for k in range(m):
        edge = bottom+k*d/m
        for f in (.21,.79):
            v = edge+f*d/m
            rail('Steel',left+.06,left+w-.06,v-.035,v+.035,.017,.074)
        for j in range(n):
            l,r = left+w*j/n+.014,left+w*(j+1)/n-.014
            b,t = edge+.014,edge+d/m-.014
            rail('Alu',l,r,b,t,.074,.128)
            # The count is an image-based visual grouping, not an equipment
            # inventory. Use actual glass surfaces and narrow cell dividers.
            plate.detail(mat,[plane(u,v,.134) for u,v in
                              ((l+.028,b+.028),(r-.028,b+.028),(r-.028,t-.028),(l+.028,t-.028))])
            for i in range(1,6):
                v = b+(t-b)*i/6
                plate.detail('Steel',[plane(xx,yy,.138) for xx,yy in
                             ((l+.028,v-.004),(r-.028,v-.004),(r-.028,v+.004),(l+.028,v+.004))])
            for i in range(1,4):
                u = l+(r-l)*i/4
                plate.detail('Zinc',[plane(xx,yy,.139) for xx,yy in
                             ((u-.004,b+.028),(u+.004,b+.028),(u+.004,t-.028),(u-.004,t-.028))])


def _fold(plate):
    """Cut the upper loop at the ridges; each horizontal cut is connected."""
    h = plate.height
    if plate.obj.name=='B_419':
        folds = [(.10,h)]
        slopes = (.33,-.33)
        tone = 'Graphite'
    else:
        folds = [(-1.85,h),(1.12,h-1.14),(3.62,h-.24)]
        slopes = (.31,-.32)
        tone = 'Zinc'
    def profile(y):
        if y<=folds[0][0]:
            return h+slopes[0]*(y-folds[0][0])
        for (a,z),(b,t) in zip(folds,folds[1:]):
            if y<=b:
                return z+(y-a)*(t-z)/(b-a)
        return folds[-1][1]+slopes[-1]*(y-folds[-1][0])
    corners = [plate.add(x,y,profile(y)) for x,y in plate.edges]
    loop = []
    for i,(x,y) in enumerate(plate.edges):
        j = (i+1)%len(corners)
        u,v = plate.edges[j]
        cuts = sorted(((t-y)/(v-y),t,z) for t,z in folds if min(y,v)<t<max(y,v))
        chain = [i]+[plate.add(x+a*(u-x),t,z) for a,t,z in cuts]
        plate.walls.append(chain+[j])
        loop.extend(chain)
    lines = [-100]+[a for a,z in folds]+[100]
    for low,high in zip(lines,lines[1:]):
        ids = [k for k in loop if low<=plate.coords[k][1]<=high]
        plate.cap(tone,*ids)
    _array(plate,profile)
    if plate.obj.name=='B_419':
        # A raised rectangular patch is visible. Its function is unknown.
        def east(u,v,z):
            return plate.world(u,v,profile(v)+z)
        block(plate.detail,'Concrete',east,8.84,10.18,2.15,3.46,.016,.31)
        block(plate.detail,'Zinc',east,8.78,10.24,2.09,3.52,.31,.387)


def _skylight(plate,plane,x,y,w,d):
    a,b = x-w/2,x+w/2
    c,e = y-d/2,y+d/2
    for mat,delta,lo,hi in [('Graphite',0,.013,.084),('Frame',.034,.084,.16)]:
        block(plate.detail,mat,plane,a+delta,b-delta,c+delta,e-delta,lo,hi)
    plate.detail('Wave',[plane(u,v,.164) for u,v in
                         ((a+.106,c+.106),(b-.106,c+.106),(b-.106,e-.106),(a+.106,e-.106))])
    block(plate.detail,'Alu',plane,a+.076,b-.076,y-.019,y+.019,.159,.187)


def _terrace(plate,z):
    def deck(x,y,d):
        return plate.world(x,y,z+d)
    corners = [plate.coords[i][:2] for i in plate.caps[0]]
    # Folded white coping follows the chamfer of the real western edge.
    for (x,y),(u,v) in zip(corners,corners[1:]):
        length = ((u-x)**2+(v-y)**2)**.5
        a,b = (u-x)/length,(v-y)/length
        def frame(t,n,h):
            return deck(x+a*t-b*n,y+b*t+a*n,h)
        block(plate.detail,'PearlWhite',frame,.024,length-.024,.018,.174,.018,.48)
        block(plate.detail,'Frame',frame,.012,length-.012,.006,.186,.48,.515)
    for y in (1.57,3.83):
        block(plate.detail,'Concrete',deck,-11.51,-10.73,y-.73,y+.73,.016,.32)
        block(plate.detail,'Earth',deck,-11.47,-10.77,y-.69,y+.69,.32,.337)
        for j in range(4):
            pts = [deck(-11.124+r*cos(k*pi/4),y-.46+j*.31+r*.87*sin(k*pi/4),height)
                   for r,height in ((.21,.34),(.317,.51),(.162,.712+.03*(j%2))) for k in range(8)]
            plate.detail(('Leaf1','Leaf2','Leaf0','Leaf1')[j],pts,
                         [(k+t,k+(t+1)%8,k+(t+1)%8+8,k+t+8) for k in (0,8) for t in range(8)]
                         +[tuple(range(16,24))])


def _notting(plate):
    """Two gables meet at a stepped seam above two southwest triangles."""
    h = plate.height
    deck = h-2.16
    ne,nw,w0,w1,sw,s,se = plate.edges
    assert 8<ne[0]<8.2 and -9.5<sw[0]<-9.3 and 5.8<s[0]<6.
    jy = ne[1]+(sw[0]-ne[0])*(nw[1]-ne[1])/(nw[0]-ne[0])
    north = lambda y:h-.426*(y-3.05)
    step = h-.31
    slope = (step-north(ne[1]))/(ne[0]-s[0])
    east = lambda x:step-slope*(x-s[0])
    a,b,c,d,e,f,g = [plate.add(x,y,z) for (x,y),z in
                     zip(plate.edges,(north(ne[1]),deck,deck,deck,deck,step,east(se[0])))]
    j = plate.add(sw[0],jy,deck)
    k = plate.add(sw[0],jy,north(jy))
    left = plate.add(sw[0],3.05,h)
    right = plate.add(s[0],3.05,h)
    lower = plate.add(s[0],3.05,step)
    plate.walls = [(a,k,j,b),(b,c),(c,d),(d,e),(e,f),(f,g),(g,a)]
    plate.cap('Paving',j,b,c,d,e)
    plate.cap('Zinc',left,right,a,k)
    plate.cap('Zinc',e,right,left)
    plate.cap('Zinc',e,f,lower)
    plate.cap('Zinc',f,g,a,lower)
    plate.cap('Steel',e,left,k,j)
    plate.cap('Steel',a,right,lower)
    plate.cap('Steel',right,e,lower)
    def north_plane(x,y,z):
        return plate.world(x,y,north(y)+z)
    def east_plane(x,y,z):
        return plate.world(x,y,east(x)+z)
    for x in (-6.14,-4.88,-1.73,-.47):
        _skylight(plate,north_plane,x,4.88,1.08,1.52)
    for y in (-8.07,-3.75,.57):
        for shift in (-.64,.64):
            _skylight(plate,east_plane,7.04,y+shift,1.41,1.08)
    _terrace(plate,deck)


def build(obj,h,component):
    """Replace pitched_roof for just these objects; return the facade eave."""
    assert obj.name in KEYS
    plate = Plate(obj,h,component,{'B_11252':-2.5,'B_419':18,'B_3532':0}[obj.name])
    if obj.name=='B_11252':
        _notting(plate)
    else:
        _fold(plate)
    obj['roof_approximate'] = True
    return plate.finish()
