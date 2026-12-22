"""B_12292, Gwacheon Urban Hub. See packages/gis/urbanhub-review.json.

The local UV axes follow the 15.25° wing and the long court. The map
perimeter and register height take precedence over marketing dimensions.
All interior dimensions below are visual fits, including the two basement
grades. Only build() and helpers called there require Blender.
"""
from math import sin, cos, radians, pi, hypot

C, S = cos(radians(15.25)), sin(radians(15.25))
ROOF = 30.95
PAVING = .18
B1, B2 = -4.12, -8.40
LEVELS = (.0, 5.8, 10.7, 15.6, 20.5, 25.4, ROOF)
# The one-storey bridge runs east-west between these two openings.
OPENINGS = ((-8.75, 7.45, 8.5, 20.9), (-8.75, 7.45, -16.3, 4.9))
COURT = (-13.35, 11.03, -21.35, 29.36)
LOGGIA = (1.9, 12.9, 15.62, 21.92)
GARAGE = (14.21, 21.15, .19, 3.99)
SCOOP = 153
SCOOP_TOP = 18.55


def _reveal(t):
    return 2.35*sin(pi*t)**2


def xy(u, v):
    return u*C-v*S, u*S+v*C


def uv(x, y):
    return x*C+y*S, -x*S+y*C


def _loop(l, r, b, t):
    return [(l,b),(r,b),(r,t),(l,t)]


# Closed, in original local east/north metres. Match the two lower floor
# meshes precisely when cutting the terrain or measuring the roof projection.
COURTS = [[xy(u,v) for u,v in _loop(*bounds)+[_loop(*bounds)[0]]] for bounds in OPENINGS]


def level_at(x, y):
    """Ground, sunken plaza or main roof in local metres. Also supports arrays."""
    u,v = uv(x,y)
    def inside(bounds):
        l,r,b,t = bounds
        return (l<=u) & (u<=r) & (b<=v) & (v<=t)
    return ROOF + (PAVING-ROOF)*inside(COURT) + (B2-PAVING)*(inside(OPENINGS[0]) | inside(OPENINGS[1]))


def _edges(loop):
    return zip(loop,loop[1:]+loop[:1])


def _triangles(outer,*holes):
    """Constrained Delaunay triangles, preserving the map corner indices."""
    from mathutils import Vector
    from mathutils.geometry import delaunay_2d_cdt
    idx, pts = [],[]
    for ring in (outer,*holes):
        idx.append(list(range(len(pts),len(pts)+len(ring))))
        pts.extend(Vector(p) for p in ring)
    vs,_,tri,source,_,_ = delaunay_2d_cdt(pts,[e for f in idx for e in _edges(f)],[],0,1.e-7,True)
    assert len(vs)==len(pts) and all(len(s)==1 for s in source)
    def inside(x,y,ring):
        return sum(1 for (a,b),(c,d) in _edges(ring)
                   if (b>y)!=(d>y) and x<a+(y-b)*(c-a)/(d-b))%2
    faces = []
    for f in tri:
        a,b,c = (source[i][0] for i in f)
        mid = (pts[a]+pts[b]+pts[c])/3
        if inside(*mid,outer) and not any(inside(*mid,h) for h in holes):
            faces.append((a,b,c))
    assert all(len(t)==3 for t in faces)
    assert len(faces)==len(pts)-2+len(holes)*2, (len(faces),len(pts),len(holes))
    return faces


def _envelope(obj, component, frame):
    """The GIS base, 1F bridge and 6F roof are cut to the same open voids."""
    mesh = obj.data
    out = {p.vertices[0]:p.vertices[1] for p in mesh.polygons
           if len(p.vertices)==4 and abs(p.normal.z)<.01}
    assert len(out)==78
    # Start on the surveyed west wall. No part of the exterior is traced.
    i = min(out,key=lambda j:abs(mesh.vertices[j].co.x+69.863)+abs(mesh.vertices[j].co.y-36.078))
    ids,outer = [],[]
    while i in out:
        x,y,z = mesh.vertices[i].co
        assert abs(z)<.001
        outer.append(uv(x,y))
        ids.append(i)
        i = out.pop(i)
    assert not out and len(outer)==78
    assert hypot(outer[0][0]+58.0,outer[0][1]-53.2)<.5
    court = _loop(*COURT)
    holes = [_loop(*b) for b in OPENINGS]
    points,faces = [],[]
    def ring(poly,z):
        indices = list(range(len(points),len(points)+len(poly)))
        points.extend((*xy(u,v),z) for u,v in poly)
        return indices
    def caps(polys,indices,up=True):
        order = sum(indices,[])
        cells = _triangles(*polys)
        faces.extend(tuple(order[i] for i in (t if up else t[::-1])) for t in cells)
        return cells
    def wall(low,high,inner=False):
        for edge,((i,j),(k,l)) in enumerate(zip(_edges(low),_edges(high))):
            if not inner and ids[edge]==SCOOP:
                # The long south face folds back over a recessed terrace.
                # Keep its bottom and upper outline, and let the independent
                # curtain wall and underside follow the visible curved reveal.
                x0,y0,_ = points[i]
                x1,y1,_ = points[j]
                a = len(points)
                points.extend(((x0,y0,PAVING),(x1,y1,PAVING),
                               (x0,y0,SCOOP_TOP),(x1,y1,SCOOP_TOP)))
                faces.extend(((i,j,a+1,a),(a+2,a+3,l,k)))
                continue
            if inner and edge==3:
                cut = (LOGGIA[0]-COURT[2],LOGGIA[1]-COURT[2],*LOGGIA[2:])
                i,j,k,l = j,i,l,k
            elif not inner and ids[edge]==131:
                cut = GARAGE
            else:
                faces.append((i,k,l,j) if inner else (i,j,l,k))
                continue
            left,right,z0,z1 = cut
            x,y,_ = points[i]
            u,v,_ = points[j]
            length = hypot(u-x,v-y)
            def append(s,z):
                points.append((x+(u-x)*s/length,y+(v-y)*s/length,z))
                return len(points)-1
            # Retain the complete lower and upper map edges. Vertical
            # returns and the soffit belong to the separate detail layer.
            a,b,c,d = [append(s,z) for s,z in ((0,z0),(length,z0),(length,z1),(0,z1))]
            e,f,g,h = [append(s,z) for s,z in ((left,z0),(right,z0),(right,z1),(left,z1))]
            faces.extend([(i,j,b),(i,b,f),(i,f,e),(i,e,a),
                          (d,h,k),(h,g,k),(g,c,k),(c,l,k),(a,e,h,d),(f,b,c,g)])
    def material(layer,mat,polys,cells,z):
        pts = [frame(u,v,z) for poly in polys for u,v in poly]
        component(layer)(mat,pts,cells)

    base,top = ring(outer,0),ring(outer,ROOF)
    ctop,cdeck = ring(court,ROOF),ring(court,PAVING)
    h0,h1 = [ring(h,0) for h in holes],[ring(h,PAVING) for h in holes]
    caps([outer]+holes,[base]+h0,False)
    upper = caps([outer,court],[top,ctop])
    walk = caps([court]+holes,[cdeck]+h1)
    wall(base,top)
    wall(cdeck,ctop,True)
    # The openings continue below grade in the Detail and CourtBase groups.
    # The lip belongs to the separate basement lining so ground.conform
    # samples only the 78 exterior edges when it computes the register base.
    for hole in holes:
        for a,b in _edges(hole):
            component('Detail')('Building',[frame(*a,0),frame(*a,PAVING),
                                              frame(*b,PAVING),frame(*b,0)])
        component('CourtBase')('Plaza',[frame(*p,B2) for p in hole],[(0,1,2),(0,2,3)])
    material('Roof','Roof0',[outer,court],upper,ROOF+.024)
    material('Detail','Paving',[court]+holes,walk,PAVING+.018)
    mesh.clear_geometry()
    mesh.from_pydata(points,[],faces)
    mesh.update()
    return ids,outer


def _wall(frame,a,b):
    length = hypot(b[0]-a[0],b[1]-a[1])
    dx,dy = (b[0]-a[0])/length,(b[1]-a[1])/length
    def wall(x,y,z):
        return frame(a[0]+dx*x-dy*y,a[1]+dy*x+dx*y,z)
    return wall,length


def _miters(poly):
    normals = []
    for (x,y),(a,b) in _edges(poly):
        w = hypot(a-x,b-y)
        normals.append(((b-y)/w,(x-a)/w))
    miters = []
    for i,(u,v) in enumerate(normals):
        x,y = normals[i-1]
        div = max(.4,1+u*x+v*y)
        miters.append(((x+u)/div,(y+v)/div))
    return miters


def _exterior(ids,outer,frame,component):
    """Continuous folded aluminum, five recessed blades and glazing courses."""
    from architecture import block
    from fieldwork import lettering
    skin, trim, glass = component('Facade'), component('Trim'), component('Glazing')
    sign = component('Sign')
    miters = _miters(outer)
    for segment,(a,b) in enumerate(_edges(outer)):
        idx = ids[segment]
        wall,w = _wall(frame,a,b)
        (ax,ay),(bx,by) = miters[segment],miters[(segment+1)%len(outer)]
        # A shared miter at every joint avoids splits on the two curved corners.
        def point(t,depth,z,fold=True):
            if idx==SCOOP and j<4 and z<SCOOP_TOP-.001 and fold:
                depth -= _reveal(t)
            return frame((a[0]+ax*depth)*(1-t)+(b[0]+bx*depth)*t,
                         (a[1]+ay*depth)*(1-t)+(b[1]+by*depth)*t,z)
        def rect(layer,color,l,r,z,h,d):
            n = 12 if idx==SCOOP and r-l>.9 else 1
            for i in range(n):
                u,v = l+i*(r-l)/n,l+(i+1)*(r-l)/n
                layer(color,[point(u,d,z),point(v,d,z),point(v,d,h),point(u,d,h)])
        def band(mat,z0,z1,d0,d1):
            n = 12 if idx==SCOOP else 1
            for i in range(n):
                u,v=i/n,(i+1)/n
                verts = [point(x,d,z) for z in (z0,z1) for x,d in ((u,d1),(v,d1),(v,d0),(u,d0))]
                trim(mat,verts,[(0,3,2,1),(4,5,6,7),(0,1,5,4)])
        def solid(mat,l,r,z0,z1,d0,d1):
            block(trim,mat,wall,l,r,-d1,-d0,z0,z1)
        def text(t,color,x,z,d,width,height):
            lettering(sign,wall,t,color,x,z,d,width,height)

        bays = 12 if idx==SCOOP else max(1,round(w/1.53))
        for j,(lo,hi) in enumerate(zip(LEVELS,LEVELS[1:])):
            # Large reveal between the two horizontal groups on the south face.
            setback = idx in (151,153,155) and j in (1,2,3)
            depth = .29 if setback else (.57 if j==3 else .445)
            if w<.9 and min(hypot(*v) for v in (a,b))<57:
                depth = min(.35,depth)
            clear = hi - (1.95 if j else 1.76)
            if idx==131 and j==0:
                rect(skin,'Graphite',0,GARAGE[0]/w,lo,hi,.017)
                rect(skin,'Graphite',GARAGE[1]/w,1,lo,hi,.017)
            else:
                rect(skin,'Graphite',0,1,lo,hi,.017)
            for k in range(bays):
                l,r = k/bays,(k+1)/bays
                gap = min(.038/w,.065/bays)
                d = .078 if j!=3 else .049
                if idx==131 and j==0 and l*w<GARAGE[1] and r*w>GARAGE[0]:
                    rect(trim,'PearlWhite',l+gap*.45,r-gap*.45,clear+.63,hi-.076,depth-.036)
                    continue
                color = ('Pane3' if j==0 else 'Pane0' if (j+k//4)%3 else 'Pane1')
                if setback:
                    color = 'Smoked'
                rect(skin,color,l+gap,r-gap,lo+.061,clear-.05,d)
                if j==0:
                    rect(glass,'Teal',l+gap,r-gap,clear-1.11,clear-.07,.091)
                else:
                    rect(glass,'Steel',l+gap,r-gap,lo+.87,lo+.918,d+.013)
                    if (idx+11*k+5*j)%19 in (3,8,13):
                        rect(glass,'Blind',l+gap,r-gap,clear-.43,clear-.07,d+.024)
                rect(trim,'PearlWhite',l+gap*.45,r-gap*.45,clear+.63,hi-.076,depth-.036)
                # Metal stiles on the outside of the recessed dark vent.
                rect(trim,'Alu',l,l+gap*1.32,clear+.02,clear+.63,depth+.025)
            band('Alu',clear,clear+.056,.018,depth)
            band('Graphite',clear+.057,clear+.645,.02,depth-.09)
            for k in range(5):
                z = clear+.104+k*.111
                band('Zinc',z,z+.038,depth-.09,depth+.009)
            band('Alu',clear+.627,clear+.68,.037,depth)
            band('Alu',hi-.075,hi,.02,depth+.045)
            if idx in (151,153,155) and j==3:
                band('Steel',clear-.099,clear,.01,.83)
        if idx==SCOOP:
            for i in range(bays):
                a0,a1 = i/bays,(i+1)/bays
                for material,z in (('Paving',PAVING+.024),('Steel',SCOOP_TOP)):
                    trim(material,[point(t,d,z) for t,d in
                                   ((a0,.024),(a1,.024),(a1,-.10-_reveal(a1)),(a0,-.10-_reveal(a0)))])
        # Ground level openings and pilasters. Small curved faces are already
        # discretised in the surveyed footprint, no additional folds needed.
        if w>4 and idx!=SCOOP:
            count = max(1,round(w/6.2))
            for k in range(count):
                x = (k+.5)*w/count
                if idx!=131 or x<GARAGE[0] or x>GARAGE[1]:
                    solid('Alu',x-.116,x+.116,.005,4.04,.085,.36)
            solid('Stone',0,w,.01,.185,.025,.194)

        # The original publication and current project photographs show
        # these corner shops. Short edges vary by a few cm in the GIS export.
        if idx==149:
            text('과천 URBAN HUB','Graphite',w-10.28,ROOF-.739,.701,18.5,1.42)
            text('the JUM','PearlWhite',w-3.9,3.35,.43,3.8,.50)
        if idx==110:
            text('법률사무소','Frame',3.26,3.21,.411,2.81,.31)
            text('청관재','Frame',3.26,2.73,.411,2.66,.47)
        if idx==68:
            # C107/108 at the south end of the east frontage. Do not
            # repeat the neighbouring sign on the other wing.
            solid('Frame',1.5,9.88,2.98,3.86,.12,.59)
            solid('Aqua',1.5,9.88,2.96,3.055,.59,.637)
            solid('Navy',1.5,9.88,3.79,3.88,.59,.637)
            text('GS','Blue',5.22,3.435,.698,1.15,.614)
            text('25','Aqua',6.36,3.435,.698,1.035,.602)
            for x in (4.4,5.65,6.9):
                solid('Alu',x,x+.051,.17,2.98,.08,.33)
            solid('Alu',4.4,6.94,2.37,2.45,.13,.34)
        if idx==131:
            # Ramp mouth at the western break in the 1F commercial plan.
            c = .5*(GARAGE[0]+GARAGE[1])
            solid('Obsidian',c-3.49,c+3.49,.18,4.,-5.04,-5.)
            solid('Road',c-3.49,c+3.49,.165,.207,-5.,.06)
            solid('Graphite',c-3.49,c+3.49,3.92,3.99,-5.,.39)
            for k in (-1,1):
                x = c+3.39*k
                solid('Concrete',x-.14,x+.14,.02,3.97,-5.,.518)
                for n in range(7):
                    z = .4+.19*n
                    solid('Yellow' if n%2 else 'Graphite',x-.133,x+.133,z,z+.189,.52,.553)
            solid('Steel',c-3.65,c+3.65,3.21,3.91,.12,.608)
            solid('Blue',c-3.11,c-2.49,3.25,3.87,.61,.664)
            text('P','Frame',c-2.80,3.56,.73,.39,.44)
            for j in (-1,0,1):
                solid('Stripe',c+2.84*j-.052,c+2.84*j+.052,.208,.227,-4.9,.08)
        if idx in (130,85,137,51,68):
            for x in (1.24,w-1.24):
                _column(trim,wall,x,-.59,.015,4.023,.282)


def _column(out,frame,u,v,lo,hi,r):
    verts = [frame(u+r*cos(i*pi/12),v+r*sin(i*pi/12),z)
             for z in (lo,hi) for i in range(24)]
    out('Frame',verts,[(i,(i+1)%24,(i+1)%24+24,i+24) for i in range(24)])


def _inner_fronts(frame, component):
    """Blue structural glazing, operable vents and the two-storey pocket."""
    from architecture import block
    from fieldwork import lettering
    out = component('Detail')
    for side,(a,b) in enumerate(_edges(_loop(*COURT))):
        wall,w = _wall(frame,b,a)
        n = max(1,round(w/1.42))
        def box(mat,l,r,z,t,near,far):
            block(out,mat,wall,l,r,-far,-near,z,t)
        def pane(mat,l,r,z,t,d):
            if l<r and z<t:
                out(mat,[wall(x,-d,y) for x,y in ((l,z),(r,z),(r,t),(l,t))])
        def glass(l,r,z,t,tint,j):
            panes = max(1,round((r-l)/1.42))
            for i in range(panes):
                left,right = l+(r-l)*i/panes,l+(r-l)*(i+1)/panes
                pane(tint,left+.023,right-.023,z+.026,t-.021,.069)
                if (i+3*j+side)%7==1 and j>0:
                    box('Graphite',left+.06,right-.063,z+.47,z+.97,.071,.136)
                    for k in range(4):
                        pane('Zinc',left+.09,right-.09,z+.53+k*.092,z+.551+k*.092,.153)
            pane('Graphite',l,r,z+.99,z+1.033,.079)
            pane('Graphite',l,r,t-.53,t-.48,.079)
        z0 = PAVING+.017
        for j,t in enumerate(LEVELS[1:]):
            tone = 'Teal' if j<2 else 'Pane0' if j<4 else 'Pane1'
            if side==3 and j in (3,4):
                l,r = LOGGIA[0]-COURT[2],LOGGIA[1]-COURT[2]
                runs = [(0,l),(r,w)]
                if j==4:
                    pane('Pane1',l,r,LOGGIA[3],t,.061)
            else:
                runs = [(0,w)]
            for left,right in runs:
                pane('Steel',left,right,z0,t,.043)
                glass(left,right,z0,t,tone,j)
            z0 = t
        if side==3:
            l,r,z,t = LOGGIA
            l -= COURT[2]
            r -= COURT[2]
            for x in (l,r-.13):
                box('Zinc',x,x+.13,z,t,-4.13,.11)
            box('Graphite',l+.13,r-.13,t-.11,t,-4.13,.11)
            box('Walk',l+.13,r-.13,z,z+.18,-4.13,.11)
            box('Smoked',l,r,z,t,-4.17,-4.13)
            x = l+.57*(r-l)
            box('Frame',x,x+.35,z,t,-1.39,-.98)
            box('Earth',x,r-.13,z+1.55,z+2.32,-4.12,-.96)
            for k in range(4):
                box('Bark',x,r-.13,z+1.64+k*.168,z+1.69+k*.168,-.96,-.92)
            for xx in (x+.05,x+1.43,x+2.82,r-.22):
                box('Alu',xx,xx+.061,z+2.32,z+3.35,-1.18,-1.09)
            box('Frame',x,r-.13,z+3.35,z+3.403,-1.18,-1.08)
            for i in range(6):
                for k in range(3):
                    x = l+1.+i*1.75
                    y = -3.28+k*1.26
                    box('Light',x-.081,x+.081,t-.138,t-.11,y,y+.173)
        if side in (1,3):
            mid = 6.70-COURT[2] if side==3 else COURT[3]-6.70
            box('Graphite',mid-2.05,mid+2.05,.2,3.56,.094,.18)
            for j in range(4):
                x = mid-1.98+.99*j
                pane('Smoked',x+.031,x+.949,.24,3.48,.203)
                box('Alu',x-.03,x+.03,.2,3.5,.2,.298)
            box('Alu',mid-2.13,mid+2.13,3.54,3.73,.055,1.13)
        if side==0:
            mid = .5*w
            box('Obsidian',mid-1.51,mid+1.51,.21,3.27,.08,.22)
            pane('Shade',mid-1.43,mid+1.43,.23,3.04,.24)
            box('Steel',mid-1.72,mid+1.72,3.23,3.53,.07,1.23)
    # The sign at the bridge shows the way into A and the cycle shelter.
    post,_ = _wall(frame,(6.35,5.75),(6.35,6.75))
    block(out,'Graphite',post,-.061,.061,-.061,.061,PAVING,3.53)
    for label,x,z,width in (('ENTRANCE A',-.88,3.21,1.64),('자전거보관소',.83,2.88,1.52)):
        block(out,'Obsidian',post,x-width/2,x+width/2,-.07,.07,z-.135,z+.135)
        lettering(component('Sign'),post,label,'Frame',x,z,.093,width-.12,.142)


def _rail(out,frame,a,b,z):
    from architecture import block
    wall,w = _wall(frame,a,b)
    n = max(1,round(w/1.33))
    for j in range(n+1):
        x = j*w/n
        block(out,'Steel',wall,x-.025,x+.025,-.029,.029,z,z+1.11)
        if j!=n:
            block(out,'Wave',wall,x+.042,x+w/n-.042,-.015,.015,z+.088,z+1.03)
    block(out,'Alu',wall,-.019,w+.019,-.041,.041,z+1.09,z+1.14)


def _planter(out, frame, u,v,r,base):
    """Tree in a circular planter and concentric paving rings."""
    def arc(rad,i,z):
        a = i*pi/24
        return frame(u+rad*cos(a),v+rad*sin(a),base+z)
    for j in range(48):
        for mat,inside,outer,z in (('Zinc',r+1.25,r+1.62,.024),
                                   ('Walk',r,r+1.25,.023), ('Bark',r-.21,r,.445)):
            out(mat,[arc(q,t,z) for q,t in ((inside,j),(outer,j),(outer,j+1),(inside,j+1))])
        out('Earth',[frame(u,v,base+.424),arc(r-.21,j,.424),arc(r-.21,j+1,.424)])
        out('Earth',[arc(r,j,0),arc(r,j+1,0),arc(r,j+1,.445),arc(r,j,.445)])
    _tree(out,frame,u,v,base+.421,1.26)


def _tree(out, frame, u,v,z,scale):
    def limb(a,b,r):
        pts = [frame(u+scale*(x+radius*cos(2*pi*i/7)),v+scale*(y+radius*sin(2*pi*i/7)),z+scale*h)
               for (x,y,h),radius in ((a,r),(b,r*.56)) for i in range(7)]
        out('Bark',pts,[(i,(i+1)%7,(i+1)%7+7,i+7) for i in range(7)])
    limb((0,0,0),(0,0,3.42),.158)
    for i in range(9):
        inc = i*2.40
        dx,dy = cos(inc),sin(inc)
        limb((0,0,1.4+i*.18),(1.33*dx,1.33*dy,2.53+i*.18),.086)
        for j in range(4):
            x = u+scale*dx*(.36+j*.39)
            y = v+scale*dy*(.36+j*.39)
            h = z+scale*(2.8+i*.168+.29*sin(i+j*2.54))
            vertices = [frame(x,y,h-scale*.69),frame(x,y,h+scale*.83)]
            for k in range(10):
                a = inc+k*pi/5
                radius = scale*(.72+.12*sin(k*3.85+i+j))
                vertices.append(frame(x+radius*cos(a),y+radius*sin(a),h+.22*(-1)**k))
            faces = [(1,k+2,(k+1)%10+2) for k in range(10)]
            faces += [(0,(k+1)%10+2,k+2) for k in range(10)]
            out('Leaf'+str((i*3+j)%5),vertices,faces)


def _sunken(frame,component):
    from architecture import block
    out = component('Detail')
    def box(mat,l,r,b,t,lo,hi):
        block(out,mat,frame,l,r,b,t,lo,hi)
    # Each level has its own lining. Place the posts and glass along the
    # stepped opening, leaving the gap at the top of the south stair.
    for i,(left,right,south,north) in enumerate(OPENINGS):
        poly = _loop(left,right,south,north)
        for j,(a,b) in enumerate(_edges(poly)):
            wall,w = _wall(frame,b,a)
            for low,high in ((B2,B1),(B1,0.)):
                block(out,'PearlWhite',wall,0,w,-.155,.055,high-.97,high)
                block(out,'Concrete',wall,0,w,-.083,.041,low,low+.31)
                for k in range(round(w/1.58)):
                    pitch = w/round(w/1.58)
                    x = k*pitch
                    block(out,'Shade',wall,x,x+pitch,-.038,.026,low+.31,high-.97)
                    block(out,'Pane3',wall,x+.046,x+pitch-.046,-.05,-.039,low+.42,high-1.08)
                if low==B1:
                    block(out,'Walk',wall,0,w,-.67,.07,low-.17,low)
            if i==1 and j==2:
                _rail(out,frame,(left,north),(2.23,north),PAVING+.02)
            elif i==1 and j==0:
                _rail(out,frame,(-5.57,south),(right,south),PAVING+.02)
            else:
                _rail(out,frame,a,b,PAVING+.02)
        for x in (left+.46,right-.46):
            for y in (south+.46,north-.46):
                _column(out,frame,x,y,B2,-.93,.286)
        for x in (left-.73,right+.73):
            box('Graphite',x-.078,x+.078,south,north,PAVING+.018,PAVING+.031)
    # Discrete voids flank the 1F bridge. The three circular planted areas
    # are visible both in the plan and the architect's vertical photograph.
    for x,y,r in ((2.7,14.87,2.81),(2.42,-9.81,2.78),(-4.52,1.19,2.72)):
        _planter(out,frame,x,y,r,B2)

    # Two stacked return flights, with steel diagonal stringers and landings.
    for story in range(2):
        base = B2+story*(PAVING-B2)/2
        rise = (PAVING-B2)/4
        for k in range(2):
            y0 = -.21 if k else 3.55
            y1 = 3.55 if k else -.21
            x0 = 2.33 if k==0 else 4.21
            x1 = x0+1.78
            for i in range(13):
                start = y0+i*(y1-y0)/13
                end = y0+(i+1)*(y1-y0)/13
                level = base+k*rise+(i+1)*rise/13
                box('Walk',x0,x1,min(start,end),max(start,end),level-.168,level)
            def slope(x,y,z):
                return frame(x,y,base+k*rise+(y-y0)*rise/(y1-y0)+z)
            for x in (x0,x1-.069):
                block(out,'Steel',slope,x,x+.069,-.21,3.55,-.23,-.036)
                block(out,'Alu',slope,x,x+.069,-.21,3.55,1.04,1.1)
                for n in range(5):
                    y = -.19+.912*n
                    block(out,'Steel',slope,x,x+.045,y,y+.056,.0,1.068)
        for y,z in ((-1.75,base+rise),(3.55,base+rise*2)):
            box('Concrete',2.31,6.,y,y+1.54,z-.175,z)
            _rail(out,frame,(6.,y),(6.,y+1.54),z)

    # Glass lift enclosure immediately next to the south-west planter.
    for a,b in _edges(_loop(-8.62,-5.6,-16.27,-13.11)):
        wall,w = _wall(frame,a,b)
        for z,t in ((B2,B1),(B1,PAVING),(PAVING,3.3)):
            block(out,'Wave',wall,.03,w-.03,-.032,.023,z+.025,t-.025)
            block(out,'Alu',wall,0,w,-.075,.08,t-.075,t+.045)
            for dx in (0,w/2):
                block(out,'Alu',wall,dx,dx+.09,-.061,.041,z+.02,t-.063)
    box('Walk',-8.65,-5.59,-16.31,-13.10,3.33,3.43)


def _roof_walk(frame,component):
    """Creative Loop around the open court. Leave RoofStudy equipment clear."""
    from architecture import block
    out = component('Detail')
    def box(mat,l,r,b,t,z,h):
        block(out,mat,frame,l,r,b,t,ROOF+z,ROOF+h)
    # The offset and paving module are estimates from the architect's
    # aerial view. The opaque bed and rail parts sit outside the void.
    for a,b in _edges(_loop(-13.47,11.15,-21.47,29.48)):
        _rail(out,frame,a,b,ROOF+.077)
    for side in (-1,1):
        x = -17.51 if side==-1 else 11.25
        for i in range(39):
            y = -21.63+i*1.32
            box('Plaza',x,x+3.97,y,y+1.295,.028,.065)
        for y in (-16.8,-8.94,2.17,15.7,23.65):
            a = x+.18 if side==-1 else x+2.31
            box('Earth',a,a+1.32,y,y+3.77,.065,.52)
            box('Lawn',a+.09,a+1.23,y+.09,y+3.68,.523,.612)
            for v in (y+.96,y+2.8):
                _tree(out,frame,a+.66,v,ROOF+.599,.39)
    for y in (-25.53,29.95):
        for i in range(19):
            x = -13.41+1.28*i
            box('Plaza',x,x+1.257,y,y+3.76,.026,.069)


def _garage(frame,component):
    """B1 perimeter stall banks and entry turn from the published B1 plan.

    Only the diagrammed perimeter rows are included. This is not a complete
    underground route. The section remains under grade in the city view.
    """
    from architecture import block
    out = component('Detail')
    def section(a,b,num):
        road,w = _wall(frame,a,b)
        block(out,'Road',road,0,w,0,8.51,B1-.14,B1)
        pitch = w/num
        for i in range(num+1):
            x = i*pitch
            block(out,'Dash',road,x-.043,x+.043,.19,5.01,B1+.001,B1+.013)
            if i<num:
                for off in (.23,.62):
                    s = x+off*pitch
                    block(out,'Graphite',road,s,s+.43,.73,.944,B1+.009,B1+.146)
                    block(out,'Yellow',road,s+.08,s+.34,.747,.928,B1+.146,B1+.153)
            if i%3==0:
                block(out,'Concrete',road,x-.226,x+.226,5.01,5.5,B1,-.07)
                block(out,'Yellow',road,x-.24,x+.24,4.99,5.52,B1+1.1,B1+1.57)
    section((37.5,51.3),(-47.5,51.3),33)
    section((-53.,44.7),(-47.,-11.2),22)
    section((-35.,-58.7),(36.1,-58.7),28)
    section((38.4,-48.7),(38.4,42.4),35)
    # Two visible rolling lanes and the bend behind the west-facing P sign.
    def ramp(x,y,z):
        a = radians(180.+y*90.)
        return frame(-31.36+x*cos(a),-28.25+x*sin(a),B1*y+z)
    for i in range(24):
        for x0,x1,mat,z in ((5.,11.8,'Road',.0),(5.04,5.14,'Dash',.013),
                             (8.36,8.46,'Stripe',.013),(11.65,11.75,'Dash',.013)):
            a,b=i/24,(i+1)/24
            out(mat,[ramp(x0,a,z),ramp(x1,a,z),ramp(x1,b,z),ramp(x0,b,z)],[(0,1,2),(0,2,3)])


def build(obj, component, h, batches):
    """Run after the normal seeded pass, before draping the terrain."""
    assert obj.name=='B_12292' and abs(h-ROOF)<.001
    key = obj.name
    for k in list(batches):
        if k[0]==key and k[1] in {'Roof','Aerial','Entry','Equipment','Trim','Glazing','Facade'}:
            del batches[k]
    def frame(u,v,z):
        x,y = xy(u,v)
        return obj.location.x+x,obj.location.y+y,z
    ids,outer = _envelope(obj,component,frame)
    _exterior(ids,outer,frame,component)
    _inner_fronts(frame,component)
    _sunken(frame,component)
    _roof_walk(frame,component)
    _garage(frame,component)
    obj['profile'] = 'urbanhub'
    obj['design_reference'] = 'https://heerim.com/en/project/project_view.php?idx=1022'
    obj['published_plans'] = 'https://remnant486.tistory.com/5624'
    obj['court_floor_estimate_m'] = B2
    obj['first_basement_estimate_m'] = B1
    obj['court_opening_count'] = 2
