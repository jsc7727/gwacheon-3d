"""Read-only municipal/GLB geometry audit for the two local bus journeys."""
import json
from hashlib import sha256
import numpy as np
import shapely as sh
from overview_traffic import SITE,ROOT,ORIGIN,ASSETS,SRC,BRIDGE,local,official,load,scene,digest,headings,envelopes,pack_section,BUS,CAR
from contact_audit import Surface
from walk import polygon

WEB=SITE/'apps/web'
source=load(WEB/'overview-buses.json')
signals=load(WEB/'traffic-signals.json')
city=official()
axis=next(local(g) for r,g in city['rn'] if r.RDS_MAN_NO==199)
street=load(SRC/'street.json')
walk=load(ASSETS/'walk.json')
meshes={m['name']:polygon(m) for m in load(SRC/'meshes.json')+street['overlays'] if m['name']in ('Roads','RoadWidths','Road_Paving','Road_Concrete','Road_Curb','Road_Stripe','Road_Dash','Water')}
obstacles={
 'paving':meshes['Road_Paving'],
 'median':meshes['Road_Concrete']|local(city['median']),
 'build':local(city['build']),
 'curb':meshes['Road_Curb'],
 'river':sh.from_wkb((SRC/'river-corridor.wkb').read_bytes()),
 'piers':sh.union_all([sh.Point(p['localXY']).buffer(max(p['shaftRadiiM'])+.3)for p in load(BRIDGE)['piers']]),
 'signals':sh.union_all([sh.Point(s['x'],s['y']).buffer(.42)for s in street['traffic']['sites']]),
 'poles':sh.union_all([sh.Point(x,y).buffer(r+.15)for x,y,r in walk['poles']]),
 'build2':sh.union_all([sh.Polygon(np.array(a).reshape(-1,2))for a in walk['walls'][:-1]])
}
asphalt=meshes['Roads']|meshes['RoadWidths']
registered=local(city['cars'])
paths=load(WEB/'overview-car-paths.json')['paths']
vehicles={p['id']:sh.union_all(envelopes(np.asarray(p['points'])[:,:2],BUS if p['bus']else CAR)) for p in paths}
people=sh.union_all([sh.LineString(np.array(p['points'])[:,:2])for p in load(WEB/'overview-person-paths.json')['paths']])
for o in [asphalt,registered,people,*obstacles.values(),*vehicles.values()]:sh.prepare(o)


def section(s):
 a=np.arange(-14,15)
 u=np.exp(-.5*(a/5)**2);u/=u.sum()
 c=sh.get_coordinates(sh.line_interpolate_point(axis,(s[:,None]+a).ravel())).reshape(-1,len(a),2)
 xy=(c*u[None,:,None]).sum(axis=1)
 normal=np.sum(c*(u*a)[None,:,None],axis=1)[:,::-1]*[1,-1]
 return xy,normal/np.linalg.norm(normal,axis=1)[:,None]



def build_xy(a,b):
    start=axis.project(sh.Point(a))-3.8
    end=axis.project(sh.Point(b))-3.8
    s=np.linspace(start,end,round(abs(end-start)/1.5)+1)
    c,n=section(s)
    def ease(t):
        t=np.clip(t,0,1)
        return t*t*(3-2*t)
    # A smooth trial path in the free outer pavement band. Check every
    # expanded body rectangle against both mapped road extents below.
    shift=17.1+.34*ease((s-660)/52)-1.06*ease((s-746)/43)
    return s,c+(n*shift[:,None])

def service():
    route=next(r for r in source['routes'] if r['id']=='220000012')
    assert route['seq'][:2]==[1,2] and route['stops'][:2]==['220000092','220000028']
    waiting=[[-236.5,-425.5],[-110.5,1.5]]
    stations,xy=build_xy(*waiting)
    with scene(ASSETS) as model:
        # The former flat highway cover is not the through surface underneath.
        from types import SimpleNamespace
        surface=Surface(SimpleNamespace(nodes={k:n for k,n in model.nodes.items() if not k.startswith('Highway_')},
                                        triangles=model.triangles))
        def ground(k):
            triangles=np.concatenate([t for _,t in model.triangles(model.nodes[k],0)])
            p=sh.polygons(triangles[:,:,:2])
            return sh.union_all(p[sh.area(p)>1e-9])
        street=ground('Roads')
        sidewalk=ground('Road_Paving')
    points,error,samples=pack_section(xy,surface)
    path=sh.LineString(points[:,:2])
    cells=envelopes(points[:,:2],BUS)
    swept=sh.union_all(cells)
    assert street.contains_properly(swept) and registered.contains_properly(swept)
    gaps={k:round(g.distance(swept),5)for k,g in {**obstacles,'stripe':meshes['Road_Stripe'],'dash':meshes['Road_Dash']}.items()}
    assert min(gaps.values())>0 and people.distance(swept)>.55,gaps
    assert all(swept.disjoint(h) for h in vehicles.values())
    lengths,unit,turn=headings(points[:,:2])
    grade=max(abs(np.diff(points[:,2]))/lengths)
    assert grade<.11 and turn.max()<.066 and error<.022,(grade,turn.max(),error)
    grid=np.frombuffer((ASSETS/'walk-grid.bin').read_bytes(),np.uint8).reshape(1550,1700)
    stops=[]
    for i,(e,n) in enumerate(waiting):
        at=path.length if i else 0.
        pin=next(s for s in source['stops'] if s['id']==route['stops'][i])
        pt=sh.Point(e,n)
        assert sidewalk.contains(pt) and local(city['walk']).contains(pt)
        assert grid[int(n+800),int(e+850)]==1
        assert pt.distance(sh.Point(pin['x'],pin['y']))<1.7
        k=-1 if i else 0
        door=points[k,:2]+3.8*unit[k]+unit[k,::-1]*[1.22,-1.22]
        assert np.linalg.norm(door-[e,n])<2.4
        heights=surface.heights(np.array([[e,n],door]))
        stops.append(dict(id=pin['id'],ars=pin['ars'],name=pin['name'],seq=route['seq'][i],at=at,
                        wait=[e,n,float(heights[0])],door=[*door,float(heights[1])]))
    # Project the already reviewed same-direction stop bar on the adjacent
    # simulated lane onto this route. No real traffic-controller feed.
    nearby='R199-75'
    light=next(k for k in signals['stops'][nearby] if k['junction']=='J07')
    other=sh.LineString(np.asarray(next(r['points']for r in paths if r['id']==nearby))[:,:2])
    at=path.project(other.interpolate(light['at']))-BUS[0]/2-.65
    assert 280<at<390
    obj=dict(id='GBIS6-demo',routeId=route['id'],routeNo=route['no'],stops=stops,points=points.tolist(),
             signal=dict(junction='J07',phase=light['phase'],at=round(float(at),4),simulated=True))
    content=json.dumps(obj,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n'
    inputs=[WEB/'overview-buses.json',ROOT/'overview-buses.json',WEB/'overview-car-paths.json',WEB/'overview-person-paths.json',
            WEB/'traffic-signals.json',ASSETS/'Gwacheon.glb',ASSETS/'walk-grid.bin',ASSETS/'walk.json',BRIDGE,
            SRC/'meshes.json',SRC/'street.json',SRC/'river-corridor.wkb']
    report=dict(source=load(ROOT/'overview-buses.json')['sources'],municipal=city['sources'],
        sha256=sha256(content.encode()).hexdigest(),inputHashes={str(k.relative_to(SITE)):digest(k)for k in inputs},
        crs='EPSG:5186',origin=ORIGIN,datumM=55,metres=path.length,stops=stops,signal=obj['signal'],
        minBodyGapM=gaps,vehiclePaths=len(vehicles),minVehicleGapM=min(q.distance(swept)for q in vehicles.values()),
        minPedestrianGapM=people.distance(swept),maxGrade=grade,maximumHeightErrorM=error,heightSamples=samples,
        notes=[
            'GBIS 6번 220000012의 과천린파밀리에→과천지식정보타운 순번 1·2만 쓴 아침 장면 예시다. 시간표, 배차, 실제 차선·운행기록과 무관하다.',
            '보도 근처 기존 모델의 국소 경사 최대 약 10.8%는 실제 도로 종단이나 일반 차량 경로의 9% 조건으로 보증하지 않는다. 지점은 동·북·위 지역 m다. 실제 정류소 등록점은 이동하지 않고 보도 위 1m 격자 대기 위치를 따로 두었다. 차문과 대기 지점을 잇는 통행로는 설정하지 않는다.',
            '과천대로 199의 진행 방향을 따라 측방 여유를 보간했다. 버스 차체와 회전 여유분까지 과천시 RDL_RDAR_AS 및 GLB Roads 안에 있는지 확인했다. J07은 기존 모의 정지선을 참조했다.',
            '고가교 평면 덮개는 사용하지 않고 실제 지상 포장과 교각의 평면 이격을 검사했다. 저녁 60→61은 기존 R199-58 이동 영역과 겹쳐 차량 경로에서 제외했다.'])
    return content,json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n'

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    for file,text in zip([WEB/'transit/service.json',ROOT/'transit-review.json'],service()):
        if args.check:assert file.read_text()==text,file
        else:file.write_text(text)
        print(file.name,len(text))
