import {readFile} from 'node:fs/promises'
import assert from 'node:assert/strict'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js'
import {woodland} from './woodland.js'
const loader=new GLTFLoader().setMeshoptDecoder(MeshoptDecoder)
async function model(name){
  const bytes=await readFile(new URL('../../../packages/assets/'+name,import.meta.url))
  return (await loader.parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'')).scene
}
const library=await model('Zelkova.glb')
for(const [name,limit] of [['TreeNear',25000],['TreeFar',1500]]){
  const {geometry}=library.getObjectByName(name)
  const {min,max}=geometry.boundingBox
  assert.ok(Math.abs(min.y)<.001 && Math.abs(max.y-7.169)<.01)
  assert.ok(geometry.index.count<=3*limit)
}
const studio=await model('dist/city.glb')
const patches=[],grove=[]
studio.traverse(node=>{
  if(node.userData.layer==='Canopy')patches.push(node)
  if(node.userData.layer==='Grove')grove.push(node)
})
const walk=JSON.parse(await readFile(new URL('../../../packages/assets/walk.json',import.meta.url)))
const garden=walk.gardenTrees??[]
assert.equal(walk.poles.filter(p=>p[2]===.19).length,773)
assert.deepEqual(walk.poles.filter(p=>p[2]===.16),garden.map(([x,y])=>[x,y,.16]))
if(grove.length||garden.length){
  const stems=grove.filter(node=>node.material.name==='Bark')
  assert.equal(stems.length,1,'Expected a single Grove_Bark batch')
  const {index,attributes:{position}}=stems[0].geometry
  assert.equal(index.count,garden.length*30)
  assert.equal(grove.reduce((n,p)=>n+p.geometry.index.count,0),garden.length*106*3)
  for(const [i,[x,y,z,scale]] of garden.entries()){
    const bottom=[],top=[]
    for(let j=i*30;j<i*30+30;j++){
      const id=index.getX(j)
      const h=position.getY(id)
      if(Math.abs(z-h)<.002)bottom.push(id)
      else top.push(h)
    }
    assert.equal(bottom.length,15,'Garden contact ring '+i)
    const east=bottom.reduce((s,j)=>s+position.getX(j),0)/15
    const north=-bottom.reduce((s,j)=>s+position.getZ(j),0)/15
    assert.ok(Math.hypot(x-east,y-north)<.002,'Garden location '+i)
    assert.ok(scale>0 && top.every(h=>Math.abs(h-z-3.64*scale)<.002),'Garden scale '+i)
  }
}
const originals=patches.map(p=>p.geometry.index)
const total=originals.reduce((s,index)=>s+index.count/60,0)
const district=JSON.parse(await readFile(new URL('../../../packages/assets/map.json',import.meta.url)))
assert.equal(district.publicRealm.riverCrownExclusions,42)
assert.equal(total,5207-district.publicRealm.riverCrownExclusions)
const forest=woodland(patches,()=>0)
assert.equal(forest.sites.length,total,'Cannot identify complete forest crowns in compressed GLB')
assert.deepEqual(forest.originals,patches)
for(const {x,y,z,scale} of forest.sites){
  assert.ok([x,y,z,scale].every(Number.isFinite))
  assert.ok(scale>=1.2 && scale<=1.92)
}
for(const [i,p] of patches.entries())assert.ok(p.geometry.index===originals[i])
const png=await readFile(new URL('../../../packages/assets/Zelkova.png',import.meta.url))
assert.equal(png.readUInt32BE(16),512)
assert.equal(png.readUInt32BE(20),512)
assert.equal(png[25],6,'Tree cutout requires RGBA')
console.log('Verified tree scale, three detail levels,',total,'forest crowns and',garden.length,'garden proxies.')
