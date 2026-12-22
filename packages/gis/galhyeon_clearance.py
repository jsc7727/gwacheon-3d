"""Web-only relief mask for the detached Galhyeon extension.

Run packages/gis/.venv/bin/python -B packages/gis/galhyeon_clearance.py [--check].
Masks never change the master, the GLB, the old deck or the walking surface.
"""
import argparse
import hashlib
import json
import struct
import zlib

import numpy as np
import shapely as sh
from shapely.affinity import translate

from road_audit import ROOT, ASSETS, SRC, ORIGIN, digest, load, official, scene
from fixture_review import REVIEW, omitted

SITE = ROOT.parents[1]
WEB = SITE/'apps/web'
EXT = SITE/'apps/blender/review-queue/infrastructure/galhyeon-extensions/r1/geometry.json'
PROFILE = ROOT/'galhyeon-extensions.json'
OUTPUT = WEB/'viaduct-cut.png'
REPORT = ROOT/'galhyeon-clearance.json'
SAT = WEB/'overview-forest.bin'
TILES = {'A1':(-800,32),'A2':(128,-672)}  # lower left, local ENU
SIDE, SCALE = 1280, 5
RELIEF = ('Ground','Forest','Park','Garden_Lawn')
# A 20 cm square has a 14.143 cm half-diagonal. Erode the footprint so the
# entire texel (including its corners) stays above the new asphalt surface.
CLEARANCE = .143
BIAS = .03


def pack(pix):
    def chunk(tag, raw):
        return (struct.pack('>I',len(raw))+tag+raw+
                struct.pack('>I',zlib.crc32(tag+raw)))
    height,width,channels = pix.shape
    assert channels==3 and pix.dtype==np.uint8
    header = struct.pack('>IIBBBBB',width,height,8,2,0,0,0)
    data = b''.join(b'\x00'+row.tobytes() for row in pix)
    return (b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',header)+
            chunk(b'IDAT',zlib.compress(data,9))+chunk(b'IEND',b''))


def pavement(doc):
    assert doc['crs']=='EPSG:5186' and tuple(doc['origin'])==ORIGIN and doc['datumM']==55
    assert doc['estimate'] and not any(doc[k] for k in ('verifiedElevation','applied','approved','navigable'))
    parts = {p['end']+p['side']:np.asarray(p['vertices'],float)[p['faces']]
             for p in doc['parts'] if p['material']=='Asphalt'}
    assert set(parts)=={e+d for e in TILES for d in ('Left','Right')}
    for tri in parts.values():
        assert np.isfinite(tri).all() and tri.shape[1:]==(3,3)
        assert (sh.area(sh.polygons(tri[:,:,:2]))>1.e-8).all()
    return parts


def gradients(tri):
    d=tri[:,1:]-tri[:,:1]
    return np.linalg.solve(d[:,:,:2],d[:,:,2,None])[:,:,0]


def project(tri):
    faces=sh.polygons(tri[:,:,:2])
    return sh.union_all(faces[sh.area(faces)>1.e-9])


def ground_and_guards(glb,road,gis):
    # City street geometry has legal and GIS-width supplemental parts.
    # Neither they nor the municipal footprints or sidewalks may be cut.
    guard_layers = {'Road','Width','River','GardenGround'}
    keep={'Roads','RoadWidths','Water','Garden_Walk','Garden_Plaza'}
    near=road.buffer(.6)
    sh.prepare(near)
    floors={}
    guards={}
    for name,node in glb.nodes.items():
        if name not in RELIEF and name not in keep and node.get('extras',{}).get('layer') not in guard_layers:
            continue
        tri=np.concatenate([t for _,t in glb.triangles(node,0)])
        mask=sh.polygons(tri[:,:,:2])
        tri=tri[(sh.area(mask)>1.e-9)&sh.intersects(near,mask)]
        if not len(tri):continue
        if name in RELIEF:
            floors[name]=tri
        else:
            guards[name]=project(tri)
    assert 'Ground' in floors
    for key in ('build','cars','median','walk'):
        guards['municipal_'+key]=translate(gis[key],-ORIGIN[0],-ORIGIN[1])
    guards['riverCorridor']=sh.from_wkb((SRC/'river-corridor.wkb').read_bytes())
    return floors,guards


def contacts(paving,ground):
    # Intersections of projected triangles are convex. The height difference
    # is affine on each piece; its extrema therefore occur at the vertices.
    a,b=sh.polygons(paving[:,:,:2]),sh.polygons(ground[:,:,:2])
    i,j=sh.STRtree(b).query(a,predicate='intersects')
    parts=sh.intersection(a[i],b[j])
    positive=sh.area(parts)>1.e-10
    parts=parts[positive]
    if not len(parts):
        return sh.Polygon(),None
    q,owner=sh.get_coordinates(parts,return_index=True)
    def height(tri,index):
        at=index[positive][owner]
        first=tri[at,0]
        return first[:,2]+np.sum((q-first[:,:2])*gradients(tri)[at],axis=1)
    gap=height(ground,j)-height(paving,i)
    peak=int(gap.argmax())
    # Keep whole candidate pieces. Only a fragment at or above the packed
    # road height (minus the slope allowance) is eligible at render time.
    selected=parts[np.unique(owner[gap>=-BIAS-.02])]
    return sh.union_all(selected),dict(intersections=len(parts),
        maxGroundMinusAsphaltM=round(float(gap[peak]),5),peakEN=q[peak].round(5).tolist())


def sample(tri,xy):
    i,j=sh.STRtree(sh.polygons(tri[:,:,:2])).query(sh.points(xy),predicate='intersects')
    z=np.full(len(xy),-np.inf)
    first=tri[j,0]
    np.maximum.at(z,i,first[:,2]+np.sum((xy[i]-first[:,:2])*gradients(tri)[j],axis=1))
    return z


def atlas(parts,floors,guards):
    protected=sh.union_all(list(guards.values()))
    paving=np.concatenate(list(parts.values()))
    road=project(paving)
    slope=float(np.abs(gradients(paving)).sum(axis=1).max())
    error=slope/(2*SCALE)+.005
    assert error<BIAS
    diagnostics={}
    active=[]
    for key,tri in parts.items():
        diagnostics[key]={}
        for layer,ground in floors.items():
            contacts_area,stat=contacts(tri,ground)
            if stat is None:continue
            diagnostics[key][layer]=stat
            if contacts_area.is_empty:continue
            e,n=TILES[key[:2]]
            assert sh.box(e,n,e+256,n+256).contains(contacts_area), key+' extend tile'
            active.append(contacts_area)
    candidate=sh.union_all(active)
    # A strip of safety also neutralises tiny, mismatching survey seams.
    safe=road.buffer(-CLEARANCE,quad_segs=24).difference(protected.buffer(CLEARANCE,quad_segs=24))
    region=safe.intersection(candidate.buffer(.15,quad_segs=8))
    sh.prepare(region)
    pixels=np.zeros((SIDE,SIDE*2,3),dtype=np.uint8)
    summary={}
    for tile,(end,(x,y)) in enumerate(TILES.items()):
        east=x+(np.arange(SIDE)+.5)/SCALE
        north=y+256-(np.arange(SIDE)+.5)/SCALE
        rows,cols=np.nonzero(sh.contains_xy(region,east[None,:],north[:,None]))
        xy=np.stack([east[cols],north[rows]],axis=1)
        z=sample(paving,xy)
        assert np.isfinite(z).all() and np.all(np.abs(z)<128)
        encoded=np.rint((z+128)*100).astype('uint16')
        pixels[rows,tile*SIDE+cols,0]=255
        pixels[rows,tile*SIDE+cols,1]=encoded>>8
        pixels[rows,tile*SIDE+cols,2]=encoded&255
        cuts=sh.box(xy[:,0]-.1,xy[:,1]-.1,xy[:,0]+.1,xy[:,1]+.1)
        sh.prepare(road)
        sh.prepare(protected)
        assert sh.covers(road,cuts).all() and not sh.intersects(protected,cuts).any()
        level=sample(np.concatenate(list(floors.values())),xy)
        assert np.isfinite(level).all()
        summary[end]=dict(candidatePixels=len(rows),aboveAtCentre=int(np.sum(level>z)),
                          maxGroundMinusAsphaltM=round(float((level-z).max()),5) if len(rows) else None)
    return pack(pixels),dict(slopeLimit=slope,gradeToleranceM=round(error,7),
          summary=summary,layers=diagnostics,guardAreaM2={k:round(v.intersection(road).area,5) for k,v in guards.items()})


def trees(glb,parts):
    """Record both tree axes and conservative crown envelopes, in draw order."""
    from contact_audit import Surface
    paving=np.concatenate(list(parts.values()))
    faces=sh.polygons(paving[:,:,:2])
    deck=sh.union_all(faces)
    sh.prepare(deck)
    groups=sh.STRtree(faces)
    canopy,outer=[],[]
    audit={'canopy':[],'outer':[],'fixtures':[],'grove':[]}
    def record(name,instance,e,n,z,top,radius,**more):
        axis=sh.Point(e,n)
        if not sh.dwithin(deck,axis,radius):return
        # Bound the disk externally; a conservative overlap can include a
        # crown tip but never implies a verified trunk on the carriageway.
        disk=axis.buffer((radius+.001)/np.cos(np.pi/64),quad_segs=16)
        hits=groups.query(disk,predicate='intersects')
        outline=sh.intersection(faces[hits],disk)
        xy,which=sh.get_coordinates(outline,return_index=True)
        first=paving[hits[which],0]
        rz=first[:,2]+np.sum((xy-first[:,:2])*gradients(paving)[hits[which]],axis=1)
        above=float(top-rz.min())
        hold=above>=-.03
        if hold:(canopy if name=='canopy' else outer).append(instance)
        audit[name].append(dict(index=instance,rootENZ=[round(float(v),5) for v in (e,n,z)],
                radiusM=round(float(radius),4),axisInside=bool(deck.covers(axis)),visibleConflict=hold,
                upperBoundMinusRoadM=round(above,4),**more))

    # Each contiguous 60-index batch is one original crown, with the lowest
    # vertex on its trunk. Also encompass the optional walker billboard.
    surface=Surface(glb)
    count=0
    for name in sorted(k for k in glb.nodes if k.startswith('Canopy_Leaf')):
        node=glb.nodes[name]
        assert node['extras']['layer']=='Canopy'
        tri=np.concatenate([t for _,t in glb.triangles(node,0)]).reshape(-1,60,3)
        roots=tri[np.arange(len(tri)),tri[:,:,2].argmin(axis=1)]
        size=np.linalg.norm(tri[:,:,:2]-roots[:,None,:2],axis=2).max(axis=1)
        scale=np.clip(size*.246,1.2,1.92)
        heights=surface.heights(roots[:,:2])-.09+scale*7.6
        assert np.isfinite(heights).all()
        radius=np.maximum(size,4*scale*(1.05+.17*np.sin(roots[:,0]+roots[:,1])))
        nearby=np.flatnonzero(sh.dwithin(deck,sh.points(roots[:,:2]),radius))
        for i in nearby:
            e,n,z=roots[i]
            top=max(tri[i,:,2].max(),heights[i])
            record('canopy',count+int(i),e,n,z,top,radius[i],mesh=name,withinMesh=int(i),
                   originalRadiusM=round(float(size[i]),4),
                   originalIntersects=bool(deck.intersects(project(tri[i].reshape(20,3,3)))))
        count+=len(tri)

    samples=np.fromfile(SAT,'<f4').reshape(-1,4).astype(float)
    for i in np.flatnonzero(sh.dwithin(deck,sh.points(samples[:,:2]),7.)):
        e,n,z,ndvi=samples[i]
        vigour=np.clip((ndvi-.55)/.31,0.,1.)
        vigour=vigour*vigour*(3.-2.*vigour)
        phase=np.sin(e*1.24+n*.58)
        h=10.6+3.2*vigour+3.1*phase+2.2*np.sin(e*.036+n*.014)
        # Matches outerCanopy's maximum radial sweep including the lean.
        radius=5.28+.64*vigour+.92*phase
        radius+=(6.96-radius)*.98
        record('outer',int(i),e,n,z,z-.18+h,radius)

    for kind in ('trees','lamps'):
        for id_,x,y in REVIEW['inventory'][kind]:
            point=sh.Point(x,y)
            if sh.dwithin(deck,point,12.):
                audit['fixtures'].append(dict(kind=kind,id=id_,en=[x,y],axisInside=deck.covers(point),
                       held=omitted(kind,dict(id=id_,xy=[x,y])),distanceM=round(deck.distance(point),3)))
    garden=load(ASSETS/'walk.json')['gardenTrees']
    for i,(x,y,z,scale) in enumerate(garden):
        if deck.distance(sh.Point(x,y))<5*scale:
            audit['grove'].append(dict(index=i,rootENZ=[x,y,z]))
    assert count==5165 and len(samples)==2905
    audit['inventory']={k:len(v) for k,v in REVIEW['inventory'].items()}
    audit['inventory']['grove']=len(garden)
    return dict(canopy=canopy,outer=outer,canopyCount=count,outerCount=len(samples),
        canopySHA256=digest(ASSETS/'Gwacheon.glb'),outerSHA256=digest(SAT),
        packedSHA256=digest(ASSETS/'dist/city.glb'),treeReview=audit)


def build():
    geometry=load(EXT)
    profile=load(PROFILE)
    assert geometry['origin']==profile['origin'] and geometry['datumM']==profile['datumM']
    parts=pavement(geometry)
    road=project(np.concatenate(list(parts.values())))
    assert road.is_valid and 28000<road.area<29000
    gis=official()
    with scene(ASSETS) as glb:
        floors,guards=ground_and_guards(glb,road,gis)
        raw,stats=atlas(parts,floors,guards)
        tree=trees(glb,parts)
    assert not tree['treeReview']['fixtures'] and not tree['treeReview']['grove']
    assert tree['canopySHA256']==load(ROOT/'road-audit.json')['current']['glbSha256']
    assert tree['packedSHA256']==load(ASSETS/'dist/city.json')['sha256']
    assert tree['outerSHA256']==load(ROOT/'overview-forest.json')['sha256']
    refs=[EXT,PROFILE,ROOT/'fixture-review.json',ROOT/'overview-forest.json',
          SRC/'river-corridor.wkb',ASSETS/'map.json',ASSETS/'walk.json',ASSETS/'walk-grid.bin']
    report=dict(scope='갈현고가교 연장부가 실제로 표시되는 경우에 한해 적용하는 웹 지표 가림 후보. 지형 모델 수정과 토목 공사 실측을 의미하지 않는다.',
        crs='EPSG:5186',origin=list(ORIGIN),datumM=55,estimate=True,approved=False,applied=False,navigable=False,
        sources=gis['sources'],inputs={str(f.relative_to(SITE)):digest(f) for f in refs},
        geometrySHA256=digest(EXT),asphaltAreaM2=round(road.area,4),
        raster=dict(file=OUTPUT.name,width=SIDE*2,height=SIDE,pixelMetres=1/SCALE,
                    format='RGB8 PNG, north up, NoColorSpace, NearestFilter, flipY=true',
                    tiles=[dict(end=k,lowerLeftEN=list(ll),offsetX=j*SIDE,pixels=SIDE) for j,(k,ll) in enumerate(TILES.items())],
                    packing='R=255 for eligible fragments. Asphalt height in metres = (256*G+B)/100 - 128.',
                    layers=sorted(floors),biasM=BIAS,edgeInsetM=CLEARANCE,cornerBoundM=round(CLEARANCE+np.sqrt(.5)/SCALE,6),
                    bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()),
        checks=['신규 포장 삼각형과 기존 지표 삼각형의 수평 교차 영역마다 모든 경계 꼭짓점의 선형 표고 차이를 검사했다.',
                '두 창의 색상 후보는 새 포장 위에만 있다. 최종 모든 화소 사각형의 네 모서리와 내부에서 건물·도로·보행로·하천·조경 보호 도형과의 교차가 없다.',
                'R=255 중에서도 원본 상대 높이가 포장 높이에서 3cm를 뺀 값 이상인 지표 조각만 가린다. 경사진 표면의 접합 오차를 줄이는 표시 여유다.',
                '기존 입체 교량, 평면 덮개, 건물, 식생의 좌표·고도나 보행 충돌선과 격자를 바꾸지 않는다. 보호 도형의 수평 중첩 면적은 절토 면적이 아니다.',
                'canopy는 Canopy_Leaf0~4 순서의 전역 0기반 수관 번호, outer는 위성 표본의 0기반 순서다. 수관은 실제 가로수가 아닌 추정 외곽선과 최고점 기준의 보수적인 표시 보류 후보이다.',
                '실제 수목·가로등은 시 원자료 ID와 기존 보류 87그루까지 포함해 포장 12m 이내를 검사했다. 위성 표본은 개별 수목 조사 결과가 아니다.'],
        **stats,**tree)
    return raw,(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    opt=parser.parse_args()
    png,record=build()
    if opt.check:
        assert OUTPUT.read_bytes()==png and REPORT.read_bytes()==record
    else:
        if not OUTPUT.exists() or OUTPUT.read_bytes()!=png:OUTPUT.write_bytes(png)
        REPORT.write_bytes(record)
    r=json.loads(record)
    print(r['summary'],r['raster'])
    print('Estimated overlaps',len(r['canopy']),len(r['outer']),'fixtures',r['treeReview']['fixtures'])
