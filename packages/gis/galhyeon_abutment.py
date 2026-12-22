"""Estimate the A2 joint from roadview, independently of cadastral lines.

.venv/bin/python -B galhyeon_abutment.py --check
--write updates the evidence report only. This never edits a map or scene.
All camera lookups below are archived, so reproduction needs no network.
"""
import argparse
import hashlib
import itertools
import json
import math
from urllib.parse import parse_qs, urlsplit

import numpy as np
import shapely as sh
from pyproj import Transformer

from galhyeon_profile import ground
from galhyeon_west import triangulate
from road_audit import records
from test_galhyeon_span import ORIGIN, ROOT, close, digest, load, require

R3 = ROOT.parents[1] / 'apps/blender/review-queue/infrastructure/galhyeon-line/r3'
REPORT = ROOT / 'galhyeon-abutment-review.json'
DAYS = {15144894:'2026-07-27', 15145144:'2026-08-06', 15145195:'2026-08-06', 15129912:'2026-01-14'}
# Existing r3 section assumptions in metres. Do not import modelling tools.
SLAB = 15.85
CROSS = .02
FLAT = .95
# Official Kakao /link/roadview Location values. Re-querying the projected
# camera returned the identical URL for all six entries on 2026-12-16.
LOOKUPS = {
    '1180280724': ('37.40913948,126.98284245', 303.6, 496188, 1086019),
    '1180280711': ('37.40892731,126.98289757', 303.5, 496230, 1085991),
    '1180282213': ('37.40882151,126.98281147', 123.5, 496174, 1085963),
    '1180282226': ('37.40871358,126.98301990', 123.5, 496216, 1085935),
    '1211807974': ('37.40951795,126.98310216', 99.5, 496252, 1086167),
    '1211807885': ('37.40928376,126.98365568', 336.7, 496388, 1086093),
}
# Positive pitch looks down. Pixel coordinates from the 1280 x 720 image.
JOINTS = {
    '1180280711': dict(side=-1, pan=303, tilt=17, sign=[1045,425], metal=[[1013,475],[355,571]],
                       note='오른쪽 흰 바탕 A2 표찰과 금속 이음. 첫 점 y±5, 둘째 점 y570~572. 이전 근삿값 (357,571)을 (355,571)로 재판독.'),
    '1180282226': dict(side=1, pan=303, tilt=16, sign=[368,347], metal=[[399,390],[979,345]],
                       note='왼쪽 흰 A2 표찰과 차도를 가로지르는 이음. 표찰은 위치 대조에만 사용.'),
}
GROUND = {
    '1211808411': (140,600,292,5,571,'가로등 겹침'),
    '1211808405': (153,548,269,3,495,'밝은 측면 거더 아랫모서리와 푸른 하부 표시가 만나는 지점'),
    '1211808401': (163,565,290,4,479,'나무 겹침'),
    '1211807974': (191,644,261,5,None,'나무 끝에 가림. x±10'),
    '1211807885': (243,632,276,10,None,'수목 뒤 지지점 추정. x±14'),
}


def clean(value):
    if isinstance(value, dict):
        return {k:clean(v) for k,v in value.items()}
    if isinstance(value, (np.ndarray, list, tuple)):
        return [clean(x) for x in value]
    if isinstance(value, (float, np.floating)):
        return round(float(value), 9) or 0.
    return value.item() if isinstance(value, np.generic) else value


def camera_data(east):
    result = {}
    project = Transformer.from_crs(5181,5186,always_xy=True)
    to_geo = Transformer.from_crs(5186,4326,always_xy=True)
    base = 'https://map.kakao.com/link/roadview/'
    for pid, (query, heading, x, y) in LOOKUPS.items():
        xy = project.transform(x*.4, y*.4)
        lon,lat = to_geo.transform(*xy)
        redir = (f'https://map.kakao.com/?panoid={pid}&pan={heading}&zoom=0&map_type=TYPE_MAP'
                 f'&map_attribute=ROADVIEW&urlX={x}.0&urlY={y}.0')
        result[pid] = dict(xy=xy, queryURL=base+query, redirectURL=redir,
                           repeatURL=base+f'{lat:.8f},{lon:.8f}',
                           repeatLocationSHA256=hashlib.sha256(redir.encode()).hexdigest())
    for v in east['cameras']:
        if v['panoId'] in GROUND:
            result[v['panoId']] = {k:v[k] for k in ('xy','queryURL','redirectURL','repeatURL','repeatLocationSHA256')}
    for pid, data in result.items():
        query = parse_qs(urlsplit(data['redirectURL']).query)
        require(query['panoid']==[pid], 'Camera identity')
        actual = project.transform(float(query['urlX'][0])*.4,float(query['urlY'][0])*.4)
        close(actual,data['xy'],'Camera projection')
        if pid in JOINTS:
            data.update(JOINTS[pid])
        elif pid in GROUND:
            pan,x,y,dy,wall,note = GROUND[pid]
            data.update(pan=pan, tilt=0, lowerCorner=[x,y], yTolerancePx=dy, distantPanelX=wall, note=note)
        else:
            data.update(pan=123, tilt=17 if pid=='1180280724' else 20,
                        note='낮은 방호벽에서 투광형 골조로 전환. 그림자·차량으로 바닥 이음은 판독 보류.')
        data.update(panoId=pid, date='2026-06' if pid in GROUND else '2024-03',
                    view=f"https://map.kakao.com/?panoid={pid}&pan={data['pan']}&tilt={data['tilt']}&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW")
    return result


def rays(pixels, pan, tilt, focal, basis):
    """Perspective rays in (longitudinal, rightward, down) metres up to scale."""
    x,y = (np.asarray(pixels)-[640,360]).T
    p,t = np.deg2rad([pan,tilt])
    fwd = np.array([math.sin(p),math.cos(p)])
    level = focal*math.cos(t)-y*math.sin(t)
    d = np.outer(level,fwd)+np.outer(x,fwd[::-1]*[1,-1])
    return np.column_stack([d @ basis.T, focal*math.sin(t)+y*math.cos(t)])


def joint_fit(poses, basis, focal, grade, width, fall=CROSS, pan_shift=(0,0),
              tilt_shift=(0,0), move=None, pixel=None):
    """Intersect an outer pavement ray with the assumed joint end, then
    recover the other floor point using the road plane of this carriageway.
    The two cameras have independent unknown mounting heights.
    """
    rows = []
    for i,(pid,row) in enumerate(JOINTS.items()):
        origin = poses[i].copy()
        if move is not None and move[0]==i:
            origin += move[1]
        pts = np.array([*row['metal'],row['sign']], dtype=float)
        if pixel is not None and pixel[0]==i:
            pts[pixel[1], pixel[2]] += pixel[3]
        side = row['side']
        vec = rays(pts, row['pan']+pan_shift[i], row['tilt']+tilt_shift[i], focal, basis)
        floor = vec[:2,2] + grade*vec[:2,0] - side*fall*vec[:2,1]
        h = (side*width-origin[1]) * floor[0] / vec[0,1]
        require(h>0 and min(floor)>0, 'Upward road sightline')
        xy = origin + h*vec[:2,:2] / floor[:,None]
        k = (xy[1,0]-xy[0,0])/(xy[1,1]-xy[0,1])
        board = origin + vec[2,:2] * (side*(width+.38)-origin[1]) / vec[2,1]
        rows.append(dict(panoId=pid, cameraSX=origin, jointSX=xy, interceptM=xy[0,0]-k*xy[0,1],
                         skew=k, impliedCameraHeightM=h, signSX=board))
    points = np.vstack([r['jointSX'] for r in rows])
    design = np.column_stack((np.ones(len(points)), points[:,1]))
    coef = np.linalg.lstsq(design,points[:,0],rcond=None)[0]
    return coef, rows, points[:,0]-design@coef


def stress(fit, basis, width, focal):
    """One change per test. Extremes are not confidence limits."""
    results = {}
    for pair in ([-1,0],[1,0],[0,-1],[0,1]):
        results.setdefault('pan1Deg',[]).append(fit(pan_shift=pair))
        results.setdefault('tilt1Deg',[]).append(fit(tilt_shift=pair))
        for i in (0,1):
            results.setdefault('oneCamera40cm',[]).append(fit(move=(i,basis @ pair * .4)))
    for args in itertools.product((0,1),(0,1),(0,1),(-5,5)):
        results.setdefault('onePixelCoordinate5px',[]).append(fit(pixel=args))
    results['bothWidths'] = [fit(width=w) for w in (width-.5,width+.5)]
    results['flat'] = [fit(grade=0,fall=0)]
    results['focal1pct'] = [fit(focal=focal*k) for k in (.99,1.01)]
    def stats(rows):
        s,k = np.array(rows).T
        return {label:[v.min(),v.max()] for label,v in [('axisM',s),('skew',k),
                ('leftStationM',s-k*SLAB),('rightStationM',s+k*SLAB)]}
    return {key:stats(rows) for key,rows in results.items()}


def ground_check(camera, basis, centre, focal, coef, terrain):
    """Compare three core reads, two partially occluded checks and a separate panel."""
    ids = list(GROUND)
    locations = np.array([camera[k]['xy'] for k in ids])
    headings = np.array([GROUND[k][0] for k in ids])
    def solve(index, panel=False):
        pixels = np.array([GROUND[k][4 if panel else 1] for k in ids[:3 if panel else 5]])
        h = headings[:len(pixels)]
        angles = h + np.degrees(np.arctan((pixels-640)/focal))
        p, condition = triangulate(locations[index], angles[index])
        delta = p-locations[:len(h)]
        reconstructed = 640 + focal*np.tan(np.arctan2(*delta.T)-np.radians(h))
        s,x = basis @ (p-centre)
        return dict(panos=[ids[i] for i in index], xy5186=p, stationM=s, rightM=x, condition=condition,
                    stationMinusJointM=s-coef@[1,x],
                    observedMinusPredictedPx=dict(zip(ids,pixels-reconstructed)))
    main = solve([0,1,2])
    fitted = main['xy5186']
    relative = []
    for key,xy in zip(ids,locations):
        _,x,y,*_ = GROUND[key]
        rise = np.linalg.norm(fitted-xy)*(360-y)/math.hypot(x-640,focal)
        relative.append(dict(panoId=key, inferredRiseFromCameraM=rise, modelGridM=ground(xy,terrain)))
    return dict(threeViews=main, pairs=[solve(list(ix)) for ix in itertools.combinations(range(3),2)],
                fiveViews=solve(list(range(5))), occludedPair=solve([3,4]), separatePanel=solve([0,1,2],True),
                verticalCheck=relative,
                note='지상 세 점은 가까운 거더 하단의 모서리 후보로 신축이음과 같은 점이라고 단정하지 않았다. 수목에 가린 두 시점은 별도 비교했다. 가장 먼 투명벽 끝은 교량조서 최대 경간을 넘으므로 제외한다. 카메라 높이와 자세가 미확정이며 세로각에 따른 높이차도 일정하지 않다.')


def geometry(p12, basis, coef, grade, half_frame):
    s,k = coef
    u,r = basis
    a = np.asarray(p12['centre'])
    b = a+u*s
    across = r+k*u
    normal = u-k*r
    crown = p12['crownZ']+s*grade
    def section(c, axis, z):
        def point(x):
            return np.r_[c+x*axis, z-CROSS*max(0,abs(x)-FLAT)]
        return dict(left=point(-SLAB), centre=point(0), right=point(SLAB),
                    frameLeft=point(-half_frame), frameRight=point(half_frame))
    first = section(a,np.asarray(p12['across']),p12['crownZ'])
    last = section(b,across,crown)
    line = np.r_[normal,-normal@b]
    close(np.dot(across,r),1.,'Skew normalisation')
    close(np.dot(across,normal),0.,'Joint normal')
    close([line @ np.r_[p[:2],1] for p in last.values()],0.,'Deck ends')
    outline = np.asarray([first['left'],first['right'],last['right'],last['left']])
    footprint = sh.Polygon(outline[:,:2])
    require(footprint.is_valid, 'Invalid candidate plan')
    close(footprint.area, s*2*SLAB, 'Plan area')
    return dict(label='A2', estimate=True, approved=False, notNavigable=True,
                centre=b, centreXY5186=b+ORIGIN, along=u, across=across, axisM=s, skew=k,
                crownZ=crown, stationM=p12['stationM']+s, left=last['left'][:2], right=last['right'][:2],
                acrossRightUnit=r, faceEquationLocalXYC=line, faceEquation5186XYC=np.r_[normal,-normal@(b+ORIGIN)],
                P12=first, A2=last, deckCornersENU=outline, widthM=SLAB*2, planAreaM2=footprint.area,
                sideLengthsM={v:np.linalg.norm(first[v][:2]-last[v][:2]) for v in ('left','right')},
                description='좌표는 도시 원점 기준 m. P12와 A2는 좌·중·우 포장면 높이의 검토용 꼭짓점이다. 성남 방향 along의 직각 우측을 x로 둔다. 경계의 P12 기준 종거리 s=axisM+skew·x이며 A2 단면의 위치는 centre+x·across다. faceEquation의 세 수는 aE+bN+c=0의 계수이며 음수가 P12 쪽이다. stationM은 r3 내부 기준이다. 신축이음 중심을 시각화하는 후보로 교대 흉벽·받침·기초의 확정 위치는 없다.')


def compare_sources(candidate, side, terrain, pier, archive):
    from terrain import sample
    c = np.asarray(pier['centre'])+ORIGIN
    u,r = candidate['along'],candidate['acrossRightUnit']
    target = sh.Point(candidate['centreXY5186'])
    line = sh.LineString([candidate[k]+ORIGIN for k in ('left','right')])
    axis = next(g for row,g in records(15145144,'TL_SPRD_MANAGE') if row.RDS_MAN_NO==1591)
    cover = next(g for row,g in records(15145195,'TL_SPRD_RW') if row.RW_SN==581)
    source = load(ROOT/'source/terrain.json')
    dsm = np.asarray(source['dsmCM'])/100
    parcels = {row.PNU:(row.JIBUN,g) for row,g in records(15144894,'LP_PA_BBND')
               if row.PNU in ('4129010300102440000','4129010300102440002','4129010300102430003')}
    lots = {nm:g for nm,g in parcels.values()}
    split = lots['244도'].boundary.intersection(lots['244-2도'].boundary)
    require(split.geom_type=='LineString' and cover.covers(line), 'Source roads or cadastral boundary changed')
    def survey(p):
        local = p-ORIGIN
        return dict(xy5186=p, gridM=ground(p,terrain), archivedDsmM=sample(dsm,*local),
                    lots=[name for name,g in lots.items() if g.covers(sh.Point(p))])
    compare = {k:survey(candidate[k]+ORIGIN) for k in ('left','centre','right')}
    points = []
    for x in (-SLAB, 0., SLAB):
        q = sh.LineString([c+x*r,c+x*r+u*80]).intersection(split)
        require(q.geom_type=='Point', 'Expected unique cadastral crossing')
        coord = np.asarray(q.coords[0])
        s = (coord-c)@u
        points.append(dict(rightM=x, xy5186=coord, stationM=s, jointMinusBoundaryM=candidate['axisM']+candidate['skew']*x-s))
    centreline = sh.LineString([c,c+u*80])
    road = next(g for row,g in records(15129912,'RDL_RDAR_AS') if row.FTR_IDN==100556)
    approach = road.intersection(centreline)
    retaining = min((g.distance(target),row.FTR_IDN) for row,g in records(15129912,'RDL_SMRW_LS'))
    controls = sorted((np.linalg.norm(np.asarray(x[1:3])-candidate['centre']),x) for x in source['controls'])
    return dict(parcelPNU={code:name for code,(name,g) in parcels.items()}, edge244To244_2=sh.get_coordinates(split),
                parcelSections=points, parcelSkew=(points[2]['stationM']-points[0]['stationM'])/(2*SLAB),
                sideFitToBoundaryM=split.distance(sh.Point(side['threeViews']['xy5186'])),
                axis1591=dict(P12FromNWm=axis.project(sh.Point(c)), A2FromNWm=axis.project(target),
                              A2offsetM=axis.distance(target), cover581ContainsLine=cover.covers(line)),
                municipalRoad100556=dict(stationsM=(sh.get_coordinates(approach)-c)@u, gapToJointM=road.distance(line)),
                nearestRDL_SMRW_LS=dict(ftrId=retaining[1], distanceFromCentreM=retaining[0]),
                terrain=compare, nearestArchivedControl=dict(distanceM=controls[0][0], record=controls[0][1]),
                modelCrownM=candidate['crownZ']+55,
                crownToGridM=candidate['crownZ']+55-compare['centre']['gridM'],
                dsmSource=source['sources']['cop.tif'], notice=source['notice'],
                comparisonOnly=archive['coordinateCrossCheck']['url'],
                note='갈현동 244도와 244-2도 경계는 가까운 거더 끝에 근접하지만 이음선과 경사 방향이 반대다. 필지선·실폭도로 581 외곽·도로명 구간 1591·구 차도면 100556 모두 교대 측점으로 사용하지 않았다. 시 석축·옹벽 선에서 접점을 특정할 수 없다. 재게시 교량 좌표의 투영거리 차이는 galhyeon-widths.json에서 410.248m로 교장과 다르다. 수치표면모형과 지도 격자는 교면·교대 높이가 아니다.')


def solve():
    files = [R3/'metadata.json', R3/'inspection.json', ROOT/'galhyeon-profile.json',
             ROOT/'galhyeon-east.json', ROOT/'galhyeon-viaduct-sources.json', ROOT/'galhyeon-widths.json',
             ROOT/'source/terrain.json', ROOT/'generated/terrain.json', ROOT/'galhyeon-terrain-review.json']
    profile = load(files[2])
    p12 = profile['piers'][-1]
    require(p12==load(files[0])['fit']['piers'][-1] and p12['label']=='P12', 'P12 does not match r3')
    ground_model = load(files[7])
    archive = load(files[4])
    half = archive['restorationDesign']['drawing']['crossSection']['frameAxisWidthsMm'][0]/1000
    grade = profile['provisionalGrade']
    focal = profile['image']['focalPx']
    width = half-.61
    c = np.asarray(p12['centre'])+ORIGIN
    u = np.asarray(p12['along'])
    basis = np.array([u,u[::-1]*[1,-1]])
    cameras = camera_data(load(files[3]))
    poses = (np.array([cameras[pid]['xy'] for pid in JOINTS])-c) @ basis.T
    def fit(**parameters):
        opts = dict(focal=focal,grade=grade,width=width)
        opts.update(parameters)
        return joint_fit(poses,basis,**opts)[0]
    coef, rows, residuals = joint_fit(poses,basis,focal,grade,width)
    candidate = geometry(p12,basis,coef,grade,half)
    for row in rows:
        s,x = row['signSX']
        row['boardMinusLineM'] = s-coef@[1,x]
    side = ground_check(cameras,basis,c,focal,coef,ground_model)
    gis = compare_sources(candidate,side,ground_model,p12,archive)
    entry = archive['bridgeRegister']
    register = entry['commonRecord']
    inspection = load(files[1])
    require(not inspection['approved'] and inspection['metadataSHA256']==digest(files[0]), 'Reference state')
    current = inspection['summary']['totalChordM']
    require(register['facilityNo']=='715366' and register['maxSpanM']>coef[0]>0, 'Unexpected bridge')
    require(gis['parcelSkew'] < 0 < coef[1] and max(abs(residuals)) < .5, 'Check projected lines')
    require(side['separatePanel']['stationM']>register['maxSpanM'], 'Check panel')
    inputs = {str(p.relative_to(ROOT.parents[1])):digest(p) for p in files}
    original = load(files[8])['municipalLayers']
    municipal = {}
    for code,day in DAYS.items():
        sha = digest(ROOT/'source'/f'{code}.zip')
        require(original[str(code)]['sha256']==sha,'Map source changed')
        municipal[str(code)] = dict(sha256=sha, date=day, url=original[str(code)]['url'])
    return clean(dict(asOf='2026-12-16', estimate=True, applied=False, approved=False,
                      verifiedElevation=False, verifiedBackwall=False, origin=ORIGIN, crs='EPSG:5186', datumM=55,
                      scope='갈현고가교 P12에서 성남 쪽 A2 신축이음까지 독립 검토. 원본 도시와 높이·보행·도로 변경 없음.',
                      candidate=candidate, inputs=inputs, municipal=municipal,
                      confidence=dict(marker='2024년 3월 양쪽 A2 표찰과 신축이음 확인',
                                      station='사진으로 추정. 평면의 회전각과 이음 바깥쪽 끝 가정에 따라 변동',
                                      height='모형 경사 연장. 2026년 지형 및 교대 접속고 미확인',
                                      limits='조서·지적도와 일치하는 준공 교대 좌표를 확보하지 못했다. 도시 이관과 보행 연결은 보류한다.'),
                      register=dict(portal=entry['portal'], source=entry['records'][-1], facility=register,
                                    P2toP12M=current, remainingToNorthWestM=register['lengthM']-current-coef[0],
                                    note='흉벽 사이 교장과 수평 중심 거리의 차이는 북서쪽 잔여 구간 규모 점검용이다. P1의 위치·경간 배열·설계 측점 역산에 사용하지 않는다.'),
                      design=archive['restorationDesign']['drawing'], cameraSource='카카오 로드뷰 공식 링크로 회신한 URL의 urlX·urlY를 2.5로 나누고 EPSG:5181에서 5186으로 환산했다. 좌표로 다시 질의한 결과도 같은 촬영점이다. 촬영월과 표지·이음은 주 작업자가 실화면에서 확인했다.',
                      cameras=cameras, image=dict(size=[1280,720],zoom=0,focalPx=focal,tiltPositiveDown=True),
                      deckFit=dict(grade=grade,crossFall=CROSS,jointOuterM=width,signPlaneM=width+.38,
                                   views=rows, residualsM=residuals,
                                   sensitivity=stress(fit,basis,width,focal)),
                      groundFit=side, comparison=gis,
                      method=[
                          'P12의 기존 중심과 진행 방향을 고정한다. 직선 접선 거리 s와 우측 직교거리 x를 미터로 쓴다. sx 또는 SX의 순서는 [s,x]다. 표찰 두 개와 양쪽 신축이음은 2024년 3월 복구 전 기록이다. 이후 골조 변경과 달리 교대 위치가 유지됐다는 가정은 미검증이다.',
                          '렌즈 중심 [640,360]과 기존 판독 초점거리, 실제 화면의 상하 회전을 적용한다. 두 차도의 각 첫 금속 점을 r3의 바깥 이음 끝으로 가정한다. 추정 종단 및 횡단 경사 평면과 시선의 교점에서 카메라별 높이를 구하고 두 번째 금속 점을 같은 면에 내려 네 점의 종거리 오차 제곱합을 최소화했다.',
                          '표찰 중심은 기존 방호벽 안쪽 추정 면과의 교점으로 별도 비교했다. 신축이음 끝을 화면에서 확정할 수 없어 양쪽 가정 폭을 ±0.5m 바꾸고 도로 경사 제거, 초점거리 ±1%, 한 카메라씩 방위 및 기울기 ±1°, 위치 동서남북 ±0.4m, 픽셀 좌표 하나씩 ±5px을 각각 시험했다. 이 범위는 신뢰구간이 아니다.',
                          '좌우는 성남 방향 기준이다. 2026년 6월 과천대로6길에서 횡단보도·울타리 뒤 교각과 P12 뒤의 계단식 회색 옹벽·흙사면을 확인했다. 지상 영상과 A2 표찰은 서로 다른 시기와 대상이다. 지상 시점의 높이·투명벽 끝을 이음선 측점에 대입하지 않는다.',
                          'r3 상판 경사만 연장한 crownZ와 측면 꼭짓점은 사본용이다. 격자와 교량 조서 교고의 불일치를 보정하지 않았다. 동남 교대 흉벽선과 이음의 실제 거리, 사면과 접속 높이 및 기초는 준공 일반도·종단면·측점 확인까지 보류한다.',
                      ]))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--check',action='store_true')
    mode.add_argument('--write',action='store_true')
    args = parser.parse_args()
    result = solve()
    if args.write:
        REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8')
    elif args.check:
        require(result==load(REPORT),'Abutment evidence differs')
        print('Reproduced A2 candidate in memory. No common map edits.')
    else:
        print(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False))
