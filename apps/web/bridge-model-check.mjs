import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {test} from 'node:test'
import {setImmediate as nextTurn} from 'node:timers/promises'
import {crc32,gzipSync} from 'node:zlib'
import {loadBridge} from './bridge-model.js'
import {encode} from './studies/galhyeon-line/codec.js'

// One base triangle and two nearby detail triangles. Exercise the real
// decoder and Three groups without requiring a build or a network.
const sha=data=>createHash('sha256').update(data).digest('hex')
const data=new Map()
const origin='https://bridge.invalid/'
const files=['base','P1','P2'].map((id,x)=>{
  const xyz=new Float32Array([x,0,0,x+1,0,0,x,1,0])
  const raw=Buffer.concat([encode(new Uint32Array(xyz.buffer),3),encode(new Uint16Array([0,1,2]),1),Buffer.alloc(2)])
  const bytes=gzipSync(raw)
  const file='assets/bridge-'+sha(bytes).slice(0,16)+'.bin'
  data.set(origin+file,bytes)
  return {id,file,encodedSHA256:sha(bytes),encodedLength:bytes.length,sha256:sha(raw),length:raw.length,crc32:crc32(raw)}
})
const payload=Buffer.from(JSON.stringify({
  format:1,estimate:true,approved:false,applied:false,files,coarse:1,triangles:3,
  materials:[{rgba:[1,1,1,1],rough:1,metal:0}],
  chunks:files.map(({id},i)=>({id:i?id:'A1',parts:[['Pier',0,i>0,3,3,2]]})),
  zones:Array.from({length:31},(_,i)=>({id:'P'+(i+1),min:[i+1,0,0],max:[i+2,1,0],fine:i<2}))
}))
const options={manifestUrl:origin+'assets/model.json',manifestSHA256:sha(payload)}
data.set(options.manifestUrl,payload)
const camera={position:{x:0,y:0,z:0}}
const ok=url=>new Response(data.get(url))
const stalled=()=>new Promise(()=>{})
async function idle(model){
  const deadline=Date.now()+3000
  while(model.stats().loading&&Date.now()<deadline)await nextTurn()
  assert.equal(model.stats().loading,null)
}

for(const phase of ['headers','body'])test('30s deadline includes '+phase,async t=>{
  t.mock.timers.enable({apis:['setTimeout']})
  let signal,readingBody=false
  const pending=loadBridge({...options,request:(_,params)=>{
    signal=params.signal
    if(phase==='headers')return stalled()
    return new Promise(resolve=>setTimeout(()=>resolve({ok:true,arrayBuffer(){
      readingBody=true
      return stalled()
    }}),20_000))
  }})
  const result=assert.rejects(pending,{name:'TimeoutError'})
  t.mock.timers.tick(29_999)
  await nextTurn()
  assert(!signal.aborted)
  assert.equal(readingBody,phase==='body')
  t.mock.timers.tick(1)
  await result
  assert.equal(signal.reason.name,'TimeoutError')
})

test('external cancellation interrupts an unresponsive request',async()=>{
  const lifetime=new AbortController()
  let signal
  const pending=loadBridge({...options,signal:lifetime.signal,request:(_,params)=>{
    signal=params.signal
    return stalled()
  }})
  lifetime.abort()
  await assert.rejects(pending,{name:'AbortError'})
  assert.equal(signal.reason.name,'AbortError')
})

test('timeout is local to a section and hiding clears its error for retry',async t=>{
  t.mock.timers.enable({apis:['setTimeout']})
  const errors=[],signals=[]
  const model=await loadBridge({...options,onError:e=>errors.push(e),request:(url,{signal})=>{
    signals.push(signal)
    return signals.length===3?stalled():ok(url)
  }})
  t.after(model.dispose)
  model.update(camera)
  t.mock.timers.tick(30_000)
  await idle(model)
  assert.deepEqual(signals.map(s=>s.aborted),[false,false,true,false])
  assert.deepEqual(errors.map(e=>e.name),['TimeoutError'])
  assert.deepEqual(model.stats().errors,['P1'])
  assert.deepEqual(model.stats().details,['P2'])
  model.group.visible=false
  assert(model.update(camera))
  assert.equal(model.stats().detailTriangles,0)
  assert.deepEqual(model.stats().errors,[])
  model.group.visible=true
  model.update(camera)
  await idle(model)
  assert.deepEqual(model.stats().details,['P1','P2'])
})

test('hide and dispose abort pending details without attaching stale meshes',async()=>{
  let signal,resume
  const errors=[]
  const model=await loadBridge({...options,onError:e=>errors.push(e),request:(url,params)=>{
    if(url!==origin+files[1].file)return ok(url)
    signal=params.signal
    return new Promise(resolve=>{resume=()=>resolve(ok(url))})
  }})
  model.update(camera)
  model.group.visible=false
  model.update(camera)
  assert.equal(signal.reason.name,'AbortError')
  const late=resume
  model.group.visible=true
  model.update(camera)
  await nextTurn()
  assert(!signal.aborted)
  late()
  await nextTurn()
  assert.equal(model.stats().loading,'P1')
  assert.equal(model.stats().triangles,1)
  model.dispose()
  assert.equal(signal.reason.name,'AbortError')
  resume()
  await idle(model)
  assert.equal(model.stats().triangles,0)
  assert.equal(model.group.children.length,0)
  assert.deepEqual(errors,[])
})
