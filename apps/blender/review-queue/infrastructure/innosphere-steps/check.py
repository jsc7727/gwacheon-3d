"""Read-only cadastral/terrain and stair sensitivity study. No registration or walk changes."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
QUEUE=HERE.parents[1]
ROOT=QUEUE.parents[2]
GIS=ROOT/'packages/gis'
ASSETS=QUEUE/'20261216-nagil/baseline'
AV=QUEUE/'20261216-avenue'
ID='B_13192'
sys.path.insert(0,str(GIS))
from contact_audit import Surface
from test_studies import load,scene,grade
from terrain import sample
from walk import polygon


def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def fit(obs):
    """Find the two effective focal lengths by matching yaw and elevation of the same rays."""
    angles=obs['plane']
    a,b,x,y=np.array(obs['pairs'],dtype=float).T
    f=np.arange(290.,690.,.5)[:,None]
    t=np.radians(-angles['tilt'])
    def rays(u,v):
        east=u-640.
        up=360.-v
        horiz=f*np.cos(t)-up*np.sin(t)
        return (np.degrees(np.arctan2(east,horiz)),
                np.degrees(np.arctan2(up*np.cos(t)+f*np.sin(t),np.hypot(east,horiz))))
    aa,ab=rays(a,b)
    ba,bb=rays(x,y)
    # Avoid allocating all angular differences for the whole search at once.
    best=(np.inf,None,None)
    for i in range(len(f)):
        e=(ba[i]-aa-(angles['pan']-angles['alternatePan']))**2+(bb[i]-ab)**2
        rmse=np.sqrt(e.mean(axis=1))
        j=int(np.argmin(rmse))
        if rmse[j]<best[0]:
            best=(float(rmse[j]),float(f[i,0]),float(f[j,0]))
    return best


def relative(obs,focal,tilt=5.):
    """Scale-free dimensions with the road-facing plane normal assumed due east."""
    t=np.radians(tilt)
    def rays(key):
        x,y=(np.array(obs['plane'][key],float)-[640.,360.]).T
        return np.stack([x,focal*np.sin(t)-y*np.cos(t)],axis=1)/(focal*np.cos(t)+y[:,None]*np.sin(t))
    a,b=rays('lower'),rays('upper')
    ratio=np.ptp(a[:,0])/np.ptp(b[:,0])
    return a,b*ratio,ratio


def count_bands(obs,threshold):
    scan=obs['scan']
    ix=np.where(np.array(scan['rowMedian'])<threshold)[0]+scan['yStart']
    return [[int(a[0]),int(a[-1])] for a in np.split(ix,np.where(np.diff(ix)>1)[0]+1) if len(a)>1]


def inspect():
    files=load(ASSETS/'sha256.json')
    inputs=['Gwacheon.glb','map.json','walk-grid.bin','walk.json','stops.json',
            'generated/meshes.json','generated/terrain.json','generated/street.json','generated/gardens.json']
    assert all(sha(ASSETS/s)==files[s] for s in inputs)
    manifest={str((ASSETS/s).relative_to(ROOT)):files[s] for s in inputs}
    decision=AV/'r2/decisions'/f'{ID}.json'
    source=AV/'r2/sources/innosphere-details-review.json'
    ref=load(source)[ID]
    doc=load(HERE/'observations.json')
    shot=AV/'r2/renders'/ID/'inno-stair.png'
    assert sha(shot)==load(decision)['renders']['renders/'+ID+'/inno-stair.png']
    assert sha(source)==sha(AV/'field/innosphere/innosphere-details-review.json')
    for p in [decision,source,shot,AV/'r2/sources/innosphere_front.py',GIS/'innosphere-crossing-review.json',
              GIS/'source/terrain.json',GIS/'source/register.csv',GIS/'walk.py',GIS/'navigation.py',
              GIS/'terrain.py',HERE/'observations.json',HERE/'check.py']:
        manifest[str(p.relative_to(ROOT))]=sha(p)
    urls={v['url']:v for v in ref['fieldObservations']}
    for name,item in doc['files'].items():
        if name.startswith('n31'):continue
        r=urls[item['url']]
        assert item['sha256']==(r.get('screenshotSha256') or r.get('sha256')),name
    crossing=load(GIS/'innosphere-crossing-review.json')
    camera=next(v for v in crossing['observations'] if v['panoId']==doc['plane']['pano'])
    ce,cn=camera['redirectLocal']
    assert not crossing['corridor']['registered']['RDL_SWAR_AS']
    bands={str(i):count_bands(doc,i) for i in (80,90,100,110)}
    assert all(len(v)==12 for v in bands.values())
    rmse,f1,f0=fit(doc)
    assert rmse<1.
    a,b,ratio=relative(doc,f0)
    site=load(ASSETS/'map.json')['buildings'][ID]
    assert site['architectureReview']['obstacles']==ref['obstacles']
    for k in ('height','floors','groundM','register','address'):
        assert site[k]==ref['gis'][k]
    terrain=load(ASSETS/'generated/terrain.json')
    terrain['grid']=np.array(terrain['grid'])
    walk=load(ASSETS/'walk.json')
    stops=load(ASSETS/'stops.json')
    assert walk['datumM']==55 and walk['step']==terrain['step']==10
    assert np.array_equal(np.rint(terrain['grid']*1000),walk['zMM'])
    meshes={m['name']:m for m in load(ASSETS/'generated/meshes.json')}
    overlays={m['name']:m for m in load(ASSETS/'generated/street.json')['overlays']}
    base=site['groundM']
    assert abs(grade(meshes[ID],terrain)+55-base)<.0001
    point=sh.Point(ce,cn)
    profile=sh.LineString([(749.3,cn),(780,cn)])
    roads=sh.union_all([polygon(meshes[k]) for k in ('Roads','RoadWidths')])
    footpath=polygon(overlays['Garden_Walk'])
    plaza=polygon(overlays['Garden_Plaza'])
    pavement=polygon(overlays['Road_Paving'])
    assert pavement.intersection(profile).is_empty
    edge=profile.intersection(roads).bounds[0]
    inner=profile.intersection(footpath).bounds[0]
    apron=profile.intersection(plaza).bounds[2]
    west,south,east,north=walk['bounds']
    grid=np.fromfile(ASSETS/'walk-grid.bin',dtype='u1').reshape(north-south,east-west)
    X,Y=np.meshgrid(np.arange(747,772)+.5,np.arange(242,271)+.5)
    costs=grid[(Y-south).astype(int),(X-west).astype(int)]
    wallrings=[sh.Polygon(np.array(r).reshape(-1,2)) for r in walk['walls'][:-1]]
    stair=sh.Polygon(ref['obstacles'][-1])
    blocking=min(wallrings,key=lambda r:stair.symmetric_difference(r).area)
    assert blocking.hausdorff_distance(stair)<.001
    planter=next(poly for poly in wallrings if poly.contains(sh.Point(756,253)))
    lanes=[sh.LineString(np.array(r).reshape(-1,2)) for r in walk['lanes']]
    lane=min(lanes,key=stair.distance)
    with scene(ASSETS) as glb:
        surface=Surface(glb)
        node=glb.nodes[ID+'_Detail_Concrete']
        (_,t),=glb.triangles(node,base-55)
        hit=sh.contains_xy(stair.buffer(.001),t[:,:,0],t[:,:,1]).all(axis=1)
        tread=t[hit]
        assert len(tread)==24
        tops=np.unique(tread[:,:,2].round(4))
        assert np.allclose(tops,[-.117,-.088,.022,.051],atol=.0001)
    def ground(xy):
        return surface.heights(np.array(xy,dtype=float))+55
    contact=ground(ref['obstacles'][-1])-base
    assert np.allclose(contact,ref['numericDraft']['stairRingRelativeZM'],atol=.0001)
    def evaluate(distance):
        low,upper=ce-distance,ce-distance*ratio
        y0,y1=cn+distance*a[:,0]
        z=(b[:,1].mean()-a[:,1].mean())*distance
        envelope=sh.box(upper,y0,low,y1)
        zone=sh.contains_xy(envelope,X,Y)
        cut=sh.contains_xy(envelope.buffer(.94,quad_segs=4),X,Y)
        eastSamples=ground([[low,y] for y in [y0,cn,y1]])
        return dict(footE=low,topE=upper,northBounds=[y0,y1],widthM=y1-y0,runM=low-upper,
                    impliedRiseM=z,risePerBandM=z/12,relativeGroundM=(eastSamples-base).tolist(),
                    availableToExistingTopM=base+.051-eastSamples[1],
                    deltaToExistingTopM=z-(base+.051-eastSamples[1]),
                    planterOverlapM2=envelope.intersection(planter).area,
                    roadOverlapM2=envelope.intersection(roads).area,
                    gardenWalkOverlapM2=envelope.intersection(footpath).area,
                    oldStairOverlapM2=envelope.intersection(stair).area,
                    intersectsPedestrianLane=any(envelope.intersects(path) for path in lanes),
                    nearestLaneGapM=min(envelope.distance(path) for path in lanes),
                    walkableCentres=int((zone&(costs>0)).sum()),
                    proposedClosures094M=int((cut&(costs>0)).sum()),
                    goalDistanceM=envelope.distance(sh.Point(stops[ID])))
    scenarios={'gardenWalkInnerEdge':evaluate(ce-inner),'carriagewayEdge':evaluate(ce-edge),
               'plazaOuterEdgeAtTop':evaluate((ce-apron)/ratio),
               'matchOldWidth':evaluate(3.28/np.ptp(a[:,0]))}
    # A sensitivity sweep, not confidence bounds. Test uncertain orientation
    # and calibration separately from the unfixed absolute height datum.
    cases=[]
    for focal in [f0*.90,f0,f0*1.1]:
        for pitch in [3.,5.,7.]:
            l,u,r=relative(doc,focal,pitch)
            for de in (-1.,0.,1.):
                dist=ce+de-inner
                z=dist*(u[:,1].mean()-l[:,1].mean())
                for dn in (-1.,0.,1.):
                    y0,y1=cn+dn+dist*l[:,0]
                    env=sh.box(inner-dist*(r-1),y0,inner,y1)
                    covered=sh.contains_xy(env.buffer(.94,quad_segs=4),X,Y)
                    cases.append([z,y1-y0,dist*(r-1),env.intersection(planter).area,
                                  int((covered&(costs>0)).sum())])
    labels=['apparentRiseM','widthM','runM','planterOverlapM2','blockedFreeCentres']
    sensitivity={k:[float(min(v)),float(max(v))] for k,v in zip(labels,np.array(cases).T)}
    assert min(row[3] for row in cases)>0
    assert min(row[0] for row in cases)>1.
    coords=np.arange(749.5,771.,.5)
    samples=np.column_stack((coords,np.full_like(coords,cn)))
    raw=load(GIS/'source/terrain.json')
    marks=[r for r in raw['controls'] if -870<=r[1]<870 and -820<=r[2]<770]
    nearest=min(marks,key=lambda r:stair.distance(sh.Point(r[1:3])))
    assert len(marks)==terrain['meta']['controlCount']
    profileRows=[dict(e=x,visibleM=z,walkBaseM=w,gridCost=int(grid[int(cn-south),int(x-west)]))
                 for x,z,w in zip(coords,ground(samples),sample(np.asarray(walk['zMM'])/1000,*samples.T)+55)]
    return dict(buildingId=ID,source='20261216-nagil/baseline',reviewed='2026-12-17',
                estimate=True,approved=False,applied=False,blenderChecked=False,walkApproved=False,
                status='held-for-survey',origin=[198450,534750],crs='EPSG:5186',datumM=55,groundM=base,
                observed=dict(panorama=camera['panoId'],query=camera['query'],cameraXY=[ce,cn],
                              bandsByThreshold=bands,upperBands=3,lowerBands=9,railLines=4,
                              focalPixels={'zoom0':f0,'zoom1':f1},angularFitRmsDeg=rmse,
                              depthRatio=ratio,widthPerDepth=np.ptp(a[:,0]),risePerDepth=b[:,1].mean()-a[:,1].mean()),
                existing=dict(groundRelativeM=contact.tolist(),treadLevels=tops.tolist(),stairRing=ref['obstacles'][-1],
                              stairWallHausdorffM=blocking.hausdorff_distance(stair),start=walk['starts'][ID],goal=stops[ID],
                              planterBounds=planter.bounds,pedestrianLane=list(lane.coords),
                              sectionN=cn,roadEdgeE=edge,plazaEndE=apron,gardenWalkStartE=inner,
                              gapFromOldStairToWalkM=inner-stair.bounds[2],nearestActiveControl=nearest,
                              controlDistanceM=stair.distance(sh.Point(nearest[1:3])),surfaceProfile=profileRows),
                scenarios=scenarios,sensitivity=dict(footE=inner,cases=len(cases),ranges=sensitivity),
                inputsSHA256=manifest)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--check',action='store_true')
    args=cli.parse_args()
    result=inspect()
    def rounded(obj):
        if isinstance(obj,dict):return {k:rounded(v) for k,v in obj.items()}
        if isinstance(obj,(tuple,list)):return [rounded(v) for v in obj]
        if isinstance(obj,float):return round(float(obj),7)
        return obj
    data=json.dumps(rounded(result),ensure_ascii=False,allow_nan=False,indent=2)+'\n'
    if args.check:
        assert (HERE/'inspection.json').read_text()==data
        print('B_13192 | numeric evidence matched | held for survey')
    else:
        print(data,end='')
