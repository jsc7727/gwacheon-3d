import {cityDecoder} from './city-decoder.js'

// One range per compressed file. Retrying a range overwrites it in place,
// without buffering a second copy of the city or re-fetching its neighbours.
export async function readCity(manifest,urlFor,progress,{idleMs=20000,request=fetch,parallelReady}={}){
  const zstd=manifest.format==='zstd'
  if(!zstd && manifest.format && !['raw','gzip'].includes(manifest.format))throw new Error('Unknown city format')
  const buffer=new Uint8Array(manifest.length)
  let offset=0,next=0,done=0,retrying=0,lastPercent=-1
  const jobs=manifest.parts.map(part=>{
    const {file,length}=part
    const url=urlFor(file)
    if(!url)throw new Error('Missing city asset '+file)
    if(zstd && (!Number.isSafeInteger(part.encodedLength) || part.encodedLength<=0 ||
        part.encodedLength>25*1024**2 || !Number.isSafeInteger(length) || length<=0 || length>16*1024**2))
      throw new Error('Invalid city part length')
    const job={url,start:offset,length,part,received:0}
    offset+=length
    return job
  })
  if(offset!==buffer.length)throw new Error('Invalid city manifest')
  // Offsets were assigned in file order. Start large ranges early to avoid
  // leaving one long tail on the wire after the other two requests finish.
  if(zstd)jobs.sort((a,b)=>b.part.encodedLength-a.part.encodedLength)
  const decoder=zstd?cityDecoder():null
  const pending=new Set()
  let failed=false
  function report(force=false){
    if(failed)return
    // The last compressed block and its checksum may still be outstanding.
    const percent=Math.min(99,Math.floor(100*done/buffer.length))
    if(force||percent!==lastPercent)progress(percent,retrying>0)
    lastPercent=percent
  }
  async function readPart(job,retry){
    const controller=new AbortController()
    pending.add(controller)
    let timer
    function arm(){
      clearTimeout(timer)
      timer=setTimeout(()=>controller.abort(),idleMs)
    }
    arm()
    try{
      const response=await request(job.url,{signal:controller.signal,cache:retry?'reload':'default',priority:'high'})
      if(!response.ok||!response.body)throw new Error('City part '+response.status)
      let body=response.body
      if(manifest.format==='gzip'){
        body=body.pipeThrough(new TransformStream({
          transform(chunk,sink){arm();sink.enqueue(chunk)}
        }))
        if(typeof DecompressionStream==='function'){
          body=body.pipeThrough(new DecompressionStream('gzip'))
        }else{
          const {gunzipSync}=await import('fflate')
          const packed=await new Response(body).arrayBuffer()
          body=new Response(gunzipSync(new Uint8Array(packed))).body
        }
      }
      const expected=zstd?job.part.encodedLength:job.length
      const target=buffer.subarray(job.start,job.start+job.length)
      const bytes=zstd?new Uint8Array(expected):target
      const reader=body.getReader()
      let cursor=0
      for(;;){
        const chunk=await reader.read()
        if(chunk.done)break
        if(manifest.format!=='gzip')arm()
        if(cursor+chunk.value.length>expected)throw new Error('City part larger than expected')
        bytes.set(chunk.value,cursor)
        cursor+=chunk.value.length
        const progressBytes=zstd?Math.floor(cursor*job.length/expected):cursor
        if(progressBytes>job.received){
          done+=progressBytes-job.received
          job.received=progressBytes
          report()
        }
      }
      if(cursor!==expected)throw new Error('Truncated city file')
      clearTimeout(timer)
      if(zstd)await decoder.read(bytes,job.part,target)
    }catch(error){
      controller.abort()
      throw error
    }finally{
      clearTimeout(timer)
      pending.delete(controller)
    }
  }
  async function worker(){
    while(!failed&&next<jobs.length){
      const job=jobs[next++]
      try{
        await readPart(job,false)
      }catch{
        if(failed)return
        retrying++
        report(true)
        await readPart(job,true)
        if(failed)return
        retrying--
        report(true)
      }
    }
  }
  try{
    report()
    const first=worker()
    // Cached files can finish before the banner has buffered. Never hold
    // a completed city, a fetch error or an explicit map entry for the film.
    if(parallelReady)await Promise.race([first,parallelReady])
    await Promise.all([first,worker(),worker()])
  }catch(error){
    failed=true
    for(const controller of pending)controller.abort()
    throw error
  }finally{
    decoder?.close()
  }
  if(globalThis.crypto?.subtle){
    const hash=new Uint8Array(await crypto.subtle.digest('SHA-256',buffer))
    if(Array.from(hash,x=>x.toString(16).padStart(2,'0')).join('')!==manifest.sha256)throw new Error('City integrity mismatch')
  }
  progress(100,false)
  return buffer.buffer
}
