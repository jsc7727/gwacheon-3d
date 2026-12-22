// Verify the actual packed crown indices and the asynchronous satellite layer.
// The extension is visual only. No change to any source or walking geometry.
import assert from 'node:assert/strict'
import {openSync,readSync,closeSync,readFileSync,createReadStream} from 'node:fs'
import {createHash} from 'node:crypto'
import * as T from 'three'
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js'
import {landscape,outerCanopy} from './overview-forest.js'
import {overviewCrowns} from './overview-crowns.js'
import clearance from '../../packages/gis/galhyeon-clearance.json' with {type:'json'}

const asset=name=>new URL('../../packages/assets/'+name,import.meta.url)
const packed=asset('dist/city.glb')
for(const [file,hash] of [[packed,clearance.packedSHA256],[asset('Gwacheon.glb'),clearance.canopySHA256]]){
  const digest=createHash('sha256')
  for await(const bytes of createReadStream(file))digest.update(bytes)
  assert.equal(digest.digest('hex'),hash)
}
const raw=readFileSync(new URL('./overview-forest.bin',import.meta.url))
assert.equal(createHash('sha256').update(raw).digest('hex'),clearance.outerSHA256)
await MeshoptDecoder.ready
function readCrowns(){
  const fd=openSync(packed,'r')
  try{
    function read(offset,n){
      const b=Buffer.alloc(n)
      assert.equal(readSync(fd,b,0,n,offset),n)
      return b
    }
    const len=read(12,4).readUInt32LE(),doc=JSON.parse(read(20,len))
    const blocks=new Map(),objects=new Map()
    function attr(id){
      const a=doc.accessors[id],v=doc.bufferViews[a.bufferView].extensions.EXT_meshopt_compression
      if(!blocks.has(v)){
        const data=new Uint8Array(v.count*v.byteStride)
        MeshoptDecoder.decodeGltfBuffer(data,v.count,v.byteStride,read(28+len+v.byteOffset,v.byteLength),v.mode,v.filter)
        blocks.set(v,data.buffer)
      }
      const Type={5123:Uint16Array,5125:Uint32Array,5126:Float32Array}[a.componentType]
      const size=a.type==='VEC3'?3:1
      return new T.BufferAttribute(new Type(blocks.get(v),a.byteOffset??0,a.count*size),size)
    }
    for(const node of doc.nodes.filter(n=>n.extras?.layer==='Canopy')){
      const [p]=doc.meshes[node.mesh].primitives
      const obj=new T.Mesh(new T.BufferGeometry().setIndex(attr(p.indices)).setAttribute('position',attr(p.attributes.POSITION)))
      obj.name=node.name
      obj.userData=node.extras
      objects.set(node.name,obj)
    }
    return objects
  }finally{closeSync(fd)}
}

const objects=readCrowns(),crowns=overviewCrowns(objects)
const outer=outerCanopy(new Float32Array(raw.buffer,raw.byteOffset,raw.length/4))
const root=(m,i)=>[m.instanceMatrix.getComponent(i,12),-m.instanceMatrix.getComponent(i,14),m.instanceMatrix.getComponent(i,13)]
const near=(a,b)=>assert(Math.abs(a-b)<.0001,a+' vs '+b)
function block(mesh,i,n=1){
  const hash=createHash('sha256')
  for(const {array,itemSize} of [mesh.instanceMatrix,mesh.instanceColor]){
    hash.update(array.subarray(i*n*itemSize,(i+1)*n*itemSize))
  }
  return hash.digest('hex')
}
function checkGroup(name,reference,extra){
  const held=new Set(clearance[name])
  const audit=clearance.treeReview[name]
  assert.equal(reference.count,clearance[name+'Count'])
  assert.deepEqual([...held],audit.filter(r=>r.visibleConflict).map(r=>r.index))
  for(const item of audit){
    const [e,n,z]=root(reference,item.index)
    near(e,item.rootENZ[0])
    near(n,item.rootENZ[1])
    near(z+(name==='outer'?.18:0),item.rootENZ[2])
  }
  const signature=(mesh,sprays,i)=>block(mesh,i)+(sprays?block(sprays,i,10):'')
  const expected=Array.from({length:reference.count},(_,i)=>signature(reference,extra,i))
  return (mesh,sprays)=>{
    const reduced=expected.filter((_,i)=>!held.has(i)).sort()
    const full=expected.slice().sort()
    const actual=Array.from({length:reference.count},(_,i)=>signature(mesh,sprays,i))
    assert.deepEqual(actual.slice().sort(),full)
    assert.deepEqual(actual.slice(0,reduced.length).sort(),reduced)
    return active=>{
      assert.equal(mesh.count,active?reduced.length:full.length)
      if(sprays)assert.equal(sprays.count,10*mesh.count)
    }
  }
}
const checkTrees=checkGroup('canopy',crowns.centers,crowns.sprays)
const checkOuter=checkGroup('outer',outer)
const scene=new T.Scene(),renderer={shadowMap:{needsUpdate:false}}
const ready=Promise.withResolvers(),sourceFetch=globalThis.fetch
const snapshot=()=>JSON.stringify([...objects.values()].map(m=>[m.name,m.visible,
  createHash('sha256').update(m.geometry.attributes.position.array).update(m.geometry.index.array).digest('hex')]))
crowns.originals[0].visible=false
const before=snapshot()
let show
try{
  globalThis.fetch=async url=>{
    assert.equal(url.href,new URL('./overview-forest.bin',import.meta.url).href)
    return new Response(raw)
  }
  show=landscape(objects,scene,renderer,ready.resolve,{})
  // The overlay can become ready before the forest sample response.
  show(true,true)
  assert.equal(scene.getObjectByName('CrownCore').count,clearance.canopyCount-clearance.canopy.length)
  assert.equal(renderer.shadowMap.needsUpdate,true)
  show(false)
  await ready.promise
}finally{globalThis.fetch=sourceFetch}
const trees=checkTrees(scene.getObjectByName('CrownCore'),scene.getObjectByName('CrownSprays'))
const woodland=checkOuter(scene.getObjectByName('OverviewWoodland'))
let previous=true
for(const extension of [false,true,true,false]){
  renderer.shadowMap.needsUpdate=false
  show(true,extension)
  assert.equal(renderer.shadowMap.needsUpdate,extension!==previous)
  previous=extension
  assert(crowns.originals.every(m=>!m.visible))
  trees(extension)
  woodland(extension)
  renderer.shadowMap.needsUpdate=false
  show(false)
  assert.equal(renderer.shadowMap.needsUpdate,false)
  trees(false)
  woodland(false)
  assert.equal(snapshot(),before)
}
console.log('Viaduct forest: display-only holds, retained matrices, leaf tints and restoration checked',
  {canopy:clearance.canopy.length,outer:clearance.outer.length})
