"""Stepped RFHIC campus from the original polygon and NOW's exterior photographs."""
import bpy
from mathutils import Vector
from math import sin,cos,pi
from architecture import block

# Three storeys visible above the driving lane. Room and parapet heights estimated.
LOW=12.4
SPLIT=-8.6


def lower_wing(obj,component):
    """Preserve lower wall loops, split the two upper vertices at the bridge joint."""
    mesh=obj.data
    pts=[v.co.copy() for v in mesh.vertices]
    top=[f.vertices[:] for f in mesh.polygons if f.normal.z>.99]
    left={i for i,v in enumerate(pts) if v.x<SPLIT}
    joint=sorted({i for tri in top if left.intersection(tri) for i in tri if i not in left},
                 key=lambda i:pts[i].y)
    assert len(joint)==2 and all(-8.55<pts[i].x<-8.15 for i in joint), joint
    seam={i:len(pts)+j for j,i in enumerate(joint)}
    for i in joint:pts.append(pts[i].copy())
    for i in left.union(seam.values()):
        if pts[i].z>1:pts[i].z=LOW
    faces=[]
    roof=component('Roof')
    for f in mesh.polygons:
        vertices=f.vertices[:]
        if left.intersection(vertices):
            vertices=tuple(seam.get(i,i) for i in vertices)
        if f.normal.z>.99:
            assert max(pts[i].z for i in vertices)-min(pts[i].z for i in vertices)<.001
            roof('Roof0',[tuple(pts[i]+obj.location+Vector((0,0,.065))) for i in vertices])
        faces.append(vertices)
    a,b=joint
    faces.append((seam[b],seam[a],a,b))
    mesh.clear_geometry()
    mesh.from_pydata(pts,[],faces)
    mesh.update()
    obj['west_podium_estimate_m']=LOW
    obj['design_reference']='https://www.nowarch.com/works/view?cate_id=2&idx=199'
    obj['roof_note']='서쪽 상가동과 연결부 높이 추정. 건축물대장의 60.95m는 동쪽 본관 기준.'
    def p(x,y,z):return obj.location.x+x,obj.location.y+y,z
    trim=component('Elevation')
    # The terrace at the north end wraps around a linear circulation strip.
    for x0,x1,y0,y1 in [(-40,-36,7,20),(-35.9,-32,17,20),(-31,-24,6,12)]:
        block(trim,'Concrete',p,x0,x1,y0,y1,LOW+.07,LOW+.48)
        block(trim,'Leaf0',p,x0+.12,x1-.12,y0+.12,y1-.12,LOW+.48,LOW+.72)
    for y in (9.3,13.3):
        for x in (-35,-31.9):block(trim,'Steel',p,x,x+.12,y,y+.12,LOW+.05,LOW+2.53)
    for i in range(14):
        x=-35.17+.27*i
        block(trim,'Zinc',p,x,x+.11,9.16,13.6,LOW+2.51,LOW+2.65)
    for x in (-39,-36.5,-34,-31.5,-29,-26.5):
        block(trim,'Steel',p,x,x+.16,.78,1.28,LOW+.11,LOW+.51)
        block(trim,'Sand',p,x-.19,x+.33,.52,1.54,LOW+.51,LOW+.59)
    for y in (-6.8,-3.9,-1.1):
        block(trim,'Zinc',p,-24.3,-22,y,y+1.6,LOW+.07,LOW+1.07)
        for j in range(6):
            block(trim,'Alu',p,-24.38,-24.3,y+.07,y+1.53,LOW+.2+.14*j,LOW+.25+.14*j)
    for y in (2.5,4.4):
        block(trim,'Paving',p,-39.2,-21,y,y+1.66,LOW+.065,LOW+.12)


def wing(bay):
    l,r,w,h,n=bay.l,bay.r,bay.w,bay.h,bay.n
    lower=bay.mid.x<SPLIT
    if lower:h=LOW
    bridge=lower and bay.mid.x>-18
    if bridge:
        bay.opening(0,w-.2,.15,h-.08,'Pane3',.11,7)
        for z in (4.2,8.24):bay.box('Steel',l,r,z,z+.27,.07,.22)
        return
    base=4.43 if lower else 12.23
    flooring=2 if lower else n-2
    bay.face('Shade',l,r,0,h,.05)
    bay.box('Alu',l,r,h-.19,h+.17,-.09,.36)
    if lower:bay.railing(l,r,h+.15,-.1)
    # Sloping reveals around square panes. Re-use the original wall direction.
    cols=max(2,round(w/(3.2 if lower else 2.96)))
    sx,sz=w/cols,(h-base)/flooring
    for j in range(flooring):
        z=base+j*sz
        for i in range(cols):
            if not lower and bay.angle==90 and w>20 and j>=flooring-4 and abs(i-cols*.5)<2:
                continue
            cx=l+(i+.5)*sx
            corners=[(cx+u*sx*.5,z+v*sz) for u,v in ((-1,0),(1,0),(1,1),(-1,1))]
            project=.78 if lower else 1.02
            pts=[bay.wall(a,-project,b) for a,b in corners]
            pts+=[bay.wall(cx+.625*(a-cx),-.24,z+.57+(b-z)*.65) for a,b in corners]
            bay.trim('Frame',pts,[(m,(m+1)%4,4+(m+1)%4,4+m) for m in range(4)])
            bay.opening(cx,sx*.618,z+.57,z+.57+.65*sz,'Pane0' if (i+j)%5 else 'Pane1',.153,1)
            bay.face('Steel',cx-.31*sx,cx+.31*sx,z+1.1,z+1.16,.21)
    if not lower and bay.angle==90 and w>20:
        bay.box('Frame',-5.45,5.45,h-4*sz,h+1.52,.1,1.22)
        bay.text('RFHIC','Navy',.4,h-2.8,1.4,7.4,1.38)
        bay.box('Aqua',-4.62,-3.68,h-3.2,h-2.31,1.23,1.34)
    bay.opening(0,w-.21,.09,base-.16,'Pane3',.146,max(2,round(w/1.57)))
    bay.box('Zinc',l,r,base-.19,base,.13,1.14)
    if lower and bay.angle==180:
        bay.box('Frame',l,r,3.68,4.53,.17,.89)
        for a,b in ((l+.66,-1.41),(1.41,r-.66)):
            bay.box('Aqua',a,b,3.91,4.19,.89,.95)
        bay.text('GS25','Navy',0,4.05,1.04,2.49,.68)
        bay.box('Steel',l+.26,r-.26,2.66,2.75,.16,.24)
        for i in range(4):
            x=l+.27+i*w/4
            bay.box('Alu',x,x+.12,0,3.68,.15,.27)
    if not lower:
        for z in (3.9,7.75):
            bay.box('Zinc',l,r,z,z+.09,.14,.22)
        for i in range(1,cols,3):
            x=l+(i+.5)*sx
            # Round aluminium-clad columns under the glazed volume.
            for z in (0,1.6,3.2):
                pts=[bay.wall(x+.35*cos(a*pi/9),-.62+.35*sin(a*pi/9),t)
                     for t in (z,z+1.58) for a in range(18)]
                bay.trim('Alu',pts,[(a,(a+1)%18,18+(a+1)%18,a+18) for a in range(18)])
        bay.box('Stone',l,r,4.71,4.92,.12,1.56)
        for i in range(2*cols):
            x=l+i*sx*.5
            bay.box('Alu',x,x+.071,4.88,base-.2,.17,.63)
