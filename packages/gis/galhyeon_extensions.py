"""Detached overview extension profiles using two camera tracks and the city TIN.

packages/gis/.venv/bin/python -B packages/gis/galhyeon_extensions.py [--check]
No Blender, FBX, shared asset or navigation data is written.
"""
import argparse
import json
from pathlib import Path
from hashlib import sha256
from types import SimpleNamespace

import numpy as np
import shapely as sh
from pyproj import Transformer
from shapely.affinity import translate

from contact_audit import Surface
from galhyeon_grade import crown_z
from road_audit import ROOT, ASSETS, SRC, ORIGIN, digest, load, records, scene
from walk import polygon

OUT=ROOT/'galhyeon-extensions.json'
BASE=ROOT.parents[1]/'apps/blender/review-queue/infrastructure/galhyeon-approach/r1/geometry.json'
REVIEW=ROOT/'galhyeon-approach-review.json'
# Public /link/roadview query and repeat at the returned camera's ENU position.
# end, side, query lat/lon, repeat lat/lon, id, heading, urlX, urlY.
EXTRA=[
    ('A1', 'left', '37.41355188,126.97536072', '37.41354955,126.97536127', '1180281288', 320.2, 494547, 1087274),
    ('A1', 'left', '37.41366330,126.97521297', '37.41369008,126.97521212', '1180281301', 320.0, 494514, 1087313),
    ('A1', 'left', '37.41377472,126.97506522', '37.41382340,126.97506748', '1180281313', 317.9, 494482, 1087350),
    ('A1', 'left', '37.41388614,126.97491747', '37.41395312,126.97490930', '1180281327', 315.3, 494447, 1087386),
    ('A1', 'left', '37.41399756,126.97476972', '37.41407562,126.97474659', '1180281341', 312.1, 494411, 1087420),
    ('A1', 'left', '37.41410898,126.97462197', '37.41419812,126.97457485', '1180281353', 311.1, 494373, 1087454),
    ('A1', 'left', '37.41433181,126.97432646', '37.41431342,126.97440311', '1180281366', 311.3, 494335, 1087486),
    ('A1', 'left', '37.41438752,126.97425259', '37.41443231,126.97423137', '1180281380', 310.9, 494297, 1087519),
    ('A1', 'right', '37.41313285,126.97486406', '37.41308454,126.97493218', '1178003342', 131.4, 494452, 1087145),
    ('A1', 'right', '37.41324427,126.97471631', '37.41320344,126.97476044', '1178003341', 131.3, 494414, 1087178),
    ('A1', 'right', '37.41335569,126.97456856', '37.41332233,126.97459322', '1178003340', 131.1, 494377, 1087211),
    ('A1', 'right', '37.41346711,126.97442081', '37.41343763,126.97442148', '1178003339', 130.8, 494339, 1087243),
    ('A1', 'right', '37.41357852,126.97427306', '37.41355652,126.97424523', '1178003338', 130.3, 494300, 1087276),
    ('A1', 'right', '37.41368994,126.97412531', '37.41367182,126.97407349', '1178003337', 130.0, 494262, 1087308),
    ('A1', 'right', '37.41380136,126.97397756', '37.41378711,126.97389723', '1178003336', 129.4, 494223, 1087340),
    ('A1', 'right', '37.41391278,126.97382981', '37.41389880,126.97372549', '1178003335', 128.7, 494185, 1087371),
    ('A2', 'left', '37.40736196,126.98598945', '37.40734867,126.98599869', '1180280485', 303.4, 496901, 1085553),
    ('A2', 'left', '37.40727489,126.98616097', '37.40725138,126.98618847', '1180280471', 303.4, 496943, 1085526),
    ('A2', 'left', '37.40718769,126.98633261', '37.40715410,126.98637824', '1180280458', 303.3, 496985, 1085499),
    ('A2', 'left', '37.40710042,126.98650398', '37.40704600,126.98658609', '1180270111', 303.4, 497031, 1085469),
    ('A2', 'right', '37.40719473,126.98585604', '37.40716125,126.98591288', '1180282435', 123.3, 496882, 1085501),
    ('A2', 'right', '37.40710765,126.98602756', '37.40713603,126.98598970', '1211732230', 233.4, 496899, 1085494),
    ('A2', 'right', '37.40702061,126.98619890', '37.40703875,126.98623369', '1211732786', 53.8, 496953, 1085467),
    ('A2', 'right', '37.40693334,126.98637026', '37.40693064,126.98636021', '1180270124', 123.7, 496981, 1085437),
]


def more_views():
    transform=Transformer.from_crs(5181,5186,always_xy=True)
    llcheck=Transformer.from_crs(4326,5186,always_xy=True)
    result=[]
    for key,side,query,repeat,uid,pan,x,y in EXTRA:
        ll='https://map.kakao.com/link/roadview/'
        url=f'https://map.kakao.com/?panoid={uid}&pan={pan}&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW&urlX={x}.0&urlY={y}.0'
        pos=transform.transform(x/2.5,y/2.5)
        lat,lon=map(float,repeat.split(','))
        assert np.linalg.norm(np.array(llcheck.transform(lon,lat))-pos)<.002
        result.append(dict(end=key,side=side,queryURL=ll+query,repeatURL=ll+repeat,id=uid,heading=pan,
                           redirect=url,repeatSHA256=sha256(url.encode()).hexdigest(),xy5186=pos,
                           trackAccepted=uid not in ('1211732230','1211732786'),
                           observedMonth=('2026-06' if uid.startswith('121') else '2024-03') if uid not in ('1180281288','1178003342') else None,
                           viewPan=(311 if key=='A1' else 123) if uid not in ('1180281288','1178003342','1178003341') else None,
                           viewTilt=6 if uid not in ('1180281288','1178003342','1178003341') else None))
    return result


def smooth(t):
    t=max(0.,min(t,1.))
    return t*t*(3-2*t)


def horizontal(end,axis,archive,extra,last):
    prior=archive['axes'][end]
    sign=-1 if end=='A1' else 1
    start=prior[0]['roadStationM']
    stop=start if sign<0 else axis.length-start
    coords=sh.get_coordinates(axis)
    p0,p1=coords[:2] if sign<0 else coords[-2:][::-1]
    outward=(p0-p1)/np.linalg.norm(p0-p1)
    sites={'left':{},'right':{}}
    for r in [*archive['observations'].values(),*extra]:
        if r['end']!=end or r['id']=='1180280610' or not r.get('trackAccepted',True):continue
        xy=np.asarray(r['xy5186'])
        t=sign*(axis.project(sh.Point(xy))-start)
        if t>=stop-.01:t=stop+(xy-p0)@outward
        sites[r['side']][r['id']]=[t,*(xy-ORIGIN)]
    samples={side:np.asarray(sorted(track.values())) for side,track in sites.items()}

    def camera(side,t):
        data=samples[side]
        dt=data[:,0]-t
        weights=np.exp(-.5*(dt/31.)**2)[:,None]
        basis=np.stack((np.ones_like(dt),dt,dt**2),axis=1)
        return np.linalg.lstsq(basis*weights,data[:,1:]*weights,rcond=None)[0][0]
    def average(t):
        return (camera('left',t)+camera('right',t))*.5
    def position(t):
        j=min(int(t/5),len(prior)-2)
        if t>=200:return average(t)
        q=t/5-j
        a,b=prior[j:j+2]
        # Cubic Hermite links the previously aligned stations to the longer fit.
        u,v=np.array(a['along']),np.array(b['along'])
        p=(1-smooth(q))*np.array(a['centre'])+smooth(q)*np.array(b['centre'])
        p+=5*sign*q*(1-q)*((1-q)*u-q*v)
        return p+smooth((t-140)/60)*(average(t)-p)
    def axis_offset(t):
        return sign*(axis.project(sh.Point(position(t)+ORIGIN))-start)
    # Place the terminal section in the end plane of 1591. Do not continue
    # along the round buffer cap of RW 581.
    for _ in range(4):stop-=(position(stop)+ORIGIN-p0)@outward
    control=np.linspace(25,stop,round((stop-25)*2)+1)
    points=np.asarray([position(t)for t in control])
    chain=25+np.r_[0,np.cumsum(np.linalg.norm(np.diff(points,axis=0),axis=1))]
    portals={k:v['lastInsideRoadOffsetM'] for k,v in archive['derivation'][end]['portals'].items()}
    if end=='A1':portals['right']=451.64439
    targets={}
    for side,offset in portals.items():
        t=offset
        for _ in range(4):t+=offset-axis_offset(t)
        targets[side]=float(np.interp(t,control,chain))
    knots=[25.,*sorted(targets.values()),chain[-1]]
    distances=[25.]
    for a,b in zip(knots,knots[1:]):distances.extend(np.linspace(a,b,max(1,round((b-a)/3.5))+1)[1:])
    out=[]
    for s in distances:
        t=np.interp(s,chain,control)
        c=position(t)
        u=sign*(position(t+.01)-position(t-.01))
        u/=np.linalg.norm(u)
        v=u[::-1]*[1,-1]
        row=dict(s=float(s),roadStationM=start+sign*axis_offset(t),center=c,across=v,
                 portal=[k for k,value in targets.items() if abs(value-s)<1.e-5])
        for d,side in ((-1,'left'),(1,'right')):
            mid='median'+side.title()+'M'
            outer=side+'M'
            track=d*(camera(side,t)-c)@v
            # Camera-to-wall and camera-to-divider estimates continue the
            # final photo-derived offsets for each side independently.
            factor=smooth((t-140)/60)
            for name in (outer,mid):
                prev=np.interp(t,np.arange(0,201,5),[r[name]for r in prior])
                later=track+prior[-1][name]-prior[-1]['camera'+side.title()+'M']
                if end=='A2' and name==mid:later=.43
                row[name]=float(prev+factor*(later-prev))
            if s==25:
                c=np.asarray(last['centre']);v=np.asarray(last['across'])
                row.update(center=c,across=v)
                row[mid],row[outer]=last[mid],last[outer]
        out.append(row)
    return out,targets,sites


def place(row,x):
    return np.asarray(row['center'][:2])+np.asarray(row['across'])*x


def altitude(row,x):
    return row['center'][2]-.02*max(0,abs(x)-.95)


def project(row,x):
    return [*place(row,x),altitude(row,x)]


def vertical(end,rows,ground,street):
    crosses=[]
    for r in rows:
        c=r['center']; v=r['across']
        loop=sh.LineString([place(r,-r['leftM']),place(r,r['rightM'])])
        if crosses:
            area=sh.Polygon([*crosses[-1].coords,*reversed(loop.coords)])
            assert area.is_valid
            rows[len(crosses)-1]['crossing']=bool(area.intersects(street))
        crosses.append(loop)
        for side,d in [('left',-1),('right',1)]:
            x=r[side+'M']; mid=r['median'+side.title()+'M']
            assert x-mid>12.8
            span=np.linspace(mid-.43,x,int(np.ceil(x-mid))+2)
            if d<0:span*=-1
            heights=ground.heights(c+v*span[:,None])
            r[side+'InnerGroundZ']=float(heights[0])
            r[side+'GroundZ']=float(heights[-1])
            r[side+'GroundMaxZ']=float(max(heights))
    rows[-1]['crossing']=False
    start=crown_z(end,25.)
    g0=(crown_z(end,30.)-start)/5
    length=rows[-1]['s']-25
    # Lower of the two outer grade traces over the last 50 m; these are
    # terrain proxies, not elevations of the toll plaza or the restored road.
    last=[min(r['leftGroundZ'],r['rightGroundZ']) for r in rows if r['s']>=rows[-1]['s']-50]
    target=float(np.median(last))+.45
    ramp=100.
    def profile(x,slope):
        t=min(1,x/ramp)
        delta=ramp*(t**3-.5*t**4)+max(0,x-ramp)
        return start+x*g0+(slope-g0)*delta
    def required(s,z):
        x=s-25
        return (z-profile(x,0))/(profile(x,1)-profile(x,0))
    minimum=required(rows[-1]['s'],target)
    for a,b in zip(rows,rows[1:]):
        if not a['crossing']:continue
        for r in (a,b):
            floor=max(r['leftGroundMaxZ'],r['rightGroundMaxZ'])
            minimum=max(minimum,required(r['s'],floor+5.7))
    for r in rows:
        z=profile(r['s']-25,minimum)
        r['center']=[*r['center'],z]
        for side,d in [('left',-1),('right',1)]:
            x=d*r[side+'M'];mid=d*(r['median'+side.title()+'M']-.43)
            r[side]=project(r,x)
            r[side+'Inner']=project(r,mid)
        r['across']=r['across'].tolist()
    return dict(terrainTargetZ=target,terminalCrownZ=rows[-1]['center'][2],initialGrade=g0,endGrade=minimum)


def audit(end,rows,sites,axis,terrain,source,cover,buildings,street):
    station=np.asarray([r['s'] for r in rows])
    steps=np.diff(station)
    # The last camera inside the right-hand roof is 5.195 m before the A1
    # inspection limit. Keep both exact endpoints in that final span.
    assert station[0]==25 and steps.min()>=2 and max(steps[:-1])<=5
    assert steps[-1]<=(5.20 if end=='A1' else 5.)
    along=np.asarray([r['roadStationM'] for r in rows])
    direction=-1 if end=='A1' else 1
    assert np.min(np.diff(along)*direction)>0
    assert abs(along[-1]-(0 if direction<0 else axis.length))<1.e-4
    paths={}
    for key in ('center','left','right','leftInner','rightInner'):
        points=np.asarray([r[key] for r in rows])
        dr=np.diff(points,axis=0)
        run=np.linalg.norm(dr[:,:2],axis=1)
        v=dr[:,:2]/run[:,None]
        turn=np.degrees(np.arccos(np.clip(np.sum(v[1:]*v[:-1],axis=1),-1,1)))
        grade=np.abs(dr[:,2]/run)
        assert max(turn)<2 and max(grade)<.05
        paths[key]=dict(maxTurnDeg=float(turn.max()),maxGradePct=float(grade.max()*100))
    sides={}
    areas=[]
    for side,sign in (('left',-1),('right',1)):
        x=side+'M'
        inner='median'+side.title()+'M'
        vertices=np.asarray(next(p['vertices'] for p in source['parts']
                                  if p['name']==end+'_Pavement_'+side.title()))
        join=np.array([project(rows[0],sign*t) for t in [0.,.95,rows[0][x]]])
        errors=np.linalg.norm(vertices[:,None]-join[None,:],axis=2).min(axis=0)
        assert errors.max()<1.e-8
        face=sh.Polygon([*[r[side][:2] for r in rows],
                         *[r[side+'Inner'][:2] for r in reversed(rows)]])
        assert face.is_valid and face.intersection(buildings).area<.001
        areas.append(face)
        min_width=min(r[x]-r[inner] for r in rows)
        assert min_width>1.07+3*3.60+.77
        probes=[]
        for r in rows:
            for a in np.linspace(r[inner]-.43,r[x],48):
                probes.append((*project(r,sign*a),r['s']))
        probes=np.asarray(probes)
        ground=terrain.heights(probes[:,:2])
        gap=probes[:,2]-ground
        assert np.isfinite(gap).all()
        worst=int(gap.argmin())
        check=sh.contains_xy(street,probes[:,0],probes[:,1])
        if np.any(check):assert gap[check].min()>4.5
        records=list(sites[side].values())
        pts=sh.points(np.array(records)[:,1:])
        contained=sh.covers(face,pts)
        previous=np.asarray(records)[:,0]<25
        # The observed point can be just outside the outermost clipping plane.
        inrange=(~previous)&(np.asarray(records)[:,0]<station[-1]-8)
        assert contained[inrange].all()
        sides[side]=dict(terminalJoinMaxErrorM=float(errors.max()),minimumAvailableWidthM=min_width,
                         projectedAreaM2=round(face.area,3),outsideRW581M2=round(face.difference(cover).area,3),
                         groundSampleCount=len(gap),terrainAboveRoadSamples=int((gap<0).sum()),
                         maximumTerrainAboveRoadM=max(0.,float(-gap[worst])),
                         lowestGapAtENUandS=probes[worst].tolist(),
                         streetOverlapSamples=int(check.sum()),
                         minGapAtStreetSamplesM=float(gap[check].min()) if check.any() else None,
                         cameraIDs=list(sites[side]),interiorTrackPoints=int(inrange.sum()))
    assert areas[0].intersection(areas[1]).area<1.e-6
    return dict(paths=paths,sides=sides,stationStepM=[float(steps.min()),float(steps.max())],
                planarBuildingOverlapM2=round(sh.union_all(areas).intersection(buildings).area,6),
                midLineDefinition='center는 기준 축이다. A1 두 중앙 방호벽 사이의 바닥 또는 차량 경로를 뜻하지 않는다.')


def build():
    archive=load(REVIEW)
    source=load(BASE)
    profile=load(ROOT/'galhyeon-profile.json')
    grade=load(ROOT/'galhyeon-grade-review.json')
    report=load(ROOT/'galhyeon-widths.json')
    city=load(ASSETS/'map.json')
    for d in (archive,source,profile,grade,report,city):
        assert d['crs']=='EPSG:5186' and tuple(d['origin'])==ORIGIN
    assert source['estimate'] and not source['approved'] and not source['applied']
    assert source['datumM']==grade['datumM']==city['terrain']['datumM']==55
    for name,src in archive['municipal'].items():
        assert digest(ROOT/'source'/(name+'.zip'))==src['sha256']
    axis=next(g for r,g in records(15145144,'TL_SPRD_MANAGE') if r.RDS_MAN_NO==1591)
    cover=next(translate(g,-ORIGIN[0],-ORIGIN[1]) for r,g in records(15145195,'TL_SPRD_RW') if r.RW_SN==581)
    assert abs(axis.length-report['station']['fromNWLengthM'])<.001
    extra=more_views()
    meshes=load(SRC/'meshes.json')
    buildings=sh.union_all([polygon(m) for m in meshes if m['name'].startswith('B_')])
    street=sh.union_all([polygon(m) for m in meshes if m['name']in('Roads','RoadWidths','Water')])
    sh.prepare(street)
    with scene(ASSETS) as model:
        # Highway_Cover and Highway_Alu were projected onto the terrain and are
        # being replaced. Using either one as elevation control would be circular.
        proxy=SimpleNamespace(nodes={k:n for k,n in model.nodes.items() if not k.startswith('Highway_')},
                              triangles=model.triangles)
        terrain=Surface(proxy)
    ends={}
    for end in ('A1','A2'):
        rows,thresholds,sites=horizontal(end,axis,archive,extra,source['rows'][end][-1])
        heights=vertical(end,rows,terrain,street)
        tests=audit(end,rows,sites,axis,terrain,source,cover,buildings,street)
        ends[end]=dict(sections=rows,portalsS=thresholds,profile=heights,checks=tests)
    files=[BASE,REVIEW,ASSETS/'Gwacheon.glb',ASSETS/'map.json',SRC/'meshes.json',SRC/'terrain.json',
           ROOT/'galhyeon-widths.json',ROOT/'galhyeon-grade-review.json',ROOT/'galhyeon-profile.json',
           ROOT/'galhyeon-viaduct-sources.json',ROOT/'galhyeon_tieins.py',ROOT/'galhyeon_grade.py']
    return dict(asOf='2026-12-21',crs='EPSG:5186',origin=ORIGIN,datumM=55,estimate=True,verifiedElevation=False,
                verifiedRoadEdges=False,notNavigable=True,ends=ends,moreObservations=extra,
                inputSHA256={str(p.relative_to(ROOT.parents[1])):digest(p) for p in files},
                municipal=archive['municipal'],drawing=archive['drawing'],
                restoration=load(ROOT/'galhyeon-viaduct-sources.json')['afterRestoration'],
                terrainSources=grade['previousSources']['originalTerrain'],
                definitions=[
                    '단면은 약 3.5m 간격이며 A1의 우측 마지막 지붕 관찰선과 지도 조사 끝 사이 5.195m는 한 구간으로 보존한다. 교차로·식생·지반 보호를 위한 최종 이관 검사는 메시에 별도로 적용한다.',
                    '웹 전체 지도 표시용으로 만든 양방향 본선 추정 단면이다. 차량은 시각 예시이며 상하부 통행, 길 안내, 새 출입구 및 실제 개통 상태를 의미하지 않는다.',
                    '좌표는 동·북·위 방향 m이며 수직 원점은 표고 55m다. s는 각 교대 이음에서 바깥쪽으로 증가하고 첫 단면 25m는 기존 r1 아스팔트 외단과 같다. roadStationM은 북서쪽에서 남동쪽으로 진행하는 지도 1591의 누가거리다. 설계 측점과 구분한다.',
                    'across는 양쪽 모두 성남을 향할 때의 오른쪽 방향이다. left는 안양행 외곽, right는 성남행 외곽이다. center 기준 ±0.95m 안은 수평이고 바깥으로 2% 낮아진다. inner는 중앙 방호벽의 안쪽 기준이다. A1 중앙의 빈 구간을 차도로 덮지 않는다.',
                    'GroundZ는 기존 도시 GLB의 해당 점에서 고속도로 평면 덮개를 제외한 보이는 최상면이다. GroundMaxZ는 해당 방향 횡단의 약 1m 간격 표본 최대값이다. crossing은 다음 단면까지 지상 도로·폭 보완·수면과 평면이 겹치면 참이다. portal은 마지막 지붕 안쪽 촬영 위치에 대응하는 검토 한계로 실제 지붕 끝을 의미하지 않는다.'],
                method=[
                    '공식 카카오 링크에 좌표를 요청하고 응답한 지점에서 다시 같은 리디렉션을 확인했다. urlX와 urlY를 2.5로 나눈 EPSG:5181 좌표를 5186으로 변환했다. 화면 판독과 좌표 대조를 구분한다. 1211732230·1211732786은 하부 터널 방향이므로 빼고 1180280610은 기존 대조용 독립점으로 유지했다.',
                    '원본 1591을 따라 양방향 카메라 위치를 따로 정렬해 거리차 31m 가중치의 국소 2차식을 맞췄다. 기존 5m 간격 이음 자료는 Hermite 보간하고 140~200m에서 연장 궤적에 이었다. 마지막 검토선은 지도 축의 끝을 통과하는 단면이다. RW 581 양끝의 둥근 마개는 주행 도로에 넣지 않았다.',
                    '기존 25~50m 단면은 사진 보간, 50~100m는 대조용 형상, 이후는 미확인 폭의 시각 추정이다. 먼 구간은 각각의 촬영 궤적에서 직전 검토 단면의 분리대·벽까지 여유를 추정 연장했다. RW 581은 축에서 25m 확장된 도형에 가깝고 A1 양방향 촬영점도 바깥으로 벌어져 경계를 잘라내지 않았다.',
                    '종단은 25m 이음의 기존 높이와 경사 ±0.9581%로 시작한다. 마지막 50m 외곽 지형의 양쪽 최솟값 중앙값에 0.45m를 더한 시각 목표를 정했다. 지상도로 교차 단면에서는 최상면에서 기준선까지 5.7m 이상 여유를 둔 추정으로 올렸다. 시작 100m에서 기울기를 완만하게 전환한다. 원래 고도 추정과 조서 교량 높이는 별도 기록이다.'],
                limits=[
                    'A1 안양행 2024년 3월 1180281341·1180281380에 요금소 방향 확폭과 부스가 있다. 성남행 1178003335까지 단독 아치가 확인된다. 2025년 복구 후의 방음판 세부·실제 경계와 추가 요금소 차로·접속로는 미확인이다.',
                    'A2에서 2024년 3월 1180280485·1180270111은 열린 하늘과 중앙벽을, 1180282435·1180270124는 바깥 방음벽을 보여준다. 분기·합류 위치와 차로 추가는 확정하지 않는다. A2 오른쪽 사면은 여전히 보류다.',
                    '전방 지표와 노면의 실제 수직 관계는 미확인이다. 기존 지형이 본선 위에 있는 표본은 보고서에 남기며 별도의 웹 표시 절토 검토가 필요하다. 반사체를 판별하지 못한 광자 고도는 노면값으로 사용하지 않았다.'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    doc=build()
    raw=json.dumps(doc,ensure_ascii=False,allow_nan=False,indent=2)+'\n'
    if args.check:
        if raw!=OUT.read_text():raise SystemExit('Profile or input sources have changed')
    else:OUT.write_text(raw)
    for name,info in doc['ends'].items():
        print(name,len(info['sections']),info['profile'],info['checks']['paths']['center'])
