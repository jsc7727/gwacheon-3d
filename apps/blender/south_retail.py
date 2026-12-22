"""Two commercial buildings on Gwacheon-daero 2-gil.

Each local frame begins on the same long north-facing road. X increases
toward the viewer's right (west), Y toward the rear. The sales plans of
M Tower face the opposite way: 101 and the parking entrance are at right.
The plan determines the sequence of the setbacks; dimensions are fitted.
"""
from math import ceil, hypot, sin, pi
import numpy as np
from architecture import block

TERRACE, M = KEYS = ('B_11671','B_11831')
BASE = {
    TERRACE:(22,21,16,15,17,23,10,9,11,5,4,3,27,26),
    M:(13,9,8,4,3,5,31,29,28,25,23,22,21,17,15,14),
}
AXES = {
    TERRACE:(-.97820113,.20765969),
    M:(-.97832206,.20708924),
}
FLOORS = {TERRACE:(0.,5.14,9.84,14.4,18.96,23.52,28.1),
          M:(0.,5.01,9.55,13.98,18.41,22.84,27.25)}
LEVELS = {TERRACE:(9.84,28.1), M:(13.98,22.84,27.25)}
# Stepped roofs, keeping the full measured-in-plan roof zones on a single
# support each. The east core and the central landscaped deck nearly meet.
W, E, BACK = 12.96, -10.817, -4.7
L, R, SLOT = -6.13, .13, -3.67


def level_at(key,x,y):
    co,si=AXES[key]
    u,v=co*x+si*y,-si*x+co*y
    h=LEVELS[key]
    if key==M:
        return np.where(u>W,h[0],np.where((u<E)|(v<BACK),h[1],h[2]))
    return np.where((u>L)&(u<R)&(v<SLOT),h[0],h[1])


def shell(obj,component):
    """The bottom faces and their original edges survive verbatim."""
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    key=obj.name
    co,si=AXES[key]
    order=BASE[key]
    mesh=obj.data
    assert set(zip(order,order[1:]+order[:1]))=={
        tuple(f.vertices[:2]) for f in mesh.polygons if len(f.vertices)==4}
    xy=[tuple(mesh.vertices[i].co[:2]) for i in order]
    def local(i):
        a,b=xy[i]
        return co*a+si*b,-si*a+co*b
    def vertex(x,y):
        xy.append((co*x-si*y,si*x+co*y))
        return len(xy)-1
    def split(i,j,x):
        a,b=local(i)
        c,d=local(j)
        t=(x-a)/(c-a)
        assert 0<t<1
        return vertex(x,b+t*(d-b))
    def edges(ring):
        return zip(ring,ring[1:]+ring[:1])
    vertices=[(*v,0.) for v in xy]
    faces=[tuple(order.index(i) for i in f.vertices) for f in mesh.polygons if f.normal.z<-.99]
    indices={(i,0.):i for i in range(len(xy))}
    def index(i,z):
        if (i,z) not in indices:
            indices[i,z]=len(vertices)
            vertices.append((*xy[i],z))
        return indices[i,z]
    def walls(ring,b,t,cuts):
        for i,j in edges(ring):
            faces.append((index(i,b),index(j,b),index(j,t),
                          *(index(k,t) for k in reversed(cuts.get(i,()))),index(i,t)))
    roof=component('Roof')
    def cap(ring,z,mat):
        top=[Vector((*xy[i],z)) for i in ring]
        tris=tessellate_polygon([top])
        assert len(tris)==len(top)-2
        for f in tris:
            faces.append(tuple(index(ring[i],z) for i in f))
        roof(mat,[(obj.location.x+x,obj.location.y+y,z+.021) for x,y,_ in top],tris)
    full=list(range(len(order)))
    layers=[]
    if key==M:
        lo,mid,high=LEVELS[key]
        f=split(0,1,W)
        b=split(4,5,W)
        walls(full,0.,lo,{0:[f],4:[b]})
        cap([f,1,2,3,4,b],lo,'Paving')
        body=[0,f,b,*full[5:]]
        i=split(13,14,E)
        j=vertex(W,BACK)
        k=vertex(E,BACK)
        walls(body,lo,mid,{f:[j],13:[i]})
        cap([i,14,15,0,f,j,k],mid,'Paving')
        upper=[k,j,b,*full[5:14],i]
        walls(upper,mid,high,{})
        cap(upper,high,'Roof1')
        layers=[(full,0,3),(body,3,5),(upper,5,6)]
    else:
        lo,high=LEVELS[key]
        l=split(0,1,L)
        r=split(0,1,R)
        ll=vertex(L,SLOT)
        rr=vertex(R,SLOT)
        walls(full,0.,lo,{0:[l,r]})
        cap([l,r,rr,ll],lo,'Paving')
        upper=[0,l,ll,rr,r,*full[1:]]
        walls(upper,lo,high,{})
        cap(upper,high,'Roof1')
        layers=[(full,0,2),(upper,2,6)]
    runs=[(xy[i],xy[j],lower,upper,num) for ring,lower,upper in layers for num,(i,j) in enumerate(edges(ring))]
    mesh.clear_geometry()
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    return runs


class Face:
    def __init__(self,obj,component,paving,a,b):
        self.key=obj.name
        self.p=paving
        self.x,self.y=a[0]+obj.location.x,a[1]+obj.location.y
        self.w=hypot(b[0]-a[0],b[1]-a[1])
        self.c,self.s=(b[0]-a[0])/self.w,(b[1]-a[1])/self.w
        self.skin,self.trim,self.glass,self.detail,self.sign = [
            component(name) for name in ('Facade','Trim','Glazing','Detail','Sign')]
        self.z=FLOORS[obj.name]

    def xyz(self,x,y,z):
        return self.x+self.c*x-self.s*y,self.y+self.s*x+self.c*y,z

    def grade(self,x,d):
        return self.p(*self.xyz(x,-d,0)[:2])

    def panel(self,m,l,r,b,t,d,submit=None):
        if t-b>.003 and r-l>.003:
            (submit or self.skin)(m,[self.xyz(x,-d,z) for x,z in ((l,b),(r,b),(r,t),(l,t))])

    def box(self,m,l,r,b,t,d,e,submit=None):
        if t-b>.003 and r-l>.003 and e-d>.003:
            block(submit or self.trim,m,self.xyz,l,r,-e,-d,b,t)

    def base(self,m,l,r,top,d,submit=None):
        n=max(1,ceil((r-l)/.159))
        pts=[]
        for i in range(n+1):
            x=l+(r-l)*i/n
            pts.extend((self.xyz(x,-d,self.grade(x,d)-.022),self.xyz(x,-d,top)))
        (submit or self.skin)(m,pts,[(i,i+2,i+3,i+1) for i in range(0,n*2,2)])

    def signboard(self,text,m,bg,x,z,w,h,depth=.385,size=.65):
        from fieldwork import lettering
        l,r=x-w/2,x+w/2
        self.box(bg,l,r,z-h/2,z+h/2,depth-.12,depth,self.detail)
        self.box('Steel',l,r,z+h/2,z+h/2+.036,depth-.12,depth+.014,self.detail)
        lettering(self.sign,self.xyz,text,m,x,z,depth+.03,w-.21,h*size)

    def door(self,x,w):
        low=self.grade(x,.287)
        l,r=x-w/2,x+w/2
        self.base('Smoked',l,r,low+2.52,.225,self.glass)
        for u in (l,x,r):
            self.box('Steel',u-.037,u+.037,self.grade(u,.26)-.027,low+2.6,.154,.308)
        self.box('Alu',l,r,low+2.52,low+2.62,.168,.295)
        for u in (x-.121,x+.121):
            self.box('Alu',u-.022,u+.022,low+.862,low+1.679,.28,.357,self.detail)
            for z in (.889,1.64):
                self.box('Alu',u-.024,u+.024,low+z,low+z+.05,.218,.36,self.detail)
        n=round(w/.18)
        for i in range(n):
            a,b=l+i*w/n,l+(i+1)*w/n
            z=self.grade((a+b)*.5,.255)
            self.box('Graphite',a,b,z-.056,z+.024,.16,.32,self.detail)

    def awning(self,l,r,z,mat,striped=False):
        count=max(4,round((r-l)/.23))
        for j in range(count):
            a,b=l+j*(r-l)/count,l+(j+1)*(r-l)/count
            color='Ivory' if striped and j%2 else mat
            self.detail(color,[self.xyz(x,-d,k) for x,d,k in (
                (a,.26,z+.51),(a,1.196,z),(b,1.196,z),(b,.26,z+.51))])
            self.box(color,a,b,z-.182,z,1.18,1.222,self.detail)
        for u in (l+.08,r-.08):
            self.box('Graphite',u-.026,u+.026,z-.018,z+.018,.2,1.19,self.detail)

    def storefront(self,l,r,door=True):
        w=r-l
        count=max(1,round(w/1.43))
        h=self.z[1]
        self.base('Graphite',l,r,h,.054)
        for j in range(count):
            a=l+j*w/count
            b=l+(j+1)*w/count
            self.base('Pane3' if j%3 else 'Smoked',a+.032,b-.032,h-1.13,.091,self.glass)
            self.box('Steel',a-.029,a+.029,self.grade(a,.15)-.036,h-.07,.078,.171)
        self.box('Steel',l,r,2.81,2.88,.087,.175)
        self.box('Stone',l,r,h-1.12,h-.065,.084,.247)
        if door:self.door((l+r)/2,min(1.91,w*.65))

    def rail(self,l,r,z,d):
        n=max(1,round((r-l)/1.43))
        for i in range(n):
            x=l+i*(r-l)/n
            w=(r-l)/n
            self.panel('Pane2',x+.019,x+w-.019,z+.103,z+1.025,d,self.glass)
            self.box('Alu',x-.024,x+.024,z+.034,z+1.104,d-.039,d+.039)
        self.box('Alu',l,r,z+1.036,z+1.115,d-.042,d+.045)
        self.box('Graphite',l,r,z+.04,z+.125,d-.052,d+.049)

    def curtain(self,lo,hi,bays,light=False):
        w=self.w
        self.panel('Graphite',0,w,self.z[lo],self.z[hi],.051)
        for j in range(lo,hi):
            z,t=self.z[j:j+2]
            for i in range(bays):
                x=w*i/bays
                r=w*(i+1)/bays
                m=(('Pane1','Pane2','Pane0','Pane1') if light else ('Pane3','Pane0','Pane1','Pane0'))[(i*13+j+i*j)%4]
                self.panel(m,x+.021,r-.021,z+.054,t-.069,.081)
                self.panel('Steel' if self.key==TERRACE else 'Blue',x+.021,r-.021,z+.049,z+.863,.088)
                if (i*5+j*7+i*j)%17 in (0,1):
                    self.panel('Blind',x+.035,r-.035,t-.756,t-.073,.086,self.glass)
                if (i*3+j*13)%11==1 and r-x>.9:
                    a,b=x+.088,r-.09
                    for u in (a,b):self.box('Steel',u-.022,u+.022,z+1.11,z+2.18,.084,.14)
                    for u in (z+1.12,z+2.16):self.box('Steel',a,b,u-.021,u+.022,.084,.143)
                    self.glass('Smoked',[self.xyz(v,-d,k) for v,d,k in (
                       (a,.247,z+1.15),(b,.247,z+1.15),(b,.118,z+2.143),(a,.118,z+2.143))])
            for y in (z+.865,z+2.62):
                self.box('Graphite',0,w,y-.024,y+.024,.071,.127)
            self.box('Graphite',0,w,t-.061,t,.068,.164)
        for i in range(bays+1):
            x=i*w/bays
            self.box('Graphite',x-.031,x+.031,self.z[lo],self.z[hi],.067,.156)

    def cap(self,m='Alu'):
        self.box(m,0,self.w,self.z[-1]-.184,self.z[-1],-.16,.34)

    def back(self,lo,hi):
        w=self.w
        z,t=self.z[lo],self.z[hi]
        if not lo:
            self.base('Stone',0,w,t,.043)
        else:
            self.panel('Concrete',0,w,z,t,.044)
        if w>1.:
            n=max(1,round(w/3.73))
            for i in range(n):
                x=(i+.5)*w/n
                self.box('Zinc',x-.016,x+.016,z+.04,t-.05,.052,.081)
                for j in range(max(1,lo),hi):
                    u=self.z[j]
                    if w>2.21 and (i+j)%3!=1:
                        self.panel('Obsidian',x-.692,x+.692,u+1.33,u+2.68,.089)
                        self.panel('Pane0',x-.648,x+.648,u+1.38,u+2.63,.094)
                        self.box('Steel',x-.021,x+.021,u+1.38,u+2.64,.09,.145)
                        self.box('Curb',x-.712,x+.712,u+1.29,u+1.35,.05,.197)
            for j in range(lo+1,hi):
                self.box('Concrete',0,w,self.z[j]-.094,self.z[j]+.078,.049,.123)
        if hi==6:self.cap()


def terrace(f,lo,hi,side):
    w=f.w
    if lo==0 and side in (0,1):
        if side==0:
            ranges=(0.,.143,.284,.434,.512,.696,.842,1.)
            for j,(left,right) in enumerate(zip(ranges,ranges[1:])):
                a,b=left*w,right*w
                f.storefront(a,b)
                f.box('Earth' if j>=3 else 'Curb',a,a+.211,f.grade(a,.32)-.123,f.z[2],.137,.386)
            for word,fg,bg,j in [('정육공방','Frame','Crimson',0),('얌샘김밥','Frame','Green',1),
                                 ('다파농','Frame','Green',4),('행복약국','Frame','Crimson',6)]:
                l,r=ranges[j]*w+.24,ranges[j+1]*w-.075
                f.signboard(word,fg,bg,(l+r)/2,4.493,r-l,1.045,.382,.64)
                f.awning(l,r,3.29,bg,j==1)
            f.signboard('다파는농부','Frame','Green',w*.604,3.211,w*.168,.365,1.293,.71)
        else:
            for i in range(4):
                f.storefront(i*w/4,(i+1)*w/4,i in (1,2))
        n=round(w/1.52)
        f.curtain(1,2,n,True)
        f.box('Earth',0,w,f.z[2]-.784,f.z[2],.055,.398)
        if side==0:
            for j in (3,4,5,6):
                x=w*ranges[j]
                f.box('Earth',x-.147,x+.192,f.z[1]-.206,f.z[2],.053,.423)
                f.box('Clay',x-.137,x+.172,f.z[1]-.151,f.z[2]-.005,.423,.435)
            f.box('Curb',0,w*.508,8.88,9.91,.063,.534)
            for i in range(1,17):
                u=w*i/32
                f.box('Zinc',u-.012,u+.012,8.88,9.89,.534,.541)
            f.box('Earth',w*.51,w,8.855,9.896,.419,.495)
            for i in range(18,32):
                u=w*i/32
                f.box('Alu',u-.01,u+.01,8.949,9.796,.495,.506)
            f.signboard('너를,봄 헤어','Obsidian','Ivory',w*.296,8.198,6.71,.93,.419,.67)
        return
    if lo==2 and side in (0,1,2,3,4,5):
        # Glazed volumes flank a recessed outdoor terrace. Bands wrap
        # around the corner at different heights and terminate at the slot.
        n=4 if side==0 else 6 if side==5 else max(2,round(w/1.63))
        f.curtain(2,6,n,True)
        if side==2:
            f.rail(.04,w-.04,f.z[2]+.036,6.08)
            for j in (3,4):
                y=f.z[j]
                f.box('Curb',.011,w-.011,y-.203,y+.014,.03,1.18)
                f.rail(.11,w-.11,y+.007,1.09)
        else:
            for j in (2,3,4):
                y=f.z[j]
                start,end=.004,w-.004
                if side==4 and j==3:start=w*.201
                if side==4 and j==4:
                    end=w*.925
                    f.box('Sand',0,w*.335,y-.44,y+.3,.056,1.28)
                if side==5 and j==3:end=w*.77
                depth=.732 if j!=3 else 1.074
                f.box('Ivory',start,end,y-.454,y+.305,.144,depth)
                f.box('Curb',start,end,y+.31,y+.36,.165,depth+.035)
                for i in range(1,max(1,round((end-start)/1.51))):
                    x=start+(end-start)*i/max(1,round((end-start)/1.51))
                    f.panel('Zinc',x-.009,x+.009,y-.451,y+.3,depth+.003)
        if side==0:
            f.signboard('헤라매쓰 수학','Frame','Blue',.515*w,16.81,.879*w,1.11)
            f.signboard('VIOLIN VIOLA CELLO','Frame','Graphite',.5*w,21.47,.939*w,1.17,.409,.462)
        if side==4:
            f.signboard('서울행복내과의원','Frame','Green',.527*w,26.431,.784*w,1.42)
            f.signboard('진심을보는치과의원','Blue','PearlWhite',.529*w,21.285,.834*w,1.22)
            f.signboard('잉글리시아이','Frame','Violet',.569*w,16.427,.536*w,1.02)
        f.cap('Graphite')
        return
    f.back(lo,hi)


def mground(f):
    # The numbered units in the sales plan run from west to east. Photos
    # show 109 at the acute eastern corner, and the parking court at west.
    w=f.w
    cuts=[0,.237,.322,.407,.494,.574,.652,.686,.761,.838,.916,1.]
    for i,(u,v) in enumerate(zip(cuts,cuts[1:])):
        l,r=w*u,w*v
        if i==10:
            f.base('Obsidian',l,r,4.39,.116)
            f.box('Stone',l,r,3.905,5.02,.052,.353)
            f.box('Stone',l,l+.226,f.grade(l,.281)-.15,4.121,.021,.335)
            f.box('Stone',r-.206,r,f.grade(r,.281)-.15,4.121,.021,.335)
            for x in (l+.448,r-.448):
                z=f.grade(x,.347)
                f.box('Yellow',x-.054,x+.054,z-.11,z+.78,.294,.41,f.detail)
            continue
        f.storefront(l,r,i!=0)
        if i==0:
            f.door(r-1.46,1.69)
            f.box('Graphite',l,r,3.76,4.956,.172,.81)
        if i in (1,2,3,4,7,8):
            color={1:'Yellow',2:'Ivory',3:'Yellow',4:'Pane2',7:'Aqua',8:'Aqua'}[i]
            f.awning(l+.057,r-.071,3.124,color)
        if i==3:f.signboard('COMPOSE COFFEE','Yellow','Obsidian',(l+r)*.5,4.463,r-l-.018,1.034,.368,.61)
        if i in (7,8):
            f.box('Teal',l,r,3.778,4.55,.164,.291)
            f.box('Aqua',l,r,3.515,3.777,.164,.292)
        if i==8:f.signboard('GS25','Frame','Teal',(l+r)*.5,4.375,r-l-.02,1.058,.38,.736)
        f.box('Graphite',l-.057,l+.127,f.grade(l,.273)-.051,5.024,.049,.305)
    f.box('Graphite',0,w,4.951,5.042,.062,.365)
    for x in (.65*w,.719*w):
        f.box('Steel',x-.048,x+.048,2.91,3.413,.266,.583)
    # Horizontal glass hood at the entry to the circulation core.
    f.box('Wave',.638*w,.704*w,3.012,3.084,.284,1.344)
    f.box('Alu',.637*w,.705*w,2.966,3.094,1.326,1.385)
    f.box('Stone',.645*w,.651*w,f.grade(.65*w,.32)-.051,3.012,.123,.372)


def mtower(f,lo,hi,side):
    w=f.w
    if lo==0 and side==0:
        mground(f)
        f.curtain(1,3,29)
        f.signboard('제이엘 태권도','Frame','Blue',w*.753,6.98,w*.184,1.77,.315,.721)
        f.signboard('유치부','Yellow','Navy',w*.714,8.457,w*.101,.81)
        f.signboard('다이어트','Frame','Navy',w*.808,8.457,w*.081,.81)
        f.signboard('ART-STAR 미술','Yellow','Brick',w*.52,8.41,w*.17,1.05,.362,.657)
        f.signboard('프랜스영어학원','Graphite','Frame',w*.17,11.43,w*.195,1.34)
        f.signboard('하늘목교회','Obsidian','PearlWhite',w*.49,11.722,w*.129,1.16)
        f.signboard("JOY'S ENGLISH",'Frame','Blue',w*.626,10.926,w*.131,1.47,.366,.41)
        f.box('Graphite',w*.842,w,13.641,13.994,.061,.38)
        f.rail(w*.842+.016,w-.049,13.995,.131)
        return
    if lo==3 and side==0:
        f.curtain(3,5,24)
        f.signboard('유투엠 수학학원','Teal','Frame',w*.162,20.76,w*.312,2.37,.317,.424)
        f.signboard('다옴 독서논술','Obsidian','Frame',w*.657,15.47,w*.156,1.15)
        f.signboard('금정 수학','Frame','Blue',w*.865,16.49,w*.163,1.06)
        f.signboard('뉴욕피아노','Frame','Graphite',w*.818,20.917,w*.194,1.19)
        f.rail(.06,w-.06,f.z[5]+.02,.177)
        return
    if lo==5 and side==0:
        f.curtain(5,6,16,True)
        f.signboard('한피아노음악학원','Frame','Blue',w*.364,25.759,w*.455,1.24,.294,.549)
        f.cap('Graphite')
        return
    if lo==0 and side==1:
        f.back(lo,hi)
        for i in range(5):
            z=f.z[2]+i*.72
            f.box('Graphite',0,w,z,z+.056,.063,.128)
        return
    if (lo==0 and side>=12) or (lo==3 and side>=11) or (lo==5 and side==11):
        # The chamfer and rear bends follow the cadastral segments.
        if lo==0:
            f.storefront(0,w,side==14)
        f.curtain(max(1,lo),hi,max(2,round(w/1.48)))
        if lo==0 and side==14:
            f.signboard('유투엠 수학학원','Frame','Blue',w*.62,10.66,w*.552,1.399)
        if lo==5:f.cap('Graphite')
        elif lo==3:f.rail(.07,w-.07,f.z[5]+.018,.188)
        return
    if lo==3 and side==1:
        f.curtain(3,5,8)
        return
    if lo==5 and side in (1,12):
        f.curtain(5,6,9,True)
        f.cap('Graphite')
        return
    f.back(lo,hi)


def build(obj,component,h,batches):
    from frontage_grade import Pavement
    key=obj.name
    assert key in KEYS and abs(h-FLOORS[key][-1])<.001 and obj['floors']==6
    pavement=Pavement(obj)
    for slot in list(batches):
        if slot[0]==key and slot[1] in ('Facade','Trim','Glazing','Equipment','Entry','Roof','Detail','Sign','Aerial'):
            del batches[slot]
    runs=shell(obj,component)
    for a,b,lo,hi,i in runs:
        f=Face(obj,component,pavement,a,b)
        (terrace if key==TERRACE else mtower)(f,lo,hi,i)
    obj['profile']='terrace_one' if key==TERRACE else 'm_tower'
    obj['reviewed_front']='north and west' if key==TERRACE else 'north and east'
    obj['retail_levels_m']=list(LEVELS[key])
    obj['street_walls']=max(2,obj.get('street_walls',0))
