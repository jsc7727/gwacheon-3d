// node apps/web/overview-motion-check.mjs
// Exercise the shipping paths and scheduler without a browser or GPU.
import assert from 'node:assert/strict'
import * as T from 'three'
import {busProgress} from './overview-bus-stop.js'
import {routes,pose,createMotion} from './overview-motion.js'
import cars from './overview-car-paths.json' with {type:'json'}
import people from './overview-person-paths.json' with {type:'json'}

const close=(a,b,epsilon=1e-6)=>assert.ok(Math.abs(a-b)<epsilon,a+' vs '+b)
const all=routes()
const source=[...cars.paths,...people.paths]
assert.equal(all.length,source.length)
assert.equal(new Set(all.map(r=>r.path.id)).size,source.length)
let samples=0,minGap=Infinity
for(const r of all){
  const {nodes,distance,span,margin,count,gap,car,path}=r
  assert.ok(Number.isInteger(count)&&count>=1&&span>0&&r.speed>0)
  assert.ok(margin>=(car?(path.bus?5.25:2.3):.3))
  close(distance.at(-1),path.lengthM,.00051)
  close(span+2*margin,distance.at(-1))
  close(gap*count,span)
  assert.ok(gap>(car?18:1))
  if(car)minGap=Math.min(minGap,gap)

  // Query by distance, with an extra complete cycle to keep time positive.
  const at=metres=>pose(r,(metres-margin+span-r.offset)/r.speed,0,{},null)
  const start=margin,end=span+margin
  for(const metres of [start+.00001,end-.00001])assert.ok(at(metres).fade<.000001)
  const ramp=car?9:1.4
  close(at(start+ramp/2).fade,.5)
  close(at(end-ramp/2).fade,.5)
  close(at(start+span/2).fade,1)
  for(let i=1;i<nodes.length;i++){
    const a=nodes[i-1],b=nodes[i]
    const len=Math.hypot(b[0]-a[0],b[1]-a[1])
    assert.ok(len>0)
    close(distance[i]-distance[i-1],len)
    const lo=Math.max(distance[i-1],start),hi=Math.min(distance[i],end)
    if(hi<=lo)continue
    const d=(lo+hi)/2,t=(d-distance[i-1])/len
    const p=at(d)
    close(p.x,a[0]+t*(b[0]-a[0]))
    close(-p.z,a[1]+t*(b[1]-a[1]))
    close(p.y,a[2]+t*(b[2]-a[2])+.014)
    close(Math.sin(p.yaw),(b[0]-a[0])/len)
    close(Math.cos(p.yaw),(a[1]-b[1])/len)
    if(!car){
      // No discontinuity across knots. Each half gait cycle advances .63 m.
      if(d+.63<end)close(at(d+.63).phase-p.phase,Math.PI)
      if(hi<end){
        const l=at(hi-1e-5),u=at(hi+1e-5)
        assert.ok(Math.hypot(l.x-u.x,l.z-u.z,l.y-u.y)<.00004)
      }
    }
    samples++
  }
  if(car){
    for(const d of [start+.00001,start+span*.5,end-.00001]){
      const pos=pose(r,(d-margin+span-r.offset)/r.speed,0,{},null,true)
      const ahead=Math.min(distance.at(-1),d+(path.bus?7.8:4.8))
      const k=distance.findIndex(v=>v>=ahead)
      const t=(ahead-distance[k-1])/(distance[k]-distance[k-1])
      const atRoad=nodes[k-1][2]*(1-t)+nodes[k][2]*t
      close(pos.y-.014+pos.grade*(ahead-d),atRoad)
      assert.ok(Math.abs(pos.grade)<.09)
    }
  }
  for(const seconds of [0,.1,2.4,19,93,1200]){
    const positions=[]
    for(let j=0;j<count;j++){
      const p=pose(r,seconds,j,{})
      assert.ok(Object.values(p).every(Number.isFinite)&&p.fade>=0&&p.fade<=1)
      for(const q of positions)assert.ok(Math.hypot(p.x-q.x,p.z-q.z)>(car?18:1))
      positions.push(p)
    }
  }
}

for(const r of all.filter(r=>r.stop)){
  const {stop,speed,gap}=r
  assert.ok(stop.gap>=1.3&&stop.gap<=4)
  let prior=0
  for(let d=0;d<=r.span;d+=.025){
    const moved=busProgress(d,stop,speed)
    assert.ok(moved>=prior&&Math.abs(moved-d)<gap-18)
    if(Math.abs(d-stop.centre)<=speed*1.25)close(moved,stop.centre)
    prior=moved
  }
  console.log('GBIS illustrative pause',stop.stop,r.path.id,stop.gap.toFixed(2),'m from lane centre')
}

// Capture instance counts and frame scheduling. A renderer stub checks the
// base-frame copy, layer filtering and restoration without drawing any pixels.
const camera=new T.OrthographicCamera(-1100,1100,1100,-1100,1,5000)
camera.position.set(0,1200,0)
camera.up.set(0,0,-1)
camera.lookAt(0,0,0)
camera.updateMatrixWorld()
const events=new EventTarget(),frames=new Map()
let serial=0,reduced=false
globalThis.document=events
globalThis.matchMedia=()=>({matches:reduced})
globalThis.requestAnimationFrame=callback=>{frames.set(++serial,callback);return serial}
globalThis.cancelAnimationFrame=id=>frames.delete(id)
function tick(ms){
  assert.equal(frames.size,1)
  const [[id,callback]]=frames
  frames.delete(id)
  callback(ms)
}
function hide(value){
  events.hidden=value
  events.dispatchEvent(new Event('visibilitychange'))
}
let target=null,copies=0,backgrounds=0,submitted,latest
const renderer={
  autoClear:true,
  setRenderTarget(t){target=t},
  render(object,cam){
    assert.equal(target,null)
    if(object.isMesh){
      copies++
      assert.equal(object.material.depthFunc,T.AlwaysDepth)
      return
    }
    latest=object
    assert.equal(cam,camera)
    assert.equal(renderer.autoClear,false)
    const n=name=>object.getObjectByName(name).count
    submitted=[n('Saloon')+n('SUV')+n('Bus'),n('Pedestrians'),n('Bus')]
    assert.equal(n('Contact'),submitted[0]+submitted[1])
  }
}
const background={render(){backgrounds++}}
const motion=createMotion(renderer,camera,new T.DepthTexture(1,1),false)
const layers=['Detail','Vehicles','People','Road','Width','Garden','GardenGround','Water']
const total=list=>list.reduce((n,r)=>n+r.count,0)
const nc=total(all.filter(r=>r.car)),np=total(all.filter(r=>!r.car))
const nb=all.filter(r=>r.path.bus).length
function check(enabled,expected){
  submitted=[0,0,0]
  motion.present(background,new Set(enabled),1280,720)
  assert.deepEqual(submitted,expected)
  assert.equal(target,null)
  assert.equal(renderer.autoClear,true)
  assert.ok(frames.size<=1)
}
check(layers,[nc,np,nb])
check(['Detail','Road','Width','Vehicles'],[nc,0,nb])
const base=all.filter(r=>r.car&&!r.path.width)
check(['Detail','Road','Vehicles'],[total(base),0,base.filter(r=>r.path.bus).length])
for(const [kind,layer] of Object.entries({garden:'GardenGround',stream:'Water',sidewalk:'Road',apron:'Garden'})){
  const expected=total(all.filter(r=>r.path.kind===kind))
  assert.ok(expected>0)
  check(['Detail','People',layer],[0,expected,0])
}
for(const partial of [['Detail','People'],['Detail','Road'],['Detail','Vehicles'],['Vehicles','People','Road']]){
  check(partial,[0,0,0])
  assert.equal(frames.size,0)
}
check(layers,[nc,np,nb])
const draws=backgrounds,restores=copies
tick(1000);tick(1012);tick(1040)
assert.equal(backgrounds,draws)
assert.equal(copies,restores+2)
hide(true);assert.equal(frames.size,0)
hide(false);tick(100000)
motion.play(false);assert.equal(frames.size,0)
motion.play(true);motion.play(true);assert.equal(frames.size,1)
motion.release()
hide(true);hide(false)
assert.equal(frames.size,0)
reduced=true
const quiet=createMotion(renderer,camera,new T.DepthTexture(1,1),true)
quiet.present(background,new Set(layers),390,844)
assert.equal(quiet.playing,false)
assert.equal(frames.size,0)
const picked=quiet.buses().find(b=>b.stopId)??quiet.buses()[0]
const assigned=all.find(r=>r.path.id===picked.id)
assert.equal(picked.stopId,assigned.stop?.stop??null)
assert.equal(picked.speed,0)
assert.equal(picked.stopped,false) // Paused by viewer, not a simulated bus stop.
const changes=[]
assert.equal(quiet.follow(picked.id,p=>changes.push(p)),true)
assert.deepEqual(changes,[picked])
quiet.release()
quiet.release()
assert.deepEqual(changes,[picked,null])
assert.equal(quiet.following,null)
assert.deepEqual(quiet.buses(),[])

// A paused scene still responds to a freshly presented lighting state.
const climate={night:{value:0},twilight:{value:0},seasons:{value:new T.Vector4(1,0,0,0)}}
const still=createMotion(renderer,camera,new T.DepthTexture(1,1),true,climate)
const paint=()=>still.present(background,new Set(layers),1280,720)
paint()
const lamps=latest.getObjectByName('VehicleLight')
const sun=latest.getObjectByProperty('isDirectionalLight',true)
const sky=latest.getObjectByProperty('isHemisphereLight',true)
const body=latest.getObjectByName('Pedestrians')
const before=body.instanceMatrix.array.slice()
assert.equal(lamps.visible,false)
close(sun.intensity,3.3);close(sky.intensity,1.53)
const original=sun.color.clone()
for(const amount of [.5,1,.3,0]){
  climate.night.value=amount
  paint()
  assert.equal(frames.size,0)
  assert.equal(lamps.count,amount>0?nc:0)
  assert.equal(lamps.material.uniforms.actorNight.value,amount)
  close(sun.intensity,3.3*(1-amount)+.48*amount)
  close(sky.intensity,1.53*(1-amount)+.62*amount)
  assert.deepEqual(body.instanceMatrix.array,before)
}
assert.ok(sun.color.equals(original))
still.release()
console.log('Overview motion:',cars.paths.length,'vehicle paths,',people.paths.length,'pedestrian paths,',samples,
            'segment probes,',nc,'vehicle slots,',np,'pedestrian slots, minimum vehicle spacing',minGap.toFixed(2),'m')
console.log('Checked open endpoints, direction, fading, gait, layer filters, frame cache, visibility and pause/resume')

// Signal heads remain live when both moving layers are off. Static redraws
// and walking use the same simulation time. A pause never jumps the clock.
const signalFrames=[]
const signals={
  enabled:layers=>layers.has('Signals')&&layers.has('Detail')&&!layers.has('ViaductOnly'),
  render(gl,view,seconds,layers,night){
    if(!signals.enabled(layers))return 0
    signalFrames.push({view,seconds,night})
    return 1
  }
}
reduced=false
const lit=createMotion(renderer,camera,new T.DepthTexture(1,1),false,climate,null,signals)
const onlySigns=new Set(['Detail','Signals'])
const display=()=>lit.present(background,onlySigns,800,600)
display()
assert.equal(lit.buses().length,0)
tick(130000);tick(130100)
close(signalFrames.at(-1).seconds,.1)
lit.play(false)
display()
const eye=new T.PerspectiveCamera(60,1,.1,1000)
lit.street(eye,onlySigns,.05)
assert.equal(signalFrames.at(-1).view,eye)
close(signalFrames.at(-1).seconds,.1)
lit.play(true)
lit.street(eye,onlySigns,.05)
close(signalFrames.at(-1).seconds,.15)
display()
assert.equal(signalFrames.at(-1).view,camera)
close(signalFrames.at(-1).seconds,.15)
lit.present(background,new Set([...onlySigns,'ViaductOnly']),800,600)
assert.equal(frames.size,0)
lit.release()
console.log('Signals: live with actors hidden, same clock in street and overview, freeze and release passed')
