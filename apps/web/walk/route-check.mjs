import {smoothRoute,visibleSegment} from './sightline.js'
import {roadSpans,roadPieces} from './road-spans.js'
import './grid-check.mjs'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {createRouter} from './route.js'
import {simulation} from './simulation.js'
import {bridgeStart} from './bridge-start.js'

const asset=name=>readFileSync(new URL('../../../packages/assets/'+name,import.meta.url))
const walk=JSON.parse(asset('walk.json'))
const {starts,bounds}=walk
const stops=JSON.parse(asset('stops.json'))
const grid=asset('walk-grid.bin')
const [west,south,east,north]=bounds,width=east-west
const ids=Object.keys(stops)
assert.equal(ids.length,435)
assert.deepEqual(ids.slice().sort(),Object.keys(starts).sort())
assert.equal(grid.length,width*(north-south))
const index=([x,y])=>Math.floor(y-south)*width+Math.floor(x-west)
const point=i=>[i%width+west+.5,Math.floor(i/width)+south+.5]

// A separate four-neighbour flood ensures that all destinations belong to a
// single region even before using diagonal A* edges. The outer border is zero.
function flood(){
  for(let x=0;x<width;x++){
    assert.equal(grid[x],0)
    assert.equal(grid[grid.length-width+x],0)
  }
  for(let i=0;i<grid.length;i+=width){
    assert.equal(grid[i],0)
    assert.equal(grid[i+width-1],0)
  }
  const queue=new Int32Array(grid.length),visited=new Uint8Array(grid.length)
  const origin=index(stops.B_13192)
  assert.ok(grid[origin])
  queue[0]=origin
  visited[origin]=1
  let count=1
  const offsets=[1,-1,width,-width]
  for(let i=0;i<count;i++){
    for(const offset of offsets){
      const k=queue[i]+offset
      if(!visited[k]&&grid[k]){
        visited[k]=1
        queue[count++]=k
      }
    }
  }
  for(const key of ids){
    const target=index(stops[key])
    assert.equal(visited[target],1,key+' disconnected')
    assert.deepEqual(point(target),stops[key],key+' off centre')
  }
  let walkable=0
  for(const w of grid)if(w)walkable++
  assert.equal(count,walkable,'Detached walk cells')
  return count
}

// Expand every compressed straight run, validating each metre and both
// side cells at every diagonal movement. Return cost in 5/7 units.
function checkPath(path,cells,bounds){
  const [x0,y0,x1,y1]=bounds,w=x1-x0
  function open(x,y){return x>=0&&y>=0&&x<w&&y<y1-y0&&cells[y*w+x]}
  const local=([x,y])=>[x-x0-.5,y-y0-.5]
  assert.ok(path.length)
  let [x,y]=local(path[0])
  assert.ok(Number.isInteger(x)&&Number.isInteger(y)&&open(x,y))
  let cost=0
  for(let j=1;j<path.length;j++){
    const [a,b]=local(path[j])
    const dx=a-x,dy=b-y,sx=Math.sign(dx),sy=Math.sign(dy)
    assert.ok(Number.isInteger(a)&&Number.isInteger(b))
    assert.ok(dx||dy,'Zero-length segment')
    assert.ok(!dx||!dy||Math.abs(dx)===Math.abs(dy),'Segment cuts a turn')
    while(x!==a||y!==b){
      if(sx&&sy)assert.ok(open(x+sx,y)&&open(x,y+sy),'Diagonal crosses a corner')
      x+=sx
      y+=sy
      const cell=open(x,y)
      assert.ok(cell,'Blocked route cell')
      cost+=cell*(sx&&sy?7:5)
    }
  }
  return cost
}

// Independent Bellman-Ford reference. Non-uniform costs matter on the
// reverse search: walking into the next cell incurs that cell's weight.
function exactCosts(cells,n,goal){
  const result=new Array(cells.length).fill(Infinity)
  result[goal]=0
  const inc=[1,-1,n,-n,n+1,n-1,-n+1,-n-1]
  let changed=true
  while(changed){
    changed=false
    for(let k=0;k<cells.length;k++)if(cells[k]){
      for(const offset of inc){
        const next=k+offset
        if(!cells[next])continue
        const diagonal=Math.abs(offset)!==1&&Math.abs(offset)!==n
        if(diagonal&&(!cells[k+Math.sign(offset)*n]||!cells[k+offset-Math.sign(offset)*n]))continue
        const cost=result[next]+cells[next]*(diagonal?7:5)
        if(cost<result[k]){
          changed=true
          result[k]=cost
        }
      }
    }
  }
  return result
}
function referenceTest(roadWeight){
  const n=11,box=[0,0,n,n]
  const coord=i=>[i%n+.5,Math.floor(i/n)+.5]
  // Include disconnected cells, expensive roads, a narrow corridor and a blocked corner.
  const cells=Uint8Array.from([
    '###########',
    '#.#...#.H.#',
    '##..H.#.H.#',
    '#..H..#...#',
    '#.....##..#',
    '#..H...#H.#',
    '###...H#..#',
    '#..####...#',
    '#HHHHHHH#.#',
    '#.........#',
    '###########'
  ].join(''),c=>c==='#'?0:c==='H'?roadWeight:1)
  const route=createRouter(cells,box)
  const keys=Array.from(cells.keys()).filter(i=>cells[i])
  for(const last of keys){
    const expected=exactCosts(cells,n,last)
    for(const first of keys){
      const path=route(coord(first),coord(last))
      if(!Number.isFinite(expected[first]))assert.deepEqual(path,[])
      else{
        assert.deepEqual(path[0],coord(first))
        assert.deepEqual(path.at(-1),coord(last))
        assert.equal(checkPath(path,cells,box),expected[first])
      }
    }
  }
  assert.deepEqual(route([-1,1],coord(keys[0])),[])
  assert.deepEqual(route([NaN,0],coord(keys[0])),[])
  assert.throws(()=>createRouter(cells,[0,0,3,4]))
  return keys.length**2
}

// Arrival and spawning must be off the carriageway and expressway,
// including the legacy 12/32 weights and the current 48 road penalty.
assert.equal(new Set(ids.map(id=>index(stops[id]))).size,ids.length)
for(const id of ids){
  const [x,y]=starts[id], [u,v]=stops[id]
  assert.ok(Math.hypot(x-u,y-v)<=2.01,id+' too far from its own arrival point')
  for(const pos of [starts[id],stops[id]]){
    assert.ok(![0,12,32,48].includes(grid[index(pos)]),id+' appears in a traffic lane')
  }
}
const reachable=flood()
const referenceCases=[12,32,48,64].reduce((count,cost)=>count+referenceTest(cost),0)
const route=createRouter(grid,bounds)
let paths=0,furthest=0,snapped=0
const central='B_13192'
function verify(from,to){
  const start=starts[from]
  const path=route(start,stops[to])
  assert.ok(path.length,from+' to '+to)
  assert.deepEqual(path.at(-1),stops[to])
  const cells=route(start,stops[to],{allCells:true})
  assert.equal(checkPath(cells,grid,bounds),checkPath(path,grid,bounds))
  const line=smoothRoute(cells,grid,bounds)
  assert.deepEqual(line[0],path[0])
  assert.deepEqual(line.at(-1),path.at(-1))
  const spans=roadSpans(line,grid,bounds)
  const coloured=roadPieces(line,spans)
  const metres=p=>p.reduce((sum,[x,y],i)=>i?sum+Math.hypot(x-p[i-1][0],y-p[i-1][1]):sum,0)
  const marked=spans.reduce((length,[a,b])=>length+b-a,0)
  assert.ok(marked<=metres(line)+1e-7)
  assert.ok(Math.abs(marked-coloured.reduce((n,p)=>n+metres(p),0))<1e-7)
  for(const p of coloured)for(let i=1;i<p.length;i++){
    const u=p[i-1],v=p[i]
    if(Math.hypot(v[0]-u[0],v[1]-u[1])>1e-7){
      assert.equal(grid[index([(u[0]+v[0])/2,(u[1]+v[1])/2])],48,from+' incorrect road highlight')
    }
  }
  for(let i=1;i<line.length;i++)assert.ok(visibleSegment(line[i-1],line[i],grid,bounds),from+' route cut a wall')
  if(grid[index(start)])assert.deepEqual(path[0],point(index(start)))
  const snap=Math.hypot(path[0][0]-start[0],path[0][1]-start[1])
  furthest=Math.max(furthest,snap)
  assert.ok(snap<=Math.SQRT1_2+1e-6,from+' outside its navigable starting cell')
  paths++
}
for(const id of ids){
  verify(id,central)
  if(!grid[index(starts[id])])snapped++
}
assert.equal(snapped,0,'All generated starts must be reachable')
// The full sweep is opt-in; default validation remains fast in pnpm check.
const outward=process.argv.includes('--all')?ids:[
  'B_12307','B_12873','B_11211','B_12091','B_12095','B_12463','B_10879','B_11252',
  'B_494','B_13831','B_1952'
]
const t=performance.now()
for(const id of outward)verify(central,id)
console.log('Connected',reachable,'cells and',ids.length,'stops. Checked',paths,'district paths,',referenceCases,'reference pairs.')
console.log('Adjusted',snapped,'origin cells, maximum offset',furthest.toFixed(2),'m.')
console.log('Mean outbound route time',((performance.now()-t)/outward.length).toFixed(1),'ms.')
// Costs are integrated along the segment, with half of each end cell.
const lineGrid=Uint8Array.of(1,8,1,1,1,1,1,1,1),box=[0,0,3,3]
assert.ok(visibleSegment([.5,.5],[2.5,.5],lineGrid,box,8,9))
assert.ok(!visibleSegment([.5,.5],[2.5,.5],lineGrid,box,8,8.9))
assert.ok(!visibleSegment([.5,.5],[2.5,.5],lineGrid,box,7))
lineGrid[1]=0
assert.ok(!visibleSegment([.5,.5],[2.5,2.5],lineGrid,box))

// Exercise the live Rapier controller independently of the route grid. These
// three former flat footprints should remain solid even during a running jump.
// Each pair is in GIS metres, left to right along the targeted exterior wall.
const sim=await simulation(walk)
for(const [key,[ax,ay],[bx,by],minClearance,maxClearance] of [
  ['B_494',[108.671,439.705],[91.267,438.991],1.98,2.23], // top of the approach to the steps
  ['B_13831',[-95.621,423.107],[-92.21,432.656],.84,1.01],
  ['B_1952',[771.007,723.105],[760.928,721.415],.84,1.01] // between the lobby piers
]){
  sim.place(starts[key])
  assert.equal(sim.cameraDistance(4.55),4.55,key+' obstructed camera')
  let closest=Infinity
  for(let frame=0;frame<165;frame++){
    if(frame===119)assert.ok(sim.jump())
    sim.move(1/30,1,0,true)
    const {x,y}=sim.state
    const clearance=((x-ax)*(by-ay)-(y-ay)*(bx-ax))/Math.hypot(bx-ax,by-ay)
    closest=Math.min(closest,clearance)
  }
  assert.ok(sim.state.grounded && closest>=minClearance && closest<=maxClearance,
    key+' wrong approach clearance '+closest)
}
// These entries share the walking grid but are not building destinations.
const places=JSON.parse(readFileSync(new URL('../../../packages/gis/walk-places.json',import.meta.url)))
for(const [name,{start}] of Object.entries(places)){
  assert.deepEqual(start,walk.viewStarts[name])
  const path=route(start,stops[central])
  assert.deepEqual(path[0],point(index(start)),name+' disconnected')
  checkPath(path,grid,bounds)
  sim.place(start)
  assert.equal(sim.cameraDistance(4.55),4.55,name+' obstructed camera')
  for(let i=0;i<60;i++)sim.move(1/30,1,0,true)
  assert.ok(Math.hypot(sim.state.x-start[0],sim.state.y-start[1])>9,name+' blocked exit')
}
// This extra web viewpoint must neither replace a shared start nor open a
// new destination or route on the elevated deck.
assert(!Object.hasOwn(places,'bridge')&&!Object.hasOwn(stops,'bridge'))
{
  const {start}=bridgeStart
  assert.equal(grid[index(start)],1)
  assert.deepEqual(point(index(start)),start.slice(0,2))
  assert.equal(grid[index([-211.273,-203.32])],0,'J104 must remain blocked on the existing grid')
  for(const goal of ['B_13171','B_12675']){
    const path=route(start,stops[goal],{allCells:true})
    assert.deepEqual(path[0],start.slice(0,2))
    assert.deepEqual(path.at(-1),stops[goal])
    checkPath(path,grid,bounds)
    const line=smoothRoute(path,grid,bounds)
    for(let i=1;i<line.length;i++)assert.ok(visibleSegment(line[i-1],line[i],grid,bounds))
  }
  sim.place(start)
  assert.equal(sim.cameraDistance(4.55),4.55)
  assert.ok(sim.jump())
  for(let frame=0;frame<57;frame++){
    sim.move(1/30,1,0,false)
    assert.equal(grid[index([sim.state.x,sim.state.y])],1)
  }
  assert.ok(sim.state.grounded && sim.state.distance>3.4)
  console.log('J104 ground viewpoint, camera, jump and existing routes verified')
}
// A running jump must not penetrate either the circular bases or the
// channel-side railing. Rail targets are the midlines of the model strips.
const signals=walk.poles.filter(p=>p[2]===.28)
assert.ok(signals.length)
for(const [name,[x,y]] of Object.entries({
  J14:[-500.151,426.108],J27:[353.124,-127.517],
  galhyeon:[-332.2515,-584.11835],jebiul:[452.05578,-299.77707]
})){
  const mast=name.startsWith('J')
  if(mast)assert.ok(signals.some(p=>p[0]===x&&p[1]===y),name+' lost its signal base')
  const [a,b]=mast?[x-3,y]:places[name].start
  sim.place([a,b,Math.atan2(x-a,y-b)*180/Math.PI])
  assert.ok(sim.jump())
  let closest=Infinity
  for(let frame=0;frame<25;frame++){
    sim.move(1/30,1,0,true)
    closest=Math.min(closest,Math.hypot(sim.state.x-x,sim.state.y-y))
  }
  assert.ok(Math.abs(closest-(mast ? .715 : .505))<.045,name+' wrong clearance '+closest)
}
console.log('Tested scenic starts, both stream rails and signal mast collisions.')
sim.free()
console.log('Tested hall steps, 7ma-gil 25 shopfront and Schur 310 lobby collision.')
