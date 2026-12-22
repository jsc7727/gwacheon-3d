// Numerical checks only. Use the production grid decoder, packed map triangles
// and the walking controller without starting a browser or a renderer.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {readFileSync} from 'node:fs'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js'
import {packGrid} from '../walk-grid-plugin.mjs'
import {columns,columnRadius} from './bridge-columns.js'
import {bridgeStart} from './bridge-start.js'
import {createLanding} from './landing.js'
import {simulation} from './simulation.js'
import {footfall} from './surface.js'

function packed(grid){
  const {bytes,info}=packGrid(grid)
  return {...info,url:'data:application/octet-stream;base64,'+bytes.toString('base64')}
}
const empty={bounds:[0,0,65,65],walls:[[0,0,65,0,65,65,0,65,0,0]],
  channels:[],streets:[],paving:[],poles:[]}
const flat=()=>0
const cells=Buffer.alloc(65*65)
const centre=[32.5,32.5,0]
cells[32*65+63]=1
assert.equal((await createLanding(empty,flat,packed(cells)))(...centre),null)
cells[32*65+62]=1
assert.deepEqual((await createLanding(empty,flat,packed(cells)))(...centre),[62.5,32.5,0])
cells[32*65+34]=5
cells[32*65+36]=1
assert.deepEqual((await createLanding(empty,flat,packed(cells)))(...centre),[36.5,32.5,0])
// A more distant pavement can tie an earlier ring's open ground. The
// original stable sort favours the southern, then western, cell on a tie.
cells.fill(0)
cells[32*65+33]=5
cells[27*65+32]=1
assert.deepEqual((await createLanding(empty,flat,packed(cells)))(...centre),[32.5,27.5,0])
cells.fill(0)
cells[32*65+31]=cells[32*65+33]=1
assert.deepEqual((await createLanding(empty,flat,packed(cells)))(...centre),[31.5,32.5,0])
const open=packed(cells.fill(2))
const pole=await createLanding({...empty,poles:[[32,31.9,.12]]},flat,open)
assert.notDeepEqual(pole(32,32.46,0),[32,32.46,0],'Pole in adjacent strip')
assert.deepEqual(pole(32,32.48,0),[32,32.48,0])
for(const ground of [x=>.6*x,()=>NaN]){
  assert.equal((await createLanding(empty,ground,open))(...centre),null)
}
const court={...empty,walls:[[24,24,40,24,40,40,24,40,24,24],
  [30,30,35,30,35,35,30,35,30,30],...empty.walls]}
const inside=await createLanding(court,flat,open)
assert.deepEqual(inside(...centre),centre,'Courtyard should remain open')
assert.notEqual(inside(28,28,0)[0],28,'Wall interior')
assert.notEqual(inside(30.1,32,0)[0],30.1,'Capsule touches wall')
assert.notDeepEqual(inside(31,40.36,0),[31,40.36,0],'Wall contact across strip')
assert.deepEqual(inside(31,40.38,0),[31,40.38,0])
cells[31*65+31]=0
const corner=await createLanding(empty,flat,packed(cells))
assert.deepEqual(corner(32.2,32.2,0),centre,'Forbidden diagonal corner')
assert.deepEqual(corner(32.3,32.3,0),[32.3,32.3,0],'Outside the capsule')

const asset=name=>readFileSync(new URL('../../../packages/assets/'+name,import.meta.url))
const map=JSON.parse(asset('walk.json'))
const city=JSON.parse(asset('map.json'))
const grid=asset('walk-grid.bin')
const [west,south,east,north]=map.bounds
const cost=(x,y)=>grid[(Math.floor(y)-south)*(east-west)+Math.floor(x)-west]
async function geometry(){
  const b=asset('dist/city.glb')
  assert.equal(createHash('sha256').update(b).digest('hex'),JSON.parse(asset('dist/city.json')).sha256)
  const loader=new GLTFLoader().setMeshoptDecoder(MeshoptDecoder)
  const {scene}=await loader.parseAsync(b.buffer.slice(b.byteOffset,b.byteOffset+b.length),'')
  const objects=new Map()
  scene.traverse(o=>{if(o.isMesh)objects.set(o.name,o)})
  return objects
}
const objects=await geometry()
const ground=footfall(objects,()=>NaN)
const layer=(...names)=>footfall(new Map(names.map(n=>[n,objects.get(n)])),()=>NaN)
const asphalt=layer('Roads','RoadWidths')
const sidewalk=layer('Road_Paving')
const forbidden=layer('Road_Cross','Road_Yellow','Width_Cross','Highway_Cover','Highway_Alu',
  'Water','River_Riverbed','GardenGround_Riverbed','Road_Concrete')
const land=await createLanding(map,ground,packed(grid))
// Optional repeatable comparison against the pre-index city. Time only
// locating, excluding setup, decoding, physics and correctness checks.
if(process.argv.includes('--benchmark')){
  let seed=4141
  const random=()=>{
    seed=(Math.imul(1664525,seed)+1013904223)>>>0
    return seed/4294967296
  }
  const queries=[
    [-106.5,8.5,5.5],[-151.5,-93.5,0],[0,0,Math.PI],[-390,94.5,0],[-18,279,0],[0,32.33,0],
    [347.566,-91.945,0],[228.528,-350.034,0],[-366.886,-723.475,0],[674.5,623.5,0],
    ...[...Object.values(map.starts),...Object.values(map.viewStarts)].map(([x,y,h])=>[x,y,h*Math.PI/180]),
    ...Object.values(city.buildings).map(b=>[b.centroid[0]-city.origin[0],b.centroid[1]-city.origin[1],Math.PI]),
    ...[...columns,...map.poles].map(([x,y])=>[x,y,0]),
    ...Array.from({length:3000},()=>[west+random()*(east-west),south+random()*(north-south),random()*10-5])
  ]
  for(const q of queries)land(...q)
  const times=[]
  const results=queries.map(q=>{
    const t=performance.now()
    const value=land(...q)
    times.push(performance.now()-t)
    return value
  })
  // Golden output includes null results, exact positions and headings.
  const digest=createHash('sha256').update(JSON.stringify(results)).digest('hex')
  assert.equal(digest,'57c214c19e51ac6996130b6fb0eac0d04bb40d9f4a94bd50bcd6f853d3f178f1')
  times.sort((a,b)=>a-b)
  const percentile=q=>times[Math.floor(q*(times.length-1))]
  console.log('Cursor lookup ms',{queries:times.length,total:times.reduce((a,b)=>a+b,0),
    p50:percentile(.5),p95:percentile(.95),p99:percentile(.99),max:times.at(-1)})
}
for(const input of [[NaN,0,0],[0,Infinity,0],[0,0,NaN],[west-1,0,0],[0,north,0],[east,0,0]]){
  assert.equal(land(...input),null)
}
const sim=await simulation(map,ground)
sim.showBridge(true)
let checked=0,exact=0
function verify(x,y,angle){
  const q=land(x,y,angle)
  if(!q)return null
  const [e,n,h]=q
  const offset=Math.hypot(e-x,n-y)
  assert.ok(offset<=30&&h>=0&&h<360)
  assert.ok(cost(e,n)>=1&&cost(e,n)<=6)
  assert.ok(!Number.isFinite(forbidden(e,n)),q+' on an excluded surface')
  if(Number.isFinite(asphalt(e,n)))assert.ok(Number.isFinite(sidewalk(e,n)),q+' in traffic')
  for(const [a,b,r] of map.poles)assert.ok(Math.hypot(e-a,n-b)>=r+.435)
  for(const [a,b] of columns)assert.ok(Math.hypot(e-a,n-b)>=columnRadius+.435)
  sim.place(q)
  assert.ok(sim.state.grounded&&Number.isFinite(sim.state.z)&&sim.state.z===ground(e,n))
  assert.ok(Math.cos(angle-sim.state.heading)>1-1e-9)
  checked++
  if(!offset)exact++
  return q
}
try{
  const [x,y]=bridgeStart.start
  assert.deepEqual(verify(x+.06,y+.16,-Math.PI/2),[x+.06,y+.16,270])
  sim.move(.1,1,0,false)
  assert.ok(sim.state.x<x+.06&&sim.jump())
  for(let i=0;i<70;i++)sim.move(1/60,0,0,false)
  assert.ok(sim.state.grounded&&sim.state.z===ground(sim.state.x,sim.state.y))

  // Painted crossings are inexpensive in the route graph but not safe spawns.
  assert.equal(cost(347.566,-91.945),1)
  for(const [a,b] of [[347.566,-91.945],[228.528,-350.034],[-366.886,-723.475],[674.5,623.5]]){
    assert.ok(Number.isFinite(forbidden(a,b)))
    const [e,n]=verify(a,b,0)
    assert.ok(Math.hypot(e-a,n-b)>0)
  }
  for(const [a,b,h] of [...Object.values(map.starts),...Object.values(map.viewStarts)]){
    assert.ok(verify(a,b,h*Math.PI/180))
  }
  const count=checked
  for(const node of Object.values(city.buildings)){
    verify(node.centroid[0]-city.origin[0],node.centroid[1]-city.origin[1],Math.PI)
  }
  assert.ok(checked-count>400)
  for(const [a,b] of [...columns,...map.poles]){
    const q=verify(a,b,0)
    if(q)assert.ok(Math.hypot(a-q[0],b-q[1])>.435)
  }
  // A point on the Innosphere shell must land outside that building. Walking
  // back toward it contacts a closed Rapier barrier instead of going through.
  const [e,n]=verify(726.279,251.991,Math.PI)
  assert.ok(n>252&&cost(726.279,251.991)===0)
  for(let i=0;i<180;i++)sim.move(1/60,1,0,true)
  assert.ok(sim.state.y>251.991&&sim.state.y<n&&sim.state.distance<13)
}finally{sim.free()}
console.log('Cursor landing: packed city, cliffs, walls, roads, river, bridge, grid corners, jump and collision passed',{checked,exact})
