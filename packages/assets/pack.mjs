import { mkdir, stat } from 'node:fs/promises'
import { NodeIO } from '@gltf-transform/core'
import { EXTMeshoptCompression, KHRMaterialsClearcoat,KHRMaterialsEmissiveStrength } from '@gltf-transform/extensions'
import { joinPrimitives, prune, transformPrimitive } from '@gltf-transform/functions'
import { MeshoptEncoder } from 'meshoptimizer'
import { packZelkova } from './zelkova.mjs'

await MeshoptEncoder.ready
const io = new NodeIO().registerExtensions([EXTMeshoptCompression,KHRMaterialsClearcoat,KHRMaterialsEmissiveStrength])
  .registerDependencies({ 'meshopt.encoder': MeshoptEncoder })
const doc = await io.read('Gwacheon.glb')
await mkdir('dist',{recursive:true})
// Inspect the original crown and trunk batches before joining or optimizing.
if (!process.argv.includes('--map-only')) await packZelkova(doc)
// Batch each family of components once. Record exact index ranges for the
// building inspector so zooming in does not require fetching a second model.
const groups=new Map()
for (const node of doc.getRoot().listNodes()){
  const {buildingId,layer}=node.getExtras()
  if (!buildingId) continue
  const [prim]=node.getMesh().listPrimitives()
  transformPrimitive(prim,node.getWorldMatrix())
  // Surface maps are bound from daylight.json after GLB decoding.
  const key=layer+'_'+prim.getMaterial().getName()
  if(!groups.has(key))groups.set(key,{layer,ranges:{},start:0,prims:[]})
  const group=groups.get(key)
  const count=prim.getIndices().getCount()
  group.ranges[buildingId]=[group.start,count]
  group.start+=count
  group.prims.push(prim)
  node.dispose()
}
for(const [key,{layer,ranges,prims}] of groups){
  const mesh=doc.createMesh(key).addPrimitive(joinPrimitives(prims))
  const node=doc.createNode(key).setMesh(mesh).setExtras({layer,ranges})
  doc.getRoot().listScenes()[0].addChild(node)
}
await doc.transform(prune({keepExtras:false,keepAttributes:true,keepSolidTextures:true}))
// Keep the original float coordinates. Quantization at city scale shifts fine facades.
doc.createExtension(EXTMeshoptCompression).setRequired(true)
  .setEncoderOptions({method: EXTMeshoptCompression.EncoderMethod.QUANTIZE})
await io.write('dist/city.glb',doc)
console.log('GLB bytes', (await stat('Gwacheon.glb')).size, '->', (await stat('dist/city.glb')).size)

// Expose each .blend as an independent download. Do not transfer the entire
// archive when someone is inspecting a single facility.
import { readFile,writeFile } from 'node:fs/promises'
import { unzipSync } from 'fflate'
const archive = unzipSync(await readFile('Gwacheon-buildings.zip'))
const {buildings} = JSON.parse(await readFile('map.json','utf8'))
const seen = new Set()
await writeFile('dist/textures.json',archive['textures.json'])
await mkdir('dist/buildings',{recursive:true})
for(const [filename,contents] of Object.entries(archive)){
  const id=filename.match(/^(B_\d+) .*\.blend$/)?.[1]
  if(!id)continue
  if(!buildings[id]?.height || seen.has(id) || contents.length<1024)throw new Error(filename)
  await writeFile('dist/buildings/'+id+'.blend',contents)
  seen.add(id)
}
if(seen.size!==Object.values(buildings).filter(b=>b.height).length)throw new Error('Incomplete Blender package')
console.log('Bundled',seen.size,'Blender files with texture manifests')
await import('./stream.mjs')
