"""Independent plan, grade and terrain checks of isolated A1/A2 approach triangles.

.venv/bin/python -B test_galhyeon_approach.py --geometry /path/model.json --output /path/new.json
No scene, map, route graph or earlier report is written.
"""
import argparse
import json
import mmap
from pathlib import Path

import numpy as np
import shapely as sh
from shapely.affinity import translate

from fixture_review import omitted
from galhyeon_abutment import clean
from galhyeon_grade import crown_z
from planting_audit import read_glb as plant_geometry
from road_audit import records
from test_galhyeon_a2 import _read_node
from test_galhyeon_line import samples
from test_galhyeon_section import read_glb
from test_galhyeon_span import ROOT, ORIGIN, Site, close, digest, load, require

BASE = ROOT.parents[1]/'apps/blender/review-queue/infrastructure/galhyeon-whole/r1'
GLB = BASE/'Galhyeon-A1-A2.glb'
CITY = BASE/'city/Galhyeon-city.blend'
PLAN = ROOT/'galhyeon-approach-review.json'
SRC = ROOT/'generated'
SIDES = {'Left':(-1,'Anyang'), 'Right':(1,'Seongnam')}
ENDS = {'A1':'A1-P1', 'A2':'P12-A2'}
JOINT = .00025
DEPTH = .635


def extract(raw):
    doc,data = read_glb(raw)
    out = {}
    for node in doc['nodes']:
        props = node['extras']
        part = props['part']
        if not (props['segment'] in ENDS.values() and part.endswith('_Pavement')
                or props['segment'] in ENDS.values() and '_Frame_' in part and props['finish']=='Charcoal'
                or part in ('A1_Right_Slope','A2_Left_WallBand')):
            continue
        (segment,_,name,finish),xyz,_,ix,_ = _read_node(node,doc,data)
        if name.endswith('_Pavement'):
            require(finish=='Asphalt','Unexpected terminal finish')
        out[segment,name] = xyz[ix]
    require(len(out)>=6,'Missing r1 terminal meshes')
    return out


def reference():
    bundle = load(BASE/'bundle.json')['sha256']
    meta = load(BASE/'metadata.json')
    context = load(BASE/'city/context.json')
    hashes = {str(p.relative_to(BASE)):digest(p) for p in
              (GLB,CITY,GLB.with_suffix('.blend'),BASE/'metadata.json',BASE/'city/context.json')}
    require(hashes[GLB.name]=='3b5d11d404469a2e899875408edaca4db915bfbb18070809f1b2a2672b27dbd3'
            and hashes['city/Galhyeon-city.blend']=='e6a59239067c50bbfcf686a4d74b37149596bb31555974ef3fa4fe1ad5b8044d',
            'Wrong reference revision')
    for key,value in hashes.items():
        if key!='metadata.json':
            require(bundle[key]==value,'Changed r1 archive '+key)
    require(context['inputSHA256']==hashes['metadata.json'] and context['bodyCount']==435 and
            context['packedSHA256']==hashes['city/Galhyeon-city.blend'],'Reference city context')
    plan = load(PLAN)
    for item in (meta,plan,context):
        require(item['estimate'] and not item['approved'] and not item['applied'],'Separate estimates only')
    require(plan['crs']=='EPSG:5186' and plan['datumM']==55,'Map axes')
    close(plan['origin'],ORIGIN,'Map origin')
    with GLB.open('rb') as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as raw:
        terminal = extract(raw)
    return hashes,meta,terminal,plan


def validate_rows(raw,meta,plan):
    require(set(raw)==set(ENDS),'Both approach schedules required')
    for end,rows in raw.items():
        anchor = next(p for p in meta['fit']['piers'] if p['label']==end)
        require([v['distanceM'] for v in rows]==list(range(0,26,5)),end+' station schedule')
        for i,row in enumerate(rows):
            d = row['distanceM']
            known = plan['axes'][end][i]
            for field in ('centre','along','across','leftM','rightM','distanceM'):
                close(row[field],known[field],f'{end} {d}m {field}',.00001)
            for field in ('stationM','left','right','frameLeft','frameRight','wallLeft','wallRight'):
                if field in row:
                    close(row[field],known[field],f'{end} {d}m {field}',.00001)
            close(row['crownZ'],crown_z(end,d),end+' provisional grade',.00001)
            if not i:
                for field in ('centre','along','across','crownZ'):
                    close(row[field],anchor[field],end+' archived '+field,.00001)


def collect(parts,rows):
    groups = {}
    inventory = {}
    pairs = set()
    for part in parts:
        name = part['name']
        end = name.split('_')[0]
        key = name,part['material']
        require(key not in pairs and end in rows and part['material'],'Duplicate or unidentified part '+name)
        pairs.add(key)
        if name in groups:
            name += '@'+part['material']
        require(name not in groups,'Ambiguous group '+name)
        v = np.asarray(part['vertices'],float)
        ix = np.asarray(part['faces'])
        require(v.ndim==2 and v.shape[1]==3 and len(v)>2 and np.isfinite(v).all()
                and ix.ndim==2 and ix.shape[1]==3 and ix.dtype.kind in 'iu' and len(ix)
                and ix.min()>=0 and ix.max()<len(v),'Invalid geometry '+name)
        require(np.max(np.linalg.norm(v[:,:2]-rows[end][0]['centre'],axis=1))<85
                and v[:,2].min()>-30 and v[:,2].max()<40,'Expected local ENU metres '+name)
        packed = v.astype('f')[ix]
        area = .5*np.linalg.norm(np.cross(packed[:,1]-packed[:,0],packed[:,2]-packed[:,0]),axis=1)
        require(area.min()>1.e-10,'Collapsed float32 triangle '+name)
        groups[name] = v[ix]
        inventory[name] = dict(name=part['name'],material=part['material'],triangles=len(ix),vertices=len(v),
                               minAreaM2=area.min(),zRangeM=[v[:,2].min(),v[:,2].max()])
    return groups,inventory


def footprint(t):
    polygons = sh.polygons(t[:,:,:2])
    return sh.union_all(polygons[sh.area(polygons)>1.e-10])


def profile(row,side):
    # Include each kink, shoulder, and an independent interval grid.
    width = row[side.lower()+'M']
    offset = np.unique(np.r_[0,.43,.95,width-.77,width-.16,width,np.linspace(0,width,65)])
    xy = row['centre']+SIDES[side][0]*offset[:,None]*np.asarray(row['across'])
    z = row['crownZ']-.02*np.maximum(0.,offset-.95)
    return np.column_stack([xy,z])


def upper(t):
    normal = np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    return t[normal[:,2]>.9*np.linalg.norm(normal,axis=1)]


def seams(t,row,side):
    """Recover actual top edge vertices on the abutment plane from the fixed GLB."""
    p = upper(t).reshape(-1,3)
    frame = np.array([row['across'],row['along']])
    local = (p[:,:2]-row['centre']) @ np.linalg.inv(frame)
    select = abs(local[:,1])<JOINT
    offsets = local[select,0]*SIDES[side][0]
    xyz = p[select]
    order = np.argsort(offsets)
    offset,unique = np.unique(offsets[order].round(5),return_index=True)
    require(len(offset)>=3 and min(abs(offset-.95))<JOINT,'Missing crown break')
    close(offset[[0,-1]],[0,15.85],'r1 end widths',JOINT)
    return offset,xyz[order[unique]]


def pavement(end,side,rows,groups,inventory,terminal):
    name = end+'_Pavement_'+side
    require(name in groups and inventory[name]['material']=='Asphalt','Missing '+name)
    t = upper(groups[name])
    require(len(t)>0,name+' upward faces')
    edges = [profile(row,side) for row in rows]
    surface = footprint(t)
    target = sh.Polygon([p[0,:2] for p in edges]+[p[-1,:2] for p in edges[::-1]])
    require(target.is_valid and surface.is_valid,'Invalid surface '+name)
    difference = target.symmetric_difference(surface).area
    overlap = sh.area(sh.polygons(t[:,:,:2])).sum()-surface.area
    require(difference<.003 and overlap<.001 and target.hausdorff_distance(surface)<.001,
            f'{name} plan discontinuity {difference}, overlap {overlap}')
    old = terminal[ENDS[end],SIDES[side][1]+'_Pavement']
    offset,xyz = seams(old,rows[0],side)
    actual = np.vstack(edges)
    z = samples(t,actual[:,:2],True)
    require(np.isfinite(z).all(),name+' station gap')
    error = abs(z-actual[:,2])
    require(error.max()<JOINT,f'{name} station profile {error.max()}')
    seam = edges[0].copy()
    seam[:,2] = z[:len(seam)]
    pos = (seam[:,:2]-rows[0]['centre']) @ np.linalg.inv(np.array([rows[0]['across'],rows[0]['along']]))
    match = np.column_stack([np.interp(pos[:,0]*SIDES[side][0],offset,col) for col in xyz.T])
    gap = np.linalg.norm(seam-match,axis=1)
    require(gap.max()<JOINT,name+' does not match actual r1 GLB')
    # Between stations the longitudinal edges can be skewed and have
    # different lengths. Test each ruling across the triangulated interior.
    probes = []
    for a,b in zip(edges,edges[1:]):
        for ratio in (.2,.4,.5,.6,.8):
            line = (1-ratio)*a[[0,-1]]+ratio*b[[0,-1]]
            p = np.linspace(*line,51)
            # The rolled width is perpendicular, not the skewed edge distance.
            p[:,2] = line[0,2]-.02*np.maximum(0.,np.linspace(0.,.95+(line[0,2]-line[1,2])/.02,51)-.95)
            probes.extend(p)
    pts = np.asarray(probes)
    dz = abs(samples(t,pts[:,:2],True)-pts[:,2])
    require(np.isfinite(dz).all() and dz.max()<.012,f'{name} interior gap {dz.max()}')
    subname = end+'_Subgrade_'+side
    require(subname in groups and inventory[subname]['material']=='Slab','Missing '+subname)
    underside = upper(groups[subname][:,::-1,:])
    require(len(underside)>0 and footprint(underside).symmetric_difference(surface).area<.003,
            'Subgrade missing or outside asphalt '+subname)
    depth = z-samples(underside,actual[:,:2],False)
    thickness = samples(t,pts[:,:2],True)-samples(underside,pts[:,:2],False)
    close(depth,DEPTH,'Slab thickness '+name,JOINT)
    close(thickness,DEPTH,'Slab thickness between sections '+name,.012)
    return dict(areaM2=surface.area,planDifferenceM2=difference,overlapM2=max(0,overlap),
                maxThicknessErrorM=max(abs(depth-DEPTH)),maxInteriorThicknessErrorM=max(abs(thickness-DEPTH)),
                r1Samples=len(seam),r1MaxContactErrorM=max(gap),stationSamples=len(actual),
                maxStationErrorM=error.max(),interiorSamples=len(pts),maxInteriorErrorM=dz.max())


class MapSurfaces:
    """Use current GIS geometry. Exclude the superseded flat highway layer."""
    heights = Site.heights

    def __init__(self, windows):
        terrain = load(SRC/'terrain.json')
        gardens = load(SRC/'gardens.json')
        street = load(SRC/'street.json')
        require(terrain['meta']['datumM']==55,'Source ground datum')
        self.masks = {}
        self.counts = {}
        def local(mesh):
            if not mesh[1]:
                return np.empty((0,3,3))
            t = np.asarray(mesh[0],dtype='f')[mesh[1]].astype(float)
            lo,hi = t[:,:,:2].min(1),t[:,:,:2].max(1)
            return t[np.logical_or.reduce([((hi>=a)&(lo<=b)).all(1) for a,b in windows])]
        self.tri = local(terrain['layers']['Ground'])
        self.index = sh.STRtree(sh.polygons(self.tri[:,:,:2]))
        for layer,mesh in terrain['layers'].items():
            if layer not in ('Ground','Forest','Park') and not layer.startswith('Highway_'):
                self.masks[layer] = footprint(local(mesh))
        for name,mesh in gardens['layers'].items():
            self.masks['GardenSurface_'+name] = footprint(local(gardens['gardenSurface'] if name=='Aqua' else mesh))
        buildings = [m for m in load(SRC/'meshes.json') if m['name'].startswith('B_')]
        require(len(buildings)==435,'Missing city building footprints')
        self.counts['buildings'] = len(buildings)
        def building_shape(mesh):
            vertices = np.asarray(mesh['vertices'])
            base = [f for f in mesh['faces'] if len(f)==3 and np.all(vertices[f,2]==vertices[0,2])]
            require(base,'Missing building outline '+mesh['name'])
            return footprint(vertices[base])
        self.masks['buildings'] = sh.union_all([building_shape(m) for m in buildings])
        for layer in ('RDL_RDAR_AS','RDL_SWAR_AS','RDL_MDST_AS','RDL_SMRW_LS','RDL_PROT_LS'):
            self.masks[layer] = translate(sh.union_all([g for _,g in records(15129912,layer)]),*-ORIGIN)
        roads = {r.RW_SN:g for r,g in records(15145195,'TL_SPRD_RW')}
        self.highway = translate(roads.pop(581),*-ORIGIN)
        self.masks['otherRoads'] = translate(sh.union_all(list(roads.values())),*-ORIGIN)
        def discs(name,xy,radius):
            self.counts[name] = len(xy)
            self.masks[name] = sh.union_all(sh.buffer(sh.points(xy),radius))
        discs('signals',[[p['x'],p['y']] for p in street['traffic']['sites']],.28)
        discs('mappedTrees',[p['xy'] for p in street['trees'] if not omitted('trees',p)],.19)
        discs('mappedLamps',[p['xy'] for p in street['lamps'] if not omitted('lamps',p)],.15)
        discs('gardenTrees',[p[:2] for p in gardens['trees']],1.5)
        for name,(_,pts) in plant_geometry(ROOT.parent/'assets/Gwacheon.glb').items():
            self.counts[name] = len(pts)
            lo,hi = pts.min(1),pts.max(1)
            near = np.logical_or.reduce([((hi>=a)&(lo<=b)).all(1) for a,b in windows])
            self.masks[name] = sh.union_all(sh.convex_hull(sh.multipoints(pts[near])))

    def compare(self,shape):
        cuts = {}
        for key,mask in self.masks.items():
            area = shape.intersection(mask).area
            cuts[key] = dict(overlapM2=area,gapM=None if mask.is_empty else shape.distance(mask),
                             intersects=shape.intersects(mask))
        return dict(areaM2=shape.area,outsideHighwayM2=shape.difference(self.highway).area,
                    hits=[k for k,v in cuts.items() if v['intersects']],layers=cuts)


def bank_contacts(groups,inventory,site,rows,terminal,meta):
    east = load(ROOT/'galhyeon-east-bank-review.json')
    west = load(ROOT/'galhyeon-west-bank-review.json')
    known = {**west['inspection']['parts'],**{v['name']:v for v in east['checks']['groups']}}
    checks = {}
    for name,ref in known.items():
        require(name in groups and ref['material']==inventory[name]['material'] and
                ref['triangles']==inventory[name]['triangles'],'Missing or changed bank '+name)
        tri = groups[name]
        verts = np.unique(tri.reshape(-1,3),axis=0)
        gap = verts[:,2]-site.heights(verts[:,:2])
        require(gap.min()>-.045,name+' below model ground')
        rec = dict(minVertexGapM=gap.min(),maxVertexGapM=gap.max(),targetToeM=None)
        checks[name] = rec
        apron = name=='A2_Apron_BankSoil'
        base = name.startswith('A1_') and name.endswith(('Apron','Verge','Round','LeftFace'))
        if not (base or apron):
            rec['role'] = 'surfaceDetailOrSeat'
            continue
        # Inspect the triangle edges belonging to the terrain toe. A1 is a
        # clipped sheet. A2 is a solid with its *upper* toe 16 mm below grade.
        target = -east['checks']['toeSinkM'] if apron else 0.
        edges = np.concatenate([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]])
        tip_gap = edges[:,:,2]-site.heights(edges[:,:,:2].reshape(-1,2)).reshape(-1,2)
        toes = edges[(abs(tip_gap-target)<JOINT).all(1)]
        require(len(toes)>0,name+' missing continuous ground edge')
        mids = np.linspace(toes[:,0],toes[:,1],7).reshape(-1,3)
        err = mids[:,2]-site.heights(mids[:,:2])-target
        line = sh.union_all(sh.linestrings(toes[:,:,:2]))
        require(max(abs(err))<.0004,name+' broken ground contact')
        if apron:
            require(np.count_nonzero(abs(gap-target)<JOINT)==east['checks']['toePoints'],'A2 toe count')
        else:
            require(np.count_nonzero(abs(gap)<JOINT)>=2,'Missing projected toe '+name)
        rec.update(role='toe',targetToeM=target,edgeLengthM=line.length,edgeSamples=len(mids),
                   maxErrorM=max(abs(err)))
    # Compare the actual old apron terminal edge and A2 masonry box bottom
    # corners against their counterparts on the new slope and facing.
    interfaces = {}
    for end in ENDS:
        row = rows[end][0]
        params = meta['wallSources'][end]['assumedDimensionsM']
        if end=='A1':
            old = terminal['A1','A1_Right_Slope'].reshape(-1,3)
            local = (old[:,:2]-row['centre']) @ np.linalg.inv([row['across'],row['along']])
            z = row['crownZ']+params['shelfTop']-params['shelfDepth']+.008-params['coverDrop']
            query = old[(abs(local[:,1]-params['coverCutY'])<JOINT)&(abs(old[:,2]-z)<JOINT)]
            actual = groups['A1_Apron']
        else:
            old = terminal['A2','A2_Left_WallBand'].reshape(-1,3)
            z = [row['crownZ']+cap-params['capDepth']-params['courses']*params['courseHeight']
                 for _,cap in params['terraces']]
            query = old[np.min(abs(old[:,2,None]-z),axis=1)<JOINT]
            actual = groups['A2_LowerFacing_BankJoint']
        query = np.unique(query,axis=0)
        require(len(query)>=(2 if end=='A1' else 16),end+' missing r1 facing rim')
        error = np.linalg.norm(query[:,None]-actual.reshape(-1,3),axis=2).min(1).max()
        require(error<JOINT,f'{end} existing wall gap {error}')
        interfaces[end] = dict(r1Vertices=len(query),maxR1GapM=error)
    # Check the underside at every station. A2's opposite side is held.
    for end,side in [('A1','Left'),('A1','Right'),('A2','Left')]:
        name = 'A1_'+side+'Verge' if end=='A1' else 'A2_Apron_BankSoil'
        points = np.vstack([profile(r,side)[-1] for r in rows[end]])
        points[:,2] -= DEPTH
        distances = np.linalg.norm(points[:,None]-groups[name].reshape(-1,3),axis=2).min(1)
        require(distances.max()<JOINT,name+' detached from underside')
        interfaces[end][side] = dict(stations=len(points),maxSoffitGapM=distances.max())
    interfaces['A2']['Right'] = dict(status='held',reason=east['held'])
    return dict(parts=checks,interfaces=interfaces)



def duplicate_faces(groups):
    """Quantise at 1 micrometre before comparing triangles across all materials.

    Reversed faces are reported as potential joints, not deleted or counted
    as repeated exterior faces. This test does not prove solids are disjoint.
    """
    names = list(groups)
    owners = np.repeat(np.arange(len(names)),[len(t) for t in groups.values()])
    t = np.vstack(list(groups.values()))
    q = np.rint(t*1.e6).astype(np.int64)
    order = np.lexsort(q.transpose(2,0,1)[::-1],axis=1)
    key = q[np.arange(len(t))[:,None],order].reshape(len(t),9)
    _,index,counts = np.unique(key,axis=0,return_inverse=True,return_counts=True)
    require(counts.max()<=2,'Three or more coincident triangles')
    hit = np.flatnonzero(counts[index]==2)
    left,right = hit[index[hit].argsort()].reshape(-1,2).T
    normal = np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    repeated = np.einsum('ij,ij->i',normal[left],normal[right])>=0
    if repeated.any():
        i = np.flatnonzero(repeated)[0]
        raise ValueError('Repeated face orientation '+names[owners[left[i]]]+' / '+names[owners[right[i]]])
    contacts = {}
    for i,j in zip(owners[left],owners[right]):
        pair = tuple(sorted((names[i],names[j])))
        contacts[pair] = contacts.get(pair,0)+1
    return dict(sameDirection=0,oppositePairs=len(left),internalPairs=int(np.sum(owners[left]==owners[right])),
                acrossParts=int(np.sum(owners[left]!=owners[right])),
                groups=[dict(first=a,second=b,pairs=n) for (a,b),n in sorted(contacts.items())])


def solid_edges(groups):
    """Check edge balance only for closed sweeps, not surface paint or banks.

    Neighbouring solid members can share end caps. Multiple balanced edge
    pairs at such an interface are permitted.
    """
    members = {'Barrier','BarrierCap','Median','MedianTop','Noise','Gasket','Louvre',
               'Eave','SideRail','GlazedRoof','Rafter','Purlin','ServiceRail','Post','Foot','Brace'}
    checked = {}
    for name,t in groups.items():
        if name.split('@')[0].split('_')[1] not in members:
            continue
        q = np.rint(t.reshape(-1,3)*1.e6).astype(np.int64)
        _,ids = np.unique(q,axis=0,return_inverse=True)
        tri = ids.reshape(-1,3)
        edges = tri[:,[0,1,1,2,2,0]].reshape(-1,2)
        require(np.all(edges[:,0]!=edges[:,1]),name+' collapsed edge')
        values,inv = np.unique(np.sort(edges,axis=1),axis=0,return_inverse=True)
        balance = np.bincount(inv.ravel(),weights=np.sign(edges[:,0]-edges[:,1]))
        require(not np.any(balance),name+' missing or reversed solid face')
        checked[name] = len(values)
    return dict(groups=len(checked),uniqueEdges=sum(checked.values()),unbalancedEdges=0)


def lane_study(end,side,rows,groups,inventory,pitch):
    """Expected full stripes and broken strips in the section's actual skew frame."""
    label = end+'_Lane_'+side
    markings = {v['material']:groups[k] for k,v in inventory.items() if v['name']==label}
    require(set(markings)=={'Ochre','White'},'Missing lane finish '+label)
    masks = {finish:[] for finish in markings}
    for i in range(4):
        stripe = []
        for r in rows:
            x = SIDES[side][0]*(r['median'+side+'M']-.43+1.5+pitch*i)
            stripe.append(r['centre']+np.array([x-.075,x+.075])[:,None]*np.asarray(r['across']))
        for a,b in zip(stripe,stripe[1:]):
            trim = .245 if i in (1,2) else 0.
            p,q = (1-trim)*a+trim*b,trim*a+(1-trim)*b
            masks['Ochre' if i==0 else 'White'].append(sh.Polygon(np.vstack([p,q[::-1]])))
    result = {}
    road = upper(groups[end+'_Pavement_'+side])
    for material,t in markings.items():
        plan = footprint(t)
        overlap = sh.area(sh.polygons(t[:,:,:2])).sum()-plan.area
        expected = sh.union_all(masks[material])
        missing = expected.difference(plan).area
        extra = plan.difference(expected).area
        beyond = plan.difference(footprint(road)).area
        require(max(overlap,missing,extra,beyond)<.001,label+' '+material+' stripe plan mismatch')
        pts = np.vstack([t.reshape(-1,3),t.mean(1)])
        rise = pts[:,2]-samples(road,pts[:,:2],True)
        require(np.isfinite(rise).all() and np.max(abs(rise-.006))<.006,
                label+' '+material+' paint off surface')
        result[material] = dict(areaM2=plan.area,missingM2=missing,extraM2=extra,
                                overlapM2=max(0.,overlap),beyondPavementM2=beyond,
                                offsetRangeM=[rise.min(),rise.max()])
    return result


def station_coords(points,rows):
    """Invert the moving skew section for all XY vertices, including end overhang."""
    direction = 1 if rows[0]['stationM']<rows[-1]['stationM'] else -1
    centres = np.asarray([r['centre'] for r in rows])
    axes = np.asarray([r['across'] for r in rows])
    normals = axes[:,::-1]*[-1,1]*direction
    delta = points @ normals.T-(centres*normals).sum(1)
    idx = np.clip((delta>=0).sum(1)-1,0,len(rows)-2)
    f = np.full(len(points),.5)
    c,dc = centres[idx],centres[idx+1]-centres[idx]
    n,dn = normals[idx],normals[idx+1]-normals[idx]
    # A point on a section lies on the line orthogonal to its current
    # normal. Newton's step retains the variation of the normal along it.
    for _ in range(5):
        v = points-c-f[:,None]*dc
        w = n+f[:,None]*dn
        f -= np.sum(v*w,axis=1)/np.sum(v*dn-w*dc,axis=1)
    local = points-c-f[:,None]*dc
    x = axes[idx]+f[:,None]*(axes[idx+1]-axes[idx])
    width = (local*x).sum(1)/(x*x).sum(1)
    close(local,width[:,None]*x,'Skew inversion',.00001)
    d = np.array([v['distanceM'] for v in rows])
    return d[idx]+f*(d[idx+1]-d[idx]),width


def frame_study(end,side,rows,groups,inventory,terminal):
    """Infer the pitch from the geometry, not triangle counts or mesh order."""
    sign = SIDES[side][0]
    prefix = SIDES[side][1]+'_Frame_'
    old = []
    for (seg,name),tri in terminal.items():
        if seg==ENDS[end] and name.startswith(prefix):
            xy = tri[:,:,:2].reshape(-1,2)
            normal = np.asarray(rows[0]['across'])[::-1]*[-1,1]*(-1 if end=='A1' else 1)
            distance = (xy-rows[0]['centre']) @ normal/np.linalg.norm(normal)
            if abs(distance.mean())<.5:
                old.append((name,distance.max()))
    require(len(old)==1,'Expected one r1 terminal frame '+end+side)
    result = dict(existingFrame=old[0][0],existingOverhangM=old[0][1])
    centres = {}
    for kind in ('Post','Rafter'):
        label = end+'_'+kind+'_'+side
        matches = [groups[k] for k,v in inventory.items() if v['name']==label and v['material']=='Frame']
        require(len(matches)==1,'Missing structural group '+label)
        xy = matches[0][:,:,:2].reshape(-1,2)
        station,x = station_coords(xy,rows)
        order = np.argsort(station)
        bins = np.split(order,1+np.where(np.diff(station[order])>.5)[0])
        spans = np.array([[station[i].min(),station[i].max()] for i in bins])
        positions = spans.mean(axis=1)
        spacing = np.diff(np.r_[0,positions])
        pitch = np.median(spacing)
        require(len(bins)>=2 and .8<pitch<=5.01 and max(abs(spacing-pitch))<.1,
                'Missing or repeated frame station '+label)
        require(abs(positions[-1]-rows[-1]['distanceM'])<.02 and spans[0,0]>0,
                'Missing far frame or duplicate r1 frame '+label)
        # Both ends of each arch must still be present even after retessellation.
        edge = np.interp(positions,[r['distanceM'] for r in rows],
                         [r[side.lower()+'M']-.16 for r in rows])
        inner = np.interp(positions,[r['distanceM'] for r in rows],
                          [r['median'+side+'M']-.43 for r in rows])
        for i,index in enumerate(bins):
            sx = sign*x[index]
            require(abs(sx.max()-edge[i])<.3,label+' outer edge')
            if kind=='Rafter':
                # Project entire triangles to transverse intervals instead of
                # requiring a particular vertex density in the arch.
                faces = sign*x.reshape(-1,3)[np.unique(index//3)]
                bounds = np.stack([faces.min(1),faces.max(1)],axis=1)
                bounds = bounds[bounds[:,0].argsort()]
                gaps = bounds[1:,0]-np.maximum.accumulate(bounds[:-1,1])
                require(abs(sx.min()-inner[i])<.3 and np.max(gaps,initial=0.)<.02,
                        label+' lateral gap')
        plane = np.asarray(rows[-1]['across'])[::-1]*[-1,1]*(-1 if end=='A1' else 1)
        far = (xy-rows[-1]['centre']) @ plane/np.linalg.norm(plane)
        plane0 = np.asarray(rows[0]['across'])[::-1]*[-1,1]*(-1 if end=='A1' else 1)
        near = (xy-rows[0]['centre']) @ plane0/np.linalg.norm(plane0)
        require(near.min()>old[0][1],label+' overlaps existing r1 frame')
        centres[kind] = positions
        result[kind] = dict(stationsM=positions,nominalPitchM=pitch,
                            firstClearanceM=near.min()-old[0][1],lastOverhangM=far.max())
    require(len(centres['Rafter'])==len(centres['Post']),end+side+' post count')
    close(centres['Rafter'],centres['Post'],end+side+' post alignment',.02)
    return result


def audit(path):
    doc = load(path)
    hashes,meta,terminal,plan = reference()
    for key,expected in [('estimate',True),('approved',False),('applied',False)]:
        require(doc.get(key,expected) is expected,'Unexpected approval state')
    rows = doc['rows']
    validate_rows(rows,meta,plan)
    groups,inventory = collect(doc['parts'],rows)
    road = {end:{side:pavement(end,side,rows[end],groups,inventory,terminal)
                 for side in SIDES} for end in ENDS}
    duplicates = duplicate_faces(groups)
    edges = solid_edges(groups)
    pitch = plan['lens']['assumedLanePitchM']
    lanes = {k:{s:lane_study(k,s,rows[k],groups,inventory,pitch) for s in SIDES} for k in ENDS}
    frames = {k:{s:frame_study(k,s,rows[k],groups,inventory,terminal) for s in SIDES} for k in ENDS}
    for pair in frames.values():
        left,right = (pair[s]['Rafter']['stationsM'] for s in SIDES)
        require(len(left)==len(right),'Unequal arch arrays')
        close(left,right,'Arch alignment',.02)
    outlines = {key:sh.union_all([footprint(t) for name,t in groups.items() if name.startswith(key+'_')])
                for key in ENDS}
    windows = [np.reshape(p.buffer(15).bounds,(2,2)) for p in outlines.values()]
    site = MapSurfaces(windows)
    contacts = bank_contacts(groups,inventory,site,rows,terminal,meta)
    projection = {key:site.compare(p) for key,p in outlines.items()}
    for end in ENDS:
        pavement_only = sh.union_all([footprint(upper(groups[end+'_Pavement_'+s])) for s in SIDES])
        projection[end]['pavementOnlyM2'] = pavement_only.area
        projection[end]['pavementOutside581M2'] = pavement_only.difference(site.highway).area
        require(projection[end]['pavementOutside581M2']<.001,end+' pavement outside road 581')
    files = [PLAN,ROOT/'galhyeon_grade.py',ROOT/'galhyeon-west-bank-review.json',
             ROOT/'galhyeon-east-bank-review.json',SRC/'terrain.json',SRC/'street.json',SRC/'gardens.json',
             SRC/'meshes.json',ROOT/'fixture-review.json',ROOT/'source/15129912.zip',ROOT/'source/15145195.zip',
             ROOT.parent/'assets/Gwacheon.glb']
    return clean(dict(estimate=True,approved=False,applied=False,verifiedElevation=False,
                      crs='EPSG:5186',origin=ORIGIN,datumM=55,geometrySHA256=digest(path),r1SHA256=hashes,
                      inputSHA256={str(p.relative_to(ROOT.parent)):digest(p) for p in files},
                      geometry=dict(parts=len(inventory),triangles=sum(x['triangles'] for x in inventory.values()),
                                    inventory=inventory),
                      duplicates=duplicates,solidEdges=edges,lanes=lanes,frames=frames,
                      pavement=road,banks=contacts,counts=site.counts,comparison=projection,
                      limits=['두 단부의 25m 평면과 모형 표면 대조다. 준공 측량 또는 실제 도로 안전·공중 통행 여부를 검증하지 않는다.',
                              '정점 3개를 0.000001m 단위로 정렬해 같은 방향의 겹친 면과 반대 방향의 접합면을 구분했다. 임의의 부분 교차나 내부 체적 중복을 전수 검사한 것은 아니다.',
                              '골조와 기둥 위치는 모델 단면을 역산한 값이다. 25m 끝 단면에는 부재의 반두께만큼 돌출이 있다. 차선 폭 0.15m 및 점선·실선 패턴은 모형 기준이다.',
                              '단면 사이 높이는 5m 구간별 선형 보간과 삼각형의 표면을 비교했다. 모서리와 이음 오차 허용량은 수치 대조용이다.',
                              '581은 기존 고속도로의 지도 도형이다. 포장 경계와 사면 전체의 투영을 별도로 집계하며 581 밖의 사면을 현행 도로 또는 인허가 영역으로 해석하지 않는다.',
                              '사면의 하단과 교대 접촉, 상부 도로 하단을 구분한다. A2 오른쪽 비탈은 미제작으로 보류한다. 부조와 장식·상부 받침은 지표 접촉 대상에서 제외한다.',
                              '공간 간섭은 평면 투영으로 검사한다. 수목은 현행 GLB의 수관·기둥 외곽과 원본 수목 위치를 대조했다. 도시 편집 사본의 보존 여부는 별도 비교가 필요하다.']))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--geometry',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    require(not args.output.exists(),'Use a new output path')
    report = audit(args.geometry)
    hits = {end:q['hits'] for end,q in report['comparison'].items() if q['hits']}
    with args.output.open('x',encoding='utf-8') as output:
        json.dump(report,output,indent=2,ensure_ascii=False,allow_nan=False)
        output.write('\n')
    require(not hits,'Review projected conflicts '+str(hits))
    print('Compared A1 and A2, 25 m each. A2 right bank remains on hold.')
