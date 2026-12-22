"""Georeference, join and triangulate official Gwacheon polygons, all distances in metres."""
import csv
import hashlib
import io
import json
import zipfile
from collections import defaultdict
from pathlib import Path

import shapefile
import shapely as geo
from shapely.affinity import translate
from sky import aerial_links, panel_positions

origin = (198450, 534750)
bounds = (197600, 533950, 199300, 535500)
window = geo.box(*bounds)
out = Path('generated')
out.mkdir(exist_ok=True)
for line in Path('checksums.txt').read_text().splitlines():
    digest, path = line.split()
    if hashlib.sha256(Path(path).read_bytes()).hexdigest() != digest:
        raise ValueError(f'Unexpected source revision: {path}')


def records(code, layer):
    with zipfile.ZipFile(f'source/{code}.zip') as archive:
        files = {ext: io.BytesIO(archive.read(next(n for n in archive.namelist()
                 if n.endswith(f'{layer}.{ext.upper()}')))) for ext in ['shp','shx','dbf']}
    # Municipal SHP headers declare 0 words. Verify the last SHX entry before
    # restoring the length in memory. Leave the source ZIP untouched.
    import struct
    buf = files['shp'].getbuffer()
    if struct.unpack_from('>I',buf,24)[0]==0:
        start, words = struct.unpack_from('>II', files['shx'].getvalue(), -8)
        assert 2*(start + 4 + words)==len(buf)
        struct.pack_into('>I',buf,24,len(buf)//2)
    del buf
    with shapefile.Reader(**files, encoding='cp949', encodingErrors='replace') as sf:
        for item in sf.iterShapeRecords(bbox=bounds):
            geom = geo.geometry.shape(item.shape.__geo_interface__)
            if not geom.is_valid:
                geom = geo.make_valid(geom)
            if window.intersects(geom):
                yield item.record, geom


def polygons(g):
    if g.is_empty:
        return
    if g.geom_type == 'Polygon':
        yield g
    elif hasattr(g, 'geoms'):
        for part in g.geoms:
            yield from polygons(part)


meshes = []
def mesh(name, material, geom, height=0, level=0):
    vertices, faces, index = [], [], {}
    def vertex(pt, z):
        key = (*pt, z)
        if key not in index:
            index[key] = len(vertices)
            vertices.append(key)
        return index[key]

    local = translate(geom, -origin[0], -origin[1])
    for poly in polygons(geo.set_precision(local, 0.001)):
        poly = geo.orient_polygons(poly)
        triangles = geo.constrained_delaunay_triangles(poly)
        assert abs(sum(t.area for t in triangles.geoms) - poly.area) < 1e-4
        for tri in triangles.geoms:
            pts = list(geo.orient_polygons(tri).exterior.coords)[:3]
            faces.append([vertex(p, level + height) for p in pts])
            if height:
                faces.append([vertex(p, level) for p in reversed(pts)])
        if height:
            for ring in (poly.exterior, *poly.interiors):
                for a,b in zip(ring.coords, list(ring.coords)[1:]):
                    faces.append([vertex(a, level),vertex(b, level),vertex(b, height+level),vertex(a, height+level)])
    if vertices:
        meshes.append(dict(name=name, material=material, vertices=vertices, faces=faces))


details = json.loads(Path('source/structure.json').read_text())
references = json.loads(Path('references.json').read_text())
review = json.loads(Path('height-review.json').read_text())
reviewed = review['candidates']
if not review['applied'] or set(reviewed) != {'B_1952','B_494','B_13831'}:
    raise ValueError('Unexpected set of reviewed height links')
permits = json.loads(Path('permit-review.json').read_text())
links = permits['links']
if not permits['applied'] or set(links) != {'B_14272','B_14332'}:
    raise ValueError('Unexpected set of new construction approvals')
permit_plots = {v['register']['pnu'] for v in links.values()}
parcels_by_pnu = {r.PNU:g for r,g in records(15144894,'LP_PA_BBND') if r.PNU in permit_plots}
by_address = defaultdict(list)
by_lot = defaultdict(list)
with open('source/register.csv',encoding='utf-8') as source:
    for r in csv.DictReader(source):
        key = (r['street'], int(r['main'] or 0), int(r['sub'] or 0))
        by_address[key].append(r)
        by_lot[(r['dong'], int(r['lot'] or 0), int(r['lotSub'] or 0))].append(r)


def reviewed_title(b, key, rows):
    """Only the three independently reviewed polygons can use this join."""
    evidence = reviewed[key]
    expected, source = evidence['register'], evidence['gis']
    dong = b.EMD_CD + b.LI_CD
    pnu = f'{b.SIG_CD}{dong}{int(b.MNTN_YN)+1}{b.LNBR_MNNM:04d}{b.LNBR_SLNO:04d}'
    if (pnu != evidence['parcel']['pnu'] or
            (b.SIG_CD+b.RN_CD, b.BULD_MNNM, b.BULD_SLNO, b.BULD_NM_DC, b.GRO_FLO_CO) !=
            (source['roadCode'], source['main'], source['sub'], source['unit'], source['aboveGroundRaw'])):
        raise ValueError(f'GIS address or floors changed for {key}')

    # Wonmun 310 and the village hall have matching road numbers. The
    # four-storey title for 809-5 has no road number, so require a unique
    # parcel record with a blank road address. Never match by proximity.
    candidates = by_lot[(dong, b.LNBR_MNNM, b.LNBR_SLNO)]
    if expected['roadAddress']:
        candidates = [r for r in candidates if r in rows and r['unit']==b.BULD_NM_DC]
    elif rows or any(r['street'] or r['main'] or r['sub'] for r in candidates):
        raise ValueError(f'Recheck the missing road number for {key}')
    if len(candidates) != 1:
        raise ValueError(f'Expected a single reviewed title for {key}')
    row = candidates[0]
    if (row['id'] != expected['id'] or row['unit'] != expected['unit'] or
            int(row['floors']) != expected['floors'] or float(row['height']) != expected['heightM'] or
            (b.GRO_FLO_CO and b.GRO_FLO_CO != int(row['floors']))):
        raise ValueError(f'Register mismatch for {key}')
    return row


def approved_title(b, g, key, rows):
    """A construction-stage footprint may predate the final storey count."""
    link = links[key]
    source, title, city = link['gis'], link['register'], link['city']['record']
    dong = b.EMD_CD+b.LI_CD
    lot = (dong, b.LNBR_MNNM, b.LNBR_SLNO)
    pnu = f'{b.SIG_CD}{dong}{int(b.MNTN_YN)+1}{b.LNBR_MNNM:04d}{b.LNBR_SLNO:04d}'
    if (len(rows)!=1 or by_lot[lot]!=rows or pnu!=title['pnu'] or
            b.BD_MGT_SN!=source['buildingNo'] or not parcels_by_pnu[pnu].covers(g) or
            round(g.area,3)!=source['footprintAreaM2'] or
            [round(g.centroid.x,3),round(g.centroid.y,3)]!=source['centroid'] or
            (b.SIG_CD+b.RN_CD, b.BULD_MNNM, b.BULD_SLNO)!=
            (source['roadCode'], source['main'], source['sub'])):
        raise ValueError(f'Permit requires a unique matching footprint and title for {key}')
    if (b.GRO_FLO_CO!=source['mapFloors'] or b.GRO_FLO_CO!=1 or
            b.NTFC_DE!=source['noticeDate'] or b.OPERT_DE[:8]!=source['updated'] or
            city['work']!='신축' or not city['originalAddress'].endswith(f"{pnu[-8:-4]}-{pnu[-4:]}") or
            not city['permitDate']<=city['startDate']<=b.NTFC_DE<=b.OPERT_DE[:8]<city['approvedOn']):
        raise ValueError(f'Construction timeline or approved lot changed for {key}')
    row = rows[0]
    # The compact register CSV stores land area only. The reviewed record
    # retains the separate original title column 27 for building area.
    if (row['id']!=title['id'] or row['unit']!=title['unit'] or row['title']!=title['title'] or
            float(row['area'])!=title['lotAreaM2'] or city['lotAreaM2']!=title['lotAreaM2'] or
            city['buildingAreaM2']!=title['buildingAreaM2'] or
            int(row['floors'])!=title['floors'] or float(row['height'])!=title['heightM']):
        raise ValueError(f'Permit and register disagree for {key}')
    return row


def match(b, g):
    rows = by_address[('41290'+b.RN_CD, b.BULD_MNNM, b.BULD_SLNO)]
    key = f'B_{b.BUL_MAN_NO}'
    if key in reviewed:
        return reviewed_title(b, key, rows)
    if key in links:
        return approved_title(b, g, key, rows)
    if (b.BULD_NM or b.POS_BUL_NM) and not b.GRO_FLO_CO and len(rows)>1 and all(
            r['title']==(b.BULD_NM or b.POS_BUL_NM) and r['height']==rows[0]['height'] and float(r['height'] or 0)>0 for r in rows):
        return dict(rows[0],id=','.join(r['id'] for r in rows),
                    units=[dict(unit=r['unit'], floors=int(r['floors']),height=float(r['height'])) for r in rows])
    if not b.GRO_FLO_CO:
        # One building at the address and a unique positive title record.
        if b.BUL_MAN_NO in (3171,14351) and len(rows)==1:
            return rows[0]
        return None
    # Both wings have identical heights, storey counts, and an identical roof type.
    if b.BUL_MAN_NO in (9853,9854) and len(rows)==2 and len({(r['height'],r['floors']) for r in rows})==1:
        return dict(rows[0],id=','.join(r['id'] for r in rows))
    candidates = [r for r in rows if int(r['floors'] or 0) == b.GRO_FLO_CO]
    unit = b.BULD_NM_DC.replace(' ','').lower()
    exact = [r for r in candidates if unit and r['unit'].replace(' ','').lower() == unit]
    if len(exact)==1:
        return exact[0]
    if len(candidates)==1 and (not unit or not candidates[0]['unit'] or len(rows)==1):
        return candidates[0]
    return None


segments = list(records(15145144,'TL_SPRD_MANAGE'))
with zipfile.ZipFile('source/15145144.zip') as archive:
    streets = {r.RN_CD:r.RN for r in shapefile.Reader(
        dbf=io.BytesIO(archive.read('TL_SPRD_MANAGE.DBF')),encoding='cp949',encodingErrors='replace').iterRecords()}
buildings = {}
footprints = []
for b,g in records(15146680,'TL_SPBD_BULD'):
    if not window.covers(g.centroid):
        continue  # Keep the complete footprint, even along the study window.
    key = f'B_{b.BUL_MAN_NO}'
    assert key not in buildings
    row = match(b, g)
    h = float(row['height'] or 0) if row else 0
    assert 0 <= h < 300
    number = str(b.BULD_MNNM) + (f'-{b.BULD_SLNO}' if b.BULD_SLNO else '')
    address = streets.get(b.RN_CD, b.RN_CD)+' '+number
    label = b.BULD_NM or b.POS_BUL_NM or address
    if '�' in label or label=='.':
        label = (row and row['title']) or address
    unit = b.BULD_NM_DC
    buildings[key] = dict(name=label, unit=unit if unit != label else '', address=address,
        units=row.get('units',[]) if row else [], floors=b.GRO_FLO_CO or None, height=h or None, register=row['id'] if row else None,
        centroid=[round(g.centroid.x,3),round(g.centroid.y,3)], area=round(g.area,3))
    attrs = buildings[key]
    if key in links:
        attrs['mapFloors'] = b.GRO_FLO_CO
        attrs['floors'] = int(row['floors'])
        attrs['approvalDate'] = links[key]['city']['record']['approvedOn']
    if row and not attrs['floors'] and not attrs['units']:
        attrs['floors']=int(row['floors']) or None
        if label==address and row['title']:
            attrs['name']=row['title']
    attrs['maps']=aerial_links(attrs['centroid'])
    attrs['bdType']=b.BDTYP_CD
    attrs['reference']=references.get(attrs['name'])
    attrs['titles']=[details[i] for i in row['id'].split(',')] if row else []
    roof=' '.join(t['roofDetail']+' '+t['roof'] for t in attrs['titles'])
    attrs['pitched']=bool(h and (key in ('B_12812','B_12813','B_13152') or
                          any(s in roof for s in ('경사','박공','기와','와가','싱글','슁글'))))
    footprints.append(g)
    mesh(key, 'Building' if h else 'Footprint', g, h)

for key, link in links.items():
    used = [k for k,b in buildings.items() if link['register']['id'] in (b['register'] or '').split(',')]
    if used != [key]:
        raise ValueError(f'Expected one footprint for the approved title of {key}')

solid = geo.union_all(footprints)
roads, conflicts = [], []
for r,g in records(15145195,'TL_SPRD_RW'):
    g = g.intersection(window)
    overlap = g.intersection(solid).area
    # Isolate the grade-separated expressway and conflicting pre-development road records.
    if r.RW_SN == 581:
        expressway=g
    if r.RW_SN == 581 or (overlap > 1 and r.OPERT_DE[:8] < '20210901'):
        conflicts.append(dict(id=r.RW_SN, date=r.OPERT_DE[:8], overlap=round(overlap,2)))
        continue
    roads.append(g)
road = geo.union_all(roads).difference(solid)
# Keep the terrain fitting input independent of later road resurfacing.
(out/'terrain-roads.wkb').write_bytes(translate(road,-origin[0],-origin[1]).wkb)
base_road=road
# Independently switchable fill, using each named segment's own published width.
fills = []
for r,line in segments:
    if r.RN.startswith('과천대로') and r.ROAD_BT > 0 and line.difference(road).intersection(window).length > 5:
        fills.append(line.buffer(r.ROAD_BT/2, cap_style='flat').intersection(window))
extra = geo.union_all(fills).difference(road).difference(solid)
from road_repair import repair
from river_plan import bands
addition,roadRepair=repair(records,road,extra,solid,window,segments)
road=road.union(addition)
mesh('Roads','Road',road,level=-.03)
mesh('RoadWidths','Width',extra,level=-.03)
water,channel,riverSurfaces=bands(window,solid)
mesh('Water','Water',water,level=-.08)
(out/'river-corridor.wkb').write_bytes(translate(channel,-origin[0],-origin[1]).wkb)
(out/'river-bridges.wkb').write_bytes(translate(road.union(extra).union(expressway),-origin[0],-origin[1]).wkb)
cover = geo.union_all([solid,road,extra,channel])
parcels = defaultdict(list)
for r,g in records(15144894,'LP_PA_BBND'):
    kind = {'공':'Park','임':'Forest'}.get(r.JIBUN[-1:])
    if kind:
        parcels[kind].append(g.intersection(window))
for kind,parts in sorted(parcels.items()):
    area = geo.union_all(parts).difference(cover)
    mesh(kind,kind,area,level=-0.08)
    cover = cover.union(area)
mesh('Ground','Ground',window,level=-0.15)
meta = dict(crs='EPSG:5186',origin=origin, bounds=bounds, buildings=buildings,
            roadReview=conflicts, roadRepair=roadRepair, roadRecords=len(roads),widthSegments=len(fills))
for path,data in [('meshes',meshes),('map',meta)]:
    (out/f'{path}.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')))
print(len(buildings),'footprints,',sum(bool(b['height']) for b in buildings.values()),'heights')
print(len(roads),'road records,',len(conflicts),'isolated,',len(fills),'width supplements')
print('Unmatched high rises:', [(b['name'],b['unit'],b['floors']) for b in buildings.values() if (b['floors'] or 0)>8 and not b['height']])

from street import landscape
roofs = [[],[],[]]
for shape,(key,building) in zip(footprints,buildings.items()):
    if building['height'] and not building['pitched']:
        roofs[0 if building['height']>30 else 1 if building['area']>200 else 2].append((key,shape,building['height']))
base_count=len(meshes)
details = landscape(records, mesh, polygons, origin, window, solid, road, extra, segments, parcels, roofs,
                    channel,base_road.union(extra))
for mat,surface in riverSurfaces.items():
    mesh('River_'+mat,mat,surface,level=-.103)
details['panels']={k:sites for k,p in zip(buildings,footprints) if (sites:=panel_positions(k,p,origin))}
# Elevated covered stretch, symbolized only in plan. Route comes from the
# published road polygon, with no guessed bridge elevation.
mesh('Highway_Cover','Cover',expressway.difference(solid),level=.035)
mesh('Highway_Edge','Alu',expressway.difference(expressway.buffer(-1)).difference(solid),level=.055)
details['overlays']=meshes[base_count:]
(out/'street.json').write_text(json.dumps(details,separators=(',',':')))
print('Street overlays:',{k:len(v) for k,v in details.items()})
