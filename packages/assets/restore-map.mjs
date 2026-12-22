// Restore the map's pinned input files. Downloads use public HTTPS only.
// Existing, edited files and symlinks must never be replaced.
import {createHash,randomUUID} from 'node:crypto'
import {createReadStream,createWriteStream} from 'node:fs'
import {link,lstat,mkdir,readFile,unlink,writeFile,copyFile,constants,realpath} from 'node:fs/promises'
import {dirname,join,resolve} from 'node:path'
import {pipeline} from 'node:stream/promises'
import {fileURLToPath} from 'node:url'
import {parseArgs} from 'node:util'
import {unzipSync} from 'fflate'

const root=await realpath(fileURLToPath(new URL('../../',import.meta.url)))
const manifest=JSON.parse(await readFile(new URL('release-v51.json',import.meta.url),'utf8'))
const {values:opts}=parseArgs({options:{
  all:{type:'boolean'},blender:{type:'boolean'},studies:{type:'boolean'},
  video:{type:'boolean'},check:{type:'boolean'},from:{type:'string'},help:{type:'boolean'}
}})
if(opts.help){
  console.log('pnpm map:restore [--all | --blender | --video | --studies] [--from DIR] [--check]')
  console.log('기본값은 웹 빌드에 필요한 자료입니다. --check는 다운로드 없이 현재 파일을 검사합니다.')
  process.exit(0)
}
const groups=new Set(['web',...['blender','studies','video'].filter(k=>opts[k]||opts.all)])
const release='https://github.com/'+manifest.repository+'/releases/download/'+manifest.tag+'/'
const stat=async p=>lstat(p).catch(e=>{if(e.code!=='ENOENT')throw e})
const fail=p=>{throw Error('기존 파일 또는 경로가 원본과 다릅니다. 덮어쓰지 않았습니다. '+p)}
async function target(name){
  const parts=name.normalize('NFC').split('/')
  if(parts.some(n=>!n||n==='.'||n==='..'||/[\\:\x00-\x1f]/.test(n)))throw Error('Invalid path '+name)
  let p=root
  for(const name of parts.slice(0,-1)){
    p=join(p,name)
    const st=await stat(p)
    if(!st){if(!opts.check)await mkdir(p)}
    else if(!st.isDirectory()||st.isSymbolicLink())fail(p)
  }
  return join(p,parts.at(-1))
}
async function valid(p,item){
  const s=await stat(p)
  if(!s)return false
  if(!s.isFile()||s.size!==item.size)fail(p)
  const hash=createHash('sha256')
  for await(const block of createReadStream(p))hash.update(block)
  if(hash.digest('hex')!==item.sha256)fail(p)
  return true
}
async function put(p,item,produce){
  if(await valid(p,item))return
  if(opts.check)throw Error('파일 없음 '+p)
  const tmp=p+'.'+randomUUID()+'.part'
  try{
    await produce(tmp)
    if(!await valid(tmp,item))throw Error('Missing data '+item.name)
    await link(tmp,p)
  }finally{await unlink(tmp).catch(err=>{if(err.code!=='ENOENT')throw err})}
}
async function retrieve(item,tmp){
  if(opts.from){
    const src=resolve(opts.from,item.name)
    await copyFile(src,tmp,constants.COPYFILE_EXCL|constants.COPYFILE_FICLONE)
    return
  }
  for(let attempt=1;attempt<=3;attempt++){
    try{
      const response=await fetch(release+encodeURIComponent(item.name),{signal:AbortSignal.timeout(1200000)})
      if(!response.ok||!response.body)throw Error(item.name+' HTTP '+response.status)
      await pipeline(response.body,createWriteStream(tmp,{flags:'wx'}))
      return
    }catch(err){
      if(attempt===3)throw err
      await unlink(tmp).catch(e=>{if(e.code!=='ENOENT')throw e})
      await new Promise(done=>setTimeout(done,attempt*1500))
    }
  }
}
let checked=0
async function extract(entries,getArchive){
  const pending=[]
  for(const entry of entries){
    const p=await target(entry.path)
    if(!await valid(p,entry))pending.push([p,entry])
    else checked++
  }
  if(!pending.length)return
  if(opts.check)throw Error('파일 없음 '+pending[0][0])
  const archive=await getArchive()
  const names=new Set(pending.map(([,x])=>(x.member??x.path).normalize('NFC')))
  const items=unzipSync(await readFile(archive),{filter:x=>names.has(x.name.normalize('NFC'))})
  const data=new Map(Object.entries(items).map(([k,v])=>[k.normalize('NFC'),v]))
  for(const [p,entry] of pending){
    const bytes=data.get((entry.member??entry.path).normalize('NFC'))
    if(!bytes)throw Error('Missing ZIP member '+entry.path)
    await put(p,entry,tmp=>writeFile(tmp,bytes,{flag:'wx'}))
    checked++
  }
}
for(const item of manifest.assets){
  if(!groups.has(item.group))continue
  console.log(item.name)
  const p=await target(item.path??('.release-cache/'+item.name))
  const archive=async()=>{await put(p,item,tmp=>retrieve(item,tmp));return p}
  if(item.files)await extract(item.files,archive)
  else{
    await archive()
    checked++
    if(item.editable&&groups.has('blender'))await extract(item.editable,archive)
  }
}
console.log('SHA-256 확인 완료',checked,'파일')
