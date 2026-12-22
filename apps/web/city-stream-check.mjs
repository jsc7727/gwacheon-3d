import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {gzipSync,zstdCompressSync,crc32} from 'node:zlib'
import {readCity} from './city-stream.js'

const parts={first:'glTF',middle:'geometry',last:'end'}
const city=Buffer.from(Object.values(parts).join(''))
const manifest={
  parts:Object.entries(parts).map(([file,data])=>({file,length:data.length})),
  length:city.length,sha256:createHash('sha256').update(city).digest('hex')
}
const read=(request,info=manifest,progress=()=>{},idleMs=1000)=>
  readCity(info,file=>file,progress,{request,idleMs})

// A warming banner must not block already cached city parts. Opening
// the map releases both remaining transfers even if the first is pending.
{
  const {promise:parallelReady,resolve:release}=Promise.withResolvers()
  const cached=file=>new Response(parts[file])
  const start=request=>readCity(manifest,file=>file,()=>{},{request,parallelReady})
  assert.deepEqual(Buffer.from(await start(cached)),city)
  const calls=[]
  const {promise:body,resolve:complete}=Promise.withResolvers()
  const loading=start(file=>{
    calls.push(file)
    return file==='first'?body:cached(file)
  })
  assert.deepEqual(calls,['first'])
  release()
  await new Promise(resolve=>setImmediate(resolve))
  assert.deepEqual(calls,Object.keys(parts))
  complete(cached('first'))
  assert.deepEqual(Buffer.from(await loading),city)
}

// Model a fetch whose body stalls after delivering bytes. A real fetch
// rejects pending reads when the request's AbortSignal fires.
function stall(signal){
  return new Response(new ReadableStream({start(controller){
    controller.enqueue(Buffer.from('bad'))
    signal.addEventListener('abort',()=>controller.error(signal.reason),{once:true})
  }}))
}
for(const fault of ['stall','truncated','gzip']){
  const calls={first:[],middle:[],last:[]},events=[]
  const gzip=fault==='gzip'
  const result=await read((file,{cache,signal})=>{
    calls[file].push(cache)
    if(file==='middle'&&calls[file].length===1){
      if(fault==='stall')return stall(signal)
      return new Response('bad')
    }
    return new Response(gzip?gzipSync(parts[file]):parts[file])
  },{...manifest,format:gzip?'gzip':'raw'},(percent,retry)=>events.push([percent,retry]),gzip?1000:80)
  assert.deepEqual(Buffer.from(result),city)
  assert.deepEqual(calls,{first:['default'],middle:['default','reload'],last:['default']})
  assert.deepEqual(events[0],[0,false])
  assert.ok(events.some(([,retry])=>retry))
  assert.deepEqual(events.at(-1),[100,false])
  for(let i=1;i<events.length;i++){
    assert.ok(events[i-1][0]<=events[i][0]&&events[i-1][0]<100)
  }
}

// Exhausting the retry budget cancels both in-flight neighbours.
const neighbours=[]
let attempts=0
await assert.rejects(read((file,{signal})=>{
  if(file==='middle'){
    attempts++
    return new Response(null,{status:503})
  }
  neighbours.push(signal)
  return stall(signal)
}),/503/)
assert.equal(attempts,2)
assert.deepEqual(neighbours.map(signal=>signal.aborted),[true,true])
await assert.rejects(read(file=>new Response(parts[file]),{...manifest,sha256:'0'.repeat(64)}),/integrity mismatch/)

const native=globalThis.DecompressionStream
try{
  globalThis.DecompressionStream=undefined
  const fallback=await read(file=>new Response(gzipSync(parts[file])),{...manifest,format:'gzip'})
  assert.deepEqual(Buffer.from(fallback),city)
}finally{globalThis.DecompressionStream=native}
console.log('City stream: idle timeout, truncation, gzip retry, progress, cancellation, integrity and fallback passed')

// The same size-bounded decoder must also work without Worker privileges,
// WebAssembly, Web Crypto (HTTP LAN) or a native decompression stream.
const packed=Object.fromEntries(Object.entries(parts).map(([key,v])=>[key,zstdCompressSync(v)]))
const zstd={...manifest,format:'zstd',parts:manifest.parts.map(part=>({
  ...part,encodedLength:packed[part.file].length,
  encodedCRC32:crc32(packed[part.file]),crc32:crc32(parts[part.file])
}))}
const originalWorker=Object.getOwnPropertyDescriptor(globalThis,'Worker')
const originalCrypto=Object.getOwnPropertyDescriptor(globalThis,'crypto')
try{
  Object.defineProperty(globalThis,'crypto',{configurable:true,value:undefined})
  for(const blocked of ['sync','async']){
    let created=0
    globalThis.Worker=class {
      constructor(){
        created++
        if(blocked==='sync')throw new Error('Worker blocked')
      }
      postMessage(){queueMicrotask(()=>this.onerror({preventDefault(){}}))}
      terminate(){}
    }
    const calls={first:[],middle:[],last:[]},progress=[]
    const result=await read((file,{cache})=>{
      calls[file].push(cache)
      const bytes=Buffer.from(packed[file])
      if(file==='middle' && cache==='default')bytes[bytes.length-1]^=1
      return new Response(bytes)
    },zstd,(n,retrying)=>progress.push([n,retrying]))
    assert.deepEqual(Buffer.from(result),city)
    assert.equal(created,1)
    assert.deepEqual(calls,{first:['default'],middle:['default','reload'],last:['default']})
    assert.deepEqual(progress.at(-1),[100,false])
    assert.ok(progress.some(([,retry])=>retry))
    assert.ok(progress.every(([value],i)=>!i||value>=progress[i-1][0]))
  }
  await assert.rejects(read(f=>new Response(packed[f].subarray(1)),zstd),/Truncated/)
  await assert.rejects(read(f=>new Response(Buffer.concat([packed[f],Buffer.alloc(1)])),zstd),/larger/)
  await assert.rejects(read(f=>new Response(packed[f]),{...zstd,
    parts:zstd.parts.map(p=>({...p,crc32:p.crc32^1}))}),/Decoded city integrity/)
}finally{
  for(const [name,value] of [['Worker',originalWorker],['crypto',originalCrypto]]){
    if(value)Object.defineProperty(globalThis,name,value)
    else delete globalThis[name]
  }
}
await assert.rejects(read(f=>new Response(packed[f]),{...zstd,sha256:'0'.repeat(64)}),/integrity/)
console.log('Zstd blocked worker fallback, transfer limits, selective retry, CRC and SHA-256 passed')

// Successful worker startup transfers ownership. A runtime crash affects
// only the detached range, while a blocked startup requires no refetch.
for(const crash of [false,true]){
  const calls=[],transfers=[]
  globalThis.Worker=class {
    postMessage(message,transfer){
      if(message==='ready')return queueMicrotask(()=>this.onmessage({data:'ready'}))
      const input=structuredClone(message,{transfer})
      assert.equal(message.bytes.byteLength,0)
      transfers.push(input.part.file)
      if(crash)return queueMicrotask(()=>this.onerror({preventDefault(){}}))
      queueMicrotask(()=>this.onmessage({data:new Uint8Array(Buffer.from(parts[input.part.file]))}))
    }
    terminate(){}
  }
  try{
    const result=await read((file,options)=>{
      calls.push(file)
      assert.equal(options.priority,'high')
      return new Response(packed[file])
    },zstd)
    assert.deepEqual(Buffer.from(result),city)
    assert.equal(calls.length,crash?4:3)
    assert.equal(transfers.length,crash?1:3)
    if(crash)assert.equal(calls.at(-1),transfers[0])
  }finally{
    if(originalWorker)Object.defineProperty(globalThis,'Worker',originalWorker)
    else delete globalThis.Worker
  }
}
console.log('City stream: worker readiness, zero-copy input and interrupted range recovery passed')
