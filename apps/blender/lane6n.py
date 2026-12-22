"""Gwacheon-daero 6na-gil 176 / 178. See lane6n-review.json for survey limits."""
from math import cos, sin, pi, hypot
import json
from pathlib import Path

from architecture import block
from frontage_grade import Pavement
from neighbourhood_shops import Front

DS, PUB = 'B_12872', 'B_14196'
KEYS = (DS, PUB)
BASE = {DS:(3,5,20,19,21,15,14,11,10,9,4), PUB:(10,9,11,5,4,3,16,15,17)}
EAVES = {DS:12.93, PUB:13.49}


def edges(ring):
    return zip(ring,ring[1:]+ring[:1])


def envelope(obj,h,component):
    """Split only upper edges at the estimated ridge. No grade edge changes."""
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    source = Path(__file__).resolve().parents[2]/'packages/gis/generated/meshes.json'
    raw = next(m for m in json.loads(source.read_text()) if m['name']==obj.name)
    ids = BASE[obj.name]
    v = [Vector(x)-obj.location for x in raw['vertices']]
    assert abs(max(p.z for p in v)-h)<.001
    base = [tuple(v[i][:2]) for i in ids]
    assert all(abs(v[i].z)<.001 for i in ids)
    pts = [(*a,0.) for a in base]
    faces = [tuple(ids.index(i) for i in poly) for poly in raw['faces'] if all(i in ids for i in poly)]
    house = obj.name==DS
    eave = EAVES[obj.name]
    front = Front(base[0],base[3 if house else 1],obj,component,None)
    x0,y0 = base[0]
    def station(p):
        x,y = p[0]-x0,p[1]-y0
        return x*front.c+y*front.s if house else y*front.c-x*front.s
    span = max(station(p) for p in base)
    mid = front.w*.5 if house else span*.5
    def height(p):
        u = station(p)
        return h-(h-eave)*abs(u-mid)/(mid if u<mid else span-mid)
    pts.extend((*a,height(a)) for a in base)
    ring = []
    samples = []
    n = len(base)
    for i,j in edges(list(range(n))):
        left,right = base[i],base[j]
        w = hypot(right[0]-left[0],right[1]-left[1])
        profile = [(0,height(left))]
        s,t = station(left),station(right)
        ring.append(n+i)
        crease = []
        if (s-mid)*(t-mid)<0:
            u = (mid-s)/(t-s)
            crease = [len(pts)]
            ring.extend(crease)
            pts.append((*[a+u*(b-a) for a,b in zip(left,right)],h))
            profile.append((w*u,h))
        profile.append((w,height(right)))
        samples.append(profile)
        faces.append((i,j,j+n,*crease,i+n))
    cuts = [j for j,i in enumerate(ring) if i>=2*n]
    assert len(cuts)==2
    a,b = cuts
    roof = component('Roof')
    for cap in (ring[a:b+1],ring[b:]+ring[:a+1]):
        # Triangulate in plan so each slope retains the GIS notches.
        xy = [Vector((*pts[i][:2],0.)) for i in cap]
        triangles = []
        for i,j,k in tessellate_polygon([xy]):
            if (xy[j]-xy[i]).cross(xy[k]-xy[i]).z<0:j,k = k,j
            faces.append((cap[i],cap[j],cap[k]))
            triangles.append((i,j,k))
        roof('Zinc',[(obj.location.x+pts[i][0],obj.location.y+pts[i][1],pts[i][2]+.021)
                     for i in cap],triangles)
    mesh = obj.data
    mesh.clear_geometry()
    mesh.from_pydata(pts,[],faces)
    mesh.update()
    a,b = [pts[ring[i]] for i in cuts]
    ridge = Front(a,b,obj,component,None)
    ridge.box('Graphite',-.034,ridge.w+.034,h-.019,h+.079,-.077,.077,True)
    return base,samples


def pub_sign(f):
    # Two window lanterns and five rectangular downlights on metal arms.
    w = f.w
    f.box('Green',.007,w-.007,2.59,3.456,.11,.331,True)
    for a,b in ((.068,1.345),(1.379,w-1.379),(w-1.345,w-.068)):
        f.box('Leaf1',a,b,2.634,3.416,.331,.355,True)
        f.box('Green',a+.032,b-.032,2.676,3.378,.355,.374,True)
    f.text('sound','Light',2.758,3.042,.407,1.298,.373)
    f.text('ON','Ochre',3.838,3.042,.407,.703,.376)
    f.text('the pub','Light',5.081,3.042,.407,1.601,.389)
    f.text('Since','Light',w-.34,2.91,.405,.294,.098)
    f.text('2015','Light',w-.34,2.794,.405,.294,.097)
    for i in range(5):
        x = .57+i*(w-1.14)/4
        f.box('Steel',x-.021,x+.021,3.461,3.496,.153,.624,True)
        f.box('Graphite',x-.139,x+.139,3.459,3.529,.52,.705,True)
        f.box('Light',x-.125,x+.125,3.437,3.458,.537,.691,True)
    for x in (.158,w-.158):
        f.box('Graphite',x-.035,x+.035,1.721,2.107,.171,.244,True)
        f.box('Obsidian',x-.018,x+.018,2.061,2.092,.192,.482,True)
        for z,r in ((2.044,.131),(1.749,.092)):
            f.box('Graphite',x-r,x+r,z-.02,z+.01,.451-r,.451+r,True)
        f.box('Light',x-.084,x+.084,1.737,2.028,.362,.544,True)
        for u in (x-.092,x+.092):
            f.box('Steel',u-.01,u+.01,1.732,2.046,.539,.561,True)
    def tilted(u,v,z):
        return f.point(u,v,z+.338*v)
    for l,r in ((.033,4.98),(5.031,w-.033)):
        block(f.detail,'Green',tilted,l,r,-.914,-.178,2.586,2.633)
        f.box('Obsidian',l,r,2.139,2.31,.883,.933,True)
    f.text('sound ON the pub','Curb',w-.768,2.224,.951,1.007,.083)


def pub(f):
    w = f.w
    f.pane('Obsidian',0,w,0,2.67,.085)
    # The raised timber strip stops short of the right-hand entrance.
    level = max(f.floor(x,d) for x in f.run(.16,5.17) for d in (.17,.835))+.093
    f.foot('Bark',.16,5.17,level,.161,.835)
    for j in range(36):
        l = .16+j*5.01/36
        f.box('Bark',l,l+.132,level-.013,level+.017,.172,.833,True)
    for j in range(6):
        x = .19+j*.886
        f.box('Obsidian',x-.026,x+.026,level,level+.784,.719,.789,True)
    for z in (.081,.637,.768):
        f.box('Obsidian',.16,4.65,level+z,level+z+.034,.715,.8,True)
    # Recessed black timber panels, slim inset mouldings and grid glazing.
    for i in range(6):
        a,b = .291+i*.872,1.098+i*.872
        f.box('Stone',a,b,level,.427,.109,.17)
        f.box('Sand',a+.086,b-.086,level+.143,.319,.17,.176,True)
        f.box('Stone',a+.096,b-.096,level+.154,.308,.176,.185,True)
        f.pane('Smoked' if i%3 else 'Pane3',a,b,.433,2.461,.158)
        for k in range(4):
            z = .425+k*.498
            f.box('Obsidian',a,b,z,z+.032,.155,.199,True)
        f.box('Graphite',a-.045,a,level,2.549,.131,.221)
    f.shop(5.563,w-.265,1,0,2.476,'Obsidian','Smoked')
    # Circular record motif in the right-hand door. Omit promotional copy.
    for radius,d,mat in ((.386,.239,'Curb'),(.374,.246,'Obsidian'),(.135,.253,'Curb'),(.022,.26,'Obsidian')):
        f.detail(mat,[f.point(6.931+radius*cos(i*pi/18),-d,1.154+radius*sin(i*pi/18))
                      for i in range(36)],[(0,i,i+1) for i in range(1,35)])
    pub_sign(f)
    f.facing('PearlWhite',.749,3.457,EAVES[PUB],.891)
    for j in range(2):
        z = 3.604+3.194*j
        f.glazed(.691,3.698,z+.143,z+2.631,2,True,False,'Obsidian')
        f.glazed(4.887,6.994,z+1.012,z+2.236,2,accent='Graphite')
    for x in (2.196,5.946):
        f.glazed(x-1.292,x+1.292,11.047,12.459,2,accent='Graphite')


def ds(f,h):
    w = f.w
    f.pane('Stone',0,w,0,3.64,.069)
    f.pane('Obsidian',.327,6.416,0,2.867,.084)
    # Visible structural returns and jamb protection. No car or interior.
    for x in (.205,3.397,6.554,w-.219):
        for dx in (-.159,.159):
            f.foot('Yellow',x+dx-.021,x+dx+.021,1.025,.333,.354,follow=True,accent=True)
            f.foot('Obsidian',x+dx-.01,x+dx+.01,1.029,.354,.365,follow=True,accent=True)
    # Three cylindrical bollards on the June frontage. Keep the
    # heads horizontal and sample the terrain at every foot vertex.
    for x in (6.27,8.669,10.786):
        t=f.floor(x,.827)+.516
        rings=[]
        for radius,level in ((.129,None),(.129,t-.471),(.124,t-.462),(.124,t-.012),(.112,t)):
            ring=[]
            for i in range(16):
                a=i*pi/8
                u,d=x+radius*cos(a),.827-radius*sin(a)
                ring.append(f.point(u,-d,level if level is not None else f.floor(u,d)-.018))
            rings.append(ring)
        for i,(a,b) in enumerate(zip(rings,rings[1:])):
            f.detail('Stone' if i==0 else 'Concrete',a+b,
                     [(j,(j+1)%16,(j+1)%16+16,j+16) for j in range(16)])
        f.detail('Concrete',rings[-1],[(0,i,i+1) for i in range(1,15)])
    for x in (.205,3.397,6.554,w-.219):
        f.box('PearlWhite',x-.205,x+.205,0,2.951,.068,.306)
        f.foot('Stone',x-.211,x+.211,.184,.301,.337,follow=True,accent=True)
    f.shop(6.78,w-.464,3,1,2.815,'Obsidian','Smoked')
    f.box('Graphite',w-.381,w-.069,.91,1.327,.302,.342,True)
    f.text('176','Frame',w-.226,1.148,.359,.257,.109)
    f.course('Steel',2.829,.067,.37)
    f.course('PearlWhite',2.896,.845,.297)
    for i,letter in enumerate('전주밥상'):
        f.text(letter,'Obsidian',w*.5+(i-1.5)*1.398,3.324,.363,.568,.592)
    eave = EAVES[DS]
    f.facing('Building',.716,3.741,eave,1.111)
    f.pane('Stone',7.194,w,3.741,9.938,.081)
    for k in range(1,8):
        z = 3.741+k*.775
        f.pane('Graphite',7.194,w,z,z+.017,.09)
    for j in range(2):
        z = 3.815+j*3.026
        f.glazed(.827,2.084,z+.851,z+2.332,1,accent='Graphite')
        f.glazed(3.029,6.622,z+.342,z+2.547,3,False,True,'Obsidian')
        f.glazed(8.276,10.408,z+.526,z+2.513,2,accent='Obsidian')
        for x in (8.156,10.509):
            f.box('Stone',x-.074,x+.074,z+.32,z+2.611,.072,.386)
        for y in (z+.343,z+2.581):
            f.box('Stone',8.09,10.583,y-.049,y+.049,.089,.385)
    for x in (1.551,4.47):
        f.glazed(x-1.062,x+1.062,10.104,12.574,2,accent='Obsidian')
    f.box('Steel',.168,5.872,9.851,9.989,.067,.569)
    for i in range(5):
        x = .182+1.135*i
        f.sheet('Pane2',x+.011,x+1.122,9.988,10.982,.53)
        f.box('Alu',x-.015,x+.015,9.952,11.007,.496,.562,True)
    f.box('Graphite',.163,5.87,10.982,11.028,.493,.568,True)
    for d,half,lo,peak,mat in ((.131,1.062,13.094,h-.335,'Obsidian'),(.164,.956,13.19,h-.466,'Pane3')):
        f.skin(mat,[f.point(w*.5+x,-d,z) for x,z in
                    ((-half,lo),(half,lo),(half,peak-.463),(0,peak),(-half,peak-.463))],
               [(0,1,2),(0,2,3),(0,3,4)])
    f.box('Graphite',w*.5-.032,w*.5+.032,13.166,h-.447,.156,.203,True)


def returns(f,idx,house,profile):
    # Wrap the exposed west corner of 178. The back and the narrow party
    # walls are provisional cladding. Do not continue street lettering there.
    w = f.w
    eave = EAVES[DS if house else PUB]
    base = 3.741 if house else 3.457
    tone = 'Building' if house else 'PearlWhite'
    f.facing(tone,.73,base,eave,1.038)
    f.verge(profile,eave)
    if not house and idx==8:
        f.shop(1.192,w-.184,3,None,2.805)
        for j in range(2):
            z = 3.604+j*3.194
            f.pane('Graphite',1.179,w-.482,z+.034,z+2.731,.15)
            f.glazed(1.277,w-.58,z+.183,z+2.526,3,True,False,'Obsidian')
            f.box('Frame',1.02,w-.374,z-.079,z+.082,.067,.388)
        f.glazed(.694,2.053,11.686,12.224,1)
        f.stem(w-.094,.19,eave)
    elif not house and idx==2:
        f.shop(.032,w-.028,1,0,2.818,'Graphite','Smoked')
        for j in range(3):
            z = 3.734+j*3.126
            f.glazed(.366,w-.245,z,z+2.233,1)
    else:
        f.facing(tone,1.067,0,base,1.048)
        if w>2.6:
            n=max(1,round(w/3.69))
            for j in range(3):
                z = base+j*(eave-base)/3
                for i in range(n):
                    x = (i+.5)*w/n
                    hw=min(.225*w/n,.796)
                    f.glazed(x-hw,x+hw,z+.861,z+2.21,2,accent='Graphite')
            f.stem(w-.154,.201,eave)


def build(obj,component,h,batches):
    key = obj.name
    assert key in KEYS and obj['floors']==4
    assert abs(h-({DS:14.91,PUB:15.84}[key]))<.001
    for k in list(batches):
        if k[0]==key and k[1] in ('Facade','Trim','Glazing','Entry','Equipment','Roof','Detail'):
            del batches[k]
    base,profiles=envelope(obj,h,component)
    terrain=Pavement(obj)
    # Three consecutive frontage segments with survey vertices on the same
    # line at 176 use a continuous sign band. Preserve all three base edges.
    house=key==DS
    stop=3 if house else 1
    front=Front(base[0],base[stop],obj,component,terrain)
    if house:
        ds(front,h)
        front.verge([(0,EAVES[DS]),(front.w*.5,h),(front.w,profiles[2][-1][1])],EAVES[DS])
    else:
        pub(front)
        front.stem(.046,3.501,EAVES[PUB])
        front.stem(front.w-.055,3.501,EAVES[PUB])
        front.course('Graphite',EAVES[PUB]-.04,.086)
    for i in range(stop,len(base)):
        f=Front(base[i],base[(i+1)%len(base)],obj,component,terrain)
        returns(f,i,house,profiles[i])
    obj['profile']='lane6n_176' if house else 'lane6n_178'
    obj['street_walls']=1 if house else 3
    obj['roof_approximate']=True
