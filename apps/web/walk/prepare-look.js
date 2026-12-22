import {Fog,NeutralToneMapping} from 'three'
import {daylight} from './daylight.js'
import {streetFacades} from './street-facades.js'
import {cityFinishes} from './city-finishes.js'
import {nature} from './nature.js'

// Daylight installs compile hooks on its inputs. Give it private variants,
// keeping the same textures and original PBR hooks. Never leave a street
// material installed across a yield or a render of the district.
export function prepareLook({scene,renderer,objects,buildings,getBridge,climate},map,shade,cam){
  const variants=new Map()
  for(const obj of objects.values()){
    const source=obj.material
    if(variants.has(source))continue
    const material=source.clone()
    const key=source.customProgramCacheKey()
    material.onBeforeCompile=source.onBeforeCompile
    material.customProgramCacheKey=()=>key
    variants.set(source,{material,version:material.version})
  }
  const lighting=daylight(scene,renderer,variants,map,getBridge,climate,shade)
  const changes=[]
  for(const obj of objects.values()){
    const {material,version}=variants.get(obj.material)
    if(material.version!==version)changes.push([obj,obj.material,material])
  }
  function bind(){for(const [obj,,mat] of changes)obj.material=mat}
  function restore(){for(const [obj,mat] of changes)obj.material=mat}
  let facades
  bind()
  try{facades=streetFacades(objects,buildings,climate,lighting.active)}
  finally{restore()}
  const surroundings=nature(scene,objects,climate)
  const finishes=cityFinishes(scene,objects,buildings,climate)
  function start(){
    bind()
    facades.start()
    finishes.start()
    surroundings.start()
  }
  function stop(){
    surroundings.stop()
    finishes.stop()
    facades.stop()
    restore()
  }
  // compileAsync submits programs synchronously, then polls the driver.
  // Restore the map immediately after submission, never after that promise.
  function warm(trees){
    if(!renderer.compileAsync||!renderer.extensions.has('KHR_parallel_shader_compile'))return
    const tone=renderer.toneMapping,fog=scene.fog
    try{
      start()
      surroundings.update(0,0,0,true)
      scene.fog=new Fog(0xb4c9de,65,1080)
      renderer.toneMapping=NeutralToneMapping
      return Promise.all([renderer.compileAsync(scene,cam),trees.warm(renderer,cam,scene)])
    }finally{
      renderer.toneMapping=tone
      scene.fog=fog
      stop()
    }
  }
  return {start,stop,warm,lighting,surroundings,finishes}
}
