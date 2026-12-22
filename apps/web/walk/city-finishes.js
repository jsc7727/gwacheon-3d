import {Vector4} from 'three'
import {seasonFoliage} from '../season-foliage.js'
import {groundSeasonKey,seasonGround} from '../season-ground.js'
import {isWindow,nightWindows} from '../night-windows.js'
import {streetLightKey,nightStreets} from '../night-streets.js'

// The overview uses an orthographic billboard. At eye level, bound its
// diameter in metres and fade distant lamps before they show through fog.
// This group is private to the walker, never the overview's instance.
function streetLights(objects,env){
  const lights=nightStreets(objects,env)
  lights.group.name='WalkStreetLights'
  for(const glow of lights.group.children){
    glow.name='WalkLampGlow'
    glow.material.vertexShader=glow.material.vertexShader.replace(
      'view.xy+=lampUv*clamp(2.6,.0055*span,.018*span);',`
        float distanceToLamp=max(0.,-view.z);
        lampStrength*=1.-smoothstep(105.,380.,distanceToLamp);
        view.xy+=lampUv*clamp(.011*distanceToLamp*span,.87,1.7);
      `)
  }
  return lights
}

// Initialise after daylight() installed the reflection probe and paving
// hooks. Start before neighbourhood() replaces the city's index arrays.
// Window lookups use the original draw ranges and remain valid after culling.
export function cityFinishes(scene,objects,buildings,climate){
  const env={hour:{value:13},seasons:{value:new Vector4()},night:{value:0},twilight:{value:0},lamps:{value:0}}
  const variants=new WeakMap()
  let active=null,lights
  function start(){
    if(active||!climate?.uniforms)return
    const u=climate.uniforms
    env.hour.value=u.hour?.value??climate.state?.hour??20
    env.seasons.value.copy(u.seasons.value)
    env.night.value=u.night.value
    env.twilight.value=u.twilight.value
    const seasonal=env.seasons.value.y<1
    const snow=env.seasons.value.w>0
    const dark=env.night.value>0||env.twilight.value>0
    const lamps=dark&&u.lamps?.value!==0&&objects.get('Lamps_Light')?.visible
    env.lamps.value=lamps?1:0
    const changes=[]
    if(lamps)lights??=streetLights(objects,env)
    if(seasonal||dark)for(const obj of objects.values()){
      const m=obj.material
      if(!m?.isMeshStandardMaterial)continue
      const ground=seasonal&&groundSeasonKey(obj)
      const shade=snow||ground==='grass'||ground==='terrain'?ground:null
      const leaves=seasonal&&/^Leaf\d+$/.test(m.name)
      const light=lamps&&streetLightKey(obj)
      const pane=dark&&isWindow(obj)
      if(!shade&&!leaves&&!light&&!pane)continue

      // A pavement and an unrelated facade may share one source material.
      // A window table also depends on the specific geometry's vertex IDs.
      let copies=variants.get(m)
      if(!copies){copies=new Map();variants.set(m,copies)}
      const key=[shade||'',light||'',pane?obj.name:''].join('/')
      let copy=copies.get(key)
      if(!copy){
        copy=m.clone()
        const program=m.customProgramCacheKey()
        copy.customProgramCacheKey=()=>program
        copy.onBeforeCompile=m.onBeforeCompile
        if(leaves)seasonFoliage(copy,env)
        if(shade)seasonGround(obj,copy,env)
        if(pane)nightWindows(copy,env,obj,buildings)
        if(light)lights.apply(obj,copy)
        copies.set(key,copy)
      }
      changes.push([obj,m,copy])
    }
    // Prepare all copies first, so a failed load leaves the map untouched.
    active=changes
    for(const [obj,,copy] of changes)obj.material=copy
    if(lamps&&lights.group.children.length)scene.add(lights.group)
  }
  function stop(){
    if(!active)return
    lights?.group.removeFromParent()
    for(const [obj,original] of active)obj.material=original
    active=null
  }
  return {start,stop}
}
