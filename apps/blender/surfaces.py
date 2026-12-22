"""Common physical scale, tint and finish manifest for Blender, glTF and Unreal."""
from pathlib import Path

import bpy
import numpy as np

PBR=Path(__file__).resolve().parents[2]/'packages/assets/pbr'
# Measured texture widths from Poly Haven, plus effective repeat for large paving.
TILES={
    'river_small_rocks':(2.9,'Riverbed Riprap'),
    'concrete_tile_facade':(2.09,'Building Concrete'),
    'granite_tile_03':(1.8,'Stone Curb'),
    'grey_plaster':(1.4,'Frame PearlWhite Roof0 Roof1 Roof2'),
    'red_brick_03':(1.,'Brick Clay'),
    'dark_brick_wall':(1.05,'DarkBrick'),
    'whitewashed_brick':(1.15,'Ivory Sand Rose WhiteBrick'),
    'clean_asphalt':(2.1,'Road Width'),
    'concrete_pavement':(1.8,'Ground Paving Plaza Walk'),
    'aerial_grass_rock':(10.,'Park Forest Lawn')
}

def image(name):
    img=bpy.data.images.load(str(PBR/name),check_existing=True)
    if not img.packed_file: img.pack()
    if '_rough_' in name or '_nor_gl_' in name:img.colorspace_settings.name='Non-Color'
    return img

def project(mesh,size,offset):
    # Cylindrical projection by face normal. Keep masonry courses horizontal
    # and preserve their physical width on diagonal streets.
    uv=mesh.uv_layers.active or mesh.uv_layers.new()
    counts=np.empty(len(mesh.polygons),np.int32)
    mesh.polygons.foreach_get('loop_total',counts)
    normals=np.empty((len(counts),3),np.float32)
    mesh.polygons.foreach_get('normal',normals.ravel())
    idx=np.empty(len(mesh.loops),np.int32)
    mesh.loops.foreach_get('vertex_index',idx)
    xyz=np.empty((len(mesh.vertices),3),np.float32)
    mesh.vertices.foreach_get('co',xyz.ravel())
    co=xyz[idx]+np.array(offset,np.float32)
    n=np.repeat(normals,counts,axis=0)
    vertical=np.abs(n[:,2])<.65
    t=co[:,:2].copy()
    t[vertical,0]=(co[:,0]*n[:,1]-co[:,1]*n[:,0])[vertical]/np.maximum(1e-6,np.linalg.norm(n[vertical,:2],axis=1))
    t[vertical,1]=co[vertical,2]
    uv.data.foreach_set('uv',(t/size).ravel())

def apply(materials,scene):
    profiles={}
    for name,mat in materials.items():
        tree=mat.node_tree
        create=tree.nodes.new
        link=tree.links.new
        bsdf=tree.nodes.get('Principled BSDF')
        glass=name.startswith('Pane') or name in ('Smoked','Blind','Pearl','Wave','Teal','Solar')
        metal=name in ('Steel','Alu','Brass','Zinc','Graphite','Obsidian','Lamp')
        rough,metallic=(.103,.71) if glass else ((.32,.64) if metal else (.83,0))
        if name=='Water':rough,metallic=.19,.27
        mat.metallic=metallic
        mat.roughness=rough
        bsdf.inputs['Roughness'].default_value=rough
        bsdf.inputs['Metallic'].default_value=metallic
        profile=profiles[name]=dict(roughness=rough,metallic=metallic)
        if name in ('GoLight','StopLight'):
            profile['emission']=3.4
            bsdf.inputs['Emission Color'].default_value=mat.diffuse_color
            bsdf.inputs['Emission Strength'].default_value=profile['emission']
        if glass:
            bsdf.inputs['Coat Weight'].default_value=.33
            # Minute deviations in curtain wall reflections under grazing sun.
            noise=create('ShaderNodeTexNoise')
            noise.location=(-805,-160)
            noise.inputs['Scale'].default_value=.58
            noise.inputs['Detail'].default_value=1.4
            uv=create('ShaderNodeTexCoord')
            uv.location=(-1060,-120)
            link(uv.outputs['Object'],noise.inputs['Vector'])
            bump=create('ShaderNodeBump')
            bump.location=(-410,-180)
            bump.inputs['Strength'].default_value=.24
            bump.inputs['Distance'].default_value=.047
            link(noise.outputs['Fac'],bump.inputs['Height'])
            link(bump.outputs['Normal'],bsdf.inputs['Normal'])
            bsdf.inputs['Coat Roughness'].default_value=.09
        for asset,(size,targets) in TILES.items():
            if name not in targets.split():continue
            weight=.83
            if name=='Riprap':
                size,weight=4.45,.68
            if name in ['Frame','PearlWhite','Roof0','Roof1','Roof2']:weight=.17
            if name in ['Ivory','Rose','Sand','Building','Concrete']:weight=.44
            if name in ['Stone','Ground','Paving','Walk','Plaza','Park','Lawn','Forest']:weight=.57
            strength=.31 if weight<.5 else .66
            profile.update(asset=asset,tileM=size,weight=weight,normal=strength)
            def texture(kind,y):
                node=create('ShaderNodeTexImage')
                node.location=(-820,y)
                node.image=image(f'{asset}_{kind}_1k.jpg')
                return node.outputs[0]
            mix=create('ShaderNodeMixRGB')
            mix.location=(-340,380)
            mix.inputs[0].default_value=weight
            mix.inputs[1].default_value=mat.diffuse_color
            link(texture('diff',510),mix.inputs[2])
            link(mix.outputs[0],bsdf.inputs['Base Color'])
            normal=create('ShaderNodeNormalMap')
            normal.location=(-340,-200)
            normal.inputs[0].default_value=strength
            link(texture('nor_gl',-160),normal.inputs['Color'])
            link(normal.outputs[0],bsdf.inputs['Normal'])
            link(texture('rough',185),bsdf.inputs['Roughness'])
    for ob in scene.objects:
        if ob.type!='MESH':continue
        p=profiles[ob.data.materials[0].name]
        if 'asset' in p:
            project(ob.data,p['tileM'],ob.location if not ob.parent else (0,0,0))
    scene.world=bpy.data.worlds.new('Daylight · Turning Area')
    tree=scene.world.node_tree
    env=tree.nodes.new('ShaderNodeTexEnvironment')
    env.location=(-570,220)
    env.image=image('turning_area_1k.hdr')
    bg=tree.nodes.get('Background')
    tree.links.new(env.outputs[0],bg.inputs[0])
    bg.inputs[1].default_value=.68
    scene.render.engine='CYCLES'
    scene.cycles.samples=36
    scene.cycles.use_denoising=True
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    return profiles
