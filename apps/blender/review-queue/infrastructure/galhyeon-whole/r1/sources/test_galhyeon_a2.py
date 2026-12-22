"""Audit an isolated Galhyeon P2–A2 GLB, independent of Blender.

python -B test_galhyeon_a2.py --glb /path/Galhyeon-P2-A2.glb --report /tmp/new.json

The archived r3 is read-only. Numeric contacts, footprint overlaps and the
A2 estimate cannot establish surveyed levels or structural/traffic clearance.
"""
import argparse
from collections import Counter, defaultdict
import json
import math
import mmap
from pathlib import Path
import re

import numpy as np

import test_galhyeon_line as line
from test_galhyeon_line import (ORIGIN, ROOT, PIERS, SIDES, Ground, close,
                                 digest, enu_matrix, extent, load, member,
                                 read_glb, require, rounded, rr)

ARCHIVE = ROOT.parents[1]/'apps/blender/review-queue/infrastructure/galhyeon-line/r3'
BASELINE = ARCHIVE/'Galhyeon-P2-P12.glb'
BASELINE_SHA = '593997d7358e62b57b8444de03ae39a011530245a67e0c89d5a297b17d012c07'
SOURCE = ROOT/'galhyeon-abutment-review.json'
NEW = 'P12-A2'
SEGMENTS = [*line.SEGMENTS, NEW]
STATIONS = [*PIERS, 'A2']
STEEL = {('P12','Pier',f'P12_{side}_BearingNext{i}','Steel')
         for side,_ in SIDES for i in range(1,8)}
BEARINGS = {f'A2_{side}_BearingPrev{i}' for side,_ in SIDES for i in range(1,8)}
EPS = line.EPS


def metadata(path, checksum):
    require(digest(BASELINE)==BASELINE_SHA,'Original P2-P12 r3 changed')
    original, stations = line.metadata(BASELINE,BASELINE_SHA)
    meta = load(path.with_name('metadata.json'))
    require(meta['outputs'][path.name]==checksum,'GLB checksum disagrees with metadata')
    blend = BASELINE.with_suffix('.blend')
    parent = dict(name=blend.name,sha256=digest(blend),
                  metadataSHA256=digest(BASELINE.with_name('metadata.json')),
                  glbSHA256=BASELINE_SHA,partCount=original['partCount'],changedSeats=len(STEEL))
    require(parent['sha256']==original['outputs'][blend.name] and
            all(meta['parent'][k]==v for k,v in parent.items()),'Parent r3 identity or change count')
    require(meta['notNavigable'] is True and
            meta['terminalDetail']==dict(jointInsetM=.45,plaqueInsetM=.666,plaqueCount=2),
            'Terminal study status or detail schedule')
    fit = meta['fit']
    require(fit['sourceSHA256']=={**original['fit']['sourceSHA256'],SOURCE.name:digest(SOURCE)},
            'Reference sources differ from r3 + A2 candidate')
    for doc in (meta,fit):
        require(doc['estimate'] is True and doc['approved'] is False and
                not doc.get('applied') and not doc.get('verifiedElevation'),
                'Expected unapproved visual estimate')
    require(fit['datumM']==55 and fit['crs']=='EPSG:5186','Wrong map reference')
    close(fit['origin'],ORIGIN,'Wrong origin')
    require([p['label'] for p in fit['piers']]==STATIONS,'Expected ordered P2–P12, A2')
    require([s['segment'] for s in meta['segments']]==SEGMENTS,'Wrong span sequence')
    for old,now in zip(original['fit']['piers'],fit['piers'][:-1],strict=True):
        for field in ('centre','along','across','groundZs','footingZs','crownZ','stationM'):
            close(now[field],old[field],old['label']+' changed: '+field,1.e-6)
    for old,now in zip(original['segments'],meta['segments'][:-1],strict=True):
        require(all(now[k]==old[k] for k in ('kind','medianScreen','bays')),
                old['segment']+' changed from r3')
    require(meta['segments'][-1]['kind']=='light' and
            meta['segments'][-1]['medianScreen'] is False,'Incorrect P12-A2 span type')
    ref = load(SOURCE)
    require(ref['crs']==fit['crs'] and ref['datumM']==fit['datumM'] and
            ref['estimate'] and not ref['approved'] and not ref['applied'],'A2 reference')
    close(ref['origin'],ORIGIN,'A2 origin')
    candidate, end = ref['candidate'],fit['piers'][-1]
    for field in ('centre','along','across','crownZ','stationM'):
        close(end[field],candidate[field],'A2 differs from candidate: '+field)
    a = {k:np.asarray(end[k],dtype=float) for k in ('centre','along','across')}
    require(all(v.shape==(2,) and np.isfinite(v).all() for v in a.values()),'Bad A2 coordinates')
    a['right'] = a['along'][::-1]*[1,-1]
    a['z'] = float(end['crownZ'])
    close(np.linalg.norm(a['along']),1.,'A2 unit axis')
    close(a['right']@a['across'],1.,'A2 transverse scale')
    close(a['centre']+ORIGIN,candidate['centreXY5186'],'A2 absolute centre')
    stations['A2'] = a
    centres = np.array([stations[k]['centre'] for k in STATIONS])
    lengths = np.linalg.norm(np.diff(centres,axis=0),axis=1)
    close(lengths,[s['lengthM'] for s in meta['segments']],'Segment lengths',EPS)
    close(lengths,fit['segmentLengthsM'],'Fit segment lengths',EPS)
    close(lengths.sum(),fit['spanM'],'Fit total length',EPS)
    close(lengths[-1],candidate['axisM'],'P12-A2 candidate length',EPS)
    require(meta['segments'][-1]['bays']==2*round(lengths[-1]/6),'Terminal frame bay count')
    return meta,stations


def _read_node(node,doc,data):
    props = node.get('extras',{})
    name = node['name']
    require(not node.get('children') and 'skin' not in node,'Unexpected hierarchy: '+name)
    matrix = enu_matrix(node)
    prim, = doc['meshes'][node['mesh']]['primitives']
    require(prim.get('mode',4)==4 and not prim.get('targets'),'Not triangles: '+name)
    attrs = prim['attributes']
    xyz = data(attrs['POSITION'],True) @ matrix[:3,:3].T + matrix[:3,3]
    normal = data(attrs['NORMAL'],True) @ matrix[:3,:3].T
    ix = data(prim['indices'],False)
    require(len(ix)>0 and ix.max()<len(xyz) and normal.shape==xyz.shape,'Bad indexing: '+name)
    material = doc['materials'][prim['material']]
    finish = props.get('finish',material['name'].rsplit('_',1)[-1])
    key = (props['segment'],props['category'],props['part'],finish)
    require(all(isinstance(s,str) and s for s in key),'Bad member label: '+name)
    return key,xyz,normal,ix,material


def tilted_plate(old,stations):
    """Reconstruct only the upper 53 mm plate from its *r3 export*.

    Recover the skewed pier coordinates, then evaluate the transverse
    interpolation on the new longitudinal grade. All lower steel stays fixed.
    """
    a,b = stations['P12'],stations['A2']
    xy = old[:,:2]
    local = (xy-a['centre'])@np.linalg.inv(np.stack([a['across'],a['along']]))
    upper = old[:,2] > old[:,2].max()-.060
    close(old[upper,2].max()-old[upper,2].min(),.053,'P12 plate thickness',.0003)
    require(upper.any() and not upper.all(),'Missing lower bearing steel')
    x,y = local[upper].T
    require((y>0).all(),'P12 plate on wrong side')
    chord = b['centre']-a['centre']
    t = y/np.linalg.norm(chord)
    predicted = old.copy()
    predicted[upper,:2] = a['centre']+x[:,None]*a['across'] + t[:,None]*(
        chord+x[:,None]*(b['across']-a['across']))
    predicted[upper,2] += t*(b['z']-a['z'])
    return predicted


def compare_archived(key,old,new,stations):
    """Check world-space points, winding and materials, allowing GLB reindexing."""
    _,points,normals,indices,material = old
    _,xyz,n,ix,mat = new
    require(mat==material,'Changed r3 material: '+str(key))
    require(indices.shape==ix.shape,'Changed triangle count: '+str(key))
    if key in STEEL:
        points = tilted_plate(points,stations)
    if np.array_equal(indices,ix) and points.shape==xyz.shape:
        error = float(np.abs(points-xyz).max())
        if key not in STEEL:
            close(n,normals,'Changed r3 normals: '+str(key),.0001)
    else:
        # A regenerated set of normals can split the upper steel plate's
        # vertices. The original ordered triangle corners still have to match.
        error = float(np.abs(points[indices]-xyz[ix]).max())
        if key not in STEEL:
            close(n[ix],normals[indices],'Changed r3 corner normals: '+str(key),.0001)
    require(error<=.00012,f'Changed r3 geometry: {key}, {error:.6f} m')
    return error


def scan(raw,archive,stations):
    doc,data = read_glb(raw)
    prev,old_data = read_glb(archive)
    original = {node['name']:node for node in prev['nodes']}
    require(len(original)==len(prev['nodes'])==4859,'Unexpected r3 inventory')
    saved,groups = {},{}
    counts,by_segment,finishes = Counter(),defaultdict(Counter),Counter()
    minimum,low,high = math.inf,np.full(3,np.inf),np.full(3,-np.inf)
    unchanged,adjusted,seen = [],{},set()
    for node in doc['nodes']:
        name = node['name']
        require(name not in seen,'Duplicate object: '+name)
        seen.add(name)
        props = node['extras']
        require(props.get('spanId')=='P2-A2' and props.get('estimate') is True and
                props.get('notNavigable') is True and not props.get('buildingId'),
                'Not a separate estimate: '+name)
        cur = _read_node(node,doc,data)
        key,xyz,n,ix,material = cur
        segment,cat,part,finish = key
        require(key not in groups,'Duplicate member: '+str(key))
        if segment=='A2':
            require(cat=='Abutment' and part.startswith('A2_'),'A2 ownership: '+name)
        elif segment in PIERS:
            require(cat=='Pier' and part.startswith(segment+'_'),'Pier ownership: '+name)
        else:
            require(segment in SEGMENTS and cat in ('Deck','Girders'),'Span ownership: '+name)
        if segment not in (NEW,'A2'):
            require(name in original,'Extra or renamed r3 object: '+name)
            source=original.pop(name)
            require(props==dict(source['extras'],spanId='P2-A2'),'Changed r3 extras: '+name)
            old = _read_node(source,prev,old_data)
            require(old[0]==key,'Changed r3 part: '+name)
            error = compare_archived(key,old,cur,stations)
            if key in STEEL:
                adjusted[key]=error
            else:
                unchanged.append(error)
        close(np.linalg.norm(n,axis=1),1.,'Non-unit normals: '+name,.002)
        tris = xyz[ix]
        cross = np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0])
        area = np.linalg.norm(cross,axis=1)*.5
        require(area.min()>1.e-10,'Degenerate triangle: '+name)
        require((np.einsum('ij,ij->i',cross,n[ix].mean(axis=1))>0).all(),
                'Normal/winding mismatch: '+name)
        minimum = min(minimum,float(area.min()))
        low,high = np.minimum(low,xyz.min(axis=0)),np.maximum(high,xyz.max(axis=0))
        groups[key]=len(ix)
        counts[cat]+=len(ix)
        by_segment[segment][cat]+=len(ix)
        finishes[finish]+=len(ix)
        if cat=='Abutment' or part=='A2_Plaque' or line.component_needed(cat,part,finish):
            saved[key]=tris
    require(not original,'Missing r3 objects: '+str(list(original)[:5]))
    require(set(adjusted)==STEEL,'P12 plate inventory')
    require(set(by_segment[NEW])=={'Deck','Girders'} and set(by_segment['A2'])=={'Abutment'},
            'Missing P12-A2 or abutment')
    require(np.all(low[:2]>[-850,-800]) and np.all(high[:2]<[850,750]),'Outside local GIS bounds')
    geometry=dict(nodes=len(doc['nodes']),triangles=sum(counts.values()),byLayer=dict(counts),
                  memberMaterialPairs=len(groups),bySegment=dict(by_segment),byFinish=dict(finishes),
                  minTriangleM2=minimum,boundsENU=rounded([low,high]))
    comparison=dict(r3SHA256=BASELINE_SHA,preservedObjects=len(unchanged),
                    maxPreservedDeltaM=max(unchanged),upperPlatesChecked=len(adjusted),
                    maxPlateDifferenceFromExpectedM=max(adjusted.values()))
    return saved,groups,geometry,comparison


def read_scene(path,stations):
    # Close after parsing to avoid masking validation errors with BufferError
    # when the exception still owns an accessor's memoryview.
    with path.open('rb') as src, BASELINE.open('rb') as ref:
        raw = mmap.mmap(src.fileno(),0,access=mmap.ACCESS_READ)
        archive = mmap.mmap(ref.fileno(),0,access=mmap.ACCESS_READ)
    result = scan(raw,archive,stations)
    raw.close()
    archive.close()
    return result


def local(points,station):
    """Return transverse, longitudinal and vertical metres relative to this station."""
    basis=np.stack((station['across'],station['along']))
    xy=(points[:,:2]-station['centre'])@np.linalg.inv(basis)
    return np.column_stack((xy,points[:,2]-station['z']))


def abutment(parts,stations,site):
    """Only the exposed upper cutaway is modelled. Never treat it as a footing."""
    row=stations['A2']
    members={k:v for k,v in parts.items() if k[0]=='A2'}
    inventory={k[2] for k in members}
    require({p for p in inventory if '_Bearing' in p}==BEARINGS,'A2 bearing count or IDs')
    for part in BEARINGS:
        require({k[3] for k in members if k[2]==part}=={'Seat','Edge','Steel','Pad','Bolt'},
                'Wrong A2 bearing layers: '+part)
    wall={'A2_Left_'+name for name in ('Facing','Coping','Slope','SlopeStrips','WallBand','Turf','Grass')}
    shelves={'A2_'+side+'_'+name for side,_ in SIDES for name in ('Ledge','Stop')}
    require(inventory==BEARINGS|wall|shelves,'Unexpected A2 components')
    require(len(members)==96 and sum(map(len,members.values()))==15380,
            'Unexpected A2 cutaway geometry count')
    supports={}
    for side,_ in SIDES:
        prefix='A2_'+side
        ledge=member(members,'A2','Abutment',prefix+'_Ledge','Cap')
        pts=local(ledge.reshape(-1,3),row)
        across=[-15.424,-.044] if side=='Left' else [.044,15.424]
        close([pts.min(axis=0),pts.max(axis=0)],
              [[across[0],-1.226,-2.858],[across[1],.241,-2.354]],
              prefix+' ledge position',EPS)
        # line.girders accepts Pier/Cap records. These aliases reference
        # the actual A2 ledge and bearing triangles only for contact tests.
        supports['A2','Pier',prefix+'_Cap','Cap']=ledge
        for i in range(1,8):
            for finish in ('Seat','Steel'):
                bearing=prefix+'_BearingPrev'+str(i)
                supports['A2','Pier',bearing,finish]=member(members,'A2','Abutment',bearing,finish)
    tris=np.concatenate(list(members.values()))
    points=np.unique(tris.reshape(-1,3),axis=0)
    frame=local(points,row)
    bounds=np.array([frame.min(axis=0),frame.max(axis=0)])
    close(bounds,[[-15.57,-4.0925,-6.969],[15.424,.241,-.67]],'A2 cutaway envelope',EPS)
    # Evaluate vertices, edge centres and triangle interiors, not just
    # the wall centre. Use the lowest member where samples share XY.
    samples=np.vstack((points,tris.mean(axis=1),((tris+np.roll(tris,1,axis=1))*.5).reshape(-1,3)))
    xy,index=np.unique(samples[:,:2],axis=0,return_inverse=True)
    lower=np.full(len(xy),np.inf)
    np.minimum.at(lower,index.reshape(-1),samples[:,2])
    terrain=site.heights(xy)
    gap=lower-terrain
    nearest=int(np.argmin(gap))
    masks=site.collisions(line.projection(tris))
    holds=[]
    if gap.min()<=0:
        holds.append('교대 상부 절단 모형과 원 지표 표본 간섭')
    if masks['buildings']['overlapIds']:
        holds.append('교대 상부와 건물 평면 중첩')
    return dict(label='A2',objects=len(members),triangles=len(tris),bearingSeats=len(BEARINGS),
                localBoundsM=rounded(bounds),groundSamples=len(xy),surfaceGapM=extent(gap),
                minimumGapSample=dict(localXY=rounded(xy[nearest]),terrainZ=rr(terrain[nearest]),
                                      modelZ=rr(lower[nearest])),
                projectedGroundComparison=masks,holdReasons=holds,
                limits='교대와 왼쪽 옹벽의 윗부분만 대조했다. 지표 위에 끝나는 단면이므로 아래 공간과 평면 중첩은 실제 기초나 통행 상태를 뜻하지 않는다.'),supports


def end_details(parts,stations):
    """Recover distances from the skewed, sloping end to both joints and labels."""
    a,b=stations['P12'],stations['A2']
    chord=b['centre']-a['centre']
    length=np.linalg.norm(chord)
    close(a['along'],b['along'],'Terminal station directions')
    close(chord/length,b['along'],'Terminal chord direction')
    def frame(tris):
        p=local(tris.reshape(-1,3),a)
        # Longitudinal distance is interpolated across two different skews.
        # Undo the transverse contribution at the far end before recovering t.
        change=(b['across']-a['across'])@a['along']
        t=p[:,1]/(length+p[:,0]*change)
        return p[:,0],length*(1-t),p[:,2]-t*(b['z']-a['z'])

    fronts=[]
    for side,direction in SIDES:
        joint=member(parts,NEW,'Deck',direction+'_Expansion','Joint')
        x,to_end,_=frame(joint)
        close([to_end.min(),to_end.max()],[.325,.575],direction+' expansion gap location',EPS)
        targets=[-15.85,0] if side=='Left' else [0,15.85]
        close([x.min(),x.max()],targets,direction+' expansion width',EPS)
        fronts.append(dict(direction=direction,fromA2M=extent(to_end),transverseM=extent(x)))
    plates={}
    for finish,n,offset in [('Paint',12,[-.002,.009]),('Charcoal',120,[.008,.012])]:
        sign=member(parts,NEW,'Deck','A2_Plaque',finish)
        x,along,z=frame(sign)
        # Recover the sloping barrier's inside face in the local section.
        h=z+.02*(15.69-.95)
        relief=15.69-.27+.08*(h-.41)/(1.14-.41)-np.abs(x)
        plates[finish]=[]
        for side,direction in SIDES:
            d=-1 if side=='Left' else 1
            mask=d*x>0
            label=direction+' A2 '+finish
            require(mask.sum()==n*3 and np.all(np.isin(mask.reshape(-1,3).sum(axis=1),[0,3])),
                    label+' sign triangle inventory')
            close(extent(relief[mask]),offset,label+' relief',.0002)
            u=d*(along[mask]-.666)
            if finish=='Paint':
                close(extent(u),[-.14,.14],label+' distance from A2')
                close(extent(h[mask]),[.652,.82],label+' height')
            else:
                # Include the 8 mm half-stroke beyond the two glyph paths.
                close(extent(u),[-.10847,.100],label+' lettering width')
                close(extent(h[mask]),[.678,.796],label+' lettering height')
            plates[finish].append(dict(direction=direction,triangles=n,fromA2M=extent(along[mask]),
                                       heightM=extent(h[mask]),reliefM=extent(relief[mask])))
    return dict(expansionByDirection=fronts,plaque=plates)


def verify(path):
    checksum=digest(path)
    meta,stations=metadata(path,checksum)
    parts,groups,geometry,comparison=read_scene(path,stations)
    comparison['parent']=meta['parent']
    require(geometry['nodes']==meta['partCount'] and geometry['triangles']==meta['triangles'],
            'Export count mismatch')
    terminal=end_details(parts,stations)
    site=Ground(geometry['boundsENU'])
    abut,supports=abutment(parts,stations,site)
    columns=[p for k in PIERS for p in line.pier_study(k,stations[k],parts,site)]
    spans,joints=[],[]
    previous=None
    for label in SEGMENTS:
        report,edges,slabs=line.deck_study(label,stations,parts,site)
        if previous is not None:
            joints.append(line.connection(label.split('-')[0],previous,(report,edges)))
        previous=report,edges
        rows=line.girders(label,stations,parts|supports if label==NEW else parts,site,slabs)
        names={k[2] for k in groups if k[:2]==(label,'Girders')
               and re.fullmatch(r'GH_(?:Light|Box)_(?:Anyang|Seongnam)\d+',k[2])}
        require(names=={r['part'] for r in rows},label+' girder inventory')
        for row in rows:
            for seat in row['bearings']:
                seat['support']='A2 ledge' if seat['part'].startswith('A2_') else 'pier cap'
        report['girders']=rows
        spans.append(report)
    beams=[b for s in spans for b in s['girders']]
    contacts=[r for b in beams for r in b['bearings']]
    require((len(columns),len(spans),len(joints),len(beams),len(contacts))==(22,11,10,130,260),
            'Incomplete P2-A2 inventory')
    require(len({r['part'] for r in contacts})==260,'Duplicate bearing assignment')
    def maximum(rows,key):
        return max((r[key] for r in rows if r[key] is not None),default=None)
    gaps=dict(shaftCap=maximum([p['capContact'] for p in columns],'worstAbsGapM'),
              capSeat=maximum([i['capToSeat'] for i in contacts],'worstAbsGapM'),
              bearingGirder=maximum([i['plateToGirder'] for i in contacts],'worstAbsGapM'),
              girderSlab=maximum([b['topContact'] for b in beams],'worstAbsGapM'),
              deckPlan=maximum(joints,'slabXYGapM'),deckLevel=maximum(joints,'slabZGapM'),
              surfaceStep=maximum(joints,'maxAsphaltStepM'))
    summary=dict(pierPairs=len(PIERS),columns=len(columns),segments=len(spans),joints=len(joints),
                 longitudinalGirders=len(beams),bearingContacts=len(contacts),
                 maximumModelGapsM=gaps,abutmentHeld=abut['holdReasons'],
                 roadHits=[p['part'] for p in columns if p['groundComparison']['carriageway']['overlapM2']>0],
                 pathHits=[p['part'] for p in columns if p['groundComparison']['walkPaths']['overlapM2']>0],
                 floatingBases=[p['part'] for p in columns if p['floatingM']>EPS],
                 totalChordM=rr(sum(r['chordM'] for r in spans)),
                 newSpanM=spans[-1]['chordM'],newGirderCount=len(spans[-1]['girders']),
                 columnsHeld=[p['part'] for p in columns if p['holdReasons']],
                 segmentsHeld=[s['segment'] for s in spans if s['holdReasons']
                               or any(g['holdReasons'] for g in s['girders'])],
                 jointsHeld=[p['pier'] for p in joints if p['holdReasons']],
                 minEstimatedSoffitGapM=min(b['surfaceGapM'][0] for b in beams),
                 minTerminalSoffitGapM=min(b['surfaceGapM'][0] for b in spans[-1]['girders']),
                 minAbutmentSurfaceGapM=abut['surfaceGapM'][0])
    inputs={f:digest(ROOT/f) for f in ('generated/meshes.json','generated/terrain.json',
            'generated/gardens.json','generated/street.json','source/15129912.zip',SOURCE.name)}
    inputs.update({'assets/'+f:digest(ROOT.parent/'assets'/f)
                   for f in ('walk-grid.bin','walk.json','stops.json')})
    inputs['r3/metadata.json']=digest(BASELINE.with_name('metadata.json'))
    require(digest(path)==checksum,'Source GLB changed while checking')
    return dict(glb=path.name,sha256=checksum,metadataSHA256=digest(path.with_name('metadata.json')),
                spanId='P2-A2',estimate=True,approved=False,applied=False,verifiedElevation=False,
                verifiedBackwall=False,crs='EPSG:5186',origin=ORIGIN.tolist(),datumM=55,
                scope='독립 지도 검토 사본의 수치 검사다. 실측·구조 검증·교통 및 보행 허용 판정은 수행하지 않았다.',
                geometry=geometry,sourceComparison=comparison,inputHashes=inputs,summary=summary,
                piers=columns,spans=spans,joints=joints,abutment=abut,endDetails=terminal,
                limitations=[
                    'P2–P12 r3의 기존 형상과 재질을 비교했다. P12의 새 경간을 향한 14개 상부 받침 강판만 경사를 반영했다.',
                    'A2 위치·교면 표고와 경사는 추정이다. 높이차는 모형과 평면 고속도로를 제외한 원 지표 삼각망 사이의 수치다.',
                    '기둥 기단과 보행로·차도·시설물의 겹침은 대조 대상으로 기록한다. 실제 기초·매입 깊이·통행 여유는 확인하지 않았다.',
                    '상판의 10개 내부 접합부와 A2 앞 신축이음은 별도로 대조했다. 양끝의 접근도로는 검증 범위에 포함하지 않았다.'])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--glb',type=Path,required=True)
    parser.add_argument('--report',type=Path,required=True)
    args=parser.parse_args()
    if args.report.exists() or args.report.is_symlink():
        parser.error('Choose a new report path. Existing files are never overwritten.')
    result=verify(args.glb)
    text=json.dumps(result,ensure_ascii=False,allow_nan=False,indent=2)+'\n'
    with args.report.open('x',encoding='utf-8') as out:
        out.write(text)
    print(json.dumps(result['summary'],ensure_ascii=False,allow_nan=False))


if __name__=='__main__':
    main()
