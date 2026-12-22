import {decodeCityPart} from './city-zstd.js'

self.onmessage=({data})=>{
  if(data==="ready")return self.postMessage("ready")
  const {bytes,part}=data
  try{
    const out=decodeCityPart(bytes,part)
    self.postMessage(out,[out.buffer])
  }catch(error){
    self.postMessage({error:error.message})
  }
}
