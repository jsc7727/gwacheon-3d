"""PENTA 1 office towers, Gwacheon-daero 12-gil 117, not the dormitories.

GTO's site/typical floor drawings have east up and north left. The mapped
ground edges below run counterclockwise. Only their skins are replaced:
the register shell, top faces, foundations and RoofStudy stay untouched.
See pentaone-review.json for sight lines and limits of the photo fits.
"""
from math import pi, cos, sin
from business_street import Face

# Consecutive collinear survey segments share a glazing rhythm. Keep all
# original vertices in the owner, including the jogs at B and E.
EDGES = {
    'A': ((9,8,'S'), (8,4,'E'), (4,3,'N'), (3,5,'W0'), (5,12,'N2'), (12,9,'W')),
    'B': ((12,9,'S'), (9,8,'E'), (8,3,'N'), (3,5,'W1'), (5,13,'N0'), (13,12,'W')),
    'C': ((4,3,'S'), (3,7,'E'), (7,5,'N'), (5,4,'W')),
    'D': ((4,3,'S'), (3,5,'E'), (5,7,'N'), (7,4,'W')),
    'E': ((17,15,'S'), (15,14,'E'), (14,9,'N'), (9,11,'W0'), (11,4,'N2'),
          (4,3,'W1'), (3,5,'S0'), (5,17,'W')),
    'G': ((4,3,'S'), (3,7,'E'), (7,5,'N'), (5,4,'W')),
}
UNITS = dict(zip((f'B_{i}' for i in range(12392,12398)), EDGES))
SIGNS = {'A':'OUT','E':'ITCEN'}
# Fitted floor lines. The top is the recorded height, not the equipment top.
H = 79.4
Z = (0.,6.22,11.65)+tuple(round(11.65+(H-11.65)*i/13,4) for i in range(1,14))
# Axis of the HVAC room drawn on the typical floor, fraction of the *wall*
# viewed from outside. Vent widths and blade pitches are photo estimates.
AIR = {('A','W'):(.08,.25), ('B','W1'):(.06,.49), ('C','W'):(.35,.59),
       ('D','W'):(.34,.66), ('E','W'):(.04,.57), ('G','N'):(.31,.53)}


def _column(f,x,top,r,d):
    """Round arcade pier with a small stainless kick plate."""
    def shaft(mat,base,end,radius):
        pts=[f.xyz(x+radius*cos(i*pi/8),-d+radius*sin(i*pi/8),z)
             for z in (base,end) for i in range(16)]
        f.trim(mat,pts,[(i,(i+1)%16,(i+1)%16+16,i+16) for i in range(16)]
               +[tuple(reversed(range(16))),tuple(range(16,32))])
    shaft('Frame',.025,top,r)
    shaft('Alu',.016,.215,r+.021)


def _blades(f,a,b,z,t,d):
    """One recessed intake grille. Small blades are cut strips in one mesh."""
    f.panel('Obsidian',a,b,z,t,d)
    n=max(3,round((t-z)/.119))
    for i in range(n):
        h=z+.018+(t-z)*i/n
        f.detail('Zinc',[f.xyz(x,-u,y) for x,y,u in
                 ((a,h,d+.062),(b,h,d+.062),(b,h+.047,d+.013),(a,h+.047,d+.013))])


def _base(f,unit,side):
    w=f.w
    # A dark reveal behind the pilotis leaves the actual GIS shell closed.
    drive=unit=='A' and side=='S'
    dark=unit=='G' and side=='S'
    arcade=unit=='D' or drive or dark or (unit=='G' and side=='W')
    high=Z[1] if arcade else Z[2]
    f.panel('Obsidian',0,w,.008,high,.026)
    if w<3:
        f.panel('Stone',.025,w-.025,.06,high-.07,.08)
        return high
    count=max(3,round(w/1.63))
    span=w/count
    for i in range(count):
        a,b=i*span+.034,(i+1)*span-.034
        if drive and i>=count*.61:
            continue
        if dark and i<count*.38:
            # Dot-like light squares on the black street-level cladding.
            f.panel('Obsidian',a,b,.1,Z[1]-.28,.067)
            for c in range(4):
                for j in (2,3,4,6,7,8):
                    if (i*7+c*3+j)%5<3:
                        x=a+(c+.5)*(b-a)/4
                        y=j*.47
                        f.panel('Blind' if (j+c)%2 else 'Alu',x-.071,x+.071,y,y+.143,.084)
            continue
        f.panel('Pane3' if arcade else 'Pane0',a,b,.105,3.54,.088)
        if i%4==2:
            _blades(f,a,b,3.61,4.18,.091)
        else:
            f.panel('Blind' if arcade else 'Alu',a,b,3.61,4.18,.094)
        f.panel('Smoked',a,b,4.24,Z[1]-.09,.087)
        if not arcade:
            f.panel('Pane1',a,b,Z[1]+.08,high-.92,.084)
            f.panel('Steel',a,b,high-.86,high-.105,.085)
    f.box('Steel',0,w,.032,.14,.03,.156)
    f.box('Frame' if unit=='G' else 'Graphite',0,w,high-.26,high,.049,.954 if arcade else .44)
    for i in range(1,count):
        if drive and i>count*.64:
            break
        x=i*span
        f.fin('Graphite',x,.147,high-.26,.061,.162,.057)
    if unit=='G' and side=='W':
        f.box('Frame',0,w,high-.52,high-.213,.081,1.076)
    if arcade:
        # D has four columns on the east edge and five on the south edge.
        axes=(.021,.33,.67,.979) if side in ('E','W') else (.024,.295,.48,.704,.976)
        if drive:
            axes=(.038,.48,.657,.96)
        for at in axes:
            x=at*w
            if unit=='D':
                f.box('PearlWhite',x-.39,x+.39,.015,high-.206,.115,1.087)
            else:
                _column(f,x,high-.206,.45,.61)
    else:
        f.box('Alu',0,w,Z[1]-.112,Z[1]+.053,.08,.31)
        # Close-up of the west court in Samkoo's April 2024 magazine.
        if side.startswith('W') and unit in 'BC':
            for i in range(count+1):
                x=i*span
                f.fin('Alu',x,Z[1]-.09,high,.097,.421,.132)
    if drive:
        a,b=.665*w,.95*w
        f.box('Frame',a,b,4.08,5.06,.092,.711)
        f.text('Graphite','OUT',(a+b)/2,4.57,.749,2.34,.55)
    # Portal centres are approximations on the court side, not door POIs.
    portals={('A','S'):.248, ('B','S'):.415, ('C','W'):.762,
             ('D','W'):.164, ('E','W1'):.56, ('G','N'):.614}
    if (unit,side) in portals:
        x=portals[unit,side]*w
        f.glazing(x-3.38,x+3.38,.11,3.52,6,'Pane0','Steel',.165)
        f.door(x,2.296)
        for dx in (-3.54,3.54):
            f.fin('Graphite',x+dx,.065,3.865,.113,.602,.262)
        f.canopy(x-3.692,x+3.692,3.755,1.957)
    return high


def _curtain(f,unit,side,bottom):
    """Pressure plates, spandrels and caps, in the plane of each GIS edge."""
    w=f.w
    n=max(2,round(w/(1.46 if unit in 'CE' else 1.59)))
    if unit=='A' and side=='S':
        n=16
    step=w/n
    f.panel('Obsidian',0,w,bottom,H-.018,.043)
    for i in range(n):
        x=i*step
        for j in range(1 if bottom==Z[1] else 2,15):
            a,b=Z[j],Z[j+1]
            tint='Pane0' if unit in 'BCG' else 'Pane1'
            if unit=='C' or (unit=='A' and side in ('S','E')):
                tint='Pane3' if (i+j)%7 else 'Pane0'
            if side.startswith('W') and (j+4*i)%13==1:
                tint='Blind'
            f.panel(tint,x+.028,x+step-.028,a+.078,b-.115,.083)
            f.panel('Pane0' if unit=='E' else 'Smoked',x+.029,x+step-.029,a+.088,a+.959,.096)
    for j,z in enumerate(Z[2:],2):
        raised=unit=='C' and j%2==1
        f.box('Obsidian' if unit in 'AC' else 'Steel',0,w,z-(.173 if raised else .111),
              z-.01,.065,.312 if raised else .164)
        if unit=='E':
            f.box('Alu',0,w,z-.135,z-.052,.157,.285)
    for i in range(n+1):
        mat='Steel' if unit!='C' or i%3 else 'Obsidian'
        f.fin(mat,step*i,bottom,H-.021,.049,.21 if i%3 else .291,.076)
    if (unit,side) in AIR:
        _intakes(f,unit,side)
    if w<3:
        return
    if unit=='A':
        if side=='S':
            # Eight dark header bays, a lower blue projecting volume at right.
            _bay(f,.423*w,w,Z[2]+.09,Z[9],10,1.075,False)
            for j in range(9):
                f.fin('Obsidian',w*j/8,Z[9],H-.013,.113,.471,.15)
            for j in (9,11,13):
                f.box('Graphite',0,w,Z[j]-.165,Z[j]+.085,.151,.485)
        elif side=='E':
            for j in range(0,n+1,2):
                f.fin('Graphite',j*step,Z[2],H-.02,.12,.397,.135)
            for j in range(3,15,2):
                f.box('Obsidian',0,w,Z[j]-.11,Z[j]+.08,.12,.396)
    elif unit=='B':
        # Broad satin-white blades above the finer storefront rhythm.
        cnt=max(3,round(w/2.69))
        for i in range(cnt+1):
            x=w*i/cnt
            f.fin('PearlWhite',x,bottom,H-.038,.1,.642,.337)
            f.fin('Frame',x-.117,bottom,H-.017,.64,.69,.09)
        for j in (5,9,13):
            f.box('Steel',0,w,Z[j]-.091,Z[j]+.036,.24,.694)
    elif unit=='E':
        if side=='N':
            # The east section of this stepped edge is at the left of the
            # north panorama. Do not continue its box across the west half.
            _bay(f,.015,w-.029,Z[6]+.515,H-.011,11,1.16,True)
            _itcen(f)
        if side=='E':
            for i in range(n+1):
                f.fin('Graphite',i*step,bottom,H-.022,.141,.344,.115)
    elif unit=='G':
        if side=='W':
            _bay(f,0,w,Z[10],H-.01,15,.653,True)
        elif side=='S':
            for i in range(n+1):
                x=i*step
                f.fin('PearlWhite',x,Z[1],H-.041,.098,.524,.108)
                if i>=n-6:
                    f.fin('Frame',x-.049,Z[1],H-.025,.294,.83,.176)
            for x in (.118,w-.119):
                f.fin('Alu',x,Z[1]-.2,H-.02,.089,.716,.278)
            for a,b in ((Z[1]-.16,Z[1]+.38),(H-.58,H-.019)):
                f.box('Alu',0,w,a,b,.083,.745)
        elif side=='E':
            for i in range(0,n+1,2):
                f.fin('Alu',i*step,bottom,H-.01,.15,.414,.168)


def _itcen(f):
    """White wordmark and two curved strokes read on the north return."""
    x,z,r=2.51,H-3.063,1.062
    f.text('Frame','ITCEN',7.63,z,1.524,7.18,1.895)
    for first,last,cx,cz in ((pi/2,pi,0,0),(pi/2,pi,1,-1)):
        points=[(x+r*.71,z+r*.71) if cx else (x-r*.71,z-r*.71)]
        points.extend((x+r*(cx+cos(first+(last-first)*i/14)),
                       z+r*(cz+sin(first+(last-first)*i/14))) for i in range(15))
        f.sign('Frame',[f.xyz(a,-1.536,b) for a,b in points],
               [(0,i,i+1) if not cx else (0,i+1,i) for i in range(1,15)])


def _link(f):
    """Glazed south joint between A and G. No new ground or GIS roof faces."""
    # G's east edge x=727.93, A's SW corner x=736.32. The actual front is
    # slightly oblique and the ground datums of the two towers differ.
    left,right=-8.391,.023
    span=(right-left)/5
    f.trim=f.detail
    for j in (0,1,2,3,4,6):
        a,b=Z[j],Z[j+1]
        f.box('Steel',left,right,a+.025 if not j else a,b,-3.062,-.199)
        for k in range(5):
            x=left+k*span
            f.panel('Pane1' if j==6 else 'Wave',x+.029,x+span-.029,a+.135,b-.188,-.183)
            f.fin('Alu',x,a+.064,b-.023,-.209,-.074,.059)
        f.box('Alu',left,right,b-.164,b,-3.091,-.021)
        f.box('Steel',left,right,a+.041,a+.113,-3.078,-.026)
    # Recessed deck, open air above its guard rail, underside of the link.
    f.box('Graphite',left,right,Z[5]-.065,Z[5]+.042,-3.092,-.013)
    for i in range(11):
        f.fin('Steel',left+i*span/2,Z[5],Z[5]+1.126,-.155,-.102,.037)
    f.box('Steel',left,right,Z[5]+1.096,Z[5]+1.152,-.159,-.089)
    f.box('Graphite',left,right,Z[6]-.133,Z[6]+.042,-3.095,.011)
    # Low planted strip behind the glass guard, visible from 12-gil.
    f.box('Curb',left+.28,right-.28,Z[5]+.043,Z[5]+.61,-1.24,-.38)
    for i in range(19):
        x=left+.56+i*.405
        top=Z[5]+1.16+.32*cos(1.38*i)
        f.box('Leaf'+str((i*3)%5),x-.22,x+.2,Z[5]+.59,top,-1.17,-.45)
        f.fin('Bark',x,top-.18,top+.21,-.82,-.76,.037)
        for j in range(3):
            a=x+.13*(j-1)
            f.panel('Leaf2',a-.085,a+.085,top-.02,top+.17+.12*sin(i+j),-.56)


def _intakes(f,unit,side):
    a,b=[x*f.w for x in AIR[unit,side]]
    for j in range(2,15):
        _blades(f,a,b,Z[j]+.34,Z[j]+1.254,.316)
    for i in range(1,round((b-a)/1.36)):
        x=a+i*(b-a)/round((b-a)/1.36)
        f.fin('Graphite',x,Z[2],H-.019,.084,.393,.066)


def _bay(f,l,r,z,t,n,depth,blades):
    """Glass box with two glazed returns, soffit and a recessed shadow line."""
    f.box('Shade',l,r,z-.485,z,.105,depth-.048)
    f.box('Steel',l,r,z,t,.082,depth)
    span=(r-l)/n
    levels=[z]+[u for u in Z if z+.01<u<t-.06]+[t]
    for i in range(n):
        x=l+i*span
        for a,b in zip(levels,levels[1:]):
            f.panel('Pane0' if blades else 'Pane1',x+.035,x+span-.035,a+.065,b-.074,depth+.014)
            f.panel('Smoked' if blades else 'Pane0',x+.035,x+span-.035,a+.072,a+.808,depth+.023)
        f.fin('Alu' if blades else 'Steel',x,z,t,depth-.026,depth+(.205 if blades else .054),.104)
    f.fin('Alu' if blades else 'Steel',r-.044,z,t,depth-.024,depth+.203,.11)
    for a,b in zip(levels,levels[1:]):
        f.box('Zinc',l,r,b-.091,b,depth-.01,depth+.079)
        for x,sign in ((l,-1),(r,1)):
            pts=[f.xyz(x+sign*.012,-d,height) for d,height in
                 ((.34,a+.07),(depth-.035,a+.07),(depth-.035,b-.081),(.34,b-.081))]
            f.skin('Pane3',pts if sign<0 else pts[::-1])


def _woven(f,side):
    """D tower: alternate the sill heights by half a storey, inside a white rim."""
    n=18 if side in ('E','W') else 16
    w=f.w
    step=(w-.36)/n
    f.panel('Alu',0,w,Z[1],H-.022,.028)
    for i in range(n):
        x=.18+i*step
        l,r=x+.191,x+step-.191
        f.fin('PearlWhite',x,Z[1],H-.012,.03,.434,.397)
        f.panel('Steel',l,r,Z[1]+.4,H-.437,.063)
        for j in range(1,15):
            b,t=Z[j],Z[j+1]
            f.panel('Pane3' if j<10 else 'Pane0',l,r,b+.042,t-.062,.108)
            f.panel('Smoked',l,r,b+.047,b+.681,.12)
            if side=='W' and .34<x/w<.66:
                _blades(f,l,r,b+.397,b+1.22,.218)
            z=b+(t-b)*.5 if i%2 else b
            f.box('PearlWhite',l-.015,r+.015,max(Z[1],z-.636),z+.636,.124,.429)
    f.fin('PearlWhite',w-.18,Z[1],H-.012,.037,.434,.397)
    for a,b in ((Z[1],Z[1]+.575),(H-.66,H-.012)):
        f.box('Frame',0,w,a,b,.067,.463)


def build(obj,component,h,batches):
    key=obj.name
    unit=UNITS[key]
    assert abs(h-H)<.001 and obj['floors']==15
    for name in list(batches):
        if name[0]==key and name[1] in {'Facade','Trim','Detail','Elevation','Glazing','Sign','Entry'}:
            del batches[name]
    verts=obj.data.vertices
    for i,j,side in EDGES[unit]:
        a,b=verts[i].co,verts[j].co
        assert abs(a.z)+abs(b.z)<.001
        f=Face(obj,component,a,b)
        if unit=='E' and side.startswith('N'):
            f.trim=component('Elevation')
        base=_base(f,unit,side)
        if unit=='D':
            _woven(f,side)
        else:
            _curtain(f,unit,side,base)
        if unit=='A' and side=='S':
            _link(f)
    obj['profile']='pentaone'
    obj['observed_sign']=SIGNS.get(unit,'')
    obj['reviewed_front']={'A':'south and east','B':'west and east','C':'west and east',
                           'D':'east and south','E':'north and east','G':'south'}[unit]
