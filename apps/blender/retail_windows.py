"""Shop dimensions fitted to the May and June street panoramas, not a tenant survey.

The registered shells and roof support polygons come from south_retail.
Only the two street fronts are refitted, not the return walls or roof plant.
"""
import south_retail as base
from frontage_grade import Pavement


class Front(base.Face):
    def storefront(self,l,r,door=True):
        # Splitting the entrance out of the glass run prevents a second
        # door or mullions from showing through the pair of leaves.
        w=r-l
        if w<1.65:
            return super().storefront(l,r,door)
        center=(l+r)*.5
        width=min(1.86,w*.52)
        if self.key==base.TERRACE:
            position=center/self.w
            if position>.84 or .15<position<.26:door=False
            if w>3.6:center+=w*(-.16 if position<.6 else .14)
        elif w>3.45:
            center+=w*.105
        if self.key==base.M and self.side==0:
            pos=center/self.w
            if .696<pos<.76 or .323<pos<.412:door=False
            if .26<pos<.55 or .78<pos<.91:
                center=l+.33*w
                width=min(1.09,w*.45)
        top=self.z[1]-1.1
        self.base('Graphite',l,r,self.z[1],.054)
        runs=[(l,r)]
        if door:
            a,b=center-width*.5,center+width*.5
            runs=[(l,a),(b,r)]
            self.door(center,width)
            self.panel('Pane1',a,b,self.grade(center,.287)+2.62,top,.155,self.glass)
            for x in (a,b):
                self.box('Alu',x-.024,x+.024,self.grade(x,.287)-.02,top,.205,.318)
            for side in (-1,1):
                x=center+side*.19
                alpha=self.grade(center,.287)
                self.panel('Frame',x-.147,x+.147,alpha+1.38,alpha+1.435,.24,self.detail)
        for a,b in runs:
            n=max(1,round((b-a)/1.16))
            for j in range(n):
                x=a+(b-a)*j/n
                y=a+(b-a)*(j+1)/n
                m='Pane1' if j%3 else 'Pane0'
                self.base(m,x+.02,y-.02,top,.133,self.glass)
                self.box('Alu',x-.018,x+.018,self.grade(x,.16)-.028,top,.115,.195)
                z=self.grade((x+y)*.5,.175)
                self.panel('Steel',x+.018,y-.018,z+.094,z+.203,.142,self.detail)
                self.box('Alu',x,y,top-.772,top-.721,.136,.185)
        self.box('Stone',l,r,top-.012,self.z[1]-.048,.082,.246)
        for x in (l+w*.21,l+w*.79):
            self.box('Light',x-.105,x+.105,top-.056,top-.016,.253,.37,self.detail)

    def door(self,x,w):
        if w<=1.1:
            z=self.grade(x,.287)
            a,b=x-w/2,x+w/2
            self.base('Pane1',a,b,z+2.47,.233,self.glass)
            for u in (a,b):self.box('Alu',u-.032,u+.032,self.grade(u,.28)-.023,z+2.51,.194,.302)
            self.box('Curb',a,b,z+2.434,z+2.523,.167,.281)
            self.box('Frame',b-.16,b-.123,z+.79,z+1.61,.28,.355,self.detail)
            for t in (.81,1.54):
                self.box('Steel',b-.176,b-.115,z+t,z+t+.04,.229,.34,self.detail)
            self.box('Alu',a,b,z+.073,z+.158,.234,.274,self.detail)
            return
        super().door(x,w)
        # Brushed metal leaves, upper transoms and lower kick plates.
        z=self.grade(x,.287)
        for a,b in ((x-w*.5,x),(x,x+w*.5)):
            self.box('Alu',a+.033,b-.033,z+.045,z+.137,.225,.272,self.detail)
            self.box('Alu',a+.033,b-.033,z+2.393,z+2.485,.221,.27,self.detail)
            self.box('Alu',a+.016,a+.058,z+.06,z+2.46,.227,.276,self.detail)

    def curtain(self,lo,hi,bays,light=False):
        super().curtain(lo,hi,bays,True if lo<=1 else light)
        for i in range(1,bays):
            x=self.w*i/bays
            self.box('Steel',x-.013,x+.013,self.z[lo]+.034,self.z[hi]-.133,.152,.181)
        for j in range(lo,hi):
            z=self.z[j]
            for i in range(bays):
                if (i+2*j)%5!=0:continue
                l,r=self.w*i/bays+.05,self.w*(i+1)/bays-.05
                for k in range(5):
                    y=z+3.09+.11*k
                    self.panel('Blind',l,r,y,y+.032,.115,self.detail)

    def signboard(self,text,m,bg,x,z,w,h,depth=.385,size=.65):
        if self.key==base.TERRACE and text in {'너를,봄 헤어','잉글리시아이','헤라매쓰 수학','서울행복내과의원','진심을보는치과의원','VIOLIN VIOLA CELLO'}:
            return
        if self.key==base.M:
            # Only text readable at the two road viewpoints. The white and
            # coloured blocks represent film on the office glazing.
            if text=='한피아노음악학원':return
            if text=='금정 수학':
                m,bg,z,h='Graphite','Frame',20.95,1.94
            if text=='뉴욕피아노':
                x,z,w,h=self.w*.656,21.12,self.w*.166,1.19
            if text=='제이엘 태권도':m,bg,h='Frame','Pane0',2.1
            if text=='ART-STAR 미술':bg='Rose'
        super().signboard(text,m,bg,x,z,w,h,depth,size)

    def fascia(self,text,m,bg,x,z,width,h,depth=.421,size=.675):
        super().signboard(text,m,bg,x*self.w,z,width*self.w,h,depth,size)


def terrace(f,lo,hi,side):
    w=f.w
    if lo==0 and side==0:
        # Order in the street frame: butcher, glazed bay, gimbap, grocer,
        # pharmacy, building entry, right display window.
        bounds=(0,.162,.312,.454,.591,.703,.792,1.)
        for j,(left,right) in enumerate(zip(bounds,bounds[1:])):
            a,b=left*w,right*w
            f.storefront(a,b)
            f.box('Earth' if j>=3 else 'Curb',a,a+.183,f.grade(a,.32)-.086,10.,.118,.359)
        for j,word,fg,bg,awning in (
            (0,'정육공방','Frame','Crimson','Crimson'),(2,'얌샘김밥','Graphite','PearlWhite','Green'),
            (3,'다파농','Green','Ivory','Teal'),(4,'행복약국','Crimson','PearlWhite','Crimson')):
            l,r=bounds[j]*w+.21,bounds[j+1]*w-.046
            f.signboard(word,fg,bg,(l+r)/2,4.493,r-l,1.07,.428,.687)
            f.awning(l,r,3.283,awning,j==2)
        f.fascia('다파는농부','Frame','Teal',.523,3.212,.124,.346,1.29,.74)
        f.curtain(1,2,24,True)
        f.box('Curb',0,w*.47,8.94,10.04,.09,.518)
        f.box('Earth',w*.47,w,8.943,10.04,.155,.538)
        for x in (.47,.703,.792,.996):
            f.box('Earth',x*w-.19,x*w+.16,4.921,9.98,.071,.446)
        for i in range(1,32):
            u=i*w/32
            f.panel('Graphite',u-.013,u+.013,8.958,10.02,.54)
        f.box('Earth',w*.469,w*.707,8.37,9.343,.425,.624)
        f.fascia('너를,봄 헤어','Ivory','Earth',.569,8.834,.169,.772,.682)
        f.rail(.037,w*.465,5.16,.465)
        for j in range(4):
            u=w*.796+(.2*w)*j/4
            f.box('Alu',u-.019,u+.021,0.,4.011,.173,.215)
        return
    base.terrace(f,lo,hi,side)
    if lo!=2:return
    if side==0:
        f.fascia('VIOLIN VIOLA CELLO','PearlWhite','Pane1',.482,16.259,.903,1.37,.471,.53)
        f.fascia('잉글리시아이','Frame','Blue',.56,25.351,.732,1.59,.46,.72)
        f.fascia('치과','Frame','Navy',.191,12.47,.282,.995)
    if side==4:
        f.fascia('서울행복내과의원','Frame','Navy',.66,19.52,.547,1.226,1.39)
        f.fascia('진심을보는치과의원','Frame','Navy',.666,14.61,.552,1.269,1.448)
        f.fascia('헤라매쓰 수학','Crimson','Pane2',.652,24.86,.414,1.581,.335)
        for j in range(5):
            x=w*(.232+j*.143)
            f.panel('Blue',x,x+w*.118,16.25,17.653,.165,f.detail)


def tower(f,lo,hi,side):
    base.mtower(f,lo,hi,side)
    if side!=0:return
    w=f.w
    if lo==0:
        f.fascia('한피아노음악학원','Frame','Graphite',.377,8.431,.119,.86,.41,.59)
        for a,b,z,t,m in ((.092,.259,8.346,10.38,'PearlWhite'),(.456,.594,5.777,7.68,'Pane1'),
                          (.626,.708,8.936,9.676,'Ochre'),(.883,.994,7.68,11.88,'Frame')):
            f.panel(m,a*w,b*w,z,t,.184,f.detail)
        for i in range(13):
            x=w*(.46+.01*i)
            f.panel(('Green','Rose','Ivory','Aqua')[i%4],x,x+.253,6.22,6.911,.198,f.detail)
        f.fascia('유투엠','Navy','Frame',.935,10.15,.094,1.22,.296)
        f.fascia('영어학원','Navy','PearlWhite',.175,9.25,.15,1.38,.315)
        f.fascia('쌀국수','Green','Ivory',.626,8.41,.092,.99,.309)
        for i in range(3):
            x=w*(.6+i*.019)
            f.detail('Yellow',[f.xyz(u,-.205,z) for u,z in
                ((x,5.5),(x+w*.013,5.5),(x+w*.036,7.86),(x+w*.023,7.86))])
        for i in range(1,29):
            x=i*w/29
            f.panel('Graphite',x-.02,x+.02,5.13,12.71,.24,f.detail)
        for i in range(4):
            u=(.978-i*.017)*w
            f.panel('Steel',u-.016,u+.016,7.713,11.842,.201,f.detail)
    if lo==3:
        for i,(a,b) in enumerate(((.089,.302),(.32,.448),(.461,.594),(.613,.711),(.724,.788),(.81,.933))):
            for j in range(3):
                z=17.662+.635*j
                color=(('PearlWhite','Pane1','Ivory'),('Brick','PearlWhite','Navy'),
                       ('Pane1','Ivory','Frame'),('Frame','Green','Ivory'),
                       ('Smoked','Pane2','Teal'),('Rose','Ivory','Navy'))[i][j]
                f.panel(color,a*w,b*w,z,z+.573,.201,f.detail)
                for k in range(1,3):
                    x=w*(a+(b-a)*k/3)
                    f.panel('Steel',x-.021,x+.021,z,z+.575,.209,f.detail)
        for i in range(1,24):
            x=i*w/24
            f.panel('Graphite',x-.019,x+.019,14.11,22.59,.243,f.detail)
        f.fascia('초 중 고','Navy','PearlWhite',.21,18.604,.177,.75,.291)
        f.fascia('국어','Frame','Green',.506,18.012,.084,.636,.288)
        f.fascia('직장인','Frame','Navy',.868,16.665,.112,.775,.334)
        f.fascia('다이어트','Frame','Rose',.866,15.658,.116,.75,.334)


def build(obj,component,h,batches):
    key=obj.name
    assert key in base.KEYS and abs(h-base.FLOORS[key][-1])<.001 and obj['floors']==6
    pavement=Pavement(obj)
    for slot in list(batches):
        if slot[0]==key and slot[1] in ('Facade','Trim','Glazing','Equipment','Entry','Roof','Detail','Sign','Aerial'):
            del batches[slot]
    for a,b,lo,hi,i in base.shell(obj,component):
        f=Front(obj,component,pavement,a,b)
        f.side=i
        (terrace if key==base.TERRACE else tower)(f,lo,hi,i)
    obj['profile']='terrace_one' if key==base.TERRACE else 'm_tower'
    obj['reviewed_front']='north and west' if key==base.TERRACE else 'north and east'
    obj['retail_levels_m']=list(base.LEVELS[key])
    obj['street_walls']=max(2,obj.get('street_walls',0))
