"""Isolated r3 elevations for B_14034 and B_14031.

Keep the shared lane12_panels module intact for the other building batches.
All three No. 11 wall builders bind to the local panel routine. Neither
the common material library nor the architectural sources are patched.
"""
from lane12_panels import (
    NINE, ELEVEN, NORTH9, EAST9, NORTH11, TIP11, SOUTH11, EAST11,
    Pavement, Wall, grade, entry, pier, sash, bands, closed_band,
    pipe, plaque, recess, three_lights,
)

SOUTH9 = ((460.01,399.02),EAST9[0])


def cladding(w,base,top,finish,cap=True):
    """One finish per field. Shallow folded returns flank real open joints."""
    assert finish in ('Graphite','Alu','Frame')
    # Approximate panel dimensions, not a measured cladding system.
    bright=finish=='Frame'
    cols=max(1,round(w.w/(1.28 if bright else 1.56)))
    rows=max(1,round((top-base)/(.76 if bright else 1.01)))
    reveal=.005 if bright else .007
    w.panel('Cover' if bright else 'Obsidian',0,w.w,base,top,.024)
    # Identical front depth prevents patchy reflections and checkerboarding.
    # The folded lips stop above the joint bed without crossing the glass.
    for j in range(rows):
        low=base+(top-base)*j/rows+reveal
        high=base+(top-base)*(j+1)/rows-reveal
        for i in range(cols):
            left=w.w*i/cols+reveal
            right=w.w*(i+1)/cols-reveal
            points=[w.p(x,d,z) for d in (.048,.025) for x,z in
                    ((left,low),(right,low),(right,high),(left,high))]
            w.skin(finish,points,[(0,1,2,3),(4,5,1,0),(5,6,2,1),
                                  (6,7,3,2),(7,4,0,3)])
    if cap:
        w.box('Zinc',0,w.w,.023,.128,top-.047,top+.009)


def attic9(w,l,r):
    # Two independent dark horizontal lights, without a linking mullion.
    b,t=15.887,16.654
    w.box('Obsidian',l-.057,r+.057,.052,.123,b-.046,t+.046)
    w.panel('Smoked',l+.015,r-.015,b+.021,t-.021,.131,w.glass)
    for x in (l,r):
        w.box('Obsidian',x-.028,x+.028,.12,.171,b-.011,t+.011)
    for z in (b,t):
        w.box('Obsidian',l-.036,r+.036,.125,.169,z-.026,z+.026)
    w.box('Graphite',l-.067,r+.067,.071,.2,b-.082,b-.032)


def clear(key,walls,batches):
    """Remove only the old procedural grids along the traced edges."""
    for label,(points,faces) in list(batches.items()):
        if label[0]!=key or label[1] not in ('Facade','Glazing','Trim'):
            continue
        if label[1:]==('Trim','Frame'):
            continue  # Original flat roof parapet
        # The outer half of a pilotis column extends 16 cm beyond either
        # endpoint, including the short 17→14 edge of the 11 frontage.
        pad=.167 if label[1:]==('Trim','Concrete') else .005
        masks=[]
        for w in walls:
            local=[w.local(e,n) for e,n,z in points]
            masks.append({i for i,(x,d) in enumerate(local) if -pad<x<w.w+pad and .012<d<.604})
        # The additional view now covers the upper street wall of No. 9.
        def keep(f):
            for index,mask in enumerate(masks):
                if all(i in mask for i in f):
                    return False
            return True
        remaining=[f for f in faces if keep(f)]
        if not remaining:
            del batches[label]
        elif len(remaining)<len(faces):
            used=sorted({i for f in remaining for i in f})
            ix={i:j for j,i in enumerate(used)}
            batches[label]=([points[i] for i in used],[tuple(ix[i] for i in f) for f in remaining])


def corner(north,east):
    # The footprint has a sharp corner at vertex 5. Fit a diagonal facing
    # outside it, keeping the surveyed vertex and all building faces intact.
    from copy import copy
    from math import hypot
    w=copy(north)
    w.x,w.y,_=east.p(east.w-.354,.462,0)
    bx,by,_=north.p(.354,.462,0)
    w.w=hypot(bx-w.x,by-w.y)
    w.a=(bx-w.x)/w.w
    w.b=(by-w.y)/w.w
    assert w.local(north.x,north.y)[1]<-.012
    w.skirt('Graphite',0,w.w,17.316,.023)
    for wall,x in ((east,east.w-.354),(north,.354)):
        wall.box('Graphite',x-.024,x+.024,.021,.491,grade(wall,x,.436)-.035,17.314)
    closed_band(w,[.044,w.w-.044],2.888)
    w.box('PearlWhite',.044,w.w-.044,.109,.15,.418,.459)
    w.box('Obsidian',-.018,w.w+.018,.046,.166,2.844,3.559)
    # 1211808516: one small horizontal light each at 2F and 3F.
    # The fourth level is a solid panel. Keep the banding continuous.
    w.panel('Zinc',.002,w.w-.002,11.598,17.309,.031)
    for z in (4.148,8.119,12.09):
        low,high=z+1.212,z+1.651
        if z<11:
            sash(w,.166,w.w-.166,low,high,(0,1))
        for j in range(7):
            t=z+.357+j*.331
            if z<11 and low-.119<t<high+.059:
                for a,c in ((-.012,.102),(w.w-.102,w.w+.012)):
                    w.box('PearlWhite',a,c,.039,.092,t,t+.064)
            else:
                w.box('PearlWhite',-.012,w.w+.012,.039,.092,t,t+.064)
    for z in (3.486,7.476,11.467,15.467):
        w.box('Zinc',-.025,w.w+.025,.043,.123,z,z+.111)


def projecting_window(w,l,r,b,t):
    """A deep folded reveal around a glazed bay on the east elevation."""
    w.box('Graphite',l,r,.037,.272,b,t)
    w.panel('Shade',l+.048,r-.048,b+.058,t-.058,.279)
    middle=l+.664*(r-l)
    for x,y,mat in ((l+.151,middle-.031,'Pane1'),(middle+.031,r-.151,'Pane3')):
        w.panel(mat,x,y,b+.16,t-.16,.312,w.glass)
    for x in (l+.077,r-.077):
        w.box('Graphite',x-.077,x+.077,.228,.423,b,t)
    w.box('Obsidian',middle-.029,middle+.029,.234,.343,b+.133,t-.133)
    for z in (b,t-.148):
        w.box('Graphite',l,r,.218,.431,z,z+.148)
    w.box('Alu',l-.014,r+.014,.294,.452,b-.04,b+.005)

def nine(north,east,component,h):
    w=north
    w.skirt('Shade',0,w.w,3.527,.025)
    for a,b in ((.379,.611),(9.953,w.w)):
        pier(w,a,b,3.567,'Graphite')
    closed_band(w,[.648,1.963,3.286,4.62,5.948,7.276,8.604,9.921],2.888)
    w.box('Obsidian',.358,w.w,.058,.288,2.849,3.534)
    w.box('PearlWhite',.646,9.92,.117,.151,.418,.459)
    cladding(w,3.519,11.536,'Graphite',cap=False)
    cladding(w,11.536,h-.137,'Alu')
    for z in (4.148,8.119):
        sash(w,2.31,6.424,z+.096,z+2.841,(0,.308,.698,1),blind=1 if z>7 else None)
        sash(w,6.791,8.484,z+.793,z+2.496,(0,.506,1))
        bands(w,((.393,2.102),(8.646,w.w-.012)),z+.357)
    # Main wall only: one landscape opening, a narrow light and a broad
    # uninterrupted ribbon. The two attic lights sit left of the ribbon.
    sash(w,.983,3.354,13.089,14.282,(0,1))
    sash(w,4.115,4.576,12.733,14.604,(0,1))
    sash(w,5.356,9.223,12.731,14.538,(0,1))
    attic9(w,1.031,2.715)
    attic9(w,3.643,5.106)
    for z in (3.493,7.483,11.474):
        w.box('Zinc',.341,w.w,.045,.143,z,z+.117)

    w=east
    w.skirt('Shade',0,w.w,3.546,.028)
    for a,b in ((.013,.397),(5.117,5.651),(w.w-.623,w.w-.357)):
        pier(w,a,b,3.555,'Graphite')
    w.box('Graphite',.387,5.122,.041,.301,3.018,3.584)
    plaque(w,component,5.383,'9')
    closed_band(w,[5.684,6.999,8.313,9.62,w.w-.658],2.888)
    w.box('Obsidian',5.641,w.w-.345,.056,.287,2.851,3.539)
    cladding(w,3.532,11.536,'Graphite',cap=False)
    cladding(w,11.536,h-.137,'Alu')
    for z in (4.148,8.119,12.09):
        projecting_window(w,.052,3.373,z+.022,z+2.878)
        sash(w,4.227,5.928,z+.663,z+2.453,blind=0)
        sash(w,6.373,7.053,z+1.269,z+1.941,(0,1))
        sash(w,7.741,10.498,z+.343,z+2.693)
        bands(w,((3.441,4.056),(10.657,w.w-.396)),z+.326)
    for x in (3.754,7.407):
        pipe(w,x,h-.162,'PearlWhite')
    for z in (3.493,7.483,11.474,15.474):
        w.box('Zinc',0,w.w-.352,.045,.128,z,z+.117)
    corner(north,east)


def nine_south(w,h):
    # 1211808559: only the two-tone storeys and two axes are identifiable.
    # Retain the roof and do not extrapolate the short rake across it.
    w.skirt('Graphite',0,w.w,.231,.038)
    cladding(w,.228,7.535,'Graphite')
    cladding(w,7.547,h-.139,'Alu')
    for low,high in ((.947,2.537),(4.979,6.543),(8.948,10.512),(12.914,14.478)):
        for a,b in ((1.389,3.651),(w.w-3.651,w.w-1.389)):
            sash(w,a,b,low,high,(0,1))


def eleven_north(w,tip,component,h):
    # Two surveyed segments, differing by a small angle. Keep the narrow
    # western segment separate, including the address column.
    for f in (w,tip):
        f.skirt('Shade',0,f.w,3.549,.024)
        recess(f,0,f.w,3.503)
        cladding(f,3.648,h-.127,'Frame')
    pier(w,.005,.521,3.439,'Frame')
    pier(tip,tip.w-.535,tip.w-.007,3.437,'Frame')
    x=tip.w-.273
    plaque(tip,component,x,'11')
    b=grade(tip,x,.203)
    tip.box('Obsidian',x-.162,x+.162,.164,.222,b+.127,b+1.023)
    for i in range(5):
        z=b+.272+i*.162
        tip.slope('Yellow',x-.146,x+.146,.219,.242,z-.071,z+.045,.089)
    w.panel('Earth',2.661,7.055,.053,3.227,.044)
    w.skirt('Earth',2.661,7.055,.054,.042)
    for x in (3.436,5.314):
        sash(w,x,x+.923,.908,1.825,(0,1))
    entry(w,[7.18,8.287,9.073],2.886,door=0,transom=2.196)
    three_lights(w)
    for i,(a,b) in enumerate(((.816,2.752),(4.119,6.231),(7.427,9.016))):
        sash(w,a,b,11.566 if i==1 else 12.849,14.132)
    for f in (w,tip):
        f.box('Concrete',0,f.w,.034,.171,3.621,3.803)


def eleven_east(w,h):
    w.skirt('Shade',0,w.w,3.565,.033)
    for l,r in ((0,.412),(8.063,8.541),(w.w-.456,w.w)):
        pier(w,l,r,3.483,'Frame')
    recess(w,.404,w.w-.438,3.469)
    cladding(w,3.591,h-.122,'Frame')
    for floor,z in enumerate((5.281,8.891,12.543)):
        for x in (2.099,7.291,12.546):
            sash(w,x,x+1.277,z,z+1.32)
            if floor==0:
                for i in range(8):
                    u=x+.182*i
                    w.box('Steel',u-.015,u+.015,.206,.235,z-.048,z+1.386)
                for v in (z-.04,z+.658,z+1.332):
                    w.box('Graphite',x-.061,x+1.34,.113,.241,v,v+.032)
    pipe(w,10.079,h-.18,'Zinc')


def eleven_south(w,h):
    w.skirt('Graphite',0,w.w,3.679,.032)
    for l,r in ((0,.301),(4.493,5.106),(w.w-.297,w.w)):
        pier(w,l,r,3.683,'Frame')
    # No specific doorway has been established on the glazed south wall.
    entry(w,[.342,2.444,4.451],3.369,transom=2.629)
    entry(w,[5.144,6.208,7.272,8.336,9.4,w.w-.341],3.369,transom=2.629)
    cladding(w,3.685,h-.122,'Frame')
    w.box('Steel',.007,w.w-.007,.047,.213,3.367,3.577)
    w.box('Frame',0,w.w,.049,.23,3.579,3.738)
    three_lights(w)
    # 1211805682: two lights on the left, a tall centre light and a broad
    # three-light opening on the right, set in the existing charcoal band.
    # Retain the extents of the raised charcoal band. The panel border is
    # 300 mm on all sides and the left pair has a further dark step below.
    left,right,base,top=3.746,10.61,11.316,14.141
    width=.30
    sill,head=base+width,top-width
    w.box('Graphite',left,right,.043,.262,base,top)
    for lower,upper in ((base,sill),(head,top)):
        w.box('Graphite',left,right,.262,.364,lower,upper)
    for a,b in ((left,left+width),(5.883,6.183),(6.878,7.178),(right-width,right)):
        w.box('Graphite',a,b,.262,.364,sill,head)
    w.box('Obsidian',left+width,5.883,.262,.349,sill,sill+.276)
    for a,b,parts,bottom in ((left+width,5.883,2,sill+.276),(6.183,6.878,1,sill),
                             (7.178,right-width,3,sill)):
        w.box('Obsidian',a,b,.263,.286,bottom,head)
        for i in range(parts):
            l=a+(b-a)*i/parts
            r=a+(b-a)*(i+1)/parts
            w.panel('Pane3' if parts==1 else 'Pane0',l+.029,r-.029,bottom+.032,head-.032,.294,w.glass)
        for i in range(parts+1):
            x=a+(b-a)*i/parts
            w.box('Obsidian',max(a,x-.026),min(b,x+.026),.289,.34,bottom,head)
        for z in (bottom,head-.045):
            w.box('Obsidian',a+.021,b-.021,.289,.334,z,z+.045)
    w.box('Graphite',.256,3.684,.042,.54,11.227,11.439)
    w.panel('Shade',.273,3.673,11.412,13.92,.052)
    sash(w,.682,3.16,11.442,13.821)
    for i in range(3):
        x=.32+1.088*i
        w.panel('Smoked',x,x+1.073,11.464,12.379,.476,w.glass)
    for i in range(4):
        x=.312+1.088*i
        w.box('Graphite',x-.019,x+.019,.427,.512,11.419,12.417)
    w.box('Obsidian',.251,3.651,.439,.517,12.36,12.419)
    # Asymmetrical rake and a horizontal attic strip on the original wall.
    sash(w,3.058,7.923,14.702,15.248,(0,.5,1))
    for a,c,z,t in ((0,4.064,14.309,16.988),(4.064,w.w,16.988,14.274)):
        w.slope('Graphite',a,c,.047,.231,z,t,.146)
        w.slope('Alu',a,c,.182,.249,z,t,.041)


def build(obj,component,h,batches):
    key=obj.name
    assert key in (NINE,ELEVEN) and obj['floors']==4
    assert abs(h-(17.45 if key==NINE else 17.05))<.001
    surface=Pavement(obj)
    edges=(NORTH9,EAST9,SOUTH9) if key==NINE else (NORTH11,TIP11,SOUTH11,EAST11)
    walls=[Wall(obj,component,surface,edge) for edge in edges]
    lengths=(10.241,11.570,11.026) if key==NINE else (9.183,1.631,10.814,15.826)
    assert all(abs(w.w-l)<.002 for w,l in zip(walls,lengths))
    clear(key,walls,batches)
    if key==NINE:
        nine(walls[0],walls[1],component,h)
        nine_south(walls[2],h)
    else:
        eleven_north(walls[0],walls[1],component,h)
        eleven_south(walls[2],h)
        eleven_east(walls[3],h)
    obj['street_walls']=len(walls)
    obj['front_grade_estimate']=True
