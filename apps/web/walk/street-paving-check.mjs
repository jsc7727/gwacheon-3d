// Existing GLB materials and metric UVs, no rendering or pavement edits.
import assert from 'node:assert/strict'
import * as T from 'three'
import {openSync,closeSync,readSync,readFileSync} from 'node:fs'
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js'
import {streetPaving,addRoadWear,contactMap} from './street-paving.js'
import {seasonGround} from '../season-ground.js'
import paths from '../overview-car-paths.json' with {type:'json'}

const asset=name=>new URL('../../../packages/assets/'+name,import.meta.url)
const surfaces=JSON.parse(readFileSync(asset('daylight.json'))).surfaces
const fd=openSync(asset('dist/city.glb'),'r')
function bytes(start,n){
  const result=Buffer.alloc(n)
  assert.equal(readSync(fd,result,0,n,start),n)
  return result
}
await MeshoptDecoder.ready
const size=bytes(0,20).readUInt32LE(12)
const glb=JSON.parse(bytes(20,size))
function read(id,width){
  const a=glb.accessors[id]
  const m=glb.bufferViews[a.bufferView].extensions.EXT_meshopt_compression
  assert.equal(a.componentType,5126)
  assert.equal(m.byteStride,width*4)
  const buf=new Uint8Array(m.count*m.byteStride)
  MeshoptDecoder.decodeGltfBuffer(buf,m.count,m.byteStride,bytes(28+size+m.byteOffset,m.byteLength),m.mode,m.filter)
  return new Float32Array(buf.buffer,a.byteOffset??0,a.count*width)
}
let count=0
try{
  for(const name of ['Roads','RoadWidths','Road_Paving','Garden_Walk','Garden_Plaza','Ground']){
    const node=glb.nodes.find(n=>n.name===name)
    const prim=glb.meshes[node.mesh].primitives[0]
    const material=glb.materials[prim.material].name
    const tile=surfaces[material].tileM
    assert.equal(tile,material==='Road'||material==='Width'?2.1:1.8)
    const xyz=read(prim.attributes.POSITION,3),uv=read(prim.attributes.TEXCOORD_0,2)
    const norm=read(prim.attributes.NORMAL,3)
    let samples=0
    for(let i=0;i<xyz.length/3;i++){
      if(norm[3*i+1]<.94)continue
      // v in glTF is 1 minus the Blender UV. +Z runs south.
      const east=xyz[i*3]/tile-uv[2*i],south=xyz[i*3+2]/tile+1-uv[2*i+1]
      assert(Math.abs(east)<.00012&&Math.abs(south)<.00012,name+' UV misalignment')
      samples++
    }
    assert(samples>0)
    count+=samples
  }
}finally{closeSync(fd)}

const tracks=[]
let draws=0
addRoadWear({beginPath(){},moveTo(x,y){tracks.push([[x,y]])},lineTo(x,y){tracks.at(-1).push([x,y])},
  stroke(){draws++;assert.equal(this.globalCompositeOperation,'lighter');assert.equal(this.strokeStyle,'#0000ff')}})
assert.equal(draws,1)
assert.equal(tracks.length,paths.paths.length*2)
for(const [k,{points,bus}] of paths.paths.entries()){
  const left=tracks[k*2],right=tracks[k*2+1]
  assert.equal(left.length,points.length)
  for(const [j,[x,y]] of points.entries()){
    const [u,v]=left[j],[s,t]=right[j]
    assert(Math.hypot((u+s)/2-x,(v+t)/2-y)<1e-6)
    assert(Math.abs(Math.hypot(u-s,v-t)-(bus?1.78:1.48))<1e-6)
  }
}
const climate={night:{value:1},twilight:{value:0},seasons:{value:new T.Vector4(0,0,0,1)}}
for(const [name,mat] of [['Roads','Road'],['RoadWidths','Width'],['Road_Paving','Paving'],
  ['Garden_Walk','Walk'],['Ground','Ground'],['Garden_Plaza','Plaza'],['Road_Curb','Curb'],['Road_Cross','Cross']]){
  const m=new T.MeshStandardMaterial()
  m.name=mat
  const active={value:1}
  m.onBeforeCompile=shader=>streetPaving(shader,m,active)
  seasonGround({name,material:m},m,climate)
  const shader={...T.ShaderLib.standard,uniforms:{}}
  m.onBeforeCompile(shader)
  const f=shader.fragmentShader
  assert.equal(shader.vertexShader,T.ShaderLib.standard.vertexShader)
  assert(f.includes('#include <map_fragment>')&&f.includes('#include <roughnessmap_fragment>'))
  assert(f.indexOf('if(walkPaving>.5)')>f.indexOf('#include <normal_fragment_maps>'))
  if(f.includes('gcGroundSeasons'))assert(f.indexOf('if(walkPaving>.5)')<f.indexOf('float skyFacing'))
  assert.equal(shader.uniforms.walkPaving,active)
  active.value=0
  assert.equal(shader.uniforms.walkPaving.value,0)
  streetPaving(shader,m,active)
  assert.equal(shader.fragmentShader,f)
}
console.log('Paving UVs',count,'samples,',paths.paths.length,'recorded route axes, snow composition and off state passed')

// Reconstruct the local atlas in a recording context. A single long wall
// must survive clipping even if both endpoints are outside the local square.
const [east,north]=paths.paths[0].points[0]
const cx=6*Math.round(east/6),cy=6*Math.round(north/6)
const local=contactMap({
  walls:[[cx-52,cy,cx+46,cy,cx-52,cy],[cx,cy,cx,cy+33]],
  paving:[[cx+1,cy,cx+1,cy+2,cx+1,cy]],
  poles:[[cx+2,cy,.19],[cx+100,cy,.22]]
})
const oldDoc=globalThis.document
let allocations=0,commands=[],drawn=new Map(),transform
const ctx={
  setTransform(...values){transform=values},
  fillRect(){assert.equal(this.globalCompositeOperation,'source-over')},
  beginPath(){commands=[]},
  moveTo(x,y){commands.push(['start',x,y])},
  lineTo(x,y){commands.push(['end',x,y])},
  arc(x,y,r){commands.push(['pole',x,y,r])},
  stroke(){
    assert.equal(this.globalCompositeOperation,'lighter')
    drawn.set(this.strokeStyle,commands)
  }
}
try{
  globalThis.document={createElement(){allocations++;return {getContext:()=>ctx}}}
  const original=structuredClone(paths.paths[0])
  const material=new T.MeshStandardMaterial()
  material.name='Road'
  const s={...T.ShaderLib.standard,uniforms:{}}
  streetPaving(s,material,{value:1},local)
  assert.equal(s.uniforms.gcFootContact.value,null)
  assert(local.update(east,north))
  assert.equal(allocations,1)
  assert.equal(s.uniforms.gcFootContact.value,local.texture.value)
  assert.equal(local.texture.value.flipY,false)
  const revision=local.texture.value.version
  const texel=(x,y)=>[x*transform[0]+transform[4],y*transform[3]+transform[5]]
  const first=texel(cx,cy)
  assert(Math.abs(first[0]-256)<1e-6&&Math.abs(first[1]-256)<1e-6)
  assert.deepEqual(drawn.get('#f00').slice(0,3),[
    ['start',cx-52,cy],['end',cx+46,cy],['end',cx-52,cy]
  ])
  assert.deepEqual(drawn.get('#f00').filter(c=>c[0]==='pole'),[['pole',cx+2,cy,.19]])
  assert.deepEqual(drawn.get('#0f0')[0],['start',cx+1,cy])
  for(const track of tracks.slice(0,2)){
    assert(drawn.get('#00f').some(([,x,y])=>Math.hypot(x-track[0][0],y-track[0][1])<1e-6))
  }
  assert(!local.update(cx+5.99,cy-5.99))
  assert.equal(local.texture.value.version,revision)
  assert(local.update(cx+6,cy-6))
  assert.equal(local.texture.value.version,revision+1)
  assert.deepEqual(s.uniforms.gcFootCentre.value.toArray(),[cx+6,cy-6])
  const next=texel(cx,cy)
  assert(Math.abs(next[0]-first[0]+64)<1e-6&&Math.abs(next[1]-first[1]-64)<1e-6)
  assert.equal(allocations,1)
  assert.deepEqual(original,paths.paths[0])
}finally{
  if(oldDoc===undefined)delete globalThis.document
  else globalThis.document=oldDoc
}
console.log('Street contact atlas, road/paving registration, clipping, one canvas and 64-texel motion passed')
