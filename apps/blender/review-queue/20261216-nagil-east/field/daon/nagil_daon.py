"""Street-facing elevations on Gwacheon-daero 6na-gil 154 and 156.

The original ground vertices include a joint inside both straight fronts.
Use a common station per front for the joinery, keep that joint in each
solid and sample the mapped terrain independently at all grounded parts.
"""
from math import ceil

from frontage_grade import Pavement
from gail_houses import remove_old
from lane6_shops import Street

CREAM, DAON = KEYS = ('B_13311','B_12678')
HEIGHT = {CREAM:15.515, DAON:15.382}
WALL = {
    CREAM: ((132.934,-165.39),(137.162,-167.661),(142.164,-170.348)),
    DAON: ((121.894,-159.439),(126.49,-161.907),(131.46,-164.576)),
}


def _reveal(w,l,r,b,t,n=1,opening=(),d=.237,glass='Smoked',edge='Obsidian'):
    """A deep perimeter return with an independent sliding or fixed light."""
    w.panel('Shade',l-.023,r+.023,b-.017,t+.019,.109)
    step=(r-l)/n
    for i in range(n):
        a=l+i*step
        e=a+step
        w.panel(glass,a+.026,e-.026,b+.037,t-.057,.124,w.glass)
        w.panel('Shade',a+.028,e-.028,t-.114,t-.058,.133,w.glass)
        if i in opening:
            for x in (a+.036,e-.064):
                w.box('Graphite',x,x+.028,.134,.168,b+.038,t-.047)
            for y in (b+.041,t-.079):
                w.box('Graphite',a+.064,e-.064,.132,.175,y,y+.031)
            y=b+(t-b)*.416
            w.box('Alu',e-.094,e-.071,.159,.183,y,y+.104)
    for i in range(n+1):
        x=l+i*step
        wide=.035 if i in (0,n) else .022
        w.box(edge,x-wide,x+wide,.093,d if i in (0,n) else .186,b-.039,t+.051)
    w.box(edge,l-.037,r+.037,.084,d+.016,b-.046,b+.032)
    w.box(edge,l-.037,r+.037,.081,d+.021,t-.052,t+.042)
    w.box('Graphite',l-.052,r+.052,d-.044,d+.043,b-.061,b-.034)
    w.box('Zinc',l-.038,r+.038,d+.029,d+.046,b-.079,b-.058)




def _coping(w,profile,colour):
    for (x,z),(y,t) in zip(profile,profile[1:]):
        w.slope(colour,x,y,.043,.253,z-.037,t-.037,.166)
        w.slope('Graphite',x,y,.018,.285,z,t,.068)
        w.slope('Steel',x,y,.268,.292,z-.055,t-.055,.024)


EAVE=12.473
TERRACE=9.531
SETBACK=1.581


def _pitch(obj,w,component,batches):
    """Cut a narrow terrace into the left front of the pitched shell.

    Split only the upper triangles and their shared wall edges. Reuse all
    ground vertices and faces so foundation sampling does not change.
    """
    key=obj.name
    mesh=obj.data
    ox,oy,_=obj.location
    pts=[tuple(v.co) for v in mesh.vertices]
    h=HEIGHT[key]
    def local(p):
        u,d=w.local(p[0]+ox,p[1]+oy)
        return u,-d
    pos=[local(p) for p in pts]
    edge=.20*w.w
    ridge=.60*w.w
    def high(x):
        return EAVE+(h-EAVE)*max(0.,1-abs(x-ridge)/(ridge-edge))
    for i,(x,y,z) in enumerate(pts):
        if z>.01:
            assert abs(z-h)<.001
            pts[i]=(x,y,high(pos[i][0]))
    split={}
    def insert(i,j,axis,x):
        k=min(i,j),max(i,j),axis,x
        if k not in split:
            r=(x-pos[i][axis])/(pos[j][axis]-pos[i][axis])
            a,b=[u+(v-u)*r for u,v in zip(pos[i],pos[j])]
            split[k]=len(pts)
            pos.append((a,b))
            pts.append((*(u+(v-u)*r for u,v in zip(pts[i][:2],pts[j][:2])),high(a)))
        return split[k]
    def divide(poly,axis,x):
        a,b=[],[]
        for i,j in zip(poly,poly[1:]+poly[:1]):
            u,v=pos[i][axis],pos[j][axis]
            if u<=x:a.append(i)
            if u>=x:b.append(i)
            if (u-x)*(v-x)<0:
                mid=insert(i,j,axis,x)
                a.append(mid);b.append(mid)
        return [p for p in (a,b) if len(p)>=3]
    cuts=((0,edge),(0,ridge),(1,SETBACK))
    def low(face):
        return (sum(pos[i][0] for i in face)<edge*len(face) and
                sum(pos[i][1] for i in face)<SETBACK*len(face))
    def loops(t):
        return zip(t,t[1:]+t[:1])
    faces,roof,terrace,walls=[],[],[],[]
    for f in mesh.polygons:
        ring=list(f.vertices)
        if f.normal.z<-.9:
            faces.append(ring)
        elif f.normal.z>.9:
            group=[ring]
            for axis,x in cuts:
                group=[p for face in group for p in divide(face,axis,x)]
            for face in group:
                dest=terrace if low(face) else roof
                dest.extend((face[0],face[i],face[i+1]) for i in range(1,len(face)-1))
        else:
            a,b,c,d=ring
            assert pts[a][2]<.01 and pts[b][2]<.01
            chain=[c,d]
            for axis,x in cuts:
                more=[chain[0]]
                for i,j in zip(chain,chain[1:]):
                    if (pos[i][axis]-x)*(pos[j][axis]-x)<0:
                        more.append(insert(i,j,axis,x))
                    more.append(j)
                chain=more
            walls.append((a,b,chain))
    high_edges={e for face in roof for e in loops(face)}
    high_pts={i for face in roof for i in face}
    down={}
    for i in sorted({i for face in terrace for i in face}):
        down[i]=len(pts) if i in high_pts else i
        pt=(*pts[i][:2],TERRACE)
        if i in high_pts:pts.append(pt)
        else:pts[i]=pt
    for a,b,chain in walls:
        side=[a,b]
        for i,j in zip(chain,chain[1:]):
            for k in ((down[i],down[j]) if low((i,j)) else (i,j)):
                if k!=side[-1]:side.append(k)
        faces.append(side)
    deck=[tuple(down[i] for i in f) for f in terrace]
    for face in terrace:
        for i,j in loops(face):
            if (j,i) in high_edges:
                faces.append((i,j,down[j],down[i]))
    mesh.clear_geometry()
    mesh.from_pydata(pts,[],faces+roof+deck)
    mesh.update()
    for slot in list(batches):
        if slot[0]!=key:continue
        if slot[1:] in (('Roof','Roof2'),('Trim','Frame')) or slot[1]=='Equipment':
            del batches[slot]
        elif slot[1] in ('Facade','Glazing','Trim'):
            vs,fs=batches[slot]
            # Leave the three lower rows on the unobserved sides. Compress
            # only the former upper storey below the new roofline.
            def fit(x,y,z):
                u,d=w.local(x,y)
                limit=high(u)-.17
                if u<edge and d>-SETBACK-.32:
                    limit=TERRACE-.23
                start=min(9.,limit-.52)
                return x,y,z if z<=start else start+(z-start)*(limit-start)/(h-start)
            batches[slot]=([fit(*p) for p in vs],fs)
    layer=component('Roof')
    for mat,caps in (('Zinc',roof),('Concrete',deck)):
        for face in caps:
            layer(mat,[(pts[i][0]+ox,pts[i][1]+oy,min(h,pts[i][2]+.019)) for i in face])
    return edge,ridge




def _rainscreen(w,l,r,b,t,nx,ny,mat='PearlWhite'):
    """Pale horizontal sheets with seams in a slightly recessed backing."""
    w.panel('Concrete',l,r,b,t,.051)
    dx,dy=(r-l)/nx,(t-b)/ny
    for i in range(nx):
        x=l+i*dx
        for j in range(ny):
            z=b+j*dy
            depth=.065+((i*5+j*7)%4)*.001
            w.panel(mat,x+.005,x+dx-.005,z+.005,z+dy-.005,depth)



def _stone(w,l,r,b,t,nx,ny):
    """Cream running bond, fine recessed mortar and staggered headers."""
    w.panel('Sand',l,r,b,t,.055)
    rows=round((t-b)/.083)
    length=(r-l)/round((r-l)/.31)
    step=(t-b)/rows
    for j in range(rows):
        z=b+j*step
        for i in range(ceil((r-l)/length)+1):
            x=l+length*(i-.5*(j%2))
            a,c=max(l,x)+.004,min(x+length,r)-.004
            if c-a<.024:
                continue
            v=(13*i+7*j+i*j)%29
            mat='Curb' if v<4 else 'Ivory'
            w.panel(mat,a,c,z+.004,z+step-.005,.073+.001*(v%4))


def _deep(w,l,r,b,t,split=.35,cream=True):
    """Reveal, single dark side leaf, wider clear pane and inset jambs."""
    bar=l+(r-l)*split
    depth=.382 if cream else .237
    w.panel('Obsidian',l-.046,r+.046,b-.048,t+.044,.103)
    for i,(a,c) in enumerate(((l,bar),(bar,r))):
        w.panel('Smoked' if i==0 else 'Pane3',a+.033,c-.033,b+.045,t-.061,.123,w.glass)
    for x in (l,r):
        w.box('Graphite',x-.027,x+.027,.086,depth,b-.031,t+.045)
        w.box('Obsidian',x-.033,x+.033,depth-.017,depth+.018,b-.038,t+.049)
    w.box('Obsidian',bar-.032,bar+.032,.115,.174,b,t)
    w.box('Zinc',bar-.009,bar+.012,.163,.183,b+.039,t-.045)
    w.box('Obsidian',l-.035,r+.035,.085,depth+.017,t-.046,t+.056)
    w.box('Graphite',l-.038,r+.038,.075,depth+.029,b-.04,b+.043)
    w.box('Alu',l-.046,r+.046,depth+.024,depth+.036,b-.063,b-.039)
    if cream:
        w.panel('Pane1',l+.046,bar-.044,b+.053,t-.071,.138,w.glass)
        w.panel('Shade',l+.04,l+.049+(bar-l)*.275,b+.05,t-.056,.144,w.glass)


def _three_lights(w,l,r,b,t):
    # Each centre bay has a broad central light flanked by narrow leaves.
    # The same mullions continue below the transom.
    h=b+(t-b)*.309
    edges=(l,l+(r-l)*.251,l+(r-l)*.763,r)
    w.panel('Shade',l-.031,r+.031,b-.048,t+.043,.103)
    for i,(a,c) in enumerate(zip(edges,edges[1:])):
        w.panel('Pane3',a+.028,c-.028,b+.045,h-.035,.129,w.glass)
        w.panel('Smoked' if i==1 else 'Pane0',a+.028,c-.028,h+.046,t-.054,.136,w.glass)
        if i!=1:
            w.panel('Graphite',a+.054,c-.054,h+.063,t-.073,.143,w.glass)
            w.box('Zinc',a+.061,c-.061,.135,.168,h+.056,h+.086)
    for x in edges:
        w.box('Obsidian',x-.029,x+.029,.094,.211,b-.031,t+.034)
    for z in (b,h,t):
        w.box('Graphite',l-.032,r+.032,.097,.227,z-.036,z+.044)
    w.box('Alu',l-.041,r+.041,.219,.248,b-.057,b-.019)


def _address(w,component,x,number,cream):
    from fieldwork import lettering
    w.box('Obsidian',x-.164,x+.164,.282,.32,1.233,1.459)
    if not cream:
        w.panel('Blue',x-.149,x+.149,1.248,1.444,.329,w.trim)
    lettering(component('Sign'),lambda u,y,z:w.p(u,-y,z),number,'Frame',
              x,1.344,.347,.245,.115)


def _letterbox(w,x):
    w.box('Steel',x-.316,x+.316,.092,.191,.707,1.354)
    for i in range(5):
        z=.719+i*.125
        w.box('Alu',x-.303,x+.303,.183,.219,z,z+.112)
        w.panel('Obsidian',x-.214,x+.214,z+.059,z+.083,.227,w.trim)
        w.panel('Zinc',x+.185,x+.266,z+.016,z+.043,.223,w.trim)


def _parking(w,component,cream):
    mat='Ivory' if cream else 'PearlWhite'
    w.skirt('Shade',0,w.w,3.075,.044)
    # The glass is behind the columns but not an indoor navigation target.
    w.skirt('Obsidian',.314,w.w-.314,2.891,.064)
    for x in (0,w.w-.463):
        w.pier(mat,x,x+.463,3.084,.314)
        w.skirt('Stone',x+.014,x+.451,.083,.321,w.trim)
        for l in (x+.017,x+.378):
            z=w.grade(l+.036,.33)
            w.box('Curb' if cream else 'Obsidian',l,l+.069,.308,.351,z+.049,1.064)
            for i in range(4):
                y=.142+i*.237
                w.slope('Obsidian' if cream else 'Yellow',l,l+.069,.349,.358,y+.081,y+.031,.079)
    _address(w,component,w.w-.233,'154' if cream else '156',cream)
    w.box('Graphite',.367,w.w-.367,.045,.301,2.763,2.871)
    w.box(mat,0,w.w,.032,.342,2.873,3.181)
    w.box('Zinc',0,w.w,.17,.31,3.184,3.206)
    if cream:
        w.shop(2.581,6.678,2.682,4,2.181,(1,),'Obsidian')
        w.pier('Curb',6.714,8.121,2.723,.089)
        _letterbox(w,7.265)
        w.box('Graphite',6.811,6.913,.091,.156,1.193,1.461)
        w.box('Steel',6.982,7.495,.094,.176,1.456,1.921)
        for j in range(5):
            y=1.493+j*.077
            w.panel('Alu',7.004,7.473,y,y+.031,.181,w.trim)
        w.box('Zinc',.029,w.w-.031,.308,.377,2.821,2.901)
    else:
        w.shop(3.184,6.104,2.661,4,2.178,(2,),'Obsidian')
        w.pier('PearlWhite',6.124,8.425,2.763,.079)
        for j in range(3):
            for x in (6.376,6.657):
                y=.925+j*.183
                w.box('Building',x,x+.269,.075,.111,y,y+.171)
                w.box('Graphite',x+.025,x+.244,.109,.134,y+.094,y+.117)
        _reveal(w,7.103,7.935,1.181,2.368,d=.199)
        for mid in (1.776,w.w-1.834):
            l,r=mid-.748,mid+.748
            # Wheel stops along the visible edge. Both the geometry and
            # the obstacle ring follow the same x/d rectangle.
            for j in range(6):
                a=l+(r-l)*j/6
                b=l+(r-l)*(j+1)/6
                z=w.grade((a+b)*.5,.591)
                w.box('Obsidian',a,b,.483,.699,z-.018,z+.104)
                if j in (1,4):
                    w.box('Yellow',a+.005,b-.005,.471,.708,z+.024,z+.109)


def _gable(w,h,edge,peak,cream):
    face='Ivory' if cream else 'PearlWhite'
    w.skin(face,[w.p(x,.072,z) for x,z in ((edge,EAVE-.01),(w.w,EAVE-.01),(peak,h))])
    _coping(w,[(edge,EAVE),(peak,h),(w.w,EAVE)],face)
    for x in (edge+.014,w.w-.137):
        w.box(face,x,x+.121,.068,.127,TERRACE-.063,EAVE+.013)
    for j in range(1,6):
        t=j/6
        l=edge+(peak-edge)*t+.203
        r=w.w+(peak-w.w)*t-.203
        z=EAVE+t*(h-EAVE)
        w.panel('Sand' if cream else 'Concrete',l,r,z,z+.008,.078,w.trim)
        if not cream:
            w.panel('Concrete',peak-.004,peak+.005,z-(h-EAVE)/6,z,.079,w.trim)
    width=1.39 if cream else 1.081
    _reveal(w,peak-width/2,peak+width/2,13.395,14.296,2,d=.341 if cream else .224)
    for z in (13.458,13.672):
        w.box('Graphite',peak-width/2,peak+width/2,.25,.292,z,z+.026)
    for x in (peak-width*.44,peak,peak+width*.44):
        w.box('Steel',x-.011,x+.011,.232,.284,13.396,13.701)


def _terrace(w,edge,cream):
    mat='Ivory' if cream else 'PearlWhite'
    w.box(mat,0,edge,.014,.187,TERRACE-.145,TERRACE)
    w.box('Alu',0,edge,.109,.194,TERRACE-.037,TERRACE+.017)
    if cream:
        # 1211808036 / 72 degrees: the brown cap rises above the main
        # eave. Its exposed side carries a single divided horizontal light.
        l,r=.064,edge-.054
        w.box('Ivory',0,.468,.038,.248,TERRACE,10.764)
        w.box('Curb',-.005,.481,.034,.261,10.742,10.816)
        w.panel('PearlWhite',0,edge,TERRACE,EAVE,-SETBACK+.038)
        w.box('Earth',l,r,-4.518,-SETBACK+.007,EAVE-.071,13.923)
        w.box('Graphite',l-.042,r+.035,-4.571,-SETBACK+.054,13.915,13.977)
        for i in range(7):
            x=l+.017+(r-l-.034)*i/6
            w.box('Sand',x-.011,x+.011,-SETBACK+.003,-SETBACK+.027,EAVE,13.918)
        w.box('Obsidian',l-.038,l+.031,-4.184,-2.072,12.636,13.639)
        for a,b in ((-4.134,-3.152),(-3.098,-2.127)):
            w.glass('Pane3',[w.p(l-.051,d,z) for d,z in ((a,12.708),(b,12.708),(b,13.591),(a,13.591))])
        for y in (-4.193,-3.126,-2.067):
            w.box('Zinc',l-.089,l-.023,y-.021,y+.021,12.652,13.639)
        w.box('Graphite',l-.093,l-.022,-4.209,-2.042,12.617,12.712)
        for i in range(11):
            x=.454+(edge-.476)*i/10
            w.box('Graphite',x-.013,x+.013,.074,.116,TERRACE,TERRACE+.876)
        for i in range(12):
            y=-SETBACK+.014+i*SETBACK/12
            w.box('Graphite',.057,.097,y-.014,y+.014,TERRACE,TERRACE+.876)
        for h in (.785,.903):
            w.box('Graphite',.428,edge,.067,.124,TERRACE+h,TERRACE+h+.035)
            w.box('Graphite',.048,.112,-SETBACK,.103,TERRACE+h,TERRACE+h+.035)
    else:
        # Pale frame around the deeply inset left terrace. Keep the
        # existing roof cut. The shaded inner panel is not a route.
        w.panel('PearlWhite',0,edge,TERRACE,EAVE,-SETBACK+.036)
        w.panel('Pane2',.398,edge-.096,TERRACE+.167,EAVE-.293,-SETBACK+.059,w.glass)
        w.box('PearlWhite',0,.361,-SETBACK,.114,TERRACE,EAVE-.121)
        w.box('PearlWhite',0,edge,-SETBACK,.114,EAVE-.389,EAVE-.108)
        w.box('Zinc',0,edge,-SETBACK,.138,EAVE-.127,EAVE-.071)
        for x in (.453,edge-.144):
            w.box('Frame',x-.023,x+.023,.024,.078,TERRACE,TERRACE+.873)
        for i in range(4):
            z=TERRACE+.154+.215*i
            w.box('Frame',.353,edge-.029,.059,.112,z,z+.033)


def _cream(w,component):
    from fieldwork import lettering
    for z in (3.414,6.347):
        _deep(w,1.013,2.977,z+1.022,z+2.312,.504)
        _deep(w,3.917,6.584,z+.129,z+2.321,.365)
        _deep(w,7.496,9.453,z+.352,z+2.309,.418)
    for l,r in ((3.193,6.168),(7.269,9.681)):
        _deep(w,l,r,9.831,12.069,.34)
    # Small perpendicular ochre-backed plate near the corner. Its lettering
    # cannot be read reliably; keep the original large sign below.
    w.box('Ochre',.218,.288,.073,.584,2.872,3.423)
    w.box('Frame',.201,.301,.172,.572,2.896,3.407)
    x=w.w/3.
    w.box('Earth',x-1.087,x+1.087,.273,.376,2.641,3.208)
    w.box('Ochre',x-1.068,x+1.068,.373,.414,2.66,3.19)
    lettering(component('Sign'),lambda u,y,z:w.p(u,-y,z),'명상공간','Frame',
              x,2.924,.452,1.603,.319)


def _daon(w):
    for z in (3.435,6.406):
        _deep(w,1.242,3.075,z+.836,z+2.297,.534,False)
        _three_lights(w,4.851,7.128,z+.398,z+2.289)
        _deep(w,8.351,9.956,z+.392,z+2.286,.564,False)
    _three_lights(w,3.361,6.105,9.89,12.054)
    _deep(w,6.997,8.791,9.909,11.762,.576,False)
    _reveal(w,9.881,10.287,10.322,11.798,1)
    w.box('Frame',10.212,10.34,.079,.216,3.616,3.725)
    w.box('Graphite',10.194,10.259,.191,.289,3.577,3.649)


def _return_cut(key,w,l,r,batches):
    """Remove a whole near-corner window stack, not the concealed back rows."""
    for slot,(pts,faces) in list(batches.items()):
        if slot[0]!=key or slot[1] not in ('Facade','Glazing','Trim'):
            continue
        if slot[1:]==('Trim','Frame'):
            continue
        clip={i for i,(x,y,_) in enumerate(pts) for u,d in [w.local(x,y)]
              if l-.018<=u<=r+.018 and .009<d<.59}
        keep=[f for f in faces if not clip.issuperset(f)]
        if not keep:
            del batches[slot]
        elif len(keep)<len(faces):
            ids=sorted(set(i for f in keep for i in f))
            reindex={i:j for j,i in enumerate(ids)}
            batches[slot]=([pts[i] for i in ids],[tuple(reindex[i] for i in f) for f in keep])


def _returns(obj,component,front,batches):
    key=obj.name
    if key==CREAM:
        # 13 to 12 and 8 to 4. Only the nearest generic row is retired.
        left=Street(obj,component,front.surface,((137.962,-156.03),WALL[key][0]))
        right=Street(obj,component,front.surface,(WALL[key][2],(149.124,-157.391)))
        a,b=left.w-3.532,2.947
        _return_cut(key,left,a,left.w,batches)
        _return_cut(key,right,0,b,batches)
        _stone(left,a,left.w,3.102,TERRACE-.047,4,12)
        _stone(right,0,b,3.102,EAVE-.132,3,14)
        for z in (4.226,7.147):
            _reveal(left,a+.307,a+1.231,z,z+1.132,1,d=.184)
        left.box('Alu',left.w-.132,left.w-.073,.083,.149,2.931,9.576)
        right.box('Alu',.197,.263,.083,.149,2.927,EAVE-.105)
        for face,x in ((left,left.w-.102),(right,.231)):
            for z in (3.285,5.739,8.617):
                face.box('Steel',x-.044,x+.044,.064,.177,z,z+.029)
            face.box('Alu',x-.073,x+.068,.065,.161,2.888,2.972)
        # Roof strip behind the terrace remains solid in r1.
        _stone(left,a,left.w-SETBACK,TERRACE,EAVE-.135,2,4)
    else:
        # 10 to 9. In the eastward gap only pale courses are visible.
        right=Street(obj,component,front.surface,(WALL[key][2],(135.955,-156.206)))
        _return_cut(key,right,0,3.169,batches)
        _rainscreen(right,0,3.169,3.102,EAVE-.117,2,16)
        right.box('Frame',.797,.928,.076,.207,3.618,3.713)
        right.box('Steel',.824,.887,.196,.294,3.592,3.659)


def _roof_edge(w,edge,peak,h,cream):
    # Only a shallow folded ridge and edge on the visible front were
    # resolved. Do not infer rear equipment, rooflights or accessible decks.
    span=2.971 if cream else 3.026
    pitch=(h-EAVE)/(peak-edge)
    for x,sign in ((edge,1),(w.w,-1)):
        for j in range(6):
            y=-.091-j*.513
            low,high=sorted((x+sign*.069,peak-sign*.105))
            w.slope('Graphite',low,high,y-.026,y,
                    h-abs(low-peak)*pitch+.042,h-abs(high-peak)*pitch+.042,.035)
        w.box('Zinc',x-.037,x+.037,-span,.012,EAVE-.055,EAVE+.026)


GABLES=KEYS


def build(obj,component,h,batches):
    key=obj.name
    assert key in KEYS and abs(h-HEIGHT[key])<.001 and obj['floors']==4
    a,m,b=WALL[key]
    w=Street(obj,component,Pavement(obj),(a,b))
    assert abs(w.local(*m)[1])<.002
    remove_old(key,w,batches)
    edge,peak=_pitch(obj,w,component,batches)
    _returns(obj,component,w,batches)
    cream=key==CREAM
    finish=_stone if cream else _rainscreen
    finish(w,0,w.w,3.102,TERRACE-.033,10,11)
    finish(w,edge,w.w,TERRACE-.037,EAVE,8,5)
    _parking(w,component,cream)
    _gable(w,h,edge,peak,cream)
    _terrace(w,edge,cream)
    _roof_edge(w,edge,peak,h,cream)
    if cream:_cream(w,component)
    else:_daon(w)
    obj['profile']='nagil154_meditation' if cream else 'nagil156_daon'
    obj['front_grade_estimate']=True
    obj['roof_approximate']=True
    obj['roof_note']='상부 왼쪽 테라스와 맞배지붕을 거리 영상으로 대조했다. 배면의 용마루 끝과 단차는 추정이다.'
