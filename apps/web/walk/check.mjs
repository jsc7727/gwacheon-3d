import './bridge-columns-check.mjs'
import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
import {simulation,terrainHeight} from './simulation.js'
import {Group, PerspectiveCamera, Scene} from 'three'
import {walkBridge} from './daylight.js'
const map=JSON.parse(readFileSync(new URL('../../../packages/assets/walk.json',import.meta.url)))
assert.equal(Object.keys(map.starts).length,435)
const sim=await simulation(map)
for(const [id,spawn] of Object.entries(map.starts)){
  sim.place(spawn)
  assert.ok(Number.isFinite(terrainHeight(map,sim.state.x,sim.state.y)),id)
  assert.ok(sim.cameraDistance(4)>.14,id)
}
sim.place(map.starts.B_13192)
for(let i=0;i<90;i++)sim.move(1/60,1,0,false)
assert.ok(sim.state.distance>2.4 && sim.state.distance<3.0)
sim.free()
const barrier=await simulation({...map,walls:[[0,0,20,0,20,5,0,5,0,0]],poles:[],bounds:[-100,-100,100,100]})
barrier.place([10,-5,0])
for(let i=0;i<120;i++)barrier.move(1/30,1,0,true)
assert.ok(barrier.state.y<-.3 && barrier.state.y>-.45,JSON.stringify(barrier.state))
for(let i=0;i<30;i++)barrier.move(1/30,1,1,true)
assert.ok(barrier.state.x>12 && barrier.state.y<-.3)
barrier.free()
console.log('Verified all spawn points, terrain heights, walking speed, collision and wall sliding.')
const hill=await simulation({...map,walls:[],poles:[]},(x,y)=>20+y*.09)
hill.place([0,0,0])
assert.ok(hill.jump())
assert.equal(hill.jump(),false)
for(let i=0;i<25;i++)hill.move(.02,1,0,true)
assert.ok(hill.state.rise>.87 && hill.state.rise<1.2)
for(let i=0;i<32;i++)hill.move(.02,1,0,true)
assert.ok(hill.state.grounded && hill.state.rise===0 && hill.state.z===20+hill.state.y*.09)
assert.ok(hill.jump())
hill.free()
console.log('Verified jump, air lockout and running landing on a slope.')

// The map owns the model. Walks can start before it loads, with it already
// present, or after a previous walk has returned the camera to the map.
const scene=new Scene(), camera=new PerspectiveCamera(67,16/9,.095,1650)
const group=new Group()
let bridge=null, frames=0
const changed=walkBridge(scene,()=>bridge)
assert.equal(changed(camera),false)
bridge={group,update(view){
  assert.equal(view,camera)
  frames++
  return true // Even a detail change every frame should not force a relight.
}}
assert.equal(changed(camera),false)
scene.add(group)
assert.equal(changed(camera),true)
for(let i=0;i<120;i++)assert.equal(changed(camera),false)
assert.equal(frames,121)
group.visible=false
assert.equal(changed(camera),true)
assert.equal(changed(camera),false)
assert.equal(frames,122)
group.visible=true
assert.equal(changed(camera),true)
changed(null)
assert.equal(changed(camera),true)
assert.deepEqual(scene.children,[group])
scene.remove(group)
assert.equal(changed(camera),true)
bridge=null
assert.equal(changed(camera),false)
assert.equal(frames,124)
console.log('Shared bridge checks passed for late load, hidden details, re-entry and removal.')
