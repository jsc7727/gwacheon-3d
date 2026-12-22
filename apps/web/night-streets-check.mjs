// Node-only checks. Decode the real packed lamp batches and compare them to
// the two source inventories, without instantiating a renderer or the city.
import assert from 'node:assert/strict'
import {readFileSync,openSync,closeSync,readSync} from 'node:fs'
import {createHash} from 'node:crypto'
import * as T from 'three'
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js'
import {terrainHeight} from './walk/simulation.js'
import {nightStreets,streetLightKey} from './night-streets.js'

const base=new URL('../../packages/',import.meta.url)
const read=path=>JSON.parse(readFileSync(new URL(path,base),'utf8'))
await MeshoptDecoder.ready
function lamps(){
  const fd=openSync(new URL('assets/dist/city.glb',base),'r')
  function bytes(offset,n){
    const b=Buffer.alloc(n)
    assert.equal(readSync(fd,b,0,n,offset),n)
    return b
  }
  try{
    const size=bytes(12,4).readUInt32LE(0),doc=JSON.parse(bytes(20,size))
    const buffers=new Map(),objects=new Map()
    function attribute(id){
      const a=doc.accessors[id],view=doc.bufferViews[a.bufferView].extensions.EXT_meshopt_compression
      if(!buffers.has(view)){
        const v=new Uint8Array(view.count*view.byteStride)
        MeshoptDecoder.decodeGltfBuffer(v,view.count,view.byteStride,bytes(28+size+view.byteOffset,view.byteLength),view.mode,view.filter)
        buffers.set(view,v.buffer)
      }
      const Type={5123:Uint16Array,5125:Uint32Array,5126:Float32Array}[a.componentType]
      const stride={SCALAR:1,VEC3:3}[a.type]
      assert.equal(view.byteStride,stride*Type.BYTES_PER_ELEMENT)
      return new T.BufferAttribute(new Type(buffers.get(view),a.byteOffset??0,a.count*stride),stride)
    }
    for(const n of doc.nodes.filter(n=>n.extras?.layer==='Lamps')){
      assert(!n.matrix&&!n.scale&&!n.translation&&!n.rotation)
      const [p]=doc.meshes[n.mesh].primitives
      const g=new T.BufferGeometry().setIndex(attribute(p.indices)).setAttribute('position',attribute(p.attributes.POSITION))
      const m=new T.Mesh(g,new T.MeshStandardMaterial())
      m.name=n.name
      m.userData=n.extras
      objects.set(n.name,m)
    }
    return objects
  }finally{closeSync(fd)}
}

const city=lamps(),walk=read('assets/walk.json'),fixtures=read('gis/fixture-review.json')
const hash=()=>{
  const sha=createHash('sha256')
  for(const {geometry:g} of city.values())sha.update(g.index.array).update(g.attributes.position.array)
  return sha.digest('hex')
}
const before=hash()
const climate={night:{value:0},twilight:{value:0},lamps:{value:1}}
assert.equal(nightStreets(new Map(),climate).group.children.length,0)
const {group,apply}=nightStreets(city,climate)
assert.equal(group.children.length,1)
const [glow]=group.children
assert(glow.isInstancedMesh&&glow.material.depthTest&&!glow.material.depthWrite)
assert.equal(glow.material.blending,T.AdditiveBlending)
assert.equal(glow.count,fixtures.summary.lamps.retained)
assert.equal(glow.count,181)
assert.equal(glow.material.uniforms.gcLampLayer,climate.lamps)
assert.equal(glow.material.uniforms.gcLampNight,climate.night)
assert.equal(glow.material.uniforms.gcLampTwilight,climate.twilight)
const handled=['Lamps_Light','Roads','RoadWidths','Width_Dash','Road_Paving','Garden_Walk','Park','Ground']
for(const name of ['Signals_GoLight','Lamps_Lamp','Highway_Cover','River_Lawn','GardenParts_Curb','Roof_Solar','B_13192']){
  assert.equal(streetLightKey({name}),null)
}
let table
for(const name of handled){
  const obj=city.get(name)||{name},m=new T.MeshStandardMaterial()
  const prev=m.onBeforeCompile=shader=>{shader.fragmentShader+='\n// previous hook'}
  const key=m.customProgramCacheKey=()=>name+'-test'
  assert.equal(apply(obj,m),m)
  const hook=m.onBeforeCompile
  assert.notEqual(hook,prev)
  assert.equal(apply(obj,m).onBeforeCompile,hook)
  assert.ok(m.customProgramCacheKey().startsWith(key()+'-night-streets-'))
  const shader={fragmentShader:T.ShaderLib.standard.fragmentShader,uniforms:{}}
  hook.call(m,shader)
  assert.ok(shader.fragmentShader.includes('// previous hook'))
  assert.ok(shader.fragmentShader.includes('float gcLampPower()'))
  assert.ok(shader.fragmentShader.includes('totalEmissiveRadiance+='))
  assert.equal(shader.uniforms.gcLampLayer,climate.lamps)
  if(name==='Lamps_Light'){
    assert.equal(shader.uniforms.gcStreetLux,undefined)
  }else{
    table??=shader.uniforms.gcStreetLux.value
    assert.equal(table,shader.uniforms.gcStreetLux.value)
  }
}
assert(!table.flipY&&table.format===T.RGFormat)
const {data,width,height}=table.image
assert.equal(data.byteLength,2*1024*1024)
assert.equal(width,height)
const remaining=new Map(fixtures.inventory.lamps.filter(([id])=>!fixtures.omitted.lamps.includes(id)).map(([id,e,n])=>[id,[e,n]]))
const transform=new T.Matrix4(),point=new T.Vector3()
let maxXY=0,maxY=0,lowest=255
for(let i=0;i<glow.count;i++){
  glow.getMatrixAt(i,transform)
  const {x,y,z}=point.setFromMatrixPosition(transform)
  const hits=[...remaining].filter(([,p])=>Math.hypot(p[0]-x,p[1]+z)<.001)
  assert.equal(hits.length,1)
  const [[id,[east,north]]]=hits
  remaining.delete(id)
  maxXY=Math.max(maxXY,Math.hypot(east-x,north+z))
  const grade=terrainHeight(walk,east,north)
  maxY=Math.max(maxY,Math.abs(y-grade-8.21))
  const a=2*(Math.floor((x+1024)/2)+width*Math.floor((z+1024)/2))
  lowest=Math.min(lowest,data[a])
  assert.ok(Math.abs(grade-(data[a+1]*96/255-32))<1.4,'light outside ground height gate')
}
assert.equal(remaining.size,0)
assert.ok(maxY<.001&&lowest>156)
assert.equal(data[0],0)
assert.equal(hash(),before)
console.log('Overview lighting: real GLB and GIS', {lamps:glow.count,held:fixtures.omitted.lamps.length,maxXY,maxY,lowest,bytes:data.byteLength})
