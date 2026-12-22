import * as T from 'three'
import {lighting,weights} from './climate.js'

// Only the optically transparent sheets. Opaque arches, median, rails,
// pavement and piers stay in the cached city colour AND depth.
function sheet(mesh){
  const m=mesh.material
  if(!mesh.isMesh||!m?.visible||!m.transparent)return
  const {category}=mesh.userData
  if(category==='canopy'){
    if(m.name==='TunnelPanel')return 'roof'
    if(m.name==='TunnelGlass')return 'side'
  }
  if(category==='Deck'){
    if(/^Galhyeon_(14|71|95|125)$/.test(m.name))return 'roof'
    if(/^Galhyeon_(12|69|93|123)$/.test(m.name))return 'side'
  }
  if(category==='Approach'){
    if(m.name==='Galhyeon_136')return 'roof'
    if(m.name==='Galhyeon_135')return 'side'
  }
}

function shown(node){
  if(!node)return false
  for(let p=node;p;p=p.parent)if(!p.visible)return false
  return true
}

export function bridgePanels(sight){
  const scene=new T.Scene(),layer=new T.Group()
  const sun=new T.DirectionalLight(),sky=new T.HemisphereLight()
  scene.add(sun,sky,layer)
  const materials=new WeakMap(),copies=new WeakMap(),hidden=[]
  const frost=new T.Color(0xe6f1ff),amber=new T.Color(0xffe5bf)
  const dawn=new T.Color(0xf7c8a5),moon=new T.Color(0x8caaf5)
  let root

  function restore(){
    for(const mesh of hidden)mesh.visible=true
    hidden.length=0
  }

  // Keep the original hierarchy and every buffer intact. Re-synchronise on
  // a static frame (camera, lighting, layers or LOD changed), never per car.
  function prepare(bridgeGroup,showRoof=true,climate={}){
    restore()
    layer.clear()
    root=bridgeGroup
    if(!shown(root))return
    const env=climate.uniforms??climate
    const light=lighting(climate.state?.hour??13)
    const night=env.night?.value??light.night,twilight=env.twilight?.value??light.twilight
    const season=env.seasons?.value??weights(climate.state?.season??1)
    sun.position.copy(light.direction)
    sun.color.copy(light.sun)
    sun.intensity=T.MathUtils.lerp(3.44-.36*twilight,.29,night)*(1-season.w*.13)
    sky.color.setHex(0xd8eaff).lerp(dawn,.65*twilight).lerp(moon,night)
    sky.groundColor.setHex(0xe6e1d7).lerp(amber,.5*twilight).lerp(moon,night)
    sky.intensity=T.MathUtils.lerp(.66-.14*twilight,.17,night)

    root.traverseVisible(mesh=>{
      const kind=sheet(mesh)
      if(!kind)return
      hidden.push(mesh)
      mesh.visible=false
      if(!showRoof&&kind==='roof')return
      const source=mesh.material
      let material=materials.get(source)
      if(!material){
        // The reviewed sheets are closed prisms with outward winding.
        // Blend one surface per pane, not both skins (60% would become 84%).
        material=source.clone()
        if(mesh.userData.category!=='canopy')material.side=T.FrontSide
        material.forceSinglePass=true
        material.depthWrite=false
        material.depthTest=true
        sight?.apply(material)
        materials.set(source,material)
      }
      material.opacity=source.opacity
      material.color.copy(source.color).lerp(amber,.055*season.z)
        .lerp(frost,(kind==='roof'?.32:.09)*season.w)
      let copy=copies.get(mesh)
      if(!copy){
        copy=new T.Mesh(mesh.geometry,material)
        copy.matrixAutoUpdate=false
        copy.raycast=()=>{}
        copies.set(mesh,copy)
      }
      mesh.updateWorldMatrix(true,false)
      copy.matrix.copy(mesh.matrixWorld)
      copy.matrixWorldNeedsUpdate=true
      copy.geometry=mesh.geometry
      copy.material=material
      copy.layers.mask=mesh.layers.mask
      copy.renderOrder=mesh.renderOrder
      layer.add(copy)
    })
  }

  // Called after restoring opaque depth and drawing any moving objects.
  // No shadow-casting lights, clear, render-target switch or depth write.
  function render(renderer,camera){
    if(!layer.children.length||!shown(root))return
    const auto=renderer.autoClear
    try{
      renderer.autoClear=false
      renderer.render(scene,camera)
    }finally{renderer.autoClear=auto}
  }
  return {prepare,restore,render}
}
