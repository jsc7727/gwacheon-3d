// Node-only. No city asset, renderer, network or timers needed for input.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {setImmediate as nextTask} from 'node:timers/promises'
import {BufferGeometry,Float32BufferAttribute,PlaneGeometry,Vector3} from 'three'
import {footfall,prepareFootfall} from './surface.js'

const fallback=(east,north)=>-1000+east*.012-north*.013
function mesh(geometry,layer,x=0,y=0,z=0){
  return {geometry,userData:{layer},position:new Vector3(x,y,z)}
}
function triangle(){
  const g=new BufferGeometry()
  g.setAttribute('position',new Float32BufferAttribute([
    0,0,0, 24,6,0, 0,3,-24, 0,90,0
  ],3))
  // The second face is vertical and must not contribute to the height.
  g.setIndex([0,1,2,0,1,3])
  return g
}
function fingerprint(objects){
  const hash=createHash('sha256')
  for(const [name,{geometry:g,position,userData}] of objects){
    hash.update(JSON.stringify([name,position.toArray(),userData,g.uuid]))
    for(const attr of [g.getAttribute('position'),g.index]){
      hash.update(JSON.stringify([attr.version,attr.count,attr.itemSize,attr.normalized]))
      hash.update(attr.array)
    }
  }
  return hash.digest('hex')
}

const small=new Map([
  ['Ground',mesh(triangle(),null,-12,-4,12)],
  ['Deck',mesh(triangle(),'Highway',-12,3,12)],
  ['Building',mesh(triangle(),'Building',-12,200,12)]
])
const a=footfall(small,fallback)
const b=await prepareFootfall(small,fallback,nextTask)
for(const [x,y,z] of [[-12,-12,3],[0,0,7.5],[12,-12,9],[-12,12,6],[1,1,fallback(1,1)]]){
  assert.equal(a(x,y),z)
  assert.equal(b(x,y),z)
}

// A sloping street with both triangle windings, long and short edges, and
// translated overlapping surfaces. All inputs remain owned by the caller.
const terrain=new PlaneGeometry(1200,800,240,160)
terrain.rotateX(-Math.PI/2)
const vertex=terrain.getAttribute('position')
for(let i=0;i<vertex.count;i++)vertex.setY(i,3+Math.sin(vertex.getX(i)/30)+Math.cos(vertex.getZ(i)/20))
const objects=new Map([['Ground',mesh(terrain,null,-12,1,24)]])
for(const [i,name] of ['Roads','RoadWidths','Forest','Park','Water'].entries()){
  objects.set(name,mesh(triangle(),null,36*i,12+i,12))
}
for(const [i,layer] of ['Road','Width','Highway','Garden','River','GardenGround'].entries()){
  objects.set('Overlay'+i,mesh(triangle(),layer,-36*i,24+i,12))
}
const before=fingerprint(objects)
const synchronous=footfall(objects,fallback)
assert.equal(fingerprint(objects),before)
const spans=[]
let start=performance.now()
const ready=await prepareFootfall(objects,fallback,async()=>{
  spans.push(performance.now()-start)
  await nextTask()
  start=performance.now()
})
spans.push(performance.now()-start)
assert(spans.length>1,'Large scan did not release control')
assert.equal(fingerprint(objects),before)
// A cancelled preload must reject and leave the same inputs available for
// the next attempt. No partially constructed sampler may escape.
await assert.rejects(prepareFootfall(objects,fallback,async()=>{throw Error('cancelled')}),/cancelled/)
assert.equal(fingerprint(objects),before)
let paused=false
const swapped=await prepareFootfall(objects,fallback,async()=>{
  if(!paused){
    assert.equal(fingerprint(objects),before)
    paused=true
    // Simulate a bridge installation while indexing, including changes
    // to the existing buffers and items that have not been processed yet.
    for(const obj of objects.values()){
      obj.geometry.getAttribute('position').array.fill(0)
      obj.geometry.index.array.fill(0)
      obj.position.set(50,1000,500)
      obj.geometry=triangle()
      obj.userData.layer='Building'
    }
    objects.clear()
  }
  await nextTask()
})
assert(paused)
let samples=0
const outputs=createHash('sha256')
function compare(x,y){
  const expected=synchronous(x,y)
  assert.equal(ready(x,y),expected)
  assert.equal(swapped(x,y),expected)
  outputs.update(String(expected)+'\n')
  samples++
}
for(let y=-456;y<=420;y+=6)for(let x=-636;x<=612;x+=6)compare(x,y)
for(const d of [-.0001,0,.0001]){
  for(let i=-180;i<=144;i+=36){compare(i+d,-12);compare(i+12,d)}
}
// Heights measured with the original synchronous implementation.
const hash=outputs.digest('hex')
assert.equal(hash,'9e0202c505e3cf49340019ec9dc298fca3d4f70207df2cbba534217981853889')
console.log('Surface preparation',{triangles:terrain.index.count/3,samples,pauses:spans.length-1,
  maxSliceMs:+Math.max(...spans).toFixed(3),hash})
