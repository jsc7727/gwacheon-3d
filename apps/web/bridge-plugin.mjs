// Keep the reviewed compressed triangle streams, without shipping its HTML,
// camera code or a second copy of Three. Assets live in the build only.
import {createHash} from 'node:crypto'
import {createReadStream,readFileSync} from 'node:fs'
import {fileURLToPath} from 'node:url'
import {gzipSync,gunzipSync} from 'node:zlib'
import assert from 'node:assert/strict'
import {decode} from './studies/galhyeon-line/codec.js'

const id='virtual:gc-bridge'
const infra=fileURLToPath(new URL('../blender/review-queue/infrastructure/',import.meta.url))
const dir=infra+'galhyeon-approach/r1/'
const inputs={
  html:dir+'Galhyeon-approaches.html',geometry:dir+'geometry.json',
  glb:infra+'galhyeon-whole/r1/Galhyeon-A1-A2.glb',
  preview:dir+'preview-build.json',source:infra+'galhyeon-whole/r1/city/context.json',
}
const sha=data=>createHash('sha256').update(data).digest('hex')
const json=path=>JSON.parse(readFileSync(path,'utf8'))
async function fileHash(path){
  const hash=createHash('sha256')
  for await(const b of createReadStream(path))hash.update(b)
  return hash.digest('hex')
}
const pathFor=(hash,ext)=>'assets/bridge-'+hash.slice(0,16)+'.'+ext

export async function packBridge(){
  const html=readFileSync(inputs.html,'utf8')
  const meta=JSON.parse(html.match(/<script id="config" type="application\/json">([^<]+)<\/script>/)[1])
  const {materials,chunks,coarse,triangles,approaches}=meta
  const preview=json(inputs.preview),parent=json(inputs.source)
  const source={htmlSHA256:sha(html),bridgeSHA256:await fileHash(inputs.glb),geometrySHA256:await fileHash(inputs.geometry)}
  assert.equal(source.bridgeSHA256,meta.sha)
  assert.equal(source.geometrySHA256,approaches.sha)
  assert.equal(preview.source,meta.sha)
  assert.equal(preview.approachSource,approaches.sha)
  assert.equal(preview.htmlBytes,Buffer.byteLength(html))
  assert.equal(parent.packedSHA256,approaches.parentSHA256)
  assert(parent.span==='A1-A2'&&parent.estimate&&!parent.applied&&!parent.approved)
  assert(approaches.estimate&&!approaches.applied&&!approaches.approved&&!approaches.navigable)
  assert.equal(approaches.parts,112)
  assert.equal(approaches.triangles,preview.approachTriangles)
  assert.equal(triangles,preview.bridgeTriangles+approaches.triangles)
  const supports=['A1',...Array.from({length:12},(_,i)=>'P'+(i+1)),'A2']
  assert.deepEqual(chunks.map(c=>c.id),[...supports,
    ...supports.slice(1).map((n,i)=>supports[i]+'-'+n),'A1_approach','A1_bank','A2_approach','A2_bank'])
  const payload=new Map([...html.matchAll(/<script id="data-([A-Za-z0-9_-]+)" type="application\/octet-stream">([^<]+)<\/script>/g)]
    .map(([,name,b64])=>[name,b64]))
  assert.equal(payload.size,chunks.length)
  const assets=new Map(),files=[],zones=[],base=[]
  let total=0,low=0
  function pack(key,buffers){
    const raw=Buffer.concat(buffers)
    const bytes=gzipSync(raw,{level:6})
    const encodedSHA256=sha(bytes)
    const file=pathFor(encodedSHA256,'bin')
    files.push({id:key,file,sha256:sha(raw),encodedSHA256,length:raw.length,encodedLength:bytes.length,
      crc32:bytes.readUInt32LE(bytes.length-8)})
    assets.set(file,bytes)
  }
  for(const chunk of chunks){
    const raw=gunzipSync(Buffer.from(payload.get(chunk.id),'base64'))
    assert.equal(raw.length,chunk.bytes,chunk.id)
    assert.equal(sha(raw),chunk.sha,chunk.id)
    const details=[],min=[Infinity,Infinity,Infinity],max=[-Infinity,-Infinity,-Infinity]
    let offset=0
    for(const [,mat,fine,n,count,stride] of chunk.parts){
      assert(materials[mat]&&n>0&&count>0&&count%3===0&&(stride===2||stride===4))
      const coords=new Float32Array(decode(raw,offset,n,4,3).buffer)
      for(let i=0;i<coords.length;i++){
        const a=i%3
        min[a]=Math.min(min[a],coords[i])
        max[a]=Math.max(max[a],coords[i])
      }
      assert(decode(raw,offset+n*12,count,stride,1).every(i=>i<n),chunk.id+' bad vertex')
      const end=Math.ceil((offset+n*12+count*stride)/4)*4
      ;(fine?details:base).push(raw.subarray(offset,end))
      offset=end
      total+=count/3
      if(!fine)low+=count/3
    }
    assert.equal(offset,raw.length)
    assert([...min,...max].every(Number.isFinite))
    zones.push({id:chunk.id,min,max,fine:details.length>0})
    if(details.length)pack(chunk.id,details)
  }
  assert.equal(total,triangles)
  assert.equal(low,coarse)
  pack('base',base)
  const manifest={format:1,estimate:true,approved:false,applied:false,navigable:false,
    source,triangles,coarse,materials,chunks,zones,files}
  const bytes=Buffer.from(JSON.stringify(manifest))
  const sha256=sha(bytes),file=pathFor(sha256,'json')
  assets.set(file,bytes)
  assert([...assets.values()].reduce((n,b)=>n+b.length,0)<3900000,'Bridge payload exceeds study budget')
  return {assets,manifest,file,sha256}
}

export function bridgePlugin(){
  let config,pending
  const cached=()=>pending??=packBridge().catch(e=>{pending=undefined;throw e})
  return {
    name:'gc-bridge',
    configResolved(value){config=value},
    resolveId(name){if(name===id)return '\0'+id},
    async load(name){
      if(name!=='\0'+id)return
      for(const path of Object.values(inputs))this.addWatchFile(path)
      const {assets,file,sha256}=await cached()
      if(config.command==='build'){
        for(const [fileName,source] of assets)this.emitFile({type:'asset',fileName,source})
      }
      return 'export default '+JSON.stringify({url:config.base+file,sha256})
    },
    configureServer(server){
      server.middlewares.use(async (req,res,next)=>{
        const path=req.url.split('?')[0]
        if(!path.startsWith(config.base+'assets/bridge-'))return next()
        try{
          const file=path.slice(config.base.length)
          const bytes=(await cached()).assets.get(file)
          if(!bytes)return next()
          res.setHeader('Content-Type',file.endsWith('.json')?'application/json':'application/octet-stream')
          res.setHeader('Cache-Control','public, max-age=31536000, immutable')
          res.setHeader('Content-Length',bytes.length)
          res.end(req.method==='HEAD'?undefined:bytes)
        }catch(e){next(e)}
      })
    },
    handleHotUpdate({file,server}){
      if(!Object.values(inputs).includes(file))return
      pending=undefined
      const mod=server.moduleGraph.getModuleById('\0'+id)
      if(mod)server.moduleGraph.invalidateModule(mod)
      server.ws.send({type:'full-reload'})
      return []
    }
  }
}
