"""Refresh district stops from the three public workbooks linked at gbis.go.kr.

From the root use packages/gis/.venv/bin/python -B apps/web/update-buses.py.
--check reads only the local JSON pair and terrain. --source-dir reads an
existing set of GGD_*_M.xlsx files in place of making the public requests.
"""
import argparse
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile

from pyproj import Transformer

WEB = Path(__file__).resolve().parent
GIS = WEB.parents[1]/'packages/gis'
DATA = WEB/'overview-buses.json'
REPORT = GIS/DATA.name
TERRAIN = GIS/'generated/terrain.json'
HOME = 'https://www.gbis.go.kr/'
DOWNLOAD = HOME+'service/adm/banner/download.action?cmd=download&fName='
KST = timezone(timedelta(hours=9))
ORIGIN = [198450,534750]
BOUNDS = [197600,533950,199300,535500]
PROJECT = Transformer.from_crs(4326,5186,always_xy=True)
HEADERS = {
    'StationInfo': '순번 STATION_NM GPS_X GPS_Y MAP_X MAP_Y X Y STATION_ID MOBILE_NO',
    'RouteInfo': '순번 관할관청 운행업체 노선번호 노선ID 기점 기점_STATION_ID 종점 종점_STATION_ID 주중배차간격 주말배차간격 상행첫차 상행막차 하행첫차 하행막차',
    'RouteStationInfo': '순번 ROUTE_ID ROUTE_NM STA_ORDER STATION_NM STATION_ID MOBILE_NO',
}
# Guard against HTML error pages, partial daily jobs and a missing worksheet.
MIN_ROWS = {'StationInfo':30000,'RouteInfo':2500,'RouteStationInfo':150000}


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def elements(book,entry,tag):
    with book.open(entry) as stream:
        for _,node in ET.iterparse(stream):
            if node.tag.endswith('}'+tag):
                yield node
                node.clear()


def rows(folder,kind,sources):
    """Read all data tabs, addressing cells by column even if optional values are absent."""
    path = folder/f'GGD_{kind}_M.xlsx'
    with zipfile.ZipFile(path) as book:
        require(sum(f.file_size for f in book.infolist())<256*1024**2,'Unexpected workbook size')
        created = ET.fromstring(book.read('docProps/core.xml')).findtext('{*}created')
        stamp = datetime.fromisoformat(created).astimezone(KST).isoformat()
        strings = [''.join(t.itertext()).strip() for t in elements(book,'xl/sharedStrings.xml','si')]
        tabs = [item.attrib['name'] for item in elements(book,'xl/workbook.xml','sheet')]
        count = 0
        headers = HEADERS[kind].split()
        for i,title in enumerate(tabs,1):
            if title=='좌표계안내' and kind=='StationInfo':
                continue
            records = elements(book,f'xl/worksheets/sheet{i}.xml','row')
            for n,row in enumerate(records):
                values = ['']*len(headers)
                for cell in row:
                    ref = cell.attrib['r']
                    require(re.fullmatch('[A-Z][0-9]+',ref), 'Unexpected column '+ref)
                    v = cell.findtext('{*}v')
                    if v is None:
                        continue
                    require(cell.get('t')=='s' and v.isdigit(), 'Unexpected cell type '+ref)
                    values[ord(ref[0])-65] = strings[int(v)]
                if n==0:
                    require(values==headers, f'{path.name}/{title} header mismatch')
                    continue
                count+=1
                require(values[0]==str(count),f'Missing {kind} row before {values[0]}')
                yield values
        require(count>=MIN_ROWS[kind],f'Incomplete {kind} ({count} rows)')
        sources[kind] = dict(url=DOWNLOAD+path.name,sha256=digest(path),bytes=path.stat().st_size,
                             createdKST=stamp,sheets=tabs,rows=count)


def project(lon,lat):
    e,n = PROJECT.transform(lon,lat,errcheck=True)
    if BOUNDS[0]<=e<=BOUNDS[2] and BOUNDS[1]<=n<=BOUNDS[3]:
        return round(e-ORIGIN[0],3),round(n-ORIGIN[1],3)


def elevation(model,x,y):
    # Follow the same near/far diagonal as terrain.sample in local metres.
    a,b = [(v-o)/model['step'] for v,o in zip([x,y],model['origin'])]
    i,j = math.floor(a),math.floor(b)
    a,b = a-i,b-j
    grid = model['grid']
    return round((1-max(a,b))*grid[j][i]+min(a,b)*grid[j+1][i+1]+
                 max(a-b,0)*grid[j][i+1]+max(b-a,0)*grid[j+1][i],3)


def terrain():
    meta = json.loads((GIS/'generated/map.json').read_text())
    model = json.loads(TERRAIN.read_text())
    require((meta['crs'],meta['origin'],meta['bounds'],model['meta']['datumM'])==
            ('EPSG:5186',ORIGIN,BOUNDS,55),'City reference changed')
    return model


def build(folder,model):
    sources,stops,positions = {},{},{}
    skipped = defaultdict(int)
    for _,name,_,_,_,_,xs,ys,key,ars in rows(folder,'StationInfo',sources):
        # Use the official X/Y decimal degrees. GPS_X/Y are degrees + minutes,
        # and MAP_X/Y use the legacy Bessel coordinate system.
        if not xs or not ys or not (124<float(xs)<132 and 33<float(ys)<40):
            skipped['invalidCoordinates']+=1
            continue
        location = project(float(xs),float(ys))
        if not location:
            skipped['outside']+=1
            continue
        if '미정차' in name or not ars.isdigit():
            skipped['nonBoardingOrNoARS']+=1
            continue
        require(key not in stops,'Duplicate station '+key)
        x,y = location
        positions[key] = [float(xs),float(ys)]
        stops[key] = dict(id=key,name=name,ars=ars,x=x,y=y,z=elevation(model,x,y),routes=[])

    meta = {}
    for _,agency,operator,no,key,origin,_,dest,*_ in rows(folder,'RouteInfo',sources):
        meta.setdefault(key,(no,agency,operator,origin,dest))
    by_route = defaultdict(list)
    for _,key,no,seq,name,sid,ars in rows(folder,'RouteStationInfo',sources):
        if sid not in stops or '미정차' in name:
            continue
        require((name,ars)==(stops[sid]['name'],stops[sid]['ars']),f'Stop mismatch {sid}')
        by_route[key].append((int(seq),sid,no))
    routes = []
    missing = []
    for key,visits in by_route.items():
        visits.sort()
        no = visits[0][2]
        if key not in meta:
            missing.append(key)
        number,agency,operator,origin,dest = meta.get(key,(no,'','','',''))
        require(all(row[2]==number for row in visits),f'Route number mismatch {key}')
        routes.append({'id':key,'no':no,'type':'경기버스','agency':agency,'operator':operator,
                       'from':origin,'to':dest,'stops':[v[1] for v in visits],'seq':[v[0] for v in visits]})
    routes.sort(key=lambda r:(len(r['no']),r['no'],r['id']))
    for route in routes:
        for sid in dict.fromkeys(route['stops']):
            stops[sid]['routes'].append(route['id'])
    used = [s for s in stops.values() if s['routes']]
    skipped['noVisits'] = len(stops)-len(used)
    dates = {s['createdKST'][:10] for s in sources.values()}
    require(len(dates)==1,'Mixed GBIS publication dates')
    data = dict(asOf=dates.pop(),source=HOME,stops=used,routes=routes)
    report = dict(asOf=data['asOf'],sources=sources,terrainSha256=digest(TERRAIN),
                  crs='EPSG:5186',originEN=ORIGIN,boundsEN=BOUNDS,datumM=55,groundEstimated=True,
                  wgs84XY={s['id']:positions[s['id']] for s in used},excluded=dict(skipped),
                  missingRouteInfo=sorted(missing),
                  counts=dict(stops=len(used),routes=len(routes),visits=sum(len(r['seq']) for r in routes)),
                  notes=[
                      '경기버스정보 홈페이지 공개 엑셀 생성일(한국시간) 기준. 서울 등 다른 기관 관할 노선 전체를 보증하지 않는다.',
                      '정류소 X·Y를 WGS84 십진도에서 투영했다. z는 55m 기준 모형 지반 보간값이며 실제 승강장 높이와 다를 수 있다.',
                      'ARS 번호가 있고 지도 범위 안에서 경유 목록에 연결된 정류소만 남겼다. 미정차 표시는 제외했다.',
                      '원본 STA_ORDER를 seq에 남겼다. 지도 밖 구간과 운행 방향 전환이 있어 정류소 사이 직선은 차량 궤적이 아니다.',
                      '경유 자료에만 있는 노선은 기종점·업체·관할관청을 비워 둔다. 경기버스는 출처 표기이며 차종·요금 분류가 아니다.',
                      '실시간 차량 위치, 배차·정차 여부, 폐쇄·이전 여부는 별도로 확인해야 한다.'
                  ])
    return data,report


def verify(data,report,model):
    require(data['source']==HOME and data['asOf']==report['asOf'],'Source date mismatch')
    require(report['crs']=='EPSG:5186' and report['originEN']==ORIGIN and report['boundsEN']==BOUNDS
            and report['datumM']==55 and report['terrainSha256']==digest(TERRAIN),'Terrain changed')
    for kind,minimum in MIN_ROWS.items():
        source = report['sources'][kind]
        require(source['url']==DOWNLOAD+f'GGD_{kind}_M.xlsx' and source['rows']>=minimum
                and source['createdKST'][:10]==data['asOf'] and re.fullmatch('[0-9a-f]{64}',source['sha256']),
                f'Invalid provenance for {kind}')
    stations = {s['id']:s for s in data['stops']}
    routes = {r['id']:r for r in data['routes']}
    require(len(stations)==len(data['stops'])>=24 and len(routes)==len(data['routes'])>=12,
            'Incomplete local stops or routes')
    require(stations.keys()==report['wgs84XY'].keys(),'Station coordinates mismatch')
    require(sum(bool(r['from'] and r['to']) for r in routes.values())>=10,'Incomplete route endpoints')
    require(report['counts']==dict(stops=len(stations),routes=len(routes),
                                   visits=sum(len(r['seq']) for r in routes.values())),'Count mismatch')
    require(report['counts']['visits']>=70,'Incomplete local visits')
    for key,s in stations.items():
        require(re.fullmatch('[0-9]{9}',key) and s['ars'].isdigit() and s['name'] and '미정차' not in s['name'],key)
        require(project(*report['wgs84XY'][key])==(s['x'],s['y']) and
                elevation(model,s['x'],s['y'])==s['z'],f'Wrong position {key}')
        require(s['routes'] and s['routes']==[k for k,r in routes.items() if key in r['stops']],key)
    for key,r in routes.items():
        require(re.fullmatch('[0-9]{9}',key) and isinstance(r['no'],str) and r['no'],key)
        require(r['stops'] and len(r['stops'])==len(r['seq']) and set(r['stops'])<=stations.keys(),key)
        require(all(isinstance(s,int) and s>0 for s in r['seq']) and sorted(set(r['seq']))==r['seq'],key)


def write_pair(data,report):
    # Stage both byte strings beside their destinations before replacing either.
    raw = (json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n').encode()
    report['outputSha256'] = sha256(raw).hexdigest()
    previous = REPORT.read_bytes() if REPORT.exists() else None
    with tempfile.TemporaryDirectory(dir=GIS) as logdir,tempfile.TemporaryDirectory(dir=WEB) as appdir:
        a,b = Path(logdir)/REPORT.name,Path(appdir)/DATA.name
        a.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
        b.write_bytes(raw)
        if previous==a.read_bytes() and DATA.exists() and DATA.read_bytes()==raw:
            return
        a.replace(REPORT)
        try:
            b.replace(DATA)
        except BaseException:
            if previous is None:
                REPORT.unlink()
            else:
                a.write_bytes(previous)
                a.replace(REPORT)
            raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument('--check',action='store_true',help='verify the saved pair offline')
    action.add_argument('--source-dir',type=Path,help='use three downloaded GBIS workbooks')
    args = parser.parse_args()
    model = terrain()
    if args.check:
        data = json.loads(DATA.read_text())
        report = json.loads(REPORT.read_text())
        require(digest(DATA)==report['outputSha256'],'Bus JSON hash mismatch')
        verify(data,report,model)
    else:
        with tempfile.TemporaryDirectory(prefix='gwacheon-gbis-') as tmp:
            folder = args.source_dir or Path(tmp)
            if not args.source_dir:
                for kind in HEADERS:
                    name = f'GGD_{kind}_M.xlsx'
                    subprocess.run(['curl','-q','--proto','=https','--fail','--silent','--show-error',
                                    '--connect-timeout','15','--max-time','90','--retry','2',
                                    '--max-filesize','33554432','--output',str(folder/name),DOWNLOAD+name],check=True)
            data,report = build(folder,model)
        verify(data,report,model)
        if DATA.exists():
            require(data['asOf']>=json.loads(DATA.read_text())['asOf'],'Refusing an older release')
        write_pair(data,report)
    print('GBIS',data['asOf'],report['counts'],'No endpoint record:',report['missingRouteInfo'])


if __name__=='__main__':
    main()
