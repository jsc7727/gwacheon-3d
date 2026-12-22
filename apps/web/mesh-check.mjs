// CPU check. Use the real Vite hook, browser decoder and GLTFLoader.
import assert from 'node:assert/strict'
import {mock} from 'node:test'
import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {meshInputs,meshPlugin} from './mesh-plugin.mjs'
import {loadMesh,loadMeshBytes} from './mesh-loader.js'

const hash=bytes=>createHash('sha256').update(bytes).digest('hex')
const plugin=meshPlugin()
assert.equal(plugin.apply,'build')
plugin.configResolved({base:'/demo/'})
assert.equal(plugin.resolveId('@gc/assets/Zelkova.png?url'),undefined)
assert.equal(plugin.resolveId('@gc/assets/Gwacheon.glb?url'),undefined)
for(const [label,path] of meshInputs){
  const specifier=label==='Galhyeon-extensions'
    ?'../blender/review-queue/infrastructure/galhyeon-extensions/r1/city/Galhyeon-extensions.glb?url'
    :'@gc/assets/'+label+'.glb?url'
  const emitted=[]
  const js=plugin.load.call({addWatchFile:p=>assert.equal(p,path),emitFile:item=>emitted.push(item)},plugin.resolveId(specifier))
  const {default:asset}=await import('data:text/javascript,'+encodeURIComponent(js))
  const raw=readFileSync(path)
  assert.equal(emitted.length,1)
  const [{source:packed,fileName}]=emitted
  assert.equal(asset.url,'/demo/'+fileName)
  assert.equal(fileName,'assets/'+label+'-'+hash(packed).slice(0,16)+'.bin')
  assert.equal(asset.sha256,hash(raw))
  assert.equal(asset.encodedSHA256,hash(packed))
  assert.ok(packed.length<raw.length)
  const attempts=[]
  const bad=packed.slice().map((b,i)=>i===packed.length-1?b^1:b)
  const decoded=await loadMeshBytes(asset,{request:(url,{cache})=>{
    assert.equal(url,asset.url)
    attempts.push(cache)
    return new Response(cache==='reload'?packed:bad)
  }})
  assert.deepEqual(attempts,['default','reload'])
  assert(raw.equals(decoded))
  assert.equal(decoded.buffer.byteLength,raw.length)
  const request=async()=>new Response(packed)
  const net=mock.method(globalThis,'fetch',request)
  try{
    const {scene}=await loadMesh(new GLTFLoader(),asset)
    assert(scene.children.length,label)
  }finally{net.mock.restore()}
  const url='local/'+label+'.glb'
  assert.equal(await loadMesh({loadAsync:key=>key},url),url)
  if(globalThis.crypto?.subtle){
    await assert.rejects(loadMeshBytes({...asset,sha256:'wrong'},{request}),/SHA-256 mismatch/)
    await assert.rejects(loadMeshBytes({...asset,encodedSHA256:'wrong'},{request}),/SHA-256 mismatch/)
  }
  await assert.rejects(loadMeshBytes({...asset,crc32:asset.crc32+1},{request}),/Decoded city integrity/)
  await assert.rejects(loadMeshBytes({...asset,encodedCRC32:asset.encodedCRC32+1},{request}),/Compressed city integrity/)
  await assert.rejects(loadMeshBytes(asset,{request:()=>new Response(packed.subarray(0,-1))}),/packed .* length/)
  const controller=new AbortController()
  let tries=0
  await assert.rejects(loadMeshBytes(asset,{signal:controller.signal,request:(_,opts)=>{
    tries++
    controller.abort()
    opts.signal.throwIfAborted()
  }}),{name:'AbortError'})
  assert.equal(tries,1)
  console.log(label,'decoded, parsed, verified, retried and cancelled',packed.length,'/',raw.length)
}
