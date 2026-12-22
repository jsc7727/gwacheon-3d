"""RFHIC street level. Retain rfhic.wing, the GIS shell and all roof tiers."""
from math import ceil,hypot,cos,sin,pi
from pathlib import Path

from frontage_grade import Pavement
from south_retail import Face

KEY='B_12307'
MAIN=((754.430,326.404),(700.836,326.296))
SHOPS=((689.273,325.706),(668.766,325.592))
GARAGE=((689.801,301.410),(689.669,325.326))
BRIDGE=((700.886,301.433),(689.801,301.410))
# Image-based quarter-span allocation. Looking south, the shop on the left
# is east of the previous mounting point. The original zinc drip projects
# 1.14 m, hiding the top of the letters at 1.04 m. Move the GS25 assembly
# out from the wall plane, without changing letter size, Z or the drip.
LATERAL=tuple((a-b)/4 for a,b in zip(*SHOPS))
NORMAL=(-LATERAL[1]/hypot(*LATERAL),LATERAL[0]/hypot(*LATERAL))
OUTSET=.22
SHIFT=tuple(x+OUTSET*n for x,n in zip(LATERAL,NORMAL))


def authored_signs():
    """Read the original text mesh, avoiding a font-dependent re-tessellation."""
    import bpy
    source=Path(__file__).resolve().parent/'Gwacheon-Real.blend'
    with bpy.data.libraries.load(str(source),link=False) as (_,loaded):
        loaded.objects=[KEY+'_Sign_Navy']
    old=loaded.objects[0]
    assert old and old['buildingId']==KEY and old['layer']=='Sign'
    verts=[tuple(v.co) for v in old.data.vertices]
    faces=[tuple(f.vertices) for f in old.data.polygons]
    bpy.data.objects.remove(old,do_unlink=True)
    return verts,faces


def align_shops(batches):
    verts,faces=authored_signs()
    low=[i for i,p in enumerate(verts) if p[2]<5]
    assert 0<len(low)<len(verts) and all(3.6<verts[i][2]<4.5 for i in low)
    center=.5*(min(verts[i][0] for i in low)+max(verts[i][0] for i in low))
    depths=[sum((v-a)*n for v,a,n in zip(verts[i],SHOPS[0],NORMAL)) for i in low]
    depth=.5*(min(depths)+max(depths))
    # A future re-run on an integrated city must not move an already fitted sign.
    if abs(center-679.0195)<.16:
        assert abs(depth-1.04)<.005,'Unexpected original GS25 depth'
        dx,dy=SHIFT
    else:
        assert abs(center-679.0195-SHIFT[0])<.16,'Unexpected GS25 mounting point'
        if abs(depth-1.04)<.005:
            dx,dy=(OUTSET*n for n in NORMAL)
        else:
            assert abs(depth-1.04-OUTSET)<.005,'Unexpected GS25 depth'
            dx,dy=0.,0.
    for i in low:
        x,y,z=verts[i]
        verts[i]=(x+dx,y+dy,z)
    batches[KEY,'Sign','Navy']=verts,faces


class Wall(Face):
    def __init__(self,edge,pavement,component):
        (x,y),(u,v)=edge
        self.x,self.y=x,y
        self.w=hypot(u-x,v-y)
        self.c,self.s=(u-x)/self.w,(v-y)/self.w
        self.p=pavement
        self.skin,self.trim,self.glass,self.detail,self.sign=(
            component(layer) for layer in ('Facade','Trim','Glazing','Detail','Sign'))

    def grade(self,x,d):
        return self.p(*self.xyz(x,-d,0)[:2],clip=False)

    def grid(self,n,top,d=.209):
        for i in range(n+1):
            x=.08+(self.w-.16)*i/n
            self.box('Obsidian',x-.036,x+.036,self.grade(x,d)-.027,top,.142,d+.094)
        for z in (.919,2.786,top-.126):
            self.box('Steel',.06,self.w-.06,z,z+.063,.128,d+.066)
        self.box('Graphite',.04,self.w-.04,top-.06,top,.153,d+.118)


def seat_glazing(batches,pavement):
    """Conform the existing tall front panes, without touching upper lights."""
    verts,faces=batches[KEY,'Facade','Pane3']
    points=[]
    cells=[]
    for f in faces:
        a,b,c,d=[verts[i] for i in f]
        # Opening() uses a 120 mm sill at the ordinary ground level.
        # The glass link has a different sill and remains in place.
        if abs(a[2]-.12)>.002 or abs(b[2]-.12)>.002 or min(a[1],b[1])<300.98:
            new=len(points)
            points.extend((a,b,c,d))
            cells.append((new,new+1,new+2,new+3))
            continue
        n=ceil(hypot(a[0]-b[0],a[1]-b[1])/.149)
        for i in range(n+1):
            x=a[0]+(b[0]-a[0])*i/n
            y=a[1]+(b[1]-a[1])*i/n
            j=len(points)
            points.extend(((x,y,pavement(x,y,clip=False)-.021),(x,y,c[2])))
            if i:cells.append((j-2,j,j+1,j-1))
    batches[KEY,'Facade','Pane3']=points,cells
    # Fit the lower rings of the aluminium column jackets to the pavement.
    verts,_=batches[KEY,'Elevation','Alu']
    for i,(x,y,z) in enumerate(verts):
        if y>301 and abs(z)<.0001 and x>700:
            verts[i]=(x,y,pavement(x,y,clip=False)-.035)


def main_lobby(f):
    f.grid(34,4.704)
    # The entrance occupies the eastern run behind the slatted soffit.
    for j in range(35):
        x=.08+(f.w-.16)*j/34
        f.box('Steel',x-.029,x+.029,4.93,12.028,.154,.353)
    for z in (6.32,9.24,10.842):
        f.box('Graphite',.07,f.w-.07,z,z+.043,.145,.355)
    for j in range(10):
        d=.194+j*.139
        f.box('Alu',.07,f.w-.07,4.634,4.715,d,d+.043,f.detail)
    for i in range(20):
        x=1.146+2.658*i
        f.box('Light',x-.107,x+.107,4.615,4.657,.814,.937,f.detail)
    for x in (8.72,10.66):
        f.door(x,1.91)
        f.box('Graphite',x-.97,x+.97,f.grade(x,.215)+2.6,3.826,.128,.228)
        f.panel('Pane3',x-.905,x+.905,f.grade(x,.212)+2.68,3.745,.235,f.glass)
    f.box('Frame',6.834,12.54,3.837,4.041,.218,1.731)
    for x in (6.834,12.53):
        f.box('Alu',x-.066,x+.066,f.grade(x,.23)-.02,3.84,.133,.322)
    # Stronger silver profiles on the photographed eastern bank of fins.
    for j in range(21):
        x=.647+j*.744
        f.box('Frame',x-.033,x+.033,4.93,12.031,.368,.797)
        f.box('Steel',x-.02,x+.02,4.95,12.019,.351,.382)


def shops(f):
    from fieldwork import lettering
    mid=f.w/2
    f.grid(13,3.669)
    # Original upper bevelled panes and logo mesh stay in place. The fascia
    # follows the two addresses instead of covering the full annex with GS25.
    # Extend the fascia return to the wall, then move the face and both
    # coloured strips by precisely the same normal distance as the letters.
    f.box('Frame',0,mid,3.669,4.485,.885,.951+OUTSET)
    f.box('Frame',0,mid,3.669,4.485,.951+OUTSET,.971+OUTSET)
    for l,r in ((.016,mid/2-1.43),(mid/2+1.43,mid-.012)):
        f.box('Aqua',l,r,3.893,4.161,.973+OUTSET,.995+OUTSET)
        f.box('Teal',l,r,4.158,4.186,.974+OUTSET,.997+OUTSET)
    f.box('Navy',mid,f.w,3.657,4.488,.954,1.184)
    lettering(f.sign,f.xyz,'PARIS BAGUETTE','Frame',mid*1.5,4.043,1.241,8.921,.592)
    f.box('Alu',0,f.w,4.491,4.536,.921,1.241)
    for x in (5.57,15.523):
        f.door(x,1.98)
    for i in range(13):
        x=.091+(f.w-.182)*(i+.5)/13
        f.box('Light',x-.088,x+.088,3.615,3.663,.656,.827,f.detail)
    for z in (.479,.531):
        f.box('Aqua',.167,mid-.051,z,z+.024,.18,.231,f.detail)
    for i in range(6):
        x=mid+.314+i*(mid-.623)/5
        f.box('Navy',x-.037,x+.037,f.grade(x,.285)-.034,3.639,.133,.351)


def garage(f):
    from fieldwork import lettering
    # Recess and lane are represented in elevation only. The apron and the
    # wall under the bridge remain the original non-drivable collision shape.
    l,r=9.22,15.962
    f.grid(15,3.701)
    f.base('Obsidian',l,r,3.4,.4)
    for x in (l,r):
        f.box('Concrete',x-.186,x+.186,f.grade(x,.489)-.022,3.855,.287,.608)
        for j in range(4):
            z=.171+j*.3
            f.box('Yellow',x-.127,x+.127,z,z+.141,.607,.628)
    f.box('Graphite',l-.221,r+.221,3.207,3.878,.328,.674)
    f.box('Blue',l+.162,l+.722,3.255,3.815,.676,.702)
    lettering(f.sign,f.xyz,'P','Frame',l+.441,3.538,.741,.37,.403)
    lettering(f.sign,f.xyz,'IN','Frame',r-1.123,3.542,.716,.811,.369)
    for j in range(12):
        f.box('Steel',l+.36,r-.36,2.868+j*.026,2.88+j*.026,.401,.434)


def build(obj,component,h,batches):
    assert obj.name==KEY and obj['floors']==12 and abs(h-60.95)<.001
    anchors=[(v.co.x+obj.location.x,v.co.y+obj.location.y) for v in obj.data.vertices if abs(v.co.z)<.001]
    assert all(min(hypot(a-x,b-y) for x,y in anchors)<.003
               for edge in (MAIN,SHOPS,GARAGE,BRIDGE) for a,b in edge)
    p=Pavement(obj)
    align_shops(batches)
    seat_glazing(batches,p)
    main_lobby(Wall(MAIN,p,component))
    shops(Wall(SHOPS,p,component))
    garage(Wall(GARAGE,p,component))
    bridge=Wall(BRIDGE,p,component)
    # Mullions follow the glass link only. Do not run new posts to street level.
    for j in range(8):
        x=.131+(bridge.w-.262)*j/7
        bridge.box('Steel',x-.038,x+.038,4.45,12.318,.13,.273)
    obj['rfhic_front_grade_estimated']=True
