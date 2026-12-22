"""Lightweight proxies for the two reviewed residential garden layouts.

Each local ENU site already includes its terrain contact offset. Keep these
proxies separate from municipal Trees, sampled Canopy and planter meshes.
The pentagonal bark batch is also the render anchor in render_trees.py and
is checked against the original positions in the Unreal packer.
"""
from math import cos, sin, pi, isfinite

TRUNK = 3.64
HEIGHT = 7.169
STEM = [(j,(j+1)%5,(j+1)%5+5,j+5) for j in range(5)]
# Two staggered four-point rings between the poles, 16 triangles per lobe.
FACES = []
for i in range(4):
    a,b = 1+i,1+(i+1)%4
    FACES.extend(((0,b,a),(a,b,a+4),(b,b+4,a+4),(a+4,b+4,9)))


def build(sites,add):
    """Add the same 106-triangle silhouette per tree, no global random state."""
    count = 0
    for x,y,z,scale in sites:
        if not all(isfinite(n) for n in (x,y,z,scale)) or scale<=0:
            raise ValueError('Invalid garden tree transform')
        yaw = x+y
        def at(u,v,t):
            return (x+scale*u,y+scale*v,z+scale*t)
        # The first five vertices form the contact ring. Scale is recovered
        # from the vertical distance to ring two, even on the sloping paths.
        trunk = [at(r*cos(yaw+i*2*pi/5),r*sin(yaw+i*2*pi/5),height)
                 for height,r in ((0.,.154),(TRUNK,.084)) for i in range(5)]
        add('Grove','Bark',trunk,STEM)
        for i in range(6):
            central = i==5
            a = yaw+2*pi*i/5
            reach = .094 if central else 1.08+.16*sin(yaw*2+i*2.1)
            u,v = reach*cos(a),reach*sin(a)
            width = 1.72 if central else 1.40+.24*cos(yaw-i*4.9)
            low = 2.83 if central else 2.24+.27*sin(i+yaw)
            high = HEIGHT if central else 5.84+.64*cos(i*2.3+yaw)
            leaf = [at(u*.55,v*.55,low)]
            for j in range(8):
                angle = a+j*pi/2+(pi/4 if j>=4 else 0.)
                radius = width*(.947+.105*sin(j*5.19+a))
                level = (.38 if j<4 else .70)+.055*cos(3.42*j+a)
                leaf.append(at(u+radius*cos(angle),v+radius*sin(angle),low+level*(high-low)))
            leaf.append(at(u*1.16,v*1.16,high))
            color = (1,2,1,3)[count%4] if central else (0,1,4,1,2)[(i+count)%5]
            add('Grove','Leaf'+str(color),leaf,FACES)
        count += 1
    return count
