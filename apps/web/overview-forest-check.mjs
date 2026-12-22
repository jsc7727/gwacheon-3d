// Independent check of the retained tree-cover pixels. No network, rendering,
// projection runtime or modifications to the map are required.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {openSync,closeSync,readSync,readFileSync,createReadStream} from 'node:fs'
import * as T from 'three'
import {outerCanopy} from './overview-forest.js'
import {footfall} from './walk/surface.js'

const gis=new URL('../../packages/gis/',import.meta.url)
const read=path=>readFileSync(new URL(path,gis))
const sha=b=>createHash('sha256').update(b).digest('hex')
const report=JSON.parse(read('overview-forest.json'))
assert.equal(report.crs,'EPSG:5186')
assert.deepEqual(report.origin,[198450,534750])
assert.equal(report.datumM,55)
assert.deepEqual(report.dates,['2021','2026-06-15','2026-10-08'])
assert.equal(report.samples,'source/overview-forest/windows.json')
const meta=read(report.samples)
assert.equal(sha(meta),report.samplesSha256)
const bands=new Map()
for(const [name,window] of Object.entries(JSON.parse(meta))){
  const raw=read('source/overview-forest/'+name)
  const [rows,cols]=window.shape,[dx,a,left,b,dy,top]=window.transform
  assert.equal(sha(raw),window.sha256,name)
  assert.deepEqual(window.window.slice(2),[cols,rows])
  assert.ok(dx>0&&dx===-dy&&a===0&&b===0,name+' must be north-up')
  const size={uint8:1,uint16:2}[window.dtype]
  assert.equal(raw.length,cols*rows*size)
  if(name==='worldcover.bin'){
    assert.equal(window.crs,'EPSG:4326')
    assert.equal(window.version,'ESA WorldCover 2021 v200')
    assert.equal(new URL(window.url).hostname,'esa-worldcover.s3.eu-central-1.amazonaws.com')
  }else{
    assert.equal(window.crs,'EPSG:32652')
    assert.equal(window['earthsearch:boa_offset_applied'],true)
    assert.equal(new URL(window.url).hostname,'sentinel-cogs.s3.us-west-2.amazonaws.com')
    assert.equal(dx,name.endsWith('-scl.bin')?20:10)
    assert.ok(report.dates.includes(window.date.slice(0,10)))
  }
  bands.set(name,([x,y])=>{
    const u=(x-left)/dx,v=(y-top)/dy
    assert(u>=0&&u<cols&&v>=0&&v<rows)
    if(window.crs==='EPSG:4326')assert(Math.abs(u%1-.5)<.00001&&Math.abs(v%1-.5)<.00001,'Expected WorldCover cell centre')
    return raw.readUIntLE(size*(Math.floor(v)*cols+Math.floor(u)),size)
  })
}
assert.equal(bands.size,7)

// PROJ control grid at EPSG:5186 origin + [-900,0,900] m along each axis,
// always_xy, rows south to north. Quadratic interpolation on this extent
// agrees with pyproj within 0.00001 m at the retained sample positions.
const geo=[
  [[126.97232842964162,37.40400167502856],[126.98249349574402,37.404003617030234],[126.99265856260226,37.40400468513123]],
  [[126.97232544696912,37.41211085568873],[126.98249160874688,37.412112798256516],[126.9926577712808,37.412113866668875]],
  [[126.97232246310139,37.42022002519829],[126.98248972099361,37.4202219683323],[126.99265697964228,37.42022303705608]]
]
const utm=[
  [[320534.85253227,4141620.53587534],[321434.64535941,4141601.44926469],[322334.43465708,4141582.36280514]],
  [[320553.94098328,4142520.33039149],[321453.73365911,4142501.24025155],[322353.52280587,4142482.15026274]],
  [[320573.03296338,4143420.12475612],[321472.82548790,4143401.03108730],[322372.61448372,4143381.93756961]]
]
const weights=t=>[t*(t-1)/2,1-t*t,t*(t+1)/2]
function project(grid,e,n){
  const a=weights(e/900),b=weights(n/900)
  return [0,1].map(axis=>grid.reduce((sum,row,j)=>
    sum+b[j]*row.reduce((v,pt,i)=>v+a[i]*pt[axis],0),0))
}
function ndvi(scene,p){
  const band=key=>bands.get(scene+'-'+key+'.bin')(p)
  const red=band('red'),nir=band('nir')
  assert(red>0&&nir>0&&band('scl')===4)
  return (nir-red)/(nir+red)
}

const master=new URL('../assets/Gwacheon.glb',gis)
const hash=createHash('sha256')
for await(const chunk of createReadStream(master))hash.update(chunk)
assert.equal(hash.digest('hex'),report.masterSha256)
function readGround(){
  const fd=openSync(master,'r')
  try{
    function bytes(start,n){
      const b=Buffer.alloc(n)
      assert.equal(readSync(fd,b,0,n,start),n)
      return b
    }
    const len=bytes(12,4).readUInt32LE(),doc=JSON.parse(bytes(20,len))
    const node=doc.nodes.find(o=>o.name==='Ground')
    assert(!node.matrix&&!node.rotation&&!node.translation&&!node.scale)
    const [p]=doc.meshes[node.mesh].primitives
    function attr(id){
      const a=doc.accessors[id],v=doc.bufferViews[a.bufferView]
      const Type={5123:Uint16Array,5125:Uint32Array,5126:Float32Array}[a.componentType]
      const width={VEC3:3,SCALAR:1}[a.type],stride=width*Type.BYTES_PER_ELEMENT
      assert.equal(v.byteStride??stride,stride)
      const raw=bytes(28+len+(v.byteOffset??0)+(a.byteOffset??0),stride*a.count)
      return new T.BufferAttribute(new Type(raw.buffer,raw.byteOffset,a.count*width),width)
    }
    return new T.Mesh(new T.BufferGeometry().setIndex(attr(p.indices)).setAttribute('position',attr(p.attributes.POSITION)))
  }finally{closeSync(fd)}
}

const terrain=read('generated/terrain.json')
assert.equal(sha(terrain),report.terrainSha256)
const {grid,step,origin,meta:grade}=JSON.parse(terrain)
assert.equal(grade.datumM,report.datumM)
const ground=readGround(),objects=new Map([['Ground',ground]])
const gradeOffset=JSON.parse(read('generated/meshes.json')).find(m=>m.name==='Ground').vertices[0][2]
const elevation=footfall(objects,()=>NaN)
const raw=readFileSync(new URL('./overview-forest.bin',import.meta.url))
assert.equal(report.output,'overview-forest.bin')
assert.equal(sha(raw),report.sha256)
assert.equal(raw.length,16*report.shown)
const data=Float32Array.from({length:raw.length/4},(_,i)=>raw.readFloatLE(i*4))
assert(data.every(Number.isFinite))
const mesh=outerCanopy(data)
assert.equal(sha(data),report.sha256)
assert.equal(mesh.count,report.shown)
assert(mesh.isInstancedMesh&&mesh.instanceColor.array.every(Number.isFinite))
const hits=[]
mesh.raycast(new T.Raycaster(),hits)
assert.deepEqual(hits,[])
const m=new T.Matrix4(),s=new T.Vector3(),sites=new Set()
let maxGLB=0,maxGrid=0
for(let i=0;i<mesh.count;i++){
  const [e,n,z,minimum]=data.subarray(4*i,4*i+4)
  assert(Math.abs(e)<860&&n>-810&&n<760)
  sites.add(e+','+n)
  assert.equal(bands.get('worldcover.bin')(project(geo,e,n)),10)
  const p=project(utm,e,n)
  const value=Math.min(ndvi('S2C_52SCG_20260615_0_L2A',p),ndvi('S2B_52SCG_20261008_0_L2A',p))
  assert(value>.55)
  assert.equal(minimum,Math.fround(value))
  // Terrain rows increase northwards. The diagonal joins SW and NE.
  const u=(e-origin[0])/step,v=(n-origin[1])/step
  const c=Math.floor(u),r=Math.floor(v),x=u-c,y=v-r
  const h=grid[r][c]*(1-Math.max(x,y))+grid[r+1][c+1]*Math.min(x,y)+
    (x>y?grid[r][c+1]*(x-y):grid[r+1][c]*(y-x))
  maxGrid=Math.max(maxGrid,Math.abs(z-h))
  maxGLB=Math.max(maxGLB,Math.abs(elevation(e,n)-gradeOffset-z))
  mesh.getMatrixAt(i,m)
  assert.equal(m.elements[12],e)
  assert.equal(m.elements[14],-n)
  assert(Math.abs(m.elements[13]-z+.18)<.00001)
  s.setFromMatrixScale(m)
  assert(m.determinant()>0&&s.x<7&&s.z<7&&Math.abs(s.x-s.z)<.00001&&s.y>0&&s.y<20)
}
assert.equal(sites.size,mesh.count)
assert(maxGrid<.0001&&maxGLB<.0001,'Height disagreement '+JSON.stringify({maxGrid,maxGLB}))
// Adding this display layer must not modify the surface used for walking.
objects.set(mesh.name,mesh)
const withTrees=footfall(objects,()=>NaN)
for(let j=0;j<data.length;j+=4)assert.equal(withTrees(data[j],data[j+1]),elevation(data[j],data[j+1]))
console.log('Peripheral woodland:',{windows:bands.size,bytes:raw.length,sites:mesh.count,maxGrid,maxGLB})
