// Web-only collision regression. Read the isolated bridge audit and original
// navigation assets; no Blender process, browser or generated files needed.
import assert from 'node:assert/strict'
import {existsSync,readFileSync,readdirSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {columns,columnRadius,columnSource,residentRoutes} from './bridge-columns.js'
import {bridgeStart} from './bridge-start.js'
import {simulation} from './simulation.js'

const read=path=>readFileSync(new URL(path,import.meta.url))
const study=JSON.parse(read('../../blender/review-queue/infrastructure/galhyeon-whole/r1/inspection.json'))
const map=JSON.parse(read('../../../packages/assets/walk.json'))
const stops=JSON.parse(read('../../../packages/assets/stops.json'))
const grid=read('../../../packages/assets/walk-grid.bin')
assert.equal(study.sha256,columnSource)
const output=new URL('../dist/assets/',import.meta.url)
const names=existsSync(output)?readdirSync(output).filter(n=>/^bridge-[a-f0-9]{16}\.json$/.test(n)):[]
if(names.length){
  assert.equal(names.length,1,'Ambiguous bridge manifest')
  const bytes=readFileSync(new URL(names[0],output))
  const hash=createHash('sha256').update(bytes).digest('hex')
  assert.equal(names[0],'bridge-'+hash.slice(0,16)+'.json')
  assert.equal(JSON.parse(bytes).source.bridgeSHA256,columnSource,'Built bridge differs from collision data')
}else{
  // A standalone source check may run before the first Vite build.
  const {packBridge}=await import('../bridge-plugin.mjs')
  assert.equal((await packBridge()).manifest.source.bridgeSHA256,columnSource)
}
assert.equal(study.spanId,'A1-A2')
assert.deepEqual(study.origin,[198450,534750])
assert(study.estimate && study.notNavigable)
assert.equal(columns.length,24)
assert.deepEqual(columns,study.piers.map(p=>p.localXY))
for(const [i,p] of study.piers.entries()){
  assert.equal(p.part,'P'+(1+Math.floor(i/2))+(i%2?'_Right_Column':'_Left_Column'))
  assert.deepEqual(p.shaftRadiiM,[1.01,1.01])
  assert(p.inputOffsetM<=.00001)
  assert(Math.abs(p.baseAreaM2-32*columnRadius**2*Math.sin(Math.PI/32))<.0001)
  for(const [x,y] of columns.slice(0,i))assert(Math.hypot(x-p.localXY[0],y-p.localXY[1])>3)
}

function distance([x,y,a,b],[cx,cy]){
  const dx=a-x,dy=b-y
  const t=Math.max(0,Math.min(1,((cx-x)*dx+(cy-y)*dy)/(dx*dx+dy*dy)))
  return Math.hypot(cx-x-dx*t,cy-y-dy*t)
}
const p6=columns[10]
const routes=residentRoutes(map.lanes)
const original=map.lanes[136]
assert(distance(original,p6)<columnRadius)
assert.deepEqual(routes.map(r=>r.i),map.lanes.map((_,i)=>i).filter(i=>i!==136))
for(const {x,y,dx,dy,rate,i} of routes){
  const [a,b,c,d]=map.lanes[i]
  assert.deepEqual([x,y,dx,dy,rate],[a,b,c-a,d-b,1.03+.09*(i%6)])
  for(const centre of columns)assert(distance(map.lanes[i],centre)>=columnRadius+.8)
}
// Regression fixture: a long enough remnant stays on its original straight line.
const clipped=residentRoutes([[p6[0]-4,p6[1],p6[0]+22,p6[1]]])
assert.equal(clipped.length,1)
assert.equal(clipped[0].y,p6[1])
assert.equal(clipped[0].dy,0)
assert(Math.abs(clipped[0].x+clipped[0].dx-p6[0]-22)<1e-6)
assert(Math.abs(clipped[0].x-p6[0]-columnRadius-.80)<1e-6)

// Any valid smoothed route remains within open cells. Check the full 1 m
// squares, not just their centres. 24 m is wider than the nearest open cell.
const [west,south,east,north]=map.bounds
assert.equal(grid.length,(east-west)*(north-south))
let closest=Infinity
for(const [x,y] of columns){
  for(let i=Math.floor(x)-24;i<=Math.floor(x)+24;i++){
    for(let j=Math.floor(y)-24;j<=Math.floor(y)+24;j++){
      if(!grid[(j-south)*(east-west)+i-west])continue
      closest=Math.min(closest,Math.hypot(Math.max(0,i-x,x-i-1),Math.max(0,j-y,y-j-1)))
    }
  }
}
const clearance=columnRadius+.08+.33+.025
assert(closest>clearance && Number.isFinite(closest))
const sim=await simulation(map)
try{
  const places=[...Object.values(map.starts),...Object.values(stops).map(p=>[...p,0]),
    ...Object.values(map.viewStarts),bridgeStart.start]
  const cameras=()=>places.map(p=>{sim.place(p);return sim.cameraDistance(4.55)})
  const before=cameras()
  for(const enabled of [true,false,true]){
    sim.showBridge(enabled)
    assert.deepEqual(cameras(),before)
    for(const [x,y] of columns){
      sim.place([x,y-2.8,180])
      const expected=enabled?2.8-columnRadius-.08-.28:4.55
      assert(Math.abs(sim.cameraDistance(4.55)-expected)<.01)
      sim.place([x,y-2.8,0])
      assert(sim.jump())
      let gap=Infinity
      for(let frame=0;frame<90;frame++){
        sim.move(1/60,1,0,true)
        gap=Math.min(gap,Math.hypot(sim.state.x-x,sim.state.y-y))
      }
      assert(sim.state.grounded)
      if(enabled)assert(Math.abs(gap-clearance)<.005 && sim.state.y<y)
      else assert(gap<.05 && sim.state.y>y+columnRadius)
    }
  }
  // Network completion while standing inside a future column: no teleport
  // and no further penetration. Back out, then test the newly enabled wall.
  sim.showBridge(false)
  const [x,y]=p6
  sim.place([x,y-.7,0])
  sim.showBridge(true)
  sim.move(.07,1,0,true)
  assert.deepEqual([sim.state.x,sim.state.y],[x,y-.7])
  for(let i=0;i<20;i++)sim.move(1/30,-1,0,true)
  for(let i=0;i<20;i++)sim.move(1/30,1,0,true)
  assert(Math.abs(y-sim.state.y-clearance)<.005)
}finally{
  sim.free()
}
console.log('Bridge: 24 columns and late loading,',routes.length,'resident lanes; nearest open cell',
  closest.toFixed(3),'m from any shaft axis.')
