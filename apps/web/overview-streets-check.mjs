// Node checks only. Read original GLB names and image bytes without rendering.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {openSync,readSync,closeSync,readFileSync} from 'node:fs'
import {inflateSync} from 'node:zlib'
import * as T from 'three'
import {streetMaterial} from './overview-streets.js'

const read=path=>readFileSync(new URL(path,import.meta.url))
const sha=b=>createHash('sha256').update(b).digest('hex')
const report=JSON.parse(read('../../packages/gis/overview-streets.json'))
const png=read('./overview-streets.png')
assert.equal(sha(png),report.output.sha256)
assert.ok(png.length<=500000)
assert.equal(png.readUInt32BE(16),2048)
assert.equal(png.readUInt32BE(20),2048)
assert.deepEqual([...png.subarray(24,29)],[8,2,0,0,0])
assert.equal(png.toString('ascii',37,41),'IDAT')
const rows=inflateSync(png.subarray(41,41+png.readUInt32BE(33)))
const pitch=2048*3
assert.equal(rows.length,2048*(pitch+1))
const raw=Buffer.alloc(2048*pitch)
for(let y=0;y<2048;y++){
  const pos=y*(pitch+1)
  assert.equal(rows[pos],0)
  rows.copy(raw,y*pitch,pos+1,pos+1+pitch)
}
assert.equal(sha(raw),report.output.pixelSha256)
const counts={R:0,G:0,B:0}
for(let i=0;i<raw.length;i+=3){
  if(raw[i])counts.R++
  if(raw[i+1])counts.G++
  if(raw[i+2])counts.B++
  if((raw[i]&&raw[i+1])||(raw[i+2]&&(raw[i+2]!==255||!raw[i])))assert.fail('Street mask overlap at '+i/3)
}
assert.deepEqual(counts,report.checks.channelPixels)
assert.equal(report.counts.includedCrossingIds.length,15)
assert.deepEqual(report.counts.excludedAtOverpass,[100092])
const review=report.eightGilReview
assert.deepEqual(review.heldCrossings.map(s=>s.id),[100311,100080,100095])
assert.deepEqual(review.heldCrossings.map(s=>s.bars),[9,7,6])
assert.ok(review.heldCrossings.every(s=>s.nearestStreetEdgeM>4))
assert.equal(review.retainedEstimatedYellowJ27,4)
assert.equal(review.heldStopBarsFor100080.length,2)
assert.deepEqual(review.retainedTrees.map(t=>t.id),[105547,105613])
assert.ok(review.retainedTrees.every(t=>t.outsideCarriagewayM>0&&t.insideRoadM>0))
// Municipal crossing 100096, a protected motorway crossing and a pavement.
function at(e,n){
  const i=Math.floor(534750+1024-n)*pitch+3*Math.floor(e-198450+1024)
  return [...raw.subarray(i,i+3)]
}
assert.equal(at(198871.75,534770.72)[2],255)
assert.deepEqual(at(198220,534577),[0,0,0])
assert.ok(at(198912.5,535423.5)[1]>200)
assert.deepEqual(at(198435.5,534916.5),[255,0,0])
for(const {boundsLocal:[l,b,r,t]} of review.heldCrossings){
  for(let y=b+.5;y<t;y++)for(let x=l+.5;x<r;x++)assert.equal(at(198450+x,534750+y)[2],0)
}

function readScene(){
  const fd=openSync(new URL('../../packages/assets/Gwacheon.glb',import.meta.url),'r')
  try{
    const header=Buffer.alloc(20)
    readSync(fd,header)
    const bytes=Buffer.alloc(header.readUInt32LE(12))
    assert.equal(readSync(fd,bytes),bytes.length)
    return JSON.parse(bytes)
  }finally{closeSync(fd)}
}
const doc=readScene()
const chosen=doc.nodes.filter(n=>/^(Roads$|RoadWidths$|Road_|Width_|Garden_Walk$)/.test(n.name))
assert.equal(chosen.length,16)
const variants=new Map()
let loads=0,redraws=0
const redraw=()=>redraws++
const orig=T.TextureLoader.prototype.load
const tex=new T.Texture()
T.TextureLoader.prototype.load=function(url,notify){
  loads++
  assert.match(url,/\/overview-streets\.png$/)
  notify(tex)
  return tex
}
try{
  for(const node of chosen){
    const [prim]=doc.meshes[node.mesh].primitives
    const m=new T.MeshStandardMaterial()
    m.name=doc.materials[prim.material].name
    m.map=new T.Texture()
    m.roughnessMap=new T.Texture()
    m.normalMap=new T.Texture()
    const key='original-'+m.name
    m.customProgramCacheKey=()=>key
    const hook=m.onBeforeCompile=shader=>{
      shader.fragmentShader=shader.fragmentShader.replace('#include <map_fragment>','// PBR retained')
    }
    const mesh={name:node.name,material:m,userData:node.extras||{}}
    const copy=streetMaterial(mesh,redraw)
    assert.ok(copy&&copy!==m)
    assert.equal(streetMaterial(mesh,redraw),copy)
    assert.equal(streetMaterial({...mesh,userData:{buildingId:'B_12873'}},redraw),null)
    for(const name of ['GardenGround_Paving','Highway_Cover','Building_Frame','River_Curb']){
      assert.equal(streetMaterial({...mesh,name},redraw),null)
    }
    for(const k of ['map','normalMap','roughnessMap'])assert.equal(copy[k],m[k])
    assert.equal(m.onBeforeCompile,hook)
    assert.equal(m.customProgramCacheKey(),key)
    const shader={fragmentShader:T.ShaderLib.standard.fragmentShader,uniforms:{}}
    copy.onBeforeCompile(shader)
    const src=shader.fragmentShader
    assert.equal(shader.uniforms.streetEdges.value,tex)
    assert.equal(tex.colorSpace,T.NoColorSpace)
    assert.ok(src.includes('// PBR retained')&&src.includes('#include <roughnessmap_fragment>'))
    assert.ok(src.includes('#include <normal_fragment_maps>')&&!src.includes('undefined'))
    assert.equal(src.includes('texture2D(streetEdges'),node.name!=='Garden_Walk')
    const clips=m.name==='Cross'?review.heldCrossings:m.name==='Frame'?review.heldStopBarsFor100080:[]
    assert.equal(src.match(/\bdiscard;/g)?.length??0,clips.length)
    for(const {boundsLocal:[l,b,r,t]} of clips){
      assert.ok(src.includes(`if(p.x>${l}. && p.y>${b}. && p.x<${r}. && p.y<${t}.) discard;`))
    }
    const cache=copy.customProgramCacheKey()
    assert.notEqual(cache,key)
    if(variants.has(cache))assert.equal(src,variants.get(cache))
    variants.set(cache,src)
  }
  assert.equal(loads,1)
  assert.equal(redraws,1)
}finally{T.TextureLoader.prototype.load=orig}
console.log('Overview streets',chosen.length,'nodes,',variants.size,'material variants, mask pixels',counts)
