// Offline. Parse the actual Zelkova LODs, intercept only the Vite URLs
// and the two network loads, and exercise scene and resource lifetimes.
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {registerHooks} from 'node:module'
import {mock} from 'node:test'
import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'

const hooks=registerHooks({resolve(specifier,context,next){
  if(/^@gc\/assets\/Zelkova\.(png|glb)\?url$/.test(specifier)){
    const name=specifier.split('/').at(-1).split('?')[0]
    return {url:'data:text/javascript,export default "'+name+'"',shortCircuit:true}
  }
  return next(specifier,context)
}})
const {prepareStreetTrees,streetTrees}=await import('./trees.js')
hooks.deregister()
const raw=readFileSync(new URL('../../../packages/assets/Zelkova.glb',import.meta.url))
const model=()=>new GLTFLoader().parseAsync(raw.buffer.slice(raw.byteOffset,raw.byteOffset+raw.length),'')
const scene=new T.Scene(),objects=new Map()
function proxy(layer,name,points,indices){
  const geometry=new T.BufferGeometry()
  geometry.setAttribute('position',new T.Float32BufferAttribute(points,3))
  geometry.setIndex(indices)
  const mesh=new T.Mesh(geometry,new T.MeshStandardMaterial())
  mesh.userData.layer=layer
  mesh.material.name=name
  mesh.name=layer+'_'+name
  scene.add(mesh)
  objects.set(mesh.name,mesh)
  return mesh
}
const original=proxy('Trees','Bark',[5,0,0],[0])
const forest=proxy('Canopy','Leaf0',[150,0,0,154,4,0],Array.from({length:60},(_,i)=>i%2))
// A stale last crown must cancel all replacements in the previous slice.
const stale=proxy('Canopy','Leaf1',[155,0,0,159,4,0],
  Array.from({length:129*60},(_,i)=>i<128*60?i%2:0))
const garden=proxy('Grove','Bark',[75,0,0],Array(30).fill(0))
const planter=proxy('Planting','Bark',Array.from({length:6},(_,i)=>[230+i,2,0]).flat(),[0,1,2,3,4,5])
planter.userData.ranges={B_13192:[0,6]}
const base=[...objects.values()]
const indices=base.map(m=>m.geometry.index)
const map={datumM:55,poles:[[5,0,.19],[60,0,.19],[150,1,.19],[2,0,.42]],gardenTrees:[[75,0,2,.83]]}
const buildings={B_13192:{groundM:57}}
const climate={uniforms:{seasons:{value:new T.Vector4(0,1,0,0)},night:{value:0},twilight:{value:0}}}
const prepare=(ground=()=>7)=>prepareStreetTrees(objects,map,ground,buildings,climate)
function unchanged(){
  assert.deepEqual(scene.children.map(o=>o.uuid),base.map(o=>o.uuid))
  for(const [i,o] of base.entries()){
    assert.equal(o.parent,scene)
    assert.equal(o.geometry.index,indices[i])
    assert.equal(o.visible,true)
  }
}
function observe(resources){
  const counts=new Map()
  for(const r of new Set(resources)){
    counts.set(r,0)
    r.addEventListener('dispose',()=>counts.set(r,counts.get(r)+1))
  }
  return n=>{for(const value of counts.values())assert.equal(value,n)}
}
const untouched=observe(base.flatMap(m=>[m.geometry,m.material]))
function libraryResources(gltf){
  const items=[]
  gltf.scene.traverse(o=>{if(o.isMesh)items.push(o.material,o.geometry)})
  return items
}
let loadModel,loadImage
const glb=mock.method(GLTFLoader.prototype,'loadAsync',url=>{
  assert.equal(url,'Zelkova.glb')
  return loadModel()
})
const png=mock.method(T.TextureLoader.prototype,'loadAsync',url=>{
  assert.equal(url,'Zelkova.png')
  return loadImage()
})
try{
  // Both loads run in parallel. A late success must still be reclaimed
  // when its sibling has already failed.
  const sibling=new T.Texture(),disposed=observe([sibling])
  let resolveImage
  loadModel=async()=>{throw Error('model failed')}
  loadImage=()=>new Promise(resolve=>{resolveImage=resolve})
  const failed=prepare()
  await Promise.resolve()
  unchanged()
  resolveImage(sibling)
  await assert.rejects(failed,/model failed/)
  disposed(1)
  unchanged()

  const orphan=await model(),orphaned=observe(libraryResources(orphan))
  loadModel=async()=>orphan
  loadImage=async()=>{throw Error('texture failed')}
  await assert.rejects(prepare(),/texture failed/)
  orphaned(1)
  unchanged()

  const retryModel=await model(),retryTexture=new T.Texture()
  const badSites=observe([...libraryResources(retryModel),retryTexture])
  loadModel=async()=>retryModel
  loadImage=async()=>retryTexture
  await assert.rejects(prepare(()=>{throw Error('terrain failed')}),/terrain failed/)
  badSites(1)
  unchanged()

  const library=await model(),image=new T.Texture()
  const release=observe([...libraryResources(library),image])
  loadModel=async()=>library
  let ready
  loadImage=()=>new Promise(resolve=>{ready=resolve})
  original.visible=false
  const pending=prepare()
  await Promise.resolve()
  assert.equal(glb.mock.callCount(),4)
  assert.equal(png.mock.callCount(),4)
  assert.equal(scene.children.length,base.length)
  assert.equal(original.visible,false)
  ready(image)
  const trees=await pending
  trees.show(true)
  trees.animate(.05)
  assert.equal(trees.position(0,0),false)
  assert.equal(original.visible,false)
  original.visible=true
  unchanged()
  release(0)
  const src=indices.at(-1).array,dest=new Uint32Array(src.length)
  assert.equal(trees.copy(planter,'B_13192',src,dest,0,0,6),6)
  assert.deepEqual([...dest],[...src])

  // The second insertion throws *after* it has attached to the scene.
  // No partial batches, no orphaned event targets and no second download.
  let inserted=0
  function fail(){if(++inserted===2)throw Error('scene failed')}
  scene.addEventListener('childadded',fail)
  assert.throws(()=>trees.attach(scene),/scene failed/)
  scene.removeEventListener('childadded',fail)
  unchanged()
  assert.equal(trees.attach(scene),trees)
  assert.equal(trees.attach(scene),trees)
  assert.throws(()=>trees.attach(new T.Scene()),/already attached/)
  assert.equal(glb.mock.callCount(),4)
  assert.equal(png.mock.callCount(),4)
  const batches=scene.children.slice(base.length)
  assert.deepEqual(batches.map(o=>o.name),['','TreeNear','TreeFar'])
  assert.ok(batches.every(o=>o.isInstancedMesh&&!o.visible&&o.instanceColor))
  const privateBatches=observe(batches.flatMap(o=>[o,o.geometry,o.material]))
  assert.equal(trees.position(0,0),false)
  trees.show(true)
  assert.ok(!original.visible&&!garden.visible&&!forest.visible&&planter.visible&&stale.visible)
  assert.equal(trees.copy(planter,'B_13192',src,dest,0,0,6),0)
  assert.ok(trees.position(0,0))
  assert.deepEqual(batches.map(o=>o.count),[8,1,2])
  assert.ok(!trees.position(1,1))
  trees.show(false)
  assert.ok(base.every(o=>o.visible))
  trees.show(true)
  trees.dispose()
  trees.dispose()
  assert.throws(()=>trees.attach(scene),/disposed/)
  unchanged()
  release(1)
  privateBatches(1)
  untouched(0)

  loadModel=model
  loadImage=async()=>new T.Texture()
  const cancelled=await prepare()
  cancelled.dispose()
  unchanged()
  const legacy=await streetTrees(scene,objects,map,()=>7,buildings,climate)
  assert.equal(scene.children.length,base.length+3)
  legacy.show(true)
  assert.ok(legacy.position(0,0))
  legacy.dispose()
  unchanged()
  untouched(0)
}finally{
  mock.restoreAll()
}
console.log('Street trees: detached preload, loader rollback, retry, single attachment, LOD visibility, disposal and legacy API passed')
