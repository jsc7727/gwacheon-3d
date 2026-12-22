// Exercise actor-local deformation on the shipped GLB. A second live actor
// and the shared face and hair templates must keep their original buffers.
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {Group,Vector3} from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {actorFactory} from '../actor.js'
import {face} from './face.js'
import {hair} from './hair.js'
import {fit} from './casual.js'

const raw=readFileSync(new URL('../../../../packages/assets/Walker.glb',import.meta.url))
const {scene}=await new GLTFLoader().parseAsync(Uint8Array.from(raw).buffer,'')
const ground=(x,y)=>.068*x+.041*y
const plain=actorFactory(scene,()=>0)
const dt=1/60
const pos=(g,key)=>g.getObjectByName(key).geometry.attributes.position.array
function height(a){
  let min=1,max=-1
  for(let i=1;i<a.length;i+=3){min=Math.min(min,a[i]);max=Math.max(max,a[i])}
  return max-min
}
function displacement(a,b){
  let peak=0
  for(let i=0;i<a.length;i+=3)
    peak=Math.max(peak,Math.hypot(a[i]-b[i],a[i+1]-b[i+1],a[i+2]-b[i+2]))
  return peak
}

for(const style of 'EFG'){
  const shared=scene.clone(true)
  face(shared,style)
  hair(shared,style)
  const name='Hair-'+style
  const keys=[name,'Face_Skin','Face_Eyes','Face_Catchlights']
  const originals=keys.map(key=>pos(shared,key).slice())
  const actor=fit(plain(),style),g=actor.group
  const still=fit(plain(),style)
  const off={E:0,F:1.41,G:2.55}[style]
  const eyes=pos(g,'Face_Eyes'),spark=pos(g,'Face_Catchlights')
  const lid=pos(g,'Face_Skin'),locks=pos(g,name)
  const head=g.getObjectByName('Head')
  for(const key of keys){
    assert.notEqual(pos(g,key),pos(shared,key))
    assert.notEqual(pos(g,key),pos(still.group,key))
  }
  const blink=(style==='G'?5.368:1.821)-off
  actor.pose(0,0,0,0,0,dt,blink)
  assert(height(eyes)<.25*height(originals[2]))
  assert(height(spark)<.11*height(originals[3]))
  assert(displacement(lid,originals[1])>.018)
  const glance=(style==='G'?6.27:2.171)-off
  actor.pose(0,0,0,0,0,dt,glance)
  assert(height(eyes)>.98*height(originals[2]))
  assert.deepEqual(lid,originals[1])
  const iris=displacement(eyes,originals[2])
  assert(iris>.003&&iris<.007)
  assert(Math.abs(spark[0]-originals[3][0])>.003)
  const anticipatory=head.rotation.y
  actor.pose(0,0,0,0,0,dt,glance+.27)
  assert(Math.abs(head.rotation.y-anticipatory)>.12)

  // Walking, running, a turn, jump, impact and relaxation. Assert forward
  // slip only over consecutive planted frames on the straight part.
  const hips=g.getObjectByName('Hips'),spine=g.getObjectByName('Spine')
  const shoe=g.getObjectByName('ShoeL'),v=new Vector3()
  const scale=g.scale.y
  let last,steps=0,slip=0,d=0,peak=0,impact,after,follow
  const hairRest=originals[0]
  const cap=style==='G'?pos(g,'Cap-G').slice():null
  const parent=new Group()
  parent.add(g)
  for(let i=0;i<245;i++){
    const speed=i<96?1.83:i<152?4.65:0,t=i*dt
    const jump=(i-109)*dt,rise=Math.max(0,jump*(4.8-4.905*jump))
    const recoil=i<168?0:Math.max(0,1-(i-168)*.1)
    d+=dt*speed
    actor.pose(0,d,rise,i>131?.43:0,speed,dt,t,rise,recoil)
    shoe.getWorldPosition(v)
    if(i<96){
      assert(v.y>.093*scale-1e-6)
      if(Math.abs(v.y-.093*scale)<1e-8){
        if(last!==undefined){slip=Math.max(slip,Math.abs(v.z-last));steps++}
        last=v.z
      }else last=undefined
    }
    if(i===168)impact=hips.position.y
    if(i===171)after=hips.position.y
    if(i===173)follow=spine.rotation.x
    if(i%7===0)peak=Math.max(peak,displacement(locks,hairRest)*scale*.75)
  }
  assert(steps>28&&slip<.0001)
  assert(after<impact-.065&&follow<-.095&&hips.position.y>.95)
  assert(peak>.002&&peak<.03601)
  // Crown and cap stay attached even when distal strands move.
  assert.deepEqual(locks.subarray(0,72*24*3),hairRest.subarray(0,72*24*3))
  if(cap)assert.deepEqual(pos(g,'Cap-G'),cap)
  actor.pose(400,740,2.4,0,0,.5,8)
  assert.deepEqual(locks,hairRest)
  for(const [i,key] of keys.entries()){
    assert.deepEqual(pos(shared,key),originals[i])
    assert.deepEqual(pos(still.group,key),originals[i])
  }
  console.log(style,{plantedPairs:steps,forwardSlipMm:+(slip*1000).toFixed(5),peakHairMm:+(peak*1000).toFixed(2)})
}

// An inclined ground sample must change the two shoe heights independently.
const slope=actorFactory(scene,ground)()
slope.pose(1,2,ground(1,2),.24,0,dt,0)
for(const name of ['ShoeL','ShoeR']){
  const p=slope.group.getObjectByName(name).getWorldPosition(new Vector3())
  assert(Math.abs(p.y-.093-ground(p.x,-p.z))<1e-6)
}
console.log('C proportions, isolated eyelids, gaze, hair, stance and landing verified')
