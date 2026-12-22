"""Gail-ro 10-1 and 12. Preserve the two GIS bodies and their concrete roofs.

No part of the curved house at 10 is shared with these facades. Each run
starts at an original GIS vertex and increases to the right from outdoors.
"""
from math import ceil, dist

from frontage_grade import Pavement
from gail_blue import Run, strip


TEN, TWELVE = KEYS = ('B_446','B_5698')
BASE = {TEN:(5,15,14,11,10,9,4,3),TWELVE:(5,7,4,3)}
HEIGHT = {TEN:10.9,TWELVE:8.46}
START = {TEN:(9,(81.829,461.251)),TWELVE:(5,(62.410,460.759))}


class Face(Run):
    def bond(self,l,r,b,t,d=.052):
        # One red-brick PBR field. Its intrinsic running bond is already
        # mapped in metres by surfaces.project. Do not put an entire
        # texture repeat inside a second, displaced brick face.
        self.pane('Brick',l,r,b,t,d)

    def sash(self,l,r,b,t,cuts=(.5,),frame='Obsidian',offset=0.):
        self.pane('Obsidian',l-.063,r+.063,b-.067,t+.067,offset+.093)
        edges = (l,)+tuple(l+(r-l)*q for q in cuts)+(r,)
        for j,(a,c) in enumerate(zip(edges,edges[1:])):
            self.sheet('Pane3' if j%2 else 'Smoked',a,c,b,t,offset+.118+.005*(j%2))
        for x in edges:
            self.box(frame,x-.031,x+.031,b-.035,t+.029,offset+.099,offset+.186)
        for z in (b,t):
            self.box(frame,l-.042,r+.042,z-.036,z+.036,offset+.082,offset+.184)
        self.box('Alu',l-.059,r+.059,b-.088,b-.043,offset+.047,offset+.244,True)


def build(obj,component,h,batches):
    key = obj.name
    assert key in KEYS and abs(h-HEIGHT[key])<.001
    assert obj['floors']==(2 if key==TEN else 3)
    ids = BASE[key]
    runs = list(zip(ids,ids[1:]+ids[:1]))
    assert set(runs)=={tuple(p.vertices[:2]) for p in obj.data.polygons if len(p.vertices)==4}
    paving = Pavement(obj)
    v = [p.co for p in obj.data.vertices]
    walls = {i:Face(v[i],v[j],obj,component,paving) for i,j in runs}
    index,start = START[key]
    assert dist(walls[index].point(0,0,0)[:2],start)<.002
    strip(key,[walls[i] for i in coverage(key)],batches)
    if key==TEN:
        clear_upper_west(walls[10],batches)
        nursery(walls)
    else:
        villa(walls)
    obj['profile'] = 'gail10_1' if key==TEN else 'gail12_house'
    obj['front_grade_estimate'] = True
    obj['street_walls'] = 3 if key==TEN else 2


def coverage(key):
    # 5547 resolves the uninterrupted nursery east wall and the top
    # grille, previously crossed by the default rows of apartment windows.
    return (9,4) if key==TEN else (5,3)


def clear_upper_west(w,batches):
    # The 5535 and April street views show a solid white upper return.
    # Remove complete generic panes only. Keep lower openings hidden by
    # trees and the original Trim_Frame at z=10.68..11.00 m.
    for slot,(pts,faces) in list(batches.items()):
        if slot[0]!=TEN or slot[1] not in ('Facade','Glazing','Trim'):
            continue
        mask=set()
        for i,(x,y,z) in enumerate(pts):
            u=(x-w.x)*w.c+(y-w.y)*w.s
            d=(x-w.x)*w.s-(y-w.y)*w.c
            if 0<u<w.w and .006<d<.27 and 6.7<z<10.31:
                mask.add(i)
        keep=[f for f in faces if not mask.issuperset(f)]
        if not keep:
            del batches[slot]
        elif len(keep)!=len(faces):
            ids=sorted({i for face in keep for i in face})
            index={i:j for j,i in enumerate(ids)}
            batches[slot]=([pts[i] for i in ids],[tuple(index[i] for i in f) for f in keep])


BLUE_SQUARES = (1.148,2.928,5.513,7.294,9.881,11.66,13.439)
# 5538 and 5535: four raspberry-coloured sections. The short section
# starts immediately after the narrow yellow door, not at the corner.
LOWER = ((5.943,7.202,'Crimson'),(7.202,7.673,'Yellow'),
         (7.673,8.726,'Yellow'),(8.726,9.981,'Crimson'),
         (10.926,11.255,'Crimson'),(11.255,12.149,'Yellow'),
         (12.149,13.144,'Yellow'),(13.144,14.232,'Crimson'))


def grille(f,l,r):
    # The yellow square grille projects beyond the old opaque roof edge.
    # Keep the roof and mechanical housing untouched.
    n=round((r-l)/.231)
    f.pane('Shade',l,r,8.997,9.882,.112)
    for j in range(n+1):
        x=l+(r-l)*j/n
        f.box('Yellow',x-.027,x+.027,8.972,9.891,.105,.198,True)
    for j in range(5):
        z=8.972+j*.222
        f.box('Yellow',l-.033,r+.033,z,z+.059,.106,.203,True)
    f.box('Alu',l-.032,r+.032,9.913,9.959,.086,.209,True)


def nursery(walls):
    f,side = walls[9],walls[4]
    w = f.w
    assert abs(w-14.648)<.002 and abs(side.w-9.09)<.003
    for g in (f,side):
        g.pane('Yellow',0,g.w,0,10.805,.045)
        g.box('Zinc',0,g.w,10.77,10.889,.035,.139)
    west=walls[10]
    west.pane('PearlWhite',.013,west.w-.008,6.675,10.681,.041)
    west.box('Alu',.009,west.w-.012,10.645,10.711,.037,.185)
    # Wide overhanging cornice on the east. Near the back only the
    # upper white rectangle is legible. It is not a ground-level exit.
    side.box('Yellow',.026,side.w-.008,6.953,8.985,.036,.343)
    side.box('Brass',.014,side.w-.016,6.931,6.998,.14,.352,True)
    grille(side,.044,side.w-.049)
    side.box('Graphite',6.824,7.826,3.955,5.917,.038,.085)
    side.box('PearlWhite',6.877,7.773,3.985,5.882,.076,.117)
    side.box('Alu',6.821,7.845,5.862,5.923,.097,.185,True)

    # Upper panes at 5538 have thin inner frames, blue separators and
    # full-height glass. Keep the three groups and the seven square caps.
    f.box('Yellow',0,w,6.991,8.987,.032,.208)
    for z in (4.323,6.934):
        f.box('Blue',0,w,z,z+.117,.047,.237)
        f.box('Navy',0,w,z-.023,z+.008,.099,.252,True)
        f.box('Alu',0,w,z+.107,z+.126,.082,.256,True)
    for x in BLUE_SQUARES:
        f.box('PearlWhite',x-.666,x+.666,4.436,6.899,.038,.082)
        f.sash(x-.586,x+.586,4.546,6.826,(.5,),'Frame')
        for u in (x-.683,x+.683):
            f.box('Blue',u-.022,u+.022,4.424,6.949,.045,.195,True)
        f.box('Navy',x-.319,x+.319,7.459,8.097,.172,.427)
        f.box('Blue',x-.321,x+.321,7.445,7.472,.232,.432,True)
        f.box('Alu',x-.322,x+.322,8.091,8.118,.204,.429,True)

    # The upper left box has a white side and a yellow face. There is a
    # projecting surround around the twin panes, not a third floor.
    f.box('Yellow',.038,3.147,8.952,10.753,.037,.204)
    f.box('PearlWhite',.013,3.334,10.693,10.776,.073,.384)
    f.box('Graphite',.803,2.476,9.274,10.477,.135,.281)
    f.box('Alu',.783,2.497,9.191,9.288,.059,.319)
    f.sash(.876,2.411,9.361,10.404,(.5,),'Frame',offset=.194)
    grille(f,3.217,w-.054)
    # Keep the name, lettering arguments and attachment point of r1.
    f.box('Graphite',5.284,11.584,8.744,8.798,.096,.298,True)
    f.box('Graphite',3.515,5.247,8.873,9.628,.164,.262,True)
    f.box('PearlWhite',3.551,5.214,8.905,9.599,.235,.289,True)
    f.text('키움어린이집','Navy',8.431,9.222,.337,5.873,.863)

    # Left entrance, stationary dark side light and the shallow canopy.
    f.shop(.613,2.964,1,0,2.834,'Obsidian','Smoked')
    f.sash(3.539,4.481,.292,2.736,(),'Obsidian')
    f.box('Navy',.203,5.762,3.121,3.249,.062,.712)
    f.box('Alu',.195,5.771,3.075,3.144,.641,.735,True)
    for x in (.317,2.871,5.612):
        f.box('Steel',x-.021,x+.021,3.022,3.115,.061,.697,True)
    f.box('Yellow',4.663,5.857,.861,2.897,.055,.128)
    for j in range(8):
        u=4.663+.149*j
        f.pane('Teal' if j%2 else 'Yellow',u,u+.147,0,.862,.131)

    f.pane('Ochre',5.879,14.299,0,2.991,.066)
    for a,b,material in LOWER:
        f.pane(material,a+.018,b-.018,0,2.927,.109)
        f.box('Yellow',a-.018,a+.018,0,2.951,.074,.159,True)
        f.foot('Curb',a+.021,b-.021,.082,.086,.16,follow=True,accent=True)
    f.box('Yellow',14.213,14.249,0,2.955,.073,.162,True)
    f.box('Yellow',5.886,14.295,2.925,3.006,.077,.172,True)
    # Narrow yellow leaf, short overhead panel and thin recessed frame.
    f.pane('Earth',9.979,10.924,0,2.671,.119)
    f.pane('Yellow',10.033,10.874,0,2.604,.141)
    f.box('Yellow',9.997,10.899,2.701,2.895,.082,.141)
    f.foot('Steel',10.023,10.883,.032,.113,.225,follow=True,accent=True)
    z = f.floor(10.781,.179)
    f.box('Alu',10.762,10.797,z+.833,z+1.371,.131,.204,True)
    for dz in (.893,1.308):
        f.box('Graphite',10.751,10.812,z+dz,z+dz+.036,.125,.213,True)


def leaves(f,x,d,b,height,width,seed):
    for i in range(7):
        sign = -1 if i%2 else 1
        u = x+width*sign*(.316+.039*i)
        z = b+height*(.56+.29*((seed+3*i)%7)/6)
        verts = [f.point(x,-d,b),f.point(u-.042,-d-.082,z-.112),
                 f.point(u,-d-.146,z),f.point(u+.042,-d-.082,z-.112)]
        f.detail(('Leaf1','Leaf2','Leaf3')[(seed+i)%3],verts,[(0,3,2),(0,2,1)])


def planter(f,x,z,j):
    for dx in (-.342,.342):
        f.box('Graphite',x+dx-.023,x+dx+.023,z-.098,z+.21,.064,.449,True)
    f.box('Zinc',x-.495,x+.495,z,z+.361,.106,.469)
    f.box('Steel',x-.508,x+.508,z+.317,z+.389,.104,.491,True)
    f.box('Earth',x-.464,x+.464,z+.367,z+.392,.127,.451,True)
    for i in range(4):
        leaves(f,x-.338+i*.223,.243,z+.386,.249,.19,i+j)


WALL = (1.763,12.554,1.295,1.603)


def screen(f):
    """Estimated boundary treatment inside the frontage, clear of the road."""
    l,r,d,e = WALL
    # The road-height view shows ribs below a brick cap. The left
    # section of the cap continues farther down beside the ivy.
    f.foot('Concrete',l,r,2.213,d,e)
    n = ceil((r-l)/.093)
    for j in range(n):
        x = l+(j+.5)*(r-l)/n
        top=.704 if x<l+2.712 else 2.205
        f.foot('Roof2',x-.014,x+.014,top,e-.01,e+.008,accent=True)
    f.box('Brick',l,l+2.712,.716,2.211,d,e+.026)
    f.box('Brick',l,r,2.194,2.958,d,e)
    f.bond(l,r,2.206,2.951,e+.032)
    f.box('Graphite',l-.008,r+.008,2.936,2.979,d-.026,e+.055,True)
    for j,(centre,length,count) in enumerate(((.661,1.32,3),(1.704,1.525,4),
                                               (2.608,.949,2),(5.943,1.335,4),
                                               (7.159,.722,2),(9.764,.516,2))):
        for shoot in range(count):
            x=l+centre+(shoot-(count-1)/2)*.135
            h=length*(.84+.06*((shoot+j)%5))
            for i in range(1,10):
                u=x+.027*((i*3+j)%5-2)
                z=2.977-i*h/9
                f.box('Leaf1',x-.012,x+.012,z-.044,z+h/9,e+.059,e+.076,True)
                leaves(f,u,e+.074,z-.104,.191,.186,i+j+shoot)


def deep_sash(f,l,r,b,t,cuts=()):
    """Dark window reveal within the unchanged wall, raised brick returns."""
    f.sash(l,r,b,t,cuts)
    for u in (l-.089,r+.089):
        f.box('Clay',u-.041,u+.041,b-.073,t+.084,.043,.249,True)
    f.box('Clay',l-.127,r+.127,t+.062,t+.153,.046,.238,True)
    f.box('Graphite',l-.115,r+.115,b-.092,b-.047,.203,.263,True)


def street_end(f):
    # The plan shows a garden on the southeast, whereas the retained
    # map solid is continuous. Use the solid as a backing only. No cut,
    # re-siting of the south wall, or speculative through access.
    f.pane('Concrete',0,6.264,0,2.222,.076)
    for j in range(49):
        x=.071+.127*j
        f.box('Roof2',x-.012,x+.012,0,2.238,.076,.108,True)
    f.box('Alu',.02,6.281,2.196,2.271,.078,.176)
    f.pane('Shade',6.284,10.419,0,2.247,.074)
    f.box('Clay',6.277,6.565,0,2.374,.067,.184)
    f.box('Graphite',6.281,10.439,2.187,2.316,.085,.238)

    # Small square, low horizontal sash and tall dark recess in 5532.
    # Their relative stations use the short main volume visible at 5538.
    deep_sash(f,1.364,2.512,3.558,4.731)
    deep_sash(f,5.637,7.594,3.279,3.974,(.554,))
    f.box('Graphite',1.022,1.116,3.665,3.879,.048,.202,True)
    f.pane('Obsidian',8.652,10.429,2.339,4.398,.093)
    f.box('Brick',8.527,8.686,2.297,4.541,.057,.323)
    f.box('Concrete',10.121,10.439,2.29,4.402,.078,.354)
    f.box('Graphite',8.536,10.469,4.344,4.457,.082,.364)
    f.box('Steel',8.522,10.451,2.278,2.376,.057,.326)

    # Three milky panels at left. A narrow top edge, the two dividers
    # and thicker piers are distinct. Preserve the original full slab.
    f.pane('Roof2',.045,3.224,5.521,8.332,.085)
    f.box('Concrete',.062,3.25,5.479,5.643,.079,.212)
    for j in range(3):
        u=.124+1.009*j
        f.sheet('Pane2',u+.018,u+.994,5.618,6.668,.219)
    for j in range(4):
        u=.124+1.009*j
        f.box('Alu',u-.018,u+.018,5.601,6.696,.207,.253,True)
    f.box('Alu',.105,3.177,6.657,6.705,.201,.261,True)
    f.box('Clay',3.214,3.316,5.489,8.34,.061,.224)
    deep_sash(f,7.263,9.013,6.167,7.319,(.488,))

    # Short guard glimpsed above the setback in 5532 and 5538. Keep
    # the rest of the east wing unarticulated behind the garden.
    f.box('Graphite',10.436,12.868,4.202,4.297,.036,.194)
    f.box('Steel',10.434,10.49,2.241,4.258,.086,.193,True)
    for z in (4.628,4.938):
        f.box('Alu',10.471,12.851,z,z+.023,.156,.188,True)
    for x in (10.493,11.682,12.83):
        f.box('Steel',x-.015,x+.015,4.257,4.953,.148,.179,True)


def west_garage(g):
    # 1990 sees a broad shadowed bay, a brick upright and a gray door,
    # separated by the weathered metal edge below the flower boxes.
    g.pane('Concrete',0,g.w,0,2.388,.073)
    g.pane('Shade',.356,4.047,0,1.973,.089)
    g.box('Obsidian',.346,.445,0,1.962,.081,.201)
    g.box('Graphite',3.968,4.053,0,1.957,.083,.211)
    g.box('Graphite',.353,4.065,1.894,2.022,.078,.202)
    g.box('Brick',4.063,4.489,0,2.033,.072,.214)
    g.box('Brick',4.427,5.997,1.891,2.032,.072,.208)
    g.pane('Graphite',4.519,5.973,0,1.932,.088)
    g.pane('Roof2',4.577,5.917,0,1.861,.115)
    g.foot('Steel',4.546,5.952,.037,.096,.186,follow=True,accent=True)
    z=g.floor(5.33,.166)
    g.box('Obsidian',5.361,5.402,z+.736,z+1.171,.111,.19,True)
    g.box('Alu',5.705,5.809,z+1.141,z+1.334,.118,.179,True)
    g.box('Alu',0,g.w,2.363,2.436,.087,.18)
    for j,x in enumerate((1.267,2.681,3.989,5.292)):
        g.sash(x-.238,x+.238,3.381,4.357,())
        planter(g,x,3.131,j)
    # The top storey steps back in the photo. Keep the upper solid
    # closed and its material plain, without a new high window grid.
    g.box('Alu',.006,g.w-.006,5.536,5.599,.061,.175)


def villa(walls):
    f,g = walls[5],walls[3]
    assert abs(f.w-18.339)<.003 and abs(g.w-6.282)<.003
    for face in (f,g):
        face.bond(0,face.w,0,8.351)
        face.box('Zinc',0,face.w,8.337,8.449,.037,.149)
    street_end(f)
    west_garage(g)
    screen(f)
