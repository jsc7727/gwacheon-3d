import {decodeCityPart} from './city-zstd.js'

// Warm a single worker during the first downloads. The readiness check
// preserves the original bytes if a browser blocks the worker script.
export function cityDecoder(){
  let worker,closed=false,queue=Promise.resolve(),stop
  function off(){
    worker?.terminate()
    worker=null
  }
  function request(data,transfer=[]){
    return new Promise(resolve=>{
      const timer=setTimeout(unavailable,20000)
      function finish(value){
        clearTimeout(timer)
        stop=null
        if(worker)worker.onmessage=worker.onerror=worker.onmessageerror=null
        resolve(value)
      }
      function unavailable(){off();finish(null)}
      stop=unavailable
      worker.onerror=e=>{e.preventDefault();unavailable()}
      worker.onmessageerror=unavailable
      worker.onmessage=e=>finish(e.data)
      try{worker.postMessage(data,transfer)}catch{unavailable()}
    })
  }
  try{worker=new Worker(new URL('./city-decode-worker.js',import.meta.url),{type:'module'})}
  catch{off()}
  if(worker)queue=request('ready').then(reply=>{if(reply!=='ready')off()})

  async function decode(bytes,part,target){
    if(closed)throw new Error('Cancelled city decoder')
    if(worker){
      const result=await request({bytes,part},[bytes.buffer])
      if(closed)throw new Error('Cancelled city decoder')
      if(result?.error)throw new Error(result.error)
      if(result instanceof Uint8Array&&result.length===target.length){
        target.set(result)
        return
      }
      off()
      // If a running worker crashed after taking ownership, readCity
      // retries this range locally. Never retry for a blocked startup.
      if(!bytes.byteLength)throw new Error('City decoder interrupted')
    }
    decodeCityPart(bytes,part,target)
  }
  return {
    read(bytes,part,target){
      const result=queue.then(()=>decode(bytes,part,target))
      queue=result.catch(()=>{})
      return result
    },
    close(){closed=true;if(stop)stop();else off()}
  }
}
