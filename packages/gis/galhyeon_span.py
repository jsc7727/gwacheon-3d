"""Reconstruct a J104 inspection span from two panorama bearings and a check view.

Run with the packages/gis environment. This writes no road, walkway or city
data. Ray intersections are estimates, not an engineering centreline.
"""
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import shapely as sh
from walk import polygon

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT/'galhyeon-viewpoints.json'
# Pixel columns were read at shaft centres near the horizon (1280x720, roll
# and tilt assumed zero). Column order is P6 right/left then P7 right/left in
# the local frame facing Seongnam. Multiple pans do not add independent rays.
CAMERAS = {
    '1211729099': ([495589,1086244], 4, [443,510,969,896], [(340,611),(340,667),(43,660),(43,616)]),
    '1211808450': ([495624,1086468], 195, [958,1154,458,368], [(218,762),(218,864),(166,656),(166,588)]),
}
CHECK = dict(panoid='1211728507', xy=[198239.2,534594.0], pan=181,
             columns=[978,1122,524,449],date='2026-06')
LABELS = ['P6-R','P6-L','P7-R','P7-L']

def ray(pan, x, f):
    a = math.radians(pan)+np.arctan2(x-640,f)
    return np.stack([np.sin(a),np.cos(a)],axis=-1)

def focal():
    # Minimise the disagreement between bearings to a fixed column centre
    # when panning, independent of the GIS camera position.
    f = np.arange(270.,500.,.05)
    residuals = []
    for _,pan,xs,rotated in CAMERAS.values():
        for x,(other,px) in zip(xs,rotated):
            err = math.radians(pan-other)+np.arctan2(x-640,f)-np.arctan2(px-640,f)
            residuals.append(np.arctan2(np.sin(err),np.cos(err)))
    rms = np.rad2deg(np.sqrt(np.mean(np.square(residuals),axis=0)))
    i = rms.argmin()
    return float(f[i]),float(rms[i])

def measure(f):
    result=[]
    for i in range(4):
        centres=[]; headings=[]
        for xy,pan,xs,rotated in CAMERAS.values():
            pos=np.array(xy)*.4+[0,100000]
            other,px=rotated[i]
            v=ray(pan,xs[i],f)+ray(other,px,f)
            v=v/np.linalg.norm(v)
            centres.append(pos)
            headings.append(v)
        p,q=centres
        a,b=headings
        d=np.linalg.solve(np.stack([a,-b],axis=1),q-p)
        assert np.min(d)>0
        result.append(p+d[0]*a)
    return np.array(result)

def read(f):return json.loads(f.read_text())
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def vals(p):return np.round(p,4).tolist()


def solution():
    refs=read(SOURCE)
    xy0=np.asarray(refs['origin'])
    poses={str(p['panoId']):p['redirectXY'] for p in refs['observedKakao'] if p['junction']=='J104'}
    for p,(raw,*_) in CAMERAS.items():
        assert np.allclose(poses[p],np.asarray(raw)*.4+[0,100000],rtol=0,atol=.001)
    gis=next(j for j in refs['junctions'] if j['id']=='J104')
    f,rms=focal()
    pts=measure(f)
    centre=pts.mean(axis=0)
    direction=pts[2:].mean(axis=0)-pts[:2].mean(axis=0)
    raw_span=float(np.linalg.norm(direction))
    along=direction/raw_span
    right=np.array([along[1],-along[0]])
    dif=(pts[::2]-pts[1::2]).mean(axis=0)
    skew=float((dif@along)/(dif@right))
    # Fit mean position and skew to the observed column axes. The bridge
    # register caps the inspected length. The actual span schedule is unknown.
    data=read(ROOT/'galhyeon-viaduct-sources.json')['bridgeRegister']['commonRecord']
    assert data['facilityNo']=='715366' and data['widthM']==31.8
    span=min(data['maxSpanM'],raw_span)
    half=span/2
    xs=[-7.85,7.85]
    anchors=np.array([centre+along*(y+x*skew)+right*x for y in (-half,half)for x in xs[::-1]])
    def sight_err(p):
        angle=np.degrees(np.arctan2(*(p-CHECK['xy']).T))
        obs=np.degrees(np.arctan2(*ray(CHECK['pan'],np.array(CHECK['columns']),f).T))
        return (angle-obs+180)%360-180
    err=sight_err(anchors)
    assert max(abs(err))<5 and 63<raw_span<68 and 0<skew<.28
    assert abs(math.degrees(math.atan2(*along))-gis['highwayTangent'])<2
    # Ground is the GIS triangle mesh, relative to the 55 m datum, with no
    # fake thickness from the Highway_Cover cartographic overlay.
    path=ROOT/'generated/terrain.json'
    tr=read(path)
    grid=np.asarray(tr['grid'])
    def ground(p):
        u,v=(p-xy0-tr['origin'])/tr['step']
        i,j=math.floor(u),math.floor(v)
        x,y=u-i,v-j
        return float((1-max(x,y))*grid[j,i]+min(x,y)*grid[j+1,i+1]+
                     max(x-y,0)*grid[j,i+1]+max(y-x,0)*grid[j+1,i])
    def shape(name):
        v,faces=tr['layers'][name]
        tris=np.asarray(v)[np.asarray(faces),:2]
        nearby=(np.abs(tris-(centre-xy0)).min(axis=1)<85).all(axis=1)
        return sh.union_all(sh.polygons(tris[nearby]))
    roads=shape('Roads')
    centres=anchors-xy0
    clear=[round(float(sh.Point(pt).distance(roads))-1.01,3) for pt in centres]
    ground_z=[ground(p) for p in anchors]
    # At 9113, compare visible shafts between the foot and flared cap.
    # These pixel limits and cap thickness are NOT as-built levels.
    view=np.array(poses['1211729113'])
    pixels=[(535,305,392,304),(674,316,392,304),(793,217,379,124),(562,219,389,124)]
    apparent=[]
    for a,(col,top,foot,pan) in zip(anchors,pixels):
        depth=(a-view)@ray(pan,640,f)
        apparent.append(float((foot-top)*depth/f))
    # Actual P6 bottom is occluded by works barriers. P6 pan=304 was
    # captured at x=180..1093 and y=84..496. Cap/foot pixels below use
    # unfurled viewport coordinates. Keep raw results as a diagnostic.
    z_samples=np.add(ground_z,apparent)+4.86
    crest=round(float(np.median(z_samples)),2)
    steps=np.linspace(-half,half,131)
    clearance=min(crest-2.242-ground(centre+right*x+along*(y+skew*x))
                  for x in [-13.05,-7.85,-2.65,2.65,7.85,13.05]for y in steps)
    return dict(name='갈현고가교 P6–P7 과천대로 횡단부 위치 검토',applied=False,
      scope='거리 영상의 촬영 좌표와 방위각을 교차한 한 경간의 검토용 근사치. 교량 설계 좌표와 종단고, 준공 측량값이 아니다.',
      crs='EPSG:5186',origin=xy0.tolist(),datumM=55,inputs={p.name:sha(p)for p in [SOURCE,path,ROOT/'galhyeon-viaduct-sources.json']},
      sample=dict(provider='카카오 로드뷰',date='2026-06',viewport=[1280,720],tilt=0,zoom=0,
        columns=LABELS,correspondences=CAMERAS,layout='각 pano 값은 urlX·Y, 첫 방위각, 네 기둥 화면 x, 각 기둥을 재확인한 방위각과 x의 순서다.',
        fittedFocalPx=round(f,3),rotationRmsDeg=round(rms,4),checkView=CHECK,checkBearingDifferenceDeg=vals(err)),
      rawPierXY=vals(pts),estimatedPierXY=vals(anchors),groundZ=vals(ground_z),radiusAssumedM=1.01,
      clearanceToRoadsM=clear,centreXY=vals(centre),J104XY=gis['xy'],localCentre=vals(centre-xy0),axisY=vals(along),axisX=vals(right),
      rawSpanM=round(raw_span,3),maxRegisteredSpanM=data['maxSpanM'],spanM=span,skew=round(skew,6),
      widthM=data['widthM'],xs=xs,lowerHeightFit=dict(panoid='1211729113',pixels=pixels,
        pixelFields='수직 기둥 중심 x, 머리 y, 바닥 y, 방위각',apparentShaftM=vals(apparent),assumedCapToDeckM=4.86,
        inferredCrownZ=vals(z_samples),modelCrownZ=crest,lowestSampledGirderToTerrainM=round(clearance,3)),
      limitations=['조서의 교고 7m와 영상 비례로 추정한 높이가 맞지 않아 종단고와 하부 높이를 확정하지 않는다.',
        '현장 지반, 사진 방향, 렌즈 왜곡, 공사 가림, 표찰 위치에 따른 오차가 있다. 두 촬영 각도는 같은 촬영점의 수평 보정용이다.',
        '기둥 중심을 차도별 중앙으로 맞춘 모델이다. 65m는 전체 13경간 중 최댓값이며 P6–P7의 실측 길이는 미확인이다.',
        '실제 교대, 접근부, 다른 경간의 교각 위치나 보행 가능 경계를 결정하는 자료로 쓸 수 없다.'])

if __name__=='__main__':
    report=solution()
    (ROOT/'galhyeon-span-fit.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    for key in ('localCentre','rawSpanM','skew','groundZ','clearanceToRoadsM','lowerHeightFit'):print(key,report[key])
