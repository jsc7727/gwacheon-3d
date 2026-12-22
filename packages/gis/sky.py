"""Coordinates for external map comparisons and schematic roof zones from paired aerial views."""
from math import radians, sin, cos
from pyproj import Transformer
from shapely import Point, Polygon

project=Transformer.from_crs(5186,3857,always_xy=True)
def aerial_links(centroid):
    x,y=centroid
    east,north=project.transform(x,y)
    return {'naver':f'https://map.naver.com/p?c={east:.3f},{north:.3f},18,0,0,1,dh',
            'kakao':f'https://map.kakao.com/?urlX={round(x*2.5)}&urlY={round((y-100000)*2.5)}&map_type=TYPE_SKYVIEW&map_level=2'}

# Broad zones only. Keep each panel inside its own public footprint and separate
# from title-register geometry. Offsets follow the local east/north axes in m.
zones={
    'B_12873': [(-8,-55,-17.8,14,3),(-6,-38,-17.8,8,2),(-18,1,73,3,2),(14,31,90,3,9)],
    'B_12412': [(0,-42,-16,14,2),(6,22,0,5,2)],
    'B_11211': [(0,10,32,8,2)],
    'B_12454': [(0,0,-10,25,5)],
    'B_11551': [(0,0,-28,7,3)],
    'B_11552': [(0,0,52,8,4)],
    'B_11272': [(0,4,-17,12,2)],
    'B_11711': [(0,0,-26,8,3)],
    'B_12091': [(-20,0,105,9,3)],
    'B_11853': [(0,-8,-12,20,3)],
    'B_12092': [(4,3,-58,5,2)]
}

def panel_positions(key,shape,origin):
    result=[]
    center=shape.centroid
    for x,y,angle,cols,rows in zones.get(key,[]):
        u,v=cos(radians(angle)),sin(radians(angle))
        for i in range(cols):
            for j in range(rows):
                a,b=(i-(cols-1)/2)*4.65,(j-(rows-1)/2)*3.05
                cx,cy=center.x+x+u*a-v*b,center.y+y+v*a+u*b
                box=Polygon([(cx+u*s-v*t,cy+v*s+u*t) for s,t in
                             [(-2.42,-1.42),(2.42,-1.42),(2.42,1.42),(-2.42,1.42)]])
                if shape.contains(box):
                    result.append([cx-origin[0],cy-origin[1],angle,'panel'])
    return result
