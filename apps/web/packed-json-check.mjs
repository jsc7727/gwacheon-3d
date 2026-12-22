// Build the real data imports in memory. Parse and compare the final
// minified module, including every number, text label and SVG character.
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {fileURLToPath} from 'node:url'
import {build} from 'vite'
import {packedJsonPlugin} from './packed-json-plugin.mjs'

const files=['../../packages/assets/map.json','../../packages/gis/street-review.json',
  '../../packages/gis/road-audit.json','../../packages/gis/fixture-review.json',
  '../../packages/gis/signal-review.json','../../packages/gis/survey.json',
  '../../packages/gis/galhyeon-clearance.json','../../packages/gis/itinerary.json',
  './overview-car-paths.json','./overview-person-paths.json','./galhyeon-car-paths.json',
  './turns/paths.json','./traffic-signals.json','./road-review-map.svg?raw']
const names=['bounds','origin','step','zMM','walls','streets','channels','paving','poles','starts','datumM','gardenTrees']
const input=fileURLToPath(new URL('./packed-json-probe.js',import.meta.url))
const root=fileURLToPath(new URL('./',import.meta.url))
const imports=files.map((f,i)=>'import f'+i+' from '+JSON.stringify(f)).join('\n')+
  "\nimport {buildings,terrain} from '@gc/assets/map.json'\n"+
  "import {"+names.join(',')+"} from '@gc/assets/walk.json'\n"+
  "export default {defaults:["+files.map((_,i)=>'f'+i).join(',')+"],buildings,terrain,walk:{"+names.join(',')+"}}"
const {output}=await build({
  root,logLevel:'error',configFile:false,envFile:false,publicDir:false,
  plugins:[packedJsonPlugin(),{name:'probe',resolveId(id){if(id===input)return id},load(id){if(id===input)return imports}}],
  build:{write:false,rollupOptions:{input,preserveEntrySignatures:'strict'}}
})
const entry=output.find(c=>c.isEntry)
const modules=Object.keys(entry.modules).filter(id=>id.startsWith('\0gc-packed:'))
assert.equal(modules.length,files.length+1)
assert.deepEqual(entry.imports,[])
const {default:data}=await import('data:text/javascript;base64,'+Buffer.from(entry.code).toString('base64'))
let uncompressed=0
for(const [i,name] of files.entries()){
  const raw=readFileSync(new URL(name,import.meta.url),'utf8')
  const original=name.endsWith('?raw')?raw:JSON.parse(raw)
  uncompressed+=Buffer.byteLength(JSON.stringify(original))
  assert.deepStrictEqual(data.defaults[i],original,name+' differs after Vite packing')
}
assert.equal(data.buildings,data.defaults[0].buildings)
assert.equal(data.terrain,data.defaults[0].terrain)
const walk=JSON.parse(readFileSync(new URL('../../packages/assets/walk.json',import.meta.url),'utf8'))
const fields=Object.fromEntries(names.map(key=>[key,walk[key]]))
assert.deepStrictEqual(data.walk,fields)
uncompressed+=Buffer.byteLength(JSON.stringify(fields))
const bytes=Buffer.byteLength(entry.code)
assert(bytes<uncompressed*.48,'Unexpected unused walk fields or missed compression')
console.log('Lossless packed GIS, geometry, vehicle paths, walk fields, raw SVG and named exports checked',
  {modules:modules.length,uncompressed,bytes})
