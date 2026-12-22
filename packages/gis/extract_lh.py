"""Extract project-local plan polygons from LH's 15th land-use drawing.

From packages/gis, run:
    uv run --locked extract_lh.py /path/to/landuse.dwg --reader /path/to/package

The reader directory is the unpacked @mlightcad/libredwg-web@0.9.11
distribution (npm pack --ignore-scripts). No CAD files, converter binaries,
or surrounding cadastral data are copied to the project.

The pinned decoder reports flags 68 (UNHANDLEDCLASS | VALUEOUTOFBOUNDS)
on this DWG. Do not use the conversion as a complete survey. Only closed
HATCH loops are read here. The selected layers have 120 visible entities,
of which 107 have area inside the project and 13 are off-site legend
entries. Check all 107 distinct handles survive the export.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess

import numpy as np
from pyproj import Transformer
import shapely as sh
from shapely import affinity

from road_audit import ROOT, WINDOW, ORIGIN, records, polygon_parts

NOTICE = 'https://apply.lh.or.kr/lhapply/apply/wt/wrtanc/selectWrtancInfo.do?aisTpCd=01&ccrCnntSysDsCd=01&mi=1062&panId=BN-0007445&uppAisTpCd=01'
DIRECT = 'https://apply.lh.or.kr/lhapply/lhFile.do?fileid='
SOURCE = '72a5de728150e8c292aa2ebebfdc4f3ca69a66843f78a3dd136eacd492630a63'
PARCEL = 'f0779db4b47c4c4d43ff73550e2a3f4711a72426e1837614a5c6e9a26edd8c5e'
PLAN = {'00H_공원':'park', '00H_녹지-완충':'green', '00H_녹지-경관':'green',
        '00H_녹지-연결':'green', '00H_보행자도로(10이상)':'walk',
        '00H_보행자도로(10미만)':'walk', '00H_보행자도로':'walk'}
HELD = {'855 대', '826 대'}
CAD_JS = """
import fs from 'node:fs';
import {pathToFileURL} from 'node:url';
const [reader, path] = process.argv.slice(1)
const {LibreDwg, Dwg_File_Type} = await import(pathToFileURL(reader+'/lib/index.js'))
const engine = await LibreDwg.create(reader+'/wasm/')
const input = engine.dwg_read_data(fs.readFileSync(path),Dwg_File_Type.DWG)
const drawing = engine.convert(input)
const paths = drawing.entities.filter(e=>e.type==='HATCH' &&
    e.layer.startsWith('00H_') && e.isVisible)
process.stdout.write(JSON.stringify(paths))
"""


def point(d):
    return d['x'],d['y']


def arc(cx,cy,r,angle,sweep):
    # Maximum sagitta 2 mm before rounding to the requested 1 cm grid.
    n=max(2,math.ceil(abs(sweep)/(2*math.acos(max(-1.,1-.002/r)))))
    return [(cx+r*math.cos(angle+sweep*i/n),cy+r*math.sin(angle+sweep*i/n))
            for i in range(n+1)]


def loop(path):
    segments=[]
    if 'vertices' in path:
        assert path['isClosed']
        points=path['vertices']
        for start,end in zip(points,points[1:]+points[:1]):
            b=start.get('bulge',0)
            x,y=point(start)
            u,v=point(end)
            if abs(b)<1.e-9:
                segments.append([(x,y),(u,v)])
                continue
            q=(1-b*b)/(4*b)
            cx=(x+u)*.5-(v-y)*q
            cy=(y+v)*.5+(u-x)*q
            segments.append(arc(cx,cy,math.hypot(x-cx,y-cy),math.atan2(y-cy,x-cx),4*math.atan(b)))
    else:
        for e in path['edges']:
            if e['type']==1:
                segments.append([point(e['start']),point(e['end'])])
            elif e['type']==2:
                # Clockwise HATCH edges store angles in the reverse frame.
                sign=1 if e['isCCW'] else -1
                start=e['startAngle']
                delta=(e['endAngle']-start)%(2*math.pi)
                segments.append(arc(*point(e['center']),e['radius'],sign*start,sign*delta))
            else:
                raise ValueError('Unsupported HATCH edge '+str(e['type']))
    if any(math.dist(a[-1],b[0])>.001 for a,b in zip(segments,segments[1:]+segments[:1])):
        raise ValueError('Unconnected HATCH edges')
    return sh.Polygon([p for line in segments for p in line[:-1]])


def parse(items):
    for d in items:
        layer=d['layer']
        if layer not in PLAN and layer not in {'00H_학교','00H_공동주택','00H_하천'}:
            continue
        shape=sh.Polygon()
        for path in d['boundaryPaths']:
            ring=loop(path)
            shape=shape.symmetric_difference(sh.make_valid(ring))
        yield layer,d['handle'],shape


def iou(a,b):
    return a.intersection(b).area/a.union(b).area


def calibrate(features, parcels):
    # The drawing has metre axes but lacks an authoritative EPSG tag.
    # Resolve the Korean central-belt variant by matching entire polygons.
    fits={}
    surveys={}
    for crs in (5181,2097,5174):
        t=Transformer.from_crs(crs,5186,always_xy=True)
        def project(poly):
            return sh.transform(poly,t.transform,interleaved=False)
        matches={}
        for name,handle,g in features:
            if name not in ('00H_학교','00H_공동주택'):
                continue
            p=project(g)
            if p.area<1500 or not WINDOW.contains(p):
                continue
            for rec,land in parcels:
                if rec.PNU in matches or not p.intersects(land):
                    continue
                ratio=iou(p,land)
                if ratio<=.98:
                    continue
                matches[rec.PNU]=(rec.JIBUN,handle,land,p,ratio)
        fits[str(crs)]=len(matches)
        surveys[crs]=matches
    if fits!={'5181':0,'2097':0,'5174':12}:
        raise ValueError(f'Check drawing coordinates again: {fits}')
    matches=surveys[5174]
    t=Transformer.from_crs(5174,5186,always_xy=True)
    offset=np.median([[a.centroid.x-b.centroid.x,a.centroid.y-b.centroid.y]
                      for lot,_,a,b,_ in matches.values() if lot not in HELD],axis=0)
    def aligned(g):
        return affinity.translate(project(g),*offset)
    controls=[]
    for pnu,(lot,handle,a,b,ratio) in matches.items():
        moved=affinity.translate(b,*offset)
        controls.append(dict(pnu=pnu,lot=lot,handle=handle,holdout=lot in HELD,
                             rawIoU=round(ratio,6),iou=round(iou(a,moved),6),
                             hausdorffM=round(a.hausdorff_distance(moved),3)))
    assert sum(c['holdout'] for c in controls)==2 and min(c['iou'] for c in controls)>.997
    fit=dict(sourceCrs='EPSG:5174',inferred=True,outputCrs='EPSG:5186',
             matchesAbove98Pct=fits,offsetM=[round(x,9) for x in offset],origin=list(ORIGIN),
             stepM=.01,controls=controls,
             method='국내 중부원점 세 후보를 비교했다. 학교·공동주택 1,500㎡ 이상과 지적도 필지 중 변환 전후 면적 교집합/합집합이 98%를 넘는 고유 12쌍을 검토했다. 826대와 855대는 기준점에서 제외하고, 나머지 10쌍 중심점 차이의 축별 중앙값으로 평행 이동한 뒤 별도 검증했다. 원점 좌표는 정합 이후에 뺐다.')
    return aligned,fit


def coord(ring):
    return [[round(x,2),round(y,2)] for x,y in ring.coords]


def extract(items,parcels):
    features=list(parse(items))
    align,fit=calibrate(features,parcels)
    output=[]
    snapped=[]
    for layer,handle,g in features:
        if layer not in PLAN:
            continue
        local=affinity.translate(align(g).intersection(WINDOW),-ORIGIN[0],-ORIGIN[1])
        for part in polygon_parts(sh.set_precision(local,.01)):
            if part.area>.01:
                snapped.append((layer,handle,part))
    # Node the complete set of boundaries before polygonization. This
    # gives adjacent CAD arcs identical vertices on the centimetre grid.
    linework=sh.union_all([p.boundary for _,_,p in snapped],grid_size=.01)
    cells=sh.get_parts(sh.polygonize(sh.get_parts(linework)))
    tree=sh.STRtree([p for _,_,p in snapped])
    owners=[[] for _ in snapped]
    for cell in cells:
        indices=tree.query(cell.representative_point(),predicate='within')
        if len(indices):
            owners[min(indices)].append(cell)
    for (layer,handle,_),parts in zip(snapped,owners):
        for part in polygon_parts(sh.union_all(parts)):
            if part.area<.01:
                continue
            output.append(dict(kind=PLAN[layer],layer=layer,handle=handle,
                               ring=coord(part.exterior),holes=[coord(h) for h in part.interiors]))
    polygons=[sh.Polygon(p['ring'],p['holes']) for p in output]
    handles=[handle for layer,handle,g in features if layer in PLAN]
    inside={handle for layer,handle,g in features
            if layer in PLAN and align(g).intersection(WINDOW).area>.01}
    if len(handles)!=120 or len(inside)!=107 or {a['handle'] for a in output}!=inside:
        raise ValueError('Check the decoded HATCH entities, extent and grid precision')
    if not all(p.is_valid for p in polygons) or abs(sum(g.area for g in polygons)-sh.union_all(polygons).area)>1e-6:
        raise ValueError('Invalid or overlapping open-space boundaries')
    return dict(
        sources=[
            dict(title='LH 과천지식정보타운 단독주택용지 공급공고 BN-0007445 별첨 02 토지이용계획(변경)도 15차',
                 date='2026-05-04',url=NOTICE,download=DIRECT+'66082821',sha256=SOURCE,
                 use='공원·완충녹지·경관녹지·연결녹지·보행자도로 HATCH 경계. 원호를 최대 현고 2mm로 분할한 뒤 검토 범위로 자르고 1cm 단위로 정리했다. 도면의 개별 handle은 대조용이다.'),
            dict(title='국토교통부고시 제2026-135호 과천지식정보타운 공공주택지구 지구계획 변경(15차) 승인',
                 date='2026-03-17',url=NOTICE,download=DIRECT+'66082839',
                 sha256='47033af1bac418a550b61017edcd6c9767cb277d929379c47e91246ab27084c9',
                 use='법정 변경 시점과 보행자도로 항목 확인. 도면의 폭 등급은 현장 실측값으로 사용하지 않는다.'),
            dict(title='경기도 과천시 연속지적도 LP_PA_BBND',date='2026-07-27',
                 url='https://www.data.go.kr/data/15144894/fileData.do',sha256=PARCEL,
                 use='학교와 공동주택의 측지계 판별 및 독립 검사.')
        ],
        fit=fit,
        limits='2026년 3월 변경 계획상의 면이다. 실제 포장 범위·공원 내부의 길·시설물 위치·현재 개방 여부는 미확인이다. 원도면의 18D5161은 폭 10m 이상 레이어에 있으나 형상상 폭 약 8m이므로 도형만 적용한다. 지적도와 조성·측량 시점이 다르고 교량 등 중복 결정이 있다. 도시 합성 시 기존 건물·도로·보도·하천에 우선권을 둔다. 정합 오차는 측량 정확도를 의미하지 않는다.',
        areas=output)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('drawing',type=Path)
    parser.add_argument('--reader',type=Path,required=True)
    parser.add_argument('--output',type=Path,default=ROOT/'source/lh-open-space.json')
    args=parser.parse_args()
    for path,digest in [(args.drawing,SOURCE),(ROOT/'source/15144894.zip',PARCEL)]:
        with path.open('rb') as f:
            if hashlib.file_digest(f,'sha256').hexdigest()!=digest:
                raise ValueError(f'Unexpected source version: {path}')
    pkg=json.loads((args.reader/'package.json').read_text())
    if (pkg['name'],pkg['version'])!=('@mlightcad/libredwg-web','0.9.11'):
        raise ValueError('Use @mlightcad/libredwg-web@0.9.11')
    items=json.loads(subprocess.check_output(['node','--input-type=module','-e',CAD_JS,
                                              str(args.reader.resolve()),str(args.drawing.resolve())]))
    payload=extract(items,list(records(15144894,'LP_PA_BBND')))
    args.output.write_text(json.dumps(payload,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n')
    print('Extracted',len(payload['areas']),'open-space polygons at',args.output)


if __name__=='__main__':
    main()

