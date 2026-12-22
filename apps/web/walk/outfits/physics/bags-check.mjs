import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {citizenGait} from '../../../citizens/gait.js'
import {outfit as denim} from '../denim.js'
import {outfit as cardigan} from '../cardigan.js'
import {outfit as rugby} from '../rugby.js'
import {createBody} from './body.js'
import {createBags} from './bags.js'
import {fit} from '../casual.js'
import {actorFactory} from '../../actor.js'

const bytes=readFileSync(new URL('../../../../../packages/assets/Walker.glb',import.meta.url))
const {scene}=await new GLTFLoader().parseAsync(
  bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'')
const dt=1/60,gravity=Object.freeze({x:0,y:-9.81,z:0})
const p=new T.Vector3(),q=new T.Vector3(),r=new T.Vector3(),axis=new T.Line3()
const transform=new T.Matrix4()

// Independent samples along the moving pack axes against the actual
// Walker body. No reuse of the runtime segment-pair projection.
function clearance(bags,body){
  let min=Infinity
  for(const limb of body){
    if(!/^(Spine|Hips|Thigh.|Shin.)$/.test(limb.part))continue
    axis.set(limb.a,limb.b)
    for(const {a,b,radius} of bags)for(let i=0;i<=16;i++){
      p.lerpVectors(a,b,i/16)
      axis.closestPointToPoint(p,true,q)
      min=Math.min(min,p.distanceTo(q)-limb.radius-radius)
    }
  }
  return min
}

for(const [style,dress] of [['E',denim],['F',cardigan],['G',rugby]]){
  const group=scene.clone(true),parent=new T.Group()
  parent.add(group)
  dress(group,true)
  if(style==='F')group.scale.setScalar(.947)
  parent.updateMatrixWorld(true)
  const body=createBody(group,style),spine=group.getObjectByName('Spine')
  const packs=spine.children.filter(m=>m.userData.wear==='bag')
  const straps=spine.children.filter(m=>m.userData.wear==='strap').map(mesh=>{
    const {position,normal}=mesh.geometry.attributes
    return {mesh,position:position.array.slice(),normal:normal.array.slice()}
  })
  const bags=createBags(group,style),pose=citizenGait(group)
  if(style==='G'){
    assert(!straps.length&&!packs.length)
    bags.step(dt,gravity,body.update())
    bags.reset()
    assert.deepEqual(bags.capsules,[])
    continue
  }
  assert(packs.length>1&&straps.length>1)
  assert.equal(bags.capsules.length,3)
  const bind=bags.capsules.map(c=>{
    assert(c.part==='bag'&&c.radius>0)
    return {c,a:c.a.clone().applyMatrix4(transform.copy(spine.matrixWorld).invert().multiply(group.matrixWorld)),
      b:c.b.clone().applyMatrix4(transform)}
  })
  const pack=packs[0]
  // Compare swing against the fitted orientation on the thick garment.
  // Reset is intentionally the unmodified version with physics disabled.
  bags.step(dt,gravity,[])
  const original=pack.quaternion.clone(),fitted=pack.position.clone()
  // Isolate a raised leg by placing a test capsule just inside the shell.
  const first=bags.capsules.at(style==='E'?0:-1)
  const centre=p.lerpVectors(first.a,first.b,.5).clone()
  const out=style==='E'?new T.Vector3(.48,0,.88).normalize():new T.Vector3(1,0,0)
  const pin=centre.clone().addScaledVector(out,-(first.radius+.018))
  const obstacle={a:pin,b:pin.clone(),part:'ThighR',radius:.034}
  bags.step(dt,gravity,[obstacle])
  assert(p.lerpVectors(first.a,first.b,.5).distanceTo(centre)>.015)
  assert(new T.Line3(first.a,first.b).closestPointToPoint(pin,true,q).distanceTo(pin)>=first.radius+.034)
  bags.reset()
  assert(pack.position.length()===0)
  let minGap=Infinity,peak=0,peakWalk=0,upper=0,lower=0
  for(let frame=0;frame<300;frame++){
    // Vary outer transforms independently. External acceleration is already
    // in the unscaled local frame so root yaw must not swing the pack.
    parent.position.set(-315,18,122)
    parent.rotation.y=frame*.007
    group.position.set(358+frame*.02,7,-31)
    group.rotation.y=-frame*.012
    pose(frame*.105,style==='E'?0:1,.46,1,'walk')
    parent.updateMatrixWorld(true)
    const impulse=frame>=112&&frame<135?{x:-10,y:-9.81,z:-6}:gravity
    bags.step(dt,impulse,body.update())
    const angle=pack.quaternion.angleTo(original)
    peak=Math.max(peak,angle)
    if(frame<112)peakWalk=Math.max(peakWalk,angle)
    assert(angle<=.218)
    for(const mesh of packs){
      assert(mesh.position.equals(pack.position)&&mesh.quaternion.equals(pack.quaternion))
    }
    minGap=Math.min(minGap,clearance(bags.capsules,body.capsules))
    transform.copy(group.matrixWorld).invert().multiply(pack.matrixWorld)
    for(const [i,{c,a,b}] of bind.entries()){
      assert.equal(bags.capsules[i],c)
      assert(p.copy(a).applyMatrix4(transform).distanceTo(c.a)<1e-8)
      assert(p.copy(b).applyMatrix4(transform).distanceTo(c.b)<1e-8)
    }
    if(frame%11!==0)continue
    for(const {mesh,position} of straps){
      const attr=mesh.geometry.attributes
      for(let i=0;i<attr.position.count;i++){
        p.fromArray(position,i*3)
        q.fromBufferAttribute(attr.position,i)
        assert(Math.abs(r.fromBufferAttribute(attr.normal,i).length()-1)<.002)
        assert(q.distanceTo(p)<.20)
        if(p.y>.305&&(style==='F'||p.y>.343)){
          assert(q.equals(p))
          upper++
        }
        if(style==='F'?p.y<.104:p.y<.138&&p.z>.094){
          assert(p.applyMatrix4(pack.matrix).distanceTo(q)<1e-6)
          lower++
        }
      }
    }
  }
  assert(upper&&lower)
  assert(minGap>.0038&&peak>.1&&peakWalk>.025)
  // Gravity alone recovers the bind pose after the attachment stops.
  spine.rotation.set(0,0,0)
  group.getObjectByName('Hips').rotation.set(0,0,0)
  parent.updateMatrixWorld(true)
  for(let i=0;i<240;i++)bags.step(dt,gravity,[])
  assert(pack.position.distanceTo(fitted)<.0001)
  bags.reset()
  for(const {mesh,position,normal} of straps){
    assert.deepEqual(mesh.geometry.attributes.position.array,position)
    assert.deepEqual(mesh.geometry.attributes.normal.array,normal)
  }
  console.log(style,{peakDegrees:+T.MathUtils.radToDeg(peak).toFixed(2),
    walkDegrees:+T.MathUtils.radToDeg(peakWalk).toFixed(2),minGapMm:+(minGap*1000).toFixed(2)})
}
// Exercise the actual fixed-step player. Check all particles even when
// a solver skips a contact, a pin is fixed or the stats report zero.
const make=actorFactory(scene,()=>0)
for(const style of 'EF'){
  const actor=fit(make(),style)
  const {panels,bags}=actor.cloth
  const sleeve=panels.find(o=>o.kind==='sleeve'&&o.side==='R')
  const top=panels.find(o=>o.kind==='top')
  assert(sleeve&&top)
  const gaps=new Map(panels.map(o=>[o,Infinity]))
  const pack=actor.group.getObjectByName('Spine').children.find(m=>m.userData.wear==='bag')
  const rest=style==='F'?new T.Vector3(.248,-.055,.035):new T.Vector3(.115,.053,.152)
  const motion=new T.Box3(),last=new T.Vector3()
  let distance=0,largestStep=0
  for(let frame=0;frame<255;frame++){
    const speed=frame<24?0:frame<95?1.9:frame<210?4.65:0
    const jump=(frame-130)*dt,rise=Math.max(0,jump*(4.8-4.905*jump))
    const recoil=frame>188?Math.max(0,1-(frame-189)/10):0
    distance+=speed*dt
    actor.pose(0,distance,rise,0,speed,dt,frame*dt,rise,recoil)
    p.copy(rest).applyMatrix4(pack.matrix)
    if(frame)largestStep=Math.max(largestStep,p.distanceTo(last))
    last.copy(p)
    motion.expandByPoint(p)
    for(const panel of panels){
      let min=gaps.get(panel)
      for(const {a,b,radius} of bags.capsules){
        axis.set(a,b)
        for(let i=0;i<panel.positions.length;i+=3){
          p.fromArray(panel.positions,i)
          axis.closestPointToPoint(p,true,q)
          min=Math.min(min,p.distanceTo(q)-radius-panel.material.thickness)
        }
      }
      gaps.set(panel,min)
    }
  }
  const range=motion.getSize(r).length()
  assert(range>.025&&range<.20&&largestStep<.032,style+' unstable or frozen suspension')
  for(const [panel,gap] of gaps)assert(gap>=-.0005,style+' '+panel.kind+' gap '+gap)
  console.log(style,'255 player frames',{topGapMm:+(1000*gaps.get(top)).toFixed(2),
    sleeveGapMm:+(1000*gaps.get(sleeve)).toFixed(2),largestStepMm:+(1000*largestStep).toFixed(2)})
}
assert(!scene.getObjectByName('Spine').children.some(m=>m.userData.wear))
console.log('Walker E/F motion and anchors, root-space contact, damping, reset and G bypass passed')
