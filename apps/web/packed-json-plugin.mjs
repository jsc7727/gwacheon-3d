import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {resolve} from 'node:path'
import {constants,zstdCompressSync} from 'node:zlib'
import {decompress} from 'fzstd'

// Build-only data modules. Limit compression to the original project inputs:
// do not intercept workers, URL imports, third-party JSON or installed GLBs.
const files=[
  '../../packages/assets/map.json','../../packages/assets/walk.json',
  ...['street-review','road-audit','fixture-review','survey','signal-review',
    'galhyeon-clearance','itinerary'].map(name=>'../../packages/gis/'+name+'.json'),
  'overview-car-paths.json','overview-person-paths.json','galhyeon-car-paths.json',
  'turns/paths.json','traffic-signals.json','road-review-map.svg?raw'
]
const tag='\0gc-packed:'

// Vite can share one fzstd chunk with the road viewer. The inline data
// itself needs no runtime fetch or asynchronous change to its consumers.
const decoder=`
import {decompress} from 'fzstd'
function unpack(value){
  const s=atob(value),bytes=new Uint8Array(s.length)
  for(let j=0;j<s.length;j++)bytes[j]=s.charCodeAt(j)
  return new TextDecoder('utf-8',{fatal:true}).decode(decompress(bytes))
}
`
function encode(text){
  const raw=Buffer.from(text)
  const packed=zstdCompressSync(raw,{params:{[constants.ZSTD_c_compressionLevel]:17}})
  const literal=packed.toString('base64')
  assert(raw.equals(decompress(Buffer.from(literal,'base64'))),'Packed data round trip')
  return JSON.stringify(literal)
}
function expression(value){
  const text=JSON.stringify(value,(_,v)=>Object.is(v,-0)?JSON.rawJSON('-0'):v)
  assert.deepStrictEqual(JSON.parse(text),value)
  return '/*#__PURE__*/JSON.parse(/*#__PURE__*/unpack('+encode(text)+'))'
}

export function packedJsonPlugin(){
  const sources=new Map()
  return {
    name:'gc-packed-json',apply:'build',enforce:'pre',
    configResolved({root}){
      for(const name of files){
        const path=resolve(root,name).replaceAll('\\','/')
        sources.set(path,path.replace(/(?:\.json|\.svg\?raw)$/,'.js'))
      }
    },
    async resolveId(source,importer){
      if(!/\.json$|\.svg\?raw$/.test(source))return
      const resolved=await this.resolve(source,importer,{skipSelf:true})
      const id=resolved&&!resolved.external&&sources.get(resolved.id)
      if(id)return tag+id
    },
    load(id){
      if(!id.startsWith(tag))return
      const [path]=[...sources].find(([,module])=>id===tag+module)
      const file=path.replace(/\?raw$/,'')
      this.addWatchFile(file)
      const raw=readFileSync(file,'utf8')
      if(path.endsWith('?raw'))return decoder+'export default unpack('+encode(raw)+')'
      const data=JSON.parse(raw)
      if(file.endsWith('/walk.json')){
        // Preserve named import tree shaking. The discarded gardenSurface and
        // riverSurface alone account for 1.5 MB of unused triangle tables.
        const keys=Object.keys(data)
        const declarations=keys.map(k=>'export const '+k+'='+expression(data[k]))
        return decoder+declarations.join(';\n')+';export default {'+keys.join(',')+'}'
      }
      const names=file.endsWith('/map.json')?'export const {buildings,terrain}=data;':''
      return decoder+'const data='+expression(data)+';export default data;'+names
    }
  }
}
