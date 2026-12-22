import assert from 'node:assert/strict'
import * as T from 'three'
import {fleet} from '../overview-motion.js'
import {featuredPeople,timeline,sceneAt} from '../citizens/day-player.js'
import {turnOptions,sampleTurn} from './player.js'
import {sampleReturnBus} from '../transit/return-service.js'
import {sightWindow} from '../citizens/sight.js'

const city=fleet({value:0},{value:18})
const all=new Set(['Detail','Vehicles','Road','People','Width','GardenGround','Water','Garden'])
const cam=new T.OrthographicCamera(-90,90,65,-65,1,2000)
const day=featuredPeople[0],player=timeline(day)
assert.deepEqual(player.chapters.map(c=>c.stamp),['08:10','08:12','12:00','12:45','18:00','18:12'])
const guides=new Set([...turnOptions.map(p=>p.id),'J07','J09'])
function place(feature,active,point=feature){
  cam.position.set(point.x,600,point.z+180)
  cam.lookAt(point.x,point.y,point.z)
  cam.updateMatrixWorld()
  city.feature(feature)
  const count=city.place(cam,2.5,all)
  for(const id of guides)assert.equal(!!city.scene.getObjectByName(id)?.visible,id===active,id)
  if(active||feature?.bus){
    for(const p of city.residents.values())assert(!p.onScreen)
    assert.equal(city.busMesh.count,feature.bus?1:0)
  }
  return count
}
city.advance(2.5)
for(const p of turnOptions){
  for(const time of [p.arrivalAt,p.turnAt,p.exitAt]){
    const turn=sampleTurn(p.id,time)
    assert.equal(place({turn},p.id,turn),1)
    const guide=city.scene.getObjectByName(p.id)
    for(const part of guide.children)assert(part.geometry.attributes.position.array.every(Number.isFinite))
  }
}
let crossing=0,ride=0
for(const leg of day.schedule){
  if(leg.start<18)continue
  const h=(leg.start+leg.end)/2
  const p=sceneAt(day,h,day.look)
  if(leg.crossing||leg.junction){
    assert.equal(place(p,p.junction),1)
    assert.equal(p.crossingLight,leg.junction?'red':'green')
    crossing++
  }
  if(p.bus){
    assert.deepEqual(p.bus,sampleReturnBus(h))
    assert.equal(place(p,null),1)
    assert.equal(p.bus.from,'220000029')
    assert.equal(p.bus.to,'220000082')
    ride++
  }
}
assert.equal(crossing,4)
assert.equal(ride,1)
const atHome=sceneAt(day,18.41,day.look)
assert.equal(atHome.activity,'home')
place(null,null,atHome)
const cut=sightWindow(),bridge=new T.Group()
const roof=new T.Mesh(new T.BoxGeometry(),new T.MeshStandardMaterial())
bridge.add(roof)
const original=roof.material
cut.open(sceneAt(day,18.26,day.look),cam,bridge)
assert.notEqual(roof.material,original)
const shader={uniforms:{},fragmentShader:T.ShaderLib.standard.fragmentShader}
roof.material.onBeforeCompile(shader)
assert(shader.uniforms.storyEye.value.w>5.5)
assert(shader.fragmentShader.includes('uniform vec4 storyEye'))
cut.close()
assert.equal(roof.material,original)
cut.open(atHome,cam,bridge)
assert.equal(shader.uniforms.storyEye.value.w,0)
console.log('Replay isolation and restoration, turn paths, both crossing waits, return ride, home and cutaway verified')
