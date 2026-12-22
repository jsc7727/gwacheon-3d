"""Panelised roof finishes on already registered roof triangles.

The aerial record determines the roof family, not an individual sheet count.
Cut seams per triangle to keep all joints on the surveyed, concave plan.
"""
from math import hypot,ceil,floor
from architecture import block


def _clip(points,axis,offset,positive):
    if not points:return []
    result=[]
    a=points[-1]
    u=axis(a)-offset
    for b in points:
        v=axis(b)-offset
        if (u>=0)!=(v>=0):
            result.append(a.lerp(b,u/(u-v)))
        if (v>=0)==positive:
            result.append(b)
        a,u=b,v
    return result


def _face(submit,material,vertices):
    if len(vertices)<3:return
    points=[]
    for p in vertices:
        if not points or (p-points[-1]).length>.002:
            points.append(p)
    if len(points)>2 and (points[0]-points[-1]).length<.002:points.pop()
    # Clip-generated slivers can have poor UV tangents; omit these before export.
    for i in range(1,len(points)-1):
        a,b,c=points[0],points[i],points[i+1]
        e,f=b-a,c-a
        if e.cross(f).length>max(e.length,f.length,(b-c).length)*.0015:
            submit(material,[tuple(a),tuple(b),tuple(c)])


def apply(obj,component,batches,record):
    from mathutils import Vector
    key=obj.name
    mesh=obj.data
    for name in list(batches):
        if name[0]==key and name[1] in ('Roof','Equipment'):del batches[name]
    roof,trim=component('Roof'),component('Detail')
    lower=[(mesh.vertices[e.vertices[0]].co,mesh.vertices[e.vertices[1]].co)
           for e in mesh.edges if all(mesh.vertices[i].co.z<.01 for i in e.vertices)]
    a,b=max(lower,key=lambda pair:(pair[0]-pair[1]).length)
    ridge=(b-a).normalized()
    def axis(p):
        return p.dot(ridge)
    up=Vector((0,0,1))
    pitch=record['width']
    metal=record['joint']=='Metal'
    n=0
    apertures=record.get('lights',[])
    lights=set()
    for poly in mesh.polygons:
        if poly.normal.z<=.05:continue
        points=[(mesh.vertices[i].co+obj.location)+up*.032 for i in poly.vertices]
        assert len(points)==3
        _face(roof,record['finish'],points)
        a,b,c=points
        normal=poly.normal
        origin=points[0]
        # Parallel strips across the slope for seams, or along the
        # contour for the shingle courses. Never extrude a full roof box.
        if metal:coord=axis
        else:coord=lambda p:p.z/max(.16,hypot(normal.x,normal.y))
        lo,hi=min(map(coord,points)),max(map(coord,points))
        for i in range(ceil(lo/pitch),floor(hi/pitch)+1):
            q=_clip(points,coord,i*pitch-.014,True)
            q=_clip(q,coord,i*pitch+.014,False)
            if len(q)<3:continue
            _face(trim,'Steel' if metal else 'Bark',[p+up*.014 for p in q])
            n+=1
        for j,(x,y) in enumerate(apertures):
            if j in lights:continue
            from mathutils.geometry import intersect_point_tri_2d
            pt=Vector((x+obj.location.x,y+obj.location.y))
            if not intersect_point_tri_2d(pt,a.xy,b.xy,c.xy):continue
            def frame(dx,dy,dz):
                xx=pt.x+ridge.x*dx-ridge.y*dy
                yy=pt.y+ridge.y*dx+ridge.x*dy
                z=origin.z-((xx-origin.x)*normal.x+(yy-origin.y)*normal.y)/normal.z
                return xx,yy,z+dz
            block(trim,'Frame',frame,-.395,.395,-.303,.303,.021,.097)
            block(trim,'Wave',frame,-.337,.337,-.256,.256,.097,.114)
            lights.add(j)
    assert n and len(lights)==len(apertures),(key,lights,n)
    obj['aerial_finish']=record['finish']
    obj['roof_note']=record['note']
    obj['seam_pitch_estimate_m']=pitch
    obj['roof_approximate']=True
