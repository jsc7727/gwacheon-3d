"""A free-standing roof hypothesis for B_13531. Does NOT open or edit Blender.

From the project root use packages/gis/.venv/bin/python -B apps/blender/studies/real/north-review/roof-study/south_roof.py
Add --write to save a roof-only GLB and measurements next to this script.
Only read the r2 schedules, 4 GIS corners, archived image measurements and GLB extract. No photos are distributed.
"""
from pathlib import Path
from collections import Counter, defaultdict
from hashlib import sha256
import argparse, json, struct, math

import numpy as np
import shapely as sh

HOME = Path(__file__).resolve().parent
SOURCE = HOME
FIELD = Path('apps/blender/review-queue/20261216-north/field')
GIS = Path('packages/gis')
R2 = Path('apps/blender/review-queue/20261216-north/r2')
ID = 'B_13531'
ORIGIN = np.array([198450.,534750.])
H = 14.86
THICKNESS = .063
# West elevation in the frozen r2 source. Its abscissa is measured from
# the NORTH end of the west wall. These slopes are estimates, NOT a survey.
NORTH_RUN = 5.606
TOP_TRIM = 14.664+.073+.072
SOUTH_SLOPE = .292
NORTH_SLOPE = .345
# DSC06741, 1920 x 1724, perspective and camera height unknown. Approximate
# image marks. North/south depth cannot be recovered from this elevation.
# Front wall 376..1518, front surface at the pier y1575, eave y553,
# visible ridge y414, dormer sill y517, upper lip y386. The dormer appears
# ABOVE the ridge in the image, so do not interpret pixel order as elevation.
PX = dict(facade=[376,1518],grade=1575,eave=553,ridge=414,cap=386,sill=517,
          glassBottom=508,glassTop=431,dormer=[1101,1371],glass=[1130,1346],divider=1191,
          front4Top=626,front4Bottom=797)
COLORS = dict(StandingSeam=(.151,.19,.236,.64,.52), Rear=(.192,.216,.242,.55,.55),
              Apron=(.085,.107,.13,.63,.44), Folds=(.24,.286,.314,.70,.39),
              WindowFrame=(.038,.047,.057,.58,.36), Reveal=(.047,.063,.077,.46,.51),
              SmallGlass=(.09,.172,.229,.28,.22), LargeGlass=(.137,.22,.28,.26,.2))


def read(p):
    return json.loads(p.read_bytes())


def checksum(p):
    return sha256(p.read_bytes()).hexdigest()


def require(ok,message):
    if not ok:
        raise ValueError(message)


def image_z(y):
    """Height fraction in the frontal image. Diagnostic, not calibrated."""
    return H*(PX['grade']-y)/(PX['grade']-PX['cap'])


def build_roof():
    row = read(R2/'sources/south-houses-review.json')[ID]
    require(abs(row['gis']['height']-H)<1.e-6 and row['gis']['floors']==4,'Wrong title')
    geo = next(x for x in read(GIS/'generated/meshes.json') if x['name']==ID)
    sw,se,ne,nw = ring = np.array([geo['vertices'][k][:2] for k in [4,3,7,5]])
    width,depth = np.linalg.norm(se-sw),np.linalg.norm(sw-nw)
    require(abs(width-13.033)<.002 and abs(depth-12.724)<.002,'Wrong footprint')
    ground = row['gis']['groundM']
    ridge = depth-NORTH_RUN
    front = TOP_TRIM-ridge*SOUTH_SLOPE
    back = TOP_TRIM-NORTH_RUN*NORTH_SLOPE
    # Keep the two existing projected eave lines. The 51 mm between
    # the r2 west trim and the height limit is available for the ridge.
    slope = (H-front)/ridge
    def h(y):
        return front+slope*y if y<=ridge else H-(H-back)*(y-ridge)/NORTH_RUN
    def x(p):
        return width*(p-PX['facade'][0])/(PX['facade'][1]-PX['facade'][0])
    def point(a,b,z):
        # Bilinear conversion preserves all four independent GIS corners.
        w,t = a/width,b/depth
        xy = (1-t)*((1-w)*sw+w*se)+t*((1-w)*nw+w*ne)
        return (*xy,z)
    # The window is lower than the model's peak. Estimate the location
    # on the slope by matching the frontal sill fraction. No rear photo
    # resolves the cheek depth. Carry the cheeks only up to the ridge.
    d = (image_z(PX['sill'])-front)/slope
    pane_base,pane_top = image_z(PX['glassBottom']),image_z(PX['glassTop'])
    cap = H-.089
    a,b = map(x,PX['dormer'])
    m,n = map(x,PX['glass'])
    middle = x(PX['divider'])
    xs = [0.,a,m,middle-.042,middle+.042,n,b,width]
    ys = [0.,d,ridge,depth]
    zs = [h(d),pane_base,pane_top,cap-.093,cap]
    for grid in (xs,ys,zs):
        require(min(np.diff(grid))>.015,'Invalid cross-section')
    groups = defaultdict(list)
    def face(name,*p):
        for i in range(1,len(p)-1):
            groups[name].append([p[0],p[i],p[i+1]])
    def top(x,y):
        return point(x,y,h(y))
    def low(x,y):
        return point(x,y,h(y)-THICKNESS)
    for left,right in zip(xs,xs[1:]):
        for y0,y1 in zip(ys,ys[1:]):
            # Replace, rather than overlap, the footprint of the protruding
            # dormer. The inward-facing liner excludes any interior detail.
            if y0==d and a<=left and right<=b:
                face('StandingSeam',point(left,d,cap),point(right,d,cap),top(right,ridge),top(left,ridge))
            else:
                face('Rear' if y0==ridge else 'StandingSeam',
                     top(left,y0),top(right,y0),top(right,y1),top(left,y1))
            face('Apron',low(left,y0),low(left,y1),low(right,y1),low(right,y0))
        face('Apron',low(left,0),low(right,0),top(right,0),top(left,0))
        face('Apron',low(right,depth),low(left,depth),top(left,depth),top(right,depth))
    for y0,y1 in zip(ys,ys[1:]):
        face('Apron',low(0,y1),low(0,y0),top(0,y0),top(0,y1))
        face('Apron',low(width,y0),low(width,y1),top(width,y1),top(width,y0))
    for z0,z1 in zip(zs,zs[1:]):
        face('Apron',point(a,d,z0),point(a,d,z1),top(a,ridge))
        face('Apron',point(b,d,z1),point(b,d,z0),top(b,ridge))
        for i in range(1,len(xs)-2):
            l,r = xs[i:i+2]
            def rect(y):
                return [point(xx,y,zz) for xx,zz in ((l,z0),(r,z0),(r,z1),(l,z1))]
            if i in (2,4) and z0==pane_base:
                p,q = rect(d),rect(d+.081)
                face('SmallGlass' if i==2 else 'LargeGlass',*q)
                for k in range(4):
                    j = (k+1)%4
                    face('Reveal',p[k],p[j],q[j],q[k])
            else:
                face('WindowFrame' if z0!=zs[-2] else 'Folds',*rect(d))
    # Slim raised roof folds, counted approximately on the south photo.
    # Leave the unobserved north slope plain. End the folds before the cap.
    ribs = 29
    for i in range(1,ribs+1):
        centre = i*width/(ribs+1)
        start,end = .061,(d if a-.03<centre<b+.03 else ridge)-.135
        def rib(y):
            return [point(centre+dx,y,h(y)+dz) for dx,dz in
                    ((-.015,-.003),(.015,-.003),(.01,.026),(-.01,.026))]
        lo,hi = rib(start),rib(end)
        face('Folds',*lo)
        face('Folds',*reversed(hi))
        for j in range(4):
            k=(j+1)%4
            face('Folds',lo[j],hi[j],hi[k],lo[k])
    check = dict(buildingId=ID,estimate=True,approved=False,applied=False,verifiedElevation=False,
                 originalBodyModified=False,roofOnly=True,crs='EPSG:5186',origin=ORIGIN.tolist(),datumM=55,
                 heightM=H,groundM=ground,gisCornersENU=ring.tolist(),spanM=width,depthM=depth,
                 westReference=dict(r2PeakM=TOP_TRIM,northRunM=NORTH_RUN,southRunM=ridge,
                                    northSlope=NORTH_SLOPE,southSlope=SOUTH_SLOPE),
                 plan=dict(eaveSouthM=front,eaveNorthM=back,ridgeM=H,southSlope=slope,
                           northSlope=(H-back)/NORTH_RUN,metalThicknessM=THICKNESS,
                           ridgeLine=[top(0,ridge),top(width,ridge)],southFoldCount=ribs),
                 dormer=dict(leftM=a,rightM=b,centreFraction=(a+b)/(2*width),widthM=b-a,
                             frontSetbackM=d,roofRunM=ridge-d,glassRecessM=.081,
                             sillM=h(d),headM=cap,paneBottomM=pane_base,paneTopM=pane_top,
                             glassIntervalsM=[[m,middle-.042],[middle+.042,n]]))
    return {k:np.array(v)for k,v in groups.items()}, check


def inspect(groups,report):
    f=report['plan']
    tri=np.vstack(list(groups.values()))
    normals=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    area=np.linalg.norm(normals,axis=1)*.5
    require(np.isfinite(tri).all() and area.min()>1.e-8,'Collapsed faces')
    require(abs(tri[:,:,2].max()-H)<1.e-8,'Height limit')
    boundary=sh.Polygon(report['gisCornersENU'])
    projected=sh.union_all(sh.polygons(tri[normals[:,2]>1.e-8,:,:2]))
    error=boundary.symmetric_difference(projected).area
    require(error<.00001,'Horizontal projection leak')
    vertices,ix=np.unique(tri.reshape(-1,3).round(8),axis=0,return_inverse=True)
    edges=Counter((i,j) for a,b,c in ix.reshape(-1,3) for i,j in ((a,b),(b,c),(c,a)))
    require(all(n==edges[j,i]==1 for (i,j),n in edges.items()),'Open or flipped edge')
    # Height control uses the existing west elevation, not a surveyed ridge.
    # Compare separately with the frontal height fractions of the photograph.
    # The ridge is farther from the photographer than the dormer sill.
    heights={k:image_z(PX[k]) for k in ('grade','eave','ridge','cap','sill','glassBottom','glassTop','front4Top','front4Bottom')}
    report['imageComparison']=dict(pixels=PX,normalisedM=heights,
        apparentRatio=(PX['eave']-PX['sill'])/(PX['eave']-PX['ridge']),
        sillFractionOfModelSlope=(report['dormer']['sillM']-f['eaveSouthM'])/(H-f['eaveSouthM']),
        pixelRatioRunM=report['westReference']['southRunM']*(PX['eave']-PX['sill'])/(PX['eave']-PX['ridge']),
        eaveDifferenceM=heights['eave']-f['eaveSouthM'],
        fourthFloorTopToEaveRatio=(PX['front4Top']-PX['eave'])/(PX['grade']-PX['cap']),
        gauge='DSC06741 정면 사진에서 지면~돌출창 지붕을 14.86m로 정규화한 단순 비례다. ' 
              '마루는 더 먼 곳에 있어 창 지붕보다 낮게 투영된다. 픽셀을 실측 좌표로 간주하지 않는다.')
    # Local r2 south elevation, before and after the offsets used by Face.sash.
    source=R2/'sources/south_houses.py'
    require(checksum(source)=='c5141ac29fe3922aa012349de5c5ac94d7a5ae3868a4ac31ad984f3659dc5119',
            'Different r2 window dimensions')
    ids=[('left',197,289,11.346,13.158),('centre',321,485,10.824,13.193),
         ('right',521,623,10.824,13.193)]
    underside=f['eaveSouthM']-THICKNESS
    affected=[]
    for name,a,b,lo,hi in ids:
        m=hi+.064
        affected.append(dict(name=name,alongSouthM=[(i-168)*report['spanM']/512 for i in (a,b)],
                             existingGlassM=[lo,hi],frameHeadM=m,
                             aboveOuterEaveM=m-f['eaveSouthM'],aboveLinerM=m-underside))
    old=np.load(SOURCE/'old.npz')
    original={}
    for key,faces in old.items():
        if key==ID or '_Roof_' in key or '_Equipment_' in key:
            z=faces[:,:,2]
            original[key]=dict(minM=z.min(),maxM=z.max(),aboveHeightLimitM=max(0.,z.max()-H))
    require(abs(original[ID]['maxM']-H)<.0001,'Unexpected retained body height')
    # If the fourth-floor window takes its entire normalised photograph
    # interval, the r2 sill below and 3F head can meet. Do not move either.
    current3Top=4.037+3.371+2.196+.064
    photo4Sill=heights['front4Bottom']-.089
    report['heightConvention']='평면은 도시 EN, 치수와 최고점은 기단 상대 m. GLB만 기준고 55m를 뺀 지반을 포함하는 도시 좌표로 저장한다.'
    report['plan']['ridgeLineENU']=[[x,y,z+report['groundM']-55]for x,y,z in f['ridgeLine']]
    report['conflicts']=dict(joinableWithoutChange=False,
        r2ThirdFrameTopM=current3Top,photoScaledFourthSillM=photo4Sill,
        fourthToThirdGapIfDirectRescaleM=photo4Sill-current3Top,flatBodyOcclusion='기존 본체는 전체 외곽에서 14.86m까지 올라온다. '
            '후보는 그 안쪽에 들어가서 본체를 유지한 상태로는 지붕을 겹쳐 볼 수 없다.',
        existingGLBReference=original,currentEaveBandM=[13.633,13.758],
        southFrameConflicts=affected,southLinerM=underside,
        existingEaveBandAboveNewTopM=13.758-f['eaveSouthM'],
        minimumEaveToPreserveR2FramesM=max(q['frameHeadM'] for q in affected)+THICKNESS,
        openingHeightIfOldEaveKeptM=H-13.758,
        imageFourthFloorGapM=heights['eave']-heights['front4Top'],
        note='창틀 상단과 처마의 높이 중첩은 남측 입면에서의 수직 비교다. '
             '실측값이나 돌출면 사이 실제 관통 깊이가 아니다. 원래 Roof2와 장비의 상단은 이미 대장 높이 위다.')
    report['tests']=dict(triangles=len(tri),distinctVertices=len(vertices),unpairedEdges=0,
        minimumTriangleM2=float(area.min()),planAreaM2=boundary.area,projectedM2=projected.area,
        projectedDifferenceM2=error,minimumZ=float(tri[:,:,2].min()),maximumZ=float(tri[:,:,2].max()),
        details='돌출창 자리에 기존 지붕 상면을 남기지 않았다. 뒤편의 미확인 시설, 내부 다락과 상부 구조체는 제외했다.')
    gallery=read(FIELD/'south-evidence.json')['gallery']
    report['photos']=[]
    for g in gallery:
        if g['title'][:8] in ('DSC06741','DSC06657','DSC06660'):
            require(any(im['sha256']==g['sha256'] for im in read(FIELD/'south-gallery.json')),'Unknown photo checksum')
            report['photos'].append(g)
    q=read(R2/'queue.json')
    report['sources']=dict(r2QueueSHA256=checksum(R2/'queue.json'),r2ModuleSHA256=checksum(source),
         r2EditorSHA256FromQueue=next(r['sha256']for r in q['entries']if r['id']==ID),
         priorGLBExtractSHA256=checksum(SOURCE/'old.npz'),gisSHA256=checksum(GIS/'generated/meshes.json'),
         sourceContext='동일 본체·기단·상부 보존을 전제로 검토한 r2의 참고 자료다. 기존 GLB에서 해당 동만 추출한 old.npz를 사용했다. Blender 사본을 열거나 덮어쓰지 않았다.',
         views=[dict(date='2026-06',note=note,url=f'https://map.kakao.com/?panoid={pid}&pan={pan}&tilt={tilt}&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW')
                 for pid,pan,tilt,note in [(1211808541,71,-12,'서쪽 박공선과 다락창. 지붕 실측 배율로 사용하지 않음.'),
                                           (1211805676,355,-11,'남쪽 우측 지붕창과 중앙 격자 관찰. 격자는 입면 범위.')]])
    report['limits']=[
        '단독 지붕만 만든 임시 가설이다. 원본·r2·r3에 적용하지 않는다. 치수는 사진과 r2 서면선의 상대 비례이며 원점·외곽·대장 높이는 고정했다.',
        '용마루 방향은 서면 박공과 남면 처마에서 추정한다. 북측은 형상 근거가 없어 무늬를 만들지 않았다. 금속 이음 수와 색·지붕창 뒷길이와 양옆 귀는 모형 가정이다.',
        '기존 남면 4층의 높이·창 분할과 처마 띠를 함께 재검토해야 한다. 북·동측 상단의 기존 가상 창과 후면 처마, 서면 장식선도 같이 검수해야 한다.',
        '본체를 잘라내거나 기존 Roof2·Equipment를 삭제하지 않았다. 별도 사본에서 상단 정합을 확인하기 전에는 기존 모형과 합치지 않는다.']


def glb(groups,report):
    # Coordinates in the file are district-local X east, Y up, Z south.
    binary=bytearray()
    doc=dict(asset=dict(version='2.0',generator='Isolated roof study'),scene=0,
             scenes=[dict(nodes=[0])],nodes=[dict(name='THE_SOUTH_RoofStudy',mesh=0,
                extras=dict(buildingId=ID,estimate=True,approved=False,applied=False,notNavigable=True))],
             meshes=[dict(primitives=[])],materials=[],accessors=[],bufferViews=[],buffers=[])
    def accessor(v):
        arr=np.asarray(v,dtype='<f4')
        item=dict(bufferView=len(doc['bufferViews']),componentType=5126,count=len(arr),type='VEC3',
                  min=arr.min(0).tolist(),max=arr.max(0).tolist())
        doc['bufferViews'].append(dict(buffer=0,byteOffset=len(binary),byteLength=arr.nbytes,target=34962))
        binary.extend(arr.tobytes())
        doc['accessors'].append(item)
        return len(doc['accessors'])-1
    pivot=np.array([*np.mean(report['gisCornersENU'],axis=0),H])
    pivot[2]+=report['groundM']-55
    transform=lambda xyz: xyz[..., [0,2,1]]*[1,1,-1]
    doc['nodes'][0]['translation']=transform(pivot).tolist()
    for key,tri in groups.items():
        p=transform(tri+[0,0,report['groundM']-55]-pivot)
        n=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
        n/=np.linalg.norm(n,axis=1,keepdims=True)
        rgb=COLORS[key]
        doc['meshes'][0]['primitives'].append(dict(material=len(doc['materials']),mode=4,
                attributes=dict(POSITION=accessor(p.reshape(-1,3)),NORMAL=accessor(np.repeat(n,3,axis=0)))))
        doc['materials'].append(dict(name=key,pbrMetallicRoughness=dict(
                baseColorFactor=[*rgb[:3],1],metallicFactor=rgb[3],roughnessFactor=rgb[4])))
    doc['buffers'].append(dict(byteLength=len(binary)))
    meta=json.dumps(doc,separators=(',',':'),allow_nan=False).encode()
    meta+=b' '*(-len(meta)%4)
    data=struct.pack('<4sIII4s',b'glTF',2,28+len(binary)+len(meta),len(meta),b'JSON')+meta
    return data+struct.pack('<I4s',len(binary),b'BIN\0')+binary


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    action=parser.add_mutually_exclusive_group()
    action.add_argument('--write',action='store_true')
    action.add_argument('--check',action='store_true',help='Compare the generated mesh and measurements with the stored study.')
    args=parser.parse_args()
    groups,report=build_roof()
    inspect(groups,report)
    data=glb(groups,report)
    report['glbSHA256']=sha256(data).hexdigest()
    if args.check:
        if (HOME/'B_13531-roof.glb').read_bytes()!=data:
            raise ValueError('Roof mesh changed')
        if json.loads((HOME/'inspection.json').read_text())!=json.loads(json.dumps(report,allow_nan=False)):
            raise ValueError('Roof measurements changed')
    if args.write:
        for name,blob in [('B_13531-roof.glb',data),('inspection.json',(
                json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False)+'\n').encode())]:
            with (HOME/name).open('xb') as f:
                f.write(blob)
    print(report['tests'],report['conflicts']['southFrameConflicts'])


if __name__=='__main__':
    main()
