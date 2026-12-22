"""Plain full-scale human silhouette with named animation pivots. Local forward +Y."""
import bpy
from pathlib import Path
from math import pi,sin,cos

root=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
joints={}
mat=bpy.data.materials.new('Mist')
mat.diffuse_color=(.62,.84,.95,.39)
bsdf=mat.node_tree.nodes.get('Principled BSDF')
bsdf.inputs['Base Color'].default_value=mat.diffuse_color
bsdf.inputs['Alpha'].default_value=.39
bsdf.inputs['Roughness'].default_value=.65
mat.use_backface_culling=True

def joint(name,parent,location,rows):
    ob=bpy.data.objects.new(name,None)
    if parent:ob.parent=joints[parent]
    scene.collection.objects.link(ob)
    ob.location=location
    ob.empty_display_size=.034
    joints[name]=ob
    verts=[]
    faces=[]
    sides=16
    for x,y,z,rx,ry in rows:
        for j in range(sides):
            phi=j*2*pi/sides
            verts.append((x+rx*cos(phi),y+ry*sin(phi),z))
    faces.append(tuple(reversed(range(sides))))
    for a in range(0,len(verts)-sides,sides):
        for i in range(sides):
            b=a+i
            c=a+(i+1)%sides
            faces.append((b,c,c+sides,b+sides))
    faces.append(tuple(range(len(verts)-sides,len(verts))))
    mesh=bpy.data.meshes.new(name+'Surface')
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    mesh.materials.append(mat)
    for f in mesh.polygons:f.use_smooth=True
    shell=bpy.data.objects.new(name+'Form',mesh)
    shell.parent=ob
    scene.collection.objects.link(shell)
    modifier=shell.modifiers.new('Smooth outline','SUBSURF')
    modifier.levels=1
    modifier.render_levels=1

joint('Hips',None,(0,0,.955),[(0,-.008,z,x,y) for z,x,y in
    [(-.084,.071,.067),(-.064,.151,.097),(.003,.18,.122),(.109,.158,.104),(.17,.12,.081)]])
joint('Spine','Hips',(0,0,.05),[(0,dy,z,a,b) for z,a,b,dy in [
    (-.04,.15,.103,-.01),(.04,.166,.107,0),(.145,.145,.098,0),(.239,.168,.112,.005),
    (.335,.199,.127,.007),(.398,.215,.114,.003),(.451,.231,.092,-.004),
    (.485,.115,.069,.001),(.498,.066,.062,.006),(.563,.056,.052,.019),(.592,.037,.043,.023)]])
joint('Head','Spine',(0,.008,.534),[(0,y,z,a,b) for y,z,a,b in [
    (.04,-.004,.03,.047),(.028,.013,.062,.076),(.003,.073,.084,.101),
    (-.006,.125,.087,.107),(-.009,.178,.079,.097),(-.009,.221,.052,.066),(-.004,.23,.021,.024)]])
for sign,tag in ((-1,'L'),(1,'R')):
    def mirror(rows):return [(sign*x,y,z,w,d) for x,y,z,w,d in rows]
    joint('Thigh'+tag,'Hips',(sign*.089,0,0),mirror([
        (-.001,-.004,-.49,.041,.038),(0,.003,-.455,.062,.063),(.004,.015,-.407,.064,.072),
        (.009,.012,-.316,.073,.081),(.003,.005,-.208,.081,.091),(-.002,0,-.102,.094,.11),
        (0,-.012,-.025,.093,.106),(-.004,-.01,.048,.069,.091),(-.008,0,.078,.031,.033)]))
    joint('Shin'+tag,'Thigh'+tag,(0,0,-.43),mirror([
        (0,-.008,-.447,.03,.037),(0,-.004,-.408,.041,.045),(0,-.005,-.37,.036,.044),
        (.006,-.012,-.29,.039,.055),(.011,-.018,-.192,.059,.072),(.01,-.018,-.121,.064,.08),
        (.006,0,-.048,.054,.057),(0,.005,.013,.062,.064),(0,.01,.054,.043,.045)]))
    joint('Shoe'+tag,'Shin'+tag,(0,0,-.432),[
        (0,.06,-.093,.048,.123),(0,.061,-.09,.055,.138),(0,.06,-.065,.056,.14),
        (0,.053,-.047,.054,.138),(0,.013,-.013,.044,.076),(0,0,.025,.042,.06),(0,0,.05,.032,.039)])
    joint('Upper'+tag,'Spine',(sign*.191,.005,.411),mirror([
        (.048,0,-.338,.03,.039),(.048,.001,-.298,.051,.056),(.042,.004,-.243,.049,.056),
        (.036,.003,-.153,.063,.073),(.021,-.006,-.093,.069,.072),(.015,-.01,-.022,.073,.081),
        (-.006,0,.031,.062,.067),(-.023,0,.057,.047,.048),(-.035,0,.064,.025,.029)]))
    joint('Lower'+tag,'Upper'+tag,(sign*.048,0,-.301),mirror([
        (-.012,.048,-.397,.007,.017),(-.012,.038,-.38,.022,.039),(-.008,.024,-.339,.029,.049),
        (-.01,.019,-.29,.03,.054),(-.004,.019,-.262,.027,.035),(.004,.017,-.23,.032,.033),
        (.005,.01,-.17,.038,.045),(.009,.014,-.072,.054,.062),(.006,.007,-.016,.049,.057),
        (0,0,.03,.045,.051),(0,0,.047,.029,.026)]))
scene['description']='Human shape, no costume. Hip root, animated shoulders, elbows, hips, knees and ankles.'
bpy.ops.wm.save_as_mainfile(filepath=str(root/'generated/Walker.blend'),compress=True)
bpy.ops.export_scene.gltf(filepath=str(root/'../../packages/assets/Walker.glb'),export_format='GLB',
                           export_yup=True,export_apply=True,export_animations=False)
