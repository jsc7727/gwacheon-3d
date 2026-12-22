"""Gail-ro 15-9 and Gail 1-ro 14. Drafts of the two visible street walls.

Use the existing building body, plinth, roof and side walls. The axes below
are directed ground edges from the municipal building layer in local ENU.
"""
from math import ceil

from frontage_grade import Pavement
from gail_fronts import Wall


BEIGE = 'B_10191'
GREY = 'B_3844'
EDGES = {
    BEIGE: ((3.231,418.279),(-7.256,411.719)),
    GREY: ((-274.845,598.909),(-274.68,588.836)),
}


def remove_old(key, w, batches):
    """Remove only faces of the old street-facing cladding."""
    for k,(pts,faces) in list(batches.items()):
        if k[0]!=key or k[1] not in ('Facade','Trim','Glazing'):
            continue
        margin=.162 if k[1:] == ('Trim','Concrete') else .002
        cut={i for i,(x,y,z) in enumerate(pts)
             for s,d in [w.local(x,y)] if -margin<s<w.w+margin and .009<d<.59}
        kept=[f for f in faces if not cut.issuperset(f)]
        if len(kept)==len(faces):
            continue
        if not kept:
            del batches[k]
            continue
        ids=sorted({i for f in kept for i in f})
        remap={i:j for j,i in enumerate(ids)}
        batches[k]=([pts[i] for i in ids],[tuple(remap[i] for i in f) for f in kept])


class Front(Wall):
    def grade(self,s,d):
        return self.surface(*self.p(s,d,0)[:2],clip=False)

    def pier(self,mat,l,r,t,d):
        """Cap the exposed sides of a pier, down to each sampled corner."""
        self.skirt(mat,l,r,t,d,self.trim)
        for s,rev in ((l,False),(r,True)):
            pts=[self.p(s,v,self.grade(s,v)-.022) for v in (.013,d)]
            pts.extend(self.p(s,v,t) for v in (d,.013))
            self.trim(mat,pts[::-1] if rev else pts)
        self.box(mat,l,r,.013,d,t,t+.016)

    def window(self,l,r,b,t,n,edge='Steel',glass='Pane3',vents=()):
        """Recessed dark reveals, sills and independent frame elements."""
        self.panel('Shade',l,r,b,t,.12)
        step=(r-l)/n
        for i in range(n):
            a=l+i*step
            end=a+step
            self.panel(glass,a+.028,end-.028,b+.034,t-.039,.141,self.glass)
            if i in vents:
                for s in (a+.038,end-.071):
                    self.box(edge,s,s+.033,.147,.184,b+.041,t-.041)
                for z in (b+.042,t-.08):
                    self.box(edge,a+.071,end-.071,.147,.185,z,z+.035)
                self.box('Alu',end-.111,end-.087,.178,.213,b+.39,b+.52)
        for i in range(n+1):
            s=l+i*step
            self.box(edge,s-.028,s+.028,.083,.203,b,t)
        self.box(edge,l-.028,r+.028,.094,.209,t-.041,t+.038)
        self.box(edge,l-.038,r+.038,.088,.237,b-.054,b+.037)
        self.box('Alu',l-.04,r+.04,.218,.245,b-.071,b-.042)

    def shop(self,l,r,t,n,transom,doors=(),edge='Obsidian'):
        """Keep the store's horizontal head and sample the slope at the sill."""
        step=(r-l)/n
        for i in range(n):
            a=l+i*step
            end=a+step
            self.skirt('Pane3' if i not in doors else 'Smoked',a,end,transom,.153,self.glass)
            self.panel('Pane1',a,end,transom,t,.152,self.glass)
            if i in doors:
                left=a+.06 if i-1 in doors else end-.088
                z=self.grade(.5*(a+end),.187)
                for b in (z+.811,z+1.39):
                    self.box('Alu',left,left+.029,.152,.251,b,b+.03)
                self.box('Steel',left,left+.03,.232,.276,z+.81,z+1.421)
                self.box('Alu',a+.058,a+.212,.157,.222,transom-.125,transom-.042)
        for i in range(n+1):
            x=l+i*step
            self.pier(edge,x-.028,x+.028,t,.214)
        for z in (t-.035,transom):
            self.box(edge,l-.034,r+.034,.115,.225,z-.042,z+.04)
        # Follow the ground including the lower caps of the door rails.
        for i in range(n):
            a=l+i*step+.028
            end=l+(i+1)*step-.028
            count=ceil((end-a)/.145)
            pts=[]
            for j in range(count+1):
                s=a+(end-a)*j/count
                z=self.grade(s,.196)
                pts.extend((self.p(s,.196,z-.021),self.p(s,.196,z+.068)))
            self.trim(edge,pts,[(i,i+2,i+3,i+1) for i in range(0,2*count,2)])

    def brick(self,l,r,b,t):
        # A tight staggered running bond. Keep the mortar distinct from
        # the polyhaven surface relief when the wall is viewed obliquely.
        self.panel('Sand',l,r,b,t,.083)
        for row in range(1,int((t-b)/.079)+1):
            z=b+.079*row
            if z+.006>=t:
                break
            self.panel('Ivory',l,r,z,z+.006,.088,self.trim)
            x=l+(.113 if row%2 else .224)
            while x+.007<r:
                self.panel('Ivory',x,x+.007,z+.006,min(z+.079,t),.088,self.trim)
                x+=.224

    def stone(self,l,r,b,t,columns,rows):
        # Recessed seams and a slightly different colour in adjoining blocks.
        self.panel('Graphite',l,r,b,t,.082)
        for i in range(columns):
            a=l+i*(r-l)/columns
            u=a+(r-l)/columns
            for j in range(rows):
                z=b+j*(t-b)/rows
                v=z+(t-b)/rows
                mat='Stone' if (i*3+j*11)%7 in (0,4) else 'Concrete'
                self.panel(mat,a+.005,u-.005,z+.005,v-.005,.093+.003*((i+j)%3))


def build(obj,component,h,batches):
    key=obj.name
    assert obj['floors']==3 and abs(h-{BEIGE:10.35,GREY:9.71}[key])<.002,key
    w=Front(obj,component,Pavement(obj),EDGES[key])
    w.sign=component('Sign')
    remove_old(key,w,batches)
    if key==BEIGE:
        beige(w,h)
        obj['profile']='gail_northwest_brick'
    else:
        grey(w,h)
        obj['profile']='gail_west_stone'
    obj['front_grade_estimate']=True


def rail(w,l,r,b,depth,top=.89):
    for z in (.087,top):
        w.box('Steel',l,r,depth-.016,depth+.024,b+z,b+z+.044)
    n=ceil((r-l)/.136)
    for i in range(n+1):
        x=l+i*(r-l)/n
        s=.017 if i in (0,n) else .009
        w.box('Graphite',x-s,x+s,depth-.012,depth+.017,b,b+top)


def doorsign(w,submit,text,x,z,d,width,height):
    from fieldwork import lettering
    lettering(submit,lambda s,v,h:w.p(s,-v,h),text,'Frame',x,z,d,width,height)


def beige(w,h):
    # Preserve the roof and its height. A projecting second-floor frame
    # gives a relative setback at the third floor. No extra storey.
    W=w.w
    w.skirt('Sand',0,W,3.06,.068)
    w.brick(0,W,3.06,h-.11)
    w.box('Alu',0,W,.028,.217,h-.109,h-.025)
    # Stair glazing, doors and thin canopy at the left-hand side.
    w.shop(.18,2.202,2.29,2,1.924,(0,1))
    w.pier('Ivory',.002,.146,2.3,.307)
    w.pier('Ivory',2.235,2.89,3.06,.359)
    w.box('Frame',.072,2.673,.081,1.045,2.283,2.388)
    w.box('Alu',.064,2.683,1.022,1.075,2.317,2.39)
    for i in range(3):
        a=.294+i*.743
        w.box('Alu',a,a+.024,.134,.999,2.231,2.291)
    w.window(.24,2.131,2.411,9.98,2,'Graphite','Pane0')
    for z in (3.008,4.633,6.065,7.7,9.136):
        w.box('Graphite',.225,2.157,.15,.216,z,z+.042)
    w.box('Sand',.024,.205,0,.298,2.39,h-.032)
    w.box('Sand',2.191,2.848,0,.285,3.06,h-.044)
    w.box('Zinc',.012,2.866,.031,.356,h-.145,h-.005)
    for i in range(22):
        w.panel('Ivory',2.19,2.847,3.12+i*.32,3.127+i*.32,.289,w.trim)
    # Dark ground-level bays on either side of the painted central pier.
    for l,r in ((2.931,7.328),(7.768,W-.238)):
        w.shop(l,r,2.715,4,1.998)
    w.pier('Frame',7.36,7.735,2.72,.298)
    w.pier('Sand',W-.201,W,3.115,.292)
    w.box('Ivory',2.851,W,.047,.384,2.74,3.65)
    w.box('Obsidian',2.928,6.752,.381,.472,2.813,3.511)
    doorsign(w,w.sign,'ITEMSHOP',4.579,3.163,.519,2.903,.428)
    # Horizontal curtain wall. Dark upper spandrel and brick header
    # have separate depths so the shadow stays coherent at grazing views.
    w.box('Shade',2.874,W,.039,.288,3.63,6.278)
    w.box('Alu',2.874,W,.257,.418,3.643,3.737)
    w.box('Sand',2.863,W,.256,.438,6.245,6.815)
    for j in range(6):
        w.panel('Ivory',2.866,W,6.291+j*.08,6.298+j*.08,.442,w.trim)
    l,r=2.916,W-.064
    step=(r-l)/11
    for i in range(11):
        a=l+i*step
        w.panel('Pane0' if i%3 else 'Pane3',a,a+step,3.721,6.254,.316,w.glass)
    for i in range(12):
        s=l+i*step
        w.box('Steel',s-.021,s+.021,.276,.375,3.708,6.266)
    for z in (3.705,6.237):
        w.box('Steel',l,r,.274,.383,z,z+.03)
    for l,r,n in ((3.255,6.419,3),(7.024,7.663,1),(8.335,W-.433,3)):
        w.window(l,r,7.028,9.339,n,'Steel','Pane1',(0,))
        w.box('Alu',l-.075,r+.075,.128,.417,6.938,7.007)
        rail(w,l-.045,r+.045,7.005,.368)
    rail(w,2.937,W-.05,h-.773,.242,.697)
    # Low stripe guard along the right storefront. Treat the inferred
    # base as a physical obstacle, separately from the entrance.
    for x in (8.342,10.112,11.882):
        z=w.grade(x,1.095)
        w.box('Yellow',x-.05,x+.05,1.045,1.145,z-.036,.074)
        w.box('Graphite',x-.07,x+.07,1.022,1.167,z-.027,z+.079)
    for i in range(16):
        x=8.28+i*.23
        w.box('Yellow' if i%2==0 else 'Obsidian',x,x+.23,1.036,1.155,.073,.173)


def grey(w,h):
    W=w.w
    w.skirt('Concrete',0,W,2.934,.074)
    w.stone(0,W,2.934,h-.45,8,22)
    w.pier('Concrete',0,.486,2.942,.323)
    w.pier('Stone',3.326,3.521,2.944,.263)
    w.pier('Concrete',W-.304,W,2.933,.297)
    w.shop(.515,3.29,2.671,3,1.94)
    w.shop(3.553,W-.336,2.673,6,1.944,(2,3),'Alu')
    w.box('Frame',.48,W-.296,.104,.315,2.68,2.926)
    w.box('Obsidian',.069,.432,.318,.354,1.128,1.419)
    doorsign(w,w.sign,'14',.247,1.265,.392,.231,.139)
    for i in range(2):
        b=3.536+i*3.045
        for l,r,n in ((.771,4.141,3),(4.783,5.286,1),(5.927,W-.779,3)):
            t=b+1.834
            w.window(l,r,b,t,n,'Graphite','Pane3',(n-1,))
            if n>1:
                w.box('Graphite',l,r,.136,.204,b+.707,b+.762)
            w.box('Concrete',l-.117,r+.117,.074,.334,b-.198,b-.075)
            w.box('Stone',l-.116,r+.116,.243,.334,b-.229,b-.194)
            w.box('Concrete',l-.131,r+.131,.044,.347,t+.06,t+.223)
            w.box('Stone',l-.132,r+.132,.252,.35,t+.032,t+.062)
    w.box('Concrete',-.037,W+.033,.05,.412,h-.465,h-.057)
    w.box('Stone',-.036,W+.041,.287,.427,h-.503,h-.463)
    w.box('Alu',-.043,W+.047,.056,.445,h-.063,h-.017)
    # Two shallow runs across the door bay. This is an estimated external
    # deck. Do not claim an interior walking route or a surveyed threshold.
    l,r=3.422,W-.257
    level=max(w.grade(l+(r-l)*i/20,d) for i in range(21) for d in (.251,1.266))+.092
    for top,back,front in ((level,.213,1.265),(level+.126,.217,.873)):
        n=ceil((front-back)/.137)
        width=(front-back)/n
        for i in range(n):
            d=back+i*width
            w.box('Bark' if i%3 else 'Earth',l,r,d,d+width-.005,top-.039,top)
        if top==level:
            w.skirt('Bark',l,r,top-.038,front-.007,w.trim)
            for s in (l,r):
                pts=[w.p(s,d,w.grade(s,d)-.032) for d in (back,front)]
                pts.extend(w.p(s,d,top-.038) for d in (front,back))
                w.trim('Bark',pts[::-1] if s==r else pts)
        else:
            w.box('Bark',l,r,back,front-.006,level-.002,top-.038)
