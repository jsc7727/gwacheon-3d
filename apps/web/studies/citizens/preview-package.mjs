// Standalone local review. Never add this entry to the public map build.
import {build} from 'vite'
import {readFile,writeFile} from 'node:fs/promises'
import {fileURLToPath} from 'node:url'
import assert from 'node:assert/strict'

const here=new URL('./',import.meta.url)
const path=file=>fileURLToPath(new URL(file,here))
const html=await readFile(path('index.html'),'utf8')
const license=await readFile(path('../../node_modules/three/LICENSE'),'utf8')
const {output}=await build({
  root:path('./'),configFile:false,publicDir:false,
  build:{write:false,target:'esnext',assetsInlineLimit:1_000_000,reportCompressedSize:false,
    rollupOptions:{input:path('show.js'),output:{format:'es',inlineDynamicImports:true}}},
})
assert.equal(output.length,1)
const code=output[0].code
assert.ok(code.includes('base64,')&&!code.includes('/assets/Walker'))
const page=html.replace('<script type="module" src="./show.js"></script>',
  ()=>'<!--\n'+license+'-->\n<script type="module">\n'+code.replaceAll('</script','<\\/script')+'\n</script>')
await writeFile(path('citizens.html'),page)
console.log('Created local preview',Buffer.byteLength(page))
