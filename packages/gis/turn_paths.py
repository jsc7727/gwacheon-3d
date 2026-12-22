"""Offline ENU passenger-car turn study. No lane or turn permissions inferred.

packages/gis/.venv/bin/python -B packages/gis/turn_paths.py [--check]
"""
import argparse
import hashlib
import json
from math import atan2, ceil, cos, degrees, radians, sin, tan

import numpy as np
import shapely as sh
from markings import _Road
from overview_traffic import (CAR, BUS, PADDING, ROOT, SRC, SITE, ASSETS, BRIDGE,
                              ORIGIN, layers, local, scene, load, digest, collision,
                              headings, envelopes)
from traffic_signals import station_range

WEB = SITE/'apps/web'
OUT = WEB/'turns/paths.json'
REPORT = ROOT/'turn-paths-review.json'
# (identifier, approach road, approx. travel bearing, exit road, approx.
# bearing, illustrative centre radius, facing fixture, approach phase)
# Bearings only select the branch of an address line. Measure the tangent
# on each side from that line rather than assuming a square intersection.
CASES = [
    ('J27-R',1634,28,1664,111,11.5,'J27-v2',0),
    ('J27-L',1664,291,1634,208,18.,'J27-v1',1),
    ('J27-L2',1664,111,1665,27,20.,'J27-v3',1),
    ('J06-L',199,32,1656,299,12.,'J06-v1',0),
    ('J22-R',1637,29,1664,111,15.,'J22-v2',1),
    ('J22-L',1664,291,1637,209,18.,'J22-v0',0),
    ('J24-R',1636,28,1664,111,9.,None,1),
    ('J24-L',1664,291,1636,208,13.,None,0)
]


def ray(axis,center,heading,side,left):
    record,line = axis
    road = _Road(line,record.ROAD_BT,record.RN)
    offset = road.median+road.spacing*(.5 if left else road.lanes-.5)
    d = line.project(center)
    h = np.array([sin(radians(heading)),cos(radians(heading))])
    tangent = np.array(line.interpolate(d+1).coords[0])-np.array(line.interpolate(max(d-1,0)).coords[0])
    stations = d+np.sign(tangent@h)*side*np.arange(18,37)
    assert stations.min()>=0 and stations.max()<=line.length
    sample = sh.get_coordinates(sh.line_interpolate_point(line,stations))
    u = (sample[-1]-sample[0])*side
    u /= np.linalg.norm(u)
    assert u@h>.94
    ref = sample.mean(axis=0)+offset*u[::-1]*[1,-1]
    return ref,u,offset


def geometry(c,case):
    ident,entry,h1,exit,h2,radius,head,phase = case
    junction,kind = ident.split('-')
    left = kind.startswith('L')
    center = sh.Point(c.centers[junction])
    a,u,off1 = ray(c.axes[entry],center,h1,-1,left)
    b,v,off2 = ray(c.axes[exit],center,h2,1,left)
    o = a+u*np.linalg.solve(np.stack((u,-v),1),b-a)[0]
    turn = atan2(u[0]*v[1]-u[1]*v[0],u@v)
    assert (turn>0)==left and 60<abs(degrees(turn))<120
    line = sh.LineString([o-60*u,o+8*u])
    stops = [(l-60,r-60) for i in c.bars.query(line,predicate='intersects')
             for l,r in [station_range(line,c.bars.geometries[i])] if .2<r-l<.8 and r<60]
    bar,far = max(stops)
    stop = bar-CAR[0]/2-.7
    # Circular fillet between measured road-axis tangents. Limit angular
    # steps even at the smallest radius. Right angles are not assumed.
    t = radius*tan(abs(turn)*.5)
    assert -t>stop+.5
    arc = np.linspace(0,abs(turn),ceil(abs(turn)*radius/.32)+1)
    curve = o-u*t+radius*(u*np.sin(arc[:,None])+np.sign(turn)*u[::-1]*[-1,1]*(1-np.cos(arc[:,None])))
    before = np.arange(-t-1,stop-24,-1)[::-1]
    after = np.arange(t+1,45)
    xy = np.concatenate([o+u*before[:,None],curve,o+v*after[:,None]]).round(6)
    boxes = envelopes(xy,CAR)
    safe = collision(boxes,c.asphalt,c.deny,[]) & sh.contains_properly(c.rw,boxes)
    safe[c.trees.query(boxes,predicate='intersects')[0]]=False
    safe[c.deny.query(boxes,predicate="dwithin",distance=.1)[0]]=False
    i = len(before)
    j = i+len(curve)-1
    lo = max([0,*list(np.flatnonzero(~safe[:i])+1)])
    hi = min([len(xy)-1,*list(np.flatnonzero(~safe[i:])+i)])
    assert lo<i and stop-before[lo]>=5 and hi>j+4,(ident,lo,i,j,hi)
    xy = xy[lo:hi+1]
    i,j = i-lo,j-lo
    lengths,unit,step = headings(xy)
    d = np.r_[0,np.cumsum(lengths)]
    swept,yaw_error = bounds(xy,d)
    assert collision(swept,c.asphalt,c.deny,[]).all()
    assert not len(c.trees.query(swept,predicate='intersects')[0])
    body = sh.union_all(swept)
    assert c.asphalt.contains_properly(body) and c.rw.contains_properly(body)
    route = sh.LineString(xy)
    assert route.is_simple
    stop = route.project(sh.Point(o+u*bar))-3.
    assert 5<=stop<d[i]<d[j]<d[-1]-4
    z = c.surface.heights(xy).round(5)
    assert np.isfinite(z).all()
    xyz = np.column_stack([xy,z])
    conflicts = [c.ids[k] for k in sorted(c.traffic.query(body,predicate='intersects'))]
    path = dict(id=ident,junction=junction,turn='left' if left else 'right',
                fromRoadID=entry,toRoadID=exit,entryBearing=round(degrees(atan2(*u))%360,3),
                exitBearing=round(degrees(atan2(*v))%360,3),head=head,phase=phase,
                stop=round(stop,5),turnStart=round(float(d[i]),5),turnEnd=round(float(d[j]),5),
                lengthM=round(float(d[-1]),5),points=xyz.tolist(),width=bool(c.width.intersects(body)),
                estimate=True,reviewOnly=junction in ('J22','J24'),center=c.centers[junction],
                radiusM=ceil(np.linalg.norm(sh.get_coordinates(body)-np.array(c.centers[junction]),axis=1).max()),
                conflicts=conflicts,**{'from':c.axes[entry][0].RN,'to':c.axes[exit][0].RN})
    summary = dict(id=ident,offsetsM=[off1,off2],radiusM=radius,stopXY=(o+u*bar).round(4).tolist(),
                   barWidthM=round(far-bar,4),maxGrade=round(float((abs(np.diff(z))/lengths).max()),5),
                   registeredM=round(route.intersection(c.registered).length,3))
    samples = np.linspace(xyz[:-1],xyz[1:],17)
    ground = c.surface.heights(samples[:,:,:2].reshape(-1,2)).reshape(17,-1)
    error = abs(ground-samples[:,:,2])
    margin = c.deny.query_nearest(body,return_distance=True)[1].min()
    cross = body.intersection(c.crossings)
    walk = c.people.query_nearest(body,return_distance=True)[1].min()
    # For both stationary and moving actors, controls apply to the front
    # bumper. Stop before the bar and before any pedestrian area.
    at_stop = xy[0]+stop*u
    footprint = sh.Polygon([at_stop+dx*u+dy*u[::-1]*[1,-1]
            for dx,dy in ((2.3,.93),(-2.3,.93),(-2.3,-.93),(2.3,-.93))])
    stop_dist = footprint.distance(c.bars.geometries[c.bars.nearest(footprint)])
    r = 1/np.max(step/lengths)
    if head:
        lamp = c.heads[head]
        assert lamp['junction']==junction and lamp['type']=='vehicle' and lamp['phase']==phase
        assert abs((lamp['facing']-path['entryBearing'])%360-180)<10
    def right(n,vector,xy):
        axis = c.axes[n][1]
        q = sh.line_interpolate_point(axis,sh.line_locate_point(axis,sh.points(xy)))
        projection = (xy-sh.get_coordinates(q))@(vector[::-1]*[1,-1])
        return [round(float(projection.min()),4),round(float(projection.max()),4)]
    approach = right(entry,u,xy[:i+1])
    departure = right(exit,v,xy[j:])
    # Additional screen for wheel contact under the current displayed
    # pitch, zero roll and 14 mm drawing offset. These four probes are
    # not a measurement of the rendered tyres or of actual road camber.
    samples = np.linspace(0,d[-1],ceil(d[-1]/.25)+1)
    def sample(q):
        return np.column_stack([np.interp(q,d,coord) for coord in xyz.T])
    tangent = (sample(samples+.55)-sample(samples-.55))[:,:2]
    tangent /= np.linalg.norm(tangent,axis=1)[:,None]
    diff = sample(samples+1.38)[:,2]-sample(samples-1.38)[:,2]
    grade = diff/(np.minimum(samples+1.38,d[-1])-np.maximum(samples-1.38,0))
    contact = sample(samples)
    gaps = []
    for forward in (-1.38,1.38):
        for lateral in (-.77,.77):
            loc = contact[:,:2]+forward*tangent+lateral*tangent[:,::-1]*[1,-1]
            gaps.extend(contact[:,2]+.014+forward*grade-c.surface.heights(loc))
    assert np.isfinite(gaps).all()
    if not path['reviewOnly']:
        assert np.max(abs(np.array(gaps)))<.07
    summary.update(wheelProbeRangeM=[round(float(min(gaps)),5),round(float(max(gaps)),5)],
                   coveredByRealWidth=True,coveredByGLB=True,
                   reportedCityAreaFraction=round(c.registered.intersection(body).area/body.area,5),
                   maxCenterZError=round(float(error.max()),5),heightSamples=int(error.size),
                   minObstacleM=round(float(margin),4),pedestrianGapM=round(float(walk),4),
                   rightOfEntryAxisM=approach,rightOfExitAxisM=departure,
                   stopBarGapM=round(float(stop_dist),4),stopCrossingGapM=round(footprint.distance(c.crossings),4),
                   pedestrianZoneM2=round(cross.area,4),minRadiusM=round(float(r),4),
                   maxSecantErrorDeg=round(yaw_error,5),crossesPaint=body.intersects(c.paint))
    assert min(approach+departure)>1.25 and max(abs(q-off1) for q in approach)<.55
    assert max(abs(q-off2) for q in departure)<.55
    assert margin>.08 and walk>.55 and stop_dist>.6 and footprint.distance(c.crossings)>.7
    assert summary['maxGrade']<.09 and error.max()<.02 and r>8.5
    assert not c.held.intersects(body)
    if junction=='J06':
        assert c.registered.covers(body)
    if junction=='J24':
        assert cross.is_empty
    print(ident, summary,flush=True)
    return path,summary


class Context:
    def __init__(self):
        gis,self.asphalt,self.deny,self.surface,_,self.exclude,self.width = layers()
        self.sources = gis['sources']
        self.axes = {r.RDS_MAN_NO:(r,local(line)) for r,line in gis['rn']}
        sig = load(WEB/'traffic-signals.json')
        self.centers = {d['id']:d['center'] for d in sig['junctions']}
        self.heads = {h['id']:h for h in sig['heads']}
        self.rw = sh.union_all([local(p) for r,p in gis['rw']])
        sh.prepare(self.rw)
        self.registered = local(gis['cars'])
        street = load(SRC/'street.json')
        self.trees = sh.STRtree([sh.Point(p['xy']).buffer(.5) for k in ('trees','lamps') for p in street[k]])
        with scene(ASSETS) as glb:
            def paint(*names):
                tri = np.concatenate([t for n in names for _,t in glb.triangles(glb.nodes[n],0.)])
                return sh.union_all(sh.polygons(tri[:,:,:2]))
            self.bars = sh.STRtree(sh.get_parts(paint('Road_Frame','Width_Frame')))
            self.paint = paint('Road_Cross','Road_Yellow','Width_Cross')
        self.crossings = sh.union_all([self.paint,*[local(p) for _,p in gis['pd']],
                                       *[sh.Polygon(s['loop']) for s in street['traffic']['crossings']]])
        self.people = sh.STRtree([sh.LineString(np.array(p['points'])[:,:2])
                                 for p in load(WEB/'overview-person-paths.json')['paths']])
        traffic = load(WEB/'overview-car-paths.json')['paths']
        self.ids = [p['id'] for p in traffic]
        omitted=load(ROOT/'overview-streets.json')['eightGilReview']['heldStopBarsFor100080']
        self.held=sh.union_all([sh.box(*row['boundsLocal']) for row in omitted])
        pairs=load(WEB/'commute-paths.json')
        buses={leg['id'] for pair in pairs['routes']+pairs['sharedReturns']
               if pair['bus'] for leg in pair['legs']}
        self.traffic = sh.STRtree([sh.union_all(envelopes(np.array(p['points'])[:,:2],BUS if p['bus'] or p['id'] in buses else CAR)) for p in traffic])


def bounds(xy,d):
    # player.js steering uses the secant at d±0.55 m. Between consecutive
    # breakpoints of the two translated polylines its vector is affine.
    # In the forward half-plane its extreme angles are at the endpoints.
    # Enclose each corner's rotational chord in the swept segment box.
    knots = np.unique(np.clip(np.r_[d,d-.55,d+.55],0,d[-1]))
    def point(q):
        return np.column_stack([np.interp(q,d,p) for p in xy.T])
    vectors = point(knots+.55)-point(knots-.55)
    vectors /= np.linalg.norm(vectors,axis=1)[:,None]
    _,unit,_ = headings(xy)
    delta = np.zeros(len(unit))
    for side in ('left','right'):
        ix = np.clip(np.searchsorted(d,knots,side)-1,0,len(unit)-1)
        np.maximum.at(delta,ix,np.linalg.norm(unit[ix]-vectors,axis=1))
    assert delta.max()<.05
    growth = PADDING+delta*np.hypot(*CAR)*.5
    front = unit*(CAR[0]*.5+growth)[:,None]
    across = unit[:,::-1]*[1,-1]*(CAR[1]*.5+growth)[:,None]
    start,end = xy[:-1]-front,xy[1:]+front
    return sh.polygons(np.stack((start+across,end+across,end-across,start-across),axis=1)),degrees(2*np.arcsin(delta.max()*.5))


def assemble():
    c = Context()
    paths,records = zip(*(geometry(c,case) for case in CASES))
    assert len(paths)==len(set(p['id'] for p in paths))
    data = (json.dumps(dict(paths=paths),ensure_ascii=False,separators=(',',':'))+'\n').encode()
    refs = [ROOT/p for p in ('markings.py','traffic_signals.py','signal-review.json','overview-streets.json',
                            'overview_traffic.py','road_audit.py','contact_audit.py')]
    refs += [ASSETS/'Gwacheon.glb', ASSETS/'map.json', ASSETS/'walk.json', SRC/'street.json',
             SRC/'river-corridor.wkb', BRIDGE]
    refs += [WEB/p for p in ('traffic-signals.json','overview-car-paths.json','commute-paths.json',
                            'overview-person-paths.json')]
    report = dict(crs='EPSG:5186',originEN=ORIGIN,datumM=55,estimate=True,realTime=False,
                  sources=c.sources,inputs={str(p.relative_to(SITE)):digest(p) for p in refs},
                  output=dict(path=str(OUT.relative_to(SITE)),sha256=hashlib.sha256(data).hexdigest()),
                  vehicleM=CAR,paddingM=PADDING,steeringSecantHalfM=.55,
                  exclusions=c.exclude,records=records,
                  scope='지상 승용차 한 대의 분리 시연용. 정류소와 시 발표 자료의 대조는 turn-evidence-v43.md에 기록했다.',
                  directions={'J27-R':'과천 3·5번 036→116 순서에 근거한 추정',
                              'J27-L':'과천 3·5번 125→061 순서에 근거한 추정',
                              'J27-L2':'과천 7번 084→131 순서에 근거한 추정. 인접 J26과 구분 필요',
                              'J06-L':'2024-01-31 시 발표의 북행 지식산업단지 방면 좌회전차로. 증설 완료 여부 미확인',
                              'J22/J24':'실폭도로와 표시 형상 기반 검토 전용. 해당 방향 회전의 외부 근거 미확인'},
                  controls=[
                      '주소 도로축의 진입·진출 각 18~36m 지점에서 방향을 구하고 기존 도색의 우측 차로 간격을 적용했다. 차체는 길이 4.6m 폭 1.86m의 승용차이며 버스는 검증 대상이 아니다.',
                      '회전 반경·차로·표시 위치·방향별 허용 여부와 현시는 실측하지 않았다. 접근 신호 ID와 phase는 기존 모형의 접근 방향이며 좌·우회전 허용을 뜻하지 않는다.',
                      '실폭도로 TL_SPRD_RW 및 GLB Roads·RoadWidths 내부에서 차체 전체와 사방 여유, 차체 회전까지 검사했다. 시 RDL_RDAR_AS 자료의 일치율을 별도로 집계했다.',
                      '도색 정지선과 횡단보도 앞 정차 위치를 검증했다. 횡단보도 통과 중에는 보행과 일반 차량을 함께 재생하지 않는다. 보행 현시와 분리해야 하며 conflicts는 단독 시연에 필요한 기존 차량 경로의 공간 중첩 목록이다.',
                      '거리 단위는 첫 점부터 동·북 좌표의 누적 평면 m이다. stop은 차체 중심이 설 거리다. 표고는 GLB 상단으로부터 보간했으며 웹 차량의 표시용 높이 0.014m는 별도로 더한다.',
                      'wheelProbeRangeM은 표시용 14mm와 앞뒤 ±1.38m 표고 경사, 횡단 경사 보정 0을 적용한 차체의 좌우 ±0.77m 네 지점에서 추정한 노면 상대 높이다. 실제 타이어 위치는 아니다. J22는 최대 약 16cm 차이로 접지도 보류한다.',
                      'reviewOnly는 외부 회전 근거 부족으로 판독을 보류한 형태 시안이다. J13은 실폭도로, J14는 우회전 정지선부터 곡선 시작까지의 직선 여유, J06 우회전은 차체 통과 조건으로 보류했다.'])
    return data,(json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode()


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--check',action='store_true')
    args = cli.parse_args()
    data,report = assemble()
    for path,payload in ((OUT,data),(REPORT,report)):
        if args.check:
            if path.read_bytes()!=payload:
                raise SystemExit('Stale '+str(path))
        else:
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(payload)
