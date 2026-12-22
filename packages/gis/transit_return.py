"""6번 퇴근 구간 전용 시연. Run with packages/gis/.venv/bin/python -B and optionally --check.

Neither a navigation link to the opposite side nor a timetable is inferred.
This file reads but never updates the original GLB, street or path sources.
"""
import argparse
import hashlib
import json
import mmap
from types import SimpleNamespace

import numpy as np
import shapely as sh
from test_studies import Scene
from transit import (WEB, ROOT, ASSETS, SRC, BRIDGE, SITE, ORIGIN, source, signals,
                     section, axis, obstacles, registered, city, local, walk, scene,
                     Surface, BUS, vehicles, people, load, digest, pack_section,
                     envelopes, headings)

OUT=WEB/'transit/return-service.json'
REPORT=ROOT/'transit-return-review.json'
DECK=BRIDGE.with_name('Galhyeon-A1-A2.glb')
WAIT=[[-187.5,-66.5],[-284.5,-430.5]]
CROSSING='J07'
R199='R199-58'
NOTICE='https://www.gccity.go.kr/portal/bbs/view.do?bIdx=185368&mId=0301010000&ptIdx=111'
CITY='https://www.gccity.go.kr/dept/contents.do?mId=0404070000'
GBIS='https://www.gbis.go.kr/service/busInfo/metroBus.action?centerId=4129000000&cmd=searchMetroCenter&currentPage=&rowPerPage='


def line():
    # 1591 is the overpass. Follow the southern direction of 199 beneath it.
    # Station 749.75 leaves the entire vehicle behind the J07 stop line.
    end=axis.project(sh.Point(WAIT[-1]))+3.8
    s=np.linspace(749.75,end,round((749.75-end)/1.45)+1)
    centres,right=section(s)
    def blend(t):
        x=np.clip(t,0.,1.)
        return x*x*(3-2*x)
    # The offset is the candidate vehicle centre, not a road boundary.
    # Widen the offset only as the paved band opens south of the crossing.
    d=14.1+3.9*blend((723-s)/65)+1.65*blend((445-s)/50)
    return centres-right*d[:,None]


def surfaces():
    with scene(ASSETS) as model:
        vertical=Surface(SimpleNamespace(nodes={k:n for k,n in model.nodes.items()
                                    if not k.startswith('Highway_')},triangles=model.triangles))
        masks={}
        for name in ('Roads','Road_Paving','Road_Frame','Road_Cross','Road_Yellow',
                     'Road_Concrete','Road_Curb','Road_Dash','Road_Stripe','Water'):
            tri=np.concatenate([t for _,t in model.triangles(model.nodes[name],0)])
            polys=sh.polygons(tri[:,:,:2])
            masks[name]=sh.union_all(polys[sh.area(polys)>1.e-9])
    return vertical,masks


def clearance(points,boxes):
    # Conservative vertical bound against the actual local bridge export.
    # The lowest vertex in each overlapping triangle is no higher than
    # any point in the triangle. Include all girder and pier faces.
    with DECK.open('rb')as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)as buf:
        loaded=Scene(buf)
        nearby=[t for n in loaded.nodes.values() if n['extras']['segment'] in
            ('P5','P5-P6','P6','P6-P7','P7','P7-P8','P8') for _,t in loaded.triangles(n,0)]
    mesh=np.concatenate(nearby)
    # A projected vertical face degenerates to a line, so include even thin
    # faces using the hull of the three XY coordinates.
    polygons=sh.convex_hull(sh.multipoints(mesh[:,:,:2]))
    ids,tri=sh.STRtree(polygons).query(boxes,predicate='intersects')
    assert len(ids)
    upper=np.maximum(points[ids,2],points[ids+1,2])
    gap=float(np.min(np.min(mesh[tri,:,2],axis=1)-upper))
    assert gap>4.,gap
    return dict(lowerBoundM=round(gap,5),projectedTrianglePairs=len(ids),segments=len(set(ids)))


def create():
    route=next(r for r in source['routes'] if r['id']=='220000012')
    morning=load(WEB/'transit/service.json')
    ids=['220000029','220000082']
    assert route['no']=='6' and route['stops'][-2:]==ids and route['seq'][-2:]==[60,61]
    assert [s['id']for s in morning['stops']]==route['stops'][:2]==['220000092','220000028']
    vertical,masks=surfaces()
    xyz,error,count=pack_section(line(),vertical)
    length,unit,turn=headings(xyz[:,:2])
    grade=np.max(abs(np.diff(xyz[:,2]))/length)
    assert grade<.09 and error<.022 and max(turn)<.066,(error,grade,max(turn))
    body=envelopes(xyz[:,:2],BUS)
    area=sh.union_all(body)
    assert registered.contains_properly(area) and masks['Roads'].contains_properly(area)
    protected={**obstacles,**{k:v for k,v in masks.items() if k not in
                                ('Roads','Road_Cross','Road_Yellow','Road_Frame')}}
    gaps={k:round(area.distance(g),5) for k,g in protected.items()}
    assert min(gaps.values())>0 and people.distance(area)>.55,gaps
    conflicts=[k for k,geometry in vehicles.items() if geometry.intersects(area)]
    assert conflicts==[R199],conflicts
    under=clearance(xyz,body)
    linework=sh.LineString(xyz[:,:2])
    # Only sample after verifying that the directed route starts at J07,
    # passes it once, and has no unrelated stop line beyond the crossing.
    stopBar=linework.intersection(masks['Road_Frame'])
    paint=masks['Road_Cross']|masks['Road_Yellow']
    barM=linework.project(stopBar.centroid)
    assert 5.9<barM<8 and stopBar.geom_type=='LineString',barM
    signalHead=next(j for j in signals['stops'][R199]if j['junction']==CROSSING)
    assert signalHead['phase']==0 and signalHead['simulated']
    signal=dict(junction=CROSSING,phase=0,at=0.,lineAt=round(barM,5),simulated=True)
    loaded=load(WEB/'overview-buses.json')
    grid=np.frombuffer((ASSETS/'walk-grid.bin').read_bytes(),np.uint8).reshape(1550,1700)
    boarding=local(city['walk']).intersection(masks['Road_Paving']).difference(registered)
    stops=[]
    checks=[]
    for i,k in enumerate([0,-1]):
        pin=next(p for p in loaded['stops'] if p['id']==ids[i])
        assert route['id'] in pin['routes']
        wait=sh.Point(WAIT[i])
        w=sh.Point(pin['x'],pin['y'])
        assert boarding.contains(wait.buffer(.4)) and grid[int(wait.y+800),int(wait.x+850)]==1
        assert wait.distance(obstacles['poles'])>.55 and wait.distance(obstacles['build2'])>.55
        assert body[k].distance(paint)>0 and body[k].distance(masks['Road_Frame'])>0
        door=xyz[k,:2]+unit[k]*3.8+unit[k,::-1]*[1.22,-1.22]
        heights=vertical.heights(np.array([WAIT[i],door]))
        assert wait.distance(sh.Point(door))<5.2 and wait.distance(w)<14
        stops.append(dict(id=pin['id'],ars=pin['ars'],name=pin['name'],seq=route['seq'][i-2],
                    at=linework.length if i else 0.,wait=[*WAIT[i],float(heights[0])],door=[*door,float(heights[1])]))
        checks.append(dict(gbisId=pin['id'],registeredENU=[pin['x'],pin['y'],pin['z']],
            waitToPinM=round(wait.distance(w),5),waitToDoorM=round(wait.distance(sh.Point(door)),5),
            sidewalkMarginM=round(wait.distance(boarding.boundary),5),
            expandedBodyToStopLineM=round(body[k].distance(masks['Road_Frame']),5),
            expandedBodyToCrosswalkM=round(body[k].distance(paint),5)))
    payload=dict(id='GBIS6-return-demo',routeId=route['id'],routeNo=route['no'],stops=stops,signal=signal,
                 dedicatedOnly=True,points=xyz.tolist())
    raw=(json.dumps(payload,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n').encode()
    inputPaths=[WEB/'overview-buses.json',ROOT/'overview-buses.json',WEB/'transit/service.json',
                WEB/'traffic-signals.json',WEB/'overview-car-paths.json',WEB/'overview-person-paths.json',
                ASSETS/'walk-grid.bin',ASSETS/'walk.json',ASSETS/'Gwacheon.glb',SRC/'street.json',
                SRC/'meshes.json',SRC/'river-corridor.wkb',BRIDGE,DECK,ROOT/'transit.py',ROOT/'overview_traffic.py']
    report=dict(asOf=loaded['asOf'],crs='EPSG:5186',originEN=ORIGIN,datumM=55,dedicatedOnly=True,
        sha256=hashlib.sha256(raw).hexdigest(),inputs={str(p.relative_to(SITE)):digest(p)for p in inputPaths},
        gbis=load(ROOT/'overview-buses.json')['sources'],municipal=city['sources'],
        official=[dict(url=GBIS,role='과천시 일반 6번 과천여객과 기종점 확인'),
                  dict(url=CITY,role='과천시 목록의 귀가 방향 62·63번과 GBIS 60·61번의 두 정류장 이름과 순서가 일치한다. 전체 순번과 반대 방향 경유 명칭은 자료 차이가 있어 GBIS의 정류소 ID를 기준으로 삼았다.'),
                  dict(url=NOTICE,role='과천시 2025년 8월 4일 공지에서 21001이 린파밀리에 방면이고 6번이 경유하며 8월 25일에 이전한다는 내용을 확인했다. 이전 공지의 좌표를 추정하지 않았다.')],
        route=route,stops=stops,comparison=checks,metres=linework.length,underpass=under,signal=signal,
        registeredCarriagewayCoversBody=True,exportedRoadCoversBody=True,gapsM=gaps,
        conflictsWithNormalTraffic=conflicts,vehiclePaths=len(vehicles),
        minPedestrianLineGapM=people.distance(area),heightSamples=count,
        maxVerticalErrorM=error,maxGrade=grade,maxHeadingStepDeg=np.rad2deg(2*np.arcsin(turn.max()*.5)),
        notes=[
            'GBIS 등록 좌표는 그대로 보존하고 현재 모형 보도 및 안전 격자에 있는 모의 대기 지점을 별도로 지정했다. 21001 바로 앞에는 횡단면이 걸려 같은 쪽 보도에서 정지선 앞 차문에 대응하는 위치로 정했다. 21072 등록점은 모델 보도 밖이다.',
            '아침 1→2와 귀가 60→61은 도로 양측의 서로 다른 정류소다. 과천대로 199를 남쪽으로 따라가며 기존 포장 폭에서 가능한 차체 중심을 계산했다. 새 도로나 유턴·정류장 실측 위치, 실제 차선·운행 시간·배차·신호 주기를 뜻하지 않는다.',
            '일반 모드 R199-58과 이동면이 겹치므로 다른 지상 교통과 함께 재생하지 않는다. 양단에서 보도와 차문 사이로 걷는 경로를 만들지 않는다.',
            '지형 삼각형에 맞춰 높이를 보간하고 10.5×2.45m 차체에 양쪽 16cm 및 코너 회전 여유를 더했다. 과천시 차도·GLB 도로 안에서 보도·중앙분리대·기둥·신호·건물·하천·연석·차선과 대조했다. 고가교 평면 기호는 제외하고 추정 구조물 아래의 모형 간격만 측정했다.'])
    return raw,(json.dumps(report,ensure_ascii=False,allow_nan=False,indent=2)+'\n').encode()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    for path,data in zip((OUT,REPORT),create()):
        if args.check:assert path.read_bytes()==data,path
        elif not path.exists() or path.read_bytes()!=data:path.write_bytes(data)
        print(path.name,len(data))
