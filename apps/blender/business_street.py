"""Street elevations of Lexer, Kumkang Kind and Kwangdong.

Original GIS wall loops and ground vertices remain intact. Shape the upper
volumes only above those plinths. All roof equipment stays in RoofStudy.
See packages/gis/business-street-review.json for dated observations and limits.
"""
from math import cos, hypot, pi, radians, sin

LEXER, KUMKANG, KWANGDONG = 'B_13591', 'B_12832', 'B_12811'
BASE = {
    LEXER: (16,15,9,11,8,5,4,3,17),
    KUMKANG: (5,25,23,22,19,18,17,13,12,9,8,4,3),
    KWANGDONG: (21,18,17,19,13,12,9,8,5,4,3),
}
HEIGHTS = {LEXER:58.4, KUMKANG:70.86, KWANGDONG:75.62}
NAMES = {LEXER:'과천바른성모정형외과의원 · YOU&I 유앤아이의원 · 아라한의원 · 과천드림이비인후과 · save 연세세이브치과 · OUT P IN',
         KUMKANG:'Kumkang Kind', KWANGDONG:'Kwangdong'}
# Lexer 4–7F, 8–11F, 12–15F pitches from the published sales section.
LEX_LEVELS = (0.,4.95,9.8,14.6,17.6,20.6,23.6,26.8,29.8,32.8,35.8,38.8,42.8,46.8,50.8,54.8)
LEX_MIDDLE = ((-21.,-14.89),(20.96,-14.89),(20.96,9.66),
              (15.42,16.11),(-15.26,16.11),(-21.,10.005))
LEX_UPPER = ((-17.91,-13.81),(17.91,-13.81),(17.91,11.66),
             (15.15,15.94),(-14.9,15.94),(-17.91,12.11))
KD_LOBBY, KD_RAMP = 7.65, 3.24
KD_TOP = ((-17.,-16.62),(-.38,-16.62),(-.38,-14.62),(6.56,-14.62),
          (6.56,-16.62),(18.42,-16.62),(18.42,20.29),(-17.,20.29))
KG_LOBBY = 7.25


def rotate(key,p):
    a = radians(25.9 if key==LEXER else 16.8)
    x,y=p
    return x*cos(a)+y*sin(a),y*cos(a)-x*sin(a)


def _edges(ring):
    return zip(ring,ring[1:]+ring[:1])


def _shell(obj, component, h):
    """Share boundary vertices between successive podium skins and roof caps."""
    from sangsang import _triangles
    key=obj.name
    mesh=obj.data
    mapping=BASE[key]
    assert len(mesh.vertices)==2*len(mapping)
    assert {tuple(p.vertices[:2]) for p in mesh.polygons if len(p.vertices)==4}==set(_edges(mapping))
    assert all(abs(mesh.vertices[i].co.z)<.001 for i in mapping)
    ground=[tuple(mesh.vertices[i].co[:2]) for i in mapping]
    rings=[(ground,h)]
    if key==LEXER:
        rings=[(ground,LEX_LEVELS[3]),
               ([rotate(key,p) for p in LEX_MIDDLE],LEX_LEVELS[7]),
               ([rotate(key,p) for p in LEX_UPPER],h)]
    if key==KWANGDONG:
        # The longer SW projection belongs to the low garage head, not a tower.
        a,b,c,d=ground[:4]
        # Intersect the west wall with the line of the long south glazing.
        dx,dy=ground[4][0]-d[0],ground[4][1]-d[1]
        t=((d[0]-a[0])*dy-(d[1]-a[1])*dx)/((b[0]-a[0])*dy-(b[1]-a[1])*dx)
        assert .74<t<.82
        cut=_mix(a,b,t)
        rings=[(ground,KD_RAMP),([a,cut,*ground[3:]],KD_LOBBY),
               ([rotate(key,p) for p in KD_TOP],h)]
    pts,faces,index=[],[],{}
    def poly(points):
        ids=[]
        for p,z in points:
            k=(*p,z)
            if k not in index:
                index[k]=len(pts)
                pts.append(k)
            ids.append(index[k])
        faces.append(tuple(ids))
    for tri in mesh.polygons:
        if tri.normal.z<-.99:
            poly([(ground[mapping.index(i)],0.) for i in tri.vertices])
    roof=component('Roof')
    bottom=0
    for i,(ring,z) in enumerate(rings):
        for j,(a,b) in enumerate(_edges(ring)):
            if key==KWANGDONG and i==0 and j==0:
                poly([(a,bottom),(b,bottom),(b,z)])
                poly([(a,bottom),(b,z),(cut,z)])
                poly([(a,bottom),(cut,z),(a,z)])
            else:
                poly([(a,bottom),(b,bottom),(b,z),(a,z)])
        if key==KWANGDONG and i==0:
            tri=_triangles([cut,*ground[1:4]])
        elif i+1<len(rings):
            tri=_triangles(ring,rings[i+1][0])
        else:
            tri=_triangles(ring)
        for t in tri:
            poly([(p,z) for p in t])
            mat='Paving' if z<h else {LEXER:'Roof2',KUMKANG:'Roof0',KWANGDONG:'Roof1'}[key]
            roof(mat,[(obj.location.x+p[0],obj.location.y+p[1],z+.019) for p in t])
        bottom=z
    mesh.clear_geometry()
    mesh.from_pydata(pts,[],faces)
    mesh.update()
    assert abs(sum(p.area for p in mesh.polygons if p.normal.z>.99)-obj['area'])<.05
    return [ring for ring,_ in rings]


def _mix(a,b,t):
    return tuple(i+(j-i)*t for i,j in zip(a,b))


class Face:
    """Along-wall X, positive depth toward the street, local Z above plinth."""
    def __init__(self,obj,component,a,b):
        self.w=hypot(b[0]-a[0],b[1]-a[1])
        self.x,self.y=obj.location.x+a[0],obj.location.y+a[1]
        self.u,self.v=(b[0]-a[0])/self.w,(b[1]-a[1])/self.w
        self.skin,self.trim,self.detail,self.sign=(component(n) for n in ('Facade','Trim','Detail','Sign'))

    def xyz(self,x,y,z):
        return (self.x+self.u*x-self.v*y,self.y+self.v*x+self.u*y,z)

    def panel(self,mat,l,r,z,t,d):
        self.skin(mat,[self.xyz(x,-d,y) for x,y in ((l,z),(r,z),(r,t),(l,t))])

    def box(self,mat,l,r,z,t,a,b,fine=False):
        from architecture import block
        assert r>l and t>z and b>a,(mat,l,r,z,t,a,b)
        block(self.detail if fine else self.trim,mat,self.xyz,l,r,-b,-a,z,t)

    def text(self,mat,label,x,z,d,w,h):
        from fieldwork import lettering
        lettering(self.sign,self.xyz,label,mat,x,z,d,w,h)

    def glazing(self,l,r,z,t,n=1,color='Pane3',frame='Steel',d=.13):
        self.panel('Shade',l,r,z,t,d-.027)
        step=(r-l)/n
        for i in range(n):
            x=l+i*step
            self.panel(color,x+.03,x+step-.03,z+.062,t-.075,d)
        for i in range(n+1):
            x=l+i*step
            self.box(frame,x-.028,x+.028,z,t,d-.046,d+.038)
        for a in (z,t-.061):
            self.box(frame,l,r,a,a+.061,d-.025,d+.059)

    def door(self,center,width,low=.115,top=3.16):
        a,b=center-width/2,center+width/2
        self.glazing(a,b,low,top,2,'Pane1','Alu',.245)
        self.box('Alu',a-.027,b+.027,low-.058,low,.06,.428)
        for x in (center-.118,center+.118):
            self.box('Alu',x-.014,x+.014,low+.745,low+1.752,.332,.364,True)
            for z in (.832,1.68):
                self.box('Steel',x-.016,x+.016,low+z,low+z+.04,.222,.346,True)

    def canopy(self,l,r,z,reach):
        self.box('Wave',l,r,z,z+.078,.03,reach)
        self.box('Alu',l,r,z-.182,z+.106,reach-.09,reach+.068)
        n=max(1,round((r-l)/1.23))
        for i in range(n+1):
            x=l+(r-l)*i/n
            self.box('Alu',x-.038,x+.038,z-.173,z-.014,.07,reach)

    def fin(self,mat,x,z,t,near,far,width=.12):
        self.box(mat,x-width/2,x+width/2,z,t,near,far)

    def course(self,levels,n,back=False,light=False):
        """Glazed bays with expressed slab joints and occasional top vents."""
        pitch=self.w/n
        for j,(z,t) in enumerate(zip(levels,levels[1:])):
            self.panel('Steel',0,self.w,z,t,.048)
            self.panel('Pane0' if j>1 else 'Pearl',0,self.w,z+.034,z+.795,.062)
            for i in range(n):
                x=i*pitch
                mat='Pane1' if (i+2*j)%11==0 or light else ('Pane0' if back else 'Pane3')
                self.panel(mat,x+.019,x+pitch-.019,z+.822,t-.041,.083)
                if back and j%3==1 and i%5==1:
                    self.panel('Obsidian',x+.062,x+pitch-.062,t-.731,t-.116,.111)
                    for k in range(5):
                        y=t-.665+k*.113
                        self.panel('Zinc',x+.079,x+pitch-.079,y,y+.037,.123)
            self.box('Steel',0,self.w,z+.781,z+.831,.044,.129)
        for i in range(n+1):
            self.fin('Steel',i*pitch,levels[0],levels[-1],.031,.13,.041)


def _lexer(obj,component,rings,h):
    from frontage_grade import Pavement
    pavement=Pavement(obj)
    def elevation(ring,i):
        return Face(obj,component,ring[i],ring[(i+1)%len(ring)])
    ground,middle,upper=rings
    for i in (0,3,4,5,6,7,8):
        f=elevation(ground,i)
        if f.w<1:
            f.panel('Stone',0,f.w,.01,14.6,.064)
            continue
        _retail(f,i if i in (4,6) else 0,pavement)
    # Collinear surveyed edges split the main road front into 21.34+4.43 m.
    _retail(Face(obj,component,ground[1],ground[3]),1,pavement)
    for tier,ring,levels in ((1,middle,LEX_LEVELS[3:8]),(2,upper,LEX_LEVELS[7:])):
        for i in range(len(ring)):
            f=elevation(ring,i)
            w=f.w
            trim='Frame' if tier==2 else 'Clay'
            n=[10,7,1,8,1,7][i]
            if w<6:n=1
            f.panel('Earth' if tier==1 else 'Concrete',0,w,levels[0],levels[-1],.053)
            pitch=w/n
            for k,(z,t) in enumerate(zip(levels,levels[1:])):
                f.box(trim,0,w,z,z+.406,.02,.327)
                f.panel(trim,0,w,t-.296,t,.291)
                for j in range(n):
                    a,c=j*pitch,(j+1)*pitch
                    left=a+min(.485,.146*pitch)
                    right=c-min(.485,.146*pitch)
                    f.glazing(left,right,z+.568,t-.445,2,'Pane3' if tier==2 else 'Smoked','Graphite')
                    f.box('Graphite',left-.062,right+.062,z+.483,z+.565,.02,.386)
                    f.panel('Pane2',left,right,z+.569,z+1.254,.391)
                    f.box('Alu',left-.028,right+.028,z+1.244,z+1.285,.337,.422)
                    for pos in (left,right):
                        f.fin('Alu',pos,z+.52,z+1.258,.369,.419,.036)
                    if k>=4:
                        f.box('Graphite',left,right,t-1.11,t-1.035,.132,.196)
            for j in range(n+1):
                x=j*pitch
                thick=min(.598,.19*pitch)
                l,r=max(0,x-thick/2),min(w,x+thick/2)
                f.box(trim,l,r,levels[0],levels[-1],.034,.464)
                if j not in (0,n):
                    f.fin('Alu' if tier==2 else 'Earth',x,levels[0],levels[-1],.452,.524,.087)
            if tier==2:
                f.box('Frame',0,w,levels[-1],h,.03,.414)
                f.box('Zinc',.084,w-.084,h-.114,h,.056,.592)
                for k in (1.,1.88,2.79):
                    f.panel('Alu',0,w,levels[-1]+k,levels[-1]+k+.019,.427)
                if i in (0,3):
                    f.panel('Graphite',w*.25,w*.75,levels[-1]+1.02,h-.714,.438)
                    for k in range(10):
                        y=levels[-1]+1.11+k*.171
                        f.panel('Alu',w*.25,w*.75,y,y+.053,.46)
            if i==1:
                # Narrow glazed return along the left side of the main elevation.
                f.fin('Graphite',.23,levels[0],levels[-1],.405,.536,.434)
                for z,t in zip(levels,levels[1:]):
                    f.panel('Pane1',.074,.405,z+.045,t-.065,.542)
                    f.panel('Alu',.065,.411,z+.041,z+.073,.556)
                f.fin('Zinc',.421,levels[0],levels[-1],.455,.579,.031)
    obj['street_walls']=3


def _shopfront(f,side,pavement,l,r,top):
    """One street bay. Doors are level, neighbouring lights step with the paving."""
    def z(x,d):
        return pavement(*f.xyz(x,-d,0)[:2])
    def sample(a,b,depth):
        return [z(a+(b-a)*j/8,depth) for j in range(9)]
    left,right=l+.381,r-.381
    mid=(left+right)/2
    a,b=mid-.9635,mid+.9635
    # Continue the two pier faces below the existing slab. The legal
    # foundation remains at its original position and is never re-cut.
    for x,y in ((l,l+.38),(r-.38,r)):
        low=min(min(sample(x,y,d)) for d in (.04,.524))
        f.box('Stone',x,y,low-.06,.015,.033,.524)
    # Across the storefront build a discreet closed backing, so there is
    # no daylight under the threshold when viewed obliquely down the slope.
    floor=min(sample(l,r,.13))-.095
    f.panel('Graphite',l,r,floor,.015,.03)
    for x,y in ((left,a-.027),(b+.027,right)):
        # Use a narrower light at the steepest end of the main display.
        # The sill of a single wide sheet would otherwise float at one end.
        run=sample(x,y,.13)
        count=max(1,round((y-x)/(.77 if max(run)-min(run)>.3 else 1.18)))
        pitch=(y-x)/count
        for k in range(count):
            u,v=x+k*pitch,x+(k+1)*pitch
            # Each shop window gets a horizontal sill above its own high
            # end. A shallow varying plinth absorbs the residual crossfall.
            levels=sample(u,v,.13)
            sill=max(levels)+.096
            f.box('Graphite',u,v,min(levels)-.093,sill,.045,.192)
            f.box('Steel',u,v,sill,sill+.047,.081,.165)
            f.panel('Smoked',u+.027,v-.027,sill+.047,top-.066,.13)
            if side==4 and u>f.w*.22:
                # Blue privacy covering and a thin white band. Leave the
                # first bay clear where the street view shows the sill.
                f.panel('Blue',u+.027,v-.027,sill+.047,sill+1.74,.145)
                f.panel('Frame',u+.027,v-.027,sill+1.49,sill+1.568,.149)
            f.fin('Steel',u,min(levels)-.042,top,.084,.169,.056)
        f.fin('Steel',y,z(y,.13)-.046,top,.084,.169,.056)
        f.box('Steel',x,y,top-.066,top,.092,.186)
    # Translate leaves, pull handles and threshold together. The glazed
    # transom takes up the difference to the fixed first-storey soffit.
    land=sample(a,b,.245)+sample(a,b,.424)
    landing=max(land)
    f.box('Graphite',a-.027,b+.027,min(land)-.063,landing+.007,.063,.425)
    f.door(mid,b-a,low=landing+.065,top=landing+3.11)
    f.glazing(a,b,landing+3.11,top,2,'Smoked','Steel')
    for x in (a,b):
        f.fin('Steel',x,landing+3.11,top,.134,.244,.053)
    f.box('Alu',a-.031,b+.031,landing+3.11,landing+3.174,.14,.296)


def _save_mark(f,x,z):
    """Small white lower-case name on a blue enamel tooth silhouette."""
    outline=[(-1.04,.68),(-.91,1.005),(-.58,1.12),(0,.976),(.58,1.12),(.91,1.005),
             (1.04,.68),(.971,.25),(.78,-.46),(.655,-1.066),(.439,-1.13),
             (.326,-.959),(.155,-.429),(0,-.342),(-.155,-.429),(-.326,-.959),
             (-.439,-1.13),(-.655,-1.066),(-.78,-.46),(-.971,.25)]
    f.sign('Aqua',[f.xyz(x+u,-.567,z+v) for u,v in reversed(outline)])
    f.text('Frame','save',x,z+.342,.611,1.709,.624)


def _west_entry(f,pavement):
    """Gwacheon-daero 5-gil. Shallow relief stays within the existing piers."""
    def z(x,d=.13):
        return pavement(*f.xyz(x,-d,0)[:2])
    def levels(a,b,d=.13):
        return [z(a+(b-a)*i/16,d) for i in range(17)]
    w=f.w
    cut1,cut2=.315*w,.642*w
    low=min(levels(0,w))-.124
    f.panel('Obsidian',0,w,low,9.8,.043)
    # Left clerestory. Its sill is deliberately raised over dark wall
    # panels rather than aligned with the adjacent ground-level doors.
    a,b=.37,cut1-.276
    f.glazing(a,b,1.212,4.516,5,'Smoked','Graphite',.148)
    for i in range(6):
        y=1.162-i*.397
        f.box('Obsidian' if i%2 else 'Graphite',a,b,y-.373,y,.061,.157)
    f.box('Steel',a,b,1.128,1.214,.071,.288)
    # Centre: two fixed lights flanking a double door. Top lights share
    # its split, so the four mullion bays read through both parts.
    a,b=cut1+.276,cut2-.276
    mid=(a+b)/2
    l,r=mid-1.346,mid+1.346
    landing=max(levels(l,r,.245)+levels(l,r,.424))
    top=4.516
    door_top=landing+.42*(top-landing)
    f.box('Steel',l-.027,r+.027,min(levels(l,r))-.112,landing+.006,.06,.426)
    f.door(mid,r-l,low=landing+.064,top=door_top)
    f.glazing(l,r,door_top,top,2,'Pane3','Steel',.148)
    f.box('Alu',l-.03,r+.03,door_top,door_top+.083,.091,.301)
    for x,y in ((a,l-.028),(r+.028,b)):
        land=levels(x,y,.148)
        f.glazing(x,y,max(land)+.064,top,1,'Pane3','Steel',.148)
        f.box('Steel',x,y,min(land)-.113,max(land)+.064,.075,.229)
    for x in (l,r):
        f.fin('Steel',x,door_top,top,.124,.245,.052)
    # Right-hand garage opening. Render the recessed interior at the wall
    # plane. The stripes only occupy the apron between the two pier faces.
    a,b=cut2+.276,w-.37
    center=(a+b)/2
    f.panel('Obsidian',a,b,low,2.66,.071)
    f.box('Graphite',a,b,1.546,2.307,.097,.506)
    for text,x in (('OUT',a+(b-a)*.229),('P',center),('IN',a+(b-a)*.771)):
        f.text('Frame',text,x,1.923,.548,1.422,.466)
    for x,x1 in ((a+.175,center-.225),(center+.225,b-.175)):
        y=z(x,.287)
        f.box('Steel',x-.102,x+.102,y-.057,y+1.189,.163,.419)
        f.box('Yellow',x-.091,x+.091,y+.28,y+.862,.418,.435)
        f.box('Frame',x,x1,y+.998,y+1.109,.271,.369)
        for j in range(5):
            s=x+(x1-x)*(j+.13)/5
            f.box('Crimson',s,s+.236,y+1.002,y+1.107,.367,.377,True)
        for j in range(5):
            s=x+(x1-x)*(j+.09)/5
            f.detail('Cross',[f.xyz(u,-d,z(u,d)+.016) for u,d in
                             ((s,.483),(s+.323,.483),(s+.323,.112),(s,.112))])
    for y in (2.374,3.462):
        f.box('Steel',a,b,y,y+.915,.062,.287)
        f.panel('Obsidian',a+.078,b-.078,y+.047,y+.864,.299)
        f.box('Frame',a,b,y-.058,y+.023,.288,.442)
        for j in range(1,4):
            f.fin('Graphite',a+(b-a)*j/4,y+.046,y+.864,.291,.366,.071)
    # Two long dark balcony recesses on level 2, set back from the posts.
    f.box('Stone',0,w,4.548,5.12,.062,.466)
    f.box('Graphite',0,w,9.282,9.8,.061,.465)
    for a,b in ((.374,w/2-.225),(w/2+.225,w-.374)):
        f.glazing(a,b,5.144,9.186,8,'Smoked','Obsidian',.11)
        f.box('Steel',a,b,5.117,5.222,.063,.487)
        for j in range(9):
            x=a+(b-a)*j/8
            f.fin('Alu',x,5.197,6.353,.397,.448,.037)
            if j:
                f.panel('Pane1',x-(b-a)/8+.022,x-.022,5.219,6.309,.423)
        f.box('Alu',a,b,6.31,6.389,.368,.477)
    for x,y in ((0,.366),(cut1-.274,cut1+.274),(cut2-.274,cut2+.274),(w-.366,w)):
        base=min(levels(x,y,.518))-.097
        f.box('Concrete',x,y,base,5.12,.021,.519)
        for j in range(6):
            k=4.481-j*.926
            f.panel('Zinc',x,y,k,k+.021,.522)
    for x,y in ((0,.366),(w/2-.217,w/2+.217),(w-.366,w)):
        f.box('Concrete',x,y,5.12,9.8,.036,.522)


def _retail(f,side,pavement):
    w=f.w
    n=3 if side==1 else max(1,round(w/6.4))
    f.panel('Graphite',0,w,.015,14.6,.03)
    if side==6:
        _west_entry(f,pavement)
    pitch=w/n
    for i in range(n):
        l,r=i*pitch,(i+1)*pitch
        if pitch<3: continue
        for floor,(z,t) in enumerate(zip(LEX_LEVELS[:3],LEX_LEVELS[1:4])):
            if side==6 and floor<2:
                continue
            # Leave the unverified raised windows at the back alone.
            if side and floor==0:
                _shopfront(f,side,pavement,l,r,t-.27)
                continue
            f.glazing(l+.381,r-.381,z+.18,t-.27,max(2,round((pitch-.8)/1.2)),'Smoked')
            f.box('Graphite',l,r,z+.07,z+.169,.04,.411)
            f.box('Alu',l+.364,r-.364,z+3.21,z+3.265,.086,.189)
        pier_z=LEX_LEVELS[2] if side==6 else .015
        f.box('Stone',l,l+.38,pier_z,14.6,.033,.524)
        f.box('Stone',r-.38,r,pier_z,14.6,.033,.524)
    f.box('Graphite',0,w,13.955,14.6,.014,.564)
    if side==1:
        f.box('Navy',.434,w-.434,10.45,13.47,.295,.601)
        f.box('Yellow',.434,w-.434,10.318,10.449,.295,.606)
        f.text('Frame','과천바른성모',w*.318,11.964,.679,w*.472,1.944)
        f.text('Yellow','정형외과',w*.712,11.964,.679,w*.3,1.944)
        f.text('Frame','의원',w*.913,11.614,.673,w*.077,.853)
        f.box('Pane1',.434,w-.434,6.164,8.778,.281,.6)
        f.text('Frame','YOU&I 유앤아이의원',w*.5,7.46,.675,w*.789,1.47)
    elif side==4:
        f.box('Frame',w*.032,w*.261,11.41,13.08,.322,.546)
        f.text('Graphite','아라한의원',w*.147,12.23,.603,w*.206,1.013)
        f.box('Steel',w*.273,w*.545,11.41,13.08,.32,.546)
        f.text('Frame','과천드림',w*.337,12.31,.608,w*.109,.854)
        f.text('Brass','이비인후과',w*.465,12.31,.608,w*.138,.854)
        _save_mark(f,w*.592,12.08)
        f.box('Steel',w*.635,w*.969,11.41,13.08,.321,.546)
        f.text('Frame','연세세이브치과',w*.802,12.23,.604,w*.309,1.028)


def _kumkang_mark(f,x,z,d,r):
    # Blue circular crest and two simplified pale diagonals.
    pts=[f.xyz(x+r*cos(i*pi/20),-d,z+r*sin(i*pi/20)) for i in range(40)]
    f.sign('Navy',pts,[(0,j,j+1) for j in range(1,len(pts)-1)])
    for band in (-.06,.18):
        points=[(-.89,-.24+band),(-.22,.125+band),(.13,-.076+band),(.88,.25+band),
                (.88,.422+band),(.13,.104+band),(-.22,.31+band),(-.89,-.053+band)]
        f.sign('Frame',[f.xyz(x+a*r,-d-.027,z+b*r) for a,b in points])


def _metal(f,w,h,opening=False):
    n=max(1,round(w/.877))
    f.panel('Graphite',0,w,0,h,.069)
    for i in range(n):
        l,r=w*i/n,w*(i+1)/n
        color=('Zinc','Zinc','Graphite','Alu','Zinc','Steel','Zinc','Zinc')[i%8]
        f.panel(color,l+.014,r-.014,.043,h-.034,.111)
    if opening:
        f.glazing(.48,w-.48,.1,h-1.117,max(2,round(w/1.49)),color='Smoked',d=.143)
    f.box('Zinc',0,w,h-.109,h,.04,.241)


def _kumkang(obj,component,ring,h):
    def face(j,k=None):
        return Face(obj,component,ring[j],ring[(j+1)%len(ring) if k is None else k])
    # Three shades of grey factory-coated metal, documented by the supplier.
    levels=[KG_LOBBY+(h-KG_LOBBY-2.94)*j/13 for j in range(14)]
    for i in (0,1,2,3,4,5,6,7,8,10,11,12):
        f=face(i,10 if i==8 else None)
        w=f.w
        if w<4:
            _metal(f,w,h)
            continue
        front=i==8
        west=i==5
        back=i in (0,1)
        _metal(f,w,KG_LOBBY)
        f.glazing(.21,w-.21,.15,KG_LOBBY-.614,max(3,round(w/1.556)),'Smoked')
        if front:
            # Glazed corner bay, suspended entrance canopy and side ramp sign.
            for x in (.46,8.25,16.16,23.98,w-.46):
                f.box('Concrete',x-.313,x+.313,.018,KG_LOBBY,.006,.628)
                f.box('Alu',x-.358,x+.358,.025,.271,.052,.677)
            f.canopy(5.77,19.92,4.96,2.876)
            for x in (9.21,12.84,16.47):
                f.door(x,2.19)
            f.box('Graphite',5.68,20.04,4.69,5.615,2.887,3.134)
            _kumkang_mark(f,8.81,5.167,3.213,.349)
            f.text('Frame','Kumkang Kind',13.35,5.159,3.21,7.22,.616)
            f.box('Obsidian',24.48,31.34,.012,3.431,.108,.302)
            for z in (.113,.285,.475,3.039):
                f.box('Steel',24.483,31.337,z,z+.033,.282,.319)
            f.box('Navy',24.692,30.979,3.286,4.32,.574,.768)
            f.box('Alu',24.625,31.047,4.32,4.411,.517,.798)
            for x in (1.15,21.73):
                f.box('Stone',x,x+2.49,.08,.432,.77,1.263,True)
                for j in range(4):
                    a=.769+j*.131
                    f.box('Bark',x-.055,x+2.55,.43,.502,a,a+.115,True)
        if west:
            for z in (.148,1.307,2.466,3.625,4.784,5.943):
                f.box('Zinc',0,w,z,z+.047,.17,.346)
            f.box('Alu',0,w,KG_LOBBY-.57,KG_LOBBY,.154,.349)
            for j in range(31):
                x=w*(j+.5)/31
                if j%7 in (0,4):
                    f.box('Graphite',x-.382,x+.382,.02,KG_LOBBY,.12,.265)
            # Three greys are visible as full-height returns at the lower terrace.
            for j in range(28):
                a=w*j/28
                mat=('Steel','Zinc','Zinc','Alu','Zinc','Zinc','Graphite')[j%7]
                f.panel(mat,a+.01,a+w/28-.01,KG_LOBBY-1.284,KG_LOBBY-.163,.383)
                if j<4 or j>23:
                    f.panel(mat,a+.01,a+w/28-.01,.038,KG_LOBBY-1.315,.383)
                else:
                    f.panel('Wave',a+.024,a+w/28-.024,KG_LOBBY,KG_LOBBY+1.08,.37)
                    f.fin('Alu',a,KG_LOBBY,KG_LOBBY+1.119,.337,.398,.036)
        if i==10:
            _metal(f,w,KG_LOBBY*1.62,opening=True)
        n=max(4,round(w/1.327))
        f.course(levels,n,back=back,light=front)
        # Major silver blades are broken at two broad glass bands and the
        # darker grille strip. Narrow lines in the glass are separate.
        gaps=[levels[3],levels[7],levels[9]]
        f.panel('Obsidian',0,w,levels[10]+.782,levels[10]+2.584,.176)
        for j in range(9):
            z=levels[10]+.845+j*.19
            f.panel('Steel',0,w,z,z+.036,.19)
        for j in range(n+1):
            x=j*w/n
            c=('Zinc','Alu','Zinc','Graphite','Alu','Zinc')[j%6]
            for lo,hi in ((levels[0],gaps[0]-.82),(gaps[0]+.53,gaps[1]-.91),
                          (gaps[1]+.55,gaps[2]-.712),(gaps[2]+.55,levels[10]+.78),
                          (levels[10]+2.6,h-.159)):
                f.fin(c,x,lo,hi,.095,.447,.151)
            if j<n and j%6==2:
                for k in (3,5,8):
                    z=levels[k]+2.872
                    f.box('Graphite',x+.086,x+w/n-.086,z,z+.364,.103,.17)
                    f.box('Steel',x+.086,x+w/n-.086,z+.298,z+.386,.123,.356)
        for y in gaps:
            f.panel('Pane2',0,w,y-.68,y+.45,.15)
            for j in range(n+1):
                f.fin('Steel',j*w/n,y-.68,y+.45,.128,.173,.043)
        f.panel('Steel',0,w,levels[-1],h,.079)
        for j in range(2*n+1):
            f.fin('Zinc',j*w/(2*n),levels[-1],h,.068,.267,.063)
        f.box('Graphite',0,w,h-.137,h,.032,.574)
        if front:
            _kumkang_mark(f,2.273,h-2.683,.593,1.151)
            f.text('Frame','Kumkang',7.375,h-1.986,.652,7.18,1.339)
            f.text('Frame','Kind',5.526,h-3.272,.652,3.446,1.166)


def _kwangdong_mark(f,x,z,d,r):
    """Simplified interlocking arcs mounted ahead of the fins."""
    for side in (-1,1):
        pts=[]
        for j in range(21):
            u=j/10-1
            for thickness in (-.115,.115):
                pts.append(f.xyz(x+r*1.32*u,-d,z+r*(side*.47*sin(pi*(u+.57))+thickness)))
        f.sign('Crimson',pts,[(2*i,2*i+2,2*i+3,2*i+1) for i in range(20)])


def _box_front(f,lo,hi,drop):
    # Actual recess into the south face. Finish the folded underside and
    # the two vertical cheek plates, preserving the original wall at the rear.
    w=f.w
    f.panel('Pane0',.16,w-.16,lo+.13,hi-.093,drop)
    for x in (.14,w-.14):
        f.box('Steel',x-.055,x+.055,lo,hi,.06,drop+.033)
    for j in range(6):
        x=.13+j*(w-.26)/5
        f.fin('Alu',x,lo,hi,.106,drop+.103,.122)
        def slope(u,y,z):
            return f.xyz(u,y,z+lo+(drop+y)*(-1.627/drop))
        from architecture import block
        block(f.detail,'Alu',slope,x-.055,x+.055,-drop-.123,-.02,-.128,.02)
    f.box('Steel',.132,w-.132,hi-.121,hi,.052,drop+.031)
    f.box('Graphite',.122,w-.122,lo-.19,lo,.069,drop+.035)
    for y in (lo+.882,lo+(hi-lo)/2):
        f.box('Zinc',.12,w-.12,y,y+.046,drop-.015,drop+.062)
    for j in range(5):
        f.panel('Pane1',.223+(w-.26)*j/5,.05+(w-.26)*(j+1)/5,lo+.958,lo+1.67,drop+.021)


def _kwangdong(obj,component,rings,h):
    base,lobby,tower=rings
    for start,finish in ((base[1],base[2]),(base[2],base[3])):
        f=Face(obj,component,start,finish)
        w=f.w
        f.panel('Graphite',0,w,.035,KD_RAMP,.077)
        f.box('Stone',0,w,.069,.759,.03,.184)
        f.box('Crimson',0,w,KD_RAMP-.337,KD_RAMP,.046,.497)
        f.box('Alu',0,w,KD_RAMP-.049,KD_RAMP,.135,.57)
    f=Face(obj,component,lobby[1],base[1])
    _metal(f,f.w,KD_RAMP)
    for j,(a,b) in enumerate(_edges(lobby)):
        f=Face(obj,component,a,b)
        w=f.w
        if j==1:
            f.glazing(.087,w-.087,KD_RAMP+.05,KD_LOBBY-.067,6)
            continue
        if j==5:
            continue
        if j==4:
            f=Face(obj,component,lobby[4],lobby[6])
            w=f.w
            f.glazing(.201,w-.201,.108,KD_LOBBY-.112,5,'Pane1','Alu')
            for x in (w*.33,w*.67):
                f.door(x,1.993)
            for x in (.021,w-.44):
                f.box('Frame',x,x+.419,.04,KD_LOBBY,.058,.83)
            f.box('Frame',0,w,6.838,KD_LOBBY,.033,1.032)
            _kwangdong_mark(f,w*.245,7.216,1.088,.294)
            f.text('Graphite','Kwangdong',w*.571,7.157,1.106,3.479,.504)
            f.canopy(.054,w-.054,KD_LOBBY-.116,.827)
        else:
            f.glazing(.064,w-.064,.123,KD_LOBBY-.238,max(2,round(w/1.4)))
            f.box('Alu',0,w,KD_LOBBY-.225,KD_LOBBY,.063,.341)
            n=max(1,round(w/1.42))
            for i in range(n+1):
                f.fin('PearlWhite',i*w/n,.031,KD_LOBBY,.083,.325,.123)
        if j==2:
            # Planting plinth and planted kerb, situated between both returns.
            f.box('Stone',.153,w-.336,.017,.492,.741,1.742,True)
            f.box('Lawn',.251,w-.431,.426,.568,.813,1.664,True)
            for i in range(27):
                x=.437+i*(w-.96)/26
                f.box(('Leaf0','Leaf1','Leaf2')[i%3],x-.165,x+.165,.54,.73+.059*(i%4),.916,1.57,True)
    levels=[KD_LOBBY]+[KD_LOBBY+(h-KD_LOBBY-2.19)*i/14 for i in range(1,15)]
    for i,(a,b) in enumerate(_edges(tower)):
        f=Face(obj,component,a,b)
        w=f.w
        n=max(1,round(w/1.36))
        f.course(levels,n,back=i in (6,7))
        f.panel('Pane1',0,w,levels[-1],h,.069)
        if i==2:
            for lo,hi,d in ((18.172,32.18,1.922),(37.31,46.298,2.392),(56.805,64.91,2.347)):
                _box_front(f,lo,hi,d)
            continue
        if i in (1,3):
            continue
        # The completion photo shows continuous pale blades passing each slab.
        n=17 if i==0 else 10 if i==4 else max(2,round(w/1.056))
        for j in range(n+1):
            x=j*w/n
            depth=.478 if i in (0,4) else .263
            f.fin('PearlWhite',x,KD_LOBBY,h-.021,.093,depth,.116)
            f.fin('Alu',x+.035,KD_LOBBY,h-.061,depth-.005,depth+.029,.044)
        if i==0:
            _kwangdong_mark(f,2.535,h-5.462,.756,1.143)
            f.text('Graphite','Kwangdong',9.521,h-5.427,.683,10.416,2.141)
            f.text('Frame','Kwangdong',9.526,h-5.338,.781,10.368,2.134)


def build(obj,component,h,batches):
    key=obj.name
    assert key in BASE and abs(h-HEIGHTS[key])<.001 and obj['floors']==15
    for name in list(batches):
        if name[0]==key and name[1] in {'Facade','Trim','Detail','Glazing','Entry','Sign',
                                        'Equipment','Aerial','Roof','Elevation'}:
            del batches[name]
    rings=_shell(obj,component,h)
    if key==LEXER:
        _lexer(obj,component,rings,h)
    elif key==KUMKANG:
        _kumkang(obj,component,rings[0],h)
    else:
        _kwangdong(obj,component,rings,h)
    obj['profile']='business_street'
    obj['observed_sign']=NAMES[key]
    obj['reviewed_front']='east and northeast' if key==LEXER else 'south'

