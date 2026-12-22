import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {Group,Vector3,Vector4} from 'three'
import {actorFactory} from '../../actor.js'
import {fit} from '../casual.js'
import {streetWind} from './wind.js'

const bytes=readFileSync(new URL('../../../../../packages/assets/Walker.glb',import.meta.url))
const {scene}=await new GLTFLoader().parseAsync(Uint8Array.from(bytes).buffer,'')
const make=actorFactory(scene,()=>0)
const dt=1/60,summer=new Vector4(0,1,0,0),autumn=new Vector4(0,0,1,0)
const clear=new Vector3(),rain=new Vector3(1,0,0),fog=new Vector3(0,0,1)
const actor=new Group(),wind=streetWind(actor),up=new Vector3(0,1,0)
const direction=wind.advance(dt).clone()
actor.rotation.y=1.7
wind.reset()
assert(wind.advance(dt).clone().applyAxisAngle(up,1.7).distanceTo(direction)<1e-8)
wind.setWeather(clear,autumn)
wind.reset()
assert(wind.advance(dt).length()>direction.length())
wind.setWeather(fog,summer)
wind.reset()
assert(wind.advance(dt).length()<direction.length())

for(const style of 'EFG'){
  const walker=fit(make(),style)
  const {cloth}=walker
  if(style!=='G'){
    const {bags}=cloth
    const gravity={x:0,y:-9.81,z:0}
    bags.step(dt,gravity)
    const {a,b}=bags.capsules[1]
    const fold=new Vector3().lerpVectors(a,b,.5)
    if(style==='E')fold.z-=.025
    else fold.x-=.025
    const patch={positions:fold.toArray(),material:cloth.panels[0].material}
    bags.step(dt,gravity,[],[patch])
    const high=bags.pressure
    assert(high>.002&&high<.01)
    bags.step(dt,gravity,[],[])
    assert(bags.pressure>0&&bags.pressure<high)
    cloth.reset()
    assert.equal(bags.pressure,0)
  }
  const samples=[]
  for(const weather of [clear,rain]){
    cloth.setWeather(weather,summer)
    cloth.reset()
    for(let j=0;j<84;j++)walker.pose(0,0,0,0,0,dt,j*dt)
    samples.push(cloth.panels.map(p=>p.positions.slice()))
  }
  const deflection=cloth.panels.map((p,k)=>{
    const a=samples[0][k],b=samples[1][k]
    let peak=0
    for(let i=0;i<a.length;i+=3){
      const delta=Math.hypot(a[i]-b[i],a[i+1]-b[i+1],a[i+2]-b[i+2])
      if(p.pins[i/3]===1)assert(delta<1e-6)
      peak=Math.max(peak,delta)
    }
    return +(peak*1000).toFixed(3)
  })
  assert(deflection[0]>.5&&deflection[3]>.1,style+' frozen sleeves or hem')
  let d=0,stretch=0
  for(let j=0;j<255;j++){
    const speed=j<24?0:j<95?1.9:j<210?4.65:0,t=j*dt,jump=(j-130)*dt
    const y=Math.max(0,jump*(4.8-4.905*jump))
    d+=speed*dt
    if(j===110)cloth.setWeather(clear,autumn)
    if(j===211)cloth.setWeather(fog,summer)
    walker.pose(0,d,y,0,speed,dt,t,y,j>188?Math.max(0,1-(j-189)/10):0)
    for(const p of cloth.panels){
      assert(p.positions.every(Number.isFinite))
      assert(p.stats.maxPenetration<1e-6&&p.stats.maxPinError===0)
      if(p.kind==='pants')stretch=Math.max(stretch,p.stats.maxElongation)
    }
  }
  console.log(style,{deflectionMm:deflection,legExtension:+stretch.toFixed(4)})
  assert(stretch<.22,style+' excessive extension during a deep knee bend')
}
