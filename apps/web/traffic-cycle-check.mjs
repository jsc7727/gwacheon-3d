// Replay one complete, cyclic programme for every junction, including the
// wrap, lamp-flash half periods and the transition instants. No GPU or clock.
import assert from 'node:assert/strict'
import {signalState} from './traffic-cycle.js'
import signals from './traffic-signals.json' with {type:'json'}

const controllers=new Map(signals.junctions.map(j=>[j.id,j]))
const byId=new Map(signals.heads.map(h=>[h.id,h]))
assert.equal(controllers.size,signals.junctions.length)
assert.equal(byId.size,signals.heads.length)
for(const h of byId.values()){
  if(h.phase===-2){
    assert.equal(h.state,'red')
    assert.equal(signalState(0,h.junction,h.phase).cycle,0)
    continue
  }
  const j=controllers.get(h.junction)
  assert(j,h.id)
  if(h.type==='pedestrian')assert(h.phase===-1&&j.crossingM>0,h.id)
  else assert(h.type==='vehicle'&&Number.isInteger(h.phase)&&h.phase>=0&&h.phase<j.phases,h.id)
}
// J24 has one visible 8-gil vehicle head. The side road has painted stop
// bars but no confirmed housing. Its simulated phase must never inherit
// the permission of the perpendicular road or create a new physical head.
const j24=controllers.get('J24')
assert.equal(j24.sidePhaseSimulated,true)
assert.equal(j24.phases,2)
assert.equal(j24.crossingM,undefined)
assert.deepEqual(signals.heads.filter(h=>h.junction==='J24').map(h=>[h.type,h.phase]),[['vehicle',0]])
assert.deepEqual(Object.entries(signals.stops).filter(([,list])=>
  list.some(s=>s.junction==='J24'&&s.phase===1)).map(([id])=>id).sort(),['R1636-30','R1636-81'])
const stops=Object.values(signals.stops).flat()
for(const s of stops){
  const head=byId.get(s.head),j=controllers.get(s.junction)
  assert(j&&Number.isInteger(s.phase)&&s.phase>=0&&s.phase<j.phases&&s.at>=0&&s.clear>s.at)
  if(s.junction==='J24'&&s.phase===1)assert.equal(s.simulated,true)
  // A simulation-only stop can share an approach phase without adding a
  // fictitious housing. J07 has pedestrian optics only.
  if(s.simulated){
    assert.equal(s.head,null)
    const walkOnly=j.id==='J07'&&j.pedestrianOnly&&s.phase===0
    const sideOnly=j.id==='J24'&&j.sidePhaseSimulated&&s.phase===1
    assert(walkOnly||sideOnly||signals.heads.some(h=>h.junction===s.junction&&h.phase===s.phase))
    continue
  }
  assert.equal(head?.type,'vehicle',s.head)
  assert.equal(head.junction,s.junction,s.head)
  assert.equal(head.phase,s.phase,s.head)
}
for(const unknown of ['missing','']){
  const state=signalState(13,unknown,0)
  assert.equal(state.light,'red')
  assert.equal(state.walk,'red')
  assert.equal(state.nextGreen,Infinity)
  assert.equal(state.flashOn,false)
}

let snapshots=0,changes=0,flashes=0
const hz=8
for(const {id,phases,crossingM} of controllers.values()){
  const cycle=signalState(0,id,0).cycle
  const cross=crossingM?7+Math.ceil(crossingM):0
  const flash=crossingM?Math.ceil(crossingM/1.3):0
  assert(Number.isInteger(cycle)&&cycle>0&&cycle<300,id+' cycle length')
  const ids=Array.from({length:phases},(_,i)=>i)
  const programme=Array.from({length:cycle*hz},(_,tick)=>{
    const t=tick/hz
    const road=ids.map(i=>signalState(t,id,i)),foot=signalState(t,id,-1)
    assert.equal(foot.light,'red')
    assert.equal(foot.cycle,cycle)
    assert(['red','green','flash'].includes(foot.walk))
    if(!crossingM)assert.equal(foot.walk,'red')
    const permission=road.filter(s=>s.light!=='red')
    assert(permission.length<=1,id+' conflicting directions at '+t)
    if(foot.walk!=='red')assert.equal(permission.length,0,id+' crossing conflict at '+t)
    if(foot.walk!=='flash')assert.equal(foot.flashOn,false)
    for(const i of ids){
      const state=road[i]
      assert.equal(state.cycle,cycle)
      assert.equal(state.walk,foot.walk)
      assert.equal(state.flashOn,foot.flashOn)
      assert(['green','yellow','red'].includes(state.light))
    }
    const active=permission.length?'road':foot.walk==='red'?'clear':'walk'
    snapshots++
    return {road,foot,active}
  })
  const at=i=>programme[(i%programme.length+programme.length)%programme.length]
  const groups=crossingM?[...ids,-1]:ids
  for(const i of groups){
    const get=f=>i===-1?f.foot:f.road[i]
    const colour=s=>i===-1?s.walk:s.light
    let starts=0
    for(let k=0;k<programme.length;k++){
      const t=k/hz,s=get(at(k)),prev=get(at(k-1))
      assert.deepEqual(s,signalState(t+cycle*5,id,i))
      assert.deepEqual(s,signalState(t-cycle,id,i))
      assert(s.remaining>0&&s.remaining<=cycle)
      if(s.nextGreen===0)assert.equal(colour(s),'green')
      else{
        assert(s.nextGreen>0&&s.nextGreen<cycle)
        assert.equal(colour(get(at(k+s.nextGreen*hz))),'green')
        assert.equal(colour(get(at(k+s.nextGreen*hz-1))),'red')
      }
      if(colour(prev)===colour(s))assert.equal(prev.remaining-s.remaining,1/hz)
      else{
        changes++
        assert.equal(prev.remaining,1/hz)
        const next={green:i===-1?'flash':'yellow',red:'green',yellow:'red',flash:'red'}
        assert.equal(colour(s),next[colour(prev)],id+' invalid phase sequence')
        if(colour(s)==='green'){
          starts++
          // Both seconds immediately before a release must be all red.
          for(let back=1;back<=2*hz;back++)assert.equal(at(k-back).active,'clear')
          assert.equal(s.remaining,i===-1?cross-flash:phases===1?32:24)
        }
        if(colour(s)==='yellow')assert.equal(s.remaining,4)
        if(colour(s)==='flash')assert.equal(s.remaining,flash)
      }
      if(i===-1&&s.walk==='flash'){
        const elapsed=flash-s.remaining
        assert.equal(s.flashOn,elapsed%1<.5)
        if(s.flashOn&&!prev.flashOn)flashes++
      }
    }
    assert.equal(starts,1,id+' missing release or extra cycle')
  }
}
console.log('Illustrative traffic clocks', {junctions:controllers.size,heads:byId.size,
  simulatedStops:stops.filter(s=>s.simulated).length,
  stopLinks:stops.length,snapshots,changes,flashes})
