"""Fit a provisional P2-P12 line to street photo rays, separate from city data.

The line is a visual comparison aid. No camera is a surveyed control point,
and the vertical estimate is incompatible with the register height.
"""
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import shapely as sh

ROOT=Path(__file__).resolve().parent
ORIGIN=np.array([198450.,534750.])
FILES=['galhyeon-'+name+'.json' for name in ('viewpoints','baselines','west','east','span-fit','viaduct-sources')]
FILES.append('generated/terrain.json')


def load(name):
    return json.loads((ROOT/name).read_text())


def ground(point,g):
    u,v=(np.array(point)-[198450,534750]-g['origin'])/g['step']
    i,j=int(u),int(v)
    x,y=u-i,v-j
    grid=g['grid']
    return (1-max(x,y))*grid[j][i]+min(x,y)*grid[j+1][i+1]+max(x-y,0)*grid[j][i+1]+max(y-x,0)*grid[j+1][i]+55

# (Kakao camera ID, azimuth) -> column: (cap/shaft joint, visible foot).
# 1280x720 image coordinates, y down, June 2026. Values are approximate.
# Do not use a second pan from the same viewpoint as another camera.
obs={
 (1211808938,37):{'2R':[275,372],'2L':[304,374],'3R':[250,355],'3L':[294,362]},
 (1211803845,175):{'3L':[281,324],'3R':[296,350],'4L':[289,335]},
 (1211803810,277):{'3L':[286,375],'3R':[284,368]},
 (1211803979,205):{'4L':[290,382],'4R':[300,382],'5L':[289,367],'5R':[305,367]},
 (1211803794,214):{'4R':[319,407],'5R':[315,398],'6L':[293,376],'6R':[315,380]},
 (1211729099,4):{'6R':[335,389],'6L':[344,383],'7R':[254,400],'7L':[303,391]},
 (1211808450,195):{'6R':[298,382],'6L':[264,405],'7R':[288,359],'7L':[268,354]},
 (1211728507,181):{'6R':[317,417],'6L':[275,439],'7R':[328,389],'7L':[318,384]},
 (1211808442,213):{'8L':[238,353],'8R':[272,367],'7L':[268,394]},
 (1211808434,213):{'8L':[272,398],'9R':[304,391],'7R':[322,378]},
 (1211808427,213):{'8R':[297,391],'9L':[271,393],'10R':[280,398]},
 (1211808411,213):{'11L':[227,416],'11R':[281,419],'10R':[285,419]},
 (1211808407,213):{'11L':[240,415],'11R':[284,411],'12R':[265,400]},
 (1211808401,213):{'12L':[279,403],'12R':[306,398],'11R':[307,392]},
 (1211808188,213):{'11R':[313,393],'11L':[291,397]},
 (1211808405,171):{'12L':[255,390],'12R':[283,396]},
 (1211808413,149):{'11L':[248,396],'11R':[279,413],'12L':[293,356],'12R':[310,363]},
}

def low_ground(terrain):
    tri=np.concatenate([np.asarray(v,dtype=float)[f] for k,(v,f) in terrain["layers"].items() if f and (k=="Ground" or k.startswith("River_") or k=="Water")])
    tri=tri[sh.area(sh.polygons(tri[:,:,:2]))>1e-9]
    shapes=sh.polygons(tri[:,:,:2])
    tree=sh.STRtree(shapes)
    def low(c):
        disk=sh.Point(c).buffer(1.03,quad_segs=48)
        z=[]
        for i in tree.query(disk,predicate='intersects'):
            cut=sh.get_coordinates(disk.intersection(shapes[i]))
            # Heights are affine over every ground triangle so their minimum
            # on a clipped triangle occurs at a vertex of the intersection.
            a,b,d=np.linalg.solve(np.c_[tri[i,:,:2],np.ones(3)],tri[i,:,2])
            z.extend(cut[:,0]*a+cut[:,1]*b+d)
        if not z:raise ValueError('Missing footprint terrain')
        return float(min(z))
    return low


def make():
    sources,base,west,east,reference,register,terrain=map(load,FILES)
    camera={int(p['panoId']):np.asarray(p['redirectXY']) for j in sources['junctions'] for p in j['kakao']}
    camera.update({int(p['panoId']):np.asarray(p['redirectXY']) for p in base['candidates']})
    raw={p['label']:p for doc in (west,east) for p in doc['piers']}
    stations=[raw[f'P{n}'] for n in range(2,13)]
    centres=np.array([p['centreXY']for p in stations])
    lengths=np.linalg.norm(np.diff(centres,axis=0),axis=1)
    assert min(lengths)>29 and max(lengths)<65.001
    chain=np.cumsum(np.r_[0.,lengths])
    chain-=(chain[4]+chain[5])/2
    focal=reference['sample']['fittedFocalPx']
    min_floor=low_ground(terrain)
    records=[]
    for i,p in enumerate(stations):
        name=p['label']
        c=centres[i]
        along=centres[min(i+1,10)]-centres[max(i-1,0)]
        if name in ('P6','P7'):
            along=centres[5]-centres[4]
        along=along/np.linalg.norm(along)
        right=along[::-1]*[1,-1]
        skewvector=np.subtract(p['rightXY'],p['leftXY'])
        across=skewvector/np.dot(skewvector,right)
        shifted=[c+across*x for x in (-7.85,7.85)]
        ground_z=[ground(x,terrain)-55 for x in shifted]
        footing_z=[min(z,min_floor(x-ORIGIN))-.25 for z,x in zip(ground_z,shifted)]
        model=[]
        for (pid,pan),shafts in obs.items():
            for s,(head,foot) in shafts.items():
                if 'P'+s[:-1]!=name:continue
                xyz=shifted[int(s[-1]=='R')]
                angle=math.radians(pan)
                depth=float((xyz-camera[pid])@[math.sin(angle),math.cos(angle)])
                assert depth>0 and foot>head
                height=(foot-head)*depth/focal
                estimate=ground(xyz,terrain)+height+4.86
                model.append(dict(camera=pid,pan=pan,side=s[-1],headY=head,footY=foot,
                    apparentShaftM=round(height,3),estimatedAbsoluteDeckM=round(estimate,3),
                    url=f'https://map.kakao.com/?panoid={pid}&pan={pan}&tilt=0&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW'))
        # Give each photo equal weight when both shafts are visible.
        ids=sorted({m['camera']for m in model})
        levels=[np.median([r['estimatedAbsoluteDeckM'] for r in model if r['camera']==k])for k in ids]
        records.append(dict(label=name,centre=(c-ORIGIN).tolist(),along=along.tolist(),across=across.tolist(),
            groundZs=ground_z,footingZs=footing_z,stationM=float(chain[i]),observations=model,photoCount=len(ids),
            medianDeckM=float(np.median(levels)),pierAveragingM=float(np.linalg.norm(shifted[0]-p['leftXY']))))
    # Median of pair slopes. Hold out the two J104 piers when estimating the
    # grade, so the P6/P7 comparison is not forced to agree with the r2 model.
    other=[r for r in records if r['label'] not in ('P6','P7')]
    grade=float(np.median([(b['medianDeckM']-a['medianDeckM'])/(b['stationM']-a['stationM'])
        for i,a in enumerate(other) for b in other[i+1:]]))
    intercept=float(np.median([r['medianDeckM']-grade*r['stationM'] for r in other]))
    for r in records:
        level=intercept+grade*r['stationM']
        r['crownZ']=level-55
        r['photoMinusLineM']=r['medianDeckM']-level
        r['deckToEstimatedGroundM']=[r['crownZ']-t for t in r['groundZs']]
    known=register['bridgeRegister']['commonRecord']
    assert known['facilityNo']=='715366'
    return dict(crs='EPSG:5186',origin=ORIGIN.tolist(),datumM=55,estimate=True,approved=False,
        scope='P2에서 P12까지의 연속 구간 검토용 사본. 양쪽 교대와 P1은 보류한다.',
        spanM=float(lengths.sum()),widthM=known['widthM'],segmentLengthsM=lengths.tolist(),
        registerLengthM=known['lengthM'],registerHeightM=known['maxDeckTopToGroundOrWaterM'],
        image=dict(date='2026-06',size=[1280,720],tilt=0,zoom=0,focalPx=focal,assumedHeadToDeckM=4.86),
        provisionalGrade=grade,interpolatedAtJ104M=intercept,
        earlierJ104M=reference['lowerHeightFit']['modelCrownZ']+55,
        heldOut=['P6','P7'],piers=records,
        method='카카오 로드뷰에서 기둥과 가로보 접점부터 바닥까지 보이는 높이를 읽었다. 양쪽이 한 영상에 보이면 중앙값 하나를 쓰고 교각별 중앙값을 구했다. P6·P7을 제외한 아홉 쌍의 기울기 중앙값으로 종단을 근사했다.',
        limits=['촬영 좌표·방위각과 기둥 하단의 공사 가림, 렌즈 왜곡·기울기는 미보정이다.',
                '기존 격자 지반은 실측 포장 고도가 아니다. 보이는 기둥 위 약 4.86m는 가정이다.',
                '교량 조서 교고와 불일치한다. 실측 종단과 차도 통과 높이로 사용하지 않는다.',
                '기둥 축은 관측 중점과 방향을 유지하며 양방향 간격을 단면 기준으로 맞췄다.'],
        sourceSHA256={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in FILES})

if __name__=='__main__':
    fit=make()
    (ROOT/'galhyeon-profile.json').write_text(json.dumps(fit,indent=2,ensure_ascii=False,allow_nan=False)+'\n')
    print('P2 to P12',fit['spanM'],'slope',fit['provisionalGrade'],'interpolated J104',fit['interpolatedAtJ104M'])
    print([(r['label'],r['photoCount'],round(r['medianDeckM'],2)) for r in fit['piers']])
