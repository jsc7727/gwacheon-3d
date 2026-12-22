// CPU checks against the real bus instances. No DOM or WebGL context needed.
import assert from 'node:assert/strict'
import * as T from 'three'
import {createMotion,routes} from './overview-motion.js'

const frames=new Map(),events=new EventTarget()
let sequence=0
globalThis.document=events
globalThis.matchMedia=()=>({matches:false})
globalThis.requestAnimationFrame=fn=>{frames.set(++sequence,fn);return sequence}
globalThis.cancelAnimationFrame=id=>frames.delete(id)
const step=stamp=>{
  assert.equal(frames.size,1)
  const [[id,run]]=frames
  frames.delete(id)
  run(stamp)
}
const near=(a,b)=>assert.ok(Math.abs(a-b)<.0001,a+' / '+b)
const view=new T.OrthographicCamera(-1000,1000,1000,-1000,1,4000)
view.up.set(0,0,-1)
function look(x,z,zoom){
  view.position.set(x,1400,z)
  view.lookAt(x,0,z)
  view.zoom=zoom
  view.updateProjectionMatrix()
  view.updateMatrixWorld()
}
look(0,0,1)
const rect={left:88,top:30,width:1000,height:1000}
const canvas={getBoundingClientRect:()=>rect}
let pixels=0,occluded=false,scene,target=null,draws=0,copies=0,depthPoint
const depth=new T.DepthTexture(1000,1000)
const renderer={
  autoClear:true,
  getRenderTarget:()=>target,setRenderTarget:value=>{target=value},
  readRenderTargetPixels(t,x,y,w,h,rgba){
    assert.equal(t,target)
    assert.deepEqual([x,y,w,h],[0,0,1,1])
    rgba[0]=occluded?0:255
    pixels++
  },
  render(obj){
    if(target){
      assert.equal(target.width,1)
      assert.equal(obj.material.uniforms.cityZ.value,depth)
      depthPoint=obj.material.uniforms.hit.value
    }else if(obj.isMesh)copies++
    else {
      assert.equal(this.autoClear,false)
      draws++
      scene=obj
    }
  }
}
const motion=createMotion(renderer,view,depth,false)
const layers=['Detail','Road','Width','Vehicles','People','Garden','Water','GardenGround']
const render=(set=layers)=>motion.present({render(){}},new Set(set),1000,1000)
const pick=(x,y,verify=true)=>motion.pickBus(x,y,canvas,verify)
const project=p=>{
  const point=new T.Vector3(p.x,p.y+1.6,p.z).project(view)
  return [rect.left+(point.x+1)*500,rect.top+(1-point.y)*500]
}
const ground=routes().filter(r=>r.path.bus)
assert.equal(motion.bus(ground[0].path.id),null)
assert.equal(pick(210,220),null)
render()
assert.equal(motion.buses().length,18)
assert.equal(ground.length,18)
assert.equal(new Set(motion.buses().map(p=>p.id)).size,18)
for(const [index,r] of ground.entries()){
  const p=motion.bus(r.path.id),matrix=new T.Matrix4()
  scene.getObjectByName('Bus').getMatrixAt(index,matrix)
  const actual=new T.Vector3().setFromMatrixPosition(matrix)
  for(const name of ['x','y','z'])near(p[name],actual[name])
  near(new T.Vector3(0,0,1).transformDirection(matrix).z,Math.cos(p.yaw))
  assert.ok(p.paired&&p.origin&&p.destination&&p.fade===1)
  near(p.length,10.5)
  near(p.height,3.23)
  assert.ok(p.width>2.3&&p.width<=2.45&&p.onScreen&&p.remaining>9)
  assert.equal(p.road,r.path.road)
  assert.equal(motion.pickBus(...project(p),canvas),p.id)
}
const first=motion.buses()[0],id=first.id
const [x,y]=project(first)
assert.equal(pick(x,y,false),id)
assert.equal(pixels,18)
occluded=true
assert.equal(pick(x,y),null)
assert.equal(target,null)
assert.equal(pixels,19)
assert.ok(depthPoint.toArray().every(x=>x>=0&&x<=1))
occluded=false
assert.equal(pick(-2,-1),null)
assert.equal(pick(x+2,y+1),id) // small, district-scale target
look(first.x,first.z,75)
assert.equal(pick(x,y),id) // camera change pending, old image still visible
render()
assert.ok(motion.buses().some(p=>!p.onScreen))
const ax=Math.sin(first.yaw),az=Math.cos(first.yaw)
const cx=rect.left+500,cy=rect.top+500
for(const sign of [1,-1]){
  assert.equal(pick(cx+ax*155*sign,cy+az*155*sign),id)
  assert.notEqual(pick(cx+az*57*sign,cy-ax*57*sign),id)
}

const poses=[]
assert.equal(motion.follow('missing',()=>{}),false)
assert.equal(motion.follow(id,p=>poses.push(p)),true)
assert.equal(motion.following,id)
assert.equal(poses.length,1)
step(1000);step(1050)
assert.ok(poses.at(-1).remaining<first.remaining)
motion.play(false)
assert.equal(frames.size,0)
const paused=motion.bus(id)
assert.equal(paused.speed,0)
render();render()
assert.deepEqual(motion.bus(id),paused)
assert.equal(poses.length,3) // presenting does not recursively call the tracker
motion.play(true)
step(80000)
near(motion.bus(id).remaining,paused.remaining)
motion.follow(null)
assert.equal(motion.following,null)
assert.ok(poses.every(Boolean))
motion.follow(id,p=>poses.push(p))
render([...layers,'ViaductOnly','ViaductTraffic'])
assert.equal(motion.following,null)
assert.deepEqual(motion.buses(),[])
assert.equal(pick(cx,cy),null)
assert.equal(poses.at(-1),null)
render(layers.filter(v=>v!=='Vehicles'))
assert.equal(motion.bus(id),null)
assert.equal(poses.filter(p=>p===null).length,1)

// Camera changes requested by a follower must not blit a stale base.
// Through a paired terminal the same ID remains with a smooth view handover.
render()
const short=motion.buses().sort((a,b)=>a.remaining-b.remaining)[0]
const track=[]
motion.follow(short.id,p=>{
  track.push(p)
  if(p)look(p.cameraX,p.cameraZ,60)
})
for(let n=0;n<1200&&motion.following;n++){
  const old=copies,before=track.at(-1)
  step(81000+n*100)
  const current=track.at(-1)
  assert.equal(current.id,short.id)
  const shift=Math.hypot(current.cameraX-before.cameraX,current.cameraZ-before.cameraZ)
  assert.ok(shift<4.5)
  if(shift>0){
    assert.equal(copies,old)
    render()
  }
  if(current.trip>0&&!current.transfer)break
}
assert.ok(track.some(p=>p.transfer&&p.waitReason==='terminal'&&p.fade===0))
assert.equal(track.at(-1).phase==='return',short.phase==='outbound')
assert.equal(track.at(-1).origin,short.destination)
assert.equal(motion.following,short.id)
motion.follow(null)

const street=new T.PerspectiveCamera(63,1,.095,1600)
const selected=motion.buses().find(p=>!p.stopped&&p.remaining>25)
street.position.set(selected.x-Math.sin(selected.yaw)*16,selected.y+2,selected.z-Math.cos(selected.yaw)*16)
street.lookAt(selected.x,selected.y+1.6,selected.z)
street.updateMatrixWorld()
const restored=copies
motion.play(false)
const active=motion.street(street,new Set(layers),.075)
assert.ok(active>0&&active<ground.length*50)
assert.equal(frames.size,0)
assert.equal(copies,restored)
assert.equal(renderer.autoClear,true)
assert.equal(target,null)
assert.equal(pick(cx,cy),selected.id)
near(motion.bus(selected.id).remaining,selected.remaining)
const coach=scene.getObjectByName('Bus')
assert.ok(coach.count>0&&coach.count<18)
motion.play(true)
motion.street(street,new Set(layers),.075)
assert.ok(motion.bus(selected.id).remaining<selected.remaining)
assert.equal(copies,restored)
const prior=draws
assert.equal(motion.street(street,new Set(),.025),0)
assert.equal(draws,prior)
assert.equal(pick(cx,cy),null)
motion.release()
assert.equal(motion.bus(id),null)
assert.equal(frames.size,0)
console.log('Bus picking: 18 stable IDs, exact geometry, zoom, camera/cache coherence, occlusion, pause, layer gates, no wrap and street overlays')
