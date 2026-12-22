// Check the packed map directly. No original geometry or shader hook changes.
import assert from 'node:assert/strict'
import {openSync,closeSync,readSync,readFileSync} from 'node:fs'
import * as T from 'three'
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js'
import {isWindow,nightWindows} from './night-windows.js'
import {lighting} from './climate.js'

const asset=name=>new URL('../../packages/assets/'+name,import.meta.url)
const {buildings}=JSON.parse(readFileSync(asset('map.json')))
const manifest=JSON.parse(readFileSync(asset('dist/city.json')))
await MeshoptDecoder.ready

function batches(){
  const fd=openSync(asset('dist/city.glb'),'r')
  try{
    function read(offset,n){
      const bytes=Buffer.alloc(n)
      assert.equal(readSync(fd,bytes,0,n,offset),n)
      return bytes
    }
    const header=read(0,20),size=header.readUInt32LE(12)
    assert.equal(header.toString('ascii',0,4),'glTF')
    assert.equal(header.readUInt32LE(8),manifest.length)
    const doc=JSON.parse(read(20,size)),blocks=new Map()
    function attribute(id){
      const a=doc.accessors[id],ext=doc.bufferViews[a.bufferView].extensions.EXT_meshopt_compression
      if(!blocks.has(a.bufferView)){
        const bytes=new Uint8Array(ext.count*ext.byteStride)
        MeshoptDecoder.decodeGltfBuffer(bytes,ext.count,ext.byteStride,
          read(28+size+ext.byteOffset,ext.byteLength),ext.mode,ext.filter)
        blocks.set(a.bufferView,bytes.buffer)
      }
      const Type={5123:Uint16Array,5125:Uint32Array,5126:Float32Array}[a.componentType]
      const n={SCALAR:1,VEC3:3}[a.type]
      assert.equal(ext.byteStride,n*Type.BYTES_PER_ELEMENT)
      return new T.BufferAttribute(new Type(blocks.get(a.bufferView),a.byteOffset??0,a.count*n),n)
    }
    const scene=new Map()
    for(const node of doc.nodes.filter(o=>o.mesh!=null)){
      const material=doc.materials[doc.meshes[node.mesh].primitives[0].material]
      const batch={material,userData:node.extras}
      if(!isWindow(batch))continue
      assert(['Facade','Glazing','Entry'].includes(node.extras.layer))
      assert(!['Sign','Trim','Roof','Plant','Elevation','Detail'].includes(node.extras.layer))
      assert(!node.matrix&&!node.translation&&!node.rotation&&!node.scale)
      const [p]=doc.meshes[node.mesh].primitives
      const g=new T.BufferGeometry().setIndex(attribute(p.indices))
        .setAttribute('position',attribute(p.attributes.POSITION))
        .setAttribute('normal',attribute(p.attributes.NORMAL))
      const m=new T.MeshStandardMaterial()
      m.name=doc.materials[p.material].name
      m.customProgramCacheKey=()=>'original'
      m.onBeforeCompile=shader=>{shader.fragmentShader+='\n// original PBR'}
      const obj=new T.Mesh(g,m)
      obj.name=node.name
      obj.userData=node.extras
      scene.set(node.name,obj)
    }
    return scene
  }finally{closeSync(fd)}
}

const batchesByName=batches()
const climate={hour:{value:19},night:{value:0},twilight:{value:0},seasons:{value:new T.Vector4(1,0,0,0)}}
let schedule
let previous=0
for(let i=0;i<=720;i++){
  const {night,twilight}=lighting(12+i/60)
  const power=night+(1-night)*.38*twilight
  assert(power>=previous&&power<=1,'Twilight flicker')
  previous=power
}
assert.equal(previous,1)
function compile(obj){
  const src=obj.material
  const copy=src.clone()
  copy.customProgramCacheKey=src.customProgramCacheKey
  copy.onBeforeCompile=src.onBeforeCompile
  const callback=copy.onBeforeCompile
  const t=performance.now()
  nightWindows(copy,climate,obj,buildings)
  elapsed+=performance.now()-t
  assert.equal(src.onBeforeCompile,callback)
  assert.equal(src.customProgramCacheKey(),'original')
  const hook=copy.onBeforeCompile
  nightWindows(copy,climate,obj,buildings)
  assert.equal(copy.onBeforeCompile,hook)
  const shader={...T.ShaderLib.standard,uniforms:{}}
  copy.onBeforeCompile(shader)
  assert(shader.fragmentShader.includes('// original PBR'))
  if(callback===hook)return null
  assert.equal(copy.customProgramCacheKey(),'original-district-windows')
  assert.equal(shader.uniforms.paneTwilight,climate.twilight)
  assert.equal(shader.uniforms.paneNight,climate.night)
  schedule??=shader.uniforms.paneSchedule
  assert.equal(shader.uniforms.paneSchedule,schedule)
  assert(shader.vertexShader.includes('paneSchedule[occupancy]'))
  assert.equal(shader.fragmentShader.match(/float turnOn=/g).length,1)
  assert(shader.vertexShader.includes('gl_VertexID'))
  const table=shader.uniforms.paneTable.value
  assert.equal(table.format,T.RGFormat)
  assert.equal(table.image.width,1024)
  assert.equal(table.image.height,Math.ceil(obj.geometry.attributes.position.count/1024))
  let disposed=false
  table.addEventListener('dispose',()=>{disposed=true})
  copy.dispose()
  assert(disposed)
  return table.image.data
}

const total={windows:0,on:0,cool:0,lobby:0,bytes:0}
const samples=[[],[],[],[]]
let elapsed=0
const owners=new Set()
for(const obj of batchesByName.values()){
  const data=compile(obj)
  if(!data)continue
  total.bytes+=data.byteLength
  const {index,attributes:{position:p,normal:n}}=obj.geometry
  for(const [key,[first,count]] of Object.entries(obj.userData.ranges)){
    const b=buildings[key]
    for(let i=first;i<first+count;i+=3){
      const a=index.getX(i),r=data[2*a]
      if(!r){
        assert.equal(data[2*index.getX(i+1)],0)
        assert.equal(data[2*index.getX(i+2)],0)
        continue
      }
      owners.add(key)
      assert(b.height)
      assert(i+5<first+count)
      assert(Math.abs(n.getY(a))<.12)
      const g=data[2*a+1]>>2
      const corners=new Set()
      for(let j=0;j<4;j++){
        assert.equal(data[2*(a+j)],r)
        const code=data[2*(a+j)+1]
        assert.equal(code>>2,g)
        corners.add(code&3)
        const y=p.getY(a+j)
        assert.equal((code&2)!==0,y>(p.getY(a)+p.getY(a+2))*.5)
      }
      assert.equal(corners.size,4)
      total.windows++
      if(r>1){
        const group=g&3,tint=g>>2
        const lobby=Math.min(p.getY(a),p.getY(a+2))<b.groundM-55+.75&&Math.abs(p.getY(a)-p.getY(a+2))>2.05
        assert.equal(group,/^08/.test(b.bdType)?3:lobby?2:/^0[12]/.test(b.bdType)?0:b.height>=18?1:2)
        samples[group].push(.025+.95*((r*.618034+tint*.414214)%1))
        total.on++
        if(g>41)total.cool++
        if(Math.min(p.getY(a),p.getY(a+2))<b.groundM-55+.75)total.lobby++
      }
      i+=3
    }
  }
}
assert(total.bytes<2_500_000)
assert(total.windows>100_000)
assert(owners.size>=300)
assert(total.on>total.windows*.15&&total.on<total.windows*.78)
assert(total.cool>100&&total.cool<total.on*.6)
assert(total.lobby>100)
const at=h=>{climate.hour.value=h;return schedule.value.toArray()}
assert.deepEqual(at(24),at(0))
let prev=at(17)
for(let minute=17*60+1;minute<=41*60;minute++){
  const t=minute/60,next=at(t%24)
  next.forEach((x,i)=>{
    assert(x>0&&x<=1&&Math.abs(x-prev[i])<.01)
    assert(t<27?x<=prev[i]:x>=prev[i])
  })
  prev=next
}
const counts=h=>at(h).map((fraction,i)=>samples[i].filter(x=>x<fraction).length)
const early=counts(19),evening=counts(22),late=counts(2)
for(let i=0;i<4;i++){
  assert(early[i]>evening[i]&&evening[i]>=late[i])
  assert(late[i]>0&&late[i]<early[i]*.23)
}
assert(evening[0]/early[0]>evening[2]/early[2]&&evening[2]/early[2]>evening[1]/early[1])
console.log('Panes over 50% of simulated switch level (home, office, lobby/shop, school)',{early,evening,late})
for(const key of ['B_11954','B_11691','B_12873','B_11211','B_13192'])assert(owners.has(key),key)
const repeat=batchesByName.get('Facade_Pane1')
const zero=compile(repeat)
climate.night.value=1
climate.twilight.value=.36
climate.seasons.value.set(0,0,0,1)
assert.deepEqual(compile(repeat),zero)
for(const layer of ['Sign','Trim','Detail','Roof','Plant','Elevation','Equipment','GardenGround']){
  assert(!isWindow({material:repeat.material,userData:{...repeat.userData,layer}}))
}
console.log({batches:batchesByName.size,owners:owners.size,...total,ms:Math.round(elapsed)})
