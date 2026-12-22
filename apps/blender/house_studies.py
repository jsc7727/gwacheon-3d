"""Additional observed residential fronts. See the supplementary street reviews.

The existing GIS walls, register heights and pitched roof meshes remain in
place. The wall frame runs from the viewer's left to right. All accessory
dimensions, colour matches, mullions and railing spacing are estimates.
"""
from architecture import block


def applies(key, normal, width, mid):
    """Select the actual wall returns, excluding obscured sides of each house."""
    if key == 'B_3531':
        return normal.y > .97 and mid.y > 5 and 1.8 < width < 7
    if key == 'B_9854':
        return normal.x < -.97 and mid.x < -6 and 11 < width < 11.3
    if key == 'B_11052':
        return ((normal.x > .92 and 13 < width < 13.3 and mid.x > 6)
                or (normal.y > .93 and 7 < width < 7.5 and mid.x > 5))
    if key == 'B_417':
        return normal.x < -.95 and mid.x < -5 and 14.5 < width < 14.8
    if key == 'B_418':
        return normal.x < -.98 and width>7
    if key == 'B_434':
        return (normal.x < -.98 and width>8) or (normal.y < -.98 and width>5)
    if key == 'B_415':
        return normal.y < -.95 and width>5
    if key == 'B_3108':
        return normal.y>.55
    if key == 'B_7847':
        return normal.y<-.95 or normal.x<-.96
    if key == 'B_3066':
        return normal.y<-.95 and width>12
    return False


class _Wall:
    def __init__(self, component, wall, width, h):
        self.skin, self.trim = component('Facade'), component('Trim')
        self.w, self.h = width, h
        # 0..width in metres. Positive depth is outward in the helpers below.
        self.frame = lambda x, y, z: wall(x-width/2, y, z)

    def face(self, mat, points, depth):
        self.skin(mat, [self.frame(x, -depth, z) for x,z in points])

    def rect(self, mat, l, r, low, high, depth):
        self.face(mat, [(l,low),(r,low),(r,high),(l,high)], depth)

    def box(self, mat, l, r, low, high, near, far):
        block(self.trim, mat, self.frame, l,r,-far,-near,low,high)

    def base(self, finish):
        self.rect(finish, 0, self.w, .01, self.h, .038)
        self.box('Stone', 0, self.w, .015, .22, .025, .105)

    def rake(self, mat, l, r, z1, z2, depth, thick=.15):
        def slope(x, y, z):
            return self.frame(x, y, z + z1 + (x-l)*(z2-z1)/(r-l))
        block(self.trim, mat, slope, l,r,-depth,.025,-thick,0)

    def window(self, x, width, low, high, frame, panes, depth=.21, transom=False):
        """Framed glass with visible reveals, sill, rails and divided lights."""
        l, r = x-width*.5, x+width*.5
        self.rect('Shade', l, r, low, high, depth-.051)
        for u in (l, r-.072):
            self.box(frame, u, u+.072, low, high, .029, depth)
        for z in (low, high-.063):
            self.box(frame, l+.072, r-.072, z, z+.063, .033, depth)
        self.box(frame, l-.05, r+.05, low-.057, low, .03, depth+.088)
        step = (width-.144)/panes
        for j in range(panes):
            a = l+.072+j*step
            self.rect('Pane3' if j%2 == 0 else 'Smoked', a+.025,a+step-.025,
                      low+.07,high-.073,depth-.038)
            if j:
                self.box(frame, a-.023, a+.023, low+.061, high-.061, depth-.062, depth+.012)
        if transom:
            z = low+.31*(high-low)
            self.box(frame, l+.058, r-.058, z,z+.046,depth-.034,depth+.018)

    def rail(self, l, r, level, depth):
        self.box('Graphite', l, r, level-.18, level, .019, depth+.051)
        for dz in (.13, 1.026):
            self.box('Obsidian', l, r, level+dz, level+dz+.061, depth-.07, depth+.021)
        n = max(1, round((r-l-.044)/.148))
        for j in range(n+1):
            x = l+.022+j*(r-l-.044)/n
            w = .021 if j%6 else .032
            self.box('Steel', x-w, x+w, level, level+1.03, depth-.057, depth-.016)
        for x in (l, r-.055):
            for dz in (.13, .55, 1.026):
                self.box('Graphite', x, x+.055, level+dz, level+dz+.052, .065, depth-.072)


def _ga_il_26(b, mid):
    """North side. The notch between the two gabled fronts is a separate wall."""
    w,h = b.w,b.h
    b.base('Sand')
    # A few contrasting stretcher faces over the shared brick texture.
    for j in range(2, int(h/.15)-1):
        for k in range(j%5, int(w/.48)-1, 6):
            x = .48*k+.23*(j%2)
            b.rect(('Clay','Ivory','Rose')[(k+2*j)%3], x+.017, x+.28, .15*j, .15*j+.096, .044)
    if w < 2:
        # The narrow return sits below the valley between the two ridges.
        b.box('Earth',0,w,h-.18,h,.03,.31)
        b.window(.52*w, .75, 3.62, 5.31, 'Bark', 1)
        b.window(.52*w, .75, 6.28, 7.88, 'Bark', 1)
        return
    left = mid.x > 0
    if left:
        l,center,r,peak = .28,.42*w,.81*w,9.58
        b.window(.31*w, 1.83, .92, 2.29, 'Bark', 2)
        b.window(.78*w, 1.12, 1.24, 2.3, 'Bark', 1)
        b.window(.36*w, 2.34, 3.27, 5.03, 'Bark', 3, transom=True)
        b.window(.76*w, 1.08, 3.61, 4.92, 'Bark', 1)
        b.window(.42*w, 1.62, 6.06, 7.54, 'Bark', 2)
    else:
        l,center,r,peak = -.42,.47*w,w+.22,10.44
        # Wide garage opening, dark horizontal door courses and balcony above.
        b.box('Earth', .44, w-.36, .055, 2.48, .03, .19)
        for j in range(8):
            low = .13 + .276*j
            b.rect('Bark', .56, w-.48, low, low+.257, .216)
        b.box('Graphite', .37, w-.29, 2.46, 2.7, .06, 1.34)
        b.window(.52*w, 3.04, 2.82, 5.22, 'Bark', 3)
        b.rail(.24, w-.15, 2.85, 1.29)
        b.window(.46*w, 2.48, 6.06, 7.77, 'Bark', 2, transom=True)
    b.face('Sand', [(l,h-.046),(r,h-.046),(center,peak)], .16)
    b.rake('Bark', l-.10, center, h-.15, peak, .46)
    b.rake('Bark', center, r+.10, peak, h-.15, .46)
    b.window(center, .59 if left else .72, h+.13, h+(.72 if left else .85), 'Earth', 1, .259)


def _ga_il_15(b):
    """West gable with a low blue-green face and dark fascia."""
    w,h = b.w,b.h
    b.base('PearlWhite')
    for j in range(1, 12):
        z = h*j/12
        b.rect('Alu', 0,w,z,z+.024,.052)
        b.rect('Concrete', 0,w,z-.023,z,.055)
    # The undergrowth hides the rest of this elevation.
    for x in (.28*w, .69*w):
        b.window(x, 1.51, 1.98, 2.64, 'Graphite', 2, .155)
    b.face('Teal', [(0,h),(w,h),(w/2,4.86)], .048)
    b.rake('Obsidian', -.25,w/2,h-.063,4.86,.35,.108)
    b.rake('Obsidian', w/2,w+.25,4.86,h-.063,.35,.108)
    b.box('Obsidian', -.08,w+.08,h-.12,h,.027,.24)


def _chan_um_ul(b, count, normal):
    """Red brick front and continuous two-storey grey corner reveal."""
    w,h = b.w,b.h
    b.base('Brick')
    east = normal.x > .92
    start,end = (h+1.96, h) if east else (h,h+2.31)
    b.face('Brick', [(0,h),(w,h),(0,start)] if east else
           [(0,h),(w,h),(w,end)], .038)
    b.rake('Graphite', 0,w,start,end,.354,.19)
    story = h/count
    l,r = (w-2.26, w) if east else (0,1.88)
    b.box('Graphite', l,r,.18,story*2+.05,.03,.24)
    for i in range(2):
        z = i*story
        b.window((l+r)/2, r-l-.21, z+.51, z+story-.35, 'Steel', 2, .31, transom=True)
        if east:
            for x in (1.81,5.11,8.47):
                b.window(x, 1.72, z+.98, z+story-.73, 'Obsidian', 2)
        else:
            b.window(4.66, 1.78, z+.94, z+story-.64, 'Obsidian', 2)
    # The projection of the lower balcony and roof return reads as a setback.
    # Keep the GIS shell untouched. No upper interior geometry is implied.
    z = story*2 + .12
    if east:
        b.box('Shade', 1.2,w-.37,z,h-.22,.04,.096)
        b.window(4.05, 3.82, z+.06, h-.52, 'Obsidian', 4)
        b.window(9.09, 2.91, z+.06, h-.52, 'Obsidian', 3)
        b.rail(.86,w-.14,z,1.12)
        b.box('Graphite', .63,w+.11,h-.27,h,.024,1.22)
        for x in (.84,w-.29):
            b.box('Steel', x,x+.128,z,h-.27,.891,1.062)
        # Cap both reveals where the two window banks meet at right angles.
        b.box('Graphite', w-.018,w+.249,.18,story*2+.05,-.017,.249)
    else:
        b.window(4.75, 1.88, z+.83, h-.87, 'Obsidian', 2)
        b.box('Graphite', 0,w,h-.21,h,.025,.51)


def _ga_il_22(b):
    """Northwest view with a glazed projecting bay and a blank brick end."""
    w,h = b.w,b.h
    b.base('Sand')
    l,r = .68,6.27
    b.window((l+r)/2, 2.63, 1.11, 2.69, 'Earth', 3)
    b.box('PearlWhite', l-.14,r+.14,3.23,3.61,.03,1.12)
    b.box('Frame', l-.19,r+.19,h-.37,h,.035,1.21)
    b.window((l+r)/2, r-l, 3.63, h-.37, 'Frame', 6, 1.027, transom=True)
    for x,side in ((l,-1),(r,1)):
        b.box('Frame', x-.079,x+.079,3.61,h-.37,.02,1.093)
        a = x+side*.086
        face = [b.frame(a,y,z) for y,z in ((-1.,3.71),(-.07,3.71),(-.07,h-.45),(-1.,h-.45))]
        b.skin('Pane0', face if side == 1 else face[::-1])
    for x in (8.21,9.57):
        b.window(x, .68, 3.59, 6.53, 'Earth', 1, .187, transom=True)
    b.box('Graphite', -.20, w+.20,h-.143,h,.022,.46)


def facade(key, component, wall, width, h, count, normal, mid):
    if not applies(key, normal, width, mid):
        return False
    bay = _Wall(component, wall, width, h)
    if key == 'B_3531':
        _ga_il_26(bay, mid)
    elif key == 'B_9854':
        _ga_il_15(bay)
    elif key == 'B_11052':
        _chan_um_ul(bay, count, normal)
    elif key=='B_417':
        _ga_il_22(bay)
    else:
        _additional(key,bay,normal)
    return True



def _arch(b,x,z,r,mat):
    from math import pi,sin,cos
    for j in range(18):
        a,c=pi*j/18,pi*(j+1)/18
        def arc(u,rad):return (x+rad*cos(u),z+rad*sin(u))
        b.face('Pane3',[(x,z),arc(a,r),arc(c,r)],.202)
        b.face(mat,[arc(a,r),arc(a,r+.093),arc(c,r+.093),arc(c,r)],.228)
    b.box(mat,x-r,x+r,z-.062,z+.018,.13,.25)
    b.box(mat,x-.03,x+.03,z,z+r,.22,.28)


def _additional(key,b,normal):
    w,h=b.w,b.h
    if key=='B_3108':
        # The metal sheet is only visible on the rear edges of the slab.
        b.base('Concrete' if normal.x>0 else 'Sand')
        b.box('Blue',0,w,h-.66,h,.029,.41)
        for i in range(round(w/.132)):
            x=.04+.132*i
            b.box('Pane1',x,x+.028,h-.65,h,.40,.425)
        if normal.x>0:
            b.window(.66*w,1.55,h*.45,h*.69,'Frame',2)
        else:
            for j in range(int((h-.7)/.22)):
                z=j*.22
                b.rect('Earth',0,w,z,z+.024,.064)
            for x in (.28,.73):b.window(x*w,2.66,.83,h-.89,'Frame',3)
    elif key=='B_7847':
        b.base('PearlWhite')
        b.rect('Stone',0,w,0,h*.31,.059)
        for j in range(1,11):
            b.rect('Zinc',0,w,h*j/11,h*j/11+.027,.073)
        for j in range(1,9):
            b.rect('Zinc',w*j/9,w*j/9+.025,.03,h,.074)
        for j in range(1,3):
            z=(j+.19)*h/3
            b.window(.41*w,2.5,z,z+h*.215,'Frame',2,transom=True)
            b.window(.8*w,1.14,z+.83,z+2.03,'Frame',2)
        b.box('Graphite',-.12,w+.12,h-.2,h,.02,.46)
    elif key=='B_415':
        b.base('Clay')
        x=.6*w if b.w<6 else .5*w
        b.window(x,2.62,.67,3.08,'Sand',2,.33,True)
        b.box('Concrete',x-1.52,x+1.52,.39,.66,.01,.46)
        b.box('Graphite',0,w,h-.27,h,.035,.51)
        _arch(b,x,h-.98,.78,'Steel')
    elif key=='B_434':
        b.base('Sand')
        if normal.x<-.9:
            b.window(.32*w,1.85,1.39,2.73,'Earth',2)
            b.window(.77*w,2.12,1.01,3.04,'Earth',2)
            b.window(.51*w,1.21,h-.93,h-.16,'Earth',1)
        else:
            for u in (.24,.68):b.window(u*w,2,.69,2.96,'Earth',2)
        b.rail(.13,w-.13,.54,.89)
        b.box('Earth',0,w,h-.16,h,.015,.47)
    elif key=='B_418':
        b.base('Ivory')
        for j in range(6):
            for i in range(11):
                x=(i+.4)*w/11
                b.rect('Sand',x,x+.12,h*(j+.3)/6,h*(j+.3)/6+.14,.055)
        b.window(w*.47,1.96,h-.2-2,h-1.06,'Frame',3)
        _arch(b,w*.47,h-.992,.96,'Frame')
        b.box('Frame',.24,w*.54,h*.34,h*.34+.16,.02,.67)
        b.window(.31*w,1.53,.14,h*.34,'Graphite',1)
    else:
        # Only the exposed two-storey end can be assigned confidently.
        b.base('Clay')
        for j in range(2):
            b.window(.64*w,3.96,.62+j*h*.409,2.86+j*h*.409,'Frame',3)
        x=.64*w
        z=h-.98
        from math import cos,sin,pi
        for i in range(20):
            def rim(r,j):return x+r*cos(j*pi/10),z+r*sin(j*pi/10)
            b.face('Pane3',[(x,z),rim(.42,i),rim(.42,i+1)],.186)
            b.face('Earth',[rim(.42,i),rim(.53,i),rim(.53,i+1),rim(.42,i+1)],.19)
        b.rake('Earth',.31*w,x,h-1.45,h-.09,.45)
        b.rake('Earth',x,w,h-.09,h-1.45,.45)
