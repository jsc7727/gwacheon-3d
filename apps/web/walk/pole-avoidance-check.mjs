// Exercise the actual worker on the original verified grid, without a browser.
// --all adds all 435 outward searches to the cached inward district sweep.
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {furniturePoles} from '../street-furniture.js'
import {avoidPoles} from './pole-avoidance.js'
import {crc32} from './grid.js'
import {visibleSegment} from './sightline.js'
import {roadSpans} from './road-spans.js'
import {createRouter} from './route.js'

const asset=name=>readFileSync(new URL('../../../packages/assets/'+name,import.meta.url))
const {starts,bounds}=JSON.parse(asset('walk.json'))
const stops=JSON.parse(asset('stops.json'))
const source=asset('walk-grid.bin')
const sha=bytes=>createHash('sha256').update(bytes).digest('hex')
const gridAsset={url:'memory:test',length:source.length,sha256:sha(source),crc32:crc32(source)}
const [west,south,east]=bounds,w=east-west
const grid=avoidPoles(source,bounds,furniturePoles)
const original=createRouter(source,bounds)
assert.equal(furniturePoles.length,3)
assert.equal(avoidPoles(source,bounds),source)
assert.notEqual(grid.buffer,source.buffer)
assert.throws(()=>avoidPoles(source,bounds,[[NaN,0,1]]))
let changes=0
for(let i=0;i<source.length;i++){
  if(source[i]===grid[i])continue
  assert.equal(grid[i],0)
  const x=west+i%w,y=south+Math.floor(i/w)
  assert(furniturePoles.some(([p,q,r])=>Math.hypot(p-Math.max(x,Math.min(x+1,p)),q-Math.max(y,Math.min(y+1,q)))<=r+.436))
  changes++
}
assert.equal(changes,11)
let received,requests=0,id=0,minimum=Infinity,routes=0
const fetch=globalThis.fetch
globalThis.fetch=async url=>{assert.equal(url,gridAsset.url);requests++;return new Response(source)}
globalThis.self={postMessage:v=>{received=v}}
async function check(start,goal,local=false){
  const data={start,goal,bounds,id:++id,gridAsset,extraPoles:furniturePoles}
  await self.onmessage({data})
  assert.equal(received.id,id)
  assert(!received.error,received.error)
  const line=received.points
  assert(line.length)
  assert.deepEqual(received.roads,roadSpans(line,grid,bounds))
  if(local){
    // Some 3 m probes land on pre-existing tree or kerb exclusions. They
    // must still snap to the very same open endpoints as the source grid.
    assert.deepEqual(line.at(-1),original(goal,goal)[0])
    assert.deepEqual(line[0],original(start,start)[0])
  }else{
    assert.deepEqual(line.at(-1),goal)
    assert(Math.hypot(start[0]-line[0][0],start[1]-line[0][1])<=Math.SQRT1_2+1e-6)
  }
  for(let i=1;i<line.length;i++){
    const a=line[i-1],b=line[i]
    assert(visibleSegment(a,b,grid,bounds))
    const dx=b[0]-a[0],dy=b[1]-a[1]
    for(const [x,y,r] of furniturePoles){
      const t=Math.max(0,Math.min(1,((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy)))
      const d=Math.hypot(a[0]+dx*t-x,a[1]+dy*t-y)
      assert(d>r+.08+.33+.025)
      minimum=Math.min(minimum,d)
    }
  }
  routes++
}
try{
  await import('./route-worker.js')
  for(const [x,y] of furniturePoles)for(const [dx,dy] of [[3,0],[0,3]]){
    const a=[x-dx,y-dy],b=[x+dx,y+dy]
    await check(a,b,true)
    await check(b,a,true)
  }
  const ids=Object.keys(stops)
  assert.equal(ids.length,435)
  for(const key of ids)await check(starts[key],stops.B_13192)
  if(process.argv.includes('--all'))for(const key of ids)await check(starts.B_13192,stops[key])
  assert.equal(requests,1)
  // A different set of poles must not inherit a route from this search.
  const [x,y]=furniturePoles[1]
  await self.onmessage({data:{start:[x-3,y],goal:[x+3,y],bounds,gridAsset,id:++id}})
  assert(received.points.length)
  assert.equal(requests,2)
  await check([x-3,y],[x+3,y],true)
  assert.equal(requests,3)
}finally{
  globalThis.fetch=fetch
  delete globalThis.self
}
assert.equal(sha(source),gridAsset.sha256)
assert.equal(sha(asset('walk-grid.bin')),gridAsset.sha256)
console.log('Web pole routing',{changes,district:routes-13,local:12,layoutReset:1,minimum,source:gridAsset.sha256})
