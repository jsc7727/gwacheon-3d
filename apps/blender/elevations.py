"""Directional elevation studies. Measured footprint edges define every wall frame."""
from math import atan2, degrees, pi, sin, cos

import rfhic
from architecture import block
from fieldwork import lettering, louvre

HOMES={'ortus','rio','lav','skyterrace','grande','lin','jade','fore'}


def bearing(normal):
    return round(degrees(atan2(-normal.x,-normal.y)))%360


def applies(style,normal,width,mid):
    if width<2.55:return False
    angle=bearing(normal)
    if style in HOMES:
        if style=='lin':return normal.x<-.42 or normal.y>.55
        if style=='skyterrace':return normal.y>.5 or normal.x<-.65
        if style=='fore':return normal.y>.5
        return normal.y>.52
    if style=='mega':return normal.x<-.7 and width>7
    if style=='dtech':return 198<=angle<=224
    if style=='iplex':return angle in (199,112)
    if style=='pearl':return width>=8
    if style=='groundV':return angle in (144,234,54,324)
    if style=='rfhic':return True
    if style=='pentaWest':return True
    if style=='kotiti':return angle in (165,75,280) and width>25
    if style=='etower':return angle in (197,107)
    if style=='sangsang':return normal.y>.72 and width>12
    return normal.y>.8 and width>5


class Bay:
    def __init__(self,key,component,wall,width,height,count,normal,mid):
        self.key=key
        self.skin=component('Facade')
        self.trim=component('Elevation')
        self.sign=component('Sign')
        self.wall=wall
        self.w=width
        self.l,self.r=-width/2,width/2
        self.h=height
        self.n=count
        self.floor=height/count
        self.mid=mid
        self.angle=bearing(normal)

    def box(self,mat,x0,x1,z0,z1,back=.04,front=.22):
        if x1>x0 and z1>z0:
            block(self.trim,mat,self.wall,x0,x1,-front,-back,z0,z1)

    def face(self,mat,x0,x1,z0,z1,d=.05):
        if x1>x0 and z1>z0:
            self.skin(mat,[self.wall(x,-d,z) for x,z in ((x0,z0),(x1,z0),(x1,z1),(x0,z1))])

    def text(self,text,mat,x,z,depth,w,h):
        lettering(self.sign,self.wall,text,mat,x,z,depth,w,h)

    def opening(self,x,w,z,t,mat,d,parts=1):
        # Aperture reveal, dark mullions, sill drip and upper frame.
        l=x-w*.5
        r=x+w*.5
        self.face('Shade',l-.08,r+.08,z-.07,t+.06,d)
        for j in range(parts):
            self.face(mat,l+w*j/parts+.026,l+w*(j+1)/parts-.026,z+.03,t-.04,d+.012)
        self.box('Zinc',l-.11,r+.11,z-.1,z-.036,d-.03,d+.135)
        self.face('Steel',l-.075,r+.075,t-.014,t+.05,d+.045)

    def railing(self,l,r,z,depth):
        for dz in (.18,.91,1.06):
            self.box('Steel',l,r,z+dz,z+dz+.041,depth-.045,depth+.02)
        n=max(1,round((r-l)/.76))
        for j in range(n+1):
            x=l+(r-l)*j/n
            self.box('Zinc',x-.025,x+.025,z,z+1.085,depth-.045,depth+.02)

    def render(self,spec):
        style=spec['style']
        if style=='rfhic':
            rfhic.wing(self)
            return
        self.face('PearlWhite',self.l,self.r,0,self.h,.028)
        self.box('Frame',self.l,self.r,self.h-.18,self.h+.19,-.12,.19)
        if style in HOMES:self.housing(style,spec.get('sign'))
        elif style in ('jadeRetail','community'):self.centre(style)
        elif style in ('pearl','kotiti'):self.screen(style)
        else:self.commercial(style)

    def housing(self,style,number):
        l,r,w,h,n,s=self.l,self.r,self.w,self.h,self.n,self.floor
        k=self.key
        x=self.mid.x
        # The narrow ends of these blocks have very few, often no, openings.
        end=(style=='ortus' and self.angle==135 and x<-17 or
             style=='rio' and self.angle==180 and
             ((k=='B_12458' and self.mid.y>15) or (k=='B_12463' and x<-19)) or
             style=='grande' and self.angle==135 and x<-18 or
             style=='lav' and self.angle==118 and x<-18 or
             style=='lin' and self.angle==135 and x<-21)
        base=min(s*3,h*.16)
        self.face('Stone',l,r,0,base,.05)
        self.box('Zinc',l,r,base-.08,base,.045,.15)
        if end:
            if style=='grande':
                self.face('Zinc',l,r,base+s*2,h-.22,.063)
                for j in range(5,n):
                    self.face('Frame',l,r,j*s,j*s+.24,.085)
            if style=='rio':
                for j in range(1,n):
                    for i in range(4):
                        a=l+.71+i*w*.236+(j%2)*.55
                        self.face('Zinc',a,a+.052,j*s+.22,j*s+s*.94,.079)
            if style in ('ortus','lav'):
                for j in (n//3,2*n//3,n-2):
                    self.face('Concrete',l,r,j*s,(j+.74)*s,.056)
            if number:
                self.text(number,'Graphite',0,base+s*1.4,.194,w*.58,1.56)
            return
        if style=='skyterrace':
            # Recessed strips sit behind the outer precast slab edges. The
            # north and west wings have different intervals and alignments.
            stagger=2 if self.angle in (67,157) else 0
            slots=[j for j in (6+stagger,14+stagger,22+stagger,30+stagger) if j<n-1]
            facade='Concrete' if w<9 else 'PearlWhite'
            bays=max(1,round(w/3.28))
            for floor in range(n):
                z=floor*s
                if floor in slots:
                    self.face('Shade',l,r,z,z+s,.076)
                    for i in range(bays):
                        a=l+(i+.5)*w/bays
                        self.opening(a,min(1.75,w/bays*.6),z+.13,z+2.32,'Pane3',.12,2)
                    self.box('Frame',l,r,z-.21,z,.07,1.32)
                    self.box('Steel',l,r,z+s-.17,z+s,.07,1.23)
                    self.railing(l+.1,r-.1,z,1.16)
                else:
                    tone='Alu' if floor<slots[0] and floor%2 else facade
                    self.box(tone,l,r,z,z+s-.028,.04,.88)
                    for i in range(bays):
                        a=l+(i+.5)*w/bays
                        self.opening(a,1.17 if i%2 else .89,z+1.03,z+2.24,'Pane3',.913,2 if i%2 else 1)
            self.box('Frame',l,r,h-.16,h+.14,.1,1.39)
            return
        if style=='fore':
            self.face('Concrete',l,r,base,h-.2,.049)
            if x<0 and w>7 and w<12:
                self.face('Frame',l,r,base,h-.2,.061)
                self.face('Ochre',l+.74,l+.99,base,h-.25,.081)
                for j in range(4,n):
                    self.opening(r-.8,.67,j*s+.92,j*s+2.27,'Pane3',.095)
            else:
                columns=max(2,round(w/3.23))
                for j in range(3,n):
                    for i in range(columns):
                        a=l+i*w/columns
                        self.face('Graphite' if i%3==1 else 'Alu',a+.09,a+w/columns-.09,j*s+.09,(j+1)*s-.09,.077)
                        if i%4!=1:
                            self.opening(a+w/(2*columns),w/columns-.44,j*s+.91,j*s+2.37,'Pane0',.11,2)
            if k=='B_12361':
                louvre(self.trim,self.wall,l+.1,r-.1,3.25,6.65,.18)
                self.box('Frame',l,r,6.65,7.02,.09,.42)
            return

        count=max(1,round(w/2.88))
        spacing=w/count
        for j in range(count):
            a=l+j*spacing
            b=a+spacing
            mid=(a+b)*.5
            shaft=(j==count-1 and count>1)
            mat='PearlWhite'
            if style=='jade':
                mat=['PearlWhite','Rose','Graphite','Clay','Frame'][j%5] if w>8 else 'Concrete'
            elif style=='rio':
                mat='Zinc' if shaft else ('Frame' if j%3 else 'Alu')
            elif style=='lin':
                mat='Graphite' if j%2 else 'Alu'
            elif style=='grande':
                mat='Zinc' if shaft else 'PearlWhite'
            elif shaft:
                mat='Concrete'
            self.face(mat,a,b,base,h-.18,.054)
            if shaft or style=='lin':
                self.box('Graphite',b-.23,b-.03,base,h-.1,.052,.146)
                self.box('Frame',a,a+.12,base,h-.1,.078,.191)
            for level in range(n):
                z=level*s
                belt=style in ('lav','ortus') and level in (n//3,2*n//3)
                if belt:
                    self.face('Graphite',a,b,z,z+.86*s,.069)
                if style=='ortus' and level>=3 and j%2==1:
                    self.face('Alu',a,b,z+.52,z+s-.46,.071)
                if style=='grande' and shaft and level%2:
                    self.face('Stone',a,b,z,z+s,.083)
                if style=='jade' and j%3==0 and level>=3:
                    self.face('Alu',a,b,z-.06,z+.034,.065)
                width=min(spacing*.61, .74 if shaft else 1.16)
                low=z+(.77 if shaft else 1.01)
                high=z+min(s-.34,2.31)
                if style=='rio' and j%3==0:
                    low=z+1.37
                    high=z+1.96
                if style=='lin' and shaft:
                    self.face('Shade',a+.18,b-.26,z+.06,z+s-.06,.086)
                    self.face('Steel',a+.18,b-.26,z+.81,z+.86,.11)
                self.opening(mid,width,low,high,'Pane3' if shaft or j%2 else 'Pane0',.118,
                             2 if width>1.04 and not shaft else 1)

    def centre(self,style):
        l,r,w,h=self.l,self.r,self.w,self.h
        if style=='community':
            self.face('Shade',l,r,0,3.23,.06)
            for j in range(9):
                x=l+.35+j*(w-.7)/8
                self.box('Concrete',x-.16,x+.16,0,3.23,.08,.81)
            # Solid white panel bay with joints and a recessed black louvre.
            for i in range(24):
                x=l+i*w/24
                self.box('Frame',x+.012,x+w/24-.012,3.22,h-.05,.055,.48)
            for z in (5.99,8.29):
                self.face('Concrete',l,r,z,z+.031,.49)
            self.face('Shade',l+1.55,l+13.65,4.18,5.9,.501)
            for j in range(26):
                x=l+1.58+.48*j
                self.box('Zinc',x,x+.074,4.18,5.9,.5,.77)
            self.opening(r-7.1,13.3,7.12,9.93,'Pane1',.5,12)
            self.opening(r-4.6,7.7,5.22,6.15,'Pane3',.5,8)
            self.text('과천행복어울림센터','Obsidian',l+6.21,9.27,.57,8.06,.78)
            self.box('Crimson',l+2.22,l+2.41,6.91,8.56,.493,.56)
            for j,t in enumerate(('과천시노인복지관 갈현분관','갈현동 다함께돌봄센터','갈현생활문화센터')):
                self.text(t,'Graphite',l+5.9-.31*j,8.27-.54*j,.554,6.54-j*.68,.41)
        else:
            self.face('Steel',l,r,0,h,.058)
            self.opening(l+3.1,5.9,.08,3.12,'Pane3',.11,5)
            self.opening(l+8.22,4.03,.08,3.12,'Pane1',.11,4)
            self.opening(r-5.32,10.28,.08,3.12,'Pane0',.11,9)
            self.box('Graphite',l,l+6.11,3.07,3.95,.11,.48)
            self.text('제이드자이','Frame',l+3.06,3.52,.56,4.2,.54)
            self.box('Frame',l+6.2,l+10.41,3.07,3.95,.11,.48)
            self.text('ON:u','Obsidian',l+8.3,3.52,.56,2.62,.53)
            self.box('Violet',l+10.49,r,3.07,3.95,.11,.49)
            self.box('Lime',r-7,r-.94,3.37,3.71,.48,.55)
            self.text('CU','Frame',r-8.28,3.53,.58,1.31,.63)
            self.box('Violet',r-10.3,r-.27,2.88,2.97,.16,1.38)

    def screen(self,style):
        l,r,w,h,s,n=self.l,self.r,self.w,self.h,self.floor,self.n
        pearl=style=='pearl'
        start=s*.82
        bays=max(3,round(w/(1.3 if pearl else 1.57)))
        step=w/bays
        self.face('Pearl' if pearl else 'Shade',l,r,0,h-.11,.05)
        for j in range(bays):
            x=l+j*step
            for i in range(n):
                z=i*s
                if pearl:
                    self.face('Pane1' if i<5 else 'Pane2',x+.023,x+step-.023,z+.023,z+s-.023,.085)
                    self.face('Steel',x,x+step,z+.68*s,z+.68*s+.026,.092)
                else:
                    self.face('Pane3',x+.087,x+step-.087,z+.19,z+s-.47,.1)
                    self.box('Concrete',x,x+step,z+s-.45,z+s-.03,.07,.34)
            if not pearl:
                for level in range(1,n):
                    for dz in (.42,.78,1.03):
                        self.face('Steel',x,x+step,s*level+dz,s*level+dz+.042,.37)
        if pearl:
            # Alternate wave crests travel continuously around each corner.
            # The vertical members change reflectance as well as projection.
            for j in range(bays+1):
                x=l+j*step
                xx,yy,_=self.wall(x,0,0)
                phase=.079*((xx-98.62)*.848+(yy+627.41)*.53)
                levels=[start,h*.29+6.4*sin(phase),h*.54+6.5*sin(phase+.85),h*.8+6.2*sin(phase+1.63),h]
                for idx,(lo,hi) in enumerate(zip(levels,levels[1:])):
                    dark=idx in (0,2)
                    self.box('Steel' if dark else 'Wave',x-.095,x+.095,lo,hi,.08,.53 if dark else .24)
                    self.face('Alu' if dark else 'Wave',x-.072,x+.072,lo,hi,.54 if dark else .25)
            if self.angle==148 and w>40:
                self.box('Shade',r-10.55,r,0,15,.15,1.81)
                self.opening(r-5.2,10.1,.12,14.87,'Pane3',1.85,7)
                for z in (4.3,9.25,14.8):
                    self.box('Steel',r-10.67,r,z,z+.16,1.88,2.11)
                self.box('Alu',r-10.63,r,4.05,4.32,1.9,3.53)
                self.text('PEARL ABYSS','Frame',r-7.1,h-3.2,.72,10.6,1.15)
        else:
            # KOTITI's white blades twist into blue returns at floor transitions.
            for j in range(bays+1):
                x=l+j*step
                verts=[]
                for level in range(42):
                    t=level/41
                    z=start+(h-start)*t
                    theta=1.08*sin(2.0*pi*t+.48*sin(j*.17))**5
                    if self.angle==280:theta=1.16-theta*.71
                    for a,b in ((-.085,-.52),(.085,-.52),(.085,.52),(-.085,.52)):
                        verts.append(self.wall(x+a*cos(theta)-b*sin(theta),
                                               -.99+a*sin(theta)+b*cos(theta),z))
                for side in range(4):
                    q=(side+1)%4
                    self.trim('Aqua' if side==1 else 'Frame',verts,
                              [(a+side,a+q,a+q+4,a+side+4) for a in range(0,164,4)])
            self.box('Stone',l,r,start-.32,start,.19,1.4)
            for j in range(1,bays,5):
                x=l+j*step
                self.box('Frame',x-.29,x+.29,0,start-.28,.05,1.12)

    def commercial(self,style):
        l,r,w,h,s,n=self.l,self.r,self.w,self.h,self.floor,self.n
        x,y=self.mid.x,self.mid.y
        if style=='iplex':
            self.face('Concrete',l,r,0,h,.059)
            for j in range(n):
                z=j*s
                self.box('Steel',l,r,z,z+.126,.06,.17)
                self.face('Zinc',l,r,z+.32,z+.385,.135)
                if self.angle==112 and j>0:
                    col=('Ochre','Ochre','Aqua','Yellow','Alu')[min(j-1,4)]
                    parts=round(w/.31)
                    for i in range(parts):
                        x0=l+w*i/parts
                        self.box(col if (i+2*j)%13 in (1,2,3) else 'Frame',
                                 x0,x0+.087,z+.32,z+s-.06,.08,.31)
                elif self.angle==112:
                    self.opening(r-7.1,8.7,.1,s-.24,'Pane3',.19,6)
            return
        if style=='pentaWest':
            self.face('Graphite',l,r,0,h-.12,.046)
            cnt=max(1,round(w/3.23))
            span=w/cnt
            for j in range(n):
                z=j*s
                if j<2:
                    self.opening(0,w-.43,z+.1,z+s-.32,'Pane3',.12,cnt*2)
                    self.box('Sand',l,r,z+s-.31,z+s,.07,.69)
                elif self.angle in (149,329):
                    for i in range(cnt):
                        x0=l+span*i
                        self.opening(x0+.5*span,span-.76,z+.78,z+s-.31,'Pane0',.12,2)
                        self.box('Frame',x0,x0+.34,z,z+s,.1,.5)
                    self.box('Frame',l,r,z,z+.34,.13,.54)
                else:
                    for i in range(1,cnt,2):
                        self.opening(l+i*span,.78,z+1.15,z+2.49,'Pane3',.104)
            return
        bays=max(2,round(w/1.49))
        step=w/bays
        self.face('Shade',l,r,0,h,.06)
        for j in range(n):
            lo=j*s
            hi=(j+1)*s
            pane='Pane3' if j<2 else ('Pane1' if j<n*.73 else 'Pane2')
            for i in range(bays):
                a=l+i*step
                self.face(pane,a+.037,a+step-.037,lo+.1,hi-.151,.097)
                if style not in ('ksign','pentaEast','mega') and i%3==0:
                    self.face('Blue',a+.037,a+step-.037,lo+.11,lo+.55,.113)
            self.face('Zinc',l,r,hi-.14,hi-.069,.109)
            if style in ('etower','sangsang','mega','groundV'):
                depth=.39 if style=='mega' else .86
                color='Steel' if style=='mega' else 'Frame'
                self.box(color,l,r,hi-(.67 if j<3 else .21),hi,.11,depth)
            if style=='dx':
                self.box('PearlWhite',l,r,lo,lo+.61,.1,.61)
            if style=='dtech' and j in (4,9):
                self.box('Blue',l,r,lo,hi,.1,.31)
        if style=='pentaEast' and x>0:
            self.box('Shade',l,r,h*.41,h*.43,.08,1.13)
            self.opening(0,w-.12,h*.43,h-.15,'Pane1',1.19,bays)
            for j in range(7,n): self.box('Zinc',l,r,j*s,j*s+.096,1.23,1.31)
        if style in ('dx','dtech','groundV'):
            for i in range(bays+1):
                a=l+i*step
                wide=.18 if style=='dx' else .103
                for j in range(n):
                    if j<2 or style=='dtech' and j in (4,9) and i<bays*.47:continue
                    if style=='dx' and (j>=n//2 and i<bays//5 or j in (2,3) and i>bays*.77):continue
                    self.box('PearlWhite',a-wide,a+wide,s*j,s*(j+1),.09,.61)
        if style=='mega':
            for j in range(1,bays,5):
                a=l+j*step
                self.box('Frame',a-.27,a+.27,0,s,.15,1.12)
        if style=='groundV':
            self.box('Sand',l,r,s-.35,s,.13,2.18)
            for j in range(1,bays,4):
                a=l+j*step
                self.box('PearlWhite',a-.23,a+.23,0,s-.38,.11,1.33)
        if style=='sangsang' and w>35:
            for j in range(3,n,3):
                z=j*s
                self.box('Frame',-5.1,5.1,z,z+.34,.09,1.65)
                self.railing(-5,5,z+.34,1.54)
        if style=='theM':
            self.box('Frame',l,r,s,3*s,.09,.69)
            for i in range(bays):
                a=l+(i+.5)*step
                if x<0 and i>bays*.45:continue
                self.opening(a,.84,s+.17,3*s-.17,'Pane3',.708)
            if x<0:
                self.text('THE M','Obsidian',r-3.19,2.41*s,.826,3.05,.79)
                self.box('Shade',l,r,4.06,4.91,.16,.61)
                self.text('등촌샤브칼국수','Frame',r-3.71,4.48,.682,5.7,.55)
                self.box('Lime',l+.21,l+4.89,4.34,4.64,.62,.67)
                self.box('Violet',l+1.28,l+2.74,4.17,4.82,.69,.77)
                self.text('CU','Frame',l+2,4.52,.811,1.18,.48)
        if style=='dx' and w>38:
            for j in range(0,bays,2):
                a=l+j*step
                self.box('Frame',a,a+.27,0,2*s,.1,.49)
            self.box('Obsidian',-10.5,-2.87,s-.34,s+.63,.57,.84)
            self.text('거북재한의원','Frame',-6.65,s+.14,.91,5.6,.72)
        if style=='creation':
            for j in range(0,bays,3):
                a=l+j*step
                self.box('Graphite',a,a+.49,0,3*s,.12,.7)
            self.box('Graphite',l,r,s-.41,s+.32,.16,.73)
            self.box('Concrete',l,r,3*s,h-.19,.12,.29)
            for j in range(1,bays,2):
                a=l+j*step
                self.opening(a,.82,3*s+1,h-1,'Pane0',.319)
                for f in range(4,n):
                    self.face('Steel',a-.42,a+.42,s*f,s*f+.13,.355)
            if w>20:self.text('PASCUCCI','Brass',r-5.35,s,.82,6.71,.66)
        if style=='ksign':
            self.box('Zinc',l,r,2*s,2*s+.18,.12,.81)
            for i in range(0,bays,2):
                a=l+i*step
                self.box('Steel',a,a+.1,0,2*s,.11,.27)
            if x<0:
                self.box('Shade',l,r,0,4.14,.16,.46)
                self.box('Frame',l,r,4.14,6.22,.12,.53)
