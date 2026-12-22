import {createHash} from 'node:crypto'
import {readFileSync} from 'node:fs'
import {fileURLToPath} from 'node:url'
import {constants,crc32,zstdCompressSync} from 'node:zlib'

// Only these three single-file models opt in. Keep the normal Vite URL
// imports in dev and leave the Blender exports and the main city untouched.
const extension='../blender/review-queue/infrastructure/galhyeon-extensions/r1/city/Galhyeon-extensions.glb'
export const meshInputs=new Map([
  ['Walker','../../packages/assets/Walker.glb'],
  ['Zelkova','../../packages/assets/Zelkova.glb'],
  ['Galhyeon-extensions',extension]
].map(([key,file])=>[key,fileURLToPath(new URL(file,import.meta.url))]))
const ids=new Map([
  ['@gc/assets/Walker.glb?url','Walker'],
  ['@gc/assets/Zelkova.glb?url','Zelkova'],
  [extension+'?url','Galhyeon-extensions']
])
const prefix='\0gc-packed-mesh:'
const hash=bytes=>createHash('sha256').update(bytes).digest('hex')

export function packMesh(label,raw){
  if(raw.toString('ascii',0,4)!=='glTF'||raw.readUInt32LE(4)!==2||raw.readUInt32LE(8)!==raw.length)
    throw Error('Invalid GLB '+label)
  const bytes=zstdCompressSync(raw,{params:{[constants.ZSTD_c_compressionLevel]:19}})
  const encodedSHA256=hash(bytes)
  const fileName='assets/'+label+'-'+encodedSHA256.slice(0,16)+'.bin'
  const info={label,length:raw.length,sha256:hash(raw),crc32:crc32(raw),
    encodedLength:bytes.length,encodedSHA256,encodedCRC32:crc32(bytes)}
  return {fileName,bytes,info}
}

export function meshPlugin(){
  let base
  return {
    name:'gc-packed-mesh',apply:'build',enforce:'pre',
    configResolved(config){base=config.base},
    resolveId(id){if(ids.has(id))return prefix+ids.get(id)},
    load(id){
      if(!id.startsWith(prefix))return
      const key=id.slice(prefix.length),path=meshInputs.get(key)
      this.addWatchFile(path)
      const {fileName,bytes,info}=packMesh(key,readFileSync(path))
      this.emitFile({type:'asset',fileName,source:bytes})
      return 'export default '+JSON.stringify({...info,url:base+fileName})
    }
  }
}
