"""Ga-il 1-ro Nos. 4 and 8, positions on the address survey in ENU metres.

Only the two south-facing runs of the eastern part of No. 4 are included.
It shares a registered title with B_414. Never project these windows onto
the other part of the property. Vertical details and frame depths are fits.
"""
from math import ceil,cos,pi,sin
from random import Random
from frontage_grade import Pavement
from gail_fronts import Wall
from lane7d import grade,storefront
from two_lanes import remove,window

EAST,OFFICE=KEYS=('B_415','B_5662')
EDGES={EAST:((-289.722,482.515),(-284.424,481.472)),
       OFFICE:((-289.112,531.035),(-290.812,521.635))}
STEP=((-284.126,480.614),(-277.507,479.291))
SOUTH=((-290.812,521.635),(-274.912,518.935))
NORTH=((-279.712,529.435),(-289.112,531.035))


def bond(w,b,t,red):
    """Staggered flat stretcher faces over mortar behind existing windows."""
    pitch,length=(.089,.254) if red else (.091,.327)
    palette=('Brick','Clay','Earth','Clay','Brick') if red else ('Stone','Zinc','Graphite','Stone','Concrete')
    rng=Random(round(101*w.x+w.y))
    for i in range(ceil((t-b)/pitch)):
        lo,hi=b+pitch*i+.004,min(t,b+(i+1)*pitch-.005)
        if hi-lo<.019:continue
        for j in range(ceil(w.w/length)+1):
            x=(j-.5*(i%2))*length
            l,r=max(.004,x+.004),min(w.w-.004,x+length-.004)
            if r-l<.023:continue
            w.panel(rng.choice(palette),l,r,lo,hi,.048+rng.uniform(0.,.005))


def _omit_arch(batches, walls):
    """Discard only house_studies._arch on the two known No. 4 walls."""
    for group,mat,near,far,expected in (
        ('Facade','Pane3',.202,.202,36),
        ('Facade','Steel',.228,.228,36),
        ('Trim','Steel',.13,.28,24),
    ):
        label=(EAST,group,mat)
        points,faces=batches[label]
        masks=[]
        for wall,centre in walls:
            mask=set()
            for i,(x,y,z) in enumerate(points):
                s,d=wall.local(x,y)
                if abs(s-centre)<.875 and near-.001<d<far+.001 and 4.013<z<4.95:
                    mask.add(i)
            masks.append(mask)
        keep=[f for f in faces if not any(all(i in m for i in f) for m in masks)]
        assert len(faces)-len(keep)==expected,(label,len(faces)-len(keep))
        if not keep:
            del batches[label]
        else:
            ids=sorted({i for f in keep for i in f})
            remap={i:j for j,i in enumerate(ids)}
            batches[label]=([points[i] for i in ids],[tuple(remap[i] for i in f) for f in keep])


def _clip(poly,axis,limit,keep):
    if not poly:return []
    out=[]
    a=poly[-1]
    u=keep*(a[axis]-limit)
    for b in poly:
        v=keep*(b[axis]-limit)
        if u*v<0:
            out.append(tuple(x+(y-x)*u/(u-v) for x,y in zip(a,b)))
        if v>=0:out.append(b)
        a,u=b,v
    return out


def _shingles(w,triangles,h):
    """Small staggered overlaps on the photographed south pitch only."""
    from math import floor
    for tri in triangles:
        # Wall x is along the courses, d is positive towards the street.
        poly=[(*w.local(x,y),z) for x,y,z in tri]
        poly=_clip(poly,2,h-.016,-1)
        if not poly:continue
        pitch,step=.177,.374
        for row in range(floor(min(p[1] for p in poly)/pitch),ceil(max(p[1] for p in poly)/pitch)):
            strip=_clip(_clip(poly,1,row*pitch+.005,1),1,(row+1)*pitch-.004,-1)
            if not strip:continue
            shift=(row%2)*.5
            for j in range(floor(min(p[0] for p in strip)/step-shift),ceil(max(p[0] for p in strip)/step-shift)):
                x=(j+shift)*step
                cell=_clip(_clip(strip,0,x+.004,1),0,x+step-.004,-1)
                colour=('Earth','Bark','Earth','Earth','Bark','Earth','Earth')[(17*row+13*j+j*j)%7]
                for i in range(1,len(cell)-1):
                    a,b,c=cell[0],cell[i],cell[i+1]
                    cross=(b[1]-a[1])*(c[0]-a[0])-(c[1]-a[1])*(b[0]-a[0])
                    if abs(cross)<.000045:continue
                    pts=[w.p(s,d,z+.007+.034*(d-row*pitch)) for s,d,z in (a,b,c)]
                    w.trim(colour,pts if cross>0 else pts[::-1])


def _dormer(w,x,triangles,h):
    """Solve the rear seam of the curved hood against the existing roof."""
    # All triangles on the south pitch are coplanar. The large triangle
    # gives the most stable plane for the two slightly rotated wall axes.
    def det(q):
        a,b,c=q
        return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    tri=max(triangles,key=lambda q:abs(det(q)))
    a,b,c=tri
    den=det(tri)
    def roof(u,d):
        p=w.p(u,d,0.)
        return a[2]+((b[2]-a[2])*det((a,p,c))+(c[2]-a[2])*det((a,b,p)))/den
    front=-.249
    slope=roof(x,front-1)-roof(x,front)
    assert .22<slope<.31
    sill=roof(x,front)+.129
    radius=.846
    assert sill+radius+.025<h
    count=36
    def arc(i,r,d):
        angle=i*pi/count
        return w.p(x+r*cos(angle),d,sill+r*sin(angle))
    def back(i):
        angle=i*pi/count
        u=x+radius*cos(angle)
        # The top falls gently into the shingles. No fixed-depth slab.
        delta=(sill+radius*sin(angle)-roof(u,front))/(slope+.048)
        d=front-delta
        return w.p(u,d,roof(u,d))
    for i in range(count):
        # Inset dark glass with a metal reveal and rolled eave.
        w.glass('Smoked',[w.p(x,front,sill),arc(i,.752,front),arc(i+1,.752,front)])
        for ri,ro,d in ((.748,.784,front+.034),(.783,.846,front+.072)):
            w.trim('Steel' if ri<.75 else 'Earth',
                   [arc(i,ri,d),arc(i,ro,d),arc(i+1,ro,d),arc(i+1,ri,d)])
        for rad,near,far in ((.75,front,front+.035),(.783,front+.033,front+.073)):
            w.trim('Obsidian',[arc(i,rad,near),arc(i,rad,far),arc(i+1,rad,far),arc(i+1,rad,near)])
        w.trim('Zinc',[arc(i,radius,front+.072),arc(i,radius,front),
                       arc(i+1,radius,front),arc(i+1,radius,front+.072)])
        p,q=arc(i,radius,front),arc(i+1,radius,front)
        t,u=back(i),back(i+1)
        w.trim('Earth' if i%9 else 'Bark',[p,t,u,q],[(0,1,2),(0,2,3)])
    # The end cheeks run exactly to the two sloping-plane intersections.
    for i,side in ((0,1),(count,-1)):
        u=x+side*radius
        pts=[w.p(u,front,roof(u,front)),back(i),arc(i,radius,front)]
        w.trim('Earth',pts if side==1 else pts[::-1])
    for sign in (-1,1):
        u=x+sign*radius
        edge=w.p(u,front,roof(u,front))
        v=w.p(u,front,sill)
        if sign==-1:
            base,top=edge,v
        else:
            w.trim('Earth',[base,edge,v,top])
    w.box('Steel',x-.862,x+.862,front-.012,front+.095,sill-.059,sill+.007)
    w.box('Zinc',x-.877,x+.877,front+.056,front+.122,sill-.079,sill-.055)


def roof_lights(walls,h,batches):
    # Read the original Zinc pitch directly. Its ridge, peak, faces and
    # survey outline remain unchanged in the Roof layer.
    pts,faces=batches[EAST,'Roof','Zinc']
    south=[]
    for f in faces:
        a,b,c=(pts[i] for i in f)
        ny=(b[2]-a[2])*(c[0]-a[0])-(b[0]-a[0])*(c[2]-a[2])
        nz=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        if abs(nz)>.0001 and ny/nz<-.1:south.append((a,b,c))
    assert south,'No sloping south roof'
    _shingles(walls[0][0],south,h)
    for w,x in walls:_dormer(w,x,south,h)


def bay(w,x):
    # Anchor the brick shoulders and sash returns to the original
    # house_studies windows, preserving the lower pane geometry.
    w.skirt('Stone',0,w.w,.194,.113)
    w.box('Curb',0,w.w,.094,.149,.183,.237)
    bond(w,.241,4.769,True)
    for side in (-1,1):
        u=x+side*1.318
        w.box('Earth',u-.054,u+.054,.059,.356,.633,3.106)
        w.box('Sand',u-.041,u+.041,.35,.376,.702,3.047)
        for i in range(20):
            z=.71+i*.111
            w.box('Clay' if i%3 else 'Brick',u-.057,u+.057,.064,.295,z,z+.097)
    w.box('Sand',x-1.447,x+1.447,.064,.457,3.084,3.187)
    w.box('Zinc',x-1.47,x+1.47,.331,.481,3.18,3.211)
    w.box('Alu',x-1.535,x+1.535,.418,.488,.617,.677)
    for z in (1.413,3.021):
        w.box('Bark',x-1.24,x+1.24,.295,.348,z,z+.022)
    w.box('Graphite',0,w.w,.487,.529,4.846,4.926)
    # Teal panes behind a pale four-light upper strip, one of the
    # three lower panes being noticeably narrower than its neighbours.
    for j,(a,b) in enumerate(zip((0,.384,.77),(.384,.77,1.))):
        l=x-1.218+a*2.436
        r=x-1.218+b*2.436
        w.panel('Teal' if j!=1 else 'Pane1',l+.01,r-.01,.754,2.566,.371,w.glass)
        if j==1:
            for i in range(9):
                z=2.029+i*.058
                w.panel('Blind',l+.032,r-.032,z,z+.04,.377,w.glass)
        w.box('Bark',l-.017,l+.017,.36,.389,.731,2.586)
    w.panel('Pane0',x-1.23,x+1.23,2.59,3.004,.372,w.glass)
    for i in range(5):
        u=x-1.23+.615*i
        w.box('Sand',u-.019,u+.019,.359,.401,2.577,3.044)
    for z in (.681,2.556,3.004):
        w.box('Sand',x-1.284,x+1.284,.335,.411,z,z+.055)
    w.box('Ivory',x-1.529,x+1.529,.449,.493,.409,.496)
    w.box('Sand',x-1.529,x+1.529,.449,.493,.521,.615)


def timber(w):
    # Only the small return west of the first bay is available on B_415.
    w.skirt('Obsidian',.134,1.471,2.536,.131)
    w.skirt('Bark',.183,1.042,2.423,.153)
    w.skirt('Smoked',1.108,1.412,2.398,.175,w.glass)
    for j in range(1,8):
        x=.18+.108*j
        w.skirt('Obsidian',x,x+.009,2.384,.16)
    for x in (.171,1.063,1.43):
        w.box('Graphite',x-.032,x+.032,.119,.207,grade(w,x,.185)-.029,2.498)
    w.box('Steel',.111,1.482,.117,.211,2.398,2.529)
    z=grade(w,.887,.201)
    w.box('Alu',.883,.911,.206,.255,z+.693,z+1.39)
    for dz in (.72,1.352):w.box('Alu',.883,.912,.149,.239,z+dz,z+dz+.022)


def guard(w,l,r,z,d,count=6):
    for i in range(count):
        b=z+.113+i*.149
        w.box('Graphite' if i<count-1 else 'Steel',l,r,d-.031,d+.018,b,b+.037)
    n=ceil((r-l)/1.173)
    for i in range(n+1):
        x=l+(r-l)*i/n
        w.box('Obsidian',x-.023,x+.023,d-.05,d-.012,z-.025,z+.163+(count-1)*.149)
        for t in (.019,.602 if count==6 else .383):
            w.box('Steel',x-.024,x+.024,.151,d-.019,z+t,z+.037+t)


def west(w,h):
    # 1211805362, 101/-17 (2026-06), and the 2026-04 street view.
    # Screen-left is the north end of the original 9.552 m west wall.
    W=w.w
    assert abs(W-9.552)<.002 and abs(h-11.1)<.001
    entry=.20*W
    post=.74*W
    parking=.78*W
    w.skirt('Shade',0,W,3.414,.032)

    # Stone jambs flanking the opaque entrance and a separate piloti post.
    # All low edges follow the existing ground, including the metal leaf.
    def column(a,b):
        w.skirt('Graphite',a,b,3.444,.124)
        for x in (a+.018,b-.018):
            w.skirt('Zinc',x-.013,x+.013,3.411,.185,w.trim)
        w.skirt('Stone',a+.035,b-.035,.147,.182)
        for j in range(6):
            z=.148+.545*j
            w.box('Concrete' if j%3 else 'Zinc',a+.034,b-.034,.115,.182,z+.006,z+.538)
    jamb=.357
    column(.004,jamb)
    column(entry-jamb,entry)
    column(post,parking)
    l,r=jamb+.008,entry-jamb-.008
    w.skirt('Obsidian',l,r,3.111,.122)
    w.skirt('Graphite',l+.066,r-.066,2.462,.147)
    for x in (l+.025,r-.025):
        w.skirt('Steel',x-.019,x+.019,2.538,.168,w.trim)
    w.box('Steel',l+.008,r-.008,.124,.175,2.466,2.528)
    w.box('Obsidian',l-.049,r+.049,.092,.283,3.044,3.133)
    slit=l+.311
    bottom=grade(w,slit,.169)+.372
    w.box('Obsidian',slit-.124,slit+.124,.148,.176,bottom-.033,2.155)
    w.panel('Pane3',slit-.094,slit+.094,bottom,2.125,.18,w.glass)
    for x in (slit-.106,slit+.106):
        w.box('Steel',x-.007,x+.007,.162,.188,bottom-.012,2.135)
    handle=r-.207
    z0=grade(w,handle,.184)
    w.box('Alu',handle-.017,handle+.017,.194,.23,z0+.835,z0+1.471)
    for z in (z0+.891,z0+1.389):
        w.box('Steel',handle-.018,handle+.018,.144,.211,z,z+.027)

    # Recessed appearance only. Keep the original shell and foundation.
    # Thin ribs separate the shaded glass. The rightmost bay has none.
    w.skirt('Obsidian',entry,post,3.137,.043)
    for j in range(5):
        a=entry+j*(post-entry)/5
        b=entry+(j+1)*(post-entry)/5
        w.skirt('Smoked',a+.022,b-.022,2.512,.056,w.glass)
        if j:
            w.skirt('Graphite',a-.016,a+.016,2.534,.076,w.trim)
            w.skirt('Steel',a+.009,a+.015,2.495,.081,w.trim)
    w.box('Obsidian',entry,post,.045,.093,2.495,2.581)
    w.panel('Shade',entry,post,2.583,2.822,.059)
    w.skirt('Shade',parking,W-.012,2.617,.048)
    w.panel('Obsidian',parking,W-.012,2.615,3.072,.054)
    w.skirt('Graphite',W-.082,W-.006,3.391,.127,w.trim)
    for a,b in ((entry,post),(parking,W-.005)):
        w.box('Graphite',a,b,.044,.218,3.072,3.417)
        w.box('Obsidian',a,b,.049,.236,3.017,3.085)
        for j in range(3):
            w.box('Steel',a,b,.069+j*.044,.082+j*.044,2.993,3.017)
    w.panel('Concrete',0,W,3.402,h-.08,.039)
    bond(w,3.423,h-.096,False)
    w.box('Zinc',0,W,.018,.137,h-.132,h-.042)

    # A continuous raised stone surround, with three horizontal courses
    # tying the two piers together. The dark bed shows only in the joints.
    left,right=.59*W,.97*W
    base,top=3.445,9.462
    pitch=(right-left)/7
    band=.50
    aperture=(top-base-3*band)/2
    assert .45<pitch<.60 and .45<aperture/5<.60
    w.box('Obsidian',left,right,.058,.214,base,top)
    def slab(a,b,t,u):
        w.box('Stone',a+.007,b-.007,.213,.454,t+.007,u-.007)
        # A narrow raised top lip catches the sky between courses.
        w.box('Graphite',a+.011,b-.011,.443,.461,u-.023,u-.009)
    for y in (base,base+band+aperture,top-band):
        for i in range(7):
            slab(left+i*pitch,left+(i+1)*pitch,y,y+band)
    inner_l,inner_r=left+pitch,right-pitch
    for z in (base+band,base+2*band+aperture):
        for i in range(5):
            bottom=z+i*aperture/5
            for a in (left,inner_r):
                slab(a,a+pitch,bottom,bottom+aperture/5)
        w.panel('Shade',inner_l,inner_r,z,z+aperture,.221)
        for j in range(3):
            a=inner_l+j*(inner_r-inner_l)/3
            b=inner_l+(j+1)*(inner_r-inner_l)/3
            w.panel('Pane1' if j==0 else 'Pane3',a+.021,b-.021,z+.061,z+aperture-.062,.269,w.glass)
        for j in range(4):
            x=inner_l+j*(inner_r-inner_l)/3
            w.box('Graphite',x-.028,x+.028,.224,.317,z+.021,z+aperture-.021)
        for y in (z,z+aperture-.062):
            w.box('Obsidian',inner_l,inner_r,.217,.358,y,y+.062)
        guard(w,inner_l+.015,inner_r-.015,z+.065,.553)

    # Retain the three window groups and rail counts on the left.
    window(w,.473,4.171,3.958,6.261,(0,.339,.755,1),vent=2)
    guard(w,.452,4.191,3.989,.339)
    window(w,.398,2.314,7.183,8.874,(0,.62,1))
    window(w,3.179,4.193,7.736,8.862,(0,1))
    w.box('Graphite',.204,4.39,.041,.573,8.951,9.021)
    w.box('Obsidian',.191,4.406,.563,.584,8.925,9.037)
    w.box('Steel',.204,4.39,.072,.58,9.021,9.046)

    # Clipped gable on the fixed street wall, not a replacement roof.
    # The central two fifths are level. The attic light is horizontal.
    a,b=.565*W,.995*W
    u,v=a+.30*(b-a),a+.70*(b-a)
    crest=h-.045
    for x,y,lz,rz in ((a,u,top,crest),(u,v,crest,crest),(v,b,crest,top)):
        w.slope('PearlWhite',x,y,.054,.469,lz,rz,.181)
        w.slope('Zinc',x,y,.421,.492,lz,rz,.044)
    mid=(u+v)/2
    w.box('Obsidian',mid-.936,mid+.936,.061,.159,9.764,10.446)
    for a,b in ((mid-.877,mid-.023),(mid+.023,mid+.877)):
        w.panel('Smoked',a,b,9.827,10.382,.17,w.glass)
    w.box('Graphite',mid-.018,mid+.018,.161,.197,9.813,10.395)
    w.box('Obsidian',mid-.969,mid+.969,.118,.217,9.734,9.787)
    guard(w,.016,4.548,h-.767,.286,4)


def north(w,h):
    w.skirt('Concrete',0,w.w,h-.121,.037)
    bond(w,.11,h-.148,False)
    for x in (.242,4.58):
        window(w,x,x+1.176,4.553,5.841,(0,.523,1))
    window(w,7.489,8.635,4.773,5.712,(0,.5,1))
    for j in range(7):
        x=7.496+j*.188
        w.box('Graphite',x-.012,x+.012,.188,.217,4.742,5.76)
    for z in (4.763,5.712):w.box('Steel',7.451,8.682,.142,.231,z,z+.026)
    for x in (.646,3.927):window(w,x,x+.531,7.297,8.991,(0,1))
    window(w,7.562,8.556,7.826,8.829,(0,1))
    w.box('Zinc',5.992,6.107,.081,.214,grade(w,6.051,.16)-.026,h-.111)
    for j in range(5):
        z=.219+2.334*j
        w.box('Steel',5.948,6.163,.056,.247,z,z+.046)
    w.panel('Shade',5.322,8.98,.147,1.041,.068)
    for i in range(11):
        z=.173+.078*i
        w.box('Alu',5.352,8.962,.058,.177,z,z+.035)
    w.box('Blue',8.631,8.972,.058,.171,1.479,1.727)


def side_light(w,l,r,b,t,tone):
    # Fit a dark frame, two side returns and a pale sill to the vertical
    # ground-floor light. The two adjacent colours come from the same view.
    w.panel('Shade',l-.08,r+.08,b-.091,t+.089,.061)
    w.panel(tone,l+.018,r-.018,b+.033,t-.031,.095,w.glass)
    for x in (l,r):
        w.box('Obsidian',x-.039,x+.039,.052,.144,b-.024,t+.027)
        w.box('Zinc',x-.011,x+.011,.132,.152,b+.028,t-.029)
    for z in (b,t):
        w.box('Graphite',l-.042,r+.042,.066,.152,z-.036,z+.036)
    w.box('Alu',l-.087,r+.087,.041,.183,b-.082,b-.038)


def metal_band(w,h):
    # This is cladding on the mapped facade. No attic volume, floor or
    # opening through the original roof is inferred from the street view.
    low,high=8.977,h-.061
    lights=((2.186,3.884,9.648,10.228),
            (8.739,9.297,9.334,10.516),
            (12.622,13.182,9.334,10.516))
    w.panel('Concrete',0,w.w,low,high,.046)
    count=round(w.w/.506)
    for i in range(count):
        l,r=i*w.w/count,(i+1)*w.w/count
        w.panel('Ivory' if i%6==4 else 'Alu',l+.006,r-.006,low,high,.053)
        # Break the folded joints at the three visible window reveals.
        if i:
            cuts=[low,high]
            for a,c,b,t in lights:
                if a-.094<l<c+.094:
                    cuts=[low,b-.084,t+.078,high]
            for base,top in zip(cuts[::2],cuts[1::2]):
                w.box('Zinc',l-.009,l+.009,.046,.085,base,top)
    for a,b,depth,mat in ((low-.031,low+.049,.169,'Zinc'),
                          (low+.049,low+.071,.183,'Alu'),
                          (high-.081,high,.171,'Zinc')):
        w.box(mat,.007,w.w-.007,.037,depth,a,b)
    for l,r,b,t in lights:
        window(w,l,r,b,t,(0,1))


def south(w,h):
    # Address vertices 23 -> 21. Local x increases from the west street
    # corner towards the east. Dimensions and opening spacings are estimates.
    w.skirt('Stone',.003,w.w-.003,.155,.085)
    w.panel('Concrete',0,w.w,.152,8.98,.038)
    bond(w,.154,8.966,False)
    # Apparent depth only. Preserve the existing solid below the upper
    # storeys; do not connect the parking bay to the walking network.
    w.skirt('Shade',.027,8.041,3.341,.071)
    for l,r in ((.004,.429),(3.824,4.256),(7.619,8.089)):
        w.skirt('Concrete',l,r,3.401,.137)
        w.skirt('Stone',l,r,.146,.153)
        for x in (l+.021,r-.021):
            w.box('Zinc',x-.014,x+.014,.046,.152,grade(w,x,.134)-.023,3.381)
        for j in range(5):
            z=.491+.596*j
            w.panel('Steel',l,r,z,z+.01,.143)
    w.box('Graphite',.017,8.096,.075,.181,3.134,3.413)
    w.box('Obsidian',.03,8.054,.063,.142,3.036,3.134)
    for l,r,tone in ((9.164,10.696,'Teal'),(12.541,14.037,'Smoked')):
        side_light(w,l,r,.421,2.93,tone)
    # Four horizontal openings. The larger pair is nearer the street.
    for l,r in ((.908,3.931),(4.911,7.821),(8.858,11.532),(12.556,15.105)):
        window(w,l,r,4.463,5.846,(0,.5,1))
    # Only three can be separated confidently below the folded metal edge.
    for l,r in ((1.141,4.016),(5.694,8.542),(10.781,13.443)):
        window(w,l,r,7.749,8.922,(0,.5,1))
    w.panel('Shade',14.293,14.792,8.578,8.987,.064)
    for i in range(5):
        z=8.598+.069*i
        w.box('Steel',14.309,14.779,.061,.126,z,z+.027)
    metal_band(w,h)


def build(obj,component,h,batches):
    key=obj.name
    assert key in KEYS and obj['floors']==(2 if key==EAST else 3)
    assert abs(h-(6.4 if key==EAST else 11.1))<.001
    ground=Pavement(obj)
    w=Wall(obj,component,ground,EDGES[key])
    if key==EAST:
        other=Wall(obj,component,ground,STEP)
        assert abs(w.w-5.4)<.002 and abs(other.w-6.75)<.002
        walls=((w,w.w*.6),(other,other.w*.5))
        _omit_arch(batches,walls)
        roof_lights(walls,h,batches)
        bay(w,w.w*.6)
        bay(other,other.w*.5)
        timber(w)
    else:
        other=Wall(obj,component,ground,NORTH)
        assert abs(w.w-9.552)<.002 and abs(other.w-9.535)<.002
        flank=Wall(obj,component,ground,SOUTH)
        assert abs(flank.w-16.127616)<.002
        remove(key,(w,other,flank),batches)
        west(w,h)
        north(other,h)
        south(flank,h)
    obj['front_grade_estimate']=True
    obj['street_walls']=2 if key==EAST else 3
