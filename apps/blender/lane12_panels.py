"""Street studies of 12na-gil 9 and 12da-gil 11 on the municipal shells.

Use observed elevations only. The original ground, building, high parapet
and roof remain in place. All panel, jamb and sill dimensions are fitted.
"""
from math import ceil
from random import Random

from daondang import entry, pier, sash
from frontage_grade import Pavement
from gail_fronts import Wall
from lane7d import grade

NINE, ELEVEN = 'B_14034', 'B_14031'
NORTH9 = ((470.379,410.44),(460.141,410.702))
EAST9 = ((471.035,398.889),(470.379,410.44))
NORTH11 = ((480.46,367.778),(471.277,367.754))
TIP11 = (NORTH11[1],(469.646,367.75))
EAST11 = ((480.501,351.952),(480.46,367.778))
SOUTH11 = ((469.687,351.924),(480.501,351.952))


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
        # Keep the old fourth-floor window grid on the north of No. 9.
        # Its backing wall runs all the way from the pavement to the roof.
        def keep(f):
            for index,mask in enumerate(masks):
                if all(i in mask for i in f):
                    return key==NINE and index==0 and min(points[i][2] for i in f)>13.22
            return True
        remaining=[f for f in faces if keep(f)]
        if not remaining:
            del batches[label]
        elif len(remaining)<len(faces):
            used=sorted({i for f in remaining for i in f})
            ix={i:j for j,i in enumerate(used)}
            batches[label]=([points[i] for i in used],[tuple(ix[i] for i in f) for f in remaining])


def cladding(w,base,top,dark):
    # Slightly different linear panel pitch on the two houses. Individual
    # faces have inward-folded bottom and right edges over the joint bed.
    w.panel('Obsidian' if dark else 'Zinc',0,w.w,base,top,.021)
    cols=max(1,round(w.w/(1.13 if dark else 1.026)))
    rows=max(1,round((top-base)/(.457 if dark else .542)))
    rng=Random(round(w.x*100+w.y))
    tones=('Stone','Graphite','Stone','Stone','DarkBrick') if dark else (
        'WhiteBrick','Paving','WhiteBrick','Alu','WhiteBrick')
    for j in range(rows):
        lo=base+(top-base)*j/rows+.005
        hi=base+(top-base)*(j+1)/rows-.005
        for i in range(cols):
            l,r=w.w*i/cols+.005,w.w*(i+1)/cols-.005
            front=.046+rng.uniform(0,.003)
            points=[w.p(x,d,z) for x,d,z in ((l,front,lo),(r,front,lo),(r,front,hi),
                    (l,front,hi),(l,.023,lo),(r,.023,lo),(r,.023,hi))]
            w.skin(rng.choice(tones),points,[(0,1,2,3),(4,5,1,0),(1,5,6,2)])
    w.box('Zinc',0,w.w,.023,.128,top-.047,top+.009)


def bands(w,spans,base):
    """Seven raised white strips over the dark end panels."""
    for i in range(7):
        z=base+i*.331
        for a,b in spans:
            w.box('PearlWhite',a,b,.042,.089,z,z+.064)


def plaque(w,component,x,text):
    from two_lanes import lettering_on
    z=grade(w,x,.2)+1.611
    w.box('Navy',x-.184,x+.184,.16,.214,z-.157,z+.157)
    w.box('Alu',x-.188,x+.188,.162,.219,z+.148,z+.161)
    lettering_on(w,component,text,x,z,.216,.259,.199,'Frame')


def closed_band(w,cuts,top):
    """Frosted lower panes with opaque backing and a level horizontal bar."""
    entry(w,cuts,top,transom=top-.697)
    for l,r in zip(cuts,cuts[1:]):
        w.skirt('Blind',l+.032,r-.032,.479,.112,w.glass)
        w.box('Obsidian',l,r,.101,.138,.468,.517)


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
        wall.box('Stone',x-.024,x+.024,.021,.491,grade(wall,x,.436)-.035,17.314)
    closed_band(w,[.044,w.w-.044],2.888)
    w.box('Obsidian',-.018,w.w+.018,.046,.166,2.844,3.559)
    for z in (4.321,8.292,12.212):
        sash(w,.271,w.w-.271,z,z+2.518,(0,1))
    for z in (3.486,7.476,11.467,15.467):
        w.box('Zinc',-.025,w.w+.025,.043,.123,z,z+.111)


def projecting_window(w,l,r,b,t):
    """A deep folded reveal around a glazed bay on the east elevation."""
    w.box('Stone',l,r,.037,.272,b,t)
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


def pipe(w,x,top,colour):
    from math import cos,pi,sin
    b=grade(w,x,.187)-.03
    vertices=[w.p(x+.055*cos(i*pi/8),.141+.055*sin(i*pi/8),z)
              for z in (b,top) for i in range(16)]
    # ENU wall depth points outward. Reverse the ring for the front normals.
    w.trim(colour,vertices,[(i,i+16,(i+1)%16+16,(i+1)%16) for i in range(16)]
           +[tuple(range(16)),tuple(range(31,15,-1))])
    for j in range(6):
        z=b+.443+(top-b-.92)*j/5
        w.box('Zinc',x-.061,x+.061,.035,.205,z,z+.032)


def nine(north,east,component,h):
    w=north
    w.skirt('Shade',0,w.w,3.527,.025)
    for a,b in ((.379,.611),(9.953,w.w)):
        pier(w,a,b,3.567,'Stone')
    closed_band(w,[.648,1.963,3.286,4.62,5.948,7.276,8.604,9.921],2.888)
    w.box('Obsidian',.358,w.w,.058,.288,2.849,3.534)
    cladding(w,3.519,h-.137,True)
    for z in (4.148,8.119):
        sash(w,2.31,6.424,z+.096,z+2.841,(0,1),blind=0 if z>7 else None)
        sash(w,7.164,8.403,z+.982,z+2.473,(0,.544,1))
        bands(w,((.393,2.102),(8.646,w.w-.012)),z+.357)
    # No claim about unresolved windows under the north parapet.
    for z in (3.493,7.483,11.474):
        w.box('Zinc',.341,w.w,.045,.143,z,z+.117)

    w=east
    w.skirt('Shade',0,w.w,3.546,.028)
    for a,b in ((.013,.397),(5.117,5.651),(w.w-.623,w.w-.357)):
        pier(w,a,b,3.555,'Graphite')
    w.box('Stone',.387,5.122,.041,.301,3.018,3.584)
    plaque(w,component,5.383,'9')
    closed_band(w,[5.684,6.999,8.313,9.62,w.w-.658],2.888)
    w.box('Obsidian',5.641,w.w-.345,.056,.287,2.851,3.539)
    cladding(w,3.532,h-.137,True)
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


def recess(w,a,b,top):
    # Shaded soffit, recessed lights and transverse black joints only.
    # Keep the opaque GIS shell and collision boundary behind this layer.
    w.box('Concrete',a,b,.033,.542,top-.142,top)
    n=max(1,round((b-a)/1.051))
    for i in range(n):
        x=a+(b-a)*i/n
        w.box('Obsidian',x,x+.016,.041,.548,top-.154,top+.004)
        if i%2==0:
            x+=(b-a)*.5/n
            w.box('Steel',x-.104,x+.104,.231,.417,top-.182,top-.14)
            w.box('Light',x-.078,x+.078,.248,.401,top-.193,top-.179)
    w.box('Frame',a,b,.476,.551,top-.123,top+.146)


def three_lights(w):
    for z in (4.133,7.784):
        for i,(a,b) in enumerate(((.816,2.752),(4.119,6.231),(7.427,9.016))):
            sash(w,a,b,z+(.098 if i==1 else 1.378),z+2.692,blind=1 if i==1 else None)


def eleven_north(w,tip,component,h):
    # Two surveyed segments, differing by a small angle. Keep the narrow
    # western segment separate, including the address column.
    for f in (w,tip):
        f.skirt('Shade',0,f.w,3.549,.024)
        recess(f,0,f.w,3.503)
        cladding(f,3.648,h-.127,False)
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


def eleven_south(w,h):
    w.skirt('Graphite',0,w.w,3.679,.032)
    for l,r in ((0,.301),(4.493,5.106),(w.w-.297,w.w)):
        pier(w,l,r,3.683,'WhiteBrick')
    # No specific doorway has been established on the glazed south wall.
    entry(w,[.342,2.444,4.451],3.369,transom=2.629)
    entry(w,[5.144,6.468,7.813,9.132,w.w-.341],3.369,transom=2.629)
    cladding(w,3.685,h-.122,False)
    w.box('Steel',.007,w.w-.007,.047,.213,3.367,3.577)
    w.box('WhiteBrick',0,w.w,.049,.23,3.579,3.738)
    three_lights(w)
    # Dark projecting three-light window, with a narrow balcony on its left.
    w.box('Graphite',3.746,10.61,.043,.283,11.316,14.141)
    for i in range(3):
        l=3.914+2.176*i
        w.panel('Pane3' if i==1 else 'Pane0',l,l+2.123,11.521,13.932,.294,w.glass)
        w.box('Obsidian',l-.051,l,.254,.364,11.445,14.043)
    for z in (11.298,13.961):
        w.box('Obsidian',3.682,10.668,.213,.364,z,z+.182)
    w.box('Stone',.256,3.684,.042,.54,11.227,11.439)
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
    sash(w,3.058,7.923,14.702,15.248,(0,.33,.67,1))
    for a,c,z,t in ((0,4.064,14.309,16.988),(4.064,w.w,16.988,14.274)):
        w.slope('Graphite',a,c,.047,.231,z,t,.146)
        w.slope('Alu',a,c,.182,.249,z,t,.041)


def eleven_east(w,h):
    w.skirt('Shade',0,w.w,3.565,.033)
    for l,r in ((0,.412),(8.063,8.541),(w.w-.456,w.w)):
        pier(w,l,r,3.483,'Frame')
    recess(w,.404,w.w-.438,3.469)
    cladding(w,3.591,h-.122,False)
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


def build(obj,component,h,batches):
    key=obj.name
    assert key in (NINE,ELEVEN) and obj['floors']==4
    assert abs(h-(17.45 if key==NINE else 17.05))<.001
    surface=Pavement(obj)
    edges=(NORTH9,EAST9) if key==NINE else (NORTH11,TIP11,SOUTH11,EAST11)
    walls=[Wall(obj,component,surface,edge) for edge in edges]
    lengths=(10.241,11.570) if key==NINE else (9.183,1.631,10.814,15.826)
    assert all(abs(w.w-l)<.002 for w,l in zip(walls,lengths))
    clear(key,walls,batches)
    if key==NINE:
        nine(walls[0],walls[1],component,h)
    else:
        eleven_north(walls[0],walls[1],component,h)
        eleven_south(walls[2],h)
        eleven_east(walls[3],h)
    obj['street_walls']=len(walls)
    obj['front_grade_estimate']=True
