"""Read-only B_11460 roof/court study, EPSG:5186 metres. No Blender or network.

Run with the repository's packages/gis/.venv/bin/python -B and --check.
The two public elevation axes are separately fit to municipal stations in
the building frame. Drone imagery is used to check the fit and resolve curves.
"""
import argparse
from collections import Counter, defaultdict
from hashlib import file_digest, sha256
import json
from math import atan2, ceil, cos, degrees, pi, sin
from pathlib import Path
import struct
import sys

import numpy as np
import shapely as sh

HOME = Path(__file__).resolve().parent
FOOTHILLS = HOME.parent.parent
R1 = FOOTHILLS / 'r1'
FIELD = HOME.parent / 'terraces'
ROOT = FOOTHILLS.parents[3]
GIS = ROOT / 'packages/gis'
BASE = ROOT / 'apps/blender/generated/20261216-gail-cafe-r4-map'
V26 = BASE / 'packages/assets'
sys.path.insert(0, str(GIS))
from test_studies import scene
from test_gail_frontages import archive

KEY = 'B_11460'
ORIGIN = np.array([198450., 534750.])
CENTRE = np.array([198084.213, 535487.049])
GROUND = 63.713
DATUM = 55.
H = 11.
RING = [0,37,36,42,44,40,32,33,28,29,24,25,20,21,16,17,12,13,7,8,6,1,2]
# 2000 x 1415 original drawings. Drawing marks are approximate centre lines.
SOUTH = [(560,0),(1048,37),(1353,33),(1389,24),(835,25)]
EAST = [(622,33),(1092,29),(1491,24)]
COLOUR = { # linear RGB, relative metallic and roughness. No image textures.
    'Patina': (.028,.442,.405,.48,.52),
    'PatinaJoint': (.017,.248,.226,.58,.53),
    'Ridge': (.084,.533,.459,.55,.43),
    'Fascia': (.569,.570,.541,.07,.69),
    'Chalk': (.816,.820,.808,.20,.46),
    'Capping': (.535,.536,.52,.37,.50),
    'Step': (.355,.353,.33,.025,.77),
    'Paving': (.555,.499,.427,.02,.77),
    'Joint': (.399,.361,.313,.04,.79),
    'Bench': (.246,.100,.036,.01,.65),
    'Bed': (.116,.073,.036,.02,.96),
    'Vents': (.188,.162,.145,.032,.77),
    'Sill': (.143,.238,.233,.42,.44),
    'Bar': (.024,.033,.035,.44,.41),
    'Glass': (.069,.242,.256,.05,.16),
}


def load(p):
    return json.loads(p.read_bytes())


def digest(p):
    with p.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def z(pixel):
    # Sections 42/43 and elevations 45–48. Constrain the highest ridge by
    # the register, not by the municipal polygon's area or a floor count.
    return H*(998-pixel)/(998-474)


def axes(raw):
    east = raw[24] - raw[25]
    east /= np.linalg.norm(east)
    return np.stack((east, [-east[1],east[0]]))


def fit(controls, frame, axis):
    pixels, ids = np.asarray(controls).T
    metres = frame[ids,axis]
    a, b = np.polyfit(pixels,metres,1)
    error = pixels*a + b - metres
    return (lambda px: px*a+b), dict(
        controlsPixelVertex=controls, metresPerPixel=a, interceptM=b,
        residualsM=error.tolist(), rmsM=np.sqrt(error @ error/len(ids)),
        maxAbsM=abs(error).max())


def inputs():
    doc = load(FIELD/'gail1-terraces-review.json')[KEY]
    title = load(V26/'map.json')['buildings'][KEY]
    idx = load(R1/'queue.json')
    record = next(v for v in idx['entries'] if v['id']==KEY)
    original = next(v for v in load(GIS/'generated/meshes.json') if v['name']==KEY)
    vertices = np.array(original['vertices'])
    require(np.all(vertices[RING,2]==H), 'Wrong footprint height')
    raw = vertices[:,:2]
    basis = axes(raw)
    frame = (raw-raw[0]) @ basis.T
    footprint = sh.Polygon(frame[RING])
    require(sh.is_valid(footprint) and abs(footprint.area-330.145954)<1e-7 and title['area']==330.148,'Footprint mismatch')
    require(title['register']==doc['lot']['register']=='1000000000000000210180'
            and title['height']==doc['lot']['heightM']==H and title['floors']==3
            and title['groundM']==doc['lot']['groundM']==GROUND
            and np.array_equal(CENTRE,title['centroid']) and title['address']=='가일1로 34',
            'Wrong register, grade or coordinates')
    paths = [FIELD/'gail1-terraces-review.json', FIELD/'evidence.json', R1/'queue.json',
             R1/record['file'], R1/'sources/gail1_terraces.py', GIS/'generated/meshes.json',
             V26/'Gwacheon.glb', V26/'map.json']
    hashes = {str(p.relative_to(ROOT)):digest(p) for p in paths}
    require(hashes[str(paths[3].relative_to(ROOT))]==record['sha256'], 'r1 changed')
    evidence = load(paths[1])
    require(hashes[str(paths[0].relative_to(ROOT))]==evidence['candidateSHA256'][paths[0].name]
            and hashes[str(paths[5].relative_to(ROOT))]==evidence['sourceSHA256']['packages/gis/generated/meshes.json'],
            'Evidence changed')
    for p in paths[-2:]:
        require(hashes[str(p.relative_to(ROOT))]==load(BASE/'manifest.json')['filesSHA256'][str(p.relative_to(BASE))],
                'Saved v26 reference changed')
    photos = {p['number']:p for p in doc['photos']}
    require(set(photos)=={'01','02','03','06','07','11','13','40','42','43','44','45','46','47','48'},
            'Wrong image register')
    ux, fx = fit(SOUTH,frame,0)
    vy, fy = fit(EAST,frame,1)
    require(max(fx['maxAbsM'],fy['maxAbsM'])<.2,'Elevation control drift')
    report = dict(buildingId=KEY, address=title['address'], batch=idx['batch'], date='2026-12-17',
        estimate=True, approved=False, applied=False, blenderChecked=False, survey=False,
        scope='독립 지붕·열린 마당과 그 사이의 상부 외부 구조. 본체와 출입·통행망은 유지.',
        lot=doc['lot'], registerRoof=title['titles'][0]['roofDetail'], sourcesSHA256=hashes,
        evidence=dict(article=evidence['publicRecords'][2], photos=photos,
            comparison='외관 사진 8장과 도면 7장을 2026-12-17 다시 읽어 기록된 SHA-256과 일치 확인. 촬영일 미확인.',
            design='Studio GAON', photographer='Seokgyu Hong',
            section='42(A) 북쪽이 왼쪽, 43(B) 북쪽이 오른쪽, 44(C) 동쪽이 오른쪽.',
            distinction='2층에서 서쪽의 원래 중정 계획은 천창 아래의 내부 공간으로 바뀌었다. 외부에 열린 마당은 동쪽이며 지상까지 관통하지 않는다.'),
        coordinateSystem=dict(crs='EPSG:5186', originM=ORIGIN.tolist(), datumM=DATUM, units='m',
            anchorVertex=0, anchorDistrictXY=raw[0].tolist(), basisEN=basis.tolist(),
            eastTurnDegrees=degrees(atan2(*basis[0,::-1])), axis='25→24',
            frame='[u,v] @ basisEN + anchorDistrictXY = [east,north]. GLB [east,groundM-55+z,-north].',
            stations={str(i):frame[i].tolist() for i in RING}),
        calibration=dict(sourcePixels=[2000,1415], fiveMetreBarX=[1649,1888],
            south45=fx,east46=fy, height={'basePixel':998,'ridgePixel':474,'ridgeHeightM':H},
            caveat='도면의 일부 축에 벽·처마 대응 오차가 있다. 오차는 기준점 맞춤 잔차이며 측량 정밀도가 아니다.'))
    return report, raw[0], basis, frame, footprint, ux, vy


def poly(seq):
    return sh.Polygon(seq)


def arc(x,y,r,a,b,n=20):
    return [(x+r*cos(t),y+r*sin(t)) for t in np.linspace(a,b,n+1)]


def close(vertices):
    # Verifies one solid independently (adjacent components can share edges).
    edges = Counter()
    for t in vertices:
        xyz = [tuple(p) for p in t]
        for a,b in zip(xyz, xyz[1:]+xyz[:1]):
            edges[a,b] += 1
    require(all(n==1 and edges[b,a]==1 for (a,b),n in edges.items()), 'Open or misoriented solid')
    p = np.asarray(vertices)
    a,b,c = (p-p[0,0]).transpose(1,0,2)
    require((a*np.cross(b,c)).sum()>0, 'Non-positive solid volume')


class Model:
    def __init__(self):
        self.data = defaultdict(lambda:defaultdict(list))
        self.solid_count = Counter()
        self.plan = defaultdict(list)

    def shell(self, name, mat, cells, underside=None):
        """Connected planar patches. Emit the liner and only *external* rims."""
        up, low, edges = [], [], {}
        for region, high, bottom in cells:
            require(region.is_valid and not region.is_empty and region.area>1e-8,
                    ('Invalid plate',name,region))
            for t in sh.get_parts(sh.orient_polygons(sh.constrained_delaunay_triangles(region))):
                xy = list(t.exterior.coords)[:3]
                top = [(x,y,float(high(x,y) if callable(high) else high)) for x,y in xy]
                base = [(x,y,float(bottom(x,y) if callable(bottom) else bottom)) for x,y in xy]
                require(min(a[2]-b[2] for a,b in zip(top,base))>1.e-5,'Plate inversion')
                up.append(top)
                low.append(base[::-1])
                for i,j in ((0,1),(1,2),(2,0)):
                    if (xy[j],xy[i]) in edges:
                        edges.pop((xy[j],xy[i]))
                    else:
                        edges[xy[i],xy[j]] = (base[i],base[j],top[j],top[i])
            self.plan[name].append(region)
        for a,b,c,d in edges.values():
            low.extend(([a,b,c],[a,c,d]))
        # Float rounding only reconciles equal mathematical ridges.
        up = np.round(up,8).tolist()
        low = np.round(low,8).tolist()
        close(up+low)
        self.solid_count[name] += 1
        self.data[name][mat].extend(up)
        self.data[name][underside or mat].extend(low)

    def slab(self,name,mat,region,base,top,liner=None):
        self.shell(name,mat,[(region,top,base)],liner)

    def bar(self,name,mat,a,b,width,thickness):
        # Vertical-sided strip along a horizontal or sloping line.
        u,v,z0 = a
        x,y,z1 = b
        dx,dy = x-u,y-v
        norm2 = dx*dx+dy*dy
        require(norm2>1e-9,'Rail needs a run')
        def top(i,j):
            return z0+(z1-z0)*((i-u)*dx+(j-v)*dy)/norm2
        region = sh.LineString([(u,v),(x,y)]).buffer(width/2,cap_style='flat')
        self.slab(name,mat,region,lambda i,j:top(i,j)-thickness,top)

    def guard(self, path, rise=.95, gap=.151):
        name='Guards'
        points=np.array(path)
        for p,q in zip(points,points[1:]):
            d=np.linalg.norm(q[:2]-p[:2])
            offset=np.array([0,0,rise])
            self.bar(name,'Chalk',p+offset,q+offset,.056,.048)
            self.bar(name,'Capping',p+offset*.116,q+offset*.116,.118,.12)
            for x,y,t in np.linspace(p,q,ceil(d/gap),endpoint=False):
                self.slab(name,'Chalk',sh.box(x-.013,y-.013,x+.013,y+.013),t+.081,t+rise-.025)


def plane(a,b,c):
    x,y,z = np.linalg.solve(np.array([[p[0],p[1],1.] for p in (a,b,c)]),[p[2] for p in (a,b,c)])
    return lambda u,v:x*u+y*v+z


def roof(model,name,facets,thickness):
    # The seams follow the folded roof diagonal and the four hip eaves.
    cells=[]
    for region,high,line,courses in facets:
        cells.append((region,high,lambda x,y,h=high:h(x,y)-thickness))
        a,b = line
        for d in courses:
            a1,b1 = np.asarray(a)+d,np.asarray(b)+d
            seam=sh.LineString([a1,b1]).buffer(.008,cap_style='flat').intersection(region.buffer(-.018))
            for part in sh.get_parts(seam):
                if part.area>.0001:
                    model.slab(name+'Seams','PatinaJoint',part,high,lambda x,y:high(x,y)+.009)
    model.shell(name,'Patina',cells,'Fascia')


def hip(model,f,report):
    a,b=f[25,0],f[24,0]
    c,d=f[29,1],f[24,1]
    v=c+(d-c)*.5
    # Pixel 974 and 1249 on the south elevation. The low west end is
    # clipped around the return visible from above (07), not rescaled.
    r,s=[a+(b-a)*(x-835)/(1389-835) for x in (974,1249)]
    eave, ridge = z(532),H-.032
    elbow=6.47
    notch=sh.box(a-1,f[8,1],elbow,f[20,1])
    outline=sh.box(a,c,b,d).difference(notch)
    sw,se,ne,nw=(a,c,eave),(b,c,eave),(b,d,eave),(a,d,eave)
    west,east=(r,v,ridge),(s,v,ridge)
    facets=[]
    for group,offset,run in [([sw,se,east,west],(0,1),v-c),([ne,nw,west,east],(0,-1),d-v),
                             ([nw,sw,west],(1,0),r-a),([se,ne,east],(-1,0),b-s)]:
        xy=[p[:2] for p in group]
        facets.append((poly(xy).difference(notch),plane(*group[:3]),xy[:2],
                       [np.array(offset)*t for t in np.arange(.432,run-.09,.432)]))
    roof(model,'NorthHip',facets,.084)
    # Use a half-module stagger, taken from the small visible plates in 03.
    # Width, reveal and number of courses are not surveyed.
    for region,high,(p,q),courses in facets:
        norm=courses[0]/np.linalg.norm(courses[0])
        along=np.array([-norm[1],norm[0]])
        trim=region.buffer(-.044)
        for i,u in enumerate([np.zeros(2)]+courses):
            for step in range(-16+int(i%2),17,2):
                x=(np.asarray(p)+q)*.5+.421*step*along+u
                seam=sh.LineString([x+.022*norm,x+.41*norm]).buffer(.004,cap_style='flat')
                if not trim.intersects(seam):
                    continue
                for part in sh.get_parts(trim.intersection(seam)):
                    if part.area>.0003:
                        model.slab('NorthHipSeams','PatinaJoint',part,high,lambda x,y:high(x,y)+.004)

    for p,q in [(ne,east),(se,east),(sw,west),(nw,west)]:
        # West hips are interrupted by the flat terrace.
        clipped=sh.LineString([p[:2],q[:2]]).intersection(outline.buffer(-.008))
        line=sh.LineString([p[:2],q[:2]])
        for segment in sh.get_parts(clipped):
            def pt(xy):
                t=line.project(sh.Point(xy),normalized=True)
                return (*xy,p[2]+(q[2]-p[2])*t+.032)
            if segment.length>.03:
                model.bar('NorthHipSeams','Ridge',pt(segment.coords[0]),pt(segment.coords[-1]),.068,.038)
    model.bar('NorthHipSeams','Ridge',(r,v,H),(s,v,H),.06,.038)
    report['northHip']=dict(footprintUV=sh.get_coordinates(outline).tolist(),ridgeUVZ=[[r,v,H],[s,v,H]],
        eaveM=eave, notchM=elbow-a, projectedM2=outline.area, photo07EaveBounds=[788.5,600.5,1111,846],
        references='GIS 25→24, 29→24. 도면 45의 용마루 비례, 46의 중심, 사진 07의 서쪽 단차.')
    return outline


def fold(model,ux,vy,report):
    a,b=ux(550),ux(974)
    c,d=vy(516),vy(840)
    # Two diagonal planes with opposing rounded low ends, not a rectangle
    # with a tinted diagonal. The two orthogonal elevations show the low
    # points after rounding, not the theoretical (removed) corners.
    sw=(a,c,z(560)-.019)
    ne=(b,d,z(585)-.019)
    se=(b,c,z(643))
    nw=(a,d,z(643))
    radius=2.26
    curve_se=arc(b-radius,c+radius,radius,-pi/2,0)
    curve_nw=arc(a+radius,d-radius,radius,pi/2,pi)
    parts=[(poly([sw[:2],*curve_se,ne[:2]]),plane(sw,se,ne)),
           (poly([ne[:2],*curve_nw,sw[:2]]),plane(sw,nw,ne))]
    vec=np.array([b-a,d-c])
    ortho=np.array([-vec[1],vec[0]])/np.linalg.norm(vec)
    facets=[]
    for sign,(region,high) in zip((-1,1),parts):
        facets.append((region,high,[sw[:2],ne[:2]],
                       [sign*t*ortho for t in np.arange(.423,5.6,.423)]))
    roof(model,'SouthFold',facets,.103)
    model.bar('SouthFoldSeams','Ridge',(*sw[:2],z(560)),(*ne[:2],z(585)),.044,.035)
    outline=sh.union_all([p[0] for p in parts])
    low=min(high(*pt) for reg,high in parts for pt in reg.exterior.coords)
    report['southFold']=dict(extentsUV=[a,c,b,d],ridgeUVZ=[[*sw[:2],z(560)],[*ne[:2],z(585)]],
         roundedRadiusM=radius, lowM=low, lowTargetM=z(632), projectedM2=outline.area,
         references='45 남면과 46 동면 절곡선. 07의 북서·남동 곡률, 01과 03의 대각 이음.')
    return outline


def light_estimate(report):
    """External cap size by 07 and 40, heights by two *different* obliques.

    The 2×2 image Jacobian of a horizontal square under weak perspective
    has singular values s, s*abs(cos(tilt)). The projected vertical length
    per metre is therefore sqrt(s**2 - (s*cos(tilt))**2). These are estimates,
    not a reconstruction of the cameras' intrinsics or a measured section.
    """
    # Use uncorrected, local dimensions in each frame. The skylight
    # is slightly BELOW the eave used as a scale reference in 07.
    x0,y0,x1,y1=report['northHip']['photo07EaveBounds']
    west,bottom,east,top=np.array(report['northHip']['footprintUV']).min(0).tolist()+np.array(
        report['northHip']['footprintUV']).max(0).tolist()
    estimates=[(1159-1079)*(east-west)/(x1-x0), (615-529)*(top-bottom)/(y1-y0),
               (654-319)*(1275-1025)*report['calibration']['south45']['metresPerPixel']/(900-341)]
    span=float(np.mean(estimates))
    # Map each horizontal rim in SW,SE,NE,NW order. Backmost corners
    # are approximate, especially in 03 where the top fitting intervenes.
    views={
        '01':[[883,374],[972,414],[1069,367],[981,335],[976,343],[972,433]],
        '03':[[955,631],[1039,580],[928,555],[841,595],[938,558],[955,652]]}
    result=[]
    for number,marks in views.items():
        p=np.array(marks)
        east=(p[1]+p[2]-p[0]-p[3])/(2*span)
        north=(p[2]+p[3]-p[1]-p[0])/(2*span)
        axes,s,_=np.linalg.svd(np.array([east,north]).T)
        up=axes[:,1]*np.sign(-axes[1,1])
        scale=np.sqrt(s[0]**2-s[1]**2)
        require(scale>30 and up[1]<-.96,'Inconsistent oblique reference')
        centre=p[:4].mean(0)
        result.append(dict(image=number, marks=marks, upPixelsPerM=scale,
            curbM=((p[np.argmax(p[:4,1])]-p[5]) @ up)/scale,
            riseM=((p[4]-centre) @ up)/scale))
    curb,rise=np.mean([[r['curbM'],r['riseM']] for r in result],axis=0)
    require(2.7<span<3.3 and .36<curb<.6 and .55<rise<.9,'Cap fit')
    return span,curb,rise,dict(spansM=estimates,observations=result,
        references='07의 천창 테두리 x1079~1159, y529~615를 북측 처마와 비교. 40의 가로 319~654를 마당 폭 341~900과 비교.',
        method='사진 01·03의 남서·남동·북동·북서 끝, 중앙 덮개, 가까운 하단 여섯 점. 정사각형 국소 약원근 투영의 특이값으로 수직 축척 근사.',
        limits='가려진 뒤 꼭짓점, 렌즈와 처마·마당과의 고도차 보정 부족. 두 사선 사진은 같은 추정 폭으로 환산되어 공통 오차가 남는다.')


def skylight(model,ux,vy,report):
    # The structural throat follows C and B. B is offset by 36 pixels
    # relative to 46. The external glass envelope follows 01/03/07/40.
    throat=sh.box(ux(761),vy(933+36),ux(875),vy(1047+36))
    hole=throat.buffer(-.126,join_style='mitre')
    x,y=throat.centroid.coords[0]
    span,height,rise,photo=light_estimate(report)
    a,b=x-span/2,x+span/2
    c,d=y-span/2,y+span/2
    curb=sh.box(a,c,b,d)
    foot=z(657)
    shoulder=foot+height
    cap=shoulder+rise
    model.slab('LightWell','Chalk',throat.difference(hole),foot-.20,foot)
    model.slab('LightWell','Sill',curb.difference(hole),foot,foot+.086)
    model.slab('LightWell','Glass',curb.buffer(-.031,join_style='mitre').difference(
               curb.buffer(-.053,join_style='mitre')),foot+.086,shoulder)
    for i in (a,b):
        for j in (c,d):
            model.slab('LightWell','Chalk',sh.box(i-.046,j-.046,i+.046,j+.046),foot,shoulder)
    centre=(x,y,cap-.038)
    ring=[(i,j,shoulder) for i,j in [(a,c),(b,c),(b,d),(a,d)]]
    glass=[]
    for p,q in zip(ring,ring[1:]+ring[:1]):
        tri=poly([p[:2],q[:2],centre[:2]])
        high=plane(p,q,centre)
        glass.append((tri,high,lambda i,j,h=high:h(i,j)-.023))
        model.bar('LightWell','Bar',(*p[:2],p[2]+.014),(*centre[:2],cap-.019),.046,.031)
        model.bar('LightWell','Sill',(*p[:2],p[2]+.013),(*q[:2],q[2]+.013),.082,.045)
    model.shell('LightWell','Glass',glass)
    model.slab('LightWell','Chalk',sh.box(x-.112,y-.112,x+.112,y+.112),cap-.118,cap)
    report['lightWell']=dict(footprintUV=curb.bounds,sectionFrameUV=throat.bounds,
        topM=cap,sectionTopM=z(586),freeApertureM2=hole.area,photographicFit=photo,
        references='44의 가로 761~875, 43의 깊이 933~1047. 42에서 길이 재확인. 01·07에 사각 유리와 네 모서리 바가 보인다.',
        caveat='단면의 목 부분과 사진의 바깥 유리 크기가 다르다. 내부 개구를 고정하고 사진에서 구한 큰 덮개의 단차는 추정으로 연결했다.')
    return hole


def tower(model,f,report):
    # The return follows the *original GIS arc segments*, even though
    # the photograph shows a continuous parapet. No parcel shift or fit.
    a,c=6.47,f[8,1]
    d=f[20,1]
    rim=[[a,c],[a,d],*f[[20,21,16,17,12,13,7,8]].tolist()]
    wall=poly(rim)
    top=z(510)
    model.slab('Return','Capping',wall,top-.214,top,'Chalk')
    # Upper guard and a break at the head of the spiral stair in 01.
    post=sh.get_coordinates(wall.buffer(-.088,join_style='mitre'))[:-1]
    # Walk the actual inset ring round the other three sides.
    i=int(np.argmin(post[:,1]+post[:,0]*.001))
    j=int(np.argmin(post[:,1]-post[:,0]*.001))
    require(i!=j,'Return landing edge')
    path=np.roll(post,-i,axis=0)
    if np.array_equal(path[1],post[j]):
        path=np.vstack((path[0],path[:0:-1]))
    require(np.array_equal(path[-1],post[j]),'Return ring order')
    spiral_u,spiral_v=3.02,c-.762
    model.guard([(spiral_u-.61,c+.088,top),*((x,y,top) for x,y in path),(spiral_u+.61,c+.088,top)],.718)
    # The photo only resolves the curved stair's diameter and upper exit.
    # Constrain an estimated single turn to the roof break. Exclude from navigation.
    radius=.757
    base=z(657)
    count=17
    model.slab('Spiral','Chalk',sh.Point(spiral_u,spiral_v).buffer(.067,quad_segs=6),base,top+.734)
    curve=[]
    for step in range(count):
        z0=base+(top-base)*step/count
        z1=base+(top-base)*(step+1)/count
        a0=pi/2-2*pi+2*pi*step/count
        a1=a0+2*pi/count
        run=poly([*arc(spiral_u,spiral_v,radius,a0,a1,3),
                  *arc(spiral_u,spiral_v,.063,a1,a0,3)])
        model.slab('Spiral','Chalk',run,z1-.07,z1)
        if step<count-2:
            x0,y0=arc(spiral_u,spiral_v,radius-.028,a0,a1,1)[0]
            x1,y1=arc(spiral_u,spiral_v,radius-.028,a0,a1,1)[1]
            model.slab('Spiral','Chalk',sh.box(x1-.011,y1-.011,x1+.011,y1+.011),z1-.018,z1+.84)
            model.bar('Spiral','Chalk',(x0,y0,z0+.85),(x1,y1,z1+.85),.037,.036)
        curve.append(run)
    model.slab('Spiral','Chalk',sh.box(spiral_u-.426,c-.14,spiral_u+.426,c),top-.09,top)
    report['northWestReturn']=dict(heightM=top,areaM2=wall.area,ringUV=rim,
        references='북서측 모서리는 GIS 선분을 유지. 01·03·07의 흰색 나선계단과 난간을 분리.',
        spiralCentreUV=[spiral_u,spiral_v],spiralRadiusM=radius,spiralStepsEstimate=count,
        caution='계단 지름·단 수·나선 방향과 지지부는 추정. 저층 곡면과 옥상 가장자리의 위치 차이 미해결.')
    return wall,sh.union_all(curve)



def west_screen(model,west,high):
    # 03 and 01 show the same row of small holes, from opposite sides.
    # Work in the v,z plane and cyclically permute (v,z,u) back to (u,v,z).
    top=z(601)
    base=high+.002
    mid=11.55
    north=14.12
    material='Vents'
    model.slab('Screen','Chalk',sh.box(west,8.69,west+.153,mid),base,top)
    model.slab('Screen','Capping',sh.box(west-.014,8.677,west+.166,north+.014),top,top+.026)
    row=sh.box(mid,base,north,top)
    voids=[sh.Point(v,top-.198).buffer(.057,quad_segs=4)
           for v in np.linspace(mid+.112,north-.112,13)]
    profile=row.difference(sh.union_all(voids))
    face=Model()
    face.slab('Panel',material,profile,west,west+.153)
    model.data['Screen'][material].extend(np.array(face.data['Panel'][material])[:,:,[2,0,1]].tolist())
    model.plan['Screen'].append(sh.box(west,mid,west+.153,north))
    model.solid_count['Screen']+=1
    # One short return on the west and three rectangular planter boxes.
    for x,y,w,d in [(1.82,8.82,.54,1.57),(2.40,8.82,1.57,.54),
                     (4.01,8.82,1.57,.54),(5.62,8.82,1.57,.54)]:
        p=sh.box(x,y,x+w,y+d)
        mid=p.buffer(-.049,join_style='mitre')
        model.slab('Planters','Chalk',p.difference(mid),base,base+.402)
        model.slab('Planters','Bed',mid,base,base+.334)


def deck(model,f,ux,vy,opening,report):
    # Cuts for the two open stair flights meet at a SE corner landing.
    # The third flight descends to the second-floor courtyard.
    left,right=ux(1025),ux(1275)
    out=f[33,0]
    south=f[33,1]
    low_y=south+1.38
    corner=low_y+1.07
    # The reference rear wall behind the court lies near 1046 on B.
    top=vy(1046+36)
    top-=1.58  # leave a walkway to north windows, per picture 40
    radius=1.026
    turning=arc(left+radius,top-radius,radius,pi,pi/2)
    high=z(657)
    mid=z(738)
    low=z(815)
    west=8.79
    riser=ux(1121)
    first=ux(1256)
    lower=right
    upper=vy(850)
    behind=14.18
    # One closed upper slab with a square bore and a rounded courtyard.
    edge=[(f[1,0]+.05,vy(817)),(west,vy(817)),(west,south),(riser,south),
          (riser,low_y),(left,low_y),*turning,(right,top),(right,upper),
          (out,upper),(out,behind),(f[1,0]+.05,behind)]
    terrace=poly(edge).difference(opening)
    court=poly([(left,low_y),*turning,(right,top),(right,low_y)])
    landing=poly([(lower,low_y),(first,low_y),(first,south),(out,south),
                  (out,corner),(lower,corner)])
    west_screen(model,f[1,0]+.05,high)
    model.slab('Deck','Paving',terrace,high-.235,high,'Chalk')
    model.slab('Landing','Step',landing,mid-.224,mid,'Chalk')
    model.slab('Court','Paving',court,low-.222,low,'Fascia')
    # Deterministic tile joints. The count and module are a visual estimate.
    for name,shape,level in [('Deck',terrace,high),('Court',court,low)]:
        for i in np.arange(1.3,17,.54):
            for band in (sh.box(i,0,i+.008,23),sh.box(0,i,20,i+.008)):
                for part in sh.get_parts(shape.buffer(-.012,quad_segs=1).intersection(band)):
                    if part.area>1e-4:
                        model.slab(name+'Joints','Joint',part,level,level+.002)
    def flight(path_x,path_y,n,z0,z1,axis):
        limits=[path_x,path_y]
        edges=np.linspace(*limits[axis],n+1)
        for k in range(n):
            limits[axis]=edges[k:k+2]
            (a,b),(c,d)=limits
            top_z=z0+(z1-z0)*(k+1)/(n+1)
            model.slab('Flights','Step',sh.box(a,c,b,d),top_z-.373,top_z,'Chalk')
    # In the east flight positive north is up. In the two southern
    # flights each tread rises towards the street-side landing or hallway.
    lower_start=ux(1114)
    # Direction is explicit for the lower flight, which rises eastward.
    flight((first,riser),(south,low_y),10,mid,high,0)
    flight((right,out),(corner,upper),9,mid,high,1)
    flight((lower,lower_start),(low_y,corner),10,mid,low,0)
    model.guard([(west,south+.05,high),(riser,south+.05,high),(first,south+.05,mid),
                 (out-.05,south+.05,mid),(out-.05,corner,mid),(out-.05,upper,high),
                 (out-.05,behind-.20,high)])
    model.guard([(first,low_y-.055,mid),(riser,low_y-.055,high),(left+.05,low_y-.055,high),
                 *((x,y,high) for x,y in turning),(right+.045,top+.045,high),
                 (right+.045,upper,high),(right+.045,corner,mid)])
    model.guard([(lower_start,corner+.04,low),(lower,corner+.04,mid)])
    # L-shaped planter and benches are separate from the clear court.
    soil=poly([(lower_start,corner+.06),(right-.10,corner+.06),(right-.10,top-1.35),
               (right-.78,top-1.35),(right-.78,corner+1.44),(right-1.47,corner+.78),(lower_start,corner+.78)])
    model.slab('CourtBed','Bar',soil,low+.002,low+.294)
    model.slab('CourtBed','Bed',soil.buffer(-.058),low+.294,low+.327)
    for x0,x1 in [(9.92,12.82),(13.91,16.04)]:
        for x in [x0+.11,x1-.11]:
            model.slab('Seats','Bench',sh.box(x-.065,13.61,x+.065,13.94),high+.002,high+.34)
        for i in range(3):
            y=13.57+i*.147
            model.slab('Seats','Bench',sh.box(x0,y,x1,y+.142),high+.34,high+.414)
    require(terrace.intersection(court).area<1.e-8 and terrace.intersection(landing).area<1.e-8,
            'Terrace covers court or intermediate landing')
    report['openCourt']=dict(levelsM=[low,mid,high], apertureUV=sh.get_coordinates(court).tolist(),
        grossOpeningM2=court.area, centralDeckM2=terrace.area, landingM2=landing.area, stepsEstimate=[10,9,10],
        references='도면 44의 동측 개방부, 43의 북쪽 한계, 45와 46의 계단, 01·07·40의 세 방향 계단과 화단.',
        caveat='계단 단수와 구배, 데크 모듈, 둥근 안쪽 모서리와 화단 폭은 사진상 근사. 내부·방수층·통행을 나타내지 않는다.')
    return terrace, court, landing


def photo_check(report, f):
    # Approximate vertical projection. The principal point is unknown.
    # Fit one radial height term at the SE corner of the outside stair.
    # Do not force any drone measurements onto the GIS footprint.
    north=report['northHip']
    x0,y0,x1,y1=north['photo07EaveBounds']
    eye=np.array([1000.,659.5])
    scale=np.array([-(x1-x0)/(f[24,0]-f[25,0]), (y1-y0)/(f[24,1]-f[29,1])])
    def eave(pt):
        return (np.array(pt)-[f[24,0],f[29,1]])*scale+[x0,y0]
    obs=np.array([823.,346.])-eye
    t=obs @ (eave(f[33])-eye) / (obs@obs)
    k=(t-1)/(north['eaveM']-z(738)-.95)
    require(0<k<.1,'Image registration failed')
    def compare(label,uv,z0,pixel):
        pixel=np.asarray(pixel)
        s=1+(north['eaveM']-z0)*k
        predicted=eye+(eave(uv)-eye)/s
        offset=(predicted-pixel)*s/scale
        return dict(feature=label,uv=uv, heightM=z0,photoXY=pixel.tolist(),
                    predictedPixels=predicted.tolist(),horizontalGapM=np.linalg.norm(offset))
    sw,ne=report['southFold']['ridgeUVZ']
    a,b,c,d=report['lightWell']['footprintUV']
    court=report['openCourt']['apertureUV']
    marks=[
        compare('SW fold',sw[:2],sw[2],[1273,281]),
        compare('NE fold',ne[:2],ne[2],[1029,467]),
        compare('skylight cap',[(a+c)/2,(b+d)/2],report['lightWell']['topM'],[1119,572]),
        compare('court NE guard',court[-3],z(657)+.95,[861,553]),
        compare('court SW guard',court[0],z(657)+.95,[1001,382]),
        compare('garage parapet west',[0.,0.],z(757),[1260,257]),
        compare('NW return rail',[6.38,f[20,1]-.088],z(510)+.718,[1097,782])]
    require(max(p['horizontalGapM'] for p in marks)<1.2,'Image residual > 1.2m, check axes')
    report['photoCheck']=dict(image='07',resolution=[2000,1319],orientation='위쪽 도로가 남쪽, 왼쪽이 동쪽. 40에서는 오른쪽이 남쪽.',
        pxPerMAtEave=scale.tolist(), principalPointEstimate=eye.tolist(),radialHeightCoefficient=k,
        fit='북측 처마 네 모서리에 가로·세로 비율을 맞추고, 동남측 계단 모서리 난간에 단일 고도항을 맞춤.',
        residuals=marks,maxPlanResidualM=max(p['horizontalGapM'] for p in marks),
        warning='대략적인 수직사진 재투영 잔차. 렌즈 왜곡과 주점, 난간 높이와 촬영각은 미확인. 실측 오차가 아니다.')


def parcel_check(report,model,anchor,basis,area):
    """Use the *full* 410 polygon. The study window clips its northern tip."""
    from road_audit import records
    import csv

    lot=report['lot']
    checks={path:h for h,path in (s.split() for s in (GIS/'checksums.txt').read_text().splitlines())}
    for fname in ('15144894.zip','15146680.zip','15145195.zip','register.csv'):
        src=GIS/'source'/fname
        expected=checks['source/'+fname]
        require(digest(src)==expected==lot['sha256'].get(fname,expected),'Source changed '+fname)
        report['sourcesSHA256'][str(src.relative_to(ROOT))]=expected
    with (GIS/'source/register.csv').open(encoding='utf8') as f:
        row,=[r for r in csv.DictReader(f) if r['id']==lot['register']]
    require((row['street'],row['main'],row['lot'],float(row['height']),int(row['floors']),float(row['area']))==
            ('412903195001','34','0410',H,3,496.),'Register mismatch')
    # The buildings=True option filters by centroid and returns *unclipped*
    # geometries. This is required for the lot crossing N 535500 m.
    pnu='4129010300104100000'
    parcel,=[g for r,g in records(15144894,'LP_PA_BBND',buildings=True) if r.PNU==pnu]
    body,=[g for r,g in records(15146680,'TL_SPBD_BULD',buildings=True)
           if r.BUL_MAN_NO==11460 and r.BD_MGT_SN==lot['buildingCode']]
    require(round(parcel.area,2)==lot['parcelM2'] and round(body.area,3)==lot['footprintM2'],
            'Parcel or building area changed')
    def world(part):
        return sh.transform(part,lambda points:points @ basis+anchor+ORIGIN)
    plan=world(sh.union_all([p for regions in model.plan.values() for p in regions]))
    require(world(area).hausdorff_distance(body)<.00075,'Reference vertex moved')
    near=min(((plan.distance(g),r.RW_SN) for r,g in records(15145195,'TL_SPRD_RW')))
    require(parcel.covers(plan) and near[0]>0,'Candidate crosses parcel or real-width road')
    report['municipal']=dict(code=pnu,fullParcelM2=parcel.area, parcelNorthingM=parcel.bounds[3],
        fullAddressPolygonM2=body.area, maxRawToMeshDistanceM=world(area).hausdorff_distance(body),
        candidateOutsideParcelM2=plan.difference(parcel).area,
        candidateOutsideAddressM2=plan.difference(body).area, minParcelEdgeGapM=plan.distance(parcel.boundary),
        realWidthRoadId=near[1], minMappedRoadGapM=near[0],
        limits='공공 도형과 모든 신규 부품의 투영 비교. 처마 일부는 건물 외곽선을 넘지만 지적도 필지 안이다. 실제 경계나 이격거리의 측량·인허가를 의미하지 않는다.')


def footprint_analysis(report, model, anchor, basis, area, hip, south, tower_top, spiral, hole, court, terrace):
    def cast(tris):
        p=(tris[:,:,:2]-anchor) @ basis.T
        polygons=sh.polygons(p)
        return sh.union_all(polygons[sh.area(polygons)>1.e-8])
    def station(box):
        return [(np.asarray(pt) @ basis+anchor).tolist() for pt in sh.get_coordinates(box)]
    def relation(shape):
        return dict(areaM2=shape.area,overlapWithExtrudedBodyM2=shape.intersection(area).area,
                    overhangOutsideGisM2=shape.difference(area).area)
    roofs=hip.union(south)
    cover=roofs.union(tower_top)
    require(hip.intersection(tower_top).area<1e-7, 'Return touches metal beyond notch')
    require(hole.distance(spiral)>.12 and cover.distance(hole)>.02,
            'Light well projects into stair or roof')
    require(court.distance(cover)>.5 and court.distance(hole)>1,
            'Open court projects into roof')
    require(hole.disjoint(terrace.buffer(-.01)),'Skylight closed')
    require(area.covers(court) and area.covers(hole),'Opening crosses GIS envelope')
    glazing=sh.union_all(model.plan['LightWell'])
    gap=report['northHip']['eaveM']-.084-report['lightWell']['topM']
    require(gap>1. and spiral.distance(glazing)>.1 and tower_top.disjoint(glazing),'Light well conflict')
    report['lightWell'].update(hipProjectedOverlapM2=glazing.intersection(hip).area,
        verticalClearanceLowerBoundM=gap,
        note='유리 전체와 중앙 개구를 구분한다. 북동쪽 테두리가 북측 처마 아래로 조금 들어간다. 높이가 달라 수직 간섭은 없다.')
    for part in ('NorthHip','SouthFold','Return','LightWell','Flights','Guards','Spiral'):
        shape=sh.union_all(model.plan[part])
        require(shape.is_valid,part)
        if part in ('NorthHip','SouthFold','Return','Spiral'):
            require(shape.intersection(court).area==0,part+' covers court')
    # Read only the prior version. Later live maps need not have its hash.
    with scene(V26) as s:
        original={}
        for n in [s.nodes[KEY],*s.parts[KEY]]:
            if n['name']!=KEY and n['extras']['layer'] not in ('Roof','Equipment'):
                continue
            tri=np.concatenate([x for _,x in s.triangles(n,GROUND-DATUM)])
            projected=cast(tri)
            original[n['name']]=dict(zM=[tri[:,:,2].min(),tri[:,:,2].max()], areaM2=projected.area,
                roofProjectionOverlapM2=projected.intersection(cover).area,
                skylightProjectionOverlapM2=projected.intersection(hole).area,
                courtProjectionOverlapM2=projected.intersection(court).area)
            if n['name']==KEY:
                original[KEY]['bodyXorM2']=area.symmetric_difference(projected).area
                require(original[KEY]['bodyXorM2']<.004, 'Baseline footprint differs')
                require(abs(tri[:,:,2].max()-H)<.0001, 'Baseline height differs')
    r1=archive(R1,KEY,CENTRE-ORIGIN)
    q=r1[KEY]
    # Check roof and plinth corner sets bidirectionally against the source.
    expected=np.asarray(sh.get_coordinates(area))[:-1] @ basis + anchor
    def mismatch(z0):
        points=q[abs(q[:,2]-z0)<1e-4,:2]
        require(len(points)==len(expected),'Missing r1 footprint station')
        offsets=np.linalg.norm(points[:,None,:]-expected[None,:,:],axis=2)
        return max(offsets.min(0).max(),offsets.min(1).max())
    deviation=max(mismatch(0),mismatch(H))
    require(deviation < .0001,'r1 corner drift')
    old=np.concatenate([r1[KEY+'_Detail_'+suffix] for suffix in ('Green','Teal')])
    former=sh.MultiPoint((old[:,:2]-anchor) @ basis.T).convex_hull
    report['districtXY']={name:station(region) for name,region in [
        ('north',hip),('south',south),('northWest',tower_top),('skyOpening',hole),('court',court)]}
    report['overlap']=dict(gisFromRoundedVerticesM2=area.area,referenceAddressM2=330.148,
        differenceM2=area.area-330.148, baselineV26=original,
        proposals={name:relation(region) for name,region in [('hip',hip),('south',south),
            ('northWest',tower_top),('skyOpening',hole),('openCourt',court),('upperDeck',terrace)]},
        r1MaxBodyPointDisplacementM=deviation,
        projectedR1Fascia=dict(zM=[old[:,2].min(),old[:,2].max()],boundsUV=former.bounds,
            planarSeparationFromSouthRoofM=south.distance(former)),
        spiralToSkyAperturePlanGapM=hole.distance(spiral), roofToSkyAperturePlanGapM=cover.distance(hole),
        courtToMetalRoofPlanGapM=court.distance(roofs),
        limits=['겹침은 수평 투영 교집합이다. 기존 본체가 11m까지 꽉 차 있어 그 안으로 들어오는 낮은 지붕과 데크가 가려진다.',
                'v26의 기존 지붕과 설비는 새 지붕보다 높아서 가림 원인이 된다. 설비의 투영 면적은 부품별로 중복될 수 있다.',
                'r1의 녹색 앞차양은 남측 절곡 지붕과 위치가 다르다. 기존 입면의 해당 차양과 계단을 그대로 병합하지 않는다.',
                '도형을 잘라내거나 이동하거나 공식 면적비로 조정하지 않았다. 남면 처마의 건물 외곽선 돌출과 사진·도면 차이는 추가 확인 대상이다.'])


def glb(model,anchor,basis):
    # Keep vertex floats close to the building centroid, then restore the
    # shared GLB district origin in each node. Y up, north = -Z.
    pivot=[CENTRE[0]-ORIGIN[0],GROUND-DATUM,ORIGIN[1]-CENTRE[1]]
    data=bytearray()
    doc=dict(asset=dict(version='2.0', generator='Jangyounjae roof and court study'),
        scene=0,scenes=[dict(nodes=[])],nodes=[],meshes=[],materials=[],accessors=[],
        bufferViews=[],buffers=[],extras=dict(buildingId=KEY,crs='EPSG:5186',metres=True,
            datumM=DATUM,origin=ORIGIN.tolist(),estimated=True,approved=False,applied=False))
    for mat,(r,g,b,m,t) in COLOUR.items():
        info=dict(name=mat,pbrMetallicRoughness=dict(baseColorFactor=[r,g,b,.58 if mat=='Glass' else 1.],
                  metallicFactor=m,roughnessFactor=t))
        if mat=='Glass':
            info.update(alphaMode='BLEND',doubleSided=True)
        doc['materials'].append(info)
    def emit(values):
        values=values.reshape(-1,3).astype('<f4')
        slot=len(doc['accessors'])
        doc['accessors'].append(dict(bufferView=slot,componentType=5126,type='VEC3',count=len(values),
            min=values.min(axis=0).tolist(),max=values.max(axis=0).tolist()))
        doc['bufferViews'].append(dict(buffer=0,byteOffset=len(data),byteLength=values.nbytes,target=34962))
        data.extend(values.tobytes())
        return slot
    for name,group in model.data.items():
        k=len(doc['nodes'])
        doc['scenes'][0]['nodes'].append(k)
        full=KEY+'_Study_'+name
        doc['nodes'].append(dict(name=full,translation=pivot,mesh=k,
            extras=dict(buildingId=KEY,layer='Study',part=name,estimated=True,approved=False)))
        mesh=dict(name=full,primitives=[])
        for mat,items in group.items():
            src=np.array(items)
            xy=src[:,:,:2] @ basis + (anchor-(CENTRE-ORIGIN))
            pos=np.stack((xy[:,:,0],src[:,:,2],-xy[:,:,1]),axis=-1).astype('<f4').astype(float)
            normals=np.cross(pos[:,1]-pos[:,0],pos[:,2]-pos[:,0])
            size=np.linalg.norm(normals,axis=1)
            require(size.min()>1.e-9,'Degenerate float32 geometry '+name)
            normals/=size[:,None]
            mesh['primitives'].append(dict(mode=4,material=list(COLOUR).index(mat),attributes=dict(
                POSITION=emit(pos),NORMAL=emit(np.repeat(normals,3,axis=0)))))
        doc['meshes'].append(mesh)
    doc['buffers'].append(dict(byteLength=len(data)))
    raw=json.dumps(doc,separators=(',',':'),allow_nan=False).encode()
    raw+=b' '*(-len(raw)%4)
    return struct.pack('<4sIII4s',b'glTF',2,len(raw)+len(data)+28,len(raw),b'JSON')+raw+struct.pack('<I4s',len(data),b'BIN\0')+bytes(data)


def verify(data,model,anchor,basis):
    magic,version,total,size,kind=struct.unpack_from('<4sIII4s',data)
    require((magic,version,total,kind)==(b'glTF',2,len(data),b'JSON'),'Wrong GLB header')
    doc=json.loads(data[20:20+size])
    start=28+size
    require(data[start-4:start]==b'BIN\0' and len(data)-start==doc['buffers'][0]['byteLength'],'Buffer')
    def read(idx):
        item=doc['accessors'][idx]
        v=doc['bufferViews'][item['bufferView']]
        return np.frombuffer(data,dtype='<f4',offset=start+v['byteOffset'],
                             count=item['count']*3).reshape(-1,3,3).astype(float)
    err=0.
    minimum=1.
    top=0.
    counts=Counter()
    for n in doc['nodes']:
        require(n['extras']['buildingId']==KEY, 'ID changed')
        part=n['extras']['part']
        for p in doc['meshes'][n['mesh']]['primitives']:
            mat=doc['materials'][p['material']]['name']
            coords=read(p['attributes']['POSITION']) + n['translation']
            norm=read(p['attributes']['NORMAL'])
            cross=np.cross(coords[:,1]-coords[:,0],coords[:,2]-coords[:,0])
            length=np.linalg.norm(cross,axis=1)
            minimum=min(minimum,length.min()/2)
            require(np.max(abs(cross[:,None,:]/length[:,None,None]-norm))<1.e-6,'Incorrect normal')
            local=(coords[:,:,[0,2,1]]*[1,-1,1]-[*anchor,GROUND-DATUM])
            local[:,:,:2]=local[:,:,:2] @ basis.T
            counts[part]+=len(local)
            err=max(err,abs(local-np.asarray(model.data[part][mat])).max())
            top=max(top,local[:,:,2].max())
    require(minimum>1.e-9 and abs(top-H)<1.e-6 and err<2.e-6,'GLB round trip')
    require(counts==Counter({k:sum(map(len,g.values())) for k,g in model.data.items()}),'Missing faces')
    return dict(triangles=sum(counts.values()), trianglesByPart=counts, solids=sum(model.solid_count.values()),
                nodes=len(doc['nodes']), topM=top, roundTripMaxAxisErrorM=err,minTriangleM2=minimum,
                check='구성 입체마다 반대 방향 모서리 짝과 양의 체적을 확인했다. GLB를 다시 읽어 방향·법선·원점·단위·부품별 표면을 대조했다. 부품끼리 접합부 간섭은 남을 수 있다.')


def build():
    report,anchor,basis,f,area,ux,vy=inputs()
    model=Model()
    north=hip(model,f,report)
    south=fold(model,ux,vy,report)
    opening=skylight(model,ux,vy,report)
    wall,spiral=tower(model,f,report)
    terrace,court,_=deck(model,f,ux,vy,opening,report)
    report['confidence']={
        'documented':'건물관리번호, 위치·도형, 대장 지상 층수·11m, 브리크 자료의 준공 연도와 사진의 34 표기',
        'observed':'북측 모임지붕과 서측 단차, 남측 절곡과 둥근 모서리, 별도 천창과 열린 마당, 계단과 흰 난간',
        'fitted':'동서·남북 축의 입면 대응점, 최고점 외 높이, 세부 부재 치수와 각도 및 지반 표고',
        'approximate':'창 높이·회전 계단 수와 방향·난간 간격·모서리 반경·재료·색·타일과 이음매 간격·화단·벤치',
        'unknown':'화분 속 식재와 정확한 구조·설비·지지점, 상층 전체 외벽과 실내, 후면 실측, 실제 출입·동선'}
    photo_check(report,f)
    footprint_analysis(report,model,anchor,basis,area,north,south,wall,spiral,opening,court,terrace)
    parcel_check(report,model,anchor,basis,area)
    data=glb(model,anchor,basis)
    report['tests']=verify(data,model,anchor,basis)
    report['glbSHA256']=sha256(data).hexdigest()
    return report,data


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    action=parser.add_mutually_exclusive_group()
    action.add_argument('--write',action='store_true')
    action.add_argument('--check',action='store_true')
    parser.add_argument('--photos',type=Path,help='Check pre-existing external NN.jpg references, never written.')
    args=parser.parse_args()
    report,data=build()
    if args.photos:
        for number,item in report['evidence']['photos'].items():
            path=args.photos/(number+'.jpg')
            require(digest(path)==item['sha256'] and path.stat().st_size==item['bytes'],'Source image mismatch '+number)
    outputs={'B_11460-roof-court.glb':data,'inspection.json':(
             json.dumps(report,ensure_ascii=False,allow_nan=False,indent=2)+'\n').encode()}
    if args.write:
        require(not any((HOME/n).exists() for n in outputs),'Preserve the earlier study')
        for name,raw in outputs.items():
            with (HOME/name).open('xb') as stream:
                stream.write(raw)
    if args.check:
        for name,raw in outputs.items():
            require((HOME/name).read_bytes()==raw,name+' differs from the study')
    print('B_11460',report['tests'],report['glbSHA256'])


if __name__=='__main__':
    main()
