"""Gwacheon-daero 6na-gil 149 and 150. Local ENU metres.

The original body, roof, roof trim and shop sign are independent of this pass.
The store lettering and its violet carrier stay in Sign_Frame and Detail_Violet.
"""
from math import ceil, cos, pi, sin

from frontage_grade import Pavement
from lane6_shops import Street


MOKHA, CORNER = KEYS = 'B_12473','B_13151'
NORTH = ((156.593,-195.113),(146.853,-189.824))
EAST = ((149.193,-208.742),NORTH[0])
# The middle station on 18->15->14 is collinear to sub-millimetre precision.
SOUTH = ((155.204,-177.246),(161.003,-180.347))
BEVEL = (SOUTH[1],(164.926,-179.161))
RETURN = (BEVEL[1],(170.860,-168.065))


def replace_panels(key,walls,batches,h):
    """Filter complete faces, never mutate the proven sign or rooftop groups."""
    for group,(verts,faces) in list(batches.items()):
        if group[0]!=key or group[1] not in ('Facade','Trim','Glazing'):
            continue
        masks=[]
        for x,y,z in verts:
            flag=0
            roof_edge=group[1:] == ('Trim','Frame') and (abs(z-h+.22)<.001 or abs(z-h-.10)<.001)
            for i,w in enumerate(walls):
                u,d=w.local(x,y)
                if -.003<u<w.w+.003 and .007<d<.566 and not roof_edge:
                    flag|=1<<i
            masks.append(flag)
        retained=[]
        for f in faces:
            same=masks[f[0]]
            for v in f[1:]:
                same&=masks[v]
            if not same:
                retained.append(f)
        if not retained:
            del batches[group]
        elif len(retained)<len(faces):
            indices=sorted({i for f in retained for i in f})
            remap={v:i for i,v in enumerate(indices)}
            batches[group]=([verts[i] for i in indices],[tuple(remap[v] for v in f) for f in retained])


class Face(Street):
    def plinth(self,l,r,top,d=.22,mat='Stone'):
        self.pier(mat,l,r,top,d)
        for i in range(1,ceil(top/.648)):
            z=top*i/ceil(top/.648)
            self.panel('Zinc',l,r,z,z+.007,d+.003,self.trim)
        self.skirt('Graphite',l+.004,r-.004,.152,d+.014,self.trim)

    def bands(self,low,high,vertical=False):
        """Long narrow courses or vertically laid brick. Keep the joint count
        independent of glazing bays, including the short diagonal plane."""
        self.panel('WhiteBrick' if not vertical else 'Sand',0,self.w,low,high,.053)
        span=self.w if vertical else high-low
        n=ceil(span/(.108 if vertical else .087))
        for i in range(1,n):
            x=span*i/n
            if vertical:
                self.panel('Frame',x-.013,x+.013,low,high,.062,self.trim)
                self.panel('Concrete',x+.013,x+.018,low,high,.064,self.trim)
            else:
                self.panel('Concrete',0,self.w,low+x,low+x+.006,.061,self.trim)
            length=(high-low if vertical else self.w)
            pitch=.569 if vertical else .549
            for j in range(int(length/pitch)+1):
                a=(j+.5*(i%2))*pitch
                if a+.018>=length or a<.003:
                    continue
                if vertical:
                    self.panel('Concrete',x-span/n+.009,x-.012,low+a,low+a+.006,.064,self.trim)
                else:
                    self.panel('Concrete',a,a+.006,low+x-span/n+.006,low+x,.061,self.trim)

    def guard(self,l,r,b,t,d=.331):
        # Edge tint and aluminium shoes let the window remain visible in
        # the district's opaque shared glass palette.
        self.box('Graphite',l-.04,r+.04,.079,d+.038,b-.076,b+.009)
        self.box('Alu',l-.04,r+.04,d-.018,d+.044,b-.022,b+.033)
        n=ceil((r-l)/.801)
        for i in range(n):
            x=l+(r-l)*i/n
            u=l+(r-l)*(i+1)/n
            self.panel('Pane1',x+.009,u-.009,b+.038,b+.131,d,self.glass)
            for s in (x+.012,u-.012):
                self.box('Pane2',s-.008,s+.008,d-.015,d+.014,b+.042,t)
                self.box('Steel',s-.021,s+.021,d-.022,d+.023,b,b+.093)
            self.panel('Pane2',x+.008,u-.008,t-.037,t,d+.006,self.glass)
        self.box('Zinc',l-.025,r+.025,d-.026,d+.031,t-.007,t+.023)
        for s in (l,r):
            self.box('Steel',s-.015,s+.015,.132,d,t-.018,t+.028)

    def louvers(self,l,r,b,t,depth):
        n=11
        for i in range(n):
            x=l+(r-l)*(i+.5)/n
            self.box('Obsidian',x-.029,x+.029,.154,depth,b,t)
            self.box('Graphite',x-.012,x+.012,depth-.008,depth+.005,b+.01,t-.01)
        for z in (b,t-.056):
            self.box('Steel',l,r,.114,depth-.03,z,z+.056)

    def arch(self,x,z,r,b):
        self.panel('Pane3',x-r,x+r,b,z,.153,self.glass)
        arc=lambda i,rad,d:self.p(x+rad*cos(i*pi/28),d,z+rad*sin(i*pi/28))
        for i in range(28):
            self.glass('Pane3',[self.p(x,.153,z),arc(i,r,.153),arc(i+1,r,.153)])
            for mat,a,c,d in (('Obsidian',r,r+.069,.197),('Concrete',r+.069,r+.152,.101)):
                self.trim(mat,[arc(i,a,d),arc(i,c,d),arc(i+1,c,d),arc(i+1,a,d)])
            self.trim('Graphite',[arc(i,r,.151),arc(i,r,.197),arc(i+1,r,.197),arc(i+1,r,.151)])
        for a in (x-r-.069,x+r):
            self.box('Obsidian',a,a+.069,.068,.201,b,z)
        self.box('Steel',x-r-.084,x+r+.084,.087,.242,b-.079,b)
        if r>.55:
            self.box('Obsidian',x-.023,x+.023,.134,.199,b,z+r)
        # Dark inner soffits are visible on the photographed narrow lights.
        for a in (x-r-.068,x+r):
            self.box('Graphite',a,a+.066,.105,.18,b,z)


def frontage(w):
    # The old violet board and lettering were authored at z=4.06..4.99.
    # Retain both meshes and use the same frame below and above them.
    w.bands(4.062,18.419)
    w.plinth(.005,1.026,4.059,.27,'Concrete')
    w.shop(1.046,w.w*.5+.177,4.031,3,2.973,(1,),'Graphite')
    w.box('Steel',1.009,w.w*.5+.207,.146,.244,1.596,1.664)
    w.box('Alu',.012,w.w*.526,.078,.693,3.987,4.061)
    for z,mat in ((1.381,'Lime'),(1.413,'Blue')):
        w.panel(mat,1.089,w.w*.5+.15,z,z+.032,.162,w.trim)
    # The shaded bay is an elevation only. It does not open the GIS wall.
    w.skirt('Shade',w.w*.526,w.w-.005,4.063,.05)
    for x in (5.806,8.413):
        w.plinth(x,x+.362,4.079,.324,'Frame')
    w.box('Frame',5.824,w.w-.002,.057,.35,3.784,4.087)
    w.box('Concrete',5.833,w.w-.004,.073,.38,3.745,3.794)
    for row in (1,2):
        base=(4.592,8.386)[row-1]
        for rel,width in ((.198,1.22),(.5,2.11),(.788,1.6)):
            x=w.w*rel
            l,r=x-width/2,x+width/2
            w.opening(l,r,base+.81,base+3.57,2,(1,),'Pane3','Obsidian')
            w.box('Steel',l-.094,r+.094,.078,.247,base+.643,base+.748)
            if rel==.5:
                w.guard(l-.11,r+.11,base+.834,base+1.981)
            else:
                w.box('Obsidian',l,l+width*.49,.149,.208,base+1.947,base+2.005)
                for u in (l-.042,r):
                    w.box('Graphite',u,u+.042,.081,.229,base+.779,base+3.586)
    x=w.w/2
    w.opening(x-3.98,x-1.88,13.932,14.498,1,(),'Smoked','Obsidian')
    w.arch(x+.678,15.408,.452,13.902)
    w.opening(x+1.97,x+4.12,13.012,15.763,3,(1,),'Pane3','Obsidian')
    for a in (x+1.97,x+3.435):
        w.box('Graphite',a,a+.683,.112,.227,14.118,14.169)
    # The photo shows a small capped return above the low horizontal
    # parapet. Fit its outline entirely under the retained title height.
    w.box('Graphite',.001,w.w-.001,.063,.218,16.846,16.92)
    w.box('Zinc',2.042,4.894,.081,.224,16.92,17.922)
    w.trim('Zinc',[w.p(u,.224,t) for u,t in ((2.042,17.921),(4.894,17.921),(3.468,18.383))])
    for i in range(1,10):
        u=2.042+.2852*i
        t=18.382-abs(u-3.468)*.323
        w.box('Steel',u-.008,u+.008,.221,.245,16.941,t)
    for a,b,lo,hi in ((2.042,3.468,17.929,18.39),(3.468,4.894,18.39,17.929)):
        w.slope('Obsidian',a,b,.092,.262,lo,hi,.053)
    # Partial upper arch seen just above the copings.
    c=3.468
    pts=[w.p(c,.254,16.943)]
    pts+=[w.p(c+.369*cos(i*pi/24),.254,16.943+.401*sin(i*pi/24)) for i in range(25)]
    w.glass('Shade',pts,[(0,i+1,i+2) for i in range(24)])


def cu_return(w,component):
    from fieldwork import lettering
    from architecture import block
    sign=component('Sign')
    carrier=component('Elevation')
    frame=lambda s,y,z:w.p(s,-y,z)
    # Use different groups for all new faces to avoid replacing the
    # preserved north sign when keep_meshes() substitutes its source.
    w.bands(4.066,18.418)
    # In 8045 only the far storefront bay carries a long violet band;
    # the part facing the intersection is open glazing up to the lintel.
    w.plinth(.006,.412,4.064,.249,'Concrete')
    w.shop(.444,7.581,4.063,6,2.942,(),'Obsidian')
    w.plinth(7.596,8.077,4.044,.245,'Frame')
    w.shop(8.114,w.w-.503,4.062,6,2.942,(),'Obsidian')
    w.plinth(w.w-.489,w.w-.006,4.061,.269,'Concrete')
    w.box('Graphite',.002,w.w-.002,.071,.228,4.005,4.086)
    for l,r in ((.436,7.57),(8.12,w.w-.496)):
        w.panel('Lime',l,r,1.376,1.402,.161,w.trim)
        w.panel('Blue',l,r,1.402,1.427,.161,w.trim)
    block(carrier,'Violet',frame,.048,5.771,-.544,-.061,4.064,4.971)
    w.box('Alu',.044,5.789,.115,.552,4.031,4.066)
    w.box('Graphite',.044,5.789,.092,.558,4.962,5.006)
    lettering(sign,frame,'CU','PearlWhite',2.932,4.518,.584,1.038,.578)
    # Square, two-sided corner blade. Remain inside the cadastral corner.
    x=w.w-.891
    w.box('Steel',x-.036,x+.036,.075,.396,3.741,3.951)
    block(carrier,'Violet',frame,x-.072,x+.072,-.936,-.235,3.293,3.993)
    for direction in (-1,1):
        def side(u,y,z):
            return w.p(x-direction*y,.585-direction*u,z)
        lettering(sign,side,'CU','PearlWhite',0,3.642,.107,.528,.318)
    for z in (5.398,9.192):
        for i,(x,width) in enumerate(((2.201,1.217),(7.545,1.33),(9.724,1.395),(13.914,1.314))):
            l,r=x-width/2,x+width/2
            w.opening(l,r,z,z+2.764,2,(i%2,),'Pane0','Obsidian')
            w.box('Graphite',l,l+.49*width,.155,.219,z+1.144,z+1.193)
        for x in (4.718,5.939,11.563):
            w.opening(x-.316,x+.316,z+.881,z+2.475,1,(),'Smoked','Obsidian')
    w.opening(5.447,7.155,13.272,13.789,1,(),'Smoked','Obsidian')
    # The photographed triangular outline is a projecting trim fitted
    # below the original cap. Its depth and rake are illustrative.
    apex=8.863
    for a,b,z,t in ((.14,apex,15.329,18.371),(apex,w.w-.14,18.371,15.329)):
        w.slope('Graphite',a,b,.06,.337,z,t,.152)
        w.slope('Obsidian',a,b,.296,.367,z-.036,t-.036,.038)
    w.arch(8.443,14.637,.828,13.077)
    w.arch(11.576,14.987,.421,14.233)
    w.arch(13.904,14.908,.557,13.108)
    w.arch(apex,17.226,.327,16.731)


def corner(w,diag,side,component):
    from fieldwork import lettering
    for f in (w,diag,side):
        f.bands(3.494,10.814,True)
        f.panel('Graphite',0,f.w,10.814,14.919,.081)
        # Narrow vertical grooves in both colours; the upper wall is
        # not the same broad zinc strip as the inset roof lantern.
        n=ceil(f.w/.106)
        for i in range(1,n):
            x=f.w*i/n
            f.panel('Concrete',x-.005,x+.005,10.819,14.918,.089,f.trim)
        f.box('Zinc',.002,f.w-.002,.058,.204,10.774,10.872)

    # Narrow shop on the right. Separate the door frame, address plaque
    # and lamp from the deeper shadow of the left-hand parking apron.
    w.skirt('Shade',.003,3.104,3.498,.054)
    w.plinth(.006,.333,3.501,.261,'Ivory')
    w.plinth(3.09,3.907,3.49,.284,'Ivory')
    w.box('Graphite',.313,3.105,.042,.248,3.04,3.493)
    for x in (.018,.207):
        w.box('Obsidian',x,x+.089,.254,.277,.259,1.196)
        for j in range(4):
            z=.338+j*.219
            w.slope('Yellow',x+.003,x+.086,.272,.283,z+.109,z+.051,.084)
    w.box('Steel',3.337,3.661,.257,.383,2.421,2.559)
    w.box('Light',3.372,3.624,.366,.409,2.402,2.487)
    w.box('Obsidian',3.276,3.722,.277,.309,1.436,1.748)
    for j in range(6):
        x=3.176+j*.129
        w.box('Graphite',x,x+.051,.267,.307,.009,3.417)
    w.box('Graphite',3.267,3.738,.305,.348,.226,1.386)
    w.box('Obsidian',3.28,3.72,.335,.359,1.124,1.362)
    for j in range(5):
        z=.241+j*.173
        w.box('Alu',3.289,3.703,.343,.36,z,z+.156)
        w.box('Stone',3.318,3.665,.358,.375,z+.11,z+.129)
    w.box('Steel',.022,w.w-.023,.101,.343,3.404,3.512)
    lettering(component('Sign'),lambda s,y,z:w.p(s,-y,z),'150','Frame',3.499,1.59,.341,.348,.169)
    w.shop(3.934,w.w-.174,3.444,2,2.6,(0,),'Obsidian')
    w.plinth(w.w-.152,w.w-.005,3.495,.258,'Ivory')
    w.opening(.627,2.853,4.044,6.381,2,(1,),'Pane0','Obsidian')
    w.opening(.576,2.98,8.398,9.451,2,(0,),'Pane3','Obsidian')
    for b,t in ((3.964,6.674),(7.444,10.241)):
        w.opening(3.804,6.056,b,t,3,(0,),'Smoked','Obsidian')
    w.guard(.676,2.801,4.107,5.054,.304)
    for l,r,b,t in ((.627,2.853,4.044,6.381),(.576,2.98,8.398,9.451),
                    (.645,2.854,12.26,13.245),(4.561,5.716,11.314,13.528)):
        for x in (l-.063,r+.017):
            w.box('Obsidian',x,x+.046,.073,.274,b-.052,t+.057)
        for u in (b-.056,t+.017):
            w.box('Obsidian',l-.064,r+.063,.071,.284,u,u+.048)
    w.louvers(4.068,5.875,4.002,10.46,.369)
    for x in (4.025,5.859):
        w.box('Obsidian',x,x+.064,.114,.402,3.959,10.478)
    w.opening(.645,2.854,12.26,13.245,2,(),'Smoked','Obsidian')
    w.opening(4.561,5.716,11.314,13.528,1,(),'Pane3','Obsidian')
    w.opening(4.337,5.956,13.974,14.382,1,(),'Smoked','Obsidian')
    diag.shop(.163,diag.w-.159,3.448,3,2.6,(),'Obsidian')
    for x in (.004,diag.w-.149):
        diag.plinth(x,x+.143,3.494,.241,'Ivory')
    diag.opening(.649,3.411,4.762,5.878,2,(0,),'Pane0','Obsidian')
    diag.opening(1.088,2.973,7.805,9.743,2,(1,),'Pane3','Obsidian')
    diag.opening(.912,3.213,12.384,12.906,1,(),'Smoked','Graphite')
    # The long first floor is glazed continuously in 8045.
    side.plinth(.002,.238,3.498,.232,'Ivory')
    side.shop(.252,side.w-.322,3.432,10,2.579,(),'Obsidian')
    side.plinth(side.w-.304,side.w-.002,3.498,.232,'Ivory')
    side.box('Steel',.003,side.w-.006,.057,.245,3.403,3.499)
    diag.box('Steel',.003,diag.w-.006,.057,.245,3.403,3.499)
    for row,z in enumerate((4.163,7.674)):
        for j,x in enumerate((2.036,6.142,10.378)):
            wide=j==2 or (j==1 and row==0)
            l,r=x-(1.301 if wide else .707),x+(1.301 if wide else .707)
            side.opening(l,r,z+(.523 if wide else 0),z+(1.842 if wide else 2.344),
                         2,(row,),'Pane0','Obsidian')
    # Upper rectangular pair, head strip and the dark end of the
    # sloping returns run below the existing roof. No inferred plant.
    side.opening(.788,2.85,11.558,12.609,2,(),'Smoked','Obsidian')
    for i in range(10):
        x=diag.w*i/10
        y=diag.w*(i+1)/10
        diag.slope('Zinc',x+.004,y-.004,.093,.181,14.912,14.912,
                   .242+.829*(1-i/10))
    # Zinc-clad projecting dormer within the existing rooftop silhouette.
    l,r=4.077,8.295
    side.box('Zinc',l,r,.067,.482,11.234,13.814)
    for z in (11.243,13.733):
        side.box('Graphite',l-.074,r+.074,.058,.562,z,z+.143)
    side.panel('Smoked',l+.158,r-.158,11.441,13.681,.491,side.glass)
    for j in range(5):
        x=l+.152+j*(r-l-.304)/4
        side.box('Obsidian',x-.037,x+.037,.475,.547,11.387,13.738)


def build(obj,component,h,batches):
    k=obj.name
    assert k in KEYS and obj['floors']==4
    assert abs(h-(18.64 if k==MOKHA else 15.14))<.001
    edges=(NORTH,EAST) if k==MOKHA else (SOUTH,BEVEL,RETURN)
    pavement=Pavement(obj)
    walls=[Face(obj,component,pavement,edge) for edge in edges]
    replace_panels(k,walls,batches,h)
    if k==MOKHA:
        frontage(walls[0])
        cu_return(walls[1],component)
        obj['profile']='nagil_mokha_shop_arch'
    else:
        corner(*walls,component)
        obj['profile']='nagil_150_bevel'
    obj['front_grade_estimate']=True
