import * as fs from 'node:fs'
import path from 'node:path'
import {createHash,randomUUID} from 'node:crypto'
import {zstdDecompressSync as unzip} from 'node:zlib'
import assert from 'node:assert/strict'
const [source,target,...extra]=process.argv.slice(2)
assert(source&&target&&!extra.length,'node restore.mjs PACKS_DIR DEST_DIR|--verify-only')
const verify=target==='--verify-only',dir=fs.realpathSync(source)
const manifestName='history-manifest.json.zst',maxPack=220*1048576
const sha=()=>createHash('sha256')
const digest=b=>sha().update(b).digest('hex')
const getStat=f=>fs.lstatSync(f,{throwIfNoEntry:false})
function regular(file){
  const st=getStat(file)
  assert(st?.isFile()&&!st.isSymbolicLink(),'Missing or unsafe file '+file)
  return st
}
function checksum(file){
  const fd=fs.openSync(file,'r'),b=Buffer.allocUnsafe(1048576),h=sha()
  try{
    let n
    while((n=fs.readSync(fd,b,0,b.length))!==0)h.update(b.subarray(0,n))
    return h.digest('hex')
  }finally{fs.closeSync(fd)}
}
const encoded=fs.readFileSync(path.join(dir,manifestName))
const proof=fs.readFileSync(path.join(dir,'history-manifest.sha256'),'utf8').trim()
assert.equal(proof,digest(encoded)+'  '+manifestName,'Manifest SHA-256 mismatch')
const manifest=JSON.parse(unzip(encoded,{maxOutputLength:480*1048576}))
assert.equal(manifest.format,'gc-history-1')
const {files,packs,chunks}=manifest
assert(Array.isArray(files)&&Array.isArray(chunks)&&Array.isArray(packs))
const offsets=new Uint32Array(chunks.length),partIndex=new Uint32Array(chunks.length)
let index=0
const start=Date.now()
for(const [p,pack] of packs.entries()){
  assert.equal(pack.name,'history-'+String(p+1).padStart(4,'0')+'.pack')
  assert.equal(pack.first,index)
  const file=path.join(dir,pack.name)
  assert.equal(regular(file).size,pack.bytes)
  assert(pack.bytes>0&&pack.bytes<=maxPack)
  let offset=0
  while(index<chunks.length&&offset<pack.bytes){
    const [key,raw,n]=chunks[index]
    assert(/^[A-Za-z0-9_-]{43}$/.test(key)&&Number.isSafeInteger(raw)&&raw>0&&raw<=131072&&Number.isSafeInteger(n)&&n>0&&n<=raw)
    offsets[index]=offset
    partIndex[index]=p
    offset+=n;index++
  }
  assert.equal(offset,pack.bytes)
  assert.equal(checksum(file),pack.sha256,'Pack SHA-256 mismatch '+pack.name)
}
assert.equal(index,chunks.length)
const root=verify?null:path.resolve(target)
const seen=new Set()
for(const f of files){
  const name=f.path
  assert(typeof name==='string'&&name.length>0&&!/[\\:\x00-\x1f]/.test(name)&&!name.split('/').some(c=>!c||c==='.'||c==='..'||/[. ]$/.test(c)||/^(?:con|prn|aux|nul|com[0-9]|lpt[0-9])(?:\.|$)/i.test(c)),'Unsafe relative path '+name)
  const key=name.normalize('NFC')
  assert(!seen.has(key),'Duplicate path '+name);seen.add(key)
  assert(Number.isSafeInteger(f.size)&&f.size>=0&&Array.isArray(f.chunks)&&/^[0-9a-f]{64}$/.test(f.sha256))
  let size=0
  for(const j of f.chunks){assert(Number.isSafeInteger(j)&&j>=0&&j<chunks.length);size+=chunks[j][1]}
  assert.equal(size,f.size,name)
}
function parentOf(name){
  const parts=name.split('/')
  const base=parts.pop()
  let loc=root
  for(const segment of parts){
    loc=path.join(loc,segment)
    if(!getStat(loc))fs.mkdirSync(loc)
    const st=getStat(loc);assert(st.isDirectory()&&!st.isSymbolicLink(),'Unsafe parent '+loc)
  }
  assert.equal(fs.realpathSync(loc).normalize('NFC'),path.join(actualRoot,...parts).normalize('NFC'))
  return path.join(loc,base)
}
let actualRoot
if(!verify){
  fs.mkdirSync(root,{recursive:true})
  const st=getStat(root);assert(st.isDirectory()&&!st.isSymbolicLink(),'Unsafe root')
  actualRoot=fs.realpathSync(root)
}
const open=new Map()
function readChunk(j){
  const p=partIndex[j]
  let fd=open.get(p)
  if(fd===undefined){
    if(open.size>=32){const k=open.keys().next().value;fs.closeSync(open.get(k));open.delete(k)}
    fd=fs.openSync(path.join(dir,packs[p].name),'r')
  }else open.delete(p)
  open.set(p,fd)
  const [key,raw,n]=chunks[j]
  const b=Buffer.allocUnsafe(n)
  let pos=0
  while(pos<n){const m=fs.readSync(fd,b,pos,n-pos,offsets[j]+pos);assert(m>0);pos+=m}
  const bytes=n===raw?b:unzip(b,{maxOutputLength:raw})
  assert.equal(bytes.length,raw)
  assert.equal(sha().update(bytes).digest('base64url'),key,'Chunk SHA-256 mismatch '+j)
  return bytes
}
let restored=0,existing=0,bytes=0
try{
  for(const file of files){
    const dest=verify?null:parentOf(file.path)
    if(dest&&getStat(dest)){
      assert(regular(dest).size===file.size&&checksum(dest)===file.sha256,'Refusing to overwrite '+file.path)
      existing++;continue
    }
    const h=sha()
    const tmp=dest?path.join(path.dirname(dest),'.restore-'+randomUUID()):null
    let handle=dest?fs.openSync(tmp,'wx'):null
    try{
      for(const j of file.chunks){
        const b=readChunk(j);h.update(b)
        if(dest)for(let pos=0;pos<b.length;){
          const n=fs.writeSync(handle,b,pos,b.length-pos);assert(n>0);pos+=n
        }
      }
      assert.equal(h.digest('hex'),file.sha256,'File SHA-256 mismatch '+file.path)
      if(dest){
        fs.closeSync(handle);handle=null
        fs.linkSync(tmp,dest)
      }
      bytes+=file.size
      restored++
    }finally{
      if(handle!==null)fs.closeSync(handle)
      if(tmp)fs.unlinkSync(tmp)
    }
  }
}finally{for(const fd of open.values())fs.closeSync(fd)}
console.log(JSON.stringify({verified:true,verifyOnly:verify,files:files.length,restored,existing,bytes,elapsed:(Date.now()-start)/1000}))
