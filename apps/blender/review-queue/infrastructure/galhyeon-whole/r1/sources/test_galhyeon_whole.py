"""Independent checks of the isolated, estimated Galhyeon A1–A2 map model.

python -B test_galhyeon_whole.py --glb /path/Galhyeon-A1-A2.glb --report /tmp/new.json

Reuses the archived P2–A2 inspector and the P2–P12 contact and GIS queries.
No editor, city model, collision data or previous model is written.
"""
import argparse
from collections import Counter, defaultdict
import json
import math
import mmap
from pathlib import Path
import re

import numpy as np

import test_galhyeon_a2 as a2
import test_galhyeon_line as line
from test_galhyeon_line import (ROOT, ORIGIN, EPS, SIDES, Ground, close, digest, extent,
                                 load, member, read_glb, require, rounded, rr)

PARENT = a2.ARCHIVE.parents[1]/'galhyeon-a2/r1/Galhyeon-P2-A2.glb'
PARENT_SHA = '1be516bce3221a80b665edd8679b50656f581170e801e44dd0a409df8f17a316'
SOURCE = ROOT/'galhyeon-north-end-review.json'
PIERS = ['P1',*line.PIERS]
STATIONS = ['A1',*PIERS,'A2']
SEGMENTS = ['A1-P1','P1-P2',*a2.SEGMENTS]
STEEL = {('P2','Pier',f'P2_{side}_BearingPrev{i}','Steel')
         for side,_ in SIDES for i in range(1,8)}
NEW = {'A1','P1',*SEGMENTS[:2]}


def metadata(path,checksum):
    require(digest(PARENT)==PARENT_SHA,'Archived P2-A2 r1 changed')
    old,stations=a2.metadata(PARENT,PARENT_SHA)
    meta=load(path.with_name('metadata.json'))
    require(meta['outputs'][path.name]==checksum,'GLB hash mismatch')
    blend=PARENT.with_suffix('.blend')
    parent=dict(name=blend.name,sha256=digest(blend),glbSHA256=PARENT_SHA,
                metadataSHA256=digest(PARENT.with_name('metadata.json')),
                partCount=old['partCount'],changedSeats=len(STEEL))
    require(parent['sha256']==old['outputs'][blend.name] and
            all(meta['parent'][k]==v for k,v in parent.items()),'Parent or seat change count')
    require(meta['notNavigable'] is True and
            meta['terminalDetail']==dict(jointInsetM=.45,plaqueInsetM=.666,plaqueCount=4),
            'Terminal detail schedule')
    fit=meta['fit']
    source=load(SOURCE)
    for doc in (meta,fit,source):
        require(doc['estimate'] is True and doc['approved'] is False and
                not doc.get('applied') and not doc.get('verifiedElevation'),
                'Expected unapproved visual estimate')
    for doc in (fit,source):
        require(doc['datumM']==55 and doc['crs']=='EPSG:5186','Map datum or CRS')
        close(doc['origin'],ORIGIN,'Map origin')
    require(fit['sourceSHA256']=={**old['fit']['sourceSHA256'],SOURCE.name:digest(SOURCE)},
            'Fit sources differ from parent + north-end study')
    require(fit['piers'][2:]==old['fit']['piers'] and meta['segments'][2:]==old['segments'],
            'Existing station or span inputs changed')
    require([v['label'] for v in fit['piers']]==STATIONS and
            [v['segment'] for v in meta['segments']]==SEGMENTS,'A1 to A2 order')
    for idx,key in enumerate(('candidate','pierCandidate')):
        item=fit['piers'][idx]
        label=item['label']
        ref=source[key]
        require(label==ref['label'] and ref['estimate'] and not ref['approved'],label+' reference')
        fields=['centre','along','across']
        if label=='P1':
            fields.extend(['groundZs','footingZs'])
        v={field:np.asarray(item[field],dtype=float) for field in fields}
        require(all(p.shape==(2,) and np.isfinite(p).all() for p in v.values()),label+' coordinates')
        for field in (*fields,'crownZ','stationM'):
            close(item[field],ref[field],label+' reference '+field)
        v['z']=float(item['crownZ'])
        v['right']=v['along'][::-1]*[1,-1]
        close(np.linalg.norm(v['along']),1.,label+' tangent length')
        close(v['right']@v['across'],1.,label+' transverse scale')
        close(v['centre']+ORIGIN,ref['centreXY5186'],label+' absolute centre')
        if label=='P1':
            require(ref['fieldLabelVerified'] is False,'P1 field number is unconfirmed')
            shafts=v['centre']+ORIGIN+np.array([[-7.85],[7.85]])*v['across']
            close(shafts,ref['shaftCentresXY5186'],'P1 column centres')
        stations[label]=v
    centres=np.asarray([stations[k]['centre'] for k in STATIONS])
    lengths=np.linalg.norm(np.diff(centres,axis=0),axis=1)
    close(lengths,fit['segmentLengthsM'],'Fit segment lengths',EPS)
    close(lengths,[s['lengthM'] for s in meta['segments']],'Span lengths',EPS)
    close(lengths.sum(),fit['spanM'],'Full sum of chords',EPS)
    close(np.diff([s['stationM'] for s in fit['piers'][:3]]),lengths[:2],'A1-P1-P2 chainage',EPS)
    close(np.diff([s['crownZ'] for s in fit['piers'][:3]]),lengths[:2]*fit['provisionalGrade'],
          'Northern longitudinal grade')
    for segment,length in zip(meta['segments'][:2],lengths[:2],strict=True):
        require(segment['kind']=='light' and segment['medianScreen'] is False and
                segment['bays']==2*round(length/6),segment['segment']+' deck specification')
    for k in ('registerLengthM','registerHeightM','widthM','provisionalGrade'):
        require(fit[k]==old['fit'][k],'Changed parent reference '+k)
    return meta,stations


def plate_error(old,current,stations):
    """P2 is now supported from its previous side. Only its top plates can move."""
    key,points,_,ix,material=old
    _,xyz,_,indices,new_material=current
    require(material==new_material and ix.shape==indices.shape,'P2 steel changed: '+str(key))
    # The earlier check advances towards the next pier. Reverse only its
    # longitudinal axis to recover the previous side at P2 (x stays fixed).
    frame=dict(stations['P2'],along=-stations['P2']['along'])
    expected=a2.tilted_plate(points,{'P12':frame,'A2':stations['P1']})
    delta=float(np.max(np.abs(expected[ix]-xyz[indices])))
    require(delta<=.00012,f'Unexpected P2 steel shape: {key}, {delta:.6f} m')
    return delta


def scan(raw,archive,stations):
    doc,data=read_glb(raw)
    old,source=read_glb(archive)
    original={n['name']:n for n in old['nodes']}
    require(len(original)==len(old['nodes'])==5297,'P2-A2 inventory mismatch')
    parts,groups,adjusted,unchanged={},{},{},[]
    by_layer,by_segment,by_finish=Counter(),defaultdict(Counter),Counter()
    minimum,low,high=math.inf,np.full(3,np.inf),np.full(3,-np.inf)
    seen=set()
    for node in doc['nodes']:
        name=node['name']
        require(name not in seen,'Duplicate object: '+name)
        seen.add(name)
        props=node['extras']
        require(props.get('spanId')=='A1-A2' and props.get('estimate') is True and
                props.get('notNavigable') is True and not props.get('buildingId'),
                'Expected separate map estimate: '+name)
        cur=a2._read_node(node,doc,data)
        key,xyz,n,ix,_=cur
        segment,category,part,finish=key
        require(key not in groups,'Duplicate member: '+str(key))
        if segment in ('A1','A2'):
            require(category=='Abutment' and part.startswith(segment+'_'),'Abutment ownership: '+name)
        elif segment in PIERS:
            require(category=='Pier' and part.startswith(segment+'_'),'Pier ownership: '+name)
            if segment=='P1':
                require(props['labelObserved'] is False and not part.endswith('_Number'),
                        'No P1 field number verified: '+name)
        else:
            require(segment in SEGMENTS and category in ('Deck','Girders'),'Span ownership: '+name)
        if segment not in NEW:
            require(name in original,'Unexpected parent object: '+name)
            base=original.pop(name)
            require(props==dict(base['extras'],spanId='A1-A2'),'Changed parent extras: '+name)
            previous=a2._read_node(base,old,source)
            require(previous[0]==key,'Changed parent key: '+name)
            if key in STEEL:
                adjusted[key]=plate_error(previous,cur,stations)
            else:
                # Pass an object name for a strict comparison. P12 was
                # aligned in the previous study and cannot be tilted again.
                unchanged.append(a2.compare_archived(name,previous,cur,stations))
        close(np.linalg.norm(n,axis=1),1.,'Non-unit normals: '+name,.002)
        tris=xyz[ix]
        cross=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0])
        area=np.linalg.norm(cross,axis=1)*.5
        require(area.min()>1.e-10,'Degenerate triangle: '+name)
        require((np.einsum('ij,ij->i',cross,n[ix].mean(axis=1))>0).all(),
                'Normal/winding mismatch: '+name)
        minimum=min(minimum,float(area.min()))
        low,high=np.minimum(low,xyz.min(axis=0)),np.maximum(high,xyz.max(axis=0))
        groups[key]=len(ix)
        by_layer[category]+=len(ix)
        by_segment[segment][category]+=len(ix)
        by_finish[finish]+=len(ix)
        frame_parts=segment in SEGMENTS[:3] and part.endswith(('_WebPlates','_Conduits'))
        if (category=='Abutment' or part in ('A1_Plaque','A2_Plaque') or frame_parts or
                line.component_needed(category,part,finish)):
            parts[key]=tris
    require(not original,'Missing parent objects: '+str(list(original)[:5]))
    require(set(adjusted)==STEEL,'P2 upper plate count')
    require(set(by_segment)==set(STATIONS+SEGMENTS),'Missing station or span')
    require(np.all(low[:2]>[-850,-800]) and np.all(high[:2]<[850,750]),'Outside local GIS bounds')
    geometry=dict(nodes=len(seen),triangles=sum(by_layer.values()),byLayer=dict(by_layer),
                  memberMaterialPairs=len(groups),bySegment=dict(by_segment),byFinish=dict(by_finish),
                  minTriangleM2=minimum,boundsENU=rounded([low,high]))
    comparison=dict(preservedObjects=len(unchanged),maxPreservedDeltaM=max(unchanged),
                    upperPlatesChecked=len(adjusted),maxPlateDifferenceFromExpectedM=max(adjusted.values()))
    return parts,groups,geometry,comparison


def read_scene(path,stations):
    with path.open('rb') as f,PARENT.open('rb') as source:
        raw=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
        archive=mmap.mmap(source.fileno(),0,access=mmap.ACCESS_READ)
    result=scan(raw,archive,stations)
    raw.close()
    archive.close()
    return result


def frame_inventory(groups,segments):
    """One transverse frame per direction, including each shared span limit once."""
    counts=Counter()
    at_pier=defaultdict(Counter)
    for span in segments:
        label=span['segment']
        start,end=label.split('-')
        bays=span['bays']
        for _,direction in SIDES:
            rows=defaultdict(set)
            for s,cat,part,finish in groups:
                if (s,cat)==(label,'Deck') and part.startswith(direction+'_Frame_'):
                    rows[int(part.rsplit('_',1)[-1])].add(finish)
            require(set(range(1,bays))<=rows.keys()<=set(range(bays+1)),
                    label+' missing interior frames')
            require(all(m=={'Steel','Charcoal','Joint','Zinc'} for m in rows.values()),
                    label+' incomplete frame layers')
            counts[direction]+=len(rows)
            at_pier[start][direction]+=int(0 in rows)
            at_pier[end][direction]+=int(bays in rows)
    for label in STATIONS:
        require(all(at_pier[label][d]==1 for _,d in SIDES),label+' duplicated or missing frame')
    return dict(perDirection=dict(counts),terminalFrames=dict(at_pier))


def deck_coordinates(tris,a,b):
    """Invert a bilinear deck patch. A1, P1 and P2 have different tangents."""
    p=tris.reshape(-1,3)
    delta=p[:,:2]-a['centre']
    chord=b['centre']-a['centre']
    change=b['across']-a['across']
    x,t=(delta@np.linalg.inv(np.stack([a['across'],chord]))).T
    for _ in range(4):
        c=a['across']+t[:,None]*change
        edge=chord+x[:,None]*change
        residual=delta-(t[:,None]*chord+x[:,None]*c)
        step=np.linalg.solve(np.stack([c,edge],axis=2),residual[...,None])[...,0]
        x=x+step[:,0]
        t=t+step[:,1]
    close(x[:,None]*(a['across']+t[:,None]*change)+t[:,None]*chord,delta,'Deck inverse',1.e-7)
    return x,t*np.linalg.norm(chord),p[:,2]-a['z']-t*(b['z']-a['z'])


def frame_details(parts,stations,segments):
    """Check hardware around P1 and P2 in actual positions, on both sides."""
    per_frame={('WebPlates','Steel'):72,('WebPlates','Zinc'):1440,
               ('Conduits','Joint'):288,('Conduits','Zinc'):72}
    result={}
    for segment in segments[:3]:
        label=segment['segment']
        bays=segment['bays']
        a,b=(stations[k] for k in label.split('-'))
        step=segment['lengthM']/bays
        # A1-P1 and the original P2-P3 own both their end sections.
        # P1-P2 contains interior sections only.
        frames=range(1,bays) if label=='P1-P2' else range(bays+1)
        worst=0.
        for _,direction in SIDES:
            for (part,finish),n in per_frame.items():
                tris=member(parts,label,'Deck',direction+'_'+part,finish)
                x,run,_=deck_coordinates(tris,a,b)
                require(np.all(x<0 if direction=='Anyang' else x>0),label+' '+part+' side')
                near=np.rint(run/step).astype(int)
                require(Counter(near)=={i:3*n for i in frames},label+' duplicate or missing '+part)
                worst=max(worst,float(np.max(np.abs(run-step*near))))
        require(worst<.14,label+' hardware displaced from its frame')
        result[label]=dict(first=frames[0],last=frames[-1],countPerDirection=len(frames),
                           maxFrameOffsetM=rr(worst))
    return result


def north_details(parts,stations):
    fronts=[]
    for label in SEGMENTS[:2]:
        a,b=(stations[k] for k in label.split('-'))
        for side,direction in SIDES:
            joint=member(parts,label,'Deck',direction+'_Expansion','Joint')
            x,run,_=deck_coordinates(joint,a,b)
            close(extent(run),[.325,.575],label+' expansion location',EPS)
            close(extent(x),[-15.85,0] if side=='Left' else [0,15.85],label+' joint span',EPS)
            fronts.append(dict(segment=label,direction=direction,fromStartM=extent(run),
                               transverseM=extent(x)))
    signs={}
    for finish,offset in [('Paint',[-.002,.009]),('Charcoal',[.008,.012])]:
        sign=member(parts,'A1-P1','Deck','A1_Plaque',finish)
        x,run,z=deck_coordinates(sign,stations['A1'],stations['P1'])
        h=z+.02*(15.69-.95)
        relief=15.69-.27+.08*(h-.41)/(1.14-.41)-np.abs(x)
        signs[finish]=[]
        for side,direction in SIDES:
            d=-1 if side=='Left' else 1
            mask=d*x>0
            label=direction+' A1 '+finish
            require(mask.sum()>0 and np.all(np.isin(mask.reshape(-1,3).sum(axis=1),[0,3])),
                    label+' plaque crosses median')
            close(extent(relief[mask]),offset,label+' relief',.0002)
            u=d*(.666-run[mask])
            if finish=='Paint':
                require(mask.sum()==36,label+' plaque box')
                close(extent(u),[-.14,.14],label+' distance from A1')
                close(extent(h[mask]),[.652,.82],label+' height')
            else:
                require(mask.sum()==72*3,label+' lettering stroke count')
                close(extent(u),[-.10847,.100],label+' lettering width')
                close(extent(h[mask]),[.678,.7946],label+' lettering height')
            signs[finish].append(dict(direction=direction,triangles=int(mask.sum()//3),
                                 fromA1M=extent(run[mask]),heightM=extent(h[mask]),
                                 reliefM=extent(relief[mask])))
    return dict(expansionByDirection=fronts,plaque=signs)


def north_abutment(parts,stations,site):
    """Check the two ledges and the visible cutaway of the right bank."""
    row=stations['A1']
    members={k:v for k,v in parts.items() if k[0]=='A1'}
    pairs={k[2:] for k in members}
    bearings={f'A1_{s}_BearingNext{i}' for s,_ in SIDES for i in range(1,8)}
    ledges={f'A1_{s}_{name}' for s,_ in SIDES for name in ('Ledge','Stop')}
    slope={'A1_Right_'+k for k in ('Slope','Turf','Grass','Shrub')}
    require({k for k,_ in pairs}==bearings|ledges|slope,'Unexpected A1 components')
    require(len(members)==88 and sum(map(len,members.values()))==7564,
            'Unexpected A1 geometry count')
    require({k for k in pairs if k[0] in slope}=={
        ('A1_Right_Slope','PaleGrey'),('A1_Right_Turf','Verge'),
        ('A1_Right_Grass','Grass'),('A1_Right_Grass','Sage'),
        ('A1_Right_Shrub','Verge'),('A1_Right_Shrub','Leaf')},'A1 right slope layers')
    supports={}
    for side,_ in SIDES:
        prefix='A1_'+side
        ledge=member(members,'A1','Abutment',prefix+'_Ledge','Cap')
        points=a2.local(ledge.reshape(-1,3),row)
        across=[-15.424,-.044] if side=='Left' else [.044,15.424]
        close([points.min(axis=0),points.max(axis=0)],
              [[across[0],-.241,-2.858],[across[1],1.226,-2.354]],prefix+' ledge position',EPS)
        # Give line.girders the actual ledge triangles under its existing Cap API.
        supports['A1','Pier',prefix+'_Cap','Cap']=ledge
    for bearing in bearings:
        require({mat for obj,mat in pairs if obj==bearing}=={'Seat','Edge','Steel','Bolt','Pad'},
                bearing+' missing layer')
        for finish in ('Seat','Steel'):
            supports['A1','Pier',bearing,finish]=member(members,'A1','Abutment',bearing,finish)
    tris=np.concatenate(list(members.values()))
    vertices=tris.reshape(-1,3)
    coords=a2.local(vertices,row)
    bounds=np.array([coords.min(axis=0),coords.max(axis=0)])
    close(bounds,[[-15.424,-.241,-4.772],[15.424,3.332,-.67]],'A1 cutaway envelope',EPS)
    samples=np.vstack([vertices,tris.mean(axis=1),((tris+np.roll(tris,1,axis=1))*.5).reshape(-1,3)])
    xy,index=np.unique(samples[:,:2],axis=0,return_inverse=True)
    lower=np.full(len(xy),np.inf)
    np.minimum.at(lower,index.reshape(-1),samples[:,2])
    terrain=site.heights(xy)
    gap=lower-terrain
    i=int(np.argmin(gap))
    masks=site.collisions(line.projection(tris))
    holds=[]
    if gap.min()<=0:
        holds.append('A1 상부 단면과 지표 표본 간섭')
    if masks['buildings']['overlapIds']:
        holds.append('A1과 건물 평면 중첩')
    return dict(label='A1',objects=len(members),triangles=len(tris),bearingSeats=len(bearings),
                localBoundsM=rounded(bounds),groundSamples=len(xy),surfaceGapM=extent(gap),
                minimumGapSample=dict(localXY=rounded(xy[i]),terrainZ=rr(terrain[i]),modelZ=rr(lower[i])),
                projectedGroundComparison=masks,holdReasons=holds,
                limits='상부 지지턱과 오른쪽 사면 일부를 대조했다. 하부 기초와 접속로는 없으며 실제 통행 여유를 뜻하지 않는다.'),supports


def span_studies(parts,groups,stations,site,supports):
    spans,joints=[],[]
    previous=None
    for label in SEGMENTS:
        report,edges,slabs=line.deck_study(label,stations,parts,site)
        if previous is not None:
            joints.append(line.connection(label.split('-')[0],previous,(report,edges)))
        previous=report,edges
        rows=line.girders(label,stations,parts|supports,site,slabs)
        names={k[2] for k in groups if k[:2]==(label,'Girders')
               and re.fullmatch(r'GH_(?:Light|Box)_(?:Anyang|Seongnam)\d+',k[2])}
        require(names=={r['part'] for r in rows},label+' girder inventory')
        for row in rows:
            for seat in row['bearings']:
                seat['support']=seat['part'][:2]+' ledge' if seat['part'].startswith('A') else 'pier cap'
        report['girders']=rows
        spans.append(report)
    return spans,joints


def summary(columns,spans,joints,abutments,fit,prior):
    beams=[b for s in spans for b in s['girders']]
    contacts=[r for b in beams for r in b['bearings']]
    require((len(columns),len(spans),len(joints),len(beams),len(contacts))==(24,13,12,158,316),
            'Incomplete A1-A2 inventory')
    require(len({r['part'] for r in contacts})==316,'Duplicate bearing assignment')
    def maximum(rows,key):
        return max((r[key] for r in rows if r[key] is not None),default=None)
    gaps=dict(shaftCap=maximum([p['capContact'] for p in columns],'worstAbsGapM'),
              capSeat=maximum([i['capToSeat'] for i in contacts],'worstAbsGapM'),
              bearingGirder=maximum([i['plateToGirder'] for i in contacts],'worstAbsGapM'),
              girderSlab=maximum([b['topContact'] for b in beams],'worstAbsGapM'),
              deckPlan=maximum(joints,'slabXYGapM'),deckLevel=maximum(joints,'slabZGapM'),
              surfaceStep=maximum(joints,'maxAsphaltStepM'))
    held=[p['part'] for p in columns if p['holdReasons']]
    old=set(prior['summary']['columnsHeld'])
    changed=[p['part'] for p in columns if p['part'] not in old and p['holdReasons']]
    a1_beams=[b for s in spans[:2] for b in s['girders']]
    return dict(pierPairs=len(PIERS),columns=len(columns),segments=len(spans),joints=len(joints),
                longitudinalGirders=len(beams),bearingContacts=len(contacts),
                maximumModelGapsM=gaps,abutmentHeld={a['label']:a['holdReasons'] for a in abutments},
                roadHits=[p['part'] for p in columns if p['groundComparison']['carriageway']['overlapM2']>0],
                cityRoadHits=[p['part'] for p in columns if p['groundComparison']['RDL_RDAR_AS']['overlapM2']>0],
                pathHits=[p['part'] for p in columns if p['groundComparison']['walkPaths']['overlapM2']>0],
                floatingBases=[p['part'] for p in columns if p['floatingM']>EPS],
                totalChordM=rr(fit['spanM']),registerLengthM=fit['registerLengthM'],
                differenceFromRegisterM=rr(fit['spanM']-fit['registerLengthM']),
                newSpansM=rounded(fit['segmentLengthsM'][:2]),newGirderCount=len(a1_beams),
                columnsHeld=held,additionalColumnsHeld=changed,previousHoldsAbsent=sorted(old-set(held)),
                segmentsHeld=[s['segment'] for s in spans if s['holdReasons']
                              or any(g['holdReasons'] for g in s['girders'])],
                jointsHeld=[p['pier'] for p in joints if p['holdReasons']],
                minEstimatedSoffitGapM=min(b['surfaceGapM'][0] for b in beams),
                minNorthernSoffitGapM=min(b['surfaceGapM'][0] for b in a1_beams),
                minAbutmentSurfaceGapM={a['label']:a['surfaceGapM'][0] for a in abutments})


def verify(path):
    checksum=digest(path)
    manifest=digest(path.with_name('metadata.json'))
    meta,stations=metadata(path,checksum)
    prior=load(PARENT.with_name('inspection.json'))
    require(prior['sha256']==PARENT_SHA and prior['metadataSHA256']==meta['parent']['metadataSHA256'],
            'Parent inspection mismatch')
    parts,groups,geometry,comparison=read_scene(path,stations)
    require(geometry['nodes']==meta['partCount'] and geometry['triangles']==meta['triangles'],
            'Export count mismatch')
    comparison['parent']=meta['parent']
    geometry['frames']=frame_inventory(groups,meta['segments'])
    geometry['frames']['northernHardware']=frame_details(parts,stations,meta['segments'])
    terminal=dict(A1=north_details(parts,stations),A2=a2.end_details(parts,stations))
    site=Ground(geometry['boundsENU'])
    north,left=north_abutment(parts,stations,site)
    south,right=a2.abutment(parts,stations,site)
    columns=[p for label in PIERS for p in line.pier_study(label,stations[label],parts,site)]
    comparison['changedExistingColumnStudies']=[p['part'] for p,q in zip(columns[2:],prior['piers'],strict=True)
                                                if p!=q]
    spans,joints=span_studies(parts,groups,stations,site,left|right)
    checks=summary(columns,spans,joints,[north,south],meta['fit'],prior)
    inputs={f:digest(ROOT/f) for f in ('generated/meshes.json','generated/terrain.json',
            'generated/gardens.json','generated/street.json','source/15129912.zip',a2.SOURCE.name,SOURCE.name)}
    inputs.update({'assets/'+f:digest(ROOT.parent/'assets'/f)
                   for f in ('walk-grid.bin','walk.json','stops.json')})
    comparison['changedGroundInputs']=[k for k,v in inputs.items() if k in prior['inputHashes']
                                       and prior['inputHashes'][k]!=v]
    inputs['a2-r1/inspection.json']=digest(PARENT.with_name('inspection.json'))
    require(digest(path)==checksum and digest(path.with_name('metadata.json'))==manifest,
            'GLB or metadata changed while checking')
    return dict(glb=path.name,sha256=checksum,metadataSHA256=manifest,spanId='A1-A2',
                estimate=True,approved=False,applied=False,verifiedElevation=False,
                verifiedBackwall=False,notNavigable=True,crs='EPSG:5186',origin=ORIGIN.tolist(),datumM=55,
                scope='갈현고가교 독립 검토 사본의 모델 좌표와 지도 지표를 대조했다. 실측, 구조·통행 검증과 구분한다.',
                geometry=geometry,sourceComparison=comparison,inputHashes=inputs,summary=checks,
                piers=columns,spans=spans,joints=joints,abutments=dict(A1=north,A2=south),endDetails=terminal,
                limitations=[
                    'P2–A2 사본의 부품·재질을 유지하고 P2에서 P1을 향한 받침 14개 위 강판만 경사에 맞게 보정했다.',
                    'P1은 추정 순번으로 표찰의 글자를 확인하지 못했다. A1과 A2의 표찰 치수 및 이음 위치도 모형값이다.',
                    '중심 사이의 수평거리 합과 교량현황조서 길이를 따로 제시한다. 차이를 맞추기 위한 축척 보정은 하지 않았다.',
                    '지표 비교에는 기존 지형 삼각망과 보행·차도면을 사용했다. 조서 높이와 실제 상판·지표 표고 차이는 아직 미확인이다.',
                    '교대 두 곳 모두 보이는 상부만 있다. 사면 하단·매립부·기초·접속도로와 실제 통행 여유는 확인하지 않았다.'])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--glb',type=Path,required=True)
    parser.add_argument('--report',type=Path,required=True)
    args=parser.parse_args()
    if args.report.exists() or args.report.is_symlink():
        parser.error('Choose a new report path. Existing files are never overwritten.')
    report=verify(args.glb)
    text=json.dumps(report,ensure_ascii=False,allow_nan=False,indent=2)+'\n'
    with args.report.open('x',encoding='utf-8') as out:
        out.write(text)
    print(json.dumps(report['summary'],ensure_ascii=False,allow_nan=False))


if __name__=='__main__':
    main()
