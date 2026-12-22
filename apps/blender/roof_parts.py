"""Architectural fittings within individually reviewed, GIS-constrained roof zones."""
from math import cos, pi, radians, sin
from architecture import block


def assemble(submit, origin, height, zones):
    for zone in zones:
        a=radians(zone['angle'])
        u,v=cos(a),sin(a)
        cx,cy=origin.x+zone['x'],origin.y+zone['y']
        w,d=zone['width'],zone['depth']
        left,right,near,far=-w/2,w/2,-d/2,d/2

        def point(x,y,z):
            return cx+x*u-y*v,cy+x*v+y*u,height+.065+z

        def box(mat,x1,x2,y1,y2,z1,z2):
            assert x1<x2 and y1<y2 and z1<z2,(zone,mat,x1,x2,y1,y2,z1,z2)
            block(submit,mat,point,x1,x2,y1,y2,z1,z2)

        def curb(z):
            for x in (left,right-.12):
                box('Alu',x,x+.12,near,far,z,z+.16)
            for y in (near,far-.12):
                box('Alu',left+.12,right-.12,y,y+.12,z,z+.16)

        if zone['kind']=='core':
            # Lift/stair enclosures. Roof cap, shadow line, vent blades and
            # hatch are approximate small-scale details within the observed volume.
            high=2.45 if w<8 else 3.17
            box('Concrete',left,right,near,far,-.03,.21)
            box('PearlWhite',left+.16,right-.16,near+.16,far-.16,.21,high)
            box('Zinc',left+.1,right-.1,near+.1,far-.1,high,high+.065)
            box('Roof0',left,right,near,far,high+.065,high+.19)
            curb(high+.19)
            door=min(.99,w*.29)
            x=left+.34
            box('Steel',x,x+door,near+.085,near+.16,.21,2.24)
            box('Zinc',x+.05,x+door-.05,near+.06,near+.085,.24,2.17)
            box('Alu',x+.12,x+.23,near+.013,near+.06,1,1.12)
            if w>3.2:
                q=x+door+.27
                box('Shade',q,right-.36,near+.105,near+.16,1.07,2.14)
                for i in range(8):
                    z=1.12+i*.13
                    box('Alu',q,right-.36,near+.04,near+.105,z,z+.053)
            for xx in (left+.16,right-.24):
                box('Alu',xx,xx+.08,far-.17,far-.068,.17,high)
        elif zone['kind']=='panel':
            nx=max(1,round(w/1.12))
            ny=max(1,round(d/2.04))
            sx,sy=w/nx,d/ny
            # Rails carry a continuous row. Panel borders and a narrow centre
            # seam are geometry so they survive the web and FBX conversions.
            for j in range(ny):
                y=near+(j+.5)*sy
                for side in (-1,1):
                    yy=y+side*sy*.31
                    top=.56+side*sy*.31*.163
                    box('Zinc',left+.01,right-.01,yy-.045,yy+.045,top-.105,top)
                    for i in range(0,nx+1,3):
                        xx=max(left+.12,min(right-.12,left+i*sx))
                        box('Steel',xx-.05,xx+.05,yy-.052,yy+.052,-.018,top-.04)
                def tilted(x,dy,z):
                    return point(x,y+dy,.56+dy*.163+z)
                half=sy*.5-.037
                for i in range(nx):
                    l=left+i*sx+.014
                    r=left+(i+1)*sx-.014
                    block(submit,'Alu',tilted,l,r,-half,half,-.012,.031)
                    # Separate the halves at the busbar.
                    for low,high in ((-half+.029,-.007),(.007,half-.029)):
                        submit('Solar',[tilted(a,b,.038) for a,b in
                                ((l+.028,low),(r-.028,low),(r-.028,high),(l+.028,high))])
        elif zone['kind']=='lattice':
            # Open slots, not a dark PV strip.
            n=max(3,round(w/1.96))
            for y in (near,far-.3):
                box('Frame',left,right,y,y+.3,1.2,1.64)
                for i in range(0,n+1,3):
                    x=left+.16+(w-.32)*i/n
                    box('Frame',x-.15,x+.15,y,y+.3,-.02,1.2)
            for j in range(n+1):
                x=left+.15+(w-.3)*j/n
                box('PearlWhite',x-.15,x+.15,near+.3,far-.3,1.23,1.61)
        elif zone['kind']=='fans':
            box('Concrete',left,right,near,far,-.04,.26)
            cols=max(1,round(w/3.55))
            rows=max(1,round(d/3.55))
            for i in range(cols):
                for j in range(rows):
                    x,y=left+(i+.5)*w/cols,near+(j+.5)*d/rows
                    rx,ry=w/(2*cols)-.13,d/(2*rows)-.13
                    box('Zinc',x-rx,x+rx,y-ry,y+ry,.26,.48)
                    box('Alu',x-rx,x+rx,y-ry,y+ry,.48,1.53)
                    for sign in (-1,1):
                        yy=y+sign*ry
                        for t in range(6):
                            z=.61+t*.144
                            box('Steel',x-rx+.13,x+rx-.13,yy-.02,yy+.02,z,z+.067)
                    rad=min(rx,ry)*.83
                    for scale,z,mat in ((1.,1.547,'Steel'),(.85,1.558,'Shade'),(.17,1.587,'Alu')):
                        submit(mat,[point(x+rad*scale*cos(pi*j/10),y+rad*scale*sin(pi*j/10),z)
                                    for j in range(20)],[(0,j,j+1) for j in range(1,19)])
                    for t in range(6):
                        theta=pi*t/3
                        submit('Zinc',[point(x+rad*r*cos(theta+dt),y+rad*r*sin(theta+dt),1.578)
                                      for r,dt in ((.12,0),(.8,.14),(.8,.46),(.13,.82))])
        elif zone['kind']=='circle':
            # A painted mark in the source imagery. Function and ground
            # rating have not been inferred from the letter.
            box('Concrete',left,right,near,far,-.035,.082)
            radius=min(w,d)*.39
            for i in range(64):
                a0=i*pi/32
                a1=a0+pi/32
                submit('Frame',[point(rad*cos(angle),rad*sin(angle),.103)
                                for rad,angle in ((radius,a0),(radius,a1),
                                                  (radius*.915,a1),(radius*.915,a0))])
            for x in (-.355,.235):
                box('Frame',x*radius,(x+.12)*radius,-radius*.51,radius*.51,.085,.106)
            box('Frame',-radius*.235,radius*.235,-radius*.058,radius*.058,.085,.106)
        elif zone['kind']=='turf':
            # The west terrace is an uninterrupted lawn. Small round path
            # lights are visual approximations along the two dark borders.
            box('Concrete',left,right,near,far,-.045,.045)
            box('Lawn',left+.69,right-.69,near+.84,far-.84,.045,.102)
            for side in (-1,1):
                yy=side*(d/2-.42)
                box('Frame',left,right,yy-.42,yy+.42,.045,.092)
                xx=side*(w/2-.345)
                box('Frame',xx-.345,xx+.345,near+.84,far-.84,.045,.092)
                for i in range(6):
                    x=(i-2.5)*(w-3.4)/5
                    for r,z,t,mat in ((.041,.092,.39,'Steel'),(.13,.39,.46,'PearlWhite')):
                        ring=[point(x+r*cos(j*pi/6),yy+r*sin(j*pi/6),h)
                              for h in (z,t) for j in range(12)]
                        submit(mat,ring,[(j,(j+1)%12,(j+1)%12+12,j+12) for j in range(12)]
                               +[tuple(range(12,24))])
        elif zone['kind']=='garden':
            box('Earth',left,right,near,far,-.04,.21)
            curb(.21)
            box('Lawn',left+.14,right-.14,near+.14,far-.14,.21,.29)
            # Staggered planted bands, the individual plants are schematic.
            for j in range(2):
                n=max(2,round(w/1.35))
                for k in range(n):
                    x=left+.41+(w-.82)*(k+.5)/n
                    y=near+d*(.25+j*.46)+.12*sin(k*2.1+j)
                    rx=min(.93,(w-.72)/n*.53)
                    ry=min(1.25,d*.191)
                    leaves=[]
                    for z,factor in ((.23,.72),(.46+.12*sin(x),1.),(.65+.19*cos(y+3*x),.49)):
                        leaves.extend(point(x+rx*factor*cos(i*pi/4),y+ry*factor*sin(i*pi/4),z) for i in range(8))
                    submit(['Leaf0','Leaf1','Leaf2'][(k+2*j)%3],leaves,
                           [(r+t,r+(t+1)%8,r+(t+1)%8+8,r+t+8) for r in (0,8) for t in range(8)]
                           +[tuple(range(16,24))])
        elif zone['kind']=='vent':
            # Light louvred equipment banks, not blue modules.
            box('Concrete',left,right,near,far,-.025,.18)
            nx=max(2,round(w/3.55))
            for j in range(nx):
                l=left+j*w/nx+.13
                r=left+(j+1)*w/nx-.13
                box('Alu',l,r,near+.12,far-.12,.18,.45)
                box('PearlWhite',l+.05,r-.05,near+.22,far-.22,.45,1.49)
                box('Steel',l+.16,r-.16,near+.32,far-.32,1.49,1.512)
                for i in range(15):
                    y=near+.32+i*(d-.64)/15
                    box('PearlWhite',l+.14,r-.14,y,y+(d-.64)/19,1.512,1.59)
                for x in (l+.08,r-.19):
                    box('Frame',x,x+.11,near+.23,far-.23,1.49,1.64)
                box('Alu',l+.16,r-.16,-.09,.09,1.59,1.645)
        elif zone['kind']=='deck':
            box('Earth',left,right,near,far,-.015,.175)
            curb(.175)
            box('Paving',left+.14,right-.14,-.37,.37,.17,.22)
            for x in (-w*.22,w*.22):
                box('Walk',x-.26,x+.26,near+.14,far-.14,.175,.205)
        else:
            raise ValueError(zone)
