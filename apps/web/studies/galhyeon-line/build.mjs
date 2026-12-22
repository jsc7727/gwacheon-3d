// node apps/web/studies/galhyeon-line/build.mjs <folder> [new-file.html] [--approaches <numeric-folder>]
// Only the static solid-colour GLB produced for this bridge is supported.
import {createHash} from 'node:crypto'
import {readFileSync,writeFileSync} from 'node:fs'
import {extname,join,resolve} from 'node:path'
import {fileURLToPath} from 'node:url'
import {parseArgs} from 'node:util'
import {gzipSync} from 'node:zlib'
import assert from 'node:assert/strict'
import {Matrix4,Vector3,Quaternion} from 'three'
import {build} from 'vite'
import {encode,decode} from './codec.js'
import {appendApproaches} from './approaches.mjs'

const {positionals,values}=parseArgs({options:{approaches:{type:'string'},city:{type:'boolean'}},allowPositionals:true})
if(values.city&&!values.approaches)throw Error('City link needs an approach study')
const [folder,output]=positionals
if(!folder||positionals.length>2||values.approaches==='')throw Error('Expected bridge folder, optional new HTML and --approaches <numeric-folder>')
const root=fileURLToPath(new URL('.',import.meta.url))
const hash=b=>createHash('sha256').update(b).digest('hex')
const meta=JSON.parse(readFileSync(join(folder,'metadata.json'),'utf8'))
assert(meta.estimate===true && meta.approved===false,'Expected unapproved estimate')
const hasA1=meta.fit.piers[0]?.label==='A1'
const hasA2=meta.fit.piers.at(-1)?.label==='A2'
assert(!hasA1||hasA2,'The full bridge study must end at A2')
assert(!values.approaches||hasA1&&hasA2,'Approach data requires the complete A1-A2 model')
const labels=Array.from({length:11},(_,i)=>'P'+(i+2))
if(hasA1)labels.unshift('A1','P1')
if(hasA2)labels.push('A2')
assert.deepEqual(meta.fit.piers.map(p=>p.label),labels,'Unexpected bridge support sequence')
const isAbutment=label=>label==='A1'||label==='A2'
const spanId=labels[0]+'-'+labels.at(-1)
const file='Galhyeon-'+spanId+'.glb'
const dest=resolve(output||join(folder,'Galhyeon-'+spanId+(values.approaches?'-approach':'')+'.html'))
assert.equal(extname(dest).toLowerCase(),'.html')
const data=readFileSync(join(folder,file))
assert.equal(meta.outputs[file],hash(data),'Input model hash differs from metadata')
assert(data.toString('ascii',0,4)==='glTF' && data.readUInt32LE(4)===2 && data.readUInt32LE(8)===data.length)
const end=20+data.readUInt32LE(12)
const doc=JSON.parse(data.toString('utf8',20,end))
assert.equal(data.toString('ascii',end+4,end+7),'BIN')
assert(!doc.images?.length && !doc.animations?.length && doc.buffers.length===1 && !doc.buffers[0].uri)
const piers=meta.fit.piers.map(({label,centre,across,along,crownZ,groundZs})=>{
  assert([centre,across,along].every(v=>Array.isArray(v) && v.length===2 && v.every(Number.isFinite)))
  assert(Number.isFinite(crownZ) && Math.abs(Math.hypot(...along)-1)<.01 && Math.hypot(...across)>0)
  if(isAbutment(label))assert(groundZs==null,label+' has no verified ground elevations')
  else assert(groundZs.length===2 && groundZs.every(Number.isFinite) && crownZ>Math.max(...groundZs))
  return {label,centre,across,along,crownZ,groundZs}
})
const sections=labels.slice(1).map((b,i)=>labels[i]+'-'+b)
const range=spanId.replace('-','–')
const spanM=meta.fit.spanM
if(hasA2)assert(Number.isFinite(spanM) && spanM>0,'Missing overall span estimate')
const overview=range+'　'+sections.length+'경간 · '+(hasA2?'약 '+Math.round(spanM)+'m':'교각 '+labels.length+'곳')
const status=hasA1?'<b>교량 전체 추정 · 미승인</b><br>양단 도로·사면 미연결':'<b>미승인 · 위치와 높이 추정</b><br>양 끝 미연결 · 도시 미반영'
const limits=hasA1?'상판 표고·폭 미확인<br>교대 상부만 표시 · 도시 미반영':
  hasA2?'A2 교대 상부만 표시<br>아래 흙 사면·고도 차이 미확인':''
const grouped=new Map([...labels,...sections].map(id=>[id,new Map()]))
const materials=doc.materials.map(m=>{
  const p=m.pbrMetallicRoughness
  assert(p && !p.baseColorTexture && !m.normalTexture && !p.metallicRoughnessTexture)
  return {rgba:p.baseColorFactor??[1,1,1,1],metal:p.metallicFactor??1,rough:p.roughnessFactor??1}
})
function read(index,position){
  const a=doc.accessors[index],v=doc.bufferViews[a.bufferView]
  const Type=position?Float32Array:({5121:Uint8Array,5123:Uint16Array,5125:Uint32Array})[a.componentType]
  assert(Type && !a.sparse && !v.byteStride && !v.buffer)
  assert(position?(a.type==='VEC3' && a.componentType===5126):a.type==='SCALAR')
  return new Type(data.buffer,data.byteOffset+end+8+(v.byteOffset||0)+(a.byteOffset||0),a.count*(position?3:1))
}
let triangles=0
for(const i of doc.scenes[doc.scene??0].nodes){
  const n=doc.nodes[i],{segment,category,part=''}=n.extras
  assert(!n.children?.length && n.skin==null && n.extras.spanId===spanId)
  if(sections.includes(segment)){
    assert(category==='Deck'||category==='Girders','Unexpected span component '+segment)
  }else{
    assert(labels.includes(segment),'Unknown bridge support '+segment)
    assert.equal(category,isAbutment(segment)?'Abutment':'Pier','Unexpected support type at '+segment)
  }
  if(part==='A1_Plaque'||part==='A2_Plaque'){
    assert.equal(category,'Deck')
    assert.equal(segment,part==='A1_Plaque'?'A1-P1':'P12-A2')
  }
  const matrix=n.matrix?new Matrix4().fromArray(n.matrix):new Matrix4().compose(
    new Vector3(...(n.translation||[0,0,0])),new Quaternion(...(n.rotation||[0,0,0,1])),
    new Vector3(...(n.scale||[1,1,1])))
  assert(matrix.determinant()>0)
  const group=grouped.get(segment)
  // Keep the continuous silhouettes and all load-bearing members at long range.
  // Only defer small attached hardware and surface accents until close up.
  const fine=/_(Bolts|Fixings|WebPlates|Splice|Slots|Gusset|Conduits|CableLadder|Stiffeners|Lines|Rib|Tray)$/.test(part)
     || /_Bearing/.test(part) || (part.endsWith('_Expansion') && n.extras.finish==='Steel')
  for(const prim of doc.meshes[n.mesh].primitives){
    assert((prim.mode??4)===4 && !prim.targets && materials[prim.material])
    const p=read(prim.attributes.POSITION,true),ix=read(prim.indices,false)
    assert(ix.length%3===0)
    const key=[category,prim.material,Number(fine)].join('.')
    if(!group.has(key))group.set(key,{category,mat:prim.material,fine,items:[],size:0,count:0})
    const batch=group.get(key)
    batch.items.push({p,ix,matrix})
    batch.size+=p.length/3
    batch.count+=ix.length
    triangles+=ix.length/3
  }
}
if(meta.triangles!=null)assert.equal(triangles,meta.triangles)
const approaches=values.approaches?
  appendApproaches(values.approaches,folder,meta,piers,grouped,materials):undefined
const bridgeTriangles=triangles
if(approaches)triangles+=approaches.triangles

// The source solids use flat normals. Weld identical position splits within
// each primitive and reconstruct face normals in the derivative shader.
// Position precision remains float32 in the original Y-up district frame.
function pack(batch){
  const xyz=new Float32Array(batch.size*3)
  let count=0,cursor=0
  const index=new Uint32Array(batch.count)
  const point=new Vector3()
  for(const {p,ix,matrix} of batch.items){
    const remap=new Uint32Array(p.length/3)
    const unique=new Map()
    const bits=new Uint32Array(p.buffer,p.byteOffset,p.length)
    for(let j=0;j<p.length;j+=3){
      const key=bits[j]+','+bits[j+1]+','+bits[j+2]
      let at=unique.get(key)
      if(at===undefined){
        at=count++
        unique.set(key,at)
        point.fromArray(p,j).applyMatrix4(matrix).toArray(xyz,at*3)
      }
      remap[j/3]=at
    }
    for(const id of ix){
      assert(id<remap.length)
      index[cursor++]=remap[id]
    }
  }
  const ids=count<65536?new Uint16Array(index):index
  const coords=new Uint32Array(xyz.buffer,0,count*3)
  const raw=Buffer.concat([encode(coords,3),encode(ids,1)])
  const restored=decode(raw,0,count,4,3)
  assert(Buffer.from(restored.buffer).equals(Buffer.from(coords.buffer,0,coords.byteLength)))
  assert(Buffer.from(decode(raw,count*12,ids.length,ids.BYTES_PER_ELEMENT,1).buffer).equals(Buffer.from(ids.buffer)))
  return {raw,info:[batch.category,batch.mat,batch.fine,count,ids.length,ids.BYTES_PER_ELEMENT]}
}

const chunks=[],payload=[]
let coarse=0,vertices=0,rawBytes=0
for(const [id,group]of grouped){
  assert(group.size,'Missing '+id)
  if(sections.includes(id))assert.equal(new Set([...group.values()].map(b=>b.category)).size,2,'Incomplete span '+id)
  const parts=[],buffers=[]
  for(const batch of group.values()){
    const {raw,info}=pack(batch)
    // Each new array starts on a float boundary.
    buffers.push(raw,Buffer.alloc((4-raw.length%4)%4))
    parts.push(info)
    vertices+=info[3]
    if(!batch.fine)coarse+=info[4]/3
  }
  const raw=Buffer.concat(buffers)
  rawBytes+=raw.length
  const packed=gzipSync(raw,{level:6})
  chunks.push({id,parts,bytes:raw.length,sha:hash(raw)})
  payload.push('<script id="data-'+id+'" type="application/octet-stream">'+packed.toString('base64')+'</script>')
}
const input={piers,materials,chunks,triangles,coarse,sha:meta.outputs[file],approaches}
const bundle=await build({root,configFile:false,publicDir:false,logLevel:'error',
  build:{write:false,copyPublicDir:false,target:'es2020',minify:'esbuild',
    lib:{entry:join(root,'viewer.js'),formats:['iife'],name:'GalhyeonLine'}}})
const files=(Array.isArray(bundle)?bundle[0]:bundle).output
assert(files.length===1 && files[0].type==='chunk')
const licenses=['three','fflate'].map(n=>readFileSync(join(root,'../../node_modules',n,'LICENSE'),'utf8')).join('\n')
const html=readFileSync(join(root,'template.html'),'utf8')
  .replace('@@RANGE@@',range+(approaches?' · 접속부 각 25m':''))
  .replace('@@OVERVIEW@@',overview)
  .replace('@@FACTS@@',approaches?'<b>접속부 각 25m · 추정</b><br>미승인 · 도시 미반영<div class="limits">A2 우측 사면·내부 보류<br>25m 이후 및 통행 미확인</div>':status+(limits?'<div class="limits">'+limits+'</div>':''))
  .replace('미승인 · 도시 미반영', values.city ?
    '<a href="/?bridge=galhyeon" style="pointer-events:auto;color:#115d54;font-weight:600">도시 지도에서 보기</a>' : '미승인 · 도시 미반영')
  .replace('@@APPROACHES@@',approaches?`<div class="row" id="approaches" role="group" aria-label="접속부 비교">
<button id="bridgeOnly" aria-pressed="false">교량만</button>
<button data-end="A1" aria-pressed="false">A1 접속부</button>
<button data-end="A2" aria-pressed="false">A2 접속부</button>
<button id="banks" aria-pressed="true" title="접속부의 추가 사면 표시 전환">사면</button>
<button id="opposite" aria-pressed="false" title="접속부를 맞은편에서 보기">반대편</button>
</div>`:'')
  .replace('@@LABELS@@',hasA2?'지점명':'교각명')
  .replace('@@LICENSES@@',()=>licenses.replaceAll('<','&lt;'))
  .replace('@@CONFIG@@',()=>JSON.stringify(input).replaceAll('<','\\u003c'))
  .replace('@@CODE@@',()=>files[0].code.replace(/<\/script/gi,'<\\/script'))
  .replace('@@DATA@@',()=>payload.join('\n'))
writeFileSync(dest,html,{flag:'wx'})
console.log(JSON.stringify({dest,source:input.sha,sourceBytes:data.length,sourceNodes:doc.nodes.length,
  ...(approaches?{bridgeTriangles,approachSource:approaches.sha,approachParts:approaches.parts,
    approachTriangles:approaches.triangles,maxApproachErrorM:approaches.maxErrorM}:{}),
  batches:chunks.reduce((n,c)=>n+c.parts.length,0),triangles,coarse,vertices,rawBytes,htmlBytes:Buffer.byteLength(html)}))
