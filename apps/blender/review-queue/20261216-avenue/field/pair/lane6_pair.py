"""Opposite sides of Gwacheon-daero 6-gil at nos. 75 and 74.

Use the existing registry bodies including the ridge cuts. Only the visible
facade layers are replaced. Signs come from observed facades only.
All detailing dimensions are visual fits in the local ENU metre frame.
"""
from math import ceil, cos, pi, sin

from frontage_grade import Pavement
from lane6_shops import Street


JYP, PALE = KEYS = 'B_12891','B_13032'
# Oriented ground edges, from left to right in the corresponding view.
# At no. 75 combine 39->30->29 on the recessed end, not across the notch.
EDGES = {
    JYP: (
        ((53.077,-184.493),(57.422,-176.352)),
        ((57.422,-176.352),(55.226,-175.180)),
        ((55.226,-175.180),(56.506,-172.782)),
        ((45.869,-183.963),(49.024,-185.646)),
        ((42.697,-180.441),(46.363,-182.397)),
        ((50.890,-183.326),(53.077,-184.493)),
    ),
    PALE: (
        ((69.267,-179.794),(63.578,-190.497)),
        ((63.578,-190.497),(74.796,-196.460)),
        ((80.485,-185.757),(69.267,-179.794)),
    )
}
UNITS = (2.66,3.914)


def clear(key,walls,batches):
    """Mask by complete finite faces, allowing for old caps and rails."""
    for name,(pts,faces) in list(batches.items()):
        if name[0]!=key or name[1] not in ('Facade','Trim','Glazing'):
            continue
        margin=.163 if name[1:] == ('Trim','Concrete') else .007
        masks=[]
        for x,y,_ in pts:
            mask=0
            for i,w in enumerate(walls):
                s,d=w.local(x,y)
                if -margin<=s<=w.w+margin and .007<d<.583:
                    mask|=1<<i
            masks.append(mask)
        retained=[]
        for face in faces:
            common=masks[face[0]]
            for i in face[1:]:
                common&=masks[i]
            if not common:
                retained.append(face)
        if not retained:
            del batches[name]
        elif len(retained)!=len(faces):
            ids=sorted({i for f in retained for i in f})
            remap={j:i for i,j in enumerate(ids)}
            batches[name]=([pts[i] for i in ids],[tuple(remap[i] for i in f) for f in retained])


class Face(Street):
    def label(self,body,mat,x,z,d,width,height):
        from fieldwork import lettering
        lettering(self.sign,lambda s,v,h:self.p(s,-v,h),body,mat,x,z,d,width,height)

    def crown(self,mat,low,edge):
        # The roof does not follow the simplified projected gables. Terminate
        # each strip at the current roof vertex heights, never above them.
        for (a,z),(b,t) in zip(self.top,self.top[1:]):
            if b-a<.002:
                continue
            self.skin(mat,[self.p(x,.053,h) for x,h in
                           ((a,low),(b,low),(b,t-.043),(a,z-.043))])
            self.slope(edge,a,b,.017,.233,z-.025,t-.025,.173)
            self.slope('Alu',a,b,.219,.247,z-.157,t-.157,.021)
            self.slope('Zinc',a,b,.224,.261,z-.014,t-.014,.038)

    def stone(self,l,r,t,d=.179):
        self.pier('Stone',l,r,t,d)
        for i in range(1,ceil(t/.714)):
            z=i*t/ceil(t/.714)
            self.panel('Obsidian',l,r,z,z+.008,d+.004,self.trim)

    def brick(self,l,r,b,t):
        # Alternating short and long grey faces over a dark mortar bed.
        self.panel('Stone',l,r,b,t,.061)
        rows=ceil((t-b)/.101)
        for i in range(rows):
            z=b+(t-b)*i/rows
            h=(t-b)/rows
            count=ceil((r-l)/.306)
            for j in range(count+1):
                left=l+(j-.5*(i%2))*(r-l)/count
                x=max(l,left+.004)
                y=min(r,left+(r-l)/count-.004)
                if y-x<.018:
                    continue
                m=(i*47+j*31+i*j*7)%23
                mat=('Concrete' if m<13 else 'Stone' if m<17 else
                     'DarkBrick' if m<19 else 'Building' if m==19 else 'Concrete')
                self.panel(mat,x,y,z+.004,z+h-.004,.071+m%3*.001)

    def drainage(self,x,mat,b,t,r=.049,d=.148):
        n=14
        def ring(z,rad):
            return [self.p(x+rad*cos(i*2*pi/n),d+rad*sin(i*2*pi/n),z) for i in range(n)]
        def tube(lo,hi,rad,material):
            self.trim(material,ring(lo,rad)+ring(hi,rad),
                      [(i,n+i,n+(i+1)%n,(i+1)%n) for i in range(n)])
        tube(b,t,r,mat)
        for i in range(ceil((t-b)/1.873)):
            z=b+.122+i*1.873
            if z+.046<t:
                tube(z,z+.046,r+.012,'Steel' if mat=='Obsidian' else 'Alu')
                self.box('Steel',x-.036,x+.036,.04,d-.016,z,z+.032)
        tube(b-.018,b+.058,r+.013,mat)

    def guard(self,l,r,z,top,d,finish='Obsidian'):
        n=ceil((r-l)/.138)
        for i in range(n+1):
            x=l+i*(r-l)/n
            a=.018 if i%6==0 or i==n else .009
            self.box(finish,x-a,x+a,d-a,d+a,z,top)
        for y in (z,top):
            self.box(finish,l-.027,r+.027,d-.023,d+.023,y-.019,y+.019)
            for x in (l,r):
                self.box(finish,x-.02,x+.02,.069,d,y-.02,y+.02)
                self.box('Steel',x-.049,x+.049,.059,.093,y-.057,y+.051)

    def tall(self,l,r,b,t,n=2):
        self.opening(l,r,b,t,n,(0,),'Pane3','Obsidian')
        self.box('Steel',l-.126,r+.126,.083,.292,b-.128,b-.046)
        self.guard(l-.094,r+.094,b+.091,b+1.118,.314)
        self.box('Graphite',l,r,.116,.202,b+.49,b+.538)

    def parking(self,l,r,top):
        # A shadow surface on the solid body, with no through-route.
        self.skirt('Shade',l,r,top,.051)
        for x in (l,r-.313):
            self.stone(x,x+.313,top,.214)
            self.box('Steel',x+.023,x+.29,.212,.222,.071,.197)
        self.box('Graphite',l,r,.06,.231,top-.237,top)
        for i in range(3):
            self.box('Obsidian',l+.295,r-.296,.171,.234,top-.232+i*.062,top-.209+i*.062)

    def band(self,z):
        self.box('Concrete',.004,self.w-.004,.029,.144,z-.266,z)
        self.box('Zinc',0,self.w,.109,.166,z-.263,z-.224)
        self.box('Alu',.003,self.w-.003,.133,.177,z-.041,z+.004)
        n=ceil(self.w/.974)
        for i in range(1,n):
            x=self.w*i/n
            self.panel('Steel',x-.004,x+.004,z-.219,z-.042,.146,self.trim)

    def white(self,t):
        self.crown('Frame',t-.006,'PearlWhite')
        n=round(self.w/.814)
        self.light_panels(.001,self.w-.001,3.198,t,n,round((t-3.198)/(self.w/n)))
        for i in range(1,n):
            x=self.w*i/n
            top=self.height(x)-.195
            if top>t:
                self.panel('Concrete',x-.006,x+.006,t,top,.057,self.trim)
        self.band(13.244)

    def flue(self,x,z):
        self.box('Zinc',x-.111,x+.111,.079,.138,z-.094,z+.114)
        for rad,depth,mat in ((.088,.254,'Alu'),(.064,.258,'Shade')):
            ring=[self.p(x+rad*cos(j*pi/10),depth,z+rad*sin(j*pi/10)) for j in range(20)]
            self.trim(mat,ring,[(0,j,j+1) for j in range(1,19)])
        for j in range(4):
            a=z-.044+j*.027
            self.box('Steel',x-.049,x+.049,.256,.269,a,a+.009)
        self.box('Alu',x-.102,x+.102,.122,.262,z+.067,z+.114)
        for a in (x-.082,x+.071):
            self.box('Steel',a,a+.011,.136,.249,z-.067,z+.067)


def jyp(walls):
    front,turn,gable,wing,back,side=walls
    for w in walls:
        w.crown('Stone' if w in (gable,wing) else 'DarkBrick',11.573,'Graphite')
    # Grey brick frontage. The single high window stays over the broad blank
    # section, while only the two middle storeys have projecting grille rails.
    front.brick(.001,front.w-.001,3.071,11.574)
    front.opening(.439,2.012,9.616,10.903,2,(1,),'Smoked','Graphite')
    front.drainage(2.341,'Obsidian',front.grade(2.341,.148)+.085,front.height(2.341)-.191)
    for z in (3.297,6.212):
        front.tall(2.912,5.291,z,z+2.405)
    for i,z in enumerate((3.928,6.843,9.758)):
        front.opening(5.998,8.644,z,z+1.293,2,(i%2,),'Pane0','Graphite')
        front.box('Concrete',5.887,8.758,.065,.251,z-.177,z-.077)
    sand_street(front)
    # Return into the recessed end rather than bridging across the corner.
    turn.brick(.005,turn.w-.005,3.12,11.574)
    turn.stone(.012,turn.w-.017,3.132)
    gable.stone(.004,.27,3.084)
    gable.stone(gable.w-.451,gable.w-.005,3.084)
    gable.shop(.29,gable.w-.469,2.551,2,2.017,(0,1))
    gable.box('Stone',.005,gable.w-.005,.081,.445,2.555,3.118)
    gable.box('Obsidian',.003,gable.w-.003,.063,.492,3.104,3.154)
    gable.box('Obsidian',gable.w-.417,gable.w-.024,.179,.201,1.315,1.567)
    gable.label('75','Frame',gable.w-.22,1.421,.211,.263,.126)
    gable.light_panels(.003,gable.w-.004,3.068,11.574,3,10,'Stone')
    gable.inset(.425,gable.w-.425,3.146,12.804)
    gable.panel('Smoked',.471,gable.w-.471,3.176,12.726,.146,gable.glass)
    for x in (.459,gable.w*.5,gable.w-.46):
        gable.box('Obsidian',x-.028,x+.028,.131,.214,3.156,12.818)
    for z in (3.175,5.538,5.926,8.447,8.854,11.302,12.739):
        gable.box('Graphite',.437,gable.w-.438,.119,.208,z,z+.056)
    # The sloping cap follows the original right-end gable, including its crest.
    for x in (.138,gable.w-.138):
        gable.box('Obsidian',x-.028,x+.028,.061,.117,3.059,gable.height(x)-.207)
    back.parking(.001,back.w-.001,3.09)
    back.brick(.004,back.w-.004,3.088,11.574)
    side.stone(.005,.547,3.084)
    side.stone(side.w-.318,side.w-.009,3.084)
    side.stone(.548,side.w-.319,.036)
    side.window(.574,side.w-.347,.036,3.031,1,'Obsidian','Smoked')
    for z in (3.928,6.843):
        side.opening(.229,1.728,z,z+1.293,2,(0,),'Smoked','Graphite')
    side.brick(.004,side.w-.004,3.083,11.574)
    sand_entry(wing)
    wing.light_panels(.002,wing.w-.002,3.089,11.574,4,11,'Stone')
    for z in (3.337,6.221,9.106):
        wing.tall(.499,wing.w-.503,z,min(z+2.181,10.898))
    wing.guard(.212,wing.w-.208,11.083,11.791,.274)
    wing.box('Steel',.123,wing.w-.121,.071,.296,11.014,11.115)


def condenser(w,x):
    # Grounded supports and casing on the north side, well back from the road.
    for a in (x-.337,x+.307):
        w.pier('Concrete',a,a+.084,.219,.398)
    w.box('Alu',x-.484,x+.484,.06,.403,.227,.897)
    w.box('Frame',x-.493,x+.493,.052,.419,.897,.924)
    w.box('Zinc',x+.241,x+.459,.402,.421,.254,.871)
    for i in range(17):
        h=.314+i*.03
        w.panel('Steel',x+.259,x+.442,h,h+.009,.424,w.trim)
    centre=x-.112
    def p(i,r,d):
        return w.p(centre+r*cos(i*pi/16),d,.557+r*sin(i*pi/16))
    w.trim('Shade',[p(i,.298,.414)for i in range(32)],[(0,i,i+1)for i in range(1,31)])
    for i in range(7):
        j=i*32/7
        w.trim('Steel',[p(a,r,.42) for a,r in ((j,.057),(j+1,.262),(j+4,.256),(j+2,.066))])
    for r in (.101,.165,.228,.283):
        vs=[p(i,h,.434) for i in range(32) for h in (r,r+.008)]
        w.trim('Alu',vs,[(i,i+1,(i+3)%64,(i+2)%64) for i in range(0,64,2)])
    for x1 in (-.147,0,.147):
        w.box('Frame',centre+x1-.005,centre+x1+.005,.425,.442,.32,.793)


def pale(walls):
    front,south,north=walls
    for w in walls:
        w.white(13.563)
    # The pipe and dividing column are right of centre. The long stone
    # wall has no exposed floor band between apartments.
    mid=7.221
    for i,z in enumerate((3.691,6.951,10.211)):
        for x in (3.019,10.279):
            front.opening(x-.918,x+.918,z+.836,z+2.122,2,(i%2,),'Pane3','Steel')
        for x in ((6.397,8.061) if i<2 else (4.846,6.397,8.061)):
            front.opening(x-.318,x+.318,z+.801,z+2.084,1,(),'Smoked','Graphite')
            front.box('Steel',x-.317,x+.317,.139,.209,z+1.334,z+1.392)
            front.flue(x,z+2.31)
        if i<2:
            for x in (mid-.136,mid+.266):
                front.box('Alu',x-.042,x+.042,.068,.462,z+2.251,z+2.331)
                front.box('Steel',x-.032,x+.032,.462,.471,z+2.262,z+2.319)
    for x in (.619,mid,11.628):
        front.drainage(x,'Frame',2.932,front.height(x)-.203,.047,.231)
    # 74, two distinct glazed entrances and a shaded bay. No temporary
    # letting posters or telephone numbers are modelled.
    front.lower('PearlWhite',.004,.919,2.878,2.924,.184)
    front.box('Alu',.079,.526,.183,.21,.846,1.161)
    front.label('74','Graphite',.303,1.042,.219,.222,.154)
    front.shop(.951,2.158,2.914,1,1.971,(0,))
    front.lower('PearlWhite',2.191,6.999,.175,.172,.181)
    front.window(2.22,6.962,.194,2.854,5,'Obsidian','Pane3')
    front.box('Obsidian',2.193,6.996,.136,.209,2.316,2.363)
    front.lower('PearlWhite',7.001,7.481,2.878,2.922,.226)
    front.shop(7.512,8.556,2.914,1,2.045,(0,),'Steel')
    front.shop(8.592,9.223,2.914,1,2.331,(),'Steel')
    front.skirt('Shade',9.253,11.572,2.93,.046)
    front.lower('PearlWhite',11.571,front.w-.004,2.883,2.925,.212)
    for w in walls:
        w.light_panels(.003,w.w-.003,2.918,4.138,14,2,'Building',.116)
        w.box('Graphite',.003,w.w-.003,.095,.203,4.128,4.153)
        w.box('Alu',.004,w.w-.004,.094,.226,2.879,2.927)
    for w in (south,north):
        x=w.w/2
        for z in (3.694,6.955):
            w.tall(x-1.437,x+1.437,z+.595,z+2.449,2)
            for offset in (-4.167,4.167):
                w.opening(x+offset-.624,x+offset+.624,z+.662,z+2.06,2,(1,),'Pane0','Steel')
    # The street corner is open in the June view. It is relief cladding
    # only, never a cut in the GIS solid or a walkable parking entrance.
    south.skirt('Shade',.006,1.226,2.913,.067)
    south.shop(1.256,4.772,2.894,4,2.352,(),'Steel')
    for l,r in ((4.802,5.459),(5.46,9.424),(9.427,9.983)):
        south.lower('PearlWhite',l,r,2.834,2.913,.184)
    south.skirt('Shade',9.987,south.w-.005,2.919,.067)
    south.box('Zinc',7.451,7.839,.178,.201,1.079,1.539)
    # Horizontal off-white brick at the high SW corner.
    south.panel('Concrete',.005,2.15,4.156,10.019,.096)
    for row in range(43):
        z=4.161+row*.136
        for j in range(7):
            a=(j-.5*(row%2))*.363
            l,r=max(.007,a+.004),min(2.149,a+.359)
            if r-l>.012:
                south.panel('Frame' if (j+3*row)%5 else 'Building',l,r,z,z+.127,.109)
    north.lower('PearlWhite',.004,7.449,2.857,2.914,.127)
    north.lower('PearlWhite',7.453,11.847,.247,.258,.172)
    north.window(7.488,11.818,.275,2.819,4,'Steel','Pane3')
    north.lower('PearlWhite',11.852,north.w-.005,2.861,2.914,.17)
    north.opening(3.348,3.949,10.785,12.132,1,(),'Smoked')
    north.opening(5.631,7.084,11.438,12.106,2,(),'Smoked')
    north.opening(9.838,11.091,10.734,12.106,2,(1,),'Pane0')
    north.opening(5.702,6.974,13.547,14.193,2,(),'Smoked')
    south.inset(2.417,10.29,10.041,12.928)
    south.opening(3.068,9.637,10.242,12.706,5,(1,3),'Pane3','Graphite')
    south.box('PearlWhite',2.288,10.419,.051,.39,9.991,10.172)
    for depth,top in ((.258,11.139),(.384,11.332)):
        south.guard(2.461,10.248,10.179,top,depth)
    for x in UNITS:
        condenser(north,x)
    # The photographed gable is a trim line within the existing uneven roof.
    peak=min(north.height(north.w/2)-.202,14.792)
    for a,b,lo,hi in ((.119,north.w/2,13.041,peak),(north.w/2,north.w-.119,peak,13.041)):
        north.slope('Frame',a,b,.061,.263,lo,hi,.155)
        north.slope('Steel',a,b,.215,.285,lo,hi,.035)


def build(obj,component,h,batches):
    k=obj.name
    assert k in KEYS and obj['floors']==4
    assert abs(h-(14.9 if k==JYP else 16.875))<.001
    pavement=Pavement(obj)
    walls=[Face(obj,component,pavement,edge)for edge in EDGES[k]]
    for wall in walls:
        wall.sign=component('Sign')
    clear(k,walls,batches)
    if k==JYP:
        jyp(walls)
        obj['profile']='lane6_75_grey_brick'
    else:
        pale(walls)
        obj['profile']='lane6_74_square_panels'
    obj['front_grade_estimate']=True


def sand_entry(w):
    """Southwest projecting bay, 9 → 8. Keep both leaves on this wall."""
    w.stone(.003,.487,2.448)
    w.stone(2.574,w.w-.004,2.448)
    # Broad left leaf, narrower right leaf, fixed sidelight. Only the two
    # paired leaves share a transom. No through-door in the solid mesh.
    w.shop(.508,2.552,2.447,1,1.804,(),edge='Obsidian')
    w.pier('Obsidian',1.982,2.036,2.447,.214)
    w.pier('Obsidian',1.454,1.526,1.784,.214)
    for x in (1.383,1.596):
        for z in (.021,.949):
            w.box('Steel',x-.013,x+.013,.152,.263,z,z+.027)
        w.box('Obsidian',x-.015,x+.015,.245,.278,-.027,1.012)
    w.label('샌드로그','Frame',.978,1.057,.161,.392,.086)
    # Horizontal soffit and fascia below the 2F grille. 3.10 × .61 m lightbox.
    w.box('Stone',.004,w.w-.004,.041,.519,2.459,3.103)
    w.box('Zinc',.029,w.w-.031,.128,.516,2.434,2.461)
    for i in range(1,6):
        s=i*w.w/6
        w.box('Steel',s-.006,s+.006,.184,.514,2.428,2.437)
    for r,z,mat in ((.117,2.425,'Steel'),(.098,2.418,'Light')):
        w.trim(mat,[w.p(1.281+r*cos(i*pi/12),.353+r*sin(i*pi/12),z)
                    for i in range(24)],[(0,i,i+1) for i in range(1,23)])
    c=w.w/2
    w.box('Frame',c-1.55,c+1.55,.506,.661,2.476,3.086)
    for z in (2.47,3.063):
        w.box('Alu',c-1.565,c+1.565,.548,.689,z,z+.029)
    for x in (c-1.565,c+1.536):
        w.box('Alu',x,x+.029,.548,.689,2.499,3.063)
    w.label('SAND.LOG','Green',c-.466,2.783,.676,1.866,.326)
    w.label('SANDWICH','Green',c+.91,2.873,.671,.827,.124)
    w.label('COFFEE','Green',c+.814,2.692,.671,.635,.124)


def sand_street(w):
    """Southeast wall, 36 → 35. Single leaf, glazed sill and striped fabric."""
    w.skirt('Shade',.001,1.566,3.087,.048)
    w.stone(1.568,2.267,3.078)
    w.stone(2.418,3.468,3.078)
    w.skirt('Stone',2.265,2.42,3.078,.082)
    w.shop(3.492,4.554,2.965,1,1.886,(0,))
    w.label('샌드로그','Frame',4.018,1.112,.161,.421,.087)
    w.stone(4.585,8.284,.014)
    w.stone(8.283,w.w-.004,3.078)
    w.window(4.605,8.26,.034,2.989,1,'Obsidian','Smoked')
    w.box('Obsidian',5.592,5.642,.117,.211,.038,2.989)
    w.box('Zinc',4.572,8.294,.174,.269,-.044,.022)
    w.label('SANDLOG','Frame',6.916,1.618,.155,1.536,.234)
    w.label('SANDWICH / SALAD / COFFEE','Frame',6.916,1.376,.151,1.958,.103)
    w.box('Steel',.004,w.w-.004,.055,.204,3.013,3.077)
    # Sloped cloth and plumb valance share the same stripe boundaries.
    # The fascia is above the door head. Braces do not reach the pavement.
    l,r=2.558,w.w-.099
    w.box('Alu',l-.059,r+.062,.072,.353,3.036,3.141)
    w.box('Graphite',l-.038,r+.039,.194,.333,2.969,3.045)
    for x in (l+.107,r-.107):
        w.box('Steel',x-.028,x+.028,.088,.267,2.745,3.031)
        w.box('Alu',x-.022,x+.022,.209,1.14,2.563,2.601)
        w.box('Steel',x-.029,x+.029,.216,.266,2.585,2.795)
    w.box('Alu',l-.019,r+.019,1.108,1.181,2.554,2.611)
    n=51
    for j in range(n):
        a,b=l+(r-l)*j/n,l+(r-l)*(j+1)/n
        mat='Green' if j%2==0 else 'Frame'
        pts=[w.p(x,d,z) for x,d,z in ((a,1.193,2.614),(b,1.193,2.614),
                                       (b,.29,3.053),(a,.29,3.053))]
        # Give the fabric a shaded underside, visible from the pavement
        # even if a viewer culls back faces. The short ends close the hem.
        hem=[w.p(x,d,z) for x,d,z in ((a,1.182,2.601),(b,1.182,2.601),
                                       (b,.29,3.035),(a,.29,3.035))]
        w.trim(mat,pts)
        w.trim(mat,hem[::-1])
        if j==0:
            w.trim(mat,[pts[0],pts[3],hem[3],hem[0]])
        if j==n-1:
            w.trim(mat,[pts[2],pts[1],hem[1],hem[2]])
        w.panel(mat,a,b,2.36,2.614,1.193,w.trim)
        w.trim(mat,[w.p(a,1.182,2.36),hem[0],hem[1],w.p(b,1.182,2.36)])
        w.trim(mat,[w.p(a,1.182,2.36),w.p(b,1.182,2.36),
                    w.p(b,1.193,2.36),w.p(a,1.193,2.36)])
    w.label('샌드로그','Obsidian',r-.722,2.482,1.204,.865,.161)
