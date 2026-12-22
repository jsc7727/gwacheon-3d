"""Batched, static street signals for the shared Blender city.

Site positions are local ENU metres. The GIS/review caller owns position,
arm and head evidence. Hardware dimensions, mounting heights, lamp states
and small fittings here are illustrative estimates, not a live signal feed.
Azimuth increases clockwise from north. 'facing' points TO the viewer,
independently of 'arm', the bearing of the mast arm from its pole.
"""
from collections import defaultdict
from math import cos, hypot, isfinite, pi, radians, sin

ARM_Z = 6.10
VEHICLE_Z = 5.55
WALK_Z = 2.61
BASE_RADIUS = .26


def _along(p,azimuth,length,dz=0.):
    a = radians(azimuth)
    return (p[0]+length*sin(a),p[1]+length*cos(a),p[2]+dz)


def _frame(center,facing):
    # Local X is the observer's right, Y is up, and positive depth comes
    # towards them. In ENU, right × up therefore equals the face normal.
    s,c = sin(radians(facing)),cos(radians(facing))
    x,y,z = center
    return lambda u,v,d: (x-c*u+s*d,y+s*u+c*d,z+v)


class _Batch:
    """One mesh per existing palette material, independent of site count."""
    def __init__(self):
        self.data = defaultdict(lambda: ([],[]))

    def put(self,mat,vertices,faces=None):
        pts,cells = self.data[mat]
        base = len(pts)
        pts.extend(vertices)
        if faces is None:
            cells.append(tuple(range(base,len(pts))))
        else:
            cells.extend(tuple(base+i for i in f) for f in faces)

    def rod(self,mat,a,b,r0,r1=None,n=10):
        """Capped circular or tapered shaft with a frame normal to its axis."""
        if r1 is None:
            r1 = r0
        dx,dy,dz = (y-x for x,y in zip(a,b))
        length = hypot(dx,dy,dz)
        if length<.001:
            return
        run = hypot(dx,dy)
        ux,uy = (-dy/run,dx/run) if run>.0001 else (1.,0.)
        vx,vy,vz = -dz*uy/length,dz*ux/length,(dx*uy-dy*ux)/length
        vertices = []
        for (x,y,z),r in ((a,r0),(b,r1)):
            for i in range(n):
                s,t = r*cos(2*pi*i/n),r*sin(2*pi*i/n)
                vertices.append((x+ux*s+vx*t,y+uy*s+vy*t,z+vz*t))
        self.solid(mat,vertices,n)

    def solid(self,mat,vertices,n):
        cells = [tuple(reversed(range(n))),tuple(range(n,2*n))]
        cells.extend((i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n))
        self.put(mat,vertices,cells)

    def plate(self,mat,frame,w,h,back,front,r=.0,x=0.,y=0.):
        """Chamfered die-cast housing, or a plain thin fascia."""
        path = []
        for i,(a,b) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
            if r<=0:
                path.append((x+a*w/2,y+b*h/2))
            else:
                for k in range(4):
                    angle = (i+k/3)*pi/2
                    path.append((x+a*(w/2-r)+r*cos(angle),y+b*(h/2-r)+r*sin(angle)))
        self.solid(mat,[frame(u,v,d) for d in (back,front) for u,v in path],len(path))

    def disk(self,mat,frame,x,y,d,r,n=20):
        self.put(mat,[frame(x+r*cos(i*2*pi/n),y+r*sin(i*2*pi/n),d) for i in range(n)])


def _hood(batch,frame,x,y,r):
    """Open-bottom visor. Both skins and the thin exposed edge are geometry."""
    n = 16
    vertices = []
    for i in range(n+1):
        a = -.28+(pi+.56)*i/n
        u,v = cos(a),sin(a)
        lip = .102+r*(.29+.85*max(0,v))
        for radius,d in ((r,.087),(r,lip),(r-.009,lip-.003),(r-.009,.087)):
            vertices.append(frame(x+radius*u,y+radius*v,d))
    # The outer skin follows increasing angle then increasing depth.
    outer = []
    inner = []
    for i in range(n):
        k = i*4
        outer.append((k,k+4,k+5,k+1))
        inner.extend(((k+1,k+5,k+6,k+2),(k+2,k+6,k+7,k+3),(k+3,k+7,k+4,k)))
    inner += [(0,1,2,3),(4*n+3,4*n+2,4*n+1,4*n)]
    batch.put('Graphite',vertices,outer)
    batch.put('Obsidian',vertices,inner)


def _walker(batch,frame,z,walking,active):
    """Extruded standing and walking silhouettes on separate circular faces."""
    mat = ('GoLight' if walking else 'StopLight') if active else 'Graphite'
    if walking:
        # Head and leading leg face left as seen from across the crossing.
        head = (-.026,.091)
        outline = [(-.035,.063),(.003,.065),(.058,.039),(.086,.001),(.069,-.011),
                   (.039,.021),(.021,.027),(.033,-.011),(.065,-.04),(.079,-.104),
                   (.052,-.11),(.033,-.059),(-.002,-.037),(-.027,-.066),(-.069,-.112),
                   (-.091,-.095),(-.048,-.044),(-.019,.003),(-.027,.03),(-.051,.006),
                   (-.094,.005),(-.093,.025),(-.063,.028)]
    else:
        head = (0,.093)
        outline = [(-.026,.061),(.026,.061),(.045,.044),(.047,-.026),(.032,-.026),
                   (.027,.022),(.025,-.109),(.006,-.109),(0,-.028),(-.006,-.109),
                   (-.025,-.109),(-.027,.022),(-.032,-.026),(-.047,-.026),(-.045,.044)]
    # Winding of the front face points towards the waiting pedestrian.
    path = list(reversed(outline))
    batch.solid(mat,[frame(x,z+y,d) for d in (.108,.116) for x,y in path],len(path))
    batch.rod(mat,frame(head[0],z+head[1],.108),frame(head[0],z+head[1],.116),.024,n=14)


def _optic(batch,frame,x,y,kind,state,walk):
    r = .148 if walk else .157
    batch.rod('Graphite',frame(x,y,.064),frame(x,y,.091),r+.025,r+.018,n=20)
    batch.rod('Obsidian',frame(x,y,.091),frame(x,y,.101),r+.016,r+.007,n=20)
    _hood(batch,frame,x,y,r+.024)
    if walk:
        batch.disk('Obsidian',frame,x,y,.106,r)
        _walker(batch,frame,y,kind=='green',kind==state)
        return
    tint = {'red':'Crimson','amber':'Yellow','left':'Green','green':'Green'}[kind]
    # An inactive optic has a dark diffuser with a very narrow tinted rim.
    # A straight green never independently authorizes a left turn.
    if state==kind and kind in ('red','green'):
        tint='StopLight' if kind=='red' else 'GoLight'
    batch.disk(tint if state!='off' else 'Graphite',frame,x,y,.105,r)
    if state!=kind:
        batch.disk('Obsidian',frame,x,y,.109,r-.007)
    else:
        # Small LED highlights spread over the active diffuser. The centre
        # colour is still carried by the full-size lens at street distance.
        for col in range(-3,4):
            for row in range(-3,4):
                if col*col+row*row<=13:
                    batch.disk('Light' if kind=='red' else 'Lime',frame,
                               x+.038*col,y+.038*row,.108,.0045,6)
    if kind=='left':
        arrow = [(-.121,0),(-.025,-.091),(-.025,-.036),(.1,-.036),
                 (.1,.036),(-.025,.036),(-.025,.091)]
        batch.put('Graphite',[frame(x+u,y+v,.113) for u,v in arrow])


def _housing(batch,frame,n,state,walk):
    w,h = (.424,.835) if walk else (.424*n+.05,.488)
    # The rear shell, cast flange and front mask are separate steps.
    batch.plate('Obsidian',frame,w-.07,h-.058,-.16,.01,.062)
    batch.plate('Zinc',frame,w,h,.004,.028,.054)
    batch.plate('Obsidian',frame,w-.028,h-.028,.028,.074,.043)
    if walk:
        optics = ('red','green')
    else:
        optics = ('red','amber','left','green') if n==4 else ('red','amber','green')
    for j,kind in enumerate(optics):
        x,y = (0.,.197-.394*j) if walk else (.424*(j-(n-1)/2),0.)
        _optic(batch,frame,x,y,kind,state,walk)
        # Each replaceable lens pod has a shallow rear cover.
        batch.plate('Graphite',frame,.295,.305,-.178,-.158,.037,x,y)
        for z in (-.081,0,.081):
            batch.plate('Obsidian',frame,.226,.014,-.191,-.178,0,x,y+z)
    for x in (-w*.5+.049,w*.5-.049):
        for y in (-h*.5+.049,h*.5-.049):
            batch.rod('Zinc',frame(x,y,.073),frame(x,y,.083),.009,n=6)


def _button(batch,origin,facing):
    frame = _frame(_along(origin,facing,.152,1.08),facing)
    batch.plate('Graphite',frame,.151,.332,-.077,.02,.026)
    batch.plate('Yellow',frame,.152,.269,.017,.085,.021)
    batch.plate('Obsidian',frame,.134,.24,.085,.093,.014)
    for mat,r,a,b in [('Alu',.055,.093,.108),('Graphite',.047,.108,.113),
                      ('Yellow',.039,.113,.126)]:
        batch.rod(mat,frame(0,-.036,a),frame(0,-.036,b),r,n=16)
    for j in range(4):
        batch.plate('Zinc',frame,.09,.006,.093,.099,0,0,.046+.014*j)


def _pole(batch,origin,height,vehicle,walk,finish):
    x,y,z = origin
    def axis(mat,a,b,r,r2=None,n=16):
        batch.rod(mat,(x,y,z+a),(x,y,z+b),r,r2,n)
    # The concrete footing extends under the terrain to avoid floating edges.
    axis('Concrete',-.21,.074,BASE_RADIUS,.246,8)
    axis('Zinc',.074,.108,.235,.235,8)
    for i in range(6):
        a = (i+.5)*pi/3
        u,v = x+.178*cos(a),y+.178*sin(a)
        batch.rod('Alu',(u,v,z+.108),(u,v,z+.138),.024,n=6)
        batch.rod('Graphite',(u,v,z+.138),(u,v,z+.151),.013,n=8)
    axis('Graphite',.108,.202,.15)
    axis('Zinc',.202,.353,.15,.117)
    axis(finish,.352,height,.116,.076 if vehicle else .089)
    axis('Zinc',.355,.399,.123)
    if walk:
        for a in (.947,1.18,2.278,2.861):
            axis('Zinc',a,a+.047,.118)
    if vehicle:
        for a in (5.27,6.02,6.91):
            axis('Zinc',a,a+.132,.123)
            axis('Graphite',a+.026,a+.057,.13)
    axis('Zinc',height,height+.044,.094)
    axis('Alu',height+.044,height+.095,.094,.031)


def _mast(batch,origin,arm,length,finish):
    def joint(distance,height):
        return _along(origin,arm,distance,height)
    endpoint = joint(length,ARM_Z)
    if length>.21:
        batch.rod(finish,joint(.066,ARM_Z),endpoint,.081,.047,n=12)
        batch.rod('Zinc',joint(length-.076,ARM_Z),joint(length+.055,ARM_Z),.062)
    if length>1.1:
        run = length*.76
        batch.rod('Steel',joint(.046,6.982),joint(run,ARM_Z+.041),.026,.019,n=8)
        batch.rod('Zinc',joint(.052,5.34),joint(min(1.61,run),ARM_Z-.05),.043,n=8)
        batch.rod('Zinc',joint(run-.059,ARM_Z),joint(run+.059,ARM_Z),.078)


def _vehicle(batch,origin,head):
    # Hangers are fixed to the rear of the case, not the face of the lights.
    arm,length = head['arm'],head['length']
    endpoint = _along(origin,arm,length,ARM_Z)
    center = _along(_along(origin,arm,length,VEHICLE_Z),head['facing'],.213)
    frame = _frame(center,head['facing'])
    _housing(batch,frame,head['lenses'],head['state'],False)
    half = .424*(head['lenses']-1)*.36
    batch.rod('Zinc',frame(-half,.133,-.214),frame(half,.133,-.214),.036)
    for x in (-half,half):
        batch.rod('Steel',endpoint,frame(x,.133,-.214),.026)
        batch.plate('Graphite',frame,.08,.152,-.23,-.155,0,x,.124)


def _pedestrian(batch,origin,head):
    # Use the actual mounting arm bearing even when the face is skewed
    # to align with a diagonal crossing. A zero arm is a post-mounted head.
    arm = head['arm'] if head['length']>0 else head['facing']
    d = max(.134,head['length'])
    joint = _along(origin,arm,d,WALK_Z)
    frame = _frame(_along(joint,head['facing'],.205),head['facing'])
    for z in (-.31,.277):
        batch.rod('Zinc',_along(origin,arm,.042,WALK_Z+z),frame(0,z,-.152),.029)
    _housing(batch,frame,2,head['state'],True)
    _button(batch,origin,head['facing'])


def build(sites,add):
    """Create one shared, unparented Signals batch for each used material."""
    batch = _Batch()
    for site in sites:
        origin = tuple(site[k] for k in ('x','y','z'))
        heads = site['heads']
        if not heads:
            continue
        if not all(isfinite(v) for v in origin):
            raise ValueError('Non-finite signal position')
        vehicle = any(h['type']=='vehicle' for h in heads)
        walk = any(h['type']=='pedestrian' for h in heads)
        # Yellow shafts and arms are used only for individually identified
        # installations. Keep the base, clamps, bolts and stays metallic.
        finish = 'Yellow' if site.get('yellow') else 'Alu'
        _pole(batch,origin,7.14 if vehicle else 3.158,vehicle,walk,finish)
        masts = {}
        for head in heads:
            kind = head['type']
            if (kind not in ('vehicle','pedestrian') or
                head['lenses'] not in ((3,4) if kind=='vehicle' else (2,)) or
                head['state'] not in ('red','green','off') or
                not all(isfinite(head[k]) for k in ('arm','facing','length')) or head['length']<0):
                raise ValueError('Invalid signal head: '+str(head))
            if kind=='vehicle':
                bearing = head['arm']%360
                masts[bearing] = max(head['length'],masts.get(bearing,0))
                _vehicle(batch,origin,head)
            else:
                _pedestrian(batch,origin,head)
        # A shorter second head attached to the same arm must not create
        # duplicate bracing, or two overlapping tubes at the post.
        for bearing,length in masts.items():
            _mast(batch,origin,bearing,length,finish)
    for mat,(vertices,faces) in batch.data.items():
        add('Signals',mat,vertices,faces)
