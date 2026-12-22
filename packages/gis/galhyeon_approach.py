"""Plan-only map study of the roads beside Galhyeon A1 and A2.

.venv/bin/python -B galhyeon_approach.py --check
--write updates the review JSON only. Reproduction is offline. No elevation,
ground, navigation or shared geometry is produced by this script.
"""
import argparse
import hashlib
import json
import math

import numpy as np
import shapely as sh
from pyproj import Transformer

from galhyeon_abutment import clean, rays
from galhyeon_north_end import axis_station
from road_audit import records
from test_galhyeon_span import ORIGIN, ROOT, close, digest, load, require

META = ROOT.parents[1]/'apps/blender/review-queue/infrastructure/galhyeon-whole/r1/metadata.json'
REPORT = ROOT/'galhyeon-approach-review.json'
ENDS = {'A1':-1, 'A2':1}
# The public /link/roadview endpoint returned this same Location again on
# re-query at each returned coordinate. Track direction does not date photos.
# id, abutment, requested lat/lon, initial pan, Kakao x/y, repeat lat/lon.
REDIRECTS = [
    ('1180281070', 'A1', '37.41160574,126.97782898', 305.2, 495105, 1086727, '37.41157862,126.97788311'),
    ('1180281872', 'A1', '37.41147426,126.97764929', 123.4, 495043, 1086701, '37.41148486,126.97760300'),
    ('1180281083', 'A1', '37.41162352,126.97777587', 306.8, 495064, 1086757, '37.41168671,126.97769782'),
    ('1180281859', 'A1', '37.41154251,126.97750262', 123.6, 495001, 1086729, '37.41158574,126.97741320'),
    ('1180281096', 'A1', '37.41182511,126.97741152', 307.8, 495025, 1086787, '37.41179480,126.97752158'),
    ('1180281845', 'A1', '37.41168361,126.97727163', 123.9, 494961, 1086756, '37.41168302,126.97723244'),
    ('1180281110', 'A1', '37.41193512,126.97730449', 308.8, 494985, 1086818, '37.41190649,126.97734082'),
    ('1180281831', 'A1', '37.41174098,126.97711257', 124.3, 494919, 1086784, '37.41178389,126.97704265'),
    ('1180281125', 'A1', '37.41205632,126.97713661', 309.5, 494946, 1086849, '37.41201818,126.97716457'),
    ('1180281817', 'A1', '37.41196257,126.97682815', 124.7, 494877, 1086812, '37.41188477,126.97685285'),
    ('1180281137', 'A1', '37.41210407,126.97696804', 309.9, 494919, 1086871, '37.41209745,126.97704255'),
    ('1180281803', 'A1', '37.41194490,126.97673876', 125.2, 494836, 1086841, '37.41198925,126.97666757'),
    ('1180281153', 'A1', '37.41217753,126.97696873', 310.3, 494880, 1086903, '37.41221275,126.97686630'),
    ('1180281785', 'A1', '37.41204686,126.97655185', 125.9, 494795, 1086870, '37.41209374,126.97648228'),
    ('1180281167', 'A1', '37.41229873,126.97680085', 311.8, 494843, 1086935, '37.41232804,126.97669909'),
    ('1180281771', 'A1', '37.41224152,126.97638466', 126.7, 494755, 1086899, '37.41219822,126.97630152'),
    ('1180281181', 'A1', '37.41238303,126.97652455', 314.8, 494806, 1086970, '37.41245415,126.97653187'),
    ('1180281756', 'A1', '37.41225078,126.97617803', 127.4, 494715, 1086929, '37.41230630,126.97612075'),
    ('1180281195', 'A1', '37.41254114,126.97646508', 317.3, 494772, 1087005, '37.41258027,126.97637821'),
    ('1180281742', 'A1', '37.41253885,126.97594769', 128.1, 494675, 1086960, '37.41241799,126.97593998'),
    ('1180281207', 'A1', '37.41266980,126.97610290', 319.4, 494738, 1087043, '37.41271719,126.97622454'),
    ('1180281729', 'A1', '37.41248312,126.97580391', 128.8, 494636, 1086990, '37.41252608,126.97576374'),
    ('1180281220', 'A1', '37.41292014,126.97601099', 320.5, 494705, 1087081, '37.41285411,126.97607539'),
    ('1180281714', 'A1', '37.41259801,126.97562919', 129.7, 494597, 1087022, '37.41264137,126.97558748'),
    ('1180281233', 'A1', '37.41305284,126.97585738', 321.1, 494674, 1087119, '37.41299104,126.97593528'),
    ('1180281246', 'A1', '37.41297930,126.97569249', 321.5, 494643, 1087158, '37.41313157,126.97579517'),
    ('1180281684', 'A1', '37.41282780,126.97527975', 130.6, 494520, 1087086, '37.41287196,126.97523950'),
    ('1180281260', 'A1', '37.41331825,126.97555016', 321.1, 494611, 1087197, '37.41327210,126.97565054'),
    ('1180281274', 'A1', '37.41328880,126.97528208', 320.4, 494579, 1087236, '37.41341263,126.97550590'),
    ('1180281288', 'A1', '37.41358366,126.97524294', 320.2, 494547, 1087274, '37.41354955,126.97536127'),
    ('1180280711', 'A2', '37.40886603,126.98303945', 303.5, 496230, 1085991, '37.40892686,126.98296675'),
    ('1180282226', 'A2', '37.40868242,126.98295899', 123.5, 496216, 1085935, '37.40872502,126.98290354'),
    ('1180280697', 'A2', '37.40883413,126.98308090', 303.2, 496272, 1085964, '37.40882958,126.98315653'),
    ('1180282239', 'A2', '37.40860189,126.98309554', 123.5, 496258, 1085908, '37.40862774,126.98309333'),
    ('1180280683', 'A2', '37.40867153,126.98341983', 303.2, 496314, 1085936, '37.40872869,126.98334632'),
    ('1180282252', 'A2', '37.40848792,126.98333936', 123.6, 496300, 1085881, '37.40853046,126.98328311'),
    ('1180280669', 'A2', '37.40863963,126.98346128', 303.3, 496356, 1085909, '37.40863141,126.98353610'),
    ('1180282266', 'A2', '37.40840740,126.98347591', 123.7, 496342, 1085853, '37.40842957,126.98347289'),
    ('1180280655', 'A2', '37.40847703,126.98380019', 303.4, 496398, 1085882, '37.40853412,126.98372588'),
    ('1180282279', 'A2', '37.40831015,126.98366609', 123.5, 496383, 1085826, '37.40833229,126.98365815'),
    ('1180280638', 'A2', '37.40839651,126.98393674', 303.3, 496440, 1085854, '37.40843324,126.98391566'),
    ('1180282293', 'A2', '37.40824480,126.98381483', 123.2, 496426, 1085798, '37.40823140,126.98385245'),
    ('1180280623', 'A2', '37.40828253,126.98418056', 303.3, 496482, 1085827, '37.40833595,126.98410544'),
    ('1180282306', 'A2', '37.40811565,126.98404646', 123.2, 496468, 1085771, '37.40813411,126.98404223'),
    ('1180280610', 'A2', '37.40827825,126.98423079', 303.5, 496524, 1085800, '37.40823867,126.98429522'),
    ('1180282321', 'A2', '37.40800167,126.98429028', 123.4, 496509, 1085744, '37.40803683,126.98422749'),
    ('1180280596', 'A2', '37.40808803,126.98456093', 303.5, 496565, 1085773, '37.40814138,126.98448048'),
    ('1180282332', 'A2', '37.40792115,126.98442682', 123.5, 496552, 1085717, '37.40793954,126.98442178'),
    ('1180280583', 'A2', '37.40799078,126.98475111', 303.4, 496608, 1085745, '37.40804049,126.98467477'),
    ('1180282344', 'A2', '37.40782390,126.98461701', 123.6, 496593, 1085689, '37.40783865,126.98460705'),
    ('1180280569', 'A2', '37.40791065,126.98488752', 303.5, 496650, 1085718, '37.40794321,126.98486455'),
    ('1180282356', 'A2', '37.40775862,126.98476624', 123.4, 496636, 1085663, '37.40774497,126.98480134'),
    ('1180280556', 'A2', '37.40779732,126.98513182', 303.5, 496692, 1085690, '37.40784232,126.98505433'),
    ('1180282372', 'A2', '37.40763009,126.98499841', 123.4, 496677, 1085634, '37.40764048,126.98498660'),
    ('1180280540', 'A2', '37.40770058,126.98532240', 303.3, 496733, 1085663, '37.40774503,126.98523959'),
    ('1180282385', 'A2', '37.40751676,126.98524271', 123.3, 496719, 1085607, '37.40754319,126.98517638'),
    ('1180280527', 'A2', '37.40766879,126.98536399', 303.4, 496775, 1085636, '37.40764774,126.98542936'),
    ('1180282395', 'A2', '37.40743659,126.98537958', 123.3, 496762, 1085579, '37.40744230,126.98537067'),
    ('1180282407', 'A2', '37.40733985,126.98557016', 123.2, 496803, 1085553, '37.40734862,126.98555593'),
    ('1180280500', 'A2', '37.40742692,126.98584045', 303.5, 496859, 1085581, '37.40744956,126.98580892'),
    ('1180282420', 'A2', '37.40727489,126.98571917', 123.2, 496845, 1085525, '37.40724773,126.98574570'),
    ('1178003341', 'A1', '37.41317249,126.97475560', 131.3, 494414, 1087178, '37.41320344,126.97476044'),
    ('1178003342', 'A1', '37.41315785,126.97512687', 131.4, 494452, 1087145, '37.41308454,126.97493218'),
    ('1178003343', 'A1', '37.41294270,126.97510503', 130.9, 494490, 1087112, '37.41296564,126.97510392'),
    ('1178003345', 'A1', '37.41284835,126.97553728', 130.1, 494561, 1087053, '37.41275307,126.97542479'),
]


def smooth(q):
    t = max(0.,min(1.,q))
    return t*t*(3-2*t)


def unit(v):
    return v/np.linalg.norm(v)


def station(axis,p):
    return axis.project(sh.Point(p+ORIGIN))


def evidence(axis,ends):
    project = Transformer.from_crs(5181,5186,always_xy=True)
    wgs = Transformer.from_crs(5186,4326,always_xy=True)
    out = {}
    for pid,end,request,heading,x,y,repeat in REDIRECTS:
        require(pid not in out, 'Duplicate camera')
        pos = np.array(project.transform(x*.4,y*.4))
        s,c,b = axis_station(axis,pos)
        x_road = (pos-c)@b[1]
        t = ENDS[end]*(s-station(axis,np.asarray(ends[end]['centre'])))
        lon,lat = wgs.transform(*pos)
        require(f'{lat:.8f},{lon:.8f}'==repeat, 'Source projection changed')
        lookup = 'https://map.kakao.com/link/roadview/'
        url = (f'https://map.kakao.com/?panoid={pid}&pan={heading}&zoom=0&map_type=TYPE_MAP'
               f'&map_attribute=ROADVIEW&urlX={x}.0&urlY={y}.0')
        # 0610 is a separate check of the line at the J105 underpass.
        out[pid] = dict(id=pid,end=end,xy5186=pos,roadStationM=s,offsetFromEndM=t,
                        roadRightM=x_road,heading=heading,side='left' if x_road<0 else 'right',
                        usedForTrack=bool(t<275 and pid.startswith('118028') and pid!='1180280610'),date=None,screenChecked=False,
                        queryURL=lookup+request,redirect=url,repeatURL=lookup+repeat,
                        repeatSHA256=hashlib.sha256(url.encode()).hexdigest())
    return out


class Tracks:
    """Fit the XY tracks separately. The official line provides chainage only."""

    def __init__(self, row, views, axis):
        self.anchor = row
        self.end = row['label']
        self.sign = ENDS[self.end]
        self.c = np.asarray(row['centre'])
        self.u = np.asarray(row['along'])
        self.x = np.asarray(row['across'])
        self.axis = axis
        self.samples = {}
        for side in ('left','right'):
            selected = [v for v in views.values() if v['end']==self.end and v['side']==side and v['usedForTrack']]
            self.samples[side] = np.asarray(sorted((v['offsetFromEndM'],*(v['xy5186']-ORIGIN)) for v in selected))
        self.steps = np.arange(0,255,.5)
        points = np.array([self.lookup(t)[0] for t in self.steps])
        self.chain = np.r_[0,np.cumsum(np.linalg.norm(np.diff(points,axis=0),axis=1))]

    def lane(self,side,t):
        src = self.samples[side]
        delta = src[:,0]-t
        weight = np.exp(-.5*(delta/23.)**2)[:,None]
        model = np.column_stack((np.ones(len(delta)),delta,delta**2))
        return np.linalg.lstsq(weight*model,weight*src[:,1:],rcond=None)[0][0]

    def lookup(self,t):
        left = self.lane('left',t)
        right = self.lane('right',t)
        chord = self.c+t*self.sign*self.u
        centre = chord+smooth(t/38)*((left+right)*.5-chord)
        return centre,left,right

    def tangent(self,t,side=None):
        func = (lambda s:self.lookup(s)[0]) if not side else (lambda s:self.lane(side,s))
        return unit(self.sign*(func(t+.01)-func(t-.01)))

    def at(self,d):
        require(0<=d<self.chain[-1], 'Outside candidate')
        t = np.interp(d,self.chain,self.steps)
        c,left,right = self.lookup(t)
        u = self.tangent(t) if d else self.u
        across = u[::-1]*[1,-1]+u*(self.x@self.u)*(1-smooth(d/25)) if d else self.x
        return c,u,across,left,right

    def errors(self, views):
        out = {}
        for row in views.values():
            if row['end']!=self.end or row['offsetFromEndM']>250:
                continue
            t = row['offsetFromEndM']
            measured = row['xy5186']-ORIGIN
            pred = self.lane(row['side'],t)
            out[row['id']] = np.linalg.norm(measured-pred)
        return out


# 1280 x 720 zoom 0. A camera may face against traffic. The side is taken
# from its position, never from the heading of a chosen review image.
READINGS = {
    '1083': (307,6,'inside','중앙분리대와 양쪽 실선. 파란 유도선과 청백색 혼합선은 계산에서 제외.'),
    '1859': (304,6,'inside','왼쪽 방호벽과 우측 중앙분리대. 글자에 겹친 점선은 간격 계산에서 제외.'),
    '1153': (310,6,'inside','터널 안. y490 점선 x500과 공백상 추정 x730±14, 외선 x1130±25, 벽 x1260. 불확실해 보정에서 제외.'),
    '1167': (312,6,'inside','안양 방향 터널 끝 직전.'),
    '1684': (311,6,'inside','한쪽 아치형 3차로 터널 안.'),
    '1178003343': (311,6,'inside','한쪽 아치형 3차로 터널 안.'),
    '1178003341': (311,6,'inside','한쪽 아치형 3차로 터널 안.'),
    '0623': (123,6,'inside','지붕 안.'),
    '2306': (123,6,'inside','지붕 안.'),
    '0610': (123,6,'open','J105 상부. 열린 하늘.'),
    '0596': (123,6,'open','열린 하늘.'),
    '1096': (308,7,'inside','상부 원통 두 개, 위 투명판과 아래 청회색 띠. 파란 유도선은 차선에서 제외. 중앙은 화면 밖.'),
    '1137': (310,6,'inside','요금소 방향 오른쪽 차로가 추가되며 차폭이 벌어진다.'),
    '1181': (315,5,'open','안양 쪽 지붕 끝을 지나 외측 가드레일과 요금소 방향 확폭. 반대 차도는 지붕 아래.'),
    '1207': (319,6,'open','y493 x158 점선, x348±20 측선, x554 유도선, x692 점선, x1067±30 우측 외선. 가드레일은 화면 밖. 확폭량 보류.'),
    '1233': (321,6,'open','요금소 앞 우측 가드레일.'),
    '1845': (304,6,'inside','반대편 3차로 아치형 터널.'),
    '1817': (305,6,'inside','3차로 아치형 터널. 바깥쪽 왼벽과 중앙분리대 확인.'),
    '1771': (307,5,'inside','왼쪽 투명 보강판과 트인 측면 기둥이 있는 아치형 터널.'),
    '1742': (308,6,'inside','한쪽 차도만 터널에 남는다.'),
    '1714': (310,6,'inside','한쪽 차도만 지붕 아래.'),
    '0697': (123,6,'inside','지붕 안. 외측 하부 흡음판, 상부 투광부와 중앙 청색 띠.'),
    '0669': (123,6,'inside','양방향 지붕. 중앙 쪽 세 차로와 왼쪽 합류차로 화살표. 청색 유도선은 차선에서 제외.'),
    '0638': (123,6,'inside','지붕 안, 중앙분리대 청색 띠와 외측 흡음판.'),
    '0569': (123,6,'open','열린 하늘, 투광 방음벽과 왼쪽 이중선.'),
    '0540': (123,6,'open','열린 하늘, 투광 방음벽과 왼쪽 이중선.'),
    '2252': (123,6,'inside','3차로, 오른쪽 분홍 유도선 및 16 북의왕, 47 과천·의왕 현수 표지.'),
    '2293': (123,6,'inside','3차로 지붕 안. 오른쪽 분홍 안내.'),
    '2321': (123,6,'open','3차로, 우측 분홍 유도선과 분기 시작. 중앙 일부가 방향 UI에 가림.'),
    '2356': (123,6,'open','빨간 유도봉과 사선 도색을 따라 3차로와 연결로 분기.'),
    '2385': (123,6,'open','3차로와 분기 연결로, 붉은 유도봉과 사선 도색.'),
}
# y, ordered white markings used to calibrate pitch, wall foot, outer edge,
# median, other annotations. Colour guidance and UI are not scale marks.
PIXELS = {
    '1083': (450,[170,791],938,791,85,'양쪽 실선 사이 3차로. x240 파란선·x345±25 청백색 선 제외. x550 점선과 x85±12 분리대.'),
    '1859': (414,[571,989],434,571,1040,'양쪽 실선 사이 3차로. x690 점선 가림과 x827 점선은 스케일에서 제외. 왼벽 ±8, 분리대 ±20px.'),
    '0697': (450,[541,1100],258,None,1190,'3차로 바깥 합류. x495 점선, x718 공백 근사, x923 청색과 겹친 선은 제외. 벽 ±10, 분리대 ±20px.'),
    '2252': (450,[],902,None,180,'x214 실선, x632 분홍선, x717 흰선, x847 점선을 간격에 쓰지 않음. 중앙 ±18, 우측벽 ±11px. 동일 방향의 별도 시점 환산높이 민감도 적용.'),
    '1096': (500,[530,985],1125,985,None,'왼 점선 ±8, 우측 외선 ±15, 벽 ±16px. 차로 간격 해석 유의.'),
    '1137': (490,[514,755],1210,1130,None,'외측 가장자리 x1130±30px. 추가차로로 벌어지는 구간.'),
    '1817': (460,[520,714,915,1130],335,520,1194,'좌측 흰실선, 두 점선과 중앙 쪽 실선.'),
    '0669': (437,[535,716,899,1080],254,None,1120,'왼쪽 x415 보조선과 x899 부근 청색 안내는 간격 계산에서 제외.'),
    '2321': (471,[735,964],1090,964,154,'중앙 가까운 흰선 x179. x824 분홍선 및 UI는 제외.'),
}


def project_wall(view, tr, focal, pitch, transferred_h=None):
    """Use a common image row. Camera height is a nuisance scale, not a ground elevation."""
    code = view['id'][-4:]
    pan,tilt,_,_ = READINGS[code]
    y,marks,wall,outer,median,note = PIXELS[code]
    s = view['offsetFromEndM']
    side = 1 if view['side']=='right' else -1
    cam = view['xy5186']-ORIGIN
    tangent = tr.tangent(s,view['side'])
    basis = np.array([tangent,tangent[::-1]*[1,-1]])
    def solve(fall=0,dx=0,spacing=0):
        lines = np.linspace(-.5,.5,len(marks))*spacing+marks
        v = rays([(x,y) for x in [*lines,wall+dx,outer or wall,median or wall]],pan,tilt,focal,basis)
        project = v[:,:2]/(v[:,2]-side*fall*v[:,1])[:,None]
        if transferred_h is not None:
            h = transferred_h*(1.-spacing/200)
        else:
            intervals = 3 if code in ('1083','1859','0697') else len(marks)-1
            h = pitch*intervals / abs(project[len(marks)-1,1]-project[0,1])
        surface = cam+(h*project[-3:]) @ basis
        # Assign the foot to the station it projects to, not where the car was.
        d = tr.sign*(h*project[-3,0])+np.interp(s,tr.steps,tr.chain)
        centre,u,across,left,right = tr.at(d)
        n = u[::-1]*[1,-1]
        half = (surface-centre) @ n * side
        camera_offset = ((right if side==1 else left)-centre) @ n * side
        return dict(distanceM=d, impliedHeightM=h, wallXY=surface[0], wallFootM=half[0],
                    roadEdgeM=half[1] if outer else None, medianFaceM=half[2] if median else None,
                    cameraToWallM=half[0]-camera_offset, cameraTrackM=camera_offset)
    assumption = solve()
    tests = [solve(fall=.02),solve(fall=-.02),solve(dx=15,spacing=-20),solve(dx=-15,spacing=20)]
    vals = [a['wallFootM'] for a in tests]
    return dict(id=view['id'],side=view['side'],rowY=y,markings=marks,wall=wall,outer=outer,median=median,
                note=note,projected=assumption, wallSensitivityM=[min(vals),max(vals)],
                usage='excludedScale' if code=='1096' else ('estimateFromWall' if transferred_h else 'pitchEstimate'))


def annotate(tracks, observations, focal, pitch):
    for code,(pan,tilt,roof,note) in READINGS.items():
        key = '118028'+code if len(code)==4 else code
        v = observations[key]
        v.update(pan=pan,tilt=tilt,date='2024-03',screenChecked=True,roof=roof,note=note,
                 url=f'https://map.kakao.com/?panoid={key}&pan={pan}&tilt={tilt}&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW')
    measurements = [project_wall(observations['118028'+k],tracks[observations['118028'+k]['end']],focal,pitch)
                    for k in PIXELS if k!='2252']
    levels = [m['projected']['impliedHeightM'] for m in measurements if m['id'][-4:] in ('0697','0669','2321')]
    measurements.append(project_wall(observations['1180282252'],tracks['A2'],focal,pitch,np.median(levels)))
    return measurements


def limits_for(tr, photos):
    result = {}
    for side in ('left','right'):
        checked = [p for p in photos.values() if p['end']==tr.end and p['side']==side and p['screenChecked']]
        last = max([c['offsetFromEndM'] for c in checked if c.get('roof')=='inside'],default=None)
        first = min([c['offsetFromEndM'] for c in checked if c.get('roof')=='open'],default=None)
        require(last is not None and (first is None or last<first), 'Inconsistent ends')
        result[side] = dict(lastInsideRoadOffsetM=last,firstOpenRoadOffsetM=first)
    return result


def interpolate(pairs,d):
    if d>=pairs[-1][0]:
        return pairs[-1][1]
    for (a,x),(b,y) in zip(pairs,pairs[1:]):
        if d<=b:
            return x+(y-x)*smooth((d-a)/(b-a))
    raise ValueError('No wall evidence')


def sections(tr, photos, samples):
    """Separate the camera traces, shoulder offsets and central gap.

    All nonzero widths are estimates. The first outer and frame points use
    the archived joint itself, even when it is skewed to the road normal.
    """
    anchor = tr.anchor
    limits = limits_for(tr,photos)
    pairs = {}
    mid = {}
    for sign,side in ((-1,'left'),(1,'right')):
        offset = sign*(tr.lane(side,0.)-tr.c)@(tr.u[::-1]*[1,-1])
        pairs[side] = [(0.,15.08-offset)]
        mid[side] = [(0.,.43)]
        for row in samples:
            if photos[row['id']]['end']!=tr.end or side!=row['side'] or row['usage']=='excludedScale':
                continue
            value = row['projected']
            pairs[side].append((value['distanceM'],value['cameraToWallM']))
            if tr.end=='A1' and value['medianFaceM'] is not None:
                mid[side].append((value['distanceM'],value['medianFaceM']))
        pairs[side].sort()
        mid[side].sort()
    # At 104 m the left median is beyond the image. Do not treat the
    # unexplained extra space as an asphalt lane or additional wall sighting.
    if tr.end=='A1':
        mid['left'].append(mid['right'][-1])
    result = []
    for d in range(0,201,5):
        c,u,x,left,right = tr.at(d)
        s = station(tr.axis,c)
        road_offset = tr.sign*(s-station(tr.axis,tr.c))
        row = dict(distanceM=d,stationM=anchor['stationM']+d*tr.sign,centre=c,
                   roadStationM=s,along=u,across=x,status='locked' if not d else
                   'interpolated' if d<=50 else 'reviewOnly' if d<=100 else 'widthHeld')
        for sign, side, track in ((-1,'left',left),(1,'right',right)):
            title = side.title()
            camera = sign*(track-c)@(u[::-1]*[1,-1])
            wall = camera+interpolate(pairs[side],d)
            median = interpolate(mid[side],d)
            if tr.end=='A1' and d>mid[side][-1][0]:
                # Leave room between diverging carriageways beyond the last
                # readable section. The intervening ground has no height here.
                p0,u0,_,l0,r0 = tr.at(mid[side][-1][0])
                prior = sign*((l0 if side=='left' else r0)-p0)@(u0[::-1]*[1,-1])
                median += max(0,camera-prior)
            outer = wall+.77
            if d==0:
                outer,wall,median = 15.85,15.08,.43
            row[side+'M'] = outer
            row[side] = c+x*sign*outer
            row['wall'+title] = c+x*sign*wall
            row['frame'+title] = c+x*sign*(wall+.61)
            row['median'+title+'M'] = median
            row['median'+title] = c+x*sign*median
            row['innerFrame'+title] = c+x*sign*(median-.43)
            row['camera'+title+'M'] = camera
            limit = limits[side]
            row['roof'+title] = ('insideRange' if road_offset<=limit['lastInsideRoadOffsetM'] else
                                'openRange' if limit['firstOpenRoadOffsetM'] is not None and
                                  road_offset>=limit['firstOpenRoadOffsetM'] else 'held')
            require(0 < median < camera < wall < 30, 'Cross-section order')
        if not d:
            for key in ('left','right','frameLeft','frameRight'):
                expected = (anchor['deckENU'] if tr.end=='A1' else anchor['A2'])[key][:2]
                close(row[key],expected,'Join '+key,.000001)
                row[key] = expected
        result.append(row)
    return result,dict(portals=limits,wallOffsetKnots=pairs,estimatedMedianKnots=mid)


def corridor(rows):
    """Check the two outer edges and the gap separately. No artificial road fill."""
    def band(left,right):
        coords = [v[left] for v in rows]+[v[right] for v in rows[::-1]]
        poly = sh.Polygon(np.asarray(coords)+ORIGIN)
        require(poly.is_valid and poly.area>0,'Boundary folds')
        return poly
    outer = band('left','right')
    median = band('medianLeft','medianRight')
    tracks = band('left','medianLeft').union(band('medianRight','right'))
    close(outer.area,tracks.area+median.area,'Corridor partition',.0001)
    return outer,tracks,median


def check_rows(rows,tr):
    require(np.array_equal([r['distanceM'] for r in rows],np.arange(0,201,5)), 'Sampling')
    for name in ('centre','left','right','along','across','stationM'):
        close(rows[0][name],tr.anchor[name],name,.00000001)
    ds = np.linalg.norm(np.diff([v['centre'] for v in rows],axis=0),axis=1)
    require(ds.min()>4.996 and ds.max()<5.001,'Station distances')
    for v in rows:
        close(np.linalg.norm(v['along']),1.,'Tangent')
        n = v['along'][::-1]*[1,-1]
        close(n@v['across'],1.,'Perpendicular scale')
        for side,sign in [('left',-1),('right',1)]:
            close(sign*n@(v[side]-v['centre']),v[side+'M'],'Edge offsets')
            close(sign*n@(v['frame'+side.title()]-v['centre']),v[side+'M']-.16,'Frame offsets')
            close(sign*n@(v['wall'+side.title()]-v['centre']),v[side+'M']-.77,'Wall offsets')
    require(np.all(tr.sign*np.diff([v['roadStationM']for v in rows])>0),'Reversed chainage')
    return dict(centreChordRangeM=[min(ds),max(ds)],horizontalLengthM=ds.sum(),anchorStationM=rows[0]['stationM'])


def landmarks(axes,cover):
    windows = {end:corridor(rows)[0] for end,rows in axes.items()}
    near = sh.union_all(list(windows.values())).buffer(10.)
    roi = [(r.JIBUN,r.PNU,g) for r,g in records(15144894,'LP_PA_BBND') if near.intersects(g)]
    surfaces = {}
    for layer in ('RDL_RDAR_AS','RDL_PROT_LS','RDL_SMRW_LS'):
        surfaces[layer] = [(r.FTR_IDN,g) for r,g in records(15129912,layer) if near.intersects(g)]
    street = [(r.RW_SN,g) for r,g in records(15145195,'TL_SPRD_RW') if r.RW_SN!=581 and near.intersects(g)]
    reference = load(ROOT/'galhyeon-viewpoints.json')
    result = {}
    def overlap(layer,mask):
        return [dict(id=code,overlapM2=g.intersection(mask).area,intersectionLengthM=g.intersection(mask).length
                     if g.geom_type.endswith('LineString') else None) for code,g in sorted(layer,key=lambda row:row[0])
                if g.intersects(mask)]
    for end,rows in axes.items():
        reach = 25 if end=='A1' else 35
        sections = []
        for d in (reach,50,100,150,200):
            subset = [r for r in rows if r['distanceM']<=d]
            envelope,bands,median = corridor(subset)
            last = subset[-1]
            section = sh.LineString([last[k]+ORIGIN for k in ('left','right')])
            names = [dict(lot=name,pnu=code,crossSectionM=section.intersection(g).length)
                     for name,code,g in roi if section.intersects(g)]
            sections.append(dict(distanceM=d,parcelCuts=names,outerEnvelopeM2=envelope.area,
                                 excludingMedianM2=bands.area,medianM2=median.area,
                                 outside581M2=envelope.difference(cover).area,
                                 otherRoadProjection=overlap(street,envelope),
                                 municipalProjection={k:overlap(v,envelope) for k,v in surfaces.items()}))
        junction = 'J100' if end=='A1' else 'J105'
        hit = next(v for v in reference['junctions'] if v['id']==junction)
        line = sh.LineString([v['centre']+ORIGIN for v in rows])
        point = sh.Point(hit['xy'])
        result[end] = dict(assessmentLengthM=reach,sections=sections,
                           compareOnly=dict(junction=junction,xy5186=hit['xy'],otherRoad=hit['otherRoad'],
                                            atM=line.project(point),distanceToAxisM=line.distance(point),
                                            skyview=hit['skyview'],status='gradeSeparationHeld'))
    return result


def report():
    inputs = [META,ROOT/'galhyeon-viaduct-sources.json',ROOT/'galhyeon-viewpoints.json',
              ROOT/'galhyeon-terrain-review.json',ROOT/'galhyeon-height-review.json',
              ROOT/'galhyeon_abutment.py',ROOT/'galhyeon_north_end.py']
    hashes = {str(p.relative_to(ROOT.parents[1])):digest(p) for p in inputs}
    meta = load(META)
    fit = meta['fit']
    require(meta['approved'] is False and meta['estimate'] and not meta['applied'],'Reference state')
    close(fit['origin'],ORIGIN,'Origin')
    for key in inputs[1:3]:
        require(digest(key)==fit['sourceSHA256'][key.name],'Design or map revision')
    files = load(inputs[3])['municipalLayers']
    sources = {}
    for code,day in [(15144894,'2026-07-27'),(15145144,'2026-08-06'),(15145195,'2026-08-06'),(15129912,'2026-01-14')]:
        ref = files[str(code)]
        require(digest(ROOT/'source'/f'{code}.zip')==ref['sha256'],'Municipal source changed')
        sources[str(code)] = dict(date=day,sha256=ref['sha256'],url=ref['url'])
    axis = next(g for r,g in records(15145144,'TL_SPRD_MANAGE') if r.RDS_MAN_NO==1591)
    cover = next(g for r,g in records(15145195,'TL_SPRD_RW') if r.RW_SN==581)
    design = load(inputs[1])['restorationDesign']['drawing']
    pitch = design['crossSection']['laneIndicatorCenterSpacingMm']/1000
    focal = fit['image']['focalPx']
    anchors = {v['label']:v for v in fit['piers'] if v['label'] in ENDS}
    observed = evidence(axis,anchors)
    tracks = {k:Tracks(v,observed,axis) for k,v in anchors.items()}
    samples = annotate(tracks,observed,focal,pitch)
    axes,derivation = {},{}
    for k,tr in tracks.items():
        data,how = sections(tr,observed,samples)
        errors = tr.errors(observed)
        how.update(check_rows(data,tr))
        how.update(cameraTrackErrorsM=errors,maximumDeviationM=max(errors.values()))
        require(how['maximumDeviationM']<.5,'Camera fit drift')
        axes[k],derivation[k] = data,how
    return clean(dict(
        asOf='2026-12-16', estimate=True, approved=False, applied=False, notNavigable=True,
        crs='EPSG:5186',origin=ORIGIN, datumM=55,verifiedElevation=False, verifiedRoadEdges=False,
        scope='갈현고가교 독립 사본 양끝에서 양방향 차도와 방호벽의 추정 평면만 비교한다. 지반·사면·종단 접속은 별도 검토한다.',
        axes=axes, derivation=derivation, comparison=landmarks(axes,cover),
        archiveSHA256=hashes, municipal=sources, drawing=design,
        bidReference=load(inputs[4])['procurement']['records'][0],
        counts=dict(projectedCameras=len(observed),screenChecked=sum(p['screenChecked']for p in observed.values()),
                    trackCameras=sum(p['usedForTrack'] for p in observed.values()),sectionsPerEnd=41),
        lens=dict(viewport=[1280,720],zoom=0,focalPx=focal,assumedLanePitchM=pitch),
        widthPhotos=samples,observations=observed,
        fields=[
            'axes.A1과 axes.A2는 도시 원점 기준 동·북 m. distanceM은 해당 이음에서 바깥으로 5m 간격, stationM은 r1 내부 거리로 A1은 감소하고 A2는 증가한다. roadStationM은 도로명 선형 1591 북서쪽 시작부터의 평면거리다.',
            'along은 성남 쪽 단위접선, across는 그 오른쪽 직교거리 1m당 XY 변위다. left와 right는 바깥 모서리이며 leftM과 rightM은 각각 양수 반폭이다. 점은 centre ± across·반폭으로 계산한다.',
            'wallLeft 및 wallRight는 바깥 방호벽 바닥, frameLeft 및 frameRight는 골조 축의 평면 후보이다. medianLeft와 medianRight는 안쪽 방호벽 바닥이다. innerFrameLeft 및 innerFrameRight는 중앙 골조 축 추정이다. 열린 구간에서 골조를 생성하라는 뜻이 아니다.',
            '시작 단면은 원본 좌표 고정. 50m 이내 수치는 사진 보간이며 우선 검토 범위는 A1 25m와 A2 35m다. 이후 reviewOnly는 추가 대조 전용이다. widthHeld는 분기·요금소와 가림으로 폭을 확정하지 않고 접속 검토용 가설로만 보존한다.',
        ],
        method=[
            '공식 카카오 /link/roadview의 Location에서 URL 좌표를 2.5로 나누고 EPSG:5181에서 5186으로 환산했다. 촬영점 재조회에서 같은 Location이 반환된 자료만 사용했다. 화면 대조는 주 작업자가 했으며 날짜는 직접 대조한 구도에만 기록했다. 2024년 3월의 영상으로 2025년 복구 후 세부 치수를 확정하지 않는다.',
            '1591 최근접 거리 순으로 양방향 촬영점의 동·북 좌표에 각각 국소 2차 회귀를 적용했다. 거리 차 23m를 기준으로 가우스 가중을 주었다. 두 궤적의 중간선을 기준으로 첫 38m만 원래 이음 중심·접선에 부드럽게 연결하고 전단은 25m에서 0으로 줄였다. 0.5m 간격의 길이 합으로 5m 단면을 재배치했다. J105 인근 1180280610은 회귀에서 뺀 별도 대조점이다.',
            '주행 차선과 분리대가 보이는 화면의 동일 높이에서 각도를 역투영했다. 설계도 LCS-003의 3.6m 중심 간격을 차로 간격 가정으로 사용했다. 양 실선의 3차로 구간 또는 인접한 흰선의 간격만 썼다. 밝은색 안내선과 글자·수풀·UI에 가린 중간선은 기준에서 제외했다.',
            '높이를 얻기 위한 계산이 아니다. 촬영차 높이는 수평 환산의 중간값이다. 1096은 한 차로 가정으로 약 1.45m여서 다른 구도와 맞지 않아 제외했다. 2252는 판독한 벽 접점에 0697·0669·2321 영상 환산높이의 중앙값을 적용했고 중간 차선은 쓰지 않았다. wallSensitivityM은 횡경사 ±2%, 벽 ±15px 및 전체 선 간격 ±20px 또는 2252 높이 ±10%를 바꾼 시험으로 신뢰구간이 아니다.',
            '궤적에서 벽 바닥까지의 차이를 관측 지점 사이에서 보간했다. r1 가정의 벽에서 외곽까지 0.77m, 골조 축까지 0.61m는 유지했다. A1은 분리대 안쪽을 도로 폭에서 제외해 두 열로 구분했다. 안양 방향 중앙벽이 화면 밖인 원거리에서는 반대편 중앙벽 변화량을 참고했다. A2는 하나의 중앙선과 양쪽 0.43m의 분리대를 가정하며 분기와 합류는 도면 확정 전이다.',
            '단면 자료의 지적도 절단 길이와 타 도로 중첩은 평면 대조 전용이다. 지상도로와 신호·보행 연결에 적용하지 않는다. 581 경계 밖 부분도 임의로 절단하거나 50m로 확장하지 않았다.',
        ],
        holds=[
            '2024년 영상과 설계도는 기준 시점이 다르다. 공고의 314m와 설계상 총 측점 차 845m로 양측 지붕의 종료 위치를 나누지 않았다. 마지막 지붕 안쪽 촬영점과 첫 외부 촬영점 사이만 경계 후보이다. A1 성남행 쪽 끝은 약 332m 촬영점에서도 미확인이다.',
            'A1 요금소의 추가 차로와 A2 연결로는 별개 후보이다. 분기부를 하나의 평면으로 메우지 않는다. J100·J105 하부도로의 입체 교차 및 실제 토공 사면의 수직 접점은 이 자료로 확정할 수 없다.',
            '카메라 궤적과 지도 원본의 차이는 정밀 측량 오차가 아니다. 신규 교통 경로와 보행면, 충돌 및 기존 도로에는 반영하지 않았다.',
        ]))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--check',action='store_true')
    group.add_argument('--write',action='store_true')
    args = parser.parse_args()
    result = report()
    if args.write:
        REPORT.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    elif args.check:
        require(result==load(REPORT),'Source or assessment changed')
        print('Verified both ends and 82 trial sections. No geography changed.')
    else:
        print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
