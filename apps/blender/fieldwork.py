"""Observed details. Local dimensions in m are fits to the photos, not surveyed sizes."""
from math import sin,cos,pi,radians,hypot
from pathlib import Path

import bpy
from mathutils import Vector
from architecture import block

SIGN_FONT=Path(__file__).parent/'fonts/GwacheonSigns.ttf'

def lettering(submit, frame, text, mat, x, z, out, w, h):
    curve=bpy.data.curves.new('Sign','FONT')
    curve.font=bpy.data.fonts.load(str(SIGN_FONT),check_existing=True)
    curve.body=text
    curve.resolution_u=4
    curve.space_character=1.06
    curve.extrude=.035
    obj=bpy.data.objects.new('Sign',curve)
    bpy.context.scene.collection.objects.link(obj)
    graph=bpy.context.evaluated_depsgraph_get()
    mesh=bpy.data.meshes.new_from_object(obj.evaluated_get(graph))
    lo,hi=Vector(obj.bound_box[0]),Vector(obj.bound_box[6])
    mid=(lo+hi)/2
    scale=min(w/(hi.x-lo.x),h/(hi.y-lo.y))
    verts=[frame(x+v.x*scale,-out-v.z*scale,z+v.y*scale) for v in (vert.co-mid for vert in mesh.vertices)]
    submit(mat,verts,[tuple(f.vertices) for f in mesh.polygons])
    bpy.data.objects.remove(obj,do_unlink=True)
    bpy.data.meshes.remove(mesh)
    bpy.data.curves.remove(curve)

def panel_wall(submit,frame,x1,x2,lo,hi,depth,spacing):
    n=max(1,round((x2-x1)/spacing))
    for j in range(n):
        x=x1+(x2-x1)*j/n
        block(submit,'Steel',frame,x-.035,x+.035,-depth-.045,-depth+.02,lo,hi)
    block(submit,'Alu',frame,x1,x2,-depth-.05,-depth+.02,hi-.07,hi)

def louvre(submit,frame,x0,x1,lo,hi,depth):
    block(submit,'Shade',frame,x0,x1,-depth,-depth+.07,lo,hi)
    cols=max(1,round((x1-x0)/1.48))
    for j in range(cols+1):
        x=x0+(x1-x0)*j/cols
        block(submit,'Alu',frame,x-.035,x+.035,-depth-.12,-depth,lo,hi)
    for j in range(int((hi-lo)/.115)):
        z=lo+j*.115
        block(submit,'Alu',frame,x0,x1,-depth-.085,-depth,z,z+.044)

def street_details(key,component,wall,width,h,main,normal,mid):
    sign=component('Sign')
    trim=component('Detail')
    def box(mat,x1,x2,z1,z2,near,far):
        block(trim,mat,wall,x1,x2,-far,-near,z1,z2)
    def text(t,mat,x,z,out,w,ht):
        lettering(sign,wall,t,mat,x,z,out,w,ht)
    if key=='B_12873':
        if mid.y>35 and normal.x>.95:
            box('Frame',-width/2,width/2,0,4.25,.09,.19)
            louvre(trim,wall,1,width/2-.45,.38,4.12,.29)
            louvre(trim,wall,-width/2+.65,-4,.28,1.86,.24)
            for j in range(1,7):
                box('Zinc',-width/2,width/2,4.25+j*4.1,4.28+j*4.1,.076,.09)
        if mid.y>55 and normal.y>.95 and width>20:
            for j in (6,10,14,23,30,32):
                x=(j/39-.5)*width
                for z in ([4.2,12.35,20.5] if j%3 else [8.3,16.45,24.6]):
                    box('Shade',x,x+1.44,z,z+3.2,.08,.14)
                    box('Pane3',x+.09,x+1.35,z+.18,z+2.94,.14,.17)
                    box('Steel',x,x+1.44,z+1.4,z+1.47,.17,.22)
            louvre(trim,wall,-9,10,h-.2,h+1.15,.18)
        if normal.y<-.85 and mid.y<-45 and width>40:
            text('gabia','PearlWhite',width*.34,h-2.4,1.37,8,2.6)
    def awning(mat,a,b,z):
        def slope(x,y,t):return wall(x,y,t+.21*y)
        block(trim,mat,slope,a,b,-1.62,-.28,z,z+.1)
        box(mat,a,b,z-.52,z-.24,1.58,1.64)
        for x in (a+.07,b-.07):box('Steel',x-.035,x+.035,z-.38,z-.29,.29,1.6)
    if key=='B_12811' and normal.y<-.9 and 9<width<10:
        for x in (-4.,4.):
            box('Frame',x-.23,x+.23,0,7.7,.11,.91)
        box('Frame',-4.3,4.3,6.85,7.65,.16,1.22)
        box('Crimson',-2.8,-1.68,7.01,7.48,1.22,1.28)
        text('광동제약','Steel',.3,7.22,1.32,3.2,.53)
        panel_wall(trim,wall,-3.8,3.8,.05,6.9,.63,1.21)
    if key=='B_12151' and normal.x>.92 and width>35:
        box('Obsidian',-3.8,3.8,3.87,5.05,.06,2.1)
        text('KSIGN','Frame',0,4.47,2.18,3.16,.72)
        panel_wall(trim,wall,-3.65,3.65,.02,3.92,.55,1.17)
    if key=='B_11871' and normal.y<-.9 and width>8:
        box('Obsidian',-3.9,3.9,3.18,3.95,.15,.61)
        for a,b in ((-3.74,-1.12),(1.12,3.74)):
            box('Aqua',a,b,3.45,3.89,.61,.65)
            box('Frame',a,b,3.28,3.4,.61,.66)
        text('GS','Frame',-.47,3.62,.72,1.02,.59)
        text('25','Aqua',.52,3.62,.72,.94,.59)
        awning('Navy',-4.24,4.24,3.08)
    if key=='B_13131' and normal.x<-.95 and 6.75<width<7:
        box('Violet',-3.24,3.24,3.97,4.88,.21,.71)
        box('Lime',-.2,2.87,4.19,4.65,.71,.74)
        box('Lime',-2.96,-1.85,4.19,4.65,.71,.74)
        text('Nice to','Violet',-2.41,4.42,.78,.95,.28)
        text('CU','Frame',-1.01,4.44,.79,1.33,.64)
    if not main: return
    if key=='B_12473':
        box('Violet',-.5*width,.026*width,4.06,4.99,.15,.68)
        text('Nice to','Frame',-3.02,4.53,.75,1.11,.3)
        text('CU','Frame',-1.78,4.53,.75,1.12,.63)
    if key=='B_11051':
        box('Violet',-5.44,-.65,3.26,3.61,.15,.62)
        box('Lime',-5.44,-4.22,3.21,3.74,.6,.69)
        box('Lime',-2.69,-.65,3.21,3.74,.6,.69)
        text('Nice to','Violet',-4.83,3.47,.73,1.07,.31)
        text('CU','Frame',-3.46,3.5,.73,1.33,.69)
        box('Teal',.15,5.27,2.96,4.04,.21,.65)
        text('동화','Frame',1.68,3.5,.72,1.7,.71)
        text('공인중개사', 'Frame',3.96,3.53,.72,2.17,.37)
        box('Yellow',.16,5.26,2.97,3.1,.65,.68)
    if key=='B_11871':
        awning('Violet',-width*.48,width*.47,3.04)
        box('Obsidian',-3.14,-.39,3.22,3.46,.16,.57)
        text('가일','Frame',-1.74,3.61,.62,1.16,.59)
    if key=='B_447':
        z=h*.74
        box('Frame',-4.7,5.8,z-.81,z+.81,.17,.53)
        box('Aqua',-4.7,5.8,z+.67,z+.82,.53,.55)
        text('애니카랜드','Navy',-1.96,z,.61,4.63,.81)
        text('anycar','Navy',4.54,z,.61,1.72,.46)
    if key=='B_13054':
        awning('Obsidian',-.5*width,.5*width,3.53)
        box('Obsidian',-1.02,.74,4.01,4.94,.17,.66)
        box('Ivory',-.98,.7,4.05,4.9,.66,.7)
        text('복만당','Obsidian',-.14,4.46,.76,1.35,.54)
    if key=='B_3034':
        box('Yellow',-width*.37,width*.37,h-.93,h+.27,.21,.47)
        text('현장식당','Crimson',0,h-.33,.55,width*.56,.93)
    if key=='B_3552':
        box('Frame',-width*.46,width*.46,h-1.34,h-.19,.22,.39)
        text('점심특선','Obsidian',0,h-.78,.45,width*.58,.56)
    if key=='B_13454':
        box('Obsidian',-4.8,4.8,4.04,5.54,1.78,1.98)
        text('GF','Alu',0,4.78,2.075,2.2,1.04)
        box('Obsidian',-10.6,-5.2,3.5,4,.57,.83)
        text('P','Frame',-7.9,3.74,.87,.43,.42)
        panel_wall(trim,wall,-width/2,width/2,10.6,h-.22,.48,1.58)
    if key=='B_12096':
        text('갈현파크뷰','Brass',width/2-1.38,4.59,.75,2.18,.38)
        
    if key=='B_8311':
        x=.284*width
        box('Concrete',x-.4,x+.4,4.1,7.95,.14,.45)
        for j,ch in enumerate('숲속하우스'): text(ch,'Frame',x,7.43-.62*j,.51,.5,.52)
        box('Stone',-width/2,width/2,2.95,3.58,.12,.44)
    if key=='B_12235':
        box('Frame',-2.61,.21,2.96,3.73,.26,.86)
        text('과천검도관','Obsidian',-1.25,3.35,.91,2.15,.44)
        box('Crimson',-.12,-.02,3.15,3.25,.87,.92)
    if key=='B_3113':
        w=width/2
        box('Obsidian',-w,w,4.6,7.16,.18,.49)
        text('티스테이션 수입차 특화점','Brass',0,5.98,.56,width*.89,.54)
        text('T Station','Alu',0,7.72,.54,width*.47,.53)
        box('Ochre',-w,w,4.35,4.55,.12,1.26)

def inno(obj,component,h):
    """Retain the surveyed podium footprint, recess the upper west wall at the terrace."""
    mesh=obj.data
    base=[mesh.vertices[i].co.copy() for i in (5,4,3,9,7)]
    axis=(base[1]-base[0]).normalized()
    up=Vector((0,0,1))
    podium=h*2/15
    step=9.65
    terrace=[p+up*podium for p in base]
    inner=[p+axis*step if i in (0,4) else p.copy() for i,p in enumerate(terrace)]
    roof=[p+up*(h-podium) for p in inner]
    verts=base+terrace+[inner[0],inner[4]]+roof
    faces=[(4,3,2),(0,4,2),(0,2,1),(12,13,14),(12,14,16),(14,15,16),(5,10,11),(5,11,9)]
    bottom=[10,6,7,8,11]
    for i in range(5):
        j=(i+1)%5
        face=[i,j,j+5,i+5]
        if i==0:face.insert(3,10)
        if i==3:face.insert(3,11)
        if len(face)==5:
            faces.extend([(face[0],face[1],face[3]),(face[1],face[2],face[3]),(face[0],face[3],face[4])])
        else:
            faces.append(tuple(face))
        faces.append((bottom[i],bottom[j],j+12,i+12))
    # Avoid splitting a roof triangle at a material seam in the downstream FBX.
    mesh.clear_geometry()
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    trim,skin=component('Trim'),component('Facade')
    for ring,z0,z1,count in ((base,0,podium,2),(inner,podium,h,13)):
        for i,j in ((0,1),(1,3),(3,4),(4,0)):
            a,b=ring[i],ring[j]
            u=(b-a).normalized()
            width=(b-a).length
            mid=(a+b)/2+obj.location
            def wall(x,y,z):
                return (mid.x+x*u.x-y*u.y,mid.y+x*u.y+y*u.x,z)
            def box(mat,l,r,lo,hi,near,far):
                block(trim,mat,wall,l,r,-far,-near,lo,hi)
            def panel(mat,l,r,lo,hi,d):
                skin(mat,[wall(x,-d,z) for x,z in ((l,lo),(r,lo),(r,hi),(l,hi))])
            left,right=-width/2,width/2
            n=round(width/1.48)
            w=width/n
            panel('Shade',left,right,z0,z1,.028)
            for k in range(count):
                lo=z0+(z1-z0)*k/count
                hi=lo+(z1-z0)/count
                for idx in range(n):
                    x=left+idx*w
                    panel('Pane1' if k<8 else 'Pane2',x+.028,x+w-.028,lo+.1,hi-.28,.087)
                    box('Alu',x-.032,x+.032,lo,hi,.08,.165)
                    panel('Steel',x,x+w,hi-1.39,hi-1.34,.1)
                    if not z0:continue
                    # Alternating swept fin groups visible from the east.
                    start=[.63,.49,.12,.35,.74,.55,.34,.16,.47,.68,.5,.29,.05][k]
                    if idx/n>=start or i!=1 and idx%3==0:
                        fw=.08+.18*min(1,max(0,idx/n-start)*3)
                        box('Frame',x-fw,x+fw,lo+.05,hi-.08,.1,.63)
                depth=1.32 if k in (1,5,9,12) else .68
                box('Frame',left,right,hi-.4,hi+.05,.08,depth)
                box('Alu',left,right,hi-.49,hi-.4,.1,depth-.09)
            if not z0:
                box('Frame',left,right,4.1,4.9,.18,1.56)
                box('Frame',left,right,podium-.68,podium+.04,.19,1.56)
                for idx in range(0,n+1,2):
                    x=left+idx*w
                    box('Alu',x-.14,x+.14,0,4.1,.1,.55)
                for idx in range(round(width/3.85)+1):
                    x=left+idx*width/round(width/3.85)
                    slope=0 if abs(x)>right-1 else (.26 if idx%2 else -.26)
                    def brace(a,b,z):return wall(x+a+(z-7)*slope,b,z)
                    block(trim,'Frame',brace,-.27,.27,-1.5,-.4,4.8,podium-.6)
                if i==1:
                    box('Shade',-3.3,3.3,0,3.13,.5,.75)
                    box('Alu',-3.4,3.4,3.08,3.21,.29,1.78)
                    for x in (-3.1,-1.56,0,1.56,3.1):
                        box('Alu',x-.035,x+.035,.04,3.08,.75,.89)
                    lettering(component('Sign'),wall,'INNOSPHERE','Blue',0,3.63,1.65,6.42,.66)
    obj['street_walls']=2
    obj['profile']='street_vbrace'

def roof_detail(key,component,origin,h):
    angle=radians(32 if key=='B_11211' else 0)
    u,v=cos(angle),sin(angle)
    out=component('Plant')
    def p(x,y,z):return (origin.x+u*x-v*y,origin.y+v*x+u*y,h+z)
    def box(mat,x,y,w,d,z,t):
        block(out,mat,p,x-w/2,x+w/2,y-d/2,y+d/2,z,t)
    def slab(mat,x,y,w,d,t):
        box(mat,x,y,w,d,.024,t)
        box('Alu',x,y,w+.17,d+.17,t,t+.16)
        for yy in (y-d/2,y+d/2):
            box('Frame',x,yy,w+.16,.11,t+.14,t+.33)
        for xx in (x-w/2,x+w/2):
            box('Frame',xx,y,.11,d,t+.14,t+.33)
    def ring(mat,x,y,r,inside,z):
        verts=[p(x+rad*cos(pi*i/32),y+rad*sin(pi*i/32),z) for rad in (r,inside) for i in range(64)]
        out(mat,verts,[(j,(j+1)%64,(j+1)%64+64,j+64) for j in range(64)])
    def fan(x,y,z,r):
        out('Shade',[p(x+r*cos(pi*i/10),y+r*sin(pi*i/10),z) for i in range(20)],
            [(0,j,j+1) for j in range(1,19)])
        ring('Steel',x,y,r,r*.9,z+.012)
        for i in range(6):
            a=i*pi/3
            out('Zinc',[p(x+rr*r*cos(a+t),y+rr*r*sin(a+t),z+.025) for rr,t in
                       ((.1,0),(.86,.18),(.8,.65),(.13,.92))])
        box('Alu',x,y,.17,.17,z+.01,z+.075)
    def array(x,y,n,m):
        for row in range(m):
            for j in range(n):
                xx=x+(j-(n-1)/2)*1.14
                yy=y+(row-(m-1)/2)*2.12
                def tilted(a,b,z):return p(xx+a,yy+b,.69+b*.19+z)
                for dx in (-.44,.44):
                    box('Steel',xx+dx,yy-.76,.06,.08,.03,.56)
                    box('Steel',xx+dx,yy+.76,.06,.08,.03,.86)
                block(out,'Alu',tilted,-.56,.56,-1.02,1.02,-.04,0)
                block(out,'Solar',tilted,-.537,.537,-.99,.99,0,.025)
                for dy in (-.49,0,.49):
                    block(out,'Zinc',tilted,-.53,.53,dy-.008,dy+.008,.025,.032)
    if key=='B_13192':
        array(-.4,-10.5,37,6)
        array(23.5,15.65,14,3)
        slab('Concrete',-4.8,1.4,19.6,8.5,3.7)
        slab('Concrete',18.5,1.4,8.2,8.5,3.2)
        box('Zinc',28,-12.65,10.8,10.8,.05,.19)
        ring('Frame',28,-12.65,4.55,4.22,.206)
        for x in (26.55,29.45):box('Frame',x,-12.65,.46,5,.19,.21)
        box('Frame',28,-12.65,3.1,.48,.19,.21)
        for x in (22.88,33.12):box('Frame',x,-12.65,.24,10.5,.19,.208)
        for y in (-17.8,-7.5):box('Frame',28,y,10.5,.24,.19,.208)
        for i in range(4):
            box('Alu',20+i*.75,8,.26,6,.48,.74)
            box('Alu',26,5+i*.67,7,.32,.43,.68)
        for x in (26,29,32):
            slab('Steel',x,1.2,2.3,3.2,1.2)
            fan(x,1.2,1.39,.96)
        box('Earth',-9,12.8,24,8,.05,.24)
        for i in range(12):
            box('Paving',-19.7+i*1.94,7.8,1.89,1.31,.025,.15)
        for x in (-24.65,34.25):
            box('Frame',x,0,.29,42.7,0,1.22)
        for y in (-21.15,21.15):
            box('Frame',4.8,y,58.8,.29,0,1.22)
        for x in (-13.1,15.2):
            box('Steel',x,-2.99,1.38,.27,.14,2.75)
            box('Zinc',x,-3.16,1.14,.13,.24,2.49)
        for j in range(11):
            box('Alu',-.4+j*.34,-2.96,.13,.16,.07,3.86)
        for y in (9,16.6):box('Alu',-9,y,24,.22,.24,.49)
        for x in (-20.9,2.9):box('Alu',x,12.8,.22,8,.24,.49)
        for idx in range(3):
            y=(idx-1)*12.4
            # West terrace is below the main roof.
            for col in range(5):
                for j in range(10):
                    xx=-33.2+col*1.48
                    yy=y+(j-4.5)*1.18
                    z=h*2/15-h
                    box('Steel',xx,yy,1.48,1.18,z+.08,z+.2)
                    box('Solar',xx,yy,1.42,1.12,z+.2,z+.23)
    elif key=='B_11211':
        slab('Concrete',6,-2,21,12.4,4.1)
        for i in range(4):
            x=-9.3+i*9.42
            slab('Steel',x,10,7.6,7.1,1.85)
            for a in range(4):
                for b in range(4):
                    fan(x+(a-1.5)*1.65,10+(b-1.5)*1.49,2.04,.655)
            for d in (-.55,.55):box('Alu',x+d,5,.35,3,.54,.91)
        for j in range(4):
            box('Alu',19+j*.64,4,.34,7,.52,.85)
        slab('Steel',11,-11.5,9,4,.9)
        for i in range(6):
            for j in range(3):
                box('Wave',7.3+1.45*i,-12.8+j*1.3,1.33,1.18,1.06,1.16)
    elif key=='B_12873':
        for x in (3,20):
            slab('Alu',x,56,11.8,5,1.92)
            for j in range(6):
                box('Shade',x+(j-2.5)*1.72,53.45,1.5,.1,.35,1.66)
            for i in range(3):
                box('Alu',x,50+i*.52,15,.23,.56,.8)
        for i in range(8):
            box('Steel',-4+i*5.2,61.3,1.86,1.7,.04,1.18)
            fan(-4+i*5.2,61.3,1.21,.72)
        box('Alu',40,46,.53,25,.31,.76)
        box('Alu',36,58,8,.53,.31,.76)
        for i in range(8):
            array(-2.5+i*5.56,34.2,2,6)

def park_view(skin,trim,wall,width,h):
    """Use the actual breaks in the north façade to anchor the entrance pier."""
    l,r=-width/2,width/2
    def box(mat,a,b,c,d,y1=.03,y2=.16):
        block(trim,mat,wall,a,b,-y2,-y1,c,d)
    def opening(x,w,z,t,rail=False):
        a,b=x-w/2,x+w/2
        box('Obsidian',a-.09,b+.09,z-.08,t+.09,.15,.24)
        for start,end in ((a,x-.045),(x+.045,b)):
            box('Pane3',start,end,z,t,.24,.25)
        box('Steel',a-.13,b+.13,z-.12,z-.06,.13,.36)
        if rail:
            for dz in (.16,.56,.78):box('Obsidian',a-.09,b+.09,z+dz,z+dz+.04,.31,.355)
            for rx in (a+.04,b-.04):box('Steel',rx-.03,rx+.03,z,z+.8,.25,.34)
    box('WhiteBrick',l,r,4.44,h)
    if width>6:
        box('Shade',l,r,0,4.45)
        box('Stone',l,l+.44,0,4.44,.16,.31)
        box('Obsidian',l+.52,l+3.58,.03,4.18,.16,.24)
        box('Obsidian',l+.5,l+3.6,3.05,3.12,.25,.29)
        box('Clay',r-2.64,r,0,h,.16,.196)
        for j in range(3):
            z=4.44+j*(h-4.44)/3
            opening(l+1.89,1.76,z+1.33,z+3.3,True)
            opening(r-1.32,1.83,z+.9,z+2.16)
        box('Obsidian',r-2.73,r-.04,4.32,4.87,.28,.69)

        box('Shade',r-2.52,r-.23,0,3.23,.29,.55)
        for dx in (-2.48,-1.37,-.27):
            box('Brass',r+dx-.05,r+dx+.05,0,3.23,.55,.72)
        for z in (.1,1.21,2.46,3.16):
            box('Brass',r-2.53,r-.22,z,z+.084,.55,.72)
    elif width>3:
        opening(0,width-.25,.02,4.31)
        box('Obsidian',l,r,3.3,3.37,.25,.31)
        box('Crimson',l+.17,r-.17,4.64,5.61,.28,.62)
        lettering(trim,wall,'TIGER VAPE','Frame',0,5.12,.69,width-.66,.63)
        for j in range(3):
            z=4.44+j*(h-4.44)/3
            opening(.19,1.58,z+1.23,z+3.3,True)
        for x in (l+.08,r-.08):box('Frame',x-.052,x+.052,4.3,h,.12,.26)
    else:
        box('Stone',l,r,0,4.44)
        if width>2:
            for j in range(3):
                z=4.44+j*(h-4.44)/3
                opening(0,1.14,z+1.33,z+3.3,True)

def glazing(batches,add):
    """Inset daylight roller shades and transoms, illustrative rather than surveyed."""
    from random import Random
    rng=Random(58011)
    for (owner,layer,mat),(verts,faces) in list(batches.items()):
        if layer!='Facade' or not mat.startswith('Pane'):continue
        for f in faces:
            if len(f)!=4:continue
            a,b,c,d=[verts[i] for i in f]
            w=hypot(b[0]-a[0],b[1]-a[1])
            h=c[2]-a[2]
            if w<.6 or w>3.5 or h<1.1 or abs(a[2]-b[2])>.001:continue
            if not (.01<rng.random()<.27):continue
            dx=(b[1]-a[1])/w
            dy=-(b[0]-a[0])/w
            z=c[2]-rng.choice([.16,.21,.24,.52,.71])*h
            def panel(m,lo,hi,depth):
                add('Glazing',m,[(p[0]+dx*depth,p[1]+dy*depth,t) for p,t in
                        ((a,lo),(b,lo),(b,hi),(a,hi))],owner=owner)
            panel('Blind' if mat in ('Pane1','Pane2') else 'Smoked',z,c[2]-.013,.013)
            panel('Steel',z-.034,z,.021)

def garden_terrace(ob,component,h):
    """구리안로 149. Preserve all four corners at street level and step down the southern roof."""
    mesh=ob.data
    a,b,c,d=[mesh.vertices[i].co.copy() for i in (5,7,4,3)]
    u=(b-a).normalized()
    v=(d-a).normalized()
    w=(b-a).length
    depth=(d-a).length
    assert 24<w<25 and 8<depth<9 and u.y<-.98
    split=.315*w
    floor=4.56
    up=Vector((0,0,1))
    e,f=a.lerp(b,.315),d.lerp(c,.315)
    verts=[a,b,c,d]+[pt+floor*up for pt in (a,b,c,d,e,f)]+[pt+h*up for pt in (a,e,f,d)]
    faces=[(0,2,1),(2,0,3),(0,1,8),(1,5,8),(0,8,4),(1,2,6,5),(2,3,9),
           (3,7,9),(2,9,6),(3,0,4,7),(4,8,11,10),(8,9,12,11),(9,7,13,12),
           (7,4,10,13),(10,11,12),(10,12,13),(8,5,6),(6,9,8)]
    mesh.clear_geometry()
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    skin=component('Facade')
    trim=component('Trim')
    sign=component('Sign')
    def frame(x,y,z):return tuple(ob.location+a+u*x+v*y+up*z)
    def box(mat,x0,x1,y0,y1,z0,z1):
        block(trim,mat,frame,x0,x1,y0,y1,z0,z1)
    def glazed(x0,x1,lo,hi,n):
        box('Obsidian',x0,x1,-.11,-.045,lo,hi)
        for j in range(n):
            left=x0+(x1-x0)*j/n+.055
            right=x0+(x1-x0)*(j+1)/n-.055
            skin('Pane3',[frame(x,-.124,z) for x,z in ((left,lo+.08),(right,lo+.08),(right,hi-.08),(left,hi-.08))])
        for z in (lo+.43*(hi-lo),lo+.63*(hi-lo)):
            box('Obsidian',x0,x1,-.158,-.122,z,z+.079)
    def rail(left,right,y,base):
        for dz in (.1,.95,1.09):
            box('Obsidian',left,right,y-.04,y+.04,base+dz,base+dz+.047)
        n=round((right-left)/.138)
        for i in range(n+1):
            x=left+i*(right-left)/n
            box('Steel',x-.017,x+.017,y-.017,y+.017,base,base+1.09)
    for j in range(5):
        x=2.62+j*(w-2.62)/5
        glazed(x+.18,x+(w-2.62)/5-.18,.17,3.62,3)
    glazed(.27,2.22,.03,2.88,2)
    glazed(.71,2.04,3.47,h-.33,2)
    glazed(3.26,6.43,4.45,6.78,2)
    rail(3.26,6.43,-.34,4.39)
    box('Concrete',0,2.66,-1.03,.1,2.82,3.46)
    box('Concrete',split-.37,w,-.86,.04,3.74,floor)
    box('Paving',split,w,-.78,depth-.05,floor,floor+.08)
    box('Stone',split+1.6,w-1.2,-.97,-.83,3.99,4.28)
    lettering(sign,frame,'돈우리가든','Frame',w*.66,4.17,1.074,5.86,.83)
    rail(split-.35,w,-.69,floor+.075)
    for j in range(5):
        x=split+.21+(w-split-.43)*j/4
        for y in (.13,depth-.58):
            box('Concrete',x-.18,x+.18,y,y+.42,floor,h-.42)
        box('Concrete',x-.2,x+.2,.12,depth,h-.51,h-.04)
    for y in (.12,depth-.51):box('Concrete',split,w,y,y+.48,h-.49,h)
    # The depth of the deck and rear rail are inferred from the road view.
    rail(split,w,depth-.18,floor+.08)
    ob['street_walls']=1
    ob['profile']='street_terrace'
