import {strict as assert} from 'node:assert'
import * as T from 'three'
import {moveView} from './map-keys.js'
function init(v=[0,1600,1600],zoom=1){
  const camera=new T.OrthographicCamera(-1000,1000,680,-680,1,9000)
  camera.position.fromArray(v)
  camera.zoom=zoom
  const controls={minZoom:.45,maxZoom:190,maxPolarAngle:Math.PI*.47,target:new T.Vector3(),
    update(){camera.lookAt(this.target);camera.updateMatrixWorld()}}
  controls.update()
  const step=(codes,fast=false,plan=false,anchor=null)=>moveView(camera,controls,new Set(codes),.045,fast,plan,anchor)
  return {camera,controls,step}
}
for(const [a,b] of [['KeyW','ArrowUp'],['KeyD','ArrowRight'],['KeyS','ArrowDown'],['KeyA','ArrowLeft'],['Equal','KeyZ'],['Minus','KeyX']]){
  const A=init(),B=init()
  A.step([a]);B.step([b])
  assert.ok(A.camera.position.distanceTo(B.camera.position)<1e-8)
  assert.equal(A.camera.zoom,B.camera.zoom)
}
const {camera,controls,step}=init()
step(['KeyW'])
const travel=controls.target.length()
assert.ok(controls.target.z<0)
step(['KeyS'])
step(['KeyD','KeyW'],true)
assert.ok(Math.abs(controls.target.length()-2.2*travel)<1e-6)
step(['KeyA','KeyS'],true)
step(['KeyQ'])
assert.ok(camera.position.x>0)
step(['KeyE'])
assert.ok(Math.abs(camera.position.x)<1e-6)
step(['KeyR'])
assert.ok(camera.position.y>1600)
step(['KeyF'])
assert.ok(Math.abs(camera.position.y-1600)<1e-5)
for(let j=0;j<100;j++)step(['Equal','KeyF'])
assert.equal(camera.zoom,190)
assert.ok(camera.position.y>0)
for(let j=0;j<120;j++)step(['Minus','KeyR'])
assert.equal(camera.zoom,.45)
const top=init([0,2400,.01])
top.step(['KeyQ'],false,true)
top.step(['KeyW'],false,true)
assert.ok(top.controls.target.z<0&&top.controls.target.x<0)
const anchored=init([-1140,900,2001])
const center=new T.Vector3(54,25,-12)
const pixel=center.clone().project(anchored.camera)
for(let i=0;i<15;i++)anchored.step(['KeyE','KeyR','KeyZ'],false,false,center)
const current=center.clone().project(anchored.camera)
assert.ok(Math.hypot(pixel.x-current.x,pixel.y-current.y)<1e-6)
console.log('Camera: pan, arrows, diagonal speed, shift, 2D, orbit, tilt, zoom limits and inspector pivot passed')

// Exercise the event lifecycle separately from the camera math. A lost
// keyup after tab changes or search focus must never keep the map moving.
const events=new Map(),pending=new Map()
const highlights=new Set()
let id=0,enabled=true,showHelp=0,mode=0,home=0,closed=0
const listen=(name,cb)=>events.set(name,cb)
globalThis.window={addEventListener:listen}
globalThis.document={addEventListener:listen}
globalThis.requestAnimationFrame=cb=>{pending.set(++id,cb);return id}
globalThis.cancelAnimationFrame=n=>pending.delete(n)
const {installMapKeys}=await import('./map-keys.js')
const test=init()
let zoomEvents=0
const stop=installMapKeys({...test,zoomed:()=>zoomEvents++,enabled:()=>enabled,isPlan:()=>false,anchor:()=>null,
  helpAvailable:()=>true,keyState:(key,down)=>down?highlights.add(key):highlights.delete(key),
  restore:()=>home++,topDown:()=>mode++,help:()=>showHelp++,escape:()=>closed++,redraw:()=>{}})
function key(code,extra={}){
  let handled=false
  events.get('keydown')({code,preventDefault(){handled=true},...extra})
  return handled
}
const input={matches:s=>s.includes('input')}
assert.ok(!key('KeyE',{target:input}))
assert.ok(!key('KeyW',{isComposing:true}))
assert.ok(!key('KeyR',{metaKey:true}))
assert.ok(!key('KeyQ',{ctrlKey:true}))
assert.ok(!key('Equal',{altKey:true}))
assert.equal(pending.size,0)
assert.ok(key('KeyH'))
key('KeyH',{repeat:true})
key('KeyM')
key('Home')
key('Digit0')
key('Escape',{target:input})
assert.deepEqual([showHelp,mode,home,closed],[1,1,2,1])
for(const event of ['focusin','visibilitychange','blur','pagehide']){
  assert.ok(key('KeyE'))
  assert.deepEqual([...highlights],['KeyE'])
  assert.equal(pending.size,1)
  const before=test.camera.position.clone()
  key('KeyE',{repeat:true})
  assert.ok(before.equals(test.camera.position))
  events.get(event)({target:input})
  assert.equal(highlights.size,0)
  assert.equal(pending.size,0)
  key('KeyQ')
  events.get('keyup')({code:'KeyQ'})
  assert.ok(test.camera.position.distanceTo(new T.Vector3(0,1600,1600))<1e-6)
}
key('KeyW')
key('KeyD')
assert.equal(pending.size,1)
events.get('keyup')({code:'KeyW'})
assert.equal(pending.size,1)
enabled=false
pending.values().next().value(performance.now()+20)
assert.ok(!key('KeyS'))
assert.equal(highlights.size,0)
assert.ok(key('KeyH'))
assert.ok(!key('KeyH',{target:input}))
key('Escape')
key('Escape',{repeat:true})
assert.deepEqual([showHelp,closed],[2,2])
stop()
enabled=true
test.camera.zoom=test.controls.maxZoom
test.camera.updateProjectionMatrix()
for(const code of ['KeyZ','Equal','NumpadAdd']){
  const before=zoomEvents
  key(code)
  events.get('keyup')({code})
  assert.equal(zoomEvents,before+1)
}
key('KeyW')
events.get('keyup')({code:'KeyW'})
assert.equal(zoomEvents,3)
stop()
console.log('Input: single taps, repeated keys, search, modifiers, focus loss, shortcuts and walking handoff passed')
