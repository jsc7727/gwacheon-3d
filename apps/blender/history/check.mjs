import {spawnSync} from 'node:child_process'
import {randomBytes,createHash} from 'node:crypto'
import {zstdCompressSync,zstdDecompressSync} from 'node:zlib'
import * as fs from 'node:fs'
import {join} from 'node:path'
import {fileURLToPath} from 'node:url'
import assert from 'node:assert/strict'
const home=fileURLToPath(new URL('.',import.meta.url))
const cwd=fs.mkdtempSync(join(home,'sample-fixture-'))
const path=(file)=>join(cwd,file)
function invoke(script,ok,...args){
 const proc=spawnSync(process.execPath,[join(home,script+'.mjs'),...args],{cwd,encoding:'utf8',timeout:40000})
 assert.equal(proc.error,undefined)
 assert.equal(proc.status===0,ok,proc.stderr)
 return ok?JSON.parse(proc.stdout.trim().split('\n').at(-1)):proc.stderr
}
const archive=path('out')
const list=['demo-1.blend','자료/한국어 이름.glb','demo-2.blend','empty.blend']
const manifest=join(archive,'history-manifest.json.zst'),proof=join(archive,'history-manifest.sha256')
try{
 const random=randomBytes(2300000)
 fs.mkdirSync(path('자료'))
 fs.writeFileSync(path(list[0]),random)
 fs.writeFileSync(path(list[1]),Buffer.concat([Buffer.alloc(560000),random,Buffer.alloc(380000)]))
 fs.writeFileSync(path(list[2]),random)
 fs.writeFileSync(path(list[3]),Buffer.alloc(0))
 fs.writeFileSync(path('list.json'),JSON.stringify(list))
 const r=invoke('pack',true,path('list.json'),archive,'--size-mib','1')
 assert.equal(r.files,4);assert.equal(r.packs,3);assert(r.packed<r.raw/2)
 const m=JSON.parse(zstdDecompressSync(fs.readFileSync(manifest)))
 for(const {name,bytes} of m.packs){assert(bytes<=1048576);assert.equal(fs.statSync(join(archive,name)).size,bytes)}
 assert.deepEqual(m.files[0].chunks,m.files[2].chunks)
 const fast=invoke('restore',true,archive,'--verify-only')
 assert.equal(fast.files,4)
 const target=path('restored')
 assert.equal(invoke('restore',true,archive,target).restored,4)
 for(const file of list)assert.deepEqual(fs.readFileSync(join(target,file)),fs.readFileSync(path(file)))
 assert.equal(invoke('restore',true,archive,target).existing,4)
 fs.writeFileSync(join(target,list[0]),'preserve')
 assert.match(invoke('restore',false,archive,target),/Refusing to overwrite/)
 assert.equal(fs.readFileSync(join(target,list[0]),'utf8'),'preserve')
 const outlink=path('elsewhere'),linked=path('linked')
 fs.mkdirSync(outlink);fs.mkdirSync(linked)
 fs.symlinkSync(outlink,join(linked,'자료'),'dir')
 assert.match(invoke('restore',false,archive,linked),/Unsafe parent/)
 assert.equal(fs.readdirSync(outlink).length,0)
 function patch(spec){
   const encoded=zstdCompressSync(Buffer.from(JSON.stringify(spec)))
   fs.writeFileSync(manifest,encoded)
   fs.writeFileSync(proof,createHash('sha256').update(encoded).digest('hex')+'  history-manifest.json.zst\n')
 }
 const modified=structuredClone(m)
 for(const unsafe of ['../target','..\\target','/absolute','X:/target','a/../../target','aux.txt']){
   modified.files[0].path=unsafe
   patch(modified)
   assert.match(invoke('restore',false,archive,'--verify-only'),/Unsafe relative path/)
 }
 const falseChunk=structuredClone(m);falseChunk.chunks[0][0]='a'.repeat(43)
 patch(falseChunk)
 assert.match(invoke('restore',false,archive,'--verify-only'),/Chunk SHA-256 mismatch/)
 const falseFile=structuredClone(m);falseFile.files[0].sha256='0'.repeat(64)
 patch(falseFile)
 assert.match(invoke('restore',false,archive,'--verify-only'),/File SHA-256 mismatch/)
 patch(m)
 const book=join(archive,m.packs[0].name),part=fs.readFileSync(book)
 part[0]^=1;fs.writeFileSync(book,part)
 assert.match(invoke('restore',false,archive,'--verify-only'),/Pack SHA-256 mismatch/)
 fs.writeFileSync(proof,'corrupt')
 assert.match(invoke('restore',false,archive,'--verify-only'),/Manifest SHA-256 mismatch/)
 console.log('Verified rolling re-alignment, duplicates, Unicode, empty files, 1 MiB pack bounds, no overwrite, symlink and traversal denial, corruption at all four levels')
}finally{
 fs.rmSync(cwd,{recursive:true,force:true})
}
