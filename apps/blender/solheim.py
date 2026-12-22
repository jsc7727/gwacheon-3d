"""Solheim, 26-14 Gail-ro. The east wing is A, the western stepped wing B.

All stations follow the 5186 wall directions, left to right when viewed from
outside. Only exterior finishes change. The ramp, stairs and internal parking
routes are not surveyed, so the mapped solids remain closed.
"""
from math import ceil, cos, hypot, pi, sin

from frontage_grade import Pavement
from gail_fronts import Wall

A, B = KEYS = ('B_8309', 'B_8308')
HEIGHT = {A: 14.8, B: 15.0}
# Original wall corners. The eave heights come from the existing pitched mesh,
# whose ridge operation splits some of the spans below in the middle.
RUNS = {
    A: ((-190.989,533.369), (-187.889,532.765), (-187.688,533.565),
        (-183.889,532.859), (-183.687,534.059), (-180.188,533.354),
        (-179.585,535.953), (-178.785,535.852), (-177.281,538.55),
        (-177.079,539.95)),
    B: ((-197.568,547.879), (-197.971,545.88), (-199.171,546.082),
        (-199.875,543.183), (-200.475,543.283), (-201.28,539.484),
        (-201.78,539.585), (-202.486,535.586), (-195.288,534.176)),
}


def clear_visible(batches, key, walls):
    # Include the old pilotrail3 half-columns extending 16 cm beyond a
    # station end. No deletion on the opposite wall, roof or foundation.
    for slot,(points,faces) in list(batches.items()):
        if slot[0] != key or slot[1] not in {'Facade','Trim','Glazing','Entry'}:
            continue
        spans = [{i for i,(x,y,_) in enumerate(points)
                  for u,d in (w.local(x,y),) if w.left-.166<u<w.right+.166 and .002<d<.64}
                 for w in walls]
        keep = [f for f in faces if not any(span.issuperset(f) for span in spans)]
        if not keep:
            del batches[slot]
        elif len(keep) < len(faces):
            used = sorted({i for face in keep for i in face})
            order = {old:new for new,old in enumerate(used)}
            batches[slot] = ([points[i] for i in used],
                             [tuple(order[i] for i in f) for f in keep])


class Bay(Wall):
    def __init__(self,*args):
        super().__init__(*args)
        self.left,self.right = 0.,self.w

    def cladding(self, start, width, height, stone):
        # A darker bed shows through the narrow open joints. Cut each
        # column independently at the existing gable and the ridge.
        for (x,h),(y,t) in zip(self.top,self.top[1:]):
            x,y = max(x,self.left),min(y,self.right)
            if y-x<.018:
                continue
            h,t = self.height(x),self.height(y)
            self.skin('Stone',[self.p(u,.041,z) for u,z in
                               ((x,start),(y,start),(y,t-.043),(x,h-.043))])
            self.slope('Zinc',x,y,.012,.15,h-.015,t-.015,.07)
            self.slope('Alu',x,y,.131,.16,h-.076,t-.076,.024)
            count = max(1,round((y-x)/width))
            for j in range(count):
                a = x+(y-x)*j/count+.007
                b = x+(y-x)*(j+1)/count-.007
                p,q = self.height(a)-.104, self.height(b)-.104
                z = start+.006
                while z < min(p,q)-.01:
                    # If a course ends close to the lower corner, finish it
                    # under the slope to avoid a sliver of cut tile.
                    l,r = (p,q) if z+height+.095>=min(p,q) else (z+height-.013,)*2
                    self.skin(stone,[self.p(u,.069,v) for u,v in
                                     ((a,z),(b,z),(b,r),(a,l))])
                    z += height

    def post(self, a, b, t, depth, mat='Concrete'):
        # The front and returns of every pier touch the same visible terrain
        # as the lower piloti wall, with a small inset at the foot.
        pts = []
        corners = [(a,depth),(b,depth),(b,.017),(a,.017)]
        for (u,d),(v,e) in zip(corners,corners[1:]+corners[:1]):
            n = ceil((abs(v-u)+abs(e-d))/.145)
            for i in range(n):
                x,y,_ = self.p(u+(v-u)*i/n,d+(e-d)*i/n,0.)
                bottom = self.surface(x,y,clip=False)-.022
                pts.extend(((x,y,bottom),(x,y,t)))
        n = len(pts)
        self.trim(mat,pts,[(i,(i+2)%n,(i+3)%n,i+1) for i in range(0,n,2)])
        self.box(mat,a,b,.017,depth,t-.003,t+.025)

    def pilot(self, head, stone, inner_left=False, inner_right=False):
        # Trim the two returns at the re-entrant A corner. Extending those
        # sheets past their intersection would sample under the other wall.
        l,r = (.059 if inner_left else 0.),self.w-(.059 if inner_right else 0.)
        self.skirt('Obsidian',l,r,head,.065)
        self.skirt('Shade',max(l,.038),min(r,self.w-.038),head-.282,.079)
        self.box('Stone',0,self.w,.018,.163,head-.102,head+.016)
        self.box(stone,0,self.w,.027,.212,head,head+.255)
        self.box('Steel',0,self.w,.173,.22,head,head+.021)

    def window(self, a, b, lo, hi, fractions=(), frame='Graphite', tint='Pane3'):
        assert .04<a<b<self.w-.04 and hi+.16<min(self.height(a),self.height(b))
        self.panel('Obsidian',a-.049,b+.049,lo-.055,hi+.062,.086)
        cuts = [a]+[a+(b-a)*f for f in fractions]+[b]
        for j,(x,y) in enumerate(zip(cuts,cuts[1:])):
            d = .112+.014*(j%2)
            self.panel(tint if j%2==0 else 'Pane0',x+.016,y-.016,lo,hi,d,self.glass)
            self.panel('Smoked',x+.018,y-.018,hi-.105,hi-.025,d+.004,self.glass)
            if j:
                self.box('Alu',x-.069,x-.049,d+.006,.172,lo+.394,lo+.588)
        for x in cuts:
            self.box(frame,x-.025,x+.025,.082,.166,lo-.025,hi+.028)
        for z in (lo,hi):
            self.box(frame,a-.031,b+.031,.079,.171,z-.027,z+.027)
        self.box('Zinc',a-.049,b+.049,.063,.231,lo-.083,lo-.033)
        self.box('Alu',a-.056,b+.056,.211,.234,lo-.066,lo-.033)

    def rail(self, a, b, lo, h=.903):
        # Independent slender uprights, anchors, and round metal handrail.
        d = .339
        self.box('Alu',a,b,d-.015,d+.015,lo+.058,lo+.089)
        n = ceil((b-a)/.138)
        for j in range(n+1):
            x = a+(b-a)*j/n
            support = j in (0,n) or j%7==0
            r = .016 if support else .008
            self.box('Alu',x-r,x+r,d-r,d+r,lo+.061,lo+h)
            if support:
                self.box('Steel',x-.027,x+.027,.135,d+.018,lo+.018,lo+.066)
                self.box('Alu',x-.026,x+.026,.136,d+.026,lo+h-.082,lo+h-.037)
        _bar(self,'Alu',self.p(a-.018,d,lo+h),self.p(b+.018,d,lo+h),.025)

    def drain(self, x, turns=False):
        # Faceted tube with collars. On the pointed eastern corner the
        # two offsets descend toward the left of the visible downpipe.
        top = self.height(x)-.084
        end = x-.607 if turns else x
        z = self.surface(*self.p(end,.186,0)[:2],clip=False)+.143
        path = [(x,top)]
        if turns:
            path.extend(((x,2.46),(x-.324,2.136),(x-.324,.683),(end,.4)))
        path.append((end,z))
        for (u,v),(s,t) in zip(path,path[1:]):
            _bar(self,'Obsidian',self.p(u,.186,v+.019),self.p(s,.186,t-.019),.065)
        for z in (3.186,6.13,9.09,top-.146):
            _bar(self,'Steel',self.p(x,.186,z),self.p(x,.186,z+.043),.076)
            self.box('Graphite',x-.033,x+.033,.034,.152,z,z+.044)


def _bar(w, mat, a, b, r):
    x,y,z = (q-p for p,q in zip(a,b))
    length = hypot(x,y,z)
    horizontal = hypot(x,y)
    u,v = (-y/horizontal,x/horizontal) if horizontal else (1.,0.)
    arc = []
    for j in range(12):
        c,s = r*cos(j*pi/6),r*sin(j*pi/6)/length
        arc.extend((p+u*c-v*z*s,q+v*c+u*z*s,t+(x*v-y*u)*s) for p,q,t in (a,b))
    w.trim(mat,arc,[(i,(i+2)%24,(i+3)%24,i+1) for i in range(0,24,2)]+
           [tuple(range(22,-1,-2)),tuple(range(1,24,2))])


def passage(w, key, levels):
    # Only the mouth of the alley was identifiable. Keep the model's
    # existing rear fenestration beyond the two front window bays.
    a,b = w.left,w.right
    w.skirt('Concrete',a,b,.338,.047)
    w.cladding(.318,1.204,.624,'Alu')
    x = b-1.41 if key==A else a+1.54
    for z in levels:
        w.window(x-.406,x+.406,z+1.218,z+1.676,(), 'Frame','Smoked')
    w.drain(b-.316 if key==A else a+.347)


def east(front, levels):
    narrow,reveal,wide,corner = front
    for w in front:
        w.cladding(2.361,.977,.507,'Concrete')
        w.pilot(2.129,'Concrete')
    narrow.post(.033,.457,2.138,.246,'Frame')
    wide.post(.012,.507,2.138,.279,'Frame')
    corner.post(.043,corner.w-.015,2.14,.153,'Concrete')
    for i,z in enumerate(levels):
        narrow.window(.434,narrow.w-.394,z+.618,z+2.029,(.5,),'Frame')
        upper = i==2
        a,b = (.236,wide.w-.07) if upper else (.469,wide.w-.475)
        wide.window(a,b,z+.091,z+2.18,(.337,.673) if upper else (.5,),'Frame')
        wide.box('Concrete',a-.112,b+.074,.045,.393,z-.118,z-.018)
        wide.rail(a-.067,b+.041,z-.012,.982)
        if upper:
            corner.window(.072,corner.w-.398,z+.091,z+2.18,(),'Frame')
            corner.box('Concrete',-.024,corner.w-.319,.046,.391,z-.118,z-.018)
            corner.rail(.046,corner.w-.341,z-.012,.982)
            for h,r in ((.97,.025),(.062,.016)):
                _bar(wide,'Alu',wide.p(b+.04,.339,z+h),corner.p(.05,.339,z+h),r)
    corner.drain(corner.w-.163,True)


def _white_post(w, x, half, head):
    a,b = x-half,x+half
    w.post(a,b,head,.263,'Frame')
    w.post(a-.006,b+.006,-.291,.27,'Obsidian')
    for z,mat in ((head-.641,'Obsidian'),(head-.567,'Brass')):
        w.box(mat,a,b,.226,.278,z,z+.035)


def _sign(w,x,sign):
    from fieldwork import lettering
    w.box('Steel',x-.349,x+.349,.258,.309,.364,1.061)
    w.box('Navy',x-.334,x+.334,.309,.331,.379,1.046)
    frame = lambda u,d,z:w.p(u,-d,z)
    lettering(sign,frame,'Sol','Frame',x,.758,.351,.349,.151)
    lettering(sign,frame,'Heim','Frame',x,.541,.351,.483,.152)
    def ray(j,r):
        return w.p(x+r*cos(pi*j/24),.342,.865+r*sin(pi*j/24))
    w.trim('Frame',[ray(j,r) for j in range(25) for r in (.094,.111)],
           [(j,j+1,j+3,j+2) for j in range(0,48,2)])
    for j in range(1,24,2):
        w.trim('Frame',[ray(j-.34,.122),ray(j-.27,.162),ray(j+.31,.121)])


def entry(w, sign, key):
    from fieldwork import lettering
    x = 2.227 if key==A else w.w-1.476
    a,b = x-1.064,x+1.064
    w.skirt('Stone',a-.079,b+.079,2.228,.123)
    w.skirt('Smoked',a,b,1.808,.155,w.glass)
    for u in (a,x-.463,x+.463,b):
        w.post(u-.023,u+.023,1.841,.201,'Brass')
    w.box('Alu',a,b,.149,.216,1.775,1.814)
    w.box('Graphite',a-.118,b+.119,.085,.275,1.864,2.291)
    w.box('Alu',a-.143,b+.145,.086,.294,2.245,2.31)
    w.box('Brass',x+.316,x+.346,.195,.244,.276,.976)
    lettering(sign,lambda u,d,z:w.p(u,-d,z),'A동' if key==A else 'B동','Brass',x,2.063,.296,.721,.249)
    if key==A:
        _white_post(w,.546,.481,2.147)
        _white_post(w,w.w-.205,.171,2.147)
        _sign(w,.546,sign)
        a = w.w-.157
        w.panel('Obsidian',a,a+.112,-.312,.621,.29,w.trim)
        for j in range(5):
            z = -.296+.169*j
            w.trim('Yellow',[w.p(u,.293,t) for u,t in
                            ((a,z),(a+.112,z+.083),(a+.112,z+.164),(a,z+.081))])
        return
    for u in (.217,3.813):
        _white_post(w,u,.196,2.333)
        w.box('Graphite',u-.083,u+.083,.248,.323,1.05,1.302)
        w.box('Light',u-.064,u+.064,.289,.341,1.1,1.251)
    # The number of mailbox slots is an estimate, not a unit count.
    w.box('Steel',a-.632,a-.134,.079,.217,.233,.933)
    for j in range(4):
        z = .251+.166*j
        w.box('Alu',a-.61,a-.155,.211,.235,z,z+.158)
        w.panel('Obsidian',a-.573,a-.203,z+.096,z+.121,.237,w.trim)


def south(front, levels, sign):
    left,_,middle,_,blind = front
    for i,w in enumerate(front):
        w.cladding(2.361,1.048,.507,'Concrete')
        w.pilot(2.129,'Concrete',inner_left=i==4,inner_right=i==3)
    entry(middle,sign,A)
    _white_post(left,.218,.186,2.135)
    _white_post(blind,blind.w-.26,.199,2.135)
    for z in levels[:2]:
        left.window(.62,2.405,z+.683,z+2.078,(.5,),'Frame')
        middle.window(.638,3.221,z+.078,z+2.224,(.5,),'Frame','Pane1')
        middle.rail(.525,3.331,z,.978)
        for d in (.094,.173,.257,.363):
            middle.box('Steel',.496,3.368,d-.012,d+.012,z-.071,z-.016)
        for i in range(26):
            u = .496+.114*i
            middle.box('Alu',u,u+.018,.086,.376,z-.024,z-.003)
    top = levels[-1]
    # Keep the registered solid intact behind the observed setback railing.
    left.panel('Stone',.094,left.w-.094,top-.093,top+.29,.079)
    left.rail(.117,left.w-.121,top,.963)
    middle.window(.329,middle.w-.341,top+.974,top+2.027,(.5,),'Frame')


def west(front, levels, sign):
    *side, street = front
    for w in front:
        w.cladding(2.568,1.191,.613,'Alu')
        w.pilot(2.331,'Alu')
    small,large = side[2],side[4]
    for w in (small,large):
        w.post(.021,.389,2.337,.208,'Frame')
    side[6].post(.014,side[6].w-.017,2.335,.093,'Concrete')
    entry(street,sign,B)
    for z in levels:
        small.window(.474,small.w-.492,z+.691,z+2.064,(.5,),'Frame')
        large.window(.416,large.w-.406,z+.078,z+2.27,(.5,),'Frame','Pane1')
        large.box('Frame',.281,large.w-.271,.032,.426,z-.131,z-.01)
        large.rail(.348,large.w-.344,z,.98)
        for a,b in ((.742,2.966),(4.254,6.631)):
            street.window(a,b,z+.531,z+2.061,(.5,),'Frame')
    # Short projecting light below the sloping eave. Leave the sloped
    # roof itself intact, as the position of any roof cut is unknown.
    small.window(.472,small.w-.472,12.563,13.039,(.652,),'Frame','Smoked')
    small.box('Zinc',.324,small.w-.317,.071,.348,13.093,13.19)
    for x in (.37,small.w-.41):
        small.box('Zinc',x,x+.055,.065,.297,12.481,13.106)


def build(obj,component,h,batches):
    key = obj.name
    assert obj['floors']==4 and abs(h-HEIGHT[key])<.001
    grade = Pavement(obj)
    stations = RUNS[key]
    if key==A:
        passage_ends = ((-187.664,550.765),RUNS[A][0])
        levels = (2.707,5.775,8.843)
    else:
        passage_ends = (stations[-1],(-192.366,549.072))
        levels = (2.891,6.038,9.185)
    corridor = Bay(obj,component,grade,passage_ends)
    if key==A:
        corridor.left = corridor.w-5.908
    else:
        corridor.right = 6.072
    front = [Bay(obj,component,grade,edge) for edge in zip(stations,stations[1:])]
    clear_visible(batches,key,[*front,corridor])
    passage(corridor,key,levels)
    if key==A:
        south(front[:5],levels,component('Sign'))
        east(front[5:],levels)
    else:
        west(front,levels,component('Sign'))
    obj['profile'] = 'solheim_east' if key==A else 'solheim_west'
    obj['front_grade_estimate'] = True
    obj['street_walls'] = len(front)+1
