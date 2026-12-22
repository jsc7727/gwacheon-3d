"""Gail 1-ro 21 and 22. Retain each surveyed shell and existing pitched roof.

Retire r1's generic panels on the newly observed returns. The ridge is
unchanged. Sills, flashing, flutes, signs and window sizes are estimates.
"""
from math import ceil, cos, pi, sin

from frontage_grade import Pavement
from lane6_shops import Street


HALL, HOUSE = KEYS = 'B_13971', 'B_417'
EDGES = {
    # 8 -> 4 -> 3. The intermediate vertex differs from the chord by 0.19 mm.
    HALL: ((-304.502,670.497),(-303.472,680.389)),
    HOUSE: ((-253.580,690.247),(-257.031,676.053)),
}


def strip_front(key,w,batches):
    """Retire the complete projected bay, including its old side glazing.

    The old house_studies bay projects 1.21 m. Generic shop cutoffs would
    leave its front suspended in mid-air. Preserve all unrelated faces.
    """
    for group,(pts,faces) in list(batches.items()):
        if group[0]!=key or group[1] not in ('Facade','Trim','Glazing'):
            continue
        depth = 1.216 if key==HOUSE and w.w>14 else .59
        cut = {i for i,(x,y,z) in enumerate(pts)
               for s,d in [w.local(x,y)] if -.204<s<w.w+.204 and .008<d<depth}
        kept = [f for f in faces if not cut.issuperset(f)]
        if len(kept)==len(faces):
            continue
        if not kept:
            del batches[group]
            continue
        ids = sorted({i for f in kept for i in f})
        ix = {old:new for new,old in enumerate(ids)}
        batches[group] = ([pts[i] for i in ids],[tuple(ix[v] for v in f) for f in kept])


class Front(Street):
    def base(self,door=None):
        for l,r in (((.002,door[0]),(door[1],self.w-.002)) if door else ((.002,self.w-.002),)):
            self.skirt('Stone',l,r,.207,.103,self.trim)
            self.box('Zinc',l,r,.017,.129,.203,.242)
            self.box('Alu',l,r,.117,.139,.238,.251)

    def slopes(self):
        # Read the actual crest, including the extra cut introduced by the
        # original bisect. The drawing of the front never moves ridge vertices.
        for (a,b),(x,y) in zip(self.top,self.top[1:]):
            if x-a>.001:
                yield max(0.,a),min(self.w,x),b,y

    def folded_row(self,z,step,flat=False):
        # Clip each fold to the as-modelled gable. Corners are shared between
        # neighbouring trapezoids, so the shading comes from real depth.
        for a,x,b,t in self.slopes():
            top = lambda u:b+(t-b)*(u-a)/(x-a)-.075
            shape = ((0,1,.064,.064,'Alu'),) if flat else (
                (0,.16,.064,.079,'Alu'),(.16,.82,.079,.079,'Alu'),
                (.82,.95,.079,.064,'Zinc'),(.95,1,.064,.064,'Steel'))
            for lo,hi,d,e,mat in shape:
                corners = [(a,d,z+lo*step),(x,d,z+lo*step),
                           (x,e,z+hi*step),(a,e,z+hi*step)]
                clipped=[]
                for p,q in zip(corners,corners[1:]+corners[:1]):
                    f,g=top(p[0])-p[2],top(q[0])-q[2]
                    if f>=0:
                        clipped.append(p)
                    if f*g<0:
                        clipped.append(tuple(u+(v-u)*f/(f-g) for u,v in zip(p,q)))
                if len(clipped)>=3:
                    self.skin(mat,[self.p(*pt) for pt in clipped])

    def rake(self):
        for a,x,b,t in self.slopes():
            self.slope('Graphite',a,x,.008,.297,b-.031,t-.031,.193)
            self.slope('Obsidian',a,x,.025,.325,b-.012,t-.012,.091)
            self.slope('Steel',a,x,.302,.337,b-.112,t-.112,.023)
            self.slope('Zinc',a,x,.292,.318,b-.215,t-.215,.028)
            n=ceil((x-a)/1.39)
            for j in range(1,n):
                u=a+(x-a)*j/n
                h=b+(t-b)*j/n
                self.box('Steel',u-.013,u+.013,.302,.342,h-.175,h-.012)

    def lintel(self,left,right,top):
        n=ceil((right-left+.21)/.098)
        step=(right-left+.21)/n
        self.panel('Earth',left-.105,right+.105,top+.038,top+.219,.073)
        for i in range(n):
            x=left-.105+i*step
            self.box('Clay',x+.005,x+step-.004,.062,.119,top+.045,top+.214)
        self.box('Earth',left-.119,right+.119,.049,.219,top-.018,top+.042)

    def recess(self,left,right,base,top,n):
        self.opening(left,right,base,top,n,(0,),'Smoked','Earth')
        self.lintel(left,right,top+.039)
        self.box('Concrete',left-.133,right+.133,.047,.274,base-.169,base-.079)
        self.box('Zinc',left-.14,right+.14,.228,.283,base-.115,base-.078)


def sheet(w,door=None,side=False):
    # A repeated strip of narrow ribs and a flat strip make up each course.
    # Keep the folds clipped against the *actual* shell, including split edges.
    w.base(door)
    course=.974
    for i in range(ceil((max(v for _,v in w.top)-.238)/course)):
        z=.238+i*course
        for j in range(6):
            w.folded_row(z+.083*j,.083)
        w.folded_row(z+.498,course-.498,True)
    w.rake()
    for x in (.044,w.w-.044):
        w.box('Alu',x-.047,x+.047,.006,.123,.251,w.height(x)-.111)
        w.box('Zinc',x-.013,x+.013,.123,.133,.286,w.height(x)-.167)
    for x in ([w.w*i/4 for i in range(1,4)] if side else [5.031]):
        w.box('Cover',x-.029,x+.029,.042,.098,.235,w.height(x)-.128)
        w.box('Alu',x-.022,x+.022,.089,.109,.251,w.height(x)-.163)
    if not side:
        return
    # Shallow fascia with dark retaining straps. Do not infer a raised railing.
    for a,b,z,t in w.slopes():
        w.slope('Cover',a,b,.133,.327,z-.075,t-.075,.263)
        w.slope('Alu',a,b,.288,.352,z-.047,t-.047,.061)
        w.slope('Graphite',a,b,.103,.341,z-.302,t-.302,.082)
        n=ceil((b-a)/.951)
        for i in range(n):
            x=a+(b-a)*(i+.5)/n
            h=w.height(x)
            w.box('Graphite',x-.032,x+.032,.301,.362,h-.438,h-.028)
            w.box('Steel',x-.021,x+.021,.063,.344,h-.482,h-.419)
    for x in (.12,w.w-.12):
        w.pier('Zinc',x-.053,x+.053,w.height(x)-.304,.212)
        w.box('Alu',x-.022,x+.022,.208,.217,.143,w.height(x)-.337)
        for z in (.398,2.357,4.281,6.172):
            w.box('Graphite',x-.071,x+.071,.129,.225,z,z+.034)


def sash(w,x,z,width,height,panes,tint='Smoked'):
    # The photographed pale head and jambs are much wider than the mullion.
    l,r=x-width*.5,x+width*.5
    b,t=z-height*.5,z+height*.5
    w.panel('Shade',l,r,b,t,.102)
    w.panel(tint,l+.095,r-.095,b+.09,t-.09,.128,w.glass)
    for u in (l,r-.113):
        w.box('Frame',u,u+.113,.069,.219,b,t)
    for y in (b,t-.113):
        w.box('Frame',l+.113,r-.113,.065,.214,y,y+.113)
    w.box('Alu',l-.014,r+.014,.065,.234,b-.028,b+.012)
    w.box('Steel',l+.112,r-.112,.126,.142,t-.141,t-.111)
    if panes==2:
        w.box('Frame',x-.034,x+.034,.105,.192,b+.097,t-.097)


def south_hall(w):
    # Four high lights and one narrow opening above the sloping service strip.
    # The low door relief changes neither collision geometry nor access.
    mid=w.w*.5
    sheet(w,(mid-.485,mid+.485),True)
    for i in range(4):
        sash(w,w.w*(i+.5)/4,4.798,1.924,1.131,1,'Pane1')
    w.skirt('Shade',mid-.514,mid+.514,2.268,.119)
    w.skirt('Cover',mid-.438,mid+.438,2.187,.151)
    for x in (mid-.469,mid+.469):
        w.pier('Alu',x-.036,x+.036,2.239,.184)
    w.box('Alu',mid-.512,mid+.512,.104,.193,2.185,2.272)


def hall_sign(w,sign):
    from fieldwork import lettering
    def frame(s,y,z):
        return w.p(s,-y,z)
    # The ring in the third character is a basketball in the road view.
    # Separate the bottom contour of 농 on the shared bold Korean typeface.
    x,z = 3.36,4.045
    def without_ring(mat,pts,faces):
        ring={i for i,(a,b,c) in enumerate(pts)
              if x-.85<w.local(a,b)[0]<x-.062 and c<z-.071}
        keep=[f for f in faces if not ring.issuperset(f)]
        ids=sorted({i for f in keep for i in f})
        remap={v:i for i,v in enumerate(ids)}
        condensed(mat,[pts[i] for i in ids],[tuple(remap[v] for v in f) for f in keep])
    # Retain r1 glyph topology and 농 mask. The projected lettering is more
    # condensed, with a round basketball at the bottom of the third glyph.
    def condensed(mat,pts,faces):
        adjusted=[]
        for u,v,h in pts:
            s,d=w.local(u,v)
            adjusted.append(w.p(3.332+.556*(s-x),d,3.526+.81*(h-z)))
        sign(mat,adjusted,faces)
    w.box('Obsidian',1.628,8.371,.088,.167,3.419,3.617)
    # Shape the dark backing around each glyph, with short fillets at each end.
    for i,(bottom,top) in enumerate(((3.079,3.955),(3.107,3.964),(3.074,3.929),
                                    (3.132,3.931),(3.201,3.876),(3.075,3.954))):
        left=1.791+.507*i
        right=left+.542
        radius=.111
        outline=[]
        for j,(cx,cz) in enumerate(((right-radius,bottom+radius),(right-radius,top-radius),
                                    (left+radius,top-radius),(left+radius,bottom+radius))):
            for k in range(6):
                angle=(j-1+k/5)*pi/2
                outline.append((cx+radius*cos(angle),cz+radius*sin(angle)))
        d=.213+(i%2)*.003
        n=len(outline)
        verts=[w.p(a,b,c)for b in (.154,d) for a,c in outline]
        faces=[(n,n+j,n+j+1)for j in range(1,n-1)]
        faces.extend((0,j+1,j)for j in range(1,n-1))
        faces.extend((j,(j+1)%n,n+(j+1)%n,n+j)for j in range(n))
        w.trim('Obsidian',verts,faces)
    w.box('Violet',5.017,8.188,.119,.196,3.299,3.759)
    w.box('Frame',5.036,8.169,.189,.211,3.324,3.734)
    # Omit secondary contact text and keep only the confirmed branch label.
    lettering(without_ring,frame,'링담농구교실','Frame',x,z,.254,5.015,.802)
    lettering(sign,frame,'과천지정타점','Navy',5.704,3.529,.226,1.20,.176)
    lettering(sign,frame,'21','Frame',4.692,2.179,.212,.281,.153)
    cx,cz,r=3.099,3.326,.129
    ring=[w.p(cx+r*cos(i*pi/18),.292,cz+r*sin(i*pi/18)) for i in range(36)]
    sign('Ochre',ring,[(0,i,i+1) for i in range(1,35)])
    # Curved seams on the raised ball motif.
    for axis,curve in ((True,0),(False,0),(False,.47),(False,-.47)):
        seam=[]
        for i in range(17):
            h=i/8-1
            y=h*r*.975
            v=curve*r*(1-h*h)
            for offset in (-.005,.005):
                dx,dy=(y,v+offset) if axis else (v-offset,y)
                seam.append(w.p(cx+dx,.296,cz+dy))
        sign('Obsidian',seam,[(i,i+2,i+3,i+1) for i in range(0,32,2)])


def hall(w,sign):
    left,right=5.213,7.035
    sheet(w,(left+.014,right-.014))
    # One tall storey. The two upper windows are not a second floor.
    for centre in (2.548,7.466):
        sash(w,centre,4.767,1.887,1.146,1)
    sash(w,2.514,1.556,1.907,1.123,2,'Pane3')
    # A pale screen behind the left half, subordinate to the central bar.
    w.panel('Concrete',1.692,2.477,1.114,1.996,.147,w.trim)
    mid=(left+right)*.5
    w.skirt('Obsidian',left,right,2.262,.112)
    for l,r in ((left+.042,mid-.011),(mid+.011,right-.042)):
        w.skirt('Graphite',l,r,2.201,.171)
        w.panel('Steel',l+.029,r-.029,.016,2.166,.177,w.trim)
        for z in (.048,2.143):
            w.box('Graphite',l+.032,r-.032,.177,.191,z,z+.018)
    for x in (left+.014,right-.014):
        w.pier('Alu',x-.045,x+.045,2.265,.218)
        for z in (.374,1.844):
            w.box('Zinc',x-.016,x+.016,.215,.236,z,z+.137)
    w.box('Alu',left-.029,right+.029,.109,.213,2.202,2.274)
    for x in (mid-.194,mid+.194):
        w.box('Alu',x-.024,x+.024,.243,.296,.514,1.599)
        for z in (.617,1.455):
            w.box('Steel',x-.021,x+.021,.166,.257,z,z+.039)
        u=(x+mid)*.5
        w.box('Alu',u-.022,u+.022,.166,.207,1.015,1.059)
    w.box('Frame',4.481,4.903,.085,.152,2.025,2.333)
    w.box('Navy',4.501,4.883,.142,.198,2.045,2.313)
    # Sloped folded metal canopy, contrasting underside and continuous front lip.
    w.box('Alu',4.976,7.394,.087,.795,2.483,2.553)
    w.box('Zinc',4.951,7.422,.745,.817,2.486,2.606)
    w.box('Frame',4.951,7.422,.772,.834,2.441,2.508)
    for i in range(5):
        x=4.984+.48*i
        w.trim('Cover',[w.p(x,.105,2.805),w.p(x,.804,2.59),
                        w.p(x+.48,.804,2.59),w.p(x+.48,.105,2.805)])
    for x in (4.98,7.375):
        end=[w.p(x,d,z)for d,z in ((.095,2.546),(.8,2.546),(.8,2.599),(.095,2.811))]
        w.trim('Alu',end if x<5 else end[::-1])
    for x in (5.222,7.041):
        w.box('Steel',x-.029,x+.029,.081,.741,2.388,2.484)
    hall_sign(w,sign)


def brick(w):
    # Warm face brick with fine staggered joints. Reserve the original
    # red-brick PBR for the recessed lintel heads, not the yellow field.
    w.base()
    for a,x,b,t in w.slopes():
        w.skin('Sand',[w.p(s,.048,h) for s,h in ((a,.234),(x,.234),(x,t-.054),(a,b-.054))])
    # Long horizontal bands visible behind the pipework. The course module
    # and reveal depths are inferred, not an as-built brick specification.
    pitch=.225
    for i in range(ceil((max(z for x,z in w.top)-.244)/.078)):
        z=.244+i*.078
        start=-pitch/2 if i%2 else 0.
        for j in range(ceil((w.w-start)/pitch)):
            l=max(.002,start+j*pitch+.004)
            r=min(w.w-.002,start+(j+1)*pitch-.004)
            if r-l<.015:
                continue
            lo=min(z+.07,w.height(l)-.076)
            hi=min(z+.07,w.height(r)-.076)
            if min(hi,lo)-z<.01:
                continue
            # Slight offsets across whole courses make side lighting legible.
            depth=.059 if i%2 else .057
            w.skin('Ochre',[w.p(x,depth,h) for x,h in ((l,z),(r,z),(r,hi),(l,lo))])
        if i in (35,55):
            w.panel('Sand',.002,w.w-.002,z,z+.069,.064,w.trim)


def pipe(w,s):
    # Dark downspout with ring clamps, anchored along the plinth.
    z=w.grade(s,.161)+.058
    n=12
    for b,t,r,mat in [(z,6.536,.054,'Earth')]+[
            (v,v+.039,.063,'Graphite')for v in (.399,2.377,4.326,6.173)]:
        p=[w.p(s+r*cos(j*2*pi/n),.142+r*sin(j*2*pi/n),h)
           for h in (b,t) for j in range(n)]
        faces=[(j,j+n,(j+1)%n+n,(j+1)%n)for j in range(n)]
        faces.extend((tuple(range(n)),tuple(reversed(range(n,2*n)))))
        w.trim(mat,p,faces)
        if mat=='Graphite':
            w.box(mat,s-.025,s+.025,.044,.136,b,t)
    w.box('Earth',s-.067,s+.067,.056,.235,6.422,6.639)


def return_house(w):
    # 10→9 is the outward-facing 4.014 m return. The observed half-round
    # sits on that face, not the much longer west elevation.
    brick(w)
    w.rake()
    for x in (1.024,2.986):
        w.opening(x-.285,x+.285,4.352,5.409,1,(),'Pane3','Earth')
        w.box('Concrete',x-.342,x+.342,.052,.263,4.277,4.357)
    w.opening(.968,3.034,1.125,2.727,2,(),'Pane1','Frame')
    w.box('Frame',.923,3.079,.066,.212,1.021,1.139)
    w.box('Alu',.908,3.094,.202,.238,1.007,1.062)
    x0,z0,r=w.w*.5,5.847,1.013
    # Recessed fanlight with a turned header and dark intrados. No interior.
    arc=lambda j,r,d:w.p(x0+r*cos(pi*j/32),d,z0+r*sin(pi*j/32))
    w.glass('Smoked',[w.p(x0,.143,z0)]+[arc(i,r,.143) for i in range(33)],
            [(0,i,i+1) for i in range(1,33)])
    for i in range(32):
        w.trim('Earth',[arc(i,r,.204),arc(i,r+.071,.204),
                        arc(i+1,r+.071,.204),arc(i+1,r,.204)])
        w.trim('Zinc',[arc(i,r,.204),arc(i+1,r,.204),arc(i+1,r,.111),arc(i,r,.111)])
        w.trim('Clay',[arc(i+.034,r+.074,.124),arc(i+.034,r+.191,.124),
                       arc(i+.966,r+.191,.124),arc(i+.966,r+.074,.124)])
    w.box('Earth',x0-r-.083,x0+r+.083,.032,.231,z0-.087,z0+.009)


def house(w):
    brick(w)
    # Horizontal eaves belong to the west elevation. The low gable visible
    # from the south-west is on the return, not a second west-facing peak.
    for l,r,h in ((-.047,7.492,7.167),(7.122,w.w+.065,6.754)):
        w.box('Earth',l,r,.022,.443,h-.235,h-.058)
        w.box('Graphite',l,r,.384,.487,h-.141,h)
        w.box('Zinc',l,r,.443,.498,h-.048,h+.014)
    for x in (7.272,14.088):
        pipe(w,x)
    w.recess(6.318,6.973,2.382,3.093,1)
    w.box('Frame',6.611,6.678,.173,.225,2.382,3.093)
    w.recess(6.387,6.915,5.364,6.063,1)
    # Pale three-light bay with glazed returns and a silver apron.
    l,r=.697,6.254
    bottom,top=4.031,6.556
    w.box('Frame',l-.173,r+.173,.042,1.173,3.295,3.472)
    w.box('Steel',l-.123,r+.123,.041,1.037,3.471,bottom)
    w.box('Frame',l-.154,r+.154,.042,1.188,top,top+.196)
    w.box('Zinc',l-.181,r+.181,.045,1.201,top+.188,top+.245)
    for x in (l,r):
        w.box('Frame',x-.086,x+.086,.028,1.109,3.416,top+.059)
        side=1 if x==r else -1
        pts=[w.p(x+side*.091,d,z) for d,z in
             ((1.052,bottom+.034),(.072,bottom+.034),(.072,top-.068),(1.052,top-.068))]
        w.glass('Pane0',pts if side>0 else pts[::-1])
        for d in (.088,.571,1.032):
            w.box('Frame',x-.104,x+.104,d-.029,d+.029,bottom,top)
    for i in range(3):
        a=l+(r-l)*i/3
        b=a+(r-l)/3
        w.box('Alu',a+.008,b-.008,1.032,1.061,3.485,bottom-.033)
        for j in range(2):
            x=a+(b-a)*j/2
            end=x+(b-a)/2
            w.panel('Pane1' if j==0 else 'Pane3',x+.028,end-.028,bottom+.045,top-.046,1.058,w.glass)
            w.box('Steel',x+.035,end-.035,1.056,1.079,bottom+.064,bottom+.088)
            if j:
                w.box('Frame',x-.024,x+.024,1.039,1.113,bottom,top)
        for x in ((a,b) if i==2 else (a,)):
            w.box('Frame',x-.041,x+.041,1.025,1.144,bottom,top)
    for z in (bottom,top):
        w.box('Frame',l-.06,r+.06,.071,1.161,z-.047,z+.048)
    w.box('Alu',l-.074,r+.074,1.131,1.174,bottom-.082,bottom-.04)
    # Tall window in the lower wing, one upper pane over a pair below.
    l,r=8.855,9.752
    w.opening(l,r,2.971,5.357,1,(),'Pane0','Frame')
    for x in (l,r):
        w.box('Frame',x-.063,x+.063,.161,.237,2.93,5.412)
    w.box('Frame',l-.031,r+.031,.149,.235,3.826,3.907)
    w.box('Frame',(l+r)*.5-.027,(l+r)*.5+.027,.151,.224,2.994,3.849)
    for i in range(16):
        z=3.047+i*.046
        w.panel('Blind',l+.064,r-.064,z,z+.005,.164,w.trim)
    w.box('Frame',l-.084,r+.084,.071,.211,2.819,2.951)
    w.box('Alu',l-.096,r+.096,.187,.264,2.857,2.894)


def build(obj,component,h,batches):
    key=obj.name
    assert key in KEYS
    assert (obj['floors'],round(h,3))==((1,8.8) if key==HALL else (2,9.1))
    surface=Pavement(obj)
    front=Front(obj,component,surface,EDGES[key])
    strip_front(key,front,batches)
    if key==HALL:
        north=Front(obj,component,surface,(EDGES[key][1],(-322.841,682.406)))
        south=Front(obj,component,surface,((-323.871,672.515),EDGES[key][0]))
        strip_front(key,north,batches)
        strip_front(key,south,batches)
        hall(front,component('Sign'))
        sheet(north,side=True)
        south_hall(south)
        obj['profile']='gail21_basketball'
    else:
        south=Front(obj,component,surface,((-256.458,674.962),(-252.579,673.930)))
        strip_front(key,south,batches)
        house(front)
        return_house(south)
        obj['profile']='gail22_projecting_bay'
    obj['front_grade_estimate']=True
