import * as T from 'three'
import {seasonFoliage} from './season-foliage.js'
import {crownModel,overviewCrowns} from './overview-crowns.js'
import {viaductForest} from './viaduct-forest.js'
const samples=new URL('./overview-forest.bin',import.meta.url)

// One patch per retained tree-cover pixel. Never interpret the sample as
// a surveyed stem. Height and spread are visual estimates within the mask.
export function outerCanopy(data){
  const {geometry,material}=crownModel()
  const mesh=new T.InstancedMesh(geometry,material,data.length/4)
  const object=new T.Object3D(),tint=new T.Color()
  mesh.name='OverviewWoodland'
  mesh.castShadow=mesh.receiveShadow=true
  mesh.raycast=()=>{}
  for(let i=0;i<mesh.count;i++){
    const j=4*i,e=data[j],n=data[j+1],z=data[j+2],ndvi=data[j+3]
    const vigour=T.MathUtils.smoothstep(ndvi,.55,.86)
    const phase=Math.sin(e*1.24+n*.58),group=Math.sin(e*.036+n*.014)
    const radius=5.28+.64*vigour+.92*phase
    object.position.set(e,z-.18,-n)
    object.scale.set(radius,10.6+3.2*vigour+3.1*phase+2.2*group,radius)
    object.rotation.y=e*.55-n*1.04
    object.updateMatrix()
    // Let upper foliage lean within the measured cell clearance. The
    // base stays exactly at the georeferenced sample centre, even on slopes.
    const lean=(6.96-radius)*.98
    object.matrix.elements[4]=lean*Math.cos(n*.41+e*.7)
    object.matrix.elements[6]=lean*Math.sin(n*.41+e*.7)
    mesh.setMatrixAt(i,object.matrix)
    mesh.setColorAt(i,tint.setRGB(1.34-.24*vigour+.28*group,.97+.11*group,.78+.18*vigour)
      .multiplyScalar(1.02+.24*Math.sin(e*.18+n*.29)+.22*phase))
  }
  return mesh
}

export function landscape(objects,scene,renderer,redraw,climate,sight){
  const crowns=overviewCrowns(objects)
  const mask=viaductForest(crowns)
  let previousExtension=false
  const group=new T.Group()
  group.visible=false
  if(crowns){
    for(const mesh of crowns.group.children){
      seasonFoliage(mesh.material,climate)
      sight?.apply(mesh.material)
    }
    group.add(crowns.group)
  }
  scene.add(group)
  fetch(samples).then(async res=>{
    if(!res.ok)throw Error('Forest '+res.status)
    const data=new Float32Array(await res.arrayBuffer())
    if(!data.length||data.length%4||data.length>50000||!data.every(Number.isFinite))
      throw Error('Invalid woodland samples')
    const mesh=outerCanopy(data)
    mask.addOuter(mesh)
    seasonFoliage(mesh.material,climate)
    group.add(mesh)
    renderer.shadowMap.needsUpdate=true
    redraw()
  }).catch(error=>console.warn('기존 수관만 표시합니다.',error))
  const hidden=[]
  return function show(on,extensionActive=false){
    group.visible=on
    mask.set(on&&extensionActive)
    // The finally block hides this whole display group after every frame.
    // Only invalidate the shadow atlas when the next *visible* set changes.
    if(on&&previousExtension!==extensionActive){
      renderer.shadowMap.needsUpdate=true
      previousExtension=extensionActive
    }
    if(on&&crowns){
      for(const obj of crowns.originals){
        if(obj.visible){obj.visible=false;hidden.push(obj)}
      }
    }else{
      for(const obj of hidden)obj.visible=true
      hidden.length=0
    }
  }
}
