"""Check and export illustrative traffic above the ground city, in local ENU.

From packages/gis: .venv/bin/python -B galhyeon_traffic.py [--check]
No city files, routing nodes or geometry approvals are changed.
"""
import argparse
from collections import defaultdict
import hashlib
import json
import mmap
import struct
import zlib

import numpy as np
import shapely as sh
from shapely.ops import substring

from overview_traffic import CAR, BUS, PADDING, envelopes, headings
from road_audit import records, ASSETS
from test_studies import scene
from walk import polygon
from test_galhyeon_a2 import _read_node
from test_galhyeon_approach import BASE,GLB,ROOT,ORIGIN,upper,footprint
from test_galhyeon_section import read_glb
from test_galhyeon_span import close,digest,load,require

SITE = ROOT.parents[1]
WEB = SITE/'apps/web'
APPROACH = BASE.parents[1]/'galhyeon-approach/r1'
EXT = ROOT/'galhyeon-extensions.json'
MESH = BASE.parents[1]/'galhyeon-extensions/r1/geometry.json'
CUT = WEB/'viaduct-cut.png'
OUT = WEB/'galhyeon-car-paths.json'
REPORT = ROOT/'galhyeon-traffic.json'
SIDES = [('Right','Seongnam',1),('Left','Anyang',-1)]
PITCH = 3.60
SHOULDER = .77
# Existing r1 markings, measured outwards from the *edge* of each median.
FIRST = 1.50-.43+PITCH/2
HALF_STRIPE = .075


def read_deck(raw,groups):
    doc,data = read_glb(raw)
    deck_spans=set()
    for node in doc['nodes']:
        props=node['extras']
        if props['category']!='Deck':
            continue
        part=props['part']
        if part.endswith('_Pavement'):
            key='road'
            deck_spans.add(props['segment'])
        elif part.endswith('_Deck'):
            key='slab'
        elif part.endswith('_Expansion'):
            key='road'
        elif part.endswith('_Markings'):
            key='paint'
        elif part.endswith('_Barrier') or part=='Median':
            key='wall'
        else:
            continue
        _,xyz,_,indices,_=_read_node(node,doc,data)
        t=xyz[indices]
        if key in ('road','slab'):
            t=upper(t)
        groups[key].append(t)
    require(len(deck_spans)==13,'Expected all 13 deck spans')


class Heights:
    """Vertical intersections with upward pavement triangles including joint teeth."""
    def __init__(self,triangles):
        self.t=np.concatenate(triangles)
        self.tree=sh.STRtree(sh.polygons(self.t[:,:,:2]))

    def at(self,points):
        # Adjacent GLB nodes have different editing pivots. Accept only
        # sub-millimetre plan discrepancies on their shared edges.
        i,j=self.tree.query(sh.points(points),predicate='dwithin',distance=.0002)
        t=self.t[j]
        v=t[:,1:]-t[:,:1]
        f=np.linalg.solve(v[:,:,:2].transpose(0,2,1),(points[i]-t[:,0,:2])[...,None])[...,0]
        z=np.full(len(points),-np.inf)
        np.maximum.at(z,i,t[:,0,2]+np.sum(f*v[:,:,2],axis=1))
        return z


def inputs():
    refs = load(ROOT/'galhyeon-viaduct-sources.json')['restorationDesign']['drawing']
    section=refs['crossSection']
    require(section['lanesPerDirection']==3 and section['laneIndicatorCenterSpacingMm']==3600,
            'Review the lane layout after a change to LCS-003')
    meta=load(BASE/'metadata.json')
    approach=load(APPROACH/'geometry.json')
    audit=load(APPROACH/'audit.json')
    require(digest(GLB)==meta['outputs'][GLB.name]==audit['r1SHA256'][GLB.name] and
            digest(APPROACH/'geometry.json')==audit['geometrySHA256'],'Changed r1 pavement')
    for d in (meta,approach):
        require(d['estimate'] and not d['applied'] and not d['approved'],'Source status changed')
    for d in (meta['fit'],approach):
        close(d['origin'],ORIGIN,'Wrong origin')
        require(d['datumM']==55 and d['crs']=='EPSG:5186','Wrong axes')
    piers=meta['fit']['piers']
    require([p['label'] for p in piers]==['A1',*[f'P{i}' for i in range(1,13)],'A2'],'Bridge station order')
    groups=defaultdict(list)
    with GLB.open('rb') as stream,mmap.mmap(stream.fileno(),0,access=mmap.ACCESS_READ) as raw:
        read_deck(raw,groups)
    for part in approach['parts']:
        name=part['name'].split('_')[1]
        key={'Pavement':'road','Lane':'paint','Median':'wall','Barrier':'wall'}.get(name)
        if key:
            t=np.asarray(part['vertices'])[part['faces']]
            groups[key].append(upper(t) if key=='road' else t)
    a=approach['rows']
    for end,pier in [('A1',piers[0]),('A2',piers[-1])]:
        require([s['distanceM'] for s in a[end]]==list(range(0,26,5)),end+' station order')
        for prop in ('centre','across','crownZ'):
            close(a[end][0][prop],pier[prop],end+' seat seam '+prop)
    fixed=a['A1'][:0:-1]+piers+a['A2'][1:]
    assert len(fixed)==24
    return fixed,groups,refs


def point(row,side,sign,offset):
    if 'center' in row:
        c=np.array(row['center'])
        across=(np.array(row[side.lower()][:2])-c[:2])/row[side.lower()+'M']
    else:
        c=np.r_[row['centre'],row['crownZ']]
        across=sign*np.array(row['across'])
    return np.r_[c[:2]+across*offset,c[2]-.02*max(0.,offset-.95)]


def median(row,side):
    return row.get('median'+side+'M',.43)


def extensions(data,mesh,rows,groups):
    for d in (data,mesh):
        close(d['origin'],ORIGIN,'Extension origin')
        require(d['crs']=='EPSG:5186' and d['datumM']==55 and d['estimate'] and not d['verifiedElevation']
                and not d.get('applied') and not d.get('approved'),'Wrong extension reference')
    require(mesh['sources'][EXT.name]==digest(EXT) and mesh['sources']['geometry.json']==digest(APPROACH/'geometry.json'),
            'Extension mesh and coordinate revisions differ')
    ends={}
    for end,ref in [('A1',rows[0]),('A2',rows[-1])]:
        seq=data['ends'][end]['sections']
        s=np.array([p['s'] for p in seq])
        require(s[0]==25 and np.all(np.diff(s)>0) and s[-1]>200,end+' extension order')
        for side,_,sign in SIDES:
            def centre(r,ordinal):
                return point(r,side,sign,median(r,side)+FIRST+ordinal*PITCH)
            for i in range(3):
                close(centre(seq[0],i),centre(ref,i),end+' 25m lane seam',.002)
        ends[end]=seq[1:]
    surfaces=set()
    for p in mesh['parts']:
        key=p['name'].split('_')[3]
        if p['material']=='Asphalt':
            surfaces.add((p['end'],p['side']))
            layer='road'
        elif p['material'] in ('Ochre','White'):
            layer='extPaint'
        elif key.startswith(('Barrier','Median','Outboard')):
            layer='extWall'
        else:
            continue
        t=np.asarray(p['vertices'])[p['faces']]
        groups[layer].append(upper(t) if layer=='road' else t)
    require(len(surfaces)==4,'Missing extension pavement')
    return ends['A1'][::-1]+rows+ends['A2'],len(ends['A1'])


def lane(rows,side,sign,i):
    offsets=np.array([median(r,side)+FIRST+i*PITCH for r in rows])
    def series(d):
        return np.array([point(r,side,sign,x+d) for x,r in zip(offsets,rows)])
    def area(low,high):
        poly=sh.Polygon(np.vstack([low[:,:2],high[::-1,:2]]))
        require(poly.is_valid,'Folded lane polygon '+str(sh.is_valid_reason(poly)))
        return poly
    edge=PITCH*.5-HALF_STRIPE
    inner=series(-edge)
    outer=series(edge)
    walls=np.array([point(r,side,sign,r.get(side.lower()+'M',15.85)-SHOULDER) for r in rows])
    divider=np.array([point(r,side,sign,median(r,side)) for r in rows])
    return series(0),area(inner,outer),area(divider,walls)


def samples_on(line,step=.5):
    n=np.ceil(np.linalg.norm(np.diff(line[:,:2],axis=0),axis=1)/step).astype(int)
    return np.vstack([*(np.linspace(a,b,k,endpoint=False) for a,b,k in zip(line,line[1:],n)),line[-1]])


def snapped(nodes,surface):
    # Split longer edges for elevation interpolation; do not round corners
    # into the adjoining lane. Sample against the original GLB coordinates.
    pts=samples_on(nodes,4.)
    actual=surface.at(pts[:,:2])
    require(np.isfinite(actual).all(),'No upper pavement below a vehicle sample')
    pts[:,2]=actual
    return np.round(pts,4)


def make_path(rows,side,name,sign,i,base,slab,masks,start):
    centres,strip,road=lane(rows,side,sign,i)
    xyz=snapped(centres,base)[::sign]
    ident=f'Viaduct-{name}-{i+1}'
    axis=sh.LineString(xyz[:,:2])
    require(axis.is_simple and axis.length>570,ident+' through line')
    lengths,unit,turn=headings(xyz[:,:2])
    require(np.min(lengths)>.05 and np.all(unit@[sign,0]>.15),ident+' reversal')
    # Reserve both vehicle ends at the oblique open cuts.
    active=substring(axis,4.,axis.length-4.)
    body=sh.union_all(envelopes(np.array(active.coords),CAR))
    checks=dict(turnMaxDeg=float(np.rad2deg(2*np.arcsin(turn.max()/2))),
                gradeMax=float(np.max(np.abs(np.diff(xyz[:,2]))/lengths)),
                laneMarginM=body.distance(strip.boundary),wallMarginM=body.distance(road.boundary),
                **{k+'GapM':body.distance(v) for k,v in masks.items()})
    require(strip.contains_properly(body) and road.contains_properly(body) and
            all(body.disjoint(v) for v in masks.values()),ident+' containment '+str(checks))
    probes=samples_on(xyz,.25)
    z=base.at(probes[:,:2])
    gap=np.abs(probes[:,2]-z)
    checks.update(probes=len(z),maxRoadErrorM=gap.max())
    # Check the signed crossfall of the actual pavement under both wheel tracks,
    # including the fixed approach seams. Joint teeth may differ in height.
    tangent=np.diff(xyz[:,:2],axis=0)/lengths[:,None]
    right=tangent[:,::-1]*[1,-1]
    middle=(xyz[1:,:2]+xyz[:-1,:2])*.5
    falls=(base.at(middle-.78*right)-base.at(middle+.78*right))/1.56
    checks.update(minCrossfall=falls.min(),maxCrossfall=falls.max())
    require(np.max(abs(falls-.02))<.017,ident+' nominal wheel slope '+str(checks))
    # The deck is directly underneath both asphalt and expansion strips.
    fixed=centres[start+5:start+19]
    deck=samples_on(fixed,.4)
    depths=deck[:,2]-slab.at(deck[:,:2])
    checks.update(slabCoverMinM=depths.min(),slabCoverMaxM=depths.max())
    require(np.max(np.abs(depths-.095))<.012,ident+' deck break '+str(checks))
    require(gap.max()<.033 and checks['turnMaxDeg']<10 and checks['gradeMax']<.13,
            ident+' grade or orientation '+str(checks))
    out=dict(id=ident,road='제2경인고속도로',roadID=1591,direction=name,lane=i+1,viaduct=True,
             width=False,bus=False,crossfall=.02,estimate=True,lengthM=round(axis.length,3),points=xyz.tolist())
    return out,body,axis,{k:int(v) if k=='probes' else round(float(v),5) for k,v in checks.items()}


def geometry(extension):
    rows,groups,refs=inputs()
    rows,start=extensions(extension,load(MESH),rows,groups)
    road=Heights(groups['road'])
    slab=Heights(groups['slab'])
    masks={key:footprint(np.concatenate(groups[key])) for key in ('paint','wall','extPaint','extWall')}
    return [make_path(rows,side,name,sign,i,road,slab,masks,start)
            for side,name,sign in SIDES for i in range(3)],refs,road


def cut_pixels():
    """Read only our 8-bit RGB, unfiltered PNG without an image dependency."""
    raw=CUT.read_bytes()
    require(raw[:8]==b'\x89PNG\r\n\x1a\n','Expected cut PNG')
    cursor=8
    blocks=[]
    while cursor<len(raw):
        size,kind=struct.unpack_from('>I4s',raw,cursor)
        data=raw[cursor+8:cursor+8+size]
        checksum,=struct.unpack_from('>I',raw,cursor+8+size)
        require(zlib.crc32(kind+data)==checksum,'Corrupt cut image')
        if kind==b'IHDR':
            require(struct.unpack('>IIBBBBB',data)==(2560,1280,8,2,0,0,0),'Cut extent changed')
        elif kind==b'IDAT':
            blocks.append(data)
        cursor+=size+12
    rows=np.frombuffer(zlib.decompress(b''.join(blocks)),np.uint8).reshape(1280,2560*3+1)
    require(not rows[:,0].any(),'Expected filter zero')
    return rows[:,1:].reshape(1280,2560,3)


def cut_check(body,ground,surface,pixels):
    """Check original terrain and the displayed cut across each complete vehicle sweep."""
    sh.prepare(body)
    samples=required=0
    worst=0.
    for j,(west,north) in enumerate([(-800,288),(128,-416)]):
        x=west+(np.arange(1280)+.5)*.2
        y=north-(np.arange(1280)+.5)*.2
        r,c=np.where(sh.intersects_xy(body,x[None,:],y[:,None]))
        pts=np.column_stack([x[c],y[r]])
        terrain=ground.at(pts)
        road=surface.at(pts)
        require(np.isfinite(terrain).all() and np.isfinite(road).all(),'Missing cut probe surface')
        mask=terrain>=road-.005
        samples+=len(pts)
        required+=int(mask.sum())
        if not mask.any():
            continue
        red,green,blue=pixels[r[mask],1280*j+c[mask]].astype(float).T
        encoded=(green*256+blue)*.01-128.
        worst=max(worst,np.max(abs(encoded-road[mask])))
        require(np.all(red>127) and np.all(terrain[mask]>=encoded-.03),'Terrain visible on road')
    require(worst<.01,'Check mask vertical encoding')
    return dict(cutSamples=samples,coveredByCut=required,cutVerticalErrorM=round(float(worst),5))


def local_contacts(paths):
    """Ensure that the separate road and pedestrian cycles never touch the elevated ones."""
    footprints=[]
    for category in ('car','person'):
        for path in load(WEB/f'overview-{category}-paths.json')['paths']:
            points=np.asarray(path['points'])[:,:2]
            if category=='car':
                footprints.extend(envelopes(points,BUS if path['bus'] else CAR))
            else:
                footprints.append(sh.LineString(points).buffer(.55))
    tree=sh.STRtree(footprints)
    gap=min(body.distance(footprints[tree.nearest(body)]) for _,body,_,_ in paths)
    require(gap>0,'Ground and viaduct swept paths overlap')
    return round(gap,4)


def crossing_report(paths,surface):
    """Intersections are XY comparison locations only, never network nodes."""
    terrain=[]
    with scene(ASSETS) as glb:
        for name,n in glb.nodes.items():
            if (name in {'Ground','Roads','RoadWidths','Water','Forest','Park'} or
                n.get('extras',{}).get('layer') in ('Road','Width','River','Garden','GardenGround')):
                for _,t in glb.triangles(n,0):
                    mask=sh.area(sh.polygons(t[:,:,:2]))>1.e-8
                    terrain.append(t[mask])
    ground=Heights(terrain)
    named={r.RDS_MAN_NO:sh.LineString(sh.get_coordinates(g)-ORIGIN)
           for r,g in records(15145144,'TL_SPRD_MANAGE') if g.geom_type=='LineString'}
    grade=load(ROOT/'galhyeon-widths.json')['intersections']
    result={}
    for row in grade:
        name=row['id']
        base=sh.Point(row['local'])
        road=named[row['otherRoadId']]
        comparison=[]
        for data,_,axis,_ in paths:
            for q in sh.get_parts(axis.intersection(road)):
                if q.geom_type!='Point' or q.distance(base)>65:
                    continue
                point=sh.LineString(data['points']).interpolate(axis.project(q))
                z=ground.at(np.array([[point.x,point.y]]))[0]
                require(np.isfinite(z),name+' outside terrain')
                comparison.append(dict(id=data['id'],xy=np.round([point.x,point.y],4).tolist(),
                                       topM=round(point.z,4),terrainM=round(z,4),
                                       differenceM=round(point.z-z,4)))
        result[name]=dict(road=row['otherRoad'],axisId=row['otherRoadId'],localEN=row['local'],
                          contacts=comparison,connected=False)
    require(len(result)==6 and all(len(row['contacts'])==6 and min(t['differenceM'] for t in row['contacts'])>5
                                   for row in result.values()),'Check crossings J100–105')
    # Test visible road samples, including the whole off-axis length at both ends.
    pixels=cut_pixels()
    byId={}
    buildings=sh.union_all([polygon(m) for m in load(ROOT/'generated/meshes.json')
                            if m['name'].startswith('B_')])
    for data,body,_,_ in paths:
        probes=samples_on(np.array(data['points']),.5)
        groundZ=ground.at(probes[:,:2])
        require(np.isfinite(groundZ).all(),data['id']+' outside city')
        idx=np.argmin(probes[:,2]-groundZ)
        diff=probes[idx,2]-groundZ[idx]
        cuts=cut_check(body,ground,surface,pixels)
        x,y=probes[:,:2].T
        window=(((x>=-800)&(x<-544)&(y<=288)&(y>32))|
                ((x>=128)&(x<384)&(y<=-416)&(y>-672)))
        uncovered=np.min((probes[:,2]-groundZ)[~window])
        byId[data['id']]=dict(minAboveOriginalTerrainM=round(diff,4),position=np.round(probes[idx,:2],3).tolist(),
                              minOutsideCutWindowsM=round(uncovered,4),**cuts,
                              buildingGapM=round(body.distance(buildings),4))
        require(uncovered>=.03 and body.disjoint(buildings),
                data['id']+' uncontrolled overlap '+str(byId[data['id']]))
    return result,byId


def verify_pairs(paths):
    pairs=[]
    for i,(a,p,axis,_) in enumerate(paths):
        for b,q,other,_ in paths[:i]:
            separation=p.distance(q)
            require(separation>0,a['id']+' conflict '+b['id'])
            pairs.append(dict(a=a['id'],b=b['id'],opposed=a['direction']!=b['direction'],
                              planGapM=round(separation,4),axisGapM=round(axis.distance(other),4)))
    require(len(pairs)==15 and sum(r['opposed'] for r in pairs)==9,'Missing direction pair')
    return pairs


def build():
    extension=load(EXT)
    paths,refs,surface=geometry(extension)
    checks=verify_pairs(paths)
    junctions,surfaces=crossing_report(paths,surface)
    payload=(json.dumps({'paths':[p[0] for p in paths]},ensure_ascii=False,separators=(',',':'))+'\n').encode()
    sources=[ROOT/'galhyeon-viaduct-sources.json',ROOT/'galhyeon-widths.json',
             ROOT/'source/15145144.zip',GLB,BASE/'metadata.json',APPROACH/'geometry.json',
             APPROACH/'audit.json',EXT,MESH,CUT,WEB/'overview-car-paths.json',
             WEB/'overview-person-paths.json',ASSETS/'Gwacheon.glb',ROOT/'generated/meshes.json']
    report=dict(asOf=extension['asOf'],crs='EPSG:5186',originEN=ORIGIN.tolist(),datumM=55,estimate=True,verifiedElevation=False,
                navigable=False,realTime=False,design=refs,roadSource=extension['municipal']['15145144'],
                inputs={str(path.relative_to(SITE)):digest(path) for path in sources},
                viewer=dict(carLengthWidthM=CAR,planPaddingM=PADDING,endMarginM=4.,
                            crossfall=.02,pitchM=PITCH,medianEdgeToFirstM=FIRST,outerCurbInsetM=SHOULDER),
                summary=dict(spans=13,abutments=['A1','A2'],fixedApproachM=[25,25],lanes=len(paths),
                             modelLengthsM=[p[0]['lengthM'] for p in paths],
                             sampleCount=sum(int(p[-1]['probes']) for p in paths),
                             cutSamples=sum(row['cutSamples'] for row in surfaces.values()),
                             coveredByCut=sum(row['coveredByCut'] for row in surfaces.values()),
                             minGroundActorGapM=local_contacts(paths),
                             minBodyGapM=min(r['planGapM'] for r in checks),
                             maxRoadErrorM=max(p[-1]['maxRoadErrorM'] for p in paths)),
                routes={p[0]['id']:{**p[-1],**surfaces[p[0]['id']]} for p in paths},
                comparisons=checks,projectedJunctions=junctions,
                limits=[
                    'LCS-003 표시판 중심 간격 3.6m와 기존 단면 도장을 따른 추정 차로다. 실측 차로 폭과 다를 수 있다.',
                    '성남행은 A1에서 A2, 안양행은 반대다. 통행량·현시·차속을 나타내지 않는다. 영업소 추가 차로와 진출입로는 보류한다.',
                    'A1 안양행 약 399~457m 구간의 영업소 통행 위치는 판독 보류 상태다. 이 구간도 예시 본선 3개만 연속 표시한다.',
                    '본교는 GLB 상판·포장·신축이음, 양쪽 25m는 r1 포장, 외곽은 추정 연장 단면의 표시용 상단 삼각형을 기준으로 한다.',
                    '차체의 전후·좌우와 회전 및 여유폭을 더한 이동면끼리 대조했다. 현재 재생기와 같이 선분을 곧게 보간하고 양끝 4m는 비운다.',
                    '기존 지형과 겹치는 구간은 웹 표시에서만 절개한다. 원본 지형보다 낮은 표고는 차체 이동 영역의 절개 화소를 함께 확인한다.',
                    'J100~J105의 높이 차는 기존 지형과 모델 주행면 간격이다. 교량 아래 유효 통과고나 교통 연결 근거가 아니다.',
                    '기존 지상 보행·차량·길찾기와 별도인 전체 지도 시각화 전용이다. 구조 및 보행 승인 상태는 바꾸지 않는다.'
                ],output=str(OUT.relative_to(SITE)),sha256=hashlib.sha256(payload).hexdigest(),bytes=len(payload))
    return payload,(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    runtime,report=build()
    if args.check:
        require(OUT.read_bytes()==runtime and REPORT.read_bytes()==report,'Viaduct data out of date')
    else:
        if not OUT.exists() or OUT.read_bytes()!=runtime:
            OUT.write_bytes(runtime)
        REPORT.write_bytes(report)
    print(json.loads(report)['summary'])
