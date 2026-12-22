import {unpackBridge} from './bridge-stream.js'

self.onmessage=async ({data:{manifest,id,bytes}})=>{
  try{
    const batches=await unpackBridge(manifest,id,bytes)
    self.postMessage({batches},batches.flatMap(b=>[b.positions.buffer,b.indices.buffer]))
  }catch(e){self.postMessage({error:e.message})}
}
