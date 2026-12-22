# /// script
# requires-python = ">=3.12,<3.14"
# dependencies = ["pyshp>=3", "numpy", "scipy", "rasterio", "pyproj", "shapely>=2.1"]
# ///
"""Read-only elevation checks along the 1591 map axis and the J104 trial.

    uv run galhyeon_heights.py --raw-dir /path/to/downloads --output /tmp/profile.json

Without --raw-dir only the local extracts and map are checked. The optional
folder contains cop.tif, 15129913.zip, 15129902.zip, 15067637.data (CSV) and
skadi.hgt.gz. No position in this report is an as-built bridge station.
"""

import argparse
import csv
import gzip
import io
import json
import struct
import zipfile
from pathlib import Path

import numpy as np
import shapefile
import shapely as sh
import terrain
from pyproj import Transformer
from road_audit import ORIGIN, ROOT, digest, load, records

RAW = {
    '15129902.zip': '92f0bf5338faafe8d7bb208f8275fa1af28029653d735a786cb3c5ed005aec24',
    '15067637.data': '10e46e3c749e91c4aa6a9de41dff1d724b09dd355cd9c90e63c7f4181e62fe3e',
    'skadi.hgt.gz': '50823f56c5b9574cd61d52ea1122a1377b922eb4ea568aff6da93b4e57dc59c8',
    **{n: v[2] for n, v in terrain.SOURCES.items()},
}
SKADI = 'https://elevation-tiles-prod.s3.amazonaws.com/skadi/N37/N37E126.hgt.gz'
TO_GEO = Transformer.from_crs(5186, 4326, always_xy=True)


def check(test, name):
    if not test:
        raise ValueError(name)


def num(v):
    return round(float(v), 4)


def coords(p):
    return np.round(p, 4).tolist()


def sample(grid, p):
    return num(terrain.sample(grid, *(np.asarray(p) - ORIGIN)))


def zip_inventory(path):
    """Read SHP geometry dimensions separately from structure height attributes."""
    shapes = {}
    with zipfile.ZipFile(path) as z:
        for p in z.namelist():
            if not p.lower().endswith('.shp'):
                continue
            with z.open(p) as f:
                code = struct.unpack_from('<I', f.read(36), 32)[0]
            check(code in (1, 3, 5), f'Recheck Z coordinates in {p}')
            shapes[Path(p).stem] = code
    return {'sha256': digest(path), 'shpTypeByLayer': shapes}


def from_zip(path, layer):
    with zipfile.ZipFile(path) as z:
        files = {
            ext: io.BytesIO(
                z.read(
                    next(n for n in z.namelist() if Path(n).name.upper() == layer + '.' + ext.upper())
                )
            )
            for ext in ('shp', 'shx', 'dbf')
        }
    buf = files['shp'].getbuffer()
    if struct.unpack_from('>I', buf, 24)[0] == 0:
        start, count = struct.unpack_from('>II', files['shx'].getvalue(), -8)
        check(2 * (start + count + 4) == len(buf), 'SHP length')
        struct.pack_into('>I', buf, 24, len(buf) // 2)
    with shapefile.Reader(**files, encoding='cp949', encodingErrors='replace') as shp:
        for rec in shp.iterShapeRecords():
            yield rec.record, sh.geometry.shape(rec.shape.__geo_interface__)


def controls(src, grid, axis, j104):
    result = []
    for fid, x, y, h, date in src['controls']:
        used = terrain.X.min() <= x < terrain.X.max() and terrain.Y.min() <= y < terrain.Y.max()
        p = sh.Point(x + ORIGIN[0], y + ORIGIN[1])
        fitted = sample(grid, p.coords[0]) if used else None
        result.append(
            {
                'id': fid,
                'xy': coords(p.coords[0]),
                'observedM': num(h),
                'obsYmd': date,
                'usedForFit': bool(used),
                'distanceToJ104M': num(p.distance(j104)),
                'distanceToMapAxisM': num(p.distance(axis)),
                'axisStationM': num(axis.project(p)),
                'modelMinusControlM': num(fitted - h) if used else None,
            }
        )
    return sorted(result, key=lambda v: v['distanceToJ104M'])


def raw_data(folder, src, axis, j104):
    import rasterio
    from scipy.ndimage import map_coordinates

    for name, sha in RAW.items():
        check(digest(folder / name) == sha, name + ' version mismatch')
    with rasterio.open(folder / 'cop.tif') as f:
        transform = ~f.transform
        raw = f.read(1)
        check(f.crs.to_epsg() == 4326 and raw.shape == (3600, 3600), 'Copernicus georeferencing')
    i, j = transform * TO_GEO.transform(terrain.X + ORIGIN[0], terrain.Y + ORIGIN[1])
    matrix = map_coordinates(raw, [j - 0.5, i - 0.5], order=1)
    check(np.array_equal(np.rint(matrix * 100), src['dsmCM']), 'Original terrain extract mismatch')
    with gzip.open(folder / 'skadi.hgt.gz') as stream:
        skadi = np.frombuffer(stream.read(), dtype='>i2').reshape((3601, 3601))

    def raster(xy):
        lon, lat = TO_GEO.transform(*xy)
        x, y = transform * (lon, lat)
        dsm = map_coordinates(raw, [[y - 0.5], [x - 0.5]], order=1)[0]
        # HGT samples sit on posts, including the upper and lower tile borders.
        hgt = map_coordinates(
            skadi, [[3600 * (38 - lat)], [3600 * (lon - 126)]], order=1, output=np.float64
        )[0]
        check(0 < dsm < 250 and 0 < hgt < 250, 'Invalid elevation raster samples')
        return {'copernicusSurfaceM': num(dsm), 'skadiSurfaceM': num(hgt)}

    marks = list(from_zip(folder / '15129913.zip', 'ETL_RGCP_PS'))
    measured = [(r, p) for r, p in marks if r.BSE_HGT]
    cp, point = min(measured, key=lambda rp: rp[1].distance(j104))
    archive = {r.FTR_IDN: (r, p) for r, p in measured}
    for fid, x, y, h, date in src['controls']:
        r, p = archive[fid]
        check(
            np.allclose([p.x, p.y, r.BSE_HGT], [x + ORIGIN[0], y + ORIGIN[1], h], atol=0.0001, rtol=0)
            and str(r.OBS_YMD) == date,
            'Changed control ' + str(fid),
        )
    nearest = {}
    for layer in ('RDL_EVRD_AS', 'RDL_BRDG_AS', 'RDL_CROS_PS', 'RDL_TRNL_AS', 'RDL_UGRD_AS'):
        items = list(from_zip(folder / '15129902.zip', layer))
        r, p = min(items, key=lambda rp: rp[1].distance(j104))
        nearest[layer] = {
            'count': len(items),
            'closestID': r.FTR_IDN,
            'minJ104M': num(p.distance(j104)),
            'minAxisM': num(min(g.distance(axis) for _, g in items)),
            'within25mOfAxis': sum(g.distance(axis) <= 25 for _, g in items),
        }
    # Map sheet numbering follows a quarter-degree block subdivided 10 x 10.
    # Cross-check against each record's raw central-belt bounding rectangle.
    lon, lat = TO_GEO.transform(j104.x, j104.y)
    sheet = int((37.50 - lat) / 0.025) * 10 + int((lon - 126.75) / 0.025) + 1
    check(sheet == 40, 'Review 1:5000 sheet identification')
    entries = []
    with (folder / '15067637.data').open(encoding='cp949') as f:
        for row in csv.DictReader(f):
            if row['도엽번호5000'] != '37612040':
                continue
            rect = [
                float(row['원시' + corner + '의평면' + coord + '좌표'])
                for corner in ('좌하단', '우상단')
                for coord in 'XY'
            ]
            entries.append(
                {
                    'sheet': row['도엽명5000'],
                    'source': row['원시자료획득방법'],
                    'year': int(row['원시자료제작년도']),
                    'grid': row['격자간격'].strip(),
                    'heightReference': row['표고기준'],
                    'boundsAsListed': rect,
                    'matchesOldCentralBeltXY': bool(
                        sh.box(*rect).covers(sh.Point(j104.x, j104.y - 100000))
                    ),
                }
            )
    check(len(entries) == 4 and max(e['year'] for e in entries) == 2009, 'Recheck catalogue revision')
    return raster, {
        'checkedSha256': RAW,
        'verifiedCopernicusGridValues': matrix.size,
        'municipalMarks': {
            'records': len(marks),
            'nonzeroBseHgt': len(measured),
            'closestId': cp.FTR_IDN,
            'closestName': cp.BSE_NAM,
            'nearestAxisDistanceM': num(min(v.distance(axis) for _, v in measured)),
            'distanceToJ104M': num(point.distance(j104)),
            'controlsWithin80mOfJ104': sum(p.distance(j104) <= 80 for _, p in measured),
        },
        'facilitiesByLayer': nearest,
        'roadsArchive': zip_inventory(folder / '15129902.zip'),
        'demSheetCatalogue': sorted(entries, key=lambda r: r['year']),
        'caution': '도엽명과 중부원점 북거리가 10만m 작은 옛 좌표 외곽을 함께 대조했다. 원시 지리좌표계 코드와 측량 변환은 확정하지 않았고 개별 표고를 도엽 기록에서 읽지 않았다.',
    }


def height_layers(tr):
    """Index the actual draped triangles. Do not merge the cover and ground road."""
    groups = {}
    for name in (
        'Ground',
        'Roads',
        'RoadWidths',
        'Road_Paving',
        'Width_Paving',
        'Garden_Walk',
        'River_Walk',
        'Water',
        'Highway_Cover',
        'Highway_Alu',
    ):
        if name not in tr['layers']:
            continue
        pts, faces = tr['layers'][name]
        if not faces:
            continue
        triangles = np.asarray(pts)[faces]
        geom = sh.polygons(triangles[:, :, :2])
        ok = sh.area(geom) > 1.0e-9
        groups[name] = (sh.STRtree(geom[ok]), triangles[ok])

    def query(xy):
        xy = np.asarray(xy) - ORIGIN
        result = {}
        for name, (tree, tri) in groups.items():
            heights = []
            for idx in tree.query(sh.Point(xy), predicate='intersects'):
                a, b, c = tri[idx]
                u, v = np.linalg.solve(np.column_stack([b - a, c - a])[:2], xy - a[:2])
                heights.append(a[2] + u * (b[2] - a[2]) + v * (c[2] - a[2]))
            if heights:
                result[name] = num(max(heights) + terrain.DATUM)
        return result

    return query


def rebuild(src, stored):
    meshes = load(ROOT / 'generated/meshes.json')
    late = set(load(ROOT / 'height-review.json')['candidates']) | set(
        load(ROOT / 'permit-review.json')['links']
    )
    buildings = {
        m['name']: terrain.solid(m)
        for m in meshes
        if m['material'] == 'Building' and m['name'] not in late
    }
    roads = sh.from_wkb((ROOT / 'generated/terrain-roads.wkb').read_bytes())
    grid, count = terrain.grade(src, buildings, roads)
    meta = load(ROOT / 'generated/map.json')
    center = np.subtract(meta['buildings']['B_12292']['centroid'], ORIGIN)
    terrain.fit_urbanhub_frontage(grid, next(m for m in meshes if m['name'] == 'B_12292'), center)
    check(np.array_equal(grid, stored), 'Source grade did not reproduce stored grid')
    return {
        'footprints': len(buildings),
        'controlCount': count,
        'vertices': grid.size,
        'gridExact': True,
    }


def analyse(folder=None):
    src = load(ROOT / 'source/terrain.json')
    tr = load(ROOT / 'generated/terrain.json')
    study = load(ROOT / 'galhyeon-span-fit.json')
    ref = load(ROOT / 'highway-review.json')
    register = load(ROOT / 'galhyeon-viaduct-sources.json')['bridgeRegister']['commonRecord']
    check(src['sources'] == terrain.SOURCES and tr['meta']['estimated'], 'Changed grid source')
    check(
        tuple(study['origin']) == ORIGIN and tr['meta']['datumM'] == terrain.DATUM == 55, 'Wrong origin'
    )
    check(
        src['step'] == tr['step'] == 10 and tr['origin'] == src['origin'] == [-870, -820],
        'Grid georeference',
    )
    check(study['inputs']['terrain.json'] == digest(ROOT / 'generated/terrain.json'), 'Stale J104 study')
    layers = height_layers(tr)
    axis = next(g for r, g in records(15145144, 'TL_SPRD_MANAGE') if r.RDS_MAN_NO == 1591)
    road = next(g for r, g in records(15145144, 'TL_SPRD_MANAGE') if r.RDS_MAN_NO == 199)
    j104 = axis.intersection(road)
    check(
        j104.distance(sh.Point(study['J104XY'])) < 0.002 and axis.coords[0][0] < axis.coords[-1][0],
        'Axis correspondence',
    )
    dsm = np.array(src['dsmCM']) / 100.0
    stored = np.asarray(tr['grid'])
    grid = stored + terrain.DATUM
    check(grid.shape == dsm.shape == (160, 175), 'Sample dimensions')
    controls_used = controls(src, grid, axis, j104)
    check(sum(c['usedForFit'] for c in controls_used) == tr['meta']['controlCount'], 'Control mismatch')
    if folder:
        raster, external = raw_data(folder, src, axis, j104)
        external['rebuild'] = rebuild(src, stored)
    else:
        raster, external = lambda xy: {}, None

    def station(xy):
        point = sh.Point(xy)
        return dict(
            xy=coords(xy),
            lonLat=np.round(TO_GEO.transform(*xy), 8).tolist(),
            distanceFromNWm=num(axis.project(point)),
            axisOffsetM=num(axis.distance(point)),
            archivedDsmM=sample(dsm, xy),
            gridM=sample(grid, xy),
            layerLevelsM=layers(xy),
            **raster(xy),
        )

    profile = [
        station(axis.interpolate(float(d)).coords[0])
        for d in [*range(0, int(axis.length), 25), axis.length]
    ]
    crossings = {}
    named = {r.RDS_MAN_NO: g for r, g in records(15145144, 'TL_SPRD_MANAGE')}
    for cross in ref['intersections']:
        point = axis.intersection(named[cross['otherRoadId']])
        check(
            point.geom_type == 'Point' and point.distance(sh.Point(cross['xy'])) < 0.002,
            'Junction check',
        )
        crossings[cross['id']] = station(point.coords[0])
    delta = crossings['J104']['layerLevelsM']
    check(abs(delta['Highway_Cover'] - delta['Roads'] - 0.065) < 0.001, 'Map overlay offset changed')
    road_sample = [
        dict(offsetM=d, **station(road.interpolate(road.project(j104) + d).coords[0]))
        for d in range(-48, 49, 8)
    ]
    views = load(ROOT / 'galhyeon-viewpoints.json')
    junction = next(j for j in views['junctions'] if j['id'] == 'J104')
    cameras = {
        r['panoId']: station(r['redirectXY'])
        for r in junction['kakao']
        if r['panoId'] in ('1211729099', '1211729113', '1211808450', '1211728507')
    }
    piers = {
        key: station(xy)
        for key, xy in zip(study['sample']['columns'], study['estimatedPierXY'], strict=True)
    }
    fit = study['lowerHeightFit']
    crest = num(fit['modelCrownZ'] + terrain.DATUM)
    zoning = {}
    for label, code in [
        ('roadNames', 15145144),
        ('roadAreas', 15145195),
        ('parcels', 15144894),
        ('streetFacilities', 15129912),
    ]:
        item = zip_inventory(ROOT / 'source' / f'{code}.zip')
        check(item['sha256'] == ref['sourceFiles'][label]['zipSha256'], 'Municipal source changed')
        zoning[str(code)] = dict(**item, url=ref['sourceFiles'][label]['url'])
    return {
        'asOf': '2026-12-16',
        'applied': False,
        'verifiedGroundBelowBridge': None,
        'verifiedDeckElevation': None,
        'scope': '갈현고가교 J104와 시 도로구간 1591 주변의 표고 근거 및 모형값 비교다. 실제 교대와 경간별 위치, 상판과 하부 도로의 준공 표고는 확인하지 못했다.',
        'decision': '기존 지형과 별도 경간 모형의 높이는 추정으로 유지한다. 수치표면모형의 고도를 교면·접속도로·주택 기단으로 이관하지 않는다. 현재 자료로 상부와 하부를 각각 관측한 종단선을 만들 수 없다.',
        'coordinates': {
            'crs': 'EPSG:5186',
            'origin': [*ORIGIN, terrain.DATUM],
            'order': '동·북·상(m)',
            'basis': 'xy는 원점이 더해진 투영좌표, lonLat는 EPSG:4326 경도·위도다. gridM과 layerLevelsM은 모델 Z에 55m를 더한 비교값이다. 55m는 수직 원점으로 측량 기준면 변환이 아니다.',
            'stations': '북서쪽에서 시작한 1591 도로명 구간의 투영거리다. 교량 설계 측점이 아니다. 좌표와 수치를 반올림해 기록했으며 소수 자릿수는 측량 정밀도를 나타내지 않는다.',
        },
        'localInputs': {
            name: digest(ROOT / name)
            for name in (
                'source/terrain.json',
                'generated/terrain.json',
                'generated/terrain-roads.wkb',
                'generated/meshes.json',
                'terrain.py',
                'galhyeon-span-fit.json',
                'galhyeon-viewpoints.json',
                'galhyeon-viaduct-sources.json',
                'highway-review.json',
            )
        },
        'municipalLayers': zoning,
        'municipalNote': 'SHP 1·3·5는 각각 2차원 점·선·면이다. 4개 ZIP 모두 도형의 Z가 없고 시설물 높이와 제한높이 등의 속성은 지반·교면의 절대 표고가 아니다.',
        'localGrid': {
            'sourceResolutionM': tr['meta']['sourceResolutionM'],
            'stepM': tr['step'],
            'controlCount': tr['meta']['controlCount'],
            'controls': controls_used,
            'sourceAttribution': src['notice'],
            'methods': [
                '원래 Copernicus 1초각 표면을 좌표변환한 10m 간격 위치에서 이중선형 보간하고 cm 단위로 반올림했다. 기하 해상도가 10m로 좋아진 것은 아니다.',
                '건물·도로 주변은 13칸의 20백분위와 표준편차 5칸의 가우시안, 산지는 5칸의 35백분위와 2칸 가우시안으로 혼합한다. 개발지의 경계를 20m 확장하고 3칸으로 평활한다.',
                '표고가 있는 과천시 기준점 추출 9개 중 격자 내 8개로 115m 커널의 잔차 보정을 수행한 뒤 건물 주변 15m까지 바닥을 평탄화한다. 같은 기준점에 대한 잔차는 독립 정확도 검증값이 아니다.',
                '주어진 좌표의 실제 삼각면 높이를 레이어별로 계산한다. Ground, Roads, Highway_Cover의 표시 오프셋은 도로의 물리적 고저차가 아니다.',
            ],
        },
        'sampleNote': 'archivedDsmM은 원래 표면을 10m 격자로 먼저 보간하고 cm 단위로 반올림한 배열의 삼각 보간이다. copernicusSurfaceM과 skadiSurfaceM은 해당 원본 각도 격자의 네 이웃값으로 직접 이중선형 보간했다. gridM은 지표 보정 후 값이다. 어느 열도 현장 측량값으로 간주하지 않는다.',
        'trialJ104': {
            'assumedCrownM': crest,
            'groundRoadModelM': delta['Roads'],
            'mapCoverMinusRoadM': num(delta['Highway_Cover'] - delta['Roads']),
            'crownMinusMappedRoadM': num(crest - delta['Roads']),
            'registerMaxHeightM': register['maxDeckTopToGroundOrWaterM'],
            'singleViewImpliedCrownM': [num(v + 55) for v in fit['inferredCrownZ']],
            'note': '조서의 교고는 바닥판 최상면부터 지표 또는 수면까지의 최대 수직거리다. 현재 한 경간의 포장 상단과 모델 도로면의 차이가 이를 크게 초과한다. 사진의 지주 머리·바닥 추정, 상부구조 두께, 촬영점 및 기존 지형을 재대조해야 한다. 임의로 7m를 지형에 더해 교면으로 쓰지 않는다.',
            'pierSamples': piers,
            'observationGround': cameras,
            'cameraNote': '촬영점 수평좌표에 해당하는 모델 지표다. 촬영 장비의 렌즈 높이가 아니다.',
            'road199Profile': road_sample,
            'road199Note': 'J104 직교 투영에서 과천대로 199의 원본 진행 방향을 따라 8m마다 ±48m를 표본화했다.',
        },
        'crossings': crossings,
        'axis1591Profile': profile,
        'axis1591Note': '조서상 교장은 530m다. 시점과 종점이 미확인이라 더 긴 지도 선형 전체를 배경 지형 검토용으로 25m마다 표본화했다.',
        'externalRawChecks': external,
        'publicSources': public_sources(),
        'next': [
            '현장 좌표계와 수직 기준을 명시한 준공 종단면도, 교대 및 교각 일람표, 과천대로 횡단 실측 표고를 먼저 확보한다.',
            '정밀도로지도에서 상하부의 별도 3차원 도로 링크와 기준 좌표를 확인한다. 방음터널 외피와 상판을 구별하고, 차폐된 하부 노면은 별도의 지상 측량점으로 검증한다.',
        ],
    }


def public_sources():
    return [
        {
            'source': '경기도 과천시 도시기준점',
            'url': terrain.SOURCES['15129913.zip'][1],
            'date': '2026-06-25',
            'limits': 'BSE_HGT 좌표를 확인했다. 기준점 표고는 교량 위쪽 및 아래쪽 차도 표고를 한 쌍으로 측정한 자료가 아니다.',
        },
        {
            'source': '경기도 과천시 도로시설물',
            'url': 'https://www.data.go.kr/data/15129902/fileData.do',
            'limits': '추가 ZIP의 고가도로 및 교량 도형은 1591 선형 인근 25m 이내에 없다. 다른 교량의 속성은 이식하지 않았다.',
        },
        {
            'source': 'Copernicus GLO-30 DSM',
            'url': terrain.SOURCES['cop.tif'][1],
            'date': '2022-05-09 원본 목록 기준',
            'description': 'https://documentation.dataspace.copernicus.eu/Data/Others/CCM.html',
            'verticalReference': 'https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Data/DEM.html',
            'limits': 'EGM2008 기준의 표면 고도로 수목과 시설물이 포함될 수 있다. 원본 타일의 각도 격자와 로컬 보정값을 구분한다. 개별 지점 촬영일은 확인하지 못했다.',
        },
        {
            'source': 'Mapzen Terrain Tiles, Skadi N37E126',
            'url': SKADI,
            'description': 'https://registry.opendata.aws/terrain-tiles/',
            'attribution': 'https://github.com/tilezen/joerd/blob/master/docs/attribution.md',
            'limits': '1초각 공개 HGT를 별도 비교했다. 시점·기준면·기초 자료의 공통 여부를 개별 셀에서 검증하지 못했다. 두 자료의 차이로 차도와 상판의 높이차를 추정하지 않는다.',
        },
        {
            'source': '국토지리정보원 수치표고성과내역',
            'sheet': '37612040',
            'url': 'https://www.data.go.kr/data/15067637/fileData.do',
            'date': '2023-11-07',
            'limits': '배포 CSV는 도엽별 자료 목록이다. 안양040의 1m 수치 격자 기록은 2006·2009년으로 교량 조서의 2017년 준공 전이다. 개별 관측점이나 LAS를 제공하지 않는다.',
        },
        {
            'source': '국토지리정보원 정밀도로지도',
            'url': 'https://www.data.go.kr/data/15059912/fileData.do',
            'date': '2025-04-30',
            'download': 'https://map.ngii.go.kr/ms/map/NlipMap.do?tabGb=total',
            'pageSha256': '31176e4b305b0253eedc7e0c3e687942e09d12e5f7c2e583808e28689c7338e6',
            'limits': '도로·시설물의 3차원 자료 후보로 안내에는 별도 대용량 전송 프로그램이 명시돼 있다. 플랫폼 직접 요청은 HTTP 400을 반환해 해당 도로의 파일·촬영일·수직기준·상하부 좌표를 확인하지 못했다.',
        },
        {
            'source': 'OpenTopography 점군 목록',
            'url': 'https://portal.opentopography.org/API/otCatalog?minx=126.972&miny=37.405&maxx=126.99&maxy=37.42&productFormat=PointCloud&detail=true&outputFormat=json',
            'responseSha256': 'd7cad3eefe722ce0177560ac2befb81838a877f93b8856a9e6143157e19616a2',
            'limits': '조회창 내 PointCloud 응답의 Datasets 배열이 비어 있었다. 다른 기관의 LAS 자료 유무를 판정하지 않는다.',
        },
        {
            'source': 'NASA CMR ICESat-2 ATL03 v007',
            'url': 'https://cmr.earthdata.nasa.gov/search/granules.json?short_name=ATL03&version=007&bounding_box=126.977,37.407,126.984,37.413&page_size=10',
            'limits': '관측 궤적의 광역 검색 목록만 조회했다. 검색창과 자료 외곽이 겹쳐도 개별 광자가 교량을 관측했다는 증거는 없어 표고에 반영하지 않았다.',
        },
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw-dir', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    report = analyse(args.raw_dir)
    args.output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8'
    )
    print('J104', report['crossings']['J104'])


if __name__ == '__main__':
    main()
