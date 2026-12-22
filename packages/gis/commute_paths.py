"""Pair existing forward-only ground paths for simulated terminal changes.

Run packages/gis/.venv/bin/python -B packages/gis/commute_paths.py [--check].
Neither a terminal connector nor a U-turn is generated. Each leg is an
interval in horizontal metres on a single existing polyline.
"""
import argparse
from collections import defaultdict
from functools import lru_cache
import hashlib
import json

import numpy as np
import shapely as sh

from overview_traffic import (ROOT, SITE, ASSETS, OUT as SOURCE, REPORT as PRIOR,
                              CAR, BUS, layers, headings, envelopes, collision, local,
                              validate, load, digest)

OUT = SITE/'apps/web/commute-paths.json'
REPORT = ROOT/'commute-paths.json'
PEOPLE = OUT.with_name('overview-person-paths.json')
STOPS = OUT.with_name('overview-buses.json')
MIN_METRES = 66.
MAX_GAP = 30.
# Four inbound signal approaches are shortened asymmetrically. Distances
# use the original centre trajectory; neither road end connects to the other.
APPROACH = {('R199-14','R199-19'):('J02',12.,None),
            ('R199-20','R199-15'):('J02',None,15.),
            ('R1664-17','R1664-88'):('J22',280.,None),
            ('R1664-18','R1664-86'):('J22',284.,None)}


class Lane:
    def __init__(self,path,audit,axis,index):
        self.id=path['id']
        self.index=index
        self.offset=audit['offsetM']
        self.road=path['road']
        self.road_id=path['roadID']
        self.bus=path['bus']
        self.xyz=np.asarray(path['points'])
        self.xy=self.xyz[:,:2]
        dist,self.unit,self.turn=headings(self.xy)
        self.metres=np.r_[0.,dist.cumsum()]
        self.length=self.metres[-1]
        self.stations=sh.line_locate_point(axis,sh.points(self.xy))
        assert self.id==audit['id'] and abs(self.length-path['lengthM'])<=.00051
        assert np.all(np.diff(self.stations)*np.sign(self.offset)>=0),self.id
        self.boxes=envelopes(self.xy,BUS if self.bus else CAR)
        self.body=sh.union_all(self.boxes)
        sh.prepare(self.body)
        self.bus_limits=[]

    def at(self,m):
        return np.array([np.interp(m,self.metres,col) for col in self.xyz.T])

    def direction(self,m):
        return self.unit[np.searchsorted(self.metres,m,side='right')-1]

    def interval(self,bus):
        if bus:return self.bus_limits
        return [(2.5,self.length-2.5)]

    def extent(self,a,b):
        return sorted(np.interp([a,b],self.metres,self.stations))

    def station(self,a,b):
        stations,metres=self.stations,self.metres
        if self.offset<0:stations,metres=stations[::-1],metres[::-1]
        return sorted(np.interp([a,b],stations,metres))

    def leg(self,a,b):
        start=np.ceil(a*1000.)/1000.
        stop=np.floor(b*1000.)/1000.
        delta=self.at(start)-self.at(stop)
        direction=['동','북동','북','북서','서','남서','남','남동'][round(np.arctan2(delta[1],delta[0])*4/np.pi)%8]
        return dict(id=self.id,**{'from':start},to=stop,label=self.road+' '+direction+'쪽')


def bus_ranges(lane,all_lanes,asphalt,deny,pedestrians):
    if lane.bus:return [(5.5,lane.length-5.5)]
    boxes=envelopes(lane.xy,BUS)
    ok=collision(boxes,asphalt,deny,[p.body for p in all_lanes if p is not lane])
    ok[pedestrians.query(boxes,predicate='dwithin',distance=.55)[0]]=False
    ok &= lane.turn<.066
    runs=np.flatnonzero(np.diff(np.r_[False,ok,False])).reshape(-1,2)
    return [(lane.metres[i]+5.5,lane.metres[j]-5.5) for i,j in runs if lane.metres[j]-lane.metres[i]>=MIN_METRES+11]


def station_stop(lane):
    """The one existing GBIS dwell on the original approach must stay in range."""
    matches=[]
    for p in load(STOPS)['stops']:
        for i,unit in enumerate(lane.unit):
            v=np.array([p['x'],p['y']])-lane.xy[i]
            along=v@unit
            gap=v@(unit[::-1]*[1,-1])
            if not 1.3<=gap<=4 or not 0<=along<=lane.metres[i+1]-lane.metres[i]:continue
            station=lane.metres[i]+along
            if abs(lane.at(station)[2]-p['z'])>1.2:continue
            centre=station-3.8
            if 65.5<centre<lane.length-65.5:matches.append((gap,p['id'],centre))
    return min(matches) if matches else None


def candidate(a,b,stops):
    bus=a.bus or b.bus
    if a.offset*b.offset>=0 or a.road_id!=b.road_id:return None
    signal=APPROACH.get((a.id,b.id))
    if not signal and any(v in pair for v in (a.id,b.id) for pair in APPROACH):return None
    best=None
    for first in a.interval(bus):
        for second in b.interval(bus):
            a0,a1=a.extent(*first)
            b0,b1=b.extent(*second)
            left,right=max(a0,b0),min(a1,b1)
            if right-left<(48 if signal else 94 if bus else MIN_METRES):continue
            legs=[]
            for i,(p,limits) in enumerate(((a,first),(b,second))):
                start,end=p.station(left,right)
                if signal and signal[0]=='J22':
                    start,end=limits
                if signal and signal[i+1] is not None:
                    start=signal[i+1]
                if start<limits[0]-.001 or end>limits[1]+.001:break
                legs.append(p.leg(start,end))
            if len(legs)!=2:continue
            s,t=legs
            lengths=[r['to']-r['from'] for r in legs]
            if min(lengths)<MIN_METRES:continue
            if not signal and any(dt<(.35 if bus else .33)*p.length for p,dt in zip((a,b),lengths)):continue
            if any(min(stops[p.id][2]-r['from'],r['to']-stops[p.id][2])<60
                   for p,r in zip((a,b),legs) if p.id in stops):continue
            ends=[(s['from'],t['to']),(s['to'],t['from'])]
            gaps=[float(np.linalg.norm(a.at(x)[:2]-b.at(y)[:2])) for x,y in ends]
            if max(gaps)>(60 if signal else MAX_GAP):continue
            # Compare headings throughout each shared road interval. Merely
            # meeting at one endpoint does not prove an opposite carriageway.
            marks=np.linspace(left,right,31)
            pa=[a.station(v,v)[0] for v in marks]
            pb=[b.station(v,v)[0] for v in marks]
            angles=[float(-a.direction(x)@b.direction(y)) for x,y in [*zip(pa,pb),*ends]]
            separation=[np.linalg.norm(a.at(x)[:2]-b.at(y)[:2]) for x,y in zip(pa,pb)]
            if min(angles)<.95 or max(separation)>MAX_GAP:continue
            score=(int(a.bus)+int(b.bus),1,round(sum(lengths)-abs(a.offset+b.offset)*1.8-max(gaps)*.5,2))
            detail=dict(terminalSeparationM=np.round(gaps,3).tolist(),
                        maximumDirectionResidualDeg=round(float(np.degrees(np.arccos(np.clip(min(angles),-1,1)))),3),
                        sharedStationM=[round(float(left),3),round(float(right),3)])
            if signal:detail['approach']=signal[0]
            proposal=(score,dict(id=a.id,bus=bus,legs=legs),detail)
            if best is None or score>best[0]:best=proposal
    return best


def pair(group,stops):
    """One-to-one maximum matching: buses, covered paths, then retained distance."""
    forward=[p for p in group if p.offset>0]
    reverse=[p for p in group if p.offset<0]
    if len(forward)<len(reverse):forward,reverse=reverse,forward
    options=[]
    for first in forward:
        links={}
        for j,second in enumerate(reverse):
            a,b=sorted([first,second],key=lambda v:(not v.bus,v.index))
            result=candidate(a,b,stops)
            if result:links[j]=result
        options.append(links)
    @lru_cache(None)
    def choose(i,used):
        if i==len(forward):return (0,0,0.),()
        best=choose(i+1,used)
        for j,result in options[i].items():
            if used&(1<<j):continue
            score,others=choose(i+1,used|(1<<j))
            combined=tuple(x+y for x,y in zip(score,result[0]))
            if combined>best[0]:best=(combined,((i,j),)+others)
        return best
    return [options[i][j] for i,j in choose(0,0)[1]]


def shared_routes(chosen,refs):
    # An additional origin may use exactly the same returning queue. It
    # cannot add a second stream on the same asphalt or extend the route.
    opposite={leg['id']:leg for _,route,_ in chosen for leg in route['legs']}
    links=[]
    for a in refs.values():
        if a.id in opposite:continue
        for ident,back in opposite.items():
            b=refs[ident]
            if a.road_id!=b.road_id or a.offset*b.offset>=0 or (a.bus and not b.bus):continue
            l,r=b.extent(back['from'],back['to'])
            start,end=a.station(l,r)
            margin=5.5 if a.bus else 2.5
            leg=a.leg(max(margin,start),min(a.length-margin,end))
            span=leg['to']-leg['from']
            if span<max(MIN_METRES,.60*a.length):continue
            ends=[(leg['from'],back['to']),(leg['to'],back['from'])]
            gaps=[float(np.linalg.norm(a.at(x)[:2]-b.at(y)[:2])) for x,y in ends]
            if max(gaps)>MAX_GAP:continue
            angles=[]
            for m in np.linspace(back['from'],back['to'],31):
                q=np.interp(m,b.metres,b.stations)
                other=np.clip(a.station(q,q)[0],leg['from'],leg['to'])
                angles.append(-a.direction(other)@b.direction(m))
            if min(angles)<.95:continue
            metric=dict(terminalSeparationM=np.round(gaps,3).tolist(),
                        maximumDirectionResidualDeg=round(float(np.degrees(np.arccos(np.clip(min(angles),-1,1)))),3),
                        sharedStationM=[round(float(l),3),round(float(r),3)])
            links.append(((-int(a.bus),max(gaps),a.index,b.index),
                          dict(id=a.id,bus=a.bus,legs=[leg,back]),metric))
    accepted=[]
    used=set()
    for entry in sorted(links,key=lambda x:x[0]):
        p=entry[1]
        x,y=[v['id'] for v in p['legs']]
        if x not in used and y not in used:
            used.update((x,y))
            accepted.append(entry)
    return accepted


def assemble():
    source,info=load(SOURCE),load(PRIOR)
    assert info['sha256']==digest(SOURCE)
    assert all(digest(SITE/p)==h for p,h in info['inputs'].items())
    gis,asphalt,deny,surface,signals,exclude,width=layers()
    axes={r.RDS_MAN_NO:local(g)for r,g in gis['rn']}
    all_lanes=[Lane(p,a,axes[p['roadID']],i)for i,(p,a)in enumerate(zip(source['paths'],info['routes'],strict=True))]
    refs={p.id:p for p in all_lanes}
    assert len(refs)==len(all_lanes)==148
    group=defaultdict(list)
    for p in all_lanes:group[p.road_id].append(p)
    walk=sh.STRtree([sh.LineString(np.asarray(p['points'])[:,:2]) for p in load(PEOPLE)['paths']])
    stops={p.id:s for p in all_lanes if p.bus and (s:=station_stop(p))}
    for members in group.values():
        if any(p.bus for p in members):
            for lane in members:lane.bus_limits=bus_ranges(lane,all_lanes,asphalt,deny,walk)
    chosen=[res for members in group.values() for res in pair(members,stops)]
    chosen.sort(key=lambda e:refs[e[1]['id']].index)
    paired=[v['id']for _,p,_ in chosen for v in p['legs']]
    assert len(paired)==len(set(paired))
    shared=shared_routes(chosen,refs)
    paired.extend(p['id'] for _,p,_ in shared)
    unpaired=[p.id for p in all_lanes if p.id not in paired]
    live=dict(routes=[p for _,p,_ in chosen],sharedReturns=[p for _,p,_ in shared],unpaired=unpaired)
    return live,chosen+shared,refs,stops,(gis,asphalt,deny,surface,walk,width)


def audit(payload,matches,refs,stops,context):
    gis,asphalt,deny,surface,walk,width=context
    paired={r['id']:r for pair in payload['routes']for r in pair['legs']}
    allowed={r['id'] for p in payload['routes'] if p['bus'] for r in p['legs']}
    details=[]
    for _,p,metric in matches:
        details.append(dict(id=p['id'],returnId=p['legs'][1]['id'],**metric))
    for spec in payload['sharedReturns']:
        leg,other=spec['legs']
        assert leg['id'] not in paired and paired[other['id']]==other
        paired[leg['id']]=leg
        if spec['bus']:
            assert other['id'] in allowed
            allowed.add(leg['id'])
    assert len(paired)+len(payload['unpaired'])==len(refs)
    assert all(not refs[pid].bus for pid in payload['unpaired'])
    assert len([p for p in refs.values() if p.bus and p.id in allowed])==18
    for pid,(_,stop,centre) in stops.items():
        assert paired[pid]['from']+60<centre<paired[pid]['to']-60,(pid,stop,centre)
    bodies=[]
    rows=[]
    sampled=0
    registered=local(gis['cars'])
    for pid,p in refs.items():
        bus=pid in allowed or p.bus
        margin=5.5 if bus else 2.5
        leg=paired.get(pid,{'from':margin,'to':p.length-margin})
        start,end=leg['from'],leg['to']
        assert margin<=start<end<=p.length-margin+1.e-8,(pid,start,end)
        active=(p.metres[:-1]<end)&(p.metres[1:]>start)
        # Every portion of a segment remains inside the envelope of the
        # entire segment, including turning space at both adjacent vertices.
        boxes=envelopes(p.xy,BUS if bus else CAR)[active]
        assert collision(boxes,asphalt,deny,[]).all(),pid
        assert not len(walk.query(boxes,predicate='dwithin',distance=.55)[0]),pid
        body=sh.union_all(boxes)
        sh.prepare(body)
        assert not any(b.intersects(body) for b in bodies),pid
        bodies.append(body)
        if not p.bus and bus:
            assert not body.intersects(width),pid
        delta=np.diff(p.xy,axis=0)
        cross=np.abs(p.unit[:-1,0]*p.unit[1:,1]-p.unit[1:,0]*p.unit[:-1,1])
        r=np.linalg.norm(delta[1:]+delta[:-1],axis=1)/np.maximum(2*cross,1.e-12)
        turns=active[1:]&active[:-1]
        radius=r[turns].min()
        assert radius>(35 if bus else 12),pid
        slope=np.max(np.abs(np.diff(p.xyz[:,2])[active])/np.diff(p.metres)[active])
        probes=np.linspace(p.xyz[:-1][active],p.xyz[1:][active],13).reshape(-1,3)
        zerr=np.abs(surface.heights(probes[:,:2])-probes[:,2]).max()
        assert slope<.09 and zerr<.022,pid
        sampled+=len(probes)
        nodes=np.vstack([p.at(start),p.xyz[(p.metres>start)&(p.metres<end)],p.at(end)])
        centre=sh.LineString(nodes[:,:2])
        turn=float(np.rad2deg(2*np.arcsin(.5*p.turn[active].max())))
        assert turn<(4 if bus else 8),pid
        rows.append(dict(id=pid,paired=pid in paired,busClearance=bus,
                         fromENU=np.round(nodes[0],3).tolist(),toENU=np.round(nodes[-1],3).tolist(),
                         metres=round(float(centre.length),3),minSampleRadiusM=round(float(radius),3),
                         maxHeadingStepDeg=round(turn,4),maxGrade=round(float(slope),5),
                         maxVerticalErrorM=round(float(zerr),5),
                         cityCarriagewayOverlapM=round(float(centre.intersection(registered).length),3)))
    assert all(max(m['terminalSeparationM'])<=(60 if 'approach'in m else MAX_GAP) for m in details)
    assert {(m['id'],m['returnId'])for m in details if 'approach'in m}==APPROACH.keys()
    return dict(routes=rows,pairs=details,summary={
        'sourcePaths':len(refs),'pairedIDs':len(paired),'exclusivePairs':len(payload['routes']),
        'sharedReturns':len(payload['sharedReturns']),'oneWayIDs':len(payload['unpaired']),
        'busIDs':sum(p.bus for p in refs.values()),'additionalBusClearances':len(allowed)-sum(p.bus for p in refs.values()),
        'heightProbes':sampled,'pairwiseDisjointTests':len(bodies)*(len(bodies)-1)//2,
        'clockwiseOrCounterclockwiseTurnsAdded':0,
        'maxTransferGapM':max(max(m['terminalSeparationM'])for m in details),
        'maxDirectionResidualDeg':max(v['maximumDirectionResidualDeg']for v in details),
        'minBusRadiusM':min(row['minSampleRadiusM']for row in rows if row['busClearance']),
        'minRadiusM':min(row['minSampleRadiusM']for row in rows),
        'maxGrade':max(row['maxGrade']for row in rows),
        'maxVerticalErrorM':max(row['maxVerticalErrorM']for row in rows),
        'pairedMetres':round(sum(row['metres'] for row in rows if row['paired']),3),
        'pairedCarriagewayOverlapM':round(sum(row['cityCarriagewayOverlapM']for row in rows if row['paired']),3),
        **validate(load(SOURCE)['paths'],gis)})


def build():
    payload,matching,refs,stops,context=assemble()
    checks=audit(payload,matching,refs,stops,context)
    data=(json.dumps(payload,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n').encode()
    source=load(PRIOR)
    report=dict(
        crs=source['crs'],originEN=source['originEN'],datumM=55,estimate=True,realTime=False,
        source=source['source'],inputs={**source['inputs'],**{str(p.relative_to(SITE)):digest(p)
            for p in [SOURCE,PRIOR,PEOPLE,STOPS,ROOT/'overview_traffic.py']}},
        output=str(OUT.relative_to(SITE)),sha256=hashlib.sha256(data).hexdigest(),
        interpretation=[
            '지도용 모의 기점과 종점이며 실시간 차량, 실노선, 배차 또는 회차 허용 여부가 아니다. 지상 전용으로 갈현고가교 6개 차로는 별도로 관리한다.',
            '기존 차량 경로의 점과 순서를 유지한다. legs의 from과 to는 각 원본 선형 시작부터 차량 중심까지의 수평 누적 거리 m다. label은 반대편 끝에서 본 출발 방향을 도로명과 합친 모의 지점명이다.',
            '동일한 도로 관리번호의 반대 방향 선형을 도로명 축에 투영한 뒤 공통 구간을 고른다. 교차로를 새로 횡단하지 않는다. 인계 지점 간격은 30m 이내다. J02·J22 접근 버스 네 쌍은 기존 정지표식 전후 주행 구간을 유지하기 위해 최대 60m까지 허용했다. 정차 뒤 보이지 않는 동안 같은 차량을 반대 방향 기점으로 인계하며 연결 선형은 없다.',
            '버스 배정 수, 조합 수, 유지 거리와 두 기점의 근접성을 우선한다. 신호 접근 네 쌍을 제외한 일반 연결은 버스 원본 길이의 35%, 나머지는 33% 이상 남겼다. 모든 편도 길이는 최소 66m다. sharedReturns는 기존 복귀 차로의 동일 시간표·대기열을 사용한다. 별도 대향 구간이 부족한 unpaired는 원래 방향만 유지한다.',
            '10.5×2.45m 버스와 4.6×1.86m 승용차에 회전 여유와 16cm를 더한 연속 차체 범위를 검사한다. 보행 선형과 55cm 이상 떨어져야 한다. 세 연속 표본의 외접반경은 급회전 검사용으로 도로 설계반경이 아니다.',
            '건물·중앙분리대·보도·연석·수면·교각·신호 시설·수목을 피하고 GLB 도로면과 폭 보완면에서 검사했다. 과천시 차도면은 시점 차이가 있어 겹친 길이를 별도 집계했다. 차로 수·지면·노면 종단은 현장 측량값으로 확정하지 않는다.'],
        oneWay=payload['unpaired'],
        stationStops=[dict(path=pid,stop=s[1],fromOriginM=round(float(s[2]),4),rightGapM=round(float(s[0]),4))
                      for pid,s in stops.items()],**checks)
    print(report['summary'])
    return data,(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    payload,report=build()
    for path,data in ((OUT,payload),(REPORT,report)):
        if args.check:
            if path.read_bytes()!=data:raise SystemExit(f'Input or commute path mismatch {path}')
        elif not path.exists() or path.read_bytes()!=data:path.write_bytes(data)
