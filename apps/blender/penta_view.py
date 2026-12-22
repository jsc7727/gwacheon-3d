"""Penta One dormitory towers. Keep surveyed body, plinth and roof groups.

The north end and the courtyard side are distinct elevations. The narrow
dark core and its service windows must not repeat the glazed room grid.
"""
from math import hypot,atan2,degrees
from architecture import block
from fieldwork import lettering

KEYS=tuple('B_'+str(i) for i in range(12398,12402))
BASE=10.24


class Face:
    def __init__(self,obj,component,a,b,h):
        self.w=hypot(b.x-a.x,b.y-a.y)
        u,v=(b.x-a.x)/self.w,(b.y-a.y)/self.w
        self.frame=lambda x,y,z:(obj.location.x+a.x+x*u-y*v,obj.location.y+a.y+x*v+y*u,z)
        self.normal=degrees(atan2(v,-u))%360
        self.h=h
        self.skin=component('Facade')
        self.frameparts=component('Trim')
        self.side=component('Elevation')
        self.detail=component('Detail')
        self.pane=component('Glazing')
        self.mark=component('Sign')
        self.key=obj.name
        self.step=(h-BASE)/13.

    def face(self,m,l,r,b,t,d,submit=None):
        if r-l<.002 or t-b<.002:return
        (submit or self.skin)(m,[self.frame(x,-d,z) for x,z in
                ((l,b),(r,b),(r,t),(l,t))])

    def strip(self,m,l,r,b,t,d,f,submit=None):
        if min(r-l,t-b,f-d)<.002:return
        block(submit or self.frameparts,m,self.frame,l,r,-f,-d,b,t)

    def window(self,l,r,b,t,i,j,rail=False):
        x=l+(r-l)*(.36 if j%2==0 else .64)
        self.face('Obsidian',l-.048,r+.048,b-.053,t+.048,.131)
        for n,(a,c) in enumerate(((l,x-.022),(x+.022,r))):
            mat=('Pane1','Pane0','Pane2','Pane0','Pane3','Pane1','Smoked')[(i*3+2*j+n)%7]
            self.face(mat,a,c,b,t,.143)
            if (i*5+j*3+n)%9<2:
                self.face('Blind',a+.016,c-.016,t-(t-b)*(.24+.12*(i%4)),t,.148,self.pane)
        self.strip('Steel',l-.06,r+.06,b-.084,b-.024,.112,.227)
        self.strip('Graphite',x-.025,x+.025,b,t,.14,.181)
        if rail:
            self.face('Smoked',l+.02,r-.02,b+.03,b+.7,.206,self.pane)
            self.strip('Steel',l,r,b+.702,b+.746,.193,.232)
            for a in (l+.03,r-.07):
                self.strip('Zinc',a,a+.036,b,b+.7,.154,.214)

    def podium(self):
        w=self.w
        self.face('Stone',0,w,-.06,BASE,.048)
        if w<1.35:return
        bays=max(1,round(w/3.6))
        bronze=self.key in KEYS[:2]
        accent='Brass' if bronze else 'Clay'
        # Recessed glass at street level and the continuous gallery railing.
        for j in range(bays):
            a,b=j*w/bays,(j+1)*w/bays
            self.face('Smoked',a+.08,b-.08,.045,4.38,.073)
            self.face('Pane3',a+.07,b-.07,4.76,7.43,.074)
            self.strip('Alu',a,a+.085,.02,7.43,.056,.178)
            self.strip('Steel',(a+b)/2-.025,(a+b)/2+.025,.07,4.35,.069,.14)
            self.strip('Zinc',a,b,3.06,3.12,.076,.155)
            self.face('Pane1',a+.026,b-.026,4.72,5.48,.363)
            self.strip('Frame',a,b,5.49,5.535,.328,.406)
            if j%2==0:
                self.strip('Concrete',a,a+.41,-.12,4.47,.083,.54,self.detail)
        self.strip('Curb',0,w,4.39,4.73,.038,.436)
        self.strip('PearlWhite',0,w,7.44,7.72,.048,.413)
        self.face('Pane0',0,w,7.72,BASE-.18,.106)
        n=max(2,round(w/.81))
        for j in range(n):
            x=(j+.5)*w/n
            self.strip(accent if j%4 else 'Sand',x-.128,x+.128,7.72,BASE-.17,.11,.356,self.detail)
        self.strip('Frame',0,w,BASE-.18,BASE,.043,.42)
        if self.key==KEYS[-1] and 120<self.normal<180 and w>10:
            # Portal on the southern approach, with flanking bronze returns.
            self.strip('DarkBrick',.28,w-.28,6.92,7.94,.454,.701)
            for x in (.28,w-1.06):
                self.strip('DarkBrick',x,x+.78,-.15,7.91,.32,.69)

    def rooms(self,n):
        w=self.w
        bay=w/n
        self.face('PearlWhite',0,w,BASE,self.h,.074)
        for j in range(n):
            x=j*bay
            self.face('Graphite',x+.295,x+bay-.295,BASE+.22,self.h-.23,.089)
            self.strip('Frame',x+.035,x+.291,BASE,self.h,.069,.224,self.side)
        for i in range(13):
            z=BASE+i*self.step
            for j in range(n):
                x=j*bay
                self.window(x+.35,x+bay-.35,z+.54,z+2.55,i,j,True)
            self.strip('Frame',0,w,z,z+.42,.08,.255,self.side)
            if i%2==0:
                self.face('Alu',0,w,z+.409,z+.425,.257,self.side)
            else:
                self.face('Zinc',0,w,z+.12,z+.39,.256,self.side)

    def end(self):
        w=self.w
        # North end: blank return, grey flutes, a recessed stack, separate
        # vertical service windows and a dark stair tower at the west side.
        bands=[(0,.105,'Frame'),(.105,.16,'Concrete'),(.16,.22,'Frame'),(.22,.29,'Curb'),
               (.29,.46,'Stone'),(.46,.55,'Graphite'),(.55,.65,'PearlWhite'),
               (.65,.74,'Zinc'),(.74,1.,'Graphite')]
        for a,b,m in bands:
            self.face(m,w*a,w*b,BASE,self.h,.071,self.side)
        for i in range(13):
            z=BASE+i*self.step
            self.window(w*.315,w*.49,z+.31,z+2.62,i,1,True)
            self.window(w*.565,w*.632,z+.41,z+2.58,i,2)
            self.strip('Curb',w*.29,w*.55,z-.02,z+.27,.077,.28)
            for x in (.795,.877):
                self.face('Steel',x*w,x*w+1.07,z+1.32,z+2.07,.113)
                self.face('Pane1',x*w+.037,x*w+1.03,z+1.39,z+2.03,.127)
                self.strip('Alu',x*w,x*w+.042,z+1.36,z+2.05,.12,.171)
                self.strip('Zinc',x*w,x*w+1.08,z+1.29,z+1.34,.114,.184)
            self.face('Zinc',0,.29*w,z,z+.034,.087)
        if self.key==KEYS[0]:
            lettering(self.mark,self.frame,'SK','Crimson',w*.103,self.h-2.67,.164,1.85,1.03)
            lettering(self.mark,self.frame,'VIEW','Steel',w*.201,self.h-2.72,.164,2.35,.73)

    def render(self):
        self.podium()
        w=self.w
        if 310<self.normal<346 and w>19:
            self.end()
        elif 40<self.normal<75 and w>18:
            self.rooms(4)
        elif 218<self.normal<260 and w>9:
            self.rooms(max(3,round(w/4.4)))
        elif 129<self.normal<170 and w>10:
            self.rooms(4)
        else:
            self.face('Graphite' if self.normal<120 else 'Concrete',0,w,BASE,self.h,.053)
            if w>2.4:
                for i in range(13):
                    z=BASE+i*self.step
                    self.window(w*.32,w*.68,z+1.21,z+2.24,i,1)
        self.strip('Alu',0,w,self.h-.25,self.h,.076,.267)


def build(obj,component,h,batches):
    assert obj.name in KEYS and abs(h-56.6)<.001 and obj['floors']==15
    for slot in list(batches):
        if slot[0]==obj.name and slot[1] in {'Facade','Trim','Detail','Entry','Equipment','Elevation','Sign','Glazing'}:
            del batches[slot]
    sides=0
    for p in obj.data.polygons:
        if len(p.vertices)!=4 or abs(p.normal.z)>.01:continue
        a,b=(obj.data.vertices[i].co.copy() for i in p.vertices[:2])
        if hypot(a.x-b.x,a.y-b.y)<.11:continue
        f=Face(obj,component,a,b,h)
        f.render()
        if f.w>10:sides+=1
    assert sides>=4
    obj['profile']='penta_view'
    obj['extra_walls']=sides
