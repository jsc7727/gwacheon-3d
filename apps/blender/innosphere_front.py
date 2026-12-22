"""B_13192, east and north lower facade study.

Use the stepped mass that fieldwork.inno has already built. All distances
are local metres. The stairs, screen spacing and bay dimensions are image
fits, not surveyed public access points. No change to the rooftop, planter
assemblies, structural V members, tower fins or existing blue lettering.
"""
from math import ceil, dist

from architecture import block
from frontage_grade import Pavement
from gail_houses import Front


KEY = 'B_13192'
H = 73.32
BASE = ((680.354,218.349),(749.205,218.300),(749.217,233.947),
        (749.236,260.989),(680.384,261.038))
STAIR = (38.53,41.81,.594,2.136)


class Wall(Front):
    def stop(self,l,r,depth,height,mat='Frame'):
        # Both cheeks and the street face meet the road/terrain TIN separately.
        self.skirt(mat,l,r,height,depth,self.trim)
        for x,rev in ((l,False),(r,True)):
            steps=ceil((depth-.019)/.14)
            vs=[]
            for j in range(steps+1):
                d=.019+(depth-.019)*j/steps
                vs.extend((self.p(x,d,self.grade(x,d)-.022),self.p(x,d,height)))
            faces=[(i,i+2,i+3,i+1) for i in range(0,len(vs)-2,2)]
            self.trim(mat,vs,[f[::-1] for f in faces] if rev else faces)
        self.box(mat,l,r,.018,depth,height,height+.009)

    def foot(self,l,r):
        # Glazing on the old perimeter is a window, not a door. Fill the gap
        # under the glass and each pier, keeping the datum of the storey fixed.
        self.skirt('Stone',l,r,.105,.126,self.trim)
        self.box('Steel',l,r,.023,.147,.094,.133)
        self.box('Alu',l,r,.134,.151,.108,.121)

    def reveal(self,l,r,n,w1,w2,depth,pale):
        step=(r-l)/n
        for i in range(n):
            a=l+step*i
            width=w1+(w2-w1)*i/max(1,n-1)
            self.stop(a,a+width,depth,4.079,'Frame' if pale else 'Alu')
            self.panel('Pane1' if i%3 else 'Pane0',a+width,a+step,.097,4.086,.098,self.glass)
            self.box('Graphite',a+width,a+step,.089,.158,2.564,2.603)
            self.box('Steel',a+width,a+step,.104,.144,.857,.881)
            for s in (a+width,a+step-.027):
                self.box('Steel',s,s+.027,.08,.153,.089,4.082)
            if pale:
                self.panel('PearlWhite',a+.014,a+width-.014,.141,4.073,depth+.003)
                for z in (1.167,2.622):
                    self.panel('Concrete',a,a+width,z,z+.007,depth+.006,self.trim)
            else:
                self.box('Zinc',a+.008,a+width-.008,depth-.007,depth+.019,.168,4.071)
        self.foot(l,r)

    def high_glass(self,podium):
        # The second-storey glass and V supports remain in fieldwork.inno.
        # Represent panel edges, shoe, clips and handrail without a solid
        # opaque block over the original ribbon windows.
        n=round(self.w/1.48)
        for i in range(n):
            a,b=self.w*i/n,self.w*(i+1)/n
            self.box('Alu',a,b,.102,.166,podium-1.391,podium-1.35)
            self.panel('Pane0',a+.014,b-.014,4.952,5.038,1.469,self.glass)
            self.box('Alu',a+.004,a+.021,1.453,1.481,4.938,5.939)
            for u in (a+.151,b-.137):
                self.box('Steel',u-.026,u+.026,1.421,1.508,4.894,5.078)
        self.box('Steel',0,self.w,1.377,1.517,4.891,4.972)
        self.box('Alu',0,self.w,1.434,1.497,5.922,5.966)
        # Dark stone-coloured soffit panels beneath the existing band.
        self.box('Graphite',0,self.w,.031,1.56,4.086,4.113)
        for i in range(n):
            for j in range(2):
                d=.048+j*.745
                self.box('Stone',self.w*i/n+.006,self.w*(i+1)/n-.006,d,d+.736,4.061,4.087)
        self.box('Alu',0,self.w,1.549,1.578,4.103,4.151)
        self.box('Zinc',0,self.w,1.539,1.572,podium-.671,podium-.633)

    def portal(self,x,width,depth,z,main=False):
        """Inset dark double doors inside a wide tiled portal."""
        l,r=x-width/2,x+width/2
        edge=.267 if main else .173
        d=depth-.173
        for a,b in ((l,l+edge),(r-edge,r)):
            self.stop(a,b,depth,z+.133)
            self.box('Alu',a,b,depth-.008,depth+.012,z-.038,z+.019)
        self.box('Frame',l,r,.068,depth,z,z+.184)
        self.box('Alu',l+edge,r-edge,d-.143,d+.013,z-.084,z)
        self.box('Shade',l+edge,r-edge,d-.197,d-.146,.06,z-.084)
        door=2.337 if main else 2.149
        l+=edge
        r-=edge
        half=min(1.174,(r-l)*.5-.027)
        if main:
            for a,b in ((l,x-half),(x+half,r)):
                self.skirt('Pane3',a,b,door,d-.052,self.glass)
            for a in (l+.054,r-.054):
                self.stop(a-.038,a+.038,d+.027,z-.101,'Alu')
        for a,b in ((x-half,x),(x,x+half)):
            self.skirt('Smoked',a+.016,b-.016,door,d,self.glass)
            for s in (a+.017,b-.017):
                self.stop(s-.016,s+.016,d+.032,door,'Alu')
            self.box('Alu',a,b,d-.011,d+.041,door-.049,door)
        self.panel('Pane0',l,r,door,z-.081,d-.033,self.glass)
        self.box('Alu',l,r,d-.101,d+.039,door-.009,door+.075)
        for a in (x-.101,x+.101):
            self.box('Steel',a-.016,a+.016,d+.077,d+.119,.558,1.806)
            self.box('Alu',a-.013,a+.013,d+.114,d+.128,.581,1.786)
            for height in (.635,1.696):
                self.box('Alu',a-.024,a+.024,d,d+.097,height,height+.034)
        for s in (x-half,x+half):
            self.stop(s-.028,s+.028,d+.049,door,'Alu')


def clear_podium(key,wall,extent,batches):
    """Remove only old street-level glazing and extrusions in the fitted run."""
    for label,(vertices,faces) in list(batches.items()):
        if label[0]!=key or label[1] not in ('Facade','Trim','Glazing'):
            continue
        if label[1]=='Trim' and label[2]!='Alu':
            continue
        local=[(*wall.local(x,y),z) for x,y,z in vertices]
        # A first-floor mullion reaches into the opaque ribbon beam. Treat
        # all eight block vertices together to avoid leaving its hidden cap.
        removed=set()
        if label[1]=='Trim':
            assert len(local)%8==0
            for i in range(0,len(local),8):
                box=local[i:i+8]
                if (all(-.155<=s<=extent+.155 and .009<d<1.792 for s,d,z in box)
                        and min(v[2] for v in box)<4.09 and max(v[2] for v in box)<4.89):
                    removed.update(range(i,i+8))
        else:
            removed={i for i,(s,d,z) in enumerate(local)
                     if -.155<=s<=extent+.155 and .009<d<1.792 and -.002<z<4.615}
        visible=[f for f in faces if not removed.issuperset(f)]
        if len(visible)==len(faces):
            continue
        if not visible:
            del batches[label]
            continue
        ids=sorted({i for f in visible for i in f})
        remap={i:j for j,i in enumerate(ids)}
        batches[label]=([vertices[i] for i in ids],[tuple(remap[i] for i in f) for f in visible])


def youth(w,sign,x):
    """White portal and two lines of raised lettering in the city opening photo."""
    from fieldwork import lettering
    def frame(a,y,z):
        return w.p(a,-y,z)
    w.portal(x,2.594,.613,2.573)
    w.box('Frame',x-1.297,x+1.297,.039,.611,2.746,3.221)
    for a,b in ((-1.297,-.773),(.846,1.297)):
        w.box('Frame',x+a,x+b,.038,.61,3.213,4.082)
    w.panel('Pane1',x-.773,x+.846,3.215,4.083,.103,w.glass)
    w.box('Zinc',x-1.536,x+1.314,.593,.711,2.858,3.025)
    lettering(sign,frame,'과천유스월드','Teal',x+.156,2.965,.773,2.107,.33)
    lettering(sign,frame,'Gwacheon Youthworld','Graphite',x-.202,2.678,.634,1.236,.108)
    lettering(sign,frame,'청소년이용시설','Graphite',x+.816,2.678,.634,.746,.112)
    # Small blue curved emblem and warm accent. Keep it in a separate
    # material group from the preserved INNOSPHERE mesh.
    cx=x-1.231
    vs=[]
    from math import pi,sin,cos
    for i in range(17):
        a=pi+i*pi/16
        for r in (.123,.18):
            vs.append(w.p(cx+r*cos(a),.776,2.947+r*sin(a)))
    sign('Navy',vs,[(j,j+1,j+3,j+2) for j in range(0,32,2)])
    w.box('Navy',cx-.175,cx-.099,.707,.775,2.959,3.171)
    w.box('Navy',cx-.287,cx-.099,.712,.779,3.102,3.174)
    w.box('Ochre',cx-.28,cx-.212,.777,.783,3.101,3.17)
    w.box('Navy',cx-.044,cx+.193,.708,.776,3.038,3.097)
    for d in (-1,1):
        w.slope('Navy',cx+.014,cx+.139,.71,.777,3.021-d*.049,3.021+d*.049,.049)
    # A fixed blue wayfinding post and seat are visible in both views.
    x=34.846
    bottom=w.grade(x,1.045)
    w.box('Navy',x-.194,x+.194,.958,1.101,bottom-.029,bottom+1.742)
    w.box('Frame',x-.115,x+.085,1.101,1.11,bottom+1.449,bottom+1.473)
    for d in (-1,1):
        w.slope('Frame',x-.117,x-.049,1.101,1.112,bottom+1.476,bottom+1.476+d*.061,.02)
    for i in range(5):
        w.box('Blue',x-.176+i*.071,x-.133+i*.071,1.102,1.108,bottom+.01,bottom+.193+i*.083)
    for x in (35.634,36.959):
        for d in (.805,1.231):
            w.box('Graphite',x-.038,x+.038,d-.037,d+.037,w.grade(x,d)-.026,.138)
        w.box('Steel',x-.04,x+.04,.744,1.286,.104,.169)
        w.box('Steel',x-.038,x+.038,.745,.786,.138,.571)
    for i in range(5):
        d=.781+i*.101
        w.box('Bark',35.424,37.161,d,d+.089,.165,.213)
    for z in (.313,.448):
        w.box('Earth',35.424,37.161,.783,.832,z,z+.116)


def stair(w):
    # Two broad treads following the local ground at the front apron.
    # Footprint is separate from both door approaches and the planted beds.
    a,b,d,e=STAIR
    for i,(near,far,z) in enumerate(((d,1.701,.022),(1.701,e,-.117))):
        w.box('Stone',a,b,near,far,z-.133 if not i else z-.12,z)
        w.box('Concrete',a,b,near,far,z,z+.029)
        w.box('Steel',a,b,far-.046,far,z+.029,z+.033)
        if i:
            w.skirt('Stone',a,b,z-.112,far-.001,w.trim)
        else:
            w.skirt('Stone',a,b,z-.115,near+.001,w.trim)
        for x in (a,b):
            nearz=w.grade(x,near)-.023
            farz=w.grade(x,far)-.023
            vs=[w.p(x,near,nearz),w.p(x,far,farz),w.p(x,far,z),w.p(x,near,z)]
            w.trim('Stone',vs if x==a else vs[::-1])
    for x in (a+.056,b-.056):
        for y,z in ((.653,.049),(1.621,.049),(2.055,-.088)):
            w.box('Obsidian',x-.024,x+.024,y-.026,y+.026,z,z+.986)
            w.box('Steel',x-.055,x+.055,y-.048,y+.048,z,z+.037)
        for z in (.516,1.014):
            w.box('Obsidian',x-.027,x+.027,.633,1.621,z,z+.047)
            block(w.trim,'Obsidian',lambda u,v,t:w.p(u,-v,t+(v+1.621)*.316),
                  x-.027,x+.027,-2.08,-1.621,z,z+.047)


def entrance(w,sign):
    mid=w.w/2
    # The preserved sign is centred at 3.63 m with its front 1.74 m out.
    # Keep the top of the bright portal and sign backing behind these letters.
    w.reveal(.018,5.929,2,.917,1.026,.523,True)
    w.reveal(5.929,mid-3.308,6,.105,.134,.393,False)
    w.portal(mid,6.616,1.451,3.101,True)
    w.box('Frame',mid-3.308,mid+3.308,.082,1.514,3.268,4.065)
    w.box('Alu',mid-3.355,mid+3.355,1.397,1.522,3.218,3.278)
    w.box('Zinc',mid-3.282,mid+3.282,1.476,1.546,4.029,4.066)
    for x in (mid-3.188,mid+3.188):
        for z in (.619,1.869,2.987):
            w.panel('Concrete',x-.107,x+.107,z,z+.008,1.454,w.trim)
    x=32.108
    w.reveal(mid+3.308,x-1.297,5,.306,.658,.529,True)
    w.reveal(x+1.297,w.w-.028,8,.511,.762,.542,True)
    youth(w,sign,x)
    stair(w)


def north_end(w,end):
    """Shallow portal shadow only. No parking route or hole in the city shell."""
    w.reveal(.015,4.219,3,.111,.15,.405,False)
    w.reveal(4.219,17.71,9,.078,.11,.172,False)
    for i in range(9):
        a=4.219+i*1.499
        w.box('Graphite',a,a+.058,.14,.403,.107,4.08)
        for j in range(28):
            z=.179+j*.138
            w.box('Obsidian',a+.055,a+1.496,.205,.394,z,z+.068)
            w.box('Steel',a+.056,a+1.494,.373,.398,z+.065,z+.075)
    w.stop(17.704,18.337,.52,4.077)
    w.skirt('Shade',18.337,26.139,3.521,.094)
    for a,b in ((18.344,18.628),(25.833,26.141)):
        w.stop(a,b,.469,3.527,'Stone')
        w.box('Steel',a,b,.456,.493,.18,.298)
    w.box('Obsidian',18.302,26.193,.052,.541,3.459,4.077)
    for i in range(4):
        z=3.543+i*.117
        w.box('Graphite',18.387,26.094,.44,.561,z,z+.049)
    w.reveal(26.145,end,2,.44,.343,.47,True)


def build(obj,component,h,batches):
    assert obj.name==KEY and abs(h-H)<.001 and obj['floors']==15
    pts=[tuple((v.co+obj.location)[:2]) for v in obj.data.vertices]
    assert len(pts)==17 and all(dist(a,b)<.003 for a,b in zip(pts,BASE))
    pavement=Pavement(obj)
    south,east,north,west=[Wall(obj,component,pavement,(pts[i],pts[j]))
                           for i,j in ((0,1),(1,3),(3,4),(4,0))]
    # Stop on an existing mullion, leaving the unseen portion in place.
    extent=20*north.w/round(north.w/1.48)
    clear_podium(KEY,east,east.w,batches)
    clear_podium(KEY,north,extent,batches)
    entrance(east,component('Sign'))
    north_end(north,extent)
    for side in (east,north):
        side.high_glass(h*2/15)
    for w,a in ((south,.013),(west,.013),(north,extent)):
        w.foot(a,w.w-.013)
    obj['profile']='innosphere_east_lobby_north_louvres'
    obj['front_grade_estimate']=True
