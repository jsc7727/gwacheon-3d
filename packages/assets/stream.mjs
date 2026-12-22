import { readFile,writeFile,mkdir,readdir,unlink } from 'node:fs/promises'
import { createHash } from 'node:crypto'
import { constants, crc32, zstdCompressSync } from 'node:zlib'
import { NodeIO } from '@gltf-transform/core'

// Keep the master GLB intact. Vite only references the small distribution
// parts, never the entire file. All parts have stable content-based URLs.
const city=await readFile('dist/city.glb')
const manifest={format:'zstd',length:city.length,sha256:createHash('sha256').update(city).digest('hex'),parts:[]}
const size=16*1024*1024
await mkdir('dist/city',{recursive:true})
for(let start=0;start<city.length;start+=size){
  const file='city-'+String(manifest.parts.length).padStart(3,'0')+'.bin'
  const bytes=city.subarray(start,start+size)
  // Compress each meshopt chunk independently so that decoding can
  // overlap network requests and does not require a second city buffer.
  const encoded=zstdCompressSync(bytes,{params:{
    [constants.ZSTD_c_compressionLevel]:19,
    [constants.ZSTD_c_checksumFlag]:1,
    [constants.ZSTD_c_nbWorkers]:0,
  }})
  manifest.parts.push({file,length:bytes.length,encodedLength:encoded.length,
    encodedCRC32:crc32(encoded),crc32:crc32(bytes)})
  await writeFile('dist/city/'+file,encoded)
}
for(const name of await readdir('dist/city')){
  if(/^city-\d+\.bin$/.test(name)&&!manifest.parts.some(p=>p.file===name))await unlink('dist/city/'+name)
}
await writeFile('dist/city.json',JSON.stringify(manifest))
console.log('City',city.length,'bytes in',manifest.parts.length,'zstd parts,',manifest.parts.reduce((n,p)=>n+p.encodedLength,0),'bytes delivered')

if (!process.argv.includes('--map-only')) {
  // Both engines use the same Blender silhouette and local joint pivots.
  // glTF +X right, +Y up, -Z forward -> Unreal X forward, Y right, Z up.
  const walker=await new NodeIO().read('Walker.glb')
  const body=[]
  const q=n=>Math.round(n*100000)/100000
  function local([x,y,z],scale=1){return [q(-z*scale),q(x*scale),q(y*scale)]}
  function triples(attr,scale){
    const out=[]
    for(let i=0;i<attr.getCount();i++)out.push(...local(attr.getElement(i,[]),scale))
    return out
  }
  function joint(node,parent=-1){
    const children=node.listChildren()
    const surface=children.find(n=>n.getMesh())
    if(!surface)throw new Error('Missing form '+node.getName())
    const primitive=surface.getMesh().listPrimitives()[0]
    const index=body.length
    body.push({name:node.getName(),parent,offset:local(node.getTranslation(),100),
      positions:triples(primitive.getAttribute('POSITION'),100),
      normals:triples(primitive.getAttribute('NORMAL'),1),
      triangles:Array.from(primitive.getIndices().getArray())})
    children.filter(n=>!n.getMesh()).forEach(n=>joint(n,index))
  }
  joint(walker.getRoot().listNodes().find(n=>n.getName()==='Hips'))
  if(body.length!==13)throw new Error('Walker rig changed')
  await writeFile('dist/walker-rig.json',JSON.stringify({body}))
}
