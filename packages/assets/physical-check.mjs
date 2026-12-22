import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { unzipSync } from 'fflate'

// Called after validating the original and batched scene. No spatial checks
// depend on the rendering configuration of the browser or GPU.
export function verifyPhysicalScene(data,doc,packed){
  const style=JSON.parse(readFileSync('daylight.json'))
  assert.deepEqual(data.terrain,style.terrain)
  assert.ok(data.terrain.estimated && data.terrain.controlCount===8)
  const beds=doc.getRoot().listNodes().filter(n=>n.getExtras().layer==='Foundation')
  assert.equal(beds.length,Object.values(data.buildings).filter(b=>b.height).length)
  const foundSigns=new Set(doc.getRoot().listNodes().filter(n=>n.getExtras().layer==='Sign')
    .map(n=>n.getExtras().buildingId))
  const signs=Object.keys(data.buildings).filter(k=>data.buildings[k].observed?.sign)
  assert.deepEqual(foundSigns,new Set(signs))
  const entries=Object.entries(data.buildings)
  for(const [layer,applies] of [['RoofStudy',b=>b.roofEvidence?.status==='observed'],['Elevation',b=>b.sideEvidence]]){
    const expected=entries.filter(([,b])=>applies(b)).map(([id])=>id)
    const actual=packed.getRoot().listNodes().filter(n=>n.getExtras().layer===layer)
      .flatMap(n=>Object.keys(n.getExtras().ranges))
    assert.ok(expected.length>0,layer)
    assert.deepEqual(new Set(actual),new Set(expected),layer)
    console.log('Matched',layer,expected.length,'owners to packed detail ranges')
  }
  for(const [,b] of entries){
    if(b.sideEvidence?.scope==='complex'){
      assert.equal(data.buildings[b.sideEvidence.example].sideEvidence.scope,'visible')
    }
  }
  for(const file of readFileSync('pbr.sha256','utf8').trim().split('\n')){
    const [sha,name]=file.split(/\s+/)
    assert.equal(createHash('sha256').update(readFileSync('pbr/'+name)).digest('hex'),sha,name)
  }
  for(const mesh of packed.getRoot().listMeshes()){
    for(const prim of mesh.listPrimitives()){
      const {asset}=style.surfaces[prim.getMaterial().getName()]
      if(!asset)continue
      const uv=prim.getAttribute('TEXCOORD_0')
      assert.ok(uv && uv.getCount()===prim.getAttribute('POSITION').getCount(),mesh.getName())
      assert.ok(uv.getArray().every(Number.isFinite))
    }
  }
  const terrain=doc.getRoot().listNodes().find(n=>n.getName()==='Ground')
  const pos=terrain.getMesh().listPrimitives()[0].getAttribute('POSITION')
  const heights=Array.from({length:pos.getCount()},(_,i)=>pos.getElement(i,[])[1])
  const min=heights.reduce((a,b)=>Math.min(a,b)),max=heights.reduce((a,b)=>Math.max(a,b))
  assert.ok(max-min>25 && min<0 && max>0)
  const archive=unzipSync(readFileSync('Gwacheon-buildings.zip'))
  const dependencies=JSON.parse(new TextDecoder().decode(archive['textures.json']))
  assert.equal(Object.keys(dependencies).length,beds.length)
  for(const [key,files] of Object.entries(dependencies)){
    assert.ok(files.length && data.buildings[key].height)
    for(const file of files)assert.ok(archive['pbr/'+file]?.length>1024,file)
  }
  for(const name of Object.keys(archive).filter(n=>n.startsWith('pbr/'))){
    assert.ok(readFileSync(name).equals(archive[name]),name)
  }
  console.log('Estimated ground range',...[min,max].map(h=>(h+data.terrain.datumM+.15).toFixed(2)),
    'metres. Verified',foundSigns.size,'sign owners, surface coordinates and',beds.length,'material manifests.')
}
