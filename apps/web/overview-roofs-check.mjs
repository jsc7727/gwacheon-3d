// Check the packed map directly. No original geometry or shader hook changes.
import assert from 'node:assert/strict'
import {openSync,closeSync,readSync,readFileSync} from 'node:fs'
import * as T from 'three'
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js'
import {roofMaterial} from './overview-roofs.js'

const asset=name=>new URL('../../packages/assets/'+name,import.meta.url)
const {buildings}=JSON.parse(readFileSync(asset('map.json')))
const manifest=JSON.parse(readFileSync(asset('dist/city.json')))
const review=JSON.parse(readFileSync(new URL('../../packages/gis/overview-roofs.json',import.meta.url)))
const plan=JSON.parse(readFileSync(new URL('../../packages/gis/generated/roof-plan.json',import.meta.url)))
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
    for(const node of doc.nodes.filter(o=>/^(Roof|RoofStudy|Plant|Aerial)_|^Detail_Solar$/.test(o.name))){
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

const objects=batches(),owners=new Set(),decks=new Set(),solar=new Set()
let quads=0,covered=0,studyTriangles=0,atlas,deckCount=0
const slots=new Map()
const t0=performance.now()
for(const obj of objects.values()){
  const {geometry:g,name,userData:{ranges,layer},material:source}=obj
  if(layer==='RoofStudy'){
    for(const key of Object.keys(ranges)){
      owners.add(key)
      assert.equal(buildings[key].roofEvidence.status,'observed')
    }
    studyTriangles+=g.index.count/3
  }
  const result=roofMaterial(obj,objects)
  assert.equal(g,obj.geometry)
  assert.equal(source,obj.material)
  if(!result){
    assert(!['Aerial_Solar','Plant_Solar','RoofStudy_Solar','Roof_Roof0','Roof_Roof1','Roof_Roof2'].includes(name),name)
    continue
  }
  assert.notEqual(result,source)
  assert.equal(source.customProgramCacheKey(),'original')
  assert.equal(result.customProgramCacheKey(),'original-overview-'+name)
  const shader={...T.ShaderLib.standard,uniforms:{}}
  result.onBeforeCompile(shader)
  assert(shader.fragmentShader.includes('// original PBR'))
  assert(shader.vertexShader.includes('gl_VertexID'))
  if(source.name==='Solar'){
    assert.notEqual(name,'Detail_Solar')
    assert(shader.fragmentShader.includes('conductor'))
    for(const key of Object.keys(ranges)){
      assert(!Object.hasOwn(plan.held,key))
      solar.add(key)
    }
    for(let i=0;i<g.index.count;i+=6){
      for(const [j,offset] of [0,1,2,0,2,3].entries())assert.equal(g.index.getX(i+j),i/6*4+offset,name)
      const p=g.attributes.position
      for(const field of ['getX','getY','getZ']){
        const a=i/6*4
        assert(Math.abs(p[field](a)+p[field](a+2)-p[field](a+1)-p[field](a+3))<.001)
      }
      quads++
    }
    continue
  }
  assert.equal(layer,'Roof')
  assert(shader.fragmentShader.includes('freeDeck'))
  const tex=shader.uniforms.deckCoords.value.image
  const mask=shader.uniforms.deckContact.value
  if(!atlas)atlas=mask
  assert.equal(atlas,mask)
  const {data,width}=mask.image
  for(const [key,[start,length]] of Object.entries(ranges)){
    for(let i=start;i<start+length;i+=3){
      const used=new Set()
      for(let j=0;j<3;j++){
        const idx=g.index.getX(i+j),q=idx*4
        const x=tex.data[q+2]*width,z=tex.data[q+3]*width
        if(!x){used.add(-1);continue}
        assert(x>=7&&x<width-7&&z>=7&&z<width-7)
        assert(!Object.hasOwn(plan.held,key))
        assert(buildings[key].roofEvidence?.status==='observed'||buildings[key].observed?.roof==='naver')
        const slot=(x>>7)+Math.floor(z/128)*(width/128)
        used.add(slot)
        if(!slots.has(slot))slots.set(slot,key)
        assert.equal(slots.get(slot),key)
        decks.add(key)
      }
      assert.equal(used.size,1,'Mixed deck coordinates in '+key)
    }
  }
}
deckCount=slots.size
assert(!roofMaterial(objects.get('Detail_Solar'),objects))
assert.deepEqual([...owners].sort(),Object.keys(plan.sites).sort())
for(const x of atlas.image.data){assert(x===0||x===255);if(x)covered++}
assert(covered>0)
for(const key of ['B_12292','B_11853','B_12412','B_12873','B_11211','B_11551','B_11552'])assert(decks.has(key),key)
for(const key of ['B_12292','B_12873','B_13192'])assert(solar.has(key),key)
for(const key of ['B_14091','B_14092'])assert(!decks.has(key)&&!solar.has(key))
const all=new Set([...decks,...solar])
const big=Object.keys(buildings).filter(k=>buildings[k].height).sort((a,b)=>buildings[b].area-buildings[a].area).slice(0,20)
if(manifest.sha256===review.input.glbSha256){
  const expected=review.verified
  assert.deepEqual(Object.keys(review.largest20),big)
  assert.equal(owners.size,expected.observed)
  assert.equal(studyTriangles,expected.allStudyTriangles)
  assert.equal([...owners].reduce((n,key)=>n+plan.sites[key].zones.length,0),expected.zones)
  assert.equal(decks.size,expected.deckOwners)
  assert.equal(deckCount,expected.deckSections)
  assert.equal(solar.size,expected.solarLayerOwners)
  assert.equal(quads,expected.quadFaces)
  assert.equal(all.size,expected.uniqueOwners)
  assert.equal(big.filter(k=>all.has(k)).length,expected.largest20WithShader)
  assert.equal(atlas.image.width,expected.atlasPixels[0])
}
// A duplicate footprint at a different height must have a distinct mask.
// One existing fitting sits on the upper deck only, not ten metres below it.
function stacked(name,heights,lo,hi){
  const positions=[],index=[]
  for(const y of heights){
    const i=positions.length/3
    positions.push(lo,y,lo,lo,y,hi,hi,y,hi,hi,y,lo)
    index.push(i,i+1,i+2,i,i+2,i+3)
  }
  const geometry=new T.BufferGeometry().setIndex(index)
    .setAttribute('position',new T.Float32BufferAttribute(positions,3))
  geometry.computeVertexNormals()
  const m=new T.Mesh(geometry,new T.MeshStandardMaterial())
  m.name=name
  m.userData={ranges:{B_1:[0,index.length]}}
  return m
}
const deck=stacked('Roof_Roof0',[15,25],0,18),cap=stacked('RoofStudy_Concrete',[26],5,13)
const shader={...T.ShaderLib.standard,uniforms:{}}
roofMaterial(deck,new Map([[deck.name,deck],[cap.name,cap]])).onBeforeCompile(shader)
const image=shader.uniforms.deckContact.value.image
assert.equal(image.data[64*image.width+64],255)
assert.equal(image.data[64*image.width+128+64],0)
assert.equal(image.data[64*image.width+128+16],255)
assert.equal(image.data[64*image.width+128+4],0)
console.log({studyOwners:owners.size,studyTriangles,deckOwners:decks.size,deckCount,
  solarOwners:solar.size,quads,shadeTexture:atlas.image.width,covered,total:all.size,
  largest:big.filter(k=>all.has(k)).length,ms:Math.round(performance.now()-t0)})
