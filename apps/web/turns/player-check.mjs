// Exercise the isolated illustration at sub-frame resolution without a
// browser or simulation clock. Track data uses east, north, elevation in m.
import assert from 'node:assert/strict'
import data from './paths.json' with {type:'json'}
import signals from '../traffic-signals.json' with {type:'json'}
import {sampleTurn,turnOptions} from './player.js'

const wrap=x=>Math.atan2(Math.sin(x),Math.cos(x))
const yaw=bearing=>(180-bearing)*Math.PI/180
const close=(a,b,eps=1e-6)=>assert(Math.abs(a-b)<eps,a+' differs from '+b)
const hz=120
assert.deepEqual(turnOptions.map(o=>o.id),data.paths.filter(p=>!p.reviewOnly).map(p=>p.id))
assert.deepEqual(new Set(turnOptions.map(o=>o.turn)),new Set(['left','right']))
assert.throws(()=>sampleTurn('unknown',0),RangeError)
assert.throws(()=>sampleTurn(turnOptions[0].id,NaN),TypeError)
for(const p of data.paths)if(p.reviewOnly)assert.throws(()=>sampleTurn(p.id,0),RangeError)

let samples=0,maxYawRate=0,maxLateral=0
for(const option of turnOptions){
  const {id,junction,turn,head,phase,arrivalAt,greenAt,launchAt,turnAt,exitAt,
    yellowAt,redAt,resetAt,cycle,stop,turnStart,turnEnd,center,radiusM}=option
  const path=data.paths.find(p=>p.id===id)
  const sign=turn==='left'?1:-1
  const sample=t=>sampleTurn(id,t)
  assert(option.estimate&&option.label.includes(turn==='left'?'좌회전':'우회전'))
  assert(arrivalAt>0&&greenAt-arrivalAt>3&&launchAt>greenAt&&turnAt>launchAt)
  assert(exitAt>turnAt&&yellowAt>exitAt&&redAt>yellowAt&&resetAt>exitAt&&cycle>Math.max(redAt,resetAt))
  if(head!=null){
    const h=signals.heads.find(s=>s.id===head)
    assert(h?.type==='vehicle'&&h.junction===junction&&h.phase===phase)
    assert(Math.abs(wrap(yaw(h.facing)-yaw(path.entryBearing)-Math.PI))<.12,id+' unrelated lens')
  }
  const stations=[0]
  for(let k=1;k<path.points.length;k++){
    const a=path.points[k-1],b=path.points[k]
    const ds=Math.hypot(b[0]-a[0],b[1]-a[1])
    assert(ds>0&&b.every(Number.isFinite))
    stations.push(stations.at(-1)+ds)
  }
  close(stations.at(-1),path.lengthM,.001)
  // An independent forward scan catches interpolation over the wrong bend,
  // swapped axes and movement of the car off the checked surface.
  function enu(d){
    let i=0
    while(i+2<stations.length&&stations[i+1]<d)i++
    const u=(d-stations[i])/(stations[i+1]-stations[i])
    return path.points[i].map((x,k)=>x*(1-u)+path.points[i+1][k]*u)
  }
  const stopped=sample(arrivalAt)
  assert.equal(stopped.light,'red')
  assert.equal(stopped.stage,'wait')
  assert.equal(sample(greenAt).light,'green')
  assert.equal(sample(yellowAt).light,'yellow')
  assert.equal(sample(redAt).light,'red')
  close(sample(turnAt).travel,turnStart)
  close(sample(exitAt).travel,turnEnd)
  assert(sample(yellowAt).travel>=turnEnd+2.3)
  assert.equal(sample(0).fade,0)
  assert.equal(sample(resetAt).fade,0)
  assert.equal(sample(-.001).fade,0)
  assert.equal(sample(cycle).fade,0)
  close(wrap(sample(0).yaw-yaw(path.entryBearing)),0,.012)
  close(wrap(sample(resetAt).yaw-yaw(path.exitBearing)),0,.012)
  const stages=new Set(),flash=new Set()
  let previous,heading=0,fastestCorner=0,fastestExit=0,firstBrake=Infinity
  for(let j=0;j<cycle*hz;j++){
    const t=j/hz,v=sample(t)
    for(const key of ['x','y','z','yaw','travel','grade','speed','braking','indicator','fade','remaining'])
      assert(Number.isFinite(v[key]),id+' invalid '+key)
    assert(v.fade>=0&&v.fade<=1&&v.speed>=0&&v.braking>=0&&v.braking<=1)
    assert(v.indicator===sign||v.indicator===0)
    assert.equal(v.walk,'red')
    assert.equal(v.allRed,v.light==='red')
    assert(v.remaining>0&&v.remaining<=cycle)
    assert(v.travel>=0&&v.travel<=option.lengthM+1e-6)
    const [e,n,h]=enu(v.travel)
    close(v.x,e)
    close(v.z,-n)
    close(v.y,h+.014)
    assert(Math.abs(v.grade)<.10)
    for(const a of [-2.30,2.30])for(const b of [-.93,.93]){
      const dx=v.x+a*Math.sin(v.yaw)+b*Math.cos(v.yaw)-center[0]
      const dn=-v.z-a*Math.cos(v.yaw)+b*Math.sin(v.yaw)-center[1]
      assert(Math.hypot(dx,dn)<=radiusM,'Body outside observation area '+id)
    }
    if(v.braking>0)firstBrake=Math.min(firstBrake,t)
    if(t>=arrivalAt&&t<launchAt){
      close(v.travel,stop)
      close(v.speed,0)
      close(v.braking,1)
      close(v.fade,1)
      flash.add(v.indicator)
    }
    if(t<greenAt){
      assert(v.travel<=stop+.000001)
      if(t>=greenAt-2)assert(v.stage==='clearance'&&v.allRed)
    }
    if(v.travel>stop&&v.travel<turnEnd+2.3)assert.equal(v.light,'green')
    if(t>=exitAt)assert.equal(v.indicator,0)
    if(t>=resetAt)assert.equal(v.fade,0)
    if(v.stage==='turn')fastestCorner=Math.max(fastestCorner,v.speed)
    if(v.stage==='exit')fastestExit=Math.max(fastestExit,v.speed)
    if(previous){
      const angle=wrap(v.yaw-previous.yaw)
      heading+=angle
      maxYawRate=Math.max(maxYawRate,Math.abs(angle)*hz)
      maxLateral=Math.max(maxLateral,v.speed*Math.abs(angle)*hz)
      assert(v.travel>=previous.travel-1e-8)
      if(t<resetAt){
        assert(Math.abs(v.speed-previous.speed)*hz<2.86)
        // Simpson's rule integrates each cubic ramp exactly unless the
        // tick straddles a join; a trapezoid biases short brake ramps.
        const mid=sample(t-.5/hz)
        close((v.travel-previous.travel)*hz,(previous.speed+4*mid.speed+v.speed)/6,.00005)
      }
    }
    if(j%71===11){
      for(const other of [sample(t-cycle),sample(t+cycle*3)]){
        close(other.travel,v.travel)
        close(other.yaw,v.yaw)
        close(other.fade,v.fade)
        assert.equal(other.stage,v.stage)
      }
    }
    stages.add(v.stage)
    previous=v
    samples++
  }
  assert(firstBrake<arrivalAt-.5)
  assert.deepEqual([...stages],['approach','wait','clearance','start','turn','exit','reset'])
  assert.deepEqual(flash,new Set([sign,0]))
  assert(fastestCorner<sample(0).speed&&fastestCorner<fastestExit)
  assert(heading*sign>1&&heading*sign<2.2)
}
assert(maxYawRate<.85&&maxLateral<2.75)
console.log('Junction observations: poses, signals, stop holds, acceleration, turn headings and fade loops checked',
  {paths:turnOptions.length,samples,maxYawRate,maxLateral})
