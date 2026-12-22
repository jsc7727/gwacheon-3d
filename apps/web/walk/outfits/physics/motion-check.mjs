import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {Line3,Vector3} from 'three'
import {actorFactory} from '../../actor.js'
import {fit} from '../casual.js'
import {textiles} from './fabric.js'

const bytes=readFileSync(new URL('../../../../../packages/assets/Walker.glb',import.meta.url))
const {scene}=await new GLTFLoader().parseAsync(Uint8Array.from(bytes).buffer,'')
const make=actorFactory(scene,()=>0)
const pt=new Vector3(),q=new Vector3(),axis=new Line3()
const dt=1/60
for(const key of ['density','friction','bend','stretch','damping','thickness']){
  const samples=Object.values(textiles).map(o=>o[key])
  assert(samples.every(x=>x>0)&&new Set(samples).size>1)
}
for(const style of 'EFG'){
  const actor=fit(make(),style),cloth=actor.cloth
  const {body,panels}=cloth
  assert.equal(body.capsules.length,19)
  assert.equal(body.meshes.length,10)
  assert.equal(panels.length,5)
  const roles=new Set()
  actor.group.traverseVisible(o=>{if(o.isMesh)roles.add(o.userData.wear)})
  for(const role of ['body','pants','top','skin','sleeve','shoes'])assert(roles.has(role))
  for(const role of ['bag','strap'])assert.equal(roles.has(role),style!=='G')
  const test=panels[0].skins[0].mesh.geometry.attributes.position
  const rest=test.array.slice()
  let maxPin=0,worst=Infinity,offset=0,peakExtension=0,bodyHits=0,folds=0,peakRipple=0
  let d=0
  const cost=[]
  for(let i=0;i<300;i++){
    const speed=i<24?0:i<95?1.9:i<210?4.65:0,t=i*dt,tj=(i-130)*dt
    d+=speed*dt
    const y=Math.max(0,tj*(4.8-4.905*tj)),recoil=i>188?Math.max(0,1-(i-189)/10):0
    const begin=performance.now()
    actor.pose(0,d,y,0,speed,dt,t,y,recoil)
    cost.push(performance.now()-begin)
    for(const p of panels){
      const {stats,positions:x,pins}=p
      assert(x.every(Number.isFinite))
      assert.equal(stats.steps,i+1)
      maxPin=Math.max(maxPin,stats.maxPinError)
      offset=Math.max(offset,stats.maxOffset)
      peakExtension=Math.max(peakExtension,stats.maxElongation)
      peakRipple=Math.max(peakRipple,...p.compression)
      bodyHits+=stats.bodyContacts
      folds+=stats.selfContacts
      assert(stats.maxSpeed<=3.00001)
      for(const {a,b,radius} of p.contacts){
        axis.set(a,b)
        for(let j=0;j<pins.length;j++){
          if(pins[j]===1)continue
          pt.fromArray(x,j*3)
          const gap=axis.closestPointToPoint(pt,true,q).distanceTo(pt)-radius-p.material.thickness
          if(gap<worst)worst=gap
        }
      }
      if(i%35===0)for(const {mesh} of p.skins){
        const {position,normal}=mesh.geometry.attributes
        assert(position.array.every(Number.isFinite)&&normal.array.every(Number.isFinite))
        assert.equal(position.count,normal.count)
      }
    }
    if(i===137)assert(test.array.some((v,j)=>Math.abs(v-rest[j])>.002))
  }
  assert.equal(maxPin,0)
  assert(worst>=-1e-6,style+' free particle penetrated its collider by '+(-worst))
  assert(peakExtension<.40,style+' excess stretch '+peakExtension)
  assert(offset>.004&&offset<.13&&bodyHits>0&&peakRipple>.0001)
  // Visual switch, a frame drop, pose change, teleport and re-entry.
  cloth.enabled=false
  actor.pose(0,90,0,Math.PI,3,.1,6)
  assert.deepEqual(test.array,rest)
  cloth.enabled=true
  for(const frame of [1/120,1/120,1/30,1/15,.32,0]){
    actor.pose(3,120,0,.3,1.8,frame,7)
    assert(panels.every(p=>p.positions.every(Number.isFinite)))
  }
  cost.sort((a,b)=>a-b)
  console.log(style,{panels:panels.length,particles:panels.reduce((n,p)=>n+p.pins.length,0),
    bodyHits,folds,maxPin,minGapMm:+(1000*worst).toFixed(5),peakExtension:+peakExtension.toFixed(4),
    peakRippleMm:+(1000*peakRipple).toFixed(2),medianMs:+cost[150].toFixed(2),p95Ms:+cost[285].toFixed(2)})
}
