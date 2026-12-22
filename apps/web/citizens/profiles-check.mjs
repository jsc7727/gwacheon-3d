// Replay the actual pedestrian lanes without a browser, GPU, or camera.
import assert from 'node:assert/strict'
import {routes,pose} from '../overview-motion.js'
import {profile} from './profiles.js'

const actors=[]
for(const route of routes().filter(r=>!r.car)){
  for(let slot=0;slot<route.count;slot++){
    const p=profile(route.index,slot)
    assert(Object.isFrozen(p))
    assert(Number.isInteger(p.style)&&p.style>=0&&p.style<=5)
    assert(Number.isInteger(p.hair)&&p.hair>=0&&p.hair<=8)
    assert(['E','F','G'].includes(p.face))
    assert(p.scale>=.9&&p.scale<=1.02&&p.seed>=0&&p.seed<1)
    for(const key of ['coat','pants','accent','skin','hairColor']){
      assert(Number.isInteger(p[key])&&p[key]>=0&&p[key]<=0xffffff)
    }
    if(slot>0){
      const previous=actors.at(-1).p
      assert.notEqual(previous.style,p.style)
      assert.notEqual(previous.hair,p.hair)
    }
    actors.push({route,slot,p})
  }
}
assert.equal(actors.length,476)
for(const bad of [-1,.25,65536,NaN])assert.throws(()=>profile(0,bad),RangeError)
const all=actors.map(a=>a.p)
const distinct=(list,key)=>new Set(list.map(p=>p[key])).size
assert.equal(distinct(all,'seed'),476)
assert.equal(new Set(all.map(p=>[p.style,p.hair,p.face,p.coat,p.pants,p.skin,p.hairColor].join())).size,476)
for(const [key,count,lo,hi] of [['style',6,70,90],['hair',9,40,65],['face',3,100,235],['coat',48,2,22]]){
  const totals=new Map()
  for(const p of all)totals.set(p[key],(totals.get(p[key])??0)+1)
  assert.equal(totals.size,count)
  assert([...totals.values()].every(n=>n>=lo&&n<=hi),key)
}
// A fresh module starts with an empty cache. Visit the same slots in reverse.
const {profile:reversed}=await import('./profiles.js?reverse')
for(const {p,route,slot} of [...actors].reverse()){
  assert.deepEqual(reversed(route.index,slot),p)
  assert.equal(profile(route.index,slot),p)
}
const encountered=new Set(),aroundStart=new Set()
let style=0,hair=0,both=0,coat=0
for(let time=0;time<=180;time++){
  const positions=actors.map(({route,slot})=>pose(route,time,slot,{}))
  for(let i=0;i<actors.length;i++){
    const a=positions[i]
    if(a.fade<=.5)continue
    if(time<=40&&Math.hypot(a.x+.5,a.z-30.5)<40)aroundStart.add(all[i])
    for(let j=0;j<i;j++){
      const b=positions[j],key=i*actors.length+j
      if(b.fade<=.5||(a.x-b.x)**2+(a.z-b.z)**2>=24**2||encountered.has(key))continue
      encountered.add(key)
      const sameHair=all[i].hair===all[j].hair,sameCoat=all[i].coat===all[j].coat
      const sameStyle=all[i].style===all[j].style
      style+=Number(sameStyle)
      hair+=Number(sameHair)
      both+=Number(sameStyle&&sameHair)
      coat+=Number(sameCoat)
      assert(!(sameHair&&sameCoat),'Identical haircut and coat in the same neighbourhood')
    }
  }
}
const near=[...aroundStart],pairs=encountered.size
assert.equal(near.length,6)
for(const key of ['style','hair','coat'])assert.equal(distinct(near,key),6,key)
assert.equal(distinct(near,'face'),3)
assert(pairs>500&&style/pairs<.17&&hair/pairs<.11&&both/pairs<.01&&coat/pairs<.025)
console.log('Citizens:',all.length,'profiles, nearby pairs',{pairs,style,hair,both,coat},'start radius',near.length)
