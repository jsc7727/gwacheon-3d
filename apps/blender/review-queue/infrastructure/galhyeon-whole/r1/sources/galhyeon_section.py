"""Isolated Galhyeon noise tunnel study. No geographic placement or city writes.

Blender --background --factory-startup --python-exit-code 1 --python
apps/blender/galhyeon_section.py -- /path/to/new-directory
"""
import hashlib
import json
import math
from pathlib import Path
import sys

# 2024.04 communications design, not a surveyed bridge or as-built model.
SOURCE = dict(title='갈현고가교 방음터널 설치공사 통신분야 설계도면', date='2024-04',
              url='https://www.g2b.go.kr/pn/pnp/pnpe/UntyAtchFile/downloadFile.do?bidPbancNo=20240503633&bidPbancOrd=000&fileSeq=13&fileType=&prcmBsneSeCd=07#page=24',
              file='20240503633-00_1714698241057_03.갈현고가교 방음터널 설치공사 통신분야 설계도면.pdf',
              sha256='ea79779c985bb3af02da61f7d29d96e02700ff9b6b118a6a56397d6cfe0a9f8d')
PHOTO = dict(title='과천시 1-2 제2경인고속도로 방음터널 관련 현장 확인',
             visited='2025-05-29',published='2025-05-30',
             article='https://www.gccity.go.kr/portal/newsList/view.do?idx=1179&mId=0301140000',
             url='https://www.gccity.go.kr/common/imgView.do?attachId=af830bcd639a3f33f9d967d4da01a81cafed4660f4d1f74ff0e5f87a21e04565&fileSn=c30044f361fa6d122d6b3ca447a95ac9&mode=origin',
             sha256='90e2b909a259b9ac7045cdc4248a4e419a3eeae33a4bcdb6afd322bf350b9a9e',
             originalPixels=[3648,2046])
HALF, PITCH, CLEAR = 15.69, 3.60, 5.30
DESIGN = {
    'p24 LCS-003': dict(axisSpanM=31.38, eachSideM=HALF, lanesEachWay=3,
                       laneCentrePitchM=PITCH, outerCentresSpanM=7.20, signBottomM=CLEAR),
    'p23 LCS-002': dict(cabinetM=[.8,.8,.22], rearDoorM=[.65,.65,.03],
                       displayM=[.6,.6], dots=[32,32], hangerPitchM=3.60,
                       pipeOuterDiameterM=[.1398,.1143], collarDiameterM=.2),
}
# All remaining dimensions are editable illustration parameters. Drawing scale NONE.
REF = dict(sampleLength=12., bays=4, innerLaneX=3.30, fall=.02, flatCrown=.95,
           spring=5.84, rise=2.05, segments=40, slab=.54, surfacing=.095,
           postWidth=.21, roofThickness=.036, archDepth=.23, railTop=1.14,
           glazingAlpha=.23, roofAlpha=.76, braceReach=1.95, medianBandsHeight=2.16,
           slotCourses=6, slotRows=18, slotCols=16, jointCycles=61, jointY=-3.)
# Approximate visual finishes only. RGB in linear space.
FINISH = {
    'Slab': (.37,.39,.40,0,.85), 'Concrete': (.51,.50,.47,0,.87),
    'Asphalt': (.25,.238,.223,0,.91), 'Paint': (.86,.86,.79,0,.68),
    'Amber': (.96,.57,.06,0,.59), 'Zinc': (.47,.52,.56,.57,.38),
    'Steel': (.18,.23,.27,.53,.43), 'Pane': (.40,.64,.69,.08,.22),
    'Joint': (.036,.046,.055,.18,.61), 'Charcoal': (.063,.078,.097,.48,.43),
    'Cobalt': (.072,.155,.327,.17,.54), 'Ice': (.376,.555,.695,.13,.42),
    'Opal': (.865,.891,.91,.015,.26), 'Sky': (.332,.463,.625,.23,.49),
    'Grey': (.61,.62,.626,.19,.51), 'Shadow': (.013,.018,.024,.07,.79),
}


def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))


def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


class Model:
    """Convex closed solids with independent indices. Winding also works on mirrored spans."""
    def __init__(self):
        self.parts = {}
        self.minimum = math.inf
        self.solids = 0

    def prism(self, part, mat, a, b):
        verts, tris = self.parts.setdefault((part,mat), ([],[]))
        n, start = len(a), len(verts)
        points = a+b
        center = tuple(sum(c)/(2*n) for c in zip(*points))
        faces = [list(range(n)),list(range(n,2*n))]
        for i in range(n):
            j = (i+1)%n
            faces.append([i,j,n+j,n+i])
        edges = set()
        for face in faces:
            for k in range(1,len(face)-1):
                i,j,l = face[0],face[k],face[k+1]
                p,q,r = points[i],points[j],points[l]
                normal = cross(sub(q,p),sub(r,p))
                outward = dot(normal,sub(p,center))
                if not math.isfinite(outward) or abs(outward)<1e-13:
                    raise ValueError(f'Degenerate triangle in {part}')
                if outward<0:
                    j,l = l,j
                self.minimum = min(self.minimum, math.sqrt(dot(normal,normal))/2)
                for edge in ((i,j),(j,l),(l,i)):
                    if edge in edges:
                        raise ValueError(f'Inconsistent winding in {part}')
                    edges.add(edge)
                tris.append((start+i,start+j,start+l))
        if any((j,i) not in edges for i,j in edges):
            raise ValueError(f'Open component in {part}')
        verts.extend(points)
        self.solids += 1

    def section(self, part, mat, outline, y, length):
        self.prism(part,mat,*[[(x,t,z) for x,z in outline] for t in (y-length/2,y+length/2)])

    def box(self, part, mat, x,y,z,w,l,h):
        a,b = w/2,h/2
        self.section(part,mat,[(x-a,z-b),(x+a,z-b),(x+a,z+b),(x-a,z+b)],y,l)

    def beam(self, part, mat, p, q, y, thickness, width):
        x,z = sub(q,p)
        f = thickness/(2*math.hypot(x,z))
        def off(t,k):
            return (t[0]-k*z*f,t[1]+k*x*f)
        self.section(part,mat,[off(p,1),off(q,1),off(q,-1),off(p,-1)],y,width)

    def tube(self, part, mat, x,y,z,length,diameter,vertical=False):
        def ring(t):
            points = []
            for i in range(20):
                a = math.pi*i/10
                u,v = diameter*math.cos(a)/2, diameter*math.sin(a)/2
                points.append((x+u,y+v,z+t) if vertical else (x+t,y+u,z+v))
            return points
        self.prism(part,mat,ring(-length/2),ring(length/2))


def median(m,side,d,roof,length,step):
    # A single shared line of three clear panels in the middle. Each side has
    # its own opaque acoustic face. No second layer of overlapping glazing.
    lower = 1.19
    transom = lower+REF['medianBandsHeight']
    for index in range(8):
        h = (transom-lower)/8
        tint = 'Cobalt' if index<4 else 'Ice'
        m.box(side+'_MedianWall',tint,d*.032,0,lower+(index+.5)*h,.064,length,h-.009)
        m.box(side+'_MedianWall','Steel',d*.039,0,lower+index*h,.078,length,.016 if index%2 else .039)
    m.box(side+'_MedianWall','Charcoal',d*.068,0,transom,.136,length,.104)
    height = (roof(.105)-.1-transom)/3
    for i in range(3):
        z = transom+height*i
        for j in range(REF['bays']):
            y = -length/2+(j+.5)*step
            # One sheet per bay, split into the two adjoining halves along Y.
            w = (step-.205)/2
            m.box(side+'_MedianWall','Pane',0,y+d*w/2,z+.5*height,.032,w,height-.026)
        m.box(side+'_MedianWall','Steel',d*.035,0,z+height,.07,length,.056)
    m.box(side+'_MedianRail','Zinc',d*.225,0,lower+.17,.044,length,.042)


def absorbers(m,side,d,roof,z0,length,step):
    r = REF
    base = z0+.05
    total = roof(HALF)-base-.055
    courses = r['slotCourses']
    pitch = total/courses
    free = step-.22
    for j in range(r['bays']):
        yc = -length/2+(j+.5)*step
        for i in range(courses):
            z = base+i*pitch
            color = 'Sky' if i in (0,1,4,5) else 'Grey'
            m.box(side+'_Plate',color,d*HALF,yc,z+pitch/2,.093,free,pitch-.008)
            m.box(side+'_Plate','Zinc',d*(HALF-.009),yc,z,.104,free,.014)
            # Extruded triangular recess shading under the folded metal lip.
            # Slots are not holes in the solid plate. Their counts are estimates.
            for col in range(r['slotCols']):
                width = (free-.06)/r['slotCols']
                y = yc+(col+.5-r['slotCols']/2)*width
                for row in range(r['slotRows']):
                    h = (pitch-.051)/r['slotRows']
                    level = z+.025+(row+.5)*h
                    m.section(side+'_Slots','Shadow',
                              [(d*(HALF-.046),level-.23*h),(d*(HALF-.059),level+.14*h),
                               (d*(HALF-.046),level+.21*h)],y,.81*width)
    # Concrete upstand, doubled triangular feet and through bolts.
    for j in range(r['bays']+1):
        y = -length/2+j*step
        for sign in (-1,1):
            foot = [(d*(HALF-x),base+z) for x,z in ((.092,.04),(.24,.04),(.24,.112),(.14,.247),(.092,.247))]
            m.section(side+'_Gusset','Zinc',foot,y+sign*.084,.018)
            for delta in (.34,total-.45):
                m.tube(side+'_Gusset','Steel',d*(HALF-.107),y+sign*.069,base+delta,.033,.029)
        m.box(side+'_Gusset','Zinc',d*(HALF-.093),y,base+.023,.334,.356,.046)
        # Median brace splice plate and two rows of fasteners.
        z = roof(.105)-1.74
        m.box(side+'_Splice','Charcoal',d*.213,y,z,.027,.214,.434)
        for k in range(5):
            for dy in (-.061,.061):
                m.tube(side+'_Splice','Steel',d*.236,y+dy,z+(k-2)*.082,.03,.035)
    # Continuous cable tray and brackets above the lower louvres.
    z = base+.68*total
    m.box(side+'_Tray','Steel',d*(HALF-.245),0,z,.315,length,.051)
    for offset in (.105,.392):
        m.box(side+'_Tray','Zinc',d*(HALF-offset),0,z+.039,.021,length,.096)
    for j in range(r['bays']+1):
        y = -length/2+j*step
        m.box(side+'_Tray','Charcoal',d*(HALF-.255),y,z-.051,.341,.105,.052)


def expansion(m,side,d,road,y):
    # Interlocking steel teeth on a dark elastomeric bed. No repeated gap
    # through adjacent pavement. Every prism follows the same crossfall.
    p = side+'_Expansion'
    lo,hi = .429,HALF-.61
    n = REF['jointCycles']
    for k in range(n):
        left = lo+(hi-lo)*k/n
        dx = (hi-lo)/n
        path = [(0,-.035),(.13,-.035),(.56,.035),(.70,.035),(.95,-.035),(1,-.035)]
        for sign in (-1,1):
            for (a,za),(b,zb) in zip(path,path[1:]):
                def edge(t,offset):
                    x = left+dx*t
                    z = road(x)
                    a1 = y+sign*.125
                    b1 = y+offset+sign*.009
                    return [(d*x,a1,z-.024),(d*x,b1,z-.024),(d*x,b1,z+.002),(d*x,a1,z+.002)]
                m.prism(p,'Zinc',edge(a,za),edge(b,zb))
            x = left+dx*(.31 if sign<0 else .77)
            m.tube(p,'Steel',d*x,y+sign*.089,road(x)+.002,.005,.036,True)
    for a,b in ((0,REF['flatCrown']),(REF['flatCrown'],HALF+.16)):
        for material,centre,width,top in (('Joint',y,.25,-.014),
                                           ('Concrete',y-.2175,.185,0),
                                           ('Concrete',y+.2175,.185,0)):
            profile = [(d*t,road(t)+z) for t,z in ((a,top),(b,top),(b,-REF['surfacing']),(a,-REF['surfacing']))]
            m.section(p,material,profile,centre,width)


def make():
    m = Model()
    r = REF
    length, bays = r['sampleLength'],r['bays']
    if not (length>1 and bays>=2 and bays%2==0 and r['segments']>=12):
        raise ValueError('Use an even bay count with a central LCS support')
    step = length/bays
    def road(t):
        return -r['fall']*max(0,t-r['flatCrown'])
    def roof(t):
        return r['spring']+r['rise']*(1-(2*t/HALF-1)**2)+road(HALF)*t/HALF
    def strip(p,mat,a,b,y,w,top,h):
        m.section(p,mat,[(a,top(a)),(b,top(b)),(b,top(b)-h),(a,top(a)-h)],y,w)
    m.section('Median','Concrete',[(-.43,0),(.43,0),(.22,1.14),(-.22,1.14)],0,length)
    m.box('Median','Steel',0,0,1.165,.45,length,.05)
    checks = {}
    for d,side in ((1,'Seongnam'),(-1,'Anyang')):
        centres = [d*(r['innerLaneX']+i*PITCH) for i in range(3)]
        checks[side] = dict(laneCentresXM=centres,trafficY=d,signInstalled=False,
                            outerPostAxisXM=d*HALF,medianWallAxisXM=0)
        joint = r['jointY']
        if abs(joint)+.31>=length/2 or step<.6:
            raise ValueError('Move the illustrative joint inside the segment or change bay width')
        def pave(part,mat,a,b,y,width,top,h):
            start,end = y-width/2,y+width/2
            for u,v in ((start,min(end,joint-.31)),(max(start,joint+.31),end)):
                if v-u>.001:
                    strip(part,mat,a,b,(u+v)/2,v-u,top,h)
        expansion(m,side,d,road,joint)
        for a,b in ((0,r['flatCrown']),(r['flatCrown'],HALF+.16)):
            strip(side+'_Deck','Slab',d*a,d*b,0,length,lambda x:road(abs(x))-r['surfacing'],r['slab'])
            pave(side+'_Pavement','Asphalt',d*a,d*b,0,length,lambda x:road(abs(x)),r['surfacing'])
        for i in range(4):
            t = r['innerLaneX']+(i-.5)*PITCH
            k = 1 if i in (0,3) else bays
            for j in range(k):
                pave(side+'_Markings','Amber' if i==0 else 'Paint',d*(t-.075),d*(t+.075),
                      (j-(k-1)/2)*length/k,length if k==1 else step*.51,lambda x:road(abs(x))+.006,.006)
        ground = road(HALF)
        z0 = ground+r['railTop']
        for profile in (((-.61,0),(.14,0),(.14,.41),(-.27,.41)),
                        ((-.27,.41),(.14,.41),(.14,r['railTop']),(-.19,r['railTop']))):
            m.section(side+'_Barrier','Concrete',[(d*(HALF+dx),ground+h if h else road(HALF+dx))
                                                for dx,h in profile],0,length)
        m.box(side+'_Barrier','Steel',d*HALF,0,z0+.025,.32,length,.05)
        for k in range(bays+1):
            y = step*(k-bays/2)
            frame = f'{side}_Frame_{k}'
            for t,bottom,sign in ((.105,1.19,1),(HALF,z0+.05,-1)):
                height = roof(t)-bottom
                m.box(frame,'Charcoal' if sign>0 else 'Zinc',d*t,y,bottom+height/2,.17,r['postWidth'],height)
                for dx in (-.088,.088):
                    m.box(frame,'Charcoal' if sign>0 else 'Zinc',d*(t+dx),y,bottom+height/2,.017,.27,height)
                m.box(frame,'Steel',d*t,y,bottom+.052,.205,.36,.104)
                for dy in (-.143,.143):
                    for dx in (-.068,.068):
                        m.tube(frame,'Joint',d*t+dx,y+dy,bottom+.116,.03,.032,True)
                end = t+sign*r['braceReach']
                m.beam(frame,'Charcoal',(d*t,roof(t)-1.56),(d*end,roof(end)-.15),y,.142,.14)
                for dy in (-.085,.085):
                    m.beam(frame,'Charcoal',(d*t,roof(t)-1.56),(d*end,roof(end)-.15),y+dy,.18,.03)
            # Overlapping H-beam fishplates and fastener heads from photo 1-2.
            # The locations, hole spacing and counts are illustrative.
            for joint_x in (4.3,8.55,12.8):
                splice = side+'_WebPlates'
                a,b = joint_x-.34,joint_x+.34
                za,zb = roof(a)-.115,roof(b)-.115
                for face in (-1,1):
                    m.beam(splice,'Steel',(d*a,za),(d*b,zb),y+face*.054,.135,.028)
                    for row in (-1,1):
                        for col in range(6):
                            f = (col+.5)/6
                            t = a+f*(b-a)
                            level = za+f*(zb-za)+row*.035
                            profile = [(d*(t+.016*math.cos(j*math.pi/3)),level+.016*math.sin(j*math.pi/3))
                                       for j in range(6)]
                            m.section(splice,'Zinc',profile,y+face*.077,.022)
            # Paired conduits on the crown of each cross frame, as seen on LCS-003.
            for x0 in (.50,HALF-2.85):
                for j in range(6):
                    ax,bx = x0+j*.38,x0+(j+1)*.38
                    for dy in (-.036,.036):
                        m.beam(side+'_Conduits','Joint',(d*ax,roof(ax)+.05),
                               (d*bx,roof(bx)+.05),y+dy,.039,.039)
                    if j%2==0:
                        m.box(side+'_Conduits','Zinc',d*ax,y,roof(ax)+.04,.047,.144,.086)
        # Eave channels, frames above the barrier and end cap trim.
        m.box(side+'_Eave','Steel',d*HALF,0,roof(HALF)-.035,.21,length,.14)
        m.box(side+'_Eave','Zinc',d*(HALF+.115),0,roof(HALF)+.03,.026,length,.21)
        m.box(side+'_Eave','Zinc',d*(HALF-.017),0,roof(HALF)+.045,.243,length,.022)
        m.box(side+'_Eave','Joint',d*(HALF-.016),0,roof(HALF)+.059,.196,length,.009)
        median(m,side,d,roof,length,step)
        absorbers(m,side,d,roof,z0,length,step)
        n = r['segments']
        for j in range(n):
            a,b = [d*(.055+(HALF-.055)*i/n) for i in (j,j+1)]
            for k in range(bays+1):
                y = step*(k-bays/2)
                frame = f'{side}_Frame_{k}'
                for gap,depth,width,mat in ((0,.032,.25,'Charcoal'),(.032,r['archDepth']-.064,.082,'Charcoal'),
                                           (r['archDepth']-.032,.032,.25,'Charcoal')):
                    strip(frame,mat,a,b,y,width,lambda x:roof(abs(x))-gap,depth)
                if k<bays:
                    strip(f'{side}_Roof_{k}','Opal',a,b,y+step/2,step-.23,
                          lambda x:roof(abs(x)),r['roofThickness'])
            if j%2==0 or j==n-1:
                m.box(side+'_Purlins','Charcoal',a,0,roof(abs(a))-.037,.083,length,.154)
                m.box(side+'_Purlins','Joint',a,0,roof(abs(a))+.045,.029,length,.008)
        # Longitudinal under-arch service trays. No equipment location implied.
        for t in (2.31,7.19):
            z = min(roof(t-.13),roof(t+.13))-r['archDepth']-.069
            for delta in (-.113,.113):
                m.box(side+'_CableLadder','Steel',d*(t+delta),0,z,.032,length,.066)
            for k in range(bays*8+1):
                y = (k/8-bays/2)*step
                m.box(side+'_CableLadder','Charcoal',d*t,y,z-.021,.263,.047,.027)
                if k%8==0:
                    top = roof(t)-r['archDepth']+.002
                    m.box(side+'_CableLadder','Zinc',d*t,y,(z+top)/2,.065,.057,top-z)
        for t in (.105,HALF-.105):
            m.box(side+'_RoofEdge','Steel',d*t,0,roof(t)-.095,.092,length,.19)

    return m,checks


def report(model,checks):
    bounds = [[math.inf]*3,[-math.inf]*3]
    for vertices,faces in model.parts.values():
        for i,coord in enumerate(zip(*vertices)):
            bounds[0][i] = min(bounds[0][i],min(coord))
            bounds[1][i] = max(bounds[1][i],max(coord))
    for side,rec in checks.items():
        xs = rec['laneCentresXM']
        if not all(math.isclose(abs(x-y),PITCH) for x,y in zip(xs,xs[1:])):
            raise ValueError('Lane intervals')
        if not math.isclose(abs(xs[0]-xs[2]),7.2) or rec['signInstalled']:
            raise ValueError('Lane spacing or sign deferral')
        if min(abs(x) for x in xs)-PITCH/2<=.43 or max(abs(x) for x in xs)+PITCH/2>=HALF-.61:
            raise ValueError('Lane edges')
        if any('_LCS_' in name for name,mat in model.parts):
            raise ValueError('Unverified sign placement')
        slots = model.parts[(side+'_Slots','Shadow')][1]
        if len(slots)!=8*REF['bays']*REF['slotCourses']*REF['slotCols']*REF['slotRows']:
            raise ValueError('Acoustic slots')
        if len(model.parts[(side+'_MedianWall','Pane')][1])!=3*REF['bays']*12:
            raise ValueError('Transparent wall tiers')
    return dict(
        revision='r2',photo=PHOTO,
        previous=dict(revision='r1',scriptSha256='9e443cf72f419c1e32ea70992c394b1aae5a700082d92e28c61a91f0f8907058',
                      kept='설계 축 간격과 차로 중심 간격, 12m 예시 구간과 횡단 경사',
                      changed='외측 투명판을 슬롯 흡음판으로 대체. 중앙 띠와 투명판, 지붕 투광판과 진회색 강재, 신축이음, 가새 접합 보강. LCS와 소화전함 설치 보류.'),
        observed=['사진 진행 우측 청색·회색 가로 슬롯판과 은색 기둥 밑 삼각판, 볼트',
                  '진행 좌측 진청·연청 띠와 위쪽 투명판 3단, 어두운 아치형 H보와 사재, 흰 투광 지붕 격자와 접합판, 케이블 받침',
                  '전경 신축이음의 엇갈린 강판과 고정구'],
        deferred=['사진의 화물차·승합차 우측으로 표지, A1판, 송풍기 및 기타 설비의 위치',
                  '도면의 LCS와 소화전함은 위 사진과 종방향 지점 일치 확인 전까지 설치 보류'],
        scope='2024년 실시설계 및 2025년 복구 방문 사진을 대조한 독립 단면 연구용 모델. 현장 실측, 준공 검증, 지도 배치와 교각 단면은 포함하지 않음.',
        axes=dict(x='성남 방향을 볼 때 오른쪽',y='성남 방향',z='위',unit='m',
                  origin='중앙분리대 축과 예시 구간 이등분선의 교점, 횡단면 최고 노면 높이',glb='Y up'),
        source=SOURCE, design=DESIGN, editableIllustration=REF,
        visualPaletteLinear=FINISH,
        limits=[
            '도면 축척 NONE. 31.38m는 중앙 및 양 외측 축 기준이다. 외곽 부재가 축 밖으로 돌출된다. 다른 공종 복구 폭과 구별한다.',
            '5.3m는 LCS 표지 하단의 도면상 여유고다. 사진의 안내표지에 적용하지 않았다.',
            '3.6m는 도면의 차로별 표지 중심 간격이다. 차로 구획 폭에 동일 적용했으며 현장여건에 따라 변경 가능하다.',
            '방문일은 기사 기준이다. 정확한 사진 방향과 측점은 미확인이다. 한쪽 차도의 관찰을 양쪽에 대칭 적용했고 이음 위치는 예시다.',
            '설계표에 명시하지 않은 모든 크기·길이·경사·단면·색·투과율·조명 상태·차선 패턴은 추정이다. 슬롯은 음영과 돌출을 근사한 형상으로 개수와 홈 깊이는 추정이다.',
            '구조 계산과 상세 설비를 생략했다. 파이프 외형은 솔리드로 표시하고 패널은 현별로 곡면을 근사했다.',
        ],
        measurements=checks,
        geometry=dict(objects=len(model.parts),closedSolids=model.solids,
                      vertices=sum(len(v) for v,_ in model.parts.values()),
                      triangles=sum(len(t) for _,t in model.parts.values()),
                      localBoundsM=bounds,minimumTriangleAreaM2=model.minimum,
                      test='각 볼록 부재의 면 중심 방향 및 변 쌍 대조. 각 부재가 닫혀 있고 외향이다. 부재 간 접촉과 겹침은 별도다.'),
        review='실제 준공 단면과 시각 대조 대기')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run():
    import bpy
    args = sys.argv[sys.argv.index('--')+1:]
    if len(args)!=1 or not args[0].strip():
        raise ValueError('Expected -- /path/to/new-directory')
    out = Path(args[0]).expanduser()
    if (not bpy.app.background or '--factory-startup' not in sys.argv or bpy.data.filepath
            or out.is_symlink() or (out.exists() and (not out.is_dir() or any(out.iterdir())))):
        raise ValueError('Use background factory startup and a new empty directory')
    out.mkdir(parents=True,exist_ok=True)
    m,checks = make()
    metadata = report(m,checks)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = 'Galhyeon_section_r2'
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1
    materials = {}
    for key,(red,green,blue,metal,rough) in FINISH.items():
        mat = bpy.data.materials.new('GH_'+key)
        mat.use_nodes = True
        node = next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        alpha = {'Pane':REF['glazingAlpha'],'Opal':REF['roofAlpha']}.get(key,1.)
        mat.diffuse_color = (red,green,blue,alpha)
        node.inputs['Base Color'].default_value = (red,green,blue,1)
        node.inputs['Alpha'].default_value = alpha
        node.inputs['Metallic'].default_value = metal
        node.inputs['Roughness'].default_value = rough
        if alpha<1:
            if hasattr(mat,'surface_render_method'):
                mat.surface_render_method = 'DITHERED'
            elif hasattr(mat,'blend_method'):
                mat.blend_method = 'HASHED'
        materials[key] = mat
    groups = {}
    for (part,key),(pts,faces) in m.parts.items():
        group = '_'.join(part.split('_')[:2])
        if group not in groups:
            groups[group] = bpy.data.collections.new(group)
            scene.collection.children.link(groups[group])
        mesh = bpy.data.meshes.new(part+'_'+key)
        mesh.from_pydata(pts,[],faces)
        mesh.update()
        if mesh.validate() or len(mesh.polygons)!=len(faces):
            raise ValueError(f'Invalid topology in {mesh.name}')
        for poly in mesh.polygons:
            if len(poly.vertices)!=3 or not (poly.area>1.e-10 and .999<poly.normal.length<1.001):
                raise ValueError(f'Invalid triangle in {mesh.name}')
        mesh.materials.append(materials[key])
        obj = bpy.data.objects.new(mesh.name,mesh)
        obj['source'] = '2024-04 LCS-003 / Gwacheon 2025-05-29 photo 1-2'
        obj['revision'] = 'r2'
        obj['scope'] = 'standalone design reference with illustrative dimensions'
        groups[group].objects.link(obj)
    metadata['geometry']['blenderCheck'] = '유효성 검사 및 단위 면법선·삼각형 면적 확인'
    metadata['blenderVersion'] = bpy.app.version_string
    metadata['scriptSha256'] = digest(Path(__file__))
    bpy.data.texts.new('Section_reference.json').write(json.dumps(metadata,ensure_ascii=False,indent=2))
    bpy.context.view_layer.update()
    blend,glb = out/'section.blend',out/'section.glb'
    if any(out.iterdir()):
        raise RuntimeError('Output directory changed')
    if 'FINISHED' not in bpy.ops.wm.save_as_mainfile(filepath=str(blend)):
        raise RuntimeError('Could not save section.blend')
    if 'FINISHED' not in bpy.ops.export_scene.gltf(filepath=str(glb),export_format='GLB',
            export_yup=True,export_normals=True,export_extras=True,export_animations=False):
        raise RuntimeError('Could not save section.glb')
    metadata['sha256'] = {f.name:digest(f) for f in (blend,glb)}
    (out/'metadata.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('GALHYEON_SECTION',metadata['geometry'])


if __name__ == '__main__':
    run()
