"""Web overview only: GIS interior edge distances and registered crossing areas.

Run packages/gis/.venv/bin/python -B packages/gis/overview_streets.py [--check].
The source GIS, shared models and walking surfaces are read-only here.
"""
import argparse
import hashlib
import json
import mmap
import struct
import zlib

import numpy as np
import shapely as sh
from shapely.affinity import translate

from road_audit import (ASSETS, BOUNDS, ORIGIN, ROOT, SRC, WINDOW, area, digest,
                        exported, footprint, load, official, polygon_parts)
from test_studies import Scene

WEB = ROOT.parents[1]/'apps/web'
PNG = WEB/'overview-streets.png'
REPORT = ROOT/'overview-streets.json'
INFRA = WEB.parent/'blender/review-queue/infrastructure'
BRIDGE = INFRA/'galhyeon-whole/r1/Galhyeon-A1-A2.glb'
APPROACH = INFRA/'galhyeon-approach/r1/geometry.json'
SIZE = 2048
EAST = ORIGIN[0] + np.arange(SIZE) + .5 - SIZE/2
NORTH = ORIGIN[1] - np.arange(SIZE) - .5 + SIZE/2


def eight_gil(layers,city,street,mapped):
    """Flag disconnected strips on the mapped 8-gil surface, without moving anything."""
    rw = next(g for r,g in layers['rw'] if r.RW_SN==661)
    axis = next(g for r,g in layers['rn'] if r.RDS_MAN_NO==1664 and r.RN=='과천대로8길')
    fromLocal = lambda g: translate(g,*ORIGIN)
    region = fromLocal(sh.box(220,-105,351,-44))
    tests = {100311:(231,-57,241,-50), 100080:(266,-77,273,-68), 100095:(340,-97,349,-88)}
    assert {k for k,g in mapped.items() if rw.covers(g) and region.covers(g)} == tests.keys()
    held = []
    for key,box in tests.items():
        g=mapped[key]
        clip=fromLocal(sh.box(*box))
        assert clip.covers(g) and g.distance(city['street'].boundary)>4
        assert not next(r for r,p in layers['pd'] if r.FTR_IDN==key).LOD_YMD
        bars=[p for p in polygon_parts(city['whiteCross']) if p.intersects(clip)]
        assert len(bars)=={100311:9,100080:7,100095:6}[key]
        assert all(clip.covers(p) and g.buffer(.002).covers(p) for p in bars)
        assert not clip.intersects(city['yellowCross'])
        held.append(dict(id=key,areaM2=area(g),bars=len(bars),boundsLocal=box,
                         nearestStreetEdgeM=round(g.distance(city['street'].boundary),3),
                         nearestMappedSidewalkM=round(g.distance(layers['walk']),3)))
    stops=[]
    for box in ((260,-81,265,-71),(274,-75,279,-64)):
        clip=fromLocal(sh.box(*box))
        part,=[p for p in polygon_parts(city['stop']) if p.intersects(clip)]
        assert clip.covers(part) and part.distance(mapped[100080])<3 and rw.covers(part)
        stops.append(dict(boundsLocal=box,areaM2=area(part)))
    keep = [c for c in street['traffic']['crossings'] if c['junction']=='J27']
    assert len(keep)==4 and all(c['color']=='yellow' and c['estimated'] for c in keep)
    retained = []
    review=load(ROOT/'fixture-review.json')
    for key in (105547,105613):
        tree=next(t for t in street['trees'] if t['id']==key)
        p=fromLocal(sh.Point(tree['xy']))
        assert any(t['kind']=='trees' and t['id']==key and t['reason']=='retain-review' and
                   tree['xy']==t['xy'] for t in review['candidates'])
        assert rw.contains(p) and city['street'].contains(p) and not layers['cars'].intersects(p)
        retained.append(dict(id=key,localEN=tree['xy'],toAxisM=round(axis.distance(p),3),
                             insideRoadM=round(rw.boundary.distance(p),3),
                             outsideCarriagewayM=round(layers['cars'].distance(p),3)))
    return dict(roadId=1664,fullWidthId=661,heldCrossings=held,heldStopBarsFor100080=stops,
                retainedTrees=retained,retainedEstimatedYellowJ27=len(keep),
                limits='등록일이 없는 흰 횡단면 3개는 지상 도로 안에서 양단이 끊겨 조감도에 한해 해당 줄무늬와 100080의 추정 정지선만 보류한다. 철거 여부는 미확인이다. J27의 노란 횡단면 색은 2026년 6월 카카오 1211808571에서 대조한 기록이 있으나 위치는 추정이다. 가로수 두 점은 실폭도로 안이지만 등록 차도면 밖이다. 원위치의 포장 색만 부드럽게 바꾸며 보도·녹지·현행 차선을 확정하지 않는다.')


def encode(pixels):
    """8-bit RGB data. Never add an sRGB profile or rescale the channels."""
    def chunk(tag, payload):
        return (struct.pack('>I', len(payload)) + tag + payload
                + struct.pack('>I', zlib.crc32(tag + payload)))
    header = struct.pack('>IIBBBBB', SIZE, SIZE, 8, 2, 0, 0, 0)
    raw = b''.join(b'\0'+row.tobytes() for row in pixels)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR',header)
            + chunk(b'IDAT',zlib.compress(raw,9)) + chunk(b'IEND',b''))


def bridge_projection():
    """Protect the actual estimated deck and approaches, in addition to the flat cover."""
    with BRIDGE.open('rb') as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as buf:
        scene = Scene(buf)
        parts = [node for node in scene.nodes.values() if node['extras']['finish'] in ('Asphalt','Slab')]
        assert len(parts)==78 and all(n['extras']['estimate'] and n['extras']['notNavigable'] for n in parts)
        deck = [footprint(tri) for node in parts for _,tri in scene.triangles(node,0.)]
    approach = load(APPROACH)
    assert approach['crs']=='EPSG:5186' and tuple(approach['origin'])==ORIGIN
    assert approach['estimate'] and not approach['navigable'] and approach['datumM']==55
    roads = [part for part in approach['parts'] if part['material']=='Asphalt']
    assert len(roads)==4
    for part in roads:
        vertices = np.asarray(part['vertices'])
        deck.append(footprint(vertices[np.asarray(part['faces'])]))
    return sh.union_all(deck,grid_size=.001)


def surface(g):
    # Keep internal seams shared by adjacent polygons out of the edge distances.
    return sh.union_all(list(polygon_parts(g)),grid_size=.001)


def mask(geom):
    sh.prepare(geom)
    return sh.contains_xy(geom,EAST[None,:],NORTH[:,None])


def distances(geom, inside, limit):
    """Exact Euclidean distance to the nearest exterior or hole edge, in metres."""
    rings = sh.get_rings(sh.get_parts(geom))
    paths,ids = sh.get_coordinates(rings,return_index=True)
    segments = np.stack([paths[:-1],paths[1:]],axis=1)[ids[:-1]==ids[1:]]
    tree = sh.STRtree(sh.linestrings(segments))
    rows,cols = np.nonzero(inside)
    points = sh.points(EAST[cols],NORTH[rows])
    indices,values = tree.query_nearest(points,return_distance=True,all_matches=False)
    assert len(values)==len(rows)
    metres = np.empty(len(rows))
    metres[indices[0]] = values
    # Cross-check a deterministic sample against the unsplit complete rings.
    probe = np.arange(0,len(rows),max(1,len(rows)//128))
    assert np.allclose(metres[probe],sh.distance(points[probe],geom.boundary),atol=1e-7)
    result = np.zeros(inside.shape,dtype=np.uint8)
    result[inside] = np.clip(np.rint(metres*255/limit),1,255).astype(np.uint8)
    assert np.max(np.abs(result[inside]*float(limit)/255-np.minimum(limit,metres)))<=limit/255
    return result


def build():
    layers = official()
    city,stats,meta = exported(ASSETS,SRC)
    glb = digest(ASSETS/'Gwacheon.glb')
    assert glb == load(ROOT/'road-audit.json')['current']['glbSha256']
    assert len(meta['buildings'])==435 and meta['terrain']['datumM']==55
    assert all(r['sameFloat32Vertices'] for r in stats.values())
    assert all(r.FTR_CDE==code for group,code in [('rd','AD004'),('sw','AE002'),('pd','AE120')]
               for r,_ in layers[group])
    river = translate(sh.from_wkb((SRC/'river-corridor.wkb').read_bytes()),*ORIGIN)
    bridge = bridge_projection()
    assert 15000 < bridge.area < 22500
    keepOut = {'buildings':layers['build'], 'riverCorridor':river,
               'expresswayCover':city['cover'], 'bridgeAndApproaches':bridge}
    guard = sh.union_all(list(keepOut.values()),grid_size=.001)
    median = sh.union_all([layers['median'],city['divider']],grid_size=.001)
    blocked = sh.union_all([guard,median],grid_size=.001)
    sidewalk = surface((layers['walk'] & city['paving']) - blocked)
    road = surface((layers['cars'] & city['street']) - blocked - city['paving'] - layers['walk'])
    # Rounding the two independently projected unions can create sub-mm
    # slivers in common. Restore precedence without a second rounding pass.
    road = road.difference(sidewalk)
    assert road.is_valid and sidewalk.is_valid and road.intersection(sidewalk).area<1e-6
    # Use the full official crossing envelopes, not the projected paint strips.
    street = load(SRC/'street.json')
    ids = set(street['crossings'])
    mapped = {r.FTR_IDN:g for r,g in layers['pd'] if g.intersection(city['registered']).area>.1}
    assert mapped.keys()==ids and len(ids)==19
    review = eight_gil(layers,city,street,mapped)
    held = {s['id'] for s in review['heldCrossings']}
    crossing = surface(sh.union_all([p for key,p in mapped.items() if key not in held]) & road)
    # A texel touching a protected layer is left neutral. Distances are
    # measured before this sampling margin, so it never shifts the kerb.
    protected = mask(guard.buffer(.71,quad_segs=32))
    drive = mask(road) & ~protected
    walk = mask(sidewalk) & ~protected
    zebra = mask(crossing) & drive
    row,col = np.nonzero(zebra)
    visible = {k for k,p in mapped.items() if sh.intersects_xy(p,EAST[col],NORTH[row]).any()}
    assert ids-visible == held|{100092} and area(mapped[100092]-city['cover'])<.01
    assert not (drive & walk).any()
    active = drive | walk
    assert not (active & ~mask(WINDOW)).any()
    hitCounts = {key:int(np.count_nonzero(active & mask(g))) for key,g in keepOut.items()}
    assert not any(hitCounts.values())
    pixels = np.stack([distances(road,drive,8),distances(sidewalk,walk,4),
                       zebra.astype(np.uint8)*255],axis=2)
    assert all(np.array_equal(pixels[:,:,i]!=0,flag) for i,flag in enumerate((drive,walk,zebra)))
    data = encode(pixels)
    assert len(data)<=500_000
    files = [ASSETS/'Gwacheon.glb',ASSETS/'map.json',SRC/'terrain.json',SRC/'street.json',
             SRC/'river-corridor.wkb',BRIDGE,APPROACH,ROOT/'fixture-review.json',ROOT/'signal-review.json']
    report = dict(
        use='웹 전체 지도에서 차도·보도 포장색과 경계 대비를 보정하는 용도다. 통행 자격, 차량·보행 경로, 단차, 도로 폭 또는 현재 신호를 정하지 않는다.',
        crs=meta['crs'],originEN=ORIGIN,datumM=meta['terrain']['datumM'],boundsEN=BOUNDS,
        extentLocalEN=[-1024,-1024,1024,1024],size=[SIZE,SIZE],metresPerPixel=1,
        pixelCentre='0부터 센 열 c, 행 r의 지역 좌표는 동 c−1023.5, 북 1023.5−r. 위쪽이 북쪽이다.',
        channels={
            'R':'과천시 RDL_RDAR_AS(AD004)와 GLB Roads·RoadWidths가 겹치는 내부의 경계 거리. 1~255에 8/255m를 곱하며 8m에서 포화한다.',
            'G':'과천시 RDL_SWAR_AS(AE002)와 GLB Road_Paving이 겹치는 내부의 경계 거리. 1~255에 4/255m를 곱하며 4m에서 포화한다.',
            'B':'시 등록 TRL_PDCR_AS(AE120) 중 공유 모델과 일치하는 횡단보도 영역은 255. 흰 줄 도색 자체의 모양은 기존 GLB가 표현한다.'},
        rules=[
            'RGB는 선형 수치다. 각 채널의 0은 자료 없음·범위 밖·해당 없음·제외 구역이다. 근거가 없는 구간을 채우지 않는다.',
            '차도와 보도가 겹치면 보도를 우선한다. 중앙분리대를 제외한다. 1mm 정밀도로 결합한 폴리곤 내부에서 외곽선·구멍까지의 최단 거리를 잰다.',
            '건물 435개와 하천 구역, 고속도로 평면 덮개, 갈현고가교 추정 상판과 진입부의 투영을 제외한다. 입체교차의 지상부는 기존 지도를 유지한다.',
            '픽셀 모서리 침범을 피하려고 보호 경계에서 0.71m 이내를 비웠다. 좁은 보도·모서리와 실선은 1m 단위에서 생략될 수 있다.',
            '계획 녹지·보행로와 일반 조경 포장은 실제 보도에 넣지 않는다. 시 등록 차도면 중 날짜가 비어 있거나 개발 전인 자료가 있어 현황과 다를 수 있다.',
            'GLB에 반영된 등록 횡단면 19개 중 100092는 고속도로 덮개와 겹쳐 색상 보정에서 제외한다. 추정한 보완 횡단면은 B에 넣지 않았다. 원본 고가교 상태와 건물·지형·보행·도로 레이어는 변경하지 않는다.'],
        eightGilReview=review,
        sources=layers['sources'],inputSha256={str(p.relative_to(ROOT.parents[1])):glb if p==files[0] else digest(p) for p in files},
        counts={'roadFeatures':len(layers['rd']),'pavingFeatures':len(layers['sw']),
                'registeredCrossings':len(layers['pd']),'glbCrossingIds':sorted(ids),
                'includedCrossingIds':sorted(visible),'excludedAtOverpass':sorted(ids-visible-held),
                'absentFromGlb':sorted(r.FTR_IDN for r,_ in layers['pd'] if r.FTR_IDN not in ids),
                'supplementaryCrossingsIgnored':len(city['additional'])},
        areaM2={'roadGLB':area(city['street']),'carriagewayOnRoad':area(layers['cars']&city['street']),
                'pavingOnSidewalk':area(layers['walk']&city['paving']),'carriageway':area(road),
                'sidewalk':area(sidewalk),'crossings':area(crossing),'bridgeProjection':area(bridge)},
        checks={'verifiedTerrainLayers':len(stats),'sameFloat32Vertices':True,
                'centreHitsAfterExclusion':hitCounts,'roadSidewalkOverlapPixels':int((drive&walk).sum()),
                'channelPixels':dict(zip('RGB',map(int,[drive.sum(),walk.sum(),zebra.sum()])))},
        output=dict(path='apps/web/overview-streets.png',format='PNG linear RGB 8-bit',
                    bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),
                    pixelSha256=hashlib.sha256(pixels.tobytes()).hexdigest()))
    return data, report


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true',help='Check both outputs without changing them.')
    args = parser.parse_args()
    output, details = build()
    text = json.dumps(details,ensure_ascii=False,indent=2)+'\n'
    if args.check:
        if PNG.read_bytes()!=output or REPORT.read_text()!=text:
            raise SystemExit('Street mask or provenance differs from current sources')
    else:
        PNG.write_bytes(output)
        REPORT.write_text(text)
    print(details['output'],details['checks'],details['areaM2'])
