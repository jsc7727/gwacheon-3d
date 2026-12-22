"""Orient a street review from the addressed road, not the building centroid."""
import json
import math
import io
from pathlib import Path
from zipfile import ZipFile
from pyproj import Transformer
import shapefile
from shapely.geometry import shape,Point,LineString

src=Path(__file__).parent
def layers(code,name):
    with ZipFile(src/'source'/f'{code}.zip') as zipfile:
        files={e:io.BytesIO(zipfile.read(next(n for n in zipfile.namelist() if n.endswith(name+'.'+e.upper())))) for e in ('shp','shx','dbf')}
    return shapefile.Reader(**files,encoding='cp949',encodingErrors='replace')
def rows():
    meta=json.loads((src/'generated/map.json').read_text())
    bld=meta['buildings']
    roads=[(r.record.RN,shape(r.shape.__geo_interface__)) for r in layers(15145144,'TL_SPRD_MANAGE').iterShapeRecords(bbox=tuple(meta['bounds']))]
    ll=Transformer.from_crs(5186,4326,always_xy=True)
    wm=Transformer.from_crs(5186,3857,always_xy=True)
    rows=[]
    for k,b in bld.items():
        if b['reference'] or not b['height']: continue
        p=Point(*b['centroid'])
        candidates=[g for name,g in roads if name==b['address'].split()[0]]
        road=min(candidates or [g for _,g in roads], key=p.distance)
        pos=road.interpolate(road.project(p))
        angle=math.degrees(math.atan2(p.x-pos.x,p.y-pos.y))%360
        lon,lat=ll.transform(pos.x,pos.y)
        east,north=wm.transform(pos.x,pos.y)
        rows.append(dict(id=k,name=b['name'],address=b['address'],floors=b['floors'],height=b['height'],
            xy=b['centroid'],road=[round(pos.x,2),round(pos.y,2)],angle=round(angle),distance=round(p.distance(pos),1),
            naver=f'https://map.naver.com/p?c={east:.3f},{north:.3f},19,0,0,0,dh',
            kakao=f'https://map.kakao.com/link/roadview/{lat:.8f},{lon:.8f}'))
    return sorted(rows,key=lambda b:(-b['height'],b['address'],b['id']))
if __name__=='__main__':
    records=rows()
    print(len(records),len(set(r['address'] for r in records)))
    (src/'survey.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n')
    for r in records[:5]:print(r)
