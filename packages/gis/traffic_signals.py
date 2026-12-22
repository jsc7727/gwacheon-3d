"""Match overview routes to the existing city heads, crossings and stop bars.

From the workspace root, packages/gis/.venv/bin/python -B packages/gis/traffic_signals.py [--check].
Coordinates use local east/north/Z. All phases and stop decisions are simulations.
"""
import argparse
from collections import Counter,defaultdict
from itertools import combinations
import hashlib
import json
from math import atan2,degrees,hypot
import numpy as np
import shapely as sh

from road_audit import ROOT,SRC,ASSETS,ORIGIN,WINDOW,load,digest,scene,records
from markings import _roads,_nodes,_signals,_stop_bars
from shapely.affinity import translate
from test_traffic import check_poles,check_markings,signals
from overview_traffic import envelopes,CAR,BUS

CITY=ROOT.parents[1]
PATHS=CITY/'apps/web/overview-car-paths.json'
OUTPUT=CITY/'apps/web/traffic-signals.json'
REPORT=ROOT/'traffic-signals.json'


def angle(a,b):
    return abs((a-b+180)%360-180)


def direction(line,t):
    a=line.interpolate(max(0,t-2))
    b=line.interpolate(min(line.length,t+2))
    return degrees(atan2(b.x-a.x,b.y-a.y))%360


def station_range(line,area):
    overlap=sh.get_coordinates(line.intersection(area))
    if len(overlap):
        ts=sh.line_locate_point(line,sh.points(overlap))
        return float(ts.min()),float(ts.max())


def crossing_length(area):
    xy=list(area.minimum_rotated_rectangle.exterior.coords)
    return max(hypot(b[0]-a[0],b[1]-a[1]) for a,b in zip(xy,xy[1:]))


def inventory(terrain,street,review):
    # Reproduce signals.py _housing origins. Positive depth points to viewers.
    groups=defaultdict(list)
    counters=Counter()
    heads=[]
    crossings=defaultdict(list)
    choices=[]
    rows=iter(street['traffic']['crossings'])
    for site,station in enumerate(terrain['signals']):
        j=station['junction']
        for h in station['heads']:
            vehicle=h['type']=='vehicle'
            b=h['facing']
            arm=h['arm'] if vehicle or h['length'] else b
            distance=h['length'] if vehicle else max(.134,h['length'])
            pivot=signals._along(tuple(station[k] for k in ('x','y','z')),arm,distance,
                                 signals.VEHICLE_Z if vehicle else signals.WALK_Z)
            x,y,z=signals._along(pivot,b,.213 if vehicle else .205)
            idx=(j,h['type'])
            name=f"{j}-{'v' if vehicle else 'p'}{counters[idx]}"
            counters[idx]+=1
            if vehicle:
                # Pair only straight opposing approaches, never a turn phase.
                anchors=groups[j]
                phase=next((i for i,a in enumerate(anchors) if angle(a,b)>165),len(anchors))
                if phase==len(anchors):anchors.append(b)
                spec=review['reviews'][j]
                (road,_,_),=[r for r in spec['approaches'] if r[1]==b]
                polygon=None
                if spec['walk']:
                    row=next(rows)
                    assert row['junction']==j
                    polygon=sh.Polygon(row['loop'])
                    crossings[j].append(polygon)
                choices.append((name,road,polygon))
            else:
                phase=-1
            heads.append(dict(id=name,junction=j,phase=phase,site=site,
                              x=round(x,6),y=round(y,6),z=round(z,6),**h))
    assert next(rows,None) is None
    # Two municipal pedestrian posts point at registered crosswalks. Do not
    # create missing vehicle heads at either location.
    registered={r.FTR_IDN:translate(poly,-ORIGIN[0],-ORIGIN[1])
                for r,poly in records(15129910,'TRL_PDCR_AS') if r.FTR_IDN in street['crossings']}
    mapped=[entry for entry in review['signals'] if entry['status']=='mapped']
    assert {(entry['junction'],entry['crossing']) for entry in mapped}=={('J07',100308),('J02',100419)}
    for entry in mapped:
        polygon=registered[entry['crossing']]
        assert polygon.distance(sh.Point(entry['xy']))<3.
        crossings[entry['junction']].append(polygon)
    assert len(terrain['signals'])==62 and len(heads)==92 and len(choices)==31
    nodes={q['id']:q['xy'] for q in review['junctions']}
    junctions=[]
    for j,spec in review['reviews'].items():
        center=spec.get('center') or nodes[j]
        group=dict(id=j,center=center,phases=len(groups[j]))
        # The observed head on 8-gil is paired with a simulated side-road
        # interval. There is no confirmed J24 pedestrian head or timing.
        if j=='J24':
            assert group['phases']==1 and not spec['walk']
            group.update(phases=2,sidePhaseSimulated=True)
        assert 1<=group['phases']<=3
        if crossings[j]:
            group['crossingM']=round(max(map(crossing_length,crossings[j])),3)
        junctions.append(group)
    assert [n['center'] for n in junctions]==street['traffic']['centers']
    # J07 has no observed vehicle indication. Its pedestrian-only crossing
    # is offset 31 m from the road-name junction, so centre it on the paint.
    walk=registered[100308]
    junctions.append(dict(id='J07',center=[round(n,3)for n in walk.centroid.coords[0]],phases=1,
                          crossingM=round(crossing_length(walk),3),pedestrianOnly=True))
    return junctions,heads,choices,crossings,registered


def projected(terrain,name):
    vertices,faces=terrain['layers'][name]
    return sh.union_all(sh.polygons(np.array(vertices)[np.array(faces),:2]))


def axis_error(a,b):
    return min(angle(a,b),angle(a+180,b))


def independent_bars(centers,paint):
    # Recreate isolated junction paint, with no other signal candidates.
    # This distinguishes the 6-gil stop bar generated at J24 from nearby
    # J25, which is closer by Euclidean distance but not signal-reviewed.
    roads=_roads(records(15145144,'TL_SPRD_MANAGE'),WINDOW)
    nodes=_nodes(roads)
    found={}
    for j in ('J14','J24'):
        for road in roads:road.stops=[]
        _signals(roads,nodes,[translate(centers[j],*ORIGIN)])
        for road in roads:
            for poly in _stop_bars(road,WINDOW):
                local=translate(poly,-ORIGIN[0],-ORIGIN[1])
                coverage=local.intersection(paint).area/local.area
                if coverage>.99:found.setdefault((j,road.name),[]).append((local,coverage))
    return found


def assign(paths,junctions,heads,choices,crossings,registered,bars):
    centers={j['id']:sh.Point(j['center']) for j in junctions}
    isolated=independent_bars(centers,sh.union_all(bars))
    by_id={h['id']:h for h in heads}
    stops={p['id']:[] for p in paths}
    accepted=[]
    cuts=[]
    # Approach polygons are paired with the corresponding existing head.
    # In the other direction an independently rendered stop bar is needed.
    controls=[]
    for name,road,polygon in choices:
        head=by_id[name]
        controls.append((head['junction'],road,head['phase'],name,polygon,None))
    # 100419 is a continuation of the SW–NE movement, not the east spur.
    # 100308 has its own crossing-only model cycle on Gwacheon-daero.
    controls.extend([('J02',200,0,None,registered[100419],100419),
                     ('J07',199,0,None,registered[100308],100308)])
    for p in paths:
        assert not p.get('viaduct') and p['roadID'] not in (1511,1591)
        line=sh.LineString([pt[:2] for pt in p['points']])
        assert abs(line.length-p['lengthM'])<.001
        markings=sorted(station_range(line,b) for b in bars if b.intersects(line))
        hits={}
        if p['roadID'] in (1636,1664):
            for rect,coverage in isolated['J24',p['road']]:
                ink=station_range(line,rect)
                if not ink:continue
                (at,far),=[r for r in markings if abs(r[0]-ink[0])<.01]
                middle=line.project(centers['J24'])
                if middle<=far or line.length-at<=2.5:continue
                phase=0 if p['roadID']==1664 else 1
                error=axis_error(direction(line,at),291 if phase==0 else 28)
                assert error<12
                record=dict(at=round(at,3),junction='J24',phase=phase,head=None,
                            clear=round(middle,3),simulated=True)
                detail=dict(path=p['id'],**record,roadID=p['roadID'],control='isolatedBar',
                            pairedAxis='J24-v0' if phase==0 else None,officialCrossing=None,
                            xy=[round(v,3) for v in line.interpolate(at).coords[0]],
                            barEndM=round(far,3),crossM=None,directionErrorDeg=round(error,3),
                            isolatedOverlap=round(coverage,6),
                            pathLengthM=p['lengthM'],endAfterBarM=round(line.length-at,3))
                hits['J24']=(record,detail)
        for j,road,phase,name,polygon,public_id in controls:
            if p['roadID']!=road:continue
            head=by_id.get(name)
            first_last=station_range(line,polygon) if polygon is not None else None
            if not first_last:
                if head and head['state']=='red':
                    sign=sh.Point(head['x'],head['y'])
                    near=line.project(sign)
                    if (near>line.length-1 and sign.distance(line)<50
                            and angle(direction(line,near)+180,head['facing'])<24):
                        cuts.append(dict(id=p['id'],head=name,remainingM=round(sign.distance(line),3)))
                continue
            first,last=first_last
            heading=direction(line,first)
            facing=head['facing'] if head else (226 if public_id==100419 else 28)
            error=axis_error(heading,facing)
            if error>12:continue
            backwards=angle(heading+180,facing)>90
            direct=head is not None and not backwards
            if head:
                sign=sh.Point(head['x'],head['y'])
                assert abs(line.project(sign)-first)<8 and (not direct or line.distance(sign)<21),(p['id'],j,first,sign.distance(line))
            # J14 has a surveyed east approach but its converse enters
            # through a T leg with a stop bar before the centre. The actual
            # crossing is beyond the centre. Never stop at an imaginary head.
            through=j=='J14' and road==1659 and backwards
            before=[r for r in markings if .3<first-r[1]<(32 if through else 8)]
            if not before:continue
            at,far=max(before)
            if through:
                middle=line.project(centers[j])
                assert at<middle<first and centers[j].distance(line.interpolate(at))<17
            # A crossing on the departure side must not become a second
            # red light for the same journey through the same junction.
            if at<=(5.5 if p['bus'] else 2.5)+6 or line.length-at<=2.5:continue
            exits=[station_range(line,area) for area in crossings[j]]
            clear=max(line.project(centers[j]),*(r[1] for r in exits if r))
            assert .15<far-at<.9 and last>first and clear<=line.length+.001
            key=name if direct else None
            record=dict(at=round(at,3),junction=j,phase=phase,head=key,clear=round(clear,3))
            if not direct:record['simulated']=True
            why='vehicle' if direct else 'municipalWalk' if public_id else 'reverseWalk'
            detail=dict(path=p['id'],**record,roadID=road,control=why,pairedAxis=name,
                        officialCrossing=public_id,
                        xy=[round(v,3) for v in line.interpolate(at).coords[0]],
                        barEndM=round(far,3),crossM=round(first,3),directionErrorDeg=round(error,3),
                        pathLengthM=p['lengthM'],endAfterBarM=round(line.length-at,3))
            if through:
                (rect,overlap),=[pair for pair in isolated[j,p['road']] if pair[0].intersects(line)]
                assert abs(station_range(line,rect)[0]-at)<.01
                detail['isolatedOverlap']=round(overlap,6)
            if j not in hits or at<hits[j][0]['at']:hits[j]=(record,detail)
        for record,detail in sorted(hits.values(),key=lambda pair:pair[0]['at']):
            stops[p['id']].append(record)
            accepted.append(detail)
    for route,entries in stops.items():
        assert len(entries)==len({e['junction']for e in entries})
        for a,b in zip(entries,entries[1:]):assert a['clear']<b['at']
        for e in entries:assert 0<e['at']<e['clear']
    return stops,accepted,cuts


def validate(terrain,street,review,junctions,heads,paths,accepted):
    # Cross-check the actual exported city independently of the JS lighting.
    walk=load(ASSETS/'walk.json')
    with scene(ASSETS) as glb:
        check_poles(street,terrain,glb,walk)
        check_markings(street,terrain,glb)
        def faces(name):
            return next(glb.triangles(glb.nodes[name],0.))[1]
        paint=np.concatenate([faces('Road_Frame'),faces('Width_Frame')])
    index=sh.STRtree(sh.polygons(paint[:,:,:2]))
    nodes={j['id']:j for j in junctions}
    layers={r['id']:r for r in heads}
    assert len(layers)==len(heads)
    assert all(h['junction'] in nodes for h in heads)
    assert all(h['phase']==-1 if h['type']=='pedestrian'
               else 0<=h['phase']<nodes[h['junction']]['phases'] for h in heads)
    for a,b in combinations(heads,2):
        if a['junction']!=b['junction'] or a['type']!='vehicle' or b['type']!='vehicle':continue
        assert (a['phase']==b['phase'])==(angle(a['facing'],b['facing'])>165)
    for code,item in review['sources'].items():
        assert digest(ROOT/'source'/f'{code}.zip')==item['sha256']
    retained=load(ROOT/'overview-streets.json')['eightGilReview']
    hold=[sh.box(*f['boundsLocal']) for f in retained['heldStopBarsFor100080']]
    source={p['id']:p for p in paths}
    assert len(source)==len(paths)
    by_phase=defaultdict(list)
    z_err=[]
    for hit in accepted:
        p=source[hit['path']]
        assert 0<=hit['phase']<nodes[hit['junction']]['phases']
        if hit['head']:
            h=layers[hit['head']]
            assert h['junction']==hit['junction'] and h['phase']==hit['phase']
        line=sh.LineString(p['points'])
        point=line.interpolate(.5*(hit['at']+hit['barEndM']))
        assert not any(poly.covers(point) for poly in hold)
        tri=paint[index.query(point,predicate='intersects')[0]]
        vectors=tri[1:]-tri[0]
        w=np.linalg.solve(vectors[:,:2].T,np.array([point.x,point.y])-tri[0,:2])
        diff=point.z-(tri[0,2]+w@vectors[:,2])
        assert abs(diff)<.05,(hit['path'],hit['junction'],diff)
        z_err.append(abs(diff))
        hit['vehicleMinusPaintM']=round(float(diff),5)
        # Check the clearance of the original full swept path, not just
        # centre points. The renderer may use a shorter subrange of it.
        hull=sh.union_all(envelopes(np.array(p['points'])[:,:2],BUS if p['bus'] else CAR))
        by_phase[hit['junction'],hit['phase']].append((p['id'],hull))
    pairs=0
    for group in by_phase.values():
        for (a,g),(b,h) in combinations(group,2):
            assert not g.intersects(h),(a,b,'simultaneous sweep conflict')
            pairs+=1
    return dict(samePhaseVehiclePairs=pairs,conflicts=0,maxHeightDifferenceM=round(float(max(z_err)),6),
                numberOfStopBarsChecked=len(z_err),heldBarConflicts=0)


def build():
    review=load(ROOT/'signal-review.json')
    terrain=load(SRC/'terrain.json')
    street=load(SRC/'street.json')
    paths=load(PATHS)['paths']
    assert tuple(review['origin'])==ORIGIN and review['crs']=='EPSG:5186'
    junctions,heads,choices,crossings,registered=inventory(terrain,street,review)
    bars=sh.get_parts(projected(terrain,'Road_Frame').union(projected(terrain,'Width_Frame')))
    stops,accepted,cuts=assign(paths,junctions,heads,choices,crossings,registered,bars)
    runtime=dict(junctions=junctions,heads=heads,stops=stops)
    data=(json.dumps(runtime,separators=(',',':'))+'\n').encode()
    summary=dict(sites=len(terrain['signals']),heads=dict(Counter(h['type']for h in heads)),
                 junctions=len(junctions),paths=len(paths),controlledPaths=sum(bool(v) for v in stops.values()),
                 stops=len(accepted),matches=dict(Counter(r['junction']for r in accepted)))
    checks=validate(terrain,street,review,junctions,heads,paths,accepted)
    paths_meta=load(ROOT/'overview-traffic.json')
    assert paths_meta['sha256']==digest(PATHS)
    refs=[ROOT/'signal-review.json',ROOT/'signal_plan.py',ROOT/'markings.py',ROOT/'overview-traffic.json',
          ROOT/'overview-streets.json',SRC/'terrain.json',SRC/'street.json',ASSETS/'Gwacheon.glb',
          ASSETS/'walk.json',PATHS,CITY/'apps/blender/signals.py']
    summary.update(publicPostLocations=sum(q['sourceId'] is not None for q in terrain['signals']),
                   controlledJunctions=len(summary['matches']),
                   linkedBy=dict(Counter(r['control'] for r in accepted)),shortOfRedApproach=len(cuts))
    report=dict(crs='EPSG:5186',originEN=ORIGIN,datumM=55,estimate=True,realTime=False,
        scope='웹 모의 주행용 신호·정지표시 연동. 교차로 신호 주기와 차로 운영은 현장 확인값이 아니다.',
        sources=review['sources'],observations=review['reviews'],
        inputs={str(p.relative_to(CITY)):digest(p) for p in refs},
        output=dict(path=str(OUTPUT.relative_to(CITY)),sha256=hashlib.sha256(data).hexdigest()),
        rules=[
            '62개 지주 중 지자체 신호등 위치와 일치하는 두 곳은 100156과 100361이다. 나머지는 기존 영상 대조와 지형에 따른 추정이다. 등기의 방향·위치·색과 보행 표시 역시 연출이다.',
            'head.x,y,z는 기존 소재 묶음에서 등기함의 중심을 원점 기준 동·북·위 m로 계산했다. site는 terrain.json의 signals 배열 순번이며 facing은 등기가 바라보는 방향이다.',
            '교차로별 차량 직진축을 분리한다. 접근 방위가 165도 초과 차이인 맞은편끼리만 같은 현시다. 차량 0부터, 별도 보행 -1이다. 회전·비보호·점멸 운영의 근거로 쓰지 않는다.',
            'crossingM은 같은 교차로 횡단면의 최소 회전 사각형의 긴 변 중 최댓값이다. 측량된 보행 시간이나 실측 유효폭이 아니다.',
            '정지 위치 at은 원본 경로의 첫 점부터 GLB 정지 막대의 진입 경계까지의 XY 거리다. 실제 재생은 차체 반길이와 여유를 추가 차감한다. clear는 교차 중심과 해당 경로에 닿는 같은 교차로 횡단면의 끝 중 더 먼 위치다. 경로가 끊기면 종점을 넘기지 않는다.',
            'vehicle은 차량등이 해당 도로·접근 방위를 바라본다. municipalWalk는 지자체 보행등 위치와 연결된 횡단면의 정지선이다. reverseWalk는 반대 접근의 정지표시와 같은 축의 횡단면을 사용한다. 후자의 두 분류에는 대응 차량등을 생성하지 않는다.',
            'isolatedBar는 J24만으로 표시 생성기를 다시 실행해 GLB 막대와 면적 99% 초과 일치한 구간이다. 6길은 인접 J25의 신호로 간주하지 않는다. J24의 8길 맞은편 직진축은 0, 모의 6길 접근은 1이다. 기존 J24 보행등 및 횡단면 판독 보류는 유지한다.',
            'J07은 100308 횡단면 중앙과 실제 보행등 지주 한 곳, J02는 100419와 199·200번 도로의 같은 축을 참고했다. J14 반대 접근은 독립 재현한 정지 막대를 기준으로 한다. head가 null이면 대응 차량등이 미확인이며 단계만 모의 연동한다.',
            '고속도로와 입체교차 연결을 제외한다. 8길에서 보류한 정지표시는 사용하지 않는다. 기존 정적 적색등 후보 35m 안을 제외한 경로가 신호에 못 미치면 clipped에 근접 사례를 기록하며 임의 연장하지 않는다. J16은 통과하는 정지표시가 없다.',
            '원본 전체 경로의 후보 개수이며 왕복 재생 시의 단축 구간 및 기종점 여유 필터를 적용하면 실제 재생 건수는 달라진다.'
        ],summary=summary,checks=checks,accepted=accepted,clipped=cuts)
    return data,(json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode()


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    output,report=build()
    for file,body in [(OUTPUT,output),(REPORT,report)]:
        if args.check:assert file.read_bytes()==body,file
        elif not file.exists() or file.read_bytes()!=body:file.write_bytes(body)
    print(json.loads(report)['summary'])
