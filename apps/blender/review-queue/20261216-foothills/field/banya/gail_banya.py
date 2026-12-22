"""Gail-ro 19 and 21, selected front and rear elevations. Dimensions in local ENU m.

The five sides of no. 19's indented frontage come from the municipal ring.
Keep the registered volumes, unobserved bays, roof assemblies and foundations intact.
"""
from math import ceil

from frontage_grade import Pavement
from gail_houses import Front, remove_old

HO, BANYA = KEYS = ('B_6040', 'B_11892')
HEIGHTS = {HO: 9.85, BANYA: 10.95}
EDGE = {
    HO: ((4.832,450.599),(-1.819,455.787),(-5.766,453.136),
         (-7.284,455.399),(-3.275,459.752),(-5.951,463.608)),
    BANYA: ((-22.06,461.191),(-12.514,467.628),(-14.716,470.895),(-21.047,480.282)),
}


# The lower parts of the southwest walls are not resolved by the distant
# street images. The original profile and all unsighted lower bays stay.
REAR = {
    HO: ((-17.824,455.558),(-8.381,441.664)),  # 9 -> 8
    BANYA: ((-30.593,473.844),(-22.060,461.191)),  # 8 -> 4
}
HO_RETURN = (REAR[HO][1], EDGE[HO][0])  # 8 -> 4, only the first upper bay


def _clear_upper(key,w,batches,low,stop):
    # Cut only complete generic faces in the measured local corridor.
    for label,(v,faces) in list(batches.items()):
        if label[0]!=key or label[1] not in ('Facade','Glazing','Trim'):
            continue
        if label[1:]==('Trim','Frame'):continue
        mask={i for i,(e,n,z) in enumerate(v) if z>low
              for x,d in [w.local(e,n)] if -.004<x<stop+.004 and .008<d<.51}
        keep=[f for f in faces if not mask.issuperset(f)]
        if len(keep)==len(faces):continue
        if not keep:
            del batches[label]
            continue
        order=sorted({i for f in keep for i in f})
        index={j:i for i,j in enumerate(order)}
        batches[label]=([v[i]for i in order],[tuple(index[j] for j in f)for f in keep])


def _pipe(w,x,high,low,bend,radius):
    """Round white pipe, bent towards the wall, confined to the visible run."""
    from math import cos, pi, sin
    rings=[]
    for i in range(11):
        t=i*pi/20
        rings.append((.041+bend*sin(t),high-bend*(1-cos(t)),sin(t),cos(t)))
    rings.append((.041+bend,low,1.,0.))
    n=16
    points=[w.p(x+radius*cos(j*pi/8),d+radius*sd*sin(j*pi/8),z+radius*sz*sin(j*pi/8))
            for d,z,sd,sz in rings for j in range(n)]
    faces=[(a+j,a+(j+1)%n,a+(j+1)%n+n,a+j+n)
           for a in range(0,len(points)-n,n) for j in range(n)]
    faces.extend((tuple(reversed(range(n))),tuple(range(len(points)-n,len(points)))))
    w.trim('Frame',points,faces)
    for z in (low+.051,(low+high)*.5,high-bend-.192):
        w.box('Alu',x-radius-.015,x+radius+.015,.048,bend+radius+.064,z,z+.033)


def _ho_back(back,side,h):
    # Viewed along 336 and 356 degrees. The rear meets the glazed
    # southeast return at vertex 8. No ground opening is visible.
    # The archived building crosses the cadastral boundary at vertex 9.
    # Keep the original edge. Start the new backing clear of the discrepancy.
    back.panel('PearlWhite',.502,back.w-.006,3.502,h-.171,.047)
    for x in (2.265,5.476,10.124,14.492):
        back.box('Frame',x-.061,x+.061,.042,.126,3.509,h-.154)
    for x in (3.86,12.886):
        _light(back,x-.756,x+.756,7.472,7.962,'Smoked','Frame')
    _light(back,6.947,9.336,4.143,8.993,'Pane3','Graphite')
    _pipe(back,5.861,9.425,3.511,.15,.057)
    _pipe(back,11.029,9.368,3.515,.296,.119)
    # The tall light turns the corner. Preserve the other four bays
    # behind vegetation instead of repeating this glazing along the wall.
    side.panel('PearlWhite',.008,3.162,3.516,h-.171,.048)
    _light(side,.614,2.219,4.117,9.018,'Smoked','Graphite')


def _ribbon(w,l,r,z,panes):
    """A narrow continuous run with dark mullions and a metal sill."""
    w.panel('Obsidian',l-.031,r+.031,z-.039,z+.479,.09)
    for i in range(panes):
        a=l+(r-l)*i/panes
        b=l+(r-l)*(i+1)/panes
        w.panel('Shade',a+.017,b-.017,z+.014,z+.425,.115,w.glass)
    for i in range(panes+1):
        x=l+(r-l)*i/panes
        w.box('Obsidian',x-.016,x+.016,.075,.137,z,z+.442)
    for y in (z,z+.442):
        w.box('Obsidian',l-.027,r+.027,.079,.146,y-.025,y+.024)
    w.box('Alu',l-.043,r+.043,.055,.164,z-.065,z-.028)


def _banya_back(w,h):
    # The high pale return on the right is a face within the current
    # mass. Neither the dark cap nor the rails replace the roof.
    w.panel('PearlWhite',.004,w.w-.004,3.541,h-.189,.043)
    _ribbon(w,.651,4.263,6.458,5)
    w.box('Frame',11.324,w.w-.014,.042,.118,3.548,h-.164)
    l,r=4.717,10.981
    w.box('Obsidian',l,r,.041,.192,3.593,9.635)
    mid=(l+r)/2
    for a,b in ((l+.034,mid-.044),(mid+.044,r-.034)):
        w.box('Graphite',a,b,.189,.226,3.622,9.608)
    w.box('Steel',l-.041,r+.041,.057,.253,3.542,3.597)
    # A thin, sloping dark metal edge, pitched out from the backing.
    # The silver rail posts bear on its top face.
    def cap(d):
        return 9.823-.312*(d-.053)
    verts=[]
    for x in (l-.064,r+.064):
        for d,z in ((.427,-.061),(.053,-.061),(.053,0.),(.427,0.)):
            verts.append(w.p(x,d,cap(d)+z))
    w.trim('Obsidian',verts,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    w.box('Graphite',l,r,.041,.202,9.615,9.727)
    for i in range(6):
        x=l+.074+(r-l-.148)*i/5
        w.box('Steel',x-.018,x+.018,.291,.328,cap(.328)-.016,10.521)
    for j in range(4):
        z=9.977+.172*j
        w.box('Alu',l+.026,r-.026,.312,.352,z,z+.031)


def _light(w,l,r,b,t,glass='Smoked',rail='Alu',vertical=()):
    """Return jambs, seal, window, inner sash and drip edge."""
    w.panel('Obsidian',l-.04,r+.04,b-.044,t+.041,.08)
    w.panel(glass,l+.035,r-.035,b+.036,t-.036,.093,w.glass)
    for x in (l,r,*vertical):
        w.box(rail,x-.023,x+.023,.081,.132,b,t)
    for z in (b,t):
        w.box(rail,l-.024,r+.024,.078,.136,z-.025,z+.024)
    for x in (l-.065,r+.025):
        w.box('Building',x,x+.04,.06,.174,b-.051,t+.049)
    w.box('PearlWhite',l-.066,r+.066,.062,.175,t+.023,t+.069)
    w.box('Alu',l-.069,r+.069,.052,.186,b-.063,b-.026)
    w.box('Zinc',l-.057,r+.057,.152,.184,b-.081,b-.063)


def _diamond(w,stop):
    """Clip slanting metal joints to the individual stone courses."""
    bottom,top=-.025,2.689
    w.skirt('Building',0,w.w-stop,top,.054)
    for direction in (1,-1):
        # With x = origin +/- z the strips share a common pitch across
        # the two returns, and terminate at the edges of each face.
        for i in range(-3,ceil(w.w/1.49)+4):
            origin=i*1.49+.32
            start,end=sorted((direction*(.012-origin),direction*(w.w-.012-origin)))
            a,b=max(bottom,start),min(top,end)
            if b-a<.02:
                continue
            pts=[w.p(origin+direction*z+dx,.069,z)
                 for dx,z in ((-.012,a),(.012,a),(.012,b),(-.012,b))]
            w.trim('Graphite',pts)
    w.box('Obsidian',0,w.w,.032,.188,top-.021,top+.056)


def _courtyard(w):
    """Recess is left open at grade. No indoor route is added."""
    w.skirt('Obsidian',.041,w.w,2.73,.072)
    w.shop(.874,w.w-.101,2.392,2,2.122,(0,),edge='Graphite')
    # The menu visible in 2024 could not be confirmed in June 2026.
    w.pier('Obsidian',.134,.821,2.43,.184)
    w.box('Graphite',.046,.865,.127,.51,2.375,2.438)
    w.box('Light',.115,.799,.325,.431,2.349,2.378)
    w.box('Steel',0,w.w,.067,.255,2.548,2.716)
    # The slatted screen reveals glimpses of dark glazing behind it.
    w.panel('Shade',0,w.w,2.695,9.772,.058)
    for i in range(3):
        l=i*w.w/3
        w.panel('Pane3',l+.031,l+w.w/3-.031,2.862,9.675,.083,w.glass)
    for x in (.062,w.w*.5,w.w-.062):
        w.box('Obsidian',x-.021,x+.021,.052,.171,2.688,9.796)
    for j in range(49):
        z=2.709+j*.145
        w.box('Obsidian',.008,w.w-.008,.128,.274,z,z+.057)
        w.box('Graphite',.008,w.w-.008,.242,.272,z+.056,z+.066)
    w.box('Steel',0,w.w,.078,.287,9.746,9.828)


def _entry_pavers(w):
    """June 2024 city photo and June 2026 street view of the pavers.

    Only the approach visible between the two side walls, in Detail.
    Both individual paver courses and the gravel plane follow the existing
    draped surface. Do not edit the terrain, path mask or planting.
    """
    def patch(mat,l,r,a,b,offset):
        cols,rows=ceil((r-l)/.14),ceil((b-a)/.14)
        points=[]
        for i in range(cols+1):
            for j in range(rows+1):
                s=l+(r-l)*i/cols
                d=a+(b-a)*j/rows
                points.append(w.p(s,d,w.grade(s,d)+offset))
        stride=rows+1
        faces=[(q,q+1,q+1+stride,q+stride)
               for i in range(cols) for j in range(rows)
               for q in [i*stride+j]]
        # Vertical returns close the raised edges to their support. The
        # gravel outline reaches just below the original uncut surface.
        lower={'Concrete':-.003,'PearlWhite':-.003,'Stone':.008,'Graphite':.008,'Steel':.017,'Alu':.022}[mat]
        rim=([j for j in range(rows)]+[i*stride+rows for i in range(cols)]
             +[cols*stride+j for j in range(rows,0,-1)]
             +[i*stride for i in range(cols,0,-1)])
        first=len(points)
        points.extend((points[k][0],points[k][1],points[k][2]-offset+lower) for k in rim)
        faces.extend((rim[i],rim[i-1],first+(i-1)%len(rim),first+i) for i in range(len(rim)))
        w.trim(mat,points,faces)

    patch('PearlWhite',.288,2.398,.327,4.472,.009)
    for x in (.248,2.396):
        patch('Concrete',x,x+.042,.327,4.472,.027)
    for i in range(10):
        a=.377+i*.409
        patch('Stone',.418,1.535,a,a+.316,.024)
        if i>=3:
            patch('Stone',1.657,2.291,a,a+.316,.024)
    # The small grate interrupts the narrow strip close to the doorway.
    patch('Graphite',1.659,2.293,.376,1.512,.018)
    for i in range(7):
        x=1.672+i*.098
        patch('Steel',x,x+.016,.379,1.509,.023)
    for i in range(15):
        a=.392+i*.078
        patch('Alu',1.661,2.291,a,a+.012,.027)


def _corner_slot(inside,end,b,t):
    """Extend the strip around the corner joining the two GIS planes."""
    lengths=(1.794,1.296)
    for w,x,y,cap in ((inside,inside.w-lengths[0],inside.w,inside.w-lengths[0]),
                      (end,0,lengths[1],lengths[1])):
        w.panel('Shade',x,y,b,t,.083)
        w.panel('Smoked',x,y,b+.037,t-.036,.095,w.glass)
        for z in (b,t-.037):
            w.box('Graphite',x,y,.069,.132,z,z+.037)
        w.box('Building',cap-.047,cap+.047,.066,.189,b-.039,t+.054)
        w.box('Alu',x,y,.07,.184,b-.04,b)
        w.box('Earth',x,y,.063,.213,t,t+.069)
    # Splay at the exposed angle. Use both normals; the corner is not 90°.
    def wrap(mat,d,lo,hi,submit):
        submit(mat,[wall.p(u,d,z) for wall,u,z in (
            (inside,inside.w,lo),(end,0,lo),(end,0,hi),(inside,inside.w,hi))])
    wrap('Smoked',.095,b,t,end.glass)
    wrap('Alu',.184,b-.04,b,end.trim)
    wrap('Earth',.213,t,t+.069,end.trim)
    inside.box('Frame',inside.w-.046,inside.w,.091,.14,b,t)


def the_ho(walls,h):
    face,left,entry,right,end=walls
    for w in (face,left,right,end):
        w.panel('PearlWhite',0,w.w,2.65,h-.039,.049)
        w.box('Graphite',0,w.w,.028,.129,h-.053,h-.005)
        for z in (3.363,5.967,8.704):
            w.panel('Building',0,w.w,z,z+.009,.058,w.trim)
    # Trim overlapping wall bottoms at the inside corner. A small TIN
    # height discontinuity lies on the GIS boundary behind this joint.
    _diamond(left,.063)
    _diamond(right,0)
    _courtyard(entry)
    _entry_pavers(entry)
    for i in range(5):
        d=.351+i*.108
        entry.box('Graphite',.034,entry.w-.034,d,d+.067,9.721,9.808)
    # From the city article, two evenly spaced pairs to the left and
    # staggered small openings at the taller right-hand side of the wall.
    for x in (1.845,3.028):
        for z in (4.515,7.303):
            _light(face,x-.248,x+.248,z,z+.413)
    for x,levels in ((5.893,(4.678,5.954,7.238)),(7.158,(5.954,7.238,8.513))):
        for z in levels:
            _light(face,x-.277,x+.277,z,z+.479,'Pane3')
    for x in (1.146,2.812):
        for z in (5.631,6.846,8.061):
            _light(left,x-.224,x+.224,z,z+.409)
    for lo in (4.216,7.016):
        _light(right,1.136,1.548,lo,lo+.482)
    _light(right,.402,1.079,1.242,1.816)
    _light(right,3.128,right.w,1.142,1.838,'Blind','Alu',(4.158,5.042))
    _light(end,0,1.087,1.142,1.838,'Smoked')
    for b in (4.787,7.587):
        _corner_slot(right,end,b,b+.589)
    # Upper blank frame at the far end. Its backing stays opaque because
    # the distant oblique view does not resolve a through-opening.
    for x in (1.748,end.w-.226):
        end.box('PearlWhite',x,x+.164,.052,.304,7.469,9.702)
    for z in (7.469,9.532):
        end.box('PearlWhite',1.748,end.w-.062,.053,.306,z,z+.166)
    end.box('Concrete',1.909,end.w-.226,.061,.283,9.481,9.532)
    # The existing solid fixes the back of the parking shadows.
    for w,l,r in ((face,0,4.526),(end,1.292,end.w)):
        w.skirt('Shade',l,r,2.71,.079)
        w.box('Building',l,r,.043,.307,2.543,2.736)
        w.box('Concrete',l,r,.083,.298,2.478,2.541)
        for x in (l,r-.322):
            w.pier('PearlWhite',x,x+.322,2.531,.279)
    face.shop(4.573,face.w-.091,2.637,3,2.345,edge='Obsidian')
    end.skirt('Building',0,1.292,2.697,.052)
    end.pier('PearlWhite',1.132,1.292,2.7,.169)


def _brick(w,h):
    # WhiteBrick carries the shared physical-scale brick albedo and normals.
    # Separate courses at the base and coping remain legible at street level.
    w.skirt('WhiteBrick',0,w.w,h-.037,.057)
    w.skirt('Concrete',0,w.w,.112,.077,w.trim)
    w.box('Building',0,w.w,.048,.093,.113,.169)
    w.box('Obsidian',0,w.w,.016,.156,h-.102,h-.014)
    w.box('Zinc',0,w.w,.121,.162,h-.061,h-.037)


def _flank(w,l,b,t,d,reverse):
    """Dark divided glass in the return, with thin projecting head caps."""
    for low,high in ((b+.157,6.608),(6.789,t-.182)):
        pts=[w.p(l,v,z) for v,z in ((.106,low),(d-.048,low),
                                    (d-.048,high),(.106,high))]
        w.glass('Smoked',pts[::-1] if reverse else pts)
        for y in (.096,d*.54,d-.074):
            w.box('Obsidian',l-.023,l+.023,y,y+.031,low,high)
        w.box('Graphite',l-.034,l+.034,.111,d-.038,low,low+.067)
        a,c=(l-.036,l+.227) if reverse else (l-.227,l+.036)
        w.box('Steel',a,c,.072,d-.029,high-.034,high+.017)
        w.box('Zinc',a,c,.083,d-.031,high+.017,high+.04)


def _volume(w,h):
    l,r=1.583,9.204
    b,t,d=3.466,h-.833,.778
    w.box('Obsidian',l+.036,r-.036,.062,d-.069,b,t)
    w.box('Graphite',l,r,d-.076,d,b,t)
    for j in range(55):
        z=b+(t-b)*j/55
        w.panel('Obsidian',l,r,z,z+.011,d+.008,w.trim)
        w.box('Zinc',l,r,d-.007,d+.014,z+.013,z+.021)
    w.box('Steel',l,r,.056,d+.037,b-.066,b)
    w.box('Obsidian',l,r,.07,d+.042,t,t+.048)
    w.box('Alu',l+.036,r-.041,d+.006,d+.046,t+.049,t+.064)
    for x,outside in ((l,False),(r,True)):
        _flank(w,x,b,t,d,outside)
    # Five horizontal rails over the dark projection. No alteration to the
    # roof mesh or to the register height at the top of this screen.
    for k in range(6):
        x=l+.084+(r-l-.168)*k/5
        w.box('Steel',x-.022,x+.022,d-.239,d-.19,t+.048,h-.036)
    for k in range(5):
        z=t+.141+.154*k
        w.box('Graphite',l+.041,r-.041,d-.193,d-.156,z,z+.026)


def _canister(w,x):
    """Small red cylinder visible beside the openings, no lettering."""
    from math import cos,pi,sin
    s=w.grade(x,.176)
    n=12
    pts=[w.p(x+r*cos(i*2*pi/n),.176-r*sin(i*2*pi/n),s+z)
         for z,r in ((-.008,.083),(.341,.083),(.386,.056),(.397,.022))
         for i in range(n)]
    faces=[(i+j,i+(j+1)%n,i+(j+1)%n+n,i+j+n)
           for i in range(0,3*n,n) for j in range(n)]
    faces.extend((tuple(reversed(range(n))),tuple(range(3*n,4*n))))
    w.trim('Crimson',pts,faces)
    w.box('Obsidian',x-.018,x+.018,.157,.191,s+.391,s+.477)
    w.box('Graphite',x-.035,x+.123,.157,.192,s+.46,s+.483)


def banya(walls,front,h):
    side,short,long=walls
    for w in walls:
        _brick(w,h)
    # The opaque cladding is kept separate from the actual glazing.
    for x in (5.724,7.578,9.432):
        l,r=x-.269,x+.269
        side.panel('Obsidian',l,r,.374,h-.759,.116)
        for lo,hi in ((.433,3.352),(3.411,6.756),(6.814,h-.815)):
            side.panel('Smoked',l+.043,r-.043,lo,hi,.128,side.glass)
            side.box('Graphite',l,r,.105,.179,lo-.055,lo+.009)
        for a in (l,r):
            side.box('Obsidian',a-.034,a+.034,.067,.166,.329,h-.724)
        side.box('Steel',l-.043,r+.043,.062,.234,h-.82,h-.733)
    _volume(front,h)
    # Lower coping at right reads as a step in the street wall. The surveyed
    # shell behind the coping remains at its original roof elevation.
    front.box('Graphite',9.214,front.w,.064,.204,7.315,7.389)
    front.box('Alu',9.223,front.w,.122,.215,7.381,7.413)
    _ribbon(front,9.746,14.754,6.439,6)
    front.skirt('Obsidian',1.344,2.651,2.628,.098)
    front.shop(1.412,2.584,2.553,1,2.247,(0,),edge='Obsidian')
    front.box('Steel',1.283,2.742,.092,.296,2.558,2.658)
    front.box('Graphite',3.072,3.422,.074,.127,1.31,1.523)
    front.panel('Alu',3.096,3.401,1.337,1.502,.13,front.trim)
    _canister(front,3.61)
    a,b=4.212,8.651
    front.skirt('Obsidian',a,b,2.671,.111)
    for x in (a,b):
        front.pier('WhiteBrick',x-.097,x+.097,2.816,.246)
    front.box('Shade',a+.097,b-.097,.103,.224,2.584,2.698)
    front.box('WhiteBrick',a-.103,b+.103,.062,.263,2.695,2.819)


def build(obj,component,h,batches):
    key=obj.name
    assert key in KEYS and abs(HEIGHTS[key]-h)<.001 and obj['floors']==3
    ground=Pavement(obj)
    ring=EDGE[key]
    walls=[Front(obj,component,ground,edge) for edge in zip(ring,ring[1:])]
    # Remove the earlier automatic frontage before adding any new returns.
    # Keep the original flat roof's parapet and all unobserved elevations.
    trim=(key,'Trim','Frame')
    parapet=batches.pop(trim,None)
    for wall in walls:
        remove_old(key,wall,batches)
    back=Front(obj,component,ground,REAR[key])
    _clear_upper(key,back,batches,3.497,back.w)
    if key==HO:
        side=Front(obj,component,ground,HO_RETURN)
        _clear_upper(key,side,batches,3.497,3.162)
    if parapet is not None:
        batches[trim]=parapet
    if key==HO:
        the_ho(walls,h)
        _ho_back(back,side,h)
        obj['profile']='gail19_recess'
    else:
        banya(walls,Front(obj,component,ground,(ring[1],ring[-1])),h)
        _banya_back(back,h)
        obj['profile']='banya_brick'
    obj['front_grade_estimate']=True
