// Map, camera and service use this same clock. Do not reuse the camera's
// display sample to assert position agreement with the bus.
import assert from 'node:assert/strict'
import * as T from 'three'
import {featuredPeople,timeline,sceneAt} from './day-player.js'
import {residentPicker} from './picking.js'
import {localService,serviceInfo} from '../transit/operation.js'
import {service} from '../transit/service.js'
import {signalState} from '../traffic-cycle.js'
import {fleet} from '../overview-motion.js'
import {umbrellas} from '../weather/umbrella.js'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {readFileSync} from 'node:fs'
let samples=0
for(const day of featuredPeople){
  const player=timeline(day)
  let last=-1
  for(let i=0;i<=1000;i++){
    const t=i*player.duration/1000,h=player.at(t)
    const p=sceneAt(day,h,day.look)
    assert.ok(h>=last&&Number.isFinite(p.x+p.y+p.z+p.phase))
    assert.ok(p.fade>=0&&p.fade<=1&&p.queue.length<=3)
    if(p.activity!=='home')assert.ok(Math.abs(player.seek(h)-t)<.000001)
    if(p.bus)assert.ok(day.bus&&p.bus.routeNo==='6')
    last=h
    samples++
  }
  for(const chapter of player.chapters){
    const p=sceneAt(day,player.at(chapter.at),day.look)
    assert.ok(['bus','walk'].includes(p.activity))
  }
  assert.equal(sceneAt(day,last,day.look).activity,'home')
}
const cam=new T.OrthographicCamera(-150,150,100,-100,1,1600)
cam.position.set(0,520,320);cam.lookAt(0,0,0);cam.updateMatrixWorld()
const picker=residentPicker(null,null),box={getBoundingClientRect:()=>({left:0,top:0,width:900,height:600})}
const person={id:'hero',look:featuredPeople[0].look,x:0,y:0,z:0,fade:1,onScreen:true}
const candidates=new Map([['one',person]])
const hit=()=>picker(candidates,cam,450,300,box,false)
assert.equal(hit(),person)
person.fade=0;assert.equal(hit(),null)
person.fade=1;person.onScreen=false;assert.equal(hit(),null)
person.onScreen=true;cam.zoom=.2;cam.updateProjectionMatrix();assert.equal(hit(),null)
cam.zoom=1;cam.updateProjectionMatrix()

const simulation=fleet({value:0},{value:8})
const enabled=new Set(['Road','People','Vehicles','Detail','Width','Garden','GardenGround','Water'])
const sample=localService()
let board=0,alight=0,stops=0,crossed=0,previous=0,arrivals=0,prevTrip=-1
for(let i=0;i<=3400;i++){
  const time=i/10
  const run=sample(time,8)
  const state=run?.bus
  if(!state)continue
  const info=serviceInfo(state,true)
  if(state.fade>0)assert.ok(info.road.includes('6번'))
  if(state.trip!==prevTrip){prevTrip=state.trip;previous=0;arrivals++}
  const signal=signalState(time,'J07',0)
  if(state.wait==='signal'){stops++;assert.ok(state.speed===0)}
  if(previous<service.signal.at+1&&state.travel>=service.signal.at+1){
    assert.equal(signal.light,'green');crossed++
  }
  previous=state.travel
  if(run.queue.length&&state.phase==='boarding')board++
  if(run.queue.length&&state.phase==='alighting')alight++
}
assert.ok(stops&&board&&alight&&crossed>=2)
assert.equal(localService()(0,2),null)
for(let t=0;t<5;t+=.1){
  simulation.advance(t)
  simulation.place(cam,t,enabled)
}
const visit=sceneAt(featuredPeople[0],8.26,featuredPeople[0].look)
simulation.feature(visit)
cam.position.set(visit.x,520,visit.z+320)
cam.lookAt(visit.x,0,visit.z)
cam.updateMatrixWorld()
simulation.place(cam,5,enabled)
assert.equal(simulation.busMesh.count,1)
simulation.feature(null);simulation.place(cam,5,enabled)
assert(simulation.bus(service.id,5,enabled,true))
assert.equal(simulation.bus(service.id,5,new Set(),true),null)
const bytes=readFileSync(new URL('../../../packages/assets/Walker.glb',import.meta.url))
const {scene:rig}=await new GLTFLoader().parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'')
const canopies=umbrellas(new T.Scene(),6)
canopies.begin()
for(let style=0;style<6;style++){
  const actor=rig.clone(true)
  canopies.carry(actor,style)
  actor.updateMatrixWorld(true)
  canopies.add(actor,style,.31)
}
canopies.end()
assert.equal(canopies.mesh.count,6)
assert.ok(canopies.mesh.instanceMatrix.array.every(Number.isFinite))
canopies.begin();canopies.end()
assert.equal(canopies.mesh.visible,false)
console.log('Day playback, picking, stop order, transfer, rain gear and shared J07 signal checked',{samples,arrivals,board,alight,stops,crossed})
