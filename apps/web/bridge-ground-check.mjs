// Run with node apps/web/bridge-ground-check.mjs after packing the map.
// Decode only the two meshopt overlays from the actual web GLB.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {createReadStream, openSync, readSync, closeSync, readFileSync} from 'node:fs'
import {BufferAttribute, BufferGeometry, Mesh, Vector3} from 'three'
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js'
import {bridgeGround,bridgeEnds} from './bridge-ground.js'
import {footfall} from './walk/surface.js'

const json = path => JSON.parse(readFileSync(new URL(path,import.meta.url)))
const context = json('../blender/review-queue/infrastructure/galhyeon-approach/r1/city/context.json')
const previous = json('../blender/review-queue/infrastructure/galhyeon-whole/r1/city/context.json')
const manifest = json('../../packages/assets/dist/city.json')
const file = new URL('../../packages/assets/dist/city.glb',import.meta.url)
const hash = createHash('sha256')
for await (const chunk of createReadStream(file)) hash.update(chunk)
assert.equal(hash.digest('hex'),manifest.sha256,'Wrong city GLB')
const ends = ['A1','A2'].map(k=>context.terminalPlanes[k])
assert.deepEqual(bridgeEnds,ends.map(e=>[...e.end,...e.far]))
assert(ends.every(e=>e.distanceM===25))
const layers = Object.keys(context.cartography).sort()
assert.deepEqual(layers,['Highway_Alu','Highway_Cover'])

await MeshoptDecoder.ready
function overlays() {
  const fd = openSync(file,'r')
  try {
    function read(pos,n){
      const out=Buffer.alloc(n)
      assert.equal(readSync(fd,out,0,n,pos),n)
      return out
    }
    const h=read(0,20), n=h.readUInt32LE(12)
    assert.equal(h.toString('ascii',0,4),'glTF')
    assert.equal(h.readUInt32LE(8),manifest.length)
    const doc=JSON.parse(read(20,n)), start=28+n
    const blocks = new Map()
    function attr(id){
      const a=doc.accessors[id], ext=doc.bufferViews[a.bufferView].extensions.EXT_meshopt_compression
      if(!blocks.has(a.bufferView)){
        const src=read(start+ext.byteOffset,ext.byteLength), v=new Uint8Array(ext.count*ext.byteStride)
        MeshoptDecoder.decodeGltfBuffer(v,ext.count,ext.byteStride,src,ext.mode,ext.filter)
        blocks.set(a.bufferView,v.buffer)
      }
      const size={SCALAR:1,VEC2:2,VEC3:3}[a.type]
      const Type={5123:Uint16Array,5125:Uint32Array,5126:Float32Array}[a.componentType]
      assert.equal(ext.byteStride,size*Type.BYTES_PER_ELEMENT)
      return new BufferAttribute(new Type(blocks.get(a.bufferView),a.byteOffset??0,a.count*size),size)
    }
    const map=new Map()
    for(const node of doc.nodes.filter(n=>n.extras?.layer==='Highway')){
      assert(!['matrix','rotation','scale','translation'].some(k=>k in node))
      const primitives=doc.meshes[node.mesh].primitives
      assert.equal(primitives.length,1)
      const p=primitives[0], g=new BufferGeometry()
      for(const [k,id] of Object.entries(p.attributes))
        g.setAttribute(({POSITION:'position',NORMAL:'normal',TEXCOORD_0:'uv'})[k],attr(id))
      g.setIndex(attr(p.indices))
      const o=new Mesh(g)
      o.name=node.name
      o.userData=node.extras
      map.set(o.name,o)
    }
    assert.deepEqual([...map.keys()].sort(),layers)
    return map
  } finally {closeSync(fd)}
}

function vertices(g) {
  const {position:p,normal:n,uv:t}=g.attributes
  return Array.from({length:p.count},(_,i)=>[p.getX(i),p.getY(i),p.getZ(i),
    n.getX(i),n.getY(i),n.getZ(i),t.getX(i),t.getY(i)])
}
function* triangles(g) {
  const v=vertices(g)
  for(let i=0;i<g.index.count;i+=3)yield [0,1,2].map(j=>v[g.index.getX(i+j)])
}
const side=(e,p)=>(p[0]-e.end[0])*e.far[0]-(p[2]+e.end[1])*e.far[1]
const at = a=>new Vector3(...a)
const cross = ([a,b,c])=>at(b).sub(at(a)).cross(at(c).sub(at(a)))
function verify(name,source,out) {
  const target=context.cartography[name]
  assert.equal(source.index.count/3,previous.cartography[name][0])
  assert.equal(out.index.count/3,target.after)
  const kept=new Set(), boundary=[], samples=[]
  for(const tri of triangles(source)){
    samples.push([(tri[0][0]+tri[1][0]+tri[2][0])/3,-(tri[0][2]+tri[1][2]+tri[2][2])/3])
    for(const e of ends){
      const d=tri.map(v=>side(e,v))
      if(Math.min(...d)>=0)kept.add(JSON.stringify(tri))
      for(let i=0;i<3;i++){
        const j=(i+1)%3
        if(d[i]*d[j]>=0)continue
        // Independent weighted edge evaluation, including UV and normals.
        const a=Math.abs(d[i]),b=Math.abs(d[j])
        boundary.push(tri[i].map((v,k)=>(v*b+tri[j][k]*a)/(a+b)))
      }
    }
  }
  assert.equal(kept.size,target.unchanged)
  const stats=ends.map(()=>({faces:0,maxGap:0}))
  for(const tri of triangles(out)){
    const retained=ends.findIndex(e=>tri.every(p=>side(e,p)>=0))
    assert(retained>=0,'Residual or straddling overlay')
    const n=cross(tri)
    assert(n.length()>1e-10 && n.dot(at(tri[0].slice(3)))>0,'Degenerate or flipped face')
    if(kept.delete(JSON.stringify(tri)))continue
    const record=stats[retained]
    record.faces++
    const onCut=tri.filter(p=>side(ends[retained],p)<.00007)
    assert(onCut.length>0,'Non-boundary triangle changed')
    for(const p of onCut){
      record.maxGap=Math.max(record.maxGap,side(ends[retained],p))
      assert(boundary.some(q=>at(p).distanceTo(at(q))<.00007 &&
        q.slice(3).every((value,k)=>Math.abs(value-p[k+3])<=Math.max(1,Math.abs(value))*1e-7)),
      'Attribute or position mismatch at cut')
    }
  }
  assert.equal(kept.size,0,'Uncut face missing')
  for(const [i,k] of ['A1','A2'].entries()){
    assert.equal(stats[i].faces,target.ends[k].newFaces)
    assert(Math.abs(stats[i].maxGap-target.ends[k].maxCutRoundingM)<1e-10,'Terminal mismatch')
  }
  console.log(name,source.index.count/3,'->',target.after,'triangles, unchanged',target.unchanged,stats)
  return samples
}

const objects=overlays()
const unrelated=new Mesh()
unrelated.name='B_1'
unrelated.userData.ranges={B_1:[0,3]}
objects.set(unrelated.name,unrelated)
const original=new Map([...objects].map(([k,o])=>[k,o.geometry]))
const before=footfall(objects,()=>null)
const mask=bridgeGround(objects)
assert.equal(mask.originals.size,objects.size)
for(const [k,m] of objects)assert.equal(m.geometry,original.get(k))
objects.get(layers[0]).visible=false
mask.set(true)
const after=footfall(mask.originals,()=>null)
assert(!objects.get(layers[0]).visible)
assert.equal(mask.originals.get(unrelated.name),unrelated)
assert.equal(unrelated.geometry,original.get(unrelated.name))
let disposed=0, hits=0
for(const k of layers){
  const clipped=objects.get(k).geometry
  assert.equal(mask.originals.get(k).geometry,original.get(k))
  for(const xy of verify(k,original.get(k),clipped)){
    const z=before(...xy)
    assert.equal(after(...xy),z,'Walking surface changed')
    if(z!=null)hits++
  }
  clipped.addEventListener('dispose',()=>disposed++)
  mask.set(false)
  assert.equal(objects.get(k).geometry,original.get(k))
  mask.set(true)
  assert.equal(objects.get(k).geometry,clipped)
}
assert(hits>0)
mask.dispose()
mask.dispose()
assert.equal(disposed,2)
for(const [k,m] of objects)assert.equal(m.geometry,original.get(k))
assert(!objects.get(layers[0]).visible)
console.log('Bridge overlay restoration and footfall passed',hits,'contacts, city SHA-256',manifest.sha256)
