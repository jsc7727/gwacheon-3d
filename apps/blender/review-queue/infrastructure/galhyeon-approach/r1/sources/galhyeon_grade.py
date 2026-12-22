# /// script
# requires-python = ">=3.12,<3.14"
# dependencies = ["pyshp>=3", "numpy", "scipy", "rasterio", "pyproj", "shapely>=2.1"]
# ///
"""Northern and southern Galhyeon approach elevation study, never applied.

crown_z('A1' or 'A2', distance_m) uses the *outward* distance to the
abutment in metres. Return local Z in the existing ENU model, or None
outside the comparison corridor. Importing this function requires only
the standard library. No elevation here is a survey or a design level.

Run python -B galhyeon_grade.py --check to verify the archived map inputs.
Use uv run galhyeon_grade.py --raw-dir /path/to/files --check for full
reproduction. Sources include two JSON response lists (responses.json
and extra.json, split after the 32nd entry of sources[1].queries), their
named JSON files, cmr.json, gaps.xlsx, schema.json, notice.html, gcuc.pdf,
fab.tif and the two verified ranges egm.bin and egm-data.bin placed at
their original byte offsets in a sparse 80585622-byte geoid.tif.
"""
import json
import math
from functools import lru_cache
from pathlib import Path

ROOT=Path(__file__).resolve().parent
REPORT=ROOT/'galhyeon-grade-review.json'
ENDS={'A1':('galhyeon-north-end-review.json',-1),'A2':('galhyeon-abutment-review.json',1)}
PROFILE=ROOT/'galhyeon-profile.json'
DATUM=55
LIMIT_M=200.


def _read(path):
    return json.loads(path.read_text(encoding='utf-8'))


@lru_cache(maxsize=2)
def _datum(end):
    file_name,sign=ENDS[end]
    source,profile=_read(ROOT/file_name),_read(PROFILE)
    for d in (source,profile):
        if (d['datumM']!=DATUM or d['crs']!='EPSG:5186' or d['origin']!=[198450,534750] or
                d['approved'] or not d['estimate']):
            raise ValueError('Unexpected reference for '+end)
    row=source['candidate']
    if row['label']!=end or row['approved'] or not row['estimate']:
        raise ValueError('Unexpected abutment '+end)
    return row['crownZ'],sign*profile['provisionalGrade']


def crown_z(end,distance_m):
    """Review only. Keep the fitted bridge grade over at most 200 m per end.

    Keep both r1 abutment elevations fixed. The map terrain does not resolve
    the carriageway, the embankment or the vertical curves beyond either end.
    """
    if not isinstance(end,str) or end not in ENDS or isinstance(distance_m,bool):
        return None
    try:
        d=float(distance_m)
    except (TypeError,ValueError,OverflowError):
        return None
    if not 0<=d<=LIMIT_M:
        return None
    z,slope=_datum(end)
    return z+slope*d


# Offline verification of the geometry recipe does not require the downloaded
# laser or raster tiles. Full reproduction additionally reads a local raw dir.
APPROACH=ROOT/'galhyeon-approach-review.json'
WHOLE=ROOT.parents[1]/'apps/blender/review-queue/infrastructure/galhyeon-whole/r1'
MODEL=WHOLE/'Galhyeon-A1-A2.glb'
GEOID='https://cdn.proj.org/us_nga_egm08_25.tif'
FAB='https://data.bris.ac.uk/datasets/s5hqmjcdj8yo2ibzi9b4ew3sn/N30E120-N40E130_FABDEM_V1-2.zip'
INPUTS=[PROFILE,APPROACH,WHOLE/'metadata.json',MODEL,ROOT/'terrain.py',ROOT/'source/terrain.json',
        ROOT/'generated/terrain.json',ROOT/'generated/terrain-roads.wkb',ROOT/'generated/meshes.json',
        ROOT/'generated/map.json',ROOT/'height-review.json',ROOT/'permit-review.json',
        ROOT/'galhyeon-terrain-review.json',ROOT/'galhyeon-height-review.json',
        *(ROOT/filename for filename,_ in ENDS.values())]


def digest(path):
    import hashlib
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def check(ok,reason):
    if not ok:
        raise ValueError(reason)


def fnum(n):
    return round(float(n),5)


def inputs():
    return {str(p.relative_to(ROOT.parents[1])):digest(p) for p in INPUTS}


def stats(values):
    import numpy as np
    a=np.asarray(values)
    return dict(zip(('min','p10','median','p90','max'),map(fnum,np.percentile(a,[0,10,50,90,100]))))


def terrain_stages(source,city):
    """Recreate the pre-fit, control-corrected and levelled terrain stages."""
    import numpy as np
    import shapely as sh
    from scipy import ndimage as nd
    import terrain
    from terrain import X,Y,sample
    from galhyeon_heights import rebuild
    check(city['meta']['datumM']==55 and city['meta']['estimated'],'Unrecognised city grid')
    grid=np.array(city['grid'])
    reproduction=rebuild(source,grid)
    raw=np.array(source['dsmCM'])/100
    meshes=_read(ROOT/'generated/meshes.json')
    late=set(_read(ROOT/'height-review.json')['candidates'])|set(_read(ROOT/'permit-review.json')['links'])
    buildings=[terrain.solid(m) for m in meshes if m['material']=='Building' and m['name'] not in late]
    roads=sh.from_wkb((ROOT/'generated/terrain-roads.wkb').read_bytes())
    developed=nd.gaussian_filter(sh.contains_xy(sh.union_all([*buildings,roads]).buffer(20),X,Y).astype(float),3)
    urban=nd.gaussian_filter(nd.percentile_filter(raw,20,size=13),5)
    hill=nd.gaussian_filter(nd.percentile_filter(raw,35,size=5),2)
    base=urban*developed+hill*(1-developed)
    marks=[r for r in source['controls'] if X.min()<=r[1]<X.max() and Y.min()<=r[2]<Y.max()]
    x,y,z=np.array([r[1:4] for r in marks]).T
    kernels=np.exp(-((X-x[:,None,None])**2+(Y-y[:,None,None])**2)/(2*115**2))
    matrix=np.stack([sample(k,x,y) for k in kernels],axis=1)+np.eye(len(x))*.012
    def fit(mask):
        b=z-sample(base,x,y)
        w=np.linalg.solve(matrix[np.ix_(mask,mask)],b[mask])
        return base+np.einsum('i,ijk->jk',w,kernels[mask])
    full=fit(np.ones(len(x),dtype=bool))
    rows=[]
    variants=[]
    for i,(fid,e,n,h,date) in enumerate(marks):
        # Avoid overstating independence, especially around the two 2025
        # marks just 35 m apart. Omit neighbours as a cluster as well.
        single=fit(np.arange(len(x))!=i)
        keep=np.hypot(x-e,y-n)>60.
        cluster=fit(keep)
        variants.append(cluster)
        rows.append(dict(id=fid,xy5186=[fnum(e+198450),fnum(n+534750)],date=date,observedM=h,
                         gridMinusKnownM=fnum(sample(grid+DATUM,e,n)-h),
                         holdOneOutM=fnum(sample(single,e,n)-h),
                         omitWithin60M=[r[0] for r,m in zip(marks,keep) if not m],
                         clusterOutM=fnum(sample(cluster,e,n)-h)))
    rms=lambda key:fnum(np.mean([r[key]**2 for r in rows])**.5)
    proof=dict(reproduction=reproduction,marks=rows,fitRmsM=rms('gridMinusKnownM'),
               holdOneOutRmsM=rms('holdOneOutM'),clusterOutRmsM=rms('clusterOutM'),
               limits='기준점은 지형 보정에 사용했다. 한 점 또는 60m 이내 이웃점도 제외하고 건물 평탄화 전 표고 잔차를 별도로 구했다. 접속부의 실측 오차 한계가 아니다.')
    return dict(archivedDsmM=raw,filteredM=base,controlFitM=full,cityGridM=grid+DATUM),variants,proof


def raster(folder,name):
    import numpy as np
    import rasterio
    from pyproj import Transformer
    from scipy.ndimage import map_coordinates
    project=Transformer.from_crs(5186,4326,always_xy=True)
    with rasterio.open(folder/name) as ds:
        # Read only the local rectangle. The geoid file may be sparse with
        # the index and the complete relevant NGA tile fetched via HTTP Range.
        x,y=(~ds.transform)*(np.array([126.971,126.997]),np.array([37.421,37.402]))
        col,row=math.floor(min(x))-2,math.floor(min(y))-2
        window=rasterio.windows.Window(col,row,math.ceil(max(x))-col+2,math.ceil(max(y))-row+2)
        grid=ds.read(1,window=window).astype(float)
        inverse=~ds.window_transform(window)
    check(np.all(np.isfinite(grid)) and grid.min()>0 and grid.max()<300,name+' coverage')
    def interpolate(xy):
        xx,yy=inverse*project.transform(*(xy+[198450,534750]).T)
        check(np.all((xx>=.5)&(yy>=.5)&(xx<=grid.shape[1]-.5)&(yy<=grid.shape[0]-.5)),name+' bounds')
        return map_coordinates(grid,[yy-.5,xx-.5],order=1)
    return interpolate


def road_sections(axis,stages,variants,fab,geoid,visible):
    import numpy as np
    from terrain import sample
    result={}
    for end,rows in axis.items():
        d=np.array([r['distanceM'] for r in rows])
        check(np.array_equal(d,np.arange(0,201,5)),end+' chainage')
        xy=np.array([r['centre'] for r in rows])
        values={k:sample(grid,*xy.T) for k,grid in stages.items()}
        elevations=np.array([DATUM+crown_z(end,x) for x in d])
        held=np.stack([sample(g,*xy.T) for g in variants])
        delta=np.max(np.abs(held-values['controlFitM']),axis=0)
        values.update(fabdemM=fab(xy),geoidM=geoid(xy),maxControlOmissionM=delta,
                      levelSitesDeltaM=values['cityGridM']-values['controlFitM'],
                      gridMinusDsmM=values['cityGridM']-values['archivedDsmM'],
                      crownAboveGridM=elevations-values['cityGridM'])
        stations=[]
        for i,r in enumerate(rows):
            # Sample both half widths. Reading a pavement that sits above a
            # draped Highway_Cover would make this a circular height check.
            u=np.r_[np.linspace(-r['leftM'],0,17),np.linspace(0,r['rightM'],17)[1:]]
            xy0=xy[i]+u[:,None]*r['across']
            road=elevations[i]-.02*np.maximum(0,np.abs(u)-.95)
            gaps=road-sample(stages['cityGridM'],*xy0.T)
            layers=visible(xy[i]+[198450,534750])
            below={k:v for k,v in layers.items() if not k.startswith('Highway_')}
            stations.append(dict(distanceM=int(d[i]),centreXY5186=np.round(xy[i]+[198450,534750],4).tolist(),
                                 crownZ=crown_z(end,d[i]),crownM=fnum(elevations[i]),
                                 **{k:fnum(v[i]) for k,v in values.items()},
                                 minRoadGridGapM=fnum(gaps.min()),minGapCrossPositionM=fnum(u[gaps.argmin()]),
                                 underlyingLayersM=below,
                                 crownAboveUnderlyingM=fnum(elevations[i]-max(below.values())) if below else None))
        def slope(v):
            return fnum((v[-1]-v[0])*100/LIMIT_M)
        result[end]=dict(stations=stations,modelOutwardGradePct=slope(elevations),
                         cityOutwardGradePct=slope(values['cityGridM']),fabOutwardGradePct=slope(values['fabdemM']),
                         gridMinusDsmM=stats(values['gridMinusDsmM']),levelSitesDeltaM=stats(values['levelSitesDeltaM']),
                         maxControlOmissionM=fnum(delta.max()),crownAboveGridM=stats(values['crownAboveGridM']),
                         minCrossGapM=min(r['minRoadGridGapM'] for r in stations),
                         minCrossGapFirst25M=min(r['minRoadGridGapM'] for r in stations[:6]),
                         minCrossGapFirst35M=min(r['minRoadGridGapM'] for r in stations[:8]))
    return result


def junctions(study,visible,grid):
    """Read the two grade-separated road locations. The real deck is unresolved."""
    from terrain import sample
    import numpy as np
    rows=[]
    for end in ENDS:
        item=study['comparison'][end]['compareOnly']
        s=item['atM']
        centre=item['xy5186']
        xy=np.subtract(centre,[198450,534750])
        crown=DATUM+crown_z(end,s)
        grid_m=sample(grid,*xy)
        layers={k:v for k,v in visible(centre).items() if not k.startswith('Highway_')}
        rows.append(dict(junction=item['junction'],end=end,xy5186=centre,otherRoad=item['otherRoad'],
            outwardM=s,toModelAxisM=item['distanceToAxisM'],modelCrownM=fnum(crown),
            gridM=fnum(grid_m),underlyingLayersM=layers,crownAboveGridM=fnum(crown-grid_m),
            crownAboveLayersM=fnum(crown-max(layers.values())) if layers else None,
            limit='평면 교차점에서의 하부 지형과 가장 가까운 상부 중심축의 고도 차이다. 노면과 구조 하단의 실측 여유가 아니다.'))
    return rows


def photon_sources(folder):
    """Verify per-response provenance and time windows against the NSIDC notice."""
    import re
    from zipfile import ZipFile
    cmr={r['producer_granule_id']:r for r in _read(folder/'cmr.json')['feed']['entry']}
    with ZipFile(folder/'gaps.xlsx') as z:
        # The dated v4 file stores 185 pairs of Begin/End UTC strings.
        strings=re.findall(rb'<si>(.*?)</si>',z.read('xl/sharedStrings.xml'),re.S)
        ii=re.findall(rb'<c r="[AB]\d+"[^>]*?t="s"[^>]*><v>(\d+)</v>',z.read('xl/worksheets/sheet2.xml'))
        pts=[re.sub(r'<[^>]+>','',strings[int(i)].decode()).replace('/','T') for i in ii[3:]]
        check(len(pts)==370 and all(re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d+',s)
                                    for s in pts),'Recheck pointing gap list')
    rows=[]
    for item in _read(folder/'responses.json')+_read(folder/'extra.json'):
        check(item['sha256']==digest(folder/item['file']),'Changed photon response '+item['file'])
        source=cmr[item['source']]
        start=source['time_start'][:-1]
        stop=source['time_end'][:-1]
        bad=any(lo<=stop and hi>=start for lo,hi in zip(pts[::2],pts[1::2]))
        item.update(granuleStartUtc=start,granuleEndUtc=stop,overlapsPublishedGap=bad,
                    beyondGapList=start>'2025-08-25',track=int(item['source'].split('_')[2][:4]))
        rows.append(item)
    return rows


def roof_sections():
    """Read actual Opal panel triangles in the r1 GLB without a scene editor."""
    import mmap
    from collections import defaultdict
    import numpy as np
    from test_galhyeon_a2 import _read_node,read_glb
    store=defaultdict(list)
    with MODEL.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as raw:
        doc,data=read_glb(raw)
        for node in doc['nodes']:
            p=node['extras']
            if p.get('finish')!='Opal' or '_Roof_' not in p['part']:
                continue
            k,vs,_,ix,_mat=_read_node(node,doc,data)
            store[k[0]].append(vs[ix])
            del ix
        del data
    check(len(store)==13,'P2 or terminal span roof missing')
    return {k:np.concatenate(v) for k,v in store.items()}


def sample_photons(folder,sources,axes,fit,source,grid,geoid):
    import numpy as np
    import shapely as sh
    from pyproj import Transformer
    import terrain
    from test_galhyeon_line import samples
    project=Transformer.from_crs(4326,5186,always_xy=True)
    origin=np.array([198450.,534750.])
    roofs=roof_sections()
    profiles=[*axes['A1'][:0:-1],*fit['piers'],*axes['A2'][1:]]
    xy=np.asarray([r['centre'] for r in profiles])
    chain=np.r_[0,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))]
    chain-=chain[len(axes['A1'])-1]
    s=sh.LineString(xy)
    runs=np.r_[0,np.cumsum(fit['segmentLengthsM'])]
    p=fit['piers']
    check(abs(runs[-1]-fit['spanM'])<.0001,'r1 chainage')
    marks=source['controls']
    cp=np.array([v[1:3] for v in marks])
    batches={}
    for row in sources:
        if row['overlapsPublishedGap']:
            continue
        for beam in _read(folder/row['file']):
            values=[p for g in beam['series'] if g['name']=='High' for p in g['data']]
            if not values:
                continue
            key=(row['date'],row['track'],beam['beam_name'])
            batches.setdefault(key,[]).extend(values)
    groups=[]
    approach_hits=[]
    control_pairs=[]
    for (date,track,beam),values in sorted(batches.items()):
        latlon=np.unique(np.asarray(values),axis=0)
        points=np.array(project.transform(latlon[:,1],latlon[:,0])).T-origin
        undulation=geoid(points)
        heights=latlon[:,2]-undulation
        nominal=terrain.sample(grid,*points.T)
        def example(i):
            return dict(xy5186=np.round(points[i]+origin,4).tolist(),
                        wgs84LatLon=latlon[i,:2].tolist(),ellipsoidalM=fnum(latlon[i,2]),
                        geoidM=fnum(undulation[i]),egm2008M=fnum(heights[i]))
        # A strip of tracks can be within the search box without crossing
        # the highway. Keep local marks even when the beam misses the deck.
        delta=np.linalg.norm(points[:,None,:]-cp[None,:,:],axis=2)
        for j,(fid,e,n,z,stamp) in enumerate(marks):
            i=int(delta[:,j].argmin())
            use=delta[:,j]<=35
            if not np.any(use):
                continue
            residual=heights[use]-z
            local=heights[use]-nominal[use]
            control_pairs.append(dict(date=date,track=track,beam=beam,mark=fid,markDate=stamp,
                 markXY5186=np.round(cp[j]+origin,4).tolist(),markM=z,nearestM=fnum(delta[i,j]),
                 nearestPhoton=example(i),nearestPhotonMinusMarkM=fnum(heights[i]-z),
                 nWithin35M=int(use.sum()),photonMinusMarkM=stats(residual),photonMinusGridM=stats(local),
                 spreadP90P10M=fnum(np.percentile(residual,90)-np.percentile(residual,10))))
        pt=sh.points(points)
        lateral=sh.distance(s,pt)
        st=sh.line_locate_point(s,pt)+chain[0]
        # Wider camera-derived strips on the diverging approaches. Separate
        # the two directions and do not assign a carriageway to the median.
        for end,rows in axes.items():
            for side in ('Left','Right'):
                shell=[r[side.lower()] for r in rows]+[r['median'+side] for r in reversed(rows)]
                poly=sh.Polygon(shell)
                check(poly.is_valid,end+' strip polygon')
                ids=np.flatnonzero(sh.contains(poly,pt))
                if not len(ids):
                    continue
                stations=st[ids] if end=='A1' else st[ids]-runs[-1]
                nearest=np.argmin(np.abs(np.abs(stations[:,None])-np.asarray([r['distanceM'] for r in rows])),axis=1)
                classification=np.array([rows[i]['roof'+side] for i in nearest])
                for state in sorted(set(classification)):
                    j=ids[classification==state]
                    approach_hits.append(dict(date=date,beam=beam,track=track,end=end,side=side,
                        roofAsOfMarch2024=str(state),count=len(j),egm2008M=stats(heights[j]),
                        outwardM=stats(np.abs(st[j]-(0 if end=='A1' else runs[-1])))))
        inside=(lateral<=13)&(st>chain[0])&(st<chain[-1])
        if not np.any(inside):
            continue
        idx=np.where(inside)[0]
        centre=np.interp(st[idx],runs,[r['crownZ']+DATUM for r in p])
        for mask,end,ds in ((st[idx]<0,'A1',-st[idx]),(st[idx]>runs[-1],'A2',st[idx]-runs[-1])):
            centre[mask]=[DATUM+crown_z(end,x) for x in ds[mask]]
        # Pre-restoration photons can strike the old roof, foliage or
        # terrain. Compare only with the r1 panel faces actually above XY.
        panel=np.full(len(idx),np.nan)
        for j,(start,stop) in enumerate(zip(runs,runs[1:])):
            use=(st[idx]>=start)&(st[idx]<stop)
            if np.any(use):
                label=p[j]['label']+'-'+p[j+1]['label']
                panel[use]=DATUM+samples(roofs[label],points[idx[use]],True)
        valid=np.isfinite(panel)
        phase='beforeFire' if date<'2022-12-29' else 'restorationWindow' if date<'2025-05-29' else 'afterRestoration'
        mid=np.median(st[idx])
        sector='A1' if mid<0 else 'A2' if mid>runs[-1] else 'bridge'
        count=len(idx)
        heights0=heights[idx]
        best=idx[np.abs(heights0-np.median(heights0)).argmin()]
        groups.append(dict(date=date,track=track,beam=beam,sector=sector,phase=phase,
                      highCount=count,stationFromA1M=stats(st[idx]),egm2008M=stats(heights0),
                      medianExample=example(best),photonMinusGridM=stats(heights0-nominal[idx]),
                      photonMinusModelCrownM=stats(heights0-centre),
                      panelMatchCount=int(valid.sum()),
                      modelPanelM=stats(panel[valid]) if valid.any() else None,
                      photonMinusPanelM=stats(heights0[valid]-panel[valid]) if valid.any() else None,
                      nearestMarkDistanceM=fnum(delta.min()),
                      nearestMarkId=marks[np.unravel_index(delta.argmin(),delta.shape)[1]][0],
                      within35MOnSameBeam=[c['mark'] for c in control_pairs if
                                            (c['date'],c['track'],c['beam'])==(date,track,beam)]))
    # Group medians weight each pass only once. Deliberately include all
    # groups over the minimum count, without clipping by the target Z.
    pairs=[r for r in groups if r['highCount']>=20]
    x=np.asarray([r['stationFromA1M']['median'] for r in pairs])
    y=np.asarray([r['egm2008M']['median'] for r in pairs])
    check(len(x)>=3,'Too few independent beam profiles')
    rate=lambda x,y:fnum(100*np.polyfit(x,y,1)[0])
    leave=[rate(np.delete(x,i),np.delete(y,i)) for i in range(len(x))]
    return dict(groups=groups,controls=control_pairs,approachBySide=approach_hits,fit=dict(groupCount=len(x),
                observedUpperReturnTrendPct=rate(x,y),leaveOneGroupOutPct=stats(leave),
                modelGradePct=fnum(fit['provisionalGrade']*100)),
                limits=['기준점 주변 35m의 반사점과 높이차는 수평 위치가 다른 근방 대조값이다. 35m 범위도 같은 지표의 보장은 없고 하위 10% 역시 지상으로 분류하지 않았다.',
                        '동일 일자·트랙·빔의 중복 위경도 및 타원체고는 하나만 세었다. 횡단 표본은 중심선 양쪽 13m 이내로 제한했다. High는 신호 신뢰도이고 차도·지붕·수관 분류가 아니다.',
                        '빔별 20점 이상인 집단의 관측 높이 중앙값과 수평 누계거리 중앙값을 한 쌍으로 선형회귀했다. 상부 반사 높이의 추세이며 설계 종단경사로 사용하지 않는다.',
                        '접속부 좌우는 차로 후보 영역별로 따로 집계했다. 2024년 3월 로드뷰를 기준으로 가장 가까운 5m 단면의 지붕 구분을 따랐다. 중앙분리 여백과 폭 보류 구간의 경계에는 오차가 있다.',
                        '교량 안쪽은 r1 GLB의 Opal 지붕 삼각면과 같은 XY에서만 비교했다. 접근로와 프레임 틈은 해당 값이 없다. 2022년 12월 이전 구조와 복구 중·이후 구조는 다를 수 있다.'])


def public_sources(folder,queries):
    def item(name,url,file,**meta):
        return dict(name=name,url=url,sha256=digest(folder/file),**meta)
    return [
        item('NASA CMR ATL03 v007',
             'https://cmr.earthdata.nasa.gov/search/granules.json?short_name=ATL03&version=007&bounding_box=126.973,37.405,126.986,37.414&page_size=300',
             'cmr.json',description='https://nsidc.org/data/atl03/versions/7',doi='10.5067/ATLAS/ATL03.007',
             caveat='광역 자료의 목록이다. 지점별 관측 유무는 OpenAltimetry 응답에서 따로 판독했다.'),
        item('NSIDC OpenAltimetry public API',
             'https://openaltimetry.earthdatacloud.nasa.gov/data/openapi/v3/api-docs','schema.json',
             catalogue='https://nsidc.org/openaltimetry',queries=queries,
             note='광역 목록 32건과 1291 궤도 북쪽 21건에서 sampling=false, High 광자만 사용했다. SHA는 응답 JSON 기준이며 NASA 원본 HDF5의 해시가 아니다.'),
        item('NSIDC ICESat-2 release 7 pointing notice',
             'https://nsidc.org/data/user-resources/data-announcements/user-notice-isolated-portions-icesat-2-release-7-data-contain-errors-photon-geolocation-and-heights',
             'notice.html',date='2025-08-25'),
        item('ICESat-2 Technical References Table v4',
             'https://zenodo.org/api/records/16944242/files/ICESat-2_TechRefTable_20250825.xlsx/content',
             'gaps.xlsx',doi='10.5281/zenodo.16944242',sheet='Rel007 Pointing Data Gaps',
             intervals=185,overlapQueryCount=sum(q['overlapsPublishedGap'] for q in queries),
             limits='각 전체 관측파일의 UTC 구간과 겹침을 검사했다. 공지 발행일 이후 관측은 이 판으로 검증할 수 없다.'),
        item('NGA EGM2008 height via PROJ',GEOID,'egm-data.bin',
             indexSHA256=digest(folder/'egm.bin'),indexByteRange=[0,262143],tileByteRange=[22319529,22480945],
             note='원본 전체 SHA가 아니라 0부터 센 두 바이트 구간이다. 2.5분 격자의 좌표 해당 블록 164를 읽었다.',
             method='EPSG:4979 WGS84 타원체고에서 격자 지오이드고를 이중선형 보간해 빼면 EPSG:3855 근사값이다. 한국의 국가수직기준으로 변환하지 않았다.'),
        item('University of Bristol FABDEM V1.2',FAB,'fab.tif',member='N37E126_FABDEM_V1-2.tif',
             catalogue='https://data.bris.ac.uk/datasets/s5hqmjcdj8yo2ibzi9b4ew3sn/',
             date='2022-12-13',level='1 arc-second',memberCRC32=4106285712,
             note='SHA와 CRC는 ZIP 내부 한 타일 값이다. Copernicus DSM의 수목·건물 영향 저감 모형이므로 독립 실측과 구별한다. 도로 높이로 이식하지 않았다.'),
        item('LH 과천지식정보타운 공사계획평면도 GC-02-001',
             'https://www.gcuc.or.kr/File/Download/ad8b23ca3785298f54a4afb29e29e62d',
             'gcuc.pdf',page=2,date='2024-06',
             note='지식13·14 주변의 철탑·계획도로·용지 계획고 FH와 GH가 보인다. A1·A2의 동일 측점에서 포장고와 지반고를 읽을 수 없어 기준값에서 제외했다.')
    ]


def compile_report(folder):
    import numpy as np
    from galhyeon_heights import height_layers
    from collections import Counter
    study=_read(APPROACH)
    axis=study['axes']
    city=_read(ROOT/'generated/terrain.json')
    source=_read(ROOT/'source/terrain.json')
    legacy=_read(ROOT/'galhyeon-terrain-review.json')
    archive=_read(WHOLE/'metadata.json')
    fit=archive['fit']
    check(digest(MODEL)==archive['outputs'][MODEL.name],'Unexpected archived model')
    check(all(crown_z(p['label'],0)==p['crownZ'] for p in (fit['piers'][0],fit['piers'][-1])),
          'The anchored ends differ from the archived crowns')
    for file,sha in [('fab.tif','c9eab34603f3bc8200ba78c7f4a5224c57b4f2662f7cd4a13e462c02786de04b'),
                     ('egm.bin','494599b92926fc558bdfebda419046aac00843301a5e1dfd03e2211cfbc6f45c'),
                     ('egm-data.bin','e248423a0c522c129737cf8ba84ba7d999589f178310f0cfbe0cff8e1c19bf2b')]:
        check(digest(folder/file)==sha,file+' tile hash')
    with (folder/'geoid.tif').open('rb') as f:
        check(f.read(262144)==(folder/'egm.bin').read_bytes(),'Geoid header mismatch')
        f.seek(22319529)
        check(f.read(161417)==(folder/'egm-data.bin').read_bytes(),'Geoid sample mismatch')
    stages,variants,proof=terrain_stages(source,city)
    geoid=raster(folder,'geoid.tif')
    visible=height_layers(city)
    sections=road_sections(axis,stages,variants,raster(folder,'fab.tif'),geoid,visible)
    observations=photon_sources(folder)
    shots=sample_photons(folder,observations,axis,fit,source,stages['cityGridM'],geoid)
    by_roof=Counter(dict(insideRange=0,openRange=0,held=0))
    by_phase=Counter(dict(beforeFire=0,restorationWindow=0,afterRestoration=0))
    for group in shots['approachBySide']:
        by_roof[group['roofAsOfMarch2024']]+=group['count']
    for group in shots['groups']:
        by_phase[group['phase']]+=group['highCount']
    shots.update(countsInApproachStripsByRoof=dict(by_roof),countsIn13mAxisBandByDate=dict(by_phase))
    proof['junctions']=junctions(study,visible,stages['cityGridM'])
    proof['gradeSensitivity']={
        'note':'교대 고정 후 상부 반사 추세를 그대로 연장할 경우와 기존 가설의 높이차다. 지붕 높이와 실제 종단이 모두 달라질 수 있어 도로 보정에는 쓰지 않았다.',
        'magnitudeM':{str(d):fnum(abs(shots['fit']['observedUpperReturnTrendPct']/100-fit['provisionalGrade'])*d)
                      for d in [25,35,50,100,200]}}
    offset_by_end={}
    for end in ENDS:
        initial=axis[end][0]['centre']
        origin=np.array([198450.,534750.])
        mark=min(proof['marks'],key=lambda p:np.linalg.norm(np.subtract(p['xy5186'],origin)-initial))
        offset_by_end[end]=dict(closestFittedMarkId=mark['id'],
            distanceM=fnum(np.linalg.norm(np.subtract(mark['xy5186'],origin)-initial)),
            crownZ=crown_z(end,0),crownAbsM=crown_z(end,0)+DATUM,
            localZAt200M=crown_z(end,LIMIT_M),slopePct=100*_datum(end)[1])
    proof['endpoints']=offset_by_end
    return dict(asOf='2026-12-16',crs='EPSG:5186',origin=[198450,534750],datumM=DATUM,
                estimate=True,applied=False,approved=False,notNavigable=True,
                verifiedElevation=False,verifiedGround=False,verifiedGrade=False,
                scope='갈현고가교 양 끝에서 바깥쪽 200m까지 접속부 높이의 가능 범위를 검토했다. 지도와 보행면은 변경하지 않았다.',
                decision='r1 교대 높이를 고정한다. 기존 종단 경사 연장은 상판의 접선 연속성을 확인하기 위한 임시값이다. 광자는 지붕과 주변 반사체를 함께 보므로 도로 높이나 경사에 맞추지 않는다.',
                function=dict(name='crown_z(end, distance_m)',unit='m relative to 55 m',validDistanceM=[0,LIMIT_M],
                    outside=None,provisionalGrade=fit['provisionalGrade'],
                    note='A1은 바깥으로 갈수록 감소하고 A2는 증가한다. 5m 간격 선형 검토 자료의 길이가 200m여서 그 너머에는 값을 주지 않는다. 폭이 보류된 구간의 높이도 시나리오 비교에만 사용한다.'),
                inputsSHA256=inputs(),sources=public_sources(folder,observations),
                previousSources=dict(originalTerrain=source['sources'],notice=source['notice'],
                    municipal=legacy['municipalLayers'],note=legacy['municipalNote'],
                    legacyGrade='galhyeon-profile.json',cameraStudy=APPROACH.name),
                method=['평탄화 전후의 기준은 보관 DSM 10m 재표본, 수목·시가지 필터, 시 기준점 보정, 건물 평탄화 후 도시 격자 순이다. 실제 원천 DSM 해상도는 약 30m다.',
                        '각 5m 단면에 중심과 좌우 16개씩을 놓고 외측으로 2% 낮아지는 기존 모형값과 지형 격자를 대조했다. 넓어진 차도 사이 공간도 포함한 단면 가정이며 포장 확정 범위가 아니다.',
                        '중심에서는 지표·보행·도로 삼각면 높이도 분리했다. Highway 계층은 과거 평면 고속도로 투영이므로 하부 지표에서 제외했다. 지형 격자와 도시 내 실제 드레이프 면의 차이가 남을 수 있다.',
                        '갈현고가교 방음터널 복구 2025년 5월 29일 현장 확인을 시기 구분에 썼다. 2024년 3월 지붕 안·개방 판독과 모든 관측일의 구조가 같다고 가정하지 않는다.'],
                cameraEvidence=dict(month='2024-03',provider='Kakao Roadview',detail=APPROACH.name,
                    views=[{k:v[k] for k in ('id','date','pan','tilt','end','side','offsetFromEndM','roof','url')}
                           for v in study['observations'].values() if v['screenChecked'] and
                           v.get('roof') in ('inside','open') and v.get('date')=='2024-03'],
                    limits='열린 하늘과 가드레일·방음벽·램프는 확인했으나 지반 접합점과 절대 표고는 판독하지 못했다. A1 요금소 방면 양쪽 터널 종료 지점은 다르다.'),
                terrain=proof,approaches=sections,laser=shots,
                limitations=['과천시 도시기준점과 위성 지오이드 표고의 수직 기준 일치는 검증하지 못했다. 같은 빔의 근접 광자도 동일 좌표의 지상점이 아니다.',
                             '방음터널의 표면 반사와 실제 노면 사이 높이는 별도다. 차양판·방음벽·차량·수관 등 실제 반사 대상을 판정하지 못했다.',
                             '노면이 보이는 개방 구간에서 고신뢰 광자 및 최신 측량점을 추가 확보해 종단 곡선과 접속도로를 검증해야 한다.'])


def verify(report):
    check(report['inputsSHA256']==inputs(),'Geometry inputs changed')
    check(not report['approved'] and not report['applied'] and not report['verifiedElevation'] and
          not report['verifiedGrade'] and report['notNavigable'],'Study status changed')
    check(report['terrain']['reproduction']['gridExact'],'Grid did not reproduce')
    for label in ENDS:
        rows=report['approaches'][label]['stations']
        check([v['distanceM'] for v in rows]==list(range(0,201,5)),'Missing stations')
        for item in rows:
            check(item['crownZ']==crown_z(label,item['distanceM']),'Crown mismatch')
        check(all(crown_z(label,d) is None for d in (-.01,200.01,float('nan'),math.inf,None)),
              'Out of range extrapolation')
    check(crown_z('P1',0) is None,'Invalid end')
    check(len(report['laser']['groups'])>0,'No photon groups')


def main():
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw-dir',type=Path)
    parser.add_argument('--check',action='store_true')
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    if args.write and not args.raw_dir:
        parser.error('--write requires --raw-dir')
    report=compile_report(args.raw_dir) if args.raw_dir else _read(REPORT)
    verify(report)
    if args.write:
        REPORT.write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    if args.check:
        check(_read(REPORT)==report,'Stored study differs')
    print('A1/A2 profiles',report['laser']['fit'],report['laser']['countsInApproachStripsByRoof'])


if __name__=='__main__':
    main()
