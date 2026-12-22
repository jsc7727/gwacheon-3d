import assert from 'node:assert/strict'
import {OrthographicCamera,Vector3,Vector4} from 'three'
import {smoothZoom} from './smooth-zoom.js'
import {zoomFrame} from './zoom-frame.js'
import {sharedTask,streetLoader} from './street-preload.js'
import {preparation} from './walk/preparation.js'

let calls=0,open=0,mount=0
const resource=sharedTask(()=>{calls++;return 12})
const session=streetLoader(async()=>{
  open++
  return {preload:resource,enter:sharedTask(async()=>{mount++;return resource()})}
})
session.preload()
session.preload()
assert.deepEqual(await Promise.all([session.enter(),session.enter()]),[12,12])
assert.deepEqual([calls,open,mount],[1,1,1])
let attempt=0
const intermittent=sharedTask(()=>{if(!attempt++)throw Error('test timeout');return true})
await assert.rejects(intermittent(),/timeout/)
assert(await intermittent())
assert.equal(attempt,2)
const q=preparation()
const idle=q.stage(()=>1)
const pending=idle()
assert.equal(pending,idle())
q.promote()
assert.equal(await pending,1)
const waits=[]
globalThis.requestIdleCallback=cb=>waits.push(cb)
globalThis.cancelIdleCallback=()=>{}
const queue=preparation()
const work=Promise.all([queue.pause(),queue.pause()])
queue.promote()
await work
assert.equal(waits.length,2)

const callbacks=new Map(),listeners=new Map()
let idx=0,reduce=false
globalThis.matchMedia=()=>({get matches(){return reduce}})
globalThis.requestAnimationFrame=f=>{callbacks.set(++idx,f);return idx}
globalThis.cancelAnimationFrame=id=>callbacks.delete(id)
globalThis.window={addEventListener:(k,f)=>listeners.set(k,f)}
const close=(v,t)=>assert(Math.abs(v-t)<1e-7,v+' differed from '+t)
let frames=0
for(const [width,height] of [[390,844],[1400,900]]){
  const cam=new OrthographicCamera(-1100,1100,1100*height/width,-1100*height/width,1,9000)
  cam.position.set(-435,1550,1800)
  const target=new Vector3(2,5,7)
  cam.lookAt(target);cam.updateMatrixWorld()
  const canvas={...window,getBoundingClientRect:()=>({left:0,top:0,width,height})}
  const controls={...window,target,minZoom:.45,maxZoom:190,zoomSpeed:1,update:()=>cam.lookAt(target)}
  const prior=cam.clone(),crop=new Vector4()
  let previews=0,draws=0
  const point=new Vector3(.36,-.26,-.48).unproject(prior)
  const check=()=>{
    const old=point.clone().project(prior)
    const current=point.clone().project(cam)
    close(current.x,.36)
    close(current.y,-.26)
    close(target.y,5)
    if(zoomFrame(prior,cam,crop)){
      close((current.x+1)*crop.z/2+crop.x,(old.x+1)/2)
      close((current.y+1)*crop.z/2+crop.y,(old.y+1)/2)
      close((old.z+1)/2+crop.w,(current.z+1)/2)
      previews++
    }
  }
  const zoom=smoothZoom({camera:cam,controls,canvas,available:()=>true,onZoom:check,
    prepare:()=>{},draw:()=>draws++,preview:()=>zoomFrame(prior,cam,crop)})
  const invoke=()=>{
    const [id,f]=callbacks.entries().next().value
    callbacks.delete(id)
    f(++frames*16)
    assert(frames<200)
  }
  const fire=f=>zoom.zoom(f,width*.68,height*.63)
  reduce=false
  fire(1.35)
  invoke()
  assert(cam.zoom>1&&cam.zoom<1.35)
  fire(1.35)
  while(callbacks.size)invoke()
  close(cam.zoom,1.35**2)
  assert(previews>1&&draws>0)
  fire(1.4)
  invoke()
  listeners.get('start')()
  assert.equal(callbacks.size,0)
  const initial=cam.zoom
  fire(4.25)
  let last=initial
  while(callbacks.size){
    // Include an intentionally stalled render between two normal frames.
    if(last===initial)frames+=7
    invoke()
    assert(cam.zoom>=last&&cam.zoom/last<=1.2400001)
    last=cam.zoom
  }
  close(cam.zoom,initial*4.25)
  reduce=true
  fire(15)
  assert.equal(callbacks.size,0)
  assert(!zoomFrame(prior,cam,crop))
  const tilted=cam.clone()
  tilted.rotateX(.1)
  assert(!zoomFrame(cam,tilted,crop))
  fire(.0001)
  close(cam.zoom,.45)
}
console.log('Street preload sharing, retry, promotion, wheel anchoring, depth, accumulation and cancellation checked',{frames})
