"""Render geometry for the Galhyeon and Jebiul stream cross sections.

Alignment and bank surfaces come from the caller. Stone sizes, individual
planting and the spacing of dark guardrails are visual fits to Gwacheon
City's construction and site photographs (190458, 191321, 1933, 2581). All geometry
uses city metres, runs through the normal material/UV pass and shares one
Riverside batch per material. No Blender state or city RNG is changed here.
"""
from bisect import bisect_right
from math import ceil, cos, dist, hypot, isfinite, pi, sin, sqrt
from random import Random


BUDGET = 280_000
HEIGHT = 1.10


def _lerp(a,b,t):
    return tuple(x+(y-x)*t for x,y in zip(a,b))


def _unit(a,b):
    x,y = b[0]-a[0],b[1]-a[1]
    length = hypot(x,y)
    if length<1.e-8:
        return 0.,0.
    return x/length,y/length


class Strip:
    """Coordinates are metres down the strip and a fraction across the slope."""

    def __init__(self,record):
        self.key = record['key']
        left,right = record['left'],record['right']
        if len(left)!=len(right):
            raise ValueError('Each bank station requires matching left and right coordinates')
        self.stations = []
        self.s = []
        self.length = 0.
        for a,b in zip(left,right):
            if len(a)!=3 or len(b)!=3 or not all(isfinite(x) for x in (*a,*b)):
                raise ValueError('Bank points must be finite XYZ triples')
            center = _lerp(a,b,.5)
            if self.stations:
                prev = self.stations[-1][2]
                if hypot(center[0]-prev[0],center[1]-prev[1]) < .005:
                    continue
                self.length += dist(center,prev)
            self.s.append(self.length)
            self.stations.append((a,b,center))
        if not self.length:
            return
        # Orient all strips the same way for outward face winding. A bank's
        # lower edge can be on either side, independent of the sampling order.
        turns = []
        for (a,b,p),(_,_,q) in zip(self.stations,self.stations[1:]):
            turns.append((q[0]-p[0])*(b[1]-a[1])-(q[1]-p[1])*(b[0]-a[0]))
        if sum(turns)<0:
            self.stations = [(b,a,c) for a,b,c in self.stations]
        widths = [dist(a,b) for a,b,_ in self.stations]
        self.width = sum(widths)/len(widths)
        self.min_width = []
        for i,((a,b,_),(c,d,_)) in enumerate(zip(self.stations,self.stations[1:])):
            # Do not spawn scenery on a folded section or pinched end.
            def turn(u,v,w):
                return (v[0]-u[0])*(w[1]-u[1])-(v[1]-u[1])*(w[0]-u[0])
            area = min(turn(a,c,b),turn(c,d,a),turn(d,b,c),turn(b,a,d))
            self.min_width.append(min(widths[i:i+2]) if area>.0001 else 0.)
        self.rng = Random(f"{self.key}/{record['kind']}/{self.stations[0][2]}/{self.stations[-1][2]}")

    def index(self,s):
        return max(0,min(len(self.s)-2,bisect_right(self.s,s)-1))

    def width_at(self,start,stop):
        if start<0 or stop>self.length+.00001:
            return 0.
        return min(self.min_width[self.index(start):self.index(stop-1.e-6)+1],default=0.)

    def point(self,s,q=.5,z=0.):
        i = self.index(s)
        t = (s-self.s[i])/(self.s[i+1]-self.s[i])
        a,b,_ = self.stations[i]
        c,d,_ = self.stations[i+1]
        x,y,h = ((1-t)*((1-q)*a[k]+q*b[k])+t*((1-q)*c[k]+q*d[k]) for k in range(3))
        return x,y,h+z

    def bend(self,s):
        reach = min(4.,s,self.length-s)
        if reach<.1:
            return 0.
        p = self.point(s)
        a,b = _unit(self.point(s-reach),p)
        c,d = _unit(p,self.point(s+reach))
        return min(1.,abs(a*d-b*c)*4.)


class Mesh:
    def __init__(self,add):
        self.add = add
        self.triangles = 0
        self.counts = dict(posts=0,rocks=0,blocks=0,tufts=0)

    def emit(self,mat,points,faces):
        self.triangles += sum(len(f)-2 for f in faces)
        self.add('Riverside',mat,points,faces)


def _sides(n,offset=0):
    return [(offset+i,offset+(i+1)%n,offset+(i+1)%n+n,offset+i+n) for i in range(n)]


def _rail_path(bank,tolerance):
    """Keep posts on the source line; simplify only the continuous rails."""
    centers = [p for _,_,p in bank.stations]
    keep = {0,len(centers)-1}
    stack = [(0,len(centers)-1)]
    while stack:
        a,b = stack.pop()
        if b-a==1:
            continue
        end = bank.s[b]-bank.s[a]
        error,index = max((dist(centers[j],_lerp(centers[a],centers[b],
                          (bank.s[j]-bank.s[a])/end)),j) for j in range(a+1,b))
        if end>18. or error>tolerance:
            if end>18. and error<=tolerance:
                index = (a+b)//2
            keep.add(index)
            stack.extend(((a,index),(index,b)))
    return [centers[i] for i in sorted(keep)]


def _rail(bank,mesh):
    path = _rail_path(bank,.018)
    normals = []
    for i in range(len(path)):
        dx,dy = _unit(path[max(0,i-1)],path[min(len(path)-1,i+1)])
        if dx==dy==0.:
            dx,dy = _unit(path[i-1],path[i])
        normals.append((-dy,dx))
    # In the closer municipal views, all three flat rails pass through the
    # posts. The top bar leaves a short stem below the square cap.
    for h in (.289,.608,.932):
        r = .026
        profile = [(-r,h-.101),(r,h-.101),(r,h),(-r,h)]
        n = len(profile)
        verts = [(x+u*a,y+u*b,z+t) for (x,y,z),(a,b) in zip(path,normals) for u,t in profile]
        faces = [tuple(reversed(range(n))),tuple(range(len(verts)-n,len(verts)))]
        for i in range(len(path)-1):
            faces.extend(_sides(n,n*i))
        mesh.emit('Earth',verts,faces)
    segments = max(1,ceil(bank.length/2.10))
    for i in range(segments+1):
        s = i*bank.length/segments
        x,y,z = bank.point(s)
        a,b = _unit(bank.point(max(0.,s-.12)),bank.point(min(bank.length,s+.12)))
        if a==b==0.:
            j = bank.index(s)
            a,b = _unit(bank.stations[j][2],bank.stations[j+1][2])
        for mat,bottom,top,low,high in (('Earth',.055,.055,-.08,1.068),
                                         ('Obsidian',.089,.079,-.072,.038),
                                         ('Obsidian',.075,.068,1.058,HEIGHT)):
            verts = [(x+a*u-b*v,y+b*u+a*v,z+t) for t,r in ((low,bottom),(high,top))
                     for u,v in ((-r,-r),(r,-r),(r,r),(-r,r))]
            faces = _sides(4)+[(4,5,6,7)]
            if low>0:
                faces.append((3,2,1,0))
            mesh.emit(mat,verts,faces)
        # Slim dark central reveal on each exposed face of the upright.
        for side in (-1,1):
            v = side*.056
            verts = [(x+a*u-b*v,y+b*u+a*v,z+t) for u,t in
                     ((-.005,.038),(.005,.038),(.005,1.06),(-.005,1.06))]
            mesh.emit('Obsidian',verts,[(0,1,2,3) if side<0 else (3,2,1,0)])
        mesh.counts['posts'] += 1


def _paving(banks,mesh,allowance):
    """Staggered cell blocks with irregular joints and occasional recesses."""
    area = sum(b.length*b.width for b in banks)
    if not area or allowance<20:
        return
    pitch = max(.49,sqrt(10.9*area/allowance))
    while True:
        grid = [(b,max(1,round(b.width/pitch)),max(1,round(b.length/(pitch*1.12))))
                for b in banks if b.width>.15 and b.length>.24]
        count = sum(rows*cols+rows//2 for _,rows,cols in grid)
        if count*10<=.93*allowance:
            break
        if all(rows==cols==1 for _,rows,cols in grid):
            return
        pitch *= 1.035
    sockets = (allowance-10*count)//16
    for bank,rows,cols in grid:
        rng = bank.rng
        for row in range(rows):
            step = bank.length/cols
            cuts = [0.] + [(i+.5*(row%2))*step for i in range(1-row%2,cols)] + [bank.length]
            for a,b in zip(cuts,cuts[1:]):
                width = bank.width_at(a,b)
                if width<.13*rows or b-a<.13:
                    continue
                q = (row+.5)/rows
                s = .5*(a+b)
                half = (b-a)*.5-rng.uniform(.012,.025)
                radius = .5/rows-rng.uniform(.012,.025)/width
                height = rng.uniform(.058,.109)
                def ring(scale,z):
                    return [bank.point(s+u*half*scale,q+v*radius*scale,z)
                            for u,v in ((-1,-1),(1,-1),(1,1),(-1,1))]
                verts = ring(1.,-.072)+ring(.976,height)
                faces = _sides(4)
                if sockets and rng.random()<.16:
                    # Recessed, dark centre cells among the lighter concrete.
                    verts += ring(.39,height)+ring(.305,.004)
                    faces += _sides(4,4)+_sides(4,8)
                    mesh.emit('Earth',verts[12:],[(0,1,2,3)])
                    sockets -= 1
                else:
                    faces.append((4,5,6,7))
                # Most units on the Galhyeon revetment have a common pale
                # finish. Keep replacement/eroded blocks occasional.
                mat = 'Curb' if rng.random()<.89 else 'Concrete'
                mesh.emit(mat,verts,faces)
                mesh.counts['blocks'] += 1


def _patches(banks,pitch):
    """Rank whole clumps, giving bends and bank ends more weight than straights."""
    patches = []
    for bank in banks:
        rng = bank.rng
        phase = rng.random()*2*pi
        n = max(1,round(bank.length/pitch))
        step = bank.length/n
        for i in range(n):
            s = (i+rng.uniform(.425,.575))*step
            size = .91*min(s,bank.length-s,step*.5)
            width = bank.width_at(s-size,s+size)
            if width<.15 or size<.12:
                continue
            weight = (.8+.38*sin(s*.24+phase)+.29*sin(s*.79-phase)
                      +bank.bend(s)+.58*(min(s,bank.length-s)<2.))
            priority = rng.random()*weight
            if priority>.12:
                patches.append((priority,bank,s,width,size))
    patches.sort(key=lambda x:-x[0])
    return patches


def _rock(bank,mesh,s,q,rx,ry):
    """Fractured stone with a buried toe, a random shoulder and a slanted crown."""
    rng = bank.rng
    # Spread the detail budget across the full waterline. Reserve a third
    # ring of facets for the larger boulders, with flatter flakes between.
    big = rx>.34 and rng.random()<.24
    n = rng.choice((5,6,7)) if big else rng.choice((4,4,5,5,6))
    # A slightly squared outline, with its long axis skewed along the bank.
    # Keep the shape within the supplied local span, even on a steep slope.
    phase = rng.random()*2*pi
    skew = rng.uniform(-.32,.32)
    flake = not big and rng.random()<.39
    height = rx*(rng.uniform(.32,.64) if flake else rng.uniform(.61,1.23))
    cap = rng.uniform(.68,.83) if flake else rng.uniform(.39,.76)
    tilt = rng.uniform(-.34,.34)
    offset = rng.uniform(-.099,.099)
    base,shoulder,top = [],[],[]
    for i in range(n):
        a = phase+2*pi*(i+rng.uniform(-.17,.17))/n
        radial = rng.uniform(.74,1.)
        x,y = cos(a),sin(a)
        u = radial*(x+skew*y)/1.06
        v = radial*y
        base.append(bank.point(s+rx*u*.9,q+ry*v*.9,-rng.uniform(.059,.095)))
        shoulder.append(bank.point(s+rx*u,q+ry*v,height*rng.uniform(.32,.67)))
        f = cap*rng.uniform(.84,1.08)
        top.append(bank.point(s+rx*(u*f+offset),q+ry*v*f,
                              height*(.875+tilt*u+rng.uniform(-.105,.096))))
    # Large stones have a separate rough belt. Small fragments are one bevel.
    verts = base+shoulder+top if big else base+top
    faces = _sides(n)
    if big:
        faces.extend(_sides(n,n))
    start = len(verts)-n
    if big:
        verts.append(bank.point(s+rx*offset,q,height))
        faces.extend((start+i,start+(i+1)%n,len(verts)-1) for i in range(n))
    else:
        faces.append(tuple(range(start,start+n)))
    material = 'Riprap' if rng.random()<.78 else rng.choice(('Stone','Curb'))
    mesh.emit(material,verts,faces)
    mesh.counts['rocks'] += 1


def _riprap(banks,mesh,allowance):
    limit = mesh.triangles+allowance
    upper = []
    for _,bank,s,width,size in _patches(banks,2.74):
        rng = bank.rng
        # Mostly at the low waterline, occasionally a second tier of stones.
        low = bank.point(s,0)[2]<=bank.point(s,1)[2]
        if rng.random()<.24:
            low = not low
        steep = bank.key=='jebiul'
        count = 3 if steep else 4
        pitch = 2*size/count
        for i in range(count):
            if mesh.triangles+35>limit:
                return
            radius = min(pitch*rng.uniform(.55,.75),width*.43)
            lateral = min(width*.43,radius*rng.uniform(.83,1.52))/width
            u = s-size+pitch*(i+.5)
            u += pitch*rng.uniform(-.085,.085)
            radius = min(radius,size-abs(u-s))
            q = min(1.-lateral,lateral+rng.uniform(.01,.07 if steep else .15))
            _rock(bank,mesh,u,q if low else 1-q,radius,lateral)
            if rng.random() < (.98 if steep else .83) and width>.6:
                r = min(radius*rng.uniform(.68 if steep else .48,.93),width*.225)
                t = min(.31,r*rng.uniform(.78,1.31)/width)
                v = min(1.-t,q+lateral+t*.85)
                upper.append((bank,u+.06*radius,v if low else 1.-v,r,t))
                if steep and v+t<.77:
                    r = radius*rng.uniform(.51,.88)
                    t = min(r/width,1.-v-t)
                    v = min(1.-t,.89)
                    upper.append((bank,u-.1*radius,v if low else 1.-v,r,t))
    # Make the second and third courses denser at bends only after reaching
    # the other banks. Do not exhaust the budget halfway down the stream.
    for bank,u,v,r,t in upper:
        if mesh.triangles+35>limit:
            break
        _rock(bank,mesh,u,v,r,t)


def _grass(banks,mesh,allowance):
    limit = mesh.triangles+allowance
    for _,bank,s,width,size in _patches(banks,1.36):
        rng = bank.rng
        high = bank.point(s,0)[2]>=bank.point(s,1)[2]
        q = rng.uniform(.09,.41) if rng.random()<.72 else rng.uniform(.44,.91)
        if not high:
            q = 1-q
        size = min(size,.46)
        height = rng.uniform(.105,.30)
        phase = rng.uniform(0,2*pi)
        for j in range(rng.randint(2,5)):
            if mesh.triangles+13>limit:
                return
            u = s+size*rng.uniform(-.57,.57)
            margin = min(.16,width*.21,size*.38)
            v = max(margin/width,min(1-margin/width,q+rng.uniform(-.13,.13)/width))
            verts,faces = [],[]
            # Folded blades share a root cluster but lean in different directions.
            for i in range(rng.randint(6,9)):
                a = phase+i*2.399963+j
                dx,dy = cos(a),sin(a)
                reach = margin*rng.uniform(.27,.82)
                radius = min(.034,margin*rng.uniform(.09,.216))
                h = height*rng.uniform(.56,1.21)
                start = len(verts)
                # Two arching blades give the silhouette depth, with smaller
                # single facets around them for the undergrowth.
                rings = [(.024,-.067,radius)]
                if i<2:
                    rings.append((.37,h*.59,radius*.72))
                for t,z,r in rings:
                    for side in (-r,r):
                        verts.append(bank.point(u+dx*reach*t-dy*side,
                                               v+(dy*reach*t+dx*side)/width,z))
                verts.append(bank.point(u+dx*reach,v+dy*reach/width,h))
                if i<2:
                    faces.extend(((start,start+1,start+3,start+2),(start+2,start+3,start+4)))
                else:
                    faces.append((start,start+1,start+2))
            mesh.emit(rng.choice(('Leaf0','Leaf1','Leaf1','Leaf2','Leaf3','Lawn')),verts,faces)
            mesh.counts['tufts'] += 1


def build(strips,add):
    """Add bank details in city space and return counts for export checks."""
    groups = {'rail':[], 'riprap':[], 'blocks':[], 'grass':[]}
    for record in strips:
        bank = Strip(record)
        if bank.length>=.1:
            groups[record['kind']].append(bank)
    mesh = Mesh(add)
    # Never leave gaps in a rail because of a detail budget. Scale the block
    # pitch and sample whole clusters, across both streams together.
    for bank in groups['rail']:
        _rail(bank,mesh)
    remaining = max(0,BUDGET-mesh.triangles)
    blocks = sum(b.width*b.length for b in groups['blocks'])*19
    grass = sum(b.length for b in groups['grass'])*13
    rock = sum(b.length for b in groups['riprap'])*47
    total = max(1,blocks+grass+rock)
    _paving(groups['blocks'],mesh,int(remaining*blocks/total))
    _grass(groups['grass'],mesh,int(remaining*grass/total))
    _riprap(groups['riprap'],mesh,BUDGET-mesh.triangles)
    return dict(mesh.counts,triangles=mesh.triangles)


def fit_uv(scene):
    """After surfaces.apply(), keep granite grain but avoid baked paving joints.

    The common granite_tile_03 maps contain a 3 by 2 grid of stone tiles.
    Translate each face into its closest tile interior, reducing scale only
    for faces too large to fit. All PBR channels use the same exported UVs.
    """
    import numpy as np
    fitted = 0
    for ob in scene.objects:
        if ob.type!='MESH' or ob.get('layer')!='Riverside':
            continue
        mesh = ob.data
        if not len(mesh.polygons) or not mesh.materials or mesh.materials[0].name not in ('Stone','Curb'):
            continue
        uv = mesh.uv_layers.active
        if uv is None:
            raise ValueError(f'Missing granite UV projection on {ob.name}')
        sizes = np.empty(len(mesh.polygons),np.int32)
        mesh.polygons.foreach_get('loop_total',sizes)
        start = np.cumsum(sizes)-sizes
        points = np.empty((len(mesh.loops),2),np.float32)
        uv.data.foreach_get('uv',points.ravel())
        lo = np.minimum.reduceat(points,start,axis=0)
        hi = np.maximum.reduceat(points,start,axis=0)
        center = (lo+hi)*.5
        tile = np.array((1/3,1/2),np.float32)
        span = hi-lo
        # 12 px clear at 1K, including the normal map and texture filtering.
        scale = np.minimum(1.,((tile-.024)/np.maximum(span,1.e-6)).min(axis=1,keepdims=True))
        origin = np.floor(center/tile)*tile
        half = span*(scale*.5)+.012
        target = np.clip(center,origin+half,origin+tile-half)
        points -= np.repeat(center,sizes,axis=0)
        points *= np.repeat(scale,sizes,axis=0)
        points += np.repeat(target,sizes,axis=0)
        uv.data.foreach_set('uv',points.ravel())
        mesh.update()
        fitted += len(sizes)
    return fitted
