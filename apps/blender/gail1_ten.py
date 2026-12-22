"""Gail 1-ro 10 (rear residence A) and 10-1 (Elysium).

The municipal polygon, registration, plinth and rooftop meshes are retained.
The facing edges are in the project's local horizontal metre frame. Do not
share any trim or signage with B_3888, the other building at no. 10.
"""
from math import ceil, cos, pi, sin

from frontage_grade import Pavement
from gail_houses import remove_old
from lane6_shops import Street


HOUSE, VILLA = KEYS = 'B_3887','B_7650'
HEIGHT = {HOUSE:10.58, VILLA:9.30}
# CCW, so the first edge runs from the left to the right in a road view.
WEST = {
    HOUSE: ((-263.405,560.170),(-263.373,556.247),
            (-264.389,556.247),(-264.304,548.699)),
    VILLA: ((-277.957,542.621),(-278.130,541.232),
            (-278.328,541.257),(-278.600,539.073),
            (-279.791,539.222),(-281.081,539.382),
            (-281.562,535.512),(-282.257,535.599),
            (-282.689,532.126))
}


class Bay(Street):
    def trim_band(self,mat,l,r,b,t,d):
        self.box(mat,l,r,.044,d,b,t)
        # Thin aluminium drip and a darker underside.
        self.box('Alu',l,r,d-.035,d+.009,t-.027,t+.009)
        self.box('Graphite',l,r,d-.063,d+.002,b-.025,b+.008)
        for i in range(1,ceil((r-l)/1.085)):
            s=l+i*(r-l)/ceil((r-l)/1.085)
            self.panel('Steel',s-.005,s+.005,b+.012,t-.031,d+.003,self.trim)

    def granite(self,l,r,t):
        self.lower('Stone',l,r,t-.16,t,.324)
        self.skirt('Graphite',l-.002,r+.002,.139,.337,self.trim)
        for s in (l+.015,r-.025):
            self.panel('Concrete',s,s+.01,.141,t,.327,self.trim)

    def guard(self,l,r,z,top,depth,mat='Obsidian'):
        for y in (z,top):
            self.box(mat,l-.03,r+.03,depth-.023,depth+.026,y-.024,y+.024)
        n=ceil((r-l)/.131)
        for i in range(n+1):
            x=l+(r-l)*i/n
            radius=.019 if i%6==0 or i==n else .009
            self.box(mat,x-radius,x+radius,depth-radius,depth+radius,z-.003,top)
        for x in (l,r):
            self.box(mat,x-.017,x+.017,.176,depth,top-.017,top+.017)
            self.box(mat,x-.019,x+.019,.166,depth,z-.048,z)
            self.box(mat,x-.036,x+.036,depth-.031,depth+.032,z-.108,z+.044)

    def casement(self,l,r,b,t,split,tint='Pane3'):
        """Dark lower opening beneath a larger light, over a projecting sill."""
        self.opening(l,r,b,t,2,(0,),tint,'Obsidian')
        self.box('Graphite',l-.024,r+.024,.131,.219,split-.035,split+.035)
        m=(l+r)*.5
        for i in (0,1):
            x=l+(m-l)*i
            self.panel('Smoked',x+.052,x+m-l-.049,b+.045,split-.033,.151,self.glass)
            for z in (b+.054,split-.079):
                self.box('Steel',x+.064,x+m-l-.066,.15,.195,z,z+.027)
        self.box('Alu',l-.119,r+.119,.105,.405,b-.187,b-.078)
        self.box('Graphite',l-.128,r+.129,.372,.419,b-.187,b-.129)

    def downpipe(self,x,z):
        self.box('Steel',x-.042,x+.042,.133,.224,self.grade(x,.18)-.026,z)
        for j in range(5):
            y=.314+j*(z-.644)/4.
            self.box('Alu',x-.065,x+.065,.064,.241,y,y+.041)

    def light(self,x,z,d):
        # Warm recessed fixture in the timber soffit.
        n=16
        pts=[self.p(x+r*cos(2*pi*j/n),d+r*sin(2*pi*j/n),z)
             for r in (.101,.077) for j in range(n)]
        self.trim('Graphite',pts,[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)])
        self.trim('Light',pts[n:],[(0,i,i+1) for i in range(1,n-1)])

    def base_wall(self,head,top,h,mat):
        # Keep the base solid. A dark recessed plane expresses shadow,
        # with no implied through-road, interior route or parking geometry.
        # Tuck each shadow into the pier returns by 9 mm so it cannot
        # straddle the sharp grade change at the shared inside corner.
        self.skirt('Shade',.009,self.w-.009,head,.041)
        self.trim_band('Stone' if mat=='PearlWhite' else 'Obsidian',
                       0,self.w,head-.008,top,.349)
        self.light_panels(0,self.w,top,h-.101,ceil(self.w/1.134),
                          round((h-top)/.641),mat)
        self.cap(h)


def gail_ten(faces,h):
    # No. 10A is behind no. 10B. From the second camera the neighbouring
    # two-storey building hides the southern end of the left-to-right run.
    left,turn,right=faces
    for f in faces:
        f.base_wall(2.519,3.057,h,'PearlWhite')
        f.trim_band('Concrete',.003,f.w-.003,3.059,3.22,.194)
    for f,x1,x2 in ((left,.007,.374),(left,left.w-.326,left.w-.01),
                   (right,.012,.377),(right,3.35,3.737),(right,right.w-.414,right.w-.015)):
        f.granite(x1,x2,2.533)
    turn.granite(.06,turn.w-.063,2.514)
    # Paired openings above the shaded lower frontage, returning to an
    # asymmetric set of slots. The trailing panel stays neutral where
    # the lower view is blocked by the adjacent building.
    for i,b in enumerate((3.831,6.977)):
        left.opening(.587,3.115,b,b+1.681,2,(1,),'Pane3','Obsidian')
        right.opening(.449,1.957,b+.366,b+1.225,2,(0,),'Smoked','Obsidian')
        for f,l,r,z in ((left,.538,3.162,b),(right,.403,2.001,b+.366)):
            f.box('Concrete',l,r,.042,.264,z-.139,z-.078)
        for f,x in ((left,3.452),(right,2.331)):
            f.box('Steel',x-.044,x+.044,.069,.138,b+1.02,b+1.119)
            f.box('Zinc',x-.014,x+.014,.113,.299,b+1.057,b+1.092)
    right.inset(2.687,4.231,3.255,9.297)
    for l,r in ((2.625,2.792),(4.123,4.306)):
        right.box('Concrete',l,r,.042,.397,3.203,9.327)
        right.box('Frame',l+.018,r-.014,.349,.411,3.251,9.299)
    right.box('Frame',2.673,4.222,.104,.421,9.279,9.409)
    right.panel('Pane3',2.844,4.071,3.403,9.231,.153,right.glass)
    for x in (2.82,3.431,4.095):
        right.box('Obsidian',x-.028,x+.028,.113,.203,3.347,9.231)
    for z in (3.349,4.887,6.249,7.751,9.167):
        right.box('Graphite',2.79,4.121,.121,.206,z,z+.061)
    right.downpipe(right.w-.21,9.541)
    for f in faces:
        # The three bars stay below the existing registered roofline.
        f.box('Alu',0,f.w,.073,.272,h-.956,h-.892)
        for z in (h-.717,h-.424,h-.166):
            f.box('Alu',.018,f.w-.019,.229,.276,z,z+.036)
        n=ceil(f.w/1.251)
        for j in range(n+1):
            x=.041+j*(f.w-.082)/n
            f.box('Steel',x-.017,x+.017,.229,.265,h-.914,h-.128)


# East is one straight municipal wall (vertices 4 -> 3), south to north.
# Stepping the third-storey skin keeps the registered footprint and roof.
EAST = ((-253.208,550.498),(-253.358,559.196))
RELIEF = .26
REAR_BASE = 6.62


def clear_east_windows(f,batches,h):
    """Remove the three illustrative windows and their trims on 3F only."""
    for key,(verts,faces) in list(batches.items()):
        if key[0]!=HOUSE or key[1] not in ('Facade','Trim','Glazing'):
            continue
        cut={i for i,(x,y,z) in enumerate(verts)
             if REAR_BASE<z<h-.25
             for s,d in [f.local(x,y)] if .15<s<f.w-.15 and .025<d<.29}
        kept=[face for face in faces if not cut.issuperset(face)]
        if len(kept)==len(faces):
            continue
        if not kept:
            del batches[key]
            continue
        ids=sorted({i for face in kept for i in face})
        remap={i:j for j,i in enumerate(ids)}
        batches[key]=([verts[i] for i in ids],[tuple(remap[i] for i in face) for face in kept])


def rear_canopy(f,split):
    # Fifteen estimated sheet bays. The straight fixing edge follows the
    # stepped wall, then all the curved sheets share the same outer lip.
    def arch(l,r,seat,rib):
        # For each section store the bottom and top surfaces of the skin.
        thick=.024 if rib else .006
        curve=[(seat,6.853,0.,1.)]
        for i in range(13):
            a=i*pi/24
            u,v=.445*sin(a),.658*cos(a)
            scale=(u*u+v*v)**-.5
            curve.append((.385+.658*sin(a),6.408+.445*cos(a),u*scale,v*scale))
        verts=[f.p(x,d+t*u,z+t*v) for d,z,u,v in curve
               for t in (-thick,thick) for x in (l,r)]
        faces=[(0,2,3,1)]
        for i in range(0,len(verts)-4,4):
            faces.extend(((i,i+1,i+5,i+4),(i+2,i+6,i+7,i+3),
                          (i,i+4,i+6,i+2),(i+1,i+3,i+7,i+5)))
        k=len(verts)-4
        faces.append((k,k+1,k+3,k+2))
        # The shared palette is opaque. Sand approximates the pale brown
        # observed in the translucent panels without changing city materials.
        f.trim('Frame' if rib else 'Sand',verts,faces)
    l,r=.162,f.w-.162
    cuts=[l+(split-l)*i/10 for i in range(10)]+[split+(r-split)*i/5 for i in range(6)]
    for i,x in enumerate(cuts):
        arch(x-.017,x+.017,.299 if i<10 else .039,True)
        if i:
            arch(cuts[i-1]+.016,x-.016,.302 if i<=10 else .042,False)
    f.box('Frame',l-.02,r+.02,1.014,1.072,6.358,6.413)


def gail_ten_east(f,batches,h):
    from copy import copy
    clear_east_windows(f,batches,h)
    assert abs(f.w-8.6993)<.002
    split=f.w*.65
    # Offset only the local cladding frame, never the source object.
    south=copy(f)
    south.x,south.y,_=f.p(0,RELIEF,0)
    for wall,l,r,columns in ((south,0,split,4),(f,split,f.w,2)):
        f.box('Building',l,r,.008,(RELIEF if wall is south else 0)+.052,REAR_BASE,h-.94)
        wall.light_panels(l,r,REAR_BASE,h-.932,columns,5,'PearlWhite')
        wall.box('Alu',l,r,.039,.246,h-.964,h-.903)
        wall.box('Frame',l,r,.009,.084,h-.923,h-.222)
        for z in (h-.717,h-.424,h-.166):
            wall.box('Alu',l,r,.209,.249,z,z+.036)
        n=ceil((r-l)/1.26)
        for j in range(n+1):
            s=l+.036+(r-l-.072)*j/n
            wall.box('Alu',s-.017,s+.017,.212,.247,h-.939,h-.127)
            wall.box('Steel',s-.018,s+.018,.062,.223,h-.442,h-.415)
    # Close the top of the projecting panel against the original coping.
    f.box('Alu',0,split,.022,RELIEF+.089,h-.249,h-.218)
    # Vertical returns and the three bends tying the rail runs together.
    for s in (.002,split-.019):
        f.box('PearlWhite',s,s+.017,.012,RELIEF+.075,REAR_BASE,h-.957)
        f.box('Frame',s,s+.017,.011,RELIEF+.081,h-.916,h-.226)
    for z in (h-.717,h-.424,h-.166):
        f.box('Alu',split-.018,split+.018,.218,RELIEF+.239,z-.001,z+.037)
    f.box('Alu',split-.021,split+.021,.209,RELIEF+.235,h-.969,h-.904)
    # The southern window has two side-by-side lights. The
    # northern opening has one broad upper light over a smaller pane.
    south.window(split-2.085,split-.612,7.771,8.512,2,'Obsidian','Smoked')
    l,r=split+.843,split+1.925
    f.window(l,r,7.082,9.026,1,'Obsidian','Pane3')
    f.box('Obsidian',l-.009,r+.009,.126,.196,7.638,7.705)
    f.panel('Smoked',l+.032,r-.032,7.126,7.636,.149,f.glass)
    rear_canopy(f,split)


def villa(faces,h,sign):
    left,notch,entrance,n1,n2,wing,short,end=faces
    for f in faces:
        f.base_wall(2.173,2.732,h,'Ivory')
        f.box('Graphite',.001,f.w-.001,.081,.235,2.736,2.825)
        # Distinguish the dark parapet rail from the stair-head equipment
        # retained above the unchanged concrete cap.
        if f.w>.29:
            f.guard(.061,f.w-.061,h-.765,h-.175,.236)
    left.lower('Sand',.01,.359,2.05,2.22,.319)
    for i,b in enumerate((3.291,6.197)):
        left.casement(.331,1.124,b+.119,b+1.437,b+.681)
        entrance.casement(.38 if i==0 else .551,1.703 if i==0 else 1.848,
                          b,b+1.692,b+.762)
        n1.opening(.212,.984,b+.422,b+1.603,1,(),'Smoked')
    # The left recessed entrance bears the same name as the upper right wing.
    entrance.shop(.252,entrance.w-.246,2.15,2,1.673,(0,1))
    entrance.lower('Sand',.003,.219,2.095,2.198,.297)
    entrance.lower('Sand',entrance.w-.202,entrance.w-.004,2.095,2.198,.299)
    from fieldwork import lettering
    lettering(sign,lambda s,y,z:entrance.p(s,-y,z),'Elysium','Brass',
              entrance.w*.5,2.459,.384,1.553,.322)
    entrance.box('Blue',.006,.218,.3,.332,1.114,1.335)
    lettering(sign,lambda s,y,z:entrance.p(s,-y,z),'10-1','Frame',
              .112,1.225,.355,.184,.103)
    for f in (n1,n2,wing,short,end):
        f.skirt('Smoked',.015,f.w-.015,2.167,.096,f.glass)
    # Thin gold-clad piers bearing a dark geometric lattice. The unread
    # vertical shop lettering is not inferred from the address directory.
    for f,x in ((n2,n2.w-.226),(wing,.246),(wing,wing.w-.301),(end,end.w-.285)):
        f.lower('Sand',x-.21,x+.21,2.172,2.177,.356)
        f.box('Brass',x-.192,x+.192,.355,.378,.152,2.147)
        f.box('Obsidian',x-.149,x+.149,.378,.401,.385,1.999)
        for a in (x-.134,x-.011,x+.114):
            f.box('Brass',a,a+.021,.401,.417,.412,1.978)
        for j in range(9):
            y=.412+j*.191
            f.box('Brass',x-.135,x+.135,.401,.418,y,y+.019)
    # 2F terrace: a shallow shaded reveal, slatted timber soffit, rail
    # and two downlights, all outside the flat unsurveyed interior.
    wing.inset(.164,wing.w-.164,2.853,5.465)
    wing.window(.338,wing.w-.333,2.969,5.188,3,'Graphite','Smoked',(1,))
    for s in (.147,wing.w-.299):
        wing.box('Ivory',s,s+.151,.126,.574,2.829,5.514)
    wing.box('Bark',.165,wing.w-.165,.119,.681,5.239,5.418)
    for i in range(7):
        d=.131+i*.074
        wing.box('Earth',.189,wing.w-.185,d,d+.068,5.212,5.244)
    for x in (wing.w*.277,wing.w*.723):
        wing.light(x,5.208,.412)
    wing.box('Ivory',.084,wing.w-.081,.09,.677,2.818,2.954)
    wing.guard(.208,wing.w-.21,2.985,4.03,.617)
    for f,l,r in ((wing,.831,wing.w-.992),(end,.375,end.w-.382)):
        f.casement(l,r,5.766,8.157,6.488)
        f.guard(l-.045,r+.045,5.745,6.716,.417)
        f.box('Ivory',l-.11,r+.11,.092,.443,5.528,5.636)
    end.opening(.53,end.w-.66,3.329,5.034,2,(0,),'Pane3','Steel')
    end.box('Ivory',.228,end.w-.228,.084,.284,8.297,8.536)
    lettering(sign,lambda s,y,z:end.p(s,-y,z),'Elysium','Brass',
              end.w*.5,8.418,.317,2.13,.223)
    end.downpipe(end.w-.206,h-.824)


def build(obj,component,h,batches):
    key=obj.name
    assert key in KEYS and obj['floors']==3 and abs(h-HEIGHT[key])<.001
    edges=WEST[key]
    pavement=Pavement(obj)
    walls=[Bay(obj,component,pavement,edge) for edge in zip(edges,edges[1:])]
    for f in walls:
        remove_old(key,f,batches)
    if key==HOUSE:
        gail_ten(walls,h)
        gail_ten_east(Bay(obj,component,pavement,EAST),batches,h)
        obj['profile']='gail10_rear_residence'
    else:
        villa(walls,h,component('Sign'))
        obj['profile']='gail10_elysium'
    obj['front_grade_estimate']=True
