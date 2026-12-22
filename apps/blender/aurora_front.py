"""KOTITI's exterior below the retained double skin.

Use after kotiti_court and elevations.Bay.screen. Z is local to the original
estimated grade. The curtain wall and compressed portal are external studies;
the atrium, title height, shell, equipment and roof meshes remain untouched.
"""
from math import ceil, cos, hypot, pi, sin
from neighbourhood_shops import Front
from frontage_grade import Pavement

KEY='B_12091'
# EN coordinates copied from the GIS bottom ring. Assert the association
# with each wall index before editing any finish.
ENDS={49:((-527.918,660.084),(-588.908,643.854)),
      75:((-591.176,639.597),(-575.631,581.389)),
      27:((-508.030,578.017),(-495.563,649.157)),
      50:((-551.091,582.845),(-528.171,573.684)),
      55:((-572.191,579.140),(-557.110,583.043))}
SOFFIT=31/6*.82-.32


def supports():
    """A pier on each fifth original fin axis. Keep the loading lane clear."""
    for k in (49,75,27):
        a,b=ENDS[k]
        w=hypot(b[0]-a[0],b[1]-a[1])
        n=round(w/1.57)
        for i in range(1,n,5):
            if k==27 and i>=n-5:continue
            yield k,w*i/n,.602,.29,False
    yield 50,3.328,1.418,.681,True
    yield 50,12.677,.783,.401,True
    yield 50,21.652,.783,.401,True
    yield 55,1.575,.761,.391,True
    yield 55,8.62,.761,.391,True


def rim(x,d,r,rounded):
    if not rounded:
        return [(x-r,d+r),(x+r,d+r),(x+r,d-r),(x-r,d-r)]
    return [(x+r*cos(i*pi/12),d-r*sin(i*pi/12)) for i in range(24)]


def obstacles():
    out=[]
    for k,x,d,r,c in supports():
        a,b=ENDS[k]
        w=hypot(b[0]-a[0],b[1]-a[1])
        u,v=(b[0]-a[0])/w,(b[1]-a[1])/w
        out.append([[round(a[0]+s*u+t*v,4),round(a[1]+s*v-t*u,4)]
                    for s,t in rim(x,d,r,c)])
    for k,l,r,d,e in ((55,11.,15.42,.055,1.401),(50,6.927,22.749,.041,1.353)):
        a,b=ENDS[k]
        w=hypot(b[0]-a[0],b[1]-a[1])
        u,v=(b[0]-a[0])/w,(b[1]-a[1])/w
        out.append([[round(a[0]+s*u+t*v,4),round(a[1]+s*v-t*u,4)]
                    for s,t in ((l,e),(r,e),(r,d),(l,d))])
    return out


def remove_old_base(batches):
    # Restrict the replacement to the old ground glazing, spandrel and feet.
    # The white and aqua blades begin above the cutting plane. Full-height
    # back panels, upper trims and the independent courtyard layers remain.
    for slot,(v,fs) in list(batches.items()):
        if slot[0]!=KEY or slot[1] not in {'Facade','Elevation','Trim','Glazing'}:continue
        def retain(face):
            levels=[v[i][2] for i in face]
            top=max(levels)
            return top>5.0 or (min(levels)>SOFFIT-.005 and top>=4.0)
        keep=[f for f in fs if retain(f)]
        if len(keep)==len(fs):continue
        if not keep:
            del batches[slot]
            continue
        used=sorted({i for f in keep for i in f})
        index={i:j for j,i in enumerate(used)}
        batches[slot]=([v[i] for i in used],[tuple(index[i] for i in f) for f in keep])


class Wall(Front):
    def pier(self,x,d,r,rounded):
        def course(m,r0,b,t):
            q=rim(x,d,r0,rounded)
            n=len(q)
            pts=[self.point(u,-v,self.floor(u,v)-.034 if z is None else z)
                 for z in (b,t) for u,v in q]
            faces=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
            self.trim(m,pts,faces)
        course('Frame',r,None,SOFFIT+.046)
        base=self.floor(x,d)
        course('Steel',r+.012,None,base+.159)
        for z in (base+.168,1.236,2.61,SOFFIT-.152):
            course('Concrete',r+.004,z,z+.012)
        course('PearlWhite',r+.018,SOFFIT-.073,SOFFIT-.004)

    def lobby(self,l,r,glass='Pane3'):
        if r-l<.1:return
        n=max(1,round((r-l)/1.56))
        step=(r-l)/n
        self.pane('Shade',l,r,0,SOFFIT,.052)
        for j in range(n):
            a,b=l+j*step,l+(j+1)*step
            self.pane(glass if j%4 else 'Smoked',a+.016,b-.016,0,SOFFIT-.051,.119)
            self.foot('Alu',a,b,.084,.113,.191,follow=True,accent=True)
            self.box('Steel',a-.023,a+.023,0,SOFFIT,.098,.214)
            self.box('Alu',a+.024,b-.022,2.339,2.385,.123,.18)
            self.box('Frame',a+.033,b-.035,SOFFIT-.071,SOFFIT-.024,.093,.22,True)
        self.box('Steel',r-.023,r+.023,0,SOFFIT,.098,.217)

    def soffit(self,l,r,d):
        self.box('PearlWhite',l,r,SOFFIT-.078,SOFFIT+.024,.04,d)
        n=ceil((r-l)/.155)
        for j in range(n):
            u=l+(j+.5)*(r-l)/n
            self.box('Alu',u-.016,u+.016,SOFFIT-.167,SOFFIT-.073,.081,d-.042,True)
            if j%14==5:
                for m,radius,z in (('Steel',.054,.107),('Light',.043,.111)):
                    circle=[self.point(u+.076+radius*cos(k*pi/6),-d*.55-radius*sin(k*pi/6),
                                       SOFFIT-z) for k in range(12)]
                    self.detail(m,circle,[(0,k,k+1) for k in range(1,11)])
        self.box('Frame',l,r,SOFFIT-.163,SOFFIT+.105,d-.049,d+.031,True)

    def gate(self):
        # The lettering is on the eastern vehicle entrance. No through-road
        # or footpath is inferred from the dark opening.
        gate=self.w-8.61
        l,r=gate-3.031,gate+3.031
        self.lobby(0,l)
        self.lobby(r,self.w)
        self.pane('Obsidian',l,r,0,SOFFIT,.122)
        for a in (l,r):
            self.box('Graphite',a-.091,a+.091,0,SOFFIT,.081,.627)
            self.box('Steel',a-.126,a+.124,0,1.292,.603,.639,True)
        self.box('Obsidian',l,r,2.828,SOFFIT,.091,.637)
        self.text('GATE 2','Frame',gate,3.375,.699,2.36,.497)
        self.soffit(l,r,1.353)

    def west(self):
        """June west view: left-hand louvres and passage, right-hand glazing.

        Along GIS edge 75→71 local X increases towards the south, i.e.
        viewer's right looking east. Keep the existing upper KOTITI screen,
        pier plan and walking solids. Only the outside face is visible.
        """
        # The quarter-point seen in the photo falls between the second and
        # third piers. The through route and destination cannot be resolved.
        l,r=10.441,16.672
        self.lobby(0,l,'Smoked')
        self.pane('Obsidian',l,r,0,SOFFIT,.078)
        for x in (l,r):
            self.box('Graphite',x-.084,x+.084,0,SOFFIT,.051,.347)
            self.box('Steel',x-.091,x+.091,0,.207,.081,.354,True)
        self.box('Obsidian',l-.082,r+.082,2.837,SOFFIT,.089,.352)
        self.box('Steel',l+.084,r-.084,2.816,2.839,.107,.344,True)

        # Shadowed aluminium grille above the left bays. The blades have
        # two folded faces; the narrow outer lips catch the daylight.
        left,right=2.132,9.038
        self.box('Shade',left,right,2.459,3.811,.126,.232)
        for x in (left,(left+right)/2,right):
            self.box('Graphite',x-.029,x+.029,2.453,3.819,.228,.344,True)
        for j in range(13):
            z=2.487+.101*j
            points=[self.point(x,-d,h) for x in (left+.029,right-.029)
                    for d,h in ((.239,z+.074),(.321,z+.028),(.321,z))]
            self.detail('Alu',points,[(1,4,3,0),(2,5,4,1)])

        # Black curtain grid and the visible portion of a glazed entrance.
        # Set the threshold on the actual cross-slope; do not invent a sign.
        door_l,door_r=53.472,55.814
        for a,b in ((r,door_l),(door_r,self.w)):
            self.lobby(a,b,'Smoked')
            for z in (1.147,2.317,3.189):
                self.box('Obsidian',a,b,z,z+.049,.189,.232,True)
            bays=max(1,round((b-a)/1.56))
            for i in range(bays+1):
                x=a+(b-a)*i/bays
                self.box('Obsidian',max(a,x-.028),min(b,x+.028),0,SOFFIT-.031,.211,.244,True)
        self.shop(door_l,door_r,1,0,SOFFIT-.04,'Obsidian','Pane3')
        for x in (door_l,door_r):
            self.box('Graphite',x-.057,x+.057,0,SOFFIT,.236,.286,True)

    def portal(self):
        # The actual south portico continues under the building. Model the
        # exposed soffit, piers and glass without cutting a path into the shell.
        self.lobby(0,6.865,'Smoked')
        self.lobby(6.865,self.w,'Teal')
        self.soffit(0,6.865,2.641)
        self.soffit(6.865,self.w,1.387)
        self.pane('Shade',.063,2.44,0,SOFFIT-.221,.246)
        self.pane('Obsidian',.102,2.38,0,2.753,.254)
        for side in (6.917,11.167,15.427):
            self.box('Frame',side,side+.038,0,SOFFIT-.047,.121,.319)
        # Raised edge behind the glass guard. This is above pavement,
        # so it is separate from the street-level curtain wall.
        self.box('Concrete',6.927,22.749,0,.031,.041,1.353)
        self.box('Steel',6.95,22.718,.027,.113,1.232,1.321,True)
        for j in range(11):
            x=6.982+j*1.425
            self.pane('Pane2',x,x+1.406,.091,1.043,1.278)
            self.box('Alu',x-.025,x+.012,.047,1.108,1.239,1.312,True)
        self.box('Steel',6.948,22.663,1.035,1.114,1.221,1.329,True)

    def entrance_steps(self):
        l,r=11.,15.42
        z=max(self.floor(x,1.401) for x in self.run(l,r))
        for j in range(3):
            a=.055+j*.448
            b=a+.448
            t=z+.176*(3-j)
            self.foot('Concrete',l,r,t,a,b)
            self.box('Curb',l-.002,r+.002,t,t+.019,a,b+.002,True)
            self.box('Steel',l+.034,r-.033,t+.017,t+.022,b-.045,b-.03,True)

    def return_fin(self,x,phase):
        """Continue the existing twisted white/blue screen around a bend."""
        pts=[]
        for j in range(25):
            z=SOFFIT+.32+(31-SOFFIT-.32)*j/24
            angle=1.06*sin(2*pi*j/24+.47*sin(phase))**5
            for a,b in ((-.078,-.486),(.078,-.486),(.078,.486),(-.078,.486)):
                pts.append(self.point(x+a*cos(angle)-b*sin(angle),-.911+a*sin(angle)+b*cos(angle),z))
        for side in range(4):
            k=(side+1)%4
            self.detail('Aqua' if side==1 else 'Frame',pts,
                        [(a+side,a+k,a+4+k,a+4+side) for a in range(0,96,4)])

    def return_wall(self,offset):
        w=self.w
        self.pane('Steel',0,w,SOFFIT,30.93,.061)
        self.box('Stone',0,w,SOFFIT,SOFFIT+.32,.108,1.352)
        for i in range(1,6):
            z=i*31/6
            self.pane('Pane3',0,w,z-.791,z+4.511,.198)
            self.pane('Concrete',0,w,z+4.511,z+5.122,.235)
            for a in (.478,.784,1.026):
                self.pane('Steel',0,w,z+a,z+a+.043,.366)
        for j in range(ceil((offset-.63)/1.57),ceil((offset+w-.63)/1.57)):
            self.return_fin(.63+j*1.57-offset,j*.17)


def build(obj,component,h,batches):
    assert obj.name==KEY and abs(h-31)<.001 and obj['floors']==6
    assert abs(obj['court_visual_floor_m']-.4)<.001
    mesh=obj.data
    coords=[tuple(v.co) for v in mesh.vertices]
    edges={f.vertices[0]:f.vertices[1] for f in mesh.polygons
           if len(f.vertices)==4 and max(coords[v][2] for v in f.vertices[:2])<.01}
    assert len(edges)==49
    for k,ab in ENDS.items():
        for i,(x,y) in zip((k,edges[k]),ab):
            assert hypot(coords[i][0]+obj.location.x-x,coords[i][1]+obj.location.y-y)<.002
    remove_old_base(batches)
    paving=Pavement(obj)
    offset=0.
    i=49
    for _ in range(len(edges)):
        f=Wall(coords[i],coords[edges[i]],obj,component,paving)
        # Keep the courtyard's material batches separate from new street details.
        f.detail=component('Elevation')
        if i==27:
            f.gate()
        elif i==75:
            f.west()
        elif i==50:
            f.portal()
        else:
            f.lobby(0,f.w,'Smoked' if i==49 else 'Pane3')
            if i==55:
                f.soffit(0,f.w,1.408)
                f.entrance_steps()
            elif i in (95,97,51):
                f.soffit(0,f.w,2.069)
        if i not in (49,75,27):
            f.return_wall(offset)
            offset+=f.w
        else:
            offset=0.
        for k,x,d,r,c in supports():
            if k==i:f.pier(x,d,r,c)
        i=edges[i]
    assert i==49
    obj['profile']='aurora_square'
    obj['frontage_estimate']=True
