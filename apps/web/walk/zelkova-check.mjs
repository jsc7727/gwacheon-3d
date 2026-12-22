import {skylineFaces,visibility} from './skyline.js'
import {openSync,readSync,readFileSync,closeSync} from 'node:fs'
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js'
import * as T from 'three'
import {footfall} from './surface.js'
import {terrainHeight} from './simulation.js'
import {woodland} from './woodland.js'
import assert from 'node:assert/strict'
await MeshoptDecoder.ready
const assets='../../packages/assets/'
const file=assets+'dist/city.glb',fd=openSync(file,'r')
const buf=(size,pos)=>{const b=Buffer.alloc(size);assert.equal(readSync(fd,b,0,size,pos),size);return b}
const header=buf(buf(20,0).readUInt32LE(12),20),root=JSON.parse(header.toString())
const off=28+header.length
function att(id) {
 const a=root.accessors[id],v=root.bufferViews[a.bufferView],m=v.extensions.EXT_meshopt_compression
 const bytes=buf(m.byteLength,off+(m.byteOffset||0))
 const decoded=new Uint8Array(m.count*m.byteStride)
 MeshoptDecoder.decodeGltfBuffer(decoded,m.count,m.byteStride,bytes,m.mode,m.filter)
 const type=({5126:Float32Array,5125:Uint32Array,5123:Uint16Array})[a.componentType]
 const stride=a.type==='VEC3'?3:1
 assert.equal(stride*type.BYTES_PER_ELEMENT,m.byteStride)
 return new T.BufferAttribute(new type(decoded.buffer,a.byteOffset||0,a.count*stride),stride)
}
const objects=new Map(),targets=new Set(['Ground','Roads','RoadWidths','Forest','Park','Water'])
for(const i of root.scenes[0].nodes) {
 const n=root.nodes[i]
 if(!targets.has(n.name)&&!['Road','Width','Highway','Garden','River','GardenGround','Canopy'].includes(n.extras?.layer))continue
 const p=root.meshes[n.mesh].primitives[0]
 const geo=new T.BufferGeometry().setAttribute('position',att(p.attributes.POSITION)).setIndex(att(p.indices))
 const obj=new T.Mesh(geo)
 obj.position.fromArray(n.translation||[0,0,0])
 obj.userData=n.extras||{}
 objects.set(n.name,obj)
}
// Check the distant façade pass against the same compressed GLB. Every
// retained index must belong to its own building and original material.
const buildings=JSON.parse(readFileSync(assets+'map.json')).buildings
const limits=new Map(Object.entries(buildings).map(([id,b])=>[id,[b.centroid[0]-198450,b.centroid[1]-534750,Math.max(75,2*Math.sqrt(b.area))]]))
const locations=JSON.parse(readFileSync('../../packages/gis/walk-places.json'))
const farCost=new Map()
let sourceFaces=0,retained=0
for(const n of root.nodes){
 if(!n.extras?.ranges)continue
 const p=root.meshes[n.mesh].primitives[0]
 const geo=new T.BufferGeometry().setAttribute('position',att(p.attributes.POSITION)).setIndex(att(p.indices))
 const parts=skylineFaces({geometry:geo,userData:n.extras},Object.entries(n.extras.ranges))
 if(!parts)continue
 sourceFaces+=geo.index.count/3
 for(const [key,indices] of parts){
   assert.ok(limits.has(key))
   const [offset,count]=n.extras.ranges[key]
   assert.equal(indices.length%3,0)
   let j=offset
   for(const i of indices){
     while(j<offset+count&&geo.index.array[j]!==i)j++
     assert.ok(j++<offset+count)
   }
   retained+=indices.length/3
   farCost.set(key,(farCost.get(key)||0)+indices.length/3)
 }
}
assert.ok(retained>0&&retained<sourceFaces*.5)
for(const key of ['galhyeon','jebiul','J14','J27']){
 const [x,y]=locations[key].start
 const {near,far}=visibility(limits,x,y,true)
 const standard=visibility(limits,x,y,false)
 assert.deepEqual(standard.near,near)
 assert.equal(standard.far.size,0)
 let added=0
 for(const id of far){
   assert.ok(!near.has(id))
   added+=farCost.get(id)||0
 }
 assert.ok(added>0&&added<=retained)
 console.log('Distant buildings',key,far.size,'triangles',added)
}
console.log('Distant shell faces',retained,'of',sourceFaces)
closeSync(fd)
const map=JSON.parse(readFileSync(assets+'walk.json'))
let misses=0
const height=footfall(objects,(x,y)=>{misses++;return terrainHeight(map,x,y)-.031})
const forest=woodland(objects,height)
const street=map.poles.filter(p=>p[2]===.19).map(([x,y])=>({x,y,z:height(x,y)-.08,scale:(6.33+.85*Math.sin(x*3.14+y*1.82))/7.169}))
const garden=(map.gardenTrees??[]).map(([x,y,z,scale])=>({x,y,z,scale}))
const oracle=street.concat(forest.sites,garden)
assert.equal(street.length,773)
assert.equal(forest.sites.length,5165)
assert.equal(garden.length,135)
for(const {x,y,z,scale} of oracle){
  assert.ok([x,y,z,scale].every(Number.isFinite) && scale>0,'Invalid tree position or scale')
}
if(process.argv.includes('--map-only')){
  console.log('Checked trees against packed web terrain',{count:oracle.length,fallbacks:misses})
} else {
  const output=JSON.parse(readFileSync(assets+'dist/zelkova-ue.json'))
  assert.equal(output.streetCount,street.length)
  assert.equal(output.forestCount,forest.sites.length)
  assert.equal(output.gardenCount??0,garden.length)
  const actual=output.instances
  assert.equal(oracle.length,actual.length)
  const delta=[0,0,0,0,0]
  for (let k=0;k<oracle.length;k++){
   const {x,y,z,scale}=oracle[k]
   const yaw=-(x+y)*180/Math.PI
   const expected=[100*x,-100*y,100*z,yaw-360*Math.round(yaw/360),scale]
   expected.forEach((v,j)=>{delta[j]=Math.max(delta[j],Math.abs(v-actual[k][j]))})
  }
  console.log('Checked packed web data and terrain against UE transforms', {count:oracle.length,street:street.length,forest:forest.sites.length,garden:garden.length,fallbacks:misses,maxDelta:delta})
  assert.ok(delta.every(x=>x<.000001))
}
