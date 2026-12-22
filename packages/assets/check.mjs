import { readFileSync } from 'node:fs'
import assert from 'node:assert/strict'
import { NodeIO, getBounds } from '@gltf-transform/core'
import { EXTMeshoptCompression, KHRMaterialsClearcoat,KHRMaterialsEmissiveStrength } from '@gltf-transform/extensions'
import { MeshoptDecoder } from 'meshoptimizer'
import validator from 'gltf-validator'

const bytes = readFileSync('Gwacheon.glb')
const data = JSON.parse(readFileSync('map.json'))
const report = await validator.validateBytes(new Uint8Array(bytes),{maxIssues:10})
assert.equal(report.issues.numErrors,0,JSON.stringify(report.issues.messages.slice(0,3)))
const doc = await new NodeIO().registerExtensions([KHRMaterialsClearcoat,KHRMaterialsEmissiveStrength]).readBinary(bytes)
const nodes = new Map(doc.getRoot().listNodes().map(n=>[n.getName(),n]))
assert.equal(data.crs,'EPSG:5186')
assert.equal(nodes.size,doc.getRoot().listNodes().length)
const palette = doc.getRoot().listMaterials().map(m=>m.getBaseColorFactor().join(','))
assert.equal(new Set(palette).size,palette.length,'GLB lost layer colors')
for(const name of ['Ground','Roads','RoadWidths','Water','Park','Forest']) assert.ok(nodes.has(name),name)
const entries=Object.entries(data.buildings)
assert.equal(entries.length,435)
// Integrate roof triangles in plan view so holes and multipart footprints are checked too.
function roofArea(node, height) {
  let area = 0
  for (const p of node.getMesh().listPrimitives()) {
    const pos = p.getAttribute('POSITION'), ix = p.getIndices()
    for (let i=0; i<ix.getCount(); i+=3) {
      const [a,b,c] = [i,i+1,i+2].map(j=>pos.getElement(ix.getScalar(j),[]))
      if (height && [a,b,c].some(v=>v[1]<0.001)) continue
      area += Math.abs((b[0]-a[0])*(c[2]-a[2])-(b[2]-a[2])*(c[0]-a[0]))/2
    }
  }
  return area
}
let maxAreaDelta=0
for (const [key,b] of entries){
  const node = nodes.get(key)
  assert.ok(node,key)
  const [x,y,z] = node.getWorldTranslation()
  assert.ok(Math.abs(x+data.origin[0]-b.centroid[0])<0.002 && Math.abs(-z+data.origin[1]-b.centroid[1])<0.002,key+' position')
  const {min,max} = getBounds(node)
  const grade=b.groundM-data.terrain.datumM
  assert.ok(Math.abs(y-grade)<.001 && Math.abs(min[1]-grade)<.001 &&
    Math.abs(max[1]-grade-(b.height||0))<.002,key+' elevation')
  // The outer walls and the two sunken floors together recover the GIS plan.
  let projected = roofArea(node,b.height||0)
  if (b.architectureReview?.courts) {
    const decks = [...nodes.values()].filter(n=>n.getExtras().buildingId===key && n.getExtras().layer==='CourtBase')
    assert.ok(decks.length && decks.every(n=>getBounds(n).max[1]<grade),key+' below-ground decks')
    for (const deck of decks) projected += roofArea(deck,0)
  }
  const delta = Math.abs(projected - b.area)
  maxAreaDelta = Math.max(maxAreaDelta,delta)
  assert.ok(delta < 0.2,key+' area discrepancy '+delta)
  assert.ok(!b.height || b.register,key+' source')
}
assert.equal(data.buildings.B_12873.height,32.43)
assert.equal(data.buildings.B_11211.height,78.4)
assert.equal(data.buildings.B_10814.height,72.6)
if (!process.argv.includes('--map-only')) assert.equal(readFileSync('Gwacheon.fbx').subarray(0,18).toString(),'Kaydara FBX Binary')
console.log('Maximum area difference (m²)', maxAreaDelta.toFixed(4))
console.log(entries.length,'positions and heights checked,',report.issues.numWarnings,'GLB warnings')

await MeshoptDecoder.ready
const packed = await new NodeIO().registerExtensions([EXTMeshoptCompression,KHRMaterialsClearcoat,KHRMaterialsEmissiveStrength])
  .registerDependencies({'meshopt.decoder':MeshoptDecoder}).read('dist/city.glb')
const parts = doc.getRoot().listNodes().filter(n=>n.getExtras().buildingId)
const batches = packed.getRoot().listNodes().filter(n=>n.getExtras().ranges)
const covered = new Set()
let checks=0
for(const batch of batches){
  const {ranges,layer}=batch.getExtras()
  const primitive=batch.getMesh().listPrimitives()[0]
  const xyz=primitive.getAttribute('POSITION'),ix=primitive.getIndices()
  let end=0
  for (const [owner,[start,n]] of Object.entries(ranges)){
    const ref=nodes.get(owner+'_'+batch.getName())
    assert.ok(data.buildings[owner]?.height && ref,owner+' '+batch.getName())
    assert.equal(start,end)
    assert.equal(ref.getMesh().listPrimitives()[0].getIndices().getCount(),n)
    const {min,max}=getBounds(ref)
    for(let k=start;k<start+n;k++){
      const vertex=xyz.getElement(ix.getScalar(k),[])
      assert.ok(vertex.every((p,i)=>p>=min[i]-.002 && p<=max[i]+.002),owner+' '+layer+' outside bounds')
    }
    end=start+n
    checks++
    if(layer==='Facade')covered.add(owner)
  }
  assert.equal(end,ix.getCount())
}
assert.equal(checks,parts.length)
assert.equal(covered.size,entries.filter(([,b])=>b.height).length)
console.log('Verified',checks,'detail ranges across',covered.size,'buildings')

import { verifyPhysicalScene } from './physical-check.mjs'
verifyPhysicalScene(data,doc,packed)
