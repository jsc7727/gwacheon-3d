"""A1 isolated approach study, local EPSG:5186 ENU metres, datum 55 m.

build(rows) returns triangle groups only. The existing city terrain, trees,
river corridors, carriageways and inspected abutment are read-only inputs.
The geometric continuation is an estimate. It is not an embankment survey.
"""
import argparse
from collections import defaultdict
from itertools import product
import mmap
from functools import lru_cache
import hashlib
import json
from math import cos, pi, sin
from pathlib import Path

import numpy as np
import shapely as sh
from shapely.affinity import translate

from galhyeon_abutment import rays
from galhyeon_grade import crown_z
from planting_audit import read_glb
from road_audit import records
from test_galhyeon_span import Site
from walk import polygon

ROOT=Path(__file__).resolve().parent
ASSETS=ROOT.parent/'assets'
SRC=ROOT/'generated'
BASE=ROOT.parents[1]/'apps/blender/review-queue/infrastructure/galhyeon-whole/r1'
OUTPUT=ROOT/'galhyeon-west-bank-review.json'
ORIGIN=np.array([198450.,534750.])
PALETTE={
    'A1Grey':(.486,.491,.478), 'A1Rib':(.574,.582,.575),
    'A1Joint':(.229,.238,.225), 'A1Grass':(.14,.218,.075),
    'A1Verge':(.093,.153,.054), 'A1Tuft':(.196,.288,.083),
    'A1Soil':(.265,.213,.155),
}
PITCH=.02
SLAB=.635
LIMIT=25.


def check(ok,detail):
    if not ok:raise ValueError(detail)


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def digest(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def local(p):
    return translate(p,*-ORIGIN)


def area(t):
    u,v=t[1,:2]-t[0,:2],t[2,:2]-t[0,:2]
    return (u[0]*v[1]-u[1]*v[0])*.5


def plane(t):
    grad=np.linalg.solve(t[1:,:2]-t[:1,:2],t[1:,2]-t[0,2])
    return np.r_[grad,t[0,2]-t[0,:2]@grad]


def z_at(p,equation):
    return p@equation[:2]+equation[2]


class Terrain:
    heights=Site.heights

    def __init__(self):
        # Use the same float coordinates as the rendered ground. Never treat
        # Highway_Cover (a flat cartographic overlay) as a road elevation.
        self.near=sh.box(-490,-130,-363,-11)
        bounds=np.reshape(self.near.bounds,(2,2))
        data=load(SRC/'terrain.json')
        check(data['meta']['datumM']==55,'unexpected terrain datum')
        self.avoid={}
        def triangles(mesh):
            p,f=mesh
            if not f:return np.empty((0,3,3))
            arr=np.asarray(p,dtype='f')[f].astype('d')
            xy=arr[:,:,:2]
            near=((xy.min(axis=1)<bounds[1])&(xy.max(axis=1)>bounds[0])).all(axis=1)
            return arr[near]
        def mask(name,arr):
            if len(arr):
                polys=sh.polygons(arr[:,:,:2])
                self.avoid[name]=sh.union_all(polys[sh.area(polys)>1.e-9])
        self.tri=triangles(data['layers']['Ground'])
        footprints=sh.polygons(self.tri[:,:,:2])
        self.index=sh.STRtree(footprints)
        self.footprints=footprints
        self.planes=np.array([plane(t) for t in self.tri])
        for name,mesh in data['layers'].items():
            if name!='Ground' and not name.startswith('Highway_'):mask(name,triangles(mesh))
        garden=load(SRC/'gardens.json')
        for name,mesh in garden['layers'].items():
            mask('GardenSurface_'+name,triangles(garden['gardenSurface'] if name=='Aqua' else mesh))
        self.avoid['Grove']=sh.union_all([sh.Point(p[:2]).buffer(1.5)
            for p in garden['trees'] if self.near.buffer(2).covers(sh.Point(p[:2]))])
        buildings=[polygon(m) for m in load(SRC/'meshes.json') if m['name'].startswith('B_')]
        self.avoid['buildings']=sh.union_all(buildings)
        # Check the actual released trunks, canopy outlines and lamp bases.
        batches=read_glb(ASSETS/'Gwacheon.glb')
        self.plantChecks={}
        for name,(_,points) in batches.items():
            clip=((points.min(axis=1)<bounds[1]+1)&(points.max(axis=1)>bounds[0]-1)).all(axis=1)
            self.plantChecks[name]=dict(total=len(points),nearby=int(clip.sum()))
            if clip.any():
                self.avoid[name]=sh.union_all(sh.convex_hull(sh.multipoints(points[clip])))
        for tag in ('RDL_RDAR_AS','RDL_SWAR_AS','RDL_MDST_AS'):
            self.avoid[tag]=local(sh.union_all([g for _,g in records(15129912,tag)]))
        widths={r.RW_SN:local(g) for r,g in records(15145195,'TL_SPRD_RW')}
        self.road=widths.pop(581)
        self.avoid['otherWidths']=sh.union_all(list(widths.values()))
        self.lots={r.PNU:(r.JIBUN,local(g)) for r,g in records(15144894,'LP_PA_BBND')
                   if local(g).intersects(self.near)}
        # This is only an observation mask. No whole cadastral polygon is
        # raised or assumed to be available land. On the unmeasured side
        # stay within the mapped highway and retain the grey access strip.
        self.extent=sh.union_all([self.road,*[p for lot,p in self.lots.values()
                                  if lot in ('569-1도','570-1도')]])
        self.forbidden=sh.union_all(list(self.avoid.values()))
        self.allowed=self.extent.difference(self.forbidden.buffer(.03)).intersection(self.near)
        sh.prepare(self.allowed)

    def clip(self,triangle):
        # Split along *every* underlying TIN edge and keep only the positive
        # half of the linear height difference. The terminal vertices thus lie
        # on that triangle's actual plane, not on a flat minimum or grid cell.
        t=np.asarray(triangle,dtype='d')
        if abs(area(t))<1.e-9:return
        proposal=plane(t)
        foot=sh.Polygon(t[:,:2])
        if not self.allowed.covers(foot):
            foot=foot.intersection(self.allowed)
        if foot.is_empty:return
        for j in sorted(self.index.query(foot,predicate='intersects')):
            piece=foot.intersection(self.footprints[j])
            if piece.area<1.e-10:continue
            for tri in sh.get_parts(sh.constrained_delaunay_triangles(piece)):
                v=np.asarray(tri.exterior.coords)[:-1]
                dz=z_at(v,proposal-self.planes[j])
                out=[]
                for a,b,p,q in zip(v,np.roll(v,-1,axis=0),dz,np.roll(dz,-1)):
                    if p>=0:out.append(a)
                    if p*q<0:out.append(a+(b-a)*(p/(p-q)))
                if len(out)<3:continue
                xy=np.asarray(out)
                verts=np.column_stack((xy,z_at(xy,proposal)))
                for i in range(1,len(verts)-1):
                    sub=verts[[0,i,i+1]]
                    if abs(area(sub))>1.e-8:yield sub


@lru_cache(maxsize=1)
def terrain():
    return Terrain()


class Parts:
    def __init__(self):
        self.groups={}
        self.indices=defaultdict(dict)

    def add(self,name,material,pts,reverse=False):
        key='A1_'+name
        group=self.groups.setdefault(key,dict(name=key,material=material,vertices=[],faces=[]))
        check(group['material']==material and material in PALETTE,key)
        face=[]
        for p in pts:
            tag=tuple(round(float(v),7) for v in p)
            if tag not in self.indices[key]:
                self.indices[key][tag]=len(group['vertices'])
                group['vertices'].append(list(map(float,p)))
            face.append(self.indices[key][tag])
        check(len(set(face))==3,'collapsed triangle')
        group['faces'].append(face[::-1] if reverse else face)

    def fill(self,name,material,*points):
        for j in range(1,len(points)-1):
            for tri in terrain().clip([points[0],points[j],points[j+1]]):
                self.add(name,material,tri,area(tri)<0)


def underside(row,t):
    z=row['crownZ']-PITCH*max(0.,abs(t)-.95)-SLAB
    return np.r_[np.asarray(row['centre'])+t*np.asarray(row['across']),z]


def main_face(parts,at,top,params):
    x0,x1=params['coverInnerX'],params['coverOuterX']
    start=params['coverCutY']
    pitch=params['coverDrop']/(start-params['coverUpperY'])
    high=top+params['shelfTop']-params['shelfDepth']+.008
    def p(x,y,relief=0.):
        return at(x,y,high-pitch*(y-params['coverUpperY'])+relief)
    end=start+16.
    parts.fill('Apron','A1Grey',p(x0,start),p(x1,start),p(x1,end),p(x0,end))
    # Fine longitudinal combs, interrupted by cross joints. These dimensions
    # and the repeat count are estimates, not a measured panel layout.
    finish=start+10.65
    for i in range(23):
        x=x0+.175+(x1-x0-.35)*i/22
        for j in range(7):
            a=start+.044+j*(finish-start)/7
            b=a+(finish-start)/7-.079
            for dx,u,v in ((-.049,.003,.026),(0,.026,.003)):
                pts=[p(x+dx,a,u),p(x+dx+.049,a,v),p(x+dx+.049,b,v),p(x+dx,b,u)]
                parts.add('Ribs','A1Rib',pts[:3])
                parts.add('Ribs','A1Rib',[pts[0],*pts[2:]])
    for j in range(1,8):
        a=start+j*(finish-start)/7
        parts.fill('Joints','A1Joint',p(x0,a-.015,.004),p(x1,a-.015,.004),
                   p(x1,a+.015,.004),p(x0,a+.015,.004))


def station_rows(rows):
    rows=list(rows)
    check(len(rows)>=2 and abs(rows[0]['distanceM'])<1.e-6,'A1 zero station missing')
    selected=[rows[0]]
    for a,b in zip(rows,rows[1:]):
        s,t=a['distanceM'],b['distanceM']
        check(t>s,'sections must run outwards from A1')
        if s>=LIMIT:break
        if t<=LIMIT:
            selected.append(b)
        else:
            end={k:((np.asarray(a[k])+(np.subtract(b[k],a[k]))*((LIMIT-s)/(t-s))).tolist())
                 for k in ('crownZ','centre','along','across','leftM','rightM')}
            selected.append(dict(end,distanceM=LIMIT))
            break
    check(len(selected)>1,'A1 approach crest missing')
    return selected


def profile(row,side):
    """Read the map width available on the outer side of one station."""
    site=terrain()
    t=row['rightM'] if side==1 else -row['leftM']
    crest=underside(row,t)
    vector=side*np.asarray(row['across'])
    ray=sh.LineString((crest[:2],crest[:2]+vector*24))
    mask=site.extent if side==1 else site.road
    pieces=[line for line in sh.get_parts(ray.intersection(mask))
            if sh.Point(crest[:2]).distance(line)<.001]
    available=max((l.length for l in pieces),default=0.)/np.linalg.norm(vector)
    # The hidden left toe is a fit inside the mapped corridor. Leave a
    # small margin at its edge. Do not extrapolate a vertical retaining wall.
    ratio=1.794/2.23 if side==1 else 1.55
    if side<0 and available>.35:
        stop=available-.32
        z=site.heights(np.array([crest[:2]+stop*vector]))[0]
        ratio=max(ratio,float((crest[2]-z)/stop))
    d=np.linspace(0,19,191)
    f=crest[2]-ratio*d-site.heights(crest[:2]+d[:,None]*vector)
    good=np.flatnonzero(f<=0)
    at=None
    if len(good) and good[0]>0:
        j=good[0]
        at=float(d[j-1]+.1*f[j-1]/(f[j-1]-f[j]))
    return dict(crest=crest.tolist(),slope=ratio,availableM=available,estimatedRunM=at,
                fits=bool(at is not None and at<=available and ratio<1.8))


def shoulder(parts,rows,at,side,params):
    """Rounded end of a bank and transverse sections at actual road stations."""
    p=params
    top=rows[0]['crownZ']
    outside=p['coverOuterX']
    ratio=p['coverDrop']/(p['coverCutY']-p['coverUpperY'])
    high=top+p['shelfTop']-p['shelfDepth']
    material='A1Grass' if side==1 else 'A1Verge'
    prefix='Right' if side==1 else 'Left'
    if side==1:
        start=p['coverCutY']
        z=high+.008-p['coverDrop']
        outer_slope=ratio
    else:
        start=p['shelfFront']
        z=high
        # The left side has a narrow exposed path beyond the embankment.
        # Stop the green slope within the mapped road instead of claiming
        # the field beyond 581 or covering the footway visible through trees.
        outer_slope=1.55
        near,far=-outside,-p['coverInnerX']
        parts.fill('LeftFace',material, at(near,start,z),at(far,start,z),
                   at(far,start+16,z-16*ratio),at(near,start+16,z-16*ratio))
    heel=at(side*outside,start,z)
    stop=16.*ratio
    edge=at(side*outside,start+16,z-stop)
    for i in range(1,15):
        phi=pi*.5*i/14
        nxt=at(side*(outside+stop*sin(phi)/outer_slope),start+16*cos(phi),z-stop)
        parts.fill(prefix+'Round',material,heel,edge,nxt)
        edge=nxt
    # Match the road *underside* at the outer edge, never its paint surface.
    sections=[]
    if side==1:
        sections.append((at(outside,p['coverUpperY'],high+.008),np.array(rows[0]['across']),outer_slope))
    for row in rows:
        spec=profile(row,side)
        check(spec['fits'],('insufficient approach width',side,row['distanceM'],spec))
        sections.append((np.array(spec['crest']),np.array(row['across']),spec['slope']))
    for crest,vector,slope in sections:
        toe=crest+np.r_[side*vector*(stop/slope),-stop]
        # The first transverse ray of the shoulder is the outer edge of
        # the round apron, not a second overlapping cover.
        parts.fill(prefix+'Verge',material,heel,edge,toe,crest)
        heel,edge=crest,toe

    # Rear of the ledge to the underside of the first approach section.
    # A sloped shoulder is shown below the narrow shelf. The hidden median,
    # backwall, fill interior, foundations and access remain unmodelled.
    r0,r1=rows[:2]
    f=min(1.,2.8/r1['distanceM'])
    x0,x1=side*p['coverInnerX'],side*outside
    def end(t):
        a=underside(r0,t)
        b=underside(r1,t)
        return a+(b-a)*f
    parts.fill(prefix+'Seat','A1Soil',at(x0,p['shelfBack'],high),at(x1,p['shelfBack'],high),
               end(x1),end(x0))


def grass(parts):
    """Small relief on the observed green shoulder only, not new tree sites."""
    rng=np.random.default_rng(715366)
    for prefix in ('RightRound','RightVerge','LeftRound','LeftVerge','LeftFace'):
        group=parts.groups.get('A1_'+prefix)
        if not group:continue
        tris=np.array(group['vertices'])[group['faces']]
        for tri in tris:
            n=min(32,int(abs(area(tri))*.66))
            for i in range(n):
                w=rng.uniform(.16,.71,3)
                q=w@tri/w.sum()
                if not -2.3<q[2]<4.1:continue
                # Both feet of every blade lie on the existing triangle.
                for j in range(3):
                    a,b=(q*.964+tri[t]*.036 for t in (j,(j+1)%3))
                    tip=(a+b)*.5+np.array([.037*sin(i+j),.051*cos(j),rng.uniform(.08,.216)])
                    pts=np.array([a,b,tip])
                    if np.linalg.norm(np.cross(b-a,tip-a))>1.e-6:
                        parts.add('Tufts','A1Tuft',pts,area(pts)<0)


def build(rows):
    """Return the separate review patches. Input stations carry local crownZ."""
    stations=station_rows(rows)
    first=stations[0]
    meta=load(BASE/'metadata.json')
    a=meta['fit']['piers'][0]
    check(a['label']=='A1' and all(np.allclose(first[k],a[k],rtol=0,atol=.001)
                                   for k in ('centre','along','across','crownZ')),'wrong A1 reference')
    for row in stations:
        check(np.isfinite(row['crownZ']) and min(row['leftM'],row['rightM'])>15.,
              'unsupported A1 cross-section')
    params=meta['wallSources']['A1']['assumedDimensionsM']
    def at(x,y,z):
        return np.r_[np.array(a['centre'])+x*np.array(a['across'])+y*np.array(a['along']),z]
    parts=Parts()
    main_face(parts,at,first['crownZ'],params)
    for side in (1,-1):shoulder(parts,stations,at,side,params)
    grass(parts)
    return list(parts.groups.values())


def perspective(stations):
    """Cross the recorded bearings. These are *not* surveyed point heights."""
    evidence=load(ROOT/'galhyeon-north-end-review.json')
    station=stations[0]
    camera_ids=('1208328186','1208328185')
    cameras=np.array([evidence['cameras'][key]['cameraXY5186'] for key in camera_ids])-ORIGIN
    focal=evidence['image']['focalPx']
    basis=np.linalg.inv(np.array([station['across'],station['along']]))
    results={}
    for name,pixels in [('outerCorner',((632,278),(650,267))),('smallMark',((662,297),(701,288)))]:
        def cross(offset):
            v=np.array([rays([np.add(pixel,[dx,0])],pan,0,focal,np.eye(2))[0]
                        for pixel,dx,pan in zip(pixels,offset,(307,323))])
            factors=np.linalg.solve(np.column_stack((v[0,:2],-v[1,:2])),cameras[1]-cameras[0])
            check((factors>0).all(),'reversed sight ray')
            point=cameras[0]+factors[0]*v[0,:2]
            return point,(point-station['centre'])@basis,terrain().heights(cameras)+2.50-factors*v[:,2]
        xy,local_xy,z=cross((0,0))
        samples=np.array([cross(pair)[1] for pair in product((-4,4),repeat=2)])
        results[name]=dict(pixelPairs=pixels,xy=xy.tolist(),frameXY=local_xy.tolist(),
                           stressRangeM=[samples.min(axis=0).tolist(),samples.max(axis=0).tolist()],
                           inferredCameraHeightAssumedM=2.5,independentLocalZ=z.tolist())
    return dict(cameras=camera_ids,pans=[307,323],lens=evidence['image'],points=results,
                limits='동일 지점 가정과 가로 ±4px 민감도를 함께 기록했다. 두 시점의 높이 차가 커서 모서리·표지 광선의 교점을 콘크리트 끝이나 지면으로 사용하지 않았다.')


def glb_contact(station,params,apron):
    """Compare actual r1 apron and vegetation coordinates against the extension."""
    from test_galhyeon_section import read_glb
    from test_galhyeon_span import enu_matrix
    path=BASE/'Galhyeon-A1-A2.glb'
    check(digest(path)==load(BASE/'metadata.json')['outputs'][path.name],'archived A1 model changed')
    samples=defaultdict(list)
    with path.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as raw:
        doc,data=read_glb(raw)
        for node in doc['nodes']:
            part=node['extras']['part']
            if part not in ('A1_Right_Slope','A1_Right_Turf','A1_Right_Grass','A1_Right_Shrub'):continue
            mat=enu_matrix(node)
            for prim in doc['meshes'][node['mesh']]['primitives']:
                xyz=data(prim['attributes']['POSITION'],True)@mat[:3,:3].T+mat[:3,3]
                samples[part].append(xyz)
        del data
    origin=np.asarray(station['centre'])
    inverse=np.linalg.inv(np.array([station['across'],station['along']]))
    def delta(points):
        xy=(points[:,:2]-origin)@inverse
        expected=(station['crownZ']+params['shelfTop']-params['shelfDepth']+.008
                  -(xy[:,1]-params['coverUpperY'])*params['coverDrop']/(params['coverCutY']-params['coverUpperY']))
        return xy,points[:,2]-expected
    cover=np.vstack(samples['A1_Right_Slope'])
    xy,dz=delta(cover)
    line=cover[(abs(xy[:,1]-params['coverCutY'])<.0001)&(abs(dz)<.0001)]
    check(len(line)>=2,'no r1 slope terminal edge')
    xyz=np.asarray(apron['vertices'])
    a,z=delta(xyz)
    edge=xyz[abs(a[:,1]-params['coverCutY'])<.00001]
    error=np.linalg.norm(line[:,None]-edge[None,:],axis=2).min(axis=1).max()
    check(error<.0001 and abs(z).max()<1.e-6,'apron misalignment')
    grass={}
    for label in ('A1_Right_Turf','A1_Right_Grass','A1_Right_Shrub'):
        vertices=np.unique(np.vstack(samples[label]),axis=0)
        _,height=delta(vertices)
        if label!='A1_Right_Turf':
            height-=params['greenRelief']
        check(height.min()<0<height.max(),label+' detached')
        grass[label]=dict(samples=len(vertices),minRelativeM=float(height.min()),maxRelativeM=float(height.max()))
    return dict(glbSHA256=digest(path),oldEdgeMaxErrorM=float(error),slopePlaneResidualM=float(abs(z).max()),
                existingPlantOffsets=grass,
                limits='원래 Turf는 회색 면에, 잎·관목의 하단은 그 녹지층의 기준 경사면에 걸치는지 확인했다. 기존 풀과 콘크리트는 수정하지 않는다.')


def inspect(rows,groups):
    site=terrain()
    base={}
    bounds={}
    stats={}
    contact=[]
    for group in groups:
        name=group['name']
        p=np.asarray(group['vertices'])
        tri=p[group['faces']]
        normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        check(np.isfinite(p).all() and np.min(np.linalg.norm(normal,axis=1))>1.e-9,name)
        packed=tri.astype('f')
        min_area=float(.5*np.linalg.norm(np.cross(packed[:,1]-packed[:,0],packed[:,2]-packed[:,0]),axis=1).min())
        check(min_area>1.e-8,(name,'collapsed float32 triangle'))
        probes=np.vstack([p,tri.mean(axis=1)])
        dz=probes[:,2]-site.heights(probes[:,:2])
        check(dz.min()>-.00001,('piercing terrain',name,float(dz.min())))
        mask=sh.union_all(sh.polygons(tri[:,:,:2]))
        check(mask.distance(site.forbidden)>.015 and mask.difference(site.extent).area<.0001,
              ('protected feature hit',name))
        stat=dict(material=group['material'],vertices=len(p),triangles=len(tri),areaXYM2=mask.area,
                  minFloat32TriangleM2=min_area,
                  minGapM=float(dz.min()),maxGapM=float(dz.max()))
        stats[name]=stat
        if name in ('A1_Tufts','A1_Joints','A1_Ribs'):continue
        check((normal[:,2]>0).all(),('reversed face',name))
        base[name]=mask
        bounds[name]=p
        n=int(np.sum(np.abs(dz[:len(p)])<.00001))
        stat['toeVertices']=n
        if not name.endswith('Seat'):
            check(n>=2,('no terrain contact',name))
            contact.extend(p[abs(dz[:len(p)])<.00001].tolist())
    apron=next(part for part in groups if part['name']=='A1_Apron')
    params=load(BASE/'metadata.json')['wallSources']['A1']['assumedDimensionsM']
    match=glb_contact(rows[0],params,apron)
    union=sh.union_all(list(base.values()))
    check(sum(p.area for p in base.values())-union.area<1.e-5,'overlapping bank panels')
    offsets=[]
    for side,label in ((1,'Right'),(-1,'Left')):
        for r in station_rows(rows):
            x=r['rightM'] if side>0 else -r['leftM']
            edge=underside(r,x)
            offsets.append(np.linalg.norm(bounds['A1_'+label+'Verge']-edge,axis=1).min())
    check(max(offsets)<.0001,('road-edge gap',max(offsets)))
    return dict(parts=stats,totalTriangles=sum(q['triangles'] for q in stats.values()),
                treeAndPoleChecks=site.plantChecks,
                areaXYM2=union.area,groundContactSamples=len(contact),
                roadEdgeSamples=len(offsets),maxRoadSoffitGapM=float(max(offsets)),existingA1=match,
                protected={name:dict(gapM=union.distance(shape),overlapM2=union.intersection(shape).area)
                           for name,shape in site.avoid.items() if not shape.is_empty},
                parcelOverlays=[dict(pnu=pnu,lot=lot,areaM2=union.intersection(shape).area,
                                     outsideMappedHighwayM2=union.intersection(shape).difference(site.road).area)
                                for pnu,(lot,shape) in site.lots.items() if union.intersection(shape).area>.001])


def review_rows():
    r=load(ROOT/'galhyeon-approach-review.json')
    check(r['crs']=='EPSG:5186' and r['datumM']==55 and not r['approved'] and not r['applied'],'axis data')
    return [dict(row,crownZ=crown_z('A1',row['distanceM'])) for row in r['axes']['A1']]


VIEWS=(
    ('1208328186','2026-04',307,0,'보와 비탈 바깥 모서리 및 작은 표지. 컨테이너로 하부 가림.'),
    ('1208328186','2026-04',317,-4,'모서리 (572,302), 작은 표지 (597,318) 주변에서 빗살 모양 보강재가 보임.'),
    ('1208328186','2026-04',301,-4,'녹지 비탈과 어두운 세로 경계. 벽의 깊이·높이는 판독 불가.'),
    ('1208328185','2026-04',323,0,'거더 끝과 흰색 표지 추정. 배수관 자재에 사면 아래쪽 가림.'),
    ('1208328185','2026-04',332,-5,'회색 보강재와 가로 줄눈 확인.'),
    ('1211803848','2026-06',260,0,'반대쪽 수풀과 흙 사면. 좁은 회색 길 위치·폭은 실측되지 않아 바깥을 남김.'),
    ('1180281096','2024-03',308,7,'복구 이전 양방향 가림터널의 연속성 참고. 현행 상부 설비나 접지 근거로 사용하지 않음.'),
)


def report():
    rows=review_rows()
    groups=build(rows)
    stations=[]
    for row in rows:
        d=row['distanceM']
        if d>50:break
        rec=dict(distanceM=d,stationM=row['stationM'],centre=row['centre'],crownZ=row['crownZ'],
                 left=profile(row,-1),right=profile(row,1),included=d<=LIMIT)
        stations.append(rec)
    refs=load(ROOT/'galhyeon-north-end-review.json')
    files=[ROOT/name for name in ('galhyeon-north-end-review.json','galhyeon-approach-review.json',
           'galhyeon-profile.json','galhyeon_grade.py','galhyeon_west_bank.py')]
    files.extend(SRC/name for name in ('terrain.json','gardens.json','meshes.json'))
    files.extend([ASSETS/'Gwacheon.glb',BASE/'metadata.json',BASE/'inspection.json'])
    return dict(asOf='2026-12-16',label='A1',crs='EPSG:5186',origin=ORIGIN.tolist(),datumM=55,
                estimate=True,approved=False,applied=False,verifiedElevation=False,notNavigable=True,
                scope='갈현고가교 북서측 A1 교대 아래 비탈과 접속도로의 첫 25m에 대한 추가 관찰 모형. 원도시·도로·지형·수목·하천을 변경하지 않는다.',
                sources={str(f.relative_to(ROOT.parents[1])):digest(f) for f in files},
                municipal=refs['municipal'],
                views=[dict(panoId=k,month=month,pan=p,tilt=t,observation=note,
                            url=f'https://map.kakao.com/?panoid={k}&pan={p}&tilt={t}&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW')
                       for k,month,p,t,note in VIEWS],
                opticalComparison=perspective(rows),sections=stations,
                paletteLinearRGB=PALETTE,
                meshSHA256=hashlib.sha256(json.dumps(groups,sort_keys=True,separators=(',',':'),
                                                       allow_nan=False).encode()).hexdigest(),
                inspection=inspect(rows,groups),
                method=[
                    '교대 좌표와 경사는 Galhyeon-A1-A2 r1의 실제 상부 모형에 맞췄다. 오른쪽 피복 높이차 1.794m와 수평 길이 2.230m는 기존 모형 추정값이다. 지표와의 교선을 따라 마감과 녹지를 자른다.',
                    '접속도로 양단은 단면별 횡경사 2%와 0.95m 중앙 평탄부를 적용하고 중심부터 측정한 도로면 아래 0.635m에서 시작한다. 지지턱 뒤 좁은 경사면은 교대 바로 아래와 도로 밑면의 비교용 추정이다.',
                    '원 지표 TIN의 삼각형 경계마다 새 면을 분할하고 두 평면의 표고 차가 0이 되는 지점에서 교차 보간한다. 평면 고속도로 피복은 중복 지도 도형이므로 지표로 간주하지 않았다.',
                    '실폭도로 581과 접하는 도로 필지 569-1도 및 570-1도를 검토 한계로 사용했다. 반대쪽은 실폭도로 안쪽으로 제한했다. 답 지목과 겹치는 구간은 기존 도로 581 내부의 후보로만 기록했다.',
                    '현재 도시의 지상 차도·보행면·하천·건물 및 기존 수관·줄기·가로등을 보호한다. 신규 사면의 짧은 풀은 보이는 초록빛을 표현한 추정이며 개별 기존 식재를 대체하지 않는다.'],
                limits=[
                    '실제 비탈 하단은 컨테이너와 자재 등에 가려 있다. 지표 교선과 높이, 녹지 경사, 줄눈·보강재의 폭과 반복 수 및 색상은 모형용 추정이다. 카카오 영상 표시월과 촬영점 간 기울기 차이를 보정하지 않았다.',
                    '수직 폐쇄벽, 보이지 않는 중앙 채움, 뒷벽·기초·배수로·공사장 내부·별도 통행로는 생성하지 않았다. 열려 있는 끝단은 모형 범위의 한계다.',
                    '25m 밖은 양쪽 경계의 연속성을 확정할 수 없다. 30~50m 수치는 대조용으로만 남긴다. 좌측 비탈에 필요한 경사가 1.8을 넘거나 우측 경사가 도로 한계에서 잘리는 구간은 보류한다. 경사 1.8은 시각 모형의 외삽 중단값이다.',
                    '지적 경계는 높이 또는 시공 허가 근거가 아니다. 준공 단면·기초 측량·현장 안전이나 공중 통행 가능성을 인증하지 않는다.'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--write',action='store_true',help='write the west bank study JSON only')
    mode.add_argument('--check',action='store_true',help='recompute against the recorded inputs')
    args=parser.parse_args()
    result=report()
    if args.write:
        OUTPUT.write_text(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8')
    else:
        check(load(OUTPUT)==json.loads(json.dumps(result,allow_nan=False)),
              'A1 west bank evidence or geometry changed')
    print('A1 review only',result['inspection']['totalTriangles'],result['meshSHA256'])
