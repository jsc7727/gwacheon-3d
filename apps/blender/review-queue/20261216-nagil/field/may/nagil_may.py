"""Street observations at Gwacheon-daero 6na-gil 162 and 161, local ENU.

The opposite elevations face the same panorama. Only no. 162 receives
a new double gable. Surveyed ground edges, plinths and registered heights
are unchanged.
"""
from math import hypot,ceil

from frontage_grade import Pavement
from gail_houses import remove_old
from lane6_shops import Street

MAY, SOUTH = KEYS = ('B_12254','B_12057')
HEIGHT = {MAY:14.85, SOUTH:14.33}
FRONT = {
    MAY: ((100.782,-147.566),(109.798,-152.369)),
    SOUTH: ((101.857,-163.636),(94.209,-159.496)),
}


def _cornice(w):
    # The pitched elevation has a sloping upper edge. Obtain its actual
    # gradient from the generated shell, not from an average storey height.
    for (a,b),(c,d) in zip(w.top,w.top[1:]):
        if c-a<.001:continue
        w.slope('Graphite',a,c,.041,.177,b-.014,d-.014,.104)
        w.slope('Steel',a,c,.166,.203,b-.057,d-.057,.023)


def _strip(w,l,r,b,t,n=2):
    """Dark reveal, fixed glass, sliding sash, narrow metal sill and stop."""
    w.panel('Obsidian',l-.032,r+.032,b-.044,t+.039,.099)
    span=(r-l)/n
    for i in range(n):
        a=l+i*span
        c=a+span
        w.panel('Smoked',a+.024,c-.024,b+.033,t-.036,.122,w.glass)
        w.panel('Shade',a+.024,c-.024,t-.089,t-.036,.127,w.glass)
    for i in range(n+1):
        x=l+span*i
        w.box('Obsidian',x-.019,x+.019,.111,.172,b-.043,t+.03)
    for y in (b-.035,t-.03):
        w.box('Obsidian',l-.026,r+.026,.096,.179,y,y+.064)
    w.box('Graphite',l-.046,r+.046,.072,.216,b-.068,b-.039)
    w.box('Steel',l-.035,r+.035,.145,.227,b-.076,b-.062)
    w.box('Graphite',r-.078,r-.055,.151,.191,b+.065,min(t-.048,b+.196))


MAY_BASE = ((100.782,-147.566),(109.798,-152.369),(111.693,-148.811),
            (111.144,-148.518),(112.259,-146.427),(112.831,-146.732),
            (116.201,-140.405),(107.163,-135.59))
EAVE=10.894
SPLIT=.487
REAR=((86.224,-174.945),(95.432,-179.929))


def _twin_roof(obj,w,h,component,batches):
    """Two ridges above the original eight-corner ring, including the side notch."""
    mesh=obj.data
    ox,oy,_=obj.location
    pts=[tuple(v.co) for v in mesh.vertices]
    def at(x,y,top):
        i=min((j for j,p in enumerate(pts) if (p[2]>.01)==top),
              key=lambda j:hypot(pts[j][0]+ox-x,pts[j][1]+oy-y))
        assert hypot(pts[i][0]+ox-x,pts[i][1]+oy-y)<.003
        return i
    assert len(pts)==16 and abs(max(p[2] for p in pts)-h)<.001
    bottom=[at(x,y,False) for x,y in MAY_BASE]
    top=[at(x,y,True) for x,y in MAY_BASE]
    faces=[tuple(f.vertices) for f in mesh.polygons if set(f.vertices)<=set(bottom)]
    assert len(set(bottom))==8 and len(faces)==6
    stations=(0.,w.w*.293,w.w*SPLIT,w.w*.676,w.w)
    levels=(EAVE,12.681,11.358,h,12.073)
    def station(i):
        return w.local(pts[i][0]+ox,pts[i][1]+oy)[0]
    def height(u):
        i=next((j for j in range(4) if u<stations[j+1]),3)
        return levels[i]+(levels[i+1]-levels[i])*(u-stations[i])/(stations[i+1]-stations[i])
    # Extend the right pitch through the 0.62 m cut-out. A flat roof here
    # would erase the distinction between the two original side returns.
    for i in top:
        pts[i]=(*pts[i][:2],height(station(i)))
    def section(i,j):
        start,end=station(i),station(j)
        result=[i]
        for u,z in zip(stations[1:-1],levels[1:-1]):
            r=(u-start)/(end-start)
            result.append(len(pts))
            pts.append(tuple(a+(b-a)*r for a,b in zip(pts[i][:2],pts[j][:2]))+(z,))
        return result+[j]
    near=section(top[0],top[1])
    far=section(top[7],top[6])
    for i,j in ((1,2),(2,3),(3,4),(4,5),(5,6),(7,0)):
        faces.append((bottom[i],bottom[j],top[j],top[i]))
    for i,j,run in ((0,1,near),(6,7,far[::-1])):
        a,b=bottom[i],bottom[j]
        l,p,m,q,r=run
        faces.extend(((a,b,m),(a,m,l),(b,r,m),(l,m,p),(m,r,q)))
    caps=[]
    for i in range(3):
        caps.extend(((near[i],near[i+1],far[i+1]),(near[i],far[i+1],far[i])))
    a,b=near[3],far[3]
    c,d,e,f,g,j=top[1:7]
    caps.extend(((a,c,d),(a,d,e),(a,e,f),(a,f,b),(b,f,j),(j,f,g)))
    faces.extend(caps)
    mesh.clear_geometry()
    mesh.from_pydata(pts,[],faces)
    mesh.update()
    # Only the unsupported generic roof, service box and old parapets
    # are superseded. Evidence-based roof zones are never cleared.
    for k in list(batches):
        if k[0]!=MAY:continue
        if k[1:] in (('Roof','Roof2'),('Trim','Frame')) or k[1]=='Equipment':
            del batches[k]
        elif k[1] in ('Facade','Glazing','Trim'):
            vs,fs=batches[k]
            # Keep the existing unverified upper side lights below the eave.
            batches[k]=([(x,y,z if z<=9.82 else 9.82+(z-9.82)*.206)
                          for x,y,z in vs],fs)
    # Metal skin tapers at the high ridge so no part exceeds title height.
    roof=component('Roof')
    for triangle in caps:
        roof('Zinc',[(pts[i][0]+ox,pts[i][1]+oy,min(h,pts[i][2]+.021)) for i in triangle])
    return stations,levels


def _xrail(w,l,r,z):
    d=.474
    w.sill_strip(l-.05,r+.05,z,d+.068)
    for x in (l,r):
        w.box('Obsidian',x-.026,x+.026,d-.047,d+.013,z,z+1.104)
        for b in (z+.083,z+1.041):
            w.box('Steel',x-.019,x+.019,.152,d,b,b+.038)
    for b in (z+.078,z+1.036):
        w.box('Obsidian',l-.023,r+.023,d-.055,d+.023,b,b+.054)
    for i in range(2):
        a,b=(z+.13,z+1.04) if i==0 else (z+1.04,z+.13)
        w.slope('Obsidian',l+.013,r-.013,d-.019-i*.025,d+.011-i*.025,
                a+.024,b+.024,.049)
    x=.5*(l+r)
    w.box('Steel',x-.047,x+.047,d+.009,d+.036,z+.538,z+.63)


def _garage(w,l,r,z,piers,mat):
    w.skirt('Shade',l,r,z,.116)
    for a,b in zip(piers,piers[1:]):
        w.skirt('Obsidian',a+.141,b-.141,z-.169,.134)
        w.box('Steel',a+.085,b-.085,.073,.276,z-.151,z-.092)
    for x in piers:
        w.pier(mat,x-.159,x+.159,z,.324)
        w.skirt('Stone',x-.168,x+.168,.149,.341,w.trim)
    w.box(mat,l,r,.069,.369,z-.095,z+.088)


def _may(w,stations,heights):
    # The nearer cream front masks the lower left edge of the grey gable.
    # Both return to the same GIS base. The overlap is visual relief only.
    w.skirt('Shade',0,w.w,2.886,.049)
    end=5.986
    a,p,m,q,b=stations
    low,crest,valley,peak,rake=heights
    w.light_panels(0,end,2.858,low,8,13,'PearlWhite')
    w.panel('Graphite',end,b,2.858,rake,.047)
    for j in range(15):
        bot=2.858+j*(rake-2.858)/15
        for i in range(5):
            x=end+i*(b-end)/5
            tone=('Concrete','Concrete','Alu','Concrete','Concrete','Concrete')[(i+2*j)%6]
            w.panel(tone,x+.007,x+(b-end)/5-.007,bot+.007,bot+(rake-2.858)/15-.007,.069)
    # Close the region between the two fitted peaks at the measured edge.
    w.skin('PearlWhite',[w.p(x,.075,z) for x,z in ((a,low),(m,low),(m,valley),(p,crest))])
    w.skin('Concrete',[w.p(x,.078,z) for x,z in ((m,low),(end,low),(end,rake),(q,peak),(m,valley))])
    w.skin('Concrete',[w.p(x,.078,z) for x,z in ((end,rake),(b,rake),(q,peak))])
    for x,y,u,v in ((m,q,valley,peak),(q,b,peak,rake)):
        w.slope('PearlWhite',x,y,.039,.260,u-.025,v-.025,.398)
        w.slope('Zinc',x,y,-.022,.298,u,v,.048)
    w.skin('PearlWhite',[w.p(x,.113,z) for x,z in ((a,low),(end,low),(p,crest))])
    for x,y,u,v in ((a,p,low,crest),(p,end,crest,low)):
        w.slope('PearlWhite',x,y,.084,.412,u-.018,v-.018,.391)
        w.slope('Zinc',x,y,.063,.426,u,v,.044)
    for l,r,z,d in ((0,.468,low,.394),(end-.411,end,low,.397),(b-.455,b,rake,.252)):
        w.box('PearlWhite',l,r,.055,d,2.855,z-.018)
        for i in range(1,ceil((z-2.86)/.693)):
            t=2.855+i*.693
            w.panel('Alu',l,r,t,t+.008,d+.003,w.trim)
    # Two regular floors: a single vertical light on cream and a short
    # right-hand window. The diagonal guard covers just one narrow leaf.
    for z in (3.926,6.893):
        w.opening(3.638,5.249,z,z+2.033,2,(0,),'Smoked','Obsidian')
        _xrail(w,3.67,4.233,z+.062)
        _strip(w,7.438,9.197,z+.538,z+1.693,2)
    _strip(w,6.098,7.148,9.638,11.369,1)
    _xrail(w,6.113,7.148,9.662)
    _strip(w,7.953,9.122,9.852,11.101,1)
    _strip(w,q-.465,q+.465,12.445,13.435,1)
    _xrail(w,q-.483,q+.483,12.418)
    _garage(w,0,3.681,2.823,(.167,3.506),'Building')
    _garage(w,6.75,w.w,2.823,(6.911,w.w-.169),'Concrete')
    w.shop(3.825,5.897,2.713,2,2.109,(0,),'Graphite')
    w.box('Zinc',6.044,6.644,.073,.238,.663,1.412)
    for j in range(5):
        z=.681+j*.144
        w.box('Alu',6.065,6.625,.231,.257,z,z+.129)
        w.panel('Obsidian',6.119,6.565,z+.081,z+.101,.262,w.trim)
    # Dark continuous soffit beneath the stone overhang.
    w.box('Graphite',.02,b-.023,.078,.435,2.834,2.876)


def _return(w,l,r,mat,z,high,d):
    """A corner pier with both returns following the walk at the plinth."""
    w.pier(mat,l,r,high,d)
    w.skirt('Stone',l,r,z,d+.007,w.trim)
    for y in (z+.021,high-.026):
        w.box('Alu',l,r,d-.021,d+.014,y,y+.018)


def _south(w,component):
    from fieldwork import lettering
    _garage(w,2.403,w.w,2.583,(2.597,5.581,w.w-.177),'WhiteBrick')
    _return(w,.015,.344,'Stone',.076,2.752,.435)
    _return(w,1.743,2.374,'Stone',.076,2.752,.435)
    w.shop(.384,1.662,2.512,1,2.164,(0,),'Obsidian')
    w.box('Stone',.015,2.375,.038,.44,2.496,3.348)
    for a,b in ((.009,.347),(1.731,2.382)):
        w.skirt('Stone',a,b,2.55,.444,w.trim)
    w.box('Zinc',-.011,2.404,.039,.482,3.337,3.391)
    for i in range(6):
        x=.077+i*.439
        w.box('Steel',x,x+.022,.412,.721,2.841,2.868)
    w.box('Graphite',.414,.759,.193,.462,.318,2.081)
    for j in range(7):
        z=.436+.208*j
        w.box('Obsidian',.429,.743,.459,.469,z,z+.19)
        w.box('Alu',.478,.696,.467,.477,z+.113,z+.13)
    w.box('Obsidian',0,2.427,.037,.719,2.753,2.843)
    w.box('Graphite',.014,2.441,.679,.742,2.772,2.805)
    w.box('Brass',1.853,2.266,.428,.463,1.407,1.667)
    lettering(component('Sign'),lambda x,y,z:w.p(x,-y,z),'161','Obsidian',
              2.061,1.538,.477,.307,.149)
    # Upper walls meet the existing asymmetrical zinc roof directly.
    w.panel('WhiteBrick',0,w.w,2.599,5.729,.053)
    w.panel('Bark',0,w.w,5.729,8.525,.063)
    for i in range(5):
        y=5.729+i*.55
        w.panel('Graphite',0,w.w,y,y+.009,.072,w.trim)
        for j in range(1,9):
            x=j*w.w/9
            w.panel('Zinc',x-.005,x+.005,y+.009,y+.541,.072,w.trim)
    for (x,b),(y,t) in zip(w.top,w.top[1:]):
        if y-x>.001:
            w.skin('WhiteBrick',[w.p(x,.054,8.525),w.p(y,.054,8.525),
                                 w.p(y,.054,t-.071),w.p(x,.054,b-.071)])
    _cornice(w)
    for z in (2.684,5.717,8.522):
        w.box('Graphite',.003,w.w-.006,.046,.142,z-.026,z+.027)
    for z in (2.834,5.736,8.634):
        for x in (.649,1.597):
            _strip(w,x,x+.396,z+.291,z+2.527,1)
    for z in (2.834,5.736):
        _strip(w,3.128,3.828,z+.957,z+1.661,1)
        # Operable left sash beside the wider fixed glass.
        l,a,r=4.919,5.687,8.016
        w.opening(l,a,z+.494,z+2.329,1,(0,),'Pane3','Obsidian')
        w.opening(a+.08,r,z+.494,z+2.329,1,(),'Smoked','Obsidian')
        w.box('Graphite',l-.081,r+.081,.063,.249,z+.379,z+.437)
    _strip(w,2.866,3.964,8.959,11.224,1)
    w.opening(4.802,6.836,9.103,11.127,2,(0,),'Smoked','Obsidian')
    # The retained rearward pitch does not match the photographed
    # frontal silhouette. Fit only the small visible pentagonal opening.
    apex=4.022
    w.skin('Obsidian',[w.p(x,.127,z) for x,z in
            ((3.14,11.621),(4.904,11.621),(4.904,12.064),(apex,12.372),(3.14,12.064))])
    for a,b,p,q in ((3.14,apex,12.064,12.372),(apex,4.904,12.372,12.064)):
        w.slope('Graphite',a,b,.11,.199,p,q,.046)
    for i in range(14):
        x=3.166+i*.131
        w.box('Steel',x,x+.017,.163,.202,11.625,12.002)
    w.box('Graphite',3.135,4.906,.147,.218,11.995,12.026)
    # Only the exposed end of the balustrade is established from the road.
    w.sill_strip(6.996,w.w,8.684,.452)
    for i in range(11):
        x=7.079+(w.w-7.16)*i/10
        w.box('Graphite',x-.014,x+.014,.371,.406,8.691,9.715)
    for y in (8.795,9.681):
        w.box('Obsidian',7.041,w.w-.035,.354,.421,y,y+.048)
        for x in (7.076,w.w-.077):
            w.box('Obsidian',x-.023,x+.023,.058,.406,y,y+.043)


def _shop_rear(obj,component,surface,batches):
    """No.161. July visitor photographs show the two bays and fittings.
    Retain the unobserved higher storeys and all original roof components.
    """
    from fieldwork import lettering
    w=Street(obj,component,surface,REAR)
    assert abs(w.w-10.470316)<.002
    for group,(vs,faces) in list(batches.items()):
        if group[0]!=SOUTH or group[1] not in ('Facade','Glazing','Trim'):
            continue
        cut={i for i,(x,y,z) in enumerate(vs) for u,d in (w.local(x,y),)
             if -.003<u<w.w+.003 and .006<d<.551 and z<5.79}
        kept=[f for f in faces if not cut.issuperset(f)]
        if len(kept)==len(faces):continue
        if not kept:
            del batches[group]
            continue
        indices=sorted({i for f in kept for i in f})
        remap={v:i for i,v in enumerate(indices)}
        batches[group]=([vs[i] for i in indices],[tuple(remap[i] for i in f) for f in kept])
    w.skirt('Earth',0,w.w,3.718,.057)
    for a,b in ((0,.574),(4.728,5.393),(9.779,w.w)):
        w.pier('Earth',a,b,3.72,.182)
        for i in range(59):
            z=.061*i
            w.panel('Sand',a,b,z,z+.007,.186,w.trim)
    w.box('Earth',.003,w.w-.003,.061,.186,2.756,3.782)
    for i in range(16):
        z=2.789+i*.061
        w.panel('Sand',.006,w.w-.006,z,z+.006,.191,w.trim)
    for a,b,n,doors in ((.587,4.712,4,(2,3)),(5.41,9.761,4,(0,))):
        w.shop(a,b,2.734,n,2.121,doors,'Obsidian')
        w.box('Graphite',a-.025,b+.025,.092,.235,2.711,2.778)
    # Taller second-storey lights separated by a ribbed panel. Only
    # extend to the visible head, below the retained third-storey windows.
    w.panel('WhiteBrick',0,w.w,3.782,5.876,.076)
    w.opening(.416,1.604,3.839,5.711,1,(),'Smoked','Graphite')
    w.opening(2.094,5.911,3.822,5.728,3,(0,),'Pane1','Obsidian')
    w.opening(6.936,9.779,3.822,5.728,2,(1,),'Pane1','Obsidian')
    for i in range(22):
        x=5.964+.042*i
        w.box('Steel',x,x+.021,.083,.143,3.786,5.861)
    w.box('Brass',2.454,4.551,.192,.303,3.206,3.252)
    sign=component('Sign')
    lettering(sign,lambda s,y,z:w.p(s,-y,z),'d.YOFFI','PearlWhite',3.501,3.401,.291,2.006,.334)
    x=9.511
    w.box('Alu',x-.024,x+.024,.173,.935,3.652,3.689)
    for d in (.363,.834):
        w.box('Steel',x-.012,x+.012,d-.009,d+.009,3.478,3.661)
    w.box('Obsidian',x-.037,x+.037,.299,.922,2.762,3.486)
    for direction in (-1,1):
        def side(s,y,z):
            return w.p(x-direction*y,.607-direction*s,z)
        lettering(sign,side,'d.YOFFI','Alu',0,3.161,.041,.495,.127)


def build(obj,component,h,batches):
    key=obj.name
    assert key in KEYS and abs(h-HEIGHT[key])<.001 and obj['floors']==4
    w=Street(obj,component,Pavement(obj),FRONT[key])
    remove_old(key,w,batches)
    if key==MAY:
        assert abs(w.w-10.21553)<.001
        stations,levels=_twin_roof(obj,w,h,component,batches)
        _may(w,stations,levels)
        obj['profile']='may_two_gables'
        obj['roof_note']='거리의 이중 박공에 맞춘 추정 경사면. 용마루 뒤쪽 끝은 미확인.'
        obj['roof_approximate']=True
    else:
        assert abs(w.w-8.69664)<.001
        _south(w,component)
        _shop_rear(obj,component,w.surface,batches)
        obj['profile']='lane161_white_brick'
    obj['front_grade_estimate']=True
