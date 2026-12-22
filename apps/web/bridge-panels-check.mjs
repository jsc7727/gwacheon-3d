// Node-only render-call probe. Use the material table and the original panel
// inventory in the archived viewer without loading a GPU or rebuilding assets.
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import * as T from 'three'
import {bridgePanels} from './bridge-panels.js'

const html=readFileSync(new URL('./public/galhyeon.html',import.meta.url),'utf8')
const {materials,chunks}=JSON.parse(html.match(/<script id="config" type="application\/json">([^<]+)<\/script>/)[1])
const bridge=new T.Group(),base=new T.Group(),extension=new T.Group(),off=new T.Group()
bridge.position.set(7,3,4)
extension.position.set(21,6,0)
bridge.add(base,extension,off)
off.visible=false
const panes=[],roofs=[],opaque=[]
function add(parent,category,name,rgba){
  const m=new T.MeshStandardMaterial({
    color:new T.Color(...rgba.slice(0,3)),opacity:rgba[3],transparent:rgba[3]<1,
    flatShading:true,side:T.DoubleSide,depthWrite:rgba[3]===1
  })
  m.name=name
  const mesh=new T.Mesh(new T.BoxGeometry(),m)
  mesh.userData.category=category
  parent.add(mesh)
  if(rgba[3]===1)opaque.push(mesh)
  else if(rgba[3]>.5)roofs.push(mesh)
  else panes.push(mesh)
  return mesh
}
let triangles=0
for(const chunk of chunks){
  for(const [category,mat,fine,n,count] of chunk.parts){
    const rgba=materials[mat].rgba
    if(rgba[3]===1)continue
    assert.equal(fine,false)
    const mesh=add(base,category,'Galhyeon_'+mat,rgba)
    mesh.userData.zone=chunk.id
    triangles+=count/3
  }
}
assert.equal(triangles,224160)
assert.equal(panes.length,15)
assert.equal(roofs.length,15)
const top=add(extension,'canopy','TunnelPanel',[.865,.891,.91,.6])
add(extension,'canopy','TunnelGlass',[.4,.64,.69,.26])
add(base,'Deck','Galhyeon_94',[.25,.238,.223,1])
add(extension,'canopy','Frame',[.25,.238,.223,1])
const excluded=add(off,'canopy','TunnelGlass',[.4,.64,.69,.26])
const invisible=add(base,'Deck','Galhyeon_14',[.86,.89,.91,.6])
invisible.visible=false
const other=add(base,'Pier','Galhyeon_14',[.86,.89,.91,.6])
const candidates=[...panes,...roofs].filter(m=>![excluded,invisible,other].includes(m))
const original=candidates.map(m=>[m,m.parent,m.material,m.geometry,m.material.color.clone(),m.material.opacity])
const camera=new T.OrthographicCamera()
let passes=0,overlay
const renderer={autoClear:true,shadowMap:Object.freeze({enabled:true,autoUpdate:false,needsUpdate:true}),
  render(scene,cam){
    assert.equal(cam,camera)
    assert.equal(this.autoClear,false)
    assert.equal(scene.background,null)
    scene.updateMatrixWorld()
    passes++
    overlay=new Map()
    scene.traverseVisible(o=>{
      assert(!o.castShadow)
      if(!o.isMesh)return
      assert(o.material.transparent&&o.material.depthTest&&!o.material.depthWrite)
      assert(!overlay.has(o.geometry))
      overlay.set(o.geometry,o)
    })
  }}
const panels=bridgePanels()
function check(showRoof,climate){
  panels.prepare(bridge,showRoof,climate)
  assert(candidates.every(o=>!o.visible))
  assert(opaque.every(o=>o.visible))
  assert(other.visible&&excluded.visible&&!invisible.visible)
  panels.restore()
  for(const [o,parent,m,g,c,opacity] of original){
    assert(o.visible)
    assert.equal(o.parent,parent)
    assert.equal(o.material,m)
    assert.equal(o.geometry,g)
    assert(m.color.equals(c))
    assert.equal(m.opacity,opacity)
  }
  panels.render(renderer,camera)
  assert.equal(renderer.autoClear,true)
  assert.equal(overlay.size,showRoof?32:16)
  for(const o of candidates){
    if(!showRoof&&roofs.includes(o)){assert(!overlay.has(o.geometry));continue}
    const copy=overlay.get(o.geometry)
    assert.notEqual(copy,o)
    assert.notEqual(copy.material,o.material)
    assert.equal(copy.material.opacity,o.material.opacity)
    assert(copy.matrixWorld.equals(o.matrixWorld))
    if(o.parent===base)assert.equal(copy.material.side,T.FrontSide)
  }
}
check(true,{state:{hour:13,season:1}})
const day=overlay.get(top.geometry)
assert(day.material.color.equals(top.material.color))
const sun=day.parent.parent.children.find(o=>o.isDirectionalLight)
const noon=sun.intensity
check(false,{state:{hour:22,season:2}})
assert(sun.intensity<noon)
check(true,{state:{hour:13,season:3}})
assert.equal(overlay.get(top.geometry),day)
assert(!day.material.color.equals(top.material.color))
assert.equal(passes,3)
assert.throws(()=>panels.render({get autoClear(){return renderer.autoClear},set autoClear(a){renderer.autoClear=a},
  render(){throw Error('GPU unavailable')}},camera),/GPU unavailable/)
assert.equal(renderer.autoClear,true)
bridge.visible=false
panels.render(renderer,camera)
panels.prepare(bridge,true)
panels.restore()
bridge.visible=true
panels.render(renderer,camera)
panels.prepare(null,true)
panels.restore()
panels.render(renderer,camera)
assert.equal(passes,3)
assert(candidates.every(o=>o.visible))
console.log('Bridge transparent pass:',triangles,'original triangles, roof toggle, extension, depth, restoration and lighting checked')
