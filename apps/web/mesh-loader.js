import {decodeCityPart} from './city-zstd.js'
import {loadBinary} from './walk/grid.js'

// The asset is a plain URL in dev or a build-time descriptor in production.
// Validate compressed bytes before decoding to a bounded output. loadBinary
// also checks the restored SHA-256 (CRC on a non-secure LAN) and retries.
export function loadMeshBytes(asset,options){
  return loadBinary(asset,{...options,unpack:decodeCityPart})
}

export async function loadMesh(loader,asset){
  if(typeof asset==='string')return loader.loadAsync(asset)
  const raw=await loadMeshBytes(asset)
  return loader.parseAsync(raw.buffer,'')
}
