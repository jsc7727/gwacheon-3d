"""Two four-storey houses with shops. See north-shops-review.json for limits."""
import json
from math import cos, sin, pi, hypot
from pathlib import Path

from architecture import block
from frontage_grade import Pavement
from neighbourhood_shops import Front

FIFTY_FIVE = 'B_13671'
DAON = 'B_12456'
KEYS = (FIFTY_FIVE, DAON)
BASE = {
    FIFTY_FIVE: (15,10,9,4,3,5,11,17,16),
    DAON: (17,41,13,12,9,8,4,3,5,39,36,35,37,30,29,31,24,23,25,19,18),
}
SHOP, TERRACE = 4.35, 13.41
DECK, EAVE = 10.13, 13.12


def loop(seq):
    return zip(seq, seq[1:] + seq[:1])


def shell(obj, component, h):
    """Restore the GIS ring before fitting the terrace and actual ridge axis.

    The generic pitched roof bisects some bottom edges. Use the same float
    conversion as create.py and retain each of the original foundation edges.
    """
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    source = Path(__file__).resolve().parents[2]/'packages/gis/generated/meshes.json'
    raw = next(m for m in json.loads(source.read_text()) if m['name']==obj.name)
    ids = BASE[obj.name]
    original = [Vector(v)-obj.location for v in raw['vertices']]
    assert all(abs(original[i].z)<.001 for i in ids)
    assert abs(max(v.z for v in original)-h)<.001
    points = [tuple(original[i]) for i in ids]
    faces = [tuple(ids.index(i) for i in f) for f in raw['faces'] if all(i in ids for i in f)]
    base = list(range(len(ids)))
    x0,y0,_ = points[0]
    x1,y1,_ = points[2 if obj.name==DAON else 1]
    w = hypot(x1-x0,y1-y0)
    c,s = (x1-x0)/w,(y1-y0)/w

    def point(x,y,z):
        points.append((x,y,z))
        return len(points)-1

    def local(x,y,z):
        return point(x0+c*x-s*y, y0+s*x+c*y,z)

    def rise(ring, z, split=None):
        top = [point(*points[i][:2],z) for i in ring]
        for k,((i,j),(a,b)) in enumerate(zip(loop(ring),loop(top))):
            extra = (split or {}).get(k,[])
            faces.append((i,j,b,*reversed(extra),a))
        return top

    roof = component('Roof')
    def cover(ring, material):
        verts = [Vector(points[i]) for i in ring]
        triangles = []
        for a,b,d in tessellate_polygon([verts]):
            if (verts[b]-verts[a]).cross(verts[d]-verts[a]).z<0:
                b,d = d,b
            triangles.append((a,b,d))
            faces.append((ring[a],ring[b],ring[d]))
        roof(material, [(x+obj.location.x,y+obj.location.y,z+.022) for x,y,z in verts],triangles)

    if obj.name==DAON:
        assert 12.87<w<12.90
        # Share the eastern edge with the stepped upper dwelling.
        def east(f):
            return point(*(points[2][i]*(1-f)+points[3][i]*f for i in (0,1)),DECK)
        a,b = east(.092),east(.975)
        d,e = local(3.52,1.65,DECK),local(3.52,17.48,DECK)
        deck = rise(base,DECK,{2:[a,b]})
        cover(deck[:3]+[a,d,e,b]+deck[3:],'Paving')
        room = [d,a,b,e]
        edge = rise(room,EAVE)
        peaks = [point(*((points[i][k]+points[j][k])/2 for k in (0,1)),h)
                 for i,j in (edge[:2],edge[2:])]
        u,v = peaks
        r,t,q,p = edge
        faces.extend([(r,t,u),(q,p,v)])
        for cap in ((t,q,v,u),(p,r,u,v)):
            faces.append(cap)
            roof('Graphite',[(obj.location.x+points[i][0],obj.location.y+points[i][1],
                              points[i][2]+.024) for i in cap])
        upper = room
    else:
        assert 11.62<w<11.64
        # Arc segments begin at the first-floor cornice. Retain the
        # rectangular corners of the shop itself and the two small ledges.
        radius = 1.05
        def arc(x,angle):
            return [local(x+radius*cos(angle+i*pi/16),radius+radius*sin(angle+i*pi/16),SHOP)
                    for i in range(9)]
        left,right = arc(radius,pi),arc(w-radius,-pi/2)
        sill = rise(base,SHOP,{0:[left[-1],right[0]],1:[right[-1]],8:[left[0]]})
        cover([sill[0],*reversed(left)],'Curb')
        cover([sill[1],*reversed(right)],'Curb')
        middle = left+right+sill[2:]
        l,r = local(3.25,0,TERRACE),local(7.13,0,TERRACE)
        deck = rise(middle,TERRACE,{8:[l,r]})
        a,b = local(3.25,1.59,TERRACE),local(7.13,1.59,TERRACE)
        cover([l,r,b,a],'Paving')
        upper = deck[:9]+[l,a,b,r]+deck[9:]
        cover(rise(upper,h),'Roof2')

    mesh = obj.data
    mesh.clear_geometry()
    mesh.from_pydata(points,[],faces)
    mesh.update()
    return [[points[i] for i in ring] for ring in (base,upper)]


def cream(base, upper, wall, h):
    f = wall(base[0],base[1])
    w = f.w
    f.facing('PearlWhite',.75,0,SHOP,1.17)
    # The black transoms continue over both single-leaf doors. The two
    # frosted strips flank the tenancy. The wide stone pier splits off the
    # eastern double light. All jambs and sills meet the sloping paving.
    for stops,door in (((.19,1.32,2.48,3.68,4.49,5.03,6.37,7.53),1),
                       ((8.65,10.08,w-.21),None)):
        head=2.335
        for i,(a,b) in enumerate(zip(stops,stops[1:])):
            entry=i==door or (door is not None and i==6)
            mat='Blind' if (door is not None and i in (0,4)) else ('Smoked' if entry else 'Pane3')
            f.pane(mat,a,b,0,head,.13)
            f.pane('Pane3' if mat!='Blind' else mat,a,b,head,3.61,.127)
            f.foot('Alu' if entry else 'Obsidian',a,b,.019 if entry else .061,
                   .109,.281 if entry else .207,follow=True,accent=True)
            if entry:
                x=a+.117
                z=f.floor(x,.204)
                f.box('Alu',x-.014,x+.014,z+.761,z+1.282,.229,.261,True)
                for y in (z+.778,z+1.24):
                    f.box('Steel',x-.02,x+.02,y,y+.024,.125,.251,True)
        for x in stops:
            f.box('Obsidian',x-.034,x+.034,0,3.64,.089,.207)
        for z in (head,3.58):
            f.box('Obsidian',stops[0]-.04,stops[-1]+.04,z-.047,z+.047,.092,.222)
    f.box('PearlWhite',7.578,8.605,0,3.68,.069,.237)
    f.course('Curb',3.61,.073,.219)
    f.course('PearlWhite',3.683,.66,.181)
    # A loose sheet is visible. Do not invent a tenant or phone number.
    for x in (1.91,9.35):
        f.pane('Blue',x-.371,x+.371,.922,1.751,.142)
        f.pane('Yellow',x-.295,x+.295,1.281,1.566,.149)
        f.pane('Frame',x-.317,x+.317,1.014,1.041,.149)
    f.pane('Frame',5.123,6.296,.327,2.216,.145)
    f.pane('Blue',5.123,6.296,.488,.767,.151)

    # The straight portion adjoins two quarter-circles, each of eight facets.
    mid = wall(upper[8],upper[13])
    mid.facing('PearlWhite',.81,SHOP,TERRACE,1.19)
    for j in (0,1):
        z = SHOP+4.53*j
        # Last jamb stays inside the flat portion ending at x=10.578.
        openings = ((2.54,4.41),(5.38,7.72),(8.76,9.23),(9.70,10.44)) if not j else (
                    (2.54,4.41),(5.63,8.08),(9.51,10.44))
        f.glazed(1.28,1.827,z+2.59,z+3.41,1,accent='Graphite')
        f.box('Frame',1.216,1.891,z+.923,z+2.442,.068,.147)
        for a,b in openings:
            f.glazed(a,b,z+.93,z+3.41,1 if b-a<1 else 2,accent='Graphite')
        if not j:
            f.box('Frame',7.826,8.654,z+.869,z+3.478,.063,.159)
            for x in (9.59,10.524):
                f.box('Graphite',x-.046,x+.046,z+.79,z+3.52,.11,.42)
            for y in (z+.79,z+3.46):
                f.box('Graphite',9.544,10.57,y,y+.062,.11,.42)
        else:
            f.box('Frame',4.528,5.515,z+.869,z+3.478,.063,.159)

    for i,(a,b) in enumerate(loop(upper)):
        side = wall(a,b)
        u = side.w
        arc = i<8 or 13<=i<21
        if arc:
            # Make the panel joints meet on successive arc facets.
            side.facing('PearlWhite',.81,SHOP,TERRACE,1.)
            side.facing('PearlWhite',.81,TERRACE,h,1.)
        elif i<=12:
            side.facing('PearlWhite',.81,TERRACE,h,1.08)
            if i in (8,10,12):
                side.glazed(.42,u-.42,TERRACE+(.18 if i==10 else 1.65 if i==8 else .82),
                            TERRACE+3.62,{8:2,10:3,12:2}[i],accent='Graphite')
        else:
            side.facing('PearlWhite',.81,SHOP,TERRACE,1.19)
            side.facing('PearlWhite',.81,TERRACE,h,1.19)
            if u>2.8:
                n = max(1,round(u/4.2))
                for k in range(n):
                    x = u*(k+.5)/n
                    for j in range(3):
                        z = SHOP+j*4.53
                        dx = .46 if k==1 else .82
                        side.glazed(x-dx,x+dx,z+1.13,z+3.22,1 if dx<.5 else 2)
        side.box('Curb',-.009,u+.009,h-.124,h,-.06,.107,True)
        side.box('Alu',-.012,u+.012,h-.005,h+.052,-.092,.126,True)
    for a,b in list(loop(base))[1:]:
        side = wall(a,b)
        side.facing('Building',.71,0,SHOP,1.18)
        if side.w>9:side.stem(side.w-.33,0,h-.17)
    for j in range(4):
        x = 3.25+j*.97
        f.sheet('Pane2',x+.012,x+.958,TERRACE+.076,TERRACE+1.054,.055)
        f.box('Alu',x-.017,x+.017,TERRACE,TERRACE+1.08,.028,.094,True)
    f.box('Steel',3.24,7.14,TERRACE+1.058,TERRACE+1.093,.025,.106,True)
    f.box('Zinc',3.24,7.14,TERRACE-.047,TERRACE+.077,-.04,.135,True)


def stick(f,mat,start,end,r):
    """Small round tube in the coordinates of a facade (x, outward, z)."""
    from mathutils import Vector
    a,b = (Vector(f.point(x,-d,z)) for x,d,z in (start,end))
    axis = (b-a).normalized()
    u = axis.orthogonal().normalized()*r
    v = axis.cross(u)
    ring = [u*cos(i*pi/3)+v*sin(i*pi/3) for i in range(6)]
    verts = [tuple(p+offset) for p in (a,b) for offset in ring]
    f.detail(mat,verts,[(i,j,j+6,i+6) for i,j in loop(list(range(6)))])


def seating(f,z):
    # Folding furniture on the timber platform, within the 829-6 lot.
    # The navigation envelope is in north-shops-review.json.
    for x,sgn in ((8.35,-1),(9.71,1),(9.03,0)):
        radius = .194 if sgn else .306
        top = z+(.44 if sgn else .71)
        n = 5 if sgn else 8
        for i in range(n):
            d = .67-radius+2*radius*i/n
            f.box('Bark',x-radius,x+radius,top-.035,top,d,d+2*radius/n-.007,True)
        for side in (-1,1):
            d = .67+side*(radius-.025)
            for s in (-1,1):
                stick(f,'Bark',(x+s*radius,d,z),(x-s*radius,d,top-.018),.022)
            if sgn:
                stick(f,'Bark',(x+sgn*.13,d,top-.06),(x+sgn*.26,d,top+.41),.02)
        if sgn:
            c = x+sgn*.24
            f.box('Bark',c-.017,c+.017,top+.287,top+.386,.47,.87,True)


def cafe(f):
    w = f.w
    f.pane('Stone',0,w,0,3.41,.062)
    f.pane('Obsidian',.41,4.27,0,2.78,.089)
    for a,b in ((0,.4),(4.26,4.87),(10.94,w)):
        f.box('Stone',a,b,0,3.39,.069,.216)
        for i in range(5):
            y = .04+i*.668
            f.pane('Graphite',a,b,y,y+.009,.221)
    f.box('Zinc',.38,4.3,2.73,2.834,.083,.268)
    f.pane('Shade',4.85,10.95,0,2.412,.084)

    # Keep the deck level. Only its base follows the local front paving.
    floor = max(f.floor(x,d) for x in f.run(4.83,12.77) for d in (.17,1.12))+.087
    f.foot('Brick',4.83,6.16,floor,.161,1.119)
    f.foot('Bark',6.16,12.77,floor,.171,1.119)
    for i in range(8):
        d = .17+i*.119
        f.box('Sand',6.16,12.77,floor-.01,floor+.022,d,d+.114,True)
        f.box('Curb',4.83,6.16,floor,floor+.006,d,d+.008,True)
    for i in range(1,6):
        x = 4.83+i*1.33/6
        f.box('Curb',x-.004,x+.004,floor,floor+.008,.17,1.119,True)
    seating(f,floor+.023)

    # Single cafe door and three timber top-hung lights. The upper sashes
    # have their own glass, shallow open casements and paired support rods.
    f.pane('Smoked',4.92,6.11,floor+.03,2.38,.134)
    f.box('Brass',5.86,5.91,floor+.43,floor+1.96,.274,.321,True)
    for z in (floor+.46,floor+1.914):
        f.box('Steel',5.86,5.91,z,z+.036,.141,.303,True)
    for x in (4.91,6.115,7.715,9.315,10.915):
        f.box('Ivory',x-.049,x+.049,floor,2.415,.112,.229)
    f.box('Ivory',4.865,10.965,2.352,2.429,.111,.244)
    for j in range(3):
        a = 6.17+1.60*j
        b = a+1.49
        for lo,hi,tint in ((floor+.03,.747,'Pane3'),(.774,1.896,'Shade'),(1.922,2.361,'Smoked')):
            f.pane(tint,a,b,lo,hi,.142)
        for z in (floor+.024,.752,1.906):
            f.box('Ivory',a-.021,b+.021,z-.023,z+.023,.126,.228)
        f.glass('Pane1',[f.point(x,-d,z) for x,d,z in
                         ((a,.886,1.696),(b,.886,1.696),(b,.23,1.918),(a,.23,1.918))])
        f.box('Ivory',a,b,1.676,1.718,.86,.909,True)
        for x in (a+.021,b-.021):
            stick(f,'Ivory',(x,.21,1.913),(x,.886,1.696),.024)
            stick(f,'Obsidian',(x,.19,1.047),(x,.713,1.756),.014)

    # Folded cream canopy with two articulated support arms.
    def canopy(x,y,z):
        return f.point(x,y,z+.293*y)
    block(f.detail,'Sand',canopy,4.62,11.37,-1.123,-.163,3.31,3.36)
    f.box('Ivory',4.62,11.37,2.826,3.016,1.079,1.126,True)
    for x in (4.79,7.91,11.17):
        stick(f,'Curb',(x,.198,2.998),(x,.631,3.073),.024)
        stick(f,'Curb',(x,.631,3.073),(x,1.113,2.962),.026)
    # Two globe pendants are visible behind the raised sashes.
    for x,r in ((6.54,.082),(10.27,.15)):
        globe(f,x,.321,1.598,r)
    f.box('Frame',11.183,12.137,.452,1.829,.223,.298,True)
    for i,word in enumerate(('EASY','PEASY','LEMON','SQUEEZY')):
        f.text(word,'Stone',11.66,1.603-.235*i,.318,.842,.202)
    f.box('Graphite',12.28,12.605,.904,1.32,.219,.242,True)
    f.text('9','Frame',12.443,1.112,.266,.157,.19)


def globe(f,x,d,z,r):
    stick(f,'Obsidian',(x,d,z),(x,d,1.898),.008)
    verts = []
    for j in range(7):
        a = (j-3)*pi/7
        for k in range(12):
            u = k*pi/6
            verts.append(f.point(x+r*cos(a)*cos(u),-d+r*cos(a)*sin(u),z+r*sin(a)))
    f.detail('Light',verts,[(i+y,j+y,j+y+12,i+y+12)
                            for y in range(0,72,12) for i,j in loop(list(range(12)))]+
             [tuple(reversed(range(12))),tuple(range(72,84))])


def grille(f,z):
    """Dark balcony bars and paired scrolls visible in the cafe photographs."""
    a,b = 5.74,8.85
    for y in (.072,.91,1.069):
        f.box('Obsidian',a,b,z+y,z+y+.032,.3,.351,True)
    for i in range(13):
        x = a+i*(b-a)/12
        f.box('Obsidian',x-.014,x+.014,z+.063,z+1.084,.309,.339,True)
        if i%2:continue
        if i==12:break
        for s in (-1,1):
            # Paired inward scrolls between the rectangular bars.
            pts = []
            for k in range(19):
                u = k*pi/10
                radius = .107-k*.0037
                for dr in (-.008,.008):
                    pts.append(f.point(x+.13+s*(radius+dr)*sin(u),-.335,
                                       z+.49+s*(.11-(radius+dr)*cos(u))))
            f.detail('Graphite',pts,[(i,i+1,i+3,i+2) for i in range(0,36,2)])


def daon(base, upper, wall, h):
    f = wall(base[0],base[2])
    cafe(f)
    f.pane('WhiteBrick',0,f.w,3.403,DECK,.063)
    f.course('Stone',3.359,.052,.221)
    # Alternating solids and narrow bonding gaps in the end pier.
    f.pane('Shade',.205,.951,3.64,9.91,.083)
    for j in range(51):
        z = 3.614+.123*j
        for i in range(3):
            x = .208+.248*i
            if (i+j)%2:
                f.box('WhiteBrick',x,x+.239,z,z+.116,.078,.204,True)
            else:
                f.box('Concrete',x,x+.239,z,z+.038,.077,.158,True)
    for j in range(2):
        z = 3.56+j*3.25
        for x in (3.27,10.848):
            f.glazed(x-1.081,x+1.081,z+.823,z+2.663,2,accent='Obsidian')
        f.glazed(5.84,8.77,z+.188,z+2.718,3,accent='Obsidian')
        grille(f,z+.106)
    f.course('Zinc',DECK-.106,.135,.185)
    f.rail(.129,f.w-.122,DECK,.205)

    # Retain the staggered side and rear faces. Only the long right wall
    # can be resolved from street level. The rear openings are estimates.
    for i,(a,b) in enumerate(loop(base)):
        if i<2:continue
        side = wall(a,b)
        width = side.w
        side.pane('Stone',0,width,0,3.397,.051)
        side.pane('WhiteBrick',0,width,3.397,DECK,.061)
        side.course('Zinc',DECK-.081,.113,.12)
        if i==2:
            # Black return wall next to the cafe. Its recessed entrance
            # remains opaque to navigation. No door is cut into the GIS.
            side.pane('Obsidian',0,6.91,0,3.36,.075)
            side.pane('Smoked',.92,3.62,0,2.79,.105)
            side.pane('Shade',4.13,6.69,0,2.79,.102)
            for x in (.87,2.23,3.68,4.095,6.734):
                side.box('Graphite',x-.048,x+.048,0,2.82,.09,.21)
            for x in (2.09,2.38):
                side.box('Steel',x-.019,x+.019,.671,1.608,.107,.251,True)
            side.box('Obsidian',.7,6.878,2.72,2.83,.068,.536)
            side.box('Alu',.1,.451,1.274,1.674,.07,.176,True)
            side.stem(11.13,0,DECK-.087)
            for j in range(3):
                z = .11+3.317*j
                side.glazed(11.45,12.21,z+1.148,z+2.279,1,accent='Graphite')
                side.glazed(14.45,16.81,z+.654,z+2.431,2,accent='Graphite')
            for x,s in ((7.24,.863),(8.32,1.04),(9.46,1.01)):
                side.condenser(x,s)
        elif width>3.02:
            for j in range(2):
                z = 4.52+j*3.25
                side.glazed(width*.257,width*.743,z,z+1.726,2)
        if width>.29:side.box('Steel',0,width,DECK-.075,DECK+.063,-.071,.094)

    front = wall(upper[0],upper[1])
    for i,(a,b) in enumerate(loop(upper)):
        side = wall(a,b)
        u = side.w
        side.pane('WhiteBrick' if i%2==0 else 'Zinc',0,u,DECK,EAVE,.051)
        if i%2==0:
            side.verge(((0,EAVE),(u/2,h),(u,EAVE)),EAVE)
            for x in (.239*u,.754*u):
                side.glazed(x-1.365,x+1.365,DECK+.212,EAVE-.285,3,accent='Obsidian')
        else:
            side.course('Obsidian',EAVE-.113,.135,.193)
            for k in range(1,30):
                x = k*u/30
                side.box('Steel',x-.013,x+.013,DECK,EAVE,.044,.081,True)
            if i==1:
                side.box('Graphite',6.03,8.779,DECK+.596,EAVE+.174,.047,.539)
                side.box('Zinc',5.988,8.825,EAVE+.174,EAVE+.269,.048,.599,True)
                side.pane('Pane3',6.219,8.58,DECK+.751,EAVE-.057,.551)
                side.box('Obsidian',7.36,7.433,DECK+.751,EAVE-.057,.544,.59,True)
    # Pentagonal attic sash and the standing seams follow the long ridge.
    mid = front.w/2
    for mat,d,half,low,peak in (('Obsidian',.109,1.056,13.303,14.673),
                                ('Pane3',.135,.956,13.402,14.564)):
        front.skin(mat,[front.point(mid+x,-d,z) for x,z in
                        ((-half,low),(half,low),(half,peak-.46),(0,peak),(-half,peak-.46))],
                   [(0,1,2),(0,2,3),(0,3,4)])
    front.box('Graphite',mid-.029,mid+.029,13.378,14.603,.127,.197,True)
    depth = wall(upper[1],upper[2]).w
    def roof(x,y,z):
        return front.point(x,y,z+h-abs(x-mid)*(h-EAVE)/mid)
    for j in range(29):
        y = (j+.5)*depth/29
        for l,r in ((0,mid),(mid,front.w)):
            block(front.detail,'Zinc',roof,l,r,y-.013,y+.013,.023,.062)
    block(front.detail,'Steel',front.point,mid-.075,mid+.075,-.041,depth+.04,h-.012,h+.086)


def build(obj,component,h,batches):
    k = obj.name
    assert k in KEYS and int(obj['floors'])==4
    assert abs(h-(19.09 if k==FIFTY_FIVE else 15.0))<.001
    for slot in list(batches):
        if slot[0]==k and slot[1] in ('Facade','Trim','Glazing','Entry','Equipment','Sign','Detail','Roof'):
            del batches[slot]
    base,upper = shell(obj,component,h)
    paving = Pavement(obj)
    def wall(a,b):
        return Front(a,b,obj,component,paving)
    if k==FIFTY_FIVE:
        cream(base,upper,wall,h)
        obj['profile'] = 'gwacheondaero_12gil_55'
        obj['street_walls'] = 1
    else:
        daon(base,upper,wall,h)
        obj['profile'] = 'daon_village'
        obj['street_walls'] = 2
