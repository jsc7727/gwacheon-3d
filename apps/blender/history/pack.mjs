import * as fs from 'node:fs'
import path from 'node:path'
import {createHash} from 'node:crypto'
import {zstdCompressSync as zip,constants as Z} from 'node:zlib'
import {execFileSync} from 'node:child_process'
import assert from 'node:assert/strict'
const [list,out,...args]=process.argv.slice(2)
assert(list&&out&&path.isAbsolute(list)&&path.isAbsolute(out),'node pack.mjs ABSOLUTE_LIST ABSOLUTE_OUT [--hook ABSOLUTE_PROGRAM] [--size-mib 216]')
let hook,max=216*1048576
for(let i=0;i<args.length;i+=2){
  if(args[i]==='--hook'){hook=args[i+1];assert(path.isAbsolute(hook));fs.accessSync(hook,fs.constants.X_OK)}
  else if(args[i]==='--size-mib'){const size=Number(args[i+1]);assert(Number.isInteger(size)&&size>=1&&size<=220);max=size*1048576}
  else throw Error('Unknown option '+args[i])
}
const root=fs.realpathSync(process.cwd())
const sha=()=>createHash('sha256'),hash=b=>sha().update(b).digest('hex')
const names=JSON.parse(fs.readFileSync(list,'utf8'))
assert(Array.isArray(names)&&names.length>0)
const keys=new Set()
const inputs=names.map(name=>{
  assert(typeof name==='string'&&name.length>0&&!/[\\:\x00-\x1f]/.test(name)&&!name.split('/').some(c=>!c||c==='.'||c==='..'||/[. ]$/.test(c)||/^(?:con|prn|aux|nul|com[0-9]|lpt[0-9])(?:\.|$)/i.test(c)),'Unsafe input path '+name)
  const key=name.normalize('NFC');assert(!keys.has(key),'Duplicate '+name);keys.add(key)
  const file=path.join(root,name)
  const resolved=fs.realpathSync(file)
  assert.equal(file.normalize('NFC'),resolved.normalize('NFC'),'Input symlink '+name)
  const s=fs.lstatSync(file);assert(s.isFile(),name)
  return {name,file,size:s.size,modified:s.mtimeMs}
})
fs.mkdirSync(out,{recursive:true})
assert(!fs.readdirSync(out).some(n=>n.startsWith('history-')),'Use a fresh output directory')
const manifest={format:'gc-history-1',packs:[],chunks:[],files:[]}
const index=new Map()
const spool=Buffer.allocUnsafe(4*1048576),gear=new Uint32Array(256)
let seed=0x34fa2c90
for(let i=0;i<256;i++){seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;gear[i]=seed}
let pack=null,fd,digest,tmp,raw=0,uniques=0,packed=0,refs=0
const start=Date.now()
function write(fd,b){
  for(let pos=0;pos<b.length;){
    const n=fs.writeSync(fd,b,pos,b.length-pos);assert(n>0);pos+=n
  }
}
function closePack(){
  if(!pack)return
  fs.fsyncSync(fd);fs.closeSync(fd)
  pack.sha256=digest.digest('hex')
  const file=path.join(out,pack.name)
  fs.linkSync(tmp,file);fs.unlinkSync(tmp)
  manifest.packs.push(pack)
  console.log(JSON.stringify({pack,files:manifest.files.length,raw,packed,elapsed:(Date.now()-start)/1000}))
  pack=null
  if(hook)execFileSync(hook,[file],{stdio:'inherit'})
}
function chunk(b){
  const key=sha().update(b).digest('base64url')
  refs++;raw+=b.length
  const old=index.get(key)
  if(old!==undefined){assert.equal(manifest.chunks[old][1],b.length);return old}
  const encoded=b.length>=256?zip(b,{params:{[Z.ZSTD_c_compressionLevel]:3}}):b
  const data=encoded.length+16<b.length?encoded:b
  if(pack&&pack.bytes+data.length>max)closePack()
  if(!pack){
    const name='history-'+String(manifest.packs.length+1).padStart(4,'0')+'.pack'
    pack={name,bytes:0,first:manifest.chunks.length}
    tmp=path.join(out,name+'.part');fd=fs.openSync(tmp,'wx');digest=sha()
  }
  write(fd,data);digest.update(data);pack.bytes+=data.length;packed+=data.length;uniques+=b.length
  const id=manifest.chunks.length
  manifest.chunks.push([key,b.length,data.length]);index.set(key,id)
  return id
}
function packFile({file,name,size,modified}){
  const input=fs.openSync(file,'r'),h=sha(),chunks=[]
  const min=16384,limit=131072
  let count=0,tail=0
  try{
    while(count<size){
      const n=fs.readSync(input,spool,tail,Math.min(size-count,spool.length-tail));assert(n>0,'Short read '+name)
      h.update(spool.subarray(tail,tail+n));count+=n
      const end=tail+n
      let pos=0
      while(end-pos>=limit||count===size&&pos<end){
        const cap=Math.min(pos+limit,end)
        let j=Math.min(cap,pos+min),fp=0
        while(j<cap){
          fp=((fp<<1)+gear[spool[j++]])|0
          if(!(fp&32767))break
        }
        chunks.push(chunk(spool.subarray(pos,j)))
        pos=j
      }
      tail=end-pos
      if(tail)spool.copy(spool,0,pos,end)
    }
    const after=fs.fstatSync(input)
    assert(tail===0&&after.size===size&&after.mtimeMs===modified,'Changed source '+name)
  }finally{fs.closeSync(input)}
  manifest.files.push({path:name,size,sha256:h.digest('hex'),chunks})
  if(manifest.files.length%1000===0)console.log(JSON.stringify({files:manifest.files.length,raw,packed,elapsed:(Date.now()-start)/1000}))
}
for(const input of inputs)packFile(input)
closePack()
const result=zip(Buffer.from(JSON.stringify(manifest)),{params:{[Z.ZSTD_c_compressionLevel]:3}})
const name='history-manifest.json.zst'
fs.writeFileSync(path.join(out,name),result,{flag:'wx'})
fs.writeFileSync(path.join(out,'history-manifest.sha256'),hash(result)+'  '+name+'\n',{flag:'wx'})
console.log(JSON.stringify({complete:true,files:inputs.length,raw,uniques,packed,packs:manifest.packs.length,refs,chunks:index.size,manifest:result.length,manifestSHA256:hash(result),elapsed:(Date.now()-start)/1000}))
