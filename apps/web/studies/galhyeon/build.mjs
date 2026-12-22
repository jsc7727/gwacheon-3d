// node apps/web/studies/galhyeon/build.mjs <review folder> [new output.html]
import {build} from 'vite'
import {readFileSync,writeFileSync} from 'node:fs'
import {resolve,join,extname} from 'node:path'
import {fileURLToPath} from 'node:url'
import {createHash} from 'node:crypto'
import {gzipSync} from 'node:zlib'
import assert from 'node:assert/strict'

const [folder,output]=process.argv.slice(2)
if(!folder)throw new Error('Expected a review folder and optionally a new .html path')
const dest=resolve(output||join(folder,'J104-view.html'))
assert.equal(extname(dest).toLowerCase(),'.html')
const root=fileURLToPath(new URL('.',import.meta.url))
const data=readFileSync(join(folder,'J104-span.glb'))
const meta=JSON.parse(readFileSync(join(folder,'metadata.json'),'utf8'))
const sha=createHash('sha256').update(data).digest('hex')
assert.equal(sha,meta.outputs['J104-span.glb'],'Wrong GLB for this metadata')
assert(meta.estimate && !meta.approved && meta.fit.applied===false)
const doc=JSON.parse(data.subarray(20,20+data.readUInt32LE(12)).toString())
assert(![...doc.buffers,...(doc.images||[])].some(item=>item.uri),'Expected a self-contained GLB')
const {spanM,widthM,localCentre,axisX,lowerHeightFit}=meta.fit
const crown=lowerHeightFit.modelCrownZ
assert([spanM,widthM,...localCentre,...axisX,crown].every(Number.isFinite))
const input={spanM,widthM,localCentre,axisX,crown,sha,length:data.length}
const built=await build({
  root,configFile:false,publicDir:false,logLevel:'error',
  build:{write:false,copyPublicDir:false,target:'es2020',minify:'esbuild',
    lib:{entry:join(root,'viewer.js'),formats:['iife'],name:'GalhyeonView'}},
})
const files=(Array.isArray(built)?built[0]:built).output
assert.equal(files.length,1)
assert.equal(files[0].type,'chunk')
const licenses=['three','fflate'].map(name=>readFileSync(join(root,'../../node_modules',name,'LICENSE'),'utf8')).join('\n\n')
const html=readFileSync(join(root,'template.html'),'utf8')
  .replace('@@LICENSES@@',()=>licenses.replaceAll('<','&lt;'))
  .replace('@@CONFIG@@',()=>JSON.stringify(input))
  .replace('@@CODE@@',()=>files[0].code.replace(/<\/script/gi,'<\\/script'))
  .replace('@@GLB@@',()=>gzipSync(data,{level:6}).toString('base64'))
writeFileSync(dest,html,{flag:'wx'})
console.log(dest,Buffer.byteLength(html),'bytes',sha)
