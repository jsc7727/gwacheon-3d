"""Audit the isolated P2–P12 map study without running its modeller.

python -B test_galhyeon_line.py --glb /path/to/line.glb --report /tmp/check.json

Read baked, glTF Y-up triangles. Measurements below describe only the
visual model and its relation to the existing map. They cannot verify a
surveyed elevation, a road clearance, public access or structural adequacy.
"""
import argparse
from collections import Counter, defaultdict
import json
import math
import mmap
from pathlib import Path
import re

import numpy as np
import shapely as sh
from shapely.affinity import translate

from road_audit import records
from test_galhyeon_section import read_glb
from test_galhyeon_span import ORIGIN, ROOT, Site, close, digest, enu_matrix, grid_height, load, require, rounded
from walk import polygon

PIERS = [f'P{i}' for i in range(2,13)]
SEGMENTS = [a+'-'+b for a,b in zip(PIERS,PIERS[1:])]
CATEGORIES = {'Pier','Deck','Girders'}
SIDES = (('Left','Anyang'), ('Right','Seongnam'))
# Numerical tolerances for comparing a pair of faces on the same model.
# These do not specify construction tolerances.
EPS = .002
CONTACT = .01


def rr(n):
    return round(float(n),5)


def extent(values):
    return [rr(np.min(values)),rr(np.max(values))]


def component_needed(category,part,finish):
    """Retain the actual contact triangles only. All primitives are checked."""
    if category=='Pier':
        return (part.endswith('_Column') and finish in ('Cast','Pour') or
                part.endswith('_Cap') and finish=='Cap' or
                '_Bearing' in part and finish in ('Seat','Steel'))
    if category=='Deck':
        return part.endswith(('_Deck','_Pavement','_Expansion','_Coping'))
    return (re.fullmatch(r'GH_(?:Light|Box)_(?:Anyang|Seongnam)\d+',part) is not None
            and finish in ('Base','Flange','Lip','Mist'))


def parse_scene(raw):
    doc, data = read_glb(raw)
    parts = defaultdict(list)
    counts, by_segment, finishes = Counter(), defaultdict(Counter), Counter()
    groups = Counter()
    low, high = np.full(3,np.inf),np.full(3,-np.inf)
    min_area = math.inf
    for node in doc['nodes']:
        props = node.get('extras',{})
        category, segment, part = (props.get(f) for f in ('category','segment','part'))
        name = node.get('name','unnamed')
        require(props.get('estimate') is True and props.get('spanId')=='P2-P12'
                and not props.get('buildingId'), 'Not an isolated estimate: '+name)
        require(category in CATEGORIES and isinstance(part,str) and part, 'Bad member: '+name)
        require(segment in (PIERS if category=='Pier' else SEGMENTS), 'Bad station: '+name)
        require(not node.get('children') and 'skin' not in node, 'Unexpected hierarchy: '+name)
        # Positions can be baked into the mesh or relative to a local pivot.
        matrix = enu_matrix(node)
        if category=='Pier':
            require(part.startswith(segment+'_'), 'Wrong pier ownership: '+part)
        for primitive in doc['meshes'][node['mesh']]['primitives']:
            require(primitive.get('mode',4)==4 and not primitive.get('targets'), 'Not triangles: '+name)
            attrs = primitive['attributes']
            require('POSITION' in attrs and 'NORMAL' in attrs and 'indices' in primitive, 'Incomplete: '+name)
            xyz = data(attrs['POSITION'],True) @ matrix[:3,:3].T + matrix[:3,3]
            normals = data(attrs['NORMAL'],True) @ matrix[:3,:3].T
            ix = data(primitive['indices'],False)
            require(len(ix)>0 and ix.max()<len(xyz) and normals.shape==xyz.shape, 'Bad indexing: '+name)
            close(np.linalg.norm(normals,axis=1),1.,'Non-unit normals: '+name,.002)
            mat = doc['materials'][primitive['material']]['name']
            finish = props.get('finish',mat.rsplit('_',1)[-1])
            require(isinstance(finish,str) and bool(finish),'Missing material: '+name)
            group = (segment,category,part,finish)
            groups[group] += len(ix)
            faces = xyz[ix]
            normal = np.cross(faces[:,1]-faces[:,0],faces[:,2]-faces[:,0])
            area = np.linalg.norm(normal,axis=1)*.5
            require(np.min(area)>1.e-10,'Degenerate triangle: '+name)
            require(np.all(np.einsum('ij,ij->i',normal,normals[ix].mean(axis=1))>0),
                    'Normal/winding mismatch: '+name)
            min_area = min(min_area,float(area.min()))
            low, high = np.minimum(low,xyz.min(axis=0)),np.maximum(high,xyz.max(axis=0))
            counts[category] += len(ix)
            by_segment[segment][category] += len(ix)
            finishes[finish] += len(ix)
            if component_needed(category,part,finish):
                parts[group].append(faces)
    require(counts.keys()==CATEGORIES,'Missing layer')
    for segment in PIERS+SEGMENTS:
        require(by_segment[segment].keys()==({'Pier'} if segment in PIERS else {'Deck','Girders'}),
                'Missing parts: '+segment)
    require(np.all(low[:2]>[-850,-800]) and np.all(high[:2]<[850,750]),
            'Vertices outside local EPSG:5186 map window')
    return ({k:np.concatenate(v) for k,v in parts.items()},groups,
            dict(nodes=len(doc['nodes']),triangles=sum(counts.values()),byLayer=dict(counts),
                 memberMaterialPairs=len(groups),bySegment=dict(by_segment),
                 byFinish=dict(finishes),minTriangleM2=min_area,
                 boundsENU=rounded([low,high])))


def read_line(path):
    # Accessors are memory views. If parsing fails the exception traceback
    # retains them until it is released. Closing the map in that traceback
    # would mask the actual validation error with a BufferError.
    with path.open('rb') as f:
        raw = mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
    result = parse_scene(raw)
    raw.close()
    return result


class Ground:
    """Original map triangles at the crossing, without the flat expressway."""
    heights = Site.heights

    def __init__(self,bounds):
        self.terrain = load(ROOT/'generated/terrain.json')
        garden = load(ROOT/'generated/gardens.json')
        self.walk = load(ROOT.parent/'assets/walk.json')
        self.grid = np.fromfile(ROOT.parent/'assets/walk-grid.bin',dtype='u1')
        require(self.walk['datumM']==self.terrain['meta']['datumM']==55, 'Ground reference')
        lower,upper = np.asarray(bounds)[:,:2]
        triangles = []
        masks = defaultdict(list)
        def surface(name,mesh):
            if not mesh[1] or name.startswith('Highway_'):
                return
            t = np.asarray(mesh[0],dtype=np.float32)[mesh[1]].astype(float)
            path = name in ('Garden_Walk','Garden_Plaza','River_Sand','GardenSurface_Walk',
                            'GardenSurface_Paving','GardenSurface_Plaza')
            if path:
                polygons = sh.polygons(t[:,:,:2])
                masks[name].append(sh.union_all(polygons[sh.area(polygons)>1.e-9]))
            near = ((t[:,:,:2].min(axis=1)<=upper+15)&
                    (t[:,:,:2].max(axis=1)>=lower-15)).all(axis=1)
            if not near.any():
                return
            t = t[near]
            polys = sh.polygons(t[:,:,:2])
            keep = sh.area(polys)>1.e-9
            triangles.append(t[keep])
        for name,mesh in self.terrain['layers'].items():
            surface(name,mesh)
        for name,mesh in garden['layers'].items():
            surface('GardenSurface_'+name,garden['gardenSurface'] if name=='Aqua' else mesh)
        self.tri = np.concatenate(triangles)
        self.index = sh.STRtree(sh.polygons(self.tri[:,:,:2]))
        self.terrain['grid'] = np.array(self.terrain['grid'])
        del self.terrain['layers']
        meshes = {r['name']:r for r in load(ROOT/'generated/meshes.json')}
        self.buildings = {k:polygon(v) for k,v in meshes.items() if k.startswith('B_')}
        require(len(self.buildings)==435,'Incomplete building map')
        self.building_index = sh.STRtree(list(self.buildings.values()))
        street = load(ROOT/'generated/street.json')
        overlays = {m['name']:m for m in street['overlays']}
        self.masks = {key:sh.union_all(items) for key,items in masks.items()}
        self.masks['mapRoad'] = sh.union_all([polygon(meshes[n]) for n in ('Roads','RoadWidths')])
        self.masks['Road_Paving'] = polygon(overlays['Road_Paving'])
        self.masks['carriageway'] = self.masks['mapRoad'].difference(self.masks['Road_Paving'])
        self.masks['crossings'] = sh.union_all([polygon(overlays[n]) for n in
                                                ('Road_Cross','Width_Cross','Road_Yellow')])
        self.masks['walkPaths'] = sh.union_all([v for k,v in self.masks.items() if
                                                 k.startswith(('Garden_','GardenSurface_','River_'))])
        self.masks['pedestrianLanes'] = sh.union_all(
            [sh.LineString(np.reshape(segment,(-1,2))).buffer(.355) for segment in self.walk['lanes']])
        for name in ('RDL_RDAR_AS','RDL_SWAR_AS','RDL_MDST_AS'):
            self.masks[name] = translate(sh.union_all([g for _,g in records(15129912,name)]), *-ORIGIN)
        self.signals = street['traffic']['sites']
        self.signal_xy = np.array([[s['x'],s['y']] for s in self.signals])
        require(len(self.signals)>0,'Missing signal fixtures')
        self.stops = load(ROOT.parent/'assets/stops.json')
        require(self.stops.keys()==self.walk['starts'].keys()==self.buildings.keys(),'Walk ID mismatch')
        self.targets = sh.points([p[:2] for table in (self.walk['starts'],self.stops) for p in table.values()])

    def grid_hits(self,shape):
        x0,y0,x1,y1 = self.walk['bounds']
        grid = self.grid.reshape(y1-y0,x1-x0)
        a,b,c,d = shape.bounds
        x,y = np.meshgrid(np.arange(math.floor(a),math.ceil(c)),np.arange(math.floor(b),math.ceil(d)))
        hit = sh.intersects(shape,sh.box(x,y,x+1,y+1))
        return int(np.count_nonzero(grid[y[hit]-y0,x[hit]-x0]))

    def collisions(self,shape):
        result = {}
        for name,m in self.masks.items():
            if m.is_empty:
                continue
            result[name] = dict(gapM=rr(m.distance(shape)),overlapM2=rr(m.intersection(shape).area))
        nearest = self.building_index.nearest(shape)
        other = self.building_index.query(shape,predicate='intersects')
        ids = list(self.buildings)
        result['buildings'] = dict(nearest=ids[nearest],gapM=rr(shape.distance(self.buildings[ids[nearest]])),
                                   overlapIds=sorted(ids[i] for i in other))
        gaps = sh.distance(shape,sh.points(self.signal_xy))-.28
        i = int(gaps.argmin())
        result['signals'] = dict(nearest=self.signals[i]['junction'],localXY=rounded(self.signal_xy[i]),
                                 estimatedPosition=self.signals[i]['estimatedPosition'],
                                 gapM=rr(gaps[i]),overlapCount=int((gaps<=0).sum()))
        result['nearestStartOrStopM'] = rr(sh.distance(shape,self.targets).min())
        result['openGridCells'] = self.grid_hits(shape)
        return result


def metadata(path, checksum):
    meta = load(path.with_name('metadata.json'))
    require(meta['estimate'] is True and meta['approved'] is False,
            'Expected an unapproved estimate')
    require(meta['outputs'][path.name]==checksum, 'GLB checksum disagrees with metadata')
    fit = meta['fit']
    close(fit['origin'],ORIGIN,'EPSG:5186 origin')
    require(fit.get('datumM',55)==55 and fit.get('crs','EPSG:5186')=='EPSG:5186',
            'Expected local metres in EPSG:5186')
    require([p['label'] for p in fit['piers']]==PIERS, 'Expected P2 through P12 in order')
    result = {}
    for item in fit['piers']:
        label = item['label']
        p = {k:np.asarray(item[k],dtype=float) for k in ('centre','along','across','groundZs')}
        require(all(v.shape==(2,) and np.isfinite(v).all() for v in p.values()), label+' coordinates')
        if 'footingZs' in item:
            p['footingZs']=np.asarray(item['footingZs'],dtype=float)
            require(p['footingZs'].shape==(2,) and np.isfinite(p['footingZs']).all(),label+' foot elevation')
        p['z'] = float(item['crownZ'])
        require(math.isfinite(p['z']),label+' deck elevation')
        u = p['along']
        close(np.linalg.norm(u),1.,label+' unit axis')
        p['right'] = u[::-1]*[1,-1]
        close(p['across']@p['right'],1.,label+' transverse scale',.001)
        require(u[0]>0 and u[1]<0,label+' reversed axis')
        result[label] = p
    return meta,result


def member(parts,segment,category,part,finish=None):
    if finish:
        key = (segment,category,part,finish)
        require(key in parts,'Missing '+str(key))
        return parts[key]
    key = (segment,category,part)
    rows = [v for label,v in parts.items() if label[:3]==key]
    require(rows,'Missing '+str(key))
    return np.concatenate(rows)


def samples(t, xy, high):
    """Vertical intersections at the requested XY, evaluated on actual faces.

    Work in doubles after converting the float32 vertices. Vertical faces
    have no footprint and do not define a top or bottom contact surface.
    """
    delta = t[:,1:]-t[:,:1]
    n = np.cross(delta[:,0],delta[:,1])
    select = np.abs(n[:,2])>1.e-10
    t,d = t[select],delta[select]
    result = np.full(len(xy),np.nan)
    if not len(t):
        return result
    inv = np.linalg.inv(d[:,:,:2].transpose(0,2,1))
    for start in range(0,len(xy),128):
        pts = xy[start:start+128]
        weights = np.einsum('ijk,lik->lij',inv,pts[:,None,:]-t[None,:,0,:2])
        hit = (weights.min(axis=2)>=-1.e-6)&(weights.sum(axis=2)<=1+1.e-6)
        z = t[:,0,2]+np.einsum('nij,ij->ni',weights,d[:,:,2])
        z[~hit] = -np.inf if high else np.inf
        value = z.max(axis=1) if high else z.min(axis=1)
        value[~np.isfinite(value)] = np.nan
        result[start:start+len(pts)] = value
    return result


def interface(lower,upper,xy):
    gap = samples(upper,xy,False)-samples(lower,xy,True)
    ok = np.isfinite(gap)
    overlap = int(ok.sum())
    return dict(sampleCount=len(xy),matched=overlap,
                signedGapRangeM=extent(gap[ok]) if overlap else None,
                worstAbsGapM=rr(abs(gap[ok]).max()) if overlap else None)


def check_contact(note, hits, holds):
    if hits['matched']!=hits['sampleCount']:
        holds.append(note+': 접촉면 투영 누락')
    if hits['worstAbsGapM'] is not None and hits['worstAbsGapM']>CONTACT:
        holds.append(note+': 접합 단차')


def probe_face(t, upper):
    """Probe inside the extreme horizontal plate, including its corners."""
    n = np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    flat = t[n[:,2]*(1 if upper else -1)>.05]
    require(len(flat)>=2,'Missing bearing plate faces')
    order = np.argsort(flat[:,:,2].mean(axis=1))
    q = flat[order[-2:] if upper else order[:2],:,:2].reshape(-1,2)
    centre = q.mean(axis=0)
    return np.vstack((centre,centre+.97*(np.unique(q,axis=0)-centre)))


def pier_study(label,p,parts,site):
    report = []
    for index,(name,_) in enumerate(SIDES):
        prefix = label+'_'+name
        def get(kind,mat):
            return member(parts,label,'Pier',prefix+'_'+kind,mat)
        shaft,collar,cap = get('Column','Cast'),get('Column','Pour'),get('Cap','Cap')
        v = shaft.reshape(-1,3)
        lo,hi = extent(v[:,2])
        # Rigid columns should not inherit the crossing's oblique shear.
        ring = v[abs(v[:,2]-lo)<EPS,:2]
        require(len(ring)>=32,prefix+' missing circular base')
        center = (ring.min(axis=0)+ring.max(axis=0))/2
        target = p['centre']+p['across']*((-1 if index==0 else 1)*7.85)
        close(center,target,prefix+' mapped centre',.005)
        radii = np.linalg.norm(ring-center,axis=1)
        close(radii,1.01,prefix+' shaft radius',.002)
        top = v[abs(v[:,2]-hi)<EPS,:2]
        require(len(top)>=32,prefix+' missing top')
        close((top.max(axis=0)+top.min(axis=0))/2,center,prefix+' tilted column',.002)
        foot = collar.reshape(-1,3)
        ring_xy = foot[abs(foot[:,2]-lo)<EPS,:2]
        require(len(ring_xy)>=32,prefix+' base collar')
        shape = sh.convex_hull(sh.multipoints(ring_xy))
        require(shape.area>3 and len(shape.exterior.coords)>=33,prefix+' base outline')
        rim = sh.get_coordinates(shape)[:-1]
        xy = np.vstack([center,center+(rim-center)*.5,rim])
        visible = site.heights(xy)
        grid = float(grid_height(site.terrain,center[None,:])[0])
        base = float(p['groundZs'][index])
        masks = site.collisions(shape)
        held = []
        for n in ('carriageway','Road_Paving','crossings','walkPaths','pedestrianLanes',
                  'RDL_RDAR_AS','RDL_SWAR_AS','RDL_MDST_AS'):
            if masks.get(n,{}).get('overlapM2',0)>.00001:
                held.append(n+': 기단 평면 중첩')
        if masks['buildings']['overlapIds']:
            held.append('건물 외곽선과 중첩')
        if masks['signals']['overlapCount']:
            held.append('신호기 기단과 중첩')
        if masks['openGridCells']:
            held.append('기존 보행 가능 셀과 중첩')
        if masks['nearestStartOrStopM']<.355:
            held.append('보행 시작·도착점에 근접')
        if lo>visible.min()+EPS:
            held.append('기단 하단이 지표 표본보다 높음')
        if abs(base-grid)>.01:
            held.append('입력 표고와 지형 격자 차이')
        # Newer trials follow the lowest triangle cut by the entire foot
        # disc. River strips replace Ground and can be below the 10 m grid.
        # Check the exported foot against the source surface AND the input.
        ref_base=base
        if 'footingZs' in p:
            close(lo,p['footingZs'][index],prefix+' foot height mismatch',.001)
            ref_base=min(base,float(visible.min()))
        if abs(ref_base-lo-.25)>(.012 if 'footingZs' in p else .003):
            held.append('예상 매입 깊이와 다름')
        if hi<=visible.max():
            held.append('기둥 상단 지표 간섭')
        joint = interface(shaft,cap,np.vstack([center,center+(np.unique(ring,axis=0)-center)*.96]))
        check_contact('기둥·가로보',joint,held)
        # Project normal to the longitudinal axis, not along the skew cap.
        extent_x = (cap[:,:,:2]-p['centre']) @ p['right']
        cap_width = float(np.ptp(extent_x))
        if abs(cap_width-15.214)>.10:
            held.append('가로보 한쪽 폭과 추정 단면 차이')
        crown_drop = p['z']-cap[:,:,2].max()
        if abs(crown_drop-2.88)>.10:
            held.append('가로보 상단과 상판 기준면 높이 차이')
        report.append(dict(part=prefix+'_Column',localXY=rounded(center),xy5186=rounded(ORIGIN+center),
                           inputOffsetM=rr(np.linalg.norm(center-target)),shaftRadiiM=extent(radii),
                           baseAreaM2=rr(shape.area),shaftZ=[lo,hi],capZ=extent(cap[:,:,2]),
                           capWidthNormalM=rr(cap_width),capToCrownM=rr(crown_drop),
                           exposedShaftM=extent(hi-visible),
                           groundGridZ=rr(grid),inputGroundZ=rr(base),visibleGroundZ=extent(visible),
                           embedRangeM=extent(visible-lo),floatingM=rr(max(0.,lo-visible.min())),
                           capContact=joint,groundComparison=masks,holdReasons=held))
    return report


def deck_edge(tris,station,side):
    """End section of the r2 slab at the centre, crown break and outer edge."""
    points = tris.reshape(-1,3)
    widths = (0.,.95,15.85)
    chosen = []
    for x in widths:
        signed = side*x
        xy = station['centre']+station['across']*signed
        i = np.linalg.norm(points[:,:2]-xy,axis=1)
        selected = points[i<=i.min()+.0003]
        require(len(selected)>0, 'Missing section')
        z = station['z']-.02*max(0,x-.95)-.095
        expected = np.array([[*xy,z],[*xy,z-.54]])
        section = np.stack((selected[selected[:,2].argmax()],selected[selected[:,2].argmin()]))
        chosen.append(section)
        require(abs(section[0,2]-section[1,2]-.54)<.01,'Deck thickness')
        require(np.max(abs(section-expected))<.015,'Deck station or transverse profile changed')
    return np.asarray(chosen)


def projection(t):
    footprints = sh.polygons(t[:,:,:2])
    return sh.union_all(footprints[sh.area(footprints)>1.e-9])


def deck_study(label, stations, parts, site):
    start,end = label.split('-')
    a,b = stations[start],stations[end]
    chord = b['centre']-a['centre']
    length = np.linalg.norm(chord)
    require(length>1 and min(chord@a['along'],chord@b['along'])>0,label+' station order')
    held = []
    if length>65.01:
        held.append('교량현황조서 최대 경간 65m 초과 추정')
    faces, edges, road_faces = {}, [], []
    for sign,(_,direction) in zip((-1,1),SIDES):
        slab = member(parts,label,'Deck',direction+'_Deck','Slab')
        faces[direction] = slab
        xy = [deck_edge(slab,station,sign) for station in (a,b)]
        edges.append(xy)
        outline = sh.Polygon([xy[0][0,0,:2],xy[0][-1,0,:2],
                              xy[1][-1,0,:2],xy[1][0,0,:2]])
        require(outline.is_valid and outline.area>0,label+' deck plan')
        pavement = member(parts,label,'Deck',direction+'_Pavement','Asphalt')
        pieces = [pavement]
        for key,t in parts.items():
            if key[:3]==(label,'Deck',direction+'_Expansion') and key[3] in ('Joint','Concrete'):
                pieces.append(t)
        slab_diff = outline.symmetric_difference(projection(slab)).area
        cover = projection(np.concatenate(pieces))
        missing = outline.difference(cover).area
        overflow = cover.difference(outline).area
        # Sample the running surface at each span limit, just inside the
        # vertical end faces, avoiding the centre divider and edge copings.
        edge_z = []
        for here,other in ((a,b),(b,a)):
            x = sign*np.array([.58,1.3,3.30,6.90,10.50,14.8,15.46])
            s = here['centre']+x[:,None]*here['across']
            t = other['centre']+x[:,None]*other['across']
            z = samples(np.concatenate(pieces),s+(t-s)*(.005/length),True)
            edge_z.append(z)
            target = here['z']-.02*np.maximum(0,abs(x)-.95)
            if not np.isfinite(z).all() or abs(z-target).max()>.025:
                held.append(direction+': 단부 포장 표면 재확인')
        if max(slab_diff,missing,overflow)>.05:
            held.append(direction+': 상판·포장 평면 단절')
        road_faces.append(dict(side=direction,slabDifferenceM2=rr(slab_diff),
                               unpavedM2=rr(missing),pavementBeyondSlabM2=rr(overflow),
                               endSurfaceZ=[[rr(x) if np.isfinite(x) else None for x in v] for v in edge_z]))
    edges = np.asarray(edges)
    # [side, station, crown / break / edge, top / underside, ENU]
    widths = []
    for i,station in enumerate((a,b)):
        row = edges[:,i]
        close(row[0,0],row[1,0],label+' central slab discontinuity',EPS)
        width = float((row[1,-1,0,:2]-row[0,-1,0,:2])@station['right'])
        close(width,31.70,label+' modeled slab width',.01)
        widths.append(rr(width))
    outlines = sh.union_all([projection(t) for t in faces.values()])
    blocked = site.building_index.query(outlines,predicate='intersects')
    if len(blocked):
        held.append('건물과 상판이 평면상 겹침')
    return (dict(segment=label,chordM=rr(length),slabWidthsM=widths,
                 crownZ=[a['z'],b['z']],surface=road_faces,
                 buildingPlanHits=sorted(list(site.buildings)[i] for i in blocked),
                 holdReasons=held), edges, faces)


def girders(label, stations, parts, site, slabs):
    start,end = label.split('-')
    a,b = stations[start],stations[end]
    length = np.linalg.norm(b['centre']-a['centre'])
    steel = 5<=int(start[1:])<8
    axes = (2.65,7.85,13.05) if steel else (1.37,3.53,5.69,7.85,10.01,12.17,14.33)
    family = 'GH_Box_' if steel else 'GH_Light_'
    rows = []
    for sign,(name,direction) in zip((-1,1),SIDES):
        for i,axis in enumerate(axes,1):
            line = family+direction+str(i)
            lower = member(parts,label,'Girders',line,'Flange' if steel else 'Base')
            upper = member(parts,label,'Girders',line,'Mist' if steel else 'Lip')
            held = []
            seats = []
            for mark,row in ((start,'Next'),(end,'Prev')):
                prefix = mark+'_'+name
                bearing = prefix+'_Bearing'+row+str(i)
                pad = member(parts,mark,'Pier',bearing,'Steel')
                seat = member(parts,mark,'Pier',bearing,'Seat')
                cap = member(parts,mark,'Pier',prefix+'_Cap','Cap')
                at_bottom = interface(cap,seat,probe_face(seat,False))
                at_top = interface(pad,lower,probe_face(pad,True))
                check_contact(bearing+' 가로보·받침',at_bottom,held)
                check_contact(bearing+' 받침·거더',at_top,held)
                seats.append(dict(part=bearing,capToSeat=at_bottom,plateToGirder=at_top))
            p = a['centre']+sign*axis*a['across']
            q = b['centre']+sign*axis*b['across']
            # Test horizontal coverage under both ends as well as the shaft
            # of the girder. Ignore the movement gap at the pier axis.
            t = np.linspace(.14/length,1-.14/length,math.ceil(length/.5)+1)
            xy = p+t[:,None]*(q-p)
            contact = interface(upper,slabs[direction],xy)
            check_contact(line+' 거더·상판',contact,held)
            soffit = samples(lower,xy,False)
            finite = np.isfinite(soffit)
            require(finite.any(),label+' missing lower flange '+line)
            if not finite.all():
                held.append(line+': 저판 연속성 확인')
            terrain = site.heights(xy)
            clear = soffit-terrain
            if np.min(clear[finite])<=0:
                held.append(line+': 기존 지표보다 낮은 저판')
            under = {}
            for mask in ('mapRoad','Road_Paving','walkPaths','River_Sand'):
                if mask not in site.masks:
                    continue
                select = finite & sh.contains_xy(site.masks[mask],*xy.T)
                if select.any():
                    under[mask] = dict(samples=int(select.sum()),estimatedGapM=extent(clear[select]))
            rows.append(dict(part=line,axisXM=sign*axis,bearings=seats,topContact=contact,
                             undersideSamples=int(finite.sum()),surfaceGapM=extent(clear[finite]),
                             above=under,holdReasons=held))
    return rows


def connection(label,left,right):
    prev,edges0 = left
    following,edges1 = right
    delta = edges1[:,0]-edges0[:,1]
    xy = np.linalg.norm(delta[:,:,:,:2],axis=3)
    vert = abs(delta[:,:,:,2])
    surface = []
    for p,q in zip(prev['surface'],following['surface']):
        surface.extend(abs(a-b) for a,b in zip(p['endSurfaceZ'][1],q['endSurfaceZ'][0])
                       if a is not None and b is not None)
    held = []
    if xy.max()>EPS or vert.max()>EPS:
        held.append('상판 경계와 단차')
    if len(surface)!=14 or max(surface,default=0)>.01:
        held.append('연속 포장면 단절')
    return dict(pier=label,slabXYGapM=rr(xy.max()),slabZGapM=rr(vert.max()),
                asphaltSamplePairs=len(surface),maxAsphaltStepM=rr(max(surface)) if surface else None,
                holdReasons=held)


def verify(path):
    checksum = digest(path)
    meta,stations = metadata(path,checksum)
    parts,groups,geometry = read_line(path)
    for field,key in (('partCount','nodes'),('triangles','triangles')):
        if field in meta and isinstance(meta[field],int):
            require(meta[field]==geometry[key],'Export count mismatch: '+field)
    site = Ground(geometry['boundsENU'])
    columns = [row for key in PIERS for row in pier_study(key,stations[key],parts,site)]
    spans,joints = [],[]
    previous = None
    for label in SEGMENTS:
        report,edges,slabs = deck_study(label,stations,parts,site)
        if previous is not None:
            joints.append(connection(label.split('-')[0],previous,(report,edges)))
        previous = report,edges
        report['girders'] = girders(label,stations,parts,site,slabs)
        girder_names = {k[2] for k in groups if k[0]==label and k[1]=='Girders'
                        and re.fullmatch(r'GH_(?:Light|Box)_(?:Anyang|Seongnam)\d+',k[2])}
        require(girder_names=={v['part'] for v in report['girders']},label+' girder inventory')
        spans.append(report)
    beams = [beam for span in spans for beam in span['girders']]
    contacts = [r for b in beams for r in b['bearings']]
    def maximum(rows,key):
        return max((r[key] for r in rows if r[key] is not None),default=None)
    materials = ('generated/meshes.json','generated/terrain.json','generated/gardens.json',
                 'generated/street.json','source/15129912.zip')
    input_hashes = {f:digest(ROOT/f) for f in materials}
    input_hashes.update({'assets/'+f:digest(ROOT.parent/'assets'/f)
                         for f in ('walk-grid.bin','walk.json','stops.json')})
    summary = dict(pierPairs=len(PIERS),columns=len(columns),segments=len(spans),
                   longitudinalGirders=len(beams),bearingContacts=len(contacts),
                   maximumModelGapsM={
                       'shaftCap':maximum([p['capContact'] for p in columns],'worstAbsGapM'),
                       'capSeat':maximum([i['capToSeat'] for i in contacts],'worstAbsGapM'),
                       'bearingGirder':maximum([i['plateToGirder'] for i in contacts],'worstAbsGapM'),
                       'girderSlab':maximum([b['topContact'] for b in beams],'worstAbsGapM'),
                       'deckPlan':maximum(joints,'slabXYGapM'),
                       'deckLevel':maximum(joints,'slabZGapM'),
                       'surfaceStep':maximum(joints,'maxAsphaltStepM')},
                   roadHits=[p['part'] for p in columns if p['groundComparison']['carriageway']['overlapM2']>0],
                   pathHits=[p['part'] for p in columns if p['groundComparison']['walkPaths']['overlapM2']>0],
                   floatingBases=[p['part'] for p in columns if p['floatingM']>EPS],
                   totalChordM=rr(sum(r['chordM'] for r in spans)),
                   columnsHeld=[p['part'] for p in columns if p['holdReasons']],
                   segmentsHeld=[s['segment'] for s in spans if s['holdReasons'] or
                                 any(b['holdReasons'] for b in s['girders'])],
                   jointsHeld=[p['pier'] for p in joints if p['holdReasons']],
                   minEstimatedSoffitGapM=min(b['surfaceGapM'][0] for b in beams))
    return dict(glb=path.name,sha256=checksum,metadataSHA256=digest(path.with_name('metadata.json')),
                spanId='P2-P12',estimate=True,approved=False,applied=False,verifiedElevation=False,
                scope='독립 지도 사본의 모델 수치 대조. 높이 측량 성과·구조 검증·통행 허용 판정에 사용하지 않는다.',
                crs='EPSG:5186',origin=ORIGIN.tolist(),datumM=55,geometry=geometry,inputHashes=input_hashes,
                summary=summary,piers=columns,spans=spans,joints=joints,
                limitations=[
                    '하부 지표는 평면 고속도로 덮개를 제외한 현행 지형·조경 삼각망의 최고 표면이다. 실제 교량 아래 지반고와 다를 수 있다.',
                    '간격은 사본에서 읽은 부재와 현재 지표·평면 자료의 차이다. 실측 교고나 도로·보행 안전 여유가 아니다.',
                    '횡단면과 기둥은 추정치이며 원지도 차도·보도·하천·신호기와의 겹침은 원자료 갱신 시점에 따라서도 달라진다.',
                    '기존 보행 격자는 평면 고속도로 덮개를 차단한다. 보행 가능 셀이 없어도 실제 보행로가 없다는 뜻이 아니다.',
                ])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--glb',required=True,type=Path)
    parser.add_argument('--report',required=True,type=Path)
    args = parser.parse_args()
    if args.report.resolve() in (args.glb.resolve(),args.glb.with_name('metadata.json').resolve()):
        parser.error('Choose a report separate from the source data')
    result = verify(args.glb)
    args.report.write_text(json.dumps(result,ensure_ascii=False,allow_nan=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result['summary'],ensure_ascii=False))


if __name__=='__main__':
    main()
