"""Physical detail components in building local wall and roof frames (metres)."""
from math import sin,cos,radians,pi

# Coordinate frame: X along the wall, Y toward the interior, Z up.
def block(submit,mat,fn,x0,x1,y0,y1,z0,z1):
    corners=[fn(x,y,z) for z in (z0,z1) for x,y in ((x0,y0),(x1,y0),(x1,y1),(x0,y1))]
    submit(mat,corners,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])


def entrance(submit,wall,width,floor,large):
    half=min(width*.34,4.7 if large else 2.2)
    top=min(floor*.82,4.3 if large else 3.1)
    def part(mat,x0,x1,near,far,z0,z1):
        block(submit,mat,wall,x0,x1,-far,-near,z0,z1)
    part('Shade',-half,half,.18,.38,0,top)
    part('Frame',-half-.22,half+.22,.1,2.35,top,top+.17)
    part('Steel',-half-.1,half+.1,.35,2.12,top-.13,top)
    n=6 if large else 4
    for i in range(n):
        x=half*(2*i/n-1)
        submit('Pane1',[wall(u,-.42,v) for u,v in ((x+.055,.1),(x+2*half/n-.055,.1),
                    (x+2*half/n-.055,top-.22),(x+.055,top-.22))])
    for sign in (-1,1):
        x=sign*.16
        part('Frame',x-.025,x+.025,.44,.55,.87,1.55)
        x=sign*(half-.13)
        part('Concrete',x-.13,x+.13,.36,.69,0,top)
        if large:
            part('Steel',x-.08,x+.08,1.68,1.84,0,top)
            part('Frame',x-.18,x+.18,1.58,1.94,0,.32)


def rooftop(submit,site,h):
    cx,cy,deg,kind=site
    a=radians(deg)
    ux,uy=cos(a),sin(a)
    def p(x,y,z):
        return (cx+ux*x-uy*y,cy+uy*x+ux*y,h+z)
    def part(mat,*bounds):
        block(submit,mat,p,*bounds)
    if kind=='service':
        part('Concrete',-2.18,2.18,-1.26,1.26,.08,.27)
        part('Frame',-2.08,2.08,-1.15,1.15,.27,1.23)
        part('Steel',-2.11,2.11,-1.18,1.18,1.23,1.32)
        for j in range(6):
            z=.34+j*.14
            submit('Steel',[p(x,-1.16,t) for x,t in ((-1.88,z),(1.88,z),(1.88,z+.065),(-1.88,z+.065))])
        for x in (-1.03,1.03):
            for rad,z,mat in ((.83,1.35,'Concrete'),(.69,1.38,'Shade'),(.19,1.41,'Frame')):
                submit(mat,[p(x+rad*cos(j*pi/8),rad*sin(j*pi/8),z) for j in range(16)],
                       [(0,j,j+1) for j in range(1,15)])
    else:
        for x in (-1.6,1.6):
            part('Steel',x-.055,x+.055,-.94,.94,.1,.34)
        for i in range(4):
            x=i*1.12-2.24
            for j in range(2):
                y=j*1.25-1.24
                submit('Solar',[p(u,v,.51+v*.13) for u,v in
                       ((x,y),(x+1.07,y),(x+1.07,y+1.18),(x,y+1.18))])


def pitched_roof(obj,h,submit):
    """Cut a real ridge into the original mass. Keep its highest point at register height."""
    import bmesh
    from mathutils import Vector
    bm=bmesh.new()
    bm.from_mesh(obj.data)
    longest=max((e for e in bm.edges if all(v.co.z<.1 for v in e.verts)),key=lambda e:e.calc_length())
    line=(longest.verts[1].co-longest.verts[0].co).normalized()
    across=Vector((-line.y,line.x,0))
    offsets=[v.co.dot(across) for v in bm.verts]
    mid=(min(offsets)+max(offsets))/2
    half=max(.01,(max(offsets)-min(offsets))/2)
    rise=min(half*.46,h*.21,3.1)
    if obj.name=='B_3531':
        # Two street-facing ridges separated by a recessed central valley.
        # Break the original top along all three lines. Every new triangle
        # still projects inside the registered ring.
        eave=h-rise
        section=[(-8.2,eave),(-4.29,h),(-1.02,eave),(3.89,9.58),(6.83,eave)]
        for x,_ in section[1:-1]:
            bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
                plane_co=Vector((x,0,0)),plane_no=Vector((1,0,0)),dist=.00001)
        for vert in bm.verts:
            if vert.co.z<=.1:continue
            for (a,left),(b,right) in zip(section,section[1:]):
                if a-.00001<=vert.co.x<=b+.00001:
                    vert.co.z=left+(right-left)*(vert.co.x-a)/(b-a)
                    break
    else:
        bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
            plane_co=across*mid,plane_no=across,dist=.00001)
        for vert in bm.verts:
            if vert.co.z>.1:
                vert.co.z=h-rise*abs(vert.co.dot(across)-mid)/half
    bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3])
    bm.normal_update()
    for f in bm.faces:
        if f.normal.z>.05:
            pts=[obj.location+v.co+Vector((0,0,.032)) for v in f.verts]
            submit('Zinc',[tuple(p) for p in pts])
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return h-rise


def flowing_fins(submit,wall,width,base,h,pitch,phase=0):
    """Folded vertical aluminium screens with continuously varying front edges."""
    n=max(1,round(width/pitch))
    for j in range(n+1):
        x=width*(j/n-.5)
        pts=[]
        for k in range(13):
            t=k/12
            z=base+(h-base)*t
            front=.67+.42*sin(2*pi*(t*.94+j/n*.56+phase))+.09*sin(5*pi*t)
            for dx,y in [(-.076,-front),(.076,-front),(.076,-.12),(-.076,-.12)]:
                pts.append(wall(x+dx,y,z))
        faces=[(0,3,2,1),(48,49,50,51)]
        for i in range(0,48,4):
            for a in range(4):
                b=(a+1)%4
                faces.append((i+a,i+b,i+b+4,i+a+4))
        submit('Frame',pts,faces)


def campus_wall(skin,trim,wall,width,h,mid_x,mid_y,normal):
    """Separate office courtyard, street screen and opaque north wing from the site photographs."""
    def rect(mat,l,r,z0,z1,out):
        skin(mat,[wall(l,-out,z0),wall(r,-out,z0),wall(r,-out,z1),wall(l,-out,z1)])
    half=width/2
    north=mid_y>21 and (mid_x>-9 or mid_y>56)
    street=normal.y<-.75 and mid_y<-40 or normal.x<-.8 and mid_y<7
    n=max(1,round(width/1.48))
    w=width/n
    if north:
        rect('Stone',-half,half,0,h,.04)
        for j in range(n):
            x=j*w-half
            rect('Frame' if j%2 else 'Alu',x+.02,x+w-.02,2.55,h-.22,.075)
            if j in (2,n-4) and width>35:
                for k in range(4):
                    rect('Shade',x+.23,x+w-.23,4+k*6.65,6.25+k*6.65,.085)
        return
    base=8.65
    rect('Shade',-half,half,0,h,.045)
    levels=[0,4.55,base]+[base+(h-base)*i/5 for i in range(1,6)]
    for k,(lo,hi) in enumerate(zip(levels,levels[1:])):
        for j in range(n):
            x=j*w-half
            pane='Pane0' if k<2 else ('Pane1' if k<5 else 'Pane2')
            if (j+3*k)%13==0: pane='Pane0'
            rect(pane,x+.03,x+w-.03,lo+.075,hi-.75,.085)
            rect('Blue',x+.03,x+w-.03,hi-.69,hi-.05,.085)
            if k>1 and j%5==1:
                rect('Shade',x+.06,x+w-.06,hi-1.44,hi-.76,.095)
        if k>=2 and street:
            block(trim,'Frame',wall,-half,half,-.48,-.1,lo,lo+.21)
            for step in range(1,4):
                rect('Alu',-half,half,lo+.24+.09*step,lo+.267+.09*step,.33)
        else:
            rect('Steel',-half,half,lo,lo+.06,.12)
    if street:
        flowing_fins(trim,wall,width,base,h+.4,1.38)
        block(trim,'Stone',wall,-half,half,-.72,-.06,base-.42,base)
        for i in range(max(1,round(width/9))):
            x=width*((i+.5)/max(1,round(width/9))-.5)
            block(trim,'Alu',wall,x-.32,x+.32,-.96,-.14,0,base-.4)
    else:
        for j in range(n+1):
            x=j*w-half
            block(trim,'Steel',wall,x-.024,x+.024,-.19,-.1,0,h)
        if width>15:
            rect('Stone',-half,half,0,.68,.19)


def casing(submit,point,left,right,low,high,style):
    """Inset glazing stops and projected sill, separate from the GIS surface."""
    def strip(mat,a,b,c,d,depth):
        submit(mat,[point(x,z,depth) for x,z in ((a,c),(b,c),(b,d),(a,d))])
    edge='Steel' if style!='greyBrick' else 'Alu'
    trim=.068
    strip(edge,left-trim,right+trim,high,high+trim,.162)
    strip(edge,left-trim,right+trim,low-trim,low,.162)
    for x in (left-trim,right):
        strip(edge,x,x+trim,low,high,.162)
    split=left+(right-left)*(.31 if style in ('beigeBrick','greyBrick') else .5)
    strip('Alu',split-.029,split+.029,low,high,.15)
    if high-low>1.55:
        strip('Alu',left,split,low+.59,low+.645,.155)
    # The outer reveal and top of the sill have independent normals.
    submit('Alu',[point(left-.12,low,.07),point(left-.12,low,.26),
                  point(right+.12,low,.26),point(right+.12,low,.07)])
    strip('Alu',left-.12,right+.12,low-.078,low,.26)
    for x,sign in [(left,1),(right,-1)]:
        side=[point(x,low,.085),point(x,low,.163),point(x,high,.163),point(x,high,.085)]
        submit(edge,side if sign<0 else side[::-1])
