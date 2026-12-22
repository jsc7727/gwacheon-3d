"""Estimated planting forms in photographed beds. Street tree origins remain GIS points."""
from math import sin,cos,pi,sqrt
from random import Random
from mathutils import Vector
from architecture import block

def beds(key,component,origin):
    """Planter and screen details visible in the Innosphere and Ga-il-ro panoramas."""
    rng=Random(202612)
    emit=component('Planting')
    def p(x,y,z):return (origin.x+x,origin.y+y,z)
    def branch(a,b,start,end):
        direction=(b-a).normalized()
        side=direction.orthogonal().normalized()
        front=direction.cross(side)
        pts=[p(*(c+(side*cos(i*pi/3)+front*sin(i*pi/3))*r)) for c,r in ((a,start),(b,end)) for i in range(6)]
        emit('Bark',pts,[(i,(i+1)%6,6+(i+1)%6,6+i) for i in range(6)])
    def leaves(c,r,n):
        for _ in range(n):
            a,b=rng.random()*2*pi,rng.uniform(-1,1)
            u=sqrt(1-b*b)
            t=rng.uniform(.4,1.07)*r
            v=c+Vector((cos(a)*u,sin(a)*u,b*.78))*t
            q=rng.random()*2*pi
            span=Vector((cos(q),sin(q),rng.uniform(-.9,.9)))*rng.uniform(.09,.19)
            rib=Vector((-sin(q),cos(q),.48))*rng.uniform(.047,.103)
            color=rng.choice([1,2,2,3,4] if b>.3 else [0,0,1,4])
            emit('Leaf'+str(color),[p(*(v+d)) for d in (-span,rib,span,-rib)])
    def tree(x,y,h,z=0):
        stem=Vector((x,y,z+h*.5))
        branch(Vector((x,y,z-.34)),stem,.13,.064)
        for i in range(8):
            a=i*2.4
            end=stem+Vector((cos(a)*1.06,sin(a)*1.06,h*(.15+.24*i/8)))
            branch(stem-Vector((0,0,i*.12)),end,.051,.016)
            for j in range(3):
                b=a+j*2.1
                tip=end+Vector((cos(b)*.54,sin(b)*.54,rng.uniform(.07,.94)))
                branch(end,tip,.022,.007)
                leaves(tip,.83,126)
    if key=='B_12971':
        # Two low stone beds in the entrance photograph. The angle follows
        # the actual 47 m south edge. Roots here belong to the facade.
        co,si=45.404,12.427
        length=sqrt(co*co+si*si)
        co,si=co/length,si/length
        def frame(x,y,z):
            return -593.763+co*x-si*y,672.356+si*x+co*y,z
        for a,b in ((7.9,17.65),(19.55,29.3)):
            block(emit,'Concrete',frame,a,b,-3.65,-1.46,-1.54,-.37)
            block(emit,'Curb',frame,a-.035,b+.035,-3.70,-1.41,-.37,-.272)
            block(emit,'Earth',frame,a+.16,b-.16,-3.55,-1.56,-.272,-.245)
            for k in range(5):
                x=a+.84+k*1.98
                pos=Vector(frame(x,-2.46,-.245))-Vector((origin.x,origin.y,0))
                for j in (-1,1):
                    foot=pos+Vector((j*.084,0,0))
                    end=foot+Vector((j*.28,.09,.0))
                    end.z+=rng.uniform(2.12,2.54)
                    branch(foot,end,.055,.026)
                    for n in range(4):
                        tip=end+Vector((j*rng.uniform(.03,.53),rng.uniform(-.77,.77),rng.uniform(.33,.84)))
                        branch(end-Vector((0,0,.64)),tip,.026,.012)
                        leaves(tip,.76,68)
                for j in range(4):
                    leaves(pos+Vector((j*.44-.66,-.68,.27)),.31,44)
    if key=='B_12307':
        from rfhic import LOW
        for x,y in ((-38,8.4),(-37.8,15),(-34.3,18.5),(-27.2,8)):
            tree(x,y,2.3,LOW+.63)
        for i in range(14):
            leaves(Vector((-38.6,7.5+i*.92,LOW+.85)),.64,120)
        for i in range(10):
            leaves(Vector((-30.42+.6*i,11.41,LOW+.91)),.52,95)
    if key=='B_13192':
        for y1,y2 in ((-17,-3.8),(4,16.7)):
            block(emit,'Stone',p,39.8,44,y1,y2,-.48,.51)
            block(emit,'Concrete',p,39.7,44.1,y1-.12,y2+.12,.51,.62)
            block(emit,'Earth',p,39.9,43.9,y1+.08,y2-.08,.62,.64)
            for x in (40.5,41.7,43.2):
                for i in range(15):
                    leaves(Vector((x,y1+.52+i*(y2-y1-1)/14,1.04)),.74,236)
            for i in range(3):
                tree(41.5,y1+1.8+i*4.6,5.6+rng.random(),.62)
            for i in range(int((y2-y1)*6)):
                y=y1+i*.165
                block(emit,'Steel',p,44.59,44.63,y,y+.029,-.36,1.16)
            for z in (.25,1.14):
                block(emit,'Steel',p,44.57,44.65,y1,y2,z,z+.055)
        block(emit,'Stone',p,41,43.3,-9.1,-6.8,.62,4.2)
        for j in range(21):
            z=1.44+j*.12
            block(emit,'Zinc',p,43.3,43.42,-8.86,-7.04,z,z+.051)
    if key=='B_12873':
        for j in range(6):
            tree(49,23+7.25*j,5.2+rng.random())
        for j in range(42):
            leaves(Vector((48.3,23+j*.94,.68)),.83,180)
        for i in range(11):
            x=50.3
            y=22+4*i
            block(emit,'Zinc',p,x,x+.06,y,y+.06,-.34,1.66)
        for i in range(11):
            z=.12+.15*i
            block(emit,'Zinc',p,50.31,50.34,22,62,z,z+.016)
