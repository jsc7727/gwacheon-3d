"""Plan-based ground, trees, planting and play equipment. Coordinates are ENU metres."""
from math import sin,cos
from architecture import block
import garden_parts
import grove


def edge_returns(verts,faces,mat,add):
    # Close the step to Ground at the outer edge of each plan. Short gaps
    # from separate wall and paving layers should not cast a floating seam.
    edges={}
    for a,b,c in faces:
        for i,j in ((a,b),(b,c),(c,a)):
            if (j,i) in edges:del edges[j,i]
            else:edges[i,j]=True
    for a,b in edges:
        x,y,z=verts[a]
        u,v,w=verts[b]
        if (x-u)**2+(y-v)**2<.0001:continue
        add('GardenParts',mat,[(x,y,z-.162),(u,v,w-.162),(u,v,w),(x,y,z)])


def install(data,add):
    for material,(points,faces) in data['layers'].items():
        if material=='Aqua':points,faces=data['gardenSurface']
        add('GardenGround',material,points,faces)
        edge_returns(points,faces,material,add)
    count=grove.build(data['trees'],add)
    assert count==data['summary']['plantingCount']
    details=data['details']
    raised=[]
    for row,(low,base) in zip(details['play'],details['levels'],strict=True):
        x,y,_,angle,length,width,kind=row
        co,si=cos(angle),sin(angle)
        def frame(u,v,z):return x+co*u-si*v,y+si*u+co*v,z
        def part(mat,verts,faces):add('GardenParts',mat,verts,faces)
        w,d=garden_parts.pad_size(length,width,kind)
        block(part,'Stone',frame,-w/2,w/2,-d/2,d/2,low,base-.131)
        block(part,'Curb',frame,-w/2,w/2,-d/2,d/2,base-.131,base-.007)
        raised.append([x,y,base,angle,length,width,kind])
    garden_parts.build(dict(details,play=raised),add)
    import garden_pond
    garden_pond.build(data['layers']['Riverbed'],add)
