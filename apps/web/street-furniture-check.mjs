// Numeric checks only. The original GLB, pedestrian and traffic data stay read-only.
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js'
import {streetFurniture,furniturePoles} from './street-furniture.js'
import {footfall} from './walk/surface.js'

const bytes=path=>readFileSync(new URL(path,import.meta.url))
const json=path=>JSON.parse(bytes(path))
const bus=json('./overview-buses.json'),walk=json('../../packages/assets/walk.json')
const people=json('./overview-person-paths.json').paths,cars=json('./overview-car-paths.json').paths
const city=bytes('../../packages/assets/dist/city.glb')
const {scene}=await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(
  city.buffer.slice(city.byteOffset,city.byteOffset+city.byteLength),'')
const objects=new Map()
scene.traverse(o=>{if(o.isMesh)objects.set(o.name,o)})
const paving=footfall(new Map([['Road_Paving',objects.get('Road_Paving')]]),()=>NaN)
const labelText=[]
globalThis.document={createElement(tag){
  assert.equal(tag,'canvas')
  return {getContext:()=>({fillRect(){},translate(){},fillText(s){labelText.push(s)}})}
}}
const {group,update,poles,sites,shafts}=streetFurniture(objects,{})
delete globalThis.document
assert.equal(sites.length,3)
assert.deepEqual(poles,furniturePoles)
assert.equal(shafts.length,46)
const stops=bus.stops.filter(t=>['220000028','220000029','220000092'].includes(t.id))
assert.equal(stops.length,3)
function separation(p,paths){
  let best=Infinity
  for(const {points} of paths)for(let i=1;i<points.length;i++){
    const [x,y]=points[i-1],dx=points[i][0]-x,dy=points[i][1]-y
    const t=T.MathUtils.clamp(((p.x-x)*dx+(-p.z-y)*dy)/(dx*dx+dy*dy||1),0,1)
    best=Math.min(best,Math.hypot(x+dx*t-p.x,y+dy*t+p.z))
  }
  return best
}
const walls=walk.walls.map(r=>({points:Array.from({length:r.length/2},(_,j)=>r.slice(j*2,j*2+2))}))
for(const s of sites){
  const stop=stops[s.i]
  assert.equal(stop.x,s.x)
  assert.equal(stop.y,-s.z)
  assert(Math.abs(s.y-stop.z)<.01&&labelText.includes(stop.name)&&labelText.includes(stop.ars))
  for(const id of stop.routes)assert(labelText.includes(bus.routes.find(r=>r.id===id).no))
  for(const dx of [-.69,0,.69])for(const dz of [-.07,.07]){
    assert(Number.isFinite(paving(s.x+dx*Math.cos(s.angle)+dz*Math.sin(s.angle),
      -s.z+dx*Math.sin(s.angle)-dz*Math.cos(s.angle))))
  }
  assert(separation(s,people)>2)
  assert(separation(s,cars)>3)
  assert(separation(s,walls)>3)
  assert(walk.poles.every(([x,y,r])=>Math.hypot(s.x-x,s.z+y)>r+2))
}
for(const [x,y,z]of shafts){
  assert(Number.isFinite(paving(x,-z)))
  assert(walk.poles.some(([a,b,r])=>r===.15&&Math.hypot(a-x,b+z)<.001))
}
const layers=new Set(['Detail','Lamps','Road'])
const [lamps,posts,labels]=group.children
const camera=new T.OrthographicCamera(-100,100,100,-100)
update(camera,layers,0)
assert.deepEqual([lamps.count,posts.count,labels.count],[46,3,6])
assert.equal(labels.material.map.colorSpace,T.SRGBColorSpace)
assert.equal(posts.material,lamps.material)
const shader={vertexShader:T.ShaderLib.basic.vertexShader}
labels.material.onBeforeCompile(shader)
assert(shader.vertexShader.includes('vMapUv.y=1.-(boardIndex'))
const close=new T.PerspectiveCamera()
close.position.set(-242.77,-8.4,425.58)
const day=labels.material.color.r
update(close,layers,1)
assert.equal(posts.count,1)
assert.equal(labels.count,2)
assert(labels.material.color.r<day)
update(close,new Set(['Detail','Lamps']),0)
assert.equal(posts.visible,false)
assert(lamps.visible)
update(close,new Set(['Road']),0)
assert(!group.visible)
camera.zoom=.25
update(camera,layers,1)
assert(!group.visible)
console.log('Street furniture passed',sites.map(s=>[stops[s.i].id,s.x,s.y,s.z]),shafts.length,'existing lamps')
