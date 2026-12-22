import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import * as T from 'three'
import {streetCamera} from './camera.js'
import {simulation,terrainHeight} from './simulation.js'
import {columns} from './bridge-columns.js'

const near=(a,b)=>assert(Math.abs(a-b)<1e-5,a+' vs '+b)
const state={x:0,y:0,z:0,rise:0,heading:0,tilt:0,speed:0,distance:0,grounded:true}
let limit=10
const sim={state,cameraDistance:max=>Math.min(limit,max)}
const cam=new T.PerspectiveCamera(67,1,.095,1650)
const wall=new T.Mesh(new T.BoxGeometry(4,6,.3))
wall.position.set(0,1,2.8)
wall.userData.kind='Building'
const bridge=new T.Group()
const overhead=new T.Mesh(new T.BoxGeometry(10,.15,12))
overhead.position.set(0,3.85,2)
overhead.userData.category='Girders'
overhead.raycast=()=>{}
bridge.add(overhead)
bridge.visible=false
const controller=streetCamera(sim,()=>0,cam,new Map([['B_1',wall]]),()=>({group:bridge}))
const tick=(first=false,immersive=false)=>controller.update(1/60,0,first,immersive)
const d=tick().distance
assert(d>2&&d<2.65)
wall.visible=false
assert(tick().distance>d&&cam.position.z<3)
for(let i=0;i<120;i++)tick()
near(cam.position.z,4.55)
near(cam.position.y,1.86)
limit=.72
assert(tick().hide)
near(cam.position.z,0)
near(cam.position.y,1.64)
limit=10
controller.reset()
near(tick(false,true).distance,3.95)
assert(tick(true).hide)
state.tilt=-.74
controller.reset()
assert(!tick().hide&&cam.position.y>4)
bridge.visible=true
assert(!tick().hide&&cam.position.y<3.775)
bridge.visible=false
controller.reset()
state.tilt=0
state.z=state.rise=1.1
state.grounded=false
near(tick(true).back,0)
near(cam.position.y,1.64+.71*state.rise)
state.rise=state.z=0
state.grounded=true
controller.reset()
controller.drag(100,-35)
controller.turn(.016)
const first=state.heading
controller.turn(.016)
assert(first<0&&state.heading<first&&Math.abs(state.heading-first)<Math.abs(first))
for(let i=0;i<90;i++)controller.turn(1/60)
near(state.heading,-.315)
controller.drag(500,500)
controller.reset()
controller.turn(1)
near(state.heading,-.315)

state.heading=0
state.tilt=.47
const hill=(x,y)=>-y*.29
const slope=streetCamera(sim,hill,cam,new Map())
const height=slope.update(.016,0,false,true)
assert(cam.position.y>=hill(0,-height.back)+.42)
const crown=new T.Mesh(new T.SphereGeometry(.74,12,8))
crown.userData.layer='Trees'
crown.position.set(0,1.8,3.4)
crown.visible=false
state.tilt=0
const wood=streetCamera(sim,()=>0,cam,new Map([['Trees_Leaf',crown]]))
assert(wood.update(.016,0,false,false).distance<2.7)

const map=JSON.parse(readFileSync(new URL('../../../packages/assets/walk.json',import.meta.url)))
const surface=(x,y)=>terrainHeight(map,x,y)
const real=await simulation(map,surface)
try{
  const camera=streetCamera(real,surface,cam,new Map())
  const [x,y]=columns[0]
  real.place([x,y+2.5,0])
  real.showBridge(true)
  assert(camera.update(.016,0,false,false).distance<1.2)
  for(const key of ['B_13192','B_14351','B_12873']){
    real.place(map.starts[key])
    camera.reset()
    for(let i=0;i<80;i++){
      if(i===5)real.jump()
      real.state.heading+=.027
      real.move(1/60,1,0,true)
      const before={...real.state}
      const view=camera.update(1/60,i/60,false,true)
      assert.deepEqual(before,real.state)
      assert(view.distance<=real.cameraDistance(3.95)+.00001)
      assert(cam.position.y>=surface(cam.position.x,-cam.position.z)+.41999)
      assert(cam.position.toArray().every(Number.isFinite))
    }
  }
}finally{real.free()}
console.log('Camera: immediate collision, damping, reset, foliage, spans, first person, slope, jump and Rapier columns checked')
