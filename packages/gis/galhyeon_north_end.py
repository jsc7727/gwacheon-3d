"""Independent A1 observation study. Run .venv/bin/python -B galhyeon_north_end.py --check.

Replays archived Kakao redirects and operator readings locally. --write only
regenerates the review JSON. No urban map, asset or earlier study is edited.
"""
import argparse
import hashlib
import itertools
import json
import math

import numpy as np
import shapely as sh
from pyproj import Transformer

from galhyeon_abutment import clean, rays
from galhyeon_profile import ground
from galhyeon_west import triangulate
from road_audit import records
from test_galhyeon_span import ROOT, ORIGIN, close, digest, load, require

REPORT = ROOT/'galhyeon-north-end-review.json'
R3 = ROOT.parents[1]/'apps/blender/review-queue/infrastructure/galhyeon-line/r3'
# 2026-12-16 /link/roadview redirect records, in source units. The
# repeat after 5181 -> 5186 -> WGS84 gave the identical Location string.
# Each tuple is (requested lat/lon, default pan, urlX, urlY, repeated lat/lon).
LOOKUPS = {
    '1180281042': ('37.41132987,126.97832012', 303.7, 495188, 1086672, '37.41138047,126.97825818'),
    '1180281056': ('37.41150655,126.97799265', 303.7, 495147, 1086699, '37.41147774,126.97807290'),
    '1180281070': ('37.41157723,126.97786167', 305.2, 495105, 1086727, '37.41157862,126.97788311'),
    '1180281083': ('37.41170848,126.97761840', 306.8, 495064, 1086757, '37.41168671,126.97769782'),
    '1180281096': ('37.41180742,126.97743964', 307.8, 495025, 1086787, '37.41179480,126.97752158'),
    '1180281845': ('37.41166592,126.97729975', 123.9, 494961, 1086756, '37.41168302,126.97723244'),
    '1180281859': ('37.41155921,126.97749183', 123.6, 495001, 1086729, '37.41158574,126.97741320'),
    '1180281872': ('37.41148349,126.97763217', 123.4, 495043, 1086701, '37.41148486,126.97760300'),
    '1180281884': ('37.41142796,126.97773509', 123.4, 495085, 1086674, '37.41138759,126.97779280'),
    '1180281898': ('37.41125633,126.97805321', 123.1, 495127, 1086647, '37.41129031,126.97798259'),
    '1180281911': ('37.41118060,126.97819355', 123.3, 495170, 1086619, '37.41118944,126.97817691'),
    '1180281925': ('37.41114533,126.97841932', 123.6, 495211, 1086592, '37.41109216,126.97836218'),
    '1208328185': ('37.41103343,126.97807378', 33.1, 495142, 1086588, '37.41107769,126.97805043'),
    '1208328186': ('37.41113140,126.97813041', 29.1, 495157, 1086608, '37.41114978,126.97811818'),
    '1211803848': ('37.41170856,126.97863030', 306.8, 495234, 1086748, '37.41165442,126.97846594'),
}


def axis_station(axis, point):
    station = axis.project(sh.Point(point))
    centre = np.array(axis.interpolate(station).coords[0])
    delta = np.subtract(axis.interpolate(station+.01).coords[0], axis.interpolate(station-.01).coords[0])
    u = delta/np.linalg.norm(delta)
    return station, centre, np.array([u,u[::-1]*[1,-1]])


def cameras(axis, cover):
    project = Transformer.from_crs(5181,5186,always_xy=True)
    wgs = Transformer.from_crs(5186,4326,always_xy=True)
    result = {}
    for pid,(requested,pan,x,y,repeated) in LOOKUPS.items():
        pos = np.array(project.transform(.4*x,.4*y))
        latlon = ','.join(f'{a:.8f}' for a in reversed(wgs.transform(*pos)))
        require(latlon==repeated, 'Unexpected camera reprojection')
        url = (f'https://map.kakao.com/?panoid={pid}&pan={pan}&zoom=0&map_type=TYPE_MAP'
               f'&map_attribute=ROADVIEW&urlX={x}.0&urlY={y}.0')
        station,c,b = axis_station(axis,pos)
        deck = pid.startswith('118')
        if deck:
            require(cover.covers(sh.Point(pos)), 'Off road candidate')
        result[pid] = dict(panoId=pid, date=None, screenChecked=False, cameraXY5186=pos,
                           axis1591M=station, rightM=b[1]@(pos-c), onDeckCandidate=deck,
                           queryURL='https://map.kakao.com/link/roadview/'+requested,
                           redirectURL=url, repeatURL='https://map.kakao.com/link/roadview/'+repeated,
                           repeatSHA256=hashlib.sha256(url.encode()).hexdigest())
    return result


def centre_track(cameras, axis, p2):
    """Use primary road geometry and tracks only. No P1 or A2 coordinates here."""
    ref,c,basis = axis_station(axis,p2)
    rows = {side:[] for side in (-1,1)}
    for pid,data in cameras.items():
        if not data['onDeckCandidate']:
            continue
        s,x = basis @ (data['cameraXY5186']-c)
        if -90 < s < 0:
            rows[int(np.sign(x))].append((s,x,pid))
    coeff = []
    tests = []
    for side,v in rows.items():
        require(len(v)>=3, 'Need multiple viewpoints on both sides')
        sx = np.array([p[:2] for p in v])
        A = np.column_stack([np.ones(len(sx)),sx[:,0]])
        coef = np.linalg.lstsq(A,sx[:,1],rcond=None)[0]
        tests.append(dict(side=side, ids=[p[2] for p in v], fitXM=coef, residualM=sx[:,1]-A@coef))
        coeff.append(coef)
    intercept, slope = np.mean(coeff,axis=0)
    point = c+intercept*basis[1]
    u = basis[0]+slope*basis[1]
    u /= np.linalg.norm(u)
    tangent = np.array([u,u[::-1]*[1,-1]])
    return point,tangent,dict(P2footOn1591M=ref, P2footOn1591=c, axis1591=basis,
                             P2rightM=basis[1]@(p2-c), regression=tests, midpointAtP2=point,
                             middleSlope=slope, headingDeg=math.degrees(math.atan2(*u))%360,
                             note='P2의 1591 직교점에서 북서쪽 90m 안의 양 차도 촬영 궤적을 각각 x=b+k·s로 적합하고 중간선을 계산했다. 촬영차의 주행 차선과 중앙축까지 거리가 같다는 보장은 없다.')


# Operator reads at zoom 0. Repeated pans at one camera are checks only.
DECK = {
    '1180281070': [
        dict(pan=90,tilt=30,sign=[464,256],metal=[[453,312],[610,346],[1070,459]],
             note='흰 바탕 A1과 금속 이음. 벽체 아래와 만나는 첫 점은 추정.'),
        dict(pan=124,tilt=17,sign=[63,497],metal=[[360,568],[1110,442]],
             note='방호벽 끝은 미니맵에 가림. 화면 왼끝 표찰과 일부 이음만 재대조.')],
    '1180281884': [
        dict(pan=151,tilt=37,sign=[896,282],metal=[[913,361],[848,407],[757,482]],
             note='흰 바탕 A1과 금속 이음. 우측 끝과 가운데 두 점.'),
        dict(pan=124,tilt=20,sign=[1253,495],note='이음 하단 가림.'),
        dict(pan=167,tilt=38,sign=[778,253],note='방호벽 가림.')],
    '1180281056': [dict(pan=304,tilt=16,note='북서쪽 방음터널 입구.')],
    '1180281898': [dict(pan=304,tilt=14,note='북서쪽 방음터널 입구.')],
    '1180281872': [dict(pan=124,tilt=14,note='47 과천·의왕 500m 표지.')],
    '1180281083': [dict(pan=124,tilt=12,note='터널 안.')],
}
LOWER = {
    '1208328186': dict(pan=3,tilt=0,left=[681,300],right=[585,300],note='컨테이너 뒤 가까운 밝은 기둥과 먼 어두운 기둥.'),
    '1208328185': dict(pan=17,tilt=0,left=[643,None],right=[612,293],note='가까운 백색 기둥과 그 뒤 가림. 뒤쪽 x는 ±4px, y는 지정되지 않아 사용하지 않음.'),
    '1211803848': dict(pan=215,tilt=0,left=[684,312],right=[652,336],note='수풀 뒤 먼 기둥과 가까운 기둥.'),
}


def annotate(obs):
    for pid,v in obs.items():
        if pid in LOWER:
            views = [LOWER[pid]]
            date = '2026-06' if pid=='1211803848' else '2026-04'
        elif pid in DECK:
            views = DECK[pid]
            date = '2024-03'
        else:
            continue
        v.update(date=date, screenChecked=True, views=[
            dict(item, url=f"https://map.kakao.com/?panoid={pid}&pan={item['pan']}&tilt={item['tilt']}&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW")
            for item in views])


def fit_joint(obs, origin, basis, focal, grade, width, fall=.02, changed=None):
    """Each lane contributes its own three observations. No station prior."""
    groups = []
    coords = []
    for side,pid in [(-1,'1180281070'),(1,'1180281884')]:
        pos = basis @ (obs[pid]['cameraXY5186']-origin)
        delta = changed if changed and changed.get('side')==side else {}
        pos = pos+basis @ delta.get('move',[0.,0.])
        result = dict(panoId=pid, side=side, sx=pos, comparisons=[])
        for i,view in enumerate(DECK[pid]):
            marks = np.array([*view.get('metal',[]),view['sign']],dtype=float)
            if i==0 and 'pixel' in delta:
                j,a,d = delta['pixel']
                marks[j,a] += d
            ray = rays(marks,view['pan']+delta.get('pan',0),view['tilt']+delta.get('tilt',0),focal,basis)
            slope = ray[:,2]+grade*ray[:,0]-fall*side*ray[:,1]
            if i==0:
                h = (side*width-pos[1])*slope[0]/ray[0,1]
                require(h>0 and min(slope[:-1])>0,'Upward pavement ray')
                result['impliedCameraHeightM'] = h
            metal = pos+h*ray[:-1,:2]/slope[:-1,None]
            t = (side*(width+.38)-pos[1])/ray[-1,1]
            entry = dict(pan=view['pan'],tilt=view['tilt'],metalSX=metal,
                         signSX=pos+t*ray[-1,:2],signHeightRelativeToAssumedPlaneM=h-t*slope[-1])
            if not i:
                coords.extend(metal)
                result['primary'] = entry
            else:
                result['comparisons'].append(entry)
        groups.append(result)
    raw = np.vstack(coords)
    design = np.column_stack([np.ones(len(raw)),raw[:,1]])
    ab = np.linalg.lstsq(design,raw[:,0],rcond=None)[0]
    for v in groups:
        for row in [v['primary'],*v['comparisons']]:
            s,x = row['signSX']
            row['signMinusJointM'] = s-ab@[1,x]
            row['metalMinusJointM'] = [s-ab@[1,x] for s,x in row['metalSX']]
    return origin+basis[0]*ab[0], ab, groups


def stress(obs, origin, basis, focal, grade, width, track, p2, p2basis):
    def run(o=origin,b=basis,f=focal,g=grade,w=width,fall=.02,**kwargs):
        return fit_joint(obs,o,b,f,g,w,fall,kwargs)[:2]
    xy,coef = run()
    cases = dict(widthHalfMetre=[run(w=width+d) for d in (-.5,.5)], flat=[run(g=0,fall=0)],
                 focal1pct=[run(f=focal*k) for k in (.99,1.01)],
                 roadAxisOnly=[run(o=track['P2footOn1591'],b=track['axis1591'])],
                 existingP2Tangent=[run(o=p2,b=p2basis)])
    for side in (-1,1):
        for change in (-1,1):
            for k in ('pan','tilt'):
                cases.setdefault(k+'1deg',[]).append(run(side=side,**{k:change}))
            for v in ([.4*change,0],[0,.4*change]):
                cases.setdefault('oneCamera40cm',[]).append(run(side=side,move=v))
            for j,a in itertools.product(range(3),range(2)):
                cases.setdefault('onePixelCoordinate5px',[]).append(run(side=side,pixel=(j,a,5*change)))
    out = {}
    for name,rows in cases.items():
        shifts = np.array([p-xy for p,a in rows])
        spans = np.array([np.linalg.norm(p-p2) for p,a in rows])
        out[name] = dict(maxCentreChangeM=np.linalg.norm(shifts,axis=1).max(),
                         straightToP2M=[spans.min(),spans.max()],trials=len(rows))
    return out


def pair_study(west, obs, focal):
    from galhyeon_west import sensitivity, residual
    old = west['piers'][0]
    require(old['label']=='P1' and old['rightXY'] is None,'Expected former P1-R hold')
    locations = {v['panoId']:v['xy'] for v in west['cameras']}
    stats = {}
    for side in ('left','right'):
        past = old[side]['cameras']
        ids = [v['panoId'] for v in past]+list(LOWER)
        xy = np.asarray([locations[k] if k in locations else obs[k]['cameraXY5186'] for k in ids])
        angles = np.array([v['bearingDeg'] for v in past]+[
            v['pan']+math.degrees(math.atan((v[side][0]-640)/focal)) for v in LOWER.values()])
        require(len(set(ids))==len(ids),'Repeated camera centre')
        point,condition = triangulate(xy,angles)
        err = residual(point,xy,angles)
        changes = sensitivity(xy,angles,point)
        sep = max(abs((i-j+90)%180-90) for i,j in itertools.combinations(angles,2))
        rows = [dict(panoId=k,bearingDeg=angle,cameraXY5186=loc,residualDeg=e,change=change)
                for k,angle,loc,e,change in zip(ids,angles,xy,err,changes)]
        adopted = point if side=='right' else np.asarray(old['leftXY'])
        stats[side] = dict(oldStatus=old[side]['status'],oldRayXY=old[side]['raySolutionXY'],
                           oldOneDegreeM=old[side]['oneDegreeSensitivityM'],oldCrossingDeg=old[side]['largestAcuteCrossingDeg'],
                           fittedXY=point,adoptedXY=adopted,fitToAdoptedM=np.linalg.norm(point-adopted),
                           differenceFromOldRayM=np.linalg.norm(point-old[side]['raySolutionXY']),
                           conditionNumber=condition,maximumErrorDeg=max(abs(err)),largestAcuteCrossingDeg=sep,
                           oneDegreeSensitivityM=max(v['turnOneDegMaxM'] for v in changes),
                           maximumOmissionShiftM=max(v['leaveOneOutM'] for v in changes),cameras=rows)
        require(max(abs(err))<3 and sep>20 and stats[side]['maximumOmissionShiftM']<1,'Unstable shaft fit')
    return stats


def geometry(a1, skew, basis, pair, profile, terrain):
    from galhyeon_profile import low_ground
    p2 = profile['piers'][0]
    left,right = (pair[s]['adoptedXY'] for s in ('left','right'))
    p1 = (left+right)*.5
    end = ORIGIN+p2['centre']
    u = (end-a1)/np.linalg.norm(end-a1)
    across = (right-left)/((right-left)@(u[::-1]*[1,-1]))
    first,second = np.linalg.norm(p1-a1),np.linalg.norm(end-p1)
    require(0 < first < 65 and 0 < second < 65,'Span range')
    def node(label,centre,along,across,span,behind):
        xyz = centre-ORIGIN
        k = along@across
        normal = along-k*along[::-1]*[1,-1]
        face = np.r_[normal,-normal@xyz]
        close(np.dot(across,along[::-1]*[1,-1]),1.,'Cross-axis scale')
        close(face[:2]@across,0.,'Boundary alignment')
        crown = p2['crownZ']-profile['provisionalGrade']*behind
        def tip(x):
            return np.r_[xyz+x*across,crown-.02*max(0,abs(x)-.95)]
        return dict(label=label,centre=xyz,centreXY5186=centre,along=along,across=across,axisM=span,
                    skew=k,stationM=p2['stationM']-behind,crownZ=crown,estimate=True,approved=False,notNavigable=True,
                    faceEquationLocalXYC=face,faceEquation5186XYC=np.r_[normal,-normal@centre],
                    left=tip(-15.85)[:2],right=tip(15.85)[:2],
                    deckENU=dict(left=tip(-15.85),centre=tip(0),right=tip(15.85),frameLeft=tip(-15.69),frameRight=tip(15.69)))
    start = node('A1',a1,basis[0],basis[1]+skew*basis[0],first,first+second)
    pier = node('P1',p1,u,across,second,second)
    shafts = np.array([p1+across*x for x in (-7.85,7.85)])
    low = low_ground(terrain)
    grid = [ground(xy,terrain)-55 for xy in shafts]
    floors = [min(low(xy-ORIGIN),z)-.25 for xy,z in zip(shafts,grid)]
    pier.update(groundZs=grid,footingZs=floors,shaftCentresXY5186=shafts,
                pierAveragingM=np.linalg.norm(shafts[0]-left),rawNormalSeparationM=(right-left)@(u[::-1]*[1,-1]),
                fieldLabelVerified=False)
    start['toP2M'] = first+second
    start['straightToP2M'] = np.linalg.norm(a1-end)
    return start,pier


def compare(axis,cover,start,pier,terrain):
    ends = [start[k]+ORIGIN for k in ('left','right')]
    line = sh.LineString(ends)
    require(cover.covers(line),'Road polygon comparison')
    targets = dict(A1=start['centreXY5186'],A1left=ends[0],A1right=ends[1],
                   P1L=pier['shaftCentresXY5186'][0],P1R=pier['shaftCentresXY5186'][1])
    parcels = [(r.PNU,r.JIBUN,g) for r,g in records(15144894,'LP_PA_BBND') if g.distance(line)<90]
    road = next(g for r,g in records(15145195,'TL_SPRD_RW') if r.RW_SN==568)
    old = next(g for r,g in records(15129912,'RDL_RDAR_AS') if r.FTR_IDN==100544)
    walls = [(r.FTR_IDN,g) for r,g in records(15129912,'RDL_SMRW_LS')]
    wallID,wall = min(walls,key=lambda item:item[1].distance(line))
    out = {}
    for label,coord in targets.items():
        point = sh.Point(coord)
        s,c,t = axis_station(axis,coord)
        out[label] = dict(axis1591M=s, axisRightM=(coord-c)@t[1], gridM=ground(coord,terrain),
                          road568DistanceM=road.distance(point), carriageway100544M=old.distance(point),
                          inCover581=cover.covers(point),
                          cadastral=[dict(pnu=k, lot=name, boundaryM=g.boundary.distance(point))
                                     for k,name,g in parcels if g.covers(point)])
    footprint = [sh.Point(x).buffer(1.024,quad_segs=64) for x in pier['shaftCentresXY5186']]
    for label,base in zip(('P1L','P1R'),footprint):
        out[label].update(baseGapTo568M=base.distance(road),baseGapTo100544M=base.distance(old),
                          roadOverlapM2=base.intersection(old.union(road)).area)
    return dict(points=out,nearestWall=dict(layer='RDL_SMRW_LS',ftrId=wallID,distanceFromFaceM=wall.distance(line)),
                centreCrownMinusGridM=start['crownZ']+55-out['A1']['gridM'],
                note='실폭도로 581과 1591 중심선은 고가 위치 대조, 삼현로 568과 시 차도면 100544는 지상 간섭 대조용이다. P1은 반경 1.024m 기단 근사다. 569-1도 필지와 시 옹벽 선을 교대 위치로 채택하지 않았다.')


def solve():
    profile_file = ROOT/'galhyeon-profile.json'
    west_file = ROOT/'galhyeon-west.json'
    terrain_file = ROOT/'generated/terrain.json'
    reg_file = ROOT/'galhyeon-viaduct-sources.json'
    field_file = ROOT/'galhyeon-field-review.json'
    files = [profile_file,west_file,terrain_file,reg_file,field_file,R3/'metadata.json',
             R3/'inspection.json',ROOT/'galhyeon_abutment.py',ROOT/'galhyeon-terrain-review.json']
    sources = {str(f.relative_to(ROOT.parents[1])):digest(f) for f in files}
    profile,west,terrain,archive,field = map(load,files[:5])
    for f in [west_file,terrain_file,reg_file]:
        require(digest(f)==profile['sourceSHA256'][str(f.relative_to(ROOT))],'r3 input changed')
    p2 = profile['piers'][0]
    require(p2['label']=='P2' and p2==load(files[5])['fit']['piers'][0],'Reference P2 changed')
    require(load(files[6])['metadataSHA256']==digest(files[5]),'Reference metadata changed')
    evidence = load(files[-1])['municipalLayers']
    dates = {15144894:'2026-07-27',15145144:'2026-08-06',15145195:'2026-08-06',15129912:'2026-01-14'}
    local = {}
    for code,day in dates.items():
        record = evidence[str(code)]
        require(digest(ROOT/'source'/f'{code}.zip')==record['sha256'],'GIS source changed')
        local[str(code)] = dict(date=day,sha256=record['sha256'],url=record['url'])
    axis = next(g for r,g in records(15145144,'TL_SPRD_MANAGE') if r.RDS_MAN_NO==1591)
    cover = next(g for r,g in records(15145195,'TL_SPRD_RW') if r.RW_SN==581)
    obs = cameras(axis,cover)
    annotate(obs)
    pos = ORIGIN+p2['centre']
    optical = profile['image']['focalPx']
    grade = profile['provisionalGrade']
    width = archive['restorationDesign']['drawing']['crossSection']['frameAxisWidthsMm'][0]/1000-.61
    origin,basis,track = centre_track(obs,axis,pos)
    a1,coef,rows = fit_joint(obs,origin,basis,optical,grade,width)
    p2axis = np.asarray(p2['along'])
    alternative = stress(obs,origin,basis,optical,grade,width,track,pos,np.array([p2axis,p2axis[::-1]*[1,-1]]))
    pair = pair_study(west,obs,optical)
    start,pier = geometry(a1,coef[1],basis,pair,profile,terrain)
    street = compare(axis,cover,start,pier,terrain)
    require(all(abs(x)<.5 for row in rows for x in row['primary']['metalMinusJointM']),'Joint residual')
    require(abs(pier['pierAveragingM'])<.1,'Excessive shaft correction')
    require(0<start['axisM']<65 and min(pier['groundZs'])>max(pier['footingZs']),'Contact')
    return clean(dict(asOf='2026-12-16',estimate=True,approved=False,applied=False,
                      crs='EPSG:5186',origin=ORIGIN,datumM=55,verifiedElevation=False,verifiedBackwall=False,
                      scope='갈현고가교 북서쪽 A1 신축이음과 그 다음 기둥 쌍의 위치를 독립적으로 비교했다. 촬영자 판독·모형 반복계산 자료이며 현장 측량, 지형 변경, 보행 연결을 포함하지 않는다.',
                      candidate=start,pierCandidate=pier,inputs=sources,municipal=local,
                      register=archive['bridgeRegister']['commonRecord'],registerSource=archive['bridgeRegister']['records'][-1],
                      design=archive['restorationDesign']['drawing'],postRestorationPhoto=field['fieldEvidence'][0],
                      cameras=obs, cameraHistory='카카오 /link/roadview 좌표로 받은 Location의 urlX·urlY를 2.5로 나누고 EPSG:5181에서 5186으로 투영했다. 4326 좌표로 다시 조회한 응답과 일치했다. 화면을 직접 판독한 시점만 촬영월을 붙였다. URL 재현 자료에 사진은 포함하지 않았다.',
                      archiveReads='galhyeon-west.json의 piers[0] 및 cameras에 기록된 기존 방위선 판독을 함께 사용했다.',
                      image=dict(size=[1280,720],zoom=0,focalPx=optical,tiltPositiveDown=True),
                      deckFit=dict(track=track,localTangent=basis,stationAndSkew=coef,jointOuterM=width,
                                   longitudinalGrade=grade,fall=.02,views=rows,sensitivity=alternative),
                      pierFit=pair,comparison=street,
                      method=[
                          '도시 좌표 m, 성남 방향이 along이며 직교 우측이 +x다. stationM은 r3 P2에서 새로 구한 각 구간 평면거리를 차감한 내부 값이다. axisM은 해당 위치에서 다음 위치까지의 평면거리다. 단면 위치는 centre+x·across이고 faceEquation의 [a,b,c]는 aE+bN+c=0이며 P2 방향이 양수다.',
                          'A1은 1591 도로 자료와 양쪽 차도 촬영 궤적에서 위치·방향을 정했다. 2024년 3월 카카오에서 A1 표찰 양쪽을 확인했다. 복구 뒤인 2025년 5월 과천시 사진도 A1 표찰과 이음의 상대 위치를 뒷받침한다. P1의 보류 좌표와 교장, 동남측 교대 및 임의 경간 간격은 계산에 넣지 않았다.',
                          'SX는 촬영 궤적 중간선의 P2 기준점에서 성남 쪽 종거리와 직교 우측 거리다. 이음 외단으로 추정한 두 점을 r3 모형 단면 x=±15.08m에 놓고 각 영상의 카메라 높이를 독립적으로 계산했다. 이 높이와 추정 경사로 두 차도 세 점씩 역투영해 종거리 잔차의 제곱합을 최소화했다.',
                          '표찰은 방호벽 안쪽 x=±15.46m의 가정에 따라 재대조했다. 동일 촬영점의 회전 구도는 추가 독립점으로 세지 않았다. 1180281070의 124° 구도는 화면 가장자리와 미니맵 가림으로 오차가 커서 비교에만 사용했다. 위치·방향·화각·픽셀·폭·접선 변화별 민감도는 신뢰구간이 아니다.',
                          'P1-R의 이전 2개 방위선에 삼현로의 서로 다른 지상 촬영점 3곳을 더해 수직거리 최소제곱 해를 구했다. P1-L은 이전 좌표를 유지하고 추가 관측은 비교에만 썼다. 성남 쪽 첫 기둥 쌍의 순서와 각 영상의 가까운 쪽 및 먼 쪽으로 식별했다. P1 표찰은 판독되지 않아 번호는 추정이다.',
                          'P1 축은 A1과 P2를 잇는 방향을 쓰며 좌우 사진 해의 중점과 단면 방향을 유지한다. 기둥은 r3처럼 ±7.85m에 둔다. 각 기단의 반경 1.03m에서 지도 지면 삼각형 최저점과 기존 격자 중 낮은 쪽 아래 0.25m까지 연장했다. 두 경간의 길이는 각각 계산했다.',
                      ],
                      limits=[
                          '차도 촬영 궤적 중간선, 이음 외단 및 횡단 기울기가 실제와 다를 수 있다. 표찰은 이음 근처의 명칭 근거이며 흉벽 측점의 증거는 아니다. 영상에 가려진 부분과 2024년 이후 구조 변경 여부는 확인이 필요하다.',
                          '수직값은 r3의 임시 종단 경사를 유지했으며 실제 높이와 교대·옹벽 단면은 미확인이다. 기존 조서 교고와 추정값 차이가 남는다. P1 기둥에는 직접 읽지 못한 번호를 부여하지 않는다.',
                      ]))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--write',action='store_true')
    mode.add_argument('--check',action='store_true')
    args = parser.parse_args()
    result = solve()
    if args.write:
        REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8')
    elif args.check:
        require(result==load(REPORT),'North-end observations changed')
        print('Reproduced A1 and P1 candidates without editing the existing city.')
    else:
        print(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False))
