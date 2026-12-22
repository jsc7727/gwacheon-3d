"""School exteriors referenced in packages/gis/campus-review.json.

Wall coordinates are metres in the existing footprint frame. A wall in the
Elevation group has a surveyed view, though the geometry is fitted by eye.
Other walls use the same palette with inferred openings in Trim. Keep the
registry mass intact, including at the curved and sloping gable fascias.
"""
from math import cos, pi, sin

from architecture import block
from elevations import Bay, bearing


class School(Bay):
    def window(self, l, r, z, top, n=2, frame='Frame', glass='Pane0', depth=.14):
        """External casing, recessed panes, transom and metal sill."""
        if r-l<.53 or top-z<.5:
            return
        self.face('Shade',l,r,z,top,depth)
        for j in range(n):
            x=l+(r-l)*j/n
            self.face(glass,x+.049,x+(r-l)/n-.049,z+.056,top-.06,depth+.014)
        for x in (l,r):
            self.box(frame,x-.052,x+.052,z-.076,top+.07,depth-.07,depth+.12)
        self.box(frame,l,r,top-.04,top+.07,depth-.064,depth+.109)
        self.box(frame,l-.085,r+.085,z-.077,z+.027,depth-.046,depth+.165)
        if top-z>1.72:
            k=z+(top-z)*.33
            self.face('Alu',l,r,k,k+.052,depth+.035)

    def yulmok(self, observed):
        l,r,w,h,s=self.l,self.r,self.w,self.h,self.floor
        self.face('Ivory',l,r,0,h,.028)
        self.box('Concrete',l,r,0,.36,.035,.12)
        self.box('Alu',l,r,h-.2,h,-.055,.23)
        if w<4:
            return
        # The central glazed wall occupies part of the long, proud southern
        # footprint edge. The adjacent GIS edges set back about two metres.
        screen=observed and w>50
        runs=[(l+.46,r-.46)]
        if screen:
            a,b=-.202*w,.202*w
            runs=[(l+.46,a-.54),(b+.54,r-.46)]
            self.face('Teal',a,b,.38,h-.39,.083)
            for j in range(3):
                for i in range(10):
                    x=a+(b-a)*i/10
                    self.face(('Teal','Pane0','Teal')[j],x+.025,x+(b-a)/10-.025,
                              (j+.12)*s,(j+1)*s-.06,.103)
                self.box('Steel',a,b,(j+1)*s-.13,(j+1)*s,.096,.27)
            self.face('Shade',a,b,3*s,h-.34,.113)
            for j in range(26):
                z=3*s+j*(h-3*s-.35)/26
                self.box('Blue' if j<12 else 'Green',a,b,z,z+.126,.13,.35)
            for x in (a,b):
                self.box('Frame',x-.29,x+.29,.12,h-.07,.03,1.07)
            self.box('Frame',a+.29,b-.29,h-.61,h-.07,.03,1.07)
            for j in range(19):
                x=a+.53+j*(b-a-1.06)/18
                self.box('Green',x-.1,x+.1,.56,h-.65,.37,.88)
                self.face('Lime',x-.036,x+.036,.62,h-.69,.89)
        for start,end in runs:
            bays=max(1,round((end-start)/(3.25 if observed else 4.3)))
            step=(end-start)/bays
            for j in range(bays):
                x=start+(j+.5)*step
                span=step*(.63 if observed else .68)
                a,b=x-span/2,x+span/2
                if observed:
                    self.face('Sand',a-.19,b+.19,.46,h-.31,.055)
                for k in range(self.n):
                    z=k*s
                    if observed and k and (k+3*j)%5 in (0,1,3):
                        self.face(('Yellow','Ochre','Yellow')[(k+j)%3],
                                  a-.07,b+.07,z-.44,z+.76,.086)
                    self.window(a,b,z+.83,z+s-.61,2,'Alu','Pane3' if observed else 'Pane0')

    def galhyeon(self, observed):
        l,r,w,h,s=self.l,self.r,self.w,self.h,self.floor
        self.face('Clay',l,r,0,h,.026)
        self.face('WhiteBrick',l,r,.12,s+.12,.05)
        self.box('Frame',l,r,s-.24,s+.14,.048,.36)
        self.box('Stone',l,r,0,.23,.036,.17)
        self.box('Alu',l,r,h-.16,h,-.06,.23)
        if w<3.2:
            return
        # The school photograph shows a curtain grid at the end of a court.
        # Assignment to this re-entrant edge is an estimate from the outline.
        if self.angle==297 and self.mid.x<20 and 15<w<17:
            self.face('Steel',l+.29,r-.29,.28,h-.34,.08)
            for j in range(8):
                x=l+.37+j*(w-.74)/8
                for k in range(self.n*2):
                    t=(h-.74)/(self.n*2)
                    self.face('Pane1' if k%2 else 'Pane3',x+.046,x+(w-.74)/8-.046,
                              .32+k*t,.32+(k+1)*t-.084,.122)
                self.box('Frame',x-.047,x+.047,.28,h-.34,.086,.26)
            return
        count=max(1,round((w-1.3)/4.08))
        step=(w-1.3)/count
        for j in range(count):
            x=l+.65+(j+.5)*step
            edge=j in (0,count-1)
            for k in range(self.n):
                z=k*s
                # Small high dark openings at the ends and horizontal slots
                # on the upper storeys visible above the roadside foliage.
                if observed and k>=3 and edge:
                    self.window(x-.63,x+.63,z+1.45,z+2.75,1,'Zinc','Pane3')
                    continue
                span=step*(.8 if not edge or k==0 else .61)
                a,b=x-span/2,x+span/2
                lo=z+(1.38 if observed and k>=3 else .91)
                top=z+s-.71
                tone='Frame'
                if k>0 and (j+k)%3:
                    tone=('Yellow','Ochre','Green','Blue')[(3*j+k)%4]
                    self.face(tone,a-.135,b+.135,lo-.15,top+.16,.09)
                self.window(a,b,lo,top,3 if span>2.5 else 2,tone,'Pane3' if k>2 else 'Pane0')
        if observed:
            for x in (l+.2,r-.2):
                self.box('Ochre',x-.12,x+.12,s+.17,h-.2,.03,.21)

    def tory(self, observed):
        l,r,w,h,s=self.l,self.r,self.w,self.h,self.floor
        self.face('Sand',l,r,.04,h,.028)
        self.box('Stone',l,r,0,.3,.05,.15)
        self.box('Zinc',l,r,h-.12,h,.04,.18)
        if not observed:
            if w>3.4:
                n=max(1,round(w/4.3))
                for k in range(self.n):
                    for j in range(n):
                        x=l+j*w/n
                        self.window(x+.51,x+w/n-.51,k*s+1,(k+1)*s-.86,3)
            return
        if self.angle==117 and w>15:
            self.tory_tiles()
        elif self.angle==117 and w<9:
            # A shallow projecting terrace on the recessed middle wall.
            self.face('Shade',l,r,.31,h-.23,.08)
            for k in range(self.n):
                self.window(l+.22,r-.22,k*s+.49,(k+1)*s-.43,6,'Frame','Teal')
            self.box('Frame',l,r,2*s-.31,2*s,.09,1.83)
            self.railing(l+.12,r-.12,2*s,1.71)
        elif self.angle==117:
            self.tory_sign()
        else:
            self.face('Ochre',l,r,.3,h-.2,.084)
            if 5<w<6:
                self.corner()
            elif w<3.2:
                # The short angled returns carry only a subdued reveal.
                self.face('Sand',l,r,.32,h-.21,.094)

    def tory_tiles(self):
        l,r,w,h,s=self.l,self.r,self.w,self.h,self.floor
        self.face('Concrete',l,r,.29,2*s,.055)
        for k in range(2):
            self.window(l+.46,r-.46,k*s+.84,(k+1)*s-.75,12,'Frame','Pane0')
            for j in range(5):
                x=l+.21+j*(w-.42)/4
                self.box('Concrete',x-.18,x+.18,k*s,(k+1)*s-.25,.11,.58)
        self.box('Frame',l,r,2*s-.36,2*s,.062,.76)
        self.face('Zinc',l,r,2*s,h-.12,.054)
        # A folded, sloped white screen fitted over the source mass. The
        # colour family is observed. Individual tile addresses are inferred.
        accents={(0,3):'Yellow',(1,3):'Yellow',(1,6):'Lime',(3,7):'Violet',
                 (4,6):'Ochre',(6,5):'Yellow',(7,3):'Violet',(8,7):'Lime',
                 (10,7):'Yellow',(10,5):'Ochre',(11,2):'Lime',(12,1):'Ochre',
                 (13,6):'Yellow',(13,5):'Yellow',(16,4):'Violet',(16,1):'Lime'}
        openings={(2,4),(5,2),(6,2),(9,4),(14,2),(15,6)}
        def cap(x):
            return h-.15-abs(x-w*.1)*.172
        for i in range(18):
            a=l+w*i/18+.013
            b=l+w*(i+1)/18-.013
            for j in range(9):
                bottom=2*s+j*.993
                if min(cap(a),cap(b))<bottom+.17:
                    break
                if (i,j) in openings:
                    self.window(a+.045,b-.045,bottom+.056,bottom+.89,1,'Frame','Pane3',.39)
                    continue
                self.skin(accents.get((i,j),'Frame'),[self.wall(x,-.36,z) for x,z in
                          ((a,bottom),(b,bottom),(b,min(cap(b),bottom+.974)),
                           (a,min(cap(a),bottom+.974)))])
            def cap_wall(x,y,z):
                return self.wall(x,y,cap(x)+z)
            block(self.trim,'Alu',cap_wall,a,b,-.55,-.055,-.12,0)

    def tory_sign(self):
        l,r,w,h,s=self.l,self.r,self.w,self.h,self.floor
        self.face('Ochre',l,r,.27,h-.17,.078)
        self.face('Shade',l+.26,l+2.03,.5,h-2.86,.106)
        for j in range(8):
            self.face('Pane3',l+.37,l+1.92,.58+1.88*j,2.39+1.88*j,.13)
        for k in range(self.n):
            for j in range(3):
                x=l+3.57+(w-4.7)*j/2
                z=k*s+.74
                self.window(x-.91,x+.91,z,z+1.8,2,'Frame','Pane3')
        baseline=h-1.35
        # Only the circular outline is represented. No copied crest.
        cx=l+1.03
        ring=[self.wall(cx+radius*cos(j*pi/16),-.165,baseline+radius*sin(j*pi/16))
              for radius in (.6,.46) for j in range(32)]
        self.sign('Frame',ring,[(j,(j+1)%32,32+(j+1)%32,32+j) for j in range(32)])
        colours=('Frame','Frame','Yellow','Lime','Frame','Frame','Frame')
        for j,(letter,colour) in enumerate(zip('과천토리유치원',colours)):
            self.text(letter,colour,l+2.38+j*1.07,baseline,.21,.96,1.02)

    def corner(self):
        # Rounded ochre corner fascia over the angled GIS segment.
        r,h=self.r,self.h
        def arc(t,d,z):
            a=t*pi*.5
            return self.wall(r-3.65+(3.65+z)*sin(a),d,h-3.83+(3.65+z)*cos(a))
        corner=(r,h-.17)
        for i in range(16):
            # Expose light cladding on the outside of the curved trim.
            points=[arc(t,-.098,0) for t in (i/16,(i+1)/16)]
            self.skin('Sand',[points[0],points[1],self.wall(corner[0],-.098,corner[1])])
            block(self.trim,'Sand',arc,i/16,(i+1)/16,-.23,-.095,-.10,0)
        self.box('Ochre',r-.095,r,h*.21,h-3.83,.087,.2)


def facade(key, component, wall, width, height, count, normal, mid):
    """Return whether this footprint edge belongs to the reviewed elevation."""
    az=bearing(normal)
    if key=='B_12454':
        observed=az==13 and width>30
        fn=School.yulmok
    elif key=='B_11411':
        observed=az==27 and width>35
        fn=School.galhyeon
    elif key=='B_11751':
        observed=az in (117,125,132) and width>2.25
        fn=School.tory
    else:
        raise KeyError(key)
    bay=School(key,component,wall,width,height,count,normal,mid)
    if not observed:
        bay.trim=component('Trim')
    fn(bay,observed)
    return observed
