// Verify only the packed courtyard meshes, plan mask and material hooks.
// No WebGL, Blender or navigation changes are needed.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {readFileSync,openSync,readSync,closeSync} from 'node:fs'
import {inflateSync} from 'node:zlib'
import * as T from 'three'
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js'
import {gardenMaterial} from './overview-gardens.js'

const file=path=>new URL(path,import.meta.url)
const read=path=>readFileSync(file(path))
const sha=value=>createHash('sha256').update(value).digest('hex')
const info=JSON.parse(read('../../packages/gis/overview-gardens.json'))
const gardens=read('../../packages/gis/generated/gardens.json')
assert.equal(sha(gardens),info.gardensSha256)
for(const s of info.sources)assert.equal(sha(read('../../packages/gis/'+s.path)),s.sha256)
const {summary,layers,trees,details}=JSON.parse(gardens)
assert.deepEqual(summary,JSON.parse(read('../../packages/assets/map.json')).publicRealm.gardens)
assert.deepEqual(trees,JSON.parse(read('../../packages/assets/walk.json')).gardenTrees)
const png=read('./overview-gardens.png')
assert.equal(sha(png),info.output.sha256)
assert.deepEqual(info.extentLocalEN,[128,-320,560,208])
assert.deepEqual(info.originEN,[198450,534750])
const [w,h]=info.size
assert.equal(w,432*info.resolutionPxPerM)
assert.equal(h,528*info.resolutionPxPerM)
assert.deepEqual([png.readUInt32BE(16),png.readUInt32BE(20)],[w,h])
const rows=inflateSync(png.subarray(41,41+png.readUInt32BE(33)))
assert.equal(rows.length,h*(3*w+1))
function contact(x,north){
  const row=Math.floor((208-north)*h/528),col=Math.floor((x-128)*w/432)
  assert.ok(row>=0&&col>=0&&col<w&&row<h)
  assert.equal(rows[row*(3*w+1)],0)
  return rows[row*(3*w+1)+1+col*3]
}
for(const [x,y] of [...trees,...details.hedges,...details.play])assert.ok(contact(x,y)>120)

// Read selected Y-up accessors from the compressed GLB. The five bottom
// points on each trunk must coincide with the map's actual grove sites.
await MeshoptDecoder.ready
const fd=openSync(file('../../packages/assets/dist/city.glb'),'r')
function bytes(offset,length){
  const b=Buffer.alloc(length)
  assert.equal(readSync(fd,b,0,length,offset),length)
  return b
}
const length=bytes(0,20).readUInt32LE(12)
const doc=JSON.parse(bytes(20,length))
function primitive(name){
  const node=doc.nodes.find(n=>n.name===name)
  assert.equal(node.extras.layer,name.split('_')[0])
  assert.ok(!node.matrix&&!node.rotation&&!node.scale&&!node.translation)
  return doc.meshes[node.mesh].primitives[0]
}
function positions(name){
  const a=doc.accessors[primitive(name).attributes.POSITION]
  const b=doc.bufferViews[a.bufferView].extensions.EXT_meshopt_compression
  assert.equal(b.byteStride,12)
  const out=new Uint8Array(b.byteStride*b.count)
  const packed=bytes(28+length+b.byteOffset,b.byteLength)
  MeshoptDecoder.decodeGltfBuffer(out,b.count,b.byteStride,packed,b.mode,b.filter)
  const xyz=new Float32Array(out.buffer,a.byteOffset??0,a.count*3)
  return Array.from({length:a.count},(_,i)=>[xyz[i*3],-xyz[i*3+2],xyz[i*3+1]])
}
try{
  for(const [mat,[,tris]] of Object.entries(layers)){
    assert.equal(doc.accessors[primitive('GardenGround_'+mat).indices].count,tris.length*3)
  }
  const bark=positions('Grove_Bark')
  for(const [x,y,z] of trees){
    const ring=bark.filter(([u,v,t])=>Math.abs(z-t)<.002&&Math.hypot(x-u,y-v)<.18)
    assert.equal(new Set(ring.map(v=>v.join())).size,5)
    for(const [u,v] of ring)assert.ok(contact(u,v)>140)
  }
  const pond=positions('GardenParts_Water')
  assert.equal(doc.accessors[primitive('GardenParts_Water').indices].count,18)
  assert.equal(new Set(pond.map(p=>p[2])).size,1)
  assert.ok(pond.every(([x,y])=>x>281&&x<292&&y>5&&y<17))
}finally{closeSync(fd)}

// Clone, preserve any existing shader transforms and never affect another
// layer sharing the same source material. Stand in for the lazy PNG load.
const load=T.TextureLoader.prototype.load
let requests=0,checked=0
try{
  T.TextureLoader.prototype.load=url=>{
    assert.ok(url.endsWith('overview-gardens.png'))
    requests++
    return new T.Texture()
  }
  for(const name of [...Object.keys(layers),'Water','Leaf0','Bark']){
    const m=new T.MeshStandardMaterial()
    m.name=name
    m.onBeforeCompile=shader=>{shader.inherited=true}
    const original=m.onBeforeCompile
    const material=layer=>gardenMaterial({userData:{layer},material:m},()=>{})
    for(const unrelated of ['Grove','Roof','Garden','Road','Forest','Detail'])assert.equal(material(unrelated),null)
    for(const layer of ['GardenGround','GardenParts']){
      if(!doc.nodes.some(n=>n.name===layer+'_'+name))continue
      const copy=material(layer)
      if(!copy){
        assert.ok(['Leaf0','Bark','Earth','Frame'].includes(name)||name==='Clay'&&layer==='GardenParts')
        continue
      }
      assert.notEqual(copy,m)
      assert.equal(copy,material(layer))
      const shader={uniforms:{},fragmentShader:T.ShaderLib.standard.fragmentShader}
      copy.onBeforeCompile(shader)
      assert.ok(shader.inherited&&shader.uniforms.courtyardContacts.value.isTexture)
      assert.ok(shader.fragmentShader.includes('vec3 weights=texture2D(courtyardContacts'))
      assert.equal(m.onBeforeCompile,original)
      checked++
    }
  }
  assert.equal(checked,28)
  assert.equal(requests,1)
}finally{T.TextureLoader.prototype.load=load}
console.log('Courtyard shader checks',checked,'variants on shared materials,',trees.length,'trees,',
  details.hedges.length,'hedges,',details.play.length,'playgrounds, 6 existing water triangles,',png.length,'bytes')
