"""B_3550 courtyard elevations, in the original wall frames (metres).

2025 visit: the two NW elevations are offset by the NE glazed return.
The image of the entrance ties the projecting NW corner to the BORI sign.
Only those three walls were seen. All dimensions except the GIS wall
lengths and the registered maximum height are visual approximations.
"""
from math import cos, sin, pi

from architecture import block
from fieldwork import lettering


FLAT = 8.45


def _view(normal, width, mid):
    if normal.y > .85 and normal.x < -.45:
        if 7.30 < width < 7.58 and mid.x < 0:
            return 'entry'
        if 6.85 < width < 7.19 and mid.x > 0:
            return 'recess'
    if normal.x > .85 and normal.y > .45 and 6.85 < width < 7.19 and mid.x < 0:
        return 'return'
    return None


def applies(key, normal, width, mid):
    """True only for the three photographed façades, not inferred walls."""
    return key == 'B_3550' and _view(normal, width, mid) is not None


class Wall:
    def __init__(self, component, wall, width):
        # x increases to the viewer's right; the block helper uses inward Y.
        self.width = width
        self.at = lambda x, y, z: wall(x - width/2, y, z)
        self.trim = component('Trim')
        self.skin = component('Facade')
        self.sign = component('Sign')

    def panel(self, mat, left, right, lo, hi, depth=.036):
        self.skin(mat, [self.at(x, -depth, z) for x,z in
                        ((left,lo),(right,lo),(right,hi),(left,hi))])

    def box(self, mat, left, right, lo, hi, a, b):
        block(self.trim, mat, self.at, left, right, -b, -a, lo, hi)

    def brick(self, top):
        w = self.width
        self.panel('Brick', 0, w, .01, top)
        self.box('Earth', 0, w, .012, .13, .02, .069)
        self.box('Zinc', 0, w, top-.081, top, .008, .127)

    def lintel(self, l, r, z):
        # Soldier course across the head of each opening. Keep the grey
        # joints separate from the texture on the red stretcher courses.
        self.panel('Concrete', l-.045, r+.045, z, z+.125, .066)
        n = max(2, round((r-l+.09)/.087))
        step = (r-l+.09)/n
        for j in range(n):
            x = l-.045+j*step
            color = ('Brick','Clay','Brick','Brick','Rose','Clay','Brick')[j%7]
            self.box(color, x+.0045, x+step-.0045, z+.006, z+.122, .055, .101)

    def window(self, l, r, lo, hi, panes, *, blind=False, split=0, lintel=True):
        """Black frames, masonry reveals, sill and a separate window plane."""
        if lintel:
            self.lintel(l,r,hi)
        self.panel('Obsidian', l,r,lo,hi,.078)
        self.box('Graphite', l-.04,r+.04,lo-.043,lo+.018,.047,.211)
        for x in (l,r-.062):
            self.box('Obsidian',x,x+.062,lo,hi,.036,.159)
        for z in (lo+.014,hi-.069):
            self.box('Obsidian',l+.062,r-.062,z,z+.064,.04,.162)
        pitch = (r-l-.124)/panes
        for j in range(panes):
            x = l+.062+j*pitch
            self.panel('Smoked' if j%3!=1 else 'Pane3',
                       x+.019,x+pitch-.019,lo+.079,hi-.07,.111)
            if blind:
                self.panel('Blind', x+.024,x+pitch-.024,lo+.97,hi-.08,.118)
                for i in range(9):
                    z = lo+.982+i*.039
                    self.panel('Alu',x+.024,x+pitch-.024,z,z+.012,.122)
            if j:
                self.box('Obsidian',x-.026,x+.026,lo+.068,hi-.064,.079,.166)
        if split:
            self.box('Obsidian',l+.048,r-.048,split,split+.063,.118,.171)

    def guard(self, left, right, z):
        """Juliet railing with short brackets anchored into each jamb."""
        for x in (left, right-.052):
            for dz in (0,.82):
                self.box('Graphite',x,x+.052,z+dz,z+dz+.061,.047,.365)
        for dz in (.014,.118,.843):
            self.box('Obsidian',left-.056,right+.056,z+dz,z+dz+.043,.297,.367)
        n = max(2,round((right-left)/.132))
        for j in range(n+1):
            x = left+.018+(right-left-.036)*j/n
            d = .021 if j%6==0 else .012
            self.box('Obsidian',x-d,x+d,z+.051,z+.871,.312,.349)

    def canopy(self, l, r, z, depth):
        """Gray sloping canopy, black edge sections and triangular brackets."""
        def shed(x, y, local_z):
            return self.at(x, y, z+local_z+.113*y)
        block(self.trim,'Zinc',shed,l,r,-depth,.014,-.056,0)
        block(self.trim,'Obsidian',shed,l,r,-depth-.027,-depth+.03,-.127,-.026)
        count = max(1,round((r-l)/.89))
        for i in range(count+1):
            x = l+.03+(r-l-.06)*i/count
            block(self.trim,'Steel',shed,x-.024,x+.024,-depth,-.019,-.114,-.052)
            def brace(u,y,t):
                return self.at(u,y,z+t-.395-.26*y/depth)
            block(self.trim,'Graphite',brace,x-.019,x+.019,-depth*.87,-.035,-.031,.017)

    def lamp(self,x,z):
        self.box('Steel',x-.071,x+.071,z-.117,z+.117,.045,.124)
        self.box('Light',x-.063,x+.063,z-.09,z+.089,.124,.214)
        for dz in (-.109,.088):
            self.box('Obsidian',x-.075,x+.075,z+dz,z+dz+.02,.108,.225)

    def condenser(self,x,z):
        """Single fan visible above the entrance canopy, without brand text."""
        self.box('Frame',x-.44,x+.44,z,z+.65,.748,1.18)
        self.box('Alu',x-.45,x+.45,z+.634,z+.664,.738,1.19)
        cx,cz=x-.098,z+.326
        circle = [(cos(j*pi/16),sin(j*pi/16)) for j in range(32)]
        fan = [self.at(cx+.267*u,-1.19,cz+.267*v) for u,v in circle]
        self.trim('Graphite',fan,[(0,j,j+1) for j in range(1,31)])
        for radius in (.076,.135,.19,.244,.274):
            ring = [self.at(cx+r*u,-1.207,cz+r*v)
                    for r in (radius-.011,radius) for u,v in circle]
            self.trim('Alu',ring,[(i,i+32,32+(i+1)%32,(i+1)%32) for i in range(32)])
        self.box('Alu',cx-.007,cx+.007,cz-.271,cz+.271,1.178,1.212)
        self.box('Alu',cx-.269,cx+.269,cz-.007,cz+.007,1.178,1.212)
        for j in range(10):
            self.panel('Steel',x+.255,x+.391,z+.08+.048*j,z+.099+.048*j,1.192)
        for dx in (-.314,.29):
            self.box('Steel',x+dx,x+dx+.069,z-.054,z,.723,1.227)


def _rear_of_court(b, eave):
    w=b.width
    b.brick(eave)
    # Narrow glazed screens at the east end, followed by two larger bays.
    b.window(.035,1.59,.12,3.33,3,split=2.39,lintel=False)
    b.window(1.88,3.93,.15,2.83,3,blind=True)
    b.window(4.37,w-.32,.15,2.83,3,blind=True)
    b.box('Obsidian',4.41,5.23,1.68,1.748,.113,.193)
    b.window(w-2.13,w-.15,4.46,6.44,2)
    b.guard(w-2.18,w-.12,4.48)
    b.canopy(w-2.5,w,6.72,.61)
    b.canopy(0,w,3.66,.98)
    for x in (1.05,2.87,5.53):
        b.lamp(x,3.14)
    b.box('Graphite',1.56,w,.016,.13,.03,.76)
    b.box('Zinc',1.85,1.948,3.69,eave-.06,.04,.157)


def _return(b):
    w=b.width
    b.brick(FLAT)
    # Individually framed folding doors on the side facing the parking court.
    b.window(.63,w-.31,.14,2.98,4)
    for j in range(1,4):
        x=.63+j*(w-.94)/4
        for z in (.33,1.34,2.55):
            b.box('Alu',x-.013,x+.014,z,z+.102,.166,.19)
    for x in (.5,2.58,4.72):
        b.lamp(x,3.24)
    b.box('Concrete',0,w,3.51,3.645,.012,.31)
    b.canopy(0,w,3.67,.94)
    for a,c in ((.21,2.89),(3.78,w-.52)):
        b.window(a,c,4.52,6.48,2)
        b.guard(a-.036,c+.035,4.53)
    b.canopy(.052,2.99,6.77,.635)
    b.box('Graphite',0,w,.015,.124,.02,.819)
    # Short railing visible beside the glazing; no posts in the open doorway.
    for j in range(7):
        x=.95+j*(w-1.31)/6
        b.box('Obsidian',x-.029,x+.029,.12,.823,.731,.796)
        b.box('Light',x-.055,x+.055,.82,.92,.708,.82)
    for z in (.196,.387,.594):
        b.box('Graphite',.95,w-.36,z,z+.023,.747,.774)


def _entry(b):
    w=b.width
    b.brick(FLAT)
    # Two transomed glass leaves and narrow fixed lights. Lower panels are
    # frosted, leaving the upper lights visibly distinct at street scale.
    b.lintel(.782,3.17,3.29)
    b.panel('Obsidian',.782,3.17,.156,3.29,.079)
    for x in (.81,1.233,2.72,3.142):
        b.box('Obsidian',x-.028,x+.028,.156,3.29,.053,.168)
    for z in (.156,2.369,3.227):
        b.box('Obsidian',.81,3.142,z,z+.063,.082,.174)
    for l,r in ((.838,1.205),(1.261,2.692),(2.748,3.114)):
        b.panel('Smoked',l,r,2.432,3.227,.111)
        b.panel('Pane3',l,r,.219,2.369,.108)
        b.panel('Blind',l,r,.248,1.065,.123)
    b.box('Steel',1.963,1.989,.219,2.369,.124,.156)
    for x in (1.865,2.09):
        b.box('Graphite',x-.016,x+.016,.82,1.61,.19,.234)
        for z in (.87,1.56):
            b.box('Graphite',x-.015,x+.015,z,z+.025,.127,.222)
    b.box('Stone',.01,3.54,.018,.139,.02,.752)
    b.box('Alu',.01,3.54,.138,.155,.02,.759)
    b.box('Brass',.029,.748,2.49,2.822,.044,.173)
    lettering(b.sign,b.at,'BORI','Frame',.389,2.654,.191,.491,.178)
    b.box('Brass',.014,.055,2.49,2.821,-.33,.166)
    b.box('Alu',3.44,3.92,2.33,2.889,.04,.102)
    # Only the near corner and first bays are visible in the public photo.
    for l,r in ((.62,2.632),(3.285,4.782),(5.42,6.997)):
        b.window(l,r,4.49,6.51,2)
        b.guard(l-.041,r+.041,4.50)
    b.window(4.233,6.932,.19,3.23,3,split=2.36)
    b.box('Frame',0,w,3.51,3.65,.008,.29)
    b.box('Stone',1.07,w,3.56,4.018,.025,1.289)
    b.box('Concrete',1.04,w,4.018,4.075,.014,1.325)
    b.condenser(2.966,4.129)
    for x in (1.38,3.27,5.13):
        b.box('Light',x-.057,x+.057,3.511,3.572,.676,.796)
    b.box('Steel',1.94,1.959,3.32,3.563,.826,.853)
    b.box('Light',1.88,2.013,3.191,3.346,.778,.911)
    for x in (1.854,2.022):
        b.box('Brass',x,x+.023,3.179,3.371,.76,.937)


def _inferred(b, normal, eave):
    """Continue the visible material. Other windows are illustrative only."""
    w=b.width
    b.brick(FLAT if w<4 else eave)
    if w<4:
        return
    n=max(2,round(w/4.25))
    for j in range(n):
        center=(j+.5)*w/n
        b.window(center-.691,center+.691,1.016,2.67,2)
        b.window(center-.772,center+.772,4.63,6.38,2)
    b.box('Zinc',.261,.361,.167,eave-.01,.036,.161)


def facade(key,component,wall,width,h,count,normal,mid):
    if key!='B_3550':
        return False
    assert count==2
    b=Wall(component,wall,width)
    elevation=_view(normal,width,mid)
    if elevation=='recess':
        _rear_of_court(b,h)
    elif elevation=='return':
        _return(b)
    elif elevation=='entry':
        _entry(b)
    else:
        _inferred(b,normal,h)
    return True


def build(obj,component,h,batches):
    """Match the set-back hipped roof and the square flat-roofed sign wing."""
    assert obj.name=='B_3550' and abs(h-11.45)<.001
    for name in list(batches):
        if name[0]==obj.name:del batches[name]
    from mathutils import Vector
    from collections import Counter
    from bpy import data
    mesh=obj.data
    assert len(mesh.vertices)==16
    eave=7.45
    # Ground loop in CCW order from the actual survey. Front short walls are
    # 7.02, 6.99, and 7.45 m, running around the inside of the parking court.
    ring=(15,14,10,9,11,4,3,5)
    foot=[mesh.vertices[i].co.copy() for i in ring]
    assert all(abs(p.z)<.001 for p in foot)
    corners=[(v.x,v.y,eave if i in (1,2,3) else FLAT) for i,v in enumerate(foot)]
    vertices=[tuple(p) for p in foot]+corners
    flat,front=foot[4],foot[3]
    normal=Vector(((front-flat).y,-(front-flat).x,0)).normalized()
    seam=foot[0].lerp(foot[1],(flat-foot[0]).dot(normal)/(foot[1]-foot[0]).dot(normal))
    # S: seam on rear wall. C: inner corner. Two shared ridges at the
    # highest register plane. Keep the lower wall loop unsplit.
    vertices.extend([(seam.x,seam.y,FLAT),(seam.x,seam.y,eave),(flat.x,flat.y,eave)])
    west=seam.lerp(foot[1],.5)
    east=foot[3].lerp(foot[2],.5)
    for t in (.23,.78):
        c=west.lerp(east,t)
        vertices.append((c.x,c.y,h))
    # CCW top cap, CW bottom. Reuse the GIS triangulation for the plinth.
    faces=[tuple(ring.index(i) for i in f.vertices) for f in mesh.polygons if f.normal.z<-.99]
    assert len(faces)==6
    for i in range(8):
        j=(i+1)%8
        if i==0:faces.append((0,1,9,17,16,8))
        elif i==3:faces.append((3,4,18,11))
        elif i==4:faces.append((4,5,13,12,18))
        else:faces.append((i,j,j+8,i+8))
    faces.append((18,12,16,17))
    # Triangulate the small notch of the flat return explicitly.
    deck=[(16,12,15),(12,13,15),(15,13,14),(8,16,15)]
    slopes=[(17,9,19),(9,10,20),(9,20,19),(10,11,20),(11,18,20),(18,17,19),(18,19,20)]
    faces+=deck+slopes
    edges=Counter((a,b) for loop in faces for a,b in zip(loop,loop[1:]+loop[:1]))
    assert all(n==1 and edges[(b,a)]==1 for (a,b),n in edges.items()),obj.name
    mesh.clear_geometry()
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    mesh.materials[0]=data.materials['Brick']
    assert min(f.normal.z for f in list(mesh.polygons)[-len(deck+slopes):])>.2
    roof=component('Roof')
    trim=component('Trim')
    anchor=obj.location
    def xyz(i):return Vector(vertices[i])+anchor
    for triangles,material in ((deck,'Roof0'),(slopes,'Zinc')):
        for f in triangles:
            roof(material,[tuple(xyz(i)+Vector((0,0,.024))) for i in f])
    # Slim raised folds running down the metal roof. Ridges are clipped at the hips.
    for a,b,c,d in [(17,11,19,20),(9,10,19,20)]:
        edge=xyz(b)-xyz(a)
        for j in range(1,27):
            start=xyz(a).lerp(xyz(b),j/27)
            end=xyz(c).lerp(xyz(d),j/27)
            n=edge.normalized()*.017
            trim('Alu',[tuple(p+Vector((0,0,.047))) for p in (start-n,start+n,end+n,end-n)])
    for a,b in ((16,12),(12,13),(13,14),(14,15),(15,8),(8,16)):
        a,b=xyz(a),xyz(b)
        width=(b-a).length
        ux,uy=(b.x-a.x)/width,(b.y-a.y)/width
        def edge_frame(x,y,z):
            return a.x+ux*x-uy*y,a.y+uy*x+ux*y,z
        block(trim,'Stone',edge_frame,0,width,-.06,.18,FLAT+.018,FLAT+.21)
        block(trim,'Alu',edge_frame,-.035,width+.035,-.079,.202,FLAT+.21,FLAT+.256)
    observed=0
    for a,b in zip(foot,foot[1:]+foot[:1]):
        width=(b-a).length
        dx,dy=(b.x-a.x)/width,(b.y-a.y)/width
        normal=Vector((dy,-dx,0))
        mid=(a+b)*.5
        def wall(x,y,z):
            x+=width*.5
            return anchor.x+a.x+x*dx-y*dy,anchor.y+a.y+x*dy+y*dx,z
        assert facade(obj.name,component,wall,width,eave,2,normal,mid)
        observed+=int(applies(obj.name,normal,width,mid))
        if _view(normal,width,mid)=='recess':
            # The dormer faces the court and penetrates the rising hip.
            center=4.27-width/2
            block(trim,'Zinc',wall,center-1.06,center+1.06,.31,2.01,7.58,8.91)
            block(trim,'Graphite',wall,center-1.14,center+1.14,.22,2.04,8.91,9.03)
            block(trim,'Frame',wall,center-.88,center+.88,.27,.314,7.91,8.69)
            for x in (center-.798,center+.029):
                block(trim,'Pane2',wall,x,x+.77,.249,.269,7.97,8.64)
    assert observed==3
    obj['profile']='bori'
    obj['photo_elevations']=observed
    obj['flat_roof_estimate_m']=FLAT
    obj['eave_estimate_m']=eave
