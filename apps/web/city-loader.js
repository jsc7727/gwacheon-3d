import manifest from '@gc/assets/dist/city.json'
import {readCity} from './city-stream.js'
const parts=import.meta.glob('../../packages/assets/dist/city/*.bin',{eager:true,import:'default',query:'?url'})

export async function loadCity(loader,onProgress,parallelReady){
  const buffer=await readCity(manifest,file=>parts['../../packages/assets/dist/city/'+file],onProgress,{parallelReady})
  return loader.parseAsync(buffer,'')
}
