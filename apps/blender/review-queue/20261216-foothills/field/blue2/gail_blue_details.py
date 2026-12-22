"""Gail-ro 24 and 26. Keep the shared gail_blue geometry helpers unchanged.

All fits use the original GIS wall frames. The small opening and tiled eave
at the north-west corner of No. 26 cover only the visible part of that wall.
Widths, depths, joints and colours are approximations, not surveyed sizes.
"""
from math import cos, sin, pi

from gail_blue import BASE, HEIGHT, CANOPY, TILES, Run, awning, ironwork, strip
from frontage_grade import Pavement


def folded(f, mat, left, right, low, high, near, far):
    """Thin facing with returns. Follow the plinth only on the bottom course."""
    if low == 0:
        f.foot(mat, left, right, high, near, far)
        return
    vertices = [f.point(x, -d, z) for d in (far, near) for x,z in
                ((left,low),(right,low),(right,high),(left,high))]
    f.skin(mat, vertices, [(0,1,2,3),(4,5,1,0),(5,6,2,1),(6,7,3,2),(7,4,0,3)])


def panels(f, h, edge):
    # In both June views the Gien stair core is grey. Do not carry that
    # colour or the concrete texture across the light street elevation.
    front = edge == 15
    finish = 'PearlWhite' if front or edge == 13 else 'Concrete'
    left = .058 if edge == 12 else 0
    right = f.w-.197 if front else f.w
    # Thin return at the last 197 mm. Keep vertex 12 clear of the road.
    f.pane(finish,0,f.w,0,h-.012,.009)
    f.pane('Zinc',left,right,0,h-.063,.031)
    columns = 15 if front else max(1,round(f.w/.616))
    step, pitch = f.w/columns, (h-.063)/16
    for row in range(16):
        lo = row*pitch + (.004 if row else 0)
        hi = (row+1)*pitch-.004
        for col in range(columns):
            a,b = max(left,col*step)+.004, min(right,(col+1)*step)-.004
            if b-a < .02:
                continue
            if front and row in (12,13) and (1 <= col < 7 or 8 <= col < 14):
                continue
            folded(f,finish,a,b,lo,hi,.03,.044)
    f.box('Zinc',left,right,h-.069,h-.009,.026,.066)


def upper(f, col, h):
    """Dark side panels and one square four-light sash per third-storey bay."""
    step, pitch = f.w/15, (h-.063)/16
    a,b = col*step+.004, (col+6)*step-.004
    lo,hi = 12*pitch+.004, 14*pitch-.004
    x,z = (a+b)/2, (lo+hi)/2
    # The lower sliding sashes carry the pale inner frame. The glass is
    # about 38 percent of the horizontal dark strip, not four full bays.
    l,r = x-.688,x+.688
    f.box('Obsidian',a,b,lo,hi,.032,.064)
    for left,right in ((a+.004,l-.043),(r+.043,b-.004)):
        for base,top in ((lo+.005,z-.004),(z+.004,hi-.005)):
            folded(f,'Steel',left,right,base,top,.057,.102)
    for left,right in ((l,x),(x,r)):
        f.sheet('Pane3',left,right,z,hi-.022,.084)
        f.sheet('Pane0',left,right,lo+.025,z,.086)
        for u in (left+.058,right-.058):
            f.box('Alu',u-.012,u+.012,lo+.064,z-.061,.081,.114,True)
        for v in (lo+.071,z-.064):
            f.box('Alu',left+.046,right-.046,v-.011,v+.011,.081,.114,True)
    for u in (l,x,r):
        f.box('Zinc',u-.028,u+.028,lo,hi,.058,.131)
    for v in (lo+.024,z,hi-.024):
        f.box('Zinc',l-.029,r+.029,v-.022,v+.022,.061,.132)
    f.box('Alu',l-.044,r+.044,lo-.031,lo+.012,.044,.165,True)


def balcony(f, a, b):
    """One broad central light between narrower side lights, above a ledge."""
    lo,hi=3.745,5.539
    cuts=(a,a+(b-a)*.25,a+(b-a)*.75,b)
    f.pane('Obsidian',a-.055,b+.055,lo-.1,hi+.077,.081)
    for i,(l,r) in enumerate(zip(cuts,cuts[1:])):
        f.sheet('Pane3' if i==1 else 'Smoked',l,r,lo,hi,.119 if i==1 else .127)
    for x in cuts:
        f.box('Graphite',x-.031,x+.031,lo,hi,.078,.174)
    for z in (lo,hi):
        f.box('Graphite',a-.034,b+.034,z-.036,z+.035,.079,.183)
    f.box('Shade',a-.042,b+.042,2.999,3.456,.063,.098)
    f.box('Zinc',a-.082,b+.082,3.395,3.753,.071,.314)
    f.box('Alu',a-.087,b+.087,3.397,3.432,.306,.329,True)
    ironwork(f,a-.068,b+.068,3.767)


def commercial(walls,h):
    front,entry=walls[15],walls[5]
    assert abs(front.w-9.244)<.002 and abs(entry.w-2.506)<.002
    for a,b,depth in ((.591,4.259,.719),(4.856,8.177,.331)):
        # Shorten the southern end of the right awning for road clearance.
        front.shop(a,b,2,None,2.672,'Zinc','Pane0')
        front.box('Alu',a,b,2.064,2.121,.128,.199,True)
        awning(front,a-.074,b+.078,depth)
        balcony(front,a,b)
    for col in (1,8):
        upper(front,col,h)
    for j in range(4):
        z=9.142+.203*j
        front.box('Steel',.266,8.795,z,z+.031,.087,.133,True)
    for j in range(9):
        x=.29+1.057*j
        front.box('Zinc',x-.022,x+.022,9.072,9.799,.046,.134,True)
    # Match r1's actual signage transform. No text on adjacent buildings.
    entry.shop(.303,2.214,1,0,2.517,'Graphite','Smoked')
    awning(entry,.149,2.356,.611,True)
    entry.box('Blue',.014,.277,1.369,1.567,.071,.159,True)
    entry.text('24','Frame',.145,1.468,.173,.157,.102)
    # A dark vertical field ties the three narrow stair lights together.
    entry.pane('Obsidian',.359,2.156,2.794,7.192,.052)
    for i in range(8):
        lo=2.794+i*.54975
        for a,b in ((.365,1.253),(1.262,2.149)):
            folded(entry,'Graphite',a,b,lo+.005,lo+.545,.05,.072)
    for z in (3.465,4.885,6.305):
        entry.windows(.442,2.073,z,z+.578,2)
    entry.windows(.734,1.771,7.719,8.746,1)


def partial(key,wall,batches,left,low):
    """Keep entire lower and unobserved bays on the west and north sides."""
    for slot, (verts,faces) in list(batches.items()):
        if slot[0]!=key or slot[1] not in ('Facade','Glazing','Trim','Entry'):
            continue
        # Retain the original roof trim and all non-facade components.
        if slot[1:]==('Trim','Frame'):
            continue
        def within(pt):
            x,y,z=pt
            a,b=x-wall.x,y-wall.y
            s,d=a*wall.c+b*wall.s,a*wall.s-b*wall.c
            return left-.022<=s<=wall.w+.022 and .009<d<.89 and low<=z
        mask=[within(v) for v in verts]
        keep=[face for face in faces if not all(mask[i] for i in face)]
        if not keep:
            del batches[slot]
        elif len(keep)<len(faces):
            ids=sorted({i for face in keep for i in face})
            remap={i:j for j,i in enumerate(ids)}
            batches[slot]=([verts[i] for i in ids],
                           [tuple(remap[i] for i in face) for face in keep])


def stair(f):
    # In the front and both oblique views the glazed staircase occupies
    # the west end of the frontage. The first residential sash is to its right.
    mid=1.486
    lo,spring,radius=1.346,6.172,.672
    f.box('Brick',.018,2.954,0,7.006,.047,.172)
    f.sheet('Pane1',mid-radius,mid+radius,lo,spring,.206)
    def arc(r,d):
        return [f.point(mid+r*cos(pi*j/32),-d,spring+r*sin(pi*j/32)) for j in range(33)]
    f.glass('Pane3',[f.point(mid,-.206,spring),*arc(radius,.206)],
            [(0,i,i+1) for i in range(1,33)])
    for mat,r1,r2,d in (('Graphite',radius,radius+.054,.247),
                         ('DarkBrick',radius+.054,radius+.142,.227)):
        f.trim(mat,arc(r1,d)+arc(r2,d),[(i,i+33,i+34,i+1) for i in range(32)])
        for sign in (-1,1):
            a,b=sorted([mid+sign*r1,mid+sign*r2])
            f.box(mat,a,b,lo,spring,.164,d)
    for z in (lo,3.091,4.55,spring):
        f.box('Graphite',mid-radius,mid+radius,z-.037,z+.037,.178,.258,True)
    f.box('Zinc',mid-.020,mid+.020,spring,spring+radius,.184,.239,True)
    # White double fascia follows the triangular roof profile.
    f.tiles(-.235,3.207,7.011,.218,.466,.554)
    for a,b,z1,z2 in ((-.235,mid,7.011,7.565),(mid,3.207,7.565,7.011)):
        f.detail('Frame',[f.point(x,-d,z-.228) for x,z,d in
                          ((a,z1,.463),(a,z1,.161),(b,z2,.161),(b,z2,.463))])
        for mat,low,top,d in (('Frame',-.229,-.078,.464),('Alu',-.089,-.053,.477)):
            f.detail(mat,[f.point(x,-d,z) for x,z in
                          ((a,z1+low),(b,z2+low),(b,z2+top),(a,z1+top))])


def eave(f,l,r,z,depth):
    """Glazed blue tiles, cream soffit and a narrow stepped drip edge."""
    f.tiles(l,r,z,.319,depth)
    f.box('Frame',l,r,z-.208,z-.076,.038,depth-.051)
    f.box('Alu',l,r,z-.106,z-.072,.082,depth-.025,True)
    f.box('PearlWhite',l+.009,r-.009,z-.23,z-.202,.068,depth-.078,True)


def house(walls):
    front,west,north=walls[7],walls[3],walls[4]
    assert abs(front.w-12.843)<.002 and abs(west.w-10.641)<.002
    stair(front)
    # Both residential windows lie on the same, lower wing.
    front.windows(3.557,7.212,3.804,5.365,3,False)
    front.windows(8.836,11.039,4.055,5.214,2,True)
    eave(front,3.055,front.w-.016,5.995,.52)
    # Keep the blue rooftop screen within the title-height envelope.
    front.box('Blue',3.069,6.015,6.247,7.214,.049,.137)
    front.box('Navy',3.051,6.033,7.193,7.254,.116,.16,True)
    # Two partial views show a shallow dark red awning and the tops of
    # the windows behind the garden wall. Leave the entrance unspecified.
    front.box('DarkBrick',3.45,10.047,2.763,2.846,.034,.428)
    front.box('Graphite',3.45,10.047,2.733,2.788,.38,.441,True)
    front.windows(5.43,7.915,1.216,2.558,3,False)
    front.windows(9.084,10.789,1.258,2.455,2,True)
    # The side of the staircase rises above the residential eaves. The
    # blue-tinted service window is close to its rear corner.
    split=4.806
    west.pane('Brick',0,west.w,3.46,7.664,.049)
    west.pane('Brick',3.721,west.w,0,3.471,.044)
    west.box('Brick',split,west.w,0,7.018,.059,.172)
    # Only the upper end of this narrow light is clear of the hedge.
    west.box('DarkBrick',5.177,6.107,2.878,4.124,.175,.209)
    west.sheet('Smoked',5.246,6.038,2.935,4.061,.226)
    for x in (5.246,6.038):
        west.box('Zinc',x-.022,x+.022,2.918,4.083,.208,.241,True)
    for z in (2.935,4.061):
        west.box('Zinc',5.219,6.067,z-.019,z+.019,.207,.249,True)
    eave(west,.014,split+.115,5.995,.483)
    eave(west,split-.133,west.w+.231,7.011,.471)
    west.windows(2.109,3.619,3.888,5.128,2,True)
    west.box('DarkBrick',5.123,6.148,5.492,6.681,.176,.209)
    west.sheet('Pane2',5.211,6.061,5.576,6.597,.228)
    for x in (5.211,6.061):
        west.box('Frame',x-.026,x+.026,5.557,6.616,.211,.248,True)
    for z in (5.576,6.597):
        west.box('Frame',5.191,6.081,z-.019,z+.019,.209,.254,True)
    for i in range(1,4):
        x=5.211+.85*i/4
        z=5.576+1.021*i/4
        west.box('Alu',x-.008,x+.008,5.576,6.597,.226,.237,True)
        west.box('Alu',5.211,6.061,z-.008,z+.008,.226,.239,True)
    # Return the two fascias at the high western corner. The GIS edges
    # are not perpendicular, so keep both end coordinates in world space.
    for mat,low,top,dw,df in (('Frame',6.805,6.918,.416,.462),
                               ('Alu',6.918,6.94,.446,.476)):
        a=west.point(west.w+.231,-dw,low)
        b=front.point(-.235,-df,low)
        west.detail(mat,[a,b,(*b[:2],top),(*a[:2],top)])
    # Upper rear wall only. Trees cover the lower levels and the distant end.
    north.pane('Brick',6.247,north.w,3.457,7.666,.051)
    north.windows(7.429,8.736,4.488,4.973,2,False)
    eave(north,6.247,north.w+.038,5.995,.48)


def build(obj,component,h,batches):
    key=obj.name
    assert key in (CANOPY,TILES) and abs(h-HEIGHT[key])<.001
    assert obj['floors']==(3 if key==CANOPY else 2)
    ids=BASE[key]
    runs=list(zip(ids,ids[1:]+ids[:1]))
    assert set(runs)=={tuple(f.vertices[:2]) for f in obj.data.polygons if len(f.vertices)==4}
    paving=Pavement(obj)
    v=[p.co for p in obj.data.vertices]
    walls={i:Run(v[i],v[j],obj,component,paving) for i,j in runs}
    if key==CANOPY:
        selected=(18,13,15,12,11,5)
        strip(key,[walls[i] for i in selected],batches)
        for i in selected:
            panels(walls[i],h,i)
        commercial(walls,h)
    else:
        selected=(7,3,4)
        strip(key,[walls[7]],batches)
        partial(key,walls[3],batches,0,3.42)
        partial(key,walls[3],batches,3.72,0)
        partial(key,walls[4],batches,6.2,3.42)
        walls[7].masonry(h)
        house(walls)
    obj['front_grade_estimate']=True
    obj['profile']='gail_blue_canopy' if key==CANOPY else 'gail_blue_eaves'
    obj['street_walls']=len(selected)
