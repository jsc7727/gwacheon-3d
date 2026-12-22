"""Bake courtyard contact and border weights, only from the retained GIS model.

packages/gis/.venv/bin/python -B packages/gis/overview_gardens.py [--check]
"""
import argparse
import ast
import hashlib
import json
import struct
import zlib
from pathlib import Path

import numpy as np
import shapely as sh

ROOT = Path(__file__).resolve().parent
PNG = ROOT.parents[1]/'apps/web/overview-gardens.png'
REPORT = ROOT/'overview-gardens.json'
WEST, SOUTH, EAST, NORTH = 128, -320, 560, 208
DENSITY = 3
X = WEST + (np.arange((EAST-WEST)*DENSITY)+.5)/DENSITY
Y = NORTH - (np.arange((NORTH-SOUTH)*DENSITY)+.5)/DENSITY


def sha(content):
    return hashlib.sha256(content).hexdigest()


def encode(a):
    def chunk(kind, data):
        return struct.pack('>I', len(data))+kind+data+struct.pack('>I', zlib.crc32(kind+data))
    h, w, _ = a.shape
    ihdr = struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)
    scan = b''.join(b'\x00'+row.tobytes() for row in a)
    return (b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR', ihdr)
            +chunk(b'IDAT', zlib.compress(scan, 9))+chunk(b'IEND', b''))


def build():
    raw = (ROOT/'generated/gardens.json').read_bytes()
    data = json.loads(raw)
    summary = data['summary']
    assert summary == json.loads((ROOT.parent/'assets/map.json').read_bytes())['publicRealm']['gardens']
    assert data['trees'] == json.loads((ROOT.parent/'assets/walk.json').read_bytes())['gardenTrees']
    sources = []
    sites = []
    for name in ('lecento', 'grandrev', 'lh'):
        source = 'source/lh-open-space.json' if name == 'lh' else name+'-garden.json'
        document = (ROOT/source).read_bytes()
        assert sha(document) == summary['sources'][name]['sha256']
        d = json.loads(document)
        if name != 'lh':
            sites.append(sh.Polygon(d['boundary']))
        sources.append(dict(path=source, sha256=sha(document), references=[
            {k:v for k,v in ref.items() if k in ('url','date','published','sha256','page','printedPage')}
            for ref in d['sources']]))
    review = (ROOT/'garden-parts-review.json').read_bytes()
    sources.append(dict(path='garden-parts-review.json', sha256=sha(review),
                        references=[{k:json.loads(review)[k] for k in ('source','date')}]))
    # Read the model's actual water ring, not the extent of the sloping basin.
    script = '../../apps/blender/garden_pond.py'
    pond = (ROOT/script).read_bytes()
    ring, = [ast.literal_eval(t.value) for t in ast.parse(pond).body
             if isinstance(t, ast.Assign) and t.targets[0].id=='WET']
    sources.append(dict(path=script, sha256=sha(pond)))
    wet = sh.Polygon(ring)
    zones = {k:sh.from_geojson(v) for k,v in data['regions'].items()}
    assert zones['water'].covers(wet)
    site = sh.union_all(sites)
    assert sh.box(WEST,SOUTH,EAST,NORTH).covers(site)

    pixels = np.zeros((len(Y),len(X),3), dtype='u1')
    def mask(g):
        sh.prepare(g)
        return sh.intersects_xy(g, X[None,:], Y[:,None])

    # Kerb and planting seam weights. Adjacent surfaces share the same seam.
    borders = sh.union_all([v.boundary.intersection(site) for k,v in zones.items()
                            if k not in ('green','park')]+[wet.boundary])
    for width, value in ((1.35,32),(.85,75),(.52,137),(.26,240)):
        pixels[mask(borders.buffer(width,quad_segs=2)),1] = value
    for k, weight in (('grove',150),('bed',255)):
        pixels[mask(zones[k]),2] = weight

    # Taper contact around each existing trunk, planter and equipment support.
    def stamp(x,y,rx,ry,angle,width,intensity):
        radius = np.hypot(rx,ry)+width
        c = np.where(abs(X-x)<radius)[0]
        r = np.where(abs(Y-y)<radius)[0]
        assert len(c) and len(r)
        dx,dy = X[c][None,:]-x, Y[r][:,None]-y
        co,si = np.cos(angle),np.sin(angle)
        u,v = abs(dx*co+dy*si),abs(dy*co-dx*si)
        d = np.hypot(np.maximum(u-rx,0),np.maximum(v-ry,0))
        t = np.clip(1-d/width,0,1)
        strength = np.round(intensity*t*t*(3-2*t))
        patch = np.ix_(r,c)
        red = pixels[:,:,0]
        red[patch] = np.maximum(red[patch],strength)
        assert red[patch].max() >= intensity*.95

    for x,y,z,s in data['trees']:
        assert zones['grove'].covers(sh.Point(x,y))
        stamp(x,y,0,0,0,3.1*s,236)
    for key,power,fade in (('hedges',200,.85),('play',132,1.45)):
        for x,y,z,a,length,width,_ in data['details'][key]:
            assert site.covers(sh.Point(x,y))
            stamp(x,y,length*.5,width*.5,a,fade,power)
    pixels[~mask(site)] = 0
    assert not any(pixels.take([0,-1],axis=i).any() for i in (0,1))
    image = encode(pixels)
    assert len(image)<350*1024
    report = dict(
        use='전체 3D 지도 조경 재질과 접지 음영 전용. 공용 지형·보행·시설·수목 좌표는 그대로 유지한다.',
        crs='EPSG:5186', originEN=[198450,534750], extentLocalEN=[WEST,SOUTH,EAST,NORTH],
        resolutionPxPerM=DENSITY, size=[len(X),len(Y)], northUp=True,
        channels=dict(red='기존 단지 나무·관목·놀이대 주변의 추정 접지 음영',
                      green='단지 내 포장과 식재 구역, 기존 연못 수면의 가장자리 음영',
                      blue='기존 식재 구역. 수목 군락 150, 화단 255'),
        sources=sources, gardensSha256=sha(raw), count=dict(
            gardenTrees=len(data['trees']), hedgeRows=len(data['details']['hedges']),
            playgroundModels=len(data['details']['play']), wetAreaM2=round(wet.area,3)),
        limits=[
            summary['limits'],
            '르센토 생태연못은 기존 수면 6개 삼각형과 호안·바닥을 따로 표현한다. 수위와 잔물결은 연출이다.',
            '그랑레브 상가·주동·설비와 공원 경계는 수정하지 않는다. 탄성 포장은 단지 배치도와 사진에 기초한 추정이다.',
            '두 단지 이외의 GardenGround에는 기존 면의 재질만 보강한다. LH 계획은 현재 개방·식재 상태를 보증하지 않는다.',
            '포장 줄눈과 목재 결, 초지 색과 마모, 빛의 세기는 그래픽 표현이며 사진을 복제하거나 실측하지 않았다.'],
        output=dict(path='apps/web/overview-gardens.png', bytes=len(image), sha256=sha(image),
                    pixelSha256=sha(pixels.tobytes())))
    return image,report


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    image,report = build()
    if parser.parse_args().check:
        assert PNG.read_bytes() == image and json.loads(REPORT.read_text()) == report
    else:
        PNG.write_bytes(image)
        REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n')
    print(report['count'],report['output'])
