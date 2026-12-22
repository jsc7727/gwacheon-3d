import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {routes,positionAt} from '../overview-motion.js'
import {appearance} from './appearance.js'
import {createCrowd} from './crowd.js'
import {pedestrianRoutine} from './routine.js'
import {dayPattern} from '../day-pattern.js'
import {seatedVisitor} from './seat.js'
import stations from '../overview-buses.json' with {type:'json'}

const paths=routes().filter(r=>!r.car),noon=dayPattern(12)
const plan=pedestrianRoutine(paths,noon)
const first={},second={},pairs=new Set()
let paired=0,rests=0,minDistance=Infinity,maxDistance=0
for(let tick=0;tick<900;tick++){
  const time=tick*.2
  plan.advance(time,[])
  for(const route of paths)for(let j=0;j<route.count;j++){
    const d=plan.sample(route,j,first)
    if(!(first.companion>0))continue
    const k=(j+route.count-1)%route.count
    const behind=plan.sample(route,k,second)
    assert.equal(first.companion,-second.companion)
    assert.equal(first.activity,second.activity)
    assert.equal(first.walkWeight,second.walkWeight)
    assert.equal(first.reverse,second.reverse)
    assert(['rest','walk'].includes(first.activity))
    if(first.activity==='rest')rests++
    positionAt(route,d,first)
    positionAt(route,behind,second)
    const gap=Math.hypot(first.x-second.x,first.z-second.z)
    minDistance=Math.min(minDistance,gap)
    maxDistance=Math.max(maxDistance,gap)
    // Skip only a genuinely discontinuous endpoint, never a visible pair.
    assert(gap>1.50&&gap<2,route.path.id+' pair gap '+gap)
    paired++
    pairs.add(route.path.id)
  }
}
assert(pairs.size>=24&&rests&&paired>10000)

// A stationary passenger may start an exchange only at the matching open door.
const platform=paths.find(r=>r.path.id==='apron-055')
const stop=stations.stops.find(s=>s.id==='220000125')
const bus={stopId:stop.id,x:stop.x,y:stop.z,z:-stop.y,waitReason:'busStop',speed:0,fade:1}
const ride=pedestrianRoutine(paths,dayPattern(8))
assert(ride.platformLoad(stop.id)>0)
assert.equal(ride.platformLoad('other'),0)
for(const [time,doorsOpen,canBoard,activity] of [[0,false,false,'bus'],[.1,false,true,'bus'],
  [.2,true,false,'bus'],[.3,true,true,'board'],[1.3,true,false,'alight']]){
  ride.advance(time,[{...bus,doorsOpen,canBoard}])
  ride.sample(platform,0,first)
  assert.equal(first.activity,activity)
  assert.equal(ride.platformLoad(stop.id),activity==='bus'?1:0)
}

const bytes=readFileSync(new URL('../../../packages/assets/Walker.glb',import.meta.url))
const {scene:rig}=await new GLTFLoader().parseAsync(Uint8Array.from(bytes).buffer,'')
const forms=[]
rig.traverse(o=>{if(o.isMesh)forms.push(o)})
for(const m of forms)m.removeFromParent()
const scene=new T.Scene(),crowd=createCrowd(scene,rig,8)
const lower=side=>rig.getObjectByName('Lower'+side)
const phones=()=>scene.getObjectByName('CitizenPhones')
const matrix=new T.Matrix4(),inverse=new T.Matrix4(),point=new T.Vector3(),palm=new T.Vector3()
const head=rig.getObjectByName('Head'),firstFoot=rig.getObjectByName('ShoeL')
const home={x:11,y:1.2,z:-21,yaw:.72,phase:.7,fade:1}
function pose(look,activity,clock,companion=0,wet=false,detail=1){
  crowd.begin(wet)
  crowd.add({...home,activity,look,clock,companion},detail)
  crowd.end()
}
let gestures=0
for(let style=0;style<6;style++){
  const look={...appearance(style,0),style,seed:.1}
  for(const activity of ['bus','rest','sitBench']){
    pose(look,activity,undefined)
    const foot=firstFoot.matrixWorld.clone(),reserved=lower(style===1?'R':'L').quaternion.clone()
    for(const t of [0,.5,1,2,3]){
      pose(look,activity,t)
      const phone=phones()
      assert.equal(phone.count,1)
      assert(phone.visible&&phone.isInstancedMesh&&phone.material.vertexColors)
      assert(firstFoot.matrixWorld.equals(foot))
      assert(reserved.equals(lower(style===1?'R':'L').quaternion),'Changed strap or briefcase hand')
      assert(head.rotation.x<-.30)
      phone.getMatrixAt(0,matrix)
      scene.getObjectByName('Citizen-body-'+style).getMatrixAt(0,inverse)
      point.setFromMatrixPosition(matrix).applyMatrix4(inverse.invert())
      palm.set(0,-.316,-.024).applyMatrix4(lower(style===1?'L':'R').matrixWorld)
      const distance=palm.distanceTo(point)
      assert(distance>.04&&distance<.063,'Lost hand contact')
      const direction=new T.Vector3(0,0,1).transformDirection(matrix).transformDirection(inverse)
      const aim=new T.Vector3(0,.067,-.093).applyMatrix4(head.matrixWorld).sub(point).normalize()
      assert(direction.dot(aim)>.99)
      gestures++
    }
    pose(look,activity,0,0,true)
    assert(!phones().visible)
    pose(look,activity,0,0,false,.1)
    assert(!phones().visible)
  }
  let min=Infinity,max=-Infinity
  for(let j=0;j<=90;j++){
    pose(look,'wait',j*.1)
    min=Math.min(min,head.rotation.y)
    max=Math.max(max,head.rotation.y)
    assert(!phones().visible)
    assert(Math.abs(firstFoot.matrixWorld.elements[13]-.093)<1e-7)
  }
  assert(max-min>1,'Missing left/right check')
  pose(look,'walk',0)
  const alone=head.quaternion.clone(),foot=firstFoot.matrixWorld.clone()
  pose(look,'walk',5.9,1)
  assert(head.quaternion.angleTo(alone)>.65)
  assert(firstFoot.matrixWorld.equals(foot))
  pose(look,'walk',0)
  assert(head.quaternion.equals(alone),'Previous gesture leaked')
}
const visitor=seatedVisitor(6,noon)
crowd.begin()
crowd.add(visitor,1)
crowd.end()
assert(phones().visible)
crowd.begin()
crowd.end()
assert(!phones().visible&&phones().count===0)
console.log('Citizen groups, bus exchange, scanning, phone grip and rain checked',
  {pairs:pairs.size,paired,rests,minDistance,maxDistance,gestures})
