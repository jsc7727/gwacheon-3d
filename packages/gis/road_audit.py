"""Read-only audit of Gwacheon street geometry in EPSG:5186.

uv run --locked road_audit.py --before /tmp/gc7/before --maps /tmp/gc7/roads
Reads municipal layers and the actual Blender GLB, never modifies the scene.
"""
import argparse
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import struct
import zipfile

import numpy as np
import shapefile
import shapely as sh
from shapely.affinity import translate

from test_studies import ROOT, SRC, load, scene

ASSETS = ROOT.parent/'assets'
ORIGIN = (198450,534750)
BOUNDS = (197600,533950,199300,535500)
WINDOW = sh.box(*BOUNDS)
TOL = .10   # metre buffer to suppress digitisation slivers when testing lines
DATES = {15145195:'2026-08-06',15145144:'2026-08-06',15129912:'2026-01-14',
         15129910:'2026-02-04',15146680:'2026-08-06'}


def polygon_parts(g):
    if g.is_empty:
        return
    if g.geom_type == 'Polygon':
        yield g
    elif hasattr(g,'geoms'):
        for part in g.geoms:
            yield from polygon_parts(part)


def draw_map(path, title, surfaces, layers, bounds=BOUNDS, markers=()):
    """Plan view, 1:1 aspect, north up. Draw measurements, no invented polygons."""
    x0,y0,x1,y1 = bounds
    size = min(1680/(x1-x0),1550/(y1-y0))
    width,height = (x1-x0)*size, (y1-y0)*size
    def xy(p):
        x,y = p[:2]
        return f'{(x-x0)*size:.2f} {(y1-y)*size:.2f}'
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width+92:.0f}" height="{height+260:.0f}" viewBox="0 0 {width+92} {height+260}">',
           '<rect width="100%" height="100%" fill="white"/>',
           '<style>text{font-family:Apple SD Gothic Neo,AppleGothic,sans-serif;fill:#223447;font-size:20px}</style>',
           f'<text x="46" y="52" style="font-weight:700;font-size:34px">{title}</text>',
           '<g transform="translate(46 146)">',
           f'<rect width="{width}" height="{height}" fill="#f2f5f7" stroke="#cad3db"/>',
           f'<clipPath id="area"><rect width="{width}" height="{height}"/></clipPath><g clip-path="url(#area)">']
    def draw(g,fill,alpha=1):
        strings=[]
        def ring(c):
            strings.append('M'+'L'.join(xy(v) for v in c.coords)+'Z')
        for p in polygon_parts(g.intersection(sh.box(*bounds)).simplify(.15/size)):
            ring(p.exterior)
            for hole in p.interiors:
                ring(hole)
        svg.append(f'<path fill="{fill}" fill-opacity="{alpha}" fill-rule="evenodd" d="{"".join(strings)}"/>')
    def line(g,stroke,thickness):
        for s in sh.get_parts(g):
            if s.geom_type=='LineString' and not s.is_empty:
                svg.append(f'<polyline points="{" ".join(xy(v) for v in s.coords)}" fill="none" stroke="{stroke}" stroke-width="{thickness}"/>')
    current=surfaces['street']
    full=current.union(surfaces['cover'])
    buffered=full.buffer(TOL)
    draw(layers['build'],'#d4dce3')
    draw(surfaces['paving'],'#b2c6cd')
    draw(current,'#657a8d')
    draw(surfaces['fill'],'#3681ce')
    draw(surfaces['cover'],'#7563ac',.69)
    draw(layers['undated'].difference(full),'#eeb763')
    draw(layers['dated'].difference(full),'#079b86')
    draw(layers['cars'].intersection(layers['build']),'#782749')
    for _,g in layers['rn']:
        line(g,'#a1b4c8',1.3)
        line(g.difference(buffered),'#da4351',3.8)
    for r,p in layers['pd']:
        active = p.intersection(surfaces['registered']).area>.1
        color='#0a3445' if active else '#eb514c'
        svg.append(f'<circle transform="translate({xy(p.centroid.coords[0])})" r="6" fill="{color}" stroke="white" stroke-width="2.2"/>')
    for entry,p in surfaces['additional']:
        if p.intersection(surfaces[entry['color']+'Cross']).area>.1:
            color='#fbc73b' if entry['color']=='yellow' else 'white'
            svg.append(f'<rect transform="translate({xy(p.centroid.coords[0])}) rotate(45)" x="-5" y="-5" width="10" height="10" fill="{color}" stroke="#11384d" stroke-width="1.9"/>')
    svg.append('</g>')
    for x,y,t,dx,dy in markers:
        if not (x0<x<x1 and y0<y<y1):
            continue
        w=len(t)*16+21
        svg.append(f'<g transform="translate({xy((x,y))})"><path d="M0,0 L{dx},{dy}" stroke="#12384f" stroke-width="2.2"/>'
                   f'<rect x="{dx-w/2}" y="{dy-17}" width="{w}" height="34" fill="#132f46" rx="7"/>'
                   f'<text x="{dx}" y="{dy+7}" text-anchor="middle" style="fill:white;font-size:19px;font-weight:700">{t}</text></g>')
    legend=[('#657a8d','지상 도로'),('#3681ce','폭 보완'),('#7563ac','고속도로 덮개'),('#b2c6cd','보도'),('#0a3445','등록 횡단보도'),
            ('#079b86','차도면 차이 · 날짜 있음'),('#eeb763','차도면 차이 · 날짜 없음'),('#782749','건물 중첩'),
            ('#da4351','도로면 밖 중심선'),('#eb514c','횡단보도 보류')]
    for i,(color,label) in enumerate(legend):
        x,y=(i%5)*width/5,-67+34*(i//5)
        svg.append(f'<rect x="{x}" y="{y}" width="22" height="19" fill="{color}" rx="3"/>'
                   f'<text x="{x+29}" y="{y+17}">{label}</text>')
    bar=100 if width/size>900 else 50
    if surfaces['additional']:
        svg.append(f'<text x="{bar*size+120}" y="{height+33}">◇ 추가 횡단보도 · 흰색과 노란색 구분</text>')
    svg.extend([f'<path d="M0,{height+25} h{bar*size}" stroke="#253a53" stroke-width="6"/>',
                f'<text x="{bar*size+12}" y="{height+33}">{bar} m</text>',
                f'<text x="{width}" text-anchor="end" y="{height+33}">EPSG:5186 · 북쪽 ↑ · {x0}, {y0} ~ {x1}, {y1}</text>',
                f'<text x="0" y="{height+73}" style="font-size:19px">차도면 차이는 과천시 차도면과 GLB의 면 차이다. 현행 개통 여부는 별도 확인이 필요하다.</text>','</g></svg>'])
    path.write_text(''.join(svg),encoding='utf-8')


MARKERS = [(198483,535205,'가일로',-42,84),(198644,535258,'찬우물로',-24,-84),
           (198911,535448,'중앙로',-133,10),(197899,534553,'삼현로',-94,111),
           (197888,534908,'삼현로',-121,49),(198955,535245,'과천대로12가길',-117,81),
           (198045,534920,'7길 1672 남단',-130,63),(197981,535474,'7길 1656 북단',-141,13),
           (198318,534670,'벌말로',-50,-76),(198962,534860,'샛말로',63,87)]


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def records(code, layer, *, buildings=False):
    with zipfile.ZipFile(ROOT/'source'/f'{code}.zip') as z:
        def binary(ext):
            entry, = [name for name in z.namelist() if name.upper().endswith('/'+layer+'.'+ext) or name.upper()==layer+'.'+ext]
            return io.BytesIO(z.read(entry))
        shp,shx,dbf = map(binary,('SHP','SHX','DBF'))
    # The municipal SHP may have an unset file-length header. Check its
    # last record against SHX before repairing only the in-memory copy.
    if struct.unpack_from('>I',shp.getbuffer(),24)[0]==0:
        start, count = struct.unpack_from('>II',shx.getvalue(),-8)
        if 2*(start+4+count)!=shp.getbuffer().nbytes:
            raise ValueError(layer+' invalid SHP length')
        struct.pack_into('>I',shp.getbuffer(),24,shp.getbuffer().nbytes//2)
    with shapefile.Reader(shp=shp,shx=shx,dbf=dbf,encoding='cp949',encodingErrors='replace') as reader:
        for item in reader.iterShapeRecords(bbox=BOUNDS):
            g=sh.geometry.shape(item.shape.__geo_interface__)
            if not g.is_valid:
                g=sh.make_valid(g)
            if buildings and WINDOW.covers(g.centroid):
                yield item.record,g
            elif not buildings and g.intersects(WINDOW):
                yield item.record,g.intersection(WINDOW)


def official():
    sources=[]
    checks={p:sha for sha,p in (row.split() for row in (ROOT/'checksums.txt').read_text().splitlines())}
    for code,date in DATES.items():
        filename=f'source/{code}.zip'
        sha=digest(ROOT/filename)
        if sha!=checks[filename]:
            raise ValueError(filename+' has changed')
        sources.append(dict(source=code,date=date,sha256=sha,url=f'https://www.data.go.kr/data/{code}/fileData.do'))
    layer={'sources':sources}
    for key,code,name in [('rn',15145144,'TL_SPRD_MANAGE'),('rw',15145195,'TL_SPRD_RW'),
                          ('rd',15129912,'RDL_RDAR_AS'),('sw',15129912,'RDL_SWAR_AS'),
                          ('md',15129912,'RDL_MDST_AS'),('overpass',15129912,'RDL_OVPS_AS'),
                          ('pd',15129910,'TRL_PDCR_AS')]:
        layer[key]=list(records(code,name))
    if [len(layer[k]) for k in ('rn','rw','rd','sw','pd')]!=[60,98,223,40,22]:
        raise ValueError('Update audit window or source inventory')
    layer['build']=sh.union_all([g for _,g in records(15146680,'TL_SPBD_BULD',buildings=True)])
    for key,dated in [('dated',True),('undated',False)]:
        layer[key]=sh.union_all([g for r,g in layer['rd'] if bool(r.LOD_YMD)==dated])
    layer['cars']=layer['dated'].union(layer['undated'])
    layer['walk']=sh.union_all([g for _,g in layer['sw']])
    layer['median']=sh.union_all([g for _,g in layer['md']])
    return layer


def xy(p):
    return [round(p.x,2),round(p.y,2)]


def bb(g):
    return [round(x,2) for x in g.bounds] if not g.is_empty else None


def area(g):
    return round(g.area,2)


def length(g):
    return round(g.length,2)


def names(g,rows):
    """Assign by actual centreline overlap. A nearest road is not a match."""
    return sorted(r.RDS_MAN_NO for r,line in rows if g.intersects(line) and g.intersection(line).length>.1)


def footprint(tri):
    p=sh.polygons(tri[:,:,:2])
    p=p[sh.area(p)>1e-9]
    return translate(sh.union_all(p),*ORIGIN)


def canonical(tri):
    # Compare every vertex per triangle. Blender reorders indices and
    # rotates the first corner, so canonicalise without rasterisation.
    tri=tri.astype(np.float32)
    order=np.lexsort((tri[:,:,2],tri[:,:,1],tri[:,:,0]),axis=1)
    flat=np.take_along_axis(tri,order[:,:,None],axis=1).reshape(-1,9)
    return flat[np.lexsort(flat.T[::-1])]


def exported(assets,generated):
    info=load(assets/'map.json')
    if info['crs']!='EPSG:5186' or tuple(info['origin'])!=ORIGIN or tuple(info['bounds'])!=BOUNDS:
        raise ValueError('Unexpected map bounds or origin')
    terrain=load(generated/'terrain.json')['layers']
    masks={}
    stats={}
    # All layered street markings and draped roads carry no building owner.
    with scene(assets) as glb:
        relevant=lambda n: n in ('Roads','RoadWidths') or n.startswith(('Road_','Width_','Highway_'))
        for n in sorted(k for k in glb.nodes.keys()|terrain.keys() if relevant(k)):
            if n not in glb.nodes or n not in terrain:
                raise ValueError(n+' missing from GLB or generated terrain')
            tri=np.concatenate([t for _,t in glb.triangles(glb.nodes[n],0.)])
            pts,cells=terrain[n]
            ref=np.asarray(pts)[np.asarray(cells)]
            match=len(tri)==len(ref) and np.array_equal(canonical(ref),canonical(tri))
            masks[n]=footprint(tri)
            stats[n]=dict(triangles=len(tri),generatedTriangles=len(ref),sameFloat32Vertices=match,
                          projectedM2=area(masks[n]))
    def mask(*names):
        return sh.union_all([masks[n] for n in names if n in masks])
    out={'roads':masks['Roads'],'fill':masks['RoadWidths'],'cover':masks['Highway_Cover'],
         'paving':mask('Road_Paving','Width_Paving'),'whiteCross':mask('Road_Cross','Width_Cross'),
         'yellowCross':mask('Road_Yellow','Width_Yellow'),
         'stripe':mask('Road_Stripe','Width_Stripe'),'dash':mask('Road_Dash','Width_Dash'),
         'stop':mask('Road_Frame','Width_Frame'),'divider':mask('Road_Concrete','Width_Concrete'),
         'curb':mask('Road_Curb','Width_Curb')}
    traffic=load(generated/'street.json').get('traffic',{})
    out['additional']=[(entry,translate(sh.Polygon(entry['loop']),*ORIGIN))
                       for entry in traffic.get('crossings',[])]
    out['cross']=out['whiteCross'].union(out['yellowCross'])
    # New white bars use the same material as original survey markings.
    # Assign them by the actual plan loops, not by layer name alone.
    out['registered']=out['whiteCross'].difference(sh.union_all([p for _,p in out['additional']]))
    out['street']=out['roads'].union(out['fill'])
    out['full']=out['street'].union(out['cover'])
    out['markings']=sh.union_all([out[k] for k in ('stripe','dash','stop')])
    out['drive']=out['street'].difference(out['paving'])
    out['safe']=out['full'].buffer(TOL)
    out['safeRoad']=out['roads'].buffer(TOL)
    return out,stats,info


def uncovered(g,masks,layers):
    gap=g.difference(masks['safe'])
    collision=gap.intersection(layers['build'])
    supported=gap.intersection(layers['cars'])
    return dict(missingM=length(gap),supportM=length(supported),buildingConflictM=length(collision),
                gapBounds=bb(gap),pieces=[dict(start=xy(sh.Point(p.coords[0])),end=xy(sh.Point(p.coords[-1])),
                                             lengthM=length(p)) for p in sh.get_parts(gap)
                                       if p.geom_type=='LineString' and p.length>.1])


def endpoints(rec,line,layers,masks):
    from shapely.ops import nearest_points
    ends=[]
    for coords in (line.coords[0],line.coords[-1]):
        p=sh.Point(coords)
        near=[]
        for r,g in layers['rn']:
            if r.RDS_MAN_NO==rec.RDS_MAN_NO or p.distance(g)>20:
                continue
            q=nearest_points(p,g)[1]
            chord=sh.LineString([p,q])
            near.append(dict(id=r.RDS_MAN_NO,axisDistanceM=length(chord),
                             uncoveredM=length(chord.difference(masks['safe'])),
                             sidewalkM=length(chord.intersection(masks['paving'])),
                             expressway=1591 in (r.RDS_MAN_NO,rec.RDS_MAN_NO)))
        ends.append(dict(point=xy(p),atBoundary=WINDOW.boundary.distance(p)<TOL,
                         distanceToStreetEdgeM=round(p.distance(masks['street'].boundary),2),
                         nearby=sorted(near,key=lambda x:x['axisDistanceM'])))
    return ends


def named_roads(layers,masks):
    roads=[]
    for r,g in layers['rn']:
        missing=uncovered(g,masks,layers)
        if missing['buildingConflictM']>=1:
            priority='충돌 · 재확인'
        elif missing['supportM']>15:
            priority='우선 대조'
        elif missing['missingM']>1:
            priority='부분 간극'
        elif r.RDS_MAN_NO==1591:
            priority='입체 교차'
        elif g.difference(masks['safeRoad']).length>5:
            priority='실폭 외 보완'
        else:
            priority='투영 연결'
        roads.append(dict(id=r.RDS_MAN_NO,name=r.RN,code=r.RN_CD,operation=r.OPERT_DE[:8],widthM=r.ROAD_BT,
            lengthM=length(g),bounds=bb(g),grade=priority,**missing,
            roadM=length(g.intersection(masks['roads'])),fillM=length(g.intersection(masks['fill'])),
            coverM=length(g.intersection(masks['cover'])),sidewalkM=length(g.intersection(masks['paving'])),
            mappedCarriagewayM=length(g.intersection(layers['cars'])),datedCarriagewayM=length(g.intersection(layers['dated'])),
            realWidthIDs=sorted(j.RW_SN for j,s in layers['rw'] if s.intersects(g) and s.intersection(g).length>.1),
            carriagewayIDs=sorted(j.FTR_IDN for j,s in layers['rd'] if s.intersects(g) and s.intersection(g).length>.1),
            ends=endpoints(r,g,layers,masks)))
    return sorted(roads,key=lambda x:x['id'])


def width_audit(layers,masks,info):
    review={item['id']:item for item in info['roadReview']}
    result=[]
    for r,g in layers['rw']:
        conflicts=g.intersection(layers['build'])
        date=r.OPERT_DE[:8]
        reason='별도 고속도로 덮개' if r.RW_SN==581 else ('20210901 이전·건물 중첩 1㎡ 초과'
                if date<'20210901' and conflicts.area>1 else '실폭도로 사용')
        if (r.RW_SN in review)!=(reason!='실폭도로 사용'):
            raise ValueError(f'Road selection mismatch {r.RW_SN}')
        item=review.get(r.RW_SN)
        if item and (item['date']!=date or abs(item['overlap']-conflicts.area)>.011):
            raise ValueError(f'Road review values changed {r.RW_SN}')
        result.append(dict(id=r.RW_SN,operation=date,decision=reason,areaM2=area(g),bounds=bb(g),
                    buildingConflictM2=area(conflicts),roadM2=area(g.intersection(masks['roads'])),
                    coverM2=area(g.intersection(masks['cover'])),missingM2=area(g.difference(masks['full'])),
                    roadSegments=names(g,layers['rn'])))
    return sorted(result,key=lambda item:item['id'])


def footprint_audit(layers,masks):
    """Where the two municipal road products disagree, retain both values."""
    rows=[]
    for r,g in layers['rd']:
        gap=g.difference(masks['full'])
        walk=gap.intersection(layers['walk'])
        buildings=gap.intersection(layers['build'])
        clear=gap.difference(layers['build']).difference(layers['walk'])
        ids=names(g,layers['rn'])
        if gap.area<1:
            priority='포함'
        elif buildings.area>1:
            priority='건물 충돌'
        elif r.LOD_YMD and ids and clear.area>25:
            priority='우선 대조'
        elif r.LOD_YMD:
            priority='일부 차이'
        else:
            priority='시점 미상'
        rows.append(dict(id=r.FTR_IDN,route=r.RDL_IDN,recordDate=r.LOD_YMD or None,grade=priority,
                         bounds=bb(g),areaM2=area(g),roadSegments=ids,missingM2=area(gap),
                         buildingConflictM2=area(buildings),sidewalkConflictM2=area(walk),
                         clearDifferenceM2=area(clear),coverM2=area(g.intersection(masks['cover'])),
                         paintedM2=area(g.intersection(masks['markings']))))
    return sorted(rows,key=lambda v:v['id'])


def facilities(layers,masks,generated):
    sidewalks=[]
    for r,g in layers['sw']:
        sidewalks.append(dict(id=r.FTR_IDN,route=r.RDL_IDN,bounds=bb(g),areaM2=area(g),
                    missingM2=area(g.difference(masks['paving'])),roadM2=area(g.intersection(masks['street'])),
                    buildingConflictM2=area(g.intersection(layers['build'])),
                    markingM2=area(g.intersection(masks['markings'])),coverM2=area(g.intersection(masks['cover']))))
    crossings=[]
    linked=set(load(generated/'street.json')['crossings'])
    for r,g in layers['pd']:
        closest=min(layers['rn'],key=lambda pair:pair[1].distance(g.centroid))[0]
        painted=g.intersection(masks['registered'])
        crossings.append(dict(id=r.FTR_IDN,route=r.RDL_IDN,road=closest.RN,segment=closest.RDS_MAN_NO,
            xy=xy(g.centroid),areaM2=area(g),streetShare=round(g.intersection(masks['street']).area/g.area,4),
            datedShare=round(g.intersection(layers['dated']).area/g.area,4),
            paintedM2=area(painted),painted=painted.area>.1,listed=r.FTR_IDN in linked))
    additional=[]
    for entry,g in masks['additional']:
        expected=masks[entry['color']+'Cross']
        painted=expected.intersection(g)
        additional.append(dict(junction=entry['junction'],color=entry['color'],estimated=entry['estimated'],
            xy=xy(g.centroid),areaM2=area(g),paintedM2=area(painted),painted=painted.area>.1,
            otherColorM2=area(masks['whiteCross' if entry['color']=='yellow' else 'yellowCross'].intersection(g)),
            stopBarM2=area(g.intersection(masks['stop'])),dividerM2=area(g.intersection(masks['divider']))))
    return dict(sidewalks=sidewalks,crossings=crossings,additionalCrossings=additional,
                raisedWalkwayRecords=len(layers['overpass']),medianRecords=len(layers['md']),
                mediansM2=area(layers['median']),mediansOnRoadM2=area(layers['median'].intersection(masks['street'])),
                mediansOnPaintM2=area(layers['median'].intersection(masks['markings'])))


def junctions(layers,masks):
    """Centreline intersections are not necessarily same-grade junctions."""
    output=[]
    for i,(a,p) in enumerate(layers['rn']):
        for b,q in layers['rn'][:i]:
            if not p.intersects(q):
                continue
            for x in sh.get_parts(p.intersection(q)):
                point=x if x.geom_type=='Point' else x.interpolate(.5,normalized=True)
                output.append(dict(segments=[a.RDS_MAN_NO,b.RDS_MAN_NO],xy=xy(point),type=x.geom_type,
                    street=masks['street'].covers(point),cover=masks['cover'].covers(point),
                    gapM=round(point.distance(masks['street']),2),onSidewalk=masks['paving'].covers(point),
                    mappedCarriageway=layers['cars'].covers(point)))
    return output


def footprint_rows(mask,layers):
    return [dict(areaM2=area(p),xy=xy(p.representative_point()),bounds=bb(p),
                 roadSegments=names(p,layers['rn'])) for p in
            sorted(polygon_parts(mask),key=lambda x:-x.area) if p.area>1]


def compare_fields(first,second):
    """Areas are per mask; shared edges are not counted twice within a mask."""
    result={}
    for key in ('roads','fill','cover','paving','registered','whiteCross','yellowCross',
                'cross','curb','stripe','dash','stop','divider','drive','street'):
        a,b=first[key],second[key]
        result[key]=dict(beforeM2=area(a),afterM2=area(b),addedM2=area(b.difference(a)),
                         removedM2=area(a.difference(b)))
    return result


def summarise(layers,masks,roads,facilities,junctions):
    confirmed=layers['dated'].difference(masks['full'])
    return dict(
        namedSegments=len(roads),names=len({r['name'] for r in roads}),
        streetM2=area(masks['street']),streetExcludingPavingM2=area(masks['drive']),
        surfaceComponents=footprint_rows(masks['street'],layers),
        missingCentrelinesM=round(sum(r['missingM'] for r in roads),2),
        centrelineGaps=[(r['id'],r['name'],r['missingM'],r['grade']) for r in
                        sorted(roads,key=lambda r:-r['missingM']) if r['missingM']>.1],
        officialCarriagewayM2=area(layers['cars']),missingCarriagewayM2=area(layers['cars'].difference(masks['full'])),
        datedRecords=sum(bool(r.LOD_YMD) for r,g in layers['rd']),
        datedDifferenceM2=area(confirmed),datedBuildingConflictM2=area(confirmed.intersection(layers['build'])),
        datedPavingConflictM2=area(confirmed.intersection(masks['paving'])),
        datedNotOnBuildingsOrSidewalkM2=area(confirmed.difference(layers['build']).difference(layers['walk'])),
        roadBuildingConflictM2=area(masks['street'].intersection(layers['build'])),
        roadPavingM2=area(masks['street'].intersection(masks['paving'])),
        coverOnRoadM2=area(masks['cover'].intersection(masks['street'])),
        coverOnSidewalkM2=area(masks['cover'].intersection(masks['paving'])),
        coverOnRoad=footprint_rows(masks['cover'].intersection(masks['street']),layers),
        crosswalks=len(facilities['crossings']),paintedCrosswalks=sum(c['painted'] for c in facilities['crossings']),
        additionalCrosswalks=len(facilities['additionalCrossings']),
        paintedAdditionalByColor=dict(Counter(c['color'] for c in facilities['additionalCrossings'] if c['painted'])),
        stopBarM2=area(masks['stop']),dividerM2=area(masks['divider']),
        unpaintedDatedIDs=[c['id'] for c in facilities['crossings'] if not c['painted'] and c['datedShare']>.95],
        centerlineCrossings=len(junctions),junctionGaps=sum(j['gapM']>TOL and not j['cover'] for j in junctions),
        missingPavingM2=area(layers['walk'].difference(masks['paving'])),
        markingsOnPavingM2=area(masks['markings'].intersection(masks['paving'])),
        markingsOutsideStreetM2=area(masks['markings'].difference(masks['street'])),
        markingsOnCoverM2=area(masks['markings'].intersection(masks['cover'])),
        markingsOnCrosswalkM2=area(masks['markings'].intersection(masks['cross'])))


def repair_check(layers,masks,features,info):
    """Check the selected source paths and crossings against actual road triangles."""
    from road_repair import ROUTES, JUNCTIONS, CROSSINGS
    axes={r.RDS_MAN_NO:g for r,g in layers['rn'] if r.RDS_MAN_NO in ROUTES}
    street=masks['street'].buffer(.002)
    gaps={k:length(g.difference(street)) for k,g in axes.items()}
    junctions=sum(street.covers(axes[a].intersection(axes[b])) for a,b in JUNCTIONS)
    visible={r['id'] for r in features['crossings'] if r['painted'] and r['listed']}
    pending=sorted(set(CROSSINGS)-visible)
    complete=not any(gaps.values()) and not pending and junctions==len(JUNCTIONS)
    if 'roadRepair' in info and not complete:
        raise ValueError(f'Repaired roads differ from exported geometry: {gaps}, {junctions}, {pending}')
    return dict(covered=bool(complete),missingM=gaps,coveredJunctions=int(junctions),missingCrossings=pending)


def snapshot(assets,generated,layers):
    masks,stats,info=exported(assets,generated)
    roads=named_roads(layers,masks)
    features=facilities(layers,masks,generated)
    points=junctions(layers,masks)
    inventory=width_audit(layers,masks,info)
    report=dict(glbSha256=digest(assets/'Gwacheon.glb'),layers=stats,
        summary=summarise(layers,masks,roads,features,points),centrelineSegments=roads,
        roadsUsed=[i for i in inventory if i['decision']=='실폭도로 사용'],
        roadsIsolated=[i for i in inventory if i['decision']!='실폭도로 사용'],
        carriageways=footprint_audit(layers,masks),facilities=features,junctions=points,
        selectedGaps=repair_check(layers,masks,features,info))
    return masks,report


def maps(folder,key,title,masks,layers):
    import shutil
    import subprocess
    if not folder:
        return
    folder.mkdir(parents=True,exist_ok=True)
    for region,bounds in [('',BOUNDS),('-north',(197650,534860,199220,535500)),
                          ('-12ga',(198598,535016,199250,535500)),('-7',(197680,534674,198435,535500))]:
        filename=folder/(key+region+'.svg')
        draw_map(filename,title,masks,layers,bounds,MARKERS)
        if executable:=shutil.which('rsvg-convert'):
            subprocess.run([executable,'-w','1640',str(filename),'-o',str(filename.with_suffix('.png'))],check=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    history=parser.add_mutually_exclusive_group()
    history.add_argument('--before',type=Path,help='Earlier export with its generated/ snapshot')
    history.add_argument('--retain-comparison',type=Path,help='Keep an earlier comparison only if road geometry and diagnostics are unchanged')
    parser.add_argument('--assets',type=Path,default=ASSETS)
    parser.add_argument('--generated',type=Path,default=SRC)
    parser.add_argument('--output',type=Path,default=ROOT/'road-audit.json')
    parser.add_argument('--maps',type=Path,help='Optional SVG output directory')
    args=parser.parse_args()
    layers=official()
    current,report=snapshot(args.assets,args.generated,layers)
    contents=dict(crs='EPSG:5186',bounds=BOUNDS,origin=ORIGIN,sources=layers['sources'],
        notes=[
            '절대 평면 좌표는 동·북 순서의 m이며 도형은 검토 직사각형에서 잘랐다. 표기한 자료 기준일과 개별 레코드 날짜는 실제 조성일·개통일·현장 촬영일과 다를 수 있다.',
            '위치와 면적은 Blender에서 내보낸 비압축 GLB를 기준으로 삼았다. 삼각형별 정점 좌표를 지형 생성본과 float32 정밀도로 대조했다. 보완용 도로 형상을 생성하지 않는다.',
            '실폭 원본 98개 중 84개를 사용한 기준을 검토한다. 2021-09-01보다 오래되고 건물과 1㎡ 넘게 겹친 13건과 고속도로 덮개 1건은 원본 기준 분류를 보존한다.',
            '중심선 바깥 간극은 도로, 폭 보완, 덮개를 합친 면에 0.1m 허용차를 적용했다. 교차점은 중심선의 실제 교점으로 세며 고저차가 다른 도로도 포함될 수 있다.',
            '끝점 20m 안의 가장 가까운 중심선 점 사이의 현행 빈 구간을 잰다. 끝점 사이의 직선은 진단용이다. 면적 지표는 도로별 원본이 겹칠 수 있어 합계와 다를 수 있다.',
            '차도면은 도로부속물 차도면 레이어를 사용한다. 날짜 필드가 비었거나 택지 개발보다 이른 자료도 있다. 미반영 면적이 곧 실제 누락 면적임을 뜻하지 않는다.',
            '차로 줄무늬는 모형의 표시다. 공식 폭을 차로 수로 변환하지 않는다. 보도는 차도와 겹칠 수 있다. 덮개 면과 도로의 평면 교차만으로 교량의 높이와 통행 가능 여부를 판단할 수 없다.',
            '공식 횡단보도는 추가 횡단면 구역을 뺀 흰 줄의 투영이 원형 안에 0.1㎡를 초과하는지 확인했다. 추가 횡단면은 모형에서 추정한 위치별로 흰색·노란색을 따로 검사했다. Frame은 정지선, Concrete는 중앙분리대다.'
        ],current=report)
    maps(args.maps,'current','과천지식정보타운  ·  도로별 점검  /  현재 GLB',current,layers)
    if args.before:
        old,prior=snapshot(args.before,args.before/'generated',layers)
        maps(args.maps,'before','과천지식정보타운  ·  도로별 점검  /  보완 전 GLB',old,layers)
        contents['before']={k:prior[k] for k in ('glbSha256','summary','layers','selectedGaps')}
        contents['comparison']=compare_fields(old,current)
        prev={r['id']:r for r in prior['centrelineSegments']}
        for road in report['centrelineSegments']:
            road['priorMissingM']=prev[road['id']]['missingM']
    if args.retain_comparison:
        previous=json.loads(args.retain_comparison.read_text(encoding='utf-8'))
        existing=previous['current']
        prior={r['id']:r['priorMissingM'] for r in existing['centrelineSegments']}
        for road in report['centrelineSegments']:
            road['priorMissingM']=prior[road['id']]
        # Compare the complete published record including source digests,
        # measured coverage and per-layer vertex checks. Only the city file
        # digest may change for this mode of the audit.
        contents.update(before=previous['before'],comparison=previous['comparison'])
        existing['glbSha256']=report['glbSha256']
        if json.loads(json.dumps(contents,allow_nan=False))!=previous:
            parser.error('Road audit changed. Supply both exports with --before to recalculate the comparison.')
    args.output.write_text(json.dumps(contents,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print('GLB',report['glbSha256'],'layers',len(report['layers']))
    print('Centrelines',len(report['centrelineSegments']), 'covered / isolated',
          len(report['roadsUsed']),len(report['roadsIsolated']),'carriageways',len(report['carriageways']))
    print('Centreline gaps', report['summary']['centrelineGaps'])
    print('Crosswalks with dated road support absent from model',report['summary']['unpaintedDatedIDs'])
    mismatched=[n for n,v in report['layers'].items() if not v['sameFloat32Vertices']]
    if mismatched:
        raise ValueError('Generated terrain and GLB differ: '+str(mismatched))


if __name__=='__main__':
    main()

