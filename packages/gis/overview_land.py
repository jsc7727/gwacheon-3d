"""Build or verify the north-up cadastral tone mask for the web overview.

From the root, run packages/gis/.venv/bin/python -B packages/gis/overview_land.py [--check].
This is a categorical image, not a colour texture or an observed land cover survey.
"""
import argparse
from collections import Counter
import hashlib
import json
import struct
import warnings
import zlib

import numpy as np
import shapefile
import shapely as sh
from shapely.affinity import translate

from road_audit import ROOT, SRC, ORIGIN, BOUNDS, DATES
from survey import layers
from walk import polygon

SIZE = 1024
STEP = 2
HALF = SIZE * STEP // 2
CLASSES = {'대': 80, '전': 160, '답': 160, '공': 210, '임': 255}
LABELS = {0: '미분류·범위 밖·보호 영역', 80: '대지', 160: '전·답',
          210: '지적 공원 또는 LH 계획 공원·녹지', 255: '임야'}
PNG = ROOT.parents[1]/'apps/web/overview-land.png'
REPORT = ROOT/'overview-land.json'
X = np.arange(-HALF + STEP/2, HALF, STEP)
Y = -X
# Half the diagonal of a texel, rounded out. 32 segments per quadrant keep
# the inscribed polygon's minimum radius above sqrt(2) for 2 m texels.
CLEARANCE = 1.42


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(pixels):
    """Lossless, single-channel 8-bit PNG, no gamma or palette metadata."""
    def chunk(kind, data):
        return (struct.pack('>I', len(data)) + kind + data
                + struct.pack('>I', zlib.crc32(kind + data)))
    header = struct.pack('>IIBBBBB', SIZE, SIZE, 8, 0, 0, 0, 0)
    rows = b''.join(b'\x00' + row.tobytes() for row in pixels)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', header)
            + chunk(b'IDAT', zlib.compress(rows, 9)) + chunk(b'IEND', b''))


def features(code, layer, extent):
    """Read only the terrain extent, including the 20 m outer collar."""
    world = translate(extent, *ORIGIN)
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', shapefile.PossiblyCorruptFileHeader)
        with layers(code, layer) as reader:
            for item in reader.iterShapeRecords(bbox=world.bounds):
                geom = sh.geometry.shape(item.shape.__geo_interface__)
                if not geom.is_valid:
                    geom = sh.make_valid(geom)
                if geom.intersects(world):
                    yield item.record, translate(geom.intersection(world), -ORIGIN[0], -ORIGIN[1])


def raster(geom):
    sh.prepare(geom)
    return sh.intersects_xy(geom, X[None,:], Y[:,None])


def build():
    refs = {p: h for h, p in (line.split() for line in (ROOT/'checksums.txt').read_text().splitlines())}
    sources = []
    for code in (15144894, 15146680, 15145195, 15145144, 15129912):
        path = f'source/{code}.zip'
        digest = sha((ROOT/path).read_bytes())
        if digest != refs[path]:
            raise ValueError(f'Source changed: {path}')
        sources.append(dict(file=path, sha256=digest, date='2026-07-27' if code == 15144894 else DATES[code],
                            url=f'https://www.data.go.kr/data/{code}/fileData.do'))
    plan = (ROOT/'source/lh-open-space.json').read_bytes()
    if sha(plan) != refs['source/lh-open-space.json']:
        raise ValueError('LH plan changed')
    lh = json.loads(plan)
    sources.append(dict(file='source/lh-open-space.json', sha256=sha(plan),
                        plan=lh['sources'][:2]))
    inputs = {p: sha((SRC/p).read_bytes()) for p in
              ('map.json','terrain.json','meshes.json','street.json','river-bridges.wkb','river-corridor.wkb')}
    meta = json.loads((SRC/'map.json').read_text())
    assert meta['crs'] == 'EPSG:5186' and tuple(meta['origin']) == ORIGIN and tuple(meta['bounds']) == BOUNDS
    assert ORIGIN == (198450, 534750)
    city = translate(sh.box(*BOUNDS), -ORIGIN[0], -ORIGIN[1])
    ground = np.asarray(json.loads((SRC/'terrain.json').read_text())['layers']['Ground'][0])[:,:2]
    extent = sh.box(*ground.min(axis=0), *ground.max(axis=0))
    assert extent.bounds == (-870,-820,870,770) and city.buffer(20,join_style='mitre').equals(extent)

    classes = {code: [] for code in LABELS}
    counts = Counter()
    for row, geom in features(15144894, 'LP_PA_BBND', extent):
        key = row.JIBUN.strip()[-1:]
        counts[key] += 1
        classes[CLASSES.get(key,0)].append(geom)
    pixels = np.zeros((SIZE,SIZE), dtype=np.uint8)
    # Only use a category when the centre has unambiguous parcel evidence.
    seen = np.zeros_like(pixels)
    for value, shapes in classes.items():
        hits = raster(sh.union_all(shapes))
        seen[hits] += 1
        pixels[hits] = value
    pixels[seen>1] = 0
    opens = [sh.Polygon(p['ring'],p['holes']) for p in lh['areas'] if p['kind'] in ('green','park')]
    planned = raster(sh.union_all(opens))
    # Never override a road, water, rail, or other unclassified parcel with a plan.
    planned &= (pixels != 0) & (pixels != 210)
    pixels[planned] = 210

    meshes = json.loads((SRC/'meshes.json').read_text())
    buildings = [m for m in meshes if m['name'].startswith('B_')]
    assert len(buildings) == 435 and {m['name'] for m in buildings} == set(meta['buildings'])
    paving, = [m for m in json.loads((SRC/'street.json').read_text())['overlays'] if m['name']=='Road_Paving']
    # The generated road union includes the width supplements and Highway_Cover.
    # In the collar, neutralise raw municipal features outside the city extract.
    collar = extent.difference(city)
    outside = [g for code,layer in ((15146680,'TL_SPBD_BULD'), (15145195,'TL_SPRD_RW'), (15129912,'RDL_SWAR_AS'))
               for _,g in features(code,layer,collar)]
    exclusions = {
        'buildings': sh.union_all([polygon(m) for m in buildings]),
        'roads': sh.from_wkb((SRC/'river-bridges.wkb').read_bytes()),
        'paving': polygon(paving),
        'riverCorridor': sh.from_wkb((SRC/'river-corridor.wkb').read_bytes()),
        'collar': sh.union_all(outside)
    }
    removed = {}
    for key,geom in exclusions.items():
        blocked = raster(geom.buffer(CLEARANCE,quad_segs=32))
        removed[key] = int(np.count_nonzero(blocked & (pixels != 0)))
        pixels[blocked] = 0
    # Independent centre checks against the actual unbuffered layer geometry.
    overlap = {key:int(np.count_nonzero(raster(geom) & (pixels!=0))) for key,geom in exclusions.items()}
    assert not any(overlap.values())
    assert not np.any(pixels[~raster(extent)])
    assert (X[0],Y[0],X[-1],Y[-1]) == (-1023,1023,1023,-1023)
    assert set(map(int,np.unique(pixels))) == set(LABELS)
    image = encode(pixels)
    assert len(image) <= 120_000
    report = dict(
        use='웹 전체 지도 Ground의 약한 색상 보정 전용. 지목과 계획은 실측 피복·포장·수목 분포나 공원 개장 여부를 보증하지 않는다.',
        crs=meta['crs'], originEN=ORIGIN, extentLocalEN=[-HALF,-HALF,HALF,HALF],
        extractionEN=BOUNDS, groundLocalEN=extent.bounds, pixelMetres=STEP, size=[SIZE,SIZE],
        pixelCentre='0부터 센 열 c, 행 r의 지역 좌표는 동 -1023 + 2c, 북 1023 - 2r. 위쪽이 북쪽이다.',
        classValues=LABELS, parcelSuffix=CLASSES, sourceParcelCounts=dict(sorted(counts.items())),
        sources=sources, generatedSha256=inputs,
        rules=[
            '도시 추출 직사각형과 20m 확장 지형에 한정한다. 고시된 지구 경계가 아니다. 지형 바깥은 0이다.',
            '과천시 LP_PA_BBND 지번 끝 지목과 픽셀 중심의 교차를 사용한다. 분류가 겹치거나 천·구 등 지정 외 지목이면 0이다.',
            'LH 15차 계획의 공원과 녹지는 분류된 필지에서만 210으로 합친다. 보행자도로는 녹지로 간주하지 않는다.',
            '건물 435개와 보완 도로·고속도로 덮개를 포함한 도로 합집합, 보도, 하천 구간을 우선 제외한다. 외곽 20m에는 원본 건물·실폭도로·보도면을 적용한다.',
            '제외 도형에서 2m 화소 반대각선보다 약간 넓은 1.42m 이내를 0으로 둔다. 경계가 좁은 지목은 사라질 수 있다. 높이·충돌·보행·수면에는 쓰지 않는다.'
        ],
        checks=dict(buildings=len(buildings), centreHitsAfterExclusion=overlap,
                    removedPixelsInOrder=removed, ambiguousParcelPixels=int((seen>1).sum()),
                    lhChangedPixelsKept=int(np.count_nonzero(planned & (pixels==210))),
                    pixelCounts={k:int((pixels==k).sum()) for k in LABELS}),
        output=dict(path='apps/web/overview-land.png', format='PNG grayscale 8-bit', bytes=len(image),
                    sha256=sha(image), pixelSha256=sha(pixels.tobytes())))
    return image, report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Compare both files without rewriting them.')
    args = parser.parse_args()
    image, report = build()
    if args.check:
        if PNG.read_bytes()!=image or json.loads(REPORT.read_text())!=json.loads(json.dumps(report)):
            raise SystemExit('Land tone mask or report differs from GIS input')
    else:
        PNG.write_bytes(image)
        REPORT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(report['output'],report['checks'])
