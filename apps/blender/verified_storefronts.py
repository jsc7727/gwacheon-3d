"""Two identified street elevations. Measurements are visual estimates in metres.

Only the long southwest wall of Notting Hill A and the north wall of the
gallery are eligible. The adjacent wing, other buildings and roofs retain
their original geometry. See packages/gis/verified-storefronts.json.
"""
from math import cos, pi, sin

from architecture import block
from fieldwork import lettering


def applies(key, normal, width, mid):
    if key == 'B_10651':
        return normal.y > .99 and 20.25 < width < 20.35 and mid.y > 7.5
    if key == 'B_11251':
        return (-.64 < normal.x < -.59 and -.82 < normal.y < -.75
                and 18.86 < width < 18.96 and mid.x < -5 and mid.y < -2.5)
    return False


class Front:
    def __init__(self, component, wall, width):
        # The gallery's east end is on the left when viewed from the road.
        self.w = width
        self.at = lambda x,y,z: wall(x-width/2, y, z)
        self.skin, self.trim, self.sign = (component(k) for k in ('Facade','Trim','Sign'))

    def face(self, mat, a, b, low, high, d):
        self.skin(mat, [self.at(x,-d,z) for x,z in
                        ((a,low),(b,low),(b,high),(a,high))])

    def box(self, mat, a,b,low,high,near,far):
        block(self.trim, mat, self.at, a,b,-far,-near,low,high)

    def text(self, text, mat, x,z,d,w,h):
        lettering(self.sign,self.at,text,mat,x,z,d,w,h)

    def handle(self,x,z1,z2,base):
        self.box('Alu',x-.021,x+.021,z1,z2,base+.047,base+.087)
        for z in (z1+.043,z2-.073):
            self.box('Steel',x-.014,x+.014,z,z+.031,base,base+.052)

    def panes(self,a,b,lo,hi,n,frame,glass,base=.14):
        """Separate jambs, glazing, divider profiles and bottom track."""
        self.face('Shade',a,b,lo,hi,base-.008)
        self.box(frame,a,b,lo,lo+.067,.055,base+.058)
        self.box(frame,a,b,hi-.067,hi,.055,base+.058)
        s=(b-a-.078)/n
        for i in range(n+1):
            x=a+.039+i*s
            d=.039 if i in (0,n) else .026
            self.box(frame,x-d,x+d,lo+.067,hi-.067,.055,base+.053)
            if i<n:
                self.face(glass,x+d,x+s-(.039 if i==n-1 else .026),
                          lo+.069,hi-.069,base+.008)
        self.box('Alu',a,b,lo-.035,lo,.038,base+.078)


def _record(b,x,z,r):
    # Half of a vinyl record projects above the shop's arched awning.
    def arc(radius,out):
        return [b.at(x+radius*cos(i*pi/48),-out,z+radius*sin(i*pi/48))
                for i in range(49)]

    def disc(mat,radius,d):
        b.trim(mat,[b.at(x,-d,z)]+arc(radius,d),[(0,i,i+1) for i in range(1,49)])

    def strip(mat,p,q):
        b.trim(mat,p+q,[(i,i+49,i+50,i+1) for i in range(48)])

    disc('Obsidian',r,.288)
    strip('Graphite',arc(r,.288),arc(r,.091))
    for i in range(8):
        radius=r*(.43+.074*i)
        strip('Graphite',arc(radius,.298),arc(radius+.009,.298))
    disc('Rose',r*.367,.309)
    disc('Obsidian',.057,.316)


def _awning(b,l,r):
    """Thin arched sheet and its rolled metal front edge."""
    def level(x):
        return 3.04+.48*(1-((x-(l+r)/2)/((r-l)/2))**2)

    # Shared endpoint coordinates give the front fascia a continuous bow.
    def arch(a,c,base,outer,low,top):
        def frame(x,y,z):
            height=level(a)+(x-a)/(c-a)*(level(c)-level(a))
            return b.at(x,y,height+z+.106*y)
        block(b.trim,'Clay',frame,a,c,-outer,-base,low,top)
    for i in range(24):
        a=l+(r-l)*i/24
        c=l+(r-l)*(i+1)/24
        arch(a,c,.041,.981,-.051,0)
        arch(a,c,.98,1.041,-.167,.015)
    for x in (l+.084,r-.084):
        b.box('Graphite',x-.025,x+.025,2.817,2.902,.074,.892)


def _lamp(b,x,z):
    # Turn the globe in its wall frame. The mounting base intersects only
    # the back of the globe.
    b.box('Steel',x-.084,x+.084,z-.075,z+.075,.06,.208)
    p=[b.at(x,-.235,z-.14)]
    for j in range(1,8):
        angle=pi*(j/8-.5)
        for i in range(16):
            phase=i*pi/8
            p.append(b.at(x+.14*cos(angle)*cos(phase),
                          -.235+.14*cos(angle)*sin(phase),z+.14*sin(angle)))
    p.append(b.at(x,-.235,z+.14))
    cells=[]
    for i in range(16):
        a,c=i+1,(i+1)%16+1
        cells.extend([(0,c,a),(len(p)-1,a+96,c+96)])
        for j in range(6):
            u,v=a+16*j,c+16*j
            cells.append((u,v,v+16,u+16))
    b.trim('Frame',p,cells)


def _gallery(b,h):
    w=b.w
    b.face('Graphite',0,w,.008,h,.05)
    for j in range(1,13):
        z=j*.48
        b.box('Obsidian',0,w,z-.013,z+.011,.046,.081)
        b.face('Steel',0,w,z+.011,z+.029,.079)
    b.box('Clay',-.055,w+.055,h-.128,h,.017,.374)
    b.box('Earth',-.039,w+.039,h-.164,h-.126,.027,.293)
    for x in (.429,w-.429):
        _lamp(b,x,h-.742)

    # Record, display window, cream signboard and central doors in the
    # proportions read off the two panoramas.
    l,r=.05*w,.22*w
    b.panes(l,r,.14,3.006,3,'Obsidian','Smoked')
    b.box('Obsidian',l,r,2.413,2.497,.095,.21)
    _record(b,(l+r)/2,3.49,(r-l)*.469)
    _awning(b,l-.119,r+.119)
    a,c=.25*w,.36*w
    b.box('Frame',a,c,.283,3.314,.055,.154)
    b.box('Alu',a,c,.232,.282,.067,.192)
    b.text('JUNK GALLERY','Obsidian',(a+c)/2,2.974,.182,(c-a)*.87,.196)
    a,c=.39*w,.53*w
    b.box('Earth',a-.035,c+.035,.037,3.355,.047,.248)
    b.box('Brick',a,c,.045,3.335,.24,.333)
    b.panes(a+.168,c-.168,.14,3.144,2,'Alu','Pane3',.356)
    cx=(a+c)/2
    for x in (cx-.116,cx+.116):
        b.handle(x,.736,1.633,.371)
    # A gap between the two words keeps lettering clear of the centre stile.
    b.text('JUNK','Frame',cx-.475,1.913,.385,.673,.2)
    b.text('GALLERY','Frame',cx+.572,1.913,.385,.976,.2)
    b.box('Wave',a-.114,c+.114,3.467,3.514,.058,.961)
    for x in (a+.152,c-.152):
        b.box('Alu',x-.023,x+.023,3.418,3.466,.051,.943)
        b.box('Steel',x-.032,x+.032,3.355,3.652,.047,.176)

    # June configuration. The smaller red opening in April was replaced.
    a,c=.59*w,.98*w
    b.box('Ochre',a-.032,c+.032,.062,3.482,.057,.171)
    b.box('Yellow',a,c,.082,3.462,.161,.34)
    join=a+.708*(c-a)
    b.panes(a+.187,join,.183,3.26,6,'Obsidian','Smoked',.366)
    pitch=(join-a-.187-.078)/6
    for j in range(1,6):
        x=a+.226+j*pitch
        for z in (.467,1.621,2.78):
            b.box('Steel',x-.016,x+.016,z,z+.131,.413,.45)
    b.panes(join,c-.203,.183,3.26,2,'Obsidian','Smoked',.366)
    center=(join+c-.203)/2
    for x in (center-.12,center+.12):
        b.handle(x,.62,2.545,.39)


def _guard(b,a,c,lo):
    for z in (lo+.045,lo+.861):
        b.box('Frame',a-.072,c+.072,z,z+.044,.367,.424)
    for x in (a,c):
        for z in (lo+.053,lo+.844):
            b.box('PearlWhite',x-.025,x+.025,z,z+.046,.04,.397)
    n=max(1,round((c-a)/.128))
    for j in range(n+1):
        x=a+(c-a)*j/n
        d=.022 if j in (0,n) else .012
        b.box('Frame',x-d,x+d,lo+.089,lo+.861,.379,.408)


def _notting_hill(b,h):
    w=b.w
    # Horizontal ashlar coursing. Frame and PearlWhite share a light
    # mineral finish and avoid false brick joints on the visible slabs.
    b.face('Concrete',0,w,.005,h,.038)
    rows=max(1,round(h/.428))
    course=(h-.074)/rows
    for j in range(rows):
        z=.008+j*course
        for i in range(14):
            a=w*i/14
            c=w*(i+1)/14
            b.face('Frame' if (i*3+j)%13==0 else 'PearlWhite',
                   a+.006,c-.006,z,z+course-.014,.058)
    b.box('PearlWhite',0,w,h-.069,h,.034,.141)

    # Garage gate: four separate leaves and one continuous dark lintel.
    l,r=.23*w,.77*w
    b.box('Graphite',l,r,.025,3.055,.041,.359)
    b.box('Obsidian',l+.134,r-.134,.096,2.437,.352,.397)
    b.text('NOTTING HILL','Frame',w/2,2.744,.389,4.073,.337)
    b.text('OUT','Frame',l+.861,2.736,.389,.702,.203)
    b.text('IN','Frame',r-.763,2.736,.389,.54,.203)
    pitch=(r-l-.366)/4
    for i in range(4):
        a=l+.183+i*pitch
        b.box('Earth',a+.023,a+pitch-.023,.124,2.401,.38,.432)
        for j in range(15):
            z=.148+j*.149
            b.face('Bark' if (j+2*i)%7==0 else 'Earth',
                   a+.052,a+pitch-.052,z,z+.134,.445)
            b.face('Stone',a+.052,a+pitch-.052,z+.134,z+.149,.442)
            if (i+j)%3==1:
                b.face('Bark',a+.12,a+pitch-.435,z+.073,z+.081,.454)
            elif (i+j)%3==0:
                b.face('Bark',a+.48,a+pitch-.171,z+.028,z+.033,.454)
        for x in (a+.046,a+pitch-.046):
            b.box('Graphite',x-.021,x+.021,.137,2.412,.423,.458)

    # The two short openings interrupt the taller rhythm of the middle floor.
    for s,span,small in ((.102,.116,False),(.305,.121,False),(.487,.058,True),
                         (.601,.058,True),(.829,.128,False)):
        low=5.167 if small else 3.803
        a,c=w*(s-span/2),w*(s+span/2)
        b.panes(a,c,low,6.104,1 if small else 2,'Frame','Pane1',.143)
        b.box('PearlWhite',a-.08,c+.08,low-.103,low-.038,.047,.273)
    span=min(2.445,h-7.284)
    for s in (.141,.38,.62,.859):
        a=w*s-span/2
        c=a+span
        b.panes(a,c,7.067,7.067+span,2,'Frame','Pane2',.146)
        _guard(b,a,c,7.08)


def facade(key,component,wall,width,h,count,normal,mid):
    if not applies(key,normal,width,mid):
        return False
    b=Front(component,wall,width)
    if key=='B_10651':
        assert count==1
        _gallery(b,h)
    else:
        assert count==3
        _notting_hill(b,h)
    return True
