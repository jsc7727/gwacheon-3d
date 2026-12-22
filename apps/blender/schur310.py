"""Raemian Schur tower 310, on the original Wonmun-dong GIS footprint.

The registry fixes the parcel position, 23 storeys and highest point.
The observed 88 dwellings start on level 2. Each residential row follows
the two angled 12.04 m wings and the two halves of the 24.02 m wall.
"""
from math import cos, hypot, pi, sin, sqrt
from random import Random

from architecture import block

KEY = 'B_1952'
FIRST = 3.32
ROWS = 22
DECK = 64.22
NAME = '310'


class Wall:
    """A vertical frame facing outwards along a single municipal edge."""
    def __init__(self,a,b,origin,component,roof):
        self.x,self.y = a[0]+origin.x,a[1]+origin.y
        self.w = hypot(b[0]-a[0],b[1]-a[1])
        self.dx,self.dy = (b[0]-a[0])/self.w,(b[1]-a[1])/self.w
        self.roof = roof
        self.pitch = (roof-FIRST)/ROWS
        self.skin = component('Facade')
        self.trim = component('Trim')
        self.detail = component('Detail')
        self.sign = component('Sign')

    def point(self,x,y,z):
        return self.x+self.dx*x-self.dy*y,self.y+self.dy*x+self.dx*y,z

    def face(self,mat,l,r,z,t,d=.052):
        self.skin(mat,[self.point(u,-d,v) for u,v in ((l,z),(r,z),(r,t),(l,t))])

    def box(self,mat,l,r,z,t,d=.068,e=.189,detail=False):
        block(self.detail if detail else self.trim,mat,self.point,l,r,-e,-d,z,t)

    def guard(self,a,b,z,d):
        """Fine pickets behind two solid rails with returned end supports."""
        self.box('Alu',a,b,z+.09,z+.131,d-.02,d+.016)
        self.box('Alu',a,b,z+1.077,z+1.128,d-.032,d+.027)
        n = max(2,round((b-a)/.129))
        for j in range(n+1):
            x = a+(b-a)*j/n
            if j in (0,n):
                self.box('Alu',x-.021,x+.021,z,z+1.094,d-.03,d+.009)
                self.box('Alu',x-.027,x+.027,z+1.072,z+1.127,.131,d-.032)
            else:
                self.face('Alu',x-.011,x+.011,z+.12,z+1.078,d)

    def sash(self,a,b,z,t,n=2,*,rail=False,frame='Frame',glass='Pane0',depth=.118):
        """Recessed glazing, projecting jambs, transoms and narrow flashing."""
        self.face('Shade',a-.032,b+.032,z-.043,t+.042,depth)
        pitch = (b-a)/n
        for i in range(n):
            x = a+i*pitch
            self.face(glass,x+.039,x+pitch-.039,z+.054,t-.055,depth+.014)
            if i:
                self.face(frame,x-.025,x+.025,z+.049,t-.046,depth+.033)
        for x in (a,b):
            self.box(frame,x-.038,x+.038,z-.046,t+.047,depth-.04,depth+.083)
        self.face(frame,a,b,t-.051,t+.042,depth+.046)
        self.box(frame,a-.04,b+.04,z-.053,z+.059,depth-.051,depth+.138)
        if t-z>1.5:
            self.face(frame,a,b,z+.83,z+.885,depth+.062)
        if rail:
            self.guard(a+.024,b-.024,z-.043,depth+.237)

    def louvers(self,a,b,z,t):
        self.face('Shade',a,b,z,t,.129)
        for i in range(11):
            y = z+(t-z)*i/11
            self.face('Alu',a,b,y,y+.057,.153)
        for x in (a,b):
            self.box('Frame',x-.03,x+.03,z-.023,t+.024,.087,.159)

    def base(self,dark=False):
        self.face('PearlWhite',0,self.w,0,self.roof,.022)
        self.box('Stone',0,self.w,0,.31,.03,.127)
        self.face('Graphite' if dark else 'Concrete',0,self.w,.3,FIRST,.046)
        self.box('Building',0,self.w,FIRST-.22,FIRST+.05,.037,.184)
        self.box('Frame',0,self.w,self.roof-.27,self.roof,-.02,.234)

    def frontage(self,count):
        """Two dwellings share the long front. Each oblique wing has one."""
        width = self.w/count
        # A private seed keeps the city generator's other buildings stable.
        # Shade drops and window tints are indicative, not unit-level records.
        rng = Random(round(self.x*100)*100000+round(self.y*100))
        for unit in range(count):
            x = width*unit
            for z in (.63,1.33,2.03,2.73):
                self.face('Zinc',x+.04,x+width-.04,z,z+.021,.07)
            for floor in range(ROWS):
                z = FIRST+floor*self.pitch
                home = rng.choice(('Pane2','Wave','Pane2','Pane1','Wave','Blind','Pane0'))
                # Side sashes sit either side of the larger balcony lights.
                for j,(u,v,n) in enumerate(((.038,.273,3),(.303,.697,4),(.727,.962,3))):
                    a,b = x+u*width,x+v*width
                    tint = home if rng.random()<.52 else rng.choice(('Pane2','Wave','Pane1','Pane3','Teal'))
                    self.sash(a,b,z+.27,z+self.pitch-.294,n,glass=tint,rail=True)
                    pitch = (b-a)/n
                    # A darker lower-right pane appears behind the vertical
                    # silver rails. Re-use the district's muted olive colour.
                    shade = rng.choice(('Smoked','Pane3','Teal','Zinc','Leaf0','Pane0'))
                    if rng.random()<.82:
                        self.face(shade,b-pitch+.044,b-.044,z+.332,z+1.09,.141)
                    if rng.random()<.37:
                        high = z+self.pitch-.355
                        bottom = high-rng.choice((.32,.64,.89,1.16))
                        start = rng.choice((0,0,1,n-1))
                        cloth = rng.choice(('Blind','PearlWhite','Alu','Cover'))
                        for k in range(start,n):
                            l,r = a+k*pitch+.045,a+(k+1)*pitch-.045
                            self.face(cloth,l,r,bottom,high,.144)
                            self.face('Zinc',l,r,bottom-.025,bottom,.147)
                self.box('Frame',x+.105,x+width-.105,z+.071,z+.204,.105,.363)
                # Continuous side returns make the balcony slabs readable
                # from the two narrow corner streets as well as head on.
                for p in (.294,.706):
                    a = x+p*width
                    self.box('Frame',a-.065,a+.065,z+.206,z+self.pitch+.025,.053,.251)

    def end(self,mirrored):
        """Mostly blank NW gable. The opposite end is a reflected estimate."""
        w,s = self.w,self.pitch
        top = FIRST+3*s
        self.face('Stone',0,w,.31,top,.081)
        self.face('Building',0,w,top,self.roof-s*3,.053)
        for i in range(1,10):
            x = i*w/10
            self.face('Zinc',x-.009,x+.009,.34,top,.094)
        for i in range(1,18):
            z = top*i/18
            self.face('Zinc',0,w,z-.009,z+.009,.097)
        for j in range(3,ROWS-3):
            for f in (0,.25,.5,.75):
                z = FIRST+(j+f)*s
                self.face('Alu',0,w,z,z+.017,.072)
        self.box('Frame',0,w,top,top+.14,.078,.238)
        self.box('Frame',0,w,self.roof-3*s,self.roof-3*s+.145,.083,.192)
        x = w*(.795 if mirrored else .205)
        for i in range(ROWS):
            z = FIRST+i*s
            self.sash(x-.333,x+.333,z+.99,z+2.015,1,glass='Pane3')

    def rear(self,core):
        w = self.w
        if core:
            a,b = w*.5-1.53,w*.5+1.53
            self.face('Shade',a,b,.25,self.roof-.22,.092)
            for u in (a,b):
                self.box('Building',u-.17,u+.17,.26,self.roof-.18,.038,.349)
            for j in range(ROWS+1):
                z = FIRST+(j-1)*self.pitch if j else .28
                t = FIRST+j*self.pitch
                for i in range(4):
                    lo = z+(t-z)*i/4
                    self.face('Smoked' if i!=3 else 'Pane3',a+.174,b-.174,lo+.013,
                              lo+(t-z)/4-.053,.129)
                    self.box('Alu',a+.166,b-.166,lo,lo+.048,.13,.209)
            for x in (w*.5-.46,w*.5+.46):
                self.box('Zinc',x-.031,x+.031,.26,self.roof-.16,.13,.184)
            # Rough grey stone columns, a clean lintel and a small number.
            # The other gold lettering in the image was not identifiable.
            # The approach surface falls below this plinth.
            # Preserve the body grade and extend only the two outer pads
            # and the glass jambs to meet the actual rendered slope.
            self.face('Graphite',a-.79,b+.79,-1.46,2.91,.368)
            for x in (a-.64,b+.64):
                self.box('Stone',x-.413,x+.413,-1.46,2.77,.19,1.29,True)
                for i in range(-4,7):
                    self.box('Concrete',x-.405,x+.405,.067+i*.37,.414+i*.37,1.291,1.316,True)
            for i in range(4):
                x = w*.5-1.712+.856*i
                self.face('Pearl',x+.041,x+.813,-1.35,1.43,.414)
                self.face('Pane3',x+.041,x+.813,1.51,2.647,.414)
            self.box('Zinc',a-.18,b+.18,1.44,1.5,.416,.478,True)
            self.box('Frame',a-1.61,b+1.61,2.716,3.337,.099,1.477,True)
            from fieldwork import lettering
            lettering(self.sign,self.point,NAME,'Brass',w*.5,3.026,1.513,1.14,.377)
        for i in range(ROWS):
            z = FIRST+i*self.pitch
            if core:
                for x in (w*.166,w*.834):
                    self.sash(x-.825,x+.825,z+1.09,z+2.106,2,glass='Pane1')
            elif w>6:
                self.sash(.62,2.28,z+1.09,z+2.167,2,glass='Pane1')
                self.sash(w-3.12,w-.73,z+.66,z+2.23,2,glass='Pane2')
            elif w>3.8:
                self.sash(.72,w-.71,z+.9,z+2.19,2,glass='Pane1')
            elif w>2.65:
                self.louvers(w*.5-.55,w*.5+.55,z+.884,z+1.914)


def _corners(mesh):
    # The same exterior edges are used for the shell, finishes and original
    # ground sampling. Start at the NE end of the right angled wing.
    edges = {f.vertices[0]:f.vertices[1] for f in mesh.polygons
             if len(f.vertices)==4 and abs(f.normal.z)<.001}
    assert len(edges)==34
    i = max(edges,key=lambda j:mesh.vertices[j].co.x)
    order = []
    while i in edges:
        order.append(i)
        i = edges.pop(i)
    assert not edges and i==order[0]
    return order


def _shell(obj,component,order,outer,h):
    """Make both estimated square housings part of the registered mass."""
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    import bmesh
    mesh = obj.data
    # The upper square pads sit over the two shoulders of the Y footprint.
    a,b = outer[25],outer[26]
    w = hypot(b[0]-a[0],b[1]-a[1])
    assert abs(w-24.02)<.02 and a[0]<b[0] and a[1]<b[1]
    dx,dy = (b[0]-a[0])/w,(b[1]-a[1])/w
    def local(x,y):
        return dx*x-dy*y,dy*x+dx*y
    def global_frame(x,y,z):
        u,v = local(x,y)
        return obj.location.x+u,obj.location.y+v,z
    cores = [[local(x+i,-3.41+j) for i,j in ((-2,-2),(2,-2),(2,2),(-2,2))]
             for x in (-8.61,8.61)]
    n = len(outer)
    plan = outer+list(reversed(cores[0]))+list(reversed(cores[1]))
    loops = [outer]+[list(reversed(q)) for q in cores]
    cap = tessellate_polygon([[Vector(v) for v in path] for path in loops])
    verts = [(*xy,0) for xy in outer]+[(*xy,DECK) for xy in plan]
    faces = [tuple(order.index(i) for i in poly.vertices) for poly in mesh.polygons if poly.normal.z<-.99]
    assert len(faces)==n-2
    for i in range(n):
        j = (i+1)%n
        faces.append((i,j,n+j,n+i))
    roof = component('Roof')
    for tri in cap:
        aa,bb,cc = (plan[i] for i in tri)
        cross = (bb[0]-aa[0])*(cc[1]-aa[1])-(bb[1]-aa[1])*(cc[0]-aa[0])
        assert abs(cross)>1e-6
        if cross<0:
            tri = tuple(reversed(tri))
        faces.append(tuple(n+i for i in tri))
        roof('Graphite',[(obj.location.x+plan[i][0],obj.location.y+plan[i][1],DECK+.016) for i in tri])
    for m,ring in enumerate(cores):
        start = len(verts)
        verts.extend((*xy,h) for xy in ring)
        # Index the deck return from the reversed, clockwise holes.
        base = 2*n+4*m+3
        for i in range(4):
            j = (i+1)%4
            faces.append((base-i,base-j,start+j,start+i))
        faces.append(tuple(range(start,start+4)))
    mesh.clear_geometry()
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    assert all(edge.is_manifold and edge.is_contiguous for edge in bm.edges)
    bm.free()
    return global_frame


def _rooftop(component,frame,walls,h):
    """Dark exposed deck, white coping and two silver sloping wing backs."""
    emit = component('Detail')
    for wall in walls:
        wall.box('Frame',0,wall.w,DECK+.015,DECK+.37,-.192,.013,True)
        wall.box('PearlWhite',0,wall.w,DECK+.37,DECK+.428,-.224,.04,True)

    def slope(transform,a,b,c,d,rise,finish):
        def plane(x,y,z):
            return transform(x,y,DECK+.125+rise*(y-c)/(d-c)+z)
        # Filled wedge. Top skin is ribbed at an estimated standing seam
        # spacing. No floating sheet or decorative section beyond the eave.
        def wedge(x,y,z):
            return transform(x,y,DECK+.016+z*(.082+rise*(y-c)/(d-c)))
        block(emit,'Zinc',wedge,a,b,c,d,0,1)
        block(emit,finish,plane,a,b,c,d,-.027,.039)
        n = round((b-a)/.56)
        for j in range(n+1):
            x = a+.05+j*(b-a-.1)/n
            block(emit,'Zinc',plane,x-.044,x+.044,c,d,.039,.084)
            block(emit,'Frame',plane,x-.022,x+.022,c,d,.084,.127)
        block(emit,'Frame',plane,a,b,d-.09,d+.02,.04,.13)
    for i in (17,33):
        wall = walls[i]
        slope(wall.point,.24,wall.w-.24,5.34,10.095,1.16,'Alu')
    # The light narrow canopy is on the inside of the concave northern
    # recess. Its gradient and width are visual estimates.
    slope(frame,-4.62,4.62,-3.24,-.91,.815,'PearlWhite')
    for sign in (-1,1):
        x = sign*8.61
        for side in (-1,1):
            y = -3.41+side*2
            block(emit,'PearlWhite',frame,x-2.04,x+2.04,y-.036,y+.036,DECK+.019,h-.065)
        for side in (-1,1):
            a = x+side*2
            block(emit,'Frame',frame,a-.038,a+.038,-5.37,-1.45,DECK+.019,h-.065)
        # L-shaped light beige roof patches. The image supports the plan
        # colour and shape only, not an interpretation of their purpose.
        u = x+2.49*sign
        block(emit,'Sand',frame,u-.366,u+.366,-6.298,-1.06,DECK+.017,DECK+.15)
        l,r = sorted((x-2.15*sign,u-.374*sign))
        block(emit,'Sand',frame,l,r,-6.298,-5.58,DECK+.017,DECK+.15)


def _bed_surface(walls):
    """Match ground.conform's plinth and sample the plaza on its own TIN."""
    import json
    from pathlib import Path
    import numpy as np
    terrain = json.loads((Path(__file__).resolve().parents[2]/'packages/gis/generated/terrain.json').read_text())
    field = terrain['grid']
    ox,oy = terrain['origin']
    def grade(x,y):
        u,v = (x-ox)/terrain['step'],(y-oy)/terrain['step']
        i,j = int(u),int(v)
        a,b = u-i,v-j
        return ((1-max(a,b))*field[j][i]+min(a,b)*field[j+1][i+1]
                +max(0,a-b)*field[j][i+1]+max(0,b-a)*field[j+1][i])
    base = max(grade(*w.point(w.w*j/30,0,0)[:2]) for w in walls for j in range(31))
    wall = walls[8]
    xyz,indices = terrain['layers']['Garden_Plaza']
    triangles = np.asarray(xyz)[indices]
    center = wall.point(wall.w*.5,-.8,0)[:2]
    nearby = triangles[(np.min(triangles[:,:,:2],axis=1)<np.add(center,6)).all(axis=1) &
                       (np.max(triangles[:,:,:2],axis=1)>np.subtract(center,6)).all(axis=1)]
    def surface(u,d):
        x,y,_ = wall.point(u,-d,0)
        for a,b,c in nearby:
            m,n = b-a,c-a
            det = m[0]*n[1]-m[1]*n[0]
            if abs(det)<1.e-9:
                continue
            s = ((x-a[0])*n[1]-(y-a[1])*n[0])/det
            t = (m[0]*(y-a[1])-m[1]*(x-a[0]))/det
            if min(s,t,1-s-t)>-1.e-6:
                return a[2]+s*m[2]+t*n[2]-base
        return grade(x,y)-base
    return surface


def _entrance_beds(component,walls):
    """Photo-fitted foliage only. No additions to the municipal tree layer."""
    from mathutils import Vector
    emit = component('Planting')
    wall = walls[8]
    terrain = _bed_surface(walls)
    rng = Random(1952)

    def blossom(center):
        # Five cupped petals in a loose cluster on the face of each azalea.
        colour = rng.choice(('Rose','Rose','Clay','Crimson','Crimson'))
        axis = Vector((rng.uniform(-.5,.5),-1,rng.uniform(.35,1.45))).normalized()
        u = Vector((1,axis.x,0)).normalized()
        v = axis.cross(u)
        size = rng.uniform(.022,.041)
        start = rng.random()*pi
        for j in range(5):
            a = start+j*2*pi/5
            tip = (u*cos(a)+v*sin(a))*size
            petal = axis.cross(tip)*.51
            mid = center+tip*.61+axis*.005
            emit(colour,[wall.point(*p) for p in (center,mid-petal,center+tip+axis*.014,mid+petal)])
        emit('Yellow',[wall.point(*(center+axis*.012+p*.006)) for p in (-u,-v,u,v)])

    def bush(x,d,z,flowering):
        base = terrain(x,d)
        radius = .224 if flowering else .242
        # A darker, irregular inner crown avoids see-through clumps in
        # silhouette. Individual leaves and flowers break up this contour.
        ring = []
        for r,level in ((.67,-.024),(.95,z*.39),(.85,z*.75),(.47,z*.925)):
            for i in range(10):
                a = i*pi/5
                w = r*radius*rng.uniform(.94,1.06)
                ring.append(wall.point(x+w*cos(a),-d+w*sin(a),base+level))
        faces = [(j+i,j+(i+1)%10,j+10+(i+1)%10,j+10+i)
                 for j in (0,10,20) for i in range(10)]
        emit('Leaf0' if flowering else 'Leaf1',ring,faces+[tuple(range(30,40))])
        for j in range(154):
            a = j*2.39996+rng.uniform(-.09,.09)
            b = rng.uniform(-.85,.999)
            r = radius*sqrt(1-b*b)*rng.uniform(.94,1.06)
            pt = Vector((x+r*cos(a),-d+r*sin(a),base+z*(.485+.49*b)))
            tint = rng.choice(('Leaf0','Leaf4','Leaf1') if b<.14 else
                              ('Leaf0','Leaf1','Leaf2','Leaf2','Leaf3'))
            blade = Vector((cos(a),sin(a),rng.uniform(-.13,.86)))*rng.uniform(.033,.063)
            side = Vector((-sin(a),cos(a),.19))*rng.uniform(.023,.042)
            emit(tint,[wall.point(*(pt+v)) for v in (-blade,-side,blade,side)])
            if flowering and b>.08 and sin(a)<.48 and j%2==0:
                blossom(pt+Vector((.032*cos(a),.032*sin(a),.024)))

    for side in (-1,1):
        def mirrored(x):
            return x if side<0 else wall.w-x
        for x in (.544,1.068,1.594,2.112):
            bush(mirrored(x),rng.uniform(.538,.623),rng.uniform(.74,.852),False)
        for x in (.689,1.153,1.619,2.091):
            bush(mirrored(x),rng.uniform(1.013,1.104),rng.uniform(.58,.665),True)


def build(obj,component,h,batches):
    assert obj.name==KEY and abs(h-66.73)<.001
    for name in list(batches):
        if name[0]==KEY:
            del batches[name]
    mesh = obj.data
    order = _corners(mesh)
    outer = [tuple(mesh.vertices[j].co[:2]) for j in order]
    frame = _shell(obj,component,order,outer,h)
    walls = [Wall(a,b,obj.location,component,DECK)
             for a,b in zip(outer,outer[1:]+outer[:1])]
    for i,wall in enumerate(walls):
        wall.base(i in (0,8,16))
        if i in (17,25,33):
            wall.frontage(2 if i==25 else 1)
        elif i in (0,16):
            wall.end(i==0)
        elif i in (1,3,5,8,11,13,15,22,23,24,26,27,28):
            wall.rear(i==8)
    _rooftop(component,frame,walls,h)
    _entrance_beds(component,walls)
    obj['estimated_shrubs'] = 16
    obj['profile'] = 'schur310'
    obj['street_walls'] = 3  # south face, NW end and the rear recess
    obj['observed_sign'] = NAME
    obj['main_roof_estimate_m'] = DECK
    obj['residential_rows'] = ROWS
    obj['roof_approximate'] = True
