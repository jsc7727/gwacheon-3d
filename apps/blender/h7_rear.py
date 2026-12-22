"""H7 Palace, June 2026 return views. Extend the previous west-side study.

Keep the separately reviewed shop, surveyed plinth and original roof.
X follows the wall to the right in each photograph. Positive d faces out.
No edits to the EG assembly or to the shared Front class.
"""
from math import hypot

from frontage_grade import Pavement
import neighbourhood_shops as prior

H7,EG=prior.H7,prior.EG
KEYS=(H7,EG)
# Ordered coordinates in the existing GIS footprint. Some collinear
# intermediate corners do not change the existing building shell.
EAST=((494.785,375.747),(494.769,394.045))
SOUTH=((488.818,375.742),EAST[0])
CHILLER=(.378,1.491,.187,.614)
FIRST_END=7.329
SECOND_END=11.534


class ShopSkin(prior.Front):
    """Low eastern fittings use a shallow relief inside the road boundary.

    The actual road polygon comes within 48 mm of the fixed building ring.
    Do not turn the display cabinet into a free-standing obstruction. Upper
    cladding, awnings and signage are built in a separate, ordinary frame.
    """
    def point(self,x,y,z):
        return super().point(x,y*.068,z)


def awning(f,l,r,mat):
    """Angled canvas over the glazing, valance, drip and folding arms."""
    f.box('Obsidian',l,r,3.497,3.613,.089,.314,True)
    f.detail(mat,[f.point(x,-d,z) for x,d,z in
                  ((l,.996,3.109),(r,.996,3.109),(r,.217,3.579),(l,.217,3.579))])
    f.box(mat,l,r,2.854,3.117,.965,1.002,True)
    f.box('Steel',l,r,2.848,2.882,.958,1.016,True)
    for x in (l+.063,r-.063):
        f.box('Graphite',x-.033,x+.033,3.027,3.081,.163,.991,True)
        f.detail('Steel',[f.point(x,-d,z) for d,z in
                  ((.221,3.522),(.228,3.588),(.972,3.141),(.955,3.068))])


def chiller(f):
    # Show the visible cabinet without inventing a brand or interior stock.
    l,r,d,e=CHILLER
    b=max(f.floor(x,y) for x in (l,r) for y in (d,e))+.085
    f.foot('Steel',l+.039,r-.039,b+.087,d+.033,e-.014,accent=True)
    f.box('Frame',l,r,b,b+1.984,d,e-.054,True)
    f.box('Shade',l+.052,r-.052,b+.208,b+1.723,e-.061,e-.021,True)
    for x in (l+.057,(l+r)*.5,r-.057):
        f.box('Alu',x-.016,x+.016,b+.194,b+1.759,e-.043,e,True)
    for j in range(6):
        z=b+.231+.287*j
        f.box('Zinc',l+.068,r-.068,z,z+.022,e-.045,e-.004,True)
    f.vent(l+.074,r-.074,b+.039,b+.18)


def upper_base(f,h):
    f.facing('PearlWhite',.715,4.509,h-.89,1.31)
    f.course('Curb',4.51,.085,.223)
    f.course('Zinc',h-.921,.11,.226)
    f.pane('Stone',0,f.w,h-.833,h-.17,.094)
    f.course('PearlWhite',h-.216,.198,.166)
    f.course('Zinc',h-.041,.065,.189)


def east(f,h,skin):
    """The eastern street frontage runs from the CU corner to the north."""
    w=f.w
    l,r=FIRST_END,SECOND_END
    skin.pane('Concrete',0,w,0,4.57,.046)
    for a,b,n,door in ((.097,l-.126,6,3),(l+.104,r-.102,3,1),(r+.113,w-.194,5,3)):
        skin.shop(a,b,n,door,3.692,'Graphite','Pane0' if a<1 else 'Smoked')
    for x in (l,r):
        skin.box('Concrete',x-.087,x+.087,0,4.53,.062,.264,True)
    for j in range(6):
        if j==3:continue
        x=.097+j*(l-.223)/6
        t=x+(l-.223)/6
        skin.pane('Blind',x+.038,t-.038,0,.847,.151)
        skin.pane('Violet',x+.038,t-.038,.829,.866,.158)
        skin.pane('Lime',x+.038,t-.038,.878,.908,.158)
    # No text is assigned to the middle or northern units. Their letters
    # could not be read reliably in the panorama.
    f.box('Violet',-.01,l-.012,3.67,4.55,.112,.704,True)
    f.box('Frame',.273,1.781,3.844,4.377,.702,.735,True)
    f.box('Lime',.306,1.749,3.868,4.345,.728,.746,True)
    f.box('Lime',3.69,l-.135,3.858,4.385,.703,.734,True)
    f.text('Nice to','Violet',1.031,4.11,.773,1.134,.284)
    f.text('CU','Frame',2.742,4.113,.78,1.526,.662)
    f.box('Clay',l+.012,r-.039,3.669,4.522,.069,.356,True)
    f.box('Obsidian',r+.016,w-.096,3.663,4.53,.082,.417,True)
    awning(f,.071,l-.053,'Graphite')
    awning(f,l+.053,r-.058,'Ochre')
    awning(f,r+.054,w-.163,'Obsidian')
    chiller(skin)
    upper_base(f,h)
    # Six vertical stacks, including two wider window heads. Sash
    # positions and physical widths are fitted to this 18.298 m wall.
    for z in (4.56,8.74):
        for a,b,base,top,n in ((.961,1.774,.953,2.814,1),
                               (2.362,5.183,.725,3.017,3),
                               (5.909,6.719,1.036,2.78,1),
                               (8.14,9.238,1.491,2.791,1),
                               (10.632,13.881,.732,3.005,3),
                               (15.595,16.833,1.402,2.759,2)):
            f.glazed(a,b,z+base,z+top,n,accent='Graphite')
    f.glazed(.194,1.614,13.884,15.79,2,accent='Graphite')
    f.glazed(3.933,4.632,14.458,15.463,1,accent='Graphite')
    # A dark return depicts the offset at the upper middle. Occupancy of
    # the space behind it and actual depth are unverified.
    f.pane('Shade',6.146,9.721,12.957,16.753,.076)
    f.box('Concrete',6.128,6.316,12.953,16.788,.071,.409,True)
    f.box('PearlWhite',9.697,9.927,12.953,16.764,.062,.469,True)
    f.box('Frame',6.138,9.925,12.847,13.015,.063,.452,True)
    f.glazed(10.891,13.455,13.756,15.911,2,accent='Graphite')
    f.glazed(15.309,16.861,14.008,15.851,2,accent='Graphite')
    f.stem(w-.203,4.55,h-.96)


def south(f,h):
    w=f.w
    f.pane('Building',0,w,0,4.561,.057)
    f.shop(.121,w-.112,4,None,3.651)
    f.box('Graphite',-.024,w+.032,3.593,3.744,.104,.727,True)
    f.box('Violet',-.03,w+.053,3.724,4.531,.114,.501,True)
    f.box('Lime',.12,1.842,3.894,4.357,.493,.537,True)
    f.box('Lime',3.931,w-.131,3.894,4.357,.493,.537,True)
    f.text('CU','Frame',2.879,4.113,.596,1.434,.637)
    # Mitre across the corner between the two boxes on 25–24 and 24–21.
    f.box('Violet',w-.012,w+.706,3.724,4.53,-.017,.503,True)
    upper_base(f,h)
    for z in (4.56,8.74):
        f.glazed(2.006,3.149,z+1.37,z+2.715,1,accent='Graphite')
    f.glazed(.532,1.369,13.528,16.18,1,accent='Graphite')
    f.glazed(3.11,5.502,13.95,15.935,2,accent='Graphite')
    # Only the visible fascia varies in height. Do not reshape the
    # cadastral solid or the previously modelled flat roof and dark panel.
    f.detail('Frame',[f.point(x,-.238,z) for x,z in
                      ((0,h-1.344),(w,h-.828),(w,h-.277),(0,h-.277))])
    f.detail('Zinc',[f.point(x,-.254,z) for x,z in
                     ((0,h-1.399),(w,h-.883),(w,h-.828),(0,h-1.344))])


def build(obj,component,h,batches):
    if obj.name==EG:
        return prior.build(obj,component,h,batches)
    assert obj.name==H7 and int(obj['floors'])==4 and abs(h-18.205)<.001
    v=[tuple(q.co) for q in obj.data.vertices]
    for i,(x,y) in zip((24,21,25),(*EAST,SOUTH[0])):
        assert hypot(v[i][0]+obj.location.x-x,v[i][1]+obj.location.y-y)<.002
    for slot in list(batches):
        if slot[0]==H7 and slot[1] in ('Facade','Trim','Glazing','Entry','Equipment','Sign','Detail'):
            del batches[slot]
    terrain=Pavement(obj)
    ids=(24,21,20,17,16,10,7,5,4)
    assert all(abs(v[i][2])<.001 for i in ids)
    for a,b,side in zip(ids,ids[1:]+ids[:1],('east','north','left','return','core','return','right','corner','south')):
        if side=='east':
            east(prior.Front(v[a],v[b],obj,component,terrain),h,
                 ShopSkin(v[a],v[b],obj,component,terrain))
        elif side=='south':
            # Retain the western 4–25 extension beside the south-west
            # chamfer. Separate it from the measured 25–24 sight line.
            step=prior.Front(v[a],v[25],obj,component,terrain)
            step.pane('Building',0,step.w,0,h,.071)
            step.shop(.071,step.w-.042,2,None,3.635)
            step.box('Violet',-.014,step.w+.014,3.724,4.53,.114,.483,True)
            south(prior.Front(v[25],v[b],obj,component,terrain),h)
        else:
            prior.Front(v[a],v[b],obj,component,terrain).dwelling(side,h)
    prior._h7_cap(obj,component,v,h)
    obj['profile']='h7_palace'
    obj['street_walls']=4
