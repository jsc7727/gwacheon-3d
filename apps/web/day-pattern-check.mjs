import assert from 'node:assert/strict'
import * as T from 'three'
import {dayPattern,demandClock} from './day-pattern.js'
import {fleet} from './overview-motion.js'
import {carNames} from './overview-actors.js'

for(let minute=0;minute<24*60;minute++){
  const hour=minute/60
  const next=dayPattern(hour+1/60),current=dayPattern(hour),loop=dayPattern(hour+24)
  for(const k of Object.keys(current)){
    assert.ok(Math.abs(current[k]-loop[k])<1e-10)
    if(k==='hour')continue
    assert.ok(current[k]>=0&&current[k]<=1)
    assert.ok(Math.abs(next[k]-current[k])<.028)
  }
}
const steady=demandClock(8),dense=steady.current.vehicles
steady.advance(0,23)
assert.equal(steady.current.vehicles,dense)
steady.advance(1/60,23)
assert.ok(steady.current.vehicles>.96&&steady.current.vehicles<dense)
steady.advance(5,23)
assert.ok(steady.current.vehicles<.2)

const enabled=new Set(['Detail','Building','Vehicles','People','Road','Width','ViaductTraffic','Water','Garden','GardenGround'])
const cam=new T.OrthographicCamera(-1200,1200,950,-950,1,9000)
cam.position.set(0,2400,.01)
cam.lookAt(0,0,0)
cam.updateMatrixWorld()
const snapshots=[]
for(const h of [8,12,18,23]){
  const hour={value:h},reports=[],s=fleet({value:h===23?1:0},hour,n=>reports.push({...n}))
  let lit=0,blink=0
  for(let i=0;i<=240;i++){
    const t=i/4
    s.advance(t)
    s.place(cam,t,enabled)
    for(const name of ['Saloon','SUV','Bus']){
      const obj=s.scene.getObjectByName(name),data=obj.geometry.attributes.driving
      for(let j=0;j<obj.count;j++){
        const brake=data.getX(j),turn=data.getY(j)
        assert.ok(brake>=0&&brake<=1&&[0,1,-1].includes(turn))
        if(brake>.12)lit++
        if(turn)blink++
      }
    }
    if(i===24)snapshots.push({h,...s.stats})
  }
  assert.ok(lit>0)
  assert.ok(reports.length>100&&reports.length<=125)
  assert.equal(s.busRoutes.size,18)
  const values=()=>[...s.scene.getObjectByName('Bus').instanceMatrix.array]
  const before=values()
  hour.value=h===23?8:23
  s.advance(60)
  s.place(cam,60,enabled)
  assert.deepEqual(values(),before)
  const count=s.stats.people
  s.place(cam,60,new Set(['Detail','Road','Vehicles']))
  assert.equal(s.scene.getObjectByName('Pedestrians').count,0)
  assert.equal(s.stats.people,count)
  console.log('Brake and indicator samples',{h,lit,blink})
}
const [am,noon,pm,late]=snapshots
console.log('Independent district clocks at six simulation seconds, including motorway and crossings',snapshots)
assert(am.vehicles>noon.vehicles&&pm.vehicles>noon.vehicles&&noon.vehicles>2*late.vehicles)
assert(noon.people>4*late.people&&am.waiting>0&&pm.braking>0)

// A zoomed-in street uses different geometry but shares the brake instance.
cam.zoom=19
cam.updateProjectionMatrix()
const downtown=fleet({value:0},{value:8})
let braking=0
for(let i=0;i<=80;i++){
  downtown.advance(i*.25)
  downtown.place(cam,i*.25,enabled)
  for(const name of carNames){
    const mesh=downtown.scene.getObjectByName(name)
    if(!mesh?.count)continue
    const shader={...T.ShaderLib.standard,uniforms:{}}
    mesh.material.onBeforeCompile(shader)
    assert(shader.vertexShader.includes('attribute vec2 driving;'))
    assert(shader.fragmentShader.includes('outgoingLight+=stopTint'))
    for(let k=0;k<mesh.count;k++)if(mesh.geometry.attributes.driving.getX(k)>.1)braking++
  }
}
assert(braking>0)
console.log('Continuous midnight, pause, layer changes, detailed brake lights and counts passed')
