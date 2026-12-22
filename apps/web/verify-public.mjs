// Read-only verification of the public Sites snapshot. No account or cookies.
import {readdir,readFile} from 'node:fs/promises'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'
import {setTimeout as wait} from 'node:timers/promises'
import {gunzipSync,zstdDecompressSync} from 'node:zlib'
import {isBlendAsset, verifyBlends} from './verify-blends.mjs'
import {verifyBridge} from './verify-bridge.mjs'

const origin = 'https://gwacheon-3d.gabialeo523.chatgpt.site/'
const snapshot = process.argv.includes('--snapshot')
const dist = new URL(snapshot ? '../sites-gwacheon/dist/' : 'dist/',import.meta.url)
const assets = (await readdir(new URL('assets/',dist))).map(n=>'assets/'+n)
const cityPart = /^assets\/city-(\d+)-[\w-]+\.bin$/
const hash = value => createHash('sha256').update(value).digest('hex')
const options = process.argv.slice(2).filter(v=>v!=='--snapshot')
assert.ok(options.every(v=>v==='--all'||/^B_\d+$/.test(v)), 'Pass --all or building IDs')
const matches = new Set(options)
const full = matches.has('--all')
let files=0,bytes=0
const downloaded=new Set()
async function fetchFile(key){
  for(let attempt=0;attempt<3;attempt++){
    try {
      const res=await fetch(new URL(key,origin),{redirect:'error',credentials:'omit',signal:AbortSignal.timeout(60000)})
      if(!res.ok)throw new Error(key+' '+res.status)
      if(key==='galhyeon'||key==='?bridge=galhyeon'||key==='?walk=bridge'){
        assert.match(res.headers.get('content-type')??'',/^text\/html/i,key+' must serve HTML')
      }
      const data=Buffer.from(await res.arrayBuffer())
      files++
      bytes+=data.length
      return data
    } catch(err) {
      if(attempt===2)throw err
      await wait((attempt+1)*1200)
    }
  }
}
async function equal(key){
  const body=await fetchFile(key)
  assert.equal(hash(body),hash(await readFile(new URL(key,dist))), key+' mismatch')
  downloaded.add(key)
  return body
}

// The snapshot has its own hashed filenames, codecs and GLB digest. Never
// load the current web build or packages/assets/dist/city.json in this mode.
async function verifySnapshotCity(entry){
  const script=downloaded.has(entry)?await readFile(new URL(entry,dist)):await equal(entry)
  const parts=assets.filter(k=>cityPart.test(k)).sort((a,b)=>Number(a.match(cityPart)[1])-Number(b.match(cityPart)[1]))
  assert(parts.length,'No snapshot city parts')
  let length=0,expectedLength,decode
  const digest=createHash('sha256')
  for(const [i,key] of parts.entries()){
    assert.equal(Number(key.match(cityPart)[1]),i,'Missing or duplicate snapshot city part '+i)
    assert(script.includes(key),'Unreferenced snapshot city part '+key)
    const encoded=await equal(key)
    if(!i){
      if(encoded.readUInt32LE()===0xfd2fb528)decode=zstdDecompressSync
      else if(encoded.readUInt16LE()===0x8b1f)decode=gunzipSync
      else decode=value=>value
    }
    const raw=decode(encoded,{maxOutputLength:32*1024**2})
    if(!i){
      assert.equal(raw.toString('ascii',0,4),'glTF','Invalid snapshot model')
      assert.equal(raw.readUInt32LE(4),2,'Invalid snapshot GLB version')
      expectedLength=raw.readUInt32LE(8)
    }
    length+=raw.length
    digest.update(raw)
  }
  assert.equal(length,expectedLength,'Snapshot GLB length mismatch')
  const sha256=digest.digest('hex')
  assert(script.includes(sha256),'Snapshot city SHA-256 missing from its entry script')
  console.log('Verified snapshot city', {parts:parts.length,length,sha256})
}
let entry,home
for(const name of ['index.html','survey.html','road-review.html']){
  const local=await readFile(new URL(name,dist),'utf8')
  const remote=(await fetchFile(name==='index.html'?'':name.slice(0,-5))).toString()
  const refs=[...local.matchAll(/(?:src|href)="(\/assets\/[^"]+)"/g)].map(m=>m[1])
  assert.ok(refs.length>0 && refs.every(ref=>remote.includes(ref)),name+' outdated references')
  if(name==='index.html'){
    entry=refs.find(ref=>/^\/assets\/main-[\w-]+\.js$/.test(ref))?.slice(1)
    home=remote
    assert.equal(/\bhref=["']\/galhyeon["']/.test(remote),/\bhref=["']\/galhyeon["']/.test(local),
      'Galhyeon menu link differs from release')
  }
}
const localHome=await readFile(new URL('index.html',dist),'utf8')
for(const provider of ['google','naver']){
  const name=provider+'-site-verification'
  if(snapshot&&!localHome.includes('name="'+name+'"'))continue
  const tag=new RegExp('<meta name="'+name+'" content="[^"]+"','g')
  const proof=localHome.match(tag)
  assert.equal(proof?.length,1,'Missing or duplicate '+name)
  assert.deepEqual(home.match(tag),proof,name+' differs from build')
}
if(localHome.includes('name="google-site-verification"')){
  for(const file of ['robots.txt','sitemap.xml','gwacheon-3d.jpg'])await equal(file)
  if(!snapshot||home.includes('href="/seasons"')){
    for(const file of ['llms.txt','seasons.jpg'])await equal(file)
    for(const route of ['guide','seasons']){
      const html=(await fetchFile(route)).toString()
      const local=await readFile(new URL(route+'.html',dist),'utf8')
      const ld=local.match(/<script type="application\/ld\+json">[^<]+<\/script>/)?.[0]
      assert(ld&&html.includes(ld)&&html.includes('href="'+origin+route+'"'),route+' metadata')
    }
  }
  console.log('Public metadata, sitemap, robots and link preview verified')
}
const hasBridge=(await readdir(dist)).includes('galhyeon.html')
const bridge=await verifyBridge({files:assets,read:equal,index:home,snapshot,
  local:hasBridge?await readFile(new URL('galhyeon.html',dist)):undefined,
  served:hasBridge?await fetchFile('galhyeon'):undefined})
if(bridge?.cityBytes){
  for(const path of ['?bridge=galhyeon','?walk=bridge']){
    const page=(await fetchFile(path)).toString()
    assert(entry && page.includes('/'+entry),'Wrong Galhyeon map entry for '+path)
    for(const id of ['bridgeFocus','bridgeCard','bridgeWalk']){
      assert(home.includes('id="'+id+'"') && page.includes('id="'+id+'"'),'Missing '+id+' for '+path)
    }
    assert(page.includes('href="/galhyeon"'),'Missing standalone bridge link for '+path)
    console.log('Verified public bridge route',path,entry)
  }
}
if(snapshot){
  assert(entry && assets.includes(entry),'Missing snapshot main entry')
  await verifySnapshotCity(entry)
}else{
  const {verifyCity,verifyMeshes}=await import('./verify-dist.mjs')
  await verifyMeshes(equal)
  await verifyCity(equal)
}
const blender=await verifyBlends(assets,equal,{
  ids:full?undefined:[...matches], compareOriginals:!snapshot, verifyTextures:!snapshot||full,
})
const selection=assets.filter(k=>{
  if(isBlendAsset(k)||downloaded.has(k))return false
  return full||/\.(js|css|bin|glb)$/.test(k)
})
let at=0
async function consume(){
  while(at<selection.length)await equal(selection[at++])
}
await Promise.all(Array.from({length:4},consume))
console.log('Anonymous download checks passed', {files,bytes,blender,bridge,
  baseline:snapshot?'Sites snapshot':'current build and originals',html:'asset references',all:full})
