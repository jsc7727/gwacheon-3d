// Node-only verification of the detached r1 extension, including every
// exported vertex, triangle and moving lane between the four outer seams.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {createReadStream,readFileSync} from 'node:fs'
import {resolve} from 'node:path'

const root=new URL('../../',import.meta.url)
const infra='apps/blender/review-queue/infrastructure/'
const study=infra+'galhyeon-extensions/r1/'
const file=name=>new URL(name,root)
const json=name=>JSON.parse(readFileSync(file(name)))
const source=json(study+'geometry.json')
const report=json(study+'city/export.json')
const sections=json('packages/gis/galhyeon-extensions.json')
const traffic=json('packages/gis/galhyeon-traffic.json')
const glbFile=study+'city/Galhyeon-extensions.glb'
const glb=readFileSync(file(glbFile))
const hash=bytes=>createHash('sha256').update(bytes).digest('hex')
const inputs=new Map()
function addFile(path,sha){
  assert.match(sha,/^[a-f0-9]{64}$/)
  if(inputs.has(path))assert.equal(inputs.get(path),sha,path)
  inputs.set(path,sha)
}
addFile(study+'geometry.json',report.sourceSHA256)
addFile('apps/blender/galhyeon_extension_copy.py',report.codeSHA256)
addFile(study+'city/Galhyeon-extensions.blend',report.blendSHA256)
addFile('apps/blender/galhyeon_extensions.py',source.sources['galhyeon_extensions.py'])
addFile(infra+'galhyeon-approach/r1/geometry.json',source.sources['geometry.json'])
for(const name of ['galhyeon-extensions.json','galhyeon-approach-review.json']){
  addFile('packages/gis/'+name,source.sources[name])
}
for(const [path,sha] of Object.entries(sections.inputSHA256))addFile(path,sha)
for(const [path,sha] of Object.entries(traffic.inputs))addFile(path,sha)
for(const [path,expected] of inputs){
  const h=createHash('sha256')
  for await(const chunk of createReadStream(file(path)))h.update(chunk)
  assert.equal(h.digest('hex'),expected,path)
}
assert.equal(hash(glb),report.glbSHA256,glbFile)

const uint=i=>glb.readUInt32LE(i)
assert.equal(glb.toString('ascii',0,4),'glTF')
assert.equal(uint(4),2)
assert.equal(uint(8),glb.length)
assert.equal(uint(16),0x4e4f534a)
const bin=28+uint(12)
const doc=JSON.parse(glb.toString('utf8',20,bin-8))
assert.equal(uint(bin-4),0x004e4942)
assert.equal(bin+uint(bin-8),glb.length)
assert.equal(doc.buffers.length,1)
assert(!doc.buffers[0].uri&&doc.buffers[0].byteLength<=uint(bin-8))
assert.equal(doc.asset.version,'2.0')
assert.equal(doc.scenes.length,1)
const scene=doc.scenes[doc.scene]
const flags={estimate:true,applied:false,approved:false,navigable:false}
function checkFlags(obj,label){
  for(const [key,expected] of Object.entries(flags))assert.equal(obj[key],expected,label+' '+key)
}
for(const record of [source,report,scene.extras,sections]){
  assert.equal(record.crs,'EPSG:5186')
  assert.deepEqual(record.originEN??record.origin,[198450,534750])
  assert.equal(record.datumM,55)
  if(record!==sections)checkFlags(record,'header')
}
assert.equal(scene.extras.sourceSHA256,report.sourceSHA256)
assert.equal(source.axes,'east,north,up')
assert.equal(source.units,'m')
assert.equal(source.verifiedElevation,false)
assert.equal(source.verifiedRoadEdges,false)
assert(sections.estimate&&sections.notNavigable&&!sections.verifiedElevation)
assert.equal(source.parts.length,report.parts)
assert.equal(doc.nodes.length,report.parts)
assert.equal(doc.meshes.length,report.parts)
assert.deepEqual([...scene.nodes].sort((a,b)=>a-b),doc.nodes.map((_,i)=>i))
assert.deepEqual(doc.materials.map(m=>m.name).sort(),Object.keys(source.materials).sort())
for(const m of doc.materials){
  const [r,g,b,metal,roughness,alpha]=source.materials[m.name]
  const pbr=m.pbrMetallicRoughness
  assert.deepEqual(pbr.baseColorFactor,[r,g,b,alpha].map(Math.fround),m.name)
  assert.equal(pbr.metallicFactor,Math.fround(metal),m.name)
  assert.equal(pbr.roughnessFactor,Math.fround(roughness),m.name)
  assert.equal(m.alphaMode??'OPAQUE',alpha<1?'BLEND':'OPAQUE')
  assert.equal(m.doubleSided,true)
}

// This export is tightly packed with no auxiliary scene hierarchy. Refuse
// sparse, skinned or transformed replacements rather than ignoring a transform.
function attribute(id,xyz){
  const a=doc.accessors[id],v=doc.bufferViews[a.bufferView]
  assert.equal(v.buffer,0)
  assert.equal(a.type,xyz?'VEC3':'SCALAR')
  assert(xyz?a.componentType===5126:[5123,5125].includes(a.componentType))
  assert(!a.sparse&&!a.normalized&&!v.extensions)
  const Type=xyz?Float32Array:a.componentType===5123?Uint16Array:Uint32Array
  const width=xyz?3:1,bytes=Type.BYTES_PER_ELEMENT*width
  assert.equal(v.byteStride??bytes,bytes)
  assert((a.byteOffset??0)+a.count*bytes<=v.byteLength)
  assert((v.byteOffset??0)+v.byteLength<=doc.buffers[0].byteLength)
  return new Type(glb.buffer,glb.byteOffset+bin+(v.byteOffset??0)+(a.byteOffset??0),a.count*width)
}
function normal([a,b,c]){
  const u=b[0]-a[0],v=b[1]-a[1],w=b[2]-a[2]
  const x=c[0]-a[0],y=c[1]-a[1],z=c[2]-a[2]
  return [v*z-w*y,w*x-u*z,u*y-v*x]
}
const distance=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1],a[2]-b[2])
const pavement=new Map(),seen=new Set(),usedMeshes=new Set(),usedMaterials=new Set()
let vertices=0,triangles=0,maxError=0,minCos=1
for(const node of doc.nodes){
  const {partIndex,end,category}=node.extras
  const part=source.parts[partIndex],mesh=doc.meshes[node.mesh],name=node.name
  assert(Number.isInteger(partIndex)&&part&&!seen.has(partIndex),name+' part ID')
  assert(!usedMeshes.has(node.mesh))
  seen.add(partIndex)
  usedMeshes.add(node.mesh)
  assert.equal(name,part.name)
  assert.equal(mesh.name,name)
  assert(!node.rotation&&!node.matrix&&!node.scale&&!node.children&&node.skin===undefined)
  assert.equal(end,part.end)
  assert.equal(category,part.category)
  assert.equal(category,part.material.startsWith('Tunnel')?'canopy':'surface')
  checkFlags(node.extras,name)
  assert.equal(mesh.primitives.length,1)
  const [p]=mesh.primitives
  assert.equal(p.mode??4,4)
  assert.deepEqual(Object.keys(p.attributes),['POSITION'])
  assert(!p.targets&&!p.extensions)
  assert.equal(doc.materials[p.material].name,part.material)
  usedMaterials.add(p.material)
  const xyz=attribute(p.attributes.POSITION,true),indices=attribute(p.indices,false)
  assert.equal(xyz.length,part.vertices.length*3)
  assert.equal(indices.length,part.faces.length*3)
  const [x,y,z]=node.translation
  // Web GLB uses (east, up, -north). The Blender copy rebases each mesh
  // at its rounded mean in metres; undo that translation before comparing.
  const world=part.vertices.map((expected,i)=>{
    const q=[xyz[3*i]+x,-(xyz[3*i+2]+z),xyz[3*i+1]+y]
    const error=distance(q,expected)
    assert(error<.00005,name+' vertex '+i)
    maxError=Math.max(maxError,error)
    return q
  })
  const pivot=[x,-z,y]
  for(let j=0;j<3;j++){
    const avg=part.vertices.reduce((sum,row)=>sum+row[j],0)/part.vertices.length
    assert(Math.abs(avg-pivot[j])<=.00054,name+' pivot')
  }
  const road=part.material==='Asphalt'?[]:null
  for(const [i,face] of part.faces.entries()){
    const tri=face.map((v,j)=>{
      assert.equal(indices[3*i+j],v,name+' index '+(3*i+j))
      return world[v]
    })
    const a=normal(face.map(v=>part.vertices[v])),b=normal(tri)
    const cos=(a[0]*b[0]+a[1]*b[1]+a[2]*b[2])/(Math.hypot(...a)*Math.hypot(...b))
    assert(cos>.9999,name+' triangle '+i)
    minCos=Math.min(minCos,cos)
    if(road){
      assert(b[2]>0,name+' asphalt must face up')
      road.push(tri)
    }
  }
  if(road)pavement.set(end+part.side,road)
  vertices+=world.length
  triangles+=part.faces.length
}
assert.equal(usedMaterials.size,doc.materials.length)
assert.equal(triangles,report.triangles)
assert.equal(triangles,source.triangles)
assert.equal(pavement.size,4)
console.log('Galhyeon GLB', {parts:seen.size,vertices,triangles,materials:usedMaterials.size,
  maxErrorM:maxError,minNormalCosine:minCos,hashedFiles:inputs.size+1})

// Compare each lane endpoint and every quarter metre of interpolated travel
// against the GLB triangles on its own carriageway. Ignore the 13 spans and
// the first 25 m, which belong to the separate retained model.
function height(tris,[x,y]){
  for(const [a,b,c] of tris){
    const dx=x-a[0],dy=y-a[1]
    const u=b[0]-a[0],v=b[1]-a[1],s=c[0]-a[0],t=c[1]-a[1]
    const det=u*t-v*s
    const f=(dx*t-dy*s)/det,g=(dy*u-dx*v)/det
    if(Math.min(f,g,1-f-g)>=-.00006)return a[2]+(b[2]-a[2])*f+(c[2]-a[2])*g
  }
  return NaN
}
const pathFile=process.argv[2]==='--paths'?resolve(process.argv[3]):file('apps/web/galhyeon-car-paths.json')
const runtime=readFileSync(pathFile)
assert.equal(hash(runtime),traffic.sha256,'Unexpected traffic payload')
const {paths}=JSON.parse(runtime)
assert.equal(paths.length,6)
const lanes=new Set()
let probes=0,knots=0,maxKnot=0,maxBetween=0
for(const {id,direction,points,lane} of paths){
  assert(['Seongnam','Anyang'].includes(direction)&&[1,2,3].includes(lane))
  lanes.add(direction+lane)
  const side=direction==='Seongnam'?'Right':'Left'
  const sign=side==='Right'?1:-1
  for(const end of ['A1','A2']){
    const rows=sections.ends[end].sections
    const tris=pavement.get(end+side)
    const line=(end==='A1')===(sign>0)?points:points.slice().reverse()
    assert.equal(rows[0].s,25)
    function target(r){
      const t=r['median'+side+'M']+2.87+3.60*(lane-1)
      return [r.center[0]+sign*t*r.across[0],r.center[1]+sign*t*r.across[1],r.center[2]-.02*(t-.95)]
    }
    assert(distance(line[0],target(rows.at(-1)))<.00025,id+' outer cut')
    const seam=line.findIndex(p=>distance(p,target(rows[0]))<.00025)
    assert(seam>=rows.length-1,id+' missing seam')
    for(let i=0;i<=seam;i++){
      const p=line[i],q=line[i+1]
      const steps=i===seam?1:Math.ceil(distance(p,q)/.25)
      for(let j=0;j<steps;j++){
        const point=j===0?p:p.map((x,k)=>x+(q[k]-x)*(j/steps))
        const error=Math.abs(point[2]-height(tris,point))
        assert(error<(j===0?.00025:.02),id+' '+end+' sample '+i+'+'+j+' gap '+error)
        if(!j){knots++;maxKnot=Math.max(maxKnot,error)}
        else maxBetween=Math.max(maxBetween,error)
        probes++
      }
    }
  }
}
assert.equal(lanes.size,6)
console.log('Galhyeon extension traffic', {lanes:lanes.size,probes,knots,maxKnotM:maxKnot,maxBetweenM:maxBetween})
