"""Illustrative pedestrian paths in the 3D overview, independent of user routing.

From the repository root:
packages/gis/.venv/bin/python -B packages/gis/overview_pedestrians.py [--check]
"""
import argparse
from collections import Counter
import hashlib
import json
import math

import numpy as np
import shapely as sh
from shapely.affinity import translate

from contact_audit import Surface
from overview_streets import bridge_projection, BRIDGE, APPROACH
from river_plan import LINES
from road_audit import digest, load, official, ORIGIN, scene
from walk import assets, root, src, polygon, read, polygons

WEB = root.parents[1]/'apps/web'
OUT = WEB/'overview-person-paths.json'
REPORT = root/'overview-pedestrians.json'
KINDS = ('sidewalk', 'stream', 'garden', 'apron')
PAVING = {
    'sidewalk': ('Road_Paving',),
    'stream': ('River_Sand',),
    'garden': ('GardenGround_Walk','GardenGround_Sand','GardenGround_Plaza',
               'GardenGround_Curb','GardenGround_Concrete','GardenGround_Earth'),
    'apron': ('Garden_Walk',),
}


def local(geometry):
    return translate(geometry, -ORIGIN[0], -ORIGIN[1])


def forbidden_cells(walk):
    # Whole, closed 1 m cells, not samples at cell centres. Even a point
    # touching the corner of a zero/road cell must cause a rejection.
    x0,y0,x1,y1 = walk['bounds']
    grid = np.fromfile(assets/'walk-grid.bin',dtype=np.uint8).reshape(y1-y0,x1-x0)
    blocked = (grid==0) | (grid==48)
    edges = np.diff(np.pad(blocked.astype(np.int8),((0,0),(1,1))),axis=1)
    y,left = np.where(edges==1)
    end_y,right = np.where(edges==-1)
    assert np.array_equal(y,end_y)
    mask = sh.union_all(sh.box(x0+left,y0+y,x0+right,y0+y+1))
    assert mask.is_valid and mask.area==np.count_nonzero(blocked)
    return mask


def collect():
    gis = official()
    walk = load(assets/'walk.json')
    city = load(assets/'map.json')
    assert tuple(city['origin'])==ORIGIN and city['crs']=='EPSG:5186'
    assert walk['datumM']==city['terrain']['datumM']==55
    assert len(city['buildings'])==435
    street = read('street.json')
    overlays = {o['name']:o for o in street['overlays']}
    gardens = read('gardens.json')
    assert gardens['summary']==city['publicRealm']['gardens']
    zones = {k:sh.from_geojson(v) for k,v in gardens['regions'].items()}
    # River deck exclusions include the whole city road network, published
    # width supplements, and the old flat cover. Also exclude both sets of
    # crossing records and the standalone deck and approach polygons.
    road = sh.from_wkb((src/'river-bridges.wkb').read_bytes())
    guard = sh.union_all([road, local(bridge_projection()), local(gis['cars']),
                          local(gis['median']), zones['drive'],
                          *(local(g) for _,g in gis['overpass']+gis['pd']),
                          *(sh.Polygon(e['loop']) for e in street['traffic']['crossings'])])
    walls = [sh.Polygon(np.array(r).reshape(-1,2)) for r in walk['walls'][:-1]]
    cut = len(walls)-walk['riverWallCount']
    blocks = sh.symmetric_difference_all(walls[:cut]).union(sh.symmetric_difference_all(walls[cut:]))
    buildings = local(gis['build'])
    fixtures = sh.union_all([sh.Point(x,y).buffer(r+.6,quad_segs=8) for x,y,r in walk['poles']])
    grid = forbidden_cells(walk)
    excluded = sh.union_all([guard.buffer(.68,quad_segs=4),fixtures,
                             blocks.buffer(.42,quad_segs=4),buildings.buffer(.75,quad_segs=4)])
    surfaces = {
        'sidewalk': polygon(overlays['Road_Paving']).intersection(local(gis['walk'])),
        'stream': polygon(overlays['River_Sand']),
        'garden': sh.union_all([zones[k] for k in ('walk','deck','trail','plaza')]),
        'apron': polygon(overlays['Garden_Walk']).difference(sh.union_all(list(zones.values()))),
    }
    # Clip after smoothing. Never round an accepted bend into a blocked area.
    safe = {k:g.buffer(-.31,quad_segs=4).difference(excluded).difference(grid)
            for k,g in surfaces.items()}
    assert all(g.is_valid for g in safe.values())
    limits = dict(carriageways=guard,buildings=buildings,walls=blocks,fixtureMargins=fixtures,grid=grid)
    return gis['sources'],safe,limits


def traces(kind):
    # Reuse the two existing plans and the stream guide/section. The street
    # apron is an estimated modelled path, never a measured sidewalk.
    if kind=='garden':
        for name in ('grandrev','lecento'):
            doc = load(root/(name+'-garden.json'))
            for path in doc['paths']:
                if path['kind'] in ('walk','trail'):
                    yield sh.LineString(path['line'])
    if kind=='stream':
        for name,line in LINES.items():
            # Midway between the 3.75 m and 6.35 m edges in river_plan.bands.
            yield line.offset_curve(5.05)
            if name=='jebiul':
                yield line.offset_curve(-5.05)


def smooth(line):
    xy = sh.get_coordinates(line.simplify(.12))
    if len(xy)<2:
        return
    vec = np.diff(xy,axis=0)
    vec /= np.linalg.norm(vec,axis=1)[:,None]
    dots = np.sum(vec[1:]*vec[:-1],axis=1)
    # Split end caps and abrupt turns before smoothing in metre space.
    ends = [0,*(np.where(dots<.68)[0]+1),len(xy)-1]
    for i,j in zip(ends,ends[1:]):
        part = sh.LineString(xy[i:j+1])
        if part.length<20:
            continue
        count = math.ceil(part.length/1.45)
        pts = sh.get_coordinates(sh.line_interpolate_point(part,np.linspace(0,part.length,count+1)))
        for _ in range(3):
            pts[1:-1] = .25*(pts[:-2]+2*pts[1:-1]+pts[2:])
        yield sh.LineString(pts).simplify(.055)


def candidates(kind,region):
    pieces = sh.get_parts(region.buffer(-.05,quad_segs=2))
    index = sh.STRtree(pieces)
    paths = list(traces(kind))
    if kind!='garden':
        # Inset the rendered paved area. The safety region already starts
        # at least .31 m inside the edge. No new road or walk is generated.
        for inner in (.52,.25):
            for part in polygons(region.buffer(-inner,quad_segs=3)):
                for ring in (part.exterior,*part.interiors):
                    if ring.length>=20:
                        paths.append(sh.LineString(ring.coords))
    for path in paths:
        for line in smooth(path):
            for i in sorted(index.query(line,predicate='intersects')):
                for seg in sh.get_parts(line.intersection(pieces[i])):
                    if seg.geom_type!='LineString' or not seg.is_simple or seg.length<20:
                        continue
                    line2 = sh.LineString(np.round(sh.get_coordinates(seg),3))
                    if np.min(np.linalg.norm(np.diff(sh.get_coordinates(line2),axis=0),axis=1))>.12:
                        yield line2


def elevation(line,surface):
    # Preserve each horizontal corner. Add points where linear interpolation
    # along a long edge fails to follow the actual top surface of the GLB.
    xy = np.round(sh.get_coordinates(line.segmentize(3.)),3)
    for _ in range(6):
        z = np.round(surface.heights(xy),3)
        if not np.isfinite(z).all():
            return
        length = np.linalg.norm(np.diff(xy,axis=0),axis=1)
        if np.max(np.abs(np.diff(z))/length)>.19:
            return
        spans = np.maximum(2,np.ceil(length/.12).astype(int))
        at = np.repeat(np.arange(len(length)),spans)
        alpha = (np.arange(len(at))-np.repeat(np.cumsum(spans)-spans,spans))/spans[at]
        probes = xy[at]+alpha[:,None]*(xy[at+1]-xy[at])
        error = np.abs(surface.heights(probes)-z[at]-alpha*(z[at+1]-z[at]))
        if not np.isfinite(error).all():
            return
        if np.max(error)<.014:
            return np.column_stack((xy,z)),float(np.max(error)),len(error)
        split = np.unique(at[error>=.014])
        if min(length[split])<.22:
            return
        xy = np.insert(xy,split+1,np.round((xy[split]+xy[split+1])*.5,3),axis=0)


def choose(safe):
    selected,records,lines = [],[],[]
    with scene(assets) as glb:
        surface = Surface(glb)
    for kind in KINDS:
        sh.prepare(safe[kind])
        options = sorted(candidates(kind,safe[kind]),key=lambda g:(-g.length,g.bounds))
        for seg in options:
            if len(lines)>=180:
                break
            if any(seg.dwithin(other,4.1) for other in lines):
                continue
            result = elevation(seg,surface)
            if result is None:
                continue
            points,error,samples = result
            line = sh.LineString(points[:,:2])
            if not safe[kind].contains(line) or line.is_ring or not line.is_simple:
                continue
            delta = np.diff(points,axis=0)
            ds = np.linalg.norm(delta[:,:2],axis=1)
            unit = delta[:,:2]/ds[:,None]
            cosine = np.sum(unit[1:]*unit[:-1],axis=1)
            turn = np.degrees(np.arccos(np.clip(cosine.min(),-1,1)))
            if turn>24:
                continue
            key = f'{kind}-{len(lines)+1:03}'
            length = round(line.length,3)
            selected.append(dict(id=key,kind=kind,lengthM=length,points=points.tolist()))
            records.append(dict(id=key,lengthM=length,heightSamples=samples,maxVerticalErrorM=round(error,5),
                                maxGrade=round(float(np.max(np.abs(delta[:,2])/ds)),4),
                                maxTurnDegrees=round(float(turn),2)))
            lines.append(line)
    return selected,records,lines


def check_glb(paths,lines):
    # Test the final continuous polylines against the independent, clipped
    # Blender triangles. Allow sub-mm triangle joins (float32 coordinates).
    checks = {}
    with scene(assets) as glb:
        for kind,names in PAVING.items():
            tris = np.concatenate([t for name in names for _,t in glb.triangles(glb.nodes[name],0)])
            triangles = sh.polygons(tris[:,:,:2])
            surface = sh.union_all(triangles[sh.area(triangles)>1e-8])
            selected = [l for p,l in zip(paths,lines) if p['kind']==kind]
            sh.prepare(surface)
            missing = float(sh.length(sh.difference(selected,surface)).sum())
            assert missing<.0001 and sh.covers(surface.buffer(.0001,quad_segs=1),selected).all()
            checks[kind] = dict(meshes=list(names),count=len(selected),
                                lengthM=round(sum(l.length for l in selected),3),
                                minM=round(min(l.length for l in selected),3),
                                maxM=round(max(l.length for l in selected),3),
                                outsideM=round(missing,8))
    return checks


def generate():
    sources,safe,limits = collect()
    paths,records,lines = choose(safe)
    print('selected',len(paths),Counter(p['kind'] for p in paths),flush=True)
    assert 100<=len(paths)<=200 and all(any(p['kind']==k for p in paths) for k in KINDS)
    group = sh.MultiLineString(lines)
    assert group.is_simple
    pairs = sh.STRtree(lines).query(lines,predicate='dwithin',distance=4.)
    assert np.all(pairs[0]==pairs[1])
    for obstacle in limits.values():
        sh.prepare(obstacle)
        assert not sh.intersects(obstacle,lines).any()
    paving = check_glb(paths,lines)
    data = (json.dumps(dict(paths=paths),separators=(',',':'),allow_nan=False)+'\n').encode()
    assert len(data)<250000, len(data)
    sources_local = [src/f for f in ('street.json','gardens.json','river-bridges.wkb')]
    sources_local += [assets/f for f in ('Gwacheon.glb','map.json','walk.json','walk-grid.bin')]
    sources_local += [root/f for f in ('waterways.json','grandrev-garden.json','lecento-garden.json')]
    sources_local += [BRIDGE,APPROACH]
    counts = Counter(p['kind'] for p in paths)
    summary = dict(paths=len(lines),byKind=dict(counts),lengthM=round(group.length,3),
                   boundsLocalEN=list(group.bounds),heightSamples=sum(r['heightSamples'] for r in records),
                   maxVerticalErrorM=max(r['maxVerticalErrorM'] for r in records),
                   maxGrade=max(r['maxGrade'] for r in records),
                   maxTurnDegrees=max(r['maxTurnDegrees'] for r in records),
                   crossings={key:0 for key in limits},within4mPairs=0)
    report = dict(scope='웹 3D 전체 지도에서 보이는 가상 보행자용 개방 선분. 실제 인원·통행 가능 여부·출입구를 나타내지 않는다.',
                  crs='EPSG:5186',origin=list(ORIGIN),axis='east, north, up; metres relative to origin and datum',datumM=55,
                  sources=sources,inputs={str(f.relative_to(root.parents[1])):digest(f) for f in sources_local},
                  limits={'sidewalk':'과천시 RDL_SWAR_AS와 지도 Road_Paving에 모두 포함되는 구간.',
                          'stream':'기존 갈현천·제비울천 River_Sand 단면에서 고른 하천 산책로. 단면과 높이는 추정.',
                          'garden':'그랑레브·르센토 배치도상의 보행 축을 기존 단지 조경 포장 안으로 제한. 위치와 높이는 추정.',
                          'apron':'기존 도로변 Garden_Walk 포장 추정 구간. 현장 보도 확인 아님.'},
                  checks=['GIS 차도·실폭도로·보완 도로·단지 차량 진입로·횡단보도·고가교와 접속부 제외.',
                          '도형 435개 및 공통 보행 장애물, 가로시설과 수목을 피하고 금지 셀·차도 비용 셀의 닫힌 사각형 모서리도 제외.',
                          '도시 GLB에서 보행과 같은 레이어의 가장 높은 지면을 선택해 선형 보간 오차를 최대 12cm 간격으로 검사.',
                          '이동은 저장한 좌표를 선형으로 잇는다. 보행 시작점·길 안내·실제 통행량·교통 신호를 변경하지 않는다.'],
                  summary=summary,renderedPaving=paving,records=records,
                  output=dict(file=OUT.name,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
    print(summary,report['output'])
    return data,report


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    data,report=generate()
    if args.check:
        assert OUT.read_bytes()==data and load(REPORT)==report
    else:
        if not OUT.exists() or OUT.read_bytes()!=data:
            OUT.write_bytes(data)
        REPORT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
