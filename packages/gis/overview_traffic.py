"""Illustrative ground traffic on the existing GLB. Never adds or widens roads.

From the repository root run:
packages/gis/.venv/bin/python -B packages/gis/overview_traffic.py [--check] [--with-people]
"""
import argparse
import hashlib
import json
from math import cos, radians

import numpy as np
import shapely as sh
from shapely.affinity import translate

from contact_audit import Surface
from markings import _Road
from road_audit import ASSETS, ROOT, SRC, ORIGIN, digest, official, scene, load

SITE = ROOT.parents[1]
OUT = SITE/'apps/web/overview-car-paths.json'
REPORT = ROOT/'overview-traffic.json'
BRIDGE = SITE/'apps/blender/review-queue/infrastructure/galhyeon-whole/r1/inspection.json'
# Vehicle plans include mirrors. The runtime keeps bodies centered on the
# piecewise-linear path and steers along each segment, without spline overshoot.
CAR = (4.6, 1.86)
BUS = (10.5, 2.45)
PADDING = .16
MIN_M = 100


def local(g):
    return translate(g,-ORIGIN[0],-ORIGIN[1])


def layers():
    gis = official()
    street = load(SRC/'street.json')['traffic']
    bridge = load(BRIDGE)
    walk = load(ASSETS/'walk.json')
    info = load(ASSETS/'map.json')
    assert tuple(info['origin']) == tuple(bridge['origin']) == ORIGIN
    assert info['crs'] == bridge['crs'] == 'EPSG:5186'
    assert info['terrain']['datumM'] == walk['datumM'] == bridge['datumM'] == 55
    assert len(bridge['piers']) == 24
    with scene(ASSETS) as glb:
        def triangles(name):
            return np.concatenate([t for _,t in glb.triangles(glb.nodes[name],0.)])
        road = np.concatenate([triangles('Roads'), triangles('RoadWidths')])
        asphalt = sh.polygons(road[:,:,:2])
        asphalt = sh.union_all(asphalt[sh.area(asphalt) > 1e-9])
        # Smaller no-drive triangles stay in a tree. No rasterisation or
        # buffering an axis to stand in for actual drivable land.
        exclude = ['Width_Curb','Width_Dash','Width_Stripe','Road_Paving','Road_Concrete','Road_Curb','Road_Stripe','Road_Dash',
                   'Highway_Cover','Highway_Alu','Water']
        objects = sh.polygons(np.concatenate([triangles(n) for n in exclude])[:,:,:2])
        objects = objects[sh.area(objects)>1e-9]
        width = sh.polygons(triangles('RoadWidths')[:,:,:2])
        width = sh.union_all(width[sh.area(width)>1.e-9])
        sh.prepare(width)
        surface = Surface(glb)
    blocked = [part for k in ('build','median','walk') for part in sh.get_parts(local(gis[k]))]
    blocked.append(sh.from_wkb((SRC/'river-corridor.wkb').read_bytes()))
    blocked.extend(sh.Point(p['localXY']).buffer(max(p['shaftRadiiM'])+.3) for p in bridge['piers'])
    blocked.extend(sh.Point(x,y).buffer(r+.15) for x,y,r in walk['poles'])
    blocked.extend(sh.Point(s['x'],s['y']).buffer(.42) for s in street['sites'])
    # Test the collision polygons as well as the original building layer.
    # The final walk ring is the outside map boundary.
    blocked.extend(sh.Polygon(np.reshape(v,(-1,2))) for v in walk['walls'][:-1])
    blocked.extend(sh.Point(x,y).buffer(.35) for x,y,_,_ in walk['gardenTrees'])
    deny = sh.STRtree([*objects,*blocked])
    sh.prepare(asphalt)
    signals = []
    for site in street['sites']:
        for head in site['heads']:
            if head['type']=='vehicle' and head['state']=='red':
                rad = radians(head['facing'])
                signals.append(([site['x'],site['y']],[np.sin(rad),np.cos(rad)]))
    return gis,asphalt,deny,surface,signals,exclude,width


def centres(axis,shift):
    # GEOS preserves input direction for both signed offsets. The reverse
    # direction is explicitly reversed so traffic stays to the right.
    for offset in sh.get_parts(axis.offset_curve(-shift)):
        if shift<0:
            offset = offset.reverse()
        if offset.length<MIN_M:
            continue
        n = int(np.ceil(offset.length))
        xy = sh.get_coordinates(sh.line_interpolate_point(offset,np.linspace(0,offset.length,n+1)))
        # About 4m of smoothing on each side of a bend. Endpoints are kept
        # away from clipped terminals. All smoothed positions are checked.
        kernel = np.hanning(13)
        kernel /= kernel.sum()
        mid = np.column_stack([np.convolve(a,kernel,'valid') for a in xy.T])
        mid = np.round(mid[::3],3)
        if len(mid)>2:
            yield mid


def headings(xy):
    d = np.diff(xy,axis=0)
    lengths = np.linalg.norm(d,axis=1)
    unit = d/np.maximum(.001,lengths[:,None])
    turn = np.linalg.norm(np.diff(unit,axis=0),axis=1)
    return lengths,unit,np.maximum(np.r_[0,turn],np.r_[turn,0])


def envelopes(xy,size):
    # The box spans the complete continuous motion from vertex to vertex.
    # At either end it also covers the rotation into the next segment:
    # chord length on a unit circle × vehicle half diagonal.
    _,unit,turn = headings(xy)
    margin = PADDING + turn*np.hypot(*size)*.5
    front = unit*(size[0]*.5+margin)[:,None]
    across = unit[:,::-1]*[1,-1]*(size[1]*.5+margin)[:,None]
    start,end = xy[:-1]-front,xy[1:]+front
    return sh.polygons(np.stack((start+across,end+across,end-across,start-across),axis=1))


def candidates(gis,signals):
    for r,line in sorted(gis['rn'],key=lambda item:(-item[0].ROAD_BT,item[0].RDS_MAN_NO)):
        if r.ROAD_BT<9 or r.RDS_MAN_NO in (1511,1591):
            continue
        axis = local(line)
        layout = _Road(axis,r.ROAD_BT,r.RN)
        # Reuse the same nominal centre/median and dashed spacing as the
        # existing street model. The offsets describe animation, not lanes.
        for lane in range(layout.lanes):
            shift = layout.median+(lane+.5)*layout.spacing
            for direction in (1,-1):
                for xy in centres(axis,shift*direction):
                    lengths,unit,turn = headings(xy)
                    ok = (turn<.135)&(lengths>2.65)&(lengths<3.1)
                    centre = (xy[1:]+xy[:-1])*.5
                    axisAt = sh.line_interpolate_point(axis,sh.line_locate_point(axis,sh.points(centre)))
                    right = unit[:,::-1]*[1,-1]
                    offset = np.sum((centre-sh.get_coordinates(axisAt))*right,axis=1)
                    ok &= (offset>1.25)&(np.abs(offset-shift)<.55)
                    # Omit approaches facing static red vehicle heads. Don't
                    # infer any permission to turn or connect roads here.
                    for site,outward in signals:
                        facing = unit@outward < -cos(radians(37))
                        ok &= ~(facing & (np.linalg.norm(centre-site,axis=1)<35))
                    yield r,shift*direction,xy,ok


def runs(valid,lengths):
    edges = np.flatnonzero(np.diff(np.r_[False,valid,False])).reshape(-1,2)
    for i,j in edges:
        if lengths[i:j].sum()>=MIN_M:
            yield i,j


def collision(boxes,asphalt,deny,occupied):
    free = sh.contains_properly(asphalt,boxes)
    indices,_ = deny.query(boxes,predicate='intersects')
    free[indices] = False
    for earlier in occupied:
        free &= ~sh.intersects(earlier,boxes)
    return free


def pack_section(section,surface):
    # Keep small azimuth changes at the original stations, including every
    # curve. Simplify straight grades only, then recheck the swept rectangles.
    z = np.round(surface.heights(section),3)
    xyz = np.column_stack([section,z])
    keep = np.ones(len(xyz),dtype=bool)
    mid = (xyz[2:]+xyz[:-2])*.5
    delta = abs(mid-xyz[1:-1])
    keep[1:-1:2] = ~np.all(delta[::2] <= [.001,.001,.004],axis=1)
    xyz = xyz[keep]
    for cycle in range(3):
        a,b = xyz[:-1],xyz[1:]
        probes = np.linspace(a,b,13)
        ground = surface.heights(probes[:,:,:2].reshape(-1,2)).reshape(13,-1)
        err = abs(ground-probes[:,:,2])
        needs = err.max(axis=0)>.016
        if not needs.any() or cycle==2:
            return xyz,float(err.max()),int(err.size)
        midpoint = np.round(probes[6,needs,:2],3)
        new = np.column_stack([midpoint,np.round(surface.heights(midpoint),3)])
        xyz = np.insert(xyz,np.flatnonzero(needs)+1,new,axis=0)


def validate(paths,gis):
    """Post-smoothing orientation and distance checks on the runtime samples."""
    axes = {rec.RDS_MAN_NO:local(g) for rec,g in gis['rn']}
    assert len(paths)==len(set(p['id'] for p in paths)) and all(p['roadID'] not in (1511,1591) for p in paths)
    min_right,max_heading = np.inf,0.
    for path in paths:
        xy = np.array(path['points'])[:,:2]
        axis = axes[path['roadID']]
        lengths,unit,turn = headings(xy)
        assert lengths.min()>.1 and sh.LineString(xy).is_simple, path['id']
        probes = np.linspace(xy[:-1],xy[1:],5)
        stations = sh.line_locate_point(axis,sh.points(probes.reshape(-1,2)))
        centre = sh.get_coordinates(sh.line_interpolate_point(axis,stations)).reshape(probes.shape)
        right = np.sum((probes-centre)*unit[None,:,::-1]*[1,-1],axis=2)
        assert right.min()>1.25, path['id']
        min_right = min(min_right,right.min())
        max_heading = max(max_heading,np.rad2deg(2*np.arcsin(.5*turn.max())))
    assert max_heading<8
    return dict(minRightM=round(float(min_right),4),maxHeadingStepDeg=round(float(max_heading),4))


def verify_pedestrians(paths):
    """Compare swept bodies against the independently exported walk cycles."""
    source = OUT.with_name('overview-person-paths.json')
    people = load(source)['paths']
    index = sh.STRtree([sh.LineString(np.array(p['points'])[:,:2]) for p in people])
    bounds = [envelopes(np.array(p['points'])[:,:2],BUS if p['bus'] else CAR) for p in paths]
    ids,gaps = index.query_nearest(np.concatenate(bounds),return_distance=True)
    assert len(np.unique(ids[0]))==sum(len(group) for group in bounds)
    assert gaps.min()>.55, 'Pedestrian enters a vehicle corridor'
    print(dict(pedestrianPaths=len(people),minimumPathGapM=round(float(gaps.min()),4),
               pedestrianSHA256=digest(source)))


def assemble():
    gis,asphalt,deny,surface,signals,exclude,width = layers()
    choices = []
    for r,shift,xy,ok in candidates(gis,signals):
        ok &= collision(envelopes(xy,CAR),asphalt,deny,[])
        lengths = headings(xy)[0]
        # Steep local changes should only interrupt their own stretch.
        z = surface.heights(xy)
        ok &= abs(np.diff(z)) < .084*lengths
        for i,j in runs(ok,lengths):
            choices.append((r,shift,xy[i:j+1],lengths[i:j].sum()))
    # Keep continuous arterial routes first. Cut lower-priority routes at
    # overlaps so independent animation clocks cannot collide in junctions.
    choices.sort(key=lambda a: (-(a[0].ROAD_BT>=20),-a[3],a[0].RDS_MAN_NO,a[1]))
    occupied,paths,stats = [],[],[]
    registered = local(gis['cars'])
    for r,shift,xy,_ in choices:
        possible = collision(envelopes(xy,CAR),asphalt,deny,occupied)
        for i,j in runs(possible,headings(xy)[0]):
            xyz,error,samples = pack_section(xy[i:j+1],surface)
            if not error < .022:
                continue
            section = xyz[:,:2]
            z = xyz[:,2]
            lengths,unit,turn = headings(section)
            if not np.isfinite(z).all() or (np.abs(np.diff(z))/lengths).max()>.09:
                continue
            metres = lengths.sum()
            # A folded address axis may revisit the same street.
            if metres<MIN_M or np.linalg.norm(section[-1]-section[0]) < .78*metres:
                continue
            bus = r.ROAD_BT>=20 and metres>175 and turn.max()<.066
            if bus:
                bus = collision(envelopes(section,BUS),asphalt,deny,occupied).all()
            boxes = envelopes(section,BUS if bus else CAR)
            if not collision(boxes,asphalt,deny,occupied).all():
                continue
            body = sh.union_all(boxes)
            sh.prepare(body)
            occupied.append(body)
            ident = f'R{r.RDS_MAN_NO}-{len(paths)+1}'
            paths.append(dict(id=ident,road=r.RN,roadID=r.RDS_MAN_NO,bus=bool(bus),
                              width=bool(width.intersects(body)),lengthM=round(metres,3),points=xyz.tolist()))
            axis = sh.LineString(section)
            stats.append(dict(id=ident,offsetM=round(shift,3),gradeMax=round(float((np.abs(np.diff(z))/lengths).max()),5),
                              maxVerticalErrorM=round(float(error),4),checkSamples=samples,
                              cityCarriagewayOverlapM=round(axis.intersection(registered).length,2),
                              sweptM2=round(body.area,2)))
    assert all(not a.intersects(b) for i,a in enumerate(occupied) for b in occupied[:i])
    payload=(json.dumps(dict(paths=paths),ensure_ascii=False,separators=(',',':'))+'\n').encode()
    refs = [ASSETS/'Gwacheon.glb',ASSETS/'walk.json',ASSETS/'map.json',SRC/'street.json',
            SRC/'river-corridor.wkb',BRIDGE,ROOT/'markings.py',ROOT/'contact_audit.py']
    assert len(payload)<300*1024
    report = dict(
        source=gis['sources'],inputs={str(p.relative_to(SITE)):digest(p) for p in refs},
        crs='EPSG:5186',originEN=ORIGIN,datumM=55,estimate=True,realTime=False,
        summary=dict(paths=len(paths),roadIDs=len({r['roadID'] for r in paths}),
                     roadNames=len({r['road'] for r in paths}),**validate(paths,gis),
                     heightSamples=sum(r['checkSamples'] for r in stats),
                     routePairChecks=len(paths)*(len(paths)-1)//2,
                     metres=round(sum(r['lengthM'] for r in paths),2),busEligible=sum(r['bus'] for r in paths),
                     widthPaths=sum(r['width'] for r in paths),
                     vehicleM=CAR,busM=BUS,paddingM=PADDING,redVehicleHeads=len(signals),
                     maxVerticalErrorM=max(r['maxVerticalErrorM'] for r in stats),bytes=len(payload)),
        runtime=dict(coordinates='지역 미터 동, 북, 지면 표고(절대 표고에서 55m 차감)',direction='기록 순서대로 한쪽 방향으로만 진행',
                     notes='경로 간 차량 이동면의 독립성만 검사했다. 같은 경로 안에서는 재생기가 차간 거리를 유지한다. 전체 길이는 복수 차로와 양방향을 각각 합한 값이다.'),
        controls=['새주소 도로명 중심선의 방향과 도로별 추정 차선 위치를 사용했다. 두 진행 방향 모두 우측이다.',
                  '내보낸 GLB Roads와 RoadWidths 지상 차도면 안에 전 차체가 드는 구간만 남겼다. 도로별 공시 폭으로 보완한 면에 걸치면 width=true이다. 고가도로 위와 회전·입체교차 연결은 제외했다.',
                  '시 차도면은 현행 도형과 시점 차이가 있어 중심 경로의 겹친 길이만 비교했다. 모델 지상 도로에는 실폭도로와 GIS 도로 보완 자료가 포함된다.',
                  '보도·연석·차선·중앙분리대·건물·하천 구역·가로 시설·갈현고가교 교각 및 다른 경로의 차체 이동 구역을 제외했다. 정적 적색등을 향하는 35m 이내 접근부도 제외했다.',
                  '차량 위치는 직선 보간하며 길이와 폭, 차체 회전 여유를 연속 이동 영역에 반영했다. 각 선분에서 높이 13지점을 대조했다.',
                  '차량·버스는 시각화 예시다. 개통·실제 통행, 신호 연동, 차선 수, 운행 노선 및 교통량을 확인한 자료가 아니다.'],
        blockedMeshes=exclude,output=str(OUT.relative_to(SITE)),sha256=hashlib.sha256(payload).hexdigest(),routes=stats)
    return payload,(json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode()


if __name__ == '__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--check',action='store_true')
    p.add_argument('--with-people',action='store_true')
    args=p.parse_args()
    data,report=assemble()
    print(json.loads(report)['summary'])
    if args.with_people:
        verify_pedestrians(json.loads(data)['paths'])
    if args.check:
        assert data==OUT.read_bytes() and report==REPORT.read_bytes()
    else:
        if not OUT.exists() or OUT.read_bytes()!=data:
            OUT.write_bytes(data)
        REPORT.write_bytes(report)
