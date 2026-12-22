"""Observed street elevations. Only walls facing the actual street receive detail."""
from math import cos, sin, pi, radians
from architecture import block

FINISH = {'white':'Frame','grey':'Concrete','gray':'Concrete','dark':'Graphite',
          'black':'Stone','silver':'Alu','brick':'Brick','red':'Brick','brown':'Clay',
          'cream':'Ivory','tan':'Sand','rose':'Rose','blue':'Pane1','teal':'Teal',
          'beige':'Sand','ochre':'Ochre','green':'Green','zinc':'Zinc','ivory':'Ivory'}


def street_score(a,v,normal,azimuth):
    bearing=radians(azimuth)
    direction=-normal.x*sin(bearing)-normal.y*cos(bearing)
    return direction,(v-a).length*direction


def elevation(record,skin,trim,wall,width,count,height,main,real=False):
    """Coordinates run left to right on the façade. Depth is positive outward."""
    spec=record['frontage']
    kind,color,pattern=spec['type'],spec['finish'],spec['pattern']
    surface=FINISH[color]
    floor=height/count
    left,right=-width/2,width/2
    def box(mat,x1,x2,bottom,top,near=.03,far=.21):
        if x2>x1 and top>bottom:
            block(trim,mat,wall,x1,x2,-far,-near,bottom,top)
    def plane(mat,x1,x2,bottom,top,d=.05):
        if x2>x1 and top>bottom:
            skin(mat,[wall(x,-d,z) for x,z in ((x1,bottom),(x2,bottom),(x2,top),(x1,top))])
    def glazing(x1,x2,z1,z2,mat,parts,base=.13):
        span=x2-x1
        if span<.25 or z2<=z1+.22:
            return
        plane('Shade',x1,x2,z1,z2,base)
        for j in range(parts):
            x=x1+j*span/parts
            plane(mat,x+.05,x+span/parts-.05,z1+.075,z2-.075,base+.016)
        plane('Alu',x1,x2,z1,z1+.055,base+.04)
        plane('Steel',x1,x2,z2-.095,z2,base+.045)
    def beam(mat,x0,z0,x1,z1,w,d):
        length=((x1-x0)**2+(z1-z0)**2)**.5
        ux,uz=(x1-x0)/length,(z1-z0)/length
        def frame(x,y,z):
            return wall(x0+ux*x-uz*z,y,z0+uz*x+ux*z)
        block(trim,mat,frame,0,length,-d,-.1,-w/2,w/2)
    def arch(x,z,r,start):
        curve=[(x+r*cos(j*pi/18),z+r*sin(j*pi/18)) for j in range(19)]
        plane('Pane3',x-r,x+r,start,z,.17)
        pts=[wall(x,-.17,z)]+[wall(a,-.17,b) for a,b in curve]
        skin('Pane3',pts,[(0,i,i+1) for i in range(1,len(curve))])
        for (x0,y0),(x1,y1) in zip(curve,curve[1:]):
            beam('Steel',x0,y0,x1,y1,.085,.24)
        box('Steel',x-.048,x+.048,start,z,.17,.24)
        box('Steel',x-r,x+r,z-.055,z+.055,.17,.24)

    if real and record["id"]=="B_12473" and main:
        plane('WhiteBrick',left,right,4.1,height)
        plane('Obsidian',left,right,0,4.1)
        glazing(left+1.05,.18,.08,4.06,'Pane3',3)
        box('Concrete',left+.47,left+1.03,0,4.18,.1,.36)
        box('Concrete',2.88,3.4,0,4.18,.1,.36)
        for z in (1.65,2.93):
            box('Steel',left+1,.18,z,z+.074,.13,.27)
        for k in (1,2):
            z=k*floor
            for x,w in ((-.302*width,1.22),(0,2.11),(.288*width,1.6)):
                glazing(x-w/2,x+w/2,z+.81,z+3.71,'Pane3',2)
                box('Steel',x-w/2,x+w/2,z+.73,z+.82,.13,.3)
                if x<0:box('Steel',x-w/2,x+w/2,z+1.74,z+1.8,.18,.26)
        z=3*floor
        glazing(-3.98,-1.88,z+1.76,z+2.27,'Pane3',1)
        arch(.76,z+2.71,.46,z+1.72)
        glazing(1.97,4.12,z+1.12,z+3.19,'Pane3',3)
        return
    if kind=='office':
        if pattern=='band' and color=='blue':
            box('Brick',left,right,floor-.25,floor+.12,.19,.29)
        base={'blackbase':'Stone','vbrace':'Frame','fins':'Alu'}.get(pattern,surface)
        plane('Steel',left,right,0,height-.1)
        spans=max(1,round(width/1.55))
        s=width/spans
        podium=min(2 if count>=6 else 1,count-1)
        for level in range(count):
            z=level*floor
            top=z+floor
            if level<podium:
                plane(base,left,right,z,top,.08)
                glazing(left+.23,right-.23,z+.26,top-.42,'Pane3' if pattern=='blackbase' else 'Pane1',spans)
            else:
                glass='Pane0' if level<count*.4 else ('Pane2' if level>count*.76 else 'Pane1')
                glazing(left,right,z+.12,top-.19,glass,spans)
                if pattern=='vbrace':
                    box('Frame',left,right,z,z+.24,.08,.44)
                if level in (podium,count-2):
                    box('Steel',left,right,z,z+.25,.1,.37)
        for j in range(spans+1):
            x=left+j*s
            if pattern=='vbrace':
                if j%4 not in (0,1):
                    box('Alu',x-.15,x+.15,podium*floor,height-.21,.145,.45)
            elif pattern in ('fins','blackbase','vertical'):
                w=.065 if pattern=='blackbase' else .11
                box('Alu' if pattern=='blackbase' else 'Frame',x-w,x+w,podium*floor,height-.05,.14,.39)
        if pattern=='fold':
            for j in range(spans):
                x=left+j*s
                for a,b,u,v in ((x,x+s*.58,.17,.63),(x+s*.58,x+s,.63,.17)):
                    trim('Alu' if u<v else 'Concrete', [wall(a,-u,height*.5),wall(b,-v,height*.5),
                            wall(b,-v,height-.16),wall(a,-u,height-.16)])
        if pattern=='gold':
            for j in range(1,count):
                box('Ochre',left,right,j*floor-.15,j*floor+.09,.19,.5)
        if pattern in ('vertical','fins'):
            for j in range(spans+1):
                x=left+j*s
                box('Frame',x-.082,x+.082,floor,podium*floor,.15,.38)
        n=max(1,round(width/6.4))
        for j in range(n):
            x=left+j*width/n
            if pattern=='vbrace' and width>5:
                for x1 in (x+.13,x+width/n-.13):
                    beam('Frame',x+width/n/2,.14,x1,floor*podium-.1,.44,.64)
            else:
                box(base,x,x+.38,0,podium*floor,.14,.55)
        if main and pattern=='fins' and width>7:
            for offset in (-.59,.59):
                radius=min(3.15,width/3)
                for segment in range(24):
                    t=pi*segment/24
                    v=pi*(segment+1)/24
                    beam('Frame',offset+radius*cos(t),radius*sin(t),offset+radius*cos(v),radius*sin(v),.22,.88)
        if main and pattern=='blackbase':
            w=min(width*.29,4.5)
            box('Stone',-w,w,floor*.78,floor*.99,.22,1.85)
            for j in (-1,1):
                box('Alu',j*.19-.03,j*.19+.03,.8,1.68,.17,.28)
        return

    if kind=='tower':
        bays=max(1,round(width/3.38))
        spacing=width/bays
        lower=3 if count>=10 else 1
        for level in range(count):
            z=level*floor
            top=z+floor
            podium=level<lower
            mat='Rose' if pattern=='arches' else ('Stone' if podium else 'PearlWhite')
            if record['id']=='B_13591' and lower<=level<count*.56:mat='Clay'
            if record['id']=='B_14092' and lower<=level<lower+2:mat='Graphite'
            plane(mat,left,right,z,top)
            for j in range(bays):
                x=left+j*spacing
                if pattern=='arches' and level==1 and spacing>1.2:
                    radius=min(spacing*.418,floor*.38)
                    arch(x+spacing/2,top-radius-.42,radius,z+.24)
                elif podium:
                    glazing(x+.08,x+spacing-.08,z+.28,top-.42,'Pane3',3)
                else:
                    glazing(x+.28,x+spacing-.28,z+.54,top-.44,'Pane0' if level<count*.7 else 'Pane1',2)
                    plane('Steel',x+.28,x+spacing-.28,top-.4,top,.09)
                    box('Alu',x+.26,x+spacing-.26,z+.47,z+.57,.11,.29)
            if podium:
                box('Rose' if pattern=='arches' else 'Concrete',left,right,top-.42,top-.025,.09,.48)
        for j in range(bays+1):
            x=left+spacing*j
            box('Concrete' if surface!='Rose' else 'Alu',x-.14,x+.14,.1,lower*floor,.12,.48)
            box('Frame' if surface!='Rose' else 'Rose',x-.15,x+.15,lower*floor,height-.18,.1,.35)
        return

    # Low-rise frontage. The number in the profile is a visible bay count.
    n=int(''.join(c for c in pattern if c.isdigit()) or max(1,round(width/3.35)))
    n=max(1,min(n,round(width/1.35)))
    step=width/n
    plane('Yellow' if 'nursery' in pattern else surface,left,right,0,height)
    if pattern.startswith(('rib','siding')):
        for i in range(int(height/.18)):
            z=i*.18
            plane('Alu' if color!='green' or z>height*.36 else 'Green',left,right,z,z+.145,.09)
        if pattern.startswith('siding'): return
    if pattern.startswith('blank'):
        plane('Ivory',left,right,0,height)
        for i in range(int(height/.1)):
            plane('Alu',left,right,i*.1,i*.1+.013,.09)
        glazing(-width*.10,width*.10,.5,1.22,'Pane3',1)
        return
    if pattern.startswith('garage'):
        box('Frame',left,right,height*.54,height*.74,.12,.35)
        for i in range(n):
            x=left+step*i
            plane('Shade',x+.13,x+step-.13,0,height*.53,.16)
            box('Alu',x-.075,x+.075,0,height*.57,.18,.29)
        return
    if 'nursery' in pattern:
        for j in range(n):
            x=left+step*(j+.5)
            box('Blue',x-.24,x+.24,height-.61,height-.16,.06,.37)
        box('Blue',left,right,floor+.09,floor+.18,.07,.27)
        plane('Rose',left,right,.1,floor-.38,.075)
    if 'glassblock' in pattern:
        size=min(3.1,width*.35)
        box('Alu',left,left+size,floor,2*floor,.09,.46)
        for i in range(10):
            for j in range(10):
                x=left+i*size/10
                z=floor+j*floor/10
                plane('Pane2' if (i+j)%3 else 'Alu',x+.018,x+size/10-.018,z+.015,z+floor/10-.015,.48)
    if 'solid' in pattern:
        plane('Stone',left,right,0,height)
        plane('Clay',-width*.12,width*.12,.04,min(2.5,height*.47),.16)
        for i in range(10):
            x=-width*.12+width*.024*i
            plane('Shade',x,x+.025,.04,min(2.5,height*.47),.19)
        return
    if 'slit' in pattern:
        for level in range(count):
            z=level*floor
            glazing(left+.5,right-.5,z+floor*.57,z+floor*.735,'Pane3',2)
        return
    if 'vertical' in pattern:
        for j in range(5):
            x=left+.085+.11*j
            box('Frame',x-.028,x+.028,.28,height-.08,.09,.31)
    if 'curve' in pattern:
        for j in range(14):
            a,b=pi*j/28,pi*(j+1)/28
            r=min(1,width*.23)
            trim(surface,[wall(left+r-r*cos(t),-r*sin(t),z) for t,z in
                  ((a,0),(b,0),(b,height),(a,height))])
    if 'vertical' in pattern or 'curve' in pattern:
        for m in range(1,int(width/.19)):
            x=left+m*.19
            plane('Alu',x,x+.021,0,height,.083)
    if 'curve' in pattern:
        for j in range(12):
            t=(j+.5)/12
            u=left+width*t
            edge=(1-abs(2*t-1)**4)*.26
            box('Steel',u-.038,u+.038,floor,2*floor,.145,.27+edge)
    if 'relief' in pattern:
        for row in range(int((height-floor)/.37)):
            for j in range(int(width/.46)):
                x=left+.46*j+(row%2)*.17
                if x+.15<right:
                    plane('Concrete',x,x+.15,floor+row*.37,floor+row*.37+.11,.099)
    if color in ('brick','brown','red','cream','beige','ivory') and kind!='shed':
        for row in range(1,int(height/.16)):
            z=row*.16
            plane('Concrete',left,right,z,z+.011,.063)
    for level in range(count):
        z=level*floor
        top=z+floor
        if level>0 and pattern=='pilotsidearch3' and main:
            # The address-marked front has a single left-of-centre glazing stack
            # alongside a broad uninterrupted field of pale horizontal brick.
            x=left+.26*width
            w=.218*width
            bottom=z+floor*.22
            glazing(x,x+w,bottom,top-.56,'Pane3',1)
            box('Steel',x+w*.36-.038,x+w*.36+.038,bottom,top-.56,.18,.23)
            box('Steel',x,x+.36*w,bottom+.65,bottom+.72,.18,.23)
            box('Alu',x-.07,x+w+.07,bottom-.085,bottom,.055,.24)
            continue
        if level==0 and ('pilot' in pattern or 'shop' in pattern):
            plane('Shade',left,right,z,top-.27,.09)
            if 'sidearch' in pattern:
                if main:
                    glazing(left+.25,left+.64*width,z+.07,top-.38,'Pane3',4)
                if step>.8:
                    arch(right-step*.54,top-min(1.32,step*.45)-.32,min(step*.36,.85),z+.08)
            if 'shop' in pattern:
                glazing(left+.16,right-.16,z+.05,top-.35,'Pane3',max(n,round(width/1.21)))
            for j in range(n+1):
                x=left+j*step
                box('Concrete',x-.16,x+.16,z,top-.24,.09,.52)
            box(surface,left,right,top-.38,top,.12,.56)
            continue
        if kind=='shed' and 'rib' not in pattern:
            if level==0 and main:
                glazing(left+.45,right-.45,0,top*.76,'Steel',n)
            continue
        if 'band' in pattern:
            box('Alu',left,right,top-.25,top,.05,.24)
        for j in range(n):
            x=left+step*j
            inset=step*(.045 if 'band' in pattern else .156)
            l,r=x+inset,x+step-inset
            if 'awning' in pattern and level==0:
                rad=min((r-l)*.49,.78)
                for i in range(12):
                    p=pi*i/12
                    q=pi*(i+1)/12
                    trim('Teal',[wall((l+r)/2+rad*cos(t),-d,top-.92+rad*sin(t)) for
                         t,d in ((p,.14),(q,.14),(q,.84),(p,.84))])
            if 'frame' in pattern and j%2:
                box('Concrete',l-.38,r+.38,z+.27,top-.08,.056,.118)
            if 'mint' in pattern:
                box('Alu',l-.19,r+.19,z+.035,z+.76,.04,.19)
                plane('Teal',l,r,z+.06,z+.73,.20)
                plane('Teal',l-.15,l-.03,z+.8,top-.26,.205)
            if 'triangle' in pattern and level==count-1:
                mid=(r+l)/2
                peak=top-.18
                low=z+.6
                skin('Pane0',[wall(l,-.175,low),wall(r,-.175,low),wall(mid,-.175,peak)])
                beam('Alu',l,low,mid,peak,.11,.25)
                beam('Alu',mid,peak,r,low,.11,.25)
                box('Steel',mid-.035,mid+.035,low,peak,.19,.24)
                continue
            if 'pink' in pattern and j==n-1:
                plane('Rose',l,r,z,top,.101)
            bottom=z+(.14 if 'tall' in pattern else .26)*floor
            if 'arch' in pattern and 'sidearch' not in pattern and r-l>.6:
                radius=min((r-l)*.5,.85)
                arch((l+r)/2,top-radius-.41,radius,bottom)
            else:
                glazing(l,r,bottom,top-.43,'Pane0',2)
            box('Alu',l-.07,r+.07,bottom-.08,bottom,.055,.255)
            if 'rail' in pattern:
                box('Steel',l-.08,r+.08,bottom+.68,bottom+.72,.18,.36)
                for j2 in range(7):
                    u=l+(r-l)*j2/6
                    plane('Steel',u-.02,u+.02,bottom,bottom+.7,.32)
