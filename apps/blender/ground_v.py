"""Visang ground V. Photo study in metres for B_12092, pending Blender review.

The long and short runs and every vertex in the curved corners come from the
municipal polygon. Floor breaks, cladding and the two sloping white bands are
visual fits. Keep the solid, plinth datum, roof zones and equipment untouched.
"""
from math import ceil, cos, hypot, pi, sin

from architecture import block
from frontage_grade import Pavement

KEY = 'B_12092'
A, B = (150.356, -533.959), (123.897, -553.351)
W = hypot(B[0]-A[0], B[1]-A[1])
U, V = (B[0]-A[0])/W, (B[1]-A[1])/W
# Local x increases to the right seen from the street. Positive d faces NW.
# Stations give x, inner depth, outer depth, top elevation and slab thickness.
LOWER = (
    (-7.4, 8.4, 16.1, 1.45, .56), (-5., 5.4, 15.84, 1.58, .66),
    (0., .02, 14.38, 2.13, .92), (5., .02, 12.05, 2.92, 1.08),
    (10., .02, 10.18, 3.67, 1.14), (13., .02, 9.38, 4.03, 1.17),
    (15., .02, 8.77, 4.12, 1.12), (20., .02, 7.16, 4.12, .96),
    (26., .02, 5.32, 4.12, .83), (33., .02, 3.28, 4.12, .72),
    (36.4, .02, 2.29, 4.12, .56), (36.95, .02, 2.10, 4.12, .39))
UPPER = (
    (-12.4, -1.55, 5.7, 7.43, .36), (-11.95, -2.7, 6.66, 7.47, .59),
    (-10.8, -3.8, 7.67, 7.45, .81), (-9.4, -4.1, 8.28, 7.35, .94),
    (-6., -3.58, 8.9, 7.07, 1.09), (-4., -1.21, 9.08, 6.82, 1.12),
    (0., .02, 9.16, 6.37, 1.09), (5., .02, 9.07, 5.63, .93),
    (10., .02, 8.94, 4.86, .73), (15., .02, 8.18, 4.13, .55))
# The elevated terraces are visual detail, not additional walk surfaces.
PIERS = ((1.4, 3.6, .36), (8.45, 3.6, .39), (15.5, 3.6, .39),
         (22.55, 3.6, .39), (29.6, 3.25, .39), (35.48, 1.72, .34),
         (-9.3, 2.1, .32), (-6.35, .72, .32))
STAIR = (38.35, 41.1, -11.28, -1.14)


def xy(x, d):
    return A[0]+U*x+V*d, A[1]+V*x-U*d


def frame(x, y, z):
    return *xy(x, -y), z


def obstacles():
    def ring(l, r, b, t):
        return [[round(a, 4) for a in xy(x, d)] for x, d in ((l,b),(r,b),(r,t),(l,t))]
    # Do not route the player under the low end of the folded wing.
    low = [(x,b) for x,b,*_ in LOWER[:4]] + [(x,d) for x,b,d,*_ in LOWER[:4][::-1]]
    return [ring(x-r, x+r, d-r, d+r) for x, d, r in PIERS] + [
        ring(*STAIR), [[round(a,4) for a in xy(x,d)] for x,d in low]]


def _rim(obj):
    # Restore the ordered boundary independently of Blender face order.
    points = [tuple((v.co+obj.location)[:2]) for v in obj.data.vertices]
    nxt = {f.vertices[0]:f.vertices[1] for f in obj.data.polygons if len(f.vertices)==4}
    assert len(nxt)==37
    i = min(nxt, key=lambda j: hypot(points[j][0]-A[0], points[j][1]-A[1]))
    ring = []
    while i in nxt:
        ring.append(points[i])
        i = nxt.pop(i)
    assert not nxt and points[i]==ring[0]
    assert all(hypot(x-u,y-v)<.003 for (x,y),(u,v) in zip(ring,(A,B)))
    # Miter vectors keep all the curved corners closed across material seams.
    normals = []
    for (x,y),(u,v) in zip(ring,ring[1:]+ring[:1]):
        w = hypot(u-x,v-y)
        normals.append(((v-y)/w,(x-u)/w))
    verts = []
    for (x,y),(a,b),(c,d) in zip(ring,normals[-1:]+normals[:-1],normals):
        k = 1+a*c+b*d
        verts.append((x,y,(a+c)/k,(b+d)/k))
    return verts


class Envelope:
    def __init__(self, obj, component, height):
        self.h = height
        self.skin = component('Facade')
        self.trim = component('Elevation')
        self.glass = component('Glazing')
        self.detail = component('Detail')
        self.sign = component('Sign')
        self.surface = Pavement(obj, margin=21.)

    def foot(self, x, d):
        return self.surface(*xy(x,d),clip=False)

    def box(self, mat, a, b, d, e, z, t):
        assert a<b and d<e and z<t, (mat,a,b,d,e,z,t)
        block(self.detail,mat,frame,a,b,-e,-d,z,t)

    def face(self, left, right, front):
        x,y,a,b = left
        u,v,c,d = right
        width = hypot(u-x,v-y)
        # Wide opaque blades alternate with panes. Long wall module counts
        # and unobserved rear finishes are estimates, not an as-built schedule.
        count = 17 if front else max(1,round(width/1.94))
        bay = width/count

        def p(s,depth,z):
            q = s/width
            return (x+(u-x)*q+depth*(a+(c-a)*q), y+(v-y)*q+depth*(b+(d-b)*q), z)

        def panel(kind,mat,l,r,lo,hi,depth):
            kind(mat,[p(l,depth,lo),p(r,depth,lo),p(r,depth,hi),p(l,depth,hi)])

        def sill(mat,l,r,depth):
            n = ceil((r-l)/.16)
            verts = []
            for i in range(n+1):
                east,north,_ = p(l+(r-l)*i/n,depth,0)
                low = self.surface(east,north,clip=False)-.022
                verts.extend([(east,north,low),(east,north,3.38)])
            self.glass(mat,verts,[(j,j+2,j+3,j+1) for j in range(0,2*n,2)])

        bottom,cap = 11.16,self.h-3.55
        pitch = (cap-bottom)/10
        panel(self.skin,'Steel',0,width,3.37,self.h,.043)
        # Grid of warm metal panels on the underside of the office floors.
        out = 1.54
        self.trim('Sand',[p(0,.04,bottom),p(width,.04,bottom),
                          p(width,out,bottom),p(0,out,bottom)])
        panel(self.trim,'Frame',0,width,bottom,bottom+.135,out)
        panel(self.skin,'Shade',0,width,bottom+.135,self.h,out-.062)
        self.trim('Alu',[p(0,out,self.h),p(width,out,self.h),
                         p(width,0,self.h),p(0,0,self.h)])
        for j in range(1,4):
            dep = j*(out-.06)/4
            self.trim('Brass',[p(0,dep,bottom-.018),p(width,dep,bottom-.018),
                               p(width,dep+.027,bottom-.018),p(0,dep+.027,bottom-.018)])
        for i in range(count):
            l,r = i*bay,(i+1)*bay
            edge = l+bay*.39
            # A body-colour ceramic or metal cover, jointed at slab level.
            panel(self.trim,'PearlWhite',l+.014,edge,bottom+.135,self.h,out)
            panel(self.trim,'Alu',edge,r-.014,cap,self.h,out-.045)
            for row in range(10):
                low = bottom+row*pitch
                high = low+pitch
                tone = 'Pane2' if (i+row)%6==0 else 'Pane1'
                panel(self.skin,tone,edge+.015,r-.017,low+.18,high-1.34,out-.036)
                panel(self.skin,'Wave',edge+.015,r-.017,high-1.31,high+.13,out-.036)
                panel(self.trim,'Zinc',l+.014,edge,high-1.34,high-1.315,out+.006)
                if row and (i+4*row)%17==3:
                    panel(self.trim,'Steel',edge+.027,r-.024,low+1.4,low+1.442,out-.021)
            for z in (cap+.35,cap+1.75,self.h-.17):
                panel(self.trim,'PearlWhite',edge,r,z,z+.115,out-.005)
            for s in (l,l+bay*.5):
                self.trim('Frame',[p(s,.044,bottom-.021),p(s+.031,.044,bottom-.021),
                                   p(s+.031,out,bottom-.021),p(s,out,bottom-.021)])
            sill('Smoked' if front else 'Pane3',l,r,.098)
            panel(self.skin,'Pane1',l+.02,r-.02,3.37,7.36,.092)
            panel(self.skin,'Pane3',l+.02,r-.02,7.4,bottom-.09,.092)
            panel(self.trim,'Steel',l,l+.055,3.35,bottom,.138)
            panel(self.trim,'Zinc',l,r,9.47,9.51,.128)
            if front and i in (2,6,10,14):
                block(self.trim,'Ivory',lambda s,t,z:p(s,-t,z),l,l+.62,-.46,-.072,bottom-.31,bottom)

    def band(self, stations):
        # Sweep a rounded white fascia and a separate walking-surface colour.
        # The metal railing follows the same slope, with longitudinal rails.
        verts = []
        for x,near,d,z,t in stations:
            for y,h in ((near,z),(d-.14,z),(d-.033,z-.038),(d,z-.118),
                        (d-.082,z-t*.67),(d-.225,z-t*.92),(d-.41,z-t),(near,z-t)):
                verts.append(frame(x,-y,h))
        # At each cross section the ring runs from the high inside edge
        # toward the outside and back under the upper slab.
        faces = []
        for j in range(len(stations)-1):
            for i in range(8):
                k,m = j*8+i,j*8+(i+1)%8
                faces.append((k,m,m+8,k+8))
        faces.extend([tuple(reversed(range(8))),tuple(range(len(verts)-8,len(verts)))])
        self.detail('PearlWhite',verts,faces)
        for (x,y,d,z,_),(u,v,e,t,_) in zip(stations,stations[1:]):
            def path(s,q,h):
                return frame(x+s*(u-x),-d-(e-d)*s+.3+q,z+(t-z)*s+h)
            self.detail('Paving',[frame(x,-y,z+.011),frame(u,-v,t+.011),
                                  frame(u,.38-e,t+.011),frame(x,.38-d,z+.011)][::-1])
            n = max(1,ceil(hypot(u-x,e-d)/1.47))
            for i in range(n):
                q = (i+.5)/n
                block(self.detail,'Alu',path,q-.02/(u-x),q+.02/(u-x),-.021,.021,.01,.98)
            for h in (.25,.46,.68,.94):
                block(self.detail,'Alu',path,0,1,-.024,.024,h,h+.038)

    def piers(self):
        for x,d,r in PIERS:
            z = self.foot(x,d)
            top = 7. if x<0 else 3.95 if x>14 else 2.18 if x<5 else 3.49
            for mat,l,h,rad in (('Ivory',z-.19,top,r),('Alu',z-.03,z+.14,r+.017)):
                verts = [frame(x+rad*cos(i*pi/10),-d+rad*sin(i*pi/10),a)
                         for a in (l,h) for i in range(20)]
                faces = [(i,(i+1)%20,20+(i+1)%20,i+20) for i in range(20)]
                self.detail(mat,verts,faces+[tuple(reversed(range(20))),tuple(range(20,40))])
            self.box('Graphite',x-.073,x+.073,d+r-.016,d+r+.039,z+1.71,z+1.97)
            self.box('Light',x-.059,x+.059,d+r-.014,d+r+.023,z+1.695,z+1.716)

    def stairs(self):
        # Western return, descending from the upper edge of the terrace.
        b,t,end,start = STAIR
        l,r = -start,-end
        self.box('Concrete',36.77,t,start,.91,3.67,4.12)
        for z in (4.41,4.72,5.1):
            self.box('Alu',36.93,t,.83,.88,z,z+.042)
        for x in (36.96,38.31,39.68,41.03):
            self.box('Steel',x,x+.046,.825,.885,4.1,5.14)
        def foot(s,q):
            return self.foot(q,-s)
        def stair(mat,a,c,b,t,h,z):
            self.box(mat,b,t,-c,-a,h,z)
        final = foot(r,(b+t)*.5)
        n = 34
        run = (r-l-1.12)/n
        rise = (4.12-final)/n
        for i in range(n):
            a = l+i*run+(1.12 if i>16 else 0.)
            c = a+run+(1.12 if i==16 else 0.)
            top = 4.12-i*rise
            stair('Concrete',a,c,b,t,min(foot(a,b),foot(c,t))-.15,top)
            stair('Frame',c-.046,c,b,t,top,top+.012)
            if i%4==0 or i==17:
                for d in (b+.06,t-.06):
                    stair('Steel',a,a+.043,d-.023,d+.023,top,top+1.)
        for d in (b+.06,t-.06):
            for a,c,h,z in ((l,l+run*17,4.12,4.12-rise*17),
                            (l+run*17,l+run*17+1.12,4.12-rise*17,4.12-rise*17),
                            (l+run*17+1.12,r,4.12-rise*17,final)):
                def rail(s,q,y):
                    return frame(-q,a+s*(c-a),y+h+(z-h)*s)
                for y in (.58,.98):
                    block(self.detail,'Alu',rail,0,1,-d-.027,-d+.027,y,y+.05)

    def lobby(self):
        from fieldwork import lettering
        for i in range(18):
            x = W*i/17
            self.box('Steel',x-.028,x+.028,.088,.184,self.foot(x,.15)-.056,3.4)
        for x in (20.92,23.34):
            z = self.foot(x,.21)
            self.box('Steel',x-1.21,x+1.21,.107,.262,z+2.61,z+2.82)
            for q in (x-1.18,x,x+1.18):
                self.box('Alu',q-.038,q+.038,.109,.221,self.foot(q,.19)-.072,z+2.65)
            for q in (x-.122,x+.122):
                self.box('Frame',q-.019,q+.019,.214,.321,z+.79,z+1.54)
        self.box('Shade',14.16,19.31,.195,.282,-.23,2.54)
        lettering(self.sign,frame,'ground V','Frame',16.8,1.65,.348,2.54,.315)
        for h in (self.h-2.26,self.h-1.28):
            self.box('Zinc',1.38,9.65,1.46,1.747,h,h+.098)
        lettering(self.sign,frame,'Visang','Teal',5.53,self.h-1.73,1.81,9.21,1.76)


def build(obj,component,h,batches):
    assert obj.name==KEY and obj['floors']==12 and abs(h-66.29)<.002
    rim = _rim(obj)
    for k in list(batches):
        if k[0]==KEY and k[1] in ('Facade','Elevation','Glazing','Trim','Entry'):
            del batches[k]
    v = Envelope(obj,component,h)
    for i,(a,b) in enumerate(zip(rim,rim[1:]+rim[:1])):
        v.face(a,b,i==0)
    v.band(LOWER)
    v.band(UPPER)
    v.piers()
    v.stairs()
    v.lobby()
    obj['profile']='ground_v'
    obj['front_grade_estimate']=True
