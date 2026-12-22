// Node-only. Directly recheck the municipal crossing geometry and walkable
// shoulders, then simulate the actual vehicle queues at each controlled lane.
import assert from 'node:assert/strict'
import {readFileSync,openSync,closeSync,readSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {unzipSync} from 'fflate'
import {BufferGeometry,BufferAttribute,Mesh} from 'three'
import {signalState} from '../traffic-cycle.js'
import {vehicleSchedule} from '../traffic-vehicles.js'
import {routes,positionAt} from '../overview-motion.js'
import {crossingRoutes,crossingPosition} from './crossings.js'
import {footfall} from '../walk/surface.js'
import commutes from '../commute-paths.json' with {type:'json'}
import signals from '../traffic-signals.json' with {type:'json'}

const base=new URL('../../../packages/',import.meta.url)
const read=path=>readFileSync(new URL(path,base))
const report=JSON.parse(read('gis/traffic-signals.json'))
const archive=read('gis/source/15129910.zip')
assert.equal(createHash('sha256').update(archive).digest('hex'),report.sources['15129910'].sha256)
const files=Object.entries(unzipSync(archive))
const part=ext=>Buffer.from(files.find(([name])=>name.endsWith('TRL_PDCR_AS.'+ext))[1])
const dbf=part('DBF'),shx=part('SHX'),shp=part('SHP')
assert.equal(dbf.toString('ascii',64,71),'FTR_IDN')
const rows=new Map()
for(let i=0;i<dbf.readUInt32LE(4);i++){
  const row=dbf.readUInt16LE(8)+i*dbf.readUInt16LE(10)+1+dbf[48]
  const id=Number.parseInt(dbf.toString('ascii',row,row+dbf[80]),10)
  const begin=2*shx.readUInt32BE(100+i*8)+8
  if(![100419,100308].includes(id))continue
  assert.equal(shp.readUInt32LE(begin),5)
  assert.equal(shp.readUInt32LE(begin+36),1)
  assert.equal(shp.readUInt32LE(begin+40),5)
  const points=begin+48
  rows.set(id,Array.from({length:4},(_,j)=>[shp.readDoubleLE(points+j*16)-198450,
    shp.readDoubleLE(points+j*16+8)-534750]))
}
assert.equal(rows.size,2)
const walk=JSON.parse(read('assets/walk.json'))
const grid=read('assets/walk-grid.bin')
const [west,south,east]=walk.bounds
const models=new Map()
const fd=openSync(new URL('assets/Gwacheon.glb',base),'r')
try{
  function bytes(start,n){
    const b=Buffer.alloc(n)
    assert.equal(readSync(fd,b,0,n,start),n)
    return b
  }
  const size=bytes(0,20).readUInt32LE(12),glb=JSON.parse(bytes(20,size))
  function attr(id){
    const a=glb.accessors[id],b=glb.bufferViews[a.bufferView]
    const Type={5126:Float32Array,5123:Uint16Array,5125:Uint32Array}[a.componentType]
    const width=a.type==='VEC3'?3:1
    assert.equal(b.byteStride??width*Type.BYTES_PER_ELEMENT,width*Type.BYTES_PER_ELEMENT)
    const data=bytes(28+size+(a.byteOffset??0)+(b.byteOffset??0),width*a.count*Type.BYTES_PER_ELEMENT)
    return new BufferAttribute(new Type(data.buffer,data.byteOffset,width*a.count),width)
  }
  for(const n of glb.nodes){
    if(!['Ground','Roads','RoadWidths','Park','Forest','Water'].includes(n.name)&&
       !['Road','Width','GardenGround','Garden','River'].includes(n.extras?.layer))continue
    const p=glb.meshes[n.mesh].primitives[0]
    const g=new BufferGeometry().setIndex(attr(p.indices)).setAttribute('position',attr(p.attributes.POSITION))
    const m=new Mesh(g)
    m.position.fromArray(n.translation??[0,0,0])
    m.userData=n.extras??{}
    models.set(n.name,m)
  }
}finally{closeSync(fd)}
const height=footfall(models,()=>NaN)
const paved=footfall(new Map([['Road_Paving',models.get('Road_Paving')]]),()=>NaN)
const paint=footfall(new Map([['Road_Cross',models.get('Road_Cross')]]),()=>NaN)
const all=routes(),first=all.filter(r=>!r.car).length,cross=crossingRoutes(first)
assert.equal(cross.length,4)
let maxGap=0
for(const r of cross){
  const {registryId:id,junction}=r.path
  const source=rows.get(id)
  // Polygon clipping may cyclically permute the original first corner.
  assert(source.some((p,start)=>r.site.ring.every(([x,y],k)=>{
    const [u,v]=source[(k+start)%4]
    return Math.hypot(x-u,y-v)<.0001
  })))
  const controls=report.accepted.filter(a=>a.officialCrossing===id)
  assert.deepEqual(controls.map(s=>s.path).sort(),[...r.site.lanes].sort())
  assert(controls.every(a=>a.junction===junction&&a.control==='municipalWalk'))
  assert(signals.heads.some(h=>h.junction===junction&&h.type==='pedestrian'&&h.phase===-1))
  for(const [x,y] of [r.nodes[0],r.nodes.at(-1)]){
    for(const dx of [-.55,0,.55])for(const dy of [-.55,0,.55])assert(Number.isFinite(paved(x+dx,y+dy)))
  }
  let stripes=0
  for(let k=0;k<=2048;k++){
    const p=positionAt(r,r.span*k/2048,{})
    const x=p.x,y=-p.z
    assert(grid[Math.floor(x-west)+(east-west)*Math.floor(y-south)]>0)
    const ground=height(x,y)
    maxGap=Math.max(maxGap,Math.abs(ground-p.y+.014))
    if(Number.isFinite(paint(x,y)))stripes++
  }
  assert(stripes>700)
}
assert(maxGap<.055,'Surface mismatch '+maxGap)

// A green indication alone must not launch a walker. A long vehicle still
// clearing the paint, a missing stop association, and a late green entry
// should all keep the person at the kerb.
for(const r of crossingRoutes(first)){
  const sim=vehicleSchedule(all,commutes,signals,signalState)
  const lanes=r.site.lanes.map(id=>sim.legs.get(id))
  for(const lane of lanes)lane.cars.length=0
  const target=lanes.find(l=>l.lights.some(s=>s.junction===r.site.junction))
  const stop=target.lights.find(s=>s.junction===r.site.junction)
  const at=signalState(0,r.site.junction,-1).nextGreen+r.delay+.25
  assert.equal(signalState(at,r.site.junction,-1).walk,'green')
  const expected=r.reverse?r.span:0
  target.cars.push({d:stop.clear+2,half:5.25})
  assert.equal(crossingPosition(r,at,sim,{}),expected)
  assert.equal(r.started,null)
  target.cars.length=0
  const saved=target.lights
  target.lights=[]
  crossingPosition(r,at,sim,{})
  assert.equal(r.started,null)
  target.lights=saved
  const last=at+signalState(at,r.site.junction,-1).remaining-.1
  // At the long J02 stage, there may still be enough clearance late in
  // steady green. Once flashing starts, no new trip is allowed.
  crossingPosition(r,last+.2,sim,{})
  assert.equal(r.started,null)
}

function replay(night){
  const demand={night,vehicles:night?.1:1,people:night?.07:1,morning:1-night,lunch:0,evening:0}
  const sim=vehicleSchedule(all,commutes,signals,signalState,demand)
  const walkers=crossingRoutes(first)
  const states=walkers.map(()=>({trips:0,returns:0,minGap:Infinity}))
  for(let k=0;k<7200;k++){
    const t=k/10
    sim.advance(t)
    for(const [i,r] of walkers.entries()){
      const out={},before=r.started,s=states[i]
      const d=crossingPosition(r,t,sim,out,demand)
      const p=positionAt(r,d,out)
      assert(d>=0&&d<=r.span)
      if(k)assert(Math.abs(d-s.last)<.14)
      s.last=d
      const foot=signalState(t,r.path.junction,-1)
      if(before===null&&r.started!==null){
        assert.equal(foot.walk,'green')
        s.trips++
      }
      if(r.started!==null)assert.notEqual(foot.walk,'red')
      else{
        assert(out.walkWeight===0&&(d===0||d===r.span))
        if(before!==null)s.returns++
      }
      for(const id of r.site.lanes){
        const lane=sim.legs.get(id)
        for(const car of lane.cars){
          const q=positionAt(lane.route,car.d,{})
          const x=p.x-q.x,z=p.z-q.z,f=Math.sin(q.yaw),h=Math.cos(q.yaw)
          const gap=Math.hypot(Math.max(0,Math.abs(x*f+z*h)-car.half),
            Math.max(0,Math.abs(x*h-z*f)-(car.coach?1.35:1.01)))
          s.minGap=Math.min(s.minGap,gap)
        }
      }
    }
  }
  for(const s of states)assert(s.trips>=2&&s.returns>=2&&s.minGap>1)
  return {departures:states.reduce((m,s)=>m+s.trips,0),minGap:Math.min(...states.map(s=>s.minGap))}
}
const peak=replay(0),night=replay(1)
assert(night.departures<peak.departures)
console.log('Crossings 100308/100419, 4 walkers, 720s per cycle', {maxGap,peak,night})
