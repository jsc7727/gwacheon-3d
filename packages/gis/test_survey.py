"""Cross-check road-facing review coverage using saved GIS coordinates."""
from pathlib import Path
import json
from collections import Counter
from shapely import Polygon, LineString, STRtree, union_all, Point

src = Path(__file__).parent
meshes=json.loads((src/'generated/meshes.json').read_text())
review=json.loads((src/'street-review.json').read_text())
rows=json.loads((src/'survey.json').read_text())
meta=json.loads((src/'generated/map.json').read_text())
east,north=meta['origin']
polygons={}
for mesh in meshes:
    if not mesh['name'].startswith('B_'):
        continue
    vertices=mesh['vertices']
    triangles=[Polygon([(vertices[i][0]+east,vertices[i][1]+north) for i in face])
               for face in mesh['faces'] if len(face)==3 and all(vertices[i][2]==0 for i in face)]
    polygons[mesh['name']]=union_all(triangles)
keys=list(polygons)
tree=STRtree(list(polygons.values()))
assert set(review)=={j['id'] for j in rows}=={k for k,v in meta['buildings'].items() if v['height'] and not v['reference']}
for row in rows:
    k=row['id']
    r=review[k]
    assert r['id']==k and r['nd'] and r['kd'] and r['naver'] and r['kakao'] and r['noteText']
    if not r['apply']:
        assert not r['frontage']
        continue
    pos=Point(r.get('road',row['road']))
    target=polygons[k]
    line=LineString([pos,target.representative_point()])
    distance=line.intersection(target).distance(pos)
    obstacles=[keys[n] for n in tree.query(line,predicate='intersects')
               if keys[n]!=k and polygons[keys[n]].distance(pos)<distance-.25
               and line.intersection(polygons[keys[n]]).length>.4]
    assert not obstacles,(k,obstacles)
print('Checked',len(rows),'IDs and planned sight lines',dict(Counter(o['status'] for o in review.values())))
