// Numerical checks on the delivered meshes. No renderer or WebGL context.
import * as T from 'three'
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js'
import {openSync,readSync,closeSync} from 'node:fs'
import assert from 'node:assert/strict'
import {nature} from './nature.js'

await MeshoptDecoder.ready
const objects=new Map(),originals=new Map()
const fd=openSync(new URL('../../../packages/assets/dist/city.glb',import.meta.url),'r')
try{
  const read=(size,pos)=>{
    const b=Buffer.alloc(size)
    assert.equal(readSync(fd,b,0,size,pos),size)
    return b
  }
  const head=read(read(20,0).readUInt32LE(12),20),doc=JSON.parse(head)
  const offset=28+head.length,views=new Map()
  function attribute(id){
    const a=doc.accessors[id],ext=doc.bufferViews[a.bufferView].extensions.EXT_meshopt_compression
    if(!views.has(a.bufferView)){
      const out=new Uint8Array(ext.count*ext.byteStride)
      MeshoptDecoder.decodeGltfBuffer(out,ext.count,ext.byteStride,
        read(ext.byteLength,offset+(ext.byteOffset||0)),ext.mode,ext.filter)
      views.set(a.bufferView,out.buffer)
    }
    const Type={5126:Float32Array,5125:Uint32Array,5123:Uint16Array}[a.componentType]
    const count=a.type==='VEC3'?3:1
    assert.equal(count*Type.BYTES_PER_ELEMENT,ext.byteStride)
    return new T.BufferAttribute(new Type(views.get(a.bufferView),a.byteOffset??0,a.count*count),count)
  }
  for(const name of ['Water','GardenParts_Water','Park','River_Lawn','Garden_Lawn','GardenGround_Lawn',
                      'Roads','Ground','River_Riverbed','GardenGround_Aqua']){
    const n=doc.nodes.find(n=>n.name===name)
    assert(n&&!n.matrix&&!n.translation&&!n.scale&&!n.rotation)
    const [p]=doc.meshes[n.mesh].primitives
    const g=new T.BufferGeometry().setAttribute('position',attribute(p.attributes.POSITION))
      .setIndex(attribute(p.indices))
    const m=new T.MeshStandardMaterial()
    m.name=doc.materials[p.material].name
    m.onBeforeCompile=s=>{s.uniforms.shared={value:1}}
    const obj=new T.Mesh(g,m)
    obj.userData=n.extras??{}
    objects.set(name,obj)
    originals.set(name,[g,m])
  }
}finally{closeSync(fd)}

const scene=new T.Scene()
const seasons={value:new T.Vector4(0,1,0,0)}
const env=nature(scene,objects,{uniforms:{seasons}})
function restore(){
  for(const [name,[g,m]] of originals){
    const o=objects.get(name)
    assert.equal(o.geometry,g)
    assert.equal(o.material,m)
    assert(!g.attributes.waterGuide)
  }
}
function shaderFor(name){
  const shader={...T.ShaderLib.standard,uniforms:{}}
  objects.get(name).material.onBeforeCompile(shader,{})
  assert.equal(shader.uniforms.shared.value,1)
  assert.equal(shader.uniforms.gcSeason,seasons)
  assert(!shader.vertexShader.includes('transformed+='))
  assert(shader.fragmentShader.includes('#include <lights_physical_fragment>'))
  return shader
}
env.update(.1,0,0,true)
restore()
env.start()
env.update(.1,0,0,false)
restore()
env.update(.03,-330.5,-584.5,true)
const water=objects.get('Water'),channel=water.geometry.attributes.waterGuide
const g=originals.get('Water')[0],p=g.attributes.position
assert.equal(water.geometry.index,g.index)
assert.equal(water.geometry.attributes.position,p)
assert.equal(channel.count,p.count)
const streams=[[],[]]
for(let i=0;i<p.count;i++){
  const station=channel.getX(i),east=channel.getZ(i),north=channel.getW(i)
  assert(Number.isFinite(station)&&Math.abs(channel.getY(i))<2.3)
  assert(Math.abs(Math.hypot(east,north)-1)<1e-6)
  streams[Number(p.getX(i)>-200)].push([station,p.getY(i)])
}
for(const stream of streams){
  stream.sort(([a],[b])=>a-b)
  assert(stream.length>500&&stream[0][1]-stream.at(-1)[1]>8)
}
const river=shaderFor('Water'),pond=shaderFor('GardenParts_Water')
assert(river.vertexShader.includes('vWaterGuide=waterGuide'))
assert(!pond.vertexShader.includes('attribute vec4 waterGuide'))
assert.equal(objects.get('GardenParts_Water').geometry.index.count,18)
for(const name of ['Garden_Lawn','GardenGround_Lawn','Park','River_Lawn']){
  const turf=shaderFor(name)
  assert(turf.fragmentShader.includes('bladeSeed'))
  assert.equal(turf.uniforms.gcWindClock,river.uniforms.gcWindClock)
}
for(const name of ['Roads','Ground','River_Riverbed','GardenGround_Aqua']){
  assert.equal(objects.get(name).material,originals.get(name)[1])
}
const elapsed=river.uniforms.gcWindClock
assert.equal(elapsed.value,.03)
env.update(.07,453.5,-298.5,true)
assert.equal(elapsed.value,.1)
assert.deepEqual(river.uniforms.gcFeet.value.toArray(),[453.5,298.5])
const cached=water.material
env.update(.09,0,0,false)
assert.equal(elapsed.value,.1)
restore()
env.update(.02,0,0,true)
assert.equal(water.material,cached)
env.stop()
restore()
const before=globalThis.matchMedia
try{
  globalThis.matchMedia=()=>({matches:true})
  const still=nature(scene,objects)
  still.start()
  still.update(.06,0,0,true)
  const shader={...T.ShaderLib.standard,uniforms:{}}
  water.material.onBeforeCompile(shader,{})
  assert.equal(shader.uniforms.gcWindClock.value,0)
  still.stop()
  restore()
}finally{
  if(before)globalThis.matchMedia=before
  else delete globalThis.matchMedia
}
console.log('Nature: stream grade, original wet triangles',g.index.count/3,
            'pond triangles 6, meadow bindings, quality, reduced motion and restoration passed')
